"""Pruebas de solidez del análisis mensual (src/analisis_mensual.py).

1. Corrección por pruebas múltiples (Benjamini-Hochberg) sobre todos los coeficientes estimados.
2. Inferencia por permutación (1.999 repeticiones): se reemplaza la lluvia de cada ciudad por la de otro año
   completo (mismo mes del año, así se conserva la estacionalidad) y se vuelve a estimar. Si el coeficiente real no se distingue de esa
   distribución, no hay efecto de la lluvia.
3. Quitar una ciudad a la vez (señal en comercio minorista sin vehículos, div47).
4. Efecto mínimo detectable (80 % de potencia, 5 %) de la especificación principal.
5. Escala anual: crecimiento de cada ciudad respecto al promedio de las demás frente a la lluvia del año.
"""
import pathlib
import sys

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from statsmodels.stats.multitest import multipletests

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import analisis_mensual as am  # noqa: E402  (vuelve a correr la tabla principal)

RES = am.RES
rng = np.random.default_rng(20261208)

# 1. Pruebas múltiples ------------------------------------------------------------------
r = pd.read_csv(RES / "mensual_coeficientes.csv")
principales = r[~r["termino"].isin(["z_l12", "z_f1", "z_l1"])].copy()  # efectos de interés
principales["q_BH"] = multipletests(principales["p"], method="fdr_bh")[1].round(3)
principales.to_csv(RES / "mensual_coeficientes_qBH.csv", index=False)
print("Coeficientes de interés:", len(principales), "| p<0.05:", (principales.p < 0.05).sum(),
      "| q_BH<0.10:", (principales.q_BH < 0.10).sum())
print(principales.sort_values("p").head(8)[["modelo", "termino", "coef", "p", "q_BH"]].to_string(index=False))


# 2. Permutación de años ----------------------------------------------------------------
def permutar(d_com, n=1999, formula=am.BASE, term="z", solo_bq=False):
    """Asigna a cada ciudad la lluvia de otros años (mismo mes del año), por bloques de año.

    Para cada ciudad, cada año que la muestra usa (incluido el año anterior, para z_{t-12}) se reemplaza por
    un año distinto, sacado sin reposición de los años con los 12 meses completos (1991-2025; 2026 termina en
    septiembre). Así ninguna extracción produce valores faltantes ni cambia la muestra.
    p = (1 + #{|b*| >= |b|}) / (1 + n).
    """
    ll = am.lluvia[["ciudad", "mes", "z"]].copy()
    ll["anio"], ll["m"] = ll["mes"].dt.year, ll["mes"].dt.month
    completos = ll.groupby("anio")["m"].nunique()
    pool = np.array(sorted(completos[completos == 12].index))
    tabla = ll.set_index(["ciudad", "anio", "m"])["z"].to_dict()
    # muestra y matriz de diseño fijas; en cada extracción solo cambian las columnas z y z_l12
    base = am.solo_bq(d_com) if solo_bq else d_com.dropna(subset=["g", "z", "z_l12"]).reset_index(drop=True)
    f = am.F_BQ if solo_bq else formula
    mod = smf.ols(f, data=base)
    assert mod.exog.shape[0] == len(base)
    cols = mod.exog_names
    jz, jl, jt = cols.index("z"), cols.index("z_l12"), cols.index(term)
    X, y = mod.exog.copy(), mod.endog

    def b(Xm):
        return np.linalg.lstsq(Xm, y, rcond=None)[0][jt]

    real = b(X)
    ciudades = base["ciudad_lluvia"].values
    a, m = base["mes"].dt.year.values, base["mes"].dt.month.values
    dominio = sorted(set(a) | set(a - 1))
    dist = np.empty(n)
    for i in range(n):
        mapa = {c: dict(zip(dominio, rng.choice(pool, size=len(dominio), replace=False)))
                for c in np.unique(ciudades)}
        X[:, jz] = [tabla[(c, mapa[c][x], mm)] for c, x, mm in zip(ciudades, a, m)]
        X[:, jl] = [tabla[(c, mapa[c][x - 1], mm)] for c, x, mm in zip(ciudades, a, m)]
        dist[i] = b(X)
    assert np.isfinite(dist).all()
    return real, dist, float((1 + np.sum(np.abs(dist) >= abs(real))) / (1 + n))


casos = {
    "A total, 5 ciudades": (am.A, False),
    "A total, solo Barranquilla": (am.A, True),
    "A div47 (sin vehículos), 5 ciudades": (am.unir(am.panel_emcm(actividad="div47")), False),
    "A div47, solo Barranquilla": (am.unir(am.panel_emcm(actividad="div47")), True),
    "B total sin pandemia, 5 dptos": (am.B, False),
    "B total sin pandemia, solo Atlántico": (am.B, True),
}
N_PERM = 1999
perm_rows = []
for nombre, (d, solo) in casos.items():
    real, dist, p = permutar(d, n=N_PERM, solo_bq=solo)
    perm_rows.append({"caso": nombre, "coef_real": round(real, 3), "p_permutacion": round(p, 4), "n_perm": N_PERM,
                      "perm_p2.5": round(np.percentile(dist, 2.5), 3), "perm_p97.5": round(np.percentile(dist, 97.5), 3)})
    print(perm_rows[-1])
pd.DataFrame(perm_rows).to_csv(RES / "mensual_permutacion.csv", index=False)

# 3. Quitar una ciudad (div47) ------------------------------------------------------------
d47 = am.unir(am.panel_emcm(actividad="div47"))
loo = []
for c in d47["ciudad"].unique():
    s = d47[d47.ciudad != c]
    m = smf.ols(am.BASE, data=s.dropna(subset=["z", "z_l12"])).fit(
        cov_type="cluster", cov_kwds={"groups": pd.factorize(s.dropna(subset=["z", "z_l12"])["t"])[0]})
    loo.append({"sin": c, "coef_z": round(m.params["z"], 3), "p": round(m.pvalues["z"], 3)})
print(pd.DataFrame(loo).to_string(index=False))
pd.DataFrame(loo).to_csv(RES / "mensual_div47_sin_una_ciudad.csv", index=False)

# 4. Efecto mínimo detectable --------------------------------------------------------------
mde = r[r["modelo"].str.endswith("|principal") & (r["termino"] == "z")][["modelo", "ee", "n"]].copy()
mde["mde_pp_por_1sd"] = (2.8 * mde["ee"]).round(2)
mde.to_csv(RES / "mensual_mde.csv", index=False)
print(mde.to_string(index=False))

# 5. Escala anual -----------------------------------------------------------------------
anual_rows = []
for nombre, d in [("A 2014-2019", am.A), ("B 2022-2025", am.B[am.B["mes"].dt.year.between(2022, 2025)])]:
    d = d.copy()
    d["anio"] = d["mes"].dt.year
    ll = am.lluvia.copy()
    ll["anio"] = ll["mes"].dt.year
    lla = ll.groupby(["ciudad", "anio"])["mm"].sum().reset_index()
    norm = lla[lla.anio.between(1991, 2020)].groupby("ciudad")["mm"].agg(["mean", "std"])
    lla = lla.join(norm, on="ciudad")
    lla["z_anual"] = (lla["mm"] - lla["mean"]) / lla["std"]
    ga = d.groupby(["ciudad", "ciudad_lluvia", "anio"])["g"].mean().reset_index()
    ga["g_rel"] = ga["g"] - ga.groupby("anio")["g"].transform("mean")
    ga = ga.merge(lla[["ciudad", "anio", "z_anual"]], left_on=["ciudad_lluvia", "anio"], right_on=["ciudad", "anio"],
                  suffixes=("", "_ll"))
    m = smf.ols("g_rel ~ z_anual", data=ga).fit(cov_type="HC1")
    bq = ga[ga.ciudad_lluvia == "Barranquilla"][["anio", "g", "g_rel", "z_anual"]].round(2)
    print(nombre, "pendiente anual:", round(m.params["z_anual"], 2), "p", round(m.pvalues["z_anual"], 3), "n", int(m.nobs))
    print(bq.to_string(index=False))
    anual_rows.append({"panel": nombre, "pendiente_pp_por_1sd": round(m.params["z_anual"], 3),
                       "ee": round(m.bse["z_anual"], 3), "p": round(m.pvalues["z_anual"], 3), "n": int(m.nobs)})
    bq.assign(panel=nombre).to_csv(RES / f"mensual_anual_barranquilla_{nombre[0]}.csv", index=False)
pd.DataFrame(anual_rows).to_csv(RES / "mensual_anual.csv", index=False)
