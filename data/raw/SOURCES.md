
## Comercio (DANE) — descargado 2026-12-08, `src/dane_download.py`

Fuente: DANE (citar "Fuente: DANE - EMC / EMCM"). Licencia/términos de uso: no verificados.
Base de URL: https://www.dane.gov.co/files/

| Archivo en data/raw/dane/ | URL (tras la base) | sha256 (inicio) |
|---|---|---|
| anex-EMC-ComercioalpormenorDep-sep2026.xlsx | operaciones/EMC/anex-EMC-ComercioalpormenorDep-sep2026.xlsx | c09ba0f489eb6040 |
| anex-EMC-SeriesIndiceEmpalmados-sep2026.xlsx | operaciones/EMC/anex-EMC-SeriesIndiceEmpalmados-sep2026.xlsx | 1ced188ca12171e4 |
| anexos_emcm_dic19.xlsx | investigaciones/boletines/mmcm/anexos_emcm_dic19.xlsx | cdd413a57d951ba7 |
| anexos_emcm_dic17.xlsx | investigaciones/boletines/mmcm/anexos_emcm_dic17.xlsx | 71595d9c97bbcfee |
| EMCM_Serie_indices_ciudades_IV_trimestre_19.xls | investigaciones/boletines/mmcm/EMCM_Serie_indices_ciudades_IV_trimestre_19.xls | ac9c58e11f9a8356 |

## Movilidad (Google COVID-19 Community Mobility Reports) — descargado 2026-12-08

URL: https://www.gstatic.com/covid19/mobility/Region_Mobility_Report_CSVs.zip (solo archivos CO,
en data/raw/mobility/). Términos: los de Google para estos informes, no revisados en esta descarga.
Cita: Google LLC, "Google COVID-19 Community Mobility Reports",
https://www.google.com/covid19/mobility/ (consultado 2026-12-08).

| Archivo | sha256 (inicio) |
|---|---|
| 2020_CO_Region_Mobility_Report.csv | e3ba404d7b3d6a2c |
| 2021_CO_Region_Mobility_Report.csv | 79ff8de5e7746a7a |
| 2022_CO_Region_Mobility_Report.csv | f2c45485c3fc7932 |

## Lluvia, descargado 2026-12-08, `src/lluvia_download.py` y `src/lluvia_chirps.py`

- NOAA NCEI GHCN-Daily, estaciones COM00080028 (Barranquilla), COM00080022, COM00080009, CO000080222,
  COM00080110, CO000080259, COM00080094. URL: https://www.ncei.noaa.gov/data/global-historical-climatology-network-daily/access/<id>.csv
  Dominio público (NOAA).
- CHIRPS v2.0 (Funk et al. 2015, UCSB Climate Hazards Center), vía la API ClimateSERV
  (https://climateserv.servirglobal.net/api/), promedio diario sobre una caja por ciudad (ver
  `src/lluvia_chirps.py`). Dominio público (CHC: «CHIRPS data is in the public domain»; ver la sección de términos verificados).
- IDEAM, "Precipitación" (datos.gov.co, recurso s54a-sgyg), estación 0029045190, suma diaria por
  sensor. Descartado en el análisis (ver `docs/datos_lluvia.md`).

## Términos verificados (2026-12-08)

Consultados en línea el 2026-12-08. Las citas son textuales.

- **CHIRPS v2.0 (UCSB Climate Hazards Center).** <https://www.chc.ucsb.edu/data/chirps>:
  «To the extent possible under the law, Pete Peterson has waived all copyright and related or
  neighboring rights to CHIRPS.» y «CHIRPS data is in the public domain as registered with Creative
  Commons.» Dominio público (CC0), no CC BY 4.0. La misma página avisa: «Production of CHIRPS v2 will
  end after December 2026. Users are encouraged to transition to CHIRPS v3 to ensure continuity of
  operations.» Cita: Funk et al. (2015), *Scientific Data* 2, 150066, doi:10.1038/sdata.2015.66.
- **Iowa Environmental Mesonet (METAR).** <https://mesonet.agron.iastate.edu/disclaimer.php>: «The
  materials found on this website are in the public domain and may be used freely by anyone for any
  lawful purpose.» y «Attributing the Iowa Environmental Mesonet of Iowa State University would be
  appreciated.»
- **NOAA NCEI GHCN-Daily.** Ficha de metadatos
  <https://www.ncei.noaa.gov/access/metadata/landing-page/bin/iso?id=gov.noaa.ncdc:C00861>, campo «Use
  Constraints»: solo pide citar («Cite as: Menne, Matthew J., Imke Durre, Bryant Korzeniewski, Shelley
  McNeill, Kristy Thomas, Xungang Yin, Steven Anthony, Ron Ray, Russell S. Vose, Byron E.Gleason, and
  Tamara G. Houston (2012): Global Historical Climatology Network - Daily (GHCN-Daily), Version 3.
  [indicate subset used]. NOAA National Climatic Data Center…»); «Access Constraints» solo contiene la
  exención de responsabilidad («NOAA and NCEI make no warranty, expressed or implied, regarding these
  data…»). El readme (<https://www.ncei.noaa.gov/pub/data/ghcn/daily/readme.txt>) pide citar también
  Menne et al. (2012), *J. Atmos. Oceanic Technol.* 29, 897–910, doi:10.1175/JTECH-D-11-00103.1, y el
  DOI del conjunto, doi:10.7289/V5D21VHZ. Ninguna de las dos páginas dice textualmente «public domain»;
  es obra del gobierno de EE. UU. sin restricción de uso publicada.
- **Open-Meteo (Historical Weather API, ERA5/ERA5-Land).** <https://open-meteo.com/en/licence>: «API
  data are offered under Attribution 4.0 International (CC BY 4.0)»; «Attribution: You must give
  appropriate credit, provide a link to the licence, and indicate if changes were made.» Atribución
  habitual: «Weather data by Open-Meteo.com» con enlace. Términos del API gratuito,
  <https://open-meteo.com/en/terms>: «You may only use the free API services for non-commercial
  purposes.»; «Non-commercial use is defined as elaborated by creative commons.»; entre los ejemplos
  de uso no comercial: «Public research conducted at public institutions.»; entre los comerciales:
  «Undisclosed research at commercial entities.» Un investigador independiente que publica en abierto
  sin fines de lucro no figura en ninguna de las dos listas (zona gris, pero más cerca de la no
  comercial). La restricción afecta al uso del API, no a la licencia CC BY 4.0 de los datos.
- **Copernicus (ERA5).** Licencia «Licence to use Copernicus Products»,
  <https://cds.climate.copernicus.eu/licences/licence-to-use-copernicus-products>: «This Licence is free
  of charge, worldwide, non-exclusive, royalty free and perpetual.»; «Access to Copernicus Products is
  given for any purpose in so far as it is lawful». Cláusula 5.1.2: «Where the Licensee makes or
  contributes to a publication or distribution containing adapted or modified Copernicus Products, the
  Licensee shall provide the following or any similar notice: 'Contains modified Copernicus Climate
  Change Service information [Year]'». Cláusula 5.1.3: «Any such publication or distribution covered by
  clauses 5.1.1 and 5.1.2 shall state that neither the European Commission nor ECMWF is responsible for
  any use that may be made of the Copernicus information or data it contains.» (El PDF enlazado desde
  Open-Meteo devolvió «NoSuchKey»; se usó la página HTML del CDS.)
- **DANE.** <https://www.dane.gov.co/index.php/terminos-y-condiciones> (el pie de página de
  dane.gov.co enlaza a `/index.php/terrminos-y-condiciones-dane`, con el mismo texto): «2. Se autoriza
  el uso, aprovechamiento, transformación y análisis de la información contenida en esta portal,
  siempre y cuando se haga la siguiente cita textual: “Fuente: Departamento Administrativo Nacional de
  Estadística: www.dane.gov.co”.» También: «El DANE pone este material a disposición de los usuarios en
  forma individual, como licencia de usuario final, queda por lo tanto prohibida para la Entidad y sus
  servidores públicos toda comercialización o usufructo de este derecho de acceso.» y «El DANE se
  reserva el derecho a modificar estas condiciones de licencia para la información en cualquier momento
  y sin previo aviso.» Punto 12: el DANE «no cuenta a la fecha con una Política propia para derechos de
  autor» y remite a la Ley 23 de 1982 y normas posteriores. Los términos no mencionan expresamente la
  redistribución de las cifras por terceros; la autorización cubre uso, transformación y análisis con
  la cita textual. Las rutas probadas sin éxito (404):
  `/index.php/acerca-del-dane/informacion-institucional/terminos-y-condiciones`,
  `/index.php/politica-de-privacidad-y-condiciones-de-uso`; en datos.gov.co no se halló página de
  términos en `/stories/s/Terminos-y-condiciones/`.
- **Google COVID-19 Community Mobility Reports.** <https://www.google.com/covid19/mobility/>: «In order
  to download or use the data or reports, you must agree to the Google Terms of Service.»; «The
  Community Mobility Reports are no longer being updated as of 2022-10-15. All historical data will
  remain publicly available for research purposes.» Sin licencia abierta explícita: no se redistribuye.
- **orx_figstyle.py (OpenResearch).** Origen: `agent-skills/orx-figures/assets/orx_figstyle.py` de
  <https://github.com/alphaXiv/OpenResearch>; licencia del repositorio (API de GitHub y
  <https://raw.githubusercontent.com/alphaXiv/OpenResearch/main/LICENSE>): «MIT License / Copyright (c)
  2026 alphaXiv». Compatible con la licencia MIT del código; al redistribuirlo hay que conservar ese
  aviso de copyright y de permiso.

## Normales climatológicas de estación 1991-2020, descargado 2026-12-08, `src/normales_ideam.py`

- OMM, "WMO Climatological Standard Normals for 1991-2020" (NOAA NCEI Accession 0253808, v4.4,
  publicada 2024-06-12). Las hojas de Colombia las entregó el IDEAM (códigos de estación IDEAM).
  Carpeta: https://www.nodc.noaa.gov/archive/arc0216/0253808/4.4/data/0-data/Region-3-WMO-Normals-9120/Colombia/
  (subcarpetas `CSV/` y `XLS/`). Página del producto: https://www.ncei.noaa.gov/products/wmo-climate-normals
  Guardado sin modificar en `data/raw/ideam_normales/`. Datos públicos (NOAA/OMM).
- La normal 1991-2020 no aparece como archivo descargable en www.ideam.gov.co (búsqueda 2026-12-08);
  la colección 1981-2010 de la OMM en NCEI no incluye Colombia.

| Archivo (.csv y .xlsx) | sha256 csv (inicio) |
|---|---|
| Aeropuerto_E_Cortissoz__AUT__29045190 | 6ebab0dd856d509f |
| Aeropuerto_Simon_Bolivar_15015050 | b7ae9a8515e62ec5 |
| Aeropuerto_Rafael_Nunez_14015080 | 0895415c231b7006 |
| El_Dorado_Catam__AUT__21205791 | c45b0a0e64900e6d |
| Olaya_Herrera__AUT__27015330 | ac78b99d009875b9 |
| Aeropuerto_Jose_Maria_Cordova__AUT__23085270 | d0ceb2702b3d5ca7 |
| Aeropuerto_Alfonso_Bonilla_26075040 | f098e3df44606993 |
| Aeropuerto_Palonegro_23195502 | a670b299c53e0bac |
