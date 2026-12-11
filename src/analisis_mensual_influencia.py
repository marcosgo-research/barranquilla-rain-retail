"""Barranquilla sola, 2014-2019: sensibilidad a años, meses influyentes (distancia de Cook) y temporada.

Errores HAC de 12 rezagos con corrección de muestra pequeña y rezagos en meses de calendario
(analisis_mensual.HAC). Salida: results/mensual_barranquilla_influencia.csv
"""
import pathlib
import sys

import pandas as pd
import statsmodels.formula.api as smf

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import analisis_mensual as am  # noqa: E402


def fila(act, nom, m):
    ci = m.conf_int().loc["z"]
    return (act, nom, round(m.params["z"], 3), round(m.bse["z"], 3), round(ci[0], 3), round(ci[1], 3),
            round(m.pvalues["z"], 3), int(m.nobs))


out = []
for act in ["total_45_47", "div47"]:
    bq = am.solo_bq(am.unir(am.panel_emcm(actividad=act)))
    f = am.F_BQ
    muestras = [("todo", bq), ("sin 2015-2016", bq[~bq.mes.dt.year.isin([2015, 2016])])]
    muestras += [(f"sin {y}", bq[bq.mes.dt.year != y]) for y in range(2014, 2020)]
    for nom, s in muestras:
        out.append(fila(act, nom, am.HAC(f, s)))
    m = smf.ols(f, data=bq).fit()
    infl = m.get_influence().cooks_distance[0]
    top = bq.assign(cook=infl).nlargest(5, "cook")
    print(act, "top influyentes:\n", top[["mes", "g", "z", "cook"]].round(2).to_string(index=False))
    out.append(fila(act, "sin 5 más influyentes", am.HAC(f, bq.drop(top.index))))
    for nom, ms in [("temporada lluvias may-nov", range(5, 12)), ("temporada seca dic-abr", [12, 1, 2, 3, 4])]:
        out.append(fila(act, nom, am.HAC(f, bq[bq.mes_num.isin(ms)])))
r = pd.DataFrame(out, columns=["actividad", "muestra", "coef_z", "ee", "ic95_inf", "ic95_sup", "p", "n"])
r.to_csv(am.RES / "mensual_barranquilla_influencia.csv", index=False)
print(r.to_string(index=False))
