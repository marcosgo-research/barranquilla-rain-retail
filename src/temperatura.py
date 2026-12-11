"""Temperatura diaria (ERA5 vía Open-Meteo) para las 7 ciudades, 1991-2026, y anomalías mensuales.

ERA5 es confiable para temperatura (no para lluvia en estas ciudades; ver docs/datos_lluvia.md).
Se valida contra TMAX de la estación del aeropuerto (NOAA GHCN-Daily) donde hay dato.
Salidas: data/raw/clima/era5_<ciudad>.json, data/processed/temperatura_mensual.csv,
results/temperatura_validacion.csv
"""
import json
import pathlib
import sys
import time
import urllib.request

import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from lluvia_chirps import CIUDADES  # noqa: E402
from lluvia_download import GHCN  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/clima"
RAW.mkdir(parents=True, exist_ok=True)
URL = ("https://archive-api.open-meteo.com/v1/archive?latitude={lat}&longitude={lon}&start_date=1991-01-01"
       "&end_date=2026-11-30&daily=temperature_2m_max,temperature_2m_mean,apparent_temperature_max,"
       "relative_humidity_2m_mean,wind_speed_10m_max&timezone=America%2FBogota")

filas = []
for c, (x0, y0, x1, y1) in CIUDADES.items():
    f = RAW / f"era5_{c.replace(' ', '_')}.json"
    if not f.exists():
        for i in range(4):
            try:
                with urllib.request.urlopen(URL.format(lat=(y0 + y1) / 2, lon=(x0 + x1) / 2), timeout=300) as r:
                    f.write_bytes(r.read())
                break
            except Exception as e:  # noqa: BLE001
                print("reintento", c, e)
                time.sleep(20 * (i + 1))
    d = pd.DataFrame(json.loads(f.read_text())["daily"])
    d["ciudad"] = c
    filas.append(d)
    print(c, len(d))

d = pd.concat(filas)
d["fecha"] = pd.to_datetime(d["time"])
d["mes"] = d["fecha"].dt.to_period("M")
m = d.groupby(["ciudad", "mes"]).agg(tmax=("temperature_2m_max", "mean"), tmean=("temperature_2m_mean", "mean"),
                                     tap_max=("apparent_temperature_max", "mean"),
                                     hr=("relative_humidity_2m_mean", "mean"),
                                     viento=("wind_speed_10m_max", "mean")).reset_index()
m["mes_num"] = m["mes"].dt.month
base = m[m["mes"].dt.year.between(1991, 2020)]
for v in ["tmax", "tap_max", "hr", "viento"]:
    st = base.groupby(["ciudad", "mes_num"])[v].agg(["mean", "std"]).rename(columns={"mean": v + "_n", "std": v + "_s"})
    m = m.join(st, on=["ciudad", "mes_num"])
    m[v + "_anom"] = m[v] - m[v + "_n"]
    m[v + "_z"] = m[v + "_anom"] / m[v + "_s"]
    m = m.drop(columns=[v + "_n", v + "_s"])
m.to_csv(ROOT / "data/processed/temperatura_mensual.csv", index=False)

# Validación contra TMAX de estación (meses con >= 20 días de dato)
val = []
for c, sid in GHCN.items():
    g = pd.read_csv(ROOT / f"data/raw/lluvia/ghcnd_{sid}.csv", usecols=["DATE", "TMAX"], dtype=str)
    g["fecha"] = pd.to_datetime(g["DATE"])
    g["tmax"] = pd.to_numeric(g["TMAX"], errors="coerce") / 10
    g = g.dropna()
    g = g[g.fecha >= "1991-01-01"]
    gm = g.groupby(g.fecha.dt.to_period("M"))["tmax"].agg(["mean", "count"])
    gm = gm[gm["count"] >= 20]["mean"]
    e = m[m.ciudad == c].set_index("mes")["tmax"]
    j = pd.concat([gm.rename("est"), e.rename("era5")], axis=1, join="inner").dropna()
    if len(j) < 12:
        continue
    j["mn"] = j.index.month
    an = j.groupby("mn").transform(lambda s: s - s.mean())  # anomalías, para no premiar solo el ciclo anual
    val.append({"ciudad": c, "meses": len(j), "sesgo_C": round((j.era5 - j.est).mean(), 2),
                "r_nivel": round(j.est.corr(j.era5), 2), "r_anomalia": round(an.est.corr(an.era5), 2)})
val = pd.DataFrame(val)
val.to_csv(ROOT / "results/temperatura_validacion.csv", index=False)
print(val.to_string(index=False))
bq = m[m.ciudad == "Barranquilla"]
print("corr anomalías Barranquilla (1991-2026): z_lluvia vs tmax_anom / hr / viento")
ll = pd.read_csv(ROOT / "data/processed/lluvia_mensual.csv")
ll["mes"] = pd.PeriodIndex(ll["mes"], freq="M")
x = bq.merge(ll[ll.ciudad == "Barranquilla"][["mes", "z"]], on="mes")
print(x[["z", "tmax_anom", "tap_max_anom", "hr_anom", "viento_anom"]].corr().round(2).iloc[0].to_string())
