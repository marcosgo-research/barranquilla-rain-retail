"""Valida CHIRPS contra estaciones (NOAA GHCN-Daily y telemetría IDEAM) a escala mensual y diaria.

Solo compara meses en que la estación tiene >= 90 % de días con dato. Las estaciones GHCN se usan hasta el
31-dic-2019 (CORTE_GHCN): desde 2020 la de Barranquilla registra solo ceros aunque los METAR del mismo
aeropuerto reportan lluvia, y el corte se aplica a todas para comparar el mismo periodo. La telemetría del
IDEAM (fuente descartada) se compara sin corte, solo para documentar por qué se descarta.
Salidas: results/lluvia_validacion_mensual.csv, results/lluvia_validacion_resumen.csv
"""
import json
import pathlib
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from lluvia_download import GHCN, IDEAM_STATION, RAW  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "results"

CORTE_GHCN = pd.Timestamp("2019-12-31")
ch = pd.read_csv(ROOT / "data/processed/lluvia_chirps_diaria.csv", parse_dates=["fecha"])


def ghcn_daily(sid):
    d = pd.read_csv(RAW / f"ghcnd_{sid}.csv", usecols=["DATE", "PRCP", "PRCP_ATTRIBUTES"], dtype=str)
    d["fecha"] = pd.to_datetime(d["DATE"])
    q = d["PRCP_ATTRIBUTES"].fillna(",,").str.split(",", expand=True)[1].fillna("").str.strip()
    d["mm"] = pd.to_numeric(d["PRCP"], errors="coerce") / 10
    d.loc[q != "", "mm"] = np.nan
    return d.loc[d["fecha"] <= CORTE_GHCN, ["fecha", "mm"]].dropna()


def ideam_daily():
    data = json.loads((RAW / f"ideam_{IDEAM_STATION}_diario.json").read_text(encoding="utf-8"))
    d = pd.DataFrame(data)
    d = d[d["codigosensor"] == "0240"].copy()  # pluviómetro, registros cada 10 min
    d["fecha"] = pd.to_datetime(d["dia"])
    d["mm"] = d["mm"].astype(float)
    d["n"] = d["n"].astype(int)
    # día completo = >= 90 % de los 144 registros de 10 min; descartar días con > 300 mm (errores)
    d = d[(d["n"] >= 130) & (d["n"] <= 150) & (d["mm"] <= 300)]
    return d[["fecha", "mm"]]


def mensual(d):
    g = d.groupby(d["fecha"].dt.to_period("M"))
    m = pd.DataFrame({"mm": g["mm"].sum(), "dias": g["mm"].count()})
    m["dias_mes"] = m.index.days_in_month
    return m[m["dias"] >= 0.9 * m["dias_mes"]]["mm"]


rows, summ = [], []
fuentes = {c: ("GHCN", ghcn_daily(s)) for c, s in GHCN.items()}
fuentes["Barranquilla (IDEAM)"] = ("IDEAM", ideam_daily())
for nombre, (fuente, est) in fuentes.items():
    ciudad = nombre.split(" (")[0]
    c = ch[ch["ciudad"] == ciudad]
    cm = c.groupby(c["fecha"].dt.to_period("M"))["mm"].sum()
    em = mensual(est)
    j = pd.concat([em.rename("estacion"), cm.rename("chirps")], axis=1, join="inner").dropna()
    j["ciudad"], j["fuente"] = ciudad, fuente
    j = j.reset_index(names="mes")
    rows.append(j)
    # diario, misma fecha
    dj = est.merge(c[["fecha", "mm"]], on="fecha", suffixes=("_est", "_ch")).dropna()
    summ.append({
        "ciudad": ciudad, "fuente": fuente, "desde": str(j["mes"].min()) if len(j) else None,
        "hasta": str(j["mes"].max()) if len(j) else None, "meses_comparados": len(j),
        "r_mensual": round(j["estacion"].corr(j["chirps"]), 2) if len(j) > 5 else None,
        "media_mensual_est": round(j["estacion"].mean(), 1),
        "media_mensual_chirps": round(j["chirps"].mean(), 1),
        "sesgo_pct": round(100 * (j["chirps"].mean() / j["estacion"].mean() - 1), 0) if len(j) else None,
        "dias_comparados": len(dj),
        "r_diario": round(dj["mm_est"].corr(dj["mm_ch"]), 2) if len(dj) > 30 else None,
        "acierto_dia_lluvia_10mm": round(((dj["mm_est"] >= 10) == (dj["mm_ch"] >= 10)).mean(), 2) if len(dj) else None,
    })

pd.concat(rows).to_csv(OUT / "lluvia_validacion_mensual.csv", index=False)
s = pd.DataFrame(summ)
s.to_csv(OUT / "lluvia_validacion_resumen.csv", index=False)
pd.set_option("display.width", 220)
print(s.to_string(index=False))
