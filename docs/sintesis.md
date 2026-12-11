# Síntesis de resultados (v2, 2026-12-08, tras la revisión final con Fable 5.2)

Base: `docs/datos_lluvia.md` (sección 4b, normales), `docs/datos_dane.md`, `docs/resultados_mensual.md`,
`docs/resultados_diario.md` (sección 8) y el artículo `paper/paper.tex`, que es la versión de referencia.
Cada cifra remite a un archivo en `results/`.

## Conclusiones

**1. "Llueve poco" se cumple solo en un sentido preciso: llueve pocos días.** Según las normales IDEAM
1991-2020 de la estación principal, Barranquilla recibe 921 mm al año, cuarta de siete ciudades (Santa
Marta, 562 mm, es la más seca). Pero llueve al menos 1 mm solo 61 días al año, la segunda cifra más baja
tras Santa Marta (50), y de enero a marzo casi nada. Cada día de lluvia aporta unos 15 mm, el valor más
alto junto con Cartagena. CHIRPS subestima la lluvia de Barranquilla en un 23 %, por eso se usa solo para
anomalías dentro de cada ciudad. `results/normales_estaciones.csv`, `results/normales_vs_chirps.csv`

**2. Las ventas mensuales del comercio formal no se asocian con la lluvia del mes.** Los coeficientes son
+0,15 pp (2014-2019) y −0,06 pp (2020-2026) por desviación estándar. El efecto mínimo detectable es de
0,46 a 0,65 pp (hasta 0,9 pp al acotar anomalías extremas). El resultado se mantiene con bootstrap salvaje
por unidad, Driscoll-Kraay, excluyendo una unidad a la vez y sin z_{t-12}. `results/mensual_*.csv`

**3. La asociación positiva del comercio sin vehículos (2014-2019) no es robusta.** No es significativa
con el bootstrap por unidad (p = 0,13), no sobrevive a pruebas múltiples (q = 0,41), depende de 2015-2017
y el placebo con la lluvia del mes siguiente tiene un tamaño similar (+0,37 pp).

**4. Los días de lluvia fuerte se asocian con menos visitas al comercio.** −3,9 puntos (cerca del 5 %).
En aguaceros aislados, −4,8. La diferencia es mayor el primer día de cada episodio, aunque la distancia
con los días siguientes no es significativa. La lluvia ordinaria también se asocia con menos visitas
(−3,0). No hay evidencia de recuperación, pero el acumulado es impreciso: no se puede afirmar que la
caída sea permanente. `results/diario_resumen.csv`, `results/diario_sensibilidad.csv`

**5. Los resultados diario y mensual son compatibles.** Un mes con z = 1 trae ~2 días más de lluvia
fuerte (1,3 al descontar la estacionalidad), es decir 0,2-0,3 % de las visitas del mes, por debajo del
efecto mínimo detectable. En el año, ~46 días de lluvia fuerte suman ~0,6 % de las visitas.
`results/diario_dias_fuertes_por_z.csv`

**6. Barranquilla no es claramente más sensible que otras ciudades** (diferencias no significativas,
q de 0,19 a 0,32).

## Mensaje central del artículo

> En Barranquilla llueve pocos días, aunque el total anual es intermedio. Los meses más secos no se asocian
> con menores ventas del comercio formal; la asociación medible corresponde a los días de lluvia, en
> particular de lluvia fuerte, en los que las visitas al comercio son cerca de un 5 % menores.

## Límites

- Ventas mensuales por ciudad solo hasta 2019; desde 2020, Atlántico y empresas grandes.
- La movilidad de Google mide visitas, no ventas, en 2020-2022 (pandemia).
- La lluvia diaria se mide en el aeropuerto (Soledad); METAR no da milímetros.
- Normales: una estación de aeropuerto por ciudad.
- No hay registro público de días de arroyo. Es el siguiente paso de profundización (ver
  `docs/tangentes.md`).
