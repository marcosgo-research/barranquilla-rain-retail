"""Canales: lluvia frente a temperatura máxima, humedad y viento (anomalías ERA5).

Panel: errores agrupados por mes. Solo Barranquilla: errores HAC de 12 rezagos con corrección de muestra
pequeña (analisis_mensual.HAC). Salida: results/mensual_canales_clima.csv
"""
import pathlib
import sys

import pandas as pd
import statsmodels.formula.api as smf

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import analisis_mensual as am  # noqa: E402

t = pd.read_csv(am.ROOT / "data/processed/temperatura_mensual.csv")
t["mes"] = pd.PeriodIndex(t["mes"], freq="M")
t = t.sort_values(["ciudad", "mes"])
for v in ["tmax_z", "hr_z", "viento_z"]:
    t[v + "_l12"] = t.groupby("ciudad")[v].shift(12)
cols = ["ciudad", "mes", "tmax_z", "tmax_z_l12", "hr_z", "hr_z_l12", "viento_z", "viento_z_l12"]
CLIMA = "tmax_z + tmax_z_l12 + hr_z + hr_z_l12 + viento_z + viento_z_l12"
NECESARIAS = ["z", "z_l12", "tmax_z_l12", "hr_z_l12", "viento_z_l12"]
out = []


def guardar(nombre, tipo, modelo, m):
    for k in ["z", "tmax_z", "hr_z", "viento_z"]:
        if k in m.params:
            ci = m.conf_int().loc[k]
            out.append((nombre, tipo, modelo, k, round(m.params[k], 3), round(m.bse[k], 3), round(ci[0], 3),
                        round(ci[1], 3), round(m.pvalues[k], 3), int(m.nobs)))


for nombre, d in [("A total", am.A), ("A div47", am.unir(am.panel_emcm(actividad="div47"))), ("B total", am.B)]:
    d = d.merge(t[cols].rename(columns={"ciudad": "cl"}), left_on=["ciudad_lluvia", "mes"], right_on=["cl", "mes"])
    s = d.dropna(subset=NECESARIAS)
    for f in ["g ~ z + z_l12 + C(ciudad) + C(t)", f"g ~ tmax_z + tmax_z_l12 + C(ciudad) + C(t)",
              f"g ~ z + z_l12 + {CLIMA} + C(ciudad) + C(t)"]:
        m = smf.ols(f, data=s).fit(cov_type="cluster", cov_kwds={"groups": pd.factorize(s["t"])[0]})
        guardar(nombre, "panel", f.split(" + C(")[0], m)
    bq = am.solo_bq(d).dropna(subset=NECESARIAS)
    guardar(nombre, "solo_bq", "todo", am.HAC(f"g ~ z + z_l12 + {CLIMA} + g_otros + C(mes_num)", bq))
r = pd.DataFrame(out, columns=["serie", "tipo", "modelo", "termino", "coef", "ee", "ic95_inf", "ic95_sup", "p",
                               "n"])
r.to_csv(am.RES / "mensual_canales_clima.csv", index=False)
print(r.to_string(index=False))
