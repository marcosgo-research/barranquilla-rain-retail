"""Análisis mensual: ¿los meses más (o menos) lluviosos de lo normal cambian las ventas del comercio?

Especificación fijada antes de ver resultados (ver docs/resultados_mensual.md):

  g_ct = b1 * z_ct + b2 * z_c,t-12 + a_c + t_t + e_ct

  g_ct     variación anual (%) de las ventas reales de la ciudad/departamento c en el mes t
  z_ct     anomalía estandarizada de lluvia del mes (CHIRPS, frente a la normal 1991-2020 de ese mes y ciudad)
  z_c,t-12 la misma anomalía un año antes (la variación anual compara contra ese mes)
  a_c, t_t efectos fijos de ciudad y de mes-año (absorben choques nacionales: macro, pandemia, Navidad)
  Errores estándar agrupados por mes-año (correlación entre ciudades el mismo mes).
Modelo solo Barranquilla: errores HAC de 12 rezagos con corrección de muestra pequeña (clase HAC).

Muestras:
  A. EMCM 2014-01..2019-12, 5 ciudades (Barranquilla, Bogotá, Medellín, Cali, Bucaramanga)
  B. EMC 2020-01..2026-09, 5 departamentos con su capital (Atlántico, Bogotá, Antioquia, Valle, Santander);
     principal sin pandemia (2020-03..2021-12 excluidos), robustez con ella.
Variantes: interacción z x Barranquilla/Atlántico; meses secos (z < -1) y muy lluviosos (z > 1) por separado;
días con >= 30 mm; grupos de actividad (EMC); personal ocupado; placebo con la lluvia del mes siguiente.
"""
import pathlib

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats

ROOT = pathlib.Path(__file__).resolve().parents[1]
RES = ROOT / "results"

lluvia = pd.read_csv(ROOT / "data/processed/lluvia_mensual.csv")
lluvia["mes"] = pd.PeriodIndex(lluvia["mes"], freq="M")
lluvia = lluvia.sort_values(["ciudad", "mes"])
g = lluvia.groupby("ciudad")
lluvia["z_l12"] = g["z"].shift(12)
lluvia["z_f1"] = g["z"].shift(-1)  # placebo: lluvia del mes siguiente
lluvia["z_l1"] = g["z"].shift(1)
# normal de días >= 30 mm: media 1991-2020 de ese mes calendario y ciudad (misma base que z)
_d30_normal = (lluvia[lluvia["mes"].dt.year.between(1991, 2020)].groupby(["ciudad", "mes_num"])["dias_30mm"]
               .mean().rename("d30_normal"))
lluvia = lluvia.join(_d30_normal, on=["ciudad", "mes_num"])
lluvia["d30_anom"] = lluvia["dias_30mm"] - lluvia["d30_normal"]
g = lluvia.groupby("ciudad")
lluvia["d30_anom_l12"] = g["d30_anom"].shift(12)
lluvia["seco"] = (lluvia["z"] < -1).astype(int)
lluvia["humedo"] = (lluvia["z"] > 1).astype(int)
lluvia["seco_l12"] = g["seco"].shift(12)
lluvia["humedo_l12"] = g["humedo"].shift(12)

com = pd.read_csv(ROOT / "data/processed/emc_ciudades.csv")
com["ciudad"] = com["ciudad"].str.normalize("NFC")
com["mes"] = pd.PeriodIndex(com["fecha"], freq="M")

MAPA = {  # serie de comercio -> ciudad de la lluvia
    "Barranquilla": "Barranquilla", "Bogotá D.C.": "Bogota", "Medellín": "Medellin", "Cali": "Cali",
    "Bucaramanga": "Bucaramanga", "Atlántico": "Barranquilla", "Antioquia": "Medellin",
    "Valle del Cauca": "Cali", "Santander": "Bucaramanga",
}


def panel_emcm(variable="ventas_reales_var_anual", actividad="total_45_47"):
    d = com[(com.encuesta == "EMCM") & (com.variable == variable) & (com.actividad == actividad)].copy()
    d["g"] = d["valor"]
    return d[["ciudad", "mes", "g"]]


def panel_emc(variable="ventas_reales_idx", actividad="total_45_47"):
    d = com[(com.encuesta == "EMC") & (com.variable == variable) & (com.actividad == actividad)
            & com.ciudad.isin(MAPA)].copy().sort_values(["ciudad", "mes"])
    d["g"] = 100 * (d["valor"] / d.groupby("ciudad")["valor"].shift(12) - 1)
    return d.dropna(subset=["g"])[["ciudad", "mes", "g"]]


def unir(d):
    d = d.copy()
    d["ciudad_lluvia"] = d["ciudad"].map(MAPA)
    d = d.merge(lluvia, left_on=["ciudad_lluvia", "mes"], right_on=["ciudad", "mes"], suffixes=("", "_ll"))
    d["bq"] = (d["ciudad_lluvia"] == "Barranquilla").astype(int)
    d["t"] = d["mes"].astype(str)
    return d


def ajustar(d, formula, nombre, muestra, termino="z"):
    d = d.dropna(subset=[c for c in ["g", "z", "z_l12", "z_f1", "d30_anom", "d30_anom_l12", "seco_l12"]
                         if c in formula])
    m = smf.ols(formula, data=d).fit(cov_type="cluster", cov_kwds={"groups": pd.factorize(d["t"])[0]})
    filas = []
    for term in [x for x in m.params.index if x.split("[")[0] in termino.split("|") or x in termino.split("|")]:
        ci = m.conf_int().loc[term]
        filas.append({"modelo": nombre, "muestra": muestra, "termino": term, "coef": m.params[term],
                      "ee": m.bse[term], "ic95_inf": ci[0], "ic95_sup": ci[1], "p": m.pvalues[term],
                      "n": int(m.nobs), "unidades": d["ciudad"].nunique(),
                      "desde": str(d["mes"].min()), "hasta": str(d["mes"].max())})
    return filas


class HAC:
    """OLS de una sola serie mensual con errores HAC (Newey-West, núcleo de Bartlett, `maxlags` rezagos).

    - Corrección de muestra pequeña n/(n-k) e inferencia t con n-k grados de libertad.
    - Los rezagos se cuentan en meses de calendario: si faltan meses (pandemia excluida, años quitados,
      solo una temporada), los meses separados por el hueco no se tratan como contiguos.
    Con una serie sin huecos coincide con statsmodels cov_type="HAC", use_correction=True, use_t=True.
    """

    def __init__(self, formula, data, maxlags=12):
        m = smf.ols(formula, data=data).fit()
        X, u = m.model.exog, m.resid.values
        mes = data.loc[m.resid.index, "mes"]
        pos = (mes.dt.year * 12 + mes.dt.month).values
        pos = pos - pos.min()
        assert len(np.unique(pos)) == len(pos), "un mes repetido: HAC es para una sola serie"
        S = np.zeros((pos.max() + 1, X.shape[1]))
        S[pos] = X * u[:, None]
        omega = S.T @ S
        for lag in range(1, maxlags + 1):
            w = 1 - lag / (maxlags + 1)
            g = S[lag:].T @ S[:-lag]
            omega += w * (g + g.T)
        n, k = X.shape[0], np.linalg.matrix_rank(X)
        binv = np.linalg.pinv(X.T @ X)
        V = binv @ omega @ binv * n / (n - k)
        self.model, self.nobs, self.df_resid = m.model, n, n - k
        self.params = m.params
        self.bse = pd.Series(np.sqrt(np.diag(V)), index=m.params.index)
        self.tvalues = self.params / self.bse
        self.pvalues = pd.Series(2 * stats.t.sf(np.abs(self.tvalues), n - k), index=m.params.index)
        q = stats.t.ppf(0.975, n - k)
        self._ci = pd.DataFrame({0: self.params - q * self.bse, 1: self.params + q * self.bse})

    def conf_int(self):
        return self._ci


def solo_bq(d):
    """Serie de Barranquilla/Atlántico con el promedio de las otras unidades como control de choques comunes."""
    bq = d[d.bq == 1].copy()
    otros = d[d.bq == 0].groupby("mes")["g"].mean().rename("g_otros")
    bq = bq.merge(otros, on="mes")
    bq["mes_num"] = bq["mes"].dt.month
    return bq.dropna(subset=["z", "z_l12"]).reset_index(drop=True)


F_BQ = "g ~ z + z_l12 + g_otros + C(mes_num)"
BASE = "g ~ z + z_l12 + C(ciudad) + C(t)"
filas = []
pand = (lambda d: d[~d["mes"].between(pd.Period("2020-03", "M"), pd.Period("2021-12", "M"))])

A = unir(panel_emcm())
B_all = unir(panel_emc())
B = pand(B_all)
for nombre, d, mu in [("A_ciudades_2014_2019", A, "EMCM ciudades"),
                      ("B_departamentos_sin_pandemia", B, "EMC departamentos"),
                      ("B_departamentos_con_pandemia", B_all, "EMC departamentos")]:
    filas += ajustar(d, BASE, nombre + "|principal", mu, "z|z_l12")
    filas += ajustar(d, "g ~ z + z:bq + z_l12 + z_l12:bq + C(ciudad) + C(t)", nombre + "|interaccion_bq", mu,
                     "z|z:bq")
    filas += ajustar(d, "g ~ seco + humedo + seco_l12 + humedo_l12 + C(ciudad) + C(t)", nombre + "|seco_humedo",
                     mu, "seco|humedo")
    filas += ajustar(d, "g ~ d30_anom + d30_anom_l12 + C(ciudad) + C(t)", nombre + "|dias_30mm", mu, "d30_anom")
    filas += ajustar(d, "g ~ z + z_l12 + z_f1 + C(ciudad) + C(t)", nombre + "|placebo_mes_siguiente", mu,
                     "z|z_f1")
    filas += ajustar(d, "g ~ z + z_l1 + z_l12 + C(ciudad) + C(t)", nombre + "|rezago_1_mes", mu, "z|z_l1")
    # solo Barranquilla/Atlántico, con el promedio de las otras como control de choques comunes
    bq = solo_bq(d)
    m = HAC(F_BQ, bq)
    for term in ["z", "z_l12"]:
        ci = m.conf_int().loc[term]
        filas.append({"modelo": nombre + "|solo_barranquilla_HAC", "muestra": mu, "termino": term,
                      "coef": m.params[term], "ee": m.bse[term], "ic95_inf": ci[0], "ic95_sup": ci[1],
                      "p": m.pvalues[term], "n": int(m.nobs), "unidades": 1,
                      "desde": str(bq["mes"].min()), "hasta": str(bq["mes"].max())})

# Variantes por variable/actividad (solo especificación principal)
for act in ["div47", "div45"]:
    filas += ajustar(unir(panel_emcm(actividad=act)), BASE, f"A_{act}|principal", "EMCM ciudades", "z")
filas += ajustar(unir(panel_emcm("personal_ocupado_var_anual")), BASE, "A_personal|principal", "EMCM ciudades", "z")
for act in ["alimentos_no_especializados_471_472", "vestuario_calzado_4771_4772", "hogar_informatica_474_475",
            "farmacia_tocador_4773", "cultura_entretenimiento_476_4774", "veh_nuevos_4511",
            "autopartes_motos_4530_4541"]:
    d = pand(unir(panel_emc(actividad=act)))
    filas += ajustar(d, BASE, f"B_{act}|principal", "EMC departamentos", "z")
    filas += ajustar(d, "g ~ z + z:bq + z_l12 + z_l12:bq + C(ciudad) + C(t)", f"B_{act}|interaccion_bq",
                     "EMC departamentos", "z:bq")
filas += ajustar(pand(unir(panel_emc("personal_ocupado_idx"))), BASE, "B_personal|principal",
                 "EMC departamentos", "z")

r = pd.DataFrame(filas)
r[["coef", "ee", "ic95_inf", "ic95_sup"]] = r[["coef", "ee", "ic95_inf", "ic95_sup"]].round(3)
r["p"] = r["p"].round(3)
r.to_csv(RES / "mensual_coeficientes.csv", index=False)
pd.set_option("display.width", 250)
pd.set_option("display.max_rows", 200)
print(r.drop(columns=["muestra"]).to_string(index=False))

# Descriptivo: tamaño típico de la variación anual y de la anomalía, para leer los coeficientes
desc = []
for nombre, d in [("A", A), ("B", B)]:
    for c, s in d.groupby("ciudad"):
        desc.append({"panel": nombre, "ciudad": c, "meses": len(s), "g_media": s["g"].mean(),
                     "g_sd": s["g"].std(), "corr_g_z": s["g"].corr(s["z"])})
pd.DataFrame(desc).round(2).to_csv(RES / "mensual_descriptivo.csv", index=False)
print(pd.DataFrame(desc).round(2).to_string(index=False))
