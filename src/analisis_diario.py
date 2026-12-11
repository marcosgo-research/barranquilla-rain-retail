"""Efecto diario de la lluvia fuerte sobre la movilidad (Google) en Barranquilla y otras ciudades.

Especificación principal (fijada antes de ver resultados):

    y_t = β·H_t + Σ_{k=1..7} γ_k·H_{t-k} + Σ_{k=1..3} δ_k·H_{t+k}
          + EF día de la semana + EF semana (lunes a domingo) + festivo_t + e_t

- y: % de cambio de visitas frente a la línea base de Google (retail_recreation, etc.)
- H: día con lluvia fuerte en el METAR del aeropuerto (+RA, +SHRA, +TSRA o TSRA)
- festivo: festivos nacionales de Colombia (paquete `holidays`) y, en Barranquilla, Soledad
  y Atlántico, los cuatro días de Carnaval (sábado a martes)
- Errores Newey-West (HAC), 7 rezagos
- Efecto acumulado 0..7 = β + Σγ_k (si es ≈ 0, lo perdido se recupera en la semana)
- Adelantos δ_k: placebo (la lluvia de mañana no debería mover la movilidad de hoy)

Uso: uv run --locked python src/analisis_diario.py
"""
from __future__ import annotations

from pathlib import Path

import holidays
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import statsmodels.api as sm  # noqa: E402
from scipy import stats  # noqa: E402  (dependencia de statsmodels)

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
REZAGOS, ADELANTOS, HAC = 7, 3, 7
Z = 1.959964

CARNAVAL = ["2020-02-22", "2020-02-23", "2020-02-24", "2020-02-25",
            "2022-02-26", "2022-02-27", "2022-02-28", "2022-03-01"]
# 2021: Carnaval cancelado por la pandemia
REGION_CARNAVAL = {"Barranquilla", "Soledad", "Atlántico"}

# región de movilidad -> estación METAR (columna `ciudad` de lluvia_metar_diaria.csv)
CIUDADES = {
    "Barranquilla": "Barranquilla",
    "Medellín": "Medellín",
    "Cali": "Cali",
    "Bucaramanga": "Bucaramanga",
    "Bogotá D.C.": "Bogotá D.C.",
}
RESULTADOS = ["retail_recreation", "grocery_pharmacy", "transit_stations", "workplaces",
              "residential", "parks"]
NOMBRE_Y = {
    "retail_recreation": "Comercio y recreación", "grocery_pharmacy": "Supermercados y farmacias",
    "transit_stations": "Estaciones de transporte", "workplaces": "Lugares de trabajo",
    "residential": "Residencial", "parks": "Parques",
}


def cargar() -> tuple[pd.DataFrame, pd.DataFrame]:
    mov = pd.read_csv(ROOT / "data/processed/movilidad_diaria.csv", parse_dates=["fecha"])
    met = pd.read_csv(ROOT / "data/processed/lluvia_metar_diaria.csv", parse_dates=["fecha"])
    # Solo días con cobertura suficiente; el resto queda vacío y se excluye
    for c in ["lluvia_fuerte", "lluvia_intensa", "llovio", "horas_lluvia", "fuerte_diurna",
              "lluvia_noche"]:
        met[c] = met[c].astype(float).where(met["cobertura_ok"])
    return mov, met


def festivos(fechas: pd.Series, region: str) -> pd.Series:
    co = holidays.Colombia(years=[2020, 2021, 2022])
    f = fechas.dt.date.map(lambda d: d in co)
    if region in REGION_CARNAVAL:
        f = f | fechas.isin(pd.to_datetime(CARNAVAL))
    return f.astype(float)


def armar(mov, met, region, estacion, lluvia, desde=None, controles=()):
    y = mov[mov.region == region].set_index("fecha").sort_index()
    r = met[met.ciudad == estacion].set_index("fecha")[lluvia]
    d = y.copy()
    d["H_0"] = r.reindex(d.index)
    for k in range(1, REZAGOS + 1):
        d[f"H_m{k}"] = r.shift(k, freq="D").reindex(d.index)  # lluvia de hace k días
    for k in range(1, ADELANTOS + 1):
        d[f"H_p{k}"] = r.shift(-k, freq="D").reindex(d.index)  # lluvia dentro de k días
    for c in controles:  # controles de lluvia del mismo día (diagnóstico posterior)
        d[f"ctl_{c}"] = met[met.ciudad == estacion].set_index("fecha")[c].reindex(d.index)
    d["festivo"] = festivos(d.index.to_series(), region).values
    d["dow"] = d.index.day_of_week
    d["semana"] = d.index.to_period("W-SUN").astype(str)
    d["mes"] = d.index.to_period("M").astype(str)
    if desde:
        d = d[d.index >= desde]
    return d


def ajustar(d, yvar, ef="semana"):
    hv = ["H_0"] + [f"H_m{k}" for k in range(1, REZAGOS + 1)] + [f"H_p{k}" for k in range(1, ADELANTOS + 1)]
    ctl = [c for c in d.columns if c.startswith("ctl_")]
    d = d.dropna(subset=[yvar] + hv + ctl)
    X = pd.concat([d[hv + ctl + ["festivo"]],
                   pd.get_dummies(d["dow"], prefix="dow", drop_first=True, dtype=float),
                   pd.get_dummies(d[ef], prefix="ef", drop_first=True, dtype=float)], axis=1)
    X = sm.add_constant(X)
    # Las semanas tienen huecos de fechas si faltan días; HAC usa el orden de las filas
    m = sm.OLS(d[yvar].astype(float), X).fit(cov_type="HAC", cov_kwds={"maxlags": HAC})
    return m, hv, d


def resumen(m, hv, d, etiquetas: dict) -> list[dict]:
    filas = []
    b, V = m.params, m.cov_params()
    def fila(term, est, se):
        return {**etiquetas, "termino": term, "coef": est, "ee": se,
                "ic95_inf": est - Z * se, "ic95_sup": est + Z * se,
                "p": 2 * stats.norm.sf(abs(est / se)) if se > 0 else np.nan,
                "n": int(m.nobs), "dias_H": int(d["H_0"].astype(bool).sum()) if d["H_0"].isin([0, 1]).all() else np.nan,
                "media_y": d[etiquetas["resultado"]].mean(),
                "desde": d.index.min().date(), "hasta": d.index.max().date()}
    for h in hv:
        filas.append(fila(h, b[h], np.sqrt(V.loc[h, h])))
    for nombre, terms in [("acum_0a7", ["H_0"] + [f"H_m{k}" for k in range(1, 8)]),
                          ("acum_1a7", [f"H_m{k}" for k in range(1, 8)]),
                          ("acum_0a2", ["H_0", "H_m1", "H_m2"]),
                          ("adelantos_1a3", [f"H_p{k}" for k in range(1, 4)])]:
        w = pd.Series(0.0, index=b.index)
        w[terms] = 1.0
        filas.append(fila(nombre, float(w @ b), float(np.sqrt(w @ V @ w))))
    # Prueba conjunta de adelantos = 0
    R = np.zeros((ADELANTOS, len(b)))
    for i, k in enumerate(range(1, ADELANTOS + 1)):
        R[i, list(b.index).index(f"H_p{k}")] = 1
    wt = m.wald_test(R, scalar=True)
    filas.append({**fila("wald_adelantos_p", float(wt.pvalue), np.nan), "p": float(wt.pvalue)})
    return filas


def correr(mov, met, region, estacion, yvar, lluvia, muestra, desde=None, ef="semana", controles=()):
    d = armar(mov, met, region, estacion, lluvia, desde, controles)
    m, hv, dd = ajustar(d, yvar, ef)
    return resumen(m, hv, dd, {"region": region, "estacion_metar": estacion, "resultado": yvar,
                               "lluvia": lluvia, "muestra": muestra, "ef_tiempo": ef})


def main():
    mov, met = cargar()
    filas = []
    # 1) Principal: Barranquilla, todos los resultados, lluvia fuerte
    for y in RESULTADOS:
        filas += correr(mov, met, "Barranquilla", "Barranquilla", y, "lluvia_fuerte", "principal")
    # 2) Intensidad: otras definiciones de lluvia (comercio y recreación)
    for ll in ["lluvia_intensa", "llovio", "horas_lluvia"]:
        filas += correr(mov, met, "Barranquilla", "Barranquilla", "retail_recreation", ll, "intensidad")
    # 3) Robustez
    for y in ["retail_recreation", "residential"]:
        filas += correr(mov, met, "Barranquilla", "Barranquilla", y, "lluvia_fuerte", "sin_2020", desde="2021-01-01")
        filas += correr(mov, met, "Barranquilla", "Barranquilla", y, "lluvia_fuerte", "ef_mes", ef="mes")
        filas += correr(mov, met, "Barranquilla", "Barranquilla", y, "lluvia_intensa", "sin_2020", desde="2021-01-01")
        for reg in ["Soledad", "Atlántico"]:
            filas += correr(mov, met, reg, "Barranquilla", y, "lluvia_fuerte", "otra_region")
    # 3b) Diagnóstico añadido DESPUÉS de ver que el adelanto t+1 no es cero (ver docs):
    # la lluvia no fuerte de la noche del día t precede a muchos días de lluvia fuerte.
    for y in ["retail_recreation", "grocery_pharmacy", "residential"]:
        filas += correr(mov, met, "Barranquilla", "Barranquilla", y, "lluvia_fuerte",
                        "diag_control_lluvia_dia", controles=("llovio", "lluvia_noche"))
        filas += correr(mov, met, "Barranquilla", "Barranquilla", y, "fuerte_diurna",
                        "diag_fuerte_diurna", controles=("llovio", "lluvia_noche"))
    # 4) Comparación entre ciudades (comercio y recreación y residencial)
    for y in ["retail_recreation", "residential"]:
        for reg, est in CIUDADES.items():
            for ll in ["lluvia_fuerte", "lluvia_intensa"]:
                filas += correr(mov, met, reg, est, y, ll, "ciudades")
                filas += correr(mov, met, reg, est, y, ll, "ciudades_sin_2020", desde="2021-01-01")
        for ll in ["lluvia_fuerte", "lluvia_intensa"]:
            filas += correr(mov, met, "Medellín", "Medellín (Rionegro)", y, ll, "ciudades_medellin_skrg")

    t = pd.DataFrame(filas)
    t.to_csv(RES / "diario_coeficientes.csv", index=False)

    t["modelo"] = t.groupby(["muestra", "region", "estacion_metar", "resultado", "lluvia", "ef_tiempo"],
                            sort=False).ngroup()
    meta = t.drop_duplicates("modelo").set_index("modelo")[
        ["muestra", "region", "estacion_metar", "resultado", "lluvia", "ef_tiempo", "n", "dias_H",
         "media_y", "desde", "hasta"]]
    clave = t["termino"].isin(["H_0", "acum_0a7", "acum_1a7", "adelantos_1a3", "wald_adelantos_p"])
    ancho = t[clave].pivot(index="modelo", columns="termino", values=["coef", "ic95_inf", "ic95_sup", "p"])
    ancho.columns = [f"{a}_{b}" for a, b in ancho.columns]
    tabla = meta.join(ancho.dropna(axis=1, how="all")).reset_index(drop=True)
    tabla.to_csv(RES / "diario_resumen.csv", index=False)

    with pd.option_context("display.width", 250, "display.max_columns", 40, "display.max_rows", 200):
        cols = ["muestra", "region", "estacion_metar", "resultado", "lluvia", "n", "dias_H",
                "coef_H_0", "p_H_0", "coef_acum_0a7", "p_acum_0a7", "coef_adelantos_1a3", "p_wald_adelantos_p"]
        print(tabla[[c for c in cols if c in tabla]].round(3).to_string())
    comparar_ciudades(t)
    figura_evento(t)
    figura_ciudades(t)


def comparar_ciudades(t):
    """Barranquilla menos cada ciudad, efecto el mismo día. EE suponiendo independencia entre
    modelos (aproximación: los choques nacionales comunes quedan en los EF de semana)."""
    h = t[(t.termino == "H_0") & t.muestra.isin(["ciudades", "ciudades_sin_2020", "ciudades_medellin_skrg"])]
    filas = []
    for (mu, y, ll), g in h.groupby(["muestra", "resultado", "lluvia"]):
        base = "ciudades_sin_2020" if mu == "ciudades_sin_2020" else "ciudades"
        bq = h[(h.muestra == base) & (h.resultado == y) & (h.lluvia == ll) & (h.region == "Barranquilla")].iloc[0]
        for _, r in g[g.region != "Barranquilla"].iterrows():
            dif, ee = bq.coef - r.coef, float(np.hypot(bq.ee, r.ee))
            filas.append({"muestra": mu, "resultado": y, "lluvia": ll, "ciudad": r.region,
                          "estacion_metar": r.estacion_metar, "coef_barranquilla": bq.coef,
                          "coef_ciudad": r.coef, "dif": dif, "ee_dif": ee,
                          "ic95_inf": dif - Z * ee, "ic95_sup": dif + Z * ee,
                          "p": 2 * stats.norm.sf(abs(dif / ee)), "n_ciudad": r.n, "dias_H_ciudad": r.dias_H})
    pd.DataFrame(filas).to_csv(RES / "diario_comparacion_ciudades.csv", index=False)


ORDEN = [f"H_p{k}" for k in range(3, 0, -1)] + ["H_0"] + [f"H_m{k}" for k in range(1, 8)]
DIA = dict(zip(ORDEN, range(-3, 8)))


def guardar(fig, nombre):
    for ext in ("png", "svg"):
        fig.savefig(RES / f"{nombre}.{ext}", dpi=200, bbox_inches="tight")
    plt.close(fig)


def figura_evento(t):
    s = t[(t.muestra == "principal") & (t.resultado == "retail_recreation") & t.termino.isin(ORDEN)].copy()
    s["dia"] = s.termino.map(DIA)
    s = s.sort_values("dia")
    acum = t[(t.muestra == "principal") & (t.resultado == "retail_recreation") & (t.termino == "acum_0a7")].iloc[0]
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.axhline(0, color="#888", lw=0.8)
    ax.axvspan(-3.5, -0.5, color="#eee", zorder=0)
    col = ["#999"] * 3 + ["#c0392b"] + ["#2c6fbb"] * 7
    for (_, r), c in zip(s.iterrows(), col):
        ax.errorbar(r.dia, r.coef, yerr=[[r.coef - r.ic95_inf], [r.ic95_sup - r.coef]], fmt="none",
                    ecolor=c, elinewidth=1.6, capsize=3)
    ax.scatter(s.dia, s.coef, c=col, s=40, zorder=3)
    ax.set_xticks(range(-3, 8))
    ax.set_xticklabels(["−3", "−2", "−1", "Día de\nlluvia", "+1", "+2", "+3", "+4", "+5", "+6", "+7"])
    ax.set_xlabel("Días respecto al día de lluvia fuerte")
    ax.set_ylabel("Cambio en visitas (puntos porcentuales\nde la línea base de Google)")
    ax.set_title("Barranquilla: visitas a comercio y recreación alrededor de un día de lluvia fuerte",
                 fontsize=10.5, loc="left", pad=18)
    lo, hi = ax.get_ylim()
    ax.text(-2, lo + 0.04 * (hi - lo), "placebo\n(lluvia futura)", ha="center", va="bottom", fontsize=8, color="#666")
    def f(x):
        return f"{x:+.1f}".replace("-", "−").replace(".", ",")
    ax.text(0, 1.02, f"Acumulado del día de lluvia a +7: {f(acum.coef)} pp (IC 95 %: {f(acum.ic95_inf)} a "
            f"{f(acum.ic95_sup)}). N = {acum.n} días; {acum.dias_H:.0f} con lluvia fuerte.",
            transform=ax.transAxes, fontsize=8.5, color="#333")
    ax.spines[["top", "right"]].set_visible(False)
    fig.text(0, -0.1, "Lluvia fuerte: METAR del aeropuerto Ernesto Cortissoz con +RA, +SHRA, +TSRA o TSRA. "
             "Movilidad: Google, feb-2020 a oct-2022.\nModelo con efectos fijos de día de la semana y de semana, "
             "festivos y Carnaval; IC 95 % con errores Newey-West.", fontsize=7.5, color="#555")
    guardar(fig, "diario_fig_evento_barranquilla")


def figura_ciudades(t):
    s = t[t.muestra.isin(["ciudades", "ciudades_medellin_skrg"]) & (t.resultado == "retail_recreation")
          & (t.termino == "H_0")].copy()
    s["etq"] = s.region + np.where(s.estacion_metar == "Medellín (Rionegro)", " (lluvia de Rionegro)", "")
    lluvias = [("lluvia_fuerte", "Lluvia fuerte (+RA, TSRA)", "#2c6fbb"),
               ("lluvia_intensa", "Solo lluvia intensa (+RA, +TSRA)", "#c0392b")]
    orden = ["Barranquilla", "Bogotá D.C.", "Medellín (lluvia de Rionegro)", "Medellín", "Cali", "Bucaramanga"]
    nombres = ["Barranquilla", "Bogotá D.C.", "Medellín (lluvia de Rionegro)",
               "Medellín (Olaya Herrera,\npocos días con dato)", "Cali", "Bucaramanga"]
    fig, ax = plt.subplots(figsize=(8, 4.6))
    for j, (ll, lab, c) in enumerate(lluvias):
        q = s[s.lluvia == ll].set_index("etq").reindex(orden)
        ypos = np.arange(len(orden)) + (j - 0.5) * 0.3
        ax.errorbar(q.coef, ypos, xerr=[q.coef - q.ic95_inf, q.ic95_sup - q.coef], fmt="o", color=c,
                    capsize=3, label=lab, ms=5)
        for yp, (_, r) in zip(ypos, q.iterrows()):
            if pd.notna(r.dias_H):
                ax.text(r.ic95_sup + 0.3, yp, f"{r.dias_H:.0f} d", va="center", fontsize=7, color="#666")
    ax.axvline(0, color="#888", lw=0.8)
    ax.set_yticks(range(len(orden)))
    ax.set_yticklabels(nombres)
    ax.invert_yaxis()
    ax.set_xlabel("Efecto el mismo día sobre visitas a comercio y recreación (pp de la línea base)")
    ax.set_title("Caída de visitas el día de lluvia, por ciudad (IC 95 %)", fontsize=10.5, loc="left", pad=22)
    ax.legend(fontsize=8, loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2, frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.text(0, -0.07, "Cada punto es un modelo aparte con la lluvia del aeropuerto de la ciudad, rezagos de 1 a 7 días, "
             "adelantos de 1 a 3,\nefectos fijos de día de la semana y de semana, y festivos. \"d\" = días con ese tipo de lluvia en la muestra. "
             "Feb-2020 a oct-2022.", fontsize=7.5, color="#555")
    guardar(fig, "diario_fig_ciudades")


if __name__ == "__main__":
    main()
