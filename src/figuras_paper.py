"""Figuras del artículo (PDF vectorial en paper/figs/, vista previa PNG en paper/figs/png/).

Solo lee CSV ya calculados en results/; no estima ningún modelo.
Reproducir: uv run --locked python src/figuras_paper.py

Cada figura se construye a su tamaño final: incluir con width=\\textwidth (6,5 in)
o width=0.48\\textwidth (3,12 in), sin reescalar de otro modo.
"""
import pathlib
import sys
from decimal import ROUND_HALF_UP, Decimal

import pandas as pd

RAIZ = pathlib.Path(__file__).resolve().parents[1]
RES = RAIZ / "results"
FIGS = RAIZ / "paper" / "figs"
sys.dont_write_bytecode = True
sys.path.insert(0, str(FIGS))
from orx_figstyle import BASELINE, COLUMN, PALETTE, TEXT, save, use_style  # noqa: E402

use_style()
import matplotlib as mpl  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

mpl.rcParams.update({
    "font.size": 8, "axes.labelsize": 8.5, "xtick.labelsize": 8, "ytick.labelsize": 8,
    "legend.fontsize": 7.5,
})

FOCO = PALETTE["blue"]   # Barranquilla / día 0 / estimación principal
OTRO = "#4D4D4D"         # comparaciones
SUAVE = "#9E9E9E"        # placebo y contexto
NOMBRE = {"Bogota": "Bogotá", "Medellin": "Medellín", "Bogotá D.C.": "Bogotá"}
MENOS = "−"


def num(x, dec=1, signo=False):
    """Número con coma decimal, punto de miles y signo menos tipográfico.

    Redondeo "mitad hacia arriba" sobre el valor decimal del CSV, como en docs/ (0,145 -> 0,15).
    """
    q = Decimal(repr(float(x))).quantize(Decimal(1).scaleb(-dec), rounding=ROUND_HALF_UP)
    s = f"{q:+,.{dec}f}" if signo else f"{q:,.{dec}f}"
    if float(s.replace(",", "")) == 0:
        s = s.lstrip("+-")
    return s.replace(",", "_").replace(".", ",").replace("_", ".").replace("-", MENOS)


def eje(axis, dec=0):
    axis.set_major_formatter(FuncFormatter(lambda v, _: num(v, dec)))


def guardar(fig, nombre):
    save(fig, str(FIGS / nombre), formats=(), close=False)  # solo la auditoría
    fig.savefig(FIGS / f"{nombre}.pdf", metadata={"CreationDate": None})
    fig.savefig(FIGS / "png" / f"{nombre}.png", dpi=200)
    plt.close(fig)


def ejes_horizontales(ax):
    """Estilo común de las gráficas de puntos/barras horizontales."""
    ax.grid(axis="x")
    ax.grid(axis="y", visible=False)
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)


def punto_ic(ax, y, coef, lo, hi, color, ms=4.5, **kw):
    ax.plot([lo, hi], [y, y], color=color, lw=1.4, solid_capstyle="butt", zorder=2)
    ax.plot([coef], [y], "o", color=color, ms=ms, zorder=3, **kw)


def uno(df):
    assert len(df) == 1, f"se esperaba 1 fila, hay {len(df)}:\n{df}"
    return df.iloc[0]


# Estaciones de referencia de cada ciudad (normales IDEAM 1991-2020, src/normales_ideam.py).
# Medellín = Olaya Herrera (27015330), dentro de la ciudad; Rionegro (23085270) queda fuera de la figura.
ESTACION_CIUDAD = {"Medellin": 27015330}
NOMBRE_EST = {"Cali": "Cali (Palmira)", "Bucaramanga": "Bucaramanga (Lebrija)"}  # estaciones fuera de la ciudad


def normales_estaciones():
    """Normales de la estación principal de cada ciudad, con comprobación de que hay una por ciudad."""
    d = pd.read_csv(RES / "normales_estaciones.csv")
    d = d[d.principal.astype(str) == "True"]
    for c, cod in ESTACION_CIUDAD.items():
        assert uno(d[d.ciudad == c]).codigo == cod
    assert d.ciudad.is_unique and len(d) == 7
    return d.set_index("ciudad")


# 1. Lluvia anual: normal de estación y CHIRPS ------------------------------------
def clima_anual():
    est = normales_estaciones()
    d = pd.read_csv(RES / "normales_vs_chirps.csv").set_index("ciudad")
    assert sorted(d.index) == sorted(est.index)
    assert (d.codigo == est.codigo.reindex(d.index)).all()
    assert ((d.lluvia_anual_mm - est.lluvia_anual_mm.reindex(d.index)).abs() < 0.01).all()
    d = d.sort_values("lluvia_anual_mm").reset_index()
    y = list(range(len(d)))
    fig, ax = plt.subplots(figsize=(COLUMN, 2.75), layout="constrained")
    ax.barh(y, d.lluvia_anual_mm, color=[FOCO if c == "Barranquilla" else "#BDBDBD" for c in d.ciudad],
            height=0.66, zorder=2)
    ax.plot(d.chirps_anual_mm, y, "o", ms=4.2, mfc="white", mec="black", mew=1.0, zorder=3)
    for i, r in enumerate(d.itertuples()):
        x = max(r.lluvia_anual_mm, r.chirps_anual_mm)
        ax.annotate(f"{num(r.lluvia_anual_mm, 0)} ({num(r.dias_lluvia_1mm, 0)} d)", (x, i), xytext=(5, 0),
                    textcoords="offset points", va="center", fontsize=7.5,
                    fontweight="bold" if r.ciudad == "Barranquilla" else "normal")
    ax.set_yticks(y, [NOMBRE_EST.get(c, NOMBRE.get(c, c)) for c in d.ciudad])
    ax.get_yticklabels()[list(d.ciudad).index("Barranquilla")].set_color(FOCO)
    ax.set_ylim(len(d) - 0.5, -0.5)
    ax.set_xlim(0, 2900)
    ax.set_xticks([0, 1000, 2000])
    ax.set_xlabel("Lluvia anual media (mm)\n(d: días con ≥ 1 mm al año)")
    ejes_horizontales(ax)
    eje(ax.xaxis)
    manijas = [mpl.patches.Patch(color="#BDBDBD", label="Normal IDEAM 1991–2020 (estación)"),
               Line2D([], [], marker="o", ls="", ms=4.2, mfc="white", mec="black", mew=1.0,
                      label="CHIRPS 1991–2020 (casco urbano)")]
    fig.legend(handles=manijas, loc="outside upper center", ncol=1, handlelength=1.4)
    guardar(fig, "clima_anual")


# 2. Ciclo mensual: normales de estación -------------------------------------------
def ciclo_mensual():
    d = normales_estaciones()
    cols = ["lluvia_ene", "lluvia_feb", "lluvia_mar", "lluvia_abr", "lluvia_may", "lluvia_jun", "lluvia_jul",
            "lluvia_ago", "lluvia_sep", "lluvia_oct", "lluvia_nov", "lluvia_dic"]
    assert ((d[cols].sum(axis=1) - d.lluvia_anual_mm).abs() < 0.1).all()
    meses = list(range(1, 13))
    fig, ax = plt.subplots(figsize=(COLUMN, 2.75), layout="constrained")
    estilos = {"Santa Marta": dict(color=OTRO, ls="--", lw=1.2, zorder=3),
               "Medellin": dict(color=OTRO, ls=":", lw=1.5, zorder=3)}
    for c, fila in d.iterrows():
        v = fila[cols].astype(float).values
        if c == "Barranquilla":
            ax.plot(meses, v, color=FOCO, lw=2.2, marker="o", ms=3.5, zorder=4)
        else:
            ax.plot(meses, v, **estilos.get(c, dict(color="#C4C4C4", lw=0.9, zorder=1)))
    ax.set_xticks(meses, list("EFMAMJJASOND"))
    ax.set_xlim(0.6, 12.4)
    ax.set_ylim(0, 340)
    ax.set_yticks([0, 100, 200, 300])
    ax.set_ylabel("Lluvia media mensual (mm)")
    ax.set_xlabel("Mes (normales IDEAM 1991–2020, estación)")
    manijas = [Line2D([], [], color=FOCO, lw=2.2, marker="o", ms=3.5, label="Barranquilla"),
               Line2D([], [], label="Santa Marta", **estilos["Santa Marta"]),
               Line2D([], [], label="Medellín (O. Herrera)", **estilos["Medellin"]),
               Line2D([], [], color="#C4C4C4", lw=0.9, label="Otras 4 ciudades")]
    ax.legend(handles=manijas, ncol=2, loc="upper center", handlelength=2.0, columnspacing=1.0)
    eje(ax.yaxis)
    guardar(fig, "ciclo_mensual")


# 3. Coeficientes mensuales -------------------------------------------------------
def mensual_coeficientes():
    d = pd.read_csv(RES / "mensual_coeficientes.csv")

    def fila(modelo, termino="z"):
        return uno(d[(d.modelo == modelo) & (d.termino == termino)])

    A, B = "A_ciudades_2014_2019", "B_departamentos_sin_pandemia"
    filas = [
        ("enc", "A. Ciudades, 2014–2019"),
        ("Total, 5 ciudades", f"{A}|principal", False),
        ("Total, solo Barranquilla", f"{A}|solo_barranquilla_HAC", True),
        ("Minorista sin vehículos (div. 47)", "A_div47|principal", False),
        ("Empleo en comercio", "A_personal|principal", False),
        ("enc", "B. Departamentos, 2020–2026"),
        ("Total, 5 dptos., sin pandemia", f"{B}|principal", False),
        ("Total, 5 dptos., con pandemia", "B_departamentos_con_pandemia|principal", False),
        ("Total, solo Atlántico, sin pandemia", f"{B}|solo_barranquilla_HAC", True),
        ("Empleo en comercio", "B_personal|principal", False),
        ("sub", "Por grupo de actividad (5 dptos., sin pandemia)"),
        ("Alimentos y no especializados", "B_alimentos_no_especializados_471_472|principal", False),
        ("Vestuario y calzado", "B_vestuario_calzado_4771_4772|principal", False),
        ("Hogar e informática", "B_hogar_informatica_474_475|principal", False),
        ("Farmacia y tocador", "B_farmacia_tocador_4773|principal", False),
        ("Cultura y entretenimiento", "B_cultura_entretenimiento_476_4774|principal", False),
        ("Vehículos nuevos", "B_veh_nuevos_4511|principal", False),
        ("Autopartes y motos", "B_autopartes_motos_4530_4541|principal", False),
    ]
    fig, ax = plt.subplots(figsize=(TEXT, 4.35), layout="constrained")
    etiquetas, y, ys = [], 0.0, []
    derecha = ax.get_yaxis_transform()  # x en fracción del eje, y en datos
    for f in filas:
        if f[0] in ("enc", "sub") and y > 0:
            y += 0.35
        ys.append(y)
        if f[0] in ("enc", "sub"):
            etiquetas.append(f[1])
        else:
            nombre, modelo, foco = f
            r = fila(modelo)
            etiquetas.append(nombre)
            punto_ic(ax, y, r.coef, r.ic95_inf, r.ic95_sup, FOCO if foco else OTRO)
            ax.text(1.02, y, f"{num(r.coef, 2, True)} [{num(r.ic95_inf, 2, True)}; {num(r.ic95_sup, 2, True)}]",
                    transform=derecha, va="center", fontsize=7.5, color=FOCO if foco else "black")
        y += 1
    ax.text(1.02, -0.05, "Coef. [IC 95 %]", transform=derecha, va="center", fontsize=7.5, fontweight="bold")
    ax.axvline(0, color=BASELINE, lw=0.9, zorder=1)
    ax.set_yticks(ys, etiquetas)
    for t, f in zip(ax.get_yticklabels(), filas):
        if f[0] == "enc":
            t.set_fontweight("bold")
        elif f[0] == "sub":
            t.set_fontstyle("italic")
        elif f[2]:
            t.set_color(FOCO)
    ax.set_ylim(ys[-1] + 0.6, -0.6)
    ax.set_xlim(-3.9, 2.1)
    ax.set_xlabel("Diferencia asociada a +1 desv. est. de lluvia mensual\nen el crecimiento anual (pp)")
    ejes_horizontales(ax)
    eje(ax.xaxis)
    guardar(fig, "mensual_coeficientes")


# 4. Robustez Barranquilla, división 47 --------------------------------------------
def barranquilla_robustez():
    inf = pd.read_csv(RES / "mensual_barranquilla_influencia.csv")
    inf = inf[inf.actividad == "div47"]
    fer = pd.read_csv(RES / "mensual_barranquilla_feriados.csv")
    fer = fer[fer.actividad == "div47"]
    can = pd.read_csv(RES / "mensual_canales_clima.csv")
    can = uno(can[(can.serie == "A div47") & (can.tipo == "solo_bq") & (can.termino == "z")])

    def i(muestra):
        r = uno(inf[inf.muestra == muestra])
        return r.coef_z, r.p, r.n, r.ic95_inf, r.ic95_sup

    def f(modelo):
        r = uno(fer[fer.modelo == modelo])
        return r.coef_z, r.p, r.n, r.ic95_inf, r.ic95_sup

    base = i("todo")
    assert base == f("base")
    filas = [("Especificación base", base)]
    filas += [("enc", "Controles añadidos")]
    filas += [("Temperatura, humedad y viento", (can.coef, can.p, can.n, can.ic95_inf, can.ic95_sup)),
              ("Semana Santa y Carnaval", f("+feriados")),
              ("Ídem, sin marzo de 2017", f("+feriados, sin 2017-03"))]
    filas += [("enc", "Datos excluidos")]
    filas += [("Sin 2015–2016", i("sin 2015-2016"))]
    filas += [(f"Sin {a}", i(f"sin {a}")) for a in range(2014, 2020)]
    filas += [("Sin los 5 meses más influyentes", i("sin 5 más influyentes"))]
    filas += [("enc", "Por temporada")]
    filas += [("Solo mayo–noviembre (lluvias)", i("temporada lluvias may-nov")),
              ("Solo diciembre–abril (seca)", i("temporada seca dic-abr"))]

    fig, ax = plt.subplots(figsize=(TEXT, 3.9), layout="constrained")
    der = ax.get_yaxis_transform()
    columnas = [(1.075, "Coef."), (1.205, "p"), (1.27, "n")]
    ys, etiquetas, y = [], [], 0.0
    for nombre, dato in filas:
        if nombre == "enc":
            y += 0.3
            etiquetas.append(dato)
        else:
            etiquetas.append(nombre)
            coef, p, n, lo, hi = dato
            color = FOCO if nombre == "Especificación base" else OTRO
            ax.plot([lo, hi], [y, y], color=color, lw=1.2, solid_capstyle="butt", zorder=2)
            ax.plot([coef], [y], "o", ms=5, zorder=3, mec=color, mew=1.2,
                    mfc=color if p < 0.05 else "white")
            textos = [num(coef, 2, True), "< 0,001" if p < 0.001 else num(p, 3), f"{int(n)}"]
            for (x, _), t in zip(columnas, textos):
                ax.text(x, y, t, transform=der, ha="right", va="center", fontsize=7.5)
        ys.append(y)
        y += 1
    for x, t in columnas:
        ax.text(x, -1.0, t, transform=der, ha="right", va="center", fontsize=7.5, fontweight="bold")
    ax.axvline(0, color=BASELINE, lw=0.9, zorder=1)
    ax.axvline(base[0], color=FOCO, lw=0.8, ls="--", zorder=1)
    ax.set_yticks(ys, etiquetas)
    for t, (nombre, _) in zip(ax.get_yticklabels(), filas):
        if nombre == "enc":
            t.set_fontweight("bold")
        elif nombre == "Especificación base":
            t.set_color(FOCO)
    ax.set_ylim(ys[-1] + 0.6, -1.4)
    ax.set_xlim(-1.1, 3.1)
    ax.set_xticks([-1, 0, 1, 2, 3])
    ax.set_xlabel("Diferencia asociada a +1 desv. est. de lluvia mensual (pp; IC 95 %)")
    ejes_horizontales(ax)
    eje(ax.xaxis)
    manijas = [Line2D([], [], marker="o", ls="", color=OTRO, ms=5, label="p < 0,05"),
               Line2D([], [], marker="o", ls="", mec=OTRO, mfc="white", mew=1.2, ms=5, label="p ≥ 0,05"),
               Line2D([], [], color=FOCO, ls="--", lw=0.8, label="Estimación base")]
    fig.legend(handles=manijas, loc="outside upper center", ncol=3)
    fig.get_layout_engine().set(rect=(0, 0, 0.98, 1))  # margen para la columna n
    guardar(fig, "barranquilla_robustez")


# 5. Estudio de evento diario ------------------------------------------------------
def evento_diario():
    d = pd.read_csv(RES / "diario_coeficientes.csv")
    d = d[(d.region == "Barranquilla") & (d.resultado == "retail_recreation") & (d.lluvia == "lluvia_fuerte")
          & (d.muestra == "principal") & (d.ef_tiempo == "semana")]
    # H_pk = lluvia dentro de k días (día -k); H_mk = lluvia hace k días (día +k)
    dias = {f"H_p{k}": -k for k in (1, 2, 3)} | {"H_0": 0} | {f"H_m{k}": k for k in range(1, 8)}
    s = d[d.termino.isin(dias)].assign(dia=lambda x: x.termino.map(dias)).sort_values("dia")
    assert list(s.dia) == list(range(-3, 8))
    fig, ax = plt.subplots(figsize=(TEXT, 2.9), layout="constrained")
    ax.axvspan(-3.5, -0.5, color="#F0F0F0", lw=0, zorder=0)
    ax.axhline(0, color=BASELINE, lw=0.9, zorder=1)
    for r in s.itertuples():
        color = SUAVE if r.dia < 0 else FOCO if r.dia == 0 else OTRO
        ax.plot([r.dia, r.dia], [r.ic95_inf, r.ic95_sup], color=color, lw=2.2 if r.dia == 0 else 1.4, zorder=2)
        ax.plot([r.dia], [r.coef], "D" if r.dia == 0 else "o", color=color, ms=6.5 if r.dia == 0 else 4.5, zorder=3)
        if r.dia == 0:
            ax.annotate(num(r.coef, 1), (r.dia, r.coef), xytext=(7, 0), textcoords="offset points",
                        va="center", color=FOCO, fontweight="bold")
    ax.set_xlim(-3.5, 7.5)
    ax.set_ylim(-6.5, 3.5)
    ax.set_xticks(range(-3, 8), [num(k, 0, True) if k else "0" for k in range(-3, 8)])
    ax.text(-2, 3.3, "Placebo (lluvia futura)", ha="center", va="top", color="#555555", fontsize=7.5)
    ax.set_xlabel("Días respecto al día de lluvia fuerte (0 = día de lluvia)")
    ax.set_ylabel("Cambio en visitas\n(pp de la línea base de Google)")
    eje(ax.yaxis)
    guardar(fig, "evento_diario")


# 6. Diferencia el mismo día por ciudad ------------------------------------------------
def ciudades_diario():
    d = pd.read_csv(RES / "diario_resumen.csv")
    d = d[d.muestra.isin(["ciudades", "ciudades_medellin_skrg"]) & (d.resultado == "retail_recreation")
          & (d.lluvia == "lluvia_fuerte")]
    orden = [("Barranquilla", "Barranquilla", "Barranquilla"),
             ("Bogotá D.C.", "Bogotá D.C.", "Bogotá"),
             ("Medellín", "Medellín (Rionegro)", "Medellín (Rionegro)"),
             ("Medellín", "Medellín", "Medellín (O. Herrera)"),
             ("Cali", "Cali", "Cali"),
             ("Bucaramanga", "Bucaramanga", "Bucaramanga")]
    # control cruzado con la tabla de comparación entre ciudades
    comp = pd.read_csv(RES / "diario_comparacion_ciudades.csv")
    comp = comp[(comp.resultado == "retail_recreation") & (comp.lluvia == "lluvia_fuerte")
                & comp.muestra.isin(["ciudades", "ciudades_medellin_skrg"])]
    fig, ax = plt.subplots(figsize=(COLUMN, 2.7), layout="constrained")
    etiquetas = []
    for y, (region, estacion, nombre) in enumerate(orden):
        r = uno(d[(d.region == region) & (d.estacion_metar == estacion)])
        if region != "Barranquilla":
            c = uno(comp[comp.estacion_metar == estacion])
            assert abs(c.coef_ciudad - r.coef_H_0) < 1e-9
        punto_ic(ax, y, r.coef_H_0, r.ic95_inf_H_0, r.ic95_sup_H_0, FOCO if region == "Barranquilla" else OTRO)
        etiquetas.append(f"{nombre}\n{int(r.dias_H)} días de lluvia fuerte")
    ax.axvline(0, color=BASELINE, lw=0.9, zorder=1)
    ax.set_yticks(range(len(orden)), etiquetas)
    ax.get_yticklabels()[0].set_color(FOCO)
    ax.set_ylim(len(orden) - 0.5, -0.5)
    ax.set_xlim(-8, 4.5)
    ax.set_xticks([-8, -4, 0, 4])
    ax.set_xlabel("Diferencia asociada a la lluvia\nfuerte, el mismo día (pp)")
    ejes_horizontales(ax)
    eje(ax.xaxis)
    guardar(fig, "ciudades_diario")


# 7. Barranquilla por categoría de movilidad ---------------------------------------
def movilidad_categorias():
    d = pd.read_csv(RES / "diario_resumen.csv")
    d = d[(d.muestra == "principal") & (d.region == "Barranquilla") & (d.lluvia == "lluvia_fuerte")]
    orden = [("parks", "Parques"), ("grocery_pharmacy", "Supermercados\ny farmacias"),
             ("transit_stations", "Estaciones de\ntransporte"), ("retail_recreation", "Comercio y\nrecreación"),
             ("workplaces", "Lugares de\ntrabajo"), ("residential", "Residencial\n(permanencia)")]
    fig, ax = plt.subplots(figsize=(COLUMN, 2.7), layout="constrained")
    for y, (clave, _) in enumerate(orden):
        r = uno(d[d.resultado == clave])
        punto_ic(ax, y, r.coef_H_0, r.ic95_inf_H_0, r.ic95_sup_H_0, FOCO if clave == "retail_recreation" else OTRO)
    ax.axvline(0, color=BASELINE, lw=0.9, zorder=1)
    ax.axhline(len(orden) - 1.5, color="#BDBDBD", lw=0.8, ls=":")
    ax.set_yticks(range(len(orden)), [n for _, n in orden])
    ax.get_yticklabels()[3].set_color(FOCO)
    ax.set_ylim(len(orden) - 0.5, -0.5)
    ax.set_xlim(-9.5, 2.5)
    ax.set_xticks([-8, -6, -4, -2, 0, 2])
    ax.set_xlabel("Diferencia asociada a la lluvia\nfuerte, el mismo día (pp)")
    ejes_horizontales(ax)
    eje(ax.xaxis)
    guardar(fig, "movilidad_categorias")


if __name__ == "__main__":
    (FIGS / "png").mkdir(parents=True, exist_ok=True)
    for figura in (clima_anual, ciclo_mensual, mensual_coeficientes, barranquilla_robustez,
                   evento_diario, ciudades_diario, movilidad_categorias):
        figura()
