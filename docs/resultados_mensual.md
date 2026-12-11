# Resultados: lluvia y ventas mensuales del comercio (v1, 2026-12-08)

Reproducir: `uv run --locked python src/analisis_mensual.py`, luego `analisis_mensual_profundo.py`,
`temperatura.py`, `analisis_mensual_canales.py`, `analisis_mensual_influencia.py`,
`analisis_mensual_feriados.py`. Todas las cifras salen de `results/mensual_*.csv`.

## 1. Pregunta y especificación (fijada antes de ver resultados)

¿Los meses más lluviosos (o más secos) de lo normal cambian las ventas reales del comercio?

    g_ct = b1·z_ct + b2·z_c,t-12 + efecto fijo de ciudad + efecto fijo de mes-año + error

- `g`: variación anual (%) de las ventas reales (DANE).
- `z`: anomalía estandarizada de lluvia del mes frente a la normal 1991-2020 de ese mes y esa ciudad
  (CHIRPS). `z = 1` es un mes una desviación estándar más lluvioso de lo normal.
- Los efectos fijos de mes-año absorben lo que afecta a todas las ciudades a la vez (economía nacional,
  pandemia, Navidad). El efecto de la lluvia sale de lo que le pasa a una ciudad **frente a las demás**
  el mismo mes.
- Errores agrupados por mes. Variante solo-Barranquilla: con el crecimiento promedio de las otras ciudades
  como control, efectos de mes del año y errores HAC.

Muestras:
- **A (2014-2019):** 5 ciudades, encuesta EMCM: Barranquilla, Bogotá, Medellín, Cali, Bucaramanga.
- **B (2020-2026):** 5 departamentos, encuesta EMC: Atlántico, Bogotá, Antioquia, Valle, Santander. Solo
  empresas grandes. Principal sin pandemia (excluye 2020-03 a 2021-12).

## 2. Resultado principal: la lluvia casi no mueve las ventas mensuales

`results/mensual_coeficientes.csv`, `results/mensual_mde.csv`

| Muestra | Efecto de 1 desv. est. más de lluvia (pp de crecimiento anual) | IC 95 % | Efecto mínimo detectable |
|---|---|---|---|
| A: 5 ciudades, total | +0,15 | −0,31 a +0,60 | 0,65 |
| B: 5 departamentos, total, sin pandemia | −0,06 | −0,45 a +0,33 | 0,55 |
| B: con pandemia | −0,25 | −0,64 a +0,15 | 0,57 |
| A: empleo en comercio | +0,05 | −0,28 a +0,38 | 0,47 |
| B: empleo en comercio | −0,01 | −0,27 a +0,25 | 0,37 |

Para poner los números en escala: el crecimiento anual de las ventas varía con una desviación estándar
de 3,5 a 6 pp por ciudad en 2014-2019, y de 9 a 14 pp en 2020-2026 (`results/mensual_descriptivo.csv`).
**Un mes anormalmente lluvioso o seco mueve las ventas menos de medio punto.** El estudio tiene potencia
para descartar efectos de más de ~0,6 pp por desviación estándar.

Tampoco hay efecto en:
- meses muy secos (z < −1) o muy lluviosos (z > 1) por separado;
- los días con ≥ 30 mm de lluvia en el mes;
- la lluvia del mes anterior;
- ninguno de los 7 grupos de comercio del DANE (alimentos, vestuario, hogar, farmacia, cultura, vehículos,
  autopartes) después de corregir por pruebas múltiples.

**Pruebas múltiples:** de 45 coeficientes de interés, 4 tienen p < 0,05 (por azar se esperarían unos 2) y
**ninguno sobrevive** a la corrección de Benjamini-Hochberg (q < 0,10)
(`results/mensual_coeficientes_qBH.csv`).

## 3. La única señal: Barranquilla 2014-2019, comercio minorista sin vehículos

En Barranquilla, los meses más lluviosos de lo normal tuvieron **un poco más** de ventas minoristas sin
vehículos ni combustibles (división 47). Va en la dirección de la premisa del autor y es contraria a la
literatura internacional, donde la lluvia reduce ventas.

| Prueba | Efecto (pp por 1 desv. est.) | p | Archivo |
|---|---|---|---|
| Barranquilla sola, base | +1,03 | 0,018 | `mensual_barranquilla_influencia.csv` |
| Permutación de años (500 veces) | +1,03 | 0,04 | `mensual_permutacion.csv` |
| Con controles de calor, humedad y viento | +1,47 | 0,001 | `mensual_canales_clima.csv` |
| Con Semana Santa y Carnaval | +1,06 | 0,008 | `mensual_barranquilla_feriados.csv` |
| Además sin marzo 2017 (el mes más influyente) | +0,77 | 0,010 | `mensual_barranquilla_feriados.csv` |
| Sin los 5 meses más influyentes | +0,87 | 0,004 | `mensual_barranquilla_influencia.csv` |
| Sin 2015-2016 (El Niño + caída del petróleo) | +0,38 | 0,44 | `mensual_barranquilla_influencia.csv` |
| Sin 2017 | +0,32 | 0,28 | `mensual_barranquilla_influencia.csv` |
| Panel 5 ciudades (div47) | +0,42 | 0,009 (permutación 0,008) | `mensual_permutacion.csv` |
| Panel sin Barranquilla | +0,24 | 0,18 | `mensual_div47_sin_una_ciudad.csv` |
| Atlántico 2020-2026 (EMC, total) | −0,03 | 0,88 | `mensual_coeficientes.csv` |

Lectura:
- La señal es **frágil**. Depende de 2015-2017, no se ve en el total con vehículos tras controlar
  festivos (+0,24, p = 0,28) y **no reaparece en 2020-2026**. Aunque esa encuesta no es igual: es
  departamental, solo de empresas grandes e incluye ventas al por mayor.
- Su tamaño, ~1 pp por desviación estándar, es pequeño frente a la variación normal de ~4 pp.
- Conclusión honesta: **posible efecto positivo pequeño en el comercio minorista de Barranquilla, no
  confirmado**.

## 4. Canal del clima: ni el calor ni la brisa lo explican

`results/mensual_canales_clima.csv`, `results/temperatura_validacion.csv`

- En Barranquilla, la anomalía de lluvia del mes casi no se relaciona con la de temperatura máxima
  (r = −0,03, 1991-2026). Sí con humedad (+0,34) y viento (−0,22): los meses lluviosos tienen menos
  brisa.
- El efecto de la temperatura cambia de signo entre periodos (+0,47 pp en 2014-2019, −0,58 a −1,07 en
  2020-2026). No es un hallazgo estable.
- Validación: ERA5 subestima la temperatura máxima de Barranquilla en 4,7 °C, porque la celda incluye
  mar. Pero sus anomalías siguen a las de la estación (r = 0,61).

## 5. Escala anual (años secos frente a años lluviosos)

`results/mensual_anual.csv`: el crecimiento de cada ciudad frente al promedio de las demás no se
relaciona con la lluvia del año (+0,5 pp por desviación estándar, p = 0,40-0,46, n = 30 y 20).
Barranquilla en 2015, el año más seco de la muestra (z = −1,72, El Niño), creció 0,55 pp menos que las
otras ciudades: en la dirección de la premisa, pero es un solo año.

## 6. Qué significa para el artículo

1. **"Llueve poco" (H1):** cierto en lo climático (ver `docs/datos_lluvia.md`). Pero las variaciones de la
   lluvia **no** dejan huella clara en las ventas mensuales del comercio formal. Que la poca lluvia frene
   la economía de la ciudad en el largo plazo no se puede probar con estos datos (una sola ciudad, muchos
   factores juntos).
2. **El comercio formal grande está adaptado al clima de la ciudad:** ni los meses secos ni los lluviosos
   cambian sus ventas de forma apreciable.
3. **Lo que queda por medir es el día a día:** un aguacero con arroyos dura horas. En un mes, ese efecto se
   puede compensar con compras en otros días, y la encuesta mensual no lo ve. Eso lo responde el análisis
   diario (`docs/resultados_diario.md`).

## 7. Límites

- La encuesta del DANE cubre empresas grandes; las tiendas de barrio y el comercio informal no están.
- 2020-2026 es departamental (Atlántico ≠ Barranquilla), incluye ventas al por mayor y un periodo de
  choques grandes.
- CHIRPS tiene error en el nivel (en Barranquilla, +9 % frente a la estación). En anomalías, la
  correlación mensual con la estación es 0,78.
- Cinco unidades por panel: la inferencia agrupada por mes y la permutación se reportan juntas por eso.

## 8. Actualización tras la revisión final (Fable 5.2, 2026-12-08)

Las cifras de las secciones anteriores quedan como registro histórico. Las vigentes están en
`paper/paper.tex` y en los CSV regenerados:
- Bootstrap salvaje por unidad corregido (B = 9.999): A total p = 0,27; A div. 47 p = 0,13; B p = 0,68
  (`mensual_inferencia.csv`). EMD con Driscoll-Kraay: A 0,46; B 0,64.
- Modelo solo-Barranquilla con HAC(12) en meses de calendario y corrección de muestra pequeña: total +0,61
  (p = 0,059); div. 47 +1,03 (IC 0,05 a 2,01; p = 0,040); sin 2015-2016 p = 0,55; temporada seca p = 0,22
  (`mensual_barranquilla_influencia.csv`, `_feriados.csv`, `_canales_clima.csv`).
- Permutaciones (1.999, p = (1+#)/(1+B)): div. 47 panel p = 0,010; Barranquilla div. 47 p = 0,041
  (`mensual_permutacion.csv`).
- Anomalías acotadas a ±3: B coef. −0,04, EMD 0,87 (`mensual_z_acotada.csv`); medidas alternativas en
  `mensual_anomalia_alternativa.csv`.
- Placebo con la lluvia del mes siguiente: A +0,37 (p = 0,054); B +0,11 (p = 0,64).
- Validación de CHIRPS contra GHCN cortada a 2019: Barranquilla 65 meses, r = 0,79, +1 %; r diario 0,17-0,36.
  Frente a las normales IDEAM, CHIRPS subestima a Barranquilla en un 23 % (`normales_vs_chirps.csv`).
