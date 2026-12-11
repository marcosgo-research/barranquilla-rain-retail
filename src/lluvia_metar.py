"""Lluvia diaria a partir de reportes METAR horarios (Iowa Environmental Mesonet).

Descarga los METAR/SPECI de los aeropuertos y arma, por día local (America/Bogota):
- n_reportes: reportes recibidos (cobertura; un día completo tiene ~24 METAR + SPECI)
- horas_lluvia: horas locales distintas con precipitación presente (RA, DZ, SHRA, TSRA...)
  o con lluvia reciente (RERA, RESHRA, RETSRA) en el reporte
- lluvia_fuerte: al menos un reporte con +RA, +SHRA, +TSRA, +DZ o TSRA (tormenta con lluvia
  moderada); no cuenta -TSRA
- lluvia_intensa: al menos un reporte con +RA, +SHRA o +TSRA
- tormenta: al menos un reporte con TS
- llovio: horas_lluvia >= 1

Los METAR de Colombia no traen acumulado de lluvia (p01i siempre 0 o vacío), así que la
serie mide presencia, duración e intensidad cualitativa, no milímetros.

Uso:
    uv run --locked python src/lluvia_metar.py           # descarga (si falta) y procesa
    uv run --locked python src/lluvia_metar.py --force   # vuelve a descargar
    uv run --locked python src/lluvia_metar.py --validar # compara con NOAA GHCN-Daily
"""
from __future__ import annotations

import re
import sys
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "lluvia"
PROC = ROOT / "data" / "processed"

ESTACIONES = {
    "Barranquilla": "SKBQ",  # Ernesto Cortissoz (Soledad)
    "Medellín": "SKMD",      # Olaya Herrera (dentro de la ciudad)
    "Cali": "SKCL",          # Alfonso Bonilla Aragón (Palmira)
    "Bucaramanga": "SKBG",   # Palonegro (Lebrija)
    "Bogotá D.C.": "SKBO",   # El Dorado
    "Medellín (Rionegro)": "SKRG",  # José María Córdova; respaldo de SKMD, 2.100 m, ~25 km
}
INICIO, FIN = "2019-12-01", "2022-10-31"
URL = "https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py"


def descargar(icao: str, force: bool = False, inicio: str = INICIO, fin: str = FIN) -> Path:
    a, b = pd.Timestamp(inicio), pd.Timestamp(fin)
    out = RAW / f"metar_{icao}_{a.year}-{b.year}.csv"
    if out.exists() and not force:
        return out
    params = [
        ("station", icao), ("data", "wxcodes"), ("data", "metar"), ("data", "p01i"),
        ("year1", a.year), ("month1", a.month), ("day1", a.day),
        ("year2", b.year), ("month2", b.month), ("day2", b.day),
        ("tz", "America/Bogota"), ("format", "onlycomma"), ("latlon", "no"),
        ("missing", "M"), ("trace", "T"), ("direct", "no"),
        ("report_type", 3), ("report_type", 4),
    ]
    for intento in range(4):
        try:
            r = requests.get(URL, params=params, timeout=(20, 300))
            r.raise_for_status()
            if not r.text.startswith("station"):
                raise RuntimeError(r.text[:200])
            out.write_text(r.text, encoding="utf-8")
            print(f"{icao}: {r.text.count(chr(10))} líneas")
            return out
        except Exception as e:  # red inestable: reintentar
            print(f"{icao}: intento {intento + 1} falló: {e}")
            time.sleep(10 * (intento + 1))
    raise RuntimeError(f"No se pudo descargar {icao}")


RE_FUERTE = re.compile(r"^\+(?:TS|SH)?(?:RA|DZ)|^TSRA")  # +RA, +SHRA, +TSRA, +DZ o TSRA moderada
RE_INTENSA = re.compile(r"^\+(?:TS|SH)?RA")  # solo lluvia marcada como fuerte (+)
RE_RECIENTE = re.compile(r"\bRE(?:TS|SH)?RA\b|\bRETS\b")


def tokens(wx: str) -> list[str]:
    return [] if not isinstance(wx, str) or wx == "M" else wx.split()


def es_lluvia(t: str) -> bool:
    return not t.startswith("VC") and ("RA" in t or "DZ" in t)


def procesar(ciudad: str, icao: str, path: Path, inicio: str = INICIO,
             fin: str = FIN) -> pd.DataFrame:
    d = pd.read_csv(path, na_values=["M"], low_memory=False)
    d["valid"] = pd.to_datetime(d["valid"])
    d["fecha"] = d["valid"].dt.normalize()
    d["hora"] = d["valid"].dt.floor("h")
    toks = d["wxcodes"].map(tokens)
    d["wx_lluvia"] = toks.map(lambda ts: any(es_lluvia(t) for t in ts))
    d["wx_fuerte"] = toks.map(lambda ts: any(RE_FUERTE.match(t) for t in ts))
    d["wx_intensa"] = toks.map(lambda ts: any(RE_INTENSA.match(t) for t in ts))
    d["wx_ts"] = toks.map(lambda ts: any("TS" in t and not t.startswith("VC") for t in ts))
    metar = d["metar"].fillna("").str.split(" RMK").str[0]
    d["re_lluvia"] = metar.str.contains(RE_RECIENTE)
    d["lluvia_hora"] = d["wx_lluvia"] | d["re_lluvia"]
    hr = d["valid"].dt.hour
    d["fuerte_madrugada"] = d["wx_fuerte"] & (hr < 6)
    d["fuerte_diurna"] = d["wx_fuerte"] & (hr >= 6) & (hr < 21)
    d["lluvia_noche"] = d["lluvia_hora"] & (hr >= 18)
    g = d.groupby("fecha")
    dia = pd.DataFrame({
        "n_reportes": g.size(),
        "horas_reporte": g["hora"].nunique(),
        "horas_lluvia": d[d["lluvia_hora"]].groupby("fecha")["hora"].nunique(),
        "horas_lluvia_presente": d[d["wx_lluvia"]].groupby("fecha")["hora"].nunique(),
        "lluvia_fuerte": g["wx_fuerte"].any(),
        "lluvia_intensa": g["wx_intensa"].any(),
        "tormenta": g["wx_ts"].any(),
        "fuerte_madrugada": g["fuerte_madrugada"].any(),  # 00:00-05:59
        "fuerte_diurna": g["fuerte_diurna"].any(),        # 06:00-20:59
        "lluvia_noche": g["lluvia_noche"].any(),          # cualquier lluvia 18:00-23:59
        "p01i_max": g["p01i"].max(),
    })
    idx = pd.date_range(inicio, fin, freq="D", name="fecha")
    dia = dia.reindex(idx)
    dia["n_reportes"] = dia["n_reportes"].fillna(0).astype(int)
    dia["horas_reporte"] = dia["horas_reporte"].fillna(0).astype(int)
    ok = dia["horas_reporte"] > 0
    for c in ["horas_lluvia", "horas_lluvia_presente"]:
        dia.loc[ok, c] = dia.loc[ok, c].fillna(0)
    for c in ["lluvia_fuerte", "lluvia_intensa", "tormenta", "fuerte_madrugada", "fuerte_diurna",
              "lluvia_noche"]:
        dia[c] = dia[c].astype("boolean").where(ok)
    dia["llovio"] = (dia["horas_lluvia"] >= 1).astype("boolean").where(ok)
    # Día con cobertura suficiente: al menos 75 % de las horas que la estación reporta en un
    # día típico (24 en aeropuertos de 24 h; SKMD y SKBG solo operan de día)
    tipico = dia.loc[ok, "horas_reporte"].median()
    dia["cobertura_ok"] = dia["horas_reporte"] >= 0.75 * tipico
    dia.insert(0, "icao", icao)
    dia.insert(0, "ciudad", ciudad)
    return dia.reset_index()


def main() -> None:
    force = "--force" in sys.argv
    partes = []
    for ciudad, icao in ESTACIONES.items():
        p = descargar(icao, force)
        partes.append(procesar(ciudad, icao, p))
    out = pd.concat(partes, ignore_index=True)
    out["fecha"] = out["fecha"].dt.strftime("%Y-%m-%d")
    out.to_csv(PROC / "lluvia_metar_diaria.csv", index=False)
    res = out.groupby("ciudad").agg(
        dias=("fecha", "size"), cobertura_ok=("cobertura_ok", "mean"),
        dias_lluvia=("llovio", "mean"), dias_fuertes=("lluvia_fuerte", "mean"),
        horas_lluvia_media=("horas_lluvia", "mean"))
    print(res.round(3))


if __name__ == "__main__" and "--validar" not in sys.argv:
    main()


# ---------------------------------------------------------------- validación contra GHCN
GHCN = {
    "Barranquilla": "COM00080028", "Bogotá D.C.": "CO000080222", "Medellín": "COM00080110",
    "Cali": "CO000080259", "Bucaramanga": "COM00080094",
}


def leer_ghcn(sid: str) -> pd.Series:
    g = pd.read_csv(RAW / f"ghcnd_{sid}.csv", usecols=["DATE", "PRCP"], parse_dates=["DATE"])
    g = g.dropna(subset=["PRCP"]).set_index("DATE")["PRCP"] / 10.0  # décimas de mm -> mm
    return g[~g.index.duplicated()]


def validar(met: pd.DataFrame, ventana=("2020-01-01", "2022-10-15"),
            ciudades=None) -> pd.DataFrame:
    filas = []
    for ciudad, sid in GHCN.items():
        if ciudades and ciudad not in ciudades:
            continue
        m = met[(met.ciudad == ciudad) & met.cobertura_ok].set_index("fecha")
        m.index = pd.to_datetime(m.index)
        m = m[(m.index >= ventana[0]) & (m.index <= ventana[1])]
        g = leer_ghcn(sid)
        for desfase in (-1, 0, 1):  # GHCN del día t+desfase frente a METAR del día t
            gg = g.copy()
            gg.index = gg.index - pd.Timedelta(days=desfase)
            j = m.join(gg.rename("prcp"), how="left")
            con = j.dropna(subset=["prcp"])
            llov = con["llovio"].astype(bool)
            seco = ~llov
            filas.append({
                "ciudad": ciudad, "ghcn": sid, "desfase_dias": desfase,
                "dias_metar": len(j), "dias_ghcn_con_dato": len(con),
                "corr_horas_lluvia_mm": con["horas_lluvia"].corr(con["prcp"]),
                "ghcn_ge10_dias": int((con.prcp >= 10).sum()),
                "ghcn_ge10_metar_llovio": llov[con.prcp >= 10].mean(),
                "ghcn_ge10_metar_fuerte": con.loc[con.prcp >= 10, "lluvia_fuerte"].astype(bool).mean(),
                "ghcn_ge1_metar_llovio": llov[con.prcp >= 1].mean(),
                "metar_seco_dias": int(seco.sum()),
                "metar_seco_ghcn_0": (con.loc[seco, "prcp"] == 0).mean(),
                "metar_seco_ghcn_lt1": (con.loc[seco, "prcp"] < 1).mean(),
                "metar_fuerte_ghcn_mm_mediana": con.loc[con.lluvia_fuerte.astype(bool), "prcp"].median(),
                "metar_intensa_ghcn_mm_mediana": con.loc[con.lluvia_intensa.astype(bool), "prcp"].median(),
                # ¿Faltan en GHCN sobre todo días secos? (SYNOP suele omitir el grupo de lluvia)
                "ghcn_falta_dias": int(j["prcp"].isna().sum()),
                "metar_llovio_si_ghcn_falta": j.loc[j.prcp.isna(), "llovio"].astype(bool).mean(),
                "metar_llovio_si_ghcn_dato": llov.mean(),
            })
    return pd.DataFrame(filas)


# En 2020-2024 el GHCN de Barranquilla solo trae ceros (los días con lluvia faltan), así que
# para Barranquilla se valida además con 2016-2019, cuando el GHCN sí registra lluvia.
VAL_INICIO, VAL_FIN = "2016-01-01", "2019-11-30"


def main_validar() -> None:
    met = pd.read_csv(PROC / "lluvia_metar_diaria.csv")
    met["periodo"] = "2020-01 a 2022-10"
    p = descargar("SKBQ", inicio=VAL_INICIO, fin=VAL_FIN)
    viejo = procesar("Barranquilla", "SKBQ", p, VAL_INICIO, VAL_FIN)
    viejo["fecha"] = viejo["fecha"].dt.strftime("%Y-%m-%d")
    v = validar(met)
    v.insert(1, "periodo", "2020-01 a 2022-10")
    v2 = validar(viejo, ventana=(VAL_INICIO, VAL_FIN), ciudades=["Barranquilla"])
    v2.insert(1, "periodo", "2016-01 a 2019-11")
    v = pd.concat([v2, v], ignore_index=True)
    v.to_csv(ROOT / "results" / "diario_validacion_metar_ghcn.csv", index=False)
    with pd.option_context("display.width", 250, "display.max_columns", 30):
        print(v.round(3))


if __name__ == "__main__" and "--validar" in sys.argv:
    main_validar()
