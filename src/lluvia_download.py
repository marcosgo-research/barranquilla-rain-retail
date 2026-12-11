"""Descarga lluvia diaria de aeropuertos (NOAA GHCN-Daily) y del IDEAM (telemetría, datos.gov.co).

Uso: python src/lluvia_download.py
Salidas crudas en data/raw/lluvia/ (sin modificar).
"""
import json
import pathlib
import time
import urllib.parse
import urllib.request

RAW = pathlib.Path(__file__).resolve().parents[1] / "data" / "raw" / "lluvia"
RAW.mkdir(parents=True, exist_ok=True)

# Estaciones GHCN-Daily (aeropuertos), de ghcnd-stations.txt
GHCN = {
    "Barranquilla": "COM00080028",  # Ernesto Cortissoz (Soledad)
    "Cartagena": "COM00080022",     # Rafael Núñez
    "Santa Marta": "COM00080009",   # Simón Bolívar
    "Bogota": "CO000080222",        # El Dorado
    "Medellin": "COM00080110",      # Olaya Herrera
    "Cali": "CO000080259",          # Alfonso Bonilla Aragón
    "Bucaramanga": "COM00080094",   # Palonegro
}
GHCN_URL = "https://www.ncei.noaa.gov/data/global-historical-climatology-network-daily/access/{}.csv"

# IDEAM telemetría: estación Aeropuerto Ernesto Cortissoz - AUT, sensor 0240 (precipitación 10 min)
IDEAM_URL = "https://www.datos.gov.co/resource/s54a-sgyg.json"
IDEAM_STATION = "0029045190"


def get(url, tries=3, timeout=300):
    for i in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=timeout) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001
            print(f"  intento {i + 1} falló: {e}")
            time.sleep(5 * (i + 1))
    raise RuntimeError(f"no se pudo descargar {url}")


def ghcn():
    for city, sid in GHCN.items():
        out = RAW / f"ghcnd_{sid}.csv"
        print(city, sid)
        out.write_bytes(get(GHCN_URL.format(sid)))


def ideam():
    # suma diaria por sensor (la API agrega del lado del servidor)
    q = {
        "$select": "codigosensor,date_trunc_ymd(fechaobservacion) as dia,"
                   "sum(valorobservado) as mm,count(*) as n,max(valorobservado) as mx",
        "$where": f"codigoestacion='{IDEAM_STATION}'",
        "$group": "codigosensor,dia",
        "$order": "dia",
        "$limit": "50000",
    }
    url = IDEAM_URL + "?" + urllib.parse.urlencode(q)
    data = json.loads(get(url))
    (RAW / f"ideam_{IDEAM_STATION}_diario.json").write_text(json.dumps(data), encoding="utf-8")
    print("IDEAM filas:", len(data))


if __name__ == "__main__":
    ghcn()
    ideam()
