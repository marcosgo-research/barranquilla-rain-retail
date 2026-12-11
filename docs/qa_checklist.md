# Control de calidad (QA)

## Datos
- [ ] Cada archivo en `data/raw/` tiene fuente, URL, fecha de descarga y licencia (`data/raw/SOURCES.md`).
- [ ] Lluvia: usar estaciones del IDEAM, no reanálisis. Prueba del 2026-12-08: Open-Meteo/ERA5 dio
      1.418 mm/año para Barranquilla y 4.627 mm/año para Bucaramanga (2015–2024). Son cifras poco
      creíbles, así que el reanálisis no sirve para comparar ciudades sin validarlo antes.
- [ ] Contrastar el promedio anual de la estación con las normales climatológicas del IDEAM 1991–2020.
- [ ] Datos faltantes de estación: reportar el % por año; nunca rellenar con ceros.
- [ ] Ventas: usar índices reales (deflactados) con la misma base para todas las ciudades.
- [ ] Revisar cambios de metodología del DANE (quiebres de serie).

## Análisis
- [ ] Todo el análisis corre con scripts en `src/` (nada hecho a mano en Excel).
- [ ] La especificación principal queda fijada antes de ver resultados (este plan); cada cambio se anota en la bitácora.
- [ ] Reportar los efectos con intervalos de confianza y errores agrupados.
- [ ] Analizar la pandemia (2020–2021) por separado o excluirla en las pruebas de robustez.
- [ ] Placebo: la lluvia del mes siguiente no debe "predecir" las ventas de hoy.
- [ ] Reportar el resultado aunque contradiga la premisa.

## Redacción
- [ ] Cada cifra del artículo sale de un archivo en `results/`.
- [ ] Cada referencia se leyó (no solo el título).
- [ ] El texto separa asociación de causalidad.
- [ ] Revisión final por un segundo lector (otro modelo) antes de cerrar.
