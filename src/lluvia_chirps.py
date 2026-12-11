"""Lluvia diaria CHIRPS (promedio sobre el casco urbano) vía la API de ClimateSERV (NASA/USAID SERVIR).

CHIRPS v2: satélite + pluviómetros, 0.05°, diario, 1981-presente.
Uso: uv run --locked python src/lluvia_chirps.py
Salida cruda: data/raw/lluvia/chirps_<ciudad>.json ; limpia: data/processed/lluvia_chirps_diaria.csv
"""
import json
import pathlib
import time
import urllib.parse
import urllib.request

import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "lluvia"
PROC = ROOT / "data" / "processed"
RAW.mkdir(parents=True, exist_ok=True)
PROC.mkdir(parents=True, exist_ok=True)
API = "https://climateserv.servirglobal.net/api/"

# Caja aproximada del casco urbano: (lon_min, lat_min, lon_max, lat_max)
CIUDADES = {
    "Barranquilla": (-74.86, 10.90, -74.76, 11.03),
    "Cartagena": (-75.56, 10.36, -75.46, 10.45),
    "Santa Marta": (-74.23, 11.19, -74.15, 11.26),
    "Bogota": (-74.17, 4.55, -74.04, 4.76),
    "Medellin": (-75.62, 6.18, -75.54, 6.32),
    "Cali": (-76.56, 3.35, -76.47, 3.49),
    "Bucaramanga": (-73.15, 7.06, -73.09, 7.15),
}
INICIO, FIN = "01/01/1991", "11/30/2026"


def call(endpoint, params, timeout=180):
    url = API + endpoint + "?" + urllib.parse.urlencode(params)
    for i in range(4):
        try:
            with urllib.request.urlopen(url, timeout=timeout) as r:
                return json.loads(r.read())
        except Exception as e:  # noqa: BLE001
            print("   reintento", i + 1, e)
            time.sleep(10 * (i + 1))
    raise RuntimeError(url)


def tramo(geom, ini, fin):
    job = call("submitDataRequest/", {
        "datatype": 0, "begintime": ini, "endtime": fin, "intervaltype": 0,
        "operationtype": 5, "geometry": json.dumps(geom)})[0]
    for _ in range(180):
        p = call("getDataRequestProgress/", {"id": job})[0]
        if p >= 100 or p < 0:
            break
        time.sleep(10)
    if p < 0:
        print(f"   tramo {ini}-{fin} falló")
        return []
    return call("getDataFromRequest/", {"id": job}, timeout=600)["data"]


def descargar(ciudad, box):
    x0, y0, x1, y1 = box
    geom = {"type": "Polygon", "coordinates": [[[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]]}
    out = []
    for y in range(1991, 2027, 5):
        fin = f"12/31/{min(y + 4, 2026)}"
        rows = tramo(geom, f"01/01/{y}", fin)
        if not rows and y + 4 >= 2026:  # el último tramo puede pasar del último dato disponible
            for m in (10, 9, 8, 7, 6):
                rows = tramo(geom, f"01/01/{y}", f"{m:02d}/{28 if m != 6 else 30}/2026")
                if rows:
                    break
        print(f"  {ciudad} {y}: {len(rows)} días")
        out += rows
    data = {"data": out}
    (RAW / f"chirps_{ciudad.replace(' ', '_')}.json").write_text(json.dumps(data), encoding="utf-8")
    return data


if __name__ == "__main__":
    rows = []
    for ciudad, box in CIUDADES.items():
        f = RAW / f"chirps_{ciudad.replace(' ', '_')}.json"
        data = json.loads(f.read_text(encoding="utf-8")) if f.exists() else descargar(ciudad, box)
        for x in data["data"]:
            v = x["value"]["avg"]
            rows.append({"ciudad": ciudad, "fecha": pd.Timestamp(x["year"], x["month"], x["day"]),
                         "mm": v if v is not None and v >= 0 else None})
        print(ciudad, len(data["data"]), "días")

    df = pd.DataFrame(rows).sort_values(["ciudad", "fecha"])
    df.to_csv(PROC / "lluvia_chirps_diaria.csv", index=False)
    print(df.groupby("ciudad")["fecha"].agg(["min", "max", "count"]))
