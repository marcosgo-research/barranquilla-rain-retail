# Lluvia fuerte y visitas al comercio: análisis diario (H2 y H4)

Fecha: **2026-12-08**. Reproducir:

```
uv run --locked python src/lluvia_metar.py            # descarga METAR (IEM) y arma la serie diaria
uv run --locked python src/lluvia_metar.py --validar  # compara con NOAA GHCN-Daily
uv run --locked python src/analisis_diario.py         # modelos, tablas y figuras
```

**Pregunta.** Un día de lluvia fuerte en Barranquilla (cuando corren los arroyos), ¿cuánto caen
las visitas a comercio y recreación? ¿Se recupera esa caída en los días siguientes o se pierde?

## 1. En resumen

- **El día de lluvia fuerte, las visitas a comercio y recreación caen 3,9 puntos de la línea base
  de Google** (IC 95 %: −5,8 a −2,1; N = 955 días, 124 con lluvia fuerte). Como en el periodo las
  visitas estaban en promedio 16 % por debajo de la línea base, eso es **cerca de 5 % menos
  visitas** ese día. Sin 2020 la caída es de 5,0 pp.
- **No hay señal de recuperación.** Los días siguientes no muestran un rebote: ningún rezago de
  +1 a +7 es positivo y significativo, y el acumulado de la semana es −8,2 pp (IC −20,3 a +4,0).
  Con este intervalo no se descarta que todo se recupere, pero el punto estimado apunta a
  **pérdida, no a aplazamiento**. Con efectos fijos de mes en lugar de semana, el acumulado es
  −6,5 pp (IC −11,3 a −1,7).
- **Advertencia: el placebo no pasa del todo.** La víspera de un día de lluvia fuerte las visitas
  ya bajan 2,2 pp (IC −4,1 a −0,3); la prueba conjunta de los tres adelantos da p = 0,02. Parte
  de lo que se atribuye al día de lluvia puede ser el clima lluvioso de esos días (lluvias más
  suaves la noche anterior, nubosidad, alertas). Tómese el −3,9 como la caída asociada a
  **episodios** de lluvia fuerte, no como un efecto causal limpio de un aguacero aislado.
- **Supermercados y farmacias también caen (−4,6 pp)**, transporte −4,0 pp, parques −6,8 pp, y
  la permanencia en casa sube 0,5 pp. Lugares de trabajo no cambian de forma significativa.
- **¿Es Barranquilla más sensible que otras ciudades?** Su caída (−3,9) es la mayor del grupo
  con la misma definición de lluvia (Bogotá −2,4; Medellín −2,3 con lluvia de Rionegro; Cali
  −1,2; Bucaramanga −0,7), pero **ninguna diferencia es estadísticamente significativa**
  (p de 0,15 a 0,45). Con la lluvia más intensa (+RA, +TSRA) Bogotá cae tanto como Barranquilla
  (−4,6 frente a −4,1). La evidencia es sugestiva, no concluyente.

## 2. Datos construidos

### 2.1 Lluvia diaria a partir de METAR (`src/lluvia_metar.py`)

CHIRPS no sirve para el día a día (r = 0,16 a 0,33 contra estaciones, ver
`docs/datos_lluvia.md`), y el GHCN del aeropuerto tiene huecos. Se armó una serie diaria con
los reportes METAR/SPECI horarios del Iowa Environmental Mesonet
(`https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py`, descargados el 2026-12-08, hora
local America/Bogota).

| Ciudad | Aeropuerto (OACI) | Horas con reporte por día (mediana) | Días con cobertura suficiente* |
|---|---|---|---|
| Barranquilla | Ernesto Cortissoz (SKBQ, Soledad) | 24 | 99,7 % |
| Bogotá D.C. | El Dorado (SKBO) | 24 | 99,9 % |
| Cali | Alfonso Bonilla Aragón (SKCL, Palmira) | 24 | 99,8 % |
| Bucaramanga | Palonegro (SKBG, Lebrija) | 16 (solo de día) | 94,4 % |
| Medellín | Olaya Herrera (SKMD) | 12 (solo de día) | 61,4 % (2021: 16 %) |
| Medellín, respaldo | José María Córdova (SKRG, Rionegro, ~25 km y 2.100 m) | 24 | 99,6 % |

\* Al menos 75 % de las horas de un día típico de la estación. Días sin cobertura quedan vacíos.

Variables por día local (`data/processed/lluvia_metar_diaria.csv`, 2019-12-01 a 2022-10-31):

- `horas_lluvia`: horas con lluvia o llovizna presente (RA, DZ, SHRA, TSRA, con cualquier
  intensidad) o con lluvia reciente (RERA, RESHRA, RETSRA).
- `llovio`: `horas_lluvia` ≥ 1.
- **`lluvia_fuerte`** (variable principal): algún reporte con +RA, +SHRA, +TSRA, +DZ o TSRA
  (tormenta con lluvia moderada). No cuenta −TSRA.
- `lluvia_intensa`: algún reporte con +RA, +SHRA o +TSRA (solo lluvia marcada como fuerte).
- `n_reportes`, `horas_reporte`, `cobertura_ok`; y para diagnóstico `fuerte_diurna` (06:00 a
  20:59), `fuerte_madrugada` (00:00 a 05:59), `lluvia_noche` (cualquier lluvia de 18:00 a 23:59).

Los METAR de Colombia **no traen milímetros** (`p01i` es siempre 0), así que la serie mide
presencia, duración e intensidad reportada, no cantidad.

En Barranquilla, entre el 15-feb-2020 y el 15-oct-2022, hubo **124 días con lluvia fuerte**
(unos 45 por año) y 72 con lluvia intensa. Por mes (días de lluvia fuerte en un mes promedio,
2020-2022): ene-mar 0; abr 2; may 4; **jun 9**; jul 2; **ago 9; sep 8; oct 7**; nov 3; dic 0,5.

### 2.2 Validación de METAR contra NOAA GHCN-Daily (`results/diario_validacion_metar_ghcn.csv`)

**Alineación de fechas.** El GHCN de estas estaciones fecha la lluvia al día en que termina la
acumulación (12 UTC = 7 a. m. local). La mejor coincidencia en todas las ciudades es METAR del
día *t* contra GHCN del día *t + 1* (`desfase_dias = 1`); con desfase 0 la concordancia baja
mucho (Barranquilla: días ≥ 10 mm detectados 54 % frente a 96 %). Las cifras siguientes usan
desfase 1.

**Hallazgo importante sobre el GHCN de Barranquilla.** De 2020 a 2024, la estación COM00080028
**solo registra ceros**: 376 días con dato en 2020-2022 y ninguno con lluvia > 0 (2015-2019 sí
tenía 31 a 77 días con lluvia por año). Los días con lluvia faltan: METAR marca lluvia en 41 %
de los días sin dato en GHCN, frente a 10 % de los días con dato. Es decir, **los huecos del GHCN
no son días secos; son, sobre todo, los días con lluvia.** El GHCN de Barranquilla de 2020 en
adelante no sirve para medir lluvia diaria (ni mensual), y por eso se validó con 2016-2019.

| Ciudad (periodo) | Días comparados | Días GHCN ≥ 10 mm | …con lluvia en METAR | …con lluvia fuerte en METAR | Días secos en METAR con GHCN = 0 mm | con GHCN < 1 mm | mm GHCN (mediana) en días de lluvia fuerte / intensa |
|---|---|---|---|---|---|---|---|
| **Barranquilla (2016-2019)** | 1.252 | 72 | **95,8 %** | 75,0 % | **96,8 %** | 98,5 % | 9,9 / 21,1 |
| Bogotá (2020-2022) | 468 | 38 | 94,7 % | 28,9 % | 88,5 % | 93,0 % | 8,4 / 18,0 |
| Cali (2020-2022) | 478 | 33 | 93,9 % | 51,5 % | 80,1 % | 89,6 % | 5,6 / 10,9 |
| Bucaramanga (2020-2022) | 471 | 51 | 70,6 % | 15,7 % | 78,7 % | 85,2 % | 9,9 / 14,0 |
| Medellín, SKMD (2020-2022) | 455 | 68 | 82,4 % | 14,7 % | 70,6 % | 77,7 % | 15,0 / 15,0 |

Lectura: en Barranquilla METAR detecta casi todos los días de lluvia importante y casi nunca
marca seco un día lluvioso. Un día de "lluvia fuerte" en METAR corresponde a unos 10 mm
(mediana) y uno de "lluvia intensa" a unos 21 mm, que es el orden de magnitud que hace correr
arroyos. En Bucaramanga y Medellín (Olaya Herrera) la concordancia es menor porque esas
estaciones no reportan de noche.

En las otras ciudades los huecos del GHCN tampoco son días secos: METAR marca lluvia en una
proporción parecida de días con y sin dato (Bogotá 64 % frente a 57 %; Cali 46 % frente a 54 %).

## 3. Especificación (fijada antes de ver resultados)

$$
y_t = \beta H_t + \sum_{k=1}^{7}\gamma_k H_{t-k} + \sum_{k=1}^{3}\delta_k H_{t+k}
      + \text{EF día de semana} + \text{EF semana} + \text{festivo}_t + e_t
$$

- $y_t$: % de cambio de visitas frente a la línea base de Google (mediana del mismo día de la
  semana, 3-ene a 6-feb de 2020). Serie del municipio de Barranquilla, 15-feb-2020 a 15-oct-2022.
- $H_t$: `lluvia_fuerte` de SKBQ. Días sin cobertura METAR (en t, en los rezagos o adelantos)
  quedan fuera (19 días).
- EF de semana (lunes a domingo): absorben las fases de cierre y apertura por la pandemia.
- Festivos nacionales de Colombia (paquete `holidays` 0.110) y los cuatro días de Carnaval
  (22 a 25 de febrero de 2020; 26 de febrero a 1 de marzo de 2022; en 2021 no hubo).
- Errores Newey-West con 7 rezagos.
- $\beta$: efecto el mismo día. Acumulado 0 a 7: $\beta + \sum\gamma_k$; si es ≈ 0, lo perdido se
  recupera en la semana (H4). Adelantos $\delta_k$: placebo.

**Cambios y añadidos después de ver resultados** (registrados aquí, el modelo principal no cambió):

1. Diagnóstico `diag_control_lluvia_dia`: se añadió como control la lluvia de cualquier
   intensidad del día *t* y la lluvia de la noche de *t* (18:00 a 23:59), porque el adelanto
   *t + 1* salió negativo y 35 % de los días anteriores a uno de lluvia fuerte tienen lluvia de
   noche (frente a 15 % en general).
2. Diagnóstico `diag_fuerte_diurna`: lluvia fuerte solo entre 06:00 y 20:59.
3. Se agregó la estación SKRG (Rionegro) como respaldo para Medellín al ver la poca cobertura de
   Olaya Herrera; se decidió antes de correr los modelos de ciudades.
4. Las definiciones de `lluvia_fuerte` (sin −TSRA) y `lluvia_intensa` se fijaron al construir la
   serie, antes de los modelos.

## 4. Resultados

Tablas completas: `results/diario_coeficientes.csv` (todos los coeficientes con IC 95 %, N y
muestra) y `results/diario_resumen.csv` (una fila por modelo).

### 4.1 Barranquilla, comercio y recreación (modelo principal)

![Efecto por día alrededor de la lluvia fuerte](../results/diario_fig_evento_barranquilla.png)

| Término | Coef. (pp) | IC 95 % | p |
|---|---|---|---|
| Día −3 (lluvia en 3 días) | +1,04 | −0,45 a +2,54 | 0,17 |
| Día −2 | −0,25 | −1,78 a +1,28 | 0,75 |
| Día −1 (lluvia mañana) | **−2,16** | −4,06 a −0,25 | 0,03 |
| **Día de lluvia (β)** | **−3,94** | **−5,82 a −2,06** | < 0,001 |
| Día +1 | +0,50 | −1,25 a +2,25 | 0,57 |
| Día +2 | −0,61 | −2,90 a +1,68 | 0,60 |
| Día +3 | −0,37 | −2,51 a +1,77 | 0,73 |
| Día +4 | −0,03 | −2,38 a +2,33 | 0,98 |
| Día +5 | −0,63 | −2,86 a +1,61 | 0,58 |
| Día +6 | −2,40 | −4,04 a −0,75 | 0,004 |
| Día +7 | −0,71 | −2,14 a +0,72 | 0,33 |
| **Acumulado 0 a +7** | **−8,18** | −20,34 a +3,97 | 0,19 |
| Acumulado +1 a +7 | −4,25 | −15,52 a +7,03 | 0,46 |
| Suma de adelantos −1 a −3 | −1,36 | −5,35 a +2,63 | 0,50 (conjunta: p = 0,02) |

N = 955 días; 124 con lluvia fuerte. Media de la variable: −16,0.

El día +6 negativo no tiene explicación clara; con 11 coeficientes, uno o dos significativos al
5 % pueden salir por azar.

### 4.2 Otras variables de movilidad (Barranquilla, lluvia fuerte)

| Movilidad | Día de lluvia (pp) | IC 95 % | Acumulado 0 a +7 | IC 95 % | p adelantos (conjunta) |
|---|---|---|---|---|---|
| Comercio y recreación | −3,94 | −5,82 a −2,06 | −8,18 | −20,34 a +3,97 | 0,02 |
| Supermercados y farmacias | −4,61 | −7,15 a −2,06 | −11,83 | −26,31 a +2,65 | 0,12 |
| Estaciones de transporte | −3,95 | −7,79 a −0,11 | −12,79 | −37,95 a +12,36 | 0,07 |
| Lugares de trabajo | −1,68 | −4,05 a +0,70 | −2,51 | −17,22 a +12,20 | 0,27 |
| Residencial | **+0,51** | +0,08 a +0,93 | +0,15 | −3,17 a +3,46 | 0,44 |
| Parques | −6,75 | −8,79 a −4,71 | −12,81 | −24,85 a −0,76 | 0,06 |

El patrón es coherente: la gente se queda en casa (residencial sube) y sale menos a todo lo
demás; el trabajo casi no se mueve, así que lo que se deja de hacer son salidas opcionales.

### 4.3 Intensidad y robustez (comercio y recreación)

| Variante | N | Días con lluvia | Día de lluvia (pp) | IC 95 % | Acumulado 0 a +7 | p adelantos |
|---|---|---|---|---|---|---|
| Principal (lluvia fuerte) | 955 | 124 | −3,94 | −5,82 a −2,06 | −8,18 | 0,02 |
| Lluvia intensa (+RA, +TSRA) | 955 | 72 | −4,11 | −6,86 a −1,37 | −6,10 | 0,14 |
| Cualquier lluvia | 955 | 292 | −2,68 | −4,32 a −1,05 | −5,71 | 0,42 |
| Por hora de lluvia | 955 | — | −0,94 por hora | −1,21 a −0,67 | −1,84 (p = 0,01) | 0,05 |
| Sin 2020 | 653 | 89 | −5,00 | −7,48 a −2,53 | −8,95 | 0,03 |
| EF de mes en vez de semana | 955 | 124 | −4,08 | −5,63 a −2,54 | **−6,53 (IC −11,3 a −1,7)** | 0,02 |
| Soledad (lluvia SKBQ) | 955 | 124 | −6,06 | −8,73 a −3,38 | −14,03 | 0,02 |
| Atlántico (lluvia SKBQ) | 955 | 124 | −4,26 | −6,22 a −2,30 | −9,42 | 0,03 |
| Diagnóstico: control lluvia del día y de la noche | 955 | 124 | −3,07 | −5,06 a −1,08 | −7,06 | 0,05 |
| Diagnóstico: lluvia fuerte solo de día | 955 | 112 | −3,00 | −5,02 a −0,98 | −4,27 | 0,03 |

- La caída del mismo día es estable: entre −3 y −6 pp en todas las variantes.
- Más horas de lluvia, más caída: cerca de 1 pp por hora.
- En Soledad (municipio vecino, donde queda el aeropuerto) la caída es mayor (−6,1 pp); no se probó por qué.
- El adelanto (víspera) sigue negativo aun controlando la lluvia de la noche anterior.
  No se pudo explicar con los datos disponibles.

### 4.4 Comparación entre ciudades

![Efecto el mismo día por ciudad](../results/diario_fig_ciudades.png)

Comercio y recreación, el mismo día, con la lluvia del aeropuerto de cada ciudad
(`results/diario_comparacion_ciudades.csv`):

| Ciudad | Días con lluvia fuerte | Día de lluvia fuerte (pp) | IC 95 % | Barranquilla menos la ciudad | p | Lluvia intensa (pp) |
|---|---|---|---|---|---|---|
| **Barranquilla** | 124 | **−3,94** | −5,82 a −2,06 | — | — | −4,11 |
| Bogotá D.C. | 85 | −2,44 | −4,74 a −0,15 | −1,49 | 0,32 | −4,60 |
| Medellín (lluvia de Rionegro) | 147 | −2,27 | −4,46 a −0,08 | −1,67 | 0,26 | −4,39 |
| Medellín (Olaya Herrera) | 18 | −1,68 | −7,27 a +3,91 | −2,26 | 0,45 | +1,40 (7 días) |
| Cali | 103 | −1,20 | −4,43 a +2,03 | −2,74 | 0,15 | −1,66 |
| Bucaramanga | 42 | −0,72 | −4,80 a +3,36 | −3,22 | 0,16 | +1,45 |

Sin 2020, Barranquilla −5,0 frente a Bogotá −2,5, Cali −2,8, Bucaramanga −1,6 (diferencias
con p de 0,17 a 0,37).

Lectura: el orden va en la dirección de la hipótesis de Roth Tran (donde llueve menos, la lluvia
pesa más), pero los intervalos se traslapan y con lluvia intensa Bogotá y Medellín caen tanto
como Barranquilla. **No se puede afirmar con estos datos que Barranquilla sea más sensible.**
La prueba de diferencias supone independencia entre modelos (aproximación).

## 5. Interpretación y límites

- **Asociación, no causalidad probada.** La lluvia es exógena a las decisiones de compra, lo
  que ayuda. Pero el adelanto negativo indica que los días de lluvia fuerte llegan dentro de
  episodios lluviosos que ya reducen la movilidad la víspera. El efecto de "un día de
  arroyo" queda entre −2 pp (exceso sobre la víspera) y −6 pp (día y víspera juntos).
- **Movilidad no es ventas.** Google mide visitas de usuarios de Android con historial de
  ubicación a lugares de comercio y recreación (incluye restaurantes, centros comerciales,
  cines). No mide el gasto por visita, ni las ventas en línea o a domicilio, que pueden
  compensar. Una caída de visitas no implica una caída igual de ventas.
- **Periodo de pandemia.** 2020-2022 tuvo cierres, pico y cédula, toques de queda y miedo al
  contagio. Los efectos fijos de semana absorben esas fases, y sin 2020 el resultado se
  mantiene (−5,0 pp), pero los hábitos de compra de esos años pueden no ser los de hoy.
- **Recuperación (H4).** Con efectos fijos de semana, el acumulado de la semana es muy
  impreciso (IC de ±12 pp), porque estos efectos fijos absorben buena parte de la variación
  semanal. No hay ningún rebote visible en +1 a +3, y con efectos fijos de mes el acumulado es
  negativo y significativo (−6,5 pp). Lo más honesto: **no hay evidencia de recuperación;
  la evidencia de pérdida neta es moderada**.
- **Lluvia medida en el aeropuerto**, en Soledad, a unos 10 km del centro. Un aguacero puede
  caer en una parte de la ciudad y no en el aeropuerto, lo que atenúa los efectos.
- **No hay lista de días de arroyo** de prensa; "lluvia fuerte" en METAR (unos 10 mm en
  mediana) es una aproximación.

## 6. Ideas prácticas (basadas en las cifras de arriba)

1. **Cuánto se pierde.** Un día de lluvia fuerte quita cerca de 5 % de las visitas a comercio
   en Barranquilla (−3,9 pp sobre un nivel de 84 % de la línea base), y no se ve que vuelvan en
   la semana. Con unos 45 días de lluvia fuerte al año, eso es del orden de **0,5 % a 1 % de las
   visitas del año** (cálculo aproximado: 45 × 5 % / 365, hasta el doble si se suma la caída de
   la víspera o el acumulado de la semana). Es poco en el año, pero se concentra en pocos días.
2. **Cuándo.** Los días de lluvia fuerte se concentran en **junio y de agosto a octubre**
   (7 a 9 por mes); de enero a marzo prácticamente no hay. Para el comercio, conviene planear
   personal, inventario perecible y promociones con esa temporada; para la Alcaldía, priorizar
   la limpieza de canales y la canalización de arroyos antes de junio y de agosto.
3. **Quién pierde más.** La caída es mayor en Soledad (−6,1 pp) que en Barranquilla, y también
   afecta a supermercados y farmacias (−4,6 pp), que son compras necesarias: lo que no se compra
   ese día puede moverse a domicilios o a tiendas de barrio cercanas, que no están en estos
   datos. Las obras contra arroyos en zonas comerciales de Soledad y del sur de Barranquilla
   tendrían más efecto por día de lluvia.
4. **Vender sin que el cliente salga.** Como las visitas no se recuperan en los días siguientes,
   los canales que no dependen de la calle (domicilio, en línea, WhatsApp) son la forma de no
   perder esas ventas. Activar promociones de domicilio cuando hay alerta de lluvia es una
   medida barata.
5. **Alertas tempranas.** Las visitas ya bajan la víspera de un día de lluvia fuerte. Un aviso
   de la Alcaldía con horas concretas de riesgo de arroyo (en lugar de alertas generales) podría
   reducir la caída en las horas sin lluvia. Esto es una hipótesis, no un resultado medido.

## 7. Archivos

- `src/lluvia_metar.py`: descarga METAR (IEM), serie diaria y validación con GHCN.
- `src/analisis_diario.py`: modelos, tablas y figuras.
- `data/raw/lluvia/metar_{SKBQ,SKBO,SKCL,SKBG,SKMD,SKRG}_2019-2022.csv` y
  `metar_SKBQ_2016-2019.csv` (solo para validar): reportes crudos con `wxcodes`, `metar`, `p01i`.
- `data/processed/lluvia_metar_diaria.csv`: serie diaria por ciudad (2019-12-01 a 2022-10-31).
- `results/diario_validacion_metar_ghcn.csv`: validación (desfases −1, 0 y +1).
- `results/diario_coeficientes.csv`, `results/diario_resumen.csv`,
  `results/diario_comparacion_ciudades.csv`.
- `results/diario_fig_evento_barranquilla.{png,svg}`, `results/diario_fig_ciudades.{png,svg}`.
- `src/analisis_diario_sensibilidad.py`, `results/diario_sensibilidad.csv`,
  `results/diario_multiplicidad.csv`: sensibilidad pedida por la revisión (sección 8).

## 8. Sensibilidad solicitada por la revisión

Análisis **posteriores**, pedidos por un revisor externo después de ver los resultados. **No
cambian el modelo principal** (sección 3). Código: `src/analisis_diario_sensibilidad.py`; cifras:
`results/diario_sensibilidad.csv` y `results/diario_multiplicidad.csv`. Todo es para Barranquilla,
comercio y recreación, con los mismos efectos fijos (día de la semana y semana), festivos y
errores Newey-West (7 rezagos) que el modelo principal.

### 8.1 Aguacero aislado: ¿desaparece la caída de la víspera?

Indicador: lluvia fuerte en *t* **y** ninguna lluvia en METAR el día *t − 1* (de ninguna
intensidad, incluida la noche de 18:00 a 23:59). Quedan **47 días** de los 124. Dos versiones:
(a) solo se cambia el indicador, como se pidió (los 77 días fuertes no aislados quedan en el
grupo de comparación); (b) además se controlan los días fuertes no aislados con sus propios
rezagos y adelantos.

| Término | (a) solo aislados | IC 95 % | (b) con no aislados controlados | IC 95 % |
|---|---|---|---|---|
| Día de lluvia | **−4,76** | −7,77 a −1,75 | **−4,83** | −7,91 a −1,76 |
| Víspera (día −1) | −1,87 (p = 0,28) | −5,29 a +1,55 | −2,67 (p = 0,12) | −6,06 a +0,72 |
| Adelantos −1 a −3, prueba conjunta | p = 0,57 | | p = 0,24 | |
| Acumulado 0 a +7 | −3,62 | −20,4 a +13,2 | −3,73 | −21,2 a +13,8 |
| Acumulado +1 a +7 | +1,14 | −13,5 a +15,7 | +1,11 | −14,2 a +16,4 |

N = 954 días. En (b), el día de lluvia fuerte no aislada da −3,38 (IC −5,83 a −0,92).

Lectura:
- **La caída del mismo día se mantiene, e incluso es algo mayor** (−4,8 frente a −3,9) cuando
  el aguacero llega tras un día seco. Esto va en contra de que el efecto principal sea solo
  "clima lluvioso de varios días".
- **La caída de la víspera no desaparece del todo.** Deja de ser significativa (p = 0,28 y 0,12;
  prueba conjunta p = 0,57 y 0,24), pero el punto estimado queda parecido (−1,9 a −2,7 frente a
  −2,2). Con 47 eventos hay poca potencia, así que **no se puede decir que el problema quedó
  resuelto**. Aquí la víspera es, por construcción, un día **sin lluvia** en el aeropuerto. Si su
  caída es real, se explicaría por anticipación (pronóstico, cielo cargado), por lluvia en otras
  partes de la ciudad que el aeropuerto no registra, o por azar; estos datos no las distinguen.
- El acumulado 0 a +7 se vuelve muy impreciso y su punto estimado se acerca a cero (−3,6).

### 8.2 Episodios de lluvia: primer día frente a días siguientes

Episodio: racha de días seguidos con lluvia de cualquier intensidad en METAR que contiene al
menos un día de lluvia fuerte (un día sin cobertura corta la racha). Hay **81 episodios**
(largo mediano 2 días; 23 de un solo día). Modelo: indicadores de primer día, días siguientes,
víspera del episodio, 1 a 3 días después del fin y lluvia en rachas sin ningún día fuerte
(control). N = 972.

| Término (variante a) | Coef. (pp) | IC 95 % | Días |
|---|---|---|---|
| Primer día del episodio | **−4,20** | −6,97 a −1,43 | 81 |
| Días siguientes del episodio | −2,61 | −5,41 a +0,19 | 156 |
| Diferencia primero − siguientes | −1,59 (p = 0,09) | −3,45 a +0,26 | |
| Víspera del episodio (día seco) | −2,01 (p = 0,09) | −4,37 a +0,35 | 81 |
| 1, 2 y 3 días después del fin | +0,03; −1,04; +0,20 | todos incluyen 0 | |
| Lluvia fuera de episodios (rachas sin día fuerte) | −3,00 | −5,54 a −0,46 | 64 |

Separando por la intensidad del propio día (variante b): primer día con lluvia fuerte
**−6,23** (IC −9,21 a −3,26; 47 días); día siguiente con lluvia fuerte −3,49 (IC −6,44 a −0,54;
80 días); diferencia −2,74 (IC −5,30 a −0,19; p = 0,04). Días de episodio sin lluvia fuerte:
−1,1 (no significativo).

Lectura: **la caída es mayor el primer día del episodio** y menor en los siguientes, aun con
lluvia igual de fuerte. Es lo esperable si la gente se adapta o reprograma salidas cuando la
lluvia se repite. Los tres días posteriores no muestran rebote. La víspera del episodio vuelve a
salir negativa (−2,0; p = 0,09), como en 8.1.

### 8.3 Multiplicidad

Familia (m = 15): los 11 efectos del mismo día de la tabla diaria y las 4 diferencias entre
Barranquilla y cada ciudad (lluvia fuerte; Medellín con la lluvia de Rionegro). q de
Benjamini-Hochberg y p ajustado de Holm (`results/diario_multiplicidad.csv`):

| Hipótesis | Coef. | p | q BH | p Holm |
|---|---|---|---|---|
| Comercio y recreación (principal) | −3,94 | < 0,001 | < 0,001 | < 0,001 |
| Comercio y recreación, sin 2020 | −5,00 | < 0,001 | < 0,001 | 0,001 |
| Comercio y recreación, lluvia intensa | −4,11 | 0,003 | 0,006 | 0,026 |
| Comercio y recreación, por hora de lluvia | −0,94 | < 0,001 | < 0,001 | < 0,001 |
| Supermercados y farmacias | −4,61 | < 0,001 | < 0,001 | 0,004 |
| Estaciones de transporte | −3,95 | 0,044 | 0,065 | 0,262 |
| Parques | −6,75 | < 0,001 | < 0,001 | < 0,001 |
| Lugares de trabajo | −1,68 | 0,166 | 0,191 | 0,757 |
| Residencial | +0,51 | 0,020 | 0,033 | 0,137 |
| Soledad, comercio y recreación | −6,06 | < 0,001 | < 0,001 | < 0,001 |
| Atlántico, comercio y recreación | −4,26 | < 0,001 | < 0,001 | < 0,001 |
| Barranquilla − Bogotá | −1,49 | 0,324 | 0,324 | 0,757 |
| Barranquilla − Medellín (Rionegro) | −1,67 | 0,258 | 0,276 | 0,757 |
| Barranquilla − Cali | −2,74 | 0,151 | 0,191 | 0,757 |
| Barranquilla − Bucaramanga | −3,22 | 0,161 | 0,191 | 0,757 |

Lectura: las caídas en comercio y recreación (todas las variantes), supermercados, parques,
Soledad y Atlántico **resisten ambas correcciones**. El aumento de residencial resiste BH
(q = 0,03) pero no Holm (0,14); transporte queda en el límite con BH (q = 0,07) y no pasa Holm.
Ninguna diferencia entre ciudades es significativa, con o sin corrección.

### 8.4 Recuperación: ¿dónde queda el acumulado +1 a +7?

Escala: fracción recuperada $r = \text{acum}_{1..7} / (-\beta)$. $r = 0$: persistencia total
(lo perdido el día de lluvia no vuelve); $r = 1$: recuperación total; $r < 0$: más pérdida
después. IC por método delta y por Fieller (más fiable para una razón).

| Variante | β (día 0) | Acum. +1 a +7 (IC 95 %) | p (acum. +1 a +7 = 0: persistencia) | Acum. 0 a +7 | p (acum. 0 a +7 = 0: recuperación total) | r | IC delta | IC Fieller |
|---|---|---|---|---|---|---|---|---|
| Principal (EF semana) | −3,94 | −4,25 (−15,5 a +7,0) | 0,46 | −8,18 | 0,19 | **−1,08** | −3,78 a +1,62 | −3,78 a +2,41 |
| EF de mes | −4,08 | −2,45 (−7,2 a +2,3) | 0,31 | −6,53 | **0,008** | **−0,60** | −1,81 a +0,61 | −2,07 a +0,56 |
| Sin 2020 | −5,00 | −3,95 (−17,1 a +9,2) | 0,56 | −8,95 | 0,22 | −0,79 | −3,32 a +1,75 | −3,41 a +2,45 |

Lectura: en las tres variantes el punto estimado queda **por debajo de 0** en la escala (sin
recuperación; si algo, más pérdida). Con el modelo principal el intervalo va de −3,8 a +2,4:
**no distingue entre persistencia y recuperación total**. Con efectos fijos de mes, más precisos,
el intervalo (−2,1 a +0,6) **excluye la recuperación total** y es compatible con persistencia
total. En 8.1 (aguacero aislado) el acumulado +1 a +7 es +1,1, también impreciso. Conclusión:
**no hay evidencia de recuperación; la evidencia contra la recuperación total depende de usar
efectos fijos de mes**, que controlan peor los cambios de restricciones de una semana a otra.

### 8.5 Qué cambia en las conclusiones

1. El efecto del mismo día (−4 a −5 pp) es robusto: resiste las correcciones por pruebas
   múltiples y es igual o mayor para aguaceros tras un día seco y para el primer día de un
   episodio.
2. La caída de la víspera sigue sin explicación: pierde significancia con los aguaceros aislados,
   pero no tamaño. Debe seguir como advertencia en el artículo.
3. La pérdida se concentra en el primer día de cada episodio; los días siguientes pesan menos.
4. Recuperación: se mantiene "sin evidencia de recuperación". "Pérdida neta" solo se puede
   afirmar con la especificación de efectos fijos de mes.
5. Comparación entre ciudades: sigue sin ser significativa.
