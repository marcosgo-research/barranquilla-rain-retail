"""Clima comparado (normales 1991-2020 con CHIRPS) y serie mensual con anomalías para el análisis.

Salidas:
- results/clima_ciudades.csv        normales anuales por ciudad
- results/clima_mensual_normal.csv  ciclo anual (mm por mes) por ciudad
- data/processed/lluvia_mensual.csv ciudad, mes, mm, normal del mes, anomalía (mm y %), z, días >= 10 mm
"""
import pathlib

import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
d = pd.read_csv(ROOT / "data/processed/lluvia_chirps_diaria.csv", parse_dates=["fecha"])
d["anio"], d["m"] = d["fecha"].dt.year, d["fecha"].dt.month

base = d[d["anio"].between(1991, 2020)]
anual = base.groupby(["ciudad", "anio"]).agg(mm=("mm", "sum"), dias_1mm=("mm", lambda s: (s >= 1).sum()),
                                             dias_10mm=("mm", lambda s: (s >= 10).sum()))
clima = anual.groupby("ciudad").agg(
    lluvia_anual_mm=("mm", "mean"), cv_anual_pct=("mm", lambda s: 100 * s.std() / s.mean()),
    dias_1mm=("dias_1mm", "mean"), dias_10mm=("dias_10mm", "mean")).round(0)
mens = base.groupby(["ciudad", "anio", "m"])["mm"].sum().groupby(["ciudad", "m"]).mean().unstack().round(0)
clima["meses_secos_lt30mm"] = (mens < 30).sum(axis=1)
clima = clima.sort_values("lluvia_anual_mm")
clima.to_csv(ROOT / "results/clima_ciudades.csv")
mens.to_csv(ROOT / "results/clima_mensual_normal.csv")

m = d.groupby(["ciudad", d["fecha"].dt.to_period("M")]).agg(
    mm=("mm", "sum"), dias_10mm=("mm", lambda s: (s >= 10).sum()), dias_30mm=("mm", lambda s: (s >= 30).sum()))
m = m.reset_index().rename(columns={"fecha": "mes"})
m["mes_num"] = m["mes"].dt.month
mb = m[m["mes"].dt.year.between(1991, 2020)]
norm = mb.groupby(["ciudad", "mes_num"])["mm"].agg(normal="mean", sd="std").reset_index()
m = m.merge(norm, on=["ciudad", "mes_num"])
m["anom_mm"] = m["mm"] - m["normal"]
m["anom_pct"] = 100 * m["anom_mm"] / m["normal"].where(m["normal"] > 5)
m["z"] = m["anom_mm"] / m["sd"]
m.sort_values(["ciudad", "mes"]).to_csv(ROOT / "data/processed/lluvia_mensual.csv", index=False)

pd.set_option("display.width", 200)
print(clima)
print(mens)
