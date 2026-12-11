# /// script
# requires-python = ">=3.10"
# dependencies = ["requests"]
# ///
"""Descarga los datos crudos de comercio (DANE) y movilidad (Google).

Uso: python src/dane_download.py [--force]

- DANE se guarda sin modificar en data/raw/dane/.
- Del zip de Google solo se extraen los CSV de Colombia (CO) a data/raw/mobility/.
- Los archivos que ya existen no se vuelven a descargar (salvo --force).
  DANE revisa las series provisionales y publica un nombre nuevo cada mes;
  las URL de abajo fijan el corte usado (EMC septiembre 2026).
"""
import hashlib
import sys
import tempfile
import time
import zipfile
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
RAW_DANE = ROOT / "data" / "raw" / "dane"
RAW_MOB = ROOT / "data" / "raw" / "mobility"

DANE = "https://www.dane.gov.co/files"
EMC = f"{DANE}/operaciones/EMC"
EMCM = f"{DANE}/investigaciones/boletines/mmcm"
DANE_FILES = [
    f"{EMC}/anex-EMC-ComercioalpormenorDep-sep2026.xlsx",
    f"{EMC}/anex-EMC-SeriesIndiceEmpalmados-sep2026.xlsx",
    f"{EMCM}/anexos_emcm_dic19.xlsx",
    f"{EMCM}/anexos_emcm_dic17.xlsx",  # solo para medir revisiones entre cortes
    f"{EMCM}/EMCM_Serie_indices_ciudades_IV_trimestre_19.xls",
]
MOBILITY_ZIP = "https://www.gstatic.com/covid19/mobility/Region_Mobility_Report_CSVs.zip"
MOBILITY_YEARS = (2020, 2021, 2022)

HEADERS = {"User-Agent": "Mozilla/5.0 (research data download)"}


def download(url: str, dest: Path, tries: int = 3, max_seconds: int = 900) -> None:
    """Descarga con timeout de conexión/lectura y tope total; escribe de forma atómica."""
    part = dest.with_suffix(dest.suffix + ".part")
    for attempt in range(1, tries + 1):
        try:
            start = time.monotonic()
            with requests.get(url, headers=HEADERS, stream=True, timeout=(15, 60)) as r:
                r.raise_for_status()
                if "text/html" in r.headers.get("content-type", ""):
                    raise RuntimeError("el servidor devolvió HTML en lugar del archivo")
                with open(part, "wb") as fh:
                    for chunk in r.iter_content(1 << 20):
                        fh.write(chunk)
                        if time.monotonic() - start > max_seconds:
                            raise TimeoutError(f"más de {max_seconds}s")
            part.replace(dest)
            return
        except Exception as exc:  # noqa: BLE001
            print(f"  intento {attempt}/{tries} falló: {exc}", file=sys.stderr)
            part.unlink(missing_ok=True)
            if attempt == tries:
                raise
            time.sleep(5 * attempt)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    force = "--force" in sys.argv
    failed = []
    RAW_DANE.mkdir(parents=True, exist_ok=True)
    RAW_MOB.mkdir(parents=True, exist_ok=True)

    for url in DANE_FILES:
        dest = RAW_DANE / url.rsplit("/", 1)[1]
        try:
            if force or not dest.exists():
                download(url, dest)
            print(f"{dest.name}  {dest.stat().st_size} bytes  sha256={sha256(dest)}")
        except Exception as exc:  # noqa: BLE001
            failed.append(f"{url}: {exc}")

    names = [f"{y}_CO_Region_Mobility_Report.csv" for y in MOBILITY_YEARS]
    try:
        if force or not all((RAW_MOB / n).exists() for n in names):
            with tempfile.TemporaryDirectory() as tmp:
                zpath = Path(tmp) / "mobility.zip"
                download(MOBILITY_ZIP, zpath)
                print(f"zip de movilidad: {zpath.stat().st_size} bytes")
                with zipfile.ZipFile(zpath) as zf:
                    for n in names:
                        # nombres fijos: no se usan rutas que vengan dentro del zip
                        (RAW_MOB / n).write_bytes(zf.read(n))
        for n in names:
            p = RAW_MOB / n
            print(f"{n}  {p.stat().st_size} bytes  sha256={sha256(p)}")
    except Exception as exc:  # noqa: BLE001
        failed.append(f"{MOBILITY_ZIP}: {exc}")

    for f in failed:
        print("FALLÓ", f, file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
