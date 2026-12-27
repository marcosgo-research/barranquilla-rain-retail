# Incidencia de la lluvia en el comercio de Barranquilla, Colombia: evidencia mensual y diaria

**Autor:** Marcos Elías Gómez Osorio (investigador independiente, Barranquilla, Colombia; Ingeniería de Sistemas)
**Versión:** v1.0, 2026-12-08 · [Artículo (PDF)](paper/paper.pdf) · Zenodo: [10.5281/zenodo.25016657](https://doi.org/10.5281/zenodo.25016657)

## English summary

Preprint (in Spanish), code, processed data and result tables for a study of rainfall and retail activity in
Barranquilla, Colombia. Using official IDEAM 1991–2020 station normals, station-validated CHIRPS rainfall,
official retail surveys and Google mobility data, the paper finds that Barranquilla is not the driest of seven
Colombian cities in annual rainfall (921 mm per year, an intermediate value; Santa Marta is the driest, with 562 mm)
but has among the fewest rainy days (61 per year, second fewest after Santa Marta), and more rain per rainy day
than the Andean cities. Monthly rainfall anomalies show no appreciable association with formal retail sales (minimum
detectable effect of 0.46 to 0.65 percentage points per standard deviation). Heavy-rain days are associated with
a 3.9-point (about 5%) drop in retail and recreation visits, with no evidence of recovery over the following
week. Google mobility data and raw source files are not redistributed; the download scripts retrieve them from
the original providers. Text, figures and result tables: CC BY 4.0. Code: MIT. Processed data keep the terms of
each source (see `data/processed/FUENTES.md`); the author adds no licence of their own to them.

## Resumen

Este estudio evalúa una premisa que circula en Barranquilla: que allí llueve poco y que ello limita las ventas
del comercio. Según las normales climatológicas 1991–2020 del IDEAM, Barranquilla no es la más seca de siete
ciudades colombianas en lluvia total (921 mm al año, valor intermedio), pero sí una de las que tiene menos días de
lluvia (61 al año, segunda tras Santa Marta), con más lluvia por día de lluvia que las ciudades andinas. En las ventas reales del
comercio formal no se observa una asociación apreciable con las anomalías mensuales de lluvia, ni en cinco
ciudades (2014–2019) ni en cinco departamentos (2020–2026); el efecto mínimo detectable es de 0,46 a 0,65 puntos
porcentuales por desviación estándar. A escala diaria, los días de lluvia fuerte se asocian con 3,9 puntos menos
(cerca del 5 %) en las visitas a comercio y recreación (Google, 2020–2022), sin evidencia de recuperación en la
semana siguiente. Ambos resultados son compatibles: la caída diaria, agregada al mes, queda por debajo de lo que
la encuesta mensual detecta. Los datos no muestran que los meses más secos se asocien con menores ventas; la
asociación medible corresponde a los días de lluvia, en particular de lluvia fuerte.

## Contenido

| Ruta | Contenido |
|---|---|
| `paper/paper.pdf`, `paper/paper.tex`, `paper/figs/` | El artículo, su fuente LaTeX y las figuras (`paper/figs/orx_figstyle.py`: estilo de las figuras, archivo de terceros, licencia MIT de alphaXiv) |
| `src/` | Código de descarga, limpieza, estimación y figuras |
| `data/processed/` | Series limpias: lluvia CHIRPS diaria y mensual, lluvia METAR diaria y temperatura, humedad y viento mensuales (ERA5 vía Open-Meteo). `FUENTES.md` da la fuente, la transformación y los términos de cada archivo |
| `data/raw/SOURCES.md` | Fuente, dirección y fecha de cada archivo crudo (los crudos no se incluyen) |
| `results/` | Tablas CSV de las que salen las cifras y figuras del artículo; entre ellas, `normales_estaciones.csv` (normales de estación IDEAM 1991–2020) y `normales_vs_chirps.csv` |
| `docs/` | Notas de trabajo: plan de investigación, datos, literatura, resultados, síntesis y control de calidad |
| `publication/` | Metadatos de Zenodo y enlaces de publicación |
| `pyproject.toml`, `uv.lock` | Entorno de Python |
| `LICENSE-CODE`, `LICENSE-TEXT` | Licencias (ver la sección «Licencias») |

No se incluyen los archivos crudos de `data/raw/` ni la serie diaria de movilidad de Google
(`data/processed/movilidad_diaria.csv`) ni las series de comercio del DANE (`data/processed/emc_ciudades.csv`,
`emc_ciudades_trimestral.csv`), cuyos términos no prevén expresamente la redistribución por terceros; los
scripts de descarga permiten reconstruirlos mientras los proveedores los publiquen.

## Reproducción

Requisitos: [uv](https://docs.astral.sh/uv/) y Python 3.13 o superior. **Todas las órdenes se ejecutan desde la
raíz del repositorio** (algunos scripts usan rutas relativas al directorio de trabajo). Los scripts escriben en
`data/`, `results/` y `paper/figs/`.

### A. Desde las fuentes originales

Ejecutar en este orden:

```
uv sync --locked

# lluvia y temperatura
uv run --locked python src/lluvia_download.py        # NOAA GHCN-Daily e IDEAM
uv run --locked python src/lluvia_chirps.py          # CHIRPS vía ClimateSERV (unos 30 min)
uv run --locked python src/lluvia_qc.py
uv run --locked python src/lluvia_validar.py
uv run --locked python src/lluvia_clima.py
uv run --locked python src/normales_ideam.py --descargar   # normales IDEAM 1991–2020 (OMM/NCEI); usa results/clima_ciudades.csv
uv run --locked python src/temperatura.py            # ERA5 vía Open-Meteo

# comercio, movilidad y METAR
uv run --locked python src/dane_download.py          # DANE y Google (el zip de Google pesa unos 98 MB)
uv run --locked python src/dane_clean.py             # crea también movilidad_diaria.csv
uv run --locked python src/lluvia_metar.py           # METAR (Iowa Environmental Mesonet)
uv run --locked python src/lluvia_metar.py --validar

# análisis mensual
uv run --locked python src/analisis_mensual.py
uv run --locked python src/analisis_mensual_profundo.py
uv run --locked python src/analisis_mensual_canales.py
uv run --locked python src/analisis_mensual_influencia.py
uv run --locked python src/analisis_mensual_feriados.py
uv run --locked python src/analisis_mensual_inferencia.py

# análisis diario y figuras
uv run --locked python src/analisis_diario.py
uv run --locked python src/analisis_diario_sensibilidad.py
uv run --locked python src/analisis_dias_fuertes_por_mes.py
uv run --locked python src/figuras_paper.py
```

### B. Desde los datos incluidos (análisis mensual y figuras)

Los datos procesados y los resultados ya están en `data/processed/` y `results/`. Solo hay que reconstruir las
series del DANE y la movilidad de Google, que no se incluyen:

```
uv sync --locked
uv run --locked python src/dane_download.py   # baja los anexos del DANE y la movilidad de Google
uv run --locked python src/dane_clean.py      # crea emc_ciudades*.csv y movilidad_diaria.csv
uv run --locked python src/analisis_mensual.py
uv run --locked python src/analisis_mensual_profundo.py
uv run --locked python src/analisis_mensual_canales.py
uv run --locked python src/analisis_mensual_influencia.py
uv run --locked python src/analisis_mensual_feriados.py
uv run --locked python src/analisis_mensual_inferencia.py
uv run --locked python src/analisis_dias_fuertes_por_mes.py
uv run --locked python src/figuras_paper.py
```

Las figuras de clima leen `results/normales_estaciones.csv` y `results/normales_vs_chirps.csv`, que ya vienen en
`results/`. Para recalcular esas tablas, `src/normales_ideam.py` necesita las hojas crudas de normales en
`data/raw/ideam_normales/`, que no se redistribuyen: `uv run --locked python src/normales_ideam.py --descargar`
las baja de la carpeta de NCEI indicada en «Fuentes de datos y atribución» (sin `--descargar`, el script lee
las que ya estén en esa carpeta).

### Tiempos y diferencias esperables

- Con los archivos crudos ya descargados, el procesamiento, los análisis y las figuras tardan unos 10 minutos en
  un portátil con Windows; la parte más lenta es `analisis_mensual_profundo.py` (permutaciones, unos 5 minutos).
  La descarga de CHIRPS tarda unos 30 minutos.
- Comprobado el 2026-12-08: partiendo de los archivos crudos ya descargados, los scripts reproducen sin
  diferencias los CSV de `results/` y de `data/processed/`. Las descargas no forman parte de esa
  comprobación.
- Las fuentes revisan sus series y cambian sus direcciones. Una descarga posterior puede producir cifras algo
  distintas o fallar. `lluvia_qc.py` excluye el año calendario en curso, de modo que ejecutado después de 2026
  añade filas de 2026 a su tabla.
- Si Google deja de publicar los informes de movilidad, `dane_clean.py` no puede completarse y el análisis
  diario no puede reconstruirse desde la fuente. Las series de comercio ya procesadas están en
  `data/processed/`.

Huellas (inicio del SHA-256) de los archivos crudos usados, descargados el 2026-12-08:

| Archivo | SHA-256 |
|---|---|
| `anex-EMC-ComercioalpormenorDep-sep2026.xlsx` | c09ba0f489eb6040 |
| `anex-EMC-SeriesIndiceEmpalmados-sep2026.xlsx` | 1ced188ca12171e4 |
| `anexos_emcm_dic19.xlsx` | cdd413a57d951ba7 |
| `anexos_emcm_dic17.xlsx` | 71595d9c97bbcfee |
| `EMCM_Serie_indices_ciudades_IV_trimestre_19.xls` | ac9c58e11f9a8356 |
| `2020_CO_Region_Mobility_Report.csv` | e3ba404d7b3d6a2c |
| `2021_CO_Region_Mobility_Report.csv` | 79ff8de5e7746a7a |
| `2022_CO_Region_Mobility_Report.csv` | f2c45485c3fc7932 |
| `Aeropuerto_E_Cortissoz__AUT__29045190.csv` | 6ebab0dd856d509f |
| `Aeropuerto_Simon_Bolivar_15015050.csv` | b7ae9a8515e62ec5 |
| `Aeropuerto_Rafael_Nunez_14015080.csv` | 0895415c231b7006 |
| `El_Dorado_Catam__AUT__21205791.csv` | c45b0a0e64900e6d |
| `Olaya_Herrera__AUT__27015330.csv` | ac78b99d009875b9 |
| `Aeropuerto_Jose_Maria_Cordova__AUT__23085270.csv` | d0ceb2702b3d5ca7 |
| `Aeropuerto_Alfonso_Bonilla_26075040.csv` | f098e3df44606993 |
| `Aeropuerto_Palonegro_23195502.csv` | a670b299c53e0bac |

## Fuentes de datos y atribución

Términos de uso consultados el 2026-12-08. El detalle por archivo está en `data/processed/FUENTES.md`.

- **Comercio.** Fuente: Departamento Administrativo Nacional de Estadística: www.dane.gov.co. Encuesta Mensual
  de Comercio al por Menor (EMCM, anexos de diciembre de 2017 y 2019 y serie trimestral por ciudades) y Encuesta
  Mensual de Comercio (EMC, anexos de septiembre de 2026). El autor reorganizó las cifras en formato largo; la
  columna `celda` indica la hoja y la celda de origen. Los términos del DANE
  (<https://www.dane.gov.co/index.php/terminos-y-condiciones>) dicen: «Se autoriza el uso, aprovechamiento,
  transformación y análisis de la información contenida en esta portal, siempre y cuando se haga la siguiente
  cita textual: “Fuente: Departamento Administrativo Nacional de Estadística: www.dane.gov.co”». El DANE «se
  reserva el derecho a modificar estas condiciones de licencia para la información en cualquier momento y sin
  previo aviso».
- **Lluvia satelital.** CHIRPS v2.0, Climate Hazards Center, Universidad de California en Santa Bárbara,
  obtenida mediante la API de ClimateSERV (SERVIR). Dominio público: «CHIRPS data is in the public domain as
  registered with Creative Commons» (<https://www.chc.ucsb.edu/data/chirps>). Cita: Funk, C. et al. (2015). The
  climate hazards infrared precipitation with stations: a new environmental record for monitoring extremes.
  *Scientific Data*, 2, 150066. <https://doi.org/10.1038/sdata.2015.66>.
  **Aviso:** según la misma página, «Production of CHIRPS v2 will end after December 2026. Users are encouraged
  to transition to CHIRPS v3 to ensure continuity of operations». A partir de 2027, `src/lluvia_chirps.py`
  puede fallar o dejar de añadir meses nuevos; las series usadas están en `data/processed/`.
- **Estaciones (validación).** NOAA National Centers for Environmental Information, Global Historical
  Climatology Network Daily (GHCN-Daily). Es obra del gobierno de EE. UU. y su ficha no publica restricciones de
  uso; NCEI pide citar: Menne, M. J., Durre, I., Vose, R. S., Gleason, B. E. y Houston, T. G. (2012). An
  overview of the Global Historical Climatology Network-Daily Database. *Journal of Atmospheric and Oceanic
  Technology*, 29, 897–910, <https://doi.org/10.1175/JTECH-D-11-00103.1>; y Menne, M. J. et al. (2012). Global
  Historical Climatology Network - Daily (GHCN-Daily), Version 3. NOAA National Climatic Data Center,
  <https://doi.org/10.7289/V5D21VHZ> (consultado el 2026-12-08).
- **Normales de estación.** Normales climatológicas estándar 1991–2020 del IDEAM, publicadas por la OMM/NOAA
  NCEI (*WMO Climatological Standard Normals for 1991-2020*, accesión 0253808 v4.4, publicada 2024-06-12),
  <https://www.ncei.noaa.gov/products/wmo-climate-normals>. Las hojas de Colombia las entregó el IDEAM (códigos
  de estación IDEAM); se descargan de
  <https://www.nodc.noaa.gov/archive/arc0216/0253808/4.4/data/0-data/Region-3-WMO-Normals-9120/Colombia/>
  (subcarpetas `CSV/` y `XLS/`) con `src/normales_ideam.py --descargar`. Datos públicos (NOAA/OMM). Las hojas
  crudas no se redistribuyen; los resúmenes están en `results/normales_estaciones.csv` y
  `results/normales_vs_chirps.csv`.
- **Telemetría (solo validación; descartada).** IDEAM, "Precipitación", datos.gov.co, recurso `s54a-sgyg`. No
  se redistribuye.
- **Reportes METAR.** Iowa Environmental Mesonet, Iowa State University, <https://mesonet.agron.iastate.edu>.
  Dominio público: «The materials found on this website are in the public domain and may be used freely by
  anyone for any lawful purpose» (<https://mesonet.agron.iastate.edu/disclaimer.php>). Se atribuyen a la Iowa
  Environmental Mesonet of Iowa State University, como pide su aviso.
- **Temperatura, humedad y viento.** Historical Weather API de [Open-Meteo.com](https://open-meteo.com/)
  (reanálisis ERA5/ERA5-Land). Weather data by Open-Meteo.com, bajo
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/); el autor las transformó en medias mensuales y
  anomalías. Contains modified Copernicus Climate Change Service information 2026. Neither the European
  Commission nor ECMWF is responsible for any use that may be made of the Copernicus information or data it
  contains.
  *Nota sobre el API:* el API gratuito de Open-Meteo es solo para uso no comercial («You may only use the free
  API services for non-commercial purposes», <https://open-meteo.com/en/terms>), y da como ejemplo «Public
  research conducted at public institutions». Este trabajo es investigación independiente, sin fines de lucro y
  publicada en abierto. Quien vuelva a ejecutar `src/temperatura.py` con fines comerciales necesita un plan de
  pago de Open-Meteo. Los datos ya descargados siguen bajo CC BY 4.0.
- **Movilidad.** Google LLC, *Google COVID-19 Community Mobility Reports*,
  <https://www.google.com/covid19/mobility/> (consultado el 2026-12-08). Su uso exige aceptar los Términos de
  Servicio de Google («In order to download or use the data or reports, you must agree to the Google Terms of
  Service»). Google dejó de actualizarlos el 2022-10-15. **No se redistribuyen.**

## Licencias

- **Texto, figuras y tablas de resultados del autor** (`paper/paper.pdf`, `paper/`, los CSV de `results/`
  y este README): [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) (ver `LICENSE-TEXT`). Las tablas
  de `results/` contienen estimaciones y resúmenes del autor. Al reutilizarlas conviene citar también las
  fuentes de los datos de partida.
- **Código** (`src/`, `pyproject.toml`): MIT (ver `LICENSE-CODE`). `uv.lock` es un archivo
  generado.
- **Archivo de terceros:** `paper/figs/orx_figstyle.py` procede de
  [OpenResearch](https://github.com/alphaXiv/OpenResearch) (`agent-skills/orx-figures/assets/orx_figstyle.py`)
  y se distribuye bajo la licencia MIT de ese repositorio, Copyright (c) 2026 alphaXiv. El aviso completo va
  en la cabecera del archivo. No lo cubre la licencia MIT del autor.
- **Datos procesados** (`data/processed/`): **el autor no les aplica una licencia propia.** Cada archivo
  conserva los términos de su fuente (ver `data/processed/FUENTES.md`):
  - CHIRPS e IEM: dominio público.
  - Open-Meteo/ERA5: CC BY 4.0, con el aviso de Copernicus.
  - Las series del DANE no se incluyen; al reconstruirlas, su uso queda sujeto a los términos del DANE y a la
    cita textual «Fuente: Departamento Administrativo Nacional de Estadística: www.dane.gov.co».

## Cómo citar

Gómez Osorio, M. E. (2026). *Incidencia de la lluvia en el comercio de Barranquilla, Colombia: evidencia mensual y diaria*
(versión v1.0) [Preprint, código y datos]. Zenodo. https://doi.org/10.5281/zenodo.25016657

```bibtex
@misc{gomezosorio2026lluvia,
  author    = {G{\'o}mez Osorio, Marcos El{\'i}as},
  title     = {Incidencia de la lluvia en el comercio de Barranquilla, Colombia: evidencia mensual y diaria},
  year      = {2026},
  publisher = {Zenodo},
  version   = {v1.0},
  doi       = {10.5281/zenodo.25016657},
  note      = {Preprint, c{\'o}digo y datos}
}
```
