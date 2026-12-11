# Datos de comercio (DANE) y movilidad (Google)

Descarga: **2026-12-08**. Reproducir:

```
uv run --locked python src/dane_download.py
uv run --locked python src/dane_clean.py
```

Controles de calidad: `results/validacion_dane.txt` (0 controles fallidos).

## 1. Lo esencial

- **No existe una serie mensual continua de ventas para la ciudad de Barranquilla hasta 2026**
  en los archivos del DANE revisados.
- **2014-01 a 2019-12:** ciudad de Barranquilla (EMCM), solo **variación anual** mensual.
- **2013-I a 2019-IV:** ciudad de Barranquilla (EMCM), índices **trimestrales**.
- **2019-01 a 2026-09:** **departamento del Atlántico** (EMC rediseñada), índices mensuales.
  Atlántico no es lo mismo que Barranquilla: úsese como aproximación y dígase así.
- La única serie mensual por ciudad que llega de 2013 a 2026 es la de **Bogotá** (empalmada).
- No hay serie de comercio para **Cartagena** ni **Santa Marta**.

## 2. Fuentes

Base de las URL del DANE: `https://www.dane.gov.co/files/`

| Archivo (en `data/raw/dane/`) | Ruta tras la base | Contenido usado |
|---|---|---|
| `anex-EMC-ComercioalpormenorDep-sep2026.xlsx` | `operaciones/EMC/` | hojas 3.1, 3.2, 3.3: índices por departamento |
| `anex-EMC-SeriesIndiceEmpalmados-sep2026.xlsx` | `operaciones/EMC/` | hoja 2.1 (Bogotá); 1.1, 1.2, 1.5 (nacional) |
| `anexos_emcm_dic19.xlsx` | `investigaciones/boletines/mmcm/` | hojas 2.4, 2.5, 2.8: var. anual mensual de 5 ciudades |
| `anexos_emcm_dic17.xlsx` | `investigaciones/boletines/mmcm/` | solo para medir revisiones entre cortes |
| `EMCM_Serie_indices_ciudades_IV_trimestre_19.xls` | `investigaciones/boletines/mmcm/` | hojas 1.1, 1.2, 1.3: índices trimestrales de 5 ciudades |

Páginas de origen:
- EMC: https://www.dane.gov.co/index.php/estadisticas-por-tema/comercio-interno/encuesta-mensual-de-comercio-emc
- EMCM: https://www.dane.gov.co/index.php/estadisticas-por-tema/comercio-interno/encuesta-emcm

Movilidad: https://www.gstatic.com/covid19/mobility/Region_Mobility_Report_CSVs.zip
(solo se guardan `2020/2021/2022_CO_Region_Mobility_Report.csv` en `data/raw/mobility/`).

Ningún archivo supera 50 MB. El zip completo (98 MB) no se guarda; el script lo vuelve a bajar.

## 3. Cobertura

### Mensual: `data/processed/emc_ciudades.csv`

| `encuesta` | `nivel_geo` | `ciudad` | Periodo | Variables | `actividad` |
|---|---|---|---|---|---|
| EMCM | ciudad | Barranquilla, Bogotá D.C., Bucaramanga, Cali, Medellín | 2014-01 a 2019-12 (72 meses) | `ventas_reales_var_anual`, `ventas_nominales_var_anual`, `personal_ocupado_var_anual` | `total_45_47`, `div47`, `div45` |
| EMC | departamento | Atlántico, Antioquia, Bogotá D.C., Cundinamarca, Santander, Valle del Cauca, Otros departamentos | 2019-01 a 2026-09 (93 meses) | `ventas_reales_idx`, `ventas_nominales_idx`, `personal_ocupado_idx` (2019=100) | `total_45_47` y 7 grupos |
| EMC_empalmada | ciudad | Bogotá D.C. | 2013-01 a 2026-09 (165 meses) | los tres índices | `div47` |
| EMC_empalmada | nacional | Total nacional | 2013-01 a 2026-09 | los tres índices | ventas: `minorista_sin_vehiculos`, `minorista_sin_otros_vehiculos`; personal: `total_minorista` |

Columnas: `fecha, ciudad, variable, valor, base, fuente_archivo`, más `nivel_geo`, `actividad`,
`encuesta` y `celda` (hoja y celda de origen).
**Filtrar siempre por `encuesta`, `nivel_geo` y `actividad`**; si no, se mezclan series distintas
(por ejemplo, Bogotá aparece en las tres encuestas).

Grupos departamentales: `veh_nuevos_4511`, `autopartes_motos_4530_4541`,
`alimentos_no_especializados_471_472`, `hogar_informatica_474_475`,
`cultura_entretenimiento_476_4774`, `vestuario_calzado_4771_4772`, `farmacia_tocador_4773`.
El anexo departamental **no publica un subtotal de la división 47** (minorista sin vehículos)
ni un grupo de combustibles.

### Trimestral: `data/processed/emc_ciudades_trimestral.csv`

EMCM, cinco ciudades (incluida Barranquilla), 2013-Q1 a 2019-Q4, tres índices, base 2013=100,
actividad `total_45_47`.

### Diaria: `data/processed/movilidad_diaria.csv`

2020-02-15 a 2022-10-15 (974 días, sin días ausentes ni vacíos en `retail_recreation`).
Columnas: `fecha, region, retail_recreation, grocery_pharmacy, parks, transit_stations,
workplaces, residential, nivel_geo`.

- Nacional: Colombia.
- Departamentos: Atlántico, Bogotá D.C., Antioquia, Valle del Cauca, Bolívar, Santander.
- Municipios: **Barranquilla**, Soledad, Medellín, Cali, Bucaramanga.
- `Cartagena Province` (`nivel_geo=subregion`): etiqueta de Google; no comprobé que
  corresponda solo al municipio de Cartagena.

Los valores son % de cambio frente a una línea base (mediana del mismo día de la semana entre
el 3 de enero y el 6 de febrero de 2020, según la documentación de Google). Miden visitas, no
ventas.

## 4. Quiebres y advertencias

1. **EMCM → EMC (rediseño, 2019).** La EMCM medía ventas minoristas; la EMC incluye las ventas
   al por menor **y al por mayor** de las empresas comerciales. Además cambian la base (2013=100 →
   2019=100), la cobertura de vehículos y la geografía (ciudad → departamento). **No empalmar
   niveles.** El DANE solo publica empalme para el total nacional y Bogotá.
2. **Definiciones EMCM.** La nota del anexo dice que la división 45 incluye combustibles y la 47
   los excluye.
3. **Universo EMC.** Empresas con 10 o más personas ocupadas o ingresos desde 1.700 millones de
   2017 (actualizado con el IPC). **Quedan fuera las tiendas pequeñas y el comercio informal**,
   que pueden ser los más sensibles a los arroyos.
4. **El total departamental incluye vehículos** (división 45), que pesa mucho y se mueve por
   crédito e impuestos. Conviene probar también con los grupos de la división 47 (alimentos,
   vestuario, etc.).
5. **Cifras provisionales y revisiones.** La EMC se marca como provisional y cambia la historia
   en cada publicación. En la EMCM, comparando los cortes de diciembre 2017 y diciembre 2019,
   35 de 48 meses de Barranquilla cambiaron (media 0,31 pp; máximo 1,45 pp en 2017-10). Diciembre
   2017 pasó de −4,88 % a −3,47 %. Se usa el corte de 2019. Las cifras de prensa de 2018 pueden
   no coincidir.
6. **Consolidación empresarial.** La hoja 3.1 avisa que en algunos departamentos el índice
   reciente refleja una consolidación de empresas en el marco muestral (salto estructural). No
   dice cuáles departamentos ni desde cuándo. Revisar 2025-2026 antes de interpretar; en
   Atlántico, `cultura_entretenimiento` (+33 %) y `veh_nuevos` (+23 %) crecen mucho en
   ene-sep 2026 frente a ene-sep 2025.
7. **Pandemia.** Atlántico, ventas reales totales: −32,5 % anual en abril 2020 y rebotes de
   +25 % a +45 % en meses de 2021 y 2022 (efecto base y reapertura). Tratar 2020-2021 aparte.
8. **Estacionalidad.** Diciembre es muy alto; usar variación anual o efectos fijos de mes.
9. **Error muestral.** Los anexos traen coeficientes de variación; no se extrajeron.

## 5. Validación

- Sin duplicados, huecos de meses ni valores vacíos en las series de comercio.
- Promedio 2019 de todos los índices 2019=100: 100,000. Promedio 2013 de los trimestrales: 100,000.
- EMCM mensual contra trimestral: la variación anual del índice trimestral difiere del promedio
  de las tres variaciones mensuales en 0,05 pp de media (máximo 0,67 pp).
- Bogotá empalmada contra EMCM `div47`, 2014-2018: variaciones anuales idénticas (0,000 pp,
  60 meses, en las tres variables).
- 2019, ventas reales, cociente trimestre/promedio anual, Barranquilla (EMCM) contra Atlántico
  (EMC): 0,915/0,905, 0,941/0,938, 0,991/0,989, 1,153/1,169. El perfil estacional se parece;
  son solo cuatro puntos y no prueban que Atlántico siga a Barranquilla mes a mes.

Comprobación contra las celdas originales:

| Serie | Fecha | Valor | Archivo y celda |
|---|---|---|---|
| Atlántico, ventas reales, total | 2026-09 | 138,5519 | `anex-EMC-ComercioalpormenorDep-sep2026.xlsx`, `3.2!L102` |
| Barranquilla, ventas reales, var. anual total | 2014-01 | 9,8744 % | `anexos_emcm_dic19.xlsx`, `2.5!D12` |
| Barranquilla, ventas reales, índice trimestral | 2013-Q1 | 90,9714 | `EMCM_Serie_indices_ciudades_IV_trimestre_19.xls`, `1.2!C10` |

## 6. Sugerencia de uso

- **Serie de tiempo de Barranquilla:** variación anual 2014-2019 (ciudad) y, por separado,
  variación anual 2020-2026 calculada con el índice de Atlántico. Si se juntan, incluir un
  indicador de fuente y no interpretar el cambio de nivel.
- **Panel:** 2014-2019 con 5 ciudades; 2020-2026 con 6 departamentos (más "Otros", que no sirve
  para cruzar con lluvia).
- No se reconstruyó un índice mensual de Barranquilla para 2013-2019. Se podría estimar con
  desagregación temporal (índice trimestral más variaciones mensuales), pero sería un dato
  estimado, no oficial.

## 7. No obtenido

- **Ventas mensuales por ciudad 2020-2026:** los anexos vigentes de la EMC revisados solo dan
  departamentos, nacional y la serie de Bogotá.
- **Área metropolitana como tal:** las series EMCM dicen "ciudad"; no revisé en la metodología
  qué municipios incluyen.
- **GEIH, empleo en comercio por ciudad:** `anex-GEIH-oct2026.xlsx` trae la rama de actividad
  para agregados (por ejemplo, 23 ciudades juntas), y la hoja con esa rama no lista
  Barranquilla. Se dejó fuera por ser secundario; quedarían por revisar otros anexos o los
  microdatos.
