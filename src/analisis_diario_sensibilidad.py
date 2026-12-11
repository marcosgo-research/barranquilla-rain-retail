"""Sensibilidad posterior (pedida por la revisión) del análisis diario. No cambia el modelo principal.

1. Aguacero aislado: lluvia fuerte en t sin lluvia de ninguna intensidad en t-1 (incluida la
   noche de 18:00 a 23:59).
2. Episodios: rachas de días seguidos con lluvia que contienen al menos un día de lluvia fuerte;
   primer día frente a días siguientes.
3. Multiplicidad: q de Benjamini-Hochberg y p de Holm para la familia de efectos del mismo día.
4. Recuperación: acumulado +1 a +7 en la escala "0 = persistencia total, 1 = recuperación total".

Uso: uv run --locked python src/analisis_diario_sensibilidad.py
(requiere haber corrido antes src/analisis_diario.py)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats
from statsmodels.stats.multitest import multipletests

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analisis_diario import (HAC, RES, Z, ajustar, armar, cargar, festivos,  # noqa: E402
                             resumen)

Y = "retail_recreation"


def fila(etq, term, est, se, n, extra=None):
    return {**etq, "termino": term, "coef": est, "ee": se, "ic95_inf": est - Z * se,
            "ic95_sup": est + Z * se, "p": 2 * stats.norm.sf(abs(est / se)) if se > 0 else np.nan,
            "n": n, **(extra or {})}


# ------------------------------------------------------------------ 1. aguacero aislado
def aguacero_aislado(mov, met):
    m = met[met.ciudad == "Barranquilla"].sort_values("fecha").set_index("fecha").copy()
    previo_lluvia = m["llovio"].shift(1, freq="D").reindex(m.index)
    previo_noche = m["lluvia_noche"].shift(1, freq="D").reindex(m.index)
    previo_seco = (previo_lluvia == 0) & (previo_noche == 0)
    falta = m["lluvia_fuerte"].isna() | previo_lluvia.isna()
    m["fuerte_aislada"] = (m["lluvia_fuerte"] == 1) & previo_seco
    m["fuerte_no_aislada"] = (m["lluvia_fuerte"] == 1) & ~previo_seco
    for c in ["fuerte_aislada", "fuerte_no_aislada"]:
        m[c] = m[c].astype(float).where(~falta)
    met2 = pd.concat([met[met.ciudad != "Barranquilla"], m.reset_index()], ignore_index=True)

    filas = []
    # (a) Como lo pide la revisión: se cambia el indicador; los días fuertes no aislados quedan
    #     en el grupo de comparación.
    d = armar(mov, met2, "Barranquilla", "Barranquilla", "fuerte_aislada")
    mod, hv, dd = ajustar(d, Y)
    etq = {"analisis": "1_aguacero_aislado", "variante": "a_solo_aislada", "region": "Barranquilla",
           "resultado": Y, "lluvia": "fuerte_aislada", "muestra": "principal", "ef_tiempo": "semana"}
    filas += [{**r, "analisis": etq["analisis"], "variante": etq["variante"]}
              for r in resumen(mod, hv, dd, {k: etq[k] for k in
                                             ["region", "resultado", "lluvia", "muestra", "ef_tiempo"]})]
    # (b) Igual, pero los días fuertes no aislados (con sus rezagos y adelantos) entran como
    #     controles para que no contaminen el grupo de comparación.
    r2 = met2[met2.ciudad == "Barranquilla"].set_index("fecha")["fuerte_no_aislada"]
    d2 = d.copy()
    d2["ctl_N_0"] = r2.reindex(d2.index)
    for k in range(1, 8):
        d2[f"ctl_N_m{k}"] = r2.shift(k, freq="D").reindex(d2.index)
    for k in range(1, 4):
        d2[f"ctl_N_p{k}"] = r2.shift(-k, freq="D").reindex(d2.index)
    mod, hv, dd = ajustar(d2, Y)
    etq2 = {**etq, "variante": "b_aislada_con_no_aislada_controlada"}
    filas += [{**r, "analisis": etq2["analisis"], "variante": etq2["variante"]}
              for r in resumen(mod, hv, dd, {k: etq2[k] for k in
                                             ["region", "resultado", "lluvia", "muestra", "ef_tiempo"]})]
    # efecto del día de lluvia no aislada (control) para comparar
    b, V = mod.params, mod.cov_params()
    filas.append({**fila({k: etq2[k] for k in ["analisis", "variante", "region", "resultado"]},
                         "N_0_no_aislada", b["ctl_N_0"], np.sqrt(V.loc["ctl_N_0", "ctl_N_0"]),
                         int(mod.nobs)), "lluvia": "fuerte_no_aislada",
                  "dias_H": int(dd["ctl_N_0"].sum())})
    w = pd.Series(0.0, index=b.index)
    w[["ctl_N_p1", "ctl_N_p2", "ctl_N_p3"]] = 1
    filas.append({**fila({k: etq2[k] for k in ["analisis", "variante", "region", "resultado"]},
                         "N_adelantos_1a3_no_aislada", float(w @ b), float(np.sqrt(w @ V @ w)),
                         int(mod.nobs)), "lluvia": "fuerte_no_aislada"})
    filas.append({**fila({k: etq2[k] for k in ["analisis", "variante", "region", "resultado"]},
                         "N_p1_no_aislada", b["ctl_N_p1"], np.sqrt(V.loc["ctl_N_p1", "ctl_N_p1"]),
                         int(mod.nobs)), "lluvia": "fuerte_no_aislada"})
    return filas


# ------------------------------------------------------------------ 2. episodios
def episodios(mov, met):
    m = met[met.ciudad == "Barranquilla"].sort_values("fecha").set_index("fecha")
    m = m.reindex(pd.date_range(m.index.min(), m.index.max(), freq="D"))
    llov = m["llovio"]
    # Racha: días seguidos con lluvia (un día sin cobertura corta la racha y queda vacío)
    corte = (llov != 1)
    rid = corte.cumsum()
    en_racha = llov == 1
    tiene_fuerte = m["lluvia_fuerte"].eq(1).groupby(rid).transform("any")
    ep = en_racha & tiene_fuerte
    nuevo = ep & ~ep.shift(1, fill_value=False)
    pos = ep.astype(int).groupby(rid).cumsum().where(ep, 0)
    largo = ep.astype(int).groupby(rid).transform("sum").where(ep, 0)
    fin = ep & ~ep.shift(-1, fill_value=False)
    v = pd.DataFrame(index=m.index)
    v["E_primero"] = nuevo.astype(float)
    v["E_siguientes"] = (ep & ~nuevo).astype(float)
    v["E_primero_fuerte"] = (nuevo & m["lluvia_fuerte"].eq(1)).astype(float)
    v["E_primero_no_fuerte"] = (nuevo & ~m["lluvia_fuerte"].eq(1)).astype(float)
    v["E_sig_fuerte"] = (ep & ~nuevo & m["lluvia_fuerte"].eq(1)).astype(float)
    v["E_sig_no_fuerte"] = (ep & ~nuevo & ~m["lluvia_fuerte"].eq(1)).astype(float)
    v["E_vispera"] = nuevo.shift(-1, fill_value=False).astype(float)
    for k in range(1, 4):
        v[f"E_post{k}"] = (fin.shift(k, fill_value=False) & ~ep).astype(float)
    # Lluvia sin fuerte fuera de episodio (rachas sin ningún día fuerte), como control
    v["lluvia_fuera_episodio"] = (en_racha & ~tiene_fuerte).astype(float)
    sin_dato = m["llovio"].isna() | m["lluvia_fuerte"].isna()
    v = v.where(~sin_dato)
    info = {"episodios": int(nuevo.sum()), "dias_en_episodio": int(ep.sum()),
            "largo_mediano": float(largo[nuevo].median()), "largo_medio": float(largo[nuevo].mean()),
            "episodios_de_1_dia": int((largo[nuevo] == 1).sum())}

    y = mov[mov.region == "Barranquilla"].set_index("fecha").sort_index()
    d = y.join(v, how="left")
    d["festivo"] = festivos(d.index.to_series(), "Barranquilla").values
    d["dow"] = d.index.day_of_week
    d["semana"] = d.index.to_period("W-SUN").astype(str)

    filas = []
    for variante, regs in [
        ("a_primero_vs_siguientes", ["E_primero", "E_siguientes", "E_vispera", "E_post1", "E_post2",
                                     "E_post3", "lluvia_fuera_episodio"]),
        ("b_por_intensidad_del_dia", ["E_primero_fuerte", "E_primero_no_fuerte", "E_sig_fuerte",
                                      "E_sig_no_fuerte", "E_vispera", "E_post1", "E_post2", "E_post3",
                                      "lluvia_fuera_episodio"]),
    ]:
        dd = d.dropna(subset=[Y] + regs)
        X = pd.concat([dd[regs + ["festivo"]],
                       pd.get_dummies(dd["dow"], prefix="dow", drop_first=True, dtype=float),
                       pd.get_dummies(dd["semana"], prefix="ef", drop_first=True, dtype=float)], axis=1)
        mod = sm.OLS(dd[Y].astype(float), sm.add_constant(X)).fit(cov_type="HAC",
                                                                   cov_kwds={"maxlags": HAC})
        b, V = mod.params, mod.cov_params()
        etq = {"analisis": "2_episodios", "variante": variante, "region": "Barranquilla", "resultado": Y}
        for r in regs:
            filas.append(fila(etq, r, b[r], np.sqrt(V.loc[r, r]), int(mod.nobs),
                              {"dias_H": int(dd[r].sum()), **info}))
        pares = [("E_primero", "E_siguientes")] if variante.startswith("a") else \
            [("E_primero_fuerte", "E_sig_fuerte")]
        for a, c in pares:
            w = pd.Series(0.0, index=b.index)
            w[a], w[c] = 1, -1
            filas.append(fila(etq, f"dif_{a}_menos_{c}", float(w @ b), float(np.sqrt(w @ V @ w)),
                              int(mod.nobs)))
    return filas


# ------------------------------------------------------------------ 4. recuperación
def recuperacion(mov, met):
    filas = []
    for variante, kw in [("principal", {}), ("ef_mes", {"ef": "mes"}),
                         ("sin_2020", {"desde": "2021-01-01"})]:
        d = armar(mov, met, "Barranquilla", "Barranquilla", "lluvia_fuerte", kw.get("desde"))
        mod, hv, dd = ajustar(d, Y, kw.get("ef", "semana"))
        b, V = mod.params, mod.cov_params()
        post = [f"H_m{k}" for k in range(1, 8)]
        w1 = pd.Series(0.0, index=b.index)
        w1[post] = 1
        w0 = pd.Series(0.0, index=b.index)
        w0["H_0"] = 1
        beta, a17 = float(w0 @ b), float(w1 @ b)
        v_b, v_a, c_ab = float(w0 @ V @ w0), float(w1 @ V @ w1), float(w0 @ V @ w1)
        # Fracción recuperada r = acum_1a7 / (−β): 0 = persistencia total, 1 = recuperación total
        r = a17 / -beta
        g = np.array([1 / -beta, a17 / beta**2])  # derivadas respecto a (acum_1a7, β)
        se_r = float(np.sqrt(g @ np.array([[v_a, c_ab], [c_ab, v_b]]) @ g))
        # IC de Fieller para la razón (más fiable que el delta si β es impreciso)
        f_inf, f_sup = fieller(a17, -beta, v_a, v_b, -c_ab)
        etq = {"analisis": "4_recuperacion", "variante": variante, "region": "Barranquilla", "resultado": Y}
        n = int(mod.nobs)
        filas.append(fila(etq, "beta_H_0", beta, np.sqrt(v_b), n))
        filas.append(fila(etq, "acum_1a7", a17, np.sqrt(v_a), n,
                          {"prueba": "H0: acum_1a7 = 0 (persistencia total, sin recuperación)"}))
        se_sum = np.sqrt(v_a + v_b + 2 * c_ab)
        filas.append(fila(etq, "acum_1a7_mas_beta", a17 + beta, se_sum, n,
                          {"prueba": "H0: acum_1a7 = -beta (recuperación total; equivale a acum_0a7 = 0)"}))
        filas.append(fila(etq, "fraccion_recuperada", r, se_r, n,
                          {"prueba": "r = acum_1a7/(-beta); IC delta en ic95_*, IC Fieller en fieller_*",
                           "fieller_inf": f_inf, "fieller_sup": f_sup}))
    return filas


def fieller(a, b, va, vb, cab, z=Z):
    """IC de Fieller para a/b."""
    A = b**2 - z**2 * vb
    B = -2 * (a * b - z**2 * cab)
    C = a**2 - z**2 * va
    disc = B**2 - 4 * A * C
    if A <= 0 or disc < 0:
        return -np.inf, np.inf
    r1, r2 = (-B - np.sqrt(disc)) / (2 * A), (-B + np.sqrt(disc)) / (2 * A)
    return float(min(r1, r2)), float(max(r1, r2))


# ------------------------------------------------------------------ 3. multiplicidad
def multiplicidad():
    t = pd.read_csv(RES / "diario_coeficientes.csv")
    h = t[t.termino == "H_0"]

    def toma(muestra, resultado, lluvia, region="Barranquilla", est="Barranquilla"):
        q = h[(h.muestra == muestra) & (h.resultado == resultado) & (h.lluvia == lluvia)
              & (h.region == region) & (h.estacion_metar == est)]
        assert len(q) == 1, (muestra, resultado, lluvia, region)
        return q.iloc[0]

    fam = [
        ("Comercio y recreación (principal)", toma("principal", Y, "lluvia_fuerte")),
        ("Comercio y recreación, sin 2020", toma("sin_2020", Y, "lluvia_fuerte")),
        ("Comercio y recreación, lluvia intensa", toma("intensidad", Y, "lluvia_intensa")),
        ("Comercio y recreación, por hora de lluvia", toma("intensidad", Y, "horas_lluvia")),
        ("Supermercados y farmacias", toma("principal", "grocery_pharmacy", "lluvia_fuerte")),
        ("Estaciones de transporte", toma("principal", "transit_stations", "lluvia_fuerte")),
        ("Parques", toma("principal", "parks", "lluvia_fuerte")),
        ("Lugares de trabajo", toma("principal", "workplaces", "lluvia_fuerte")),
        ("Residencial", toma("principal", "residential", "lluvia_fuerte")),
        ("Soledad, comercio y recreación", toma("otra_region", Y, "lluvia_fuerte", "Soledad")),
        ("Atlántico, comercio y recreación", toma("otra_region", Y, "lluvia_fuerte", "Atlántico")),
    ]
    filas = [{"hipotesis": n, "tipo": "efecto_mismo_dia", "coef": r.coef, "ic95_inf": r.ic95_inf,
              "ic95_sup": r.ic95_sup, "p": r.p, "n": r.n} for n, r in fam]
    c = pd.read_csv(RES / "diario_comparacion_ciudades.csv")
    c = c[(c.resultado == Y) & (c.lluvia == "lluvia_fuerte")]
    comps = [("Bogotá D.C.", "ciudades", "Bogotá D.C."), ("Medellín", "ciudades_medellin_skrg", "Medellín (Rionegro)"),
             ("Cali", "ciudades", "Cali"), ("Bucaramanga", "ciudades", "Bucaramanga")]
    for ciudad, mu, est in comps:
        r = c[(c.muestra == mu) & (c.ciudad == ciudad) & (c.estacion_metar == est)].iloc[0]
        filas.append({"hipotesis": f"Barranquilla menos {ciudad}" + (" (lluvia de Rionegro)" if mu.endswith("skrg") else ""),
                      "tipo": "diferencia_ciudades", "coef": r.dif, "ic95_inf": r.ic95_inf,
                      "ic95_sup": r.ic95_sup, "p": r.p, "n": r.n_ciudad})
    f = pd.DataFrame(filas)
    f["q_bh"] = multipletests(f.p, method="fdr_bh")[1]
    f["p_holm"] = multipletests(f.p, method="holm")[1]
    f["familia_m"] = len(f)
    return f


def main():
    mov, met = cargar()
    filas = aguacero_aislado(mov, met) + episodios(mov, met) + recuperacion(mov, met)
    s = pd.DataFrame(filas)
    cols = ["analisis", "variante", "region", "resultado", "lluvia", "termino", "coef", "ee",
            "ic95_inf", "ic95_sup", "p", "n", "dias_H"]
    s = s[cols + [c for c in s.columns if c not in cols]]
    s.to_csv(RES / "diario_sensibilidad.csv", index=False)
    mt = multiplicidad()
    mt.to_csv(RES / "diario_multiplicidad.csv", index=False)
    with pd.option_context("display.width", 250, "display.max_columns", 20, "display.max_rows", 200):
        print(s[cols + [c for c in ["fieller_inf", "fieller_sup", "episodios", "largo_mediano",
                                     "episodios_de_1_dia"] if c in s]].round(3).to_string(index=False))
        print(mt.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
