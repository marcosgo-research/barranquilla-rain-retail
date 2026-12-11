# Plan de escritura (v1, 2026-12-08)

## 1. Intención
Contar con datos qué le hace (y qué no le hace) la lluvia al comercio de Barranquilla, y convertirlo en
decisiones útiles. El artículo pone a prueba la premisa de la que partió, no la defiende.

**Mensaje central (una frase):**
> En Barranquilla llueve pocos días, aunque el total anual es intermedio. Los meses más secos no se asocian
> con menores ventas del comercio formal; la asociación medible corresponde a los días de lluvia, en
> particular de lluvia fuerte. (Actualizado tras la revisión final: ver `docs/sintesis.md`.)

## 2. Lectores
1. **Primario:** economistas e investigadores regionales (universidades del Caribe, Banco de la
   República, Fedesarrollo): quieren el método y la solidez.
2. **Secundario:** gremios (Fenalco Atlántico, Cámara de Comercio), Alcaldía y prensa: quieren las
   cifras y qué hacer. Se les sirve con el resumen, la sección de implicaciones y las figuras, que deben
   entenderse sin leer el método.

## 3. Discurso y tono
- **Tono (pedido del autor): neutral, académico y profesional.** Voz impersonal ("se estima", "este
  estudio encuentra", "los resultados indican"), sin opiniones ni juicios de valor.
- **Registro:** académico pero claro. Español neutro de Colombia; frases cortas; sin jerga innecesaria.
  Cada término técnico (anomalía estandarizada, efectos fijos, permutación) se explica en una línea la
  primera vez.
- **Postura:** honesta y prudente. Se dice lo que los datos muestran, lo que no y por qué. Se separa
  siempre asociación de causalidad. Los resultados nulos se presentan como hallazgos (con su efecto
  mínimo detectable), no como fracasos.
- **Premisa:** se presenta con respeto, como la intuición común que motivó el estudio. El texto muestra
  en qué parte se sostiene (el clima) y en qué parte no (las ventas).
- **Cifras:** siempre con unidad, periodo e intervalo de confianza; redondeadas a lo que el dato
  permite (una cifra decimal en puntos porcentuales).
- **Sin adjetivos de impacto** ("dramático", "alarmante"): las cifras bastan.
- **Recomendaciones:** solo las que se apoyan en un resultado; las que son hipótesis se marcan como tales.

## 4. Estructura (unas 14-18 páginas con figuras)
1. **Resumen** (≤ 200 palabras) + *Abstract* en inglés + palabras clave + códigos JEL (Q54, R11, L81).
2. **Introducción:** la premisa, la pregunta, qué hago, los cuatro hallazgos, la contribución.
3. **Contexto:** clima de Barranquilla y los arroyos; literatura sobre clima y comercio.
4. **Datos:** lluvia (CHIRPS, METAR, validación y fuentes descartadas); comercio (EMCM, EMC);
   movilidad (Google).
5. **¿Llueve poco en Barranquilla?** Clima comparado (H1, descriptivo).
6. **Lluvia y ventas mensuales:** método, resultado nulo, potencia, la señal frágil y sus pruebas, canales.
7. **Los días de lluvia fuerte:** estudio de evento diario, recuperación, comparación entre ciudades.
8. **Discusión:** cómo encajan los resultados diario y mensual; qué significa para la premisa; límites.
9. **Implicaciones:** para comerciantes, gremios y Alcaldía.
10. **Conclusión.**
11. **Disponibilidad de datos y código** (DOI de Zenodo) y agradecimientos.
12. **Apéndice:** tablas completas, validaciones, registro de cambios de especificación.

## 5. Figuras y tablas
Figuras (en `paper/figs/`): clima anual, ciclo mensual, coeficientes mensuales, robustez de la señal de
Barranquilla, estudio de evento diario, comparación entre ciudades, categorías de movilidad.
Tablas: fuentes de datos; validación de la lluvia; resultados mensuales principales; resultados
diarios principales.

## 6. Reglas de calidad del texto
- Toda cifra sale de un archivo en `results/`; ninguna de memoria.
- Toda referencia está leída; no se cita de oídas. No se inventan referencias.
- Cada figura y tabla se cita en el texto y se entiende sola con su pie.
- **Antes de publicar:**
  - revisión completa por un segundo modelo, de otro laboratorio si se puede, que actúe como
    evaluador;
  - verificación cifra por cifra contra `results/`;
  - ortografía y estilo;
  - **último paso:** revisión total y lo más crítica posible por Claude Fable 5.2 (esfuerzo `medium`)
    de todo lo producido (artículo, cifras, código, figuras, referencias y paquete de Zenodo), con
    mejoras propuestas. Se corrige lo que encuentre antes de publicar.

## 7. Publicación
- **Zenodo:** PDF + código + datos procesados, con DOI permanente (licencia CC BY 4.0 para el texto y
  MIT para el código; revisar los términos de cada fuente de datos antes de redistribuir los crudos).
- **SocArXiv (OSF Preprints):** el PDF como preprint, enlazando el DOI de Zenodo.
- **Después (opcional):** enviar a una revista con pares, por ejemplo *Revista de Economía del Caribe*
  (Uninorte) o *Ensayos sobre Política Económica*.
- **Autor:** Marcos Elías Gómez Osorio, investigador independiente, marcoseliasgom@gmail.com.
