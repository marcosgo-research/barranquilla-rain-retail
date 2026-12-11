"""Puente entre la escala mensual y la diaria en Barranquilla (enero de 2020 a octubre de 2022).

¿Cuántos días de lluvia fuerte (METAR, SKBQ) más trae un mes con +1 desviación estándar de lluvia (z de
CHIRPS)? Se estima días_fuertes_mes ~ z por MCO, sin y con efectos de mes calendario (estacionalidad), con
errores HAC de 3 rezagos y corrección de muestra pequeña; r es la correlación simple.
También cuenta los días de lluvia fuerte por año.

Salidas: results/diario_dias_fuertes_por_z.csv, results/diario_dias_fuertes_por_anio.csv
Uso: uv run --locked python src/analisis_dias_fuertes_por_mes.py
"""
import pathlib

import pandas as pd
import statsmodels.formula.api as smf

ROOT = pathlib.Path(__file__).resolve().parents[1]
RES = ROOT / "results"

met = pd.read_csv(ROOT / "data/processed/lluvia_metar_diaria.csv", parse_dates=["fecha"])
met = met[(met.ciudad == "Barranquilla") & met.fecha.between("2020-01-01", "2022-10-31")].copy()
met["fuerte"] = met["lluvia_fuerte"].astype(float).where(met["cobertura_ok"])
met["mes"] = met["fecha"].dt.to_period("M")

mens = met.groupby("mes").agg(dias_fuertes=("fuerte", "sum"), dias_con_dato=("fuerte", "count"),
                              dias=("fecha", "size")).reset_index()
ll = pd.read_csv(ROOT / "data/processed/lluvia_mensual.csv")
ll = ll[ll.ciudad == "Barranquilla"].copy()
ll["mes"] = pd.PeriodIndex(ll["mes"], freq="M")
d = mens.merge(ll[["mes", "z", "mm", "mes_num"]], on="mes", how="left")
assert d["z"].notna().all() and len(d) == 34

filas = []
for nombre, f in [("sin efectos de mes", "dias_fuertes ~ z"),
                  ("con efectos de mes calendario", "dias_fuertes ~ z + C(mes_num)")]:
    m = smf.ols(f, data=d).fit(cov_type="HAC", cov_kwds={"maxlags": 3, "use_correction": True}, use_t=True)
    ci = m.conf_int().loc["z"]
    filas.append({"modelo": nombre, "pendiente_dias_por_1sd": m.params["z"], "ee": m.bse["z"],
                  "ic95_inf": ci[0], "ic95_sup": ci[1], "p": m.pvalues["z"], "r2": m.rsquared,
                  "r_simple": d["dias_fuertes"].corr(d["z"]), "meses": int(m.nobs),
                  "desde": str(d["mes"].min()), "hasta": str(d["mes"].max()),
                  "dias_fuertes_total": int(d["dias_fuertes"].sum()),
                  "dias_fuertes_media_mes": d["dias_fuertes"].mean()})
r = pd.DataFrame(filas).round(3)
r.to_csv(RES / "diario_dias_fuertes_por_z.csv", index=False)
pd.set_option("display.width", 220)
print(r.to_string(index=False))

anio = met.groupby(met["fecha"].dt.year).agg(dias_fuertes=("fuerte", "sum"), dias_con_dato=("fuerte", "count"),
                                              desde=("fecha", "min"), hasta=("fecha", "max")).reset_index()
anio = anio.rename(columns={"fecha": "anio"})
anio["por_365_dias_con_dato"] = (365 * anio["dias_fuertes"] / anio["dias_con_dato"]).round(1)
total = pd.DataFrame([{"anio": "2020-01 a 2022-10", "dias_fuertes": met["fuerte"].sum(),
                       "dias_con_dato": met["fuerte"].count(), "desde": met.fecha.min(), "hasta": met.fecha.max(),
                       "por_365_dias_con_dato": round(365 * met["fuerte"].sum() / met["fuerte"].count(), 1)}])
anio = pd.concat([anio, total], ignore_index=True)
anio["desde"] = pd.to_datetime(anio["desde"]).dt.date
anio["hasta"] = pd.to_datetime(anio["hasta"]).dt.date
anio.to_csv(RES / "diario_dias_fuertes_por_anio.csv", index=False)
print(anio.to_string(index=False))
