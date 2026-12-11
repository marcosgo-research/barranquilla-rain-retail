# /// script
# requires-python = ">=3.10"
# dependencies = ["pandas", "openpyxl", "xlrd"]
# ///
"""Limpia y valida los datos de comercio (DANE) y movilidad (Google).

Uso: python src/dane_clean.py   (después de src/dane_download.py)

Salidas:
  data/processed/emc_ciudades.csv              mensual
  data/processed/emc_ciudades_trimestral.csv   trimestral (EMCM, índices por ciudad)
  data/processed/movilidad_diaria.csv          diaria
  results/validacion_dane.txt                  controles de calidad
"""
import re
import sys
from pathlib import Path

import openpyxl
import pandas as pd
import xlrd
from openpyxl.utils import column_index_from_string, get_column_letter

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "dane"
RAW_MOB = ROOT / "data" / "raw" / "mobility"
OUT = ROOT / "data" / "processed"
REPORT = ROOT / "results" / "validacion_dane.txt"

F_DEP = "anex-EMC-ComercioalpormenorDep-sep2026.xlsx"
F_EMP = "anex-EMC-SeriesIndiceEmpalmados-sep2026.xlsx"
F_EMCM = "anexos_emcm_dic19.xlsx"
F_TRIM = "EMCM_Serie_indices_ciudades_IV_trimestre_19.xls"

MESES = {m: i for i, m in enumerate(
    "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split(), 1)}
CIUDADES = {"Barranquilla": "Barranquilla", "Bogot": "Bogotá D.C.", "Bucaramanga": "Bucaramanga",
            "Cali": "Cali", "Medell": "Medellín"}

# Bloques por departamento en el anexo departamental (hojas 3.1-3.3): columna inicial
DEPTOS = {"C": "Antioquia", "L": "Atlántico", "U": "Bogotá D.C.", "AD": "Cundinamarca",
          "AM": "Santander", "AV": "Valle del Cauca", "BE": "Otros departamentos"}
# (desplazamiento dentro del bloque, código CIIU que debe aparecer en el encabezado, etiqueta)
ACTIVIDADES = [
    (0, None, "total_45_47"),
    (1, "4511", "veh_nuevos_4511"),
    (2, "4530", "autopartes_motos_4530_4541"),
    (3, "4711", "alimentos_no_especializados_471_472"),
    (4, "4741", "hogar_informatica_474_475"),
    (5, "4761", "cultura_entretenimiento_476_4774"),
    (6, "4771", "vestuario_calzado_4771_4772"),
    (7, "4773", "farmacia_tocador_4773"),
]


def celda(col: str, row: int, sheet: str) -> str:
    return f"{sheet}!{col}{row}"


def mes_num(texto) -> int | None:
    if not isinstance(texto, str):
        return None
    return MESES.get(texto.strip().strip(".").strip().lower())


def filas_mensuales(ws, col_anio: str, col_mes: str):
    """Genera (fila, 'YYYY-MM'). El año solo aparece en la fila de enero."""
    anio = None
    for row in range(1, ws.max_row + 1):
        a = ws[f"{col_anio}{row}"].value
        m = mes_num(ws[f"{col_mes}{row}"].value)
        if a is not None and re.fullmatch(r"\s*20\d\d(\.0)?\s*p?\*?\s*", str(a)):
            anio = int(str(a).strip()[:4])
        if m and anio:
            yield row, f"{anio}-{m:02d}"


def registro(fecha, ciudad, variable, valor, base, archivo, nivel, actividad, encuesta, ref):
    return dict(fecha=fecha, ciudad=ciudad, variable=variable, valor=valor, base=base,
                fuente_archivo=archivo, nivel_geo=nivel, actividad=actividad,
                encuesta=encuesta, celda=ref)


def parse_departamentos() -> list[dict]:
    wb = openpyxl.load_workbook(RAW / F_DEP, data_only=True)
    out = []
    for hoja, variable in [("3.1", "ventas_nominales_idx"), ("3.2", "ventas_reales_idx"),
                           ("3.3", "personal_ocupado_idx")]:
        ws = wb[hoja]
        filas = list(filas_mensuales(ws, "A", "B"))
        for inicio, depto in DEPTOS.items():
            c0 = column_index_from_string(inicio)
            nombre = str(ws[f"{inicio}6"].value)
            assert nombre.strip()[:4] == depto[:4], (hoja, inicio, nombre, depto)
            for off, codigo, actividad in ACTIVIDADES:
                col = get_column_letter(c0 + off)
                if codigo:
                    enc = str(ws[f"{col}9"].value)
                    assert enc.strip().startswith(codigo), (hoja, col, enc, codigo)
                for row, fecha in filas:
                    v = ws[f"{col}{row}"].value
                    out.append(registro(fecha, depto, variable, v, "2019=100", F_DEP,
                                        "departamento", actividad, "EMC", celda(col, row, hoja)))
    return out


def parse_empalmados() -> list[dict]:
    wb = openpyxl.load_workbook(RAW / F_EMP, data_only=True)
    out = []
    spec = [
        # hoja, columna, ciudad, nivel, variable, actividad, texto esperado en fila 7
        ("2.1", "D", "Bogotá D.C.", "ciudad", "ventas_nominales_idx", "div47", "Ventas nominales"),
        ("2.1", "E", "Bogotá D.C.", "ciudad", "ventas_reales_idx", "div47", "Ventas reales"),
        ("2.1", "F", "Bogotá D.C.", "ciudad", "personal_ocupado_idx", "div47", "Empleo"),
        ("1.1", "D", "Total nacional", "nacional", "ventas_nominales_idx",
         "minorista_sin_otros_vehiculos", "Total comercio minorista sin otros"),
        ("1.2", "D", "Total nacional", "nacional", "ventas_reales_idx",
         "minorista_sin_otros_vehiculos", "Total comercio minorista sin otros"),
        ("1.1", "E", "Total nacional", "nacional", "ventas_nominales_idx",
         "minorista_sin_vehiculos", "Total comercio minorista sin veh"),
        ("1.2", "E", "Total nacional", "nacional", "ventas_reales_idx",
         "minorista_sin_vehiculos", "Total comercio minorista sin veh"),
        ("1.5", "G", "Total nacional", "nacional", "personal_ocupado_idx",
         "total_minorista", "Total personal"),
    ]
    for hoja, col, ciudad, nivel, variable, actividad, esperado in spec:
        ws = wb[hoja]
        enc = str(ws[f"{col}7"].value)
        assert enc.strip().startswith(esperado), (hoja, col, enc)
        for row, fecha in filas_mensuales(ws, "B", "C"):
            out.append(registro(fecha, ciudad, variable, ws[f"{col}{row}"].value, "2019=100", F_EMP,
                                nivel, actividad, "EMC_empalmada", celda(col, row, hoja)))
    return out


def parse_emcm_ciudades() -> list[dict]:
    wb = openpyxl.load_workbook(RAW / F_EMCM, data_only=True)
    out = []
    for hoja, variable in [("2.4", "ventas_nominales_var_anual"), ("2.5", "ventas_reales_var_anual"),
                           ("2.8", "personal_ocupado_var_anual")]:
        ws = wb[hoja]
        filas = list(filas_mensuales(ws, "B", "C"))
        for i in range(5):
            c0 = column_index_from_string("D") + 3 * i
            nombre = str(ws.cell(9, c0).value).strip()
            ciudad = next(v for k, v in CIUDADES.items() if nombre.startswith(k))
            for off, actividad, esperado in [(0, "total_45_47", "Total"), (1, "div47", "47"),
                                             (2, "div45", "45")]:
                col = get_column_letter(c0 + off)
                enc = str(ws[f"{col}10"].value)
                assert esperado in enc, (hoja, col, enc)
                for row, fecha in filas:
                    out.append(registro(fecha, ciudad, variable, ws[f"{col}{row}"].value,
                                        "% vs mismo mes año anterior", F_EMCM, "ciudad", actividad,
                                        "EMCM", celda(col, row, hoja)))
    return out


def parse_trimestral() -> pd.DataFrame:
    wb = xlrd.open_workbook(RAW / F_TRIM)
    q = {"I": 1, "II": 2, "III": 3, "IV": 4}
    out = []
    for hoja, variable in [("1.1", "ventas_nominales_idx"), ("1.2", "ventas_reales_idx"),
                           ("1.3", "personal_ocupado_idx")]:
        ws = wb.sheet_by_name(hoja)
        header = ws.row_values(8)
        for row in range(9, ws.nrows):
            m = re.fullmatch(r"(20\d\d)-(I|II|III|IV)", str(ws.cell_value(row, 1)).strip(), re.I)
            if not m:
                continue
            fecha = f"{m[1]}-Q{q[m[2].upper()]}"
            for col in range(2, 7):
                ciudad = next(v for k, v in CIUDADES.items() if str(header[col]).strip().startswith(k))
                out.append(registro(fecha, ciudad, variable, ws.cell_value(row, col), "2013=100",
                                    F_TRIM, "ciudad", "total_45_47", "EMCM",
                                    celda(get_column_letter(col + 1), row + 1, hoja)))
    return pd.DataFrame(out)


MOB_COLS = {
    "retail_and_recreation_percent_change_from_baseline": "retail_recreation",
    "grocery_and_pharmacy_percent_change_from_baseline": "grocery_pharmacy",
    "parks_percent_change_from_baseline": "parks",
    "transit_stations_percent_change_from_baseline": "transit_stations",
    "workplaces_percent_change_from_baseline": "workplaces",
    "residential_percent_change_from_baseline": "residential",
}
MOB_DEPTOS = {"Atlantico": "Atlántico", "Bogota": "Bogotá D.C.", "Antioquia": "Antioquia",
              "Valle del Cauca": "Valle del Cauca", "Bolivar": "Bolívar", "Santander": "Santander"}
MOB_MUNICIPIOS = {  # (sub_region_1, sub_region_2) -> nombre
    ("Atlantico", "Barranquilla"): "Barranquilla", ("Atlantico", "Soledad"): "Soledad",
    ("Antioquia", "Medellin"): "Medellín", ("Valle del Cauca", "Cali"): "Cali",
    ("Bolivar", "Cartagena Province"): "Cartagena Province", ("Santander", "Bucaramanga"): "Bucaramanga",
}


def parse_movilidad() -> tuple[pd.DataFrame | None, list[str]]:
    archivos = sorted(RAW_MOB.glob("*_CO_Region_Mobility_Report.csv"))
    if not archivos:
        aviso = (f"AVISO: no hay informes de movilidad de Google en {RAW_MOB}; se omite la movilidad "
                 "(data/processed/movilidad_diaria.csv no se regenera)")
        print(aviso, file=sys.stderr)
        return None, [aviso]
    d = pd.concat([pd.read_csv(p, low_memory=False) for p in archivos], ignore_index=True)
    s1, s2 = d["sub_region_1"].fillna(""), d["sub_region_2"].fillna("")
    d["region"] = None
    d["nivel_geo"] = None
    d.loc[s1 == "", ["region", "nivel_geo"]] = ["Colombia", "nacional"]
    for k, v in MOB_DEPTOS.items():
        d.loc[(s1 == k) & (s2 == ""), ["region", "nivel_geo"]] = [v, "departamento"]
    notas = []
    for (a, b), v in MOB_MUNICIPIOS.items():
        # los municipios vienen con o sin tilde
        norm = s2.str.normalize("NFKD").str.encode("ascii", "ignore").str.decode("ascii")
        m = (s1 == a) & (norm == b)
        if not m.any():
            notas.append(f"municipio sin datos en Google: {v}")
        d.loc[m, ["region", "nivel_geo"]] = [v, "subregion" if b == "Cartagena Province" else "municipio"]
    d = d[d["region"].notna()].rename(columns={**MOB_COLS, "date": "fecha"})
    d = d[["fecha", "region", *MOB_COLS.values(), "nivel_geo"]]
    return d.sort_values(["region", "nivel_geo", "fecha"]).reset_index(drop=True), notas


def validar(m: pd.DataFrame, t: pd.DataFrame, mob: pd.DataFrame, notas: list[str]) -> list[str]:
    r: list[str] = []
    fallos: list[str] = []

    def chk(nombre, ok, detalle=""):
        r.append(f"[{'OK' if ok else 'FALLA'}] {nombre}" + (f": {detalle}" if detalle else ""))
        if not ok:
            fallos.append(nombre)

    clave = ["ciudad", "nivel_geo", "variable", "actividad", "encuesta"]
    chk("sin duplicados (mensual)", not m.duplicated(clave + ["fecha"]).any())
    chk("sin duplicados (trimestral)", not t.duplicated(clave + ["fecha"]).any())

    r.append("\n== Cobertura mensual ==")
    huecos, nulos = [], []
    for k, g in m.groupby(clave):
        v = g.dropna(subset=["valor"])
        per = pd.PeriodIndex(v["fecha"], freq="M")
        esperados = pd.period_range(per.min(), per.max(), freq="M")
        falta = esperados.difference(per)
        if len(falta):
            huecos.append((k, [str(x) for x in falta]))
        if g["valor"].isna().any():
            nulos.append((k, int(g["valor"].isna().sum())))
    cov = m.dropna(subset=["valor"]).groupby(["encuesta", "nivel_geo", "ciudad", "variable"])["fecha"] \
        .agg(["min", "max", "nunique"])
    r.append(cov.to_string())
    chk("sin huecos de meses en ninguna serie", not huecos, str(huecos[:10]) if huecos else "")
    chk("sin valores vacíos", not nulos, str(nulos[:10]) if nulos else "")
    idx = m[m["variable"].str.endswith("_idx")]
    chk("índices positivos", (idx["valor"] > 0).all())

    r.append("\n== Presencia de Barranquilla / Atlántico ==")
    chk("Barranquilla en EMCM mensual", ((m.ciudad == "Barranquilla") & (m.encuesta == "EMCM")).any())
    chk("Barranquilla en EMCM trimestral", (t.ciudad == "Barranquilla").any())
    chk("Atlántico en EMC departamental", (m.ciudad == "Atlántico").any())

    r.append("\n== Base: promedio 2019 de los índices 2019=100 ==")
    b = idx[idx.fecha.str.startswith("2019")].groupby(clave)["valor"].mean()
    chk("promedio 2019 = 100 (±0,5)", ((b - 100).abs() < 0.5).all(),
        f"rango {b.min():.3f} a {b.max():.3f}")
    bt = t[t.fecha.str.startswith("2013")].groupby(["ciudad", "variable"])["valor"].mean()
    chk("promedio 2013 = 100 en índices trimestrales (±0,5)", ((bt - 100).abs() < 0.5).all(),
        f"rango {bt.min():.3f} a {bt.max():.3f}")

    # Coherencia interna EMCM: variación anual trimestral vs media de las mensuales
    r.append("\n== EMCM: var. anual del índice trimestral vs promedio de las 3 var. mensuales (pp) ==")
    mv = m[(m.encuesta == "EMCM") & (m.actividad == "total_45_47")].copy()
    mv["tri"] = mv.fecha.str[:4] + "-Q" + ((mv.fecha.str[5:].astype(int) - 1) // 3 + 1).astype(str)
    mv["variable"] = mv.variable.str.replace("_var_anual", "_idx")
    a = mv.groupby(["ciudad", "variable", "tri"])["valor"].mean()
    ti = t.set_index(["ciudad", "variable", "fecha"])["valor"].sort_index()
    g = (ti / ti.groupby(level=[0, 1]).shift(4) - 1) * 100
    g.index.names = ["ciudad", "variable", "tri"]
    dif = (a - g).dropna().abs()
    r.append(dif.groupby(level=[0, 1]).agg(["mean", "max", "count"]).round(3).to_string())
    chk("EMCM mensual y trimestral coherentes (dif. media < 0,5 pp)", dif.mean() < 0.5,
        f"media {dif.mean():.3f} pp, máx {dif.max():.3f} pp")

    # Enlace Bogotá: la serie empalmada conserva las variaciones anuales de la EMCM
    r.append("\n== Enlace Bogotá div47: var. anual EMC empalmada vs EMCM, 2014-2018 ==")
    for var in ["ventas_nominales", "ventas_reales", "personal_ocupado"]:
        e = m[(m.encuesta == "EMC_empalmada") & (m.ciudad == "Bogotá D.C.")
              & (m.variable == var + "_idx")].set_index("fecha")["valor"].sort_index()
        eg = (e / e.shift(12) - 1) * 100
        o = m[(m.encuesta == "EMCM") & (m.ciudad == "Bogotá D.C.") & (m.actividad == "div47")
              & (m.variable == var + "_var_anual")].set_index("fecha")["valor"]
        d = (eg - o).dropna()
        d = d[d.index < "2019-01"].abs()
        r.append(f"  {var}: dif. media {d.mean():.3f} pp, máx {d.max():.3f} pp, n={len(d)}")

    r.append("\n== Revisiones: Barranquilla, var. anual real total, corte dic-2017 vs corte dic-2019 ==")
    ws = openpyxl.load_workbook(RAW / "anexos_emcm_dic17.xlsx", data_only=True)["2.5"]
    assert str(ws["D9"].value).startswith("Barranquilla")
    v17 = pd.Series({f: ws[f"D{row}"].value for row, f in filas_mensuales(ws, "B", "C")}, dtype=float)
    v19 = m[(m.encuesta == "EMCM") & (m.ciudad == "Barranquilla") & (m.actividad == "total_45_47")
            & (m.variable == "ventas_reales_var_anual")].set_index("fecha")["valor"]
    d = (v19 - v17).dropna()
    r.append(f"  n={len(d)}, meses con cambio > 0,05 pp: {(d.abs() > 0.05).sum()}, "
             f"dif. abs. media {d.abs().mean():.2f} pp, máx {d.abs().max():.2f} pp ({d.abs().idxmax()})")
    r.append(f"  2017-12: corte 2017 {v17['2017-12']:.2f} %, corte 2019 {v19['2017-12']:.2f} %")

    # Barranquilla (ciudad, EMCM) vs Atlántico (departamento, EMC): solo coinciden en 2019
    r.append("\n== 2019: perfil trimestral Barranquilla (EMCM) vs Atlántico (EMC), real, trimestre/promedio año ==")
    bq = t[(t.ciudad == "Barranquilla") & (t.variable == "ventas_reales_idx")
           & t.fecha.str.startswith("2019")].set_index("fecha")["valor"]
    at = m[(m.ciudad == "Atlántico") & (m.variable == "ventas_reales_idx")
           & (m.actividad == "total_45_47") & m.fecha.str.startswith("2019")]
    at = at.groupby((at.fecha.str[5:].astype(int) - 1) // 3 + 1)["valor"].mean()
    for i, (x, y) in enumerate(zip(bq / bq.mean(), at / at.mean()), 1):
        r.append(f"  2019-Q{i}: Barranquilla {x:.3f}  Atlántico {y:.3f}")

    r.append("\n== Atípicos: ventas reales total (departamento), var. anual 2020-2026 ==")
    dep = m[(m.encuesta == "EMC") & (m.variable == "ventas_reales_idx") & (m.actividad == "total_45_47")]
    p = dep.pivot(index="fecha", columns="ciudad", values="valor")
    yoy = (p / p.shift(12) - 1) * 100
    r.append("Atlántico, meses con |var. anual| > 25 %:")
    r.append(yoy["Atlántico"][yoy["Atlántico"].abs() > 25].round(1).to_string())
    r.append("Abril 2020 por departamento (%):")
    r.append(yoy.loc["2020-04"].round(1).to_string())

    r.append("\n== Atípicos: saltos de nivel (diciembre excluido por estacionalidad) ==")
    r.append("var. anual del personal ocupado total por departamento, |x| > 20 %:")
    emp = m[(m.encuesta == "EMC") & (m.variable == "personal_ocupado_idx") & (m.actividad == "total_45_47")]
    pe = emp.pivot(index="fecha", columns="ciudad", values="valor")
    ye = ((pe / pe.shift(12) - 1) * 100).stack()
    r.append(ye[ye.abs() > 20].round(1).to_string() if (ye.abs() > 20).any() else "  ninguno")
    r.append("Atlántico, ventas reales por actividad, var. anual media ene-sep 2026 (%):")
    a26 = m[(m.ciudad == "Atlántico") & (m.variable == "ventas_reales_idx")]
    pa = a26.pivot(index="fecha", columns="actividad", values="valor")
    r.append(((pa.loc["2026-01":"2026-09"].mean() / pa.loc["2025-01":"2025-09"].mean() - 1) * 100)
             .round(1).to_string())

    r.append("\n== Movilidad ==")
    if mob is not None:
        chk("sin duplicados región-día", not mob.duplicated(["region", "nivel_geo", "fecha"]).any())
    for (reg, niv), g in (mob.groupby(["region", "nivel_geo"]) if mob is not None else []):
        dias = pd.to_datetime(g.fecha)
        total = (dias.max() - dias.min()).days + 1
        r.append(f"  {reg} ({niv}): {g.fecha.min()} a {g.fecha.max()}, {len(g)} filas, "
                 f"{total - len(g)} días ausentes, retail vacío {g.retail_recreation.isna().sum()}, "
                 f"rango retail {g.retail_recreation.min():.0f} a {g.retail_recreation.max():.0f}")
    r.extend("  " + n for n in notas)
    r.append(f"\nControles fallidos: {len(fallos)} {fallos if fallos else ''}")
    return r


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    m = pd.DataFrame(parse_emcm_ciudades() + parse_departamentos() + parse_empalmados())
    m["valor"] = pd.to_numeric(m["valor"], errors="coerce")
    orden = ["encuesta", "nivel_geo", "ciudad", "variable", "actividad", "fecha"]
    m = m.sort_values(orden).reset_index(drop=True)
    t = parse_trimestral()
    t["valor"] = pd.to_numeric(t["valor"], errors="coerce")
    t = t.sort_values(orden).reset_index(drop=True)
    mob, notas = parse_movilidad()

    m.to_csv(OUT / "emc_ciudades.csv", index=False)
    t.to_csv(OUT / "emc_ciudades_trimestral.csv", index=False)
    if mob is not None:
        mob.to_csv(OUT / "movilidad_diaria.csv", index=False)
    rep = validar(m, t, mob, notas)
    REPORT.write_text("\n".join(rep) + "\n", encoding="utf-8")
    print("\n".join(rep))
    print(f"\nfilas: mensual {len(m)}, trimestral {len(t)}, movilidad {len(mob) if mob is not None else 0}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
