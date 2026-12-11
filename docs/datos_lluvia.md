# Datos de lluvia: fuentes, validación y decisión

Descarga: **2026-12-08**. Reproducir:

```
uv run --locked python src/lluvia_download.py   # NOAA GHCN-Daily + telemetría IDEAM
uv run --locked python src/lluvia_chirps.py     # CHIRPS (ClimateSERV), ~30 min
uv run --locked python src/lluvia_qc.py
uv run --locked python src/lluvia_validar.py
uv run --locked python src/lluvia_clima.py
```

## 1. Decisión

| Uso | Fuente | Por qué |
|---|---|---|
| Clima comparado y análisis **mensual** | **CHIRPS v2** (promedio sobre el casco urbano) | Serie completa 1991-01 a 2026-09 en las 7 ciudades; mensualmente se parece a las estaciones (r = 0,73 a 0,93) |
| Análisis **diario** (arroyos) | Estación del aeropuerto (NOAA GHCN-Daily), solo días con dato | CHIRPS no reproduce el día a día (r = 0,16 a 0,33) |
| Descartado | Telemetría IDEAM (datos.gov.co), Open-Meteo/ERA5, NASA POWER | Ver sección 3 |

## 2. Validación de CHIRPS contra estaciones (`results/lluvia_validacion_resumen.csv`)

Solo meses en que la estación tiene ≥ 90 % de días con dato.

| Ciudad | Meses comparados | r mensual | Media estación (mm/mes) | Media CHIRPS | Sesgo | r diario |
|---|---|---|---|---|---|---|
| Barranquilla | 82 | 0,78 | 38,6 | 42,3 | +9 % | 0,19 |
| Cartagena | 65 | 0,76 | 59,4 | 67,9 | +14 % | 0,33 |
| Santa Marta | 46 | 0,74 | 43,0 | 59,0 | +37 % | 0,24 |
| Bogotá | 169 | 0,81 | 69,8 | 66,2 | −5 % | 0,23 |
| Medellín | 20 | 0,93 | 161,6 | 197,0 | +22 % | 0,25 |
| Cali | 134 | 0,77 | 64,4 | 112,4 | +75 % | 0,16 |
| Bucaramanga | 67 | 0,73 | 99,8 | 92,8 | −7 % | 0,31 |

- Para Barranquilla, la fuente principal, el sesgo es pequeño (+9 %).
- **Corrección (2026-12-08):** la estación NOAA de Barranquilla (COM00080028) registra solo ceros
  desde 2020 (lo detectó el análisis diario: METAR muestra lluvia esos días). Sus 17 meses 2020+
  (media 3 mm/mes) contaminaban la tabla de arriba. Usando solo meses hasta 2019: **r = 0,79 y
  sesgo +1 %** (65 meses). Las demás ciudades cambian poco (Bogotá r = 0,87; Cali sigue en +74 %).
  Para análisis diario de 2020 en adelante, usar METAR (`docs/resultados_diario.md`), no GHCN.
- Cali: la estación es el aeropuerto Alfonso Bonilla Aragón (Palmira, a unos 15 km), y la caja de
  CHIRPS cubre la ciudad, junto a la cordillera. Parte del +75 % es diferencia real de lugar.
  Lo de Cali debe decirse con cautela.
- Como el análisis usa **anomalías dentro de cada ciudad**, un sesgo constante no afecta los
  resultados; sí afectaría una comparación de niveles. La comparación entre ciudades se presenta
  con ese margen.

## 3. Fuentes descartadas

- **Telemetría IDEAM** (`s54a-sgyg`, estación Aeropuerto Ernesto Cortissoz - AUT 0029045190):
  datos crudos sin validar. 2018 suma 150.908 mm; 2023-2024 suman unos 3.700 a 4.200 mm en el
  pluviómetro (sensor 0240) y hay un segundo sensor (0257) con otros valores. Aun filtrando días
  completos, el promedio mensual da 292 mm frente a 39 mm de la estación NOAA, con r = −0,05.
  **No usar** sin el dato validado de DHIME (portal del IDEAM, descarga manual).
- **Open-Meteo/ERA5:** 1.418 mm/año en Barranquilla y 4.627 en Bucaramanga (2015-2024), poco
  creíbles.
- **NASA POWER:** en Barranquilla, 2015-2019 dio de 774 a 2.332 mm/año, frente a 390-1.153 mm en
  la estación.
- **NOAA GHCN-Daily** (reportes SYNOP de aeropuertos): bien para días sueltos, pero con muchos
  huecos (2008-2009 y 2021 casi vacíos; ver `results/lluvia_qc_anual.csv`). No sirve para totales
  anuales.

## 4. Clima comparado, normales 1991-2020 con CHIRPS (`results/clima_ciudades.csv`)

| Ciudad | Lluvia anual (mm) | Variación entre años (CV) | Días ≥ 1 mm | Días ≥ 10 mm | Meses con < 30 mm |
|---|---|---|---|---|---|
| **Barranquilla** | **710** | **35 %** | 121 | **17** | **5** |
| Bogotá | 794 | 17 % | 118 | 23 | 1 |
| Santa Marta | 820 | 38 % | 112 | 25 | 4 |
| Cartagena | 958 | 30 % | 137 | 27 | 3 |
| Bucaramanga | 1.034 | 11 % | 141 | 31 | 0 |
| Cali | 1.316 | 12 % | 140 | 46 | 0 |
| Medellín | 1.984 | 17 % | 197 | 78 | 0 |

Ciclo anual de Barranquilla (mm por mes): ene 2, feb 1, mar 4, abr 24, may 92, jun 76, jul 64,
ago 87, sep 109, oct 131, nov 97, dic 21. Una temporada seca de diciembre a abril y lluvias
concentradas en septiembre-noviembre.

Lectura (descriptiva, no causal): la premisa de que en Barranquilla llueve poco **se sostiene**.
Es la más seca de las siete, la más irregular entre años después de Santa Marta y la de menos días
de lluvia fuerte. Pero con un sesgo de unos ±10-20 %, la diferencia con Bogotá (794 mm) es pequeña.
**Corregido en la sección 4b:** las normales oficiales de estación no confirman que sea la más seca.

## 4b. Normales de estación (IDEAM/OMM)

Fuente: normales climatológicas estándar 1991-2020 que el IDEAM entregó a la OMM, publicadas por
NOAA NCEI (accesión 0253808 v4.4). Las 8 estaciones tienen 30 años con dato en todos los meses.
Reproducir: `uv run --locked python src/normales_ideam.py` → `results/normales_estaciones.csv`
(anual, mensual y días con ≥ 1 mm) y `results/normales_vs_chirps.csv`.

| Puesto (estación) | Ciudad | Estación (código IDEAM) | Lluvia anual estación (mm) | Días ≥ 1 mm estación | CHIRPS caja urbana (mm) | Puesto CHIRPS |
|---|---|---|---|---|---|---|
| 1 | Santa Marta | Aeropuerto Simón Bolívar (15015050) | **562** | **50** | 820 | 3 |
| 2 | Cali | Aeropuerto Alfonso Bonilla Aragón, Palmira (26075040) | 876 | 98 | 1.316 | 6 |
| 3 | Bogotá | El Dorado - CATAM (21205791) | 877 | 120 | 794 | 2 |
| 4 | **Barranquilla** | Aeropuerto Ernesto Cortissoz (29045190) | **920** | **61** | 710 | 1 |
| 5 | Cartagena | Aeropuerto Rafael Núñez (14015080) | 1.074 | 70 | 958 | 4 |
| 6 | Bucaramanga | Aeropuerto Palonegro, Lebrija (23195502) | 1.181 | 122 | 1.034 | 5 |
| 7 | Medellín | Aeropuerto Olaya Herrera (27015330) | 1.758 | 173 | 1.984 | 7 |

Medellín, otra estación: Aeropuerto José María Córdova, Rionegro (23085270), 2.009 mm y 190 días.

Ciclo anual de Barranquilla en la estación (mm): ene 1, feb 2, mar 2, abr 29, may 127, jun 87,
jul 88, ago 107, sep 174, oct 159, nov 115, dic 30. De enero a marzo caen 5 mm en total.

Conclusión:

- **Santa Marta, no Barranquilla, es la más seca de las siete** (562 mm, 50 días de lluvia al año).
  CHIRPS la sobreestima en un 46 %, como ya mostraba la validación (+37 %).
- Barranquilla tiene 920 mm, en el grupo intermedio, junto a Bogotá (877) y el aeropuerto de Cali
  (876); las tres quedan dentro de un 5 %. CHIRPS la subestima en un 23 %.
- Lo que sí distingue a Barranquilla es **cuántos días llueve**: 61 días con ≥ 1 mm al año, la
  segunda cifra más baja después de Santa Marta, frente a 120 en Bogotá y 173 en Medellín. La lluvia
  llega en pocos días y casi toda entre mayo y noviembre. CHIRPS duplica los días de lluvia en la
  costa (121 en Barranquilla), porque reparte la lluvia en lloviznas que la estación no registra.
- La frase del artículo debe pasar de "la ciudad más seca" a "una de las ciudades con menos días de
  lluvia, con una estación seca casi sin lluvia de diciembre a marzo".
- Consecuencia para la validación de la sección 2: la media mensual de GHCN en Barranquilla
  (38,6 mm, unos 460 mm/año) es la mitad de la normal oficial. Los reportes SYNOP de GHCN pierden
  lluvia en Barranquilla también antes de 2020, así que el "sesgo +9 %" de CHIRPS no significa que
  CHIRPS acierte el nivel. Los análisis por anomalías dentro de la ciudad no cambian por esto.

Salvedades:

- Son estaciones de aeropuerto, no promedios sobre el casco urbano. El Alfonso Bonilla Aragón está
  en Palmira, a unos 15 km de Cali y lejos de la cordillera; la ciudad recibe bastante más, así que
  el segundo puesto de "Cali" es de la estación, no de la ciudad. El Dorado está en el occidente de
  Bogotá, la parte más seca de la sabana. Palonegro está en Lebrija, en una meseta sobre Bucaramanga.
- El Cortissoz, Olaya Herrera, El Dorado y José María Córdova son hoy estaciones automáticas (AUT).
  La hoja no dice si la serie 1991-2020 junta la estación convencional con la automática ni cómo se
  rellenaron los huecos; la OMM solo publica la normal y el número de años.
- La normal 1981-2010 no se consiguió: la colección de la OMM en NCEI no trae Colombia y el portal del
  IDEAM no publica el archivo descargable.

## 5. Archivos

- `data/raw/lluvia/`: `ghcnd_*.csv` (NOAA), `chirps_*.json` (ClimateSERV), `ideam_0029045190_diario.json`
- `data/processed/lluvia_chirps_diaria.csv`: ciudad, fecha, mm (1991-01-01 a 2026-09-30, sin huecos)
- `data/processed/lluvia_mensual.csv`: mm, normal 1991-2020 del mes, anomalía (mm, %, z), días ≥ 10 y ≥ 30 mm
- `results/lluvia_qc_anual.csv`, `results/lluvia_validacion_*.csv`, `results/clima_*.csv`
