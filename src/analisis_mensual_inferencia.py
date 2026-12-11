"""Sensibilidad de la inferencia mensual (solicitada por las revisiones, análisis post hoc).

1. Bootstrap salvaje de conglomerados por unidad geográfica (WCR: nula impuesta; 5 conglomerados):
   pesos de Webb (6 puntos, B = 9.999) y enumeración completa de los 2^5 = 32 vectores de Rademacher.
   El t observado y los t* se calculan con la misma fórmula de varianza agrupada (factor G/(G-1)).
2. Errores de Driscoll-Kraay (dependencia entre unidades y en el tiempo; 12 rezagos contados en meses de
   calendario, de modo que el hueco de la pandemia en el panel B no une meses separados).
3. Especificación sin z_{t-12}.
4. Efecto mínimo detectable (80 % de potencia, 5 %: 2,8 x EE) con errores agrupados por mes y Driscoll-Kraay.
5. Anomalías extremas: z acotada a +-3, sin 2026, sin observaciones con |z| > 4.
6. Medidas alternativas de la anomalía: desviación estándar común a todos los meses, porcentaje de la normal
   (meses con normal >= 30 mm) y z solo en mayo-noviembre.
7. Excluir una unidad a la vez (especificación principal, ventas totales).
8. Estadísticas descriptivas de las muestras.
Salidas: results/mensual_inferencia.csv, results/mensual_z_acotada.csv,
results/mensual_anomalia_alternativa.csv, results/mensual_sin_una_unidad.csv, results/descriptivos.csv
"""
import itertools
import pathlib
import sys

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import analisis_mensual as am  # noqa: E402

RES = am.RES
rng = np.random.default_rng(20261208)
WEBB = np.array([-np.sqrt(1.5), -1, -np.sqrt(0.5), np.sqrt(0.5), 1, np.sqrt(1.5)])
B_WEBB = 9999


def prep(d, cols=("g", "z", "z_l12")):
    return d.dropna(subset=list(cols)).reset_index(drop=True)


def t_agrupado(X, XtX_inv, y, codes, G, j):
    """t del coeficiente j con varianza agrupada por unidad, factor G/(G-1) (CR1 sin ajuste (N-1)/(N-K))."""
    beta = XtX_inv @ X.T @ y
    u = y - X @ beta
    meat = np.zeros((X.shape[1], X.shape[1]))
    for g in range(G):
        s = X[codes == g].T @ u[codes == g]
        meat += np.outer(s, s)
    V = XtX_inv @ meat @ XtX_inv * G / (G - 1)
    return beta[j] / np.sqrt(V[j, j])


def wild_cluster(d, formula=am.BASE, term="z"):
    """WCR: re-estima con la nula impuesta (sin `term`) y remuestrea residuos por unidad.

    Devuelve (coef, t observado, p Webb con B_WEBB extracciones, p Rademacher con enumeración completa
    contando |t*| >= |t| y contando |t*| > |t|)."""
    full = smf.ols(formula, data=d).fit()
    X, names = full.model.exog, full.model.exog_names
    j = names.index(term)
    y = full.model.endog
    codes, uniq = pd.factorize(d["ciudad"])
    G = len(uniq)
    XtX_inv = np.linalg.pinv(X.T @ X)
    t_obs = t_agrupado(X, XtX_inv, y, codes, G, j)
    restr = smf.ols(formula.replace(f"{term} + ", ""), data=d).fit()
    fitted, resid = restr.fittedvalues.values, restr.resid.values

    def t_star(w_unidad):
        return t_agrupado(X, XtX_inv, fitted + resid * w_unidad[codes], codes, G, j)

    webb = np.array([t_star(rng.choice(WEBB, size=G)) for _ in range(B_WEBB)])
    p_webb = (1 + np.sum(np.abs(webb) >= abs(t_obs))) / (1 + B_WEBB)
    rad = np.array([t_star(np.array(s)) for s in itertools.product([-1.0, 1.0], repeat=G)])
    # con enumeración completa hay empates exactos (la extracción w = 1 reproduce la muestra y w = -1 su
    # simétrica): p con ">=" (incluye la muestra observada; conservador) y con ">" (estricto)
    p_rad = float(np.mean(np.abs(rad) >= abs(t_obs) * (1 - 1e-9)))
    p_rad_estricto = float(np.mean(np.abs(rad) > abs(t_obs) * (1 + 1e-9)))
    return full.params[term], float(t_obs), float(p_webb), p_rad, p_rad_estricto


def tiempo_calendario(d):
    """Índice de mes de calendario desde 0 (los meses ausentes quedan como huecos)."""
    k = d["mes"].dt.year * 12 + d["mes"].dt.month
    return (k - k.min()).values


def dk(d, formula=am.BASE, term="z"):
    """Driscoll-Kraay vía HAC (Bartlett, 12 rezagos) sobre la suma de puntajes por mes de calendario."""
    m = smf.ols(formula, data=d).fit(cov_type="hac-groupsum",
                                      cov_kwds={"time": tiempo_calendario(d), "maxlags": 12})
    return m.params[term], m.bse[term], m.pvalues[term]


def agrupado_mes(d, formula=am.BASE, term="z"):
    m = smf.ols(formula, data=d).fit(cov_type="cluster", cov_kwds={"groups": pd.factorize(d["t"])[0]})
    return m.params[term], m.bse[term], m.pvalues[term], int(m.nobs)


muestras = {
    "A ciudades 2014-2019, total": prep(am.A),
    "A ciudades 2014-2019, div47": prep(am.unir(am.panel_emcm(actividad="div47"))),
    "B departamentos sin pandemia, total": prep(am.B),
}

if __name__ == "__main__":
    pd.set_option("display.width", 250)
    # 1-4. Inferencia alternativa y efecto mínimo detectable --------------------------------------------
    rows = []
    for nombre, d in muestras.items():
        c, se, p, n = agrupado_mes(d)
        rows.append({"muestra": nombre, "metodo": "principal: errores agrupados por mes", "coef": c, "ee": se,
                     "p": p, "n": n, "mde_2.8ee": 2.8 * se})
        c, t_obs, p_webb, p_rad, p_rad_e = wild_cluster(d)
        rows.append({"muestra": nombre, "metodo": f"bootstrap salvaje por unidad (Webb, WCR, B={B_WEBB})",
                     "coef": c, "ee": np.nan, "p": p_webb, "n": len(d), "t_obs_CR1": t_obs})
        rows.append({"muestra": nombre, "metodo": "bootstrap salvaje por unidad (Rademacher, WCR, 32 enumerados)",
                     "coef": c, "ee": np.nan, "p": p_rad, "n": len(d), "t_obs_CR1": t_obs,
                     "p_estricto": p_rad_e})
        c, se, p = dk(d)
        rows.append({"muestra": nombre, "metodo": "Driscoll-Kraay (12 rezagos)", "coef": c, "ee": se, "p": p,
                     "n": len(d), "mde_2.8ee": 2.8 * se})
        c, se, p, n = agrupado_mes(d, "g ~ z + C(ciudad) + C(t)")
        rows.append({"muestra": nombre, "metodo": "sin z_{t-12}", "coef": c, "ee": se, "p": p, "n": n})
    r = pd.DataFrame(rows)
    num = ["coef", "ee", "p", "mde_2.8ee", "t_obs_CR1", "p_estricto"]
    r[num] = r[num].round(3)
    r.to_csv(RES / "mensual_inferencia.csv", index=False)
    print(r.to_string(index=False))

    # 5. Anomalías extremas ---------------------------------------------------------------------------
    def acotar(d, k=3):
        return d.assign(z=d["z"].clip(-k, k), z_l12=d["z_l12"].clip(-k, k))

    variantes = {
        "como está": lambda d: d,
        "z acotada a +-3 (z y z_t-12)": acotar,
        "sin 2026": lambda d: d[d["mes"].dt.year < 2026],
        "sin |z| > 4 (z o z_t-12)": lambda d: d[(d["z"].abs() <= 4) & (d["z_l12"].abs() <= 4)],
    }
    za = []
    for nombre, d in muestras.items():
        for var, f in variantes.items():
            s = f(d).reset_index(drop=True)
            c, se, p, n = agrupado_mes(s)
            _, se_dk, p_dk = dk(s)
            za.append({"muestra": nombre, "variante": var, "coef": c, "ee_mes": se, "p_mes": p,
                       "mde_mes": 2.8 * se, "ee_dk": se_dk, "p_dk": p_dk, "mde_dk": 2.8 * se_dk, "n": n,
                       "n_abs_z_gt4": int((s["z"].abs() > 4).sum()), "sd_z": s["z"].std()})
    za = pd.DataFrame(za).round(3)
    za.to_csv(RES / "mensual_z_acotada.csv", index=False)
    print(za.to_string(index=False))

    # 6. Medidas alternativas de la anomalía ------------------------------------------------------------
    ll = am.lluvia.copy()
    sd_comun = ll[ll["mes"].dt.year.between(1991, 2020)].groupby("ciudad")["anom_mm"].std().rename("sd_comun")
    ll = ll.join(sd_comun, on="ciudad")
    ll["z_comun"] = ll["anom_mm"] / ll["sd_comun"]
    ll["pct100"] = (ll["anom_mm"] / ll["normal"]).where(ll["normal"] >= 30)  # +1 = el doble de la normal
    ll = ll.sort_values(["ciudad", "mes"])
    for v in ["z_comun", "pct100"]:
        ll[v + "_l12"] = ll.groupby("ciudad")[v].shift(12)
    extra = ll[["ciudad", "mes", "z_comun", "z_comun_l12", "pct100", "pct100_l12"]].rename(
        columns={"ciudad": "ciudad_lluvia"})
    alt = []
    for nombre, d in muestras.items():
        d = d.merge(extra, on=["ciudad_lluvia", "mes"])
        casos = [
            ("z principal (referencia)", "z", d),
            ("anomalía en mm / DE común a los 12 meses (1991-2020)", "z_comun", d),
            ("anomalía en % de la normal /100, meses con normal >= 30 mm", "pct100",
             d.dropna(subset=["pct100", "pct100_l12"])),
            ("z, solo mayo-noviembre", "z", d[d["mes"].dt.month.between(5, 11)]),
        ]
        for etq, v, s in casos:
            s = s.reset_index(drop=True)
            f = f"g ~ {v} + {v}_l12 + C(ciudad) + C(t)" if v != "z" else am.BASE
            c, se, p, n = agrupado_mes(s, f, v)
            _, se_dk, p_dk = dk(s, f, v)
            alt.append({"muestra": nombre, "medida": etq, "variable": v, "coef": c, "ee_mes": se, "p_mes": p,
                        "ee_dk": se_dk, "p_dk": p_dk, "n": n, "sd_variable": s[v].std(),
                        "coef_por_1sd_muestra": c * s[v].std(), "max_abs": s[v].abs().max()})
    alt = pd.DataFrame(alt).round(3)
    alt.to_csv(RES / "mensual_anomalia_alternativa.csv", index=False)
    print(alt.to_string(index=False))

    # 7. Excluir una unidad a la vez --------------------------------------------------------------------
    loo = []
    for nombre, d in [("A total", muestras["A ciudades 2014-2019, total"]),
                      ("B total", muestras["B departamentos sin pandemia, total"])]:
        for c in d["ciudad"].unique():
            s = d[d.ciudad != c]
            m = smf.ols(am.BASE, data=s).fit(cov_type="cluster", cov_kwds={"groups": pd.factorize(s["t"])[0]})
            loo.append({"muestra": nombre, "sin": c, "coef": round(m.params["z"], 3),
                        "p": round(m.pvalues["z"], 3)})
    loo = pd.DataFrame(loo)
    loo.to_csv(RES / "mensual_sin_una_unidad.csv", index=False)
    print(loo.to_string(index=False))

    # 8. Descriptivos -----------------------------------------------------------------------------------
    desc = []
    for nombre, d in [("A: EMCM ciudades 2014-2019", muestras["A ciudades 2014-2019, total"]),
                      ("B: EMC departamentos 2020-2026 sin pandemia", muestras["B departamentos sin pandemia, total"])]:
        for c, s in d.groupby("ciudad"):
            desc.append({"muestra": nombre, "unidad": c, "meses": len(s), "g_media": s["g"].mean(),
                         "g_de": s["g"].std(), "lluvia_mm_media": s["mm"].mean(), "lluvia_mm_de": s["mm"].std(),
                         "z_de": s["z"].std(), "dias_30mm_media": s["dias_30mm"].mean()})
    desc = pd.DataFrame(desc).round(2)
    desc.to_csv(RES / "descriptivos.csv", index=False)
    print(desc.to_string(index=False))
