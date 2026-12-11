"""Normales climatológicas estándar 1991-2020 de estación (IDEAM, publicadas por la OMM/NOAA NCEI).

Fuente: WMO Climatological Standard Normals for 1991-2020, NCEI Accession 0253808 v4.4,
carpeta Region-3-WMO-Normals-9120/Colombia/CSV. Las hojas son las que el IDEAM entregó a la OMM
(códigos de estación IDEAM). Descarga con `--descargar`; si no, lee data/raw/ideam_normales/.

Salidas:
  results/normales_estaciones.csv      lluvia anual y mensual, días con >= 1 mm, años usados
  results/normales_vs_chirps.csv       comparación con results/clima_ciudades.csv (CHIRPS)

Uso: uv run --locked python src/normales_ideam.py [--descargar]
"""

import csv
import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
RAW = RAIZ / "data" / "raw" / "ideam_normales"
BASE = ("https://www.nodc.noaa.gov/archive/arc0216/0253808/4.4/data/0-data/"
        "Region-3-WMO-Normals-9120/Colombia/")
FUENTE = "IDEAM vía OMM/NCEI (accesión 0253808 v4.4)"
PERIODO = "1991-2020"

# ciudad, archivo (sin extensión), nombre corto, principal (estación usada en el ranking)
ESTACIONES = [
    ("Barranquilla", "Aeropuerto_E_Cortissoz__AUT__29045190", "Aeropuerto Ernesto Cortissoz", True),
    ("Santa Marta", "Aeropuerto_Simon_Bolivar_15015050", "Aeropuerto Simón Bolívar", True),
    ("Cartagena", "Aeropuerto_Rafael_Nunez_14015080", "Aeropuerto Rafael Núñez", True),
    ("Bogota", "El_Dorado_Catam__AUT__21205791", "El Dorado - CATAM", True),
    ("Medellin", "Olaya_Herrera__AUT__27015330", "Aeropuerto Olaya Herrera", True),
    ("Medellin", "Aeropuerto_Jose_Maria_Cordova__AUT__23085270",
     "Aeropuerto José María Córdova (Rionegro)", False),
    ("Cali", "Aeropuerto_Alfonso_Bonilla_26075040", "Aeropuerto Alfonso Bonilla Aragón (Palmira)", True),
    ("Bucaramanga", "Aeropuerto_Palonegro_23195502", "Aeropuerto Palonegro (Lebrija)", True),
]
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


def descargar():
    import requests
    RAW.mkdir(parents=True, exist_ok=True)
    for _, arch, _, _ in ESTACIONES:
        for sub, ext in (("CSV", "csv"), ("XLS", "xlsx")):
            r = requests.get(f"{BASE}{sub}/{arch}.{ext}", timeout=120)
            r.raise_for_status()
            (RAW / f"{arch}.{ext}").write_bytes(r.content)


def leer_hoja(ruta: Path) -> dict:
    """Devuelve código, coordenadas, altura y filas (parámetro, cálculo) -> 13 valores."""
    filas = list(csv.reader(ruta.open(encoding="utf-8-sig", errors="replace")))
    out = {"filas": {}, "nombres": {}}
    for i, f in enumerate(filas):
        if len(f) >= 2 and f[0].strip().isdigit() and not f[1].strip().isdigit():
            out["nombres"][int(f[0])] = f[1].strip()  # cabecera del parámetro, p. ej. "2,Number_of_Days..."
        if f[:4] == ["WMO_Number", "Latitude", "Longitude", "Station_Height"]:
            g = filas[i + 1]
            out.update(codigo=g[0].strip(), lat=g[1], lon=g[2], altura_m=float(g[3]))
        if len(f) >= 17 and f[0].strip().isdigit() and f[1].strip().isdigit():
            try:
                vals = [float(x) if x.strip() not in ("", "-") else None for x in f[4:17]]
            except ValueError:
                continue
            out["filas"][(int(f[1]), f[2].strip())] = vals
    return out


def main():
    if "--descargar" in sys.argv:
        descargar()
    registros = []
    for ciudad, arch, nombre, principal in ESTACIONES:
        h = leer_hoja(RAW / f"{arch}.csv")
        lluvia = h["filas"][(1, "Sum")]          # parámetro 1: precipitación total (mm)
        anos = h["filas"][(1, "NOY")]            # años con dato
        dias = h["filas"].get((2, "Count"))     # parámetro 2: días con >= 1 mm
        # Controles de formato: un cambio en la hoja no debe pasar inadvertido
        assert "Precipitation_Total" in h["nombres"].get(1, ""), (arch, h["nombres"].get(1))
        assert dias is None or ">=_1_mm" in h["nombres"].get(2, ""), (arch, h["nombres"].get(2))
        assert abs(sum(lluvia[:12]) - lluvia[12]) < 0.5, (arch, "la suma mensual no coincide con el anual")
        reg = {
            "ciudad": ciudad, "estacion": nombre, "codigo": h["codigo"], "principal": principal,
            "altura_m": h["altura_m"], "fuente": FUENTE, "periodo": PERIODO,
            "anos_con_dato_min": min(a for a in anos if a is not None),
            "lluvia_anual_mm": lluvia[12], "dias_lluvia_1mm": dias[12] if dias else None,
            "suma_meses_mm": round(sum(lluvia[:12]), 2),
        }
        reg.update({f"lluvia_{m}": v for m, v in zip(MESES, lluvia[:12])})
        if dias:
            reg.update({f"dias_{m}": v for m, v in zip(MESES, dias[:12])})
        registros.append(reg)
    est = pd.DataFrame(registros)
    est.to_csv(RAIZ / "results" / "normales_estaciones.csv", index=False)

    chirps = pd.read_csv(RAIZ / "results" / "clima_ciudades.csv")
    comp = (est[est.principal][["ciudad", "estacion", "codigo", "lluvia_anual_mm", "dias_lluvia_1mm"]]
            .merge(chirps[["ciudad", "lluvia_anual_mm", "dias_1mm"]]
                   .rename(columns={"lluvia_anual_mm": "chirps_anual_mm", "dias_1mm": "chirps_dias_1mm"}),
                   on="ciudad"))
    comp["rank_estacion"] = comp.lluvia_anual_mm.rank().astype(int)
    comp["rank_chirps"] = comp.chirps_anual_mm.rank().astype(int)
    comp["chirps_sobre_estacion_pct"] = (100 * (comp.chirps_anual_mm / comp.lluvia_anual_mm - 1)).round(0)
    comp = comp.sort_values("lluvia_anual_mm")
    comp.to_csv(RAIZ / "results" / "normales_vs_chirps.csv", index=False)
    print(comp.to_string(index=False))
    print(est[~est.principal][["ciudad", "estacion", "lluvia_anual_mm", "dias_lluvia_1mm"]].to_string(index=False))


if __name__ == "__main__":
    main()
