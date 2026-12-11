"""Control de calidad de la lluvia diaria GHCN-Daily (aeropuertos).

Para cada ciudad y año: % de días con dato de lluvia, total anual, días con lluvia >= 1 mm,
máximo diario y banderas de calidad. Salida: results/lluvia_qc_anual.csv
"""
import pathlib
import sys

import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from lluvia_download import GHCN, RAW  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "results"
OUT.mkdir(exist_ok=True)


def load(city, sid):
    d = pd.read_csv(RAW / f"ghcnd_{sid}.csv", usecols=["DATE", "PRCP", "PRCP_ATTRIBUTES"], dtype=str)
    d["fecha"] = pd.to_datetime(d["DATE"])
    d["mm"] = pd.to_numeric(d["PRCP"], errors="coerce") / 10.0  # GHCN: décimas de mm
    attrs = d["PRCP_ATTRIBUTES"].fillna(",,").str.split(",", expand=True)
    d["qflag"] = attrs[1].str.strip() if attrs.shape[1] > 1 else ""
    d["ciudad"] = city
    return d[["ciudad", "fecha", "mm", "qflag"]]


rows = []
for city, sid in GHCN.items():
    d = load(city, sid)
    d = d[d["fecha"] >= "1990-01-01"]
    for y, g in d.groupby(d["fecha"].dt.year):
        ndays = 366 if pd.Timestamp(year=y, month=12, day=31).dayofyear == 366 else 365
        if y == pd.Timestamp.today().year:
            continue
        valid = g[g["mm"].notna() & (g["qflag"].fillna("") == "")]
        rows.append({
            "ciudad": city, "anio": y,
            "pct_dias_con_dato": round(100 * len(valid) / ndays, 1),
            "total_mm": round(valid["mm"].sum(), 1),
            "dias_lluvia_1mm": int((valid["mm"] >= 1).sum()),
            "max_diario_mm": valid["mm"].max(),
            "n_flag_calidad": int((g["qflag"].fillna("") != "").sum()),
        })

qc = pd.DataFrame(rows)
qc.to_csv(OUT / "lluvia_qc_anual.csv", index=False)

# Resumen: años "completos" (>= 90 % de días con dato) en 2000-2025
comp = qc[(qc["pct_dias_con_dato"] >= 90) & qc["anio"].between(2000, 2025)]
summ = comp.groupby("ciudad").agg(
    anios_completos=("anio", "count"),
    total_mm_mediana=("total_mm", "median"),
    total_mm_media=("total_mm", "mean"),
    dias_lluvia_media=("dias_lluvia_1mm", "mean"),
).round(0)
cov = qc[qc["anio"].between(2000, 2025)].pivot(index="anio", columns="ciudad", values="pct_dias_con_dato")
pd.set_option("display.width", 200)
print(summ)
print("\n% de días con dato por año (2000-2025):")
print(cov.to_string())
summ.to_csv(OUT / "lluvia_resumen_ciudades.csv")
