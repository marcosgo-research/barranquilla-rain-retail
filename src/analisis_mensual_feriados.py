"""Barranquilla sola, 2014-2019: efecto de la lluvia con controles de Semana Santa y Carnaval
(cambio anual de días festivos en el mes).

El panel con estos controles no se identifica: los feriados son iguales en todas las ciudades y los absorben
los efectos fijos de mes. Errores HAC de 12 rezagos con corrección de muestra pequeña (analisis_mensual.HAC).
Salida: results/mensual_barranquilla_feriados.csv
"""
import pathlib
import sys

import pandas as pd
from dateutil.easter import easter

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import analisis_mensual as am  # noqa: E402


def ss(per):
    """Días de Jueves y Viernes Santo y de Carnaval (sábado a martes antes de Ceniza) en el mes."""
    e = pd.Timestamp(easter(per.year))
    santos = [e - pd.Timedelta(days=3), e - pd.Timedelta(days=2)]
    ceniza = e - pd.Timedelta(days=46)
    carn = [ceniza - pd.Timedelta(days=k) for k in range(1, 5)]
    return sum(d.to_period("M") == per for d in santos), sum(d.to_period("M") == per for d in carn)


out = []
for act in ["total_45_47", "div47"]:
    d = am.unir(am.panel_emcm(actividad=act))
    d["ss"], d["carn"] = zip(*d.mes.map(ss))
    d["ss_l12"], d["carn_l12"] = zip(*(d.mes - 12).map(ss))
    d["ss_d"] = d.ss - d.ss_l12
    d["carn_d"] = d.carn - d.carn_l12
    bq = am.solo_bq(d)
    modelos = [("base", am.F_BQ, bq),
               ("+feriados", am.F_BQ + " + ss_d + carn_d", bq),
               ("+feriados, sin 2017-03", am.F_BQ + " + ss_d + carn_d", bq[bq.mes != pd.Period("2017-03", "M")])]
    for nom, f, s in modelos:
        m = am.HAC(f, s)
        ci = m.conf_int().loc["z"]
        out.append((act, "solo Barranquilla", nom, round(m.params["z"], 3), round(m.bse["z"], 3), round(ci[0], 3),
                    round(ci[1], 3), round(m.pvalues["z"], 3), round(m.params.get("ss_d", float("nan")), 2),
                    int(m.nobs)))
r = pd.DataFrame(out, columns=["actividad", "muestra", "modelo", "coef_z", "ee", "ic95_inf", "ic95_sup", "p",
                               "coef_semana_santa", "n"])
r.to_csv(am.RES / "mensual_barranquilla_feriados.csv", index=False)
print(r.to_string(index=False))
