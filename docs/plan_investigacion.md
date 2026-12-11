# Plan de investigación (v0, 2026-12-08)

## 1. Pregunta
¿Cómo afecta la lluvia (cantidad, frecuencia, anomalías y sequías) a las ventas del comercio
minorista y a la actividad comercial de Barranquilla?

## 2. Hipótesis (se ponen a prueba, no se dan por ciertas)
- **H1: premisa del autor (largo plazo).** Barranquilla recibe menos lluvia que otras ciudades,
  y eso va de la mano con menor dinamismo comercial.
- **H2: literatura (corto plazo).** Los días y meses más lluviosos *reducen* las ventas en
  tienda; en Barranquilla los arroyos paralizan la ciudad. Roth Tran (FRBSF 2022) encuentra que
  la precipitación reduce las ventas de forma persistente y que la sensibilidad baja donde la
  gente está más acostumbrada a la lluvia.
- **H3: sequía y calor.** Los periodos secos largos y el calor extremo (El Niño) cambian el gasto
  (más bebidas y energía, menos compras a pie) y suben los precios de los alimentos.
- **H4: compensación.** Lo que no se vende un día de lluvia se recupera en los días siguientes o
  pasa a la venta en línea.

H1 y H2 apuntan en direcciones opuestas. El artículo gana fuerza si los datos muestran cuál
domina, en lugar de dar la premisa por cierta.

## 3. Datos
| Variable | Fuente | Frecuencia | Uso |
|---|---|---|---|
| Lluvia por estación (Aeropuerto Ernesto Cortissoz y otras) | IDEAM / datos.gov.co | diaria | variable principal |
| Lluvia de reanálisis | Open-Meteo (ERA5) | diaria | solo respaldo (ver QA) |
| Ventas del comercio minorista por ciudad | DANE, Encuesta Mensual de Comercio (EMC) | mensual | resultado principal |
| Movilidad a comercio y recreación (Atlántico) | Google Community Mobility Reports 2020–2022 | diaria | resultado diario |
| Empleo en comercio por ciudad | DANE GEIH | mensual/trimestral | resultado secundario |
| El Niño / La Niña (ONI) | NOAA | mensual | contexto y control |
| Festivos, primas, temporadas, Carnaval | calendario | diaria | controles |
| Contexto local | Cámara de Comercio de Barranquilla, Fenalco Atlántico, prensa (arroyos) | — | cualitativo |

Disponibilidad exacta de cada serie por ciudad: se verifica en la fase 1.

## 4. Método
1. **Clima comparado (H1, descriptivo).** Lluvia anual, días de lluvia y estacionalidad de
   Barranquilla frente a Bogotá, Medellín, Cali, Cartagena, Santa Marta y Bucaramanga, con
   estaciones del IDEAM.
2. **Serie mensual (H2, H3).** Ventas EMC de Barranquilla frente a la anomalía de lluvia del mes,
   con control de estacionalidad, tendencia, festivos y ONI.
3. **Panel de ciudades.** Ventas EMC por ciudad y mes, con efectos fijos de ciudad y de mes-año.
   El efecto de la lluvia se mide con anomalías dentro de cada ciudad. Una interacción lluvia ×
   ciudad muestra si Barranquilla es más sensible (arroyos y poca adaptación).
4. **Diario (H2, H4).** Movilidad a comercio frente a lluvia diaria, con rezagos de 1 a 7 días
   para medir cuánto se recupera.
5. **Robustez.** Umbrales de lluvia (≥1, ≥10, ≥30 mm), sin pandemia (2020–2021), otras
   estaciones, ventas reales frente a nominales, placebo con lluvia futura.

## 5. Límites conocidos
- Con una sola ciudad no se puede probar que "llover poco" debilite la economía (H1): el clima
  va junto con la historia, la industria, el ingreso y el puerto. Ese punto se presenta como
  descriptivo.
- En las ventas mensuales se mezclan días de lluvia y días secos, así que el efecto diario se
  diluye. Por eso se agrega el análisis diario.

## 6. Entregables
1. Notas de literatura (`docs/literatura.md`)
2. Datos limpios y diccionario de datos
3. Figuras: clima comparado; ventas frente a lluvia; respuesta diaria con rezagos
4. Ideas prácticas: cuánto se pierde por día de arroyo, en qué meses y sectores; qué pueden hacer
   comercio y Alcaldía (canalización de arroyos, venta en línea, inventario por temporada)
5. Artículo en español, con copia en `este repositorio (paper/)`
