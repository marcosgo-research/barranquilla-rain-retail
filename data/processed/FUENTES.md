# Fuentes y términos de uso de los datos procesados

Términos consultados el 2026-12-08; las citas textuales y las URL están en la sección
«Fuentes de datos y atribución» del `README.md` principal. Estos archivos no llevan una licencia propia del
autor salvo donde se indica: cada uno conserva los términos de su fuente, y quien los reutilice debe citar
la fuente original.

| Archivo | Fuente | Transformación propia | Términos |
|---|---|---|---|
| `lluvia_chirps_diaria.csv` | CHIRPS v2.0, Climate Hazards Center (UC Santa Barbara), vía la API ClimateSERV (SERVIR) | Promedio diario de la cuadrícula de 0,05° sobre una caja por ciudad (`src/lluvia_chirps.py`) | Dominio público (CC0): «CHIRPS data is in the public domain» (<https://www.chc.ucsb.edu/data/chirps>). Citar Funk et al. (2015), doi:10.1038/sdata.2015.66 |
| `lluvia_mensual.csv` | Derivado de `lluvia_chirps_diaria.csv` | Sumas mensuales, días ≥ 10 y ≥ 30 mm, normal y desviación 1991–2020, anomalías y z (`src/lluvia_clima.py`) | Dominio público en origen (CHIRPS); el autor no añade licencia; se agradece citar este depósito |
| `lluvia_metar_diaria.csv` | Reportes METAR de los aeropuertos, Iowa Environmental Mesonet (Iowa State University) | Agregación diaria de los códigos de tiempo presente: horas con lluvia, lluvia fuerte, tormenta, cobertura (`src/lluvia_metar.py`) | Dominio público: «The materials found on this website are in the public domain…»; atribución solicitada: «Attributing the Iowa Environmental Mesonet of Iowa State University would be appreciated.» (<https://mesonet.agron.iastate.edu/disclaimer.php>) |
| `temperatura_mensual.csv` | Historical Weather API de Open-Meteo (reanálisis ERA5/ERA5-Land de Copernicus C3S, selección por defecto del API) | Medias mensuales de temperatura máxima y media, temperatura aparente, humedad y viento; anomalías y z (`src/temperatura.py`) | CC BY 4.0 (Open-Meteo): «Weather data by Open-Meteo.com» (<https://open-meteo.com/>). Copernicus: «Contains modified Copernicus Climate Change Service information 2026. Neither the European Commission nor ECMWF is responsible for any use that may be made of the Copernicus information or data it contains.» |

No incluidas: las series del DANE `emc_ciudades.csv` y `emc_ciudades_trimestral.csv` (Encuestas Mensuales de Comercio EMC/EMCM). Los términos del DANE (<https://www.dane.gov.co/index.php/terminos-y-condiciones>) autorizan el uso, la transformación y el análisis con la cita «Fuente: Departamento Administrativo Nacional de Estadística: www.dane.gov.co», pero no prevén expresamente la redistribución por terceros. Se reconstruyen con `src/dane_download.py` y `src/dane_clean.py`.

No incluido: `movilidad_diaria.csv` (Google COVID-19 Community Mobility Reports). Su uso exige aceptar los
Términos de Servicio de Google y no tiene licencia abierta; se reconstruye con `src/dane_download.py` y
`src/dane_clean.py`.

Validación con estaciones (NOAA NCEI GHCN-Daily, solo en `resultados/`): obra del gobierno de EE. UU., sin
restricción de uso publicada; citar Menne et al. (2012), doi:10.1175/JTECH-D-11-00103.1, y el conjunto
GHCN-Daily, doi:10.7289/V5D21VHZ.

Normales de estación 1991–2020 (solo en `resultados/`: `normales_estaciones.csv` y
`normales_vs_chirps.csv`, de `src/normales_ideam.py`): normales climatológicas estándar del IDEAM publicadas por
la OMM/NOAA NCEI (accesión 0253808 v4.4, <https://www.ncei.noaa.gov/products/wmo-climate-normals>). Datos
públicos (NOAA/OMM); las hojas crudas no se redistribuyen. Citar al IDEAM y la accesión de NCEI.
