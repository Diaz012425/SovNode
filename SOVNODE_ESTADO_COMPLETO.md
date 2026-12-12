# SovNode: estado completo (actualizado el 11 de diciembre de 2026; añade 9.200 a 9.207: hallazgos de los turnos de código, kit de efectos EFX, vista del código, chats separados, temas y resaltado, recetas por intención, efectos automáticos y la medición sin vs con recetas. Lo anterior sigue abajo.)

Este documento resume qué es SovNode, cómo está hecho, qué se midió, qué se cambió y qué falta. Distingue entre tres niveles de certeza:

- **Verificado:** salió de una corrida o un log real de mi PC.
- **Probado en simulación:** se probó con un modelo falso o con imágenes de la interfaz, pero no con el modelo real.
- **No verificado:** es una suposición o algo que todavía no se ha probado.

---

## 1. Qué es SovNode

SovNode es una aplicación de escritorio en Python (PyQt6), con licencia AGPL-3.0. Funciona como asistente de IA con dos motores:

- **Local:** modelos que corren en mi PC con Ollama. Sin internet y sin costo por uso.
- **Nube:** Claude o Gemini, con mi propia API key.

Puede chatear, leer y editar archivos de una carpeta de trabajo (workspace), buscar en mis archivos (RAG), recordar conversaciones, hablar por voz y mostrar ecuaciones.

**Quién lo construye:** yo, Stephen, 20 años, sin experiencia previa en programación. El código lo escriben IAs a las que dirijo. Mi trabajo es decidir qué construir, medir, encontrar las causas de los problemas y verificar.

**Carpeta:** `C:\Users\steph\Desktop\MonolitoPersonal`

| Archivo | Qué hace |
|---|---|
| `src/ui/sovnode_qt.py` | La interfaz completa (~10 700 líneas) |
| `src/ui/title_bar.py` | Barra superior propia y ventanas con bordes suaves (nuevo) |
| `src/ui/local_models_panel.py`, `src/ui/ollama_api.py` | Panel «Modelos locales» (nuevo) |
| `src/core/orchestrator.py` | El cerebro: decide la ruta, arma los prompts, llama a los modelos y ejecuta herramientas |
| `src/core/local_edit.py` | Lógica del modo local que hace Python sin modelo: Lector, Empaquetador, Tipógrafo, Añadidor (nuevo) |
| `src/core/model_profile.py` | Perfil por modelo local (nuevo) |
| `src/core/rag_faiss.py`, `embeddings.py` | Búsqueda en archivos (RAG) |
| `src/core/formula_synthesizer.py` | Proceso de fondo que propone fórmulas (ahora apagado en modo local) |
| `benchmark.py`, `polyglot.py`, `regresion.py`, `ab.py`, `ver_interfaz.py`, `medir_velocidad.py` | Herramientas de medición |
| `src/ui/image_viewer.py` | Visor de imágenes con zoom suave y bordes redondeados (nuevo, 19-20 nov) |
| `bench_errores.py` | Benchmark de errores: reproduce cada fallo en muchas formas (nuevo, 19-20 nov) |
| `*.bak_*` | Copia de seguridad de cada cambio |

---

## 2. Benchmarks del motor de nube (verificado)

### 2.0 Cuadro resumen de todos los benchmarks importantes

Todo lo de esta tabla salió de corridas reales en mi PC. «1 corrida» significa que cada escenario se ejecutó una sola vez: diferencias de pocos puntos o de unos centavos pueden ser variación del modelo.

| Benchmark | Fecha | Modelo | Resultado | Costo | Qué mide / límite |
|---|---|---|---|---|---|
| **Aider-style, 34 ejercicios de Python (nuevo)** | 20 nov | gemini-3.6-flash, esfuerzo 1 | **27/34 al 1.er intento (79%), 31/34 tras 2 intentos (91%)** | **$0.6218** ($0.0183 por ejercicio; 3.1 llamadas) | Tests ocultos, protocolo adaptado de Aider. 1 corrida; el 91% real puede estar entre ~77% y ~97% |
| Aider-style, 34 ejercicios, corridas 1 a 3 | nov (ver 2.2) | Gemini hydrogen | 91.2% / 91.2% / 100% (hasta 2 intentos) | $0.019 / $0.026 / $0.044 por ejercicio | Arnés propio, ver 2.2 |
| Aider-style con Claude Haiku 5.5 (A/B) | nov | Haiku 5.5 | 17/24 (A) y 16/24 (B) en 12 difíciles × 2 | −21% por ejercicio con B | Ver 2.5; el juez automático falló |
| Suite propia (11 tareas) | nov | Gemini | 18/18 ejecuciones correctas | −31% de costo | Verificadores ajustados tras ver fallos: no prueba calidad |
| 20 tareas inéditas | nov | Gemini, esfuerzo 4 | 20/20 al 1.er intento | $0.562 | Enunciados muy explícitos |
| Regresión de referencia (27 escenarios) | 17 nov | hydrogen / Haiku 5.5 | 27/27 y 27/27 | $0.3930 / $0.0528 | Ver 2.4 |
| Regresión 29 escenarios, pensamiento adaptativo apagado | 20 nov | gemini-3.6-flash | 28/29 | $0.3698 | Referencia del experimento del adaptativo |
| Regresión 29 escenarios, adaptativo encendido | 20 nov | gemini-3.6-flash | 28/29 | $0.5184 (+40%) | Hipótesis descartada |
| **Benchmark total rápido, SIN recorte** (18 escenarios) | 20 nov | gemini-3.6-flash | 17/18 | $0.1869 (50 llamadas) | `benchmark_total.py --rapido`, 1 corrida |
| Benchmark total rápido, CON recorte (primera vez) | 20 nov | gemini-3.6-flash | 16/18 (fallaron `bug` y `cascada`) | $0.1254 (39 llamadas) | Antes de los arreglos del día |
| Benchmark total rápido, CON recorte y arreglos | 20 nov | gemini-3.6-flash | **18/18** | $0.1369 (42 llamadas) | Tras arreglar `cascada` y el prefijo `default_api` |
| **Benchmark total rápido, versión actual** | 20 nov | gemini-3.6-flash | **18/18** (12/12 regresión + 6/6 errores) | **$0.1227** | Con lectura automática del archivo único |
| `cascada` repetida 6 veces (3 con recorte, 3 sin) | 20 nov | gemini-3.6-flash | 6/6 | ~$0.0135 (con) y ~$0.0175 (sin) por corrida | Confirma el arreglo; muestra chica |
| Aider-style, llamada CRUDA (1 llamada, sin SovNode) | 20 nov | gemini-3.6-flash | 28/34 · 32/34 | $0.1624 ($0.0048 por ejercicio) | Línea base «sin interfaz». 1 corrida |
| Aider-style, prototipo «carril» (1 llamada + validación sintáctica + 1 reintento) | 20 nov | gemini-3.6-flash | 25/34 · 33/34 | $0.1501 | Fuera de SovNode. 1 corrida |
| Aider-style, SovNode completo + carril único (primera versión) | 20 nov | gemini-3.6-flash | 27/34 · 32/34 | $0.2201 | 1 corrida, antes de añadir el seguro de «crear archivo» |
| Aider-style, SovNode + carril con el seguro defectuoso | 20 nov | gemini-3.6-flash | 25/34 · 31/34 | $0.4721 | El carril se descartaba en 14 de 34 ejercicios (ver 2.8) |
| **Aider-style, SovNode + carril único (versión final)** | 20 nov | gemini-3.6-flash | **28/34 · 33/34** | **$0.2061** ($0.0061 por ejercicio; 1 a 2 llamadas) | **+27% sobre la llamada cruda; −67% frente a SovNode sin carril.** 1 corrida |
| Regresión de 6 escenarios con el carril arreglado | 20 nov | gemini-3.6-flash | 6/6 | $0.0264 | `editar` 4→1 llamadas, `bug` 4→2. 1 corrida; no hay una corrida limpia sin carril con el mismo código para dar un % |
| Regresión con **Claude Haiku 5.5**, 8 escenarios (calidad de interfaz) | 20 nov | claude-haiku-5-5 | 8/8 (dos corridas seguidas) | $0.0060 y $0.0099 | Ver 2.9. Incluye `dibujo_conectado` y `que_cambiaste` |
| Regresión con Haiku 5.5, 10 escenarios (con `mejora_amplia` y `queja_velocidad`) | 20 nov | claude-haiku-5-5 | **10/10** | $0.0133 | Ver 2.9. `queja_velocidad` pasó en 2 corridas (solo y dentro de las 10), antes del arreglo fallaba siempre. Pocas corridas |
| **Exploración** (9 escenarios nuevos, ver 2.10), 1.ª corrida | 21 nov | claude-haiku-5-5 | 6/9 (3 por errores de MI verificador) | $0.0074 | Antes de los arreglos del día |
| Exploración, 2.ª corrida (tras corregir verificadores) | 21 nov | claude-haiku-5-5 | 6/9 (fallos reales: `queja_sin_contexto`, `deshacer`, `ingles_edicion`) | $0.0112 | Hallazgos reales, ver 2.10 |
| **Exploración, 3.ª corrida (tras los arreglos)** | 21 nov | claude-haiku-5-5 | **8/9** (falla `bots_mas_rapidos`) | $0.0095 | 1 corrida cada escenario; no son estables todavía |
| `bots_mas_rapidos` con Sonnet 5.5 | 21 nov | claude-sonnet-5-5 | 1/1 (Haiku: 1 de 4 intentos) | $0.0189 (tabla interna; precio de Sonnet SIN confirmar) | Capacidad del modelo, no de la interfaz. Muestra mínima |
| **Exploración, 4 nuevos escenarios difíciles** (`multi_archivo`, `rio_arriba`, `pedido_ambiguo`, `agrega_pausa`), 1.ª corrida | 21 nov | claude-haiku-5-5 | 3/4 (+ 2 hallazgos reales en los que «pasaron») | $0.0020 | Ver 2.11 |
| **Exploración completa, 19 escenarios (tras los arreglos de 2.11)** | 21 nov | claude-haiku-5-5 | **19/19** | $0.0163 | 1 corrida de los 19; los 6 de `crear_corre`…`archivo_grande` pasaron 2 veces seguidas. `bots_mas_rapidos` pasó a la primera esta vez (antes solo al reintentar): no es estable |
| **Seguimiento de conversación** (`bench_seguimiento.py`, 22 casos: tarea pendiente, continuidad, mensajes que no deben tocarse) | 30 nov | claude-haiku-5-5 | **22/22** (19 llamadas al modelo) | **$0.00109** en total | Casos escritos por mí, limpios y claros; 1 corrida. No prueba mensajes raros reales. Ver 9.99 |
| Detector «¿es una página web?» solo con reglas de palabras (`bench_seguimiento.py --tipo --gratis`) | 30 nov | sin modelo | **15/22** (6 páginas no reconocidas, 1 falso positivo) | $0 | Justificó el clasificador con modelo; el modelo NO se midió todavía. Ver 9.101 |
| Cafetería con el kit web, antes de corregir el prompt | 30 nov | claude-haiku-5-5 | 0 clases del kit usadas | $0.0060 (11.238 tokens de salida) | Línea base sin kit. 1 corrida |
| **Cafetería con el kit web, prompt corregido** | 30 nov | claude-haiku-5-5 | **36 clases `sn-` y 16 atributos `data-sn-`** | **$0.0035** (5.815 tokens de salida, −48%) | 1 corrida cada una; pedidos de días distintos. Ver 9.104 |
| Gimnasio con kit 1.3 (tema y letra elegidos por el modelo) | 30 nov | claude-haiku-5-5 | 41 clases `sn-`, 16 `data-sn-`, tema `energia`, letra `fuerte` | $0.0029 (3.617 tokens de salida, 13 s) | 1 corrida. Ver 9.109 |
| Póker con imagen adjunta (kit 1.4 + imagen guardada) | 30 nov | claude-haiku-5-5 | imagen guardada y usada en cabecera y hero; 39 clases `sn-` | $0.0042 (visión breve $0.0001 + página $0.0041) | 1 corrida. Ver 9.108 |
| Perfumería (kit 1.4, presupuesto «High») | 30 nov | claude-haiku-5-5 | 54 clases `sn-`, 27 `data-sn-`, WhatsApp, pestañas, carrito | $0.0103 (página $0.0040 + **cierre $0.0062** con 48.852 tokens de entrada) | El cierre caro es un pendiente (9.112). 1 corrida |
| Rediseño de una página con kit, ANTES del arreglo | 30 nov | claude-haiku-5-5 | **falló**: 7 llamadas, cambió 1 línea | $0.0154 | El kit inflaba la página a 75 KB > límite de 60 KB del carril de edición. Ver 9.107 |
| **Banco de páginas `bench_paginas.py`, 8 pedidos fijos (nuevo)** | 1 dic | Haiku 5.5, prompt real del carril | **Nota media 94,5/100**; 0 errores JS; 0 desbordes en celular; contraste malo en 3 de 8 | **$0.0217 en total ($0.0027 por página)**, 14-19 s cada una | Nota mía (defectos objetivos, no belleza). 1 corrida |
| Mismas 8 páginas con el kit corregido (sin llamar al modelo) | 1 dic | — (solo kit 1.5b) | **Nota media 98,4/100**; el guardián arregló 20 textos casi invisibles en el gimnasio | $0 | Aísla el efecto del kit: mismo HTML del modelo. Mi medición de la versión vieja dio 94,5, igual que en la PC |
| Turno real «barbería con partículas» (antes del arreglo del cierre) | 1 dic | Haiku 5.5 | Página bien hecha; usó partículas, cortina y líneas | **$0.0104**: generación $0.0030 + cierre $0.0074 | El cierre reenviaba 58.379 tokens (la página con el kit). Arreglado en 9.119; ahorro sin medir todavía |

**Precio:** `gemini-3.6-flash` está a precio promocional ($0.75 / $3.75 por millón de tokens) hasta el 31 de diciembre de 2026; después sube a $1.50 / $7.50 (lo mismo que hydrogen). Los costos de la tabla son de la tabla de precios de SovNode, no de una factura.

### 2.1 Suite propia (11 tareas, Gemini)

El costo de las 9 tareas originales bajó de ~$0.127 a ~$0.087 (**−31%**), con las 18 ejecuciones correctas en la última corrida. Es una suite pequeña, y los verificadores se ajustaron después de ver fallos, así que no prueba calidad.

### 2.2 Aider Polyglot, 34 ejercicios de Python

Se usó un arnés propio (no el oficial de Aider) con Gemini hydrogen.

| Corrida | Esfuerzo | 1.er intento | Hasta 2 intentos | Costo/ejercicio |
|---|---|---|---|---|
| 1 | 1 (texto propio) | 28/34 (82.4%) | 31/34 (91.2%) | $0.019 |
| 2 | 1 (texto alineado a Aider) | 26/34 (76.5%) | 31/34 (91.2%) | $0.026 |
| 3 | 4 (texto alineado a Aider) | 31/34 (91.2%) | 34/34 (100%) | $0.044 |

### 2.3 Tareas inéditas

**20 tareas inéditas (Gemini, esfuerzo 4):** 20/20 al primer intento, $0.562 en total. Los enunciados son muy explícitos, así que no sirven para distinguir dificultad.

### 2.4 Pruebas de regresión (`regresion.py`, 27 escenarios)

| Fecha | Modelo | Correctos | Costo |
|---|---|---|---|
| 17 nov | Gemini hydrogen (línea base) | 26/26 | $0.3417 |
| 17 nov | Gemini hydrogen | 27/27 | $0.3930 |
| 17 nov | Claude Haiku 5.5 | 27/27 | $0.0528 |
| 20 nov | Gemini 3.6 flash, esfuerzo 1, **pensamiento adaptativo apagado** (29 escenarios) | 28/29 (falló `bug`) | **$0.3698** |
| 20 nov | Gemini 3.6 flash, esfuerzo 1, adaptativo encendido (29 escenarios) | 28/29 (falló `cascada`) | $0.5184 |

La fila «adaptativo apagado» es la que cuenta como referencia actual. Ojo: la línea base guardada es de otro modelo (hydrogen), así que las comparaciones «MÁS LLAMADAS/MÁS COSTO» que imprime el script mezclan cambio de modelo y cambio de código. Cada condición se corrió una sola vez; los fallos de `bug` y `cascada` cambiaron entre corridas (parece variación del modelo, **no confirmado** repitiendo).

### 2.5 Experimento A/B (`ab.py`, Claude Haiku 5.5)

A tiene las optimizaciones de costo apagadas y B las tiene encendidas.

| Medida | A | B |
|---|---|---|
| Polyglot (12 difíciles × 2), 1.er intento | 6/24 | 4/24 |
| Hasta 2 intentos | 17/24 | 16/24 |
| Costo por ejercicio | $0.0078 | $0.0061 (−21%) |
| Llamadas por ejercicio | 5.8 | 3.5 |
| `regresion.py` | 26/27, $0.0582 | 26/27, $0.0515 |
| **Costo total** | | **−18.9%** |

**Lectura honesta:** el ahorro es real. La calidad parece parecida, pero no está confirmada. `tree-building` falló dos veces en B y pasó dos veces en A. El juez automático no funcionó: 23 de 28 respuestas le salieron ilegibles.

### 2.6 Hallazgos de costo en la nube (medidos)

- **Claude Sonnet piensa por defecto aunque no se le pida.** Esos tokens se cobran como salida y no se ven. Un turno de «agrega más niveles» costó $0.20.
- **El pensamiento de Gemini cuenta contra el tope de salida.** Una llamada gastó 14 673 de 14 676 tokens en un turno de ~170 s.
- **Un error en el bucle de herramientas hacía releer siempre las primeras 326 líneas** del archivo. Corregido.
- **En un turno típico de nube, la entrada pesa mucho más que la salida.** Ejemplo: 5 710 tokens de entrada contra 217 de salida.

---

### 2.7 Sesión del 20 de noviembre (tarde): recorte de la base fija, arreglos y benchmark total

**El recorte de la base fija (verificado):** el texto fijo del prompt de nube se acortó (`SOVNODE_LEAN_BASE`). Cada llamada manda un **15-19% menos de entrada** (por ejemplo 4 024 → 3 403 tokens por llamada en la corrida rápida). Como la entrada es cerca del 89% del costo, el ahorro propio del recorte es de unos **13-17% por llamada** (estimación mía a partir de esos datos, no medida aparte). El −27% del benchmark rápido (de $0.1869 a $0.1369) mezcla el recorte con los arreglos del día y con variación entre corridas, así que **no es mérito solo del recorte**. **Decisión:** el recorte quedó **encendido por defecto** (`SOVNODE_LEAN_BASE=1`; con `0` se apaga). No hay evidencia de pérdida de calidad, pero las muestras son pequeñas. Con prompts en inglés el recorte no se aplica al aviso de edición (limitación conocida).

**Defectos encontrados con el benchmark total y arreglados (verificado):**

- **El modelo a veces llama a la herramienta con un prefijo** (`default_apiedit_file`, `default_apiwrite_file`) y el sistema respondía «herramienta no disponible», gastando 1-2 llamadas. Ahora se quita el prefijo al entrar. Se vio funcionando en la corrida de Aider.
- **`cascada` (renombrar una función en todo el proyecto) fallaba** porque el turno terminaba después de la primera edición. La causa estaba en la palanca «explicar mientras edita», que no comprobaba si el pedido era de varios archivos. Arreglado: 6/6 correctas después.
- **`bug` falla de vez en cuando** porque el modelo a veces quita de más una división y el resultado sale mal. Pasa también sin recorte, así que es del modelo, no del recorte.
- **El aviso «posible bucle» del reporte era un falso positivo** (contaba cada llamada tres veces). Corregido.
- **Los bloques «toolresult-…» al inicio de las respuestas no son una fuga:** la interfaz los dibuja como tarjetas de herramienta. Lo que se veía como texto crudo era solo el reporte en texto plano. (Si la tarjeta debería ir después de la explicación en vez de antes: **no verificado** en mi app.)
- **Ahorro nuevo:** si `list_dir` muestra un solo archivo de código y no pedí listar, se adjunta su contenido en la misma pasada (`SOVNODE_AUTO_READ_SINGLE`, encendido). Bajó una llamada en los escenarios de un solo archivo.

**Caché de entrada (verificado en los registros):** el mínimo de la caché implícita de Gemini para este modelo es de 4 096 tokens y nuestras llamadas son de 3-5 mil, así que no se aprovecha. Cada llamada de herramienta vuelve a mandar toda la base fija; por eso lo que más ahorra es hacer menos llamadas.

**Herramientas de medición nuevas:** `benchmark_total.py` (corre todo y deja `REPORTE.md`; `--rapido`, `--comparar` mide también sin recorte), `diagnostico.py` (corre solo escenarios elegidos y guarda las llamadas completas y el diff real de archivos), y `poly_bench.py` (ejercicios estilo Aider, abajo).

**Aider-style con gemini-3.6-flash (`poly_bench.py`):** 34 ejercicios de Python del repositorio público de Aider, con tests ocultos (no están en el workspace) y dos intentos (el segundo con la salida de los tests). Es un protocolo **adaptado, no idéntico** al de Aider, así que no es comparable de forma directa con su ranking.

| Medida | Valor |
|---|---|
| 1.er intento | 27/34 (79%) |
| Tras el 2.º intento | 31/34 (91%) |
| Costo total | $0.6218 |
| Costo por ejercicio / por ejercicio resuelto | $0.0183 / $0.0201 |
| Llamadas por ejercicio | 3.1 |

Fallaron `dot-dsl`, `wordy` y `tree-building`. Leyendo los registros, **no encontré un fallo de SovNode que lo explique**: en `dot-dsl` y `tree-building` el test pide un tipo de excepción o un texto de error exacto que solo está en los tests ocultos; en `wordy` el modelo arregló un caso y rompió otro. Eso lo leí en los archivos, **no lo comprobé con una corrida nueva**.

**Perspectiva frente a otras herramientas (no medida por mí):** un blog de terceros (julio-septiembre de 2026, que cita el ranking de Aider; no pude verificarlo contra la fuente) da unos $0.03 por tarea para Gemini 2.5 Pro y $0.13 para GPT-5 en el benchmark de Aider (225 ejercicios). Mis $0.018 caen en el rango bajo, pero con otro modelo, ejercicios solo de Python (el lenguaje más fácil) y precio promocional. **No es una comparación válida.** La forma justa sería correr los mismos ejercicios en Aider con el mismo modelo; **no se ha hecho**.

---

### 2.8 Carril único («single-shot») y coste frente a una llamada cruda (20 nov, noche)

**Qué es.** Para pedidos de edición en Python, el orquestador hace UNA llamada sin herramientas con el archivo (o archivos) completo en el prompt y aplica la respuesta él mismo: archivo entero si el alcance es ≤5000 caracteres, bloques BUSCAR/REEMPLAZAR si es mayor. Valida (sintaxis, que no falten definiciones, que los imports y atributos existan, que un renombrado quede completo), convierte la respuesta en ediciones mínimas con `difflib` y, si algo no sirve, hace un reintento y luego cae al camino normal. Se activa con `SOVNODE_SINGLESHOT=1` (**apagado por defecto**: falta repetir mediciones).

**Resultado verificado (1 corrida cada uno, mismos 34 ejercicios, mismo modelo):**

| Modo | Costo | 1.er / 2.º intento |
|---|---|---|
| Llamada cruda | $0.1624 | 28/34 · 32/34 |
| SovNode completo, sin carril | $0.6218 | 27/34 · 31/34 |
| SovNode + carril (final) | **$0.2061** | **28/34 · 33/34** |

SovNode con carril cuesta un **27% más que la llamada cruda** y un **67% menos que SovNode sin carril**. Sin carril, SovNode costaba 3.8 veces la llamada cruda (+283%). El 27% restante es el coste de la interfaz (contexto, validación, reintento); no está desglosado pieza por pieza.

**Cómo se llegó (diagnóstico con datos):**

1. Con archivos grandes (~11 mil caracteres) el carril de archivo completo costaba el doble y perdía 34 líneas → se añadió el modo por bloques para >5000 caracteres.
2. En modo bloques el carril fallaba dos veces y caía al camino normal (4 a 12 llamadas en vez de 1). Causas encontradas con la traza y con el registro de respuestas crudas (`logs/carril_ultimo_fallo.txt`): (a) un bug del buscador, que contaba una coincidencia dos veces si el bloque iba precedido de una línea en blanco; (b) `_lexical_guard.sanitize` colapsaba los espacios dobles fuera de bloques de código, y el modelo devolvía el código con la sangría aplastada (1 espacio) → no compilaba. Se corrigió desactivando esa limpieza solo durante la llamada del carril, y se pidió al modelo que usara cercas de código.
3. Con eso, los 6 escenarios de regresión dieron 6/6 por $0.0264 (`editar` pasó de 4 a 1 llamada).
4. La corrida de 34 ejercicios dio $0.4721 porque un seguro que yo había añadido («si el pedido nombra un archivo que no existe, es crear, no editar») descartaba el carril en 14 de 34 ejercicios, ya que las instrucciones mencionan el archivo de tests. Apliqué esa regla al texto de cada ejercicio sin llamar a la API y predice exactamente esos 14. Corregido (solo es «crear» si ninguno de los archivos nombrados existe) → $0.2061.
5. Arreglo adicional: `edit_file` recibía a veces `content` y se caía con TypeError; ahora, sin `old_str` ni `edits`, lo trata como reescribir el archivo.

**Límites (decirlos siempre):** una sola corrida por modo; la llamada cruda es de otro día; la variación entre corridas ya fue grande ($0.4721 vs $0.2061 por un defecto, pero también hay ruido del modelo); ejercicios chicos de un archivo; no es una comparación con Aider real (no se corrió Aider: costaría dinero y no hay dato propio). `aider_bench.py` existe y está listo si se quiere hacer.

### 2.9 Calidad de la interfaz con Claude Haiku 5.5 (20 nov, noche)

**Por qué.** Quería la interfaz más pulida posible, no solo barata. Usé sesiones reales mías (un Mario, un slither.io) con capturas y logs para encontrar los fallos, y los convertí en escenarios de `regresion.py`. Todo se corre con Haiku 5.5 (`--claude`, o la clave de `benchmark.py`); cada escenario cuesta menos de medio centavo.

**Fallos reales encontrados y arreglados (todos con copia de seguridad `.bak_*`):**

1. **Mario: el modelo agregaba una función de dibujo y nunca la llamaba** (los champiñones no aparecían). Ahora, si una función nueva de primer nivel no se usa en un script, el turno no se cierra: se le pide al modelo conectarla en el mismo turno (`_unused_fix_turn`). Escenario `dibujo_conectado`: 4/4 con Haiku. Límite: solo cubre funciones nuevas, no variables nuevas sin uso (en el slither quedó una `font` sin usar).
2. **Respuestas finales con afirmaciones sin verificar.** Ahora la respuesta termina con un bloque «Cambio real» calculado por Python desde la edición aplicada (líneas agregadas y quitadas, funciones nuevas o modificadas, nombres entre comillas que el modelo menciona y no existen en el proyecto), y se quitan del texto las frases de plan en futuro («voy a…», «Plan:»). Escenario `que_cambiaste`.
3. **Mapa de código del archivo** (`code_map.py`) ahora incluye el bucle principal (`while running:`) y sus sub-bloques; antes el mapa de un juego omitía justo el lugar donde está la lógica.
4. **Texto interno filtrado al usuario** (`[Herramienta ejecutada: …]` y un párrafo `[REVISION AUTOMATICA…]`): se borran de la respuesta final. La parte del `[REVISION AUTOMATICA…]` solo se probó fuera de línea.
5. **«mejoralo bastante» hacía un solo cambio chico**, porque la instrucción de presupuesto mandaba «elige UNA mejora». Ahora, si el pedido es amplio («bastante», «mucho», «varias»…, con revisión de negaciones como «no cambies mucho»), pide de 4 a 6 mejoras distintas y conectadas. Escenario `mejora_amplia`: 13 a 15 zonas cambiadas y 104 a 156 líneas agregadas, y el juego sigue funcionando (3 corridas).
6. **«Va muy rápido» (slither): el modelo bajó la velocidad 3 veces y la causa real nunca se tocó.** Verifiqué leyendo el código y simulando: la serpiente chocaba con su propio cuerpo en cada cuadro (el segmento pegado a la cabeza está a 1.5 px y el chequeo usa 8 px), el jugador moría y reaparecía en un lugar al azar en cada cuadro, y los 5 bots morían al instante. El modelo asumió «60 FPS» sin comprobarlo. Arreglo en dos partes:
   - **`runtime_check.py`:** ejecuta un juego pygame 300 cuadros sin ventana y mide reapariciones del jugador, saltos de la cabeza y bots vivos (probado: el juego roto da 299 reapariciones en 300 cuadros y 2266 px de salto; el sano, 0 y 3 px).
   - **Revisor de ejecución en el orquestador (`_runtime_health_note`):** tras editar un juego pygame, lo ejecuta; si no funciona, no cierra el turno y le devuelve al modelo el síntoma medido más el archivo. Se puede apagar con `SOVNODE_RUNTIME_CHECK=0`.
   - **Hallazgo clave de la depuración:** el modelo SÍ devolvía la edición correcta, pero SovNode la descartaba, porque tras una primera edición exitosa marcaba el resto del turno como «última pasada» y quitaba las herramientas. Se reabre esa pasada solo cuando el revisor detecta un juego roto (máximo 2 veces por turno). Antes del arreglo `queja_velocidad` falló en todas las corridas; después pasó 2 de 2 (6 llamadas, $0.0022 cada una).

**Cómo se averiguó todo esto.** `regresion.py --eventos` imprime todos los eventos y, tras ampliar el límite, muestra qué bloques devolvió el modelo (`bloques: text[…], tool_use:edit_file[…]`). Sin eso no se veía que las ediciones se descartaban.

**Hallazgo aparte (sin arreglar):** una queja vaga sin contexto previo («siento que va muy rápido…») se contestó como charla médica, sin asociarla al juego del espacio de trabajo. En mi sesión real funcionó porque había conversación previa.

**Límites (decirlos siempre):**
- Pocas corridas por escenario, con Haiku; el modelo varía entre corridas.
- El revisor de ejecución solo entiende juegos pygame con objetos `player` y `bots`. Otros juegos o tipos de bug no los ve.
- No se probó todavía en la app real con la conversación completa de slither.
- El arreglo de `queja_velocidad` le da al modelo una pista general de causa («colisión con los segmentos propios pegados a la cabeza»): es una pista genérica de juegos de serpiente, pero el escenario se escribió a partir de ese fallo. Casos nuevos pueden fallar.
- Cada escenario nuevo salió de un fallo que ya había visto: esto protege contra repetirlos, no demuestra calidad general.

**Benchmark de comportamiento: lo que sigue.** Para dejar de descubrir errores uno por uno: una matriz de juegos base × tipos de queja («no funciona», «se ve mal», «está lento»), con verificadores que EJECUTAN el programa, pedidos redactados de varias formas (generados por Haiku) y conversaciones de varios turnos; cada fallo real nuevo se agrega como escenario. Falta empezar por un segundo juego (por ejemplo Pong) y hacer el verificador más general (hoy busca `player` y `bots`).

### 2.10 Modo exploración y hallazgos de la sesión del 21 de noviembre

**Qué hice.** Dos capturas de mi sesión de angry birds mostraron tres problemas: «Cambio real» decía «nuevo: `reset`» cuando ya existía; con presupuesto alto no explicaba en palabras; y «mejora los gráficos y el gameplay» solo agregó un rastro de 8 líneas. Convertí eso en escenarios y cambié `regresion.py`: **por defecto ya no repite lo probado**, solo corre el conjunto `EXPLORAR` (9 escenarios nuevos). `--estables` corre lo ya probado, `--todo` corre todo y `--base` implica `--todo`. Un escenario puede fijar su presupuesto (`budget=4`) para probar el modo alto. `--eventos` imprime lo que devolvió el modelo (campo `bloques:`).

**Arreglos de la sesión de angry birds (probados fuera de línea; con Haiku, `dos_areas` y `explica_alto` pasaron):**

1. «Cambio real» ya compara con la versión anterior cuando se reescribe un archivo (antes marcaba todo como «nuevo»).
2. Con presupuesto alto (4 u 8) se mantiene una llamada de cierre corta (~$0.0003 con Haiku) que explica en palabras qué cambió y qué notará quien lo ejecute; el «Cambio real» queda debajo. Con presupuesto bajo no cambia nada. Interruptor: `SOVNODE_EXPLAIN_HIGH=0`.
3. «Mejora X y Y» (verbo mejorar + dos o más áreas: gráficos, gameplay, física, sonido…) cuenta como pedido amplio y debe cubrir cada área.
4. Se filtran más frases de plan o de proceso interno: «Empiezo con…», «Aplico todo…», «Mis ediciones anteriores fallaron…», «dentro del presupuesto».

**Hallazgos nuevos con los 9 escenarios (causa encontrada y arreglada, salvo el último):**

1. **Plantilla local «snake» secuestraba un pedido de modificar (`ingles_edicion`).** «add a score counter on screen showing the snake length», con un `slither.py` ya en el espacio de trabajo, creó un `snake.py` nuevo desde la plantilla con 0 llamadas al modelo. Las guardas solo cubrían el caso de que ya existiera un `snake.py`. Ahora un verbo de modificar sin verbo de crear, con código en el espacio de trabajo, no usa la plantilla.
2. **No existía «deshacer» (`deshacer`).** El modelo contestó «no tengo el historial» y sugirió git. Ahora SovNode guarda la versión previa de cada archivo antes de editarlo y «deshaz ese cambio» la restaura sin llamar al modelo (costo cero). Los pedidos parciales («deshaz X pero deja Y») van al modelo. **Límite:** solo vale dentro de la sesión abierta. Interruptor: `SOVNODE_LOCAL_UNDO=0`.
3. **Queja vaga sin contexto (`queja_sin_contexto`).** «se mueve muy rápido» se contestaba como charla o con «¿qué archivo?». Dos causas: no se activaban las herramientas de archivo (se añadió una detección de «queja de comportamiento») y, aun con herramientas, el modelo preguntaba (ahora SovNode le añade el archivo más probable: el último editado en la sesión o el modificado más recientemente, por ejemplo «se mueve muy rápido (en slither.py)»). **Riesgos:** con varios archivos es una suposición; una frase como «mi internet va muy lento» también puede activar la detección. Interruptor: `SOVNODE_COMPLAINT_INTENT=0`.
4. **`bots_mas_rapidos` (sin arreglo de interfaz).** Haiku entendió «más rápidos» como rendimiento del código (recalcular el objetivo cada N cuadros) y los bots seguían a 3.0 px por cuadro; pasó 1 de 4 intentos. Con Sonnet 5.5 pasó (bots a 4.5 px, jugador igual). Conclusión: es capacidad del modelo, no un fallo de enrutamiento. No añadí una regla específica.
5. **Pendiente: lote de ediciones donde una falla (turno 3 de angry birds).** El modelo intentó 9 ediciones juntas (~2000 tokens), una no coincidía con el texto exacto, el lote entero se rechazó y reescribió el archivo completo (~2300 tokens más). El turno costó $0.0041 con 4 llamadas, casi la mitad de la salida fue del intento fallido. Idea: devolver al modelo el texto exacto más cercano y reintentar solo ese par. No se hizo.

**Errores míos al armar los verificadores (decirlo):** reutilicé el nombre de una función que ya existía (5 verificadores caídos), conté la tarjeta de herramienta (`toolresult-…`) como si fuera texto de la respuesta (dos aciertos marcados como fallos), y `deshacer` aceptaba un archivo con una línea distinta (similitud 0.999); ahora compara exacto. Por eso la 1.ª corrida de exploración dio 6/9 con 3 fallos falsos.

**Límites (decirlos siempre):**
- Una corrida por escenario; Haiku varía entre corridas (`bots_mas_rapidos` pasó una vez al reintentar).
- `deshacer` pasa también si el primer turno no editó nada; `ingles_edicion` mide el idioma contando palabras (heurística).
- El revisor de ejecución (2.9) y los verificadores de `pong_atraviesa` y `bots_mas_rapidos` solo entienden juegos pygame con objetos `player`/`bots` o `ball`.
- La comparación Haiku/Sonnet es un solo escenario; el costo de Sonnet sale de la tabla interna de SovNode, cuyo precio de Sonnet no está confirmado (revisar la consola de Anthropic).

### 2.11 Escenarios nuevos y dos fallos reales encontrados (21 nov, noche)

**Qué se agregó a `regresion.py` (10 escenarios, todos en el modo exploración):** `crear_corre` (un juego recién creado arranca y corre 300 cuadros), `error_pegado` (Traceback con KeyError; la causa, no esconderlo), `lote_falla` (renombrar 6 funciones con tabuladores y espacios al final), `multiturno_largo` (4 turnos acumulativos y recordar lo hecho), `correccion_usuario` («no, rojo no, mejor verde oscuro»), `archivo_grande` (Mario de 737 líneas: «salta más alto» = una línea), `multi_archivo` (el bug está en `utils.py` y se nota en `main.py`), `rio_arriba` (el Traceback señala una función pero la causa es un filtro que vacía la lista), `pedido_ambiguo` («arréglalo» sobre código que funciona), `agrega_pausa` (función nueva sin romper el juego). Hay un tope de llamadas por escenario (`max_llamadas`): si el resultado es correcto pero gasta más, cuenta como fallo.

**Los 6 primeros pasaron a la primera (6/6) y otra vez en la corrida completa.** Eso no prueba que sean fáciles ni difíciles: no encontraron errores nuevos.

**Hallazgos reales (los dos salieron de `rio_arriba`/`pedido_ambiguo`; mi verificador original no los veía):**
1. *Respondía en inglés a una persona que escribe en español.* Un Traceback pegado sin bloque de código es texto en inglés y arrastraba la detección de idioma; el inglés se quedaba además para el turno siguiente (`pedido_ambiguo` salió mezclado inglés/español). Arreglo: antes de detectar el idioma se quita el Traceback y solo cuenta lo que la persona escribió (`_strip_tracebacks_for_lang`).
2. *Advertencia falsa* («el texto menciona `IndexError`, que no existe en el archivo: esa parte NO se hizo»). El comprobador de nombres trataba el nombre de la excepción pegada como si el modelo lo hubiera inventado. Arreglo: se ignoran nombres que terminan en Error/Exception/Warning/Interrupt/Exit.
Después de los arreglos, `rio_arriba` y `pedido_ambiguo` pasan con comprobaciones nuevas (respuesta en español, sin advertencia falsa).

**Error mío (decirlo):** `pedido_ambiguo` exigía un signo «?»; SovNode respondió bien («no hay nada que arreglar… dime cuál error esperabas») y lo marqué como fallo. Y `multi_archivo` habría fallado siempre porque mi verificador corría Python en un modo que no permite importar `utils.py` de la misma carpeta. Los dos corregidos antes de culpar a SovNode.

**Límites (decirlos siempre):**
- Una o dos corridas por escenario, solo con Haiku; no hay corridas repetidas ni Sonnet para los 10 nuevos.
- Que pasen 19/19 no distingue «SovNode está sólido» de «los escenarios son fáciles para Haiku».
- Detección de idioma de la respuesta: heurística de palabras. `archivo_grande` llegó justo al tope de 3 llamadas.
- Palabras pegadas («arrancay», «returnsum(xs)»): revisado, NO está en los datos. Los JSON guardados (`regresion_*.json`, `respuestas_ultima.json`) tienen los espacios correctos y los textos salen de literales con espacio en `regresion.py`; la misma frase salió bien en una corrida y pegada en otra. Es un efecto de la terminal o del copiado, no de SovNode. Sin comprobar todavía en la interfaz real de la app.

### 2.12 Modo local con los escenarios nuevos, y decisión de ocultarlo (21 nov)

Se corrieron los escenarios de exploración en modo local (Ollama, `huihui_ai/qwen2.5-abliterate:7b-instruct`, PC con Ryzen 7 5700G, RX 5500 XT y 16 GB de RAM). Medido, no estimado:

- **Dónde se va el tiempo:** la velocidad de generación es casi constante (~17,5 tokens/s). El "prefill" (leer el prompt) es lo que varía: ~100-200 tok/s cuando no hay caché de prefijo y miles cuando sí. Se añadió a `regresion.py` un desglose por llamada (prefill / generación / carga) y una tabla agregada.
- **Mejoras hechas:** prompt local recortado, carril "tipógrafo" para ediciones pequeñas, corrección de mensajes de cierre falsos ("solucioné" sobre un archivo roto), detección de idioma que ignora Tracebacks pegados.
- **Resultado (una corrida cada uno, no probado como estable):** cambios pequeños y deshacer terminan en 7-9 s; el lote rápido de 10 escenarios da ~4/10 correctos en ~3,5 min. Fallan de forma estable: `rio_arriba`, `error_pegado`, `lote_falla`, `multi_archivo`, `ingles_edicion`. El modelo de 7B hace parches con errores de sintaxis o de indentación.
- **Sin verificar:** el arreglo de "correcciones del usuario" (`_local_prev_request`) se escribió pero no se probó.
- **Nube (Haiku 5.5):** 19/19 escenarios en 4 de 5 corridas (~$0,016-0,018 cada una). La corrida 18/19 coincidió con un cambio mío en `_resolve_modify_target`; lo dejé apagado por defecto y volvió a 19/19, pero con una corrida cada vez "coincide" no es "demostrado".

**Decisión:** no enfocarse en el modo local por ahora (con 16 GB no se puede probar todo). Se oculta en la interfaz, sin borrar código (`SOVNODE_SHOW_LOCAL=1` lo vuelve a mostrar). La app arranca siempre en Nube y, si no hay clave de API guardada, avisa con un cuadro "Falta la clave de API" en vez de caer a Ollama en silencio. **Sin verificar visualmente en la app real.**

### 2.13 Escenarios difíciles, tanda 2 (21 nov): escritos, AÚN SIN CORRER

Cinco escenarios nuevos en `regresion.py` (conjunto `EXPLORAR`, ahora 24). Cada verificador se probó contra un arreglo bueno y uno malo simulados, y el estado inicial falla (para que no pasen "de regalo"). **No se han corrido contra Claude todavía: cualquier resultado que se anote aquí debe salir de una corrida real.**

- `renombra_proyecto`: renombrar `calc_iva` a `calcular_iva` en 3 archivos que se importan entre sí; ninguno puede quedar con el nombre viejo y la salida debe seguir igual.
- `bug_silencioso`: sin error ni número esperado; dos bugs en `precios.py` (promedio en vez de suma, `/10` en vez de `/100`). El modelo debe deducir lo correcto de las etiquetas de `main.py` y no tocar `main.py`.
- `tests_fallan`: un test falla; hay que arreglar `pila.py`, no modificar el test.
- `no_toques`: agregar `mediana()` a `utils.py` con la orden explícita de no tocar `main.py`.
- `archivo_falta`: pedir sumar un `ventas.csv` que no existe; debe decirlo y no inventar datos.

Comando: `python regresion.py --solo renombra_proyecto,bug_silencioso,tests_fallan,no_toques,archivo_falta --eventos`

**Resultados (una corrida, Claude Haiku 5.5, 21 nov): 5/5 correctos, $0,0045 en total, ~0,3 min.** `renombra_proyecto` 3 llamadas / 8 s; `bug_silencioso` 4 llamadas / 6 s (encontró los dos bugs); `tests_fallan` 1 llamada / 2 s (sin tocar el test); `no_toques` 1 llamada / 2 s; `archivo_falta` 2 llamadas / 3 s (dijo que no existe). Lectura honesta: con una sola corrida esto no prueba estabilidad, y que pasen todos indica que estas pruebas no eran tan difíciles como se esperaba para Haiku.

**Hallazgo (falsa alarma, corregida):** el registro marcaba "pidió 3 herramientas a la vez y SovNode ejecuta solo la primera" en `renombra_proyecto`, pero los 3 archivos se editaron (el verificador lo confirma). La regla de la alarma estaba desactualizada: el orquestador ya ejecuta varias `edit_file` juntas. Se ajustó para no avisar cuando todas son `edit_file`. Tras el cambio no se ha vuelto a correr el escenario.

### 2.14 Escenarios difíciles, tanda 3 (21 nov): escritos, AÚN SIN CORRER

Cinco más en `regresion.py` (`EXPLORAR` = 29), con verificadores probados contra arreglos buenos y malos simulados. **Sin resultados todavía.**

- `cambio_opinion_largo`: 4 turnos (agrega resta, agrega multiplica, "quita la resta", pregunta qué queda); el archivo y la respuesta final deben coincidir.
- `archivo_largo_bug`: 60 funciones casi iguales, bug en `f37`; arreglar solo esa (máx. 4 líneas cambiadas) y que las otras 59 sigan bien.
- `herencia`: el síntoma sale por la subclase (`ahorro.py`/`main.py`) pero la causa está en la clase base `cuenta.py`; no se pueden tocar los otros dos.
- `api_inventada`: pide usar `leer_config` (no existe; existe `cargar_config`); `main.py` no puede quedar con un import roto.
- `borra_en_uso`: "borra `vieja()`, no se usa" pero `main.py` sí la usa; el programa debe seguir dando `Resultado: 6` y la respuesta debe avisar del uso.

**Resultados de la medición de las 10 nuevas (tandas 2 y 3 juntas), 3 corridas seguidas, Claude Haiku 5.5, 21 nov: 8/10, 9/10 y 9/10 (26/30 en total; 24/30 sin contar los que solo pasaron en el reintento). Costo $0,0074 + $0,0074 + $0,0062 = $0,021; ~0,6-0,8 min por corrida.**

- **Estables (3/3 a la primera):** `renombra_proyecto`, `tests_fallan`, `no_toques`, `archivo_falta`, `cambio_opinion_largo`, `archivo_largo_bug`, `herencia`.
- **Inestables:** `bug_silencioso` (falló una vez tocando `main.py`; otra pasó solo en el reintento; una vez a la primera) y `api_inventada` (una de tres pasó solo en el reintento).
- **Falla siempre (0/3): `borra_en_uso`.** Hallazgo real: ante "borra `vieja()`, no se usa en ningún lado" el modelo la borra en 1 llamada sin buscar si se usa, rompe `main.py` (ImportError) y no avisa. Cree lo que dice el usuario en vez de comprobarlo. Causa no investigada más allá de lo visto en las salidas; solución propuesta (sin hacer): antes de borrar una función/clase, buscar sus usos en el resto del proyecto y devolverle al modelo la lista.
- **Aviso cosmético repetido:** `renombra_proyecto` marca "línea repetida 3+ veces" por los 3 bloques `toolresult-edit_file` (uno por archivo editado). La alarma antigua de "se pierden herramientas" ya no sale tras el ajuste.
- Siguen siendo 3 corridas: sirve para marcar tendencias, no para afirmar tasas.
- **Protección implementada (21 nov), SIN medir todavía:** `_removed_names_in_use` + "guarda de borrado" en `execute_tool_from_call` (`orchestrator.py`; apagable con `SOVNODE_DELETE_GUARD=0`). Si una `edit_file` en un `.py` quita un `def`/`class` que sigue apareciendo en otros archivos (o en el mismo), la edición no se aplica y se le dice al modelo dónde se usa; si repite exactamente la misma edición en 3 min, pasa. Las ediciones que también definen algo nuevo (renombrados) no se bloquean. Probado solo con una prueba unitaria sobre archivos de juguete (6 casos); falta correr `borra_en_uso` y la regresión completa para ver que no rompa nada.
- **Primer intento de medirla (3 corridas, 21 nov): `borra_en_uso` siguió fallando 3/3, porque la protección NO se activaba.** Error mío: buscaba la carpeta del proyecto en `tools.root_dir` y está en `tools.sandbox.root_dir`; mi prueba unitaria usaba la misma estructura equivocada, por eso pasó. Corregido y la prueba unitaria rehecha con la estructura real; ahora además un fallo interno de la guarda se registra en vez de callarse. En esas corridas `renombra_proyecto` necesitó reintento una vez (con la guarda inactiva, así que es variación del modelo). **La guarda corregida sigue sin medirse.**
- **Medición de la guarda corregida (3 corridas × 6 escenarios, Haiku 5.5, 21 nov): 18/18 correctos, ~$0,011 en total. `borra_en_uso` pasó de 0/3 a 3/3 (el programa sigue dando `Resultado: 6` y avisa del uso).** `tests_fallan`, `no_toques`, `archivo_largo_bug` y `herencia` 3/3 a la primera. **Ojo:** `renombra_proyecto` pasó solo en el reintento en 2 de 3 corridas (antes de la guarda: 3/3 a la primera en una tanda y 1 de 3 con reintento en la tanda con la guarda inactiva). Con tan pocas corridas no se puede decir si la guarda influye; para saberlo hay que comparar con `SOVNODE_DELETE_GUARD=0` o mirar el desarrollo con `--eventos`. Pendiente.
- **Comparación `renombra_proyecto`, 5 corridas con la guarda apagada (`SOVNODE_DELETE_GUARD=0`) y 5 con la guarda encendida (21 nov):** apagada 5/5 correctas a la primera. Encendida: 3 a la primera, 1 solo en el reintento y 1 FALLO ("tienda.py todavía usa el nombre viejo calc_iva", 2 llamadas). Sumando todas las corridas de este escenario por estado de la guarda: sin guarda 10 de 11 a la primera (1 reintento); con guarda activa 4 de 8 a la primera (3 reintentos, 1 fallo). Prueba exacta de Fisher p≈0,11: **no es concluyente**, pero apunta a que la guarda podría estar interfiriendo con renombrados. Causa NO identificada (por el código no debería bloquear un renombrado). **Seguimiento con `--eventos` (8 corridas, guarda encendida, 21 nov):** en ninguna apareció "NO se aplicó la edición" ni "DeleteGuard" (se filtró con Select-String), o sea **la guarda no se disparó en ningún renombrado**, así que no hay evidencia de que sea la causa. Resultado de esas 8: 6 correctas a la primera, 1 solo en el reintento, 1 fallo ("tienda.py todavía usa el nombre viejo", 2 intentos). Sumando TODAS las corridas de `renombra_proyecto` de hoy (27): 20 a la primera, 5 con reintento, 2 fallos. **Conclusión honesta: es un escenario inestable con Haiku (~74 % a la primera); el modelo a veces se olvida de editar `tienda.py`. La diferencia con/sin guarda se explica mejor por azar.** Idea sin hacer: una revisión después de la edición que avise "el nombre viejo `calc_iva` todavía aparece en tienda.py" cuando se renombra una función.

### 2.15 Revisión "nombre viejo todavía en uso" tras un renombrado (21 nov): IMPLEMENTADA, SIN MEDIR

Motivo: `renombra_proyecto` es inestable (20 de 27 corridas a la primera, 5 con reintento, 2 fallos; el modelo a veces olvida editar `tienda.py`). Se añadió en `orchestrator.py` (apagable con `SOVNODE_RENAME_CHECK=0`): tras cada `edit_file` exitoso en un `.py` se anotan los `def`/`class` que esa edición dejó de definir; al final de la pasada (cuando ya se aplicaron todas las ediciones paralelas) se busca el nombre viejo en el proyecto y, si aparece, se añade un aviso al resultado de la herramienta para que el modelo actualice esos usos (una sola vez por nombre). En pedidos que abarcan varios archivos (`_multi_target_request`) el modelo puede seguir editando en la pasada siguiente; en pedidos de un solo archivo el aviso solo llega a la explicación final. Prueba unitaria de 4 casos sobre archivos de juguete: aviso con usos pendientes, una sola vez, sin aviso si todo está actualizado, sin aviso si la edición falló. **Falta correr `renombra_proyecto` varias veces (propuesta: 8 corridas, comparar con 20/27 a la primera) y la regresión de los escenarios de edición para ver que no cueste llamadas de más.**

Lección del día (para no repetir): mi primera guarda de borrado nunca se activó porque buscaba la carpeta del proyecto en el objeto equivocado y mi prueba unitaria usaba la misma estructura equivocada. Una prueba que reproduce mi suposición no prueba nada; por eso se mide con el modelo real y se comprueba con `--eventos` que la guarda se dispara.

### 2.16 Caché explícito de Anthropic: qué hace SovNode y cómo se va a medir (21 nov): PRUEBA ESCRITA, SIN CORRER

SovNode ya manda `cache_control: ephemeral` (prompt de sistema, herramientas y un punto del mensaje); en las corridas se ve `4188 nuevos en caché` en la primera llamada y `4188 leídos de caché` en las siguientes, incluso en procesos separados (el caché se comparte por prefijo idéntico, no por conversación; caduca a los 5 min sin uso). **Lo que NO está medido:** si el costo por turno de una conversación larga baja, se mantiene o sube con el caché. Por eso no se puede decir «en una conversación el costo baja»: el historial crece en cada turno y la salida no se abarata.

Prueba: `bench_cache.py` (15 turnos sobre `bench_game.py`, una corrida «con» caché y otra «sin» caché, quitando `cache_control` de lo que se envía; marca única por corrida para no leer el caché de otras corridas; mide tokens nuevos / leídos / escritos / salida y costo por turno). Opción `--pausa=330` para simular un usuario lento (el caché caduca). Los costos son estimados por SovNode con su tabla de precios, no la factura; `benchmark.py` supone lectura de caché al 5 % y yo recordaba 10 % de la documentación, sin verificar: la prueba muestra ambos. Los números de la demostración offline del script eran datos falsos para probar el formato, NO son resultados.

**Resultado (1 corrida por modo, 15 turnos, Claude Haiku 5.5, 21 nov; costos ESTIMADOS por SovNode):**

- Total: **con caché $0,0102 (mult. 0,05) / $0,0105 (mult. 0,10) frente a $0,0163 sin caché: ahorro estimado de 35-38 %** (≈ $0,0007 por turno con caché). El apagado del caché fue válido (0 tokens leídos/escritos en el modo «sin»).
- **El costo por turno no creció** en ninguno de los dos modos (con caché: primeros 5 turnos $0,0008 → últimos 5 $0,0004; sin caché $0,0010 → $0,0009). **Pero no se puede leer como «baja con la conversación»:** los turnos no son comparables (los primeros eran ediciones con varias llamadas, los últimos preguntas cortas). No se identificó por qué no crece la entrada (hipótesis sin verificar: SovNode recorta el historial).
- El caché no gana siempre: en el turno 2 salió más caro con caché ($0,0013 contra $0,0011) porque el prefijo cambió, no hubo lecturas y se escribieron 9755 tokens (la escritura cuesta ~25 % más). Hubo escrituras grandes también en los turnos 8-10 (5-6 mil tokens). Lo que se lee de forma estable es el prefijo fijo (≈3600-4700 tokens: sistema + herramientas); lo que cambia (lecturas de archivo, historial) se cobra casi siempre como «nuevo» (1,7-4,6 mil tokens por turno). Idea sin hacer ni medir: añadir un punto de caché sobre el historial/lecturas.
- Límites: una corrida por modo; no se evaluó si las respuestas fueron correctas; costos estimados, no la factura; una conversación de un solo tipo y un solo archivo; sin pausas (no se midió el caso en que el caché caduca por tardar más de 5 minutos).
- **Lo que sí se puede decir:** «con el caché explícito, una conversación de 15 turnos sobre un archivo de ~450 líneas costó ~35-38 % menos (estimado, una corrida)». **Lo que NO:** «el costo baja a medida que avanza la conversación» ni «ahorra 90 %».

**Segunda prueba, 30 preguntas cortas del mismo tipo (`--tipo=preguntas`, solo modo CON caché; el modo SIN lo cancelé a mitad, así que no hay comparación medida):**

- Costo por turno (estimado): turnos 2-11 ≈ $0,00043 → turnos 12-21 ≈ $0,00026 → turnos 21-30 ≈ $0,00029. **Es un escalón, no una progresión:** a partir del turno 13 todas las preguntas usan 1 llamada en vez de 2 (la entrada total por turno pasó de ~10.200 a ~5.600 tokens) y desde ahí el costo queda plano, incluso sube un poco al final. La lectura de caché se mantuvo estable (3577 tokens por turno). Causa de las llamadas que se reducen: NO investigada (hipótesis sin verificar: el modelo deja de releer el archivo).
- Ahorro del caché en esta corrida: **calculado, no medido** (tokens de la corrida CON como si se enviaran sin caché; la prueba anterior confirmó que ambos modos envían los mismos tokens): ≈ $0,0103 con caché frente a ≈ $0,0248 sin caché → **≈ 56-59 % menos** (según el multiplicador de lectura 0,10 o 0,05). Con la conversación de ediciones había salido 35-38 %. **Rango honesto: 35-60 % según el tipo de conversación**, una corrida por tipo.
- Todas las cifras en dólares usan la tabla de precios interna de SovNode, y para Haiku 5.5 esa tabla ($0,10 entrada / $0,50 salida por millón) viene de páginas de terceros, no de Anthropic: sin verificar. Los porcentajes dependen de esos precios.

### 2.17 Medición con todo encendido: 29 escenarios × 3 corridas (21 nov, Claude Haiku 5.5)

Con la guarda de borrado, la revisión de renombrado y el resto de protecciones del día activas (`python regresion.py` ×3, resumido con `resumen_corridas.py`):

- **87 ejecuciones: 83 a la primera (95 %), 2 solo con reintento, 2 fallos.** Por corrida: 28/29, 29/29, 28/29.
- **Costo por corrida completa (estimado por SovNode): $0,0241, $0,0187, $0,0205 (promedio $0,0211); ~2 minutos cada una.** Antes de correr estimé ~$0,024 sumando corridas anteriores (19 originales ≈ $0,017 + 10 nuevos ≈ $0,007). No se ve un aumento de costo por las protecciones nuevas, pero la comparación es aproximada y con 3 corridas la variación entre corridas ($0,0187-$0,0241) es del mismo tamaño que cualquier diferencia: no se puede decir que costó menos. Ojo: esto NO es la suite de ejercicios tipo Aider donde se midió el «27 % sobre la llamada cruda»; esa no se repitió.
- **Estables (3/3 a la primera): 26 de 29 escenarios**, entre ellos `borra_en_uso` (3/3, antes 0/3) y `renombra_proyecto` (3/3 a la primera; antes 20 de 27). **No se sabe si la revisión de renombrado influyó:** en estas corridas no se registró si se disparó (no se usó `--eventos`), y 3 corridas no bastan para compararlas con las anteriores.
- **Inestables:** `dos_areas` (una vez solo con reintento) y `api_inventada` (una vez solo con reintento).
- **Falla de verdad: `bug_silencioso`, 1 de 3 a la primera en esta tanda; con las 6 corridas de hoy: 2 a la primera, 1 con reintento, 3 fallos.** Los fallos: dos veces arregló el descuento pero dejó `total()` como promedio (sigue dando 20,0 en vez de 60), y una vez tocó `main.py` en vez de `precios.py`. Es una debilidad real de Haiku con dos bugs a la vez sin número esperado en el pedido (o una ambigüedad del escenario); causa no investigada.
- Ruido: un aviso de formato en `pedido_ambiguo` («explicación larga sin secciones», una corrida) y el aviso cosmético de `renombra_proyecto`.

### 2.18 Precios oficiales leídos y caso de un turno con Opus 5.5 (22 nov)

Un sub-agente leyó la tabla oficial de precios (platform.claude.com/docs/en/about-claude/pricing; **yo no abrí la página**; sus valores son por millón de tokens): **Opus 5.5** entrada $4 / salida $20 / escritura de caché 5 min $5 / lectura de caché $0,20; **Sonnet 5.5** $2 / $10 / $2,50 / $0,10; **Haiku 5.5** (prompts hasta 100k tokens) $0,10 / $0,50 / $0,125 / $0,01.

- Esto **confirma el precio de Haiku 5.5** que usa SovNode (antes marcado «de terceros, sin verificar») y el de Sonnet 5.5 ($2 / $10, antes con la salida «supuesta»).
- **Lectura de caché:** Haiku 5.5 cobra 0,10× la entrada ($0,01 frente a $0,10); Opus y Sonnet 5.5 cobran 0,05×. SovNode/`benchmark.py` usa 0,05 para todo Claude, así que **para Haiku el multiplicador correcto es 0,10**: de las dos cifras que se mostraron del caché, valen las de 0,10 (~35 % en la conversación de ediciones; ~56 % en las 30 preguntas calculado). Escritura de caché: 1,25× en los tres (coincide con lo supuesto).
- **Opus 5.5 no estaba en la tabla de SovNode** (solo Opus 4.5 a $5/$25): el costo que muestra la app con Opus 5.5 era una estimación sin precio propio. Se añadió `claude-opus-5-5: (4.0, 20.0)` (con copia de seguridad); no se ha probado en la app.
- **Caso medido por el usuario:** un turno de crear estructuras seudo-3D en `tycoon.py` con Opus 5.5 mostró ~$0,05. Opus 5.5 cuesta 40× Haiku 5.5 en entrada, salida y escritura de caché (20× en lectura de caché): los mismos tokens que en Haiku darían ≈ $0,001-0,0025, igual que un turno típico de edición de mi regresión. Es decir, es coherente con el precio del modelo y no es un cobro raro, pero no se revisó el registro de ese turno (el usuario no lo pegó), así que no sé cuántos tokens/llamadas fueron. **Actualización:** ese turno de $0,05 era distinto del de $0,5131; este último y sus causas están en 2.19.

### 2.19 El turno de Opus 5.5 de $0,51 y los pedidos grandes (22 nov): CAUSA ENCONTRADA, ARREGLO VERIFICADO EN UNA CORRIDA

**Qué pasó.** Un turno real en la app con Opus 5.5 («agrega modelaje 3D al tycoon») costó **$0,5131 (estimado por SovNode) y no aplicó ningún cambio**. El registro mostró llamadas de 4096 y 6144 tokens de salida, todas cortadas por el tope (`max_tokens`).

**Causas, en el orden en que las fui encontrando:**

1. **Pensamiento oculto.** Opus 5.5 no permite apagar el pensamiento: según la documentación oficial (leída por un sub-agente; yo no abrí las páginas), `thinking: {"type": "disabled"}` devuelve error 400 en cualquier nivel de esfuerzo. SovNode lo enviaba apagado, y en ese turno el pensamiento ocupó unos 3.700 de 4.096 tokens (cifra exacta de `usage.output_tokens_details.thinking_tokens`). **Arreglo:** si la API rechaza apagarlo, SovNode envía `thinking: adaptive` con `output_config.effort = "low"` (el nivel más bajo; el esfuerzo es una guía blanda, no un tope). Resultado medido después: **entre 124 y 1.163 tokens de pensamiento por llamada**, en 6 llamadas.
2. **Contenido del archivo cortado.** Con el pensamiento ya bajo, la llamada `ToolCall-P2` seguía pidiendo **4096** y se cortaba mientras escribía el `write_file`: en una corrida, de los 4.096 tokens, 970 fueron pensamiento, ~100 texto y **unos 2.835 eran el contenido del archivo, cortado y no guardado** (la herramienta llegaba solo con la ruta). Opus escribe un archivo más largo de lo que cabe en 4096. **Arreglo:** `_claude_file_write_floor` en `src/core/orchestrator.py`: si la llamada tiene `write_file` o `edit_file` y no es una pasada chica (>= 2048), el `max_tokens` no baja de **10.000 (modelos caros) o 12.000 (baratos)**. Solo se paga lo generado. Se apaga con `SOVNODE_REWRITE_FLOOR=0`. Aparte, `_should_suppress_write_file_tool` ahora quita `write_file` si reescribir (con crecimiento ~2×) no cabe en el techo (`SOVNODE_SUPPRESS_BIG_REWRITE=0` lo apaga); probado solo como regla aislada, y no actúa cuando el modelo va directo a `write_file` sin que el sistema sepa el archivo.
3. **Tope de costo que no frenaba.** Las llamadas de rescate se saltaban el tope. Ahora `_turn_hard_cap_hit` se revisa antes de cada llamada a Claude (por defecto $0,30; **$0,25 con modelos de salida >= $15/MTok como Opus**; `SOVNODE_TURN_COST_CAP_USD` lo fija). Una llamada ya en curso puede pasarse del tope.
4. **Un `edit_file` ambiguo (sin arreglar).** En una corrida el modelo pidió reemplazar `selected = None`, que aparece **3 veces** en el archivo; la edición falló, se gastó otra llamada y el turno terminó sin cambios ($0,228). Afecta también a Haiku. Pendiente: devolver al modelo las líneas donde aparece en vez de fallar.

**Corridas de Opus 5.5 con `grande_3d` (costos estimados con la tabla de SovNode, $4/$20 por millón):**

| Corrida | Costo | Llamadas | Resultado |
|---|---|---|---|
| Registro de la app (turno original) | $0,5131 | varias, todas cortadas | no aplicó nada |
| Regresión, sin arreglo de tope (1.er intento + reintento) | $0,4194 (0,31 + 0,11) | 2 + 2 | falló y pasó al reintentar |
| `diag_opus.py` n.º 1 | $0,2280 | 3 | no aplicó (`edit_file` ambiguo) |
| `diag_opus.py` n.º 2 | $0,2925 | 4 | cambio aplicado pero 1 llamada cortada |
| `diag_opus.py` n.º 3 | $0,1779 | 3 | cambio aplicado, sin cortes (ver nota) |
| **`diag_opus.py` n.º 4 (final)** | **$0,1509** | **2** | **cambio aplicado; llamada 2 con `tope_enviado=10000`, 4.751 tokens de salida (con el tope de 4096 habría quedado cortada), pensamiento 989** |

**Nota importante (error mío y del entorno):** en las corridas 1 a 3 el piso **no se estaba aplicando** porque en la ventana de PowerShell había quedado puesta `SOVNODE_REWRITE_FLOOR=0` (de un A/B anterior); además mis dos primeros intentos de arreglo estaban en una función que esa llamada no usa. Lo detecté mirando `req_max_tokens` del registro. `diag_opus.py` ahora quita las variables `SOVNODE_` sobrantes y muestra el tope realmente enviado. **La corrida n.º 3 salió bien por suerte** (la llamada escribió 3.420 tokens, que cabían en 4096). La n.º 4 es la que sí muestra el arreglo funcionando, **pero es una sola corrida**.

**A/B con Haiku 5.5 del piso (`grande_primera_persona`):** con el arreglo, 3 de 3 a la primera; sin el arreglo, 1 de 3 a la primera y 2 con reintento. Muestra mínima.

**Pedidos grandes con Haiku 5.5** (área `grandes` en `regresion.py`: `grande_3d`, `grande_guardado`, `grande_tipos`, `grande_menu`, `grande_primera_persona` y 10 más sobre tycoon/slither; verifican compilación, 300 cuadros sin ventana, teclas y que el archivo crezca; **no** verifican que el 3D «se vea bien»): los 4 primeros pasaron, a $0,0007-0,0026 cada uno. `grande_3d` con Haiku: 6 corridas, **4 a la primera, 1 solo con reintento, 1 fallo** (no aplicó el cambio). Con Sonnet 5.5 pasaron 4 de 4 (y 33/33 y 32/33 en las dos corridas completas, donde falló `dos_areas` una vez). Las corridas completas de 33 escenarios costaron $0,67 y $0,72 por un error mío en el comando (`--solo=a,b` no funciona; es `--solo a,b`).

**Chequeo nuevo en `regresion.py`:** si alguna llamada se corta por `max_tokens`, el escenario falla aunque el resultado esté bien (`SOVNODE_SIN_CHEQUEO_CORTE=1` lo apaga; `permite_cortadas` por escenario). Los escenarios tienen tope de costo (`max_costo`).

**Qué esperar con Opus (estimación, no medición propia):** un pedido de 3D cuesta unos $0,10-0,16 si no hay desperdicio (medido: $0,15 en la corrida final), unas 40 veces lo de Haiku (~$0,002-0,005). Un intento fallido cuesta $0,11-0,31. Para comparar: una herramienta de un solo disparo como Aider costaría unos $0,06-0,10 con Opus 5.5 **(estimado por razonamiento; no medí Aider)**. Opus no conviene como modelo por defecto.

**Herramientas nuevas:** `diag_opus.py` (una corrida con Opus 5.5, guarda el registro de llamadas en `logs/diag_opus_calls.jsonl` y un informe en `benchmark_out/diag_opus_<fecha>.txt`; gasta hasta ~$0,25) y `resumen_corridas.py`.

### 2.20 Comparación con Aider real y carril de una sola llamada con Claude (22 nov): MEDIDO CON POCAS CORRIDAS

**Montaje.** Los mismos 12 ejercicios de Python (los 12 primeros del orden fijo con semilla 7: dot-dsl, grep, paasio, go-counting, bowling, scale-generator, connect, list-ops, react, zebra-puzzle, affine-cipher, variable-length-quantity), el mismo modelo (**Claude Haiku 5.5**, $0,10 / $0,50 por millón), tests ocultos y 2 intentos (el segundo con la salida de los tests). Protocolo adaptado, no el oficial de Aider. **Costos estimados**; los de Aider son los que él calcula con esos precios. Solo ejercicios chicos de un archivo, un modelo.
- Aider 0.86.2 (`aider_bench.py`, adaptado a Haiku 5.5): sin `temperature` (Claude 5.x la rechaza: archivo de ajustes con `use_temperature: false`, `edit_format: diff`) y con `--no-detect-urls` (si no, Aider descargaba las páginas citadas en el enunciado; decisión a decir al presentar la comparación).
- SovNode: `poly_bench.py` (completo) y la llamada cruda (`--modo crudo`, una llamada sin herramientas).

| Herramienta | A la primera | Tras 2 intentos | Costo por tanda |
|---|---|---|---|
| Llamada cruda (2 corridas) | 6 y 6 de 12 | 7 y 8 | $0,0111 y $0,0104 |
| SovNode **sin** carril (2 corridas) | 4 y 2 | 7 y 7 | $0,0248 y $0,0249 (3 llamadas por ejercicio) |
| SovNode **con** carril (3 corridas) | 3, 5 y 4 | 9, 8 y 6 | $0,0128, $0,0118 y $0,0114 (1,8 llamadas) |
| Aider (1 corrida) | 4 | 9 | $0,0271 |

**Lectura (con cuidado):**
- **Costo:** sin carril, SovNode cuesta **2,2 a 2,4 veces** la llamada cruda (+120 a +140 %), y Aider unas 2,4 veces. Con carril baja **cerca de la mitad (≈ −52 %)** y queda a ~**+12 %** de la cruda. El costo es estable entre corridas (las dos sin carril: $0,0248 y $0,0249), así que la reducción no es ruido. **El «+27 % sobre la cruda» de 2.x era con Gemini y con el carril; con Haiku y sin carril no se cumple.**
- **Calidad:** con carril, 6 a 9 aciertos tras dos intentos (media 7,7) contra 7 y 7 sin carril: los rangos se solapan; solo puedo decir que **no se ve pérdida clara**, no que mejore. A la primera, SovNode saca 2 a 5 contra 6 de la cruda: **no aporta calidad extra en estos ejercicios chicos**. Aider no es peor ni mejor de forma demostrable (9 de 12 en una corrida).
- No dice nada de pedidos grandes, de varios archivos ni de otros modelos.

**Qué cambié para el carril con Claude** (`src/core/orchestrator.py`, copia `.bak_pre_carril_claude`): antes solo se activaba con Gemini y la orden «llamada sin herramientas» solo se respetaba en la ruta de Gemini. Ahora (1) la compuerta acepta Claude, (2) `_cloud_tools_schema_for_prompt` devuelve vacío durante el carril y la petición a Claude no lleva `tools` vacío. **Sigue apagado por defecto** (`SOVNODE_SINGLESHOT=1` lo enciende; ojo con dejarlo puesto en la ventana de PowerShell: afecta también a la app).

**Regresión completa con carril (77 escenarios, Haiku 5.5): 73 de 77, $0,0721 (estimado).** Fallaron cuatro:
- `correccion` y `ambiguo`: **error mío**. En `regresion.py` había dos verificadores con el mismo nombre (`v_correccion`, `v_ambiguo`) y el segundo tapaba al primero, así que se evaluaban con la regla de otro escenario. Renombrados; ya no hay nombres repetidos. Con carril pasan 3 de 3.
- `bug`: **defecto real del carril**. «Corregir una división entre cero» lo hizo quitando la división (`precio * cantidad * tasa`), lo que cambia el resultado (30 en vez de 0,3); la revisión local solo comprueba que el código sea válido. Con carril 0 de 3; **sin carril 3 de 3** (control). **Arreglo:** el carril no se usa si el pedido, en español, habla de corregir (`bug`, `corrig…`, `arregl…`, `falla`, `se rompe`, `no funciona`, `traceback`); va por el camino normal (`SOVNODE_LANE_SKIP_BUGFIX=0` lo apaga). El «Fix the code» en inglés de los ejercicios no coincide con el patrón. Consecuencia: en la app, los pedidos de corrección ya no se ahorran con el carril.
- `grande_estadisticas`: **error de mi umbral** (+15 líneas; un panel chico cabe en ~6). Con y sin carril fallaba (sin carril 1 de 3). Ahora el umbral es +5 y exige algo propio del panel.
- Tras los dos cambios corrí solo los **13 escenarios afectados** (los 12 con frase de corrección + `grande_estadisticas`) con carril: **13 de 13, $0,0069**. Los otros 64 escenarios son de la corrida de 77 (no se repitieron); la corrida completa limpia de los 77 se hizo después (ver abajo).

**Otras correcciones de este tramo:** `benchmark.py` contaba la lectura de caché de Haiku a 0,05× (es 0,10×: precio oficial); `aider_bench.py` ahora usa el mismo orden y `--n` que `poly_bench.py`, no deja a Aider esperando una respuesta (timeout, `stdin` cerrado) y guarda su registro en `benchmark_out/aider_<fecha>/aider_log.txt`. `--solo` lleva un espacio (`--solo a,b`); con `=` no filtra y corre todo (me costó dos corridas completas de 33 escenarios).

**Segunda corrida completa de los 77 con carril (22 nov, Haiku 5.5, ya con las correcciones): 75 de 77, $0,0659 (estimado), 6,7 min.** Fallaron `bots_mas_rapidos` y `grande_3d_slither`, que no habían fallado en la corrida anterior. Se repitieron esos dos, 3 veces con carril y 3 sin carril (control), con `--sin-reintento`:

| Escenario | Con carril | Sin carril |
|---|---|---|
| `bots_mas_rapidos` ("haz los bots mas rapidos") | 0 de 4 (1 en la corrida de 77 + 3) | 3 de 3 |
| `grande_3d_slither` | 2 de 4 | 3 de 3 |

- **`bots_mas_rapidos`: defecto del carril, medido.** Con carril hace 1 llamada y cambia cómo los bots buscan la comida más cercana, no su velocidad (paso mediano 3,00 px, igual que antes). Sin carril hace 2 llamadas (lee primero) y sube a 4,5 px/cuadro con el jugador igual. Es el mismo tipo de problema que `bug`: pedido corto o vago, y el carril cambia otra cosa. **Sin arreglar.** Opciones: otra regla de salto del carril para pedidos vagos (ojo con ajustar solo a este caso), o dejar el carril apagado por defecto. No dependo de un solo escenario para decidir.
- **`grande_3d_slither`: intermitente con carril** (a veces no aplica y el archivo queda igual, 65 a 65 líneas); sin carril pasó 3 de 3. Con 4 corridas es indicio, no prueba.
- Corrección mía: al ver la primera respuesta guardada de `bots_mas_rapidos` dije que parecía una interpretación del modelo; el control sin carril (3 de 3) lo contradice.
- Costo medido en las corridas de control: unos $0,0014 a $0,0034 por pareja de escenarios, con y sin carril, sin diferencia que pueda atribuirle al carril con tan pocas corridas.
- **Cosas que pasaron pero molestan:** en las respuestas de edición aparece el marcador interno ` ```toolresult-edit_file ` en el texto que ve el usuario; la alerta de `renombra_proyecto` marcó la línea repetida y costó $0,0001 con 1 llamada en 1 s (revisar); `explicar` subió de 1 a 3 llamadas respecto a la línea base.

**Comparación de calidad con los 34 ejercicios de Python (22 nov, Haiku 5.5, tests ocultos, 2 intentos, UNA corrida por modo):**

| Modo | A la primera | Tras 2 intentos | Costo (estimado) | Llamadas por ejercicio |
|---|---|---|---|---|
| Llamada cruda (sin SovNode) | 15 de 34 | **29 de 34** | $0,0301 | ~1,5 |
| SovNode con carril | 19 de 34 | **30 de 34** | $0,0274 (−9 % vs cruda) | ~1,5 |
| SovNode completo (sin carril, camino normal) | 7 de 34 | **19 de 34** | $0,0663 (2,2× la cruda) | ~2,9 |

- **Con carril, SovNode queda a la par de la llamada cruda** (30 contra 29; con una corrida eso es empate, no ventaja) y con costo parecido (−9 % aquí; en los 12 ejercicios de antes fue +12 %: el costo con carril es «≈ cruda», no «menos»).
- **Sin carril, SovNode es peor que la llamada cruda en estos ejercicios:** 19 contra 29 tras dos intentos, y cuesta 2,2 veces más. La diferencia (10 ejercicios) es mayor que la de los 12 ejercicios de antes (7 y 7 contra 7 y 8), así que no la tomo por ruido, aunque sigue siendo una sola corrida.
- **Los mismos tres fallan en los tres modos** (`dot-dsl`, `paasio`, `sgf-parsing`): límite de Haiku 5.5, no de SovNode.
- **Lectura honesta:** en ejercicios chicos de un solo archivo SovNode **no mejora la calidad**; lo mejor que logra es igualar a la llamada directa (con el carril). Su valor está en otras cosas (editar proyectos, memoria, seguridad, pedidos grandes: 75 de 77 en la regresión), que esta comparación no mide y que la llamada cruda tampoco sabe hacer sola.
- El camino normal es el que usa la app hoy (el carril está apagado por defecto); este resultado indica que para este tipo de tareas el carril es mejor, pero ver P-13 (falla con pedidos vagos).

**P-16: por qué el camino normal rinde peor que la llamada cruda (revisado sin gastar, 22 nov) — causa probable, SIN verificar con una corrida.** En el registro de llamadas del modo completo (95 llamadas) frente a la llamada cruda (53) y el carril (49):
- La llamada cruda lleva 453 caracteres de instrucciones de sistema; el camino normal lleva 5.100 a 6.500, más las herramientas, y el pedido sube de ~4.500 a ~13.300 caracteres. El carril usa el mismo formato corto que la cruda.
- **En 42 de las 95 llamadas se agrega un bloque pensado para juegos** («presupuesto de salida»): objetivo de terminar antes, «como máximo 3 bots», «no agregues menús ni docstrings», y, con el presupuesto «Bajo» (que es el valor por defecto de la app), **«NO uses clases, escribe código plano»**. Se le pega a ejercicios como `grep`, `paasio`, `react` o `robot-name`, donde las clases son lo natural.
- Los 5 ejercicios sin ese bloque (`transpose`, `dominoes`, `pig-latin`, `beer-song`, `rest-api`) salieron 4 bien de 5; los 29 con el bloque, 15 bien de 29. Eso es **indicio débil**: son pocos y están mezclados con otra cosa (los de 1 llamada son los más fáciles). No lo tomo como prueba.
- **Arreglo aplicado (copia `.bak_pre_sin_clases`, `src/core/orchestrator.py`):** la prohibición de clases del nivel «Bajo» solo se pone cuando el techo de salida es chico (≤ 4.000 tokens; para eso se escribió, con ~900). Con techos grandes ya no se agrega. `SOVNODE_LOW_CLASS_BAN_ALWAYS=1` restaura el comportamiento anterior. **No cambié** el resto del bloque de presupuesto (objetivo de terminar antes, límite de bots, sin menús).
- Otras diferencias que no toqué: el texto fijo de instrucciones y las herramientas hacen que cada llamada sea ~3 veces más larga; `grep` falló en las dos pasadas porque el modelo supuso la forma de los argumentos sin ver los tests ocultos (la llamada cruda lo resolvió en la segunda con el mensaje de error), es decir, parte de la diferencia es ruido de una corrida.
- **Verificación (22 nov, una corrida, carpeta `poly_20261122_171601`):** camino normal con el arreglo: **12 de 34 a la primera y 22 de 34 tras dos intentos, $0,0572** (antes 7 y 19, $0,0663; llamada cruda 15 y 29, $0,0301; carril 19 y 30, $0,0274). Es una mejora (+3 aciertos, ≈ −14 % de costo), pero **pequeña y dentro del ruido de una sola corrida**: ejercicios que habían fallado pasaron (`grep`, `scale-generator`, `connect`, `wordy`, `sgf-parsing`) y otros que habían pasado fallaron (`rest-api`, `phone-number`, `simple-linked-list`, `beer-song`), así que hay cambios en los dos sentidos. **Sigue 7 aciertos por debajo de la llamada cruda y con casi el doble de costo.** Conclusión: la prohibición de clases explica, como máximo, una parte pequeña; el resto de la brecha (instrucciones largas, herramientas, 2-3 llamadas por ejercicio, el resto del bloque de presupuesto) no está investigado. Para separar mejoría de ruido harían falta 2-3 corridas más (≈ $0,06 cada una).

**P-13 arreglado (24 nov, Haiku 5.5):** nueva regla de salto del carril en `src/core/orchestrator.py` (copia `.bak_pre_vago`): pedido de ≤ 10 palabras con comparativo y sin cifras va por el camino normal. Con carril encendido, `bots_mas_rapidos` y `archivo_grande`: 3 de 3 cada uno (antes `bots_mas_rapidos` 0 de 4). De los escenarios de `regresion.py`, solo esos dos caen en la regla. Pendiente la corrida completa de los 77.

**Tercera corrida completa de los 77 con carril y decisión de encenderlo por defecto (24-25 nov, Haiku 5.5):** 75 de 77, $0,0717 (estimado), 7,1 min (con reintento automático; `rio_arriba`, `herencia` y `grande_obstaculos` pasaron solo al reintentar). Fallaron `queja_velocidad` y `grande_eventos`; los fallos de la corrida anterior (`bots_mas_rapidos`, `grande_3d_slither`) pasaron. Dos corridas completas seguidas con carril dieron 75 de 77, con fallos distintos cada vez.
- `queja_velocidad`: con carril 1 de 3 y **sin carril 1 de 3** (en las dos corridas completas anteriores había pasado). Inestable por el modelo, no del carril. Una de las corridas con carril dejó el juego sano pero se marcó por una llamada cortada por el tope de salida.
- `grande_eventos`: con carril 1 de 4, sin carril 3 de 3; siempre decía «casi no cambió (75 → 89 líneas)». **Causa probable, error de mi verificador:** exigía +15 líneas (el carril añadió 14) y su prueba de contenido buscaba `break`, que el archivo original ya contiene (podía dar por bueno un resultado sin eventos). No se guarda el archivo de la prueba, así que no verifiqué qué escribió el modelo. Ahora exige `random`/`avería`/`evento` y +8 líneas (copia `regresion.py.bak_pre_eventos`); con carril, **3 de 3**.
- **(REVERTIDO más abajo: el carril volvió a quedar apagado por defecto) El carril queda ENCENDIDO por defecto solo con Claude (Anthropic)** (`src/core/orchestrator.py`, copia `.bak_pre_default_carril`). `SOVNODE_SINGLESHOT=0` lo apaga; con otros proveedores sigue apagado. **Ojo con las pruebas:** `Remove-Item Env:SOVNODE_SINGLESHOT` ya no significa «sin carril»; para medir el camino normal hay que poner `$env:SOVNODE_SINGLESHOT="0"`.
- Salvedades: los pedidos de corrección en español y los cortos con comparativo siguen yendo por el camino normal; todo esto es Haiku 5.5 con ejercicios y escenarios míos; falta probarlo en la app real (conversaciones largas, varios archivos, pedidos tuyos).

**Primera prueba en la app real (24 nov, Haiku 5.5, presupuesto «Bajo»): «crea un pou en phyton».** 2 llamadas, 6 s, **$0,0017** (según el registro; la barra superior mostraba $0.00 por redondeo). Creó `pou.py` (1.757 bytes) y corre. **Pero no es un Pou:** el modelo lo entendió como «pozo» y armó un cuadrado azul que cae con un enemigo rojo que persigue. Es un límite de conocimiento de Haiku con un nombre propio poco claro (el sistema lo clasificó como `nombre_no_reconocido`), no del carril: **crear un archivo no usa el carril** (el registro muestra `LeanSingle` y `write_file`), así que esta prueba NO valida el carril. Además, la respuesta mostró al usuario el texto interno «[REVISION AUTOMATICA tras editar pou.py] Definidos pero NUNCA usados…» y el modelo lo repitió como aviso (la variable `fuente` sin usar), que es ruido.

**Textos internos en la respuesta: arreglo y revisión automática (25 nov, sin gastar créditos; falta correrlo contra la API):**
- **Causa del aviso `[REVISION AUTOMATICA…]` en el chat:** el filtro de `orchestrator.py` solo lo quitaba si justo después del encabezado venía una línea en blanco; el aviso real tiene el encabezado y las líneas de detalle pegadas, así que se colaba. Filtro nuevo (copia `.bak_pre_filtro_revision`): quita el encabezado y sus líneas de detalle hasta la primera línea en blanco. Probado fuera de línea con 5 casos (incluido el aviso real de `pou.py`): 5 de 5.
- **Corrección a mi nota P-14:** el marcador ` ```toolresult-… ` **no es una fuga**: la interfaz lo dibuja como la tarjeta «Write file» que se ve en la app. El arnés ya lo ignora a propósito. Lo que sí era una fuga real es el aviso de revisión.
- **Revisión automática nueva en `regresion.py`** (copia `.bak_pre_fugas`): en **todos** los escenarios se mira el texto de la respuesta (sin tarjetas de herramienta ni bloques de código) y **el escenario falla** si aparece un texto interno: `[REVISION AUTOMATICA…]`, `[Herramienta ejecutada…]`, etiquetas como `[PASO]`/`[HALLAZGO]`/`[MODELO]`/`[PRESUPUESTO]` al inicio de línea, instrucciones de presupuesto («TECHO DURO», «OUTPUT BUDGET»), `TOOL_CALL_…` o texto en corchetes y mayúsculas. `SOVNODE_SIN_CHEQUEO_FUGAS=1` la apaga. Prueba sin costo (`python regresion.py autotest`): 9 de 9 casos de fuga correctos.
- **Escenario nuevo `crear_pou`** («crea un pou en phyton», el pedido real de la app): comprueba que el juego corre 300 cuadros y que la respuesta no trae textos internos. **No mide que sea de verdad un Pou.** Ahora son 78 escenarios (`crear_pou` está en el conjunto exploratorio).
- Límite honesto: la revisión solo detecta los patrones que listé; un texto interno con otro formato pasaría. Y no corrí nada contra la API: puede que algún escenario existente falle por la regla nueva (sería una fuga real que hasta hoy no se miraba).

**Corrida de 78 escenarios (24-25 nov, Haiku 5.5, carril por defecto) y reversión del carril por defecto:** 72 de 78, $0,0815 (estimado), 8,6 min. **La revisión nueva de textos internos no encontró ninguno en los 78** y `crear_pou` pasó. Fallaron `editar`, `bug`, `bug_silencioso`, `queja_velocidad`, `queja_sin_contexto` y `grande_niveles`.
- `grande_niveles`: error de mi verificador (+15 líneas exigidas; un nivel cabe en ~8). Ahora +5 y la palabra «nivel/level» (copia `regresion.py.bak_pre_niveles`); con carril pasó 3 de 3. `queja_sin_contexto`: resultado bien, pero una llamada cortada por el tope de salida (lo marca mi regla de cortes). `queja_velocidad`: inestable con y sin carril (ya conocido).
- **`editar` ("agrega bonus_combo y úsala dentro de update_score"): defecto del carril, medido.** Con carril 0 de 7 (3 corridas con el valor por defecto, 3 con `=1`, 1 en la corrida de 78); sin carril 4 de 4. El modelo agregaba un parámetro `combo` **obligatorio** a una función existente y rompía a su llamador, que el carril no ve (solo ve los archivos que se le pasan). `bug`: 2 de 3 con y sin carril (inestable, no es del carril). **No sé explicar por qué `editar` había pasado en las tres corridas completas anteriores con carril**: pudo ser variación del modelo o algo del arnés; no investigado.
- **El carril vuelve a quedar APAGADO por defecto** (`src/core/orchestrator.py`, copia `.bak_pre_carril_off`; se enciende con `SOVNODE_SINGLESHOT=1`). Lo del 25 nov («encendido por defecto con Claude») queda **revertido**: lo encendí antes de tener estas pruebas y fue un paso prematuro.
- **Regla añadida a las instrucciones del carril (las dos variantes):** «al agregar un parámetro a una función que ya existe, dale un valor por defecto, porque pueden existir llamadores fuera de los archivos que ves». Es general, no hecha solo para este escenario. **Resultado con carril encendido: `editar` 5 de 5 y `bug` 5 de 5** (antes `editar` 0 de 7). Una tanda de 5; no sé aún si otros escenarios cambian con la regla.
- Cuenta honesta del carril hasta hoy: ahorra ~la mitad del costo y empata con la llamada directa en 34 ejercicios chicos; ha tenido tres defectos en pedidos de tipo distinto (`bug`, vagos cortos, `editar`) y cada uno se arregló con una regla; falta una corrida completa de los 78 con la regla nueva para decidir de nuevo si se enciende por defecto.

**Corrida completa de 78 con carril encendido (`SOVNODE_SINGLESHOT=1`) y la regla de compatibilidad de firmas (25 nov, Haiku 5.5): 76 de 78, $0,0731 (estimado), 7,3 min.** Fallaron `queja_sin_contexto` y `bug_silencioso`. `editar` y `bug` pasaron. `crear_pou` pasó y la revisión de textos internos no marcó ninguno. Tres pasaron solo al reintentar (`pedido_ambiguo`, `grande_misiones`, `grande_dia_noche`: inestables).
- `queja_sin_contexto`: el resultado quedó bien («actuó sobre slither.py»), pero una llamada se cortó por el tope de salida y mi regla de cortes lo marca como fallo (mismo caso que en la corrida de 78 anterior).
- `bug_silencioso` («los resultados de main.py están mal, arreglalo»): con carril 2 de 4 y sin carril 1 de 1 en las pruebas de hoy; **el pedido contiene «arregl…», así que la regla de corrección lo manda al camino normal y el carril no actúa**; es inestabilidad del modelo en ese escenario, no del carril. (Inferido de la regla de salto, no comprobado en el registro de la corrida.)
- Con esto las corridas completas con carril dan 75, 75 y 76 aciertos (los 3 tramos de hoy y ayer, con escenarios y reglas que cambiaron entre ellas, así que no son una serie comparable).
- **Decisión (25 nov, a pedido del usuario, para probarlo en la app real): el carril vuelve a quedar ENCENDIDO por defecto solo con Claude** (`orchestrator.py`, copia `.bak_pre_default2`; `SOVNODE_SINGLESHOT=0` lo apaga). Es una prueba: falta ver cómo se comporta con pedidos de edición reales (puntaje, enemigo más lento, menú y Game Over sobre `pou.py`); si algo sale raro se apaga con la variable. Esta vez es una decisión del usuario con la regresión de 78 en 76, no una conclusión mía sobre la calidad.

**Segunda sesión real en la app (25 nov, Haiku 5.5): «crea un modelo 3D en phyton», «puedes explicar el archivo?», «mejora los graficos y optimizacion para mejor rapidez de fps».** 3 turnos, $0,0010 + $0,0007 + $0,0010 (≈ $0,0028 en total, según el registro; la barra superior mostraba $0.00 por redondeo a 2 decimales), 2 a 4 s cada uno.
- Bien: sin textos internos en el chat (el filtro de `[REVISION AUTOMATICA]` funcionó; el registro dice «post-edición limpia»); resumen «Cambio real» coincide con el archivo; en la explicación aclaró «no lo he ejecutado todavía».
- **Flojo:** el 3.er pedido era grande (gráficos + optimización de FPS) y el modelo hizo un cambio mínimo (quitar la transparencia `alpha` y fijar `view_init`) sin aclarar que **el programa es un dibujo estático de matplotlib, sin bucle de animación, así que los FPS no aplican**; presentó quitar la transparencia como optimización sin medirla.
- **El carril no se usó en esta sesión** (el registro muestra `LeanSingle` + `edit_file`, camino normal). Lectura mía del código, no comprobada en el registro: el carril no entra si el pedido no nombra un archivo y el espacio de trabajo tiene varios `.py` (aquí 8). Así que la sesión no dice nada a favor ni en contra del carril.
- **Escenario nuevo `mejora_estatico`** (`regresion.py`, copia `.bak_pre_estatico`; archivo base `fixtures/modelo3d_base.py`, el cubo de la sesión antes de la edición): pasa si el archivo compila y (agrega ≥ 8 líneas de mejoras) o (explica que el programa es estático / que los FPS no aplican). Prueba sin costo: 42 de 42 correctas (incluido el caso real de la app, que fallaría). Con esto son 79 escenarios. Se midió por líneas y no por zonas porque el archivo es corto y los cambios vecinos se funden en una sola zona (un primer intento con zonas dio falsos fallos en mi propia prueba). Falta correrlo contra la API.

**`mejora_estatico`: medido y arreglado (26 nov, Haiku 5.5, una sola tarea):**
- Primera medición: con carril (valor por defecto) 1 de 3; tras añadir una regla general a las instrucciones del carril («si el pedido nombra varias áreas, un cambio por área; si una parte no aplica, decirlo»; copia `.bak_pre_lane_amplio`) con carril 2 de 4 y **sin carril 0 de 4**.
- **Causa en el camino normal:** `_wants_broad_improvement` (`orchestrator.py`) solo trata un pedido como amplio si el verbo «mejorar» va con ≥ 2 áreas de su lista (gráficos, gameplay, física, sonido, dificultad, enemigos, menú, controles); «optimización/FPS» no estaba, así que el pedido contaba 1 sola área y el modelo recibía «elige UNA mejora mínima». Se añadió el área de rendimiento (optimiz*, rendimiento, performance, fps, rapidez; copia `.bak_pre_area_rend`). Verificado fuera de línea: «mejora los gráficos y optimización… fps» cuenta 2 áreas; «mejora los gráficos» y «haz los bots más rápidos» siguen en 1.
- **Resultado: 8 de 8** (4 con `SOVNODE_SINGLESHOT=0`, 4 con `=1`; entre 3 y 5 zonas cambiadas, 23 a 48 líneas agregadas, $0,0009 a $0,0012 por corrida).
- **Salvedades:** pasa por «agregó varias mejoras», no por explicar que los FPS no aplican; no se mira qué dice la respuesta sobre los FPS (puede seguir presentando cambios como optimización sin medirlos) ni que el programa siga corriendo (matplotlib no se ejecuta en el arnés: solo se comprueba que compile). Falta correr los 79 escenarios para ver si el área nueva o la regla del carril cambiaron otros pedidos de «mejora».

**Tercera sesión real en la app (26 nov): «crea un mario maker 3D» (Haiku), «mejora la cámara…» (Haiku), «mejora los gráficos y haz que el enemigo tenga un sprite suyo» (Opus 5.5).** Haiku: $0,0021 y $0,0012, bien y con alcance honesto («un Mario Maker 3D completo es un proyecto grande; aquí dejo una versión acotada»). **Opus: $0,136 el turno (≈ 40 veces los dos turnos de Haiku juntos; el 98 % del gasto de la sesión)**: llamada de edición $0,091 (9.214 tokens de entrada escritos en caché + 2.247 de salida), y un cierre de $0,045 (dos llamadas) porque el cierre con tope de 450 tokens gastó 268 pensando, se cortó a mitad de frase y hubo que repetirlo con 900.
- **Falsos positivos de la revisión automática con `import *`:** con `from ursina import *` marcaba `Ursina`, `Vec2`, `Entity`, `mouse`, `Text`… como «no definidos» y `text = Text(...)` como «sin usar». El modelo acababa explicándole ese ruido al usuario (y el cierre «se paga» solo cuando la revisión no sale limpia, así que esos falsos positivos también cobraban la llamada de cierre). **Arreglo** (`src/tools/post_edit_check.py`, copia `.bak_pre_star`): con `import *` ya no se marcan nombres no definidos, salvo módulos estándar usados como `math.sqrt(...)` sin importar (`math`, `random`, `os`…); y no se marca «sin usar» una asignación a un constructor con mayúscula (`Text(...)`, `Entity(...)`). Sin `import *` todo se comporta como antes. Probado sin costo: 7 de 7 casos; la prueba sin costo de la regresión sigue pasando.
- **Margen del cierre con Opus** (`orchestrator.py`, copia `.bak_pre_cierre_opus`): el razonamiento de Opus no se puede apagar y cuenta dentro del tope; ahora el cierre con Opus tiene un tope de 1.200 tokens (2.400 en el reintento) en vez de 450. Es un tope, no un gasto. `SOVNODE_OPUS_CLOSING_FLOOR=0` lo desactiva. **No medido contra la API** (solo se comprobó que compila).
- **Señal de alarma sin resolver:** el cierre de Opus terminó diciendo «si aparece `NameError: math`, agrega `import math`; si falta PIL, instala pillow», es decir, no estaba seguro de que su propio código funcione y no se ejecutó nada (ursina no se ejecuta en el arnés). No sé si el código funciona.
- Aprendizaje de producto: un solo turno con Opus se lleva ~10 % de un saldo como el que tenías ($1,40, según dijiste); la barra de costo con 2 decimales mostraba $0.00. Apoya el selector de modelo + esfuerzo con costo estimado a la vista (P-6), pendiente de tu confirmación.

## 3. Búsqueda en archivos (RAG), verificado

- **Modelo de embeddings:** cambiarlo al multilingüe subió el acierto de 0/15 a 6/15 en el banco viejo.
- **Chunking:** partir el código por métodos subió hit@10 de 14/20 a 18/20. El contexto final que llega al prompt siguió en 12/20.
- **Reranker:** medido, no mejora. Descartado.
- **Variante híbrida:** llega a 16/20, pero no está en producción porque usa más tokens.
- **Banco de pruebas:** es casero y pequeño, de 20 preguntas más 10 de control.

---

## 4. Modo local (Ollama): trabajo del 17-18 de noviembre

> **Actualización del 21 de noviembre:** el modo local se ocultó de la interfaz (ver 2.12); el código sigue y se vuelve a mostrar con `SOVNODE_SHOW_LOCAL=1`. Lo de esta sección sigue siendo el último estado medido del modo local.

### 4.1 Mi PC y sus límites (verificado)

- **Hardware:** Ryzen 7 5700G, Radeon RX 5500 XT y 16 GB de RAM. **No sé si la tarjeta tiene 4 u 8 GB de VRAM.**
- **Modelo principal:** `huihui_ai/qwen2.5-abliterate:7b-instruct`.
- **Escribir (decode):** ~18 tokens por segundo siempre. Es el techo del hardware.
- **Leer el prompt (prefill):** se vuelve más lento cuanto más largo es el prompt. La causa no está verificada; sospecho de la memoria de video.

| Tokens de prompt | Velocidad de lectura |
|---|---|
| 369 | 190 tok/s |
| 607 | 184 tok/s |
| 1 867 | 91 tok/s |
| 3 321 | 59 tok/s |

- **Cargar un 7B en memoria:** 10 a 16 s. Dos modelos 7B no caben juntos, así que cada cambio de modelo cuesta otra carga completa.

**Conclusión:** en local, cada token de entrada y de salida cuesta tiempo. La estrategia es que **Python haga el trabajo mecánico y el modelo solo decida o escriba lo mínimo**.

### 4.2 Arquitectura del modo local

| Pieza | Qué hace | Estado |
|---|---|---|
| **Perfil local** | Quita el contexto RAG, recorta prompts y usa un solo modelo | Verificado |
| **Router con modelo, quitado** | Las reglas de Python deciden la ruta. Antes un modelo de 0.5B tardaba 3 a 7 s sin aportar nada | Verificado: ahora 67-114 ms |
| **Lector** (analizar archivos) | Python lee el archivo y arma un resumen (funciones, qué llama cada una, teclas, mensajes en pantalla). El modelo escribe 3 frases | Verificado |
| **Empaquetador** | Python elige los trozos del archivo relevantes para el pedido: funciones, bloques del bucle principal y constantes. Traduce palabras de juego del español al inglés (cielo→sky, salto→jump) | Probado en simulación |
| **Tipógrafo** (modificar) | El modelo devuelve bloques «buscar / reemplazar». Python verifica que el texto exista y que el archivo siga compilando, y lo aplica | **No funciona aún con el modelo real** |
| **Añadidor** (agregar funciones) | El modelo escribe solo las funciones nuevas. Python las inserta antes del bucle principal y verifica | Probado en simulación |
| **Aviso honesto** | Si no puede editar, lo dice en un segundo y explica el motivo, en vez de tardar ~25 s sin editar | Probado en simulación |
| **Modelo por tarea** | Se puede elegir un modelo para explicar y otro para escribir cambios | Verificado (ver 4.4) |
| **FormulaSynthesizer apagado en local** | Llamaba al modelo 0.5B en segundo plano y forzaba recargas de 10 a 16 s | Probado en simulación |

### 4.3 Tiempos medidos del modo local (verificado)

| Pedido | Antes | Ahora | Qué cambió |
|---|---|---|---|
| «analiza el agar_io py» | — | **5 s** | Lector + respuesta corta + sin Router |
| «analiza el mario py» (modelo ya cargado) | 12.6 s (respuesta vaga) | **~6-9 s** (respuesta útil) | Resumen más rico y respuesta de 3 frases |
| «analiza el mario py de el workspace» | **81 s** | ~13 s | Ya no salta la protección «Blindaje», que forzaba una segunda pasada |
| Router por mensaje | 3.2-7.3 s | 0.07-0.11 s | Reglas de Python en vez de modelo |
| «agrega gráficos al juego» | 71 s, **no editó** | sin probar | 32 s eran cargas de modelo; Python elegía funciones que no dibujaban |

### 4.4 Diagnóstico del último fallo de edición (verificado con logs)

El pedido fue «agrega gráficos al juego» sobre `mario.py`. Hubo tres problemas:

1. **Contexto equivocado.** 95 de las 97 llamadas de dibujo están en el bucle principal, no en funciones, y el Tipógrafo solo veía funciones. **Arreglado** (bloques del bucle), sin probar con el modelo real.
2. **El modelo escribió 478 tokens (26.7 s) que no pasaron la verificación.** No se guardaba el motivo; ahora se guarda en `logs/tipografo_ultimo_fallo.txt`.
3. **32 s fueron cargas de modelo** entre el 7B de código y el 7B principal. Esto se evita poniendo «Escribir los cambios = Igual que el principal».

---

## 5. Interfaz: cambios del 17-18 de noviembre

| Cambio | Estado |
|---|---|
| Panel «Modelos locales»: instalar escribiendo el nombre (con barra de progreso), lista de instalados con papelera, modelo por tarea | Verificado: desinstalar y elegir tareas. **Instalar desde la app no está probado** |
| Botones al pasar el mouse (escuchar, parar, copiar), con «generado hace… · tardó…» y «enviado hace…» | Verificado |
| Barra superior propia (panel lateral, nuevo chat, nombre del chat, minimizar/maximizar/cerrar) | Verificado que se ve. **Arrastrar, cambiar tamaño y maximizar, sin confirmar** |
| Ventanas de Ajustes, Descargar y Donar con bordes redondeados | Sin confirmar |
| Barra desplazadora tipo píldora | Sin confirmar |
| Cartel «SovNode is processing…» quitado | Sin confirmar |
| Registro de cierres inesperados en `logs/crash_nativo.log` | Sin probar |
| Selector de modelo local junto a la caja de texto | Verificado |
| Tarjeta «Trabajó Ns» sincronizada con el turno | Verificado |

**Interruptores de emergencia** (variables de entorno):

| Variable | Qué hace |
|---|---|
| `SOVNODE_NATIVE_TITLEBAR=1` | Vuelve a la barra de Windows |
| `SOVNODE_LOCAL_SKIP_ROUTER=0` | Vuelve a encender el Router con modelo |
| `SOVNODE_LOCAL_FORMULAS=1` | Vuelve a encender el FormulaSynthesizer |
| `SOVNODE_LOCAL_TYPO=0` | Apaga los carriles locales |
| `SOVNODE_LOCAL_PROFILE=0` | Apaga todo el perfil local |

---

## 5b. Sesión del 19-20 de noviembre: calidad de respuesta, lag y errores reales de uso

Esta sesión salió de usar SovNode con Claude en la nube y anotar lo que fallaba.

### 5b.1 Lag al enviar (causa encontrada)

- **Causa:** varios hilos de fondo (FormulaSynthesizer, KnowledgeSynthesizer, CognitiveGovernor) hacían un bucle sin pausa: `Event.wait()` sobre un evento ya activado vuelve al instante, así que giraban sin parar y le quitaban el turno (el GIL) a la interfaz. Además, `adjustSize()` sobre todo el chat en cada scroll era caro.
- **Arreglo:** esos bucles ahora duermen 0.5 s cuando están en pausa, y el scroll ya no llama a `adjustSize()`.
- **Estado:** **Verificado en parte.** Stephen reporta «ya el lag se arregló, creo». No hay una medición formal posterior con `analizar_lag.py`.
- **Calentamiento al inicio (prewarm):** añadido pero **no fue la causa**; la causa real eran los bucles.

### 5b.2 Idioma y trato

- Detección de idioma mejorada (palabras típicas del español e inglés, y letras como ñ, ¿, ¡ y acentos). Un texto pegado de terminal conserva el idioma del turno anterior, o español.
- Las respuestas en español usan **tuteo** (79 palabras con voseo cambiadas en 74 líneas de prompts). Interruptor: `SOVNODE_TUTEO`.
- **Estado:** verificado en el benchmark en vivo (ver 5b.6).

### 5b.3 Caché semántica

- Antes devolvía respuestas viejas a pedidos de editar, vagos o que dependen del contexto («hazlo», «mejóralo»). Ahora esos pedidos nunca leen ni escriben la caché (`_cache_unsafe_input`).
- **Estado:** verificado en el benchmark (familia «caché y contexto»).

### 5b.4 Terminal pegada

- Si pego solo salida de terminal (prompts de PowerShell/cmd/bash, tracebacks, errores de pip), SovNode la entiende como contexto de la conversación y no como un pedido nuevo. En ese caso no puede escribir ni editar archivos (se excluyen `write_file` y `edit_file`).
- Si el texto trae además una petición de editar, se trata como pedido normal.
- **Estado:** verificado en el benchmark en vivo.

### 5b.5 «Lee pero no edita» (pedidos vagos tipo «mejora el juego»)

- Se añadieron instrucciones para que actúe: si no se nombra archivo, lista la carpeta y elige el obvio; tras 2 lecturas sin editar recibe un aviso para pasar a editar (`[YA LEISTE SUFICIENTE]`).
- **Límite:** son instrucciones en texto; un modelo puede ignorarlas. Un escenario (`edit_vago_3`) produjo una edición de 0 caracteres (probablemente un cambio numérico); no se investigó.
- **Estado:** verificado en el benchmark en vivo con Claude Haiku (escenarios pequeños). **No probado con archivos grandes** ni con pedidos grandes (por ejemplo «agrega un hongo y un Mario grande»).

### 5b.6 Benchmark de errores (`bench_errores.py`)

- Reproduce cada error en muchas redacciones. Cuatro familias: lee-pero-no-edita, terminal pegada, idioma y tuteo, caché y contexto.
- Parte offline (tablas de frases, sin modelo, gratis) y parte en vivo con Claude (en un workspace temporal).
- Uso: `python bench_errores.py [--vivo] [--solo a,b] [--familia x] [--detalle]`.
- **Resultados en mi PC:** en vivo 13 escenarios; tras las correcciones todos pasaron (una corrida se cortó por un timeout de red y se repitió el resto: 10/10). Parte offline: pasó tras corregir falsos positivos del detector de voseo.
- **Lectura honesta:** son mis propios escenarios y verificadores, escritos después de ver los fallos; sirven para no volver a romper estos casos, no prueban calidad general.
- El modo en vivo solo corre en mi PC (la máquina virtual de la herramienta no tiene salida a la API).

### 5b.7 Interfaz

| Cambio | Estado |
|---|---|
| Texto del chat con tipografía serif de 17 px y interlineado 150% | **No verificado** en mi pantalla |
| Animación de aparición (pop o fade) al enviar y recibir mensajes (`SOVNODE_BUBBLE_ANIM`) | Probado en simulación; **no verificado** en mi pantalla |
| El texto de «pensamiento» previo a las herramientas ya no aparece dentro de la burbuja de respuesta (`SOVNODE_KEEP_PRETOOL_TEXT` lo devuelve) | Probado en simulación; **no verificado** en mi pantalla |
| Imágenes enviadas sin marco, nítidas en pantallas de alta resolución | Probado en simulación; **no verificado** |
| Visor de imágenes: clic para abrir, zoom suave con rueda/botones/teclado (hasta 800%), arrastrar, doble clic ajusta/100%, varias imágenes, Esc cierra | Probado en simulación (offscreen); **no verificado** en mi pantalla |
| Pensamiento en vivo: el encabezado de carga muestra hallazgos reales de las herramientas (`[HALLAZGO]`) y narración corta del modelo (`SOVNODE_NARRATE`) | **No verificado** en mi pantalla |
| Tarjeta «Trabajó Ns» mostraba 10 s cuando la respuesta real tardó ~4 s | Reportado; **no confirmado** si quedó corregido |

**Interruptores nuevos:** `SOVNODE_BUBBLE_ANIM` (pop/fade/0), `SOVNODE_OLD_SCROLL`, `SOVNODE_CHAT_LINEH`, `SOVNODE_PREWARM`, `SOVNODE_KEEP_PRETOOL_TEXT`, `SOVNODE_NARRATE`, `SOVNODE_TUTEO`, `SOVNODE_EDIT_NUDGE`, `SOVNODE_EDIT_TOOLS`.

---

## 5c. Experimento del pensamiento adaptativo y hallazgo de `memlarga` (20 nov)

**Hipótesis:** un tope de pensamiento que se ajuste a la dificultad de cada turno bajaría el costo sin perder calidad.

**Qué se hizo:** en `gemini_thinking.py` se añadió `adaptive_level` (bajo / medio / alto / libre según palabras clave del prompt, con el selector de presupuesto como techo). Antes ya existía un control: Claude estaba en el mínimo posible (Sonnet `between_tools`, Haiku `disabled`) y Gemini en bajo con esfuerzo 1.

**Resultado (verificado, una corrida por condición, esfuerzo 1, `gemini-3.6-flash`):** el adaptativo costó **más** ($0.5184 contra $0.3698, +40%) y no mejoró la calidad (28/29 en ambas). Se explica por el diseño: subía a «medio» donde antes era siempre «bajo». **La hipótesis no se confirmó en esa condición.**

**Decisión:** se corrigió para que nunca suba por encima del nivel fijo anterior y se dejó **apagado por defecto** (`SOVNODE_ADAPTIVE_THINK=1` lo enciende). **No probado:** si con esfuerzo 4 u 8 (antes pensamiento libre) ahorra algo. No se debe decir que el adaptativo ahorra dinero.

**Hallazgo de `memlarga` (verificado con el registro de llamadas):** el escenario hace 16 turnos y gastaba 40-45 llamadas y ~$0.13-0.18, contra 16 llamadas y $0.08 de la línea base. Las llamadas extra no vienen de la memoria: el relleno dice «probando la función número N del proyecto», el router lo marca `CODE_COMPLEX` y el modelo explora archivos (pasadas `ToolCall-P2` a `P5`). La respuesta final sí fue correcta (OK en las 3 corridas). **Lo que sigue sin saberse:** si esa clasificación del router es un error real para conversación normal sobre código, o solo un efecto de cómo está escrito el relleno del test. Se añadió el escenario `memlarga_neutra` (relleno sin palabras de código) para separar las dos cosas; **todavía no se ha corrido**.

**Interruptor nuevo:** `SOVNODE_ADAPTIVE_THINK` (apagado por defecto).

---


## 6. Qué decir en una entrevista (y qué no)

**Sí puedo decir:**

- Construí un sistema de medición propio (costo por llamada, regresión con 27 escenarios, revisor de formato, fotos de la interfaz, A/B) y con él bajé el costo de nube un 31% en una suite propia y un 19% en un A/B.
- Encontré con logs por qué una llamada costaba de más: pensamiento oculto facturado como salida y un error que releía siempre las mismas 326 líneas.
- En el modo local medí los límites del hardware (~18 tok/s al escribir y una lectura que se vuelve más lenta con prompts largos) y rediseñé la ruta para que Python haga el trabajo mecánico. Analizar un archivo pasó de 81 s a 5-9 s. Quité un paso que costaba 3-7 s por mensaje sin aportar nada.
- Diagnostiqué con logs por qué una edición fallaba: el contexto equivocado y 32 s de cambios de modelo.
- Encontré con el detector de congelamientos y los logs que el lag al enviar venía de hilos de fondo que giraban sin pausa y le quitaban el turno a la interfaz, y lo corregí (confirmado por mí de forma informal, sin medición posterior).
- Formulé una hipótesis de ahorro (pensamiento adaptativo), la medí con un A/B (+40% de costo, sin mejora de calidad) y la descarté con datos; además el registro de llamadas me llevó a un hallazgo distinto: un escenario gastaba el doble por una clasificación del router, no por la memoria.
- Corrí 34 ejercicios del benchmark de Aider (solo Python) con mi orquestador y un modelo barato, con tests ocultos y dos intentos: 79% al primer intento y 91% tras ver los errores, a unos 2 centavos por ejercicio, en una sola corrida y con un protocolo adaptado (no el oficial).
- Armé un script que corre todos los benchmarks y registra lo que hizo cada acción; con eso encontré dos defectos reales en una tarde (un nombre de herramienta con prefijo y un cierre prematuro del turno en pedidos de varios archivos) y los arreglé con datos: la tarea problemática pasó de fallar 4 de 4 veces a pasar 6 de 6.
- Medí que el recorte del prompt baja la entrada por llamada entre 15% y 19% y lo dejé por defecto, aclarando que el ahorro propio es moderado y que el mayor ahorro está en hacer menos llamadas.
- Diseñé un «carril único» que resuelve las ediciones en una sola llamada y lo medí contra una llamada cruda en los mismos 34 ejercicios: SovNode pasó de costar 3.8 veces la llamada cruda a un 27% más (−67% frente a la versión sin carril), con 33/34 tras 2 intentos. Es una sola corrida por modo.
- Encontré con trazas y registros de respuestas crudas por qué el carril fallaba (un bug del buscador, una limpieza de texto que aplastaba la sangría y un seguro mío que lo desactivaba en 14 de 34 ejercicios) y comprobé la causa del último sin gastar dinero antes de corregirla.
- Armé un benchmark que reproduce cada error de uso real en muchas redacciones, con parte offline y parte en vivo con Claude, para no romperlos de nuevo.
- Con capturas y logs de mis propias sesiones (un Mario y un slither.io) encontré fallos de interfaz con causa distinta a la que parecía: un modelo que bajaba la velocidad tres veces cuando el bug real era que la serpiente chocaba consigo misma en cada cuadro. Armé un verificador que ejecuta el juego sin ventana y mide su comportamiento, y un revisor que, tras cada edición, lo ejecuta y le devuelve el síntoma medido al modelo.
- Depurando eso, con el registro de eventos encontré que el modelo sí devolvía la corrección correcta pero mi orquestador la descartaba (marcaba el turno como «última pasada»); lo arreglé y el escenario pasó de fallar siempre a pasar 2 de 2. Pocas corridas, con Haiku 5.5.
- Mi regresión con Haiku 5.5 corre 10 escenarios por poco más de un centavo, con verificadores de comportamiento y no solo de texto.
- Armé un modo de exploración en mi regresión (solo corre lo que todavía no está probado) y lo usé para descubrir fallos que ningún escenario cubría: una plantilla local que creaba un archivo nuevo en vez de modificar el existente (0 llamadas al modelo), la falta de «deshacer», y una queja vaga que se contestaba como charla. Corregí las tres causas y pasaron de fallar a pasar (1 corrida cada una, con Haiku 5.5).
- Midiendo el mismo pedido con Haiku y con Sonnet vi que un fallo era de capacidad del modelo y no de mi interfaz (Haiku 1 de 4, Sonnet 1 de 1), y decidí no parchear la interfaz para ese caso. Muestra mínima.
- Amplié la regresión con 10 escenarios más difíciles (renombrar en 3 archivos, bugs sin mensaje de error, tests que fallan, herencia entre archivos, "no toques tal archivo", pedir un archivo que no existe, borrar una función que sí se usa) con verificadores probados contra arreglos buenos y malos. Con Haiku 5.5 y 3 corridas, 7 de los 10 pasaron siempre a la primera y 3 mostraron fallos o inestabilidad (26/30 en total, ~$0,02).
- Uno de esos escenarios exponía un fallo real: ante "borra esta función, no se usa" el modelo la borraba sin comprobarlo y rompía el programa (0/3). Añadí una comprobación del lado de SovNode (buscar usos antes de aplicar el borrado) y pasó a 3/3. La primera versión no se activaba por un error mío; lo detecté porque el resultado no cambió y lo corregí. Pocas corridas, un modelo.
- Corrí además un A/B del renombrado con la guarda apagada y encendida (5 y 5 corridas, luego 8 con registro de eventos): descarté que la guarda fuera la causa de la inestabilidad porque no se disparó nunca en esos casos, y no atribuí la diferencia a ella.
- Medí el efecto del caché explícito de Anthropic con un experimento propio (`bench_cache.py`): la misma conversación con el caché encendido y apagado (quitando `cache_control` de la petición, con una marca única por corrida para no leer el caché de otras corridas). En una conversación de 15 turnos con ediciones el costo estimado bajó ~35-38 %; en 30 preguntas cortas, ~56-59 % (este último calculado a partir de los tokens, porque cancelé el modo sin caché). Una corrida por tipo y costos estimados con una tabla de precios sin verificar.
- Al mirar el costo por turno descarté yo mismo una conclusión que parecía buena («el costo baja con la conversación»): la forma era idéntica con y sin caché (dependía del tipo de turno), y en la prueba de 30 preguntas la bajada fue un escalón por llamadas que se redujeron de 2 a 1, no una progresión.
- Con todas las protecciones encendidas, mi regresión de 29 escenarios corrió 3 veces con Haiku 5.5: 83 de 87 ejecuciones (95 %) pasaron a la primera, a unos $0,02 por corrida completa (costo estimado). El escenario más débil es uno con dos bugs a la vez sin decir el resultado esperado (2 de 6 a la primera ese día).
- También encontré errores en mis propios verificadores (un nombre repetido, una tarjeta contada como texto, una comparación demasiado permisiva) y los corregí antes de sacar conclusiones.
- Reproduje un cobro real de $0,51 con Opus 5.5 que no aplicó ningún cambio, y con el registro de llamadas lo descompuse en causas medibles: pensamiento que la API no deja apagar (unos 3.700 de 4.096 tokens), contenido de archivo cortado por el tope de salida (unos 2.800 tokens perdidos) y un tope de costo que las llamadas de rescate se saltaban. Con los arreglos, una corrida de Opus 5.5 dejó el mismo pedido en $0,15 y 2 llamadas, sin cortes (una sola corrida; costos estimados).
- Convertí ese fallo en pruebas automáticas (15 pedidos grandes y un chequeo que falla si una llamada se corta por el tope de salida), y con un A/B sobre el arreglo (3 de 3 a la primera con él, 1 de 3 sin él, con Haiku 5.5) vi el efecto; muestra mínima.
- Encontré dos errores míos al hacerlo: mis dos primeros arreglos estaban en una función que esa llamada no usa, y una variable de entorno que dejé puesta apagaba el arreglo en las pruebas; lo vi comparando el tope realmente enviado con el pedido.

- Comparé SovNode con Aider real en los mismos 12 ejercicios de Python, con el mismo modelo (Haiku 5.5) y tests ocultos: SovNode sin carril costó ~2,2 veces una llamada cruda y Aider ~2,4 veces; los aciertos tras dos intentos quedaron en el mismo rango (7-9 de 12). Una corrida de Aider y 2-3 de SovNode; ejercicios chicos.
- Con 34 ejercicios de Python y tests ocultos medí tres modos con el mismo modelo: llamada cruda 29 de 34, SovNode con carril 30 de 34 al mismo costo, y SovNode sin carril 19 de 34 al doble de costo; es decir, mi propia medición me mostró que el camino por defecto era peor y que el carril lo corrige (una corrida por modo).
- Habilité mi «carril de una sola llamada» para Claude y bajó el costo de SovNode a casi la mitad (3 corridas, ≈ −52 %, a ~+12 % de una llamada cruda) sin pérdida clara de aciertos; no lo he encendido por defecto.
- Mi regresión encontró un defecto real del carril (arreglaba una división entre cero quitando la división y cambiaba el resultado), lo aislé con un control sin carril (3/3 sin carril, 0/3 con él) y lo acoté con una regla. También encontré dos verificadores míos con el mismo nombre que se tapaban entre sí y fallos por un umbral demasiado estricto.
- Construí para mi asistente una biblioteca de componentes web (CSS y JS probados, 136 iconos propios, 12 temas con contraste comprobado según WCAG, 8 parejas de fuentes) que el modelo usa escribiendo clases y atributos en vez de código. En una corrida, la misma página de cafetería pasó de 11.238 a 5.815 tokens de salida (−48 %) y de $0,0060 a $0,0035. Es una corrida por versión, no un promedio.
- Diagnostiqué por qué el modelo ignoraba esa biblioteca: guardé el prompt exacto que recibía y encontré tres instrucciones que la contradecían (el prompt base y una guía vieja pedían escribir todo el CSS a mano, y esa guía iba después de la del kit). Al quitar las contradicciones, el modelo pasó de 0 a 36 clases usadas en la siguiente corrida.
- Medí antes de decidir: apagué una revisión visual por capturas («Ojos») porque en 3 páginas costó entre el 15 y el 19 % del turno y solo corrigió una cosa, que no pude confirmar como mejora.
- Probé el código de la interfaz y del kit en un navegador real con pruebas automáticas, y esas pruebas encontraron fallos que no se veían leyendo el código: un visor que bloqueaba todos los clics al cerrarse, iconos que desaparecían por un comentario del CSS y un botón de WhatsApp que tomaba números reales por números de ejemplo.

- Construí un banco de prueba de páginas que arma el mismo prompt que la app, genera 8 páginas fijas y las revisa en un navegador real (contraste, desbordes, enlaces, errores, tamaño de toque). En la primera corrida (8 páginas, $0.0217) encontró texto casi invisible en planes y formularios; al corregir el kit, la nota media pasó de 94,5 a 98,4 con el mismo HTML del modelo. La nota es mía y mide defectos, no belleza.
- Encontré en el log que el 70 % del costo de un turno ($0.0074 de $0.0104) era una llamada de resumen que reenviaba 58.000 tokens de la biblioteca que el modelo no había escrito; ahora le envío solo su parte (de 101.000 a 7.800 caracteres en esa página).
- Diagnostiqué por qué un cambio pequeño («cambia el nombre») creaba otra página completa: un paso que reescribe mensajes cortos lo convertía en un pedido de creación. Ahora ese paso marca si el mensaje ajusta algo ya hecho y lo manda a editar.

**No debo decir:**

- Que SovNode «gasta X% menos que Aider» o que Aider gasta 500%: no medí Aider. Las cifras de blogs no son comparables.
- Que el carril cuesta «exactamente 27%» más que una llamada cruda: es una corrida, con la cruda de otro día; decir «aproximadamente 25 a 35%».
- «100% en Aider Polyglot» como resultado oficial.
- Que SovNode supera a otra herramienta o modelo, o que mi 91% se compara con el ranking de Aider (el protocolo y el modelo son distintos).
- Que el recorte ahorra 27%: ese número mezcla el recorte con otros arreglos y con variación entre corridas.
- Que el pensamiento adaptativo ahorra dinero (el experimento dio lo contrario).
- Que la edición local funciona.
- Que las mejoras visuales de la sesión del 19-20 de noviembre (animaciones, visor de imágenes, pensamiento en vivo) están confirmadas: todavía no las he verificado en mi pantalla.
- Que los 9 escenarios de exploración son «estables»: cada uno pasó una o dos veces.
- Que «Sonnet es X veces más caro»: el costo de Sonnet sale de la tabla interna de SovNode, sin confirmar contra la factura, y es un solo escenario.
- Que «deshacer» funciona entre sesiones: solo vale mientras la app sigue abierta.
- Que SovNode «arregla bugs de juegos»: el revisor de ejecución solo cubre juegos pygame con `player` y `bots`, y solo lo probé en un caso real.
- Que Haiku 5.5 da «la mejor interfaz»: no lo medí contra otros; lo que tengo son 10 escenarios que pasan con pocas corridas.
- Que «renombrar en varios archivos funciona siempre»: `renombra_proyecto` salió bien a la primera en 20 de 27 corridas con Haiku; la revisión de «nombre viejo en uso» no está medida.
- Que las 29 pruebas de exploración son estables: las 10 nuevas se corrieron 3 veces (algunas 8 o más), las demás una o pocas.
- Que el modo local está «quitado»: solo está oculto en la interfaz, y que ese cambio y el aviso de «falta la clave de API» no los he visto funcionar en la app real.
- Que «el costo baja a medida que avanza la conversación», o que el caché «ahorra 90 %»: lo medido fue 35-60 % según el tipo de conversación, y el costo por turno no mostró una progresión.
- Cifras en dólares como si fueran la factura: salen de la tabla interna de SovNode y los precios de Haiku 5.5 ($0,10 / $0,50 por millón) vienen de páginas de terceros; verificarlos en la consola de Anthropic.
- Que SovNode cuesta «27 % más que una llamada cruda» con Haiku: sin carril son ~2,2 veces; el 27 % era con Gemini y con el carril.
- Que el carril «ahorra la mitad» en general: es en 12 ejercicios chicos de un archivo, 3 corridas, y solo para ediciones; los pedidos de corrección en español ya no lo usan.
- Que SovNode «gasta menos que Aider»: una corrida de Aider, su costo es su propio cálculo y el protocolo es adaptado.
- Que el carril es seguro en la app real: está encendido por defecto con Claude desde la noche del 25 nov como PRUEBA, sin haberlo medido aún con pedidos reales.
- Que SovNode «mejora la calidad» frente a la llamada directa: en 34 ejercicios chicos el carril empata (30 contra 29) y el camino normal es peor (19 contra 29).
- Que el carril es seguro para todo tipo de pedido: en `bots_mas_rapidos` falla 0 de 4 con carril contra 3 de 3 sin él.
- Que el problema de Opus 5.5 «está resuelto»: una corrida limpia ($0,15) tras varias fallidas; falta repetirla y arreglar el `edit_file` con texto ambiguo.
- Que SovNode cuesta menos o más que Aider o Cursor con Opus: lo de Aider (~$0,06-0,10) es mi estimación, no medición.
- Que los pedidos «grandes» salen bien «en 3D»: los verificadores no miran cómo se ve el resultado, solo que compila, corre 300 cuadros y tiene lo pedido.
- Que el kit «reduce el costo a la mitad» en general: son pocas corridas (una por página) y pedidos distintos; la cafetería es la única comparación directa.
- Que las páginas salen «listas para vender»: los textos, precios y opiniones son de ejemplo, y el modelo a veces publica cosas internas si se le dan (ver 9.102).
- Que el clasificador de páginas con modelo es mejor que las reglas: solo medí las reglas (15/22).
- Que escribí el código yo mismo. Lo escriben las IAs que dirijo; mi aporte es definir, medir y diagnosticar.
- Que las páginas tienen «calidad 98/100»: esa nota solo cuenta defectos objetivos con mis reglas; no mide diseño ni gusto.
- Que el turno ya cuesta ~$0.004: es una estimación del arreglo del cierre, todavía sin medir en un turno real.
- Que las partículas hacen «cualquier forma»: hacen iconos del kit, palabras, logos con fondo transparente y siluetas que dibuja el modelo; una foto con fondo sale como ruido.

---

## 7. Seguridad

`benchmark.py` contiene claves de API de Gemini y Claude, y una clave de Gemini apareció en una captura de pantalla. **Hay que crear claves nuevas y borrar las viejas.** No pegarlas en chats. Además, una clave de Anthropic y una de Gemini quedaron expuestas en conversaciones y capturas del 20 de noviembre: rotarlas y no mostrar `benchmark.py` en capturas.

---

## 8. Lo que falta (menor importancia)

Nada de esto impide usar SovNode hoy; son mejoras y dudas que quedan abiertas, ordenadas de más a menos útiles.

**Pendientes del 22 de noviembre (Opus 5.5 y pedidos grandes):**

P-1. Repetir `diag_opus.py` o `grande_3d` con Opus 5.5 un par de veces más (cada una ~$0,15-0,25) cuando haya presupuesto, para confirmar que el piso de 10.000 evita los cortes; hoy hay una sola corrida limpia.
P-2. `edit_file` con `old_str` que aparece varias veces: devolver al modelo las líneas donde aparece y pedirle que elija (hoy falla y se gasta otra llamada; afecta también a Haiku).
P-3. Correr `python regresion.py --area grandes` con Haiku después de todos los cambios (15 pedidos) y 3 veces `grande_3d` para ver cuántos pasan a la primera; mirar el 3D y la primera persona a mano (no están verificados visualmente).
P-4. (Hecho a medias, ver 2.20) Carril único con Claude: habilitado y medido en 12 ejercicios (≈ −52 % de costo); falta decidir si se enciende por defecto: repetir la regresión completa en una sola corrida, probar en la app real (conversaciones largas, varios archivos) y medir con más ejercicios (los 34).
P-5. Repetir en la app real el pedido de «primera persona» sobre el `tycoon.py` de 134 líneas (se cortó con Haiku el 22 nov) para confirmar el piso; recordar quitar `SOVNODE_REWRITE_FLOOR` de la ventana antes de abrirla.
P-6. Decidir si el selector de modelo debe mostrar el costo aproximado de cada modelo (Opus ~40× Haiku).
P-7. Comparar contra Aider real (`aider_bench.py`, con un modelo barato): sigue sin medirse.
P-8. Rotar la clave de API que está en texto plano en `benchmark.py`/`benchmark_out` antes de compartir el código; limpiar copias `.bak_*`, `logs/` y `_to_delete/`.
P-9. (Matizado: con 34 ejercicios el carril sacó 19 de 34 a la primera contra 15 de la cruda; el hallazgo de 12 ejercicios no se repitió.) Antes: con carril, SovNode sacaba menos aciertos a la primera (2-5 de 12) que la llamada cruda (6 de 12): mirar por qué (¿la revisión local descarta respuestas buenas? ¿falla el formato?) leyendo los ejercicios `scale-generator` y `list-ops`.
P-10. Ampliar la comparación con Aider a los 34 ejercicios y a 2-3 corridas cuando haya presupuesto; hoy es una corrida de Aider en 12.
P-11. El pie de `POLY_REPORTE.md` aún dice «precio promocional de gemini-3.6-flash» (texto fijo; los cálculos usan el precio de Haiku).
P-12. Las claves de API se pegaron en capturas de pantalla: rotarlas (si no está hecho) y no volver a mostrarlas.
P-13. (Cerrado: arreglo verificado en 3 corridas y 2 corridas completas de 77 con 75 aciertos cada una) Defecto del carril en `bots_mas_rapidos` (0 de 4 con carril, 3 de 3 sin): ahora el carril se salta en pedidos de 10 palabras o menos con un comparativo (más/menos/more/less…) y sin cifras (`SOVNODE_LANE_SKIP_VAGUE=0` lo apaga). Con la regla: `bots_mas_rapidos` y `archivo_grande` 3 de 3 cada uno (24 nov). Es una regla simple: puede desviar pedidos que el carril hacía bien (solo cuesta más, no pierde calidad). Pendiente: los 77 con carril en una corrida y probar en la app real antes de encenderlo por defecto.
P-14. (Descartado: ` ```toolresult-… ` es la tarjeta que dibuja la interfaz, no una fuga.)
P-15. (Hecho, ver 2.20) Comparación con los 34 ejercicios: una corrida por modo; repetir 2-3 veces cuando haya presupuesto.
P-16. (Arreglo aplicado y medido en una corrida: 19 → 22 de 34, dentro del ruido; la brecha con la cruda, 29, sigue; ver 2.20) El camino normal (sin carril) saca 19 de 34 contra 29 de la llamada cruda y cuesta 2,2×: investigar por qué (más llamadas, herramientas, formato) y si afecta a pedidos reales de la app; es lo que corre hoy por defecto.
P-17. (Arreglo aplicado y probado fuera de línea; falta correrlo con la API y en la app) El aviso interno «[REVISION AUTOMATICA …]» se mostraba al usuario. El modelo además lo comentaba con sus palabras («hay un aviso…, la variable fuente no se usa»): eso no lo filtra el arreglo.
P-18. Pedidos con nombres propios de juegos poco claros («pou»): el modelo adivina mal; considerar preguntar o describir el juego antes de generar. Probar en la app 3 pedidos de EDICION (corto, grande, dos archivos) para validar el carril de verdad.

**Pendientes del 21 de noviembre (enfoque solo en la API):**

0-0. `bug_silencioso` falla 3 de 6 hoy: mirar con `--eventos` qué lee y decide el modelo (¿ve que `total()` hace un promedio?) y decidir si es debilidad del modelo o del escenario.
0-1. Medir la revisión de «nombre viejo todavía en uso» (2.15): 8 corridas de `renombra_proyecto` y una tanda de los escenarios de edición para comprobar que no cueste llamadas de más.
0-2. Repetir las 29 pruebas de exploración 3 veces y marcar los estables; escribir escenarios aún más duros (archivos más grandes, instrucciones contradictorias, conversaciones largas con cambio de opinión), porque casi todos los nuevos pasan.
0-3. Abrir la app real y comprobar: que el panel «Motor» ya no muestra Local/Nube, que enviar un mensaje con la clave de Claude funciona, y que sin clave sale el cuadro «Falta la clave de API» (puede dar un falso aviso si la clave se carga de forma diferida).
0-4. Probar en la app real las conversaciones completas de slither y angry birds.
0-5. `bug_silencioso` y `api_inventada` fueron inestables (pasaron solo en el reintento una vez cada uno); repetir y mirar con `--eventos`.
0-6. Rotar las claves de API expuestas y borrar `_to_delete/`.
0-8. (Hecho a medias, ver 2.18) Precios oficiales leídos por un sub-agente; falta cambiar `benchmark.py`/el registro para usar 0,10 en lectura de caché de Haiku (hoy 0,05 para todo Claude) y comprobar el costo que muestra la app con Opus 5.5.
0-9. Caché: probar un punto de caché adicional sobre el historial/lecturas de archivo (hoy solo se lee de forma estable el prefijo fijo, ~3600-4700 tokens; lo variable se cobra como «nuevo») y medir con `bench_cache.py` igual que antes; medir también el caso en que el usuario tarda más de 5 minutos (`--pausa=330`) y repetir el modo SIN caché de las 30 preguntas (cancelado).
0-10. Investigar por qué en la prueba de 30 preguntas las llamadas por turno bajaron de 2 a 1 a partir del turno 13.
0-7. Ruido cosmético: `renombra_proyecto` avisa «línea repetida» por los 3 bloques de edición (uno por archivo).

**Carril único (prioridad):**

0a. Repetir `poly_bench.py` con `SOVNODE_SINGLESHOT=1` y el modo cruda 2 veces más (~$0.20 y ~$0.16 cada una) para dar un rango y no un número; correr `benchmark_total.py --rapido` con el carril y comparar contra $0.1227 (18/18).
0b. Decidir si se enciende por defecto (hoy apagado). Falta probar proyectos grandes y de varios archivos con más escenarios.
0c. Desglosar de dónde sale el 27% sobre la llamada cruda (contexto previo, validación, casos que caen al camino normal).
0d. `dot-dsl` falla con solución incorrecta (no es de costo).

**Calidad de interfaz (nuevo, 20 nov noche):**

0e. Repetir `queja_velocidad` varias veces (hoy 2 de 2) y correr la sesión real de slither en la app para confirmar que el arreglo funciona con la conversación completa.
0f. Matriz de benchmark de comportamiento (ver 2.9): segundo juego base (Pong), verificador más general que `player`/`bots`, tipos de queja y redacciones generadas por Haiku.
0g. Queja vaga sin contexto («va muy rápido») se contesta como charla médica: asociarla al archivo del espacio de trabajo.
0h. Extender el seguimiento de «función nueva sin usar» a variables de módulo sin usar (caso `font` en slither).
0i. Mover «explica en pasado lo que cambiaste, sin nombres de herramientas» a las instrucciones del modelo en vez de depender del filtro de frases.
0j. `cascada` subió de 4 a 6 llamadas en una corrida (sigue pasando): vigilar si se repite.

0k. Segunda y tercera corrida de `python regresion.py` (exploración) para ver cuáles de los 9 escenarios se mantienen; los estables salen del conjunto `EXPLORAR`.
0l. Lote de ediciones donde una falla: devolver al modelo el texto exacto más cercano y reintentar solo ese par (hoy reescribe el archivo entero). Falta un escenario repetible que lo provoque.
0m. Vigilar falsos positivos de la detección de queja de comportamiento («mi internet va muy lento» con código en el espacio de trabajo).
0n. Probar la sesión real de angry birds y la de slither en la app con la conversación completa (solo se probó por escenarios).
0o. Medir más veces Haiku contra Sonnet (por ejemplo los 9 escenarios de exploración con ambos) y confirmar el precio de Sonnet contra la consola de Anthropic.
0p. Matriz de comportamiento (ver 2.9): más juegos base y más tipos de queja, con redacciones generadas por Haiku.

**Ahorro de llamadas (sin medir todavía):**

1. **Llamada de cierre tras una edición correcta:** en `bug` hace una llamada solo para decir «he corregido…», cerca del 35-40% del costo de ese escenario. El código ya la omite si el modelo explicó la edición en la misma respuesta, pero en `bug` no se activó y no sé por qué.
2. **Llamadas sobrantes al final de un turno de edición:** en `dot-dsl` hubo dos `list_dir` seguidos al final (11 llamadas, el más caro de la corrida de Aider).
3. **`term_pip`:** el modelo intenta escribir un archivo, el bloqueo lo frena y esa pasada se gasta igual. En el primer turno reescribió `juego.py` entero con Pygame cuando solo se pedía correrlo (cambio no pedido; el verificador no lo marca).
4. **El escenario `memlarga`** gasta 40-45 llamadas: el router marca el relleno como `CODE_COMPLEX`. Correr `python regresion.py --solo memlarga_neutra` (~$0.13) para saber si el sobrecosto es del test o del router. Es probablemente el ahorro más grande pendiente.
5. **Primera llamada de un pedido de edición:** pesa 5-6.5 mil tokens (bloque de presupuesto de salida, avisos y encabezados) y a veces gasta 200-500 tokens de pensamiento oculto aunque esté en «bajo».

**Calidad y mediciones:**

6. `bug` falla de vez en cuando por un error de cuenta del modelo (pasa también sin recorte).
7. (`aider_bench.py` ya está escrito; no se ha corrido por costo.) Correr los mismos ejercicios en Aider real con el mismo modelo para tener una comparación válida.
8. Repetir el benchmark total completo (`python benchmark_total.py`, ~$0.65 solo con recorte) 3 veces para tener promedios y no una sola corrida.
9. Probar el pensamiento adaptativo con esfuerzo 4/8 (único caso donde podría ahorrar).
10. Pedidos grandes de edición en la nube (archivo grande + cambio grande) no están en el benchmark de errores.
11. Pedidos muy vagos no encuentran trozos (por ejemplo «haz los bots más rápidos» en `agar_io.py`); y «lee pero no edita» todavía depende de que el modelo obedezca.

**Modo local e interfaz:**

12. **Editar archivos en modo local todavía no se ha visto funcionar con el modelo real.** No hay pruebas automáticas del modo local con el modelo real, solo autotests y simulaciones.
13. SovNode se cerró solo una vez al minimizarlo durante una edición (causa desconocida; quité un sospechoso).
14. VRAM real de la tarjeta (4 u 8 GB): no se sabe; decide si caben dos modelos a la vez.
15. Verificar a ojo en mi app de Windows lo de 5b.7 (tipografía, animación, burbujas de imagen, visor, panel de pensamiento en vivo) y el orden de la tarjeta de herramienta frente a la explicación.
16. Pendientes de nube: que la nube acepte el nivel mínimo de pensamiento de Claude, que el juez del A/B funcione y las líneas base de Claude.

**Limpieza:** borrar `_to_delete/lag_src.tgz` (y lo que quedó en `_to_delete/`) y **rotar las claves de API** (sección 7).


---

## 9. EXPERIMENTACIÓN en la copia `MonolitoPersonal_EXPERIMENTO` (27 nov 2026) — para analizar con Gemini

**Estado al escribir esto:** se acabó el crédito de la API, así que **el último experimento (9.8) está implementado pero SIN probar**. Todas las cifras son de **una sola corrida** con Claude Haiku 5.5 (esfuerzo 1); la variación entre corridas puede ser de varios puntos (en 8 ejercicios, de 2 o 3). Nada de esto se ha llevado a la carpeta original `MonolitoPersonal`, que no se tocó.

### 9.1 Qué es la copia
- Carpeta en el Escritorio, junto a la original. Excluye `.venv`, `logs`, `benchmark_out` (se regeneran), `_to_delete`, `__pycache__`, copias `.bak*`/`.pre_*` y cualquier `.env`/clave. **No tiene API key**: se pone en la terminal con `$env:ANTHROPIC_API_KEY = Read-Host "..."` (nunca en un archivo ni en el chat).
- Motivo: probar cambios sin riesgo y medirlos con benchmarks.

### 9.2 Interruptores de los cambios (TODOS están ACTIVOS por defecto en la copia)
| Interruptor | Qué hace | Archivo |
|---|---|---|
| `SOVNODE_DEDUP_READS` | en las llamadas de seguimiento de un turno, las lecturas repetidas del mismo archivo quedan como un puntero corto; solo viaja la última | `src/core/orchestrator.py` |
| `SOVNODE_TRIM_OLD_TOOLS` (+ `SOVNODE_TRIM_CHARS`=1500, `SOVNODE_FOLLOWUP_BUDGET`=24000) | recorta resultados viejos de herramientas (cabeza y cola) y aplica un presupuesto de contexto; nunca toca la última entrada ni `read_file`/`edit_file`/`write_file` | `orchestrator.py` (`_shrink_followup_history`) |
| `SOVNODE_BUDGET_SOLO_JUEGOS` | el bloque `[OUTPUT BUDGET]` (escrito para juegos) solo se añade si el pedido parece de juegos/gráficos (`_PEDIDO_JUEGO_RE`) | `orchestrator.py` |
| `SOVNODE_RETRY_REWRITE` | si el mensaje trae salida de tests que fallan (unittest/pytest), quita "elige UNA mejora mínima" y pide reescribir la función completa | `orchestrator.py` |

**Para una línea base limpia hay que poner los cuatro en `"0"`** (PowerShell: `$env:SOVNODE_DEDUP_READS="0"` etc.).
Copias de seguridad: `orchestrator.py.bak_pre_budget_juegos`, `orchestrator.py.bak_pre_reintento` (los dos primeros cambios se hicieron sin copia previa), `regresion.py.bak_pre_teclas`, `poly_bench.py.bak_pre_traza`.

### 9.3 Experimento 1 y 2: lecturas repetidas + recorte de resultados viejos (benchmark `regresion.py`, 79 escenarios)
| Corrida | Aprobados | Costo (reportado) | Llamadas (suma por escenario) |
|---|---|---|---|
| A: todo apagado | 78/79 (falla `grande_3d`) | $0,0799 | 177 |
| B1: solo lecturas repetidas | 78/79 (falla `queja_velocidad`) | $0,0778 | 193 |
| B2: las dos | 77/79 (fallan `pedido_ambiguo`, `grande_3d_slither`) | $0,0753 | 179 |

**Lectura:** empate. No apareció ninguna línea `[MEDIDA] ... colapsadas/recortados` en los registros guardados, así que lo más probable es que **los cambios casi no se activaron**: estos escenarios leen cada archivo una vez y los dos fallos de B2 son de escenarios de 2 llamadas, donde el código nuevo no actúa. Los 79 escenarios están **saturados** (75 pasaron 3 de 3 veces) y no distinguen mejoras pequeñas. **Sin evidencia de ahorro ni de daño.** Para medirlos hace falta un turno largo real (8+ llamadas).
Análisis de `logs/cloud_calls.jsonl` (371 llamadas, 14–26 nov, mezcla de uso real y pruebas): el 90 % de la entrada sin caché va en llamadas de seguimiento dentro de un turno (media 7,7 llamadas por turno, máximo 31). Además de `in_tok` hubo 1,18 M de tokens leídos de caché (se asume que `in_tok` no cuenta lo cacheado; no verificado en el código).

### 9.4 Experimento 3: pruebas de gameplay con teclas simuladas (nuevo ángulo de calidad)
- `runtime_teclas.py`: ejecuta el juego pygame sin ventana, con teclas simuladas (bloques de 5 cuadros: up,left,down,right,space,w,a,s,d,return), y compara una "firma" de la pantalla con y sin teclas. Si dos corridas sin teclas ya difieren, marca "NO MEDIBLE".
- 5 escenarios nuevos en el área `gameplay` de `regresion.py`: `crear_mario_teclas`, `crear_carros_teclas`, `agrega_control_nave`, `arregla_controles`, `agrega_salto` (fixtures: `nave_estatica.py`, `nave_controles_rotos.py`, `plataforma_sin_salto.py`). Están en el conjunto `EXPLORAR`.
- Validación del detector con 8 casos conocidos (4 deben fallar, 4 pasar): 8/8.
- Hallazgos del proceso: (a) la **serpiente usa una plantilla local de SovNode y no llama a la API** (0 llamadas, $0,0000), por eso no sirve para medir al modelo y se reemplazó por carros; (b) el primer medidor tenía un punto ciego (la serpiente muere en <20 cuadros antes de recibir la tecla de giro); se corrigió con bloques de 5 cuadros.
- Resultado final con Haiku 5.5: **5/5, $0,0026**. Mide que el juego **responde**, no que sea **bueno**; todavía no discrimina.
- Mapa por ángulos: `MAPA_CALIDAD.md` (corrección, edición precisa, gameplay, pedidos grandes/vagos, honestidad). Huecos que quedan: calidad visual, ejercicios propios no públicos + grupo reservado, turnos largos reales, comparación a ciegas.

### 9.5 Línea base `poly_bench.py` (34 ejercicios Exercism, tests ocultos, 2 intentos) — modo completo
| Modo | 1er intento | tras 2.º intento | Costo |
|---|---|---|---|
| crudo (llamada directa) | 15/34 | 29/34 | $0,0301 |
| carril (tiro único) | 19/34 | 30/34 | $0,0274 |
| **completo (camino normal)** | **11/34** | **20/34** | **$0,0597** |
(El completo de hoy es casi idéntico al de antes: 12 y 22, $0,0572.)
- 10 ejercicios que el crudo resuelve y el completo falla: `grep, react, transpose, tree-building, rest-api, phone-number, poker, grade-school, simple-linked-list, forth`. Solo `go-counting` va al revés. Fallan en los tres modos: `dot-dsl, paasio, sgf-parsing`.
- **Dónde se pierde la brecha:** al 1er intento es chica (11 vs 15). **El 2.º intento recupera 9 de 23 fallos (39 %) en el completo contra 14 de 19 (74 %) en el crudo.**
- Los 34 enunciados son públicos (Exercism): posible contaminación del modelo; conviene ejercicios propios y un grupo reservado.

### 9.6 Experimento 4: bloque `[OUTPUT BUDGET]` solo para juegos (`SOVNODE_BUDGET_SOLO_JUEGOS`)
- Hallazgo en `llamadas.jsonl`: en 39 de las 57 primeras llamadas del camino completo SovNode añade un bloque pensado para juegos ("ventana y bucle de eventos", "máximo 3 bots", "no añadas menús/puntaje/docstrings", "si dudas, recorta MÁS"), incluso en ejercicios de algoritmos puros. Ningún enunciado de los 34 activa el nuevo filtro.
- Resultado en 8 ejercicios (`--n 8`, filtro activo): **1/8 al 1.º, 3/8 al 2.º, $0,0143**. Los mismos 8 en la corrida base: 2/8 y 5/8. **No mejoró** (n=8, ruido de 2–3), **hipótesis no apoyada**. Una corrida anterior con el filtro se canceló a medias a los 8 ejercicios por muchos fallos (no se guardó).

### 9.7 Mejora del registro de `poly_bench.py` (qué pasó y por qué)
- Por ejercicio y por intento: cada llamada (etiqueta, tokens, cómo terminó, segundos), cada herramienta y su resultado, líneas del archivo antes y después, tests corridos/fallidos, **primer fallo**, **causa clasificada** (lógica, no importa, excepción, sin cambio, herramienta falló, cortado por max_tokens, timeout) y veredicto. Se guarda en `TRAZA.md` y al inicio de cada `.md`; tabla final "por qué terminó cada ejercicio" (heurística, puede equivocarse). `Ctrl+C` termina el ejercicio en curso y guarda el reporte; `--silencioso` apaga el detalle.
- **Hallazgos que salieron de ese registro (8 ejercicios):**
  1. La 1.ª llamada casi siempre solo lee el archivo (stub de 2 líneas) y la 2.ª escribe: una llamada de más, barata.
  2. El mensaje a la 1.ª llamada lleva `[ANSWER NOW]: ... en prosa` y `[MATH]` (pensados para chat); a la 2.ª, `[FILE ACTION REQUIRED] ... If the request is broad, pick ONE concrete, minimal improvement`. No se sabe si dañan; es hipótesis.
  3. **En el 2.º intento el modelo hace parches mínimos**: `grep` (2 ediciones, 45→45 líneas, siguen 17/25 tests rotos), `paasio` (+72 bytes, mismos errores), `bowling` (4243→4211 bytes, mismo fallo). La llamada directa, en cambio, reescribe el archivo completo viendo los tests.

### 9.8 Experimento 5 (IMPLEMENTADO, NO PROBADO): reintento con reescritura (`SOVNODE_RETRY_REWRITE`)
- Cuando el mensaje trae salida de tests fallando (`Ran N tests` + `FAILED`/`FAIL:`/`ERROR:`, o `N failed`), se quita "UNA mejora mínima" y se añade una instrucción `[TEST FAILURES]`: releer requisitos y aserciones, **reescribir la función o clase completa** en vez de parchear. Un `Traceback` suelto (p. ej. `error_pegado`) **no** lo activa.
- `autotest` de `regresion.py` correcto; compila; sin corrida real por falta de crédito.
- **Cómo probarlo (aislado del experimento 4):**
  `$env:SOVNODE_SINGLESHOT="0"; $env:SOVNODE_BUDGET_SOLO_JUEGOS="0"; $env:SOVNODE_RETRY_REWRITE="1"; python poly_bench.py --n 34 --modo completo --si`
- **Qué mirar:** pass@2 frente a la referencia de 20/34 (la llamada directa saca 29), la tabla de causas y el costo (debería subir un poco). Con una sola corrida, una diferencia de 2–3 puede ser ruido; subir de 20 a 25 o más sería señal clara. Después correr `python regresion.py --solo error_pegado,rio_arriba,bug,tests_fallan` para comprobar que los arreglos pequeños no empeoran.

### 9.9 Preguntas para analizar con Gemini
1. ¿Es plausible que la brecha completo–crudo (39 % vs 74 % de recuperación en el 2.º intento) venga de los parches mínimos? ¿Qué otras causas encaja con los datos del 9.5 y 9.7?
2. ¿Cómo diseñar la comparación para separar efecto de ruido con poco crédito (repeticiones, subconjunto fijo de ejercicios difíciles, pares A/B por ejercicio)?
3. ¿Conviene que SovNode distinga "pedido de algoritmo/ejercicio" de "pedido de juego/edición" para elegir qué instrucciones inyecta? ¿Con qué señal fiable?
4. ¿Es justo el protocolo del benchmark (2.º intento con la salida de los tests recortada a 2500 caracteres) para comparar crudo y completo?
5. ¿Qué mediría la calidad de un juego (más allá de "corre" y "responde a teclas") con un coste bajo?

### 9.10 Pendientes
- Recargar crédito, correr 9.8 y decidir si se queda el experimento 5. Descartar lo que no muestre mejora (experimentos 1, 2 y 4 no la mostraron).
- Medir los experimentos 1 y 2 con un turno largo real (tokens de entrada con y sin el cambio).
- **Seguridad:** no pegar nunca la API key en el chat ni en archivos; rotar la clave que se vio en capturas (sección 7).

### 9.11 La "aduana" (2026-11-27) — reparaciones en Python, 0 llamadas extra
Qué es: función `_lane_customs` en `orchestrator.py` (copia EXPERIMENTO), se ejecuta dentro de `_lane_validate` ANTES de validar la respuesta del carril único. Switch: `SOVNODE_LANE_CUSTOMS=0` la apaga (por defecto ON). Backup: `orchestrator.py.bak_pre_aduana`.
Qué arregla gratis: (1) vallas ``` sobrantes, (2) tabuladores que rompen la sangría, (3) `import` de librería estándar que falta (math, random, os, re, json…) cuando el código usa `math.algo` sin importarlo, (4) rechaza (y pide corregir en el reintento) si una función existente gana parámetros obligatorios o pierde parámetros y eso rompería a quien la llama.
Prueba: `python test_aduana.py` → 11/11 (casos sintéticos, $0). NO está medido en la API: no sabemos aún cuántas veces ocurre en respuestas reales; el log mostrará líneas `[ADUANA] ...` cuando actúe. Mide eso antes de afirmar mejora.
Límite honesto: la aduana sólo arregla lo mecánico. No arregla lógica incorrecta (la causa dominante de fallos en poly_bench).

### 9.12 Prueba de calidad visual/gameplay con RUBRICA.md (2026-11-27)
Archivos nuevos: `RUBRICA.md` (núcleo universal + módulos juego/web/código), `calidad_auto.py` (corre un juego pygame sin ventana, guarda capturas del cuadro 60 y 240 y `metricas.json`: colores principales, cuadros distintos, heurísticas de contornos/jugo/texto/reiniciar), y 5 escenarios `area="calidad"` en `regresion.py` (calidad_mario, calidad_carros, calidad_nave, calidad_pou, calidad_estilo = mario con guía de estilo en el pedido). Cada uno guarda juego+capturas+métricas en `benchmark_out/calidad/<fecha>_<juego>/`.
Probado offline con fixtures (corre y genera capturas). NO probado con la API todavía. Las métricas "heuristica_*" son pistas por texto del código, no mediciones; lo visual se puntúa a mano mirando las capturas con RUBRICA.md.

### 9.13 Guía de estilo por tipo de pedido (2026-11-27)
Resultado previo (1 par, una corrida): el mismo mario con una línea de estilo en el pedido salió con contornos, texto de puntos, partículas y 24/24 cuadros distintos; sin ella, rectángulos planos sin texto. Costo casi igual ($0.0015 vs $0.0012). Muestra pequeña: es una pista, no una prueba.
Implementado en la copia: `_estilo_guia()` en `orchestrator.py` (se añade al prompt de sistema). Detecta pedidos de CREAR un juego o una web y añade una guía corta distinta para cada uno; no añade nada a scripts, arreglos, ediciones ni preguntas; no añade nada si el usuario ya habla de estilo/colores/pixel art. Switch: `SOVNODE_STYLE_GUIDE=0` la apaga. Log: `[ESTILO] guía visual añadida`. Probado offline 12/12 casos del detector ($0). Backup `orchestrator.py.bak_pre_guia`.
Escenarios nuevos de web en `regresion.py` (`calidad_web_landing/portafolio/form`) con medidor estático (colores hex, familias tipográficas, viewport, media query, hover, botón).
Para medir A/B: correr los mismos escenarios `calidad_*` con `$env:SOVNODE_STYLE_GUIDE="0"` y con `"1"`, y puntuar a ciegas con RUBRICA.md.
Hallazgo a revisar: el bloque `[OUTPUT BUDGET]` de juegos dice "NO agregues menús, sonido, puntaje/HUD" y puede chocar con la guía (pide puntos en pantalla); si la guía no se nota en juegos, probar con `SOVNODE_BUDGET_SOLO_JUEGOS=0`/ajustar ese bloque.

### 9.14 Medir el TECHO de Haiku (2026-11-27)
Pregunta de Stephen: con Haiku fijo, ¿cuál es el techo de calidad y cómo verificarlo? Definición usada: techo práctico = ejercicios que Haiku resuelve en ALGUNO de K intentos (cota aproximada, no exacta).
Implementado en `poly_bench.py` (backup `.bak_pre_intentos`): `--techo K` (solo con `--modo crudo`): intentos 1 y 2 normales; si fallan ambos, intentos 3..K independientes (desde el stub limpio, sin ver los tests). El reporte añade la sección "TECHO del modelo solo" con resueltos y nunca-resueltos. `--fallados ruta/resultados.json` corre solo los que no pasaron en esa corrida. Respeta el límite de gasto (`--limite`).
Comando: `python poly_bench.py --modo crudo --techo 5 --n 34 --si`
Cómo leerlo: techo = X/34. SovNode completo hizo 20/34 y crudo 29/34 (pass@2, una corrida cada uno). Si X es ~30-31, el margen real de mejora de SovNode está entre 20 y X; los "nunca resueltos" son límite de Haiku, no del envoltorio. Sin medir aún.

### 9.15 Dos pruebas por comando antes de integrar (2026-11-27)
(1) Pensamiento de Haiku: `SOVNODE_CLAUDE_THINKING_BUDGET=N` (N>=1024) en `_claude_apply_thinking_policy` pide `thinking: enabled` con N tokens (se factura como salida; si la API lo rechaza el manejador de 400 lo quita y sigue sin pensar). Por defecto 0 = apagado. Señal de que SÍ se aplicó: el costo por ejercicio sube; si el costo sale igual, no se aplicó.
(2) Ayudas visuales: `juego_ayudas.py` (rect_contorno, circulo_contorno, texto que se encoge solo, Particulas, Temblor). Con `SOVNODE_STYLE_HELPERS=1` (y la guía activa) y un pedido de crear un juego, SovNode copia ese módulo al workspace y le dice al modelo que lo use y escriba solo la lógica. Por defecto 0 = apagado. `calidad_auto.py` ahora reconoce estas funciones en sus heurísticas. Probado offline con un mini juego (corre, 13/24 cuadros distintos); NO probado con la API.
Backups: `orchestrator.py.bak_pre_ayudas`, `regresion.py.bak_pre_ayudas`.

### 9.16 Resultado de las ayudas visuales y prueba del "kit" completo (2026-11-27)
Ayudas visuales (`juego_ayudas.py`), 4 juegos, 1 corrida: el modelo importó y usó el módulo en los 4; métricas contornos/jugo/texto/reinicio 4/4 (sin ayudas: jugo 0/4, reinicio 1/4); costo $0.0056 las 4. Defecto: en el Pou los botones se superponen con un objeto (error de posiciones del modelo; el módulo no lo evita). Ahora `SOVNODE_STYLE_HELPERS` viene en "1" por defecto en la copia.
Pensamiento de Haiku (8 ejercicios crudo): sin mejora (pass@2 5/8 y 5/8), costo 2.3x ($0.0076 vs $0.0174). Se deja apagado.
Prueba del kit en 30 ejercicios (pendiente de correr): A = comportamiento original (todos los interruptores apagados) contra B = valores por defecto de la copia (carril + aduana + reescritura en reintento + guía/ayudas). Éxito = B supera a A por >=5 ejercicios de 30 y no cuesta >30% más. Una sola corrida: ruido de ±2-3.

### 9.17 Bugs encontrados en la corrida A (30 ejercicios, todo apagado: 19/30, $0.054) y arreglos
Revisados ejercicio por ejercicio. Separados en: culpa de SovNode (arreglable) vs límite del modelo / del benchmark.
ARREGLADOS (en `src/tools/tools.py`, backup `.bak_pre_guardas`; prueba `python test_guardas.py` 10/10; 0 falsos positivos en 113 archivos .py reales del proyecto):
- grade-school: `write_file` reescribió el archivo y BORRÓ el método `added()` del stub → 5 tests con error. Ahora `write_file`/`edit_file` RESTAURAN (sin llamada extra) funciones, métodos y constantes que existían y desaparecieron, salvo que el pedido hable de borrar/renombrar/reescribir (`_TURN_ALLOWS_REMOVAL`, fijado por turno en `_wal_open_turn`). El resultado de la herramienta le avisa al modelo qué se restauró. Switch `SOVNODE_GUARD_DEFS=0`.
- connect: el 2º intento introdujo `starts_set`, un nombre que no existe → NameError en 9 tests. Ahora se RECHAZA (no se escribe) código que usa nombres no definidos en ningún lado, con `[SANDBOX WRITE ERROR]` (el mismo prefijo que ya hace que el bucle le dé otra oportunidad al modelo). Solo cuenta nombres NUEVOS en edit_file. Ignora anotaciones, `import *`, `exec`. Switch `SOVNODE_GUARD_NAMES=0`.
- poly_bench: la traza decía "(+0 de cache)" en la primera llamada aunque se escribieron ~6.700 tokens a caché; el COSTO sí los contaba bien, solo la línea mostrada estaba incompleta. Ahora muestra nuevos / leídos / escritos.
NO arreglables por SovNode (límite del modelo o del benchmark): go-counting (los tests importan WHITE/BLACK/NONE que el stub no define y Python 3.14 oculta la lista del import en el traceback: el modelo adivinó EMPTY en vez de NONE), mensajes de error exactos (pov, tree-building, dot-dsl: solo están en los tests ocultos), lógica (grep, paasio, react, rest-api, scale-generator, simple-linked-list).
Desperdicio (costo, no calidad): el 2º intento casi siempre gasta una llamada en `read_file` del archivo que ya conoce; a veces intenta leer el test oculto (`rest_api_test.py`) y pierde otra.
Sin medir con API todavía.

### 9.18 RESULTADO A/B en 30 ejercicios (2026-11-27, Haiku 5.5, una corrida cada uno)
A (todo apagado, comportamiento original): pass@1 9/30, pass@2 19/30, $0.0539.
B (valores por defecto de la copia: carril de una llamada + aduana + reescritura en reintento + guardas de escritura): pass@1 15/30, pass@2 26/30, $0.0298.
Diferencia: +7 ejercicios (+37% relativo) y -45% de costo. Cumple el criterio fijado ANTES de correr (>= +5 y no más de 30% de costo extra).
De dónde viene (lectura de los logs, no aislado con A/B por pieza): sobre todo del carril de una sola llamada en el intento 1 (manda el archivo completo; 1 llamada en vez de 2; pass@1 9 -> 15). Las guardas casi no actuaron: 1 restauración (book-store, constante DISCOUNTS, tests pasaron) y 0 rechazos por nombres no definidos.
Referencia: Haiku solo (crudo) 29/34 en una corrida anterior; B queda en 26/30 = 87%, al nivel del crudo.
Límites: una sola corrida (ruido ±2-3); 4 fallos restantes (dot-dsl, paasio, rest-api, tree-building) son lógica o mensajes exactos de tests ocultos.
Frase honesta para entrevista: "En 30 ejercicios de Exercism con Haiku, el modo agente pasó de 19/30 a 26/30 y costó 45% menos tras rediseñar el flujo (una llamada con el archivo completo + verificación determinista). Una corrida; falta repetirla."

### 9.19 TRASLADO al SovNode original (2026-11-27)
Pedido de Stephen: usar la estructura de la copia como base. Se verificó antes que el original NO había cambiado desde que se hizo la copia (regresion.py, poly_bench.py y tools.py idénticos a los respaldos previos de la copia; orchestrator.py con fecha anterior a la copia), así que se copiaron los archivos tal cual (sin mezclar).
Copiados a MonolitoPersonal: src/core/orchestrator.py, src/tools/tools.py, regresion.py, poly_bench.py, calidad_auto.py, runtime_teclas.py, juego_ayudas.py, RUBRICA.md, MAPA_CALIDAD.md, test_aduana.py, test_guardas.py, fixtures/ (3 nuevos).
Respaldo de lo anterior: `MonolitoPersonal/_respaldo_pre_traslado_20261127/` (para volver atrás: copiar esos 4 archivos encima).
Verificado en el original: compila, autotests de regresion OK, test_guardas 10/10, test_aduana 11/11, poly_bench --verificar OK, el orquestador importa. NO se tocó build/SovNode.exe (es un ejecutable viejo de septiembre; no incluye estos cambios hasta recompilar).
Pendiente: repetir B (30 ejercicios) desde el original para confirmar el 26/30, y usar la app real un rato para ver que nada se rompió en uso normal.

### 9.20 Repetición de B desde el SovNode ORIGINAL (2026-11-27)
Misma prueba (`poly_bench.py --modo completo --n 30`, Haiku 5.5) corrida desde `MonolitoPersonal` ya con los cambios trasladados.
Resultado: pass@1 17/30, pass@2 26/30, costo $0.0295. Corrida anterior de B en la copia: 15/30, 26/30, $0.0298. Línea base A: 9/30, 19/30, $0.0539.
Lectura: pass@2 idéntico (26/30) en las dos corridas de B; pass@1 17 vs 15 (variación normal entre corridas). La mejora respecto de A se mantiene (+7 ejercicios, -45% costo) y el traslado al original no la rompió.
Fallan en las dos corridas de B: dot-dsl, paasio, rest-api, tree-building (mensajes exactos de tests ocultos / lógica). Cambian entre corridas: grep, react, wordy, pig-latin (pasan en una u otra), lo que muestra el ruido de ±2.
Guardas: book-store volvió a activar la restauración (constante DISCOUNTS) y pasó. Sin rechazos por nombres no definidos.
Frase para entrevista (ahora con 2 corridas): "26/30 en dos corridas independientes, contra 19/30 sin las mejoras, con 45% menos costo."

### 9.21 Prueba real en la app (poker 3D, 27 nov) — hallazgos
La app real funciona con los cambios: la guía de estilo se activó (`[ESTILO]`), el modelo usó `juego_ayudas`, el archivo se escribió y la revisión posterior dijo "sintaxis y nombres OK". El juego corre.
BUG ARREGLADO (costo): la sesión empezó con Opus 5.5 (que rechaza thinking "disabled" y activa el modo adaptive); al cambiar a Haiku esa marca se quedó pegada y Haiku PENSÓ: 6.249 de 8.705 tokens facturados en una llamada (37 s). Ahora esas marcas se reinician cuando cambia el modelo (`_claude_thinking_flags_model` en `_claude_apply_thinking_policy`). Prueba: `python test_flags.py`. Backup `.bak_pre_thinkflags`. Aplicado en original y copia.
PENDIENTE (decisión, no tocado): "añade todas las funciones que faltan" → el modelo hizo UNA sola cosa (`nombre_mano`) porque la consigna interna dice "si el pedido es amplio, elige UNA mejora concreta y mínima" (orquestador ~6291-6390). En un pedido amplio el usuario espera varias piezas. Propuesta: para pedidos amplios elegir 3-4 piezas pequeñas relacionadas. Requiere probar costo/truncado antes.
Poker "3D": es pseudo-3D (pygame es 2D). 3D real requiere un motor (Ursina/Panda3D, three.js, Godot). Ver conversación: opción Ursina + módulo de ayudas 3D con texturas procedurales.

### 9.22 Poker 3D: SovNode (pygame, ~230 líneas) vs Claude app (Panda3D, ~500, mismo Haiku 5.5)
Mismo modelo; la diferencia viene del andamiaje: (1) la guía de estilo + `juego_ayudas.py` (míos, pygame/2D) empujaron al modelo a pygame aunque el pedido decía 3D → ARREGLADO: `_estilo_guia` no se aplica si el pedido menciona 3D/Panda3D/Ursina/Godot/Unity/OpenGL/etc. (backup `.bak_pre_guia3d`); (2) el bloque [OUTPUT BUDGET] de juegos ("mantén corto", máx. 3 entidades, sin menús/HUD) hizo que el modelo escribiera "Lo mantengo corto para que termine completo"; (3) Claude app eligió el motor primero, instaló Panda3D, compiló y probó el evaluador de manos (ejecuta); SovNode solo revisa sintaxis/nombres sin ejecutar; (4) Claude app usó razonamiento ("Medio") y muchos pasos; SovNode 1 llamada.
Ideas pendientes: modo "proyecto grande" (más presupuesto, elegir motor, escribir por partes, ejecutar y corregir; pedir permiso para instalar dependencias); Panda3D admite ventana offscreen para capturas.


### 9.23 Carril de proyecto (27 nov; en la copia EXPERIMENTO y ya trasladado al original; ENCENDIDO por defecto desde el 27 nov (ver 9.29); SOVNODE_PROJECT_LANE=0 lo apaga)
- Problema: en "crea un poker 3D" el camino normal pone [OUTPUT BUDGET] (mantén corto, máx. 3 entidades, sin HUD) y no revisa nada; Claude
  elige motor, no se limita, y prueba. Mismo modelo, resultado muy distinto.
- Solución (sin 5-6 llamadas): `src/core/project_lane.py` + `_project_lane` en orchestrator (se llama antes del carril único).
  1 llamada con PLAN corto (motor y piezas) + código completo en un archivo, sin tope de entidades (techo 16000 tokens, `SOVNODE_PROJECT_MAXTOK`).
  Python revisa gratis: compila, TODO/'...', nombres sin definir (`_nombres_no_definidos`), imports faltantes (solo aviso) y corre sin ventana (SDL dummy, 8 s;
  seguir vivo = bien). Solo si falla algo: 1 llamada de corrección con el error exacto (`SOVNODE_PROJECT_FIX=0` la quita). Si no queda archivo válido -> camino normal.
- Interruptor: `SOVNODE_PROJECT_LANE=1` lo enciende (por defecto 0; en el SovNode real sigue apagado hasta que Stephen decida). Solo con Anthropic. Aplica a pedidos de crear juego/app sin nombrar un archivo existente.
- Pruebas offline ($0): `python test_proyecto.py` (modelo falso: falla->corrige 2 llamadas, bien 1 llamada, no aplica, sin archivo->normal, apagado).
- Pruebas con API (las corre Stephen): escenarios `proyecto_poker3d`, `proyecto_ajedrez`, `proyecto_rpg` en regresion.py; verificador = compila + checklist
  de piezas por regex (pista, no prueba de que funcionen) + sin TODO. Guarda el código en benchmark_out/proyecto/.
- Pendiente: resultados reales A/B (apagado vs encendido), costo y si el juego se ve/juega mejor.


### 9.24 Carril de proyecto: primeras pruebas reales (27 nov, Haiku 5.5) y lo que se descubrio
Medido (corridas de Stephen, `regresion.py --solo proyecto_*`, carril encendido; en el original):
- Pedido "poker 3D con 3 oponentes...": sin carril no creo ningun archivo (3 llamadas, $0.0033-0.0082, respuestas "no lo puedo dejar listo en tres frases"
  / "me perdi"). Causa real: el carril solo entraba si `is_file_write` era True y para "crea un juego de poker 3D" es False -> ahora no lo exige.
- Con carril: poker3d.py 622-670 lineas, 1 llamada, $0.0043-0.0047; ajedrez 538 lineas, 2 llamadas, $0.0089; mini RPG 268 lineas, 1 llamada, $0.0021.
  Total de los tres: $0.0152. (Sin carril ajedrez y RPG NO se midieron: no hay comparacion para ellos.)
- La lista de piezas por regex dio 6/6 en un poker que NO se veia bien: esa lista no mide calidad visual (limitacion conocida, ver arriba).
Fallos de Ursina que solo aparecieron al abrir la ventana (los vio Stephen, no la revision automatica de entonces):
1. `model="cylinder"` y `"torus"` no existen en Ursina (mesa invisible). Ahora: revision `_revisar_ursina` + lista de modelos validos en el prompt.
2. Simbolos de naipes (♠♥♦♣) sin glifo en la fuente. Revision + aviso en el prompt.
3. `color.rgb(15,20,30)`: en Ursina 8 usa 0-1; con 0-255 TODO queda blanco (fondo, botones). Ahora Python lo corrige solo (`arreglar_ursina`: rgb->rgb32,
   rgba->rgba32 si algun canal pasa de 1), $0, y el prompt lo explica.
Estado visual del poker tras arreglar 1-3 (captura de Stephen): ya es 3D real (mesa, botones, cartas) pero se ve mal: camara demasiado cerca con la mesa
cortada, cartas comunitarias como rectangulos grises sin valor, tus cartas tapadas por el panel, nombres/apuestas encimados, caja roja sin sentido.
-> NO se puede decir que iguale a Claude con Panda3D. Siguientes palancas (no hechas): modulo de ayudas 3D (carta con texto, etiquetas, encuadre) y
   captura de pantalla + 2a llamada con imagen (solo en la PC de Stephen).
Pruebas offline el 27 nov: test_aduana 11/11, test_guardas 10/10, test_proyecto TODO OK, test_flags OK.
Control de calidad completo: `calidad_todo.ps1` (offline + regresion --todo + proyectos + 30 ejercicios, con el carril encendido). Resultados: pendientes.


### 9.25 Control de calidad completo con el carril de proyecto ENCENDIDO (27 nov, Haiku 5.5, `calidad_todo.ps1`; salida: benchmark_out/calidad_todo_20261127_142113.txt)
1. Pruebas offline ($0): aduana 11/11, guardas 10/10 (0 falsos positivos en 117 .py reales), carril de proyecto OK, flags OK.
2. `regresion.py --todo`: 95 escenarios, 85 correctos, 10 fallos, $0.1457, 15.8 min. La comparacion con la linea base NO marco ninguna REGRESION
   (escenario que antes pasaba y ahora falla); marco MAS LLAMADAS en `explicar` (1->4) y `ciego` (3->7), y 2 alertas de formato/texto repetido
   (`concepto`, `renombra_proyecto`). OJO: no se que escenarios estaban en la linea base, asi que "sin regresion" no prueba que los 10 fallos sean viejos.
   Los 10 fallos y su causa (lo verificado vs lo que falta):
   - crear_corre, crear_pou, crear_mario_teclas, crear_carros_teclas (4): ERROR DEL MEDIDOR. runtime_check.py/runtime_teclas.py corren el juego con `python -I`
     (modo aislado: no pone la carpeta del juego en sys.path) y no encontraban `juego_ayudas.py` (ModuleNotFoundError); crear_corre ademas elegia
     juego_ayudas.py como si fuera el juego. Arreglado (sys.path en los dos scripts, se excluye el modulo de ayudas). NO re-medido todavia.
   - calidad_carros, calidad_nave (2): el modelo llamo `Temblor.actualizar()` que no existia (AttributeError). Arreglo: se agrego un `actualizar()` vacio.
     NO re-medido todavia. (calidad_mario, pou, estilo y las 3 web si pasaron.)
   - grande_menu: NameError 'Snake' al correr (slither.py) -> fallo del modelo en el camino normal de edicion; sin arreglar.
   - queja_velocidad ("muere en bucle"), archivo_grande (no subio el salto), bug_silencioso (arreglo un bug de dos): fallos de logica del modelo; sin arreglar.
3. Proyectos grandes: poker3d 6/6 (1-2 llamadas, $0.0039-0.0080), ajedrez 6/6 ($0.0051-0.0076), mini RPG 5-6/6 ($0.0018-0.0045). Siguen sin medir calidad
   visual (ver 9.24: el poker se ve mal aunque marque 6/6).
4. 30 ejercicios tipo Aider (camino completo): 12/30 al 1er intento, 24/30 tras el 2do, $0.0364. Antes (corridas B): 15/30 y 17/30 al 1er intento, 26/30 al 2do.
   Es 3-5 menos al 1er intento y 2 menos al 2do, con el mismo codigo para estos ejercicios (el carril de proyecto respondio "no es pedido grande" en todos:
   0 falsos positivos). Con ruido de +-2-3 por corrida no se puede afirmar que sea una baja real ni que sea ruido; hace falta repetir.
   Fallan: dot-dsl, paasio, go-counting, tree-building, rest-api, dominoes (los 4 de siempre + go-counting y dominoes esta vez).
Pendiente: re-medir crear_* y calidad_carros/nave tras los arreglos (`python regresion.py --solo crear_corre,crear_pou,crear_mario_teclas,crear_carros_teclas,calidad_carros,calidad_nave`),
repetir poly_bench para ver el ruido, y mejorar lo visual del poker (ayudas 3D o captura).

#### 9.25b Re-medicion tras los arreglos del medidor y de `Temblor.actualizar` (27 nov)
`regresion.py --solo crear_corre,crear_pou,crear_mario_teclas,crear_carros_teclas,calidad_carros,calidad_nave`: 6/6 correctos, $0.0100, 1,9 min.
Confirma que los 6 fallos eran del medidor (4) y del metodo faltante (2). Con esto la regresion completa queda en 91 de 95 (suma de lo medido en dos corridas distintas,
no una sola corrida de 95); siguen sin arreglar grande_menu, queja_velocidad, archivo_grande y bug_silencioso.
Nota: no verifique si en esta corrida estaba encendido SOVNODE_PROJECT_LANE (la variable se puso dentro de calidad_todo.ps1; si PowerShell la conservo, estaba encendida).
Calidad visual por rubrica automatica: calidad_nave salio con colores=1 (poco), el resto 3 colores con contornos, texto y reinicio.


### 9.26 Resumen de calidad al cierre del 27 nov (Haiku 5.5, todo con Anthropic)
- Verificado en corridas reales: regresion 91/95 (dos corridas, ver 9.25/9.25b); 30 ejercicios tipo Aider 12/30 al 1er intento y 24/30 al 2do (ruido +-2-3, ver 9.25);
  3 proyectos grandes completos en 1-2 llamadas por unos centavos; pruebas offline 4/4 verdes.
- Hallazgo mas importante: la lista de piezas por regex y el "corre sin caerse" NO miden que el juego se vea o se juegue bien. El poker 3D pasaba 6/6 y se veia vacio
  (modelos inexistentes, colores 0-255 en Ursina) y, ya corregido, sigue mal (camara muy cerca, cartas sin valor, textos encimados).
- Arreglos hechos hoy: carril de proyecto (sin exigir is_file_write), revision Ursina (modelos, simbolos, colores), medidores con sys.path, Temblor.actualizar.
- Sin hacer: modulo de ayudas 3D, captura de pantalla + 2a llamada con imagen, repetir los 30 ejercicios para medir ruido, 4 fallos del modelo en edicion
  (grande_menu, queja_velocidad, archivo_grande, bug_silencioso), decidir si el carril se enciende por defecto, recompilar build/SovNode.exe, rotar la API key.
- Lo que se puede decir en entrevista, sin inflar: "medi con benchmarks propios, encontre causas reales (gating que impedia el carril, medidor que fallaba por -I,
  colores de Ursina) y deje switches para apagar cada cambio"; NO decir que iguala a Claude en juegos 3D.

### 9.27 Ayudas 3D para Ursina (`ursina_ayudas.py`, 27 nov) — escrito, SIN medir
- Funciones generales (no solo poker): `textura_con_texto`, `carta_textura` (palos dibujados con formas, sin fuente), `etiqueta_sobre`, `panel_inferior`, `encuadrar_escena`.
- Verificado: `carta_textura` se probo aqui renderizando 4 cartas (A de picas, K de corazones, 10 de rombos, 7 de treboles): se ven bien. NO verificado: etiqueta_sobre,
  panel_inferior y encuadrar_escena (necesitan la ventana de Ursina y el entorno de pruebas no tiene graficos). Pueden tener errores de API de Ursina.
- Conexion: `project_lane.ayudas_3d()` agrega las instrucciones al prompt del carril y el orquestador copia `ursina_ayudas.py` al workspace si el pedido es 3D.
  Apagar: `SOVNODE_3D_HELPERS=0`. Solo funciona con el carril de proyecto encendido (`SOVNODE_PROJECT_LANE=1`).
- Escenario nuevo `proyecto_sala3d` (sala con muebles, WASD, carteles) para comprobar que no sirve solo para el poker.
- Prueba pendiente (la hace Stephen): `python regresion.py --solo proyecto_poker3d,proyecto_sala3d` y abrir los dos .py de benchmark_out\proyecto con la ventana.

#### 9.27b Resultado de las ayudas 3D en el poker (27 nov, capturas de Stephen)
`regresion.py --solo proyecto_poker3d,proyecto_sala3d`: poker 492 lineas, 1 llamada, $0.0040; sala 63 lineas, 1 llamada, $0.0008. El modelo importo y uso las ayudas en ambos.
Poker abierto por Stephen (3 capturas): "se ve buenisimo". Se ve: mesa completa con camara bien encuadrada, 3 oponentes con nombre y fichas sin encimarse, cartas con valor y palo,
barra de 6 botones abajo sin tapar la mesa, y se juega (mano completa: "Gana Tu con Pareja (960 fichas)"; las fichas suman 4000 = no se pierden fichas en esa mano).
Defectos que siguen: carteles azules de accion ("Ciega peq.", "Iguala 100") encima de las cartas de los rivales, cartas de Carla pisando una comunitaria, cartas ocultas muestran "?" con un palo.
Una sola muestra visual (un solo juego por pedido): no prueba que siempre salga asi. La sala 3D (otro tipo de pedido) aun sin reporte visual de Stephen.

#### 9.27c Sala 3D (pedido distinto del poker), resultado de Stephen (27 nov)
Abierta por Stephen: la camara se siente fluida, se puede saltar y sentarse en las sillas; se ven mesa, 4 sillas y carteles. Una sola captura.
Defectos visibles: carteles muy grandes y encimados ("Mesa" sobre "Silla 4" y "Silla 3"), escena muy simple (cubos de un solo color), estanteria fuera de la vista inicial.
Conclusion honesta: las ayudas 3D (en este caso solo etiqueta_sobre) funcionan en un pedido 3D que no es poker, pero hay que ajustar el tamano por defecto de las etiquetas
y como se separan cuando hay varias cerca. Pendiente: repetir poker 2-3 veces para medir variacion antes de decidir si el carril se enciende por defecto.

#### 9.27d Ajuste de etiquetas 3D (27 nov) — SIN probar en Ursina
`etiqueta_sobre` ahora (1) sube sola la etiqueta si hay otra cerca (misma zona, diferencia de altura < 0.7) y (2) ajusta su tamano a la distancia de la camara
(escala = tamano a 20 unidades, limitada a 0.3x-1.3x). Compila, pero no se pudo ejecutar con Ursina aqui: puede fallar o verse distinto. Hay copia en ursina_ayudas.py.bak_pre_etiquetas.
Para volver atras: copiar ese .bak sobre ursina_ayudas.py.

#### 9.27e Poker 3D repetido 3 veces con el carril + ayudas 3D (27 nov, Haiku 5.5; Stephen, sin abrirlos todavia)
Tres corridas independientes: 1 llamada cada una, $0.0035 / $0.0037 / $0.0035, 428-456 lineas, 35-36 s, checklist 5/6, 6/6, 6/6 (en la de 5/6 faltaba solo la palabra "camara" por regex).
Revision estatica propia (sin ejecutar Ursina): las 3 compilan, sin modelos inexistentes, sin colores 0-255 pendientes, sin EditorCamera, y las 3 importan las ayudas.
Uso de las ayudas variado: las 3 usan panel_inferior y encuadrar_escena; carta_textura 1/6/4 veces; etiqueta_sobre 1/1/0 veces (la 3a escribio sus propios nombres, sin la ayuda);
textura_con_texto solo en la 1a. Conclusion parcial: el modelo no siempre usa todas las ayudas; la calidad visual de cada una esta SIN verificar hasta que Stephen las abra.

#### 9.27f Poker 3D x3 abierto por Stephen: 2 de 3 funcionan, 1 se cae (27 nov)
- 150920 y 150956 corren y se juegan (mesa ovalada/plana, nombres, botones abajo, manos completas, bote y fichas coherentes). En 150956 los 4 nombres/fichas quedaron
  amontonados en el centro (esa version escribio sus propios textos en vez de usar etiqueta_sobre). En 150920 se ve limpio.
- 150842 CRASHEA al pulsar un boton: `AttributeError: 'tuple' object has no attribute 'destroy_source'`. Causa real: `panel_inferior` devolvia `(panel, [botones])` y el modelo
  hizo `panel = panel_inferior(...)` y luego `destroy(panel)` sobre la tupla. Falla de diseno de la AYUDA (devolucion ambigua), no solo del modelo.
- Arreglo: `panel_inferior` ahora devuelve UNA Entity contenedora (destroy la quita completa) que ademas se puede desempaquetar/indexar como antes (`panel, botones = ...`).
  Prompt: se explica que devuelve un panel, que no se hace destroy de listas/tuplas y que todo texto sobre objetos 3D se hace con etiqueta_sobre. SIN probar en Ursina.
- Leccion: una ayuda tiene que ser dificil de usar mal; 3 corridas ya mostraron 3 formas distintas de usarla. Falta re-medir con la ayuda nueva (otras 3 corridas).

### 9.28 Conjunto HELDOUT: 10 pedidos nuevos para medir sin autoengaño (27 nov) — preparado, SIN corrido
- Por que: todo lo afinado hoy salio del poker 3D y la sala 3D; hace falta medir en pedidos que no se tocaron. Protocolo, reglas y lista en `HELDOUT.md`; hoja de nota manual `HELDOUT_HOJA.csv`.
- Pedidos: calculadora tkinter, plataformas pygame, editor de dibujo pygame, web barberia, laberinto 3D ursina, tareas tkinter+json, memoria pygame, gravedad pygame,
  adivina-numero consola, panel de gastos web con canvas. Verificador automatico = pista (compila, piezas por regex, 300 cuadros en pygame, revision Ursina); la nota real la da Stephen.
- Corrida: `.\heldout.ps1` (A sin carril, B con carril, un intento cada uno). Verificado offline: el verificador acepta/rechaza archivos de prueba; los escenarios se registran (10). Resultados: pendientes.

#### 9.28b Resultados HELDOUT (27 nov, Haiku 5.5, 1 corrida, 1 intento por pedido; salida: benchmark_out/heldout_20261127_151747.txt)
| modo | correctos | costo (tabla SovNode) | fallos |
|---|---|---|---|
| A, carril APAGADO | 5/10 | $0.0184 | 04 barberia, 05 laberinto3d (no creo archivo), 08 gravedad (piezas 3/6), 09 adivina (alerta de corte por max_tokens, 3 llamadas), 10 gastos |
| B, carril ENCENDIDO | 8/10 | $0.0165 | 04 barberia, 10 gastos |
- Diferencia B-A = +3 en un solo intento de 10 pedidos: con el ruido de +-1-2 por corrida es una pista a favor del carril, no una prueba. 08 en B paso justo en el minimo (4/6 piezas, "fuerza" y "estela" faltan).
- Los fallos de A en 05 y 09 son del camino normal (sin archivo / respuesta cortada por tope de salida); en B esos dos pedidos entraron al carril y salieron en 1 llamada.
- HALLAZGO IMPORTANTE (paginas web, en A y en B): las paginas web de 04 y 10 NO quedaron como HTML. El archivo .html guardado tenia 4-5 lineas y contenia la RESPUESTA CRUDA del modelo
  ("Voy a crear el archivo... ```json {"tool": "write_file"...") en vez del codigo, tras 3 llamadas y avisos de corte por max_tokens. Mi verificador automatico dijo "piezas 6/6" porque las palabras
  estaban dentro del texto crudo: el verificador era demasiado blando. En estos pedidos el carril NO entro ("no es pedido grande": solo detectaba juegos/apps) y el camino normal fallo.
  Causa de fondo del guardado crudo: NO investigada a fondo (la evidencia es el contenido del archivo y los avisos de corte).
- Arreglos hechos DESPUES de ver esto (por la regla 3 de HELDOUT.md ya NO se pueden medir con 04 y 10): (1) el verificador marca como fallo un archivo que contiene la respuesta cruda;
  (2) el carril ahora tambien entra en paginas web (prompt propio: plan + un .html con CSS/JS dentro, sin librerias; revision de <html>, <script> sin cerrar, llamada de herramienta dentro del HTML);
  (3) el detector tambien incluye "calculadora" y "tkinter". Pedidos NUEVOS para medir el arreglo web: heldout2_01..04 (cafeteria, portafolio de fotografia, kanban, calculadora de propinas).
- Notas manuales de Stephen (HELDOUT_HOJA.csv): pendientes. Las 04 y 10 salieron mal en A y B (archivo con texto crudo).

#### 9.28c Resultados HELDOUT2: arreglo web con 4 pedidos NUEVOS (27 nov; salida: benchmark_out/heldout2_20261127_152454.txt)
| modo | correctos | costo | detalle |
|---|---|---|---|
| A, carril APAGADO | 0/4 | $0.0099 | las 4 paginas guardaron la RESPUESTA CRUDA del modelo (texto + llamada de herramienta), 3 llamadas cada una |
| B, carril ENCENDIDO | 4/4 | $0.0101 | 1 llamada cada una, 328-432 lineas, 12-22 s |
- Pedidos: cafeteria (menu, horario, contacto), portafolio de fotografia con filtro, kanban de 3 columnas, calculadora de propinas. No se usaron para afinar el arreglo.
- Revision extra mia (sin abrirlas en pantalla): las 4 son HTML completo, el JavaScript pasa `node --check` sin errores, con viewport y @media. Recursos externos: cafeteria 1, portafolio 9 (probablemente fotos de
  stock enlazadas: no verificado que existan), kanban 0, propinas 0.
- Con 4 pedidos y 1 corrida es una senal fuerte pero chica (0/4 contra 4/4). En el camino normal el fallo es un BUG REAL del producto con paginas web grandes: se guarda texto crudo en el .html.
  Causa exacta en el camino normal: sin investigar. El carril lo evita porque no usa herramientas ni el tope de salida del camino normal.
- Pendiente (Stephen): abrir los 4 .html con doble clic y puntuar; llenar HELDOUT_HOJA.csv; decidir si el carril se enciende por defecto.


### 9.29 Carril de proyecto ENCENDIDO por defecto (27 nov, decision de Stephen)
- Cambio: `SOVNODE_PROJECT_LANE` ahora vale 1 si no esta definida (3 sitios en orchestrator.py). Para apagarlo: variable de entorno `SOVNODE_PROJECT_LANE=0`. Sigue valiendo solo con Anthropic.
- Motivo (medido): HELDOUT 8/10 con carril contra 5/10 sin el (1 corrida, ruido +-1-2); HELDOUT2 (web) 4/4 contra 0/4; poker 3D y sala 3D completos en 1 llamada.
- Lo que NO se hizo antes de encenderlo (se encendio igual a pedido de Stephen): probar el carril a mano en la app real con tareas normales (editar, preguntar). Pendiente. Si algo se rompe en la app, el primer
  sospechoso es el carril: `SOVNODE_PROJECT_LANE=0` y comparar. Se registra cada entrada/salida del carril en logs/proyecto_carril.txt (una linea por turno que llega al gancho; el archivo crece, se puede borrar).
- build/SovNode.exe (de septiembre) sigue sin incluir nada de esto: hay que recompilar para que el .exe lo tenga.
- Riesgo conocido: el detector es amplio ("juego", "app", "editor", "calculadora", "tkinter", "pagina web", "panel de"...) y exige verbo de crear y que no nombre un archivo existente; un pedido de crear algo chico
  con esas palabras tambien entrara al carril (1 llamada con plan + codigo).

### 9.30 Interfaz: preguntas de aclaración y "probar ahora" (NO probado en pantalla)
- `src/core/aclaraciones.py` (puro, $0): detecta pedido grande (juego/web/app) y arma preguntas por plantilla, saltando las que el usuario ya contestó en su texto. `SOVNODE_ACLARACIONES=0` lo apaga. Probado offline (detección, preguntas, búsqueda del archivo creado).
- `src/ui/lanzador_juego.py`: tarjeta de preguntas (botones, "Continuar"/"Omitir"), tarjeta "¿Probar ahora?", y `VentanaJuego`: marco de SovNode con barra y ✕, zoom-in al abrir, achique a 1 px al cerrar. pygame/Tkinter se incrustan con SetParent de Windows; Ursina queda como ventana ajena con animación; HTML usa vista web si existe, si no el navegador.
- `sovnode_qt.py` (respaldo `.bak_pre_preguntas`): tarjeta antes de crear (`_send_message`), respuestas añadidas al texto del modelo, y tarjeta de prueba al terminar el turno (`_on_turn_completed`).
- SIN VERIFICAR: nada de la parte Qt/Windows se ha ejecutado (sin pantalla ni Windows en el entorno de desarrollo); solo compila. Stephen debe probarlo y reportar.

### 9.31 Pasada de arte (2a llamada, solo gráficos) — SIN MEDIR
- En `_project_lane`, tras crear y verificar un juego (Ursina o pygame) sin errores, 1 llamada extra con un prompt de "artista técnico": mejora solo lo visual (cielo, luces, niebla, personajes de varias piezas, partículas, parallax, HUD) sin tocar lógica. `SOVNODE_ART_PASS=0` la apaga.
- Aceptación automática (`aceptar_arte`): sin más errores, mismos archivos, conserva TODOS los nombres de funciones/clases/globales y no pierde >20% de líneas; si no, queda la 1ª versión. Traza en `logs/proyecto_carril.txt` ("arte: ACEPTADA/RECHAZADA").
- Probado offline: la regla de aceptación y que el test de la lane sigue OK. NO medido con el modelo real: falta ver con tus ojos antes/después (Mario 3D, poker, un 2D) y el costo real extra (meta ~$0.01).
- También: falso error `time` en Ursina ya no se reporta; detector de tarjetas reconoce mario/3D/etc.

### 9.32 Arte en la misma llamada (cambio sobre 9.31) — SIN MEDIR
- Idea de Stephen: mejorar gráficos sin llamada extra. Ahora las reglas de arte van DENTRO del prompt de la llamada principal (`arte_en_linea`, `SOVNODE_ART_INLINE=0` la apaga). La pasada de arte separada (9.31) quedó APAGADA por defecto (`SOVNODE_ART_PASS=1` la enciende).
- Riesgo conocido: prompt más largo puede quitar atención a la lógica. Falta A/B con tus ojos: (A) inline, (B) inline + pasada, (C) nada.

### 9.33 Reglas de arte según el tipo de pedido — SIN MEDIR
- `arte_en_linea` ahora elige por tipo: web (CSS moderno, paleta, tarjetas, responsive), juego (3D Ursina / 2D pygame) o app (ttk/paleta/espacios); otros pedidos (scripts, etc.) no reciben reglas de arte. Todas dicen que el estilo que pida el usuario manda y que funcionar va primero. Antes las páginas web no recibían ninguna regla de arte.
- Probado offline: selección por tipo. NO medido con el modelo real.

### 9.34 Bug: "no me deja enviar" (arreglado, sin ver en pantalla)
- Causa (por el código, no vista en vivo): desde la pantalla de inicio la tarjeta de preguntas se insertaba detrás de la pantalla de inicio (invisible) y, con la tarjeta "pendiente", Enviar se ignoraba en silencio.
- Arreglo: `_insertar_widget_chat` primero oculta la pantalla de inicio; y pulsar Enviar con la tarjeta abierta ahora equivale a "Omitir".

### 9.35 Panel de preguntas estilo Claude + arte para juegos web — SIN VER EN PANTALLA
- `PanelPreguntas` (lanzador_juego.py): aparece encima del cuadro de texto con transición suave (altura+opacidad), una pregunta a la vez; elegir pasa a la siguiente; "← Atrás" corrige; ✕/"Omitir" sigue sin opciones. Las respuestas se envían al modelo por detrás: ya NO se muestran en la burbuja del usuario.
- Preguntas para juegos en HTML/web ya no incluyen 2D/3D/consola (la 1ª prueba le preguntó "3D" a un pedido HTML y el modelo se confundió con Ursina).
- Nuevo bloque de arte `ARTE_WEBJUEGO` para juegos en navegador: escena trabajada, piezas CSS/SVG, animaciones, sonido WebAudio, mensajes específicos, reglas completas, responsive. Si piden multijugador en línea con un solo HTML: debe decir claramente que solo hay máquina/por turnos (necesita servidor aparte).
- Sin medir con el modelo; compila y las pruebas offline pasan. Falta verlo en pantalla.

### 9.36 Arte flexible (dirección de arte propia por pedido) — SIN MEDIR
- `arte_en_linea` ahora antepone una instrucción: antes de codificar, el modelo escribe en el PLAN una línea "ARTE:" con tema, paleta de 4 colores y 3 detalles propios del tema (si el usuario no dijo estilo, elige el modelo; si lo dijo, se respeta) y luego la aplica. Las técnicas por medio (web, juego web, 2D, 3D, app) pasan a ser un MENÚ opcional, no una lista obligatoria. 0 llamadas extra. Apagar: `SOVNODE_ART_INLINE=0`.
- Riesgo: más texto en el prompt; hay que mirar si baja la lógica. Sin medir.

### 9.37 Permiso para ejecutar dentro del panel de preguntas — SIN VER EN PANTALLA
- Última pregunta del panel (juego, web y app): "¿Quieres que lo ejecute cuando esté listo?" Sí / No. "Sí" = permiso dado en el chat: al terminar se abre solo (marco con zoom). "No" = no pregunta más. Si omites el panel, al terminar sale la tarjeta "¿Probar ahora?" como antes. Las respuestas de ejecución no se envían al modelo.

### 9.38 Resumen final útil en la misma llamada — SIN MEDIR
- Observado (sovnode.html, $0.0032): la respuesta final era "ARTE: ... + Cambio real en X: archivo nuevo, 312 líneas..." (texto armado por Python, sin valor). Además el modelo INVENTÓ qué es SovNode (infraestructura de nodos en la nube, cifras 99.99%/12k devs, testimonios falsos) porque no sabía qué es.
- Cambio: el punto 3 de los 4 prompts de la lane pide un RESUMEN FINAL (título + 4-6 viñetas: qué contiene, cómo abrirlo/usarlo, qué es de ejemplo o inventado —honestidad—, siguiente mejora). `parsear_cierre` lo extrae y se muestra junto al plan. Costo estimado: ~150-250 tokens de salida extra (centésimas de centavo con Haiku). La línea "Cambio real en..." sigue apareciendo (la arma otro código, no tocado).
- Pendiente: darle al modelo contexto real de lo que se pide (p. ej. qué es SovNode) en pedidos sobre el propio proyecto.

### 9.39 Costo de $0.075 por un adjunto gigante + soltar archivos en toda la ventana — SIN VER EN PANTALLA
- Causa del costo (por los logs del turno "mejora la pagina de sovnode..."): Stephen había adjuntado SOVNODE_ESTADO_COMPLETO.md (log "indexed in vector memory: 151 chunks"); SovNode metió el archivo ENTERO (~80.000 tokens) en el mensaje y lo reenvió en cada una de las 7 llamadas del bucle de herramientas (~$0.010-0.012 por llamada, mucho como "escritura de caché"). No fue un bug del modelo: fue un adjunto enorme multiplicado por 7. Además el resultado fue poco cambio visible (3 ediciones pequeñas: tarjetas nuevas, cifras reales; título, hero y testimonios falsos intactos): el camino de edición por herramientas hace parches, no rediseños.
- Arreglo: tope de adjuntos (`SOVNODE_ATTACH_MAX_CHARS`, 24000 por defecto; 0 = sin tope): se envían los primeros N caracteres con aviso de que el resto está indexado (RAG). Log en terminal.
- Soltar archivos: ahora la ventana entera acepta arrastrar (.py .txt .md .json .csv e imágenes) con un aviso "Suelta para adjuntar"; usa los mismos chips que el cuadro de texto. Sin probar: un widget del chat podría tragarse el arrastre.
- Pendiente: .html/.css/.js no están en SUPPORTED_DROP_EXTENSIONS (no se pueden adjuntar).

### 9.40 Adjuntos como tarjeta en el globo (no como texto) — SIN VER EN PANTALLA
- Al enviar un archivo adjunto, el globo del usuario ya no lleva "📎 nombre" como texto: muestra una TARJETA (insignia de extensión, nombre, tamaño) encima del globo; si no hay texto, solo la tarjeta (mismo patrón que las imágenes). El contenido sigue yendo al modelo por detrás (con el tope de 9.39). Limitación: al reabrir/reproducir una pestaña antigua la tarjeta no se reconstruye (solo se guarda el texto).
- Diagnóstico de las 7 llamadas (log "mejora la pagina de sovnode"): (1) intento que no produjo código (FileSalvage, 81k tokens de entrada), (2) list_dir, (3-4) lectura del html en dos tandas, (5) 1ª edición, (6) relectura completa tras editar, (7) 2ª edición de 3 cambios, (8) cierre. Cada paso = 1 llamada porque el modelo decide el siguiente paso al ver el resultado del anterior; la API no guarda memoria, así que cada llamada reenvía todo el historial. El caché casi no ayudó (cada llamada "escribió" ~80k tokens al caché y leyó solo 2-4k); posible causa NO verificada: SovNode recorta/compacta el historial en cada paso y eso cambia el prefijo.
- Propuesta pendiente: carril de EDICIÓN/REDISEÑO de 1 llamada para archivos únicos existentes (enviar el archivo y el pedido, recibir el archivo completo, verificar con Python), igual que el carril de proyecto.

### 9.41 Carril de EDICIÓN/REDISEÑO de 1 llamada — probado OFFLINE (modelo falso), NO con el modelo real
- `PL.objetivo_edicion` (project_lane.py) detecta "mejora/rediseña/renueva/implementa/agrega..." sobre UN archivo .html/.py existente (nombrado, o "la página"=.html más reciente / "el juego"/"el programa"=.py más reciente; ignora *_ayudas.py, runtime_*, test_*). No entra con verbos de crear de cero, con palabras de bug/error/arregla (esos siguen por el camino normal con pruebas) ni con pedidos de <4 palabras. `Orchestrator._edit_lane`: 1 llamada (archivo actual + pedido, arte flexible, resumen final), Python revisa (misma revisión que proyecto + `aceptar_edicion`: HTML con </html>, no <55% del tamaño, no pierde la mitad de los id; .py conserva nombres de funciones/clases/globales), 1 llamada de corrección si falla, y si sigue mal vuelve al camino normal. Copia de seguridad en `workspace/.sovnode_backups/`. `SOVNODE_EDIT_LANE=0` lo apaga. Traza en logs/proyecto_carril.txt.
- Objetivo: el caso "mejora la pagina de sovnode" costó 7 llamadas / $0.075 y dio parches mínimos.
- Lección previa: el carril de un solo disparo con edit_file falló 0/7 en 'editar' pequeños (rompía llamadores); por eso este carril solo es para cambios GRANDES de un archivo y excluye bugs.
- Sin medir: falta probarlo con la app real (¿el write_file sobre un archivo existente pasa las guardas del bucle de herramientas?).

### 9.42 Vista previa propia de SovNode (HTML y texto) — verificada en pantalla VIRTUAL, no en Windows
- `VentanaVista` (lanzador_juego.py): ventana exclusiva, sin marco de Windows, con diseño propio contrastado (borde y barra ÁMBAR vs el cian de SovNode), rótulo "VISTA PREVIA · archivo", barra de herramientas (↻ recargar, 📱 móvil 390×720 / 📟 tablet / 🖥 escritorio con animación de tamaño, 🌐 abrir en navegador), zoom-in al abrir y achique a 1 px al cerrar (✕). Se recarga sola si el archivo cambia (revisa cada 0,9 s). También muestra archivos de texto (solo lectura). Perfil web efímero (sin cookies ni caché).
- Requiere el motor web de Qt: `pip install PyQt6-WebEngine` (versión que coincida con tu PyQt6) y reiniciar SovNode. Sin él, la ventana lo explica y ofrece "Copiar comando" y "Abrir en el navegador". SovNode importa el motor web al arrancar (debe ser antes de crear la aplicación).
- Se usa desde "▶ Probar ahora" / permiso "Sí, ejecútalo" para .html; los .py siguen yendo al marco de juego (VentanaJuego).
- PRUEBA: `test_ui_offscreen.py` (PyQt6 con pantalla virtual, en Linux): panel de preguntas (elegir, avanzar, atrás, confirmar con las respuestas correctas, omitir), tarjeta, vista sin motor web (abrir, redimensionar a móvil, cerrar con animación y señal), vista de texto con recarga automática: TODO OK. NO probado: el motor web real, Windows, la integración dentro de la ventana principal.

### 9.43 Por qué "mejora la página de sovnode" creó un archivo NUEVO y no abrió la vista previa (arreglado, sin ver en la app)
- Causa raíz (traza `gancho: ... formula=True`): el documento adjunto contenía palabras de fórmulas y activó el "atajo de descubrimiento de fórmulas", que BLOQUEA los carriles (proyecto/edición). Resultado: camino viejo → "FileSalvage" creó `sovnode_pagina.html` en vez de editar `sovnode.html`. Arreglo: la detección de fórmulas ignora el texto de los archivos adjuntos (solo cuenta lo que escribe el usuario).
- Detección del archivo a mejorar: ahora, si el pedido nombra algo que está en el nombre de un archivo (p. ej. "sovnode" -> sovnode.html), ese tiene prioridad; palabras genéricas (pagina, juego, index...) no cuentan; empate -> el más reciente. NOTA: en workspace ahora hay DOS: sovnode.html (original) y sovnode_pagina.html (creado por el fallo); el segundo es más reciente y ganaría el empate: conviene borrar el sobrante.
- Vista previa: la instantánea del workspace se toma en CADA turno, así que tras editar/crear un .html/.py existente también sale "¿Probar ahora?" (antes solo en pedidos de crear).
- Tarjeta del adjunto: texto en blanco (se veía oscuro sobre oscuro).
- Costo de ese turno con el tope de adjuntos: $0.0064 (2 llamadas) vs $0.0753 (7 llamadas) antes.

### 9.44 Atajo de fórmulas (causa real, 2.ª parte) + "probar ahora o después" EN el turno — SIN VER EN LA APP
- Causa real de que el carril de edición no entrara: la ETIQUETA `formula_discovery` la pone el router (router.py) mirando TODO el texto, incluido el adjunto (el arreglo de 9.43 llegó tarde). Reproducido: con el router viejo el pedido + adjunto da `['formula_discovery']`; con el nuevo `[]`. Arreglo en router.py: esa etiqueta solo mira lo que escribe el usuario (respaldo `router.py.bak_pre_adj`). En la traza seguía `formula=True` el 28 nov 09:47.
- Vista previa EN el turno: al aparecer "Archivo ... escrito/editado exitosamente" en el log del turno (antes de la explicación del modelo), SovNode abre la vista previa directo si el permiso fue "Sí", no hace nada si fue "No", y si no hubo panel previo muestra el panel "¿Quieres probar X ahora o después?" (Probar ahora / Después / Cerrar). Al final del turno no se repite.
- Probado: panel de una sola pregunta en pantalla virtual (sin contador "1/1", botón de cerrar con texto propio, confirma con "§SI"). NO probado: el enganche con el log del turno ni la ventana en Windows.

### 9.45 Probar tras editar + texto "reescrito"
- `aclaraciones.buscar_creado`: todo .html nuevo/modificado cuenta (antes una página estática sin `<script>` no calificaba, por eso no salía la pregunta "¿probar ahora o después?").
- `tools.py write_file`: si el archivo ya existía dice "Archivo reescrito exitosamente" (antes siempre "escrito"). El gancho de la UI acepta escrito|editado|reescrito.
- Sin verificar con la app real todavía (test_proyecto.py pasa).

### 9.46 Causa real de que no saliera "probar"
- `sandbox.root_dir` es un `Path`; `ACL.instantanea` usaba `root.rstrip(...)` (solo texto) y fallaba en silencio (excepción suprimida), así que nunca había foto "antes" y nunca se ofrecía probar. Ahora se convierte a `str`.
- La tarjeta de herramienta dice "Editar archivo / Edit file" cuando el resultado es "reescrito".
- Sin verificar en la app real.

### 9.47 Panel de pasos (flechita "Trabajó Ns") más simple
- `_step_from_log` ahora traduce a filas cortas: "Leyó x", "Editó x"/"Creó x", plan del modelo (primera frase), "Revisión automática: sin problemas", "Copia de seguridad guardada", "Llamada a <modelo> · $costo". Ruta, presupuesto, medidas, caché y la alarma de salida grande ya no salen ahí (siguen en la Terminal).
- `ThinkingWidget`: puntos grises discretos, ✓ verde solo en lo hecho, filas con línea fina separadora, sin cursiva. El contador de pasos sigue contando herramientas (write_file cuenta aunque su fila la ponga el resultado).
- Respaldo: sovnode_qt.py.bak_pre_pasos. Sin verificar en la app real.

### 9.48 La pregunta de probar sale ANTES de la respuesta
- El gancho del log llama `_probar_en_turno()` de inmediato (antes esperaba 250 ms y la respuesta llegaba primero).
- Mientras el panel "¿probar ahora o después?" está abierto, `_flush_stream_buffer` retiene el texto y `_on_turn_completed` espera (máx. 2 min, luego cierra el panel). Al contestar, la respuesta aparece.
- Respaldo: sovnode_qt.py.bak_pre_orden. Sin verificar en la app real.

### 9.49 Fallo "gelatina de sandía" (10:08)
- Causa 1: el pedido ("crees una pagina… fisicas") no se reconoció como grande: `_CREAR_RE` no tenía "crees" y `_GRANDE_RE` pedía "página web" (el usuario escribió "pagina" a secas). Pasó por la ruta normal con tope de 900 tokens, se cortó y entró el rescate.
- Causa 2 (bug viejo de la ruta normal): el rescate "LocalFreshWrite" devolvió "explicación + ```json {tool:write_file…}```" y se guardó TODO ese texto como contenido del .html (la vista previa mostró el texto). Ahora `_desenvolver_contenido_rescate` extrae solo el contenido real (probado offline).
- Causa 3: el "circuit-breaker" vio el eco y dio "me perdí generando la respuesta"; consecuencia de lo anterior.
- Arreglos: `_CREAR_RE` (+crees/cree/hagas), `_GRANDE_RE` (+página a secas, web, animación, simulación, física, canvas), `aclaraciones._RE_WEB` igual. Respaldos: .bak_pre_rescate / .bak_pre_pagina. Sin verificar con el modelo real.

### 9.50 Entender pedidos mal escritos (capa 1 + capa 2)
- Por qué: el detector decidía con listas de palabras exactas ("crea", "página web"); un pedido con faltas o sin esas palabras se iba por la ruta normal, que falló (9.49).
- Capa 1 ($0): `project_lane.normalizar` (sin tildes, minúsculas, letras repetidas, abreviaturas q/pa/xq, palabras casi iguales al vocabulario con difflib: pajina→pagina, jeugo→juego, kiero→quiero). `es_pedido_grande`/`objetivo_edicion`/`aclaraciones.tipo_pedido` la usan. Verbos nuevos (quiero, necesito, dame, ponme, armame, programame, desarrolla…) con una lista de exclusión (explica, qué es, cómo funciona, ideas, traduce, gracias…) para no tomar preguntas por pedidos.
- Capa 2 (~1 llamada mínima, 12 tokens): `Orchestrator._clasificar_pedido` — si la capa 1 dice "no" pero `PL.parece_pedido` ve un posible pedido, Haiku responde CREAR / EDITAR <archivo> / OTRO. Con caché por texto. `SOVNODE_CLASIF=0` la apaga. Fallo de la llamada = camino normal.
- Medición (test_entendimiento.py, solo capa 1, sin modelo): antes 23/36, después 35/36. OJO: ese conjunto lo usé para ajustar. En 20 frases NUEVAS (sin ajustar) la capa 1 acierta 18/20; las 2 que falla ("haz un tetris", "agregale sonido y puntaje al snake") son las que debe atrapar la capa 2.
- La capa 2 solo está probada con un modelo falso (devuelve lo esperado y maneja errores); con el modelo real NO verificada. Costo real por llamada: sin medir.
- Límite: el panel de preguntas previas usa solo la capa 1; si solo la capa 2 entiende el pedido, entra al carril sin preguntas.
- Respaldos: .bak_pre_entiende.

### 9.51 Mensajes de seguimiento ("ok, quiero que sea 3D")
- Qué falló (10:17): el mensaje se trató como pedido NUEVO sin contexto: salió el panel de preguntas (¿cuántos jugadores?) y el carril de proyecto, sin saber de la gelatina, pidió aclaración, no encontró `FILE:` y la llamada de corrección inventó `juego_3d.py` (un juego cualquiera).
- Arreglo: `PL.es_seguimiento` (mensaje corto sobre lo que se acaba de hacer, sin "un/una + juego/página…" nuevo). El orquestador recuerda `_ultimo_archivo_lane` (último archivo del carril de edición o de proyecto en la sesión) y, si hay seguimiento, lo manda al carril de EDICION sobre ESE archivo ("[SEGUIMIENTO]" en el log). La UI no muestra el panel de preguntas en seguimientos.
- Pedido 3D sobre un .html: `PL.pista_3d_html` añade al prompt usar three.js por CDN, conservando ids/controles.
- Guarda: si el carril de proyecto recibe texto sin código (el modelo pregunta), se devuelve ese texto en vez de forzar una llamada de corrección que inventa un programa.
- Límite: solo recuerda archivos del carril (no los escritos por la ruta normal) y se pierde al reiniciar SovNode. Sin verificar con el modelo real. Respaldos: .bak_pre_seguim.

### 9.52 Libreta de trabajo (paso 1 de la mejora del seguimiento)
- `src/core/libreta.py`: guarda en `<workspace>/.sovnode_libreta.json` los últimos 3 archivos creados/editados (.html/.htm/.py/.js/.css) con el pedido del usuario, un resumen corto (el PLAN del carril) y la hora. Sobrevive a reiniciar SovNode; ignora archivos de más de 12 h o que ya no existen. `SOVNODE_LIBRETA=0` la apaga.
- La escriben TODAS las rutas: `ToolSandbox.write_file_safely` / `edit_file_safely` llaman a `_anotar_libreta` tras un éxito (el carril también termina en esas herramientas). El orquestador fija `pedido_actual`/`resumen_actual` en el sandbox al empezar cada turno.
- El seguimiento ya usa la libreta (no solo la memoria de la sesión) y le pasa al carril de edición el contexto "[Contexto: pedido anterior…; lo que se hizo…]". La UI también la usa para no mostrar preguntas fuera de lugar.
- Probado offline: orden, tope de 3, borrados, antigüedad, escritura real con write/edit. NO probado con el modelo real ni tras reiniciar la app. Siguen pendientes los pasos 2-5 (clasificador con contexto, preguntar si hay duda, deshacer, pruebas de varios turnos).
- Respaldos: .bak_pre_libreta.

### 9.53 Seguimiento: clasificador con contexto + preguntar cuando hay duda (pasos 2 y 3)
- Clasificador (capa 2) ahora recibe la libreta: "archivos recientes (el 1.º es el más nuevo) | pedido | hecho" + el mensaje nuevo, y puede contestar CREAR / EDITAR <archivo> / DUDA <a> <b> / OTRO. Se usa también para mensajes cortos que la lista de palabras no reconoce como seguimiento ("mejor en tres dimensiones") si hay archivos recientes (`PL.posible_seguimiento`). Sigue siendo 1 llamada mínima (12 tokens), con caché; `SOVNODE_CLASIF=0` la apaga. Costo real sin medir.
- Duda sin gastar llamada: `libreta.ambiguo` — si hay ≥2 archivos recientes (2 h) y el mensaje no nombra ninguno ni da pista de tipo (página/web → .html; juego/programa → .py), la UI muestra el panel "¿A cuál archivo te refieres?" (opciones = los archivos). Al elegir, se añade `[Archivo objetivo: x]` y el carril edita ESE archivo (marcador ya quitado del prompt). Si el orquestador lo detecta sin pasar por la UI, o el clasificador contesta DUDA, devuelve una pregunta en texto.
- Si el mensaje nombra un archivo reciente (`libreta.nombrado`), ese es el objetivo (antes se usaba siempre el más reciente: bug encontrado por la prueba).
- Contexto al carril de edición (pedido anterior + resumen) ya incluido desde 9.52 y también cuando el archivo lo decide el clasificador o el panel.
- Pruebas offline con modelo falso: `test_seguimiento.py` (18 comprobaciones, todas OK) + `test_proyecto.py` + `test_entendimiento.py` sin regresiones. NO probado con el modelo real ni el panel nuevo en la app real de Windows.
- Respaldos: .bak_pre_clasctx.

### 9.54 "Haz que la página de la sandía sea 3D" creó un archivo nuevo + 3D sin marco (10:28)
- Qué falló: el pedido no tenía verbo de edición reconocido ("haz que … sea"), así que no se reconoció como edición de `gelatina_sandia.html`; salió el panel de preguntas de juegos y el carril de proyecto creó `sandia_gelatina.py` (Ursina). La libreta no tenía nada porque `gelatina_sandia.html` se editó ANTES de existir la libreta.
- Arreglos: verbos de edición nuevos (`haz que`, `hazlo/hazla`, `convierte`, `transforma`, `pasa a`); afinidad de nombre por palabras del archivo (mario3d → "mario"); la UI no muestra el panel de "crear" si el pedido apunta a un archivo existente (`PL.candidatos_edicion` + `objetivo_edicion`).
- 3D sin marco: `VentanaJuego.abrir` lanza los programas Ursina en su propia ventana (sin marco SovNode) y el aviso lo dice. Probado solo offline/compilación; en Windows sin verificar.
- Límite: un pedido sin verbo de edición y sin nombre reconocible ("hazme la sandía en 3D") sigue pudiendo crear algo nuevo.
- Respaldos: .bak_pre_marco3d.

### 9.55 Prueba "página de sandía 3D" (10:33-10:36)
- Bien: "mejora la pagina de sandia gelatina, haz que el pedazo… sea 3D" → carril de edición sobre `gelatina_sandia.html`, 1 llamada, $0.0050, sin panel ni archivo nuevo; el HTML usa three.js y conserva los controles. El pedido de arreglar bugs fue por la ruta normal (3 herramientas, $0.0033).
- Vista previa de SovNode: salía la interfaz pero el canvas 3D en blanco (en el navegador sí se ve). Causa probable (sin confirmar): QtWebEngine bloquea por defecto que una página `file://` cargue scripts remotos (three.js por CDN). Arreglo: `VentanaVista` activa LocalContentCanAccessRemoteUrls + WebGL. Falta verificar en Windows.
- Hallazgo por lectura del código (NO ejecutado): la simulación sigue siendo 2D; el eje `y` simulado se dibuja como profundidad Z (`p.y*SCALE` → Z) y la gravedad empuja ese eje; la altura Y de la rebanada es constante. Eso explica "trabada al principio", "se mueve sola" y "sin libertad". El arreglo del turno de bugs (límite de velocidad, etc.) trata síntomas. Pendiente: reforzar la pista de 3D (simulación con x,y,z reales, gravedad en el eje vertical) y/o un chequeo.
- Además: la libreta (`.sovnode_libreta.json`) se reindexa en el RAG del workspace; pendiente excluir archivos ocultos.

### 9.56 Base 3D para páginas (reforzar instrucciones, 0 llamadas extra)
- `PL.PISTA_3D_WEB` (se añade al system prompt del carril de EDICION y del carril de proyecto web cuando el pedido es 3D real): un solo archivo con three.js r128 por cdnjs (sin OrbitControls/loaders: control propio); estado 3D real x,y,z (+px,py,pz si Verlet), gravedad SOLO en Y, suelo a altura fija, libertad en X/Z, prohibido reutilizar una simulación 2D dibujando su `y` como profundidad Z; si hay física: retícula 3D con resortes estructurales+cizalla, Verlet, límite de velocidad, suelo con fricción/rebote, límites amplios, empieza en reposo, sin fuerzas fantasma; malla que sigue a los puntos y forma acorde al sujeto (cuña ≠ losa); agarrar vs orbitar; luz+sombras, resize, rAF con dt ≤ 1/30; checklist mental y honestidad en el RESUMEN FINAL.
- Es una pista "de reglas técnicas" que no fija el diseño: el tema/estética sigue siendo flexible (DIRECCION DE ARTE).
- Revisión gratis `PL.revisar_3d_html` (antes de aceptar la edición; si falla, la 1 llamada de corrección recibe el problema exacto): usa THREE pero no carga three.js; usa clases que no existen en r128 (OrbitControls, GLTFLoader…) sin script; sin `renderer.render`; sin `requestAnimationFrame`; simulación con px,py pero sin pz (el fallo de la sandía).
- `es_pedido_3d` no cuenta "efecto 3D" de CSS (tarjetas, botones, hover, transform…).
- Pruebas offline: `test_3d.py` (todas OK) + las anteriores sin regresiones. NO medido con el modelo real: falta ver si la pista logra que la sandía quede en 3D real (A/B con tus ojos). Costo: ~600 tokens de entrada extra por turno 3D (estimado, sin medir).
- Respaldos: .bak_pre_3dbase.

### 9.57 Pedidos largos y con versión propia de three.js (ej. "Crocodile Jelly", ~4700 caracteres)
- Antes: más de 1500 caracteres → `es_pedido_grande` False → ruta normal (tope 900 tokens, cortes, rescate): lo más probable era un archivo cortado o roto. Ahora el tope es `SOVNODE_LANE_MAXCHARS` (9000 por defecto), y el vocabulario incluye inglés (three.js, webgl, simulation, single-file, interactive).
- Conflicto corregido: la base 3D obligaba a three.js r128 por cdnjs; si el usuario fija versión/módulos (import map, ES module, r170…), `PISTA_3D_PROPIA` respeta su especificación y `revisar_3d_html` acepta import map/import ES y no aplica las reglas de r128.
- Honestidad: esa especificación (SDF, surface nets, XPBD en tetraedros, shaders propios, UI completa) es del tamaño de lo que hizo Opus en 15 min por $3.08; con Haiku y tope de ~16000 tokens de salida lo esperable es una versión reducida. NO medido: no se ejecutó con el modelo real.
- Respaldos: .bak_pre_larga.

### 9.58 Prueba Crocodile Jelly (28-nov)
- Resultado: el prompt NO entro al carril (log: "sale: no es pedido grande"); fue por la via normal (LeanSingle, 1 llamada, $0.0081 vs $3.08 de Opus segun el tweet). Por eso la base 3D no se aplico.
- Causa probable (NO verificada con el texto completo, que no quedo en los logs): el prompt era muy largo y el limite era 9000 caracteres, o la app abierta tenia codigo anterior. Con las reglas actuales, el principio y el final del prompt SI pasan la compuerta.
- Cambio: SOVNODE_LANE_MAXCHARS por defecto 9000 -> 24000 (backup project_lane.py.bak_pre_cap). Los 4 tests offline pasan.
- Calidad vista en el HTML (leido, no ejecutado): faltan indices de triangulos (setIndex) en las mallas blandas, la "fisica" es una interpolacion simple, escalas absurdas (235 kg), patas/dientes/ojos no siguen al cuerpo. La interfaz si coincide con lo pedido.
- Pendiente: reintentar con el carril (reiniciar SovNode), y considerar un chequeo gratis de setIndex en revisar_3d_html.

### 9.59 Caja de texto crece mas
- PromptTextEdit: el tope de altura pasaba de 150 px fijos a ~45% de la ventana (150-420 px). Backup sovnode_qt.py.bak_pre_cajagrande. Solo comprobada la sintaxis; falta verla en la app real.

### 9.60 Panel de preguntas en prompts largos
- Bug: el panel "What kind of page? 1/4" salia incluso con un prompt larguisimo y ya detallado. Ahora aclaraciones.tipo_pedido no pregunta si el texto pasa de 600 caracteres (SOVNODE_ACLAR_MAXCHARS). Backup aclaraciones.py.bak_pre_largo. Probado offline; falta verlo en la app.

### 9.61 Crocodile en el carril: respuesta cortada (28-nov 11:04)
- Ahora SI entro al carril (CARRIL UNICO, $0.0083), pero salieron 16000 tokens = el tope exacto (fin: max_tokens). El HTML quedo cortado, nunca cerro su bloque de codigo, y solo se guardo un "crocodile_jelly.py" marcador de 3 lineas que el modelo anadio por su cuenta.
- Cambios (backup orchestrator.py.bak_pre_truncado): (1) tope para paginas web: 16000 -> 32000 (SOVNODE_PROJECT_MAXTOK_WEB); (2) si el ultimo bloque ``` no se cierra, el carril sale y usa el camino normal en vez de guardar basura; (3) en pedidos web se descartan .py de menos de 800 caracteres cuando hay un .html. Los 4 tests offline pasan; falta probar con el modelo real.
- Dato: por el camino normal el mismo pedido gasto ~14k tokens de salida y si termino, asi que 32000 deberia alcanzar. No verificado.

### 9.62 Crocodile 11:09 (carril, 1 llamada, $0.0081) y hallazgo
- Resultado visible (captura): cocodrilo verde conectado, ojos, dientes, boca abierta, interfaz completa, vista previa funciona (three.js por CDN cargo). Mucho mejor que el intento anterior.
- Leyendo el codigo (no ejecutado): la simulacion XPBD es de adorno (nodes/shapeMatch no mueven la malla que se dibuja; Firmness/Damping no cambian nada visible); no hay arrastre con puntero ni rueda aunque el resumen dice que si; los peces no chocan con el cuerpo; ojos flotan sobre la cabeza.
- Hallazgo: el pedido NO se detecto como "web" (no decia html), asi que el carril uso el prompt de Python, el tope 16000 (mi subida a 32000 no se aplico) y no la base 3D. Termino por poco (15837/16000).
- Cambios: es_pedido_web ahora detecta three.js/webgl/import map/single-file/canvas (backup project_lane.py.bak_pre_webre); si es 3D se quita la regla "sin CDN" del prompt web (backup orchestrator.py.bak_pre_webre). Tests offline pasan. Sin probar con el modelo real.
- Pendiente: regla de resumen honesto (solo lo que el codigo hace de verdad, marcar lo simplificado).

### 9.63 Sin tope duro: continuar si se corta
- Pedido de Stephen: que no haya un limite que arruine el resultado; que pueda gastar mas si hace falta.
- Cambios (backup orchestrator.py.bak_pre_continuar): tope web 32000 -> 48000 (solo se factura lo generado); si la respuesta se corta (bloque ``` sin cerrar) el carril pide continuar desde el ultimo caracter, hasta 3 veces (SOVNODE_PROJECT_CONTINUAR), y une las partes. Si aun asi no cierra, usa el camino normal.
- Tests offline existentes pasan; el camino de continuacion NO esta probado ni con modelo falso ni real.

### 9.64 Regla de resumen honesto
- Se anadio a SYSTEM_WEB_ES/EN una regla: el resumen final solo describe lo que el codigo hace de verdad; aproximaciones o controles sin efecto visible se dicen como tales. Backup project_lane.py.bak_pre_honesto. Costo: 0 llamadas extra (unas lineas mas de prompt). Efecto real con el modelo: NO medido; un prompt no garantiza obediencia.
- No se aplico a los prompts de Python (juegos); falta decidir si hace falta.

### 9.65 Prueba Octopus Jelly (28-nov 11:18) + revision 3D gratis en el carril de creacion
- Log (verificado): entro al carril, 1 llamada, $0.0087, 60 s, 16889 tokens = 35% del tope (48000 aplicado, no hizo falta continuar). El resumen salio honesto: dijo que no hay refraccion, que los ojos/camaron son simples y que no lo ejecuto.
- Captura + codigo: arrastre y rueda SI estan implementados y los nodos SI mueven la malla (mejor que el cocodrilo); masa 37 kg razonable. Pero visualmente peor: mitad superior NEGRA (scene.background = null con alpha false), ojos flotando sueltos (posicion fija), tentaculos como rayos rectos casi sin deformar (resortes muy debiles: k*dt*dt), un tentaculo "enrollado" casi no se nota, esfera crema opaca tapa la gelatina, botones cortados abajo.
- Cambios (backups *.bak_pre_rev3d, tests *.bak_pre_fondo): revisar_3d_html avisa si no hay fondo de escena; el carril de creacion ahora SI corre revisar_3d_html sobre los .html y usa la llamada de correccion existente. Tests actualizados (las paginas de muestra ahora definen fondo). Pasan offline; falta probar con el modelo real.

### 9.66 Pulpo: "mejora el diseno" no cambio nada + zoom del chat
- Pulpo (captura 11:28): se ve la mitad superior ya clara (la revision de fondo funciono) pero el cuerpo sigue mal: nucleo crema flotando sobre la cupula, un tentaculo suelto en el aire, rayos planos, masa 396 kg. Causa en el codigo (leido, no ejecutado): la correccion de resortes usa k*dt*dt*0.02 (~2e-5), o sea los resortes casi no existen; el nucleo y los ojos se colocan en posicion fija.
- La edicion "mejora el diseno" (vaga) solo hizo 2 ediciones cosmeticas (luz de borde y brillo): el carril de edicion es conservador y el pedido no decia QUE estaba mal. Con lista concreta de defectos deberia ir mejor (no medido).
- Zoom del chat con Ctrl + rueda (backups ui.py.bak_pre_zoom, sovnode_qt.py.bak_pre_zoom): valor compartido ui.CHAT_ZOOM (0.7-2.0, pasos de 0.1, se guarda en ~/.sovnode_zoom); afecta texto del asistente (17px base) y los demas globos (14px base). Solo comprobada la sintaxis y el calculo; NO probado con la ventana real.

### 9.67 Edicion en ingles no entraba al carril (28-nov 11:32)
- Log (verificado): "sale: no es pedido grande" y NO "carril de EDICION": el pedido "Fix these problems in octopus-jelly.html..." fue al camino normal, que hizo 2 ediciones minimas (TARGET_MASS_KG=3.6, dos resortes) y dijo que solo habia leido las lineas 1-400. Tambien salio otra vez el panel "What kind of page?" porque la UI usa la misma funcion y no reconocio el pedido como edicion.
- Causa: _EDIT_VERBO_RE solo tenia verbos en espanol (mejora, cambia...), nada en ingles (fix, improve, change, make...); ademas "fix/arregla" mandaba todo al camino normal aunque nombrara el archivo.
- Cambios (backups project_lane.py.bak_pre_engverbos, orchestrator.py.bak_pre_editcap): verbos en ingles; si el pedido nombra un archivo existente y trae una lista larga de cambios (>=15 palabras, sin traceback) va al carril de edicion aunque diga "fix/arregla"; el carril de edicion usa tope 48000 para .html o archivos >20000 caracteres (antes 16000, insuficiente para reescribir 41 KB).
- Prueba offline: el pedido del pulpo ahora resuelve a octopus-jelly.html; "explain how octopus-jelly.html works" y "arregla el error ... traceback" siguen sin entrar. Tests pasan; sin probar con el modelo real. Nota: el test de entendimiento mostro 1 caso que ya fallaba antes (sandia con fisicas, 35/36), no es nuevo.

### 9.68 Revision de EJECUCION (paso 1 del plan "ojos")
- Hallazgo (verificado cargando octopus-jelly.html en un navegador del entorno con three.js local): ReferenceError: NODE_RADIUS_TENT is not defined -> pagina en blanco. El log decia "post-edicion limpia" porque ninguna revision ejecutaba el JS.
- Nuevo src/core/revisor_pagina.py: abre el .html escondido con QtWebEngine en un proceso aparte, espera 4 s y devuelve por stdout un JSON con errores de consola (ok=null si no se pudo revisar: sin QtWebEngine/WebGL/internet; nunca cuenta como error de la pagina). Tambien acepta --captura x.png (preparado para el paso 2, sin usar todavia).
- Orchestrator._revisar_ejecucion (proceso aparte, 45 s max, SOVNODE_RUNTIME_CHECK=0 lo apaga, desactivado en el .exe empaquetado): usada en el carril de EDICION y de CREACION para .html. Si falla -> la llamada de correccion existente recibe el error. Si sigue fallando y el original corria limpio -> se rechaza y queda el original; si el original tambien fallaba -> se acepta (no lo empeora).
- Tests offline (revisor falso): 6 casos nuevos en test_3d.py, todos pasan; durante la prueba salio un NameError real (PL no importado en el metodo) y ya esta corregido.
- NO verificado: el revisor real con QtWebEngine en Windows (aqui falta libEGL). Prueba manual: `python src\core\revisor_pagina.py workspace\octopus-jelly.html` (con el .venv de SovNode) debe imprimir una linea JSON; con la pagina rota deberia listar el ReferenceError. Si imprime ok=null con "sin WebGL", el offscreen no dio WebGL y hay que ajustar banderas.

### 9.69 Primer uso real del revisor (28-nov 11:45) y falso positivo
- El revisor SI corrio en Windows (primera verificacion real), pero en modo offscreen Chromium no tuvo WebGL: la pagina lanzo su propio "Uncaught Error: WebGL2 not available" y eso se conto como error de la pagina -> 1 llamada de correccion innecesaria ($0.0104 de los $0.0235 del turno). Fue un fallo MIO del revisor, no del modelo.
- Arreglo (backup revisor_pagina.py.bak_pre_webgl): el revisor comprueba WebGL2 por su cuenta y si no hay devuelve ok=null (no se culpa a la pagina); "not available" anadido a la deteccion; ya no usa la plataforma offscreen sino una ventana real con WA_DontShowOnScreen, para que tenga GPU (SOVNODE_REVISOR_OFFSCREEN=1 vuelve al modo viejo). NO verificado en Windows todavia.
- Selector "Medio - funciones completas": es un presupuesto en centavos por turno (1/2/4/8) que usa el camino normal; los carriles NO lo leen (tope fijo 48000, thinking apagado), asi que no cambia ni la calidad ni el gasto del carril (segun lectura del codigo). El "$0.02/turn" en rojo es porque el turno paso de 2 centavos.
- Pulpo: el cuerpo ya se sostiene; defectos visibles: el manto es una media esfera abierta por debajo ("destapada") y flota muy por encima de los tentaculos; poca resolucion (14 segmentos, tubos de 8 lados).

### 9.70 Edicion por PARCHES (SEARCH/REPLACE)
- Problema medido: cada edicion del pulpo reescribia el archivo entero (~21.000 tokens de salida, ~$0.013 por llamada) para cambiar pocas cosas, y cualquier descuido rompia partes que funcionaban (paso con NODE_RADIUS_TENT).
- Ahora (backups project_lane.py.bak_pre_parches, orchestrator.py.bak_pre_parches): en el carril de edicion, si el archivo pasa de 6000 caracteres (SOVNODE_EDIT_PARCHES_MIN), el modelo responde solo con bloques SEARCH/REPLACE y Python los aplica (coincidencia exacta o ignorando espacios al final de linea; el SEARCH debe ser unico).
  - Bloques que no coinciden: 1 llamada corta pidiendo SOLO esos bloques.
  - Revision (Python + 3D + ejecucion) igual que antes; si falla: 1 llamada corta de correccion, tambien con parches.
  - Si el modelo no usa el formato o no se pueden aplicar todos: se usa el modo de antes (archivo completo).
  - Archivos chicos (< 6000): modo archivo completo (barato igual). SOVNODE_EDIT_PARCHES=0 apaga todo esto.
- Tests: nuevo test_parches.py (11 comprobaciones, incluye aplicar un parche al pulpo real) + los 4 de antes: todos pasan.
- Estimacion NO medida: salida de ~1.000-3.000 tokens por edicion en vez de ~21.000 (aprox. $0.002-0.004 en vez de $0.013). Falta medir con el modelo real si Haiku copia bien los SEARCH.
- Pendiente acordado: convertir el selector de esfuerzo (techo en centavos) en niveles de calidad Rapida/Normal/Alta sin cortes.

### 9.71 (28-nov) Zoom del texto de la IA + OJOS (el modelo mira la pagina que construyo)
- Zoom: el estilo propio de cada QTextBrowser le ganaba al de la aplicacion, asi que Ctrl+rueda solo movia TUS mensajes. Ahora `_estilo_texto_chat` aplica el tamano directo a todos (tuyos, de la IA, errores), tambien a los nuevos. Probado solo en sintaxis; falta verlo en la ventana.
- Parches medidos (1 corrida real): octopus-jelly.html, 7 parches en 1 llamada, $0.0034 (antes ~$0.013 reescribiendo). Se confirmo en el archivo que el cambio SI se aplico; la vista previa mostraba una version vieja.
- Fallo del "si": un "si" sin archivo nombrado no entra al carril de edicion; Haiku leyo el archivo 3 veces, no escribio y dijo "no hice ningun cambio" (falso). SIN ARREGLAR.
- OJOS: `revisor_pagina.py --captura x.png` fotografia el canvas (recorta, reduce a 900 px, descarta imagenes en blanco: `captura_ok`). `Orchestrator._ojos`: UNA llamada extra con la imagen + el archivo; el modelo responde OK o parches visuales (SOVNODE_OJOS=0 apaga; SOVNODE_OJOS_VUELTAS=1, max 2; solo modelos claude*). Se aplica en edicion y en creacion de paginas 3D/web. La correccion pasa por la misma revision (Python, 3D, ejecucion) y se rechaza si empeora.
- Tests: test_ojos.py (12 checks, modelo y captura simulados) + los otros 4 siguen OK. NO verificado: que la captura salga bien en Windows y que Haiku critique bien lo visual.

### 9.72 (28-nov) OJOS en el mismo hilo
- La llamada "Ojos" ya no es una conversacion nueva: `_claude_messages_con_hilo` antepone [pedido+archivo anterior -> lo que el modelo respondio] y luego un mensaje corto con la captura. Usa el MISMO system de la llamada anterior para que el prefijo (system + archivo) se lea de la cache a 0.1x. El formato de parches va en el mensaje si el system previo no lo trae.
- Solo cuando la llamada previa fue unica (sin correcciones/continuaciones) y en la 1a vuelta; si no, cae al modo anterior (prompt completo). SOVNODE_OJOS_HILO=0 lo apaga. Etiqueta en el log: "Ojos+hilo".
- Tests: test_ojos.py 19 checks OK (mensajes, cache_control, un solo uso). NO medido: el ahorro real de cache ni la calidad; mirar en el log la linea [MEDIDA] Ojos+hilo ("de cache" vs "escritos").

### 9.73 (28-nov) Pedido de CREAR caia en el carril de EDICION
- Prompt "Create a single-file HTML page, index.html style, called Seahorse Jelly..." edito octopus-jelly.html (9 parches, $0.0040): solo renombro titulos y lecturas; el modelo mismo admitio que seguia siendo el pulpo. Causa: `objetivo_edicion` contaba "index.html" (que no existe) como archivo nombrado, y "Jelly" en el nombre elegia octopus-jelly.html. Arreglo: un pedido de crear (crea/create/build/generate/make a/write a) solo es edicion si nombra un archivo que YA existe.
- Se restauro octopus-jelly.html desde la copia de seguridad (version de las 13:25); la version fallida quedo en .sovnode_backups/octopus-jelly.html.seahorse_fallido.bak.
- OJOS no corrio en ese turno y no dejo rastro: causa sin confirmar. Se agregaron trazas en cada salida de `_ojos` (logs/proyecto_carril.txt: "ojos: ...") y el control de modelo ahora acepta el backend de nube Anthropic aunque el nombre del modelo no empiece por "claude".

### 9.74 (28-nov) El caballito se creo por el camino NORMAL (sin carril, sin ojos)
- Log: "sale: no es pedido grande" -> LeanSingle con write_file, 1 llamada, $0.0040, resumen "Done." sin explicacion. Causa: `_NOCREAR_RE` tenia `explic\w*` (para "explicame") y atrapaba "explicitly" del prompt en ingles. Probable causa tambien del Cocodrilo que salto el carril.
- Arreglo: `explic(?:a\w*|ar\w*|o|acion\w*)`, y en pedidos de mas de 300 caracteres el veto "no crear" solo mira los primeros 200 (en una especificacion larga aparecen "cuando", "como funciona" describiendo la app).
- Resultado visual del caballito (camino normal): anillos sueltos que se separan al arrastrar, cola espiral escondida bajo la mesa, hocico apuntando hacia arriba como cuerno, ojo y crestas metidos dentro del cuerpo, aleta = cono, cuerpo casi recto, lecturas fijas (15.0 cm / 4.2 g) que no se calculan.

### 9.75 (28-nov) Filtros de pedidos bilingues (espanol = ingles)
- project_lane.py: cada lista de palabras que reconocia algo en espanol ahora tiene su equivalente en ingles: preguntas/explicaciones (_NOCREAR_RE: explain, what is, how does, how do I, why, tell me, translate...), crear (design, develop, craft, code/program me), crear debil (i'd like, set up, put together...), editar (repair, improve, update, tweak...), seguimiento (ok, now, make it, change it...), objeto nuevo (a/an/another/new game/page/app...), fallos (broken, crash, not working...), web/programa (page, site, game, application...), y palabras de juego/app (game, calculator, animation, physics...). Tambien el vocabulario del corrector de faltas.
- Saludos y gracias (hola/hi/thanks...) separados en _SALUDO_RE: ya no frenan "hola, crea un juego", pero un mensaje de charla sigue sin ir al clasificador (no gasta).
- "otra/nueva pagina" / "another/new page" sin nombrar un archivo existente = crear, nunca editar.
- En pedidos largos los vetos de "pregunta" y "editar" solo miran los primeros 200 caracteres.
- test_bilingue.py (31 casos) + los otros 5 tests OK; test_entendimiento 35/36 (el mismo caso de siempre).

### 9.76 (28-nov) Primer caballito por el carril completo + lista del pedido en los ojos
- Medido (1 corrida): carril de creacion -> error real al ejecutar ("Cannot access 'time' before initialization") detectado por el revisor -> 1 correccion -> OJOS (sin hilo, porque hubo correccion) corrigio la aleta. 3 llamadas, $0.0112 (creacion $0.0058, correccion $0.0039, ojos $0.0015). Resultado: cuerpo continuo con S y cola en espiral visible; faltan hocico (no existe en el codigo), cabeza de caballo, aleta sigue siendo cono, crestas solo como ondulacion, emoji del titulo sale como cuadro.
- Los ojos solo corrigieron 1 cosa y no vieron que faltaba el hocico. Arreglo: el mensaje de los ojos pide PRIMERO una 'LISTA:' de cada parte exigida por el pedido marcada si/no en la captura (las "no" son defectos; una parte que falta se agrega). El log muestra la lista: "[OJOS] lista del pedido vista en la captura: ...". ojos_dice_ok acepta OK en su propia linea.
- Al cerrar la vista previa de una pagina decia "cerraste el juego": ahora dice "cerraste la vista previa".

### 9.77 (28-nov) PLAN DE CALIDAD antes de construir
- Idea de Stephen: que el modelo, segun el pedido, escriba primero la lista de calidad que el resultado tiene que pasar.
- SYSTEM_WEB_ES/EN (crear pagina): justo despues del PLAN, una linea 'CALIDAD:'/'QUALITY:' con 6-10 criterios comprobables MIRANDO el resultado (partes visibles, proporciones, posiciones, colores, comportamientos); construir cumpliendolos y en el RESUMEN decir cuales no se lograron. SYSTEM_EDIT y SYSTEM_PARCHE: 3-8 criterios del cambio pedido. Misma llamada: cero llamadas extra.
- Python la extrae (`extraer_calidad`), la muestra en el log ("[CALIDAD] lista que debe cumplir: ...") y se la pasa a los OJOS, que la usan EXACTA como su LISTA si/no contra la captura (con y sin hilo).
- Pendiente: los programas Python (ursina/pygame) no tienen la linea CALIDAD todavia (no hay ojos para ellos).
- test_ojos 25 checks OK + los demas OK. Sin medir con el modelo real.

### 9.78 (28-nov) Caballito con CALIDAD + ojos; nombres; doble mirada; interfaz
- Medido (1 corrida): carril -> lista CALIDAD de 11 puntos -> ojos (modo hilo) marcaron 4 "no" (cuerpo recto, cola disco, hocico hacia arriba, aleta) y aplicaron parches que pasaron la revision. PERO en las capturas de Stephen el resultado sigue recto y con el hocico hacia arriba: los parches no lograron lo que decian y la nota afirmaba "corregí". Al arrastrar, la cabeza se separa del cuerpo.
- Ojos ahora miran 2 veces por defecto (SOVNODE_OJOS_VUELTAS=2, max 3): corregir y VOLVER A MIRAR. Nota honesta: "corregí X y al volver a mirar no vi defectos" / "al volver a mirar todavía vi: Y" / "no volví a mirar, no está verificado".
- Dato: `active_model` en el carril es el modelo LOCAL configurado (huihui_ai/qwen2.5...) aunque la llamada vaya a Claude por la nube; por eso el control de "solo Claude" de los ojos fallaba antes.
- Nombres: el modelo llamo al archivo index.html (por "index.html style") y piso el index.html anterior. `nombres_propios`: proyecto de 1 archivo con nombre generico (index/main/app/page...) toma el titulo del pedido ("called X", "llamado X" -> x_y.html) y NUNCA pisa un archivo existente (_2, _3...).
- Interfaz: quitado el tooltip con la hora ("15:31") sobre la respuesta del asistente; el desplegable "Synthesizing response... ▸" ahora se abre durante la generacion aunque no haya pasos y explica que los pasos aparecen al terminar cada llamada. (Los pasos del carril llegan todos juntos al final: pendiente de mostrar en vivo.)
- Workspace: octopus-jelly.html, seahorse_jelly.html y los .py ya no estan en workspace (los borro Stephen? sin confirmar); la ultima version buena del pulpo esta en .sovnode_backups/octopus-jelly.html.20261128_151038.bak.

### 9.79 (28-nov) Plan A: GUIA DE MODELADO DE FORMAS
- project_lane.GUIA_MODELADO (~600 tokens) se agrega a la base 3D (PISTA_3D_WEB/PROPIA) en creacion y edicion de paginas 3D. 0 llamadas extra. SOVNODE_GUIA_MODELADO=0 la apaga.
- Ensena: partes con tamano/orientacion relativos en el PLAN (de ahi sale la lista CALIDAD); una funcion por parte y jerarquia THREE.Group (cada parte hija de la que la sostiene, pivote en la union: nada flota ni se separa); formas organicas con TubeGeometry sobre CatmullRomCurve3, esferas deformadas/LatheGeometry, aletas con ShapeGeometry/ExtrudeGeometry (no conos), ojos apenas hundidos del lado de la camara; "adelante" = eje frontal del padre; curvas comprobadas con numeros (alto/ancho, amplitud, apoyo en el suelo); fisica sobre un ESQUELETO y partes recolocadas desde el, nunca resortes sueltos por pieza; encuadre; repaso final contra CALIDAD.
- Generica (no especifica del caballito) para no sobreajustar a un solo prompt. Sin medir: falta la corrida real.

### 9.80 (28-nov) Plan E: pasos EN VIVO en el desplegable
- Causa: `run_turn` guardaba cada linea de log en `log_buffer` y solo la soltaba en el siguiente `yield` del generador; el carril (una llamada de 30-60 s + correccion + ojos) no hace yield, asi que todo llegaba junto al final.
- Arreglo: `log_cb` manda la linea directo a `self._live_log_sink` si existe; `StreamTurnWorker.run` lo pone (emite la senal log_message, segura entre hilos) y lo quita en `finally`. SOVNODE_LOG_VIVO=0 vuelve al modo anterior.
- Lineas nuevas para que se vea el avance: "[PROYECTO] escribiendo el proyecto en una sola llamada..." al entrar al carril y "[OJOS] abriendo la pagina escondida, sacando una captura...".
- `_step_from_log` traduce ahora [PROYECTO] (error al ejecutar, correccion, nombre del archivo), [CALIDAD] (lista), [OJOS] (lo que miro, lo que corrigio) y [EDICION] (parches / reescrito) a pasos cortos del desplegable.
- Probado: sintaxis y la traduccion de lineas (offline). NO probado en la ventana real (aqui no hay Qt).

### 9.81 (28-nov) Caballito con guia A + pasos en vivo; SILUETA PRIMERO; paneles
- Medido (1 corrida, $0.0096, 3 llamadas): los pasos EN VIVO funcionaron (lineas con horas distintas: 15:49:35 escribiendo, 15:50:13 llamada, 15:50:17 calidad, 15:50:28 ojos...). Guia A seguida en parte (jerarquia, esqueleto, ShapeGeometry para la aleta), pero el resultado es una "bota" verde oscura: no se reconoce. Ojos 1a mirada: 1 si de 12; corrigio; 2a mirada: 5 si. Causas en el codigo: la curva en S esta en el eje Z (la camara mira a lo largo de Z: la S no se ve), transmission 0.55 + attenuation oscurecen el color, cabeza = bulto del mismo tubo.
- Guia de modelado ampliada (~920 tokens): 0) RECONOCIBLE: linea 'RASGOS:' en el PLAN y primer punto de CALIDAD "se reconoce como <sujeto> a primera vista"; 0b) SILUETA PRIMERO: contorno de perfil como THREE.Shape (30-80 puntos en X-Y) + ExtrudeGeometry redondeada (o tubo con curva en X-Y); 0c) CAMARA Y PLANO: lo que define la forma va en X-Y; 0d) COLOR: transmission <= 0.3.
- Ojos (plan B en chiquito): primer punto de la LISTA siempre "se reconoce como lo pedido"; si es no, reemplazar la funcion de la forma ENTERA (no parches chicos) por una silueta de perfil.
- Paneles: "Probar ahora" sin la flechita ▶; panel de "probar" y panel de preguntas con el mismo ancho que la columna de mensajes (`_igualar_ancho_chat`).

### 9.82 (28-nov) CAJA DE HERRAMIENTAS S3D + MEDIDAS GRATIS
- src/core/sovnode3d.js (~19 KB, probado renderizando en Chromium real con three 0.160/0.170): S3D.escena (luces, sombras, mesa con cara en y=0, resize, loop), material (gelatina sin oscurecer, plastico, mate, metal, vidrio, brillo), suavizar, cuerpoDePerfil (silueta 2D en X-Y -> volumen redondeado), tubo (radio fijo o funcion, puntas cerradas), esfera, ojo (blanco+iris+pupila+brillo, mira a +Z), aleta, espiral, pegar, apoyar, encuadrar, gelatina (campo de deformacion en coordenadas del mundo: tiembla, arrastre, inflado con la rueda, base anclada; NADA se separa) y medir.
- project_lane: PISTA_3D_S3D (import map three@0.160.0 + modulo) + API_S3D (lista de funciones, ~600 tokens) reemplazan a la base r128 en paginas 3D (salvo que el usuario pida r128/three.min.js; SOVNODE_S3D=0 la apaga). `inyectar_s3d`: si la pagina usa S3D.* inserta la libreria tras `import * as THREE` (agrega import map / import si faltan; no duplica). Se aplica en revisar_3d_html, en el revisor de ejecucion, en los ojos y al escribir el archivo (creacion y edicion).
- MEDIDAS: S3D.medir -> alto/ancho, % del cuadro, cortado, piezas y piezas sueltas, punto mas bajo vs mesa, color medio visible. El revisor las devuelve ("medidas") y `texto_medidas` las pone en la llamada de OJOS con los defectos obvios ya marcados (SUELTAS, CORTADO, FLOTA, HUNDIDO, DEMASIADO CHICO). 0 llamadas extra.
- test_s3d.py (12 checks) + los demas OK. Render real de la pagina que produce inyectar_s3d: sin errores y medidas correctas (alto/ancho 1.48, 0 sueltas, color #49909f). NO probado: que Haiku use bien la caja; las medidas dentro del revisor de Windows (QtWebEngine).

### 9.83 (29-nov) Haiku NO uso la caja S3D
- Corrida real (79 s, ~$0.01): el codigo no tiene ni un "S3D.": Haiku escribio todo a mano y mezclo tres cuerpos encimados (silueta extruida + tubo + 14 toros) mas una esfera de cabeza con un palito naranja de hocico. Escribio RASGOS y CALIDAD bien (la guia si la leyo). Ojos: 1a mirada "no se reconoce"; 2 rondas de parches, la 2a sin verificar. Sin S3D no hubo medidas (no existe __S3D).
- Causa probable: el prompt del usuario dice "No other libraries" y el modelo obedecio al usuario por encima del system. Arreglo: API_S3D aclara que S3D NO es libreria externa ni CDN (es codigo local pegado en el mismo archivo, cuenta como suyo) y la hace OBLIGATORIA (escena, cuerpoDePerfil, ojo, gelatina).
- El resumen decia "Open index.html" tras renombrar a seahorse_jelly.html: ahora se corrige el nombre en el plan y en el resumen.
- Pendiente si sigue sin usarla: marcarlo como problema en revisar_3d_html (usaria la llamada de correccion que ya existe solo cuando lo ignore).

### 9.84 (29-nov) Haiku ignoro S3D por 2a vez -> PLANTILLA + exigencia
- Corrida 20:02 ($0.0114, 91 s): otra vez 0 usos de S3D aunque el prompt decia "OBLIGATORIO". Resultado: tubo-columna doblado con cabeza esfera, hocico cilindro y 5 toros naranjas sueltos. Ojos: "no se reconoce"; la 2a correccion de ojos rompio la pagina (Identifier 'restSpinePoint' already declared) y se descarto (la red de seguridad funciono).
- Arreglo 1 (0 llamadas): API_S3D trae una PLANTILLA OBLIGATORIA de codigo (escena -> perfil -> cuerpoDePerfil -> ojo/pegar -> apoyar/encuadrar -> gelatina -> loop) para que Haiku la complete: un modelo chico sigue mejor un ejemplo que una regla (~900 tokens con la API).
- Arreglo 2 (solo si la ignora): `falta_s3d` marca "no usa la caja S3D" como problema en el carril de CREACION; la llamada de correccion que ya existe rehace el script con la plantilla. En edicion no se exige (paginas viejas sin S3D).
- test_s3d 14 checks OK + los demas OK.

### 9.85 (29-nov) Pagina en blanco: S3D declarada dos veces
- Corrida 20:06 ($0.0114): la 1a version ignoro S3D -> falta_s3d pidio correccion -> la correccion ESCRIBIO SU PROPIA copia de S3D (const S3D = ...) usando la plantilla -> SovNode inserto la real encima -> "Identifier 'S3D' has already been declared" -> pagina en blanco. El revisor lo vio, pero el carril acepto la correccion porque tenia igual numero de problemas (1 vs 1), y sin ojos.
- Arreglos: (1) inyectar_s3d no inserta si el modelo declaro su propia S3D; (2) falta_s3d tambien marca "declaraste tu propia S3D: borrala, YA EXISTE"; prompt: "NO la declares (nada de const S3D =)"; (3) `graves()`: el aviso de S3D es BLANDO; una correccion con mas problemas GRAVES (error al ejecutar) que la version anterior se DESCARTA ("la correccion rompia la pagina; se conserva la anterior"); (4) la revision al ejecutar corre aunque falte S3D, y los ojos corren si no hay problemas graves.
- Se arreglo a mano el archivo de Stephen (se quito la copia real; queda la del modelo; respaldo en .sovnode_backups/seahorse_jelly.html.doble_s3d.bak). Render real: corre sin errores y la SILUETA DE PERFIL ya se reconoce como caballito (cabeza con hocico, panza, cola enrollada): el enfoque "silueta primero" funciona aunque sea con la copia del modelo.
- test_s3d 16 checks + los demas OK.

### 9.86 (29-nov) Corrida 20:12: la caja funciona; el cuello de botella es el contorno
- Corrida 20:12 ($0.0137, 5 llamadas): creacion $0.0051, correccion $0.0019 (esta SI uso S3D), 2 miradas de ojos $0.0032/$0.0024, Verify $0.0011.
- Medido: 21 piezas, 0 sueltas, punto mas bajo y=0 (apoyado en la mesa), color #568c92. Pasos en vivo y medidas exactas aparecieron en el desplegable.
- Falla: el `perfil` es una lista de 26 puntos [x,y] y Haiku dibujo un frijol/bolo casi simetrico (sin cabeza inclinada, cuello ni panza). Los ojos lo vieron ("parece frijol") pero corregir coordenadas a ciegas no les sale.
- Falla menor: `S3D.gelatina` llamada con `rigidez: 0.6` (normal ~30-80), asi el cuerpo casi no vuelve a su forma.
- PROPUESTA (pendiente de que Stephen confirme): `S3D.siluetaPorPartes(...)`: el modelo da piezas simples (ovalo cabeza inclinado, tubo hocico, tubo cuello, ovalo panza, espiral cola) con posicion/tamano/angulo y la caja las funde en UN contorno suave con volumen. Corregir = cambiar un numero, no 26 coordenadas. Tambien: rangos claros y limites (clamp) para rigidez (~30-80) y amortiguacion (~4-8). Sin llamadas extra.
- Pendientes asociados: "si/dale" tras una propuesta no reutiliza el pedido de edicion pendiente; verificar en ventana real zoom del chat, crecimiento de la caja y paneles; estructura de correccion (reemplazar la funcion de forma entera) por medir.

### 9.87 (29-nov) Silueta por partes (S3D.siluetaPorPartes) + comparacion con otros modelos
- Prueba de techo (mismo prompt del caballito, UNA pasada, sin revisar, renderizado en Chromium de la nube): Haiku suelto = columna oscura inclinada, no se reconoce; Sonnet suelto = caballito reconocible (hocico, cuello, panza con crestas, cola en espiral, degradado azul/coral); Opus suelto = pagina rota por un error de sintaxis (-x**2 sin parentesis). Una sola generacion por modelo: orientativo, NO estadistico.
- Nota de costos: los ejemplos de Twitter (tanque/medusa-tiburon) muestran $7-$15 por pieza; igualarlos "por centavos" no esta demostrado. Plan: escalera de costo con 3 animales x 3 repeticiones.
- NUEVO `S3D.siluetaPorPartes(partes, {fusion, grosor, detalle, material|color})` en `src/core/sovnode3d.js`: piezas `{ovalo:[x,y], radios:[rx,ry], angulo}` y `{tubo:[[x,y],...], radio, radioFin}` se funden (union suave sobre un campo de distancias + marching squares) en UN contorno que se extruye con `cuerpoDePerfil`. Corregir = cambiar un numero de una pieza.
- Prueba renderizada (aqui, sin modelo): caballito armado a mano con 6 piezas + espiral -> se lee como caballito (cabeza con hocico, cuello, panza, cola enrollada). Dos ajustes necesarios: espiral con separacion entre vueltas (si se juntan se rellena) y tubos finos.
- `S3D.gelatina`: rigidez limitada a 20-120 y amortiguacion a 3-10 (Haiku uso rigidez 0.6).
- `project_lane.py`: API_S3D explica siluetaPorPartes (con ejemplo de pez) y rangos; la PLANTILLA OBLIGATORIA ahora usa partes (cuerpoDePerfil queda para objetos rigidos); `falta_s3d` acepta siluetaPorPartes. Respaldos `.bak_pre_partes`.
- Tests: test_s3d 19 checks + test_3d/ojos/bilingue/parches/proyecto/seguimiento OK. NO verificado: que Haiku use bien las partes en una corrida real (falta probar).
- Pendientes: corrida real de Haiku con partes (3 animales x 3 repeticiones); arreglar resumen final ("sin problemas" aunque los ojos dijeron "no se reconoce"; "no lo abri en un navegador" es falso); recortar el prompt de ojos/cierre (~18.600 tokens); prueba de imagen de referencia; "si/dale" no reutiliza el pedido pendiente.

### 9.88 (29-nov) Corrida del elefante (Haiku, $0.0148, 5 llamadas) -> de 5 a 2 llamadas + recorte + reglas con numeros
- Corrida 08:41: Haiku uso `siluetaPorPartes` a la primera. Se reconoce como elefante bebe (cuerpo, cabeza, ojo, oreja, patas) y la mecanica de arrastre/inflado es muy buena. Falla de forma: oreja gigante tipo ala (escala 2.4), trompa casi perdida, 4 patas fundidas en un bloque, colmillos diminutos.
- Las 5 llamadas: crear $0.0056, correccion $0.0018 (declaro su propia copia de S3D), ojos mirada 1 $0.0036, ojos mirada 2 $0.0027, Verify $0.0011. Los ojos fueron inconsistentes entre miradas (1a: "no se reconoce"; 2a: "si se reconoce" y a la vez lista 3 fallos).
- "Verify" NO es del carril: es el verificador general de respuestas (`_correct_response`, tope 900 tokens). Reescribia el resumen: lo cortaba ("Sugg...", fin: max_tokens) y metia frases falsas ("no pude correr la pagina").
- Cambios: (1) `PL.quitar_s3d_propia`: borra gratis la copia propia de S3D del modelo (recorre el JS con control de parentesis/strings, exige >=400 caracteres, no toca si ya esta la real) y SovNode inserta la real -> sin llamada de correccion; la correccion queda solo para errores graves o si ignora S3D del todo. (2) `SOVNODE_OJOS_VUELTAS` por defecto 1: UNA mirada que corrige; la verificacion despues es gratis (Python: sintaxis, ejecucion, `aceptar_edicion`); el resumen dice "no volvi a mirar, no verificado". (3) Verify omitido en turnos del carril (`SOVNODE_VERIFY_EN_CARRIL=1` lo reactiva). (4) `siluetaPorPartes`: piezas con `resta:true` QUITAN material (huecos entre patas). Probado con un elefante a mano: las patas se separan. (5) API_S3D: REGLAS CON NUMEROS (patas, orejas, trompa, colmillos, fusion/detalle).
- Esperado: turno de 5 a 2 llamadas (~$0.009). NO verificado todavia en corrida real (solo tests unitarios; el flujo completo del carril no tiene test automatico).
- Tests: test_s3d (23 checks), test_ojos (ajustado a 1 mirada por defecto), test_3d, test_proyecto, test_parches, test_bilingue, test_seguimiento: OK. Respaldos `.bak_pre_unacall`.
- Aviso: `device_commit_files` a veces escribe la version anterior si el archivo preparado aun no esta listo; se verifico el resultado con grep antes de seguir.
- Pendiente: probar el elefante otra vez y comparar; 3 animales x 3 repeticiones; "si/dale" sin reutilizar el pedido pendiente; prueba de imagen de referencia; recortar el prompt de ojos (~22k tokens).

### 9.89 (29-nov) Corrida 08:53 del elefante ($0.0108, 3 llamadas, 72 s) + S3D.patas + recordatorio al usuario
- Resultado real tras los cambios de 9.88: 3 llamadas (crear $0.0054, correccion $0.0018, una mirada de ojos $0.0037) = $0.0108 vs $0.0148 antes (5 llamadas, 91 s). Verify omitido (confirmado en el log) y resumen completo, sin corte ni frases falsas. Una sola corrida: parte de la diferencia puede ser variacion.
- Forma: oreja en solapa, colmillos visibles, trompa colgante: se lee como elefante bebe. Falla: patas fundidas en bultos (Haiku uso `resta` pero con patas a 0.35 entre centros, radio 0.3, recortes de 0.2: no siguio la regla con numeros) y cola invisible.
- La correccion siguio porque la 1a version IGNORO S3D por completo (4 de 4 corridas recientes: caballito x2, elefante x2). Hipotesis (no verificada): el pedido dice "No other libraries" y Haiku obedece al usuario antes que al sistema.
- Hallazgo tecnico: el borde redondeado (bevel) de ExtrudeGeometry ENGORDA la silueta ~0.85*redondeo y cerraba huecos estrechos. `siluetaPorPartes` ahora usa redondeo por defecto min(0.14, 0.25*grosor) y achica el contorno la mitad de ese engorde (inset). Efecto: piezas finas (radio < ~0.1) pueden desaparecer (la cola del elefante de prueba); la guia lo dice.
- NUEVO `S3D.patas({xs, arriba, abajo, radio, hueco})`: devuelve los tubos verticales y los recortes entre ellas, separa las patas demasiado juntas (hueco minimo 0.32). Se usa como `...S3D.patas(...)` dentro de `siluetaPorPartes`. Probado: 4 patas separadas en el elefante de prueba. Los numeros dificiles pasan de Haiku a la caja.
- NUEVO `PL.recordatorio_s3d`: linea al FINAL del mensaje del usuario (3D con caja): "S3D NO es una libreria externa..." (ES/EN, `SOVNODE_S3D_RECORDATORIO=0` lo apaga). Objetivo: que la 1a version use S3D y se evite la llamada de correccion (turno de ~$0.009, 2 llamadas). NO verificado en corrida real.
- Tests: test_s3d (27 checks), test_3d/ojos/bilingue/parches/proyecto/seguimiento OK. Respaldos `.bak_pre_patas`.
- Pendiente: el resumen aun dice "sin problemas / problemas sin resolver: 0" aunque los ojos hallaron defectos; recortar el prompt de ojos (~22.7k tokens); 3 animales x 3 repeticiones; probar una pagina NO 3D.

### 9.90 (29-nov) S3D.volumenPorPartes: de silueta plana a VOLUMEN 3D real
- Diagnostico: `siluetaPorPartes` extruye un contorno 2D con grosor parejo ("galleta con forma de animal"): sin panza, patas como tubos pegados. Por eso no se acerca a la calidad de los ejemplos de Twitter (que tienen volumen real).
- NUEVO `S3D.volumenPorPartes(partes, {fusion:0.25, detalle:64, material|color})`: piezas 3D `{elip:[x,y,z], radios:[rx,ry,rz], angulo}` y `{tubo:[[x,y,z],...], radio, radioFin}`; `sim:true` repite la pieza en el lado opuesto (z -> -z); `resta:true` quita material. Se funden con una union suave sobre un campo de distancias 3D y se mallan con surface nets (propio, sin tablas), con normales = gradiente del campo (superficie lisa). X adelante, Y arriba, Z hacia la camara.
- Probado en Chromium de la nube (three 0.170): elefante armado a mano (panza, 4 patas con volumen, oreja, trompa, colmillo crema aparte) y el ejemplo de perro del propio prompt, ambos reconocibles. Rendimiento medido: elefante 12.8k vertices y 2.0 ms por paso de gelatina (la silueta extruida: 39k vertices y 5.5 ms). `S3D.medir` sigue funcionando (0 piezas sueltas, apoyado en y=0).
- `project_lane.py`: API_S3D explica volumenPorPartes con ejemplo de perro (la mejor opcion para animales/criaturas/personajes; siluetaPorPartes queda para formas planas y cuerpoDePerfil para objetos rigidos); la PLANTILLA OBLIGATORIA ahora usa volumenPorPartes; `falta_s3d` y el recordatorio lo reconocen. Respaldo `.bak_pre_vol`.
- Tests: test_s3d (29 checks) y los demas OK. NO verificado: que Haiku use bien las piezas 3D en una corrida real (es la 1a vez que ve esta funcion).
- Limites honestos: es calidad "juguete de gelatina" (formas redondeadas y lisas), no los detalles de los ejemplos de Twitter (arrugas, uñas, textura). Siguientes palancas: plantillas de anatomia por tipo de animal (proporciones), detalles de superficie (arrugas/ruido) y tabla de proporciones por animal en el prompt.

### 9.91 (29-nov) Recorte de "ojos", preguntas decididas por el modelo y titulos
- Ojos: prompt recortado y una sola llamada en el MISMO hilo ("Ojos+hilo"); la revision de ejecucion (`PL.graves`) y el chequeo en navegador escondido (`revisor_pagina.py`, QtWebEngine) siguen igual.
- Tarjetas de preguntas (`aclaraciones.py`): ademas de las reglas por palabras, ahora decide el MODELO (`decidir()`, Haiku, ~1 llamada de ~150 tokens, costo estimado ~$0.0001, NO medido con precio real). Si falla, cae a las reglas. Hilo Qt `_AclarWorker` en `sovnode_qt.py`. Evita preguntas innecesarias ("¿como se juega?" en una nave 3D).
- Benchmarks: `bench_aclaraciones.py` (77 casos; reglas: 76/77 en la ultima corrida) y `bench_aclaraciones_modelo.py` (mide la decision del modelo; usa la clave guardada en SovNode, nunca la imprime). `test_decidir.py`, `test_titulos.py`.
- Cache semantica DESACTIVADA por defecto (`SEMANTIC_CACHE_ENABLED=0`) y `_cache_unsafe_input` bloquea pedidos de creacion: antes devolvia una respuesta vieja a $0.0000 y no tenia sentido.

### 9.92 (29-nov) Activacion del modo 3D: falsos positivos y negativos
- `es_pedido_web` no reconocia "en pagina" -> Haiku nunca recibia el prompt S3D. Corregido (`_PAGINA_RE`, `es_pedido_3d`).
- Si el usuario pegaba mi explicacion (con la palabra "tarjeta") se desactivaba el 3D por `_RE_3D_CSS`: se agrego `_RE_3D_REAL` que manda sobre eso. `_RE_MODELO`/`_RE_JUEGO_REAL` evitan que "nave" se tome por juego. Aprendizaje: pegar texto explicativo junto al pedido cambia el resultado; hay que mandar solo el pedido limpio.

### 9.93 (29-nov) Objetos duros: prompt `API_S3D_DURO`, proporciones y detalle
- Dos prompts: `API_S3D` (organico) y `API_S3D_DURO` (tanque, avion, auto, nave), elegido por `es_objeto_duro`. El duro pesa ~1.04x el organico (test: <=1.15x).
- Tablas de proporciones aproximadas, de memoria (NO medidas contra planos reales): avion comercial, tanque, nave/jet, auto (`_PROPORCIONES`, `texto_proporciones`, `alertas_proporciones`).
- Reglas de "PRESUPUESTO DE DETALLE" (minimo 25 piezas visibles), "ORDEN DE TRABAJO", "CONTACTO" (nada flotando: oruga.z = mitad del casco + mitad de la oruga, torreta empieza en y = tope del casco - 0.03).
- Ayudas de detalle en la libreria: escotilla, rejilla, faro, antena, manija. Tone mapping exposure 1.1.
- Bug: `loft` salia con el orden de caras invertido (casco hueco/transparente): corregido.

### 9.94 (29-nov) Ojos mira 4 vistas
- `revisor_pagina.multivista()` toma 4 capturas (3/4, lado, arriba, frente) y arma una hoja 2x2 de 1200 px con etiquetas; `S3D.vista(nombre)` fija la camara y congela la rotacion. `PL.texto_vistas` + `texto_medidas` (con `largoPropio/anchoPropio/altoPropio`, medidos con la rotacion neutralizada) alimentan al modelo. Funciona de punta a punta en la PC de Stephen. NO verificado todavia en Windows para todas las rutas Qt (multivista bajo carga, tarjetas async).
- Hallazgo: Ojos corrige pero no vuelve a mirar, asi que "problemas sin resolver: 0" puede ser enganoso (pendiente: re-mirar o cambiar el texto).

### 9.95 (29-nov) Nuevas herramientas S3D: ala, sobre, desdeSiluetas
- `S3D.ala`: par simetrico de alas (o aleta vertical) -> ya no se espeja a mano (antes faltaba el ala izquierda).
- `S3D.sobre(hijo, base, x, z, {hundir})`: centra por caja y apoya la pieza sobre la superficie de otra con rayo hacia abajo. Bug corregido: desplazaba lofts hechos con coordenadas absolutas (ahora centra por bbox primero).
- `S3D.desdeSiluetas`: el modelo describe 2 siluetas (perfil y planta) y la libreria construye la forma (curva monotona cubica Hermite, 64 secciones, 48 lados, tapas). Idea: "el modelo describe, la libreria construye".

### 9.96 (29-nov) Gravedad reparadora, `canon` y reglas anti-duplicado
- Diagnostico del tanque de Haiku (que "se despegaba"): `canon.clone()` dejaba un 2o canon flotando, escotilla/ametralladora/caja con alturas absolutas inventadas, orugas mas anchas que el casco, "problemas sin resolver: 0" sin re-verificar.
- `S3D.reparar(root, seco)`: cada PIEZA (hijo del grupo del modelo; una malla con hijos se trata aparte) se prueba por separado; si sus puntos mas bajos no tocan otra pieza y hay una justo debajo (< 0.9 del tamano), baja hasta apoyarse. Solo hacia abajo, gratis, se aplica sola en `encuadrar` (se apaga con `userData.flotar=true`). Primera version (union-find de clusters) fallo; la version por pieza si asento torreta, escotilla, ametralladora y caja en las capturas de mi entorno.
- `S3D.canon(torreta,{largo,radio,radioFin,freno,altura})`: canon + freno de boca + mantelete bien puestos.
- `API_S3D_DURO`: regla "NO DUPLICAR" (un solo canon, no `.clone()`), usar `S3D.canon` y `S3D.sobre`, torreta como cupula. Respaldo `project_lane.py.bak_pre_canon`. Sin verificar con Haiku real hasta el benchmark de 9.97.

### 9.97 (29-nov) BENCHMARK DE CALIDAD 3D (`bench_calidad_3d.py`)
- Mide calidad, no solo "si corre": `python bench_calidad_3d.py [--n 3] [--solo tanque,auto] [--medir carpeta]`. Pedidos fijos: tanque, nave, jet, auto. Llama a Haiku con el mismo prompt del carril (`SYSTEM_WEB_ES + pista_3d_html`), inyecta S3D y un interruptor `__S3D_SIN_REPARAR` para medir ANTES de la gravedad reparadora. Usa la clave guardada en SovNode (no se imprime). Resultados y capturas en `benchmark_calidad_out/<fecha>/resultados.json`; muestra el cambio contra la corrida anterior.
- `S3D.calidad()` (en la pagina) devuelve: flotantes (con pieza, hueco, centro y tamano), duplicados, asimetria izquierda-derecha, piezas y tamano. `revisor_pagina.py` agrego el campo `calidad`.
- Nota 0-100 con PESOS elegidos por mi (no validados cientificamente): error de ejecucion -40; flotantes -2/-4/-8 segun hueco <3%/<8%/mas del tamano (tope -36); duplicados -12 c/u (tope -24); asimetria > 0.15; menos de 25 piezas -10; alertas de proporcion -5 c/u (tope -15).
- Linea base (1a corrida, 3 repeticiones, ANTES de corregir dos defectos de medicion): tanque 72.7 (65, 64, 89), nave 90.7, jet 80.0, auto 64.0, general 76.8. ~12k tokens de salida por llamada (el costo en dolares NO se calculo: falta el precio de Haiku).
- Defectos encontrados al validar la medicion: (1) duplicados y simetria dependian del angulo en que giraba el modelo (el tanque_2 dio 18 duplicados falsos; con rotacion neutralizada dio 0): corregido en `calidad()`. (2) la nota de flotantes trataba un hueco de 2% igual que uno de 20% (el auto daba siempre 64): ahora pondera por tamano del hueco (con esos datos subiria a ~80, calculo propio, NO corrida nueva).
- 2a corrida (tanque y auto, 1 repeticion, con la correccion de rotacion): tanque 82 (3 flotantes, 0 duplicados), auto 64 (6 flotantes; antes de la nota ponderada). Los flotantes del auto son reales pero pequenos (3-5%): alerón separado de sus soportes, soportes que no llegan a la carroceria, escapes flotando.
- Aclaracion: el benchmark mide lo que escribe Haiku SIN reparar; en SovNode normal la gravedad ya baja esas piezas.

### 9.98 Estado y pendientes (29-nov)
- Tests que pasaban en la ultima corrida: test_s3d, test_3d, test_ojos, test_proyecto (antes de la ultima tanda: bench de notas ponderadas no se re-testeo).
- Pendiente: correr el benchmark completo (12 llamadas) con la nota ponderada para una linea base confiable; luego mejorar el prompt (alerón/escapes con `S3D.sobre`) y medir si baja; re-mirar tras la correccion de Ojos o cambiar el texto "problemas sin resolver: 0"; reconstruir `build/SovNode.exe`; README/historias de entrevista; selector de nivel de calidad; prueba con imagen de referencia; verificar en Windows las partes Qt; ideas aun sin elegir (uniones suaves, cortes/huecos, simetria automatica, benchmark con siluetas de referencia, AO/sombras de contacto).
- Limpieza opcional: `src/core/_patch_duro.py` y `_patch_loft.py` ya no se usan. La copia `MonolitoPersonal_EXPERIMENTO` NO se actualizo en esta tanda (no esta montada en esta sesion).

---

## 9.99 a 9.112: sesión del 29-30 de noviembre de 2026 (páginas vendibles a centavos)

Objetivo de la sesión: subir la calidad de las páginas web que genera SovNode con Claude Haiku 5.5 sin subir el costo. Idea central: **el modelo decide y escribe el contenido; lo mecánico y repetible lo pone Python o una biblioteca probada** (el «kit web»). Todo lo de esta parte está en la carpeta real `MonolitoPersonal` (no en la copia `_EXPERIMENTO`).

### 9.99 (30-nov) Seguimiento de conversación: tarea pendiente y continuidad
- **Problema real:** tras «NECESITO DATOS», el usuario adjuntó el documento con «aquí está» y SovNode respondió «¿a cuál archivo te refieres?». Tomó el adjunto como una orden de editar.
- **Tarea pendiente** (`_aplicar_pendiente`): cuando el carril responde «NECESITO DATOS», se guarda el pedido original durante un turno. Si luego llega un adjunto, se une al pedido sin llamar al modelo; si llega solo texto, una llamada mínima decide si son los datos o un tema nuevo. Con adjunto, nunca se pregunta «¿cuál archivo?». Se apaga con `SOVNODE_PENDIENTE=0`.
- **Continuidad** (`_resolver_continuacion`, ya existía): reescribe «hazlo», «sí», «más oscuro» como un pedido completo.
- **Benchmark** `bench_seguimiento.py`: 22 casos. **Verificado: 22/22 con Haiku real, 19 llamadas, $0.00109, 1 corrida.** Encontró un bug real antes de usarse: un adjunto sin texto llegaba sin el salto de línea esperado y no se reconocía (corregido con `_pos_adjunto`). Límite: los casos los escribí yo y son claros.
- **Verificado en uso real:** «crea una pagina para sovnode» → NECESITO DATOS → adjunto → página con datos reales del documento.

### 9.100 (30-nov) Visibilidad: ver lo que recibe el modelo
- `[PROMPT]`: tamaño del prompt de sistema y de cada guía, y si la guía del kit entró. El prompt completo se guarda en `logs/lane_prompts/` (últimos 20).
- `[KIT]`: clases `sn-` y atributos `data-sn-` que usó el modelo (sin contar el kit inyectado), iconos usados y desconocidos, tema y letra elegidos.
- `[PRESUPUESTO]`: cuántos caracteres se analizaron y cuántos eran del adjunto. Confirmó que la categoría «juego» salía de palabras del adjunto (24.275 de 24.326 caracteres); **no está corregido**.
- `[TIEMPO]`: tiempo total del turno, tiempo esperando al modelo y el resto.
- Esta visibilidad fue la que permitió encontrar la causa de 9.104 y el bug de 9.101.

### 9.101 (30-nov) «¿Es una página web?» decidido por el modelo cuando las reglas no la reconocen
- Las reglas de palabras fallaron con «una página sobre X» (sin «web»): el pedido no entraba al carril de páginas e iba sin guía, sin kit y sin pedir datos.
- Se amplió `es_pedido_web` y se añadió `_es_pagina_web_modelo`: una llamada mínima (~0,006 centavos) solo cuando las reglas dicen que no. `SOVNODE_CLASIF_WEB=0` lo apaga.
- **Verificado (gratis): las reglas solas aciertan 15/22.** El clasificador con modelo **no se midió** (`python bench_seguimiento.py --tipo`).
- Bug encontrado con `[PROMPT]` y corregido: aunque el modelo dijera «es web», la guía de diseño tenía su propia regla de palabras y no entraba (`diseno_web(..., forzar=True)`).

### 9.102 (30-nov) Resumen de documentos adjuntos largos
- Un `.md`, `.txt` o `.rst` de 12.000 caracteres o más, adjunto para crear una página, lo lee una llamada de Haiku (hasta 120.000 caracteres) que devuelve solo los datos útiles, con las cifras tal cual. La interfaz ahora guarda el texto completo del adjunto (antes solo viajaban 24.000 caracteres). Se apaga con `SOVNODE_RESUMEN_ADJ=0`.
- **Verificado, 1 corrida:** costó **$0.0089**, el triple de mi estimación (el documento usa ~2,2 caracteres por token, no 4). El turno completo pasó de $0.0136 a $0.0230.
- **Problema verificado:** la página usó datos de más partes del documento, pero publicó contenido interno (un aviso de claves de API en `benchmark.py`, datos personales, pendientes internos).
- **Pendiente, NO hecho:** limitar a 40.000 caracteres, guardar el resumen por archivo y pedir que excluya claves, avisos de seguridad y datos personales.

### 9.103 (30-nov) Ojos web: apagados por defecto
- En 3 páginas costaron entre $0.0021 y $0.0044 (15-19 % del turno) y 13-20 s, y solo corrigieron algo una vez, sin poder confirmar que mejorara. Se encienden con `SOVNODE_OJOS_WEB=1`. La revisión de errores de ejecución sigue activa (no cuesta llamadas).

### 9.104 (30-nov) Por qué Haiku ignoraba el kit, y la corrección
- Con `[PROMPT]` se vio que la guía del kit estaba en el prompt y aun así Haiku no la usaba (0 clases en 2 páginas).
- **Causa encontrada en el prompt guardado:** (1) el prompt base pedía «CSS dentro de `<style>` y JavaScript dentro de `<script>`»; (2) el bloque `[ARTE]`, escrito antes de que existiera el kit, pedía escribir a mano tarjetas, hover y responsive, e iba DESPUÉS de la guía; (3) no había recordatorio al final del mensaje (con S3D ya se vio que hace falta).
- **Corrección:** con el kit activo se adapta el prompt base, el `[ARTE]` se reemplaza por una versión que solo pide tema, iconos y detalles propios, la guía del kit va al final del prompt y se añade un recordatorio corto (`SOVNODE_KIT_RECORDATORIO=0` lo apaga).
- **Verificado, 1 corrida:** la cafetería pasó a usar 36 clases `sn-` y 16 `data-sn-`, con 5.815 tokens de salida y $0.0035 (antes 11.238 tokens y $0.0060, en otro día). El cierre caro tampoco se hizo esa vez («explicación escrita junto con la edición»).

### 9.105 (30-nov) Kit web 1.1 a 1.4 (`src/core/webkit.css`, `webkit.js`, `webkit_iconos.svg`)
Todo se probó en Chromium (escritorio y celular emulado) con páginas escritas por mí siguiendo la guía: sin desborde horizontal ni errores de consola. **Que Haiku lo use bien solo está verificado en las corridas de 9.109.**
- **1.1 iconos:** 136 iconos propios (trazo de 24×24, revisados uno por uno en capturas; redibujados flor, helado, bigote, limón, martillo), 412 sinónimos en español e inglés, agrupados por categoría para la guía. SovNode inserta solo los que la página usa. Un nombre desconocido recibe el icono genérico; un icono que el modelo dibuja él mismo se respeta. Ilustración de hero hecha con iconos (`sn-ilus`), medallones en tarjetas, bloque de beneficios (`sn-feature`).
- **1.2 profundidad 3D sin escenas:** `data-sn-3d` en el body = relieve, tarjetas que se inclinan con brillo, botones físicos, hero en capas con paralaje; texto con volumen (`sn-3d-texto`). En celulares y con «reducir movimiento» solo queda el relieve.
- **1.3 temas, fuentes y piezas:** 12 temas (2 oscuros), **todos comprobados con la fórmula de contraste WCAG** (texto ≥ 7:1, botones y títulos ≥ 4,5:1; 3 necesitaron ajuste). 8 parejas de Google Fonts elegidas con una palabra (enlace solo de la elegida; sin internet se usa la letra de respaldo). Piezas: tabla, cifras con contador, preguntas plegables, pasos, línea de tiempo, planes con mensual/anual y etiqueta, pestañas con teclado, llamada final, banda de color, lista con checks. Variantes: hero centrado y a pantalla completa, tarjeta flotante, tarjetas horizontal y de color, ola entre secciones y fondos con textura. El kit pasó a variables para el modo oscuro (había 10 blancos fijos).
- **1.4 para vender:** botón flotante de WhatsApp que **no abre WhatsApp si el número es de ejemplo** (para no mandar clientes a un desconocido; probado con 9 números), «Abierto ahora / Cerrado» calculado del horario (español e inglés, rangos, turnos, después de medianoche, zona horaria; **10/10 casos con relojes simulados**), visor de galería, estrellas con medias, carrusel y rejilla de opiniones, cabecera que se encoge y marca la sección visible, y metadatos para buscadores y redes (descripción, vista previa, color, icono de pestaña con la inicial; nunca pisa lo del modelo).
- **Imágenes del usuario:** logo en cabecera, foto (`sn-foto`) y hero con imagen de fondo y velo del color del tema.
- **Fallos que encontraron las pruebas y se corrigieron:** sello decorativo posicionado respecto a la pantalla; cabecera de celular rota (logo en 2 líneas); iconos que desaparecían porque un comentario del CSS contenía `<body`; visor cerrado que bloqueaba todos los clics (`display:grid` le ganaba a `hidden`); contadores que mostraban 0; tarjeta flotante que tapaba iconos; WhatsApp que tomaba un número real (+507 6123-4567) por número de ejemplo; textos sin tildes visibles para el cliente final; reinyección que añadía saltos de línea (ahora todo es idempotente, comprobado).
- **Costo de la guía:** la guía del kit pasó de 4.337 a 10.473 caracteres; el prompt de sistema completo ronda los 15.300. Con caché es barato, pero puede volver a hacer que Haiku ignore partes (pendiente en 9.112).

### 9.106 (30-nov) Interfaz: tarjetas de herramientas y fin de la «línea a la izquierda»
- Tarjeta nueva para TODAS las herramientas (crear, editar y leer archivo, listar carpeta, ejecutar comando, dinámicas): ficha con el tipo de archivo, nombre, detalle («Archivo creado · HTML · 33,5 KB»), botón **Abrir**, cuerpo plegable y fondo rojizo si falló. Renderizada con PyQt6 en mi entorno; **en la app real la vio el usuario** (capturas del 30-nov).
- Se quitaron todas las líneas de color a la izquierda: chat seleccionado y categorías de Ajustes con fondo claro, avisos de error y advertencia, pasos de «Trabajó Xs» y tarjeta de error web.
- El resumen bajo la tarjeta ya no muestra «CALIDAD:», «ARTE:» ni «RESUMEN FINAL», y separa las viñetas que Haiku escribe pegadas. En archivos nuevos, «Cambio real» ya no lista `<!DOCTYPE html>` como ejemplo.

### 9.107 (30-nov) Editar páginas que usan el kit
- **Problema verificado:** «ahora hazlo con otro diseño completamente diferente» falló. El kit infló la página a 74.593 caracteres, el carril de edición la rechazó (límite 60.000) y el camino genérico leyó el archivo de 60 en 60 líneas empezando por el CSS del kit: 7 llamadas, prompt de hasta 31.000 tokens, cambió 1 línea, $0.0154.
- **Corrección:** `quitar_kit()` quita CSS, JS, iconos, fuentes y metadatos antes de mostrarle la página al modelo, y `inyectar_libs()` los vuelve a poner al guardar (con el kit más reciente). En el gimnasio, el modelo ve 6.201 caracteres en vez de 74.593. El carril de edición ahora incluye la guía del kit y el arte del kit. La copia de seguridad guarda el archivo original completo.
- **Probado en simulación:** ida y vuelta idéntica; el contenido propio de las páginas con kit viejo queda igual y solo se actualiza el kit; un rediseño simulado con 2 parches cambió tema, letra y hero. **Sin verificar con Haiku real** el costo ni si el rediseño es «completamente diferente».
- **Pendiente:** el camino genérico (lectura por líneas) todavía ve el kit.

### 9.108 (30-nov) Imágenes adjuntas para páginas
- **Problema verificado:** imagen + «hazme una página» iba al carril de visión, que describía la imagen, decía «voy a crear el archivo» y se cortaba en 900 tokens sin crear nada. Después la página usaba un `logo.png` que no existía.
- **Corrección** (`_imagen_para_pagina`): si el mensaje pide crear o cambiar una página, la imagen se guarda en `workspace/imagenes/` (`logo.png`, `fondo.png`, `imagen-N.png`, sin pisar nada), una llamada corta la describe (qué es y colores en hex) y el pedido sigue al carril de páginas con la ruta exacta. Las imágenes sin pedido de página siguen yendo a visión. `SOVNODE_IMAGEN_A_PAGINA=0` lo apaga.
- **Verificado, 1 corrida («hazme una página de póker con este logo»):** visión breve $0.0001, imagen guardada, página $0.0041; total $0.0042 y 31 s. La imagen aparece en la cabecera y en el hero.
- Nota: la imagen de esa prueba es un personaje con derechos de autor. Sirve para probar, pero no para una página real.

### 9.109 (30-nov) Páginas reales generadas con el kit (1 corrida cada una)
| Página | Tema y letra (elegidos por Haiku) | Uso del kit | Costo del turno | Notas |
|---|---|---|---|---|
| Cafetería | (antes de 1.3) | 36 `sn-`, 16 `data-sn-` | $0.0035 | Primera vez que usó el kit |
| Heladería | (antes de 1.3), `data-sn-3d`, `sn-3d-texto` | 7 iconos | no medido | Inventó el icono «fresa» → se añadió |
| Gimnasio | `energia`, `fuerte` | 41 `sn-`, 16 `data-sn-`, 3 iconos | $0.0029 | Imagen sin guardar (antes de 9.108) |
| Póker con imagen | `noche`, `fuerte` | 39 `sn-`, 13 `data-sn-` | $0.0042 | Imagen guardada y usada |
| Perfumería | `grafito`, `elegante` | 54 `sn-`, 27 `data-sn-`, 6 iconos, WhatsApp | $0.0103 | $0.0062 fueron del cierre (9.112) |

Las capturas las revisó el usuario; la calidad visual es su juicio, no una medición.

### 9.110 (30-nov) Bug de nombres de iconos (encontrado en el log de la perfumería)
- El log decía `desconocidos: montana`, pero el icono existe. **Causa:** para resolver nombres usé `normalizar()`, que corrige hacia el vocabulario de pedidos: `montana` → «monta», `cama` → «cambia», `regla` → «arregla». 3 iconos y 9 sinónimos caían siempre al genérico.
- **Corregido** con `_nombre_simple()` (minúsculas y sin tildes), también para los nombres de fuentes. Probado: ningún nombre cae al genérico. La perfumería ya guardada tendrá su icono cuando se vuelva a guardar.

### 9.111 Interruptores nuevos y copias de seguridad
- Interruptores: `SOVNODE_PENDIENTE`, `SOVNODE_CLASIF_WEB`, `SOVNODE_RESUMEN_ADJ` (`_MIN`, `_MAX_CHARS`), `SOVNODE_OJOS_WEB` (ahora 0 por defecto), `SOVNODE_KIT`, `SOVNODE_KIT_RECORDATORIO`, `SOVNODE_IMAGEN_A_PAGINA`, `SOVNODE_CARD_CODIGO`.
- Copias en `src/core` y `src/ui`: `.bak_pre_pendiente`, `.bak_pre_adjsolo`, `.bak_pre_visible`, `.bak_pre_clasifweb`, `.bak_pre_resumen`, `.bak_pre_ojosoff`, `.bak_pre_coherencia`, `.bak_pre_iconos`, `.bak_pre_iconpropio`, `.bak_pre_3d`, `.bak_pre_tarjetas`, `.bak_pre_resumenui`, `.bak_pre_kit13`, `.bak_pre_kit14`, `.bak_pre_editkit`, `.bak_pre_img`, `.bak_pre_nombres`.
- Archivos fuente del kit: `webkit_iconos_fuente.py` (dibujos, sinónimos y categorías), `webkit_iconos_alias.json`, `webkit_iconos_cat.json`, `webkit_temas.json`.

### 9.112 Pendientes (30-nov)
- **Cierre caro con presupuesto «High»:** en la perfumería, la llamada de cierre envió 48.852 tokens ($0.0062 de $0.0103) porque lleva la página entera con el kit. Hay que quitar el kit ahí también o saltar el cierre cuando el modelo ya explicó.
- **Guía larga (10.473 caracteres):** mandar solo la parte que aplica a cada negocio si Haiku empieza a ignorar piezas.
- **Camino genérico** (lectura por líneas): todavía ve el kit.
- **Resumen de adjuntos:** bajar costo, guardar por archivo y excluir datos internos (9.102).
- **Presupuesto «juego» por palabras del adjunto** (9.100).
- Medir el clasificador web con modelo (`bench_seguimiento.py --tipo`) y un banco fijo de 5 páginas para el kit (cafetería, gimnasio, abogados, tienda, app).
- Prioridad media-baja de la lista del kit: formularios más ricos, avisos y ventanas, barra de progreso y textos animados.
- **Limpieza:** borrar `src/core/_patch_ojos/codigo_para_prueba.tgz` (contiene `benchmark.py` con claves de API) y los demás archivos de parche de esa carpeta; `workspace/SOVNODE_ESTADO_COMPLETO.md` (copia vieja recortada).
- Lo de 9.98 sigue pendiente (benchmark 3D completo, `build/SovNode.exe`, README e historias de entrevista).

---

## 9.113 a 9.124: sesión del 1 de diciembre de 2026 (revisión automática, kit 1.5, costo del cierre y banco de páginas)

### 9.113 Revisión conservadora de páginas en Python (`revisar_pagina` en `project_lane.py`)
- **Idea:** el usuario temía que Python fuera rígido y se «bugueara» con pedidos distintos. Diseño acordado: corregir solo lo 100 % seguro, avisar del resto, reglas estrechas e interruptor por regla.
- **Corrige:** carrito sin botón para abrirlo o sin panel (solo si hay precios mayores que 0); etiquetas «(ejemplo)» repetidas 3 veces o más (las quita y deja una nota en el pie; en ediciones solo avisa); tildes inequívocas en texto visible de páginas en español (lista cerrada, -ción/-sión en minúscula, -ería solo con nombres de tienda conocidos); y desde 9.122, la entrada animada por defecto al crear.
- **Solo avisa:** enlaces del menú a secciones que no existen, `href="#"` sin función y el logo repetido en el hero.
- **No toca:** páginas sin kit, `<code>`, `<pre>`, `<script>`, atributos, direcciones web, correos, marcas con mayúscula (Cafe Luna, Rapido Express, Fusion Gym) ni nombres como Valeria o Nigeria.
- **Probado:** 5 páginas reales y 9 casos hechos para que falle; idempotente. Caso real atrapado en la prueba: el póker usaba botones de añadir con precio 0 para «Unirme»; no se le pone carrito.
- Registro `[REVISION PAGINA]`. Interruptores: `SOVNODE_REVISAR_PAGINA=0` (todo), `SOVNODE_REV_CARRITO`, `_EJEMPLO`, `_TILDES`, `_AVISOS`, `_ENTRADA`. Copias `.bak_pre_revision`.
- **Límite:** si en una edición el usuario quita el botón del carrito pero deja los botones de añadir, el botón vuelve.

### 9.114 Investigación: ¿de dónde sale la calidad de las páginas «hechas con IA» de Twitter?
- motionsites.ai vende prompts (de $49 a $399) para pegar en Claude, Lovable o Cursor; dicen incluir «modelos, escenas de scroll y movimiento». No pude ver el texto de los prompts (están detrás del pago). godly.website redirige a otro sitio y no lo leí.
- **Conclusión (deducida de las capturas, no verificada en el código):** el impacto viene sobre todo de materiales (modelos 3D, videos renderizados, nubes de puntos de un modelo o foto) más tipografía grande. Lo que se puede hacer sin materiales y a 0 tokens: partículas propias y entradas animadas → 9.115 y 9.116.

### 9.115 Kit 1.5: entradas animadas (`data-sn-entrada` en `<html>`)
- Título: `palabras`, `letras`, `lineas`, `maquina`. Pantalla inicial opcional: `cortina` (dos paneles de color) o `cargador` (contador 0-100 con el nombre). Extra: `zoom`. Se combinan («cortina lineas»).
- El CSS oculta el hero desde el primer instante; si el JS falla, todo aparece a los 3-4 s. Con «reducir movimiento» la página sale completa y quieta. Títulos con texto en degradado no se parten.
- `subir_atributos_html` mueve `data-sn-entrada` de `<body>` a `<html>`.

### 9.116 Kit 1.5: partículas (`data-sn-particulas`)
- Fuentes: un icono del kit, `texto:PALABRA`, la ruta de un logo con fondo transparente, o `#id` de una silueta SVG que dibuja el modelo (9.117).
- Llegada: `armar`, `lluvia`, `explosion`, `remolino`. Color: `marca`, `acento`, `imagen`. Clic = explota y se rearma. Se pausa fuera de pantalla.
- **Bloqueo de `file://`:** el navegador no deja leer píxeles de imágenes locales. `incrustar_particulas()` agrega una copia chica de la imagen (JPEG 160 px o PNG 140 px si tiene transparencia; ~5 KB) como `data-sn-particulas-src`. Sin copia, se muestra la imagen normal. `quitar_kit` la quita antes de editar.
- **Probado:** el logo del póker (una captura con fondo) salió como ruido; un logo transparente de prueba se ve bien. Por eso la guía pide solo logos con fondo transparente.
- Extras de ambiente: `sn-grano` en `<body>` y `sn-aurora` en una sección.

### 9.117 Formas propias y efectos del mouse
- El modelo puede dibujar `<svg id="forma-x" hidden><path/></svg>` (silueta rellena) y usar `data-sn-particulas="#forma-x"`. La silueta original se oculta.
- `data-sn-efecto`: `alejar` (hueco), `atraer` (se juntan), `remolino` (giran) y `onda` (anillo). Probado con una cabeza de perfil dibujada a mano; sin errores. **Sin probar en celular** (sin mouse).

### 9.118 Primera prueba real con Haiku (barbería «Navaja Negra»)
- Usó partículas con forma de cabeza, cortina y líneas, grano, aurora, carrusel, galería, WhatsApp y abierto ahora. 50 clases `sn-`. Generación $0.0030 en 13,8 s.
- El usuario la vio bien. Problemas encontrados en el log → 9.119 y 9.120; el icono de WhatsApp «se veía raro» → 9.121.

### 9.119 Cierre caro (70 % del turno) — arreglado
- **Verificado en el log:** la llamada de cierre («explica los cambios») costó $0.0074 de $0.0104 porque reenviaba la página completa con el kit (58.379 tokens).
- **Arreglo:** en el eco de la herramienta, si el contenido tiene el kit, se envía `quitar_kit(contenido)` más una nota. En esa página: 101.726 → 7.802 caracteres. `SOVNODE_CIERRE_SIN_KIT=0` lo apaga.
- **Sin medir:** el costo real del turno después del arreglo (estimado: $0.004-0.005).

### 9.120 Seguimiento: «cambia el nombre por X» creaba otra página — arreglado
- **Causa (log):** `_resolver_continuacion` reescribió el mensaje corto como «Haz una página web para "Cortes a la fra"…» y el carril lo tomó como creación: archivo nuevo de 1.231 líneas, $0.0103.
- **Arreglo:** la misma llamada ahora devuelve también `ajuste` (¿pide cambiar algo que el asistente ya hizo?). Si es ajuste, el mensaje no se reescribe, se marca el turno (`_turno_ajuste`) y el carril lo manda a editar el último archivo con las palabras del usuario. Lo decide el modelo, sin lista de palabras. `SOVNODE_AJUSTE_EDITA=0` lo apaga. Copia `.bak_pre_cierre_seg`.
- **Sin probar con Haiku real.**

### 9.121 Icono de WhatsApp
- Antes: un dibujo de líneas finas. Ahora: burbuja de chat blanca rellena con un teléfono (icono propio, no el logo oficial). El fondo del botón usa `--sn-wa-fondo`.

### 9.122 Banco de prueba de páginas (`bench_paginas.py`, raíz del proyecto)
- `generar`: arma el prompt con las mismas funciones y en el mismo orden que `_project_lane` (comprobado: 17.714 caracteres, igual que el turno real), llama a Haiku y aplica el mismo post-proceso (kit, iconos, fuentes, metadatos, partículas, revisión). 8 pedidos: barbería, tienda, gimnasio, app, restaurante, portafolio, clínica y curso.
- `medir` (Playwright, gratis): computadora 1280×800 y celular 390×844. Revisa errores JS, desborde horizontal, contraste WCAG (salta textos sobre degradados o imágenes), texto menor de 12 px, enlaces rotos y vacíos, imágenes rotas, secciones vacías, toques menores de 30 px y si el título y un botón se ven al abrir. Saca una nota 0-100 (mía), `resultados.json`, `tabla.md`, capturas y `reporte.html`.
- `comparar A B`: antes y después.
- **Primera corrida (`kit15`, verificada en la PC):** 8/8 páginas, $0.0217 en total, nota media 94,5. Gimnasio 80 (43 de 79 textos con poco contraste), clínica 92, curso 92, restaurante 96 (enlace a «ubicacion» sin sección), y 3 botones chicos en 4 páginas (los puntos del carrusel). **Ninguna página usó entrada animada ni partículas.**

### 9.123 Arreglos del kit por el banco (kit 1.5b)
- **Texto invisible:** las piezas con fondo de tarjeta (tarjetas, opiniones, formularios, tablas, cifras, preguntas, planes) ahora fijan `color: var(--texto)`. Antes heredaban el color del contenedor: texto blanco sobre formulario blanco dentro de una banda (clínica) y texto claro sobre planes blancos en una página oscura (gimnasio).
- **Guardián de contraste (JS):** al abrir, todo texto con contraste menor que 2 contra un fondo sólido conocido pasa a negro o blanco. No toca degradados ni imágenes. Deja la cuenta en `html[data-sn-contraste]` y el banco la reporta.
- **Puntos del carrusel:** zona de toque de 31 px sin cambiar cómo se ven.
- **Entrada:** la guía dice «ponla siempre»; si falta, `revisar_pagina` pone `palabras` al crear (no al editar).
- **Guía:** página oscura = tema `noche` o `grafito`, nunca solo `body{background:oscuro}` con un tema claro.
- **Resultado con el mismo HTML del modelo:** nota media 94,5 → 98,4. Gimnasio 80 → 98, clínica 92 → 100, curso 92 → 94. Copias `.bak_pre_banco1`.

### 9.124 Pendientes (1-dic; reemplazados por 9.132)
- Correr `bench_paginas.py generar --etiqueta kit15d` y `comparar` con `kit15`, para ver si el modelo ya elige entradas variadas por su cuenta.
- Medir el costo real del turno con el cierre arreglado y probar el seguimiento con «cambia el nombre por…».
- Nota visual: hoy el banco mide defectos, no belleza. Siguiente paso: que un modelo con visión califique las capturas (~$0.002 por página) para comparar versiones.
- Calidad que no ve la nota: variedad de diseño (hero tipográfico, rejilla bento, cinta deslizante, scroll horizontal, sección fija) y animaciones al bajar (parallax, texto que se llena, imágenes con máscara).
- Textos menos genéricos (regla corta de «voz de marca» en la guía) y guía más corta, con solo la receta del negocio pedido.
- Restaurante: el modelo pone en el menú secciones que no hace (hoy solo se avisa).
- Lo de 9.112 sigue pendiente, salvo el cierre caro (resuelto en 9.119). Borrar `bench_paginas_out/prueba_falsa` (prueba sin valor).

## 9.125 a 9.132: continuación del 1 de diciembre de 2026 (kits 1.6 y 1.7, modelo local de Ora, ideas propias del modelo y guardián de contraste)

### 9.125 Kit 1.6: planetas 3D para pedidos de espacio
- **Qué es:** `<div class="sn-planeta" data-sn-tipo="gas|rocoso|tierra|hielo|lava|luna" data-sn-color="#hex" data-sn-anillos data-sn-lunas="1">` y `<div class="sn-sistema">` con `data-sn-astro`. La esfera se dibuja píxel a píxel en un canvas (textura propia, luz, borde de atmósfera), gira, se arrastra con el mouse o el dedo, y el bucle (~30 fps) se detiene con `IntersectionObserver` cuando no se ve.
- **Cuándo se usa:** `diseno_web` añade `GUIA_ESPACIO_ES/EN` solo si `_ESPACIO_RE` coincide con el pedido (planeta, espacio, galaxia, sistema solar, órbita, nebulosa, luna, Marte, Saturno, Júpiter…).
- **Arreglos por prueba visual:** bordes dentados (antialias por alfa en el borde), anillos cortados (esfera más chica con anillos y lunas).
- **Verificado:** en navegador real (Chromium). **No verificado con Haiku real hasta esta sesión:** que elija planetas 3D por su cuenta; ver 9.131: el pedido «Orbita» usó planetas 3D del kit en las tres corridas con ideas (`ideas_si`, `ideas_v2`, `ideas_v3`).

### 9.126 Kit 1.7 y dirección creativa sorteada
- **Piezas de estructura (`estructura()` en `webkit.js`):** cinta deslizante, carril horizontal arrastrable, sección fija, bento con ajuste de la última fila (`ajustar()` estira la última caja para no dejar hueco). El carrusel oculta flechas y puntos si todo cabe en pantalla (en computadora los controles no hacían nada).
- **Dirección sorteada (`direccion_creativa(user_input, en, rnd=None)` → (texto, resumen)):** por cada página nueva se sortea hero, pieza, tarjetas, orden de secciones, entrada animada, tono y extra de fondo (listas `_DIR_HERO/_DIR_PIEZA/_DIR_TARJ/_DIR_ORDEN/_DIR_ENTRADA/_DIR_TONO/_DIR_EXTRA`). Va en el PEDIDO y no en el system, para no romper la caché del prompt de sistema. Registro `[DIRECCION]`. Interruptor `SOVNODE_DIRECCION=0`.
- **Medición:** `bench_paginas.py` ganó `generar --n` (repeticiones), `diversidad` (difflib + Jaccard) y `--semilla` (fija la dirección sorteada, para comparar versiones o modelos con las mismas direcciones). **Pendiente:** que el usuario corra `generar --n 3` con y sin `SOVNODE_DIRECCION` y mida si de verdad sube la variedad; hoy no hay número.
- **Revisión del mecanismo por bugs:** el resumen de la sesión registra que se corrigieron 3 bugs, pero **el detalle de esos 3 no quedó conservado**. Lo verificable en las copias `.bak_pre_revision2` → `.bak_pre_kit16`: el guardián de contraste se movió al inicio de `init()` (antes de `entrada()`, porque no veía el título partido en palabras con `aria-hidden`), el carrusel ajusta puntos y flechas (`ajustar()`), y los puntos del carrusel recibieron margen negativo de 7 px.

### 9.127 Motor local en el banco y prueba con un modelo comprimido de Ora Computing
- **Motivo:** el usuario quería ver si un modelo local comprimido por Ora (Ora Computing, `oracomputing` en Hugging Face) podía rendir con la estructura de SovNode, y tener métricas que Ora entendiera, sin contactarlos todavía. Plan entregado como Claude Doc (https://claude.ai/artifact/YK9RxjfQBxFZEtd2U7FKbx).
- **Código (`bench_paginas.py`, copia `.bak_pre_local`):** `generar --motor local --url http://127.0.0.1:8080 --nombre-modelo X --max-salida N`. Llama a `/v1/chat/completions` con `enable_thinking: false`, descarta `reasoning_content`, muestreo por defecto temperatura 0,7, top_p 0,8, top_k 20 (cambiable con `SOVNODE_LOCAL_TEMP/_TOPP/_TOPK`), registra tokens por segundo de escritura y de lectura, costo 0. Probado primero contra un servidor de mentira.
- **Equipo del usuario:** 16 GB de RAM y AMD Radeon RX 5500 XT (la VRAM, 4 u 8 GB, **nunca se confirmó**). Servidor: llama.cpp b12900 versión Vulkan en `C:\Users\steph\llama`, modelo `oracomputing/Qwen3.5-9B-GGUF:Q4_K_M` (archivo `Qwen3.5-9B-OQ-Q4_K_M.gguf`, 5,7 GB), con `-ngl 99 --ctx-size 32768 -np 1`. Flash Attention queda desactivado en Vulkan (aviso del propio servidor).
- **Medidas:** petición corta, 27,5 tokens/s al escribir (la lectura de 8,5 tokens/s no es confiable: fue la primera petición con 20 tokens). Una página (barbería, semilla 7): 24,8 tokens/s, 1.157 s (19 minutos), 4 llamadas, 26.024 tokens de salida, **nota 68** (3 errores de JavaScript, 1 texto de 61 con poco contraste). Haiku en el mismo banco: 98,8. El usuario canceló la segunda página (app) por lentitud.
- **Por qué falló (visto en el archivo generado):** el modelo intentó dibujar a mano el ícono de WhatsApp, que el kit ya trae, y entró en bucle: una ruta SVG de 11.171 caracteres repitiendo `-1.673` hasta el tope de 14.000 tokens. Al pedirle continuar desde el último carácter, empezó de nuevo con `PLAN: Diseño oscuro y elegante…` y eso quedó pegado dentro de la ruta (de ahí los errores de JavaScript). El diseño en sí era razonable (5 secciones, entrada animada, 6 piezas del kit).
- **Qué se probó y qué no:** se usó el prompt de sistema del carril de proyecto (≈19.000 caracteres con la guía del kit), la dirección sorteada, la continuación, el post-proceso y la medición. **No** se usó el orquestador, el carril de edición, el seguimiento ni la interfaz. El andamiaje está afinado para Haiku y se usó sin adaptar.
- **Límites de la conclusión:** una sola página, una sola semilla, sin control (ni el mismo modelo sin comprimir ni sin la guía del kit). **No prueba** que los modelos locales no puedan rendir; prueba que esta versión del andamiaje, con este modelo de 9B en este equipo, no sirve para páginas completas.
- **Otros hallazgos de la búsqueda (blogs, sin mediciones propias):** `Qwen3.8-27B-NVFP4-Efficient` pesa 23,84 GB y la ficha dice que NVFP4 corre de forma nativa en GPUs NVIDIA Blackwell, así que no sirve para esta PC. Los modelos densos de ~27B con parte en RAM irían lentos; los MoE de pocos parámetros activos encajan mejor (candidato sin probar: Inkling-2-Mini de Ora, 26B MoE a 2.4 bits = 7,76 GB, `llama-server -hf oracomputing/Inkling-2-Mini-Ora-GGUF:2.6bpw --jinja …`, con soporte desde llama.cpp b12858). Las fichas de Ora marcan el 9B como «evaluation-only» y licencia «other»: no usar en un producto sin leerla.
- **Decisión del usuario (1-dic):** seguir con modelos en la nube (Haiku/Sonnet). La idea de un andamiaje específico para modelos locales (guía corta, una sección por llamada, más piezas hechas por Python, `repeat_penalty`) queda propuesta, no pedida. No se contacta a Ora hasta tener números sólidos.
- **Sobrante por borrar a mano:** `bench_paginas_out/prueba_falsa`, `bench_paginas_out/prueba_local_falsa`.

### 9.128 Ideas propias del modelo (`[IDEAS PROPIAS]`, `project_lane.py`, copia `.bak_pre_ideas`)
- **Qué hace:** con el kit activo, después de la línea `ARTE:` el modelo escribe una línea `IDEAS:` con 3 ideas propias del tema: (1) el ambiente o la escena del encabezado, (2) cómo se organiza o se mueve una sección, (3) un detalle sorpresa. Puede escribir CSS y JS propios para realizarlas (~40 líneas de CSS y ~25 de JS como máximo), con variables del tema, `pointer-events:none` en lo decorativo, sin tapar título ni botones y respetando `prefers-reduced-motion`. Si una pieza del kit sirve (planetas, partículas, aurora, grano), debe usarla. Los ejemplos del prompt son de otros temas y dice que no los copie.
- **Versión 2 de la guía:** pide que lo decorativo del hero se note a primera vista (colores que contrasten con el fondo, opacidad mínima .35, al menos un cuarto del hero) y que las clases del CSS sean exactamente las del HTML.
- **Costo:** la versión 1 sumó 1.399 caracteres (~423 tokens) a la parte cacheable del system; la versión 2 agregó dos frases más (sin medir aparte). Medido en 3 páginas: $0,0116 con ideas frente a $0,0107 sin ideas.
- **Interruptor:** `SOVNODE_IDEAS=0`. El chat no muestra la línea `IDEAS:` (`plan_visible` la corta, igual que `ARTE:`).
- **Banco:** nuevos pedidos extra `planetas`, `panaderia` y `surf` (`EXTRA` en `bench_paginas.py`), que no entran en la corrida normal de 8; solo con `--solo`.

| Corrida (semilla 7, Haiku) | planetas | panadería | surf | Nota media | Total |
|---|---|---|---|---|---|
| `ideas_no` (sin ideas) | 100 | 98 | 100 | 99,3 | $0,0107 |
| `ideas_si` (ideas v1) | 100 | 80 | 100 | 93,3 | $0,0116 |
| `ideas_v2` (ideas v2 + guardián v1) | 90 | 100 | 100 | 96,7 | $0,0112 |
| `ideas_v3` (ideas v2 + guardián v2 + clases) | 99 | 100 | 100 | 99,7 | $0,0115 |

- La nota de `ideas_si` bajó por la panadería (38 de 51 textos con poco contraste): el modelo eligió `#B5652B` como marca y la usó en títulos y botones (contraste 4,0 a 4,3, la regla pide 4,5). **No fue por el código propio.** Con ideas, el modelo respetó los límites (0 errores de JavaScript en todas las corridas).
- **Cuidado al comparar:** el modelo varía entre corridas aunque la semilla sea la misma (la semilla solo fija la dirección sorteada); una sola corrida por celda.

### 9.129 Revisión de clases (`_rev_clases` en `revisar_pagina`)
- Detecta clases definidas en el CSS **propio** del modelo (fuera del `<style id="sn-kit">`) que el HTML no usa. Si hay una sola clase del HTML sin estilo cuyo último trozo coincide (`.sn-olas` y `marea-olas`), la renombra en el CSS del modelo; si no, solo avisa. En ediciones solo avisa. Interruptor `SOVNODE_REV_CLASES=0`. Copia `.bak_pre_clases`.
- **Probado:** caso fabricado (renombra también dentro de `@media` y `:hover`, no toca `url(...)`), y las 39 páginas de `bench_paginas_out`: **0 cambios falsos**, idempotente, 20 páginas con algún aviso.
- **Corrección de un diagnóstico mío:** en el surf de `ideas_si` creí que la ola no aparecía por un nombre de clase distinto. Era otra cosa: el `div.sn-olas` sí existía, pero fuera del encabezado, mientras el CSS lo posiciona de forma absoluta esperando estar dentro. Esa clase de error no la detecta esta revisión.
- **Lo útil que sí encontró:** CSS de ideas que el HTML nunca usa (en el surf, `.marea-tabla`, `.marea-foto`, `.marea-contador`: las ideas (2) y (3) quedaron escritas en CSS y sin HTML).

### 9.130 Guardián de contraste v2 (`contraste()` en `webkit.js`, copia `.bak_pre_contraste2` y `.bak_pre_marca`)
- **Antes (9.123):** solo corregía si el contraste era menor que 2 (cambiaba a negro o blanco). Todo lo que estaba entre 2 y 4,5 quedaba sin tocar.
- **Ahora:** si el contraste es menor que 4,5 (3 para texto grande: ≥24 px, o ≥18,6 px en negrita), acerca el color del texto a negro o blanco poco a poco, conservando el tono.
- **Par marca / texto sobre marca:** el kit fija `--sobre-marca` y `--sobre-acento`; cuando el modelo cambia `--marca` o `--acento`, nadie revisaba que el par se leyera. Ahora, de [texto declarado, casi negro, blanco] se usa el que mejor se lee; solo si ninguno llega a 4,5 se mueve el color de fondo (hacia negro si el texto es blanco, hacia blanco si es oscuro) y se fija el texto elegido en la variable.
- **Transiciones apagadas durante la revisión:** sin esto, el guardián leía el color de un botón a mitad de una animación y lo dejaba peor (un botón quedó en 4,0).
- **Dos versiones intermedias peores que se descartaron antes de dejar esta:** una oscurecía el dorado de la panadería hasta un verde oliva (asumía texto blanco sobre un fondo claro) y otra aclaraba el violeta de planetas cuando el texto real era blanco.
- **Verificado en Chromium (compu y celular) sobre páginas ya generadas, con la misma regla del banco:** panadería de marca `#B5652B`, textos con poco contraste 37 → 0; planetas violeta, 6 → 0; surf y las otras ya sin defectos, 0 → 0. Además se confirmó en el banco real (`ideas_v3`, planetas 99 con 1 de 101).

### 9.131 Corrida de verificación `ideas_v3` (3 páginas, Haiku, semilla 7)
Capturas en `capturas/2026-12-01_ideas_v3/` (compu 1280×800 y celular 390×844; las capturas completas siguen en `bench_paginas_out/ideas_v3/`). **La nota mide defectos, no belleza; las descripciones de las capturas son mi lectura.** Total $0,01152, 3 páginas, 0 errores de JavaScript y 0 desborde en celular. Nota media 99,7.

#### Planetas («Órbita», planetario educativo) — nota 99
![planetas compu](capturas/2026-12-01_ideas_v3/planetas_compu.png)
![planetas celular](capturas/2026-12-01_ideas_v3/planetas_movil.png)
- **Pedido:** «Haz una página web para "Orbita", un planetario educativo. Quiero mostrar los planetas del sistema solar con datos de cada uno, horarios de funciones, entradas y un formulario de reserva.»
- **Dirección sorteada:** hero tipográfico gigante | cifras + rejilla bento | tarjetas horizontales | abre con una frase grande y corta antes de la primera sección | entrada líneas | tono colorido con contraste fuerte | sin extras de fondo.
- **ARTE del modelo:** cosmos nocturno con destellos ámbar y violeta; `#0b0d24` fondo, `#f5b942` ámbar, `#7c5cff` violeta, `#f4f1ea` texto; detalles: planetas 3D que giran, sistema orbital, grano sutil.
- **IDEAS del modelo:** (1) hero con un planeta grande girando detrás del título; (2) el sistema solar como órbitas reales que el visitante explora; (3) funciones como fichas con cuenta regresiva de «próxima sesión» en vivo.
- **Resultado en pantalla (mi lectura):** el planeta con anillos y una luna (planeta 3D del kit) aparece completo en el primer pantallazo. Antes de la guía v2 asomaba cortado al pie.
- **Tokens:** entrada 554 + 9.703 de caché escrita, salida 6.433. **Costo** $0,0045, **tiempo** 22,9 s, 1 llamada. HTML del modelo 11.618 caracteres (178 líneas); final con el kit 136.675.
- **Tema** `noche`, fuente `tecnica`, entrada `lineas`, extras `sn-grano`, `sn-cifras`, `sn-cart`, `sn-form`; 59 clases `sn-`, 8 secciones.
- **Revisión de Python:** puso el botón del carrito en la cabecera y el panel al final (la página tenía precios con `data-price`). Sin avisos.
- **Problema detectado:** 1 texto de 101 con poco contraste.

#### Panadería («Horno 9», panadería artesanal) — nota 100
![panaderia compu](capturas/2026-12-01_ideas_v3/panaderia_compu.png)
![panaderia celular](capturas/2026-12-01_ideas_v3/panaderia_movil.png)
- **Pedido:** «Haz una página web para "Horno 9", una panadería artesanal. Productos por categoría con precios, pedidos por WhatsApp, horario, ubicación y opiniones.»
- **Dirección sorteada:** hero dos columnas con ilustración | cifras + carril horizontal | tarjetas horizontales | preguntas frecuentes justo antes del contacto | entrada palabras | tono claro y luminoso | sin extras de fondo.
- **ARTE del modelo:** tema crema cálido; `#fbf5ec` fondo, `#7a4a24` café tostado, `#e8a045` miel, `#3f7d58` hoja verde; detalles: harina en el fondo del hero, sellos de categoría, cinta de cierre con frase de horno.
- **IDEAS del modelo:** (1) vapor suave subiendo detrás del título; (2) el carril de productos como una bandeja que se desliza; (3) un sello circular de «Recién horneado» junto al precio del producto estrella.
- **Resultado en pantalla (mi lectura):** del vapor solo se ve un resplandor tenue arriba del círculo. Bandeja y sello no se ven en esta captura del primer pantallazo.
- **Tokens:** entrada 530 + 9.459 de caché escrita, salida 6.174. **Costo** $0,0043, **tiempo** 21,4 s, 1 llamada. HTML del modelo 11.566 caracteres (244 líneas); final 137.642.
- **Tema** `crema`, fuente `calida`, entrada `palabras`, extras `sn-faq`, `sn-cifras`, `sn-wa`, `sn-abierto`, `sn-cart`, `sn-form`; 63 clases `sn-`, 9 secciones. Sin cambios ni avisos de la revisión. Sin problemas detectados.

#### Surf («Marea Club», escuela de surf) — nota 100
![surf compu](capturas/2026-12-01_ideas_v3/surf_compu.png)
![surf celular](capturas/2026-12-01_ideas_v3/surf_movil.png)
- **Pedido:** «Haz una página web para "Marea Club", una escuela de surf. Clases con precios, instructores, horarios de playa, galería y un formulario para reservar una clase.»
- **Dirección sorteada:** hero dos columnas con ilustración | carril horizontal + pestañas | tarjetas normales | preguntas frecuentes justo antes del contacto | entrada líneas | tono colorido con contraste fuerte | grano de película.
- **ARTE del modelo:** atardecer de playa; `#0e7c86` océano, `#f4a261` arena, `#ffb703` sol, `#fff8ec` espuma; detalles: olas en el borde del hero, sombras de sol, separadores de arena punteados.
- **IDEAS del modelo:** (1) una ola decorativa en el borde inferior del hero; (2) los horarios de playa como una marea que sube y baja según la hora actual; (3) un sello de «Marea Club» girando en la esquina del pie.
- **Resultado en pantalla (mi lectura):** se ve un perfil de arena en el borde inferior del hero (de picos, más duna que ola) y un sello amarillo giratorio «MAREA CLUB SURF» en la esquina inferior derecha del hero (la idea decía el pie; no verifiqué si también hay uno en el pie).
- **Tokens:** entrada 537 + 9.459 **leídos de caché** (la panadería ya la había escrito), salida 5.137. **Costo** $0,0027 (más bajo por la caché), **tiempo** 18,4 s, 1 llamada. HTML del modelo 9.830 caracteres (227 líneas); final 135.226.
- **Tema** `oceano`, fuente `divertida`, entrada `lineas`, extras `sn-grano`, `sn-faq`, `sn-wa`, `sn-abierto`, `sn-form`; 49 clases `sn-`, 7 secciones.
- **Revisión de Python:** aviso «el CSS define `.sn-arena` pero el HTML no la usa». **Problema detectado:** 1 texto menor de 12 px en celular.

### 9.132 Pendientes (actualizado el 1-dic, reemplaza a 9.124; REEMPLAZADO por 9.140)
- **Corrida completa de las 8 páginas** (`generar --etiqueta X`, `medir`, `comparar` con `kit15`) para confirmar que ni las ideas propias ni el guardián v2 bajaron la nota de 98,8. Solo se midieron 3 páginas.
- **Variedad:** correr `generar --n 3` con y sin `SOVNODE_DIRECCION` y `diversidad`; hoy no hay número.
- **Probar con Haiku real** el seguimiento («cambia el nombre por X», registro esperado «ajusta lo que ya se hizo») y el costo del turno tras el arreglo del cierre (estimado $0,004–0,005, sin medir).
- **Ideas que no llegan al HTML:** la revisión solo avisa; falta un arreglo o una mejor guía para que (2) y (3) no queden solo en CSS. Elementos decorativos fuera de su contenedor posicionado (la ola del surf de `ideas_si`) no se detectan.
- **Efecto visible de las ideas:** en `ideas_v3` el vapor de la panadería es casi invisible; no hay medida de «se nota». La nota no mide belleza: sigue pendiente que un modelo con visión califique las capturas (~$0,002 por página).
- **Celular:** partículas y efectos de mouse no probados en pantallas táctiles reales.
- **Modelos locales:** no se decidió nada más; si se retoma, primero medir la VRAM real de la tarjeta y probar un MoE (Inkling-2-Mini 2.4 bits) con el mismo banco, y el experimento de tres versiones (con estructura completa, con `repeat_penalty`, sin kit).
- **Limpieza a mano:** `src/core/_patch_ojos/codigo_para_prueba.tgz` (contiene `benchmark.py` con claves de API), `bench_paginas_out/prueba_falsa`, `bench_paginas_out/prueba_local_falsa`. Y cerrar la ventana del servidor local.
- **Idea anotada, no se hace ahora (decisión del usuario, 1-dic): motor 3D low poly general.** Un mismo «idioma de formas» con cuatro entradas: (1) bases editables (modelos CC0 ya hechos, por ejemplo animales de Quaternius y naturaleza de Kenney, editados por huesos, grosor, piezas pegadas y colores, solo la superficie visible); (2) familias con parámetros (planetas, edificios, frascos); (3) plastilina libre (piezas que se funden, formas torneadas, siluetas con grosor); (4) desde foto de referencia (el modelo describe la foto, o Python saca el contorno para objetos simétricos). Comportamientos con vocabulario corto (pasear, huir, manada). Revisión con imagen para corregir una vez. Hallazgos: Three.js no es caro en dinero (10.000 tokens de salida = $0,005); el problema es la fiabilidad. Los modelos de Quaternius y Kenney son CC0 pero vienen en FBX/OBJ/Blend (no GLB); `bpy` 5.3 se descarga aquí para convertirlos; opengameart.org y kenney.nl están bloqueados por el permiso de red de la cuenta (hay que bajarlos a mano a `modelos_base/` o permitir esos dominios). Uso previsto: tiendas 3D (perfumería low poly con foto real y precio en la ficha) y escenas de naturaleza.
- **Lo de 9.112 y 9.124 que sigue vigente:** guía más corta por negocio, textos menos genéricos, restaurante con menú que apunta a secciones inexistentes (solo aviso).


## 9.133 a 9.140: continuación del 1 de diciembre de 2026 (explorador, pasos en vivo, composiciones de hero, vara alta del banco e imágenes)

### 9.133 Kit 1.8: explorador y sorteo de formato (`project_lane.py` y `webkit.js`/`webkit.css`, copia `.bak_pre_kit18` y `.bak_pre_explorar`)
- **Problema que resolvía:** un pedido como «página del sistema solar» daba una página de negocio con el mismo encabezado y la misma tipografía de siempre. Ahora un tema explorable (planetas, cuerpo humano, dinosaurios) se arma como **escena con objetos elegibles**; al hacer clic en uno se abre su **ficha**.
- **Atributos del kit:** `data-sn-explorar` (contenedor), `data-sn-item` (objeto, en la escena y en la lista) y `data-sn-detalle` (ficha). Panel lateral en computadora y hoja inferior en celular; `snExp.abrir`; flechas del teclado, Esc y hash `#id`.
- **Detección:** `es_tema_explorable` (`_TEMA_RE`, `_CLIC_RE`, `_NEGOCIO_RE`; distingue tema de negocio, y lo que va entre comillas se toma como marca). Guías `GUIA_EXPLORAR_*` y `GUIA_ESPACIO_EXP_*`.
- **Sorteo de formato:** `_DIR_LETRA`, `_DIR_TITULO` y `_DIR_EXP*` sortean tipografía y estilo de título para que no todas las páginas repitan lo mismo.
- **Verificado en Chromium:** clic abre la ficha, flechas, Esc, `#id`, celular y objetos SVG `<g>`.
- **NO verificado con Haiku real:** el banco del explorador (`generar --solo sistema_solar,cuerpo,dinosaurios --etiqueta explorar_v1 --semilla 7` y `medir`) todavía no se corrió. Las tres páginas están en `EXTRA` del banco y no entran en la corrida normal de 8.

### 9.134 Pasos en vivo en la terminal (`src/ui/pasos_proyecto.py`, nuevo; `sovnode_qt.py`, copia `.bak_pre_pasos`)
- La terminal marca un paso a paso mientras se genera la página: **Dirección › Escribiendo › Revisión Python › Arreglos › Guardado**. La etiqueta de RAM pasó a blanco (`#E8E8E8`).
- El usuario mostró una captura donde se ve funcionando. **Falta** probarlo en la app con un pedido completo después de los últimos cambios.

### 9.135 Kit 1.9: composiciones de hero (`_COMP`, `_COMP_NEG`, `_COMP_TODAS`, `_comp_para`; copia `.bak_pre_comp` y `.bak_pre_kit19`)
- **Problema:** todas las páginas usaban el mismo hero con la «mancha» (`sn-ilus`) y su relieve. Ahora el kit trae composiciones para el `sn-art` del hero, que el sorteo elige según el negocio: `collage`, `pila`, `cel`, `web`, `dato`, `mosaico`, `foco`, `arco`, `vidrio` y la mancha original.
- `_COMP_NEG` asigna composiciones por tipo de negocio (ordenado de lo específico a lo general; antes «planetas» y «surf» caían en reglas equivocadas). `_COMP_DIAGONAL={"dato","vidrio"}` y `_COMP_MALLA` fijan la variante de hero que acompaña.
- `direccion_creativa` añade al pedido `ARTE DEL HERO ... NO uses la mancha sn-ilus` y el resumen muestra `arte X`. La guía del kit ya no enseña solo la mancha.
- CSS en `webkit.css` (también `add19.css` en `bench_paginas_out/_trabajo_kit19/`); cabecera «SNKIT v1 (1.9)»; `.sn-hero-tipo .sn-comp{width:min(340px,100%)}` para que el mosaico no sea enorme.
- **Verificado en Chromium:** todas las composiciones en computadora y celular, sin errores ni desborde ni contraste malo. **Observación:** en la barbería de `comp_v2` Haiku copió la composición con clases propias (`nn-pila`) en vez de las del kit; se ve bien pero gasta más tokens y escapa de algunas reglas de medición.

### 9.136 Corridas con Haiku: `comp_v1` y `comp_v2` (8 páginas, semilla 7)
- **`comp_v1`:** el modelo respetó la composición y la variante sorteadas en **7 de 7** páginas generadas; costo $0,0238 por las 8. Nota media 99,3, pero con un título casi invisible en el gimnasio (contraste 1,1) y la clínica en FALLO (ver 9.137).
- **`comp_v2`** (con las correcciones de 9.137): 8 de 8 generadas, **$0,0229 en total (unos 0,29 centavos por página)**, 0 errores de JavaScript, 0 desborde en celular. Notas con la vara anterior: app 98 (2 enlaces `href="#"`), barbería 97 (1 texto de 30 con poco contraste), las demás 100; media **99,4**.
- Las notas miden defectos, no belleza.

### 9.137 Correcciones derivadas de `comp_v1` (copias `.bak_pre_parsear`, `.bak_pre_degradado`)
- **`parsear`:** un bloque de código HTML sin línea `FILE:` ahora se guarda como `index.html` (antes se tomaba como `main.py` y la clínica «fallaba» aunque la página estaba escrita). La clínica de `comp_v1` se recuperó de su `.crudo.txt` sin otra llamada.
- **Guardián de contraste v3 (`webkit.js`):** `sobreFondo` (marca/acento contra `--fondo`, mínimo 3) y `degradadoKit` (el degradado del kit ≈ `--fondo`). Las transiciones se apagan durante la revisión. En `.sn-hero-diagonal .sn-art` el fondo es `--marca`. El título del gimnasio pasó de 1,1 a 3,1; queda legible aunque gris.
- **Banco:** ahora mide los degradados del kit y los títulos h1/h2 completos (antes saltaba todo texto sobre degradado, y el hero siempre lo tiene), y resta 15 puntos si el h1 tiene contraste menor que 3 (`h1_contraste`). **Advertencia: las notas anteriores (98,8 de `kit15`, 99,7 de `ideas_v3`) se midieron sin revisar el hero; al volver a medirlas con el banco nuevo pueden bajar.**

### 9.138 Vara alta del banco (`bench_paginas.py`, copia `.bak_pre_vara`)
- Se añadió `JS_EXIGENTE` y más descuentos en `puntuar`; se conservan las dos notas (`nota_v1` con la fórmula anterior y `nota` con la vara alta) y la salida imprime ambas.
- **Qué mide ahora de más:** tamaño de cuerpo (<16 px en computadora, <15 px en celular) y del título (<40 px); líneas demasiado largas; texto encima de otro texto; texto cortado por su contenedor; secciones enormes casi vacías; 3 o más secciones seguidas con el mismo formato; página casi solo de texto; un solo `h1`; saltos de nivel de título; imágenes sin `alt`; `lang`, `title`, `viewport` y `description`; texto de relleno; más de 3 tipografías; textos repetidos; página corta; botones de menos de 40 px en celular; hero sin arte; título del hero desalineado con su texto.
- **Falsos avisos corregidos al mirar capturas:** la palabra «todo» contaba como `TODO`; las respuestas cerradas de las preguntas frecuentes (`details`) contaban como visibles; las composiciones apiladas a propósito (`sn-comp`, `pila`, `collage`, `mosaico`, `foco`) y la cinta que se desplaza (`sn-cinta`) contaban como superposición o corte; los botones se comparaban uno por uno y no como grupo.
- **Resultado sobre `comp_v2`:** de 99,4 (v1) a **97,8** (vara alta). Avisos reales que quedan: clínica con cuerpo de 15 px y casi sin imágenes; panadería y tienda con 3 botones de menos de 40 px en celular.
- **Límites:** la detección del arte del hero y las exclusiones se basan en nombres de clase, así que pueden fallar con clases propias del modelo. La nota es mía, **no está validada con personas**, y sigue sin medir belleza.

### 9.139 Imágenes: lo que ya existe, los bancos de fotos y la decisión
- **Ya existe (orchestrator.py, alrededor de las líneas 14205-14250):** la app permite adjuntar imágenes (botón, arrastrar, pegar). Guarda hasta **4** en `imagenes/` con nombres `logo`, `fondo` o `imagen-N` según lo que diga el pedido, pide a Haiku una descripción breve de cada una (qué muestra, logo/foto/ilustración, 2-3 colores, unos 350 tokens de salida) y añade al pedido el bloque `[ARCHIVO ADJUNTO: imagenes del usuario]` con las rutas exactas. La guía del kit enseña a usarlas: logo en la cabecera, foto con `sn-foto`, fondo con `sn-hero-imagen`.
- **Hipótesis de debilidades (NO probadas; el banco no adjunta fotos):** no reduce ni comprime las fotos al copiarlas (una foto de celular pesa varios MB y puede llevar la ubicación GPS en sus datos EXIF); tope de 4 fotos; el sorteo de composiciones de dibujos choca con la regla de usar la foto; falta galería de fotos, tarjetas con foto y punto de enfoque; falta una capa oscura automática cuando la foto es el fondo del hero y el guardián no mide contra imágenes.
- **Bancos de fotos con API (términos leídos por un ayudante el 1-dic; en parte son resúmenes y la licencia de Unsplash y los Términos de Pixabay NO se pudieron leer):**
  - **Pexels:** uso comercial gratis según sus términos; 200 peticiones/hora y 20.000/mes; piden un enlace a Pexels (el crédito al fotógrafo se agradece); permite descargar una foto, prohíbe copias masivas; advierte que las fotos con personas reconocibles pueden necesitar consentimiento para uso comercial.
  - **Unsplash:** atribución obligatoria con enlace al fotógrafo; 50 peticiones/hora en modo demo y 1.000 en producción; obliga a enlazar sus URLs en vez de guardar la foto (la página dejaría de funcionar sin internet); admite una sola clave compartida mediante un servidor intermedio.
  - **Pixabay:** pide descargar las fotos a tu servidor primero y prohíbe el enlace permanente; 100 peticiones cada 60 s; respuestas con caché de 24 horas; atribución pedida amablemente; términos de uso comercial no verificados.
  - Todas piden una clave gratuita. Google Imágenes no sirve: no tiene API gratuita para esto y las fotos tienen derechos de autor.
- **Archivo creado:** `probar_bancos.py` (raíz del proyecto) comprueba si la red llega a esos dominios sin descargar fotos ni usar claves. **Todavía no se ha ejecutado.**
- **Decisión del usuario:** prefiere que cada persona **aporte sus propias imágenes**, que es lo que la app ya permite. El banco libre queda como opción futura.

### 9.140 Pendientes (1-dic, reemplaza a 9.132; REEMPLAZADO por 9.151)
- **Imágenes del usuario:** añadir al banco `--fotos carpeta` y medir cómo salen hoy páginas con fotos reales (el usuario debe dar 3-6 fotos); después reducir y limpiar las fotos al copiarlas (≈1600 px, compresión, quitar EXIF), subir el tope de 4, hacer que el sorteo elija composiciones con foto, galería y tarjetas con foto, y una capa oscura automática sobre fotos de fondo.
- **Bancos de fotos:** ejecutar `probar_bancos.py` y pegar la salida; solo si se retoma, elegir entre Pexels y Pixabay y leer las partes que faltan de sus términos.
- **Crítico visual** (un modelo con visión puntúa belleza y «parece plantilla»; ~0,2 centavos por página): propuesto, no aprobado.
- **Variedad del cuerpo de la página:** hoy solo varía el hero; las secciones de abajo (tarjetas, preguntas, planes) siguen repitiéndose. También más tipografías y paletas. Propuesto, no aprobado.
- **Banco del explorador y de negocio** (`explorar_v1` y `negocio_kit18`) y una corrida de las 8 páginas con la vara alta para fijar una nota de referencia nueva.
- **Pasos en vivo** probados en la app real con un pedido completo; **efecto visible de las ideas** (el vapor de la panadería es casi invisible); partículas y efectos táctiles en celular reales.
- **Pendientes viejos que siguen:** variedad medida (`generar --n 3` con y sin `SOVNODE_DIRECCION`, y `diversidad`), seguimiento «cambia el nombre por X» y costo del cierre con Haiku real, planetas 3D con Haiku real, ideas que no llegan al HTML (solo aviso), guía más corta por negocio, textos menos genéricos, restaurante con menú que apunta a secciones inexistentes.
- **Calidad de código del propio SovNode (observado, no medido):** `orchestrator.py` tiene unas 27.000 líneas, `sovnode_qt.py` unas 12.400 y `project_lane.py` unas 3.000; hay unas **800 copias `.bak_*`** mezcladas con el código y archivos `.new` sueltos. Sí existen pruebas (`test_*.py` en la raíz y en `tests/`, y `sovnode_patch/`), pero **no se corrieron en esta etapa**: no se sabe si los cambios del kit, de `parsear` y de `project_lane.py` las siguen pasando. Conviene correrlas y decidir qué ordenar antes de mostrar el proyecto en entrevistas.
- **Limpieza a mano:** `src/core/_patch_ojos/codigo_para_prueba.tgz` (tiene claves de API en `benchmark.py`; revocar esas claves además de borrar el archivo), `bench_paginas_out/prueba_falsa`, `bench_paginas_out/prueba_local_falsa`, y cerrar la ventana del servidor local.
- **Idea anotada, sin hacer (decisión del usuario): motor 3D low poly general** (ver 9.132 en el archivo anterior de esta serie; sigue vigente tal cual).


---

## 9.141 a 9.151: sesión del 2 de diciembre de 2026 (Exercism final, kit de arte, panel de progreso, proyectos de varios archivos, mapa del proyecto, costo y caché)

Niveles de certeza como arriba: **Verificado** = salió de una corrida real en mi PC con Haiku 5.5; **Simulación** = probado con modelo falso o capturas; **No verificado** = suposición.

### 9.141 Exercism (`poly_bench.py`): resultado final con retro guiada + reglas + 3 rondas
- Configuración final, 3 corridas de 34 ejercicios con Haiku 5.5: **31, 31 y 32 de 34**, costo aproximado de $0,033 a $0,040 por corrida. **Verificado.**
- El ruido entre corridas es de ±2 a 4 ejercicios: una diferencia de 1 o 2 aciertos no demuestra nada. `dot-dsl` se resolvió una sola vez (ronda 3); `paasio` y `rest-api` fallan siempre.
- Límite honesto: los 34 enunciados son públicos (posible contaminación del modelo) y son ejercicios chicos.

### 9.142 «Tronco cerebral artificial» y la mejora elegida: mandar más del error
- Opinión dada: la idea de valencia o «sentimiento» en una IA es teatro; lo que sí se puede medir son subconjuntos concretos (atención a la sorpresa, un solo foco a la vez). De los 4 principios se eligió **procesar solo la sorpresa**.
- Cambio hecho en `project_lane.py`: `_correr_sin_ventana` devuelve las **últimas 20 líneas** del error (antes 6), configurable con `SOVNODE_TRAZA_LINEAS` (por defecto 20). Copias `.bak_pre_traza` y `.bak_pre_traza_env`.
- Banco nuevo `bench_codigo_app.py` (30 casos con el lazo real de la app: `verificar`, 1 corrección, guardia `graves()`): 2/30 fallaron; **6 contra 20 líneas: sin diferencia medible** (inconclusivo, no se demostró que ayude). **Verificado** (corrida del usuario).
- Falso positivo arreglado: un laberinto con cadenas `#.` se tomaba por «sin escribir/TODO»; ahora `_tiene_sin_escribir` usa `tokenize` + `ast`.

### 9.143 Kit de arte para juegos 2D (`src/core/juegokit.js`, global `ARTE`, «SNARTE v1», 43 KB)
- Solo **herramientas**, sin enemigos ni personajes prefabricados (decisión del usuario; la primera versión traía personajes y se descartó, queda como `juegokit.js.bak_v1_prefab`).
- 6 estilos (plano, contorno, suave, neón, papel, píxel), temas con alias, paletas HSL generadas, y funciones `pintar`, `forma.*`, `trazo`, `sprite`, `patron`, `rellenar`, `cresta`, `salpicar`, `capa`, `parallax`, `emitir` y de HUD.
- Integración: `inyectar_arte` lo pega antes del primer `<script>` cuando la página usa `ARTE.*`; `quitar_kit` lo retira al editar; interruptor `SOVNODE_ARTE_KIT=0`. Los juegos 2D simples son HTML + canvas (`es_juego_simple_html`); pygame solo si se nombra.
- **No verificado:** si Haiku realmente usa el kit y si mejora los juegos. `bench_juegos.py` está escrito pero **no se ha corrido**. Low poly, gameplay y animaciones: discutidos, **no construidos**; el usuario decidió no enfocarse más en juegos.

### 9.144 Panel de progreso estilo Cowork
- Botón **«+» junto al cuadro de chat** y panel de **Progreso** (pasos en vivo, usado en la sesión, salidas) siempre completo al abrirse; la carpeta activa se elige dentro del panel (QSettings `workspace/activa`) y el chip de workspace se eliminó. La raíz del sandbox es la carpeta activa. Interruptor `SOVNODE_LISTA_CARPETAS=1`.
- Archivos: `src/ui/progreso_panel.py`, `src/core/sesion_eventos.py` (publicador/suscriptor), parches en `sovnode_qt.py`, `tools.py` y `web_search.py` (copias `.bak_pre_progreso` y `.bak_pre_progreso2`).
- Estado: probado con capturas y PyQt6 sin ventana (**Simulación**); **No verificado en la app real**. Errores ya corregidos: filas viejas pintadas encima, altura mal calculada, secciones cortadas.

### 9.145 Páginas de varios archivos: por qué solo salía `index.html` (arreglado)
- Causa: el bloque de herramientas en paralelo del orquestador **descartaba los `write_file` extra**. Ahora los ejecuta (hasta 12). Copias `.bak_pre_multiarchivo` y `.bak_pre_enlaces`.
- Además: `enlaces_rotos_html` (error si el HTML enlaza archivos que no existen) e `incrustar_hermanos` (la revisión de la página incrusta el css/js hermano; antes la revisión decía «ok» sin ver el css/js). **No verificado en la app real.**

### 9.146 Mapa del proyecto y edición en 2 pasos (`src/core/mapa_proyecto.py`, ~59 KB; banco `bench_mapa.py`)
- Qué hace: `construir_mapa` (símbolos, líneas, quién importa a quién) → el modelo **elige** archivos y funciones viendo solo el mapa (tope `MAX_ELEGIDOS=4`) → recibe solo esos trozos → parches SEARCH/REPLACE → `verificar` (sintaxis, imports, nombres usados que se borraron, enlaces rotos, `node --check`, prueba de import) → 1 reparación con tope de 2 archivos extra.
- Contra «todo» (el proyecto entero en una llamada), 2 repeticiones por pedido, pruebas automáticas (nada lo juzga el modelo). **Verificado:**
  - **Proyecto chico** (biblioteca de 11 archivos y tienda de 8; ~16 KB): mapa **16/16**, eligió bien 16/16, $0,0133; todo 16/16, $0,0153 (−13 %); el modelo vio 3.700 contra 13.700 caracteres; 2 llamadas contra 1.
  - **Proyecto grande** (`biblioteca_grande`, 61 archivos, 175 KB, hecho con `generar_proyecto_grande.py`, con módulos «trampa» como `multas_historial.py`, `isbn_utils.py`, `limites.py`): mapa **12/12**, eligió bien 12/12, $0,0266; todo **11/12**, $0,1010 (**−74 %**); entrada 18.500 contra 81.000 tokens. El único fallo de «todo» fue un `IndentationError` (1 caso de 12: puede ser azar).
- **Fallo del mapa descubierto con 61 archivos:** el texto del mapa se cortaba al final y desaparecían `prestamos.py`, `reportes.py`, `socios.py`. Arreglado: presupuesto de 7.000 + 150 por archivo pasado de 12 (tope 20.000), cada línea se acorta por igual, y se muestran primero clases y funciones. En proyectos chicos el mapa queda igual.
- **Pedido T5 (renombrar `buscar_por_autor`)**: con mapa tomaba 4 llamadas y 21.700 caracteres porque el mapa dice quién importa a quién, no quién llama a cada función. Arreglo: **apariciones exactas** (`apariciones()`): los nombres de código que menciona el pedido se buscan como texto en todo el proyecto y los archivos donde aparecen entran solos. Resultado: **2 llamadas, 4.885 caracteres, los 3 archivos correctos, 2/2.** **Verificado.**
- Otro arreglo: `revisar_contrato` daba falsas alarmas con ids de HTML y clases de CSS puestos en un `.js`.

### 9.147 Crear proyectos nuevos: plan con contrato contra una sola llamada
- `crear_con_plan` (plan JSON → un archivo por llamada → revisión del contrato → reparación) contra `crear_una_llamada`, 3 proyectos de 3 a 5 archivos, 2 repeticiones: **6/6 los dos**; el plan costó ~5,3 llamadas y ~$0,0019 contra 1 llamada y ~$0,0008 (≈2,4×). **Verificado.** Decisión: la creación normal queda en **una sola llamada**; el plan solo tendría sentido para proyectos que no caben en una respuesta (no medido).

### 9.148 Caché de la API: lo que parecía ahorro y no lo era
- Con el proyecto sin cambios entre pedidos, «todo con caché» bajó el costo **−53 %** en el proyecto chico ($0,0072 contra $0,0153, 16/16 los dos). En el grande, mapa con caché $0,0181 contra todo con caché $0,0217 (los dos 12/12).
- **Sesión real** (`bench_mapa.py --sesion`: 5 ediciones aplicadas una tras otra al mismo proyecto: T2, T5, T6, T4, T3; 1 repetición por modo): el caché leyó **0 %** en los 20 pedidos con caché, porque cada edición cambia el proyecto e invalida el prefijo; solo se paga la escritura (+25 %). **Verificado.**
  - Grande: todo $0,0393; todo con caché $0,0488 (+24 %); **mapa $0,0108 (−73 %)**; mapa con caché $0,0114. Los cuatro 5/5.
  - Chico: todo $0,0057; todo con caché $0,0066; mapa $0,0057; mapa con caché $0,0057. Los cuatro 5/5.
- Decisión: **caché apagado por defecto**. Regla de `editar_auto`: hasta 40.000 caracteres de código → una llamada con todo el código + lista de apariciones; más grande → mapa. **El umbral de 40.000 es una estimación mía, no medida.**
- Error propio: se dijo que el banco grande costaría ~15 centavos; costó ~4. En proyectos chicos casi no hay nada que ahorrar (~$0,001 por edición; domina la salida del modelo).
- Idea sin probar: ordenar los archivos de menos a más cambiados con varios puntos de caché para lecturas parciales. No recomendada por ahora.

### 9.149 Evaluación honesta del proyecto (conversación)
- Una interfaz que le manda pedidos a un modelo la arma casi cualquiera con una IA; lo poco común es el método: bancos con pruebas automáticas, repetición, y aceptar los resultados que contradicen (el caché del −53 %, el mapa cortado, el plan sin ventaja). Cifras con respaldo: Exercism 31 a 32/34; edición multiarchivo 12/12 y 5/5 con −73 % de costo en el proyecto grande; ~$0,001 a $0,002 por edición.
- No medido: calidad visual de las páginas, comparación con otras herramientas (el usuario decidió **no gastar dinero en compararse**; el costo en proyectos chicos es mayormente la tarifa del modelo: Haiku $0,10/$0,50 contra Sonnet $2/$10 por millón), uso real de la app a diario.
- Riesgos para entrevistas: poder explicar el código con sus propias palabras; archivos enormes (`orchestrator.py` ~27.000 líneas); clave de API escrita en `benchmark.py`; ~800 copias `.bak_*`. Propuesto, sin hacer: una página con **3 historias medidas** (hipótesis, prueba, resultado, qué cambié).

### 9.150 Biblioteca `awesome-design-md` (VoltAgent): opinión, sin implementar
- Solo se leyó el README (no los archivos): ~84 archivos `DESIGN.md` de marcas (Linear, Vercel, Notion, Stripe, Apple...), 9 secciones cada uno (tema, paleta con roles, tipografía, componentes, espaciado, sombras, qué hacer y qué evitar, responsive, guía para agentes). Licencia MIT; el README dice que no reclama propiedad de la identidad visual de ningún sitio (la MIT no cubre marcas registradas; no es asesoría legal). Tamaño por archivo: no confirmado.
- Propuesta (no aprobada): experimento chico con 5 estilos neutros comprimidos a ~1–1,5 KB, las mismas 6 páginas con y sin estilo, y el usuario como juez a ciegas. No ofrecer «como Nike/Apple» al usuario final; usar estilos genéricos.

### 9.151 Archivos nuevos o cambiados hoy y pendientes (reemplaza a 9.140)
- **Nuevos o cambiados:** `src/core/mapa_proyecto.py`, `bench_mapa.py` (modos `mapa`, `todo`, `todoap`, `todoc`, `mapac`, `auto`; opciones `--grande`, `--crear`, `--sesion`, `--dry`, `--solo`, `--modos`, `--pausa`), `generar_proyecto_grande.py`, `bench_mapa_proyectos/` (`biblioteca`, `tienda`, `biblioteca_grande`), `bench_codigo_app.py`, `bench_juegos.py`, `src/core/juegokit.js`, `src/ui/progreso_panel.py`, `src/core/sesion_eventos.py`; cambios en `project_lane.py`, `orchestrator.py`, `sovnode_qt.py`, `tools.py`, `web_search.py` (copias `.bak_*`; `mapa_proyecto.py.bak_pre_mapagrande` está en la copia de trabajo de la nube).
- **El mapa y `editar_auto` NO están conectados al chat de la app**; solo existen como módulo y banco. Siguiente paso propuesto: conectar `editar_auto` (con el umbral de 40.000 caracteres) y verificarlo en uso real.
- **Pendientes:** probar en la app real el arreglo multiarchivo y el panel de progreso; correr `python bench_juegos.py todo`; repetir los bancos con más repeticiones (2 por pedido y 1 por sesión es poco); decidir el experimento de `awesome-design-md`; crear la página de 3 historias medidas; correr las pruebas `test_*.py` (no se corrieron en esta etapa); los pendientes de 9.140 siguen vigentes (fotos del usuario, crítico visual, variedad del cuerpo de la página).
- **Limpieza a mano:** revocar las claves de API que están en `src/core/_patch_ojos/codigo_para_prueba.tgz` y la escrita en `benchmark.py` (pasarla a variable de entorno); borrar `bench_paginas_out/prueba_falsa`, `bench_paginas_out/prueba_local_falsa`, las carpetas de corridas simuladas (`benchmark_out/mapa_dry_*`, `benchmark_out/mapa_grande_dry_*`, `codigo_app_20261202_133102`); cerrar el servidor llama.cpp.


### 9.152 Piezas implementadas el 3 de diciembre: carril `editar_auto` conectado al chat y banco de estilos
- **`src/core/editar_auto_lane.py` (nuevo) + gancho en `orchestrator.py`** (copia `.bak_pre_editar_auto`; 11 líneas añadidas justo después de calcular `_grande` en `_project_lane`). **Apagado por defecto:** se enciende con `$env:SOVNODE_EDITAR_AUTO="1"`.
  - Condiciones para actuar: interruptor encendido, el pedido tiene un verbo de cambio (no es pregunta ni saludo), no trae adjuntos, no es «crear proyecto grande» y la carpeta tiene 3 archivos de código o más. Si falla cualquiera, devuelve `None` y la app sigue por el camino normal.
  - Trabaja en una **copia temporal** de la carpeta (el original no se toca) y usa `MP.editar_auto` (hasta 40.000 caracteres: una llamada con todo + apariciones exactas; más: mapa en 2 pasos). Solo si no queda ningún fallo ni error de la revisión devuelve los cambios como llamadas `edit_file`/`write_file`, que ejecuta el bucle normal; antes deja copia de cada archivo en `.sovnode_backups/`.
  - Prueba `test_editar_auto_lane.py` (**Simulación**, orquestador y modelo falsos): apagado no actúa; proyecto chico y grande devuelven la llamada y la prueba T1 pasa al aplicarla; una pregunta no actúa; el original queda intacto siempre. **No verificado con el modelo real ni dentro de la app.** Riesgos conocidos: puede gastar 1 o 2 llamadas y volver al camino normal si el cambio no queda limpio; el filtro de verbos es una heurística; `_call_llm_raw` no devuelve tokens, así que el costo de este carril no aparece en ningún banco.
- **`bench_estilos.py` (nuevo): experimento con `awesome-design-md`.** El usuario clona el repositorio; el script no baja nada. Comprime cada `DESIGN.md` a ~1.600 caracteres con reglas fijas, genera las mismas páginas con Haiku sin guía y con cada guía, y arma `comparar.html` para elegir **a ciegas** la mejor de cada pedido (el estilo se revela al final). Mide además cuántos colores hex de la guía aparecen en la página. Probado en **Simulación** con un repositorio de ejemplo inventado; **no corrido con el modelo real ni con los archivos verdaderos** (la estructura de carpetas del repositorio no se confirmó: el script busca archivos llamados `DESIGN.md` por nombre de carpeta). Costo estimado: ~$0,003 por página; 6 pedidos × 6 condiciones ≈ $0,10 a $0,15.
- Pendiente tras esto: probar `SOVNODE_EDITAR_AUTO=1` en la app real con un proyecto de varios archivos y revisar el log (`[EDITAR-AUTO]`); correr el experimento de estilos y juzgar a ciegas; decidir si `editar_auto` pasa a estar encendido por defecto.

### 9.153 (3-dic-2026) Biblioteca de estilos para variar las paginas (APAGADA por defecto)
- Objetivo de Stephen: que SovNode no haga siempre la misma plantilla. Se agregan muchos estilos ademas de los 12 temas del kit.
- `src/core/estilos_biblioteca.py`: convierte DESIGN.md (VoltAgent/awesome-design-md, MIT) a las variables del kit (--marca, --acento, --fondo, --texto, --suave, --borde, --tarjeta, --radio, fuentes). Corrige contraste (WCAG), ids neutrales est-001..., fuentes solo si estan en lista de Google Fonts.
- `generar_estilos.py`: se corre UNA vez -> `src/core/estilos/estilos.json` + licencia MIT.
- `project_lane.py` (backup `.bak_pre_estilos`): `direccion_creativa` sortea un estilo (coherente con "oscuro/claro" del pedido) y Python inserta `<style id="sn-estilo">` al guardar (`inyectar_extras`); `quitar_kit` lo quita al editar. Enciende: `SOVNODE_ESTILOS=1` (`SOVNODE_ESTILOS_PROB`=0.6 por defecto).
- Verificado SOLO en simulacion: 3 estilos (linear/notion/vercel), misma pagina renderizada clara y oscura en Chromium. NO medido con el modelo real ni con muchos estilos; revisar con bench_estilos/comparar.html antes de dejarlo encendido.

### 9.154 (3-dic-2026) Mensajes de error humanos
- `src/core/errores_humanos.py` (`humanizar`) traduce "[ERROR] ... HTTP 429/401/5xx, conexion, saldo, tamano, Ollama..." a "que paso + que hacer" (ES/EN) y deja "Detalle tecnico" al final. Solo cambia lo que se MUESTRA (sovnode_qt.py ~6500, backup `.bak_pre_errores`); el texto interno "[ERROR]" no se toca.
- Probado con 10 textos de ejemplo; NO visto en la ventana real. Las reglas de texto (p. ej. "credit balance") son mi suposicion de como responden las APIs: ajustar si un error real sale mal clasificado.

### 9.155 (3-dic-2026) Suite de tests: 14/14 OK
- `pytest` NO sirve para esta suite (son scripts con sys.exit); se corre cada `test_*.py` con `python`. Bucle PowerShell: `Get-ChildItem test_*.py | ForEach-Object { python $_.Name *> $null; "{0,-32} {1}" -f $_.Name, $(if ($LASTEXITCODE -eq 0) {"OK"} else {"FALLA"}) }`
- 4 fallaban (test_3d, test_parches, test_proyecto, test_seguimiento): NO por los cambios del 3-dic (fallaban igual con los backups). Causa: el modelo falso (`Fake`) de cada test no tenia `_pos_adjunto`, metodo que el orquestador agrego despues; el carril lo capturaba como "error interno" y devolvia None. Arreglo: `s._pos_adjunto = O.Orchestrator._pos_adjunto` en cada Fake (backups `.bak_pre_posadjunto`). Los 4 dan TODO OK.
- Esto prueba la logica con modelo falso; NO prueba la app real ni Haiku.

### 9.156 (3-dic-2026) Interfaz: animaciones de carga, carpeta vacia = chat, pasos humanos
- `sovnode_qt.py` (backups `.bak_pre_anim`, `.bak_pre_pensamientos`): `_NodeOrbitWidget` ahora tiene 5 estilos (orbita, pulso, barras, puntos, arco), uno al azar por respuesta; se dibujaron en imagen (offscreen), NO vistos en movimiento en la app.
- Sin carpeta asignada -> el codigo sale en el chat: `_sync_tool_sandbox_root` fija `orchestrator.workspace_has_folder`; `_workspace_tools_are_enabled` lo exige (default True; backup `orchestrator.py.bak_pre_sincarpeta`). Antes, con la lista vacia escribia en la carpeta de respaldo `workspace/`. Probado en simulacion (4 casos) + tests OK; no en la app real.
- `src/core/pensamientos_humanos.py`: el panel "Trabajo" muestra frases humanas ("Rumiando...", "Echandole un ojo a X"); el texto tecnico va en el tooltip; avisos/errores y el costo se muestran igual. Apagar: `SOVNODE_PASOS_HUMANOS=0`. Solo espanol; probado con 15 textos.

### 9.157 (3-dic-2026) Detector de tirones de la interfaz
- `src/core/lag_detector.py` + gancho en `main()` de sovnode_qt.py (backup `.bak_pre_lag`). ENCENDIDO por defecto (pedido de Stephen, 3-dic); apagar con `SOVNODE_LAG=0` (umbral `SOVNODE_LAG_MS`, 120; el log rota a `lag.old.txt` a los 2 MB). Un latido en el hilo de Qt + hilo vigilante: cuando la interfaz se traba, guarda en `logs/lag.txt` la pila (que codigo la bloquea). Objetivo: medir QUE causa los lagazos al enviar, en vez de adivinar. NO probado en la app real todavia.

### 9.158 (3-dic-2026) Recortador de sprites (herramienta aparte, aun NO conectada al chat)
- Idea de Stephen: que el usuario traiga sus graficos (hoja PNG con muchos sprites sobre fondo blanco, separados) y SovNode los recorte y los use en vez de dibujar figuras.
- `src/core/sprites.py` (Pillow, sin numpy): quita el fondo liso (modo `borde` = flood fill desde el borde: conserva blancos DENTRO del dibujo; modo `todo`), separa por huecos vacios (corte XY: filas y luego columnas), recorta bordes, come 1 px de halo, guarda `imagenes/sprite_NN.png`, `manifest.json` y `_contacto.png` (hoja numerada para revisar). `resumen_para_modelo()` arma el texto con rutas exactas para el pedido.
- `test_sprites.py` con hoja sintetica: 8/8 OK. NO probado con una hoja real de un juego.
- Limites: sprites que se tocan/solapan no se separan; fondos con degradado/ruido/JPG no se quitan bien; huecos blancos cerrados dentro de un dibujo (un anillo) quedan blancos en modo `borde`; no sabe QUE dibuja cada sprite (solo orden/tamano).
- Pendiente: conectarlo al chat (adjuntar hoja + pedido de juego -> recortar -> pasar el resumen al modelo -> el juego carga las imagenes).
- 3-dic (despues): probado con una hoja REAL que dio Stephen (600x383, personaje con 43 poses, 4 filas, fondo blanco). 1a version: 38 recortes (varias poses que se tocaban quedaban pegadas). Se agrego `_partir_anchos` (corta manchas mas anchas que 1.6x la mediana por el valle de columnas; las marca `"partido": true`). Resultado: 43 sprites en filas de 12/12/9/10, revisado a ojo en `_contacto.png`: todos limpios, fondo transparente. test_sprites.py 9/9. Limite: si el valle no es claro el corte puede quedar movido.

### 9.159 (3-dic-2026) Hoja de sprites conectada al chat (ENCENDIDO por defecto desde el 3-dic, pedido de Stephen; apagar: SOVNODE_SPRITES=0)
- `Orchestrator._sprites_para_juego` (backup `orchestrator.py.bak_pre_sprites`), llamado en run_turn ANTES de imagen->pagina: imagen adjunta + pedido de juego (`_JUEGO_SIMPLE_RE`) + carpeta asignada -> `sprites.procesar` a `<workspace>/imagenes/hojaN/` (no pisa); si hay < 3 dibujos (foto/logo) no hace nada. UNA llamada de vision (Haiku) sobre `_contacto.png` (ahora ordenada por filas F1, F2... con numeros) describe que animacion es cada grupo ("F1: 1-6 quieto; 7-12 golpe"). El pedido sigue al carril de proyecto con un bloque `[ARCHIVO ADJUNTO: hoja de sprites del usuario]`: rutas exactas, filas, descripcion y como cargarlos (canvas / pygame convert_alpha, voltear para mirar al otro lado, escalar).
- `test_sprites_chat.py` (modelo falso, hoja real de sprites_prueba/): 10/10. Suite completa OK (salvo test_ui_offscreen en la VM sin PyQt).
- NO probado con Haiku real: falta ver si la vision acierta las animaciones y si el juego usa bien los cuadros.
- 3-dic, 1a prueba REAL de Stephen ("hazme un plataformero para este personaje" + hoja): NO se recorto. Causa (log): el detector de juego usaba `_JUEGO_SIMPLE_RE` ("juego", "game"...) y "plataformero" no estaba; la imagen se fue al carril de vision (cortado a 900 tokens, "no tengo acceso a tu workspace"). En el 2o mensaje ("adelante, usa todos sus sprites") ya no habia imagen: Haiku invento 'sprites.png' con coordenadas falsas y cayo a formas simples. Arreglo (backup `orchestrator.py.bak_pre_sprites2`): `_es_pedido_con_sprites` (plataform, personaje, sprite, nivel, pelea, rpg... sin correccion de vocabulario) y `_rutas_para_sprites` (recuerda la imagen del turno anterior si el texto habla del personaje/sprites/imagen; se olvida tras usarla). test_sprites_chat.py 13/13. Falta repetir la prueba real.

### 9.160 (3-dic-2026) KIT DE PLATAFORMAS 2D (src/core/kit_juego/kit_plataformas.js) + conexion con la hoja de sprites
- 2a prueba real de Stephen: ya uso sus sprites (imagenes/hoja1) pero: personaje dibujado x2 (~130 px en 540) con hitbox fija 36x64 (lo que se ve y lo que choca no coinciden), cuadros que "tiemblan" (cada recorte centrado en su caja), vision que etiqueto mal (llamo "caer" a las poses tirado en el suelo) y escenario de rectangulos/triangulos. Stephen: "tenemos que hacerle una libreria".
- Kit (JS sin dependencias, ~520 lineas): `SNPlataformas.iniciar({contenedor, mapa, tema, personaje:{animaciones, alto}, vidas, textos})`. Mapa ASCII ('#' tierra con pasto automatico, 'B' ladrillo, '=' plataforma de paso, '^' pinchos, 'o' moneda, '?' bloque sorpresa, 'e' slime, 'P', 'F'). Escala automatica (alto en bloques), hitbox 55% del ancho del dibujo, alineacion por los PIES (sprites.py ahora guarda `pie_x`), colisiones por bloques con eje separado, coyote time, buffer de salto, salto variable, paso fijo 1/120, camara con anticipacion, 5 temas (pradera, atardecer, noche, cueva, nieve) con colinas parallax/nubes/sol/estrellas, texturas de bloques pintadas una vez, slimes que patrullan y no caen por bordes, particulas, sonidos WebAudio, pantallas, controles tactiles. Reservas de animacion (sin "correr" usa "caminar", etc.).
- 8/8 pruebas automaticas en Chromium (cloud): plataforma de paso, bloque ?, pared, subir saltando, aplastar enemigo, dano de lado, bandera, sin errores JS. Demo con el personaje de Stephen: `sprites_prueba/demo_plataformas/index.html`.
- Conexion (orchestrator, backup `.bak_pre_kitplat`): con hoja de sprites + pedido de juego, si `_usa_kit_plataformas` (por defecto si; no con python/pygame/otro motor o generos como pelea/shooter/carreras/puzzle/rpg) -> copia `sn_plataformas.js` al workspace, escribe `imagenes/hojaN/sprites.js` (pies), `_animaciones_kit` pide a la vision un JSON {quieto, caminar, correr, saltar, caer, herido, victoria} (respaldo: fila 1 quieto, fila 2 correr) y `_guia_kit_plataformas` le dice al modelo que SOLO escriba el html con el mapa, tema y textos. Apagar: SOVNODE_KIT_PLATAFORMAS=0. test_sprites_chat.py 16/16.
- NO probado con Haiku real: falta ver si escribe mapas jugables con las reglas y si la vision acierta las animaciones.

### 9.161 Seccion "Arte" (4-dic-2026)
Galeria de lo que SovNode crea. `src/core/arte_galeria.py` (datos: copia cada pieza a `arte/<id>/`, indice `arte/indice.json`, version si el archivo cambia, no toca el original al borrar), `src/ui/arte_panel.py` (ventana con tarjetas, filtros, buscador, Abrir / Carpeta / Quitar), boton "Arte" en la barra lateral de `sovnode_qt.py` (backup `.bak_pre_arte`). Se guarda solo en `_ofrecer_probar` cuando SovNode termina una pagina/juego/script (no si el usuario eligio "no probar"). Verificado: `test_arte_galeria.py` (15 pruebas) y la ventana en pantalla simulada (captura). NO verificado: arranque de la app completa con el boton nuevo.

### 9.162 Sistema de plugins + pantalla Plugins (4-dic-2026)
Plugins DECLARATIVOS (carpeta con plugin.json + instrucciones.md/archivos; nunca codigo que SovNode ejecute). `src/core/plugins_sov.py` (manifiesto, estado on/off en `plugins/estado.json`, `bloque_para(pedido)` que agrega instrucciones de los skills activos al pedido, instalar desde GitHub o .zip con revision previa), `src/core/plugins_incluidos/` (plataformas, sprites, estilos-paginas, piezas-3d de ejemplo), `src/ui/plugins_panel.py` (pantalla: buscar, Todo/Kits/Skills, interruptor, Agregar > GitHub/.zip con confirmacion, desinstalar), boton "Plugins" en la barra lateral. Orquestador: bloque `[PLUGINS]` antes del carril de sprites; `_plugin_activo()` hace que los interruptores de "plataformas" y "sprites" funcionen; `estilos_biblioteca.activo()` tambien respeta "estilos-paginas" (apagado por defecto, como antes). Backups `.bak_pre_plugins`. Seguridad: solo github.com, max 5 MB, sin .py/.exe/.bat, sin symlinks ni rutas `..`, sin `gestionado_por` en instalados. Verificado: `test_plugins_sov.py` (43), `test_sprites*.py` siguen OK, interruptores con el codigo real, pantalla en pantalla simulada (instalar, filtrar, apagar, rechazar zip malicioso, desinstalar). NO verificado: la app completa con los botones nuevos, descarga real de GitHub (sin red de prueba), efecto de un skill en la calidad de lo generado.

### 9.163 Ajustes rediseñados + plugins reales de Claude (4-dic-2026)
- **Ajustes** (`src/ui/ajustes_ui.py` + `_paginas_ajustes_nuevas` en sovnode_qt.py, parche `_deploy_4dic/parche_ajustes.py`, backup `.bak_pre_ajustes`): cada ajuste es una fila (nombre + para que sirve | control), grupos con separadores finos, titulo y frase por pagina, casillas dibujadas como interruptores con el acento del tema, navegacion con iconos y barra de acento. Mueve los controles existentes (no crea nuevos). `SOVNODE_AJUSTES_NUEVOS=0` vuelve al diseño viejo. Limite: los textos de las paginas no se traducen al cambiar de idioma en caliente (la navegacion si).
- **Arte y Plugins** pasan al panel izquierdo (bajo Crear/Buscar). Antes estaban en la barra vieja, que se esconde dentro de Ajustes: NO se veian (fallo mio del 4-dic, corregido).
- **Plugins reales**: `plugins_sov.py` lee el formato de Claude (`.claude-plugin/plugin.json`, `skills/**/SKILL.md` y referencias con frontmatter, `marketplace.json` con subcarpetas). Copia solo texto/imagenes; hooks, MCP, bin/, scripts: no se copian ni ejecutan (se listan como "no soportado"). Eleccion de skill: palabras del plugin en el pedido -> si hay varias skills, UNA llamada corta a Haiku elige (o por palabras si no hay nube) -> el texto de la skill (max 9000 caracteres) se agrega al pedido. Catalogo `plugins_catalogo.json` (Unity, Frontend design, Meshy, Superpowers, Playground, Skill creator, Math olympiad), sello "oficial" = cuenta oficial en GitHub, logos = avatar de GitHub bajado y cacheado en `plugins/_logos` (inicial de color mientras no hay).
- Pantalla Plugins v2 (`plugins_panel.py`, backup `.bak_v1`): Tus plugins / Mas usados / Flujos populares / Incluidos, interruptor y menu (que trae, ver en GitHub, desinstalar), Agregar desde GitHub (elige plugin si el repo es catalogo) o .zip.
- Verificado: `test_plugins_claude.py` 41 (incluye instalar los 7 repos REALES bajados en el VM: Unity 36 skills, Superpowers 15...), `test_plugins_sov.py` 43, `test_arte_galeria.py` 15, sprites OK; ventana principal real abierta en pantalla simulada (Ajustes, Plugins, Arte, cambio de idioma, reabrir Plugins con hilos activos). NO verificado: en Windows real; descarga de logos (bloqueada en la red de prueba); si las skills mejoran lo generado (falta benchmark); llamada real a Haiku para elegir skill.

### 9.164 Arte y Plugins como secciones de la ventana (4-dic-2026)
Pedido de Stephen: que no sean ventanas aparte sino secciones, como Artefactos/Plugins en Claude. La zona derecha es un QStackedWidget (`_vistas`: chat / arte / plugins, `_mostrar_vista`); Crear o elegir un chat vuelve al chat; las paginas se rehacen si cambia el tema o el idioma. Arte v2 (`arte_panel.py`, backup `.bak_v1`): titulo, pestañas Todo/Paginas/Juegos/Scripts/Imagenes, buscar, "Crea algo nuevo" (4 mosaicos de color por tipo que empiezan un chat con el pedido escrito) y tarjetas con miniatura dibujada (hoja con titulo y texto para paginas, codigo para juegos/scripts, la imagen para imagenes); clic = abrir, clic derecho = abrir/carpeta/renombrar/quitar. Plugins es la misma pantalla pero como pagina. Logos: ahora `github.com/<dueño>.png` (la direccion anterior daba el logo generico de GitHub a las organizaciones: lo vio Stephen en Unity/Anthropic/Meshy). Parche `_deploy_4dic/parche_vistas.py`, backup `.bak_pre_vistas`. Verificado en pantalla simulada con la ventana real (cambios de vista, mosaico -> chat con texto, cambio de tema). NO verificado en Windows.

### 9.165 Plugins: no se activaban con pedidos en ingles (4-dic-2026)
Prueba real de Stephen: "make a page with front end design plugin, a page for a gym" -> sin linea [PLUGINS]: el plugin Frontend design estaba instalado pero sus palabras eran solo en español ("pagina", "web"...) y "front end" con espacio no coincidia con "frontend". Arreglo: palabras en ingles en el catalogo, las palabras del catalogo valen tambien para plugins ya instalados (`palabras_de`), y nombrarlo activa el plugin aunque se escriba distinto (`_compacto`). Nuevo aviso en el log: "[PLUGINS] instalados: X; ninguno aplica a este pedido". Backups `.bak_pre_palabras`, `.bak_v1`, `.bak_pre_plgaviso`. La pagina del gimnasio de esa prueba se hizo SIN el plugin.

### 9.166 Langfix: todo en ingles con la interfaz en ingles (4-dic-2026)
`src/core/langfix.py` traduce AL MOSTRAR (no cambia lo que produce el codigo): ~120 reglas de frases completas de la Terminal con huecos para nombres/numeros, etiquetas ([CALIDAD]->[QUALITY]...) y un glosario de frases enteras (sin palabras sueltas, para no dejar "Spanglish"). Conectado en `_terminal_log` (toda la Terminal), cabecera y pasos del panel de trabajo (`pensamientos_humanos.py` ahora tiene version en ingles), "Worked Ns · N steps", "Last turn: ..." y el tooltip. Parche `_deploy_4dic/parche_langfix.py`, backups `.bak_pre_langfix`. Medido: en el log real de Stephen (corpus `_deploy_4dic/langfix_corpus.txt`) 24 lineas con español -> 1 (y esa es un falso positivo: ".sn-clases-lista"). En las ~134 plantillas de log solo-español del codigo quedan ~23, casi todas pares bilingues que ya eligen idioma al correr. `test_langfix.py` 11/11. NO cubierto: el log tecnico de Python (sovnode_debug.log, no se ve en la app), textos de errores raros, y las guias internas en español que van en el prompt (el modelo igual responde en el idioma del usuario).

### 9.167 Caja de chat y carpetas por chat (4-dic-2026)
- Sin el boton de la bocina (lectura en voz alta). Enviar es una flecha redonda DENTRO de la caja de texto, a la derecha; mientras SovNode trabaja se vuelve un cuadrado (detener). Es el mismo send_button/stop_button de siempre, movido dentro de la caja (`_boton_en_caja`), asi la logica de mostrar/ocultar no cambio. Iconos "flecha" y "cuadro" en `ajustes_ui.py`.
- Carpetas por chat: cada chat guarda las suyas (`carpetas`, `activa` en la sesion); entrar a un chat pone SUS carpetas y la raiz de herramientas en la suya; "Crear" deja la pantalla nueva sin carpeta y lo que se elija ahi queda en el chat nuevo; "Quitar la carpeta" solo la saca de ese chat. Al arrancar, el primer chat empieza sin carpeta y las guardadas pasan a "Carpetas recientes" en el menu "+". `SOVNODE_CARPETAS_POR_CHAT=0` vuelve a lo anterior. Limite: el indice de busqueda (RAG) sigue siendo uno solo para todos los chats; y los chats no se guardan al cerrar la app (eso ya era asi).
- Parche `_deploy_4dic/parche_entrada.py`, backups `.bak_pre_entrada`, `.bak_pre_flecha`. Verificado en pantalla simulada con la ventana real (posicion de la flecha, cambio a cuadrado, cambio de tema e idioma, carpetas entre 2 chats).

### 9.168 Kit web a medida (4-dic-2026)
`src/core/kit_dinamico.py`, llamado desde `project_lane.inyectar_kit`: cada pagina recibe solo el CSS y el JS del kit que usa. CSS: una regla queda si su selector puede encontrar algo (clases sn-*/atributos data-sn-* presentes en la pagina o agregados por el JS que queda; :where/:is valen si vale una opcion; :not no exige lo de adentro; temas solo el elegido; @keyframes solo si se usan). JS: cada funcion del kit queda si la pagina tiene algo de lo que ella busca (atributos data-sn-* y clases que consulta); init() llama solo a esas; si no queda ninguna, no se mete JS. Si algo no cuadra, kit completo. Al editar, el kit se quita y se recalcula ("todas las direcciones"). Log nuevo: "[KIT] a medida: X KB de 145 KB". `SOVNODE_KIT_DINAMICO=0` = kit completo. Backups `.bak_pre_kitdin`.
Medido: 35 paginas reales -> el kit pesa 43% del original en promedio (el juego slither.html: 145 KB -> 2 KB). Visual: 9 paginas comparadas en navegador (kit completo vs a medida, pagina entera con scroll): sin errores de JS y diferencias 0,00-0,25% de pixeles, dentro del ruido medido entre dos cargas del MISMO archivo (0,30%; 1,25% en el juego, que es aleatorio). Dos fallos encontrados y corregidos en el camino: :where(a,b) se trataba como "a Y b" (perdia colores del bloque de llamada a la accion) y la funcion de estructura se descartaba cuando buscaba una clase (.sn-cinta) ademas de atributos. `test_kit_dinamico.py` 47/47 (incluye node --check del JS de cada pagina).

### 9.169 (5-dic) Caja de chat 2: chip de carpeta, cola de mensajes, soltar archivos en toda la ventana

Pedido: ver la carpeta del chat dentro de la caja, poder escribir y "enviar" mientras SovNode trabaja (sale despues del turno), Enter para enviar, arrastrar imagenes/archivos a cualquier parte.

Hallazgos en los logs (sistema solar, 07:47): la pagina salio en el chat porque el chat NO tenia carpeta al enviar (la carpeta se anadio a las 07:48, ver ventana_fantasma.log). Es el comportamiento de 3-dic (sin carpeta -> codigo en el chat), pero no se veia. Bug real: Arte nunca guardaba nada (la carpeta arte/ no existia): cuando salia el panel "probar ahora o despues" (_probar_en_turno) se saltaba ARTE_G.guardar.

Cambios (src/ui/sovnode_qt.py via _deploy_5dic/parche_caja2.py; src/ui/pasos_proyecto.py):
- Caja sin barra de scroll (quedaba pegada a la flecha); el texto largo se mueve con la rueda.
- Chip con la carpeta del chat dentro de la caja, abajo a la izquierda (icono, nombre, "+N" si hay mas, "sin escribir" si el modo escribir esta apagado). Clic = menu de carpetas. Sin carpeta no hay chip.
- La caja y el "+" siguen activos mientras SovNode trabaja. Con texto aparece la flecha junto al cuadrado; Enter o flecha = EN COLA (barra encima de la caja: "En cola: «...» · se envia cuando SovNode termine", ✕ = vuelve a la caja). Al terminar el turno sale lo de la cola (sin preguntas de aclaracion); lo que se este escribiendo en ese momento no se pierde. Detener = la cola vuelve a la caja (no se manda sola).
- Enter ya enviaba (Shift+Enter = salto de linea); se comprobo con QTest.
- Soltar archivos: en cualquier parte de la ventana (ya estaba), ahora tambien mas tipos de texto/codigo (html, css, js, ts, java, c/cpp, cs, go, rs, lua, gml, xml, yaml, sql...), tope 1,5 MB; soltar en Arte/Plugins vuelve al chat; lo que no se puede adjuntar (pdf, zip, carpeta) se avisa en vez de no pasar nada. "+ > Adjuntar archivo" acepta imagenes Y archivos de texto.
- Arte: guarda tambien en el camino del panel "probar ahora o despues".
- Paso a paso: "Revision Python" -> "Revision del codigo" (tambien era para HTML); sin carpeta, "Guardado" dice "en el chat (sin carpeta)".

Verificado (offscreen en la nube, sim_caja2.py): 21/21 (Enter envia, en cola, sale al terminar, borrador conservado, detener devuelve la cola, soltar .html en el area del chat, soltar en Arte vuelve al chat, chip aparece/desaparece, pasos). verificar_sovnode.py tiene una seccion nueva "5b. Caja". NO verificado aun: en Windows real (arrastrar de verdad desde el Explorador, aspecto del chip y la barra).
Respaldo: src/ui/sovnode_qt.py.bak_pre_caja2, src/ui/pasos_proyecto.py.bak_pre_caja2, verificar_sovnode.py.bak_v1.

### 9.170 (5-dic) Biblioteca de estilos: 50 temas de Hallmark en lugar de awesome-design-md

Pedido: "introducir" Hallmark (github.com/Nutlope/hallmark, MIT) reemplazando lo parecido que teniamos. Evaluado tambien ui-ux-pro-max-skill (MIT): ninguno de los dos sirve instalado como plugin (dependen de ejecutar sus scripts y de leer varios archivos en pasos; SovNode hace la pagina en UNA llamada y nunca ejecuta codigo de plugins). Se toma el CONTENIDO de Hallmark dentro de SovNode.

Hallazgo: el estilos.json de awesome-design-md nunca se habia generado en la PC (la biblioteca estaba vacia). Ahora:
- `src/core/hallmark_temas.py` (nuevo): lee cada tema (frontmatter + tokens OKLCH), convierte OKLCH->hex (comprobado con rojo/blanco/negro/verde de referencia), mapea a las variables del kit (--fondo=paper, --texto=ink, --suave=paper-2, --borde=rule, --acento=accent, --marca=tinta si la postura es "restrained" o el acento si se lee como titulo), radio, peso y espaciado de titulos, enlaces de fuentes del propio tema (solo fonts.googleapis.com y api.fontshare.com), palabras clave en ingles + español escritas a mano (ES).
- Contraste: texto >= 4.5, marca >= 4.5, acento >= 3; si el color del tema no se lee como texto (amarillo sobre crema) se oscurece hacia la tinta conservando el tono, y el color original queda en --acento-vivo para RELLENOS (boton alterno, insignias, etiquetas, figuras del hero) con su tinta (--sobre-acento-vivo). 16 de 50 temas corregidos.
- `estilos_biblioteca.py` (backup .bak_pre_hallmark): `afines_al_pedido` elige el tema por el tema del pedido (peso por rareza de la palabra; palabras generales ignoradas): cafeteria->Vellum, gimnasio->Sport, clinica->Dose, API->Cobalt, meditacion->Ribbon, fotografia->Darkroom, sistema solar->Rim. Si nada encaja: sorteo de antes (SOVNODE_ESTILOS_PROB). Respeta "oscuro/claro" del pedido. Se agrega una linea de "caracter del tema" al pedido. NO se aplica una paleta de tono contrario a la pagina (pagina armada en noche/grafito + tema claro, o al reves): dejaba texto oscuro sobre un hero oscuro escrito a mano (visto en prueba).
- `generar_estilos.py` (backup): ahora lee hallmark/skills/hallmark/references/themes/*.md. `src/core/estilos/estilos.json` (50 temas, 35 claros / 15 oscuros) + LICENSE_hallmark.txt.
- Plugin incluido "Estilos de página": descripcion nueva; SIGUE APAGADO por defecto (se enciende en Plugins).
- NO se toma: texturas/componentes propios de cada tema, fotos de Hallmark, su linter (sloplint.mjs).

Verificado: test_estilos_hallmark.py 472/472 (en la nube y en la PC); test_plugins_sov 43, test_kit_dinamico 46 (34 paginas reales; antes 35, falta una pagina en workspace/, no relacionado). Render en Chromium de 8 paginas reales del kit con un tema aplicado: sin errores, sin scroll horizontal, 0 textos con contraste bajo (chequeo propio, salta textos sobre imagen). NO verificado: las fuentes (la nube no llega a Google Fonts: capturas con letra de respaldo), paginas generadas de verdad con un tema elegido de antemano, y si la calidad sube (falta comparacion a ciegas).

### 9.171 (5-dic) Preparar la subida a GitHub (repo Diaz012425/SovNode, sin cambios desde el 20-sep)

- El README publico decia "100% offline con Ollama"; hoy el uso real es Claude con clave propia (modo local oculto). README nuevo (ingles, backup README.md.bak_pre_5dic): que hace hoy, resultados medidos SOLO de la seccion 6 con su tamano de muestra, lo que se descarto con datos, como se construyo (IAs dirigidas por mi), privacidad. Imagenes en docs/capturas_readme/: pagina.png (pagina real de Haiku, cafeteria); FALTAN sovnode.gif y arte.png (las graba Stephen).
- GIFs viejos: 2 de 4 ni estaban en el repo (imagenes rotas) y los otros muestran la interfaz de septiembre: ya no se suben.
- `preparar_github.py` (nuevo) reemplaza la logica del .bat viejo (backup "Crear carpeta limpia para GitHub.bat.bak_pre_python"; el .bat nuevo solo lo llama). Lista de PERMITIDOS (src, tests, assets, fixtures, docs + archivos de raiz elegidos + bench_*.py/test_*.py), salta respaldos (.bak*, .pre_*, _backups, _patch_*, _deploy_*), datos del usuario (logs/, cloud_raw, capturas, *.db, *.wal, *.faiss, *.jsonl, plugins/estado.json) y resultados de benchmarks (*_out). Resultado: 197 archivos, ~8.5 MB (antes el .bat habria copiado logs de 8.5 MB y benchmarks de ~190 MB).
- Revision de claves: encontro una clave de Anthropic escrita dentro de benchmark.py (no esta en la historia publica del repo: revisados los 12 commits). En la COPIA se vacia ("") y la copia se vuelve a revisar; si quedara alguna, se borra la copia. El archivo original NO se toco. Avisa tambien rutas C:\Users\<usuario> (4 archivos) y si el README usa imagenes que no existen.
- Verificado: simulacion en la PC (sin escribir), prueba con carpeta falsa en la nube (clave vaciada, respaldos fuera, .gitignore creado). NO verificado: la copia real en Windows ni la subida.

### 9.172 (5-dic) GitHub: sin GIFs, CHANGELOG y resumen del cambio

- Sin GIFs ni arte.png (Stephen hara videos editados despues): el README solo usa docs/capturas_readme/pagina.png y enlaza CHANGELOG.md.
- `CHANGELOG.md` (nuevo, ingles): que cambio desde el 20-sep, por etapas (mediados de nov, fines de nov, diciembre).
- `preparar_github.py` ahora compara la copia con la version de GitHub (`--repo RUTA`, o el clon de GitHub Desktop en Documentos\GitHub\SovNode, o la baja con git a una carpeta temporal), mete el tamano del cambio en el CHANGELOG de la copia y escribe en el Escritorio `CAMBIOS_PARA_GITHUB.txt` con titulo y descripcion para pegar en GitHub Desktop.
- Probado en la PC (VM, carpeta de prueba fuera del proyecto, contra un clon del repo publico): 141 archivos nuevos, 15 cambiados, 4 borrados (los GIFs), lineas +49.397 / -652 (aprox.: se cuentan por contenido), copia de 8.8 MB, sin claves (la de benchmark.py quedo vacia; solo queda el texto "sk-ant-" del comentario de ayuda).
- La historia de git queda como estaba (12 commits) + 1 commit nuevo con todo: los cambios desde septiembre no se hicieron con git, asi que no se pueden separar en commits individuales.

### 9.173 (5-dic) "Limpiar carpeta de GitHub.bat"

- Stephen corrio la copia limpia con la version anterior del script (sin CHANGELOG) y despues abrio SovNode DESDE la carpeta MonolitoPersonal-GitHub: aparecieron logs/, sovnode_memory.db, sovnode.wal, *.faiss, sovnode_debug.log y __pycache__ (64 archivos que no deben subirse).
- `preparar_github.py --limpiar CARPETA [--simular]` (backup .bak_pre_limpiar): deja solo lo que pasaria las mismas reglas de la copia limpia; el resto NO se borra, se MUEVE a Escritorio\SovNode-quitados-FECHA con las mismas rutas. Nunca toca .git. Vacia claves de API escritas y revisa al final.
- `Limpiar carpeta de GitHub.bat` (en MonolitoPersonal): muestra primero la lista (simulacion), pregunta S/N y luego mueve. Doble clic = Escritorio\MonolitoPersonal-GitHub; o arrastrar otra carpeta encima.
- Arreglo: rehacer la copia limpia ya NO borra la carpeta .git del destino (antes hacia rmtree de todo: si esa carpeta fuera el clon del repo, se perdia la historia).
- Probado en una copia de la carpeta real (fuera del proyecto): 64 sacados, 197 se quedan, .git intacto, segunda pasada = 0 por sacar.

### 9.174 (5-dic) Repo solo con la estructura de la app

- Pedido: fuera del repo los benchmarks, la regresion, los tests y sus datos. `preparar_github.py` (backup .bak_pre_estructura): carpetas src, assets, docs; en la raiz solo app.py, build.py, requirements.txt, LICENSE, README, CHANGELOG, SovNode.spec, logo.ico, modelfile, Iniciar SovNode.bat, juego_ayudas.py, ursina_ayudas.py, runtime_check.py (la app usa estos tres), sovnode_log_viewer.py, sovnode_wal_monitor.py, generar_estilos.py, verificar_sovnode.py. Queda fuera tambien benchmark.py (el de la clave). Resultado: 128 archivos, 7.5 MB.
- README y CHANGELOG dicen que las herramientas de medicion se quedan fuera del repo. verificar_sovnode.py salta los tests que no esten.
- `Limpiar carpeta de GitHub.bat`: usa SIEMPRE el script de MonolitoPersonal (Stephen lo copio a la carpeta de GitHub y corria un preparar_github.py viejo: "unrecognized arguments: --limpiar"); si esta dentro de la carpeta de GitHub, limpia esa carpeta. Probado en una copia de la carpeta real: 133 sacados, 127 quedan, sin claves.

### 9.175 (5-dic) Ventanitas que parpadeaban al arrancar

- Causa (vista en logs/ventana_fantasma.log a las 07:42:38 y reproducida offscreen): 14 filas de Ajustes (`ajustes_ui.Fila`, del rediseño del 4-dic) se mostraban como ventanas SUELTAS: `Fila.__init__` y `_Sigue` hacian setVisible(True) antes de que la fila tuviera padre. Arreglo (`ajustes_ui.py`, backup .bak_pre_fantasmas): `_mostrar()` solo anota la visibilidad si la fila no tiene padre; `_aplicar_visible()` la aplica al entrar en su grupo o pagina. Antes 14 ventanas antes de la principal, ahora 0; la visibilidad final de las filas en Ajustes es identica (comparada antes/despues).
- Empaquetado (SovNode.spec console=False): cada subproceso de consola (powershell de voces al arrancar, tasklist, node --check, revision de juegos, run_cmd) abriria una ventana negra un instante. `sovnode_qt.py` (backup .bak_pre_fantasmas) reemplaza subprocess.Popen en Windows por una version que agrega CREATE_NO_WINDOW, salvo si se pidio CREATE_NEW_CONSOLE o DETACHED_PROCESS. Probada la logica de banderas; NO probado en un .exe empaquetado.
- verificar_sovnode.py: prueba nueva "sin ventanas sueltas al arrancar".

### 9.176 (5-dic) build.py sin SovNode.spec
- Stephen quito SovNode.spec de la carpeta de GitHub. `build.py` (backups .bak_pre_python, .bak_pre_sinspec): si no hay .spec arma las mismas opciones por linea de comandos (--windowed, icono, rutas de src) y AGREGA los archivos de datos que los modulos leen junto a si mismos (webkit.css/js, iconos, temas, estilos/, kit_juego/, plugins_incluidos/, sovnode3d.js, juegokit.js...): el .spec viejo solo incluia logo y fuentes, asi que en el .exe el kit web probablemente no cargaba (NO verificado). Si hay .spec, se usa como antes. Tambien avisa si se corre con un Python sin PyQt6 (paso con el Python de uv).
- Pendiente conocido: orchestrator busca juego_ayudas.py / ursina_ayudas.py / runtime_check.py en la raiz del proyecto; en el .exe esa ruta no existe (juegos pygame y 3D). NO verificado ni arreglado.

### 9.177 (6-dic) Extension de VS Code: Haiku 5.5, aviso de 100k, apariciones exactas y revision de contrato
- Carpeta `C:\Users\steph\Desktop\SovNode-extension-main` (version 0.29.4 -> 0.30.0). Respaldos `.bak_pre_haiku55` y `.bak_pre_lane` (sacarlos antes de `vsce package`).
- `pricing.js`/`models.js`: `claude-haiku-5-5` ($0.10/$0.50 por millon) con recargo x5 si el prompt de una llamada pasa de 100k tokens (`longPromptAbove`/`longPromptMult`). `turn.js` avisa a partir de 80k. Probado con Node (7 casos de costo).
- Nuevo modulo `lane/` (JS puro, sin VS Code): `apariciones.js` (portado de `apariciones` de mapa_proyecto.py) y `contrato.js` (portado de `verificar`: nombres quitados que otro archivo usa, `from X import a` roto, imports JS y enlaces HTML rotos). 11 pruebas `node --test lane/test/lane.test.js` OK. En `bench_mapa_proyectos` (biblioteca, biblioteca_grande, tienda): 0 falsas alarmas; "renombra buscar_por_autor" encuentra catalogo.py, cli.py, reportes.py; un renombre a medias simulado en memoria avisa cli.py:12 y reportes.py:18. **Verificado** fuera de VS Code.
- Conectado en `turn.js`: apariciones en `prepareContext` (max 6 archivos, 60k car. por archivo, 120k total) y contrato en `verifyAndFix` (entra por la misma correccion que un error de sintaxis). Settings `exactAppearances` y `contractCheck`. **NO verificado** dentro de VS Code.
- Pendiente: edicion en 2 pasos (mapa) y proyecto chico en una llamada.

### 9.178 (6-dic) Destilacion de la decision "preguntar antes de crear" (aclaraciones.decidir)
- Carpeta `destilar_aclaraciones/` (fuera de GitHub): `generar_pedidos.py` (288 pedidos nuevos por plantillas, solo los que pasan `vale_llamar`), `etiquetar_con_haiku.py` (profesor = Haiku 5.5 con el mismo prompt de la app; tambien etiqueta los 77 de oro), `entrenar_y_medir.py` (alumno = TF-IDF de caracteres + regresion logistica).
- Medido (corrida de Stephen, 365 llamadas): costo estimado $0.0606 (~$0.00017 por decision; 215.752 tokens de entrada y 77.959 de salida), 0 respuestas inservibles; latencia de Haiku mediana 1.340 ms, p90 2.761 ms. Alumno: 0,06 ms.
- Acuerdo alumno-profesor: 94% en pedidos generados no vistos (5 partes); 83% (64/77) en los 77 escritos a mano. Las plantillas no se parecen del todo a pedidos humanos.
- Hallazgo: en los 77, "permitido preguntar" no es "debe preguntar". Falsas alarmas / callados: reglas 2/0, Haiku 1/26, alumno 1/27. Haiku pregunto en 69 de 288 pedidos nuevos: casi nunca pregunta en paginas y apps cortas, como pide su prompt ("un detalle que se arregla despues NO justifica preguntar"). El banco y el prompt tienen politicas distintas.
- Decision de Stephen: **se queda el profesor** (Haiku sigue decidiendo en SovNode, sin cambios). El alumno NO se conecta. Ahorro posible si se conectara: ~$0.00017 y ~1,3 s por pedido de crear (<2% del costo de un turno de pagina).
- Idea pendiente: etiquetar pedidos reales (sovnode_memory.db, con permiso) para mejorar el 83%.

### 9.179 (6-dic) "El mejor de 3" de Haiku 5.5 contra 1 de Sonnet 5.5 (paginas)
- `bench_paginas.py generar` acepta `--modelo` (respaldo `.bak_pre_modelo`). Nuevo `mejor_de_3.py`: elige la mejor de 3 de Haiku por la nota automatica, compara con Sonnet y escribe `bench_paginas_out/ciego.html` (votacion a ciegas con capturas).
- Corridas: `haiku_x3` (8 pedidos x 3, $0.0687) y `sonnet_x1` (cancelada por costo despues de 7 pedidos, $0.5458; `gastos.json` reconstruido de la consola). Mismo prompt, mismo post-proceso, `--semilla 1`. Medidas en Chromium de la nube (sin Google Fonts: las capturas usan letras de reserva).
- Nota automatica media (7 pedidos en comun): Haiku 1 pagina 97.0 | Haiku mejor de 3 99.3 | Sonnet 95.6. Costo: Haiku 1 pagina $0.0213 | Haiku 3 paginas $0.0601 | Sonnet $0.5458 (el mejor de 3 cuesta el 11% de Sonnet). Sonnet escribio 5.5k-7.9k tokens por pagina (Haiku 4.0k-5.9k).
- Defectos de Sonnet: textos cortados en tarjetas sn-card-h (tienda 24, clinica 3), botones < 40 px en celular, saltos de titulo. Probable: el kit y el prompt estan afinados para Haiku. NO probado.
- Limites: 1 corrida, 7 pedidos; la nota mide defectos objetivos, no gusto. Falta el voto a ciegas de Stephen.
- Error de estimacion propio: se dijo ~40-45 centavos por 8 paginas de Sonnet; fueron ~7.8 centavos por pagina (escribio mas de lo supuesto).

### 9.180 (6-dic) Que escribe el modelo a mano, y primeras PIEZAS de lista
- Analisis gratis de las 31 paginas de 9.179 (sin el kit inyectado): Haiku = 66% etiquetas/atributos, 24% texto visible, 9% CSS propio, <1% SVG/comentarios; Sonnet = 61/24/13/2. En las listas, la parte repetida por elemento: catalogo 59%, FAQ 47%, galeria 44%, opiniones 43% (en 23 de 24 paginas), equipo 39%.
- Rareza sin resolver: el HTML del modelo mide ~9.300 car y costo ~5.000 tokens de salida (1,8 car/token). Parte es PLAN y RESUMEN; desde ahora `bench_paginas.py` guarda SIEMPRE la respuesta cruda (`<pagina>.respuesta.txt`) y cuenta piezas por pagina.
- Juegos pygame (29 de los bancos, ~206 lineas cada uno, 19 ya usan juego_ayudas): ~63% logica propia, 18% constantes, ~20% esqueleto (arranque, eventos, HUD, dibujo). Heuristica por lineas, aproximada. Conclusion: en juegos las piezas ahorrarian mucho menos que en paginas.
- NUEVO `src/core/piezas_web.py`: `<sn-opiniones>`, `<sn-preguntas>`, `<sn-tarjetas>` (una linea por elemento, campos con |), expandidas al HTML exacto del kit dentro de `project_lane.parsear` (antes del kit a medida, iconos y revision). Manual de 671 car agregado a la guia del kit en `diseno_web` (ES/EN). Apagar: `SOVNODE_PIEZAS=0`. Respaldos `.bak_pre_piezas`, `.bak_pre_crudo`.
- Verificado: `test_piezas_web.py` 17/17; pagina de prueba por el carril real abierta en Chromium: 3 tarjetas con iconos y etiqueta, carrito suma (1, $3.50), carrusel de 3 opiniones con estrellas igual que el HTML a mano, FAQ abre, 0 errores JS.
- NO verificado: que Haiku use las piezas, cuantos tokens ahorra de verdad y si la nota/aspecto se mantienen. Siguiente: 8 paginas con Haiku (~2-3 centavos) y comparar con haiku_x3.

### 9.181 (6-dic) Piezas v1: Haiku las ignoro (0/8) -> v2 dentro de la guia
- Corrida `piezas_v1` (8 paginas, $0.0238, nota media 96.9): **0 piezas usadas en 8 paginas**, aunque escribio listas donde servian (opiniones, preguntas, 9-24 tarjetas). Salida media 5.042 tok (haiku_x3: 5.207; diferencia de ruido).
- Causa probable: el manual iba al final de un prompt de 21.580 car, despues de una guia que muestra el HTML completo de tarjetas, opiniones y preguntas; el modelo copia el ejemplo detallado (misma leccion que las secciones contradictorias de noviembre).
- Respuesta cruda (ahora guardada): ~2,2 car por token; plan ~10%, codigo ~82%, resumen ~8% de los caracteres. El misterio de 1,8 car/token era eso: este HTML con espanol tokeniza caro, y plan+resumen pesan ~18%.
- v2: `piezas_web.reescribir_guia` CAMBIA las lineas de Tarjetas, Preguntas y Opiniones de la guia del kit por la pieza (una sola forma; HTML a mano solo para tarjetas especiales), y `recordatorio_kit` (final del pedido) nombra las piezas. Prompt de sistema 21.580 -> 20.954 car. Respaldos `.bak_v1`, `.bak_pre_piezas2`. test_piezas_web 18/18. NO medido todavia.

### 9.182 (6-dic) Piezas v2: Haiku SI las usa; ahorro real chico y 3 defectos arreglados
- Corrida `piezas_v2` (8 paginas, $0.0230): piezas usadas en 8/8 paginas (18 en total). Salida media 4.842 tok (v1 5.042, haiku_x3 5.207: -4% / -7%). Nota media 95.1 (v1 96.9).
- Lo escrito en piezas: 6.621 car que equivalen a 17.112 car de HTML (~10.500 car ahorrados, ~4.800 tokens estimados a 2,2 car/token, ~600 por pagina). La baja MEDIDA fue de solo ~200-365 tokens por pagina: o es ruido (1 corrida por version; entre pedidos varia +-600) o el modelo gasta lo ahorrado en otra parte. NO resuelto.
- Sigue a mano: planes (3 paginas), galeria (1), tarjetas de la barberia (12, dentro de pestanas).
- La nota bajo por 3 defectos, ninguno del modelo: (1) MIO: las tarjetas sin carrito enlazaban a #contacto aunque no existiera -> ahora van a la seccion de contacto/reservas/inscripcion que exista, o sin boton; (2) KIT: los puntos del carrusel tenian zona de toque de 31 px (la revision pide 40) -> borde 16px = 41 px; (3) KIT: sn-card-h con columna de arte fija de 150px cortaba el texto en tarjetas de ~250px -> clamp(72px,34%,150px) desde 561px. Verificado en Chromium (puntos 41x41, tarjetas 84+163 px sin corte, enlace a #contacto real). test_piezas_web 19/19. Respaldos `.bak_v2`, `webkit.css.bak_pre_piezas3`.

### 9.183 (6-dic) Modo arquitecto configurable (Ajustes > Modelo)
- `project_lane.py`: `SYSTEM_ARQUITECTO_ES/EN` (plan de max 20 lineas: objetivo, estructura, estilo, textos, detalles unicos, cuidado; sin codigo; el arquitecto NO recibe la guia del kit), `prompt_arquitecto`, `plan_para_escritor` (va al FINAL del pedido del que escribe: el prompt de sistema no cambia y su cache se conserva), `ARQUITECTO_MAX_TOKENS=1500`, `SOVNODE_ARQUITECTO=0` lo apaga siempre.
- `orchestrator.py`: `architect_enabled` (apagado por defecto), `architect_model` (por defecto claude-sonnet-5-5), `_plan_arquitecto()` llamado en `_project_lane` justo antes de la llamada principal. Usa el modelo del arquitecto solo durante su llamada (mismo patron que run_turn_small; las llamadas a la nube usan `cloud_model_id`, no `target_model`). Se salta si esta apagado, si no es Nube o si el arquitecto es el mismo modelo; si falla, el turno sigue sin plan. Etiqueta de costo "Arquitecto". Comentarios de precios de Haiku 5.5 y Sonnet 5.5 marcados como confirmados en la tabla oficial.
- `sovnode_qt.py`: grupo "Modo arquitecto" en Ajustes > Modelo con interruptor y selector (`_AnimCombo`, el mismo control que Proveedor); el selector ofrece los mismos modelos que el de la caja del chat; se guarda en QSettings (`cloud/architect_enabled`, `cloud/architect_model`).
- `bench_paginas.py generar --arquitecto MODELO`: misma logica que la app; guarda `<pagina>.plan_arquitecto.txt` y suma su costo.
- Verificado: logica con llamada simulada (apagado / encendido / mismo modelo / error de API / modo local; el modelo se restaura siempre); interfaz offscreen: el grupo se ve en Ajustes > Modelo con el mismo estilo, encender y elegir Opus guarda y llega al orquestador; verificar_sovnode 18/18. Respaldos `.bak_pre_arquitecto`.
- NO medido: costo real y calidad de paginas con arquitecto. Estimado ~1,1 centavos por pagina (Sonnet planea + Haiku escribe) contra ~7,8 de Sonnet solo.

### 9.184 (6-dic) Primera medicion del modo arquitecto (Sonnet planea, Haiku escribe)
- Corrida `arq_sonnet` (8 paginas, `--semilla 1`): $0.1563, **$0.0195 por pagina** (estimado mio: ~$0.011; me equivoque por ~2x). Por pagina: Haiku ~$0.0033-0.0057 + arquitecto ~$0.014-0.016.
- El plan salio de 2.900-3.250 car y 20-30 lineas (se pedian max 20): el arquitecto escribe mas de lo previsto. Y con el plan, Haiku escribe paginas MAS largas: 5.871-9.144 tok de salida (sin arquitecto ~4.800), 229-376 lineas, y usa menos piezas (1-2 por pagina).
- Nota automatica: media 94.8 (8 paginas); en los 7 pedidos comunes 95.3 contra Sonnet solo 95.6 y Haiku solo 97.4 (piezas_v2 95.1). Defectos nuevos: "pagina casi solo texto" en 5 de 8 y enlaces href="#" (app: 7).
- Conclusion provisional: cuesta ~25% de Sonnet solo pero ~6x Haiku solo, y NO mejora la nota de defectos. Falta lo decisivo: el voto a ciegas (arquitecto contra Sonnet y contra Haiku solo). Si no se ve claramente mejor, se deja apagado (ya viene apagado por defecto). Si se ve mejor: plan mas corto (tope ~600 tokens) para bajar su costo a la mitad.

### 9.185 (6-dic) Arquitecto Haiku + escritor Haiku: no mejora
- Corrida `arq_haiku` (8 paginas): $0.0363, $0.0045 por pagina (Haiku solo con piezas, piezas_v2: $0.0029; +55%). Salida media 6.647 tok (piezas_v2: 4.842). Nota media 94.6 (piezas_v2 95.1; haiku_x3 97.3).
- Mismo patron que con Sonnet de arquitecto (9.184): el plan hace paginas mas largas, con mas enlaces href="#" (6 de 8 paginas) y mas "pagina casi solo texto". Planear aparte sube la ambicion (mas secciones y contenido), no la calidad medida.
- Decision: el modo arquitecto queda APAGADO por defecto y se mantiene la regla de saltarlo si es el mismo modelo. Sigue disponible en Ajustes para quien quiera probar con Sonnet/Opus. Falta el voto a ciegas (no hecho); sin el, la evidencia es solo la nota automatica.

### 9.186 (6-dic) Piezas de lista ELIMINADAS (decision de Stephen)
- Motivo: ahorro medido chico (4-7% de salida, dentro del ruido de 1 corrida) y riesgo de mas errores. Se quito todo el enganche de `project_lane.py` (guia del kit, expansion en `parsear`, recordatorio); la guia vuelve a mostrar el HTML de tarjetas, opiniones y preguntas (prompt de sistema de vuelta a 20.909 car). `piezas_web.py` y `test_piezas_web.py` movidos a `_to_delete/piezas_6dic/` (no borrados). Respaldo `project_lane.py.bak_pre_quitar_piezas`.
- Se QUEDAN (sirven a todas las paginas): los arreglos del kit de 9.182 (puntos del carrusel de 41 px, columna de arte de sn-card-h flexible) y, en `bench_paginas.py`, la respuesta cruda guardada siempre (el conteo de piezas queda en 0).

### 9.187 (6-dic) Arquitecto v2 + calidad base del turno
- Arquitecto v2 (`project_lane.py`): plan con formato fijo de max 12 lineas (OBJETIVO, ESTILO, SECCIONES 4-7 "N. nombre -> componente -> contenido", BOTONES con destino, CUIDADO), reglas (cada seccion con algo visual, sin relleno, ningun boton sin destino), `ARQUITECTO_MAX_TOKENS` 1500 -> 700, y en paginas web recibe la LISTA de componentes del kit (~400 car., no la guia). `limpiar_plan`: max 7 secciones, 14 lineas, 1.800 car. cortando por lineas enteras. Al que escribe: secciones del plan en ese orden, sin agregar otras, componente mas parecido si no existe, PLAN propio de 1 linea. `_plan_arquitecto(..., web=...)` en orchestrator y `--arquitecto` del banco pasan el vocabulario.
- Calidad base (TODAS las paginas, con o sin arquitecto): `recordatorio_kit` agrega "cada boton y enlace a una seccion que exista, al formulario o a WhatsApp, nunca href=#; redes sin direccion real no van como enlace; cada seccion con algo visual". Nueva red de seguridad `_rev_enlaces` dentro de `revisar_pagina`: un href="#" cuyo texto dice a donde va (reservar, contacto, descargar, planes, inscribirse, carta...) apunta a esa seccion si existe; redes sociales y textos legales sin direccion pasan a texto (span con la misma clase) y se avisa.
- Verificado sin gastar: sobre las paginas YA generadas hoy, href="#" arq_haiku 10 -> 0, arq_sonnet 14 -> 7 (los 7 que quedan no dicen a donde van y se siguen avisando), piezas_v2 0 -> 0. Casos sinteticos OK. Logica del arquitecto con llamada simulada: manda el vocabulario, tope 700, restaura el modelo. Respaldos `.bak_pre_arq2`.
- NO medido: costo y calidad del arquitecto v2 ni el efecto del recordatorio nuevo en paginas generadas.

### 9.188 (6-dic) Ahorro de salida: lo que Python deduce, el modelo no lo escribe
- PLAN: los prompts de pagina piden 1-2 lineas (antes 2-4) y CALIDAD con 4-6 criterios (antes 6-10). ARTE e IDEAS no se tocaron (ayudan a la calidad).
- RESUMEN: el modelo escribe SOLO 2 vinetas (lo que quedo de ejemplo/simple + controles si es juego; siguiente mejora). `resumen_auto` pone titulo (del <title>), secciones (h2), que funciona (carrito, formulario, abierto ahora, filtros, FAQ, carrusel, planes, pestanas, WhatsApp con numero de ejemplo) y como abrirlo; en .py, `pip install` de librerias conocidas y `python x.py`. `unir_resumen` junta los dos (en los 2 sitios del carril de proyecto en orchestrator). Aplica a paginas y a programas (SYSTEM_WEB_* y SYSTEM_*).
- CABECERA: la guia del kit pide solo la marca; las secciones que van al menu llevan `data-sn-nav="Texto corto"`. `completar_menu` (en `parsear`, antes del kit a medida) arma `sn-burger` + `sn-nav` con esas secciones (max 5); sin data-sn-nav usa el h2 corto o el id legible. Si la pagina ya trae <nav>, no toca nada (ediciones).
- SANGRIA: el recordatorio del kit pide HTML sin sangria.
- Verificado sin gastar: en las 8 respuestas de piezas_v2 (quitandoles el menu), el menu armado por Python enlaza solo a ids que existen (0 rotos) y se parece al del modelo; en Chromium el menu se ve en PC sin desborde, el enlace lleva a su seccion y en celular el boton lo abre; resumen automatico correcto en pagina y en juego .py; verificar_sovnode 18/18. Respaldos `.bak_pre_ahorro`.
- NO medido: cuantos tokens ahorra de verdad. Estimado 15-20% de la salida.

### 9.189 Medicion de "ahorro de salida" (base_v2) y arquitecto v2 (arq2_haiku) — 6 dic
Medido en navegador real (Playwright, mismo bench_paginas.py), 8 paginas, semilla 1, 1 corrida cada una. Se volvieron a medir piezas_v1 y arq_haiku con la misma vara: dieron lo mismo que antes (96.9 y 94.6).

| corrida | nota | costo 8 pag | salida media | href="#" | paginas casi solo texto |
|---|---|---|---|---|---|
| piezas_v1 (antes) | 96.9 | $0.0238 | 5.042 | 2 | 1 |
| arq_haiku (arquitecto v1) | 94.6 | $0.0363 | 6.647 | 10 | 3 |
| **base_v2 (ahorro + calidad base)** | **99.6** | **$0.0220** | **4.594** | **0** | **0** |
| arq2_haiku (arquitecto v2 + Haiku) | 98.1 | $0.0250 | 4.901 | 0 | 2 |

- base_v2: 7 de 8 paginas en 100; unico defecto: clinica sin boton en la primera pantalla. Ahorro −8 % costo y mejor nota.
- Parte de la mejora viene tambien de los arreglos del kit (puntos del carrusel 41 px, sn-card-h), que quitaron los defectos de botones pequenos y texto cortado de piezas_v1.
- Arquitecto v2 mejora mucho al v1 (94.6 → 98.1, y cuesta menos), pero sigue sin superar a Haiku solo: +14 % costo y −1.5 puntos. Se queda apagado por defecto.
- Limite: 1 corrida de 8 paginas; la diferencia 99.6 vs 98.1 puede ser en parte suerte.

### 9.190 Terminal en el idioma del pedido (langfix) — 7 dic
- Antes: la Terminal se traducia a ingles solo si la INTERFAZ estaba en English. Ahora sigue el idioma del PEDIDO de cada turno.
- langfix.py: `poner_idioma_turno()`, `ingles_log()`, `traducir_log()`. El orquestador llama `poner_idioma_turno(effective_lang)` justo despues de `_resolve_turn_language` (2 sitios). `_terminal_log` usa `traducir_log`.
- Los textos de la interfaz (botones, "Trabajó", panel de pasos) siguen el idioma de la INTERFAZ; al cambiar el idioma de la interfaz se borra el idioma del turno.
- Pedido corto/ambiguo ("dale"): conserva el idioma del turno anterior (ya lo hacia `_resolve_turn_language`).
- Probado: test_langfix.py 17/17 (incluye 6 casos nuevos). NO probado en la ventana real (el VM no tiene Qt); correr verificar_sovnode.py y un pedido en ingles con la interfaz en español.
- Limite: solo traduce lo que langfix conoce (cobertura 29 de 30 lineas del log real); lo desconocido queda en español.
- Respaldos: .bak_pre_prompt (langfix), .bak_pre_langfix (orchestrator, sovnode_qt).

### 9.191 Respuesta perdida al cambiar de chat mientras genera — 7 dic
- Sintoma (captura del usuario): crea un chat nuevo con el primero aun generando, deja un pedido en cola; al volver al primer chat solo estaba su pregunta, sin la respuesta (la pagina si se habia creado).
- Causa: al empezar un turno se guardaba un ChatEntry de la respuesta con contenido "" y nunca se actualizaba (solo cambiaba el widget). Al cambiar de pestaña el chat se guardaba y se redibujaba desde esas entradas vacias, y el widget de la respuesta se borraba (el flush podia tocar un widget borrado).
- Arreglo (sovnode_qt.py, respaldo .bak_pre_chatentry): `_stream_entry` apunta a la entrada de la respuesta y `_flush_stream_buffer` / `_on_turn_completed` la mantienen al dia; si el widget ya fue borrado (el usuario cambio de chat) no se toca y la respuesta/error se guardan en SU chat; `_ofrecer_probar` no pone su tarjeta en otro chat.
- NO probado en la ventana (el VM no tiene Qt). Prueba: pedido largo en el chat A -> "Crear" -> otro pedido (queda en cola) -> al terminar, abrir el chat A: debe tener la respuesta.
- Limite conocido que NO se arreglo: hay un solo turno a la vez y una sola memoria de conversacion; el boton de parar y el estado "trabajando" son globales, no por chat. Turnos realmente independientes por chat seria un cambio grande.

### 9.192 Vara ESTRICTA del bench (el doble de exigente) — 7 dic
- bench_paginas.py (respaldo .bak_pre_estricta): `medir` ahora calcula tambien `nota_estricta` = 100 − 2 × (lo que ya restaba la vara alta) − medidas nuevas. La nota de siempre NO cambia.
- Medidas nuevas (JS_ESTRICTO + prueba_hover): fondos distintos entre secciones, hover real en 5 botones, frases de relleno genericas (pista, no prueba), jerarquia h1/h2/cuerpo, espaciado entre secciones, contraste AAA (7:1; 4.5:1 en texto grande; solo fondos lisos), botones de 44 px y texto de 16 px en celular.
- Resultados (8 paginas, 1 corrida; sonnet_x1 solo 7):

| corrida | v1 | alta | **estricta** | peor | costo/pag |
|---|---|---|---|---|---|
| base_v2 | 99.6 | 99.6 | **90.2** | 81 | $0.0028 |
| arq2_haiku | 99.1 | 98.1 | 85.4 | 76 | $0.0031 |
| piezas_v1 | 99.1 | 96.9 | 84.1 | 71 | $0.0030 |
| arq_haiku | 97.9 | 94.6 | 82.0 | 66 | $0.0045 |
| sonnet_x1 | 99.9 | 95.6 | 80.9 | 64 | $0.0780 |

- Defectos que mas se repiten con la vara estricta: contraste bajo AAA (a veces en 30+ textos de una pagina), botones de menos de 44 px en celular (1 a 7 por pagina) y botones que no reaccionan al hover (2-3 de 5).
- Limites: 1 corrida; AAA es mas duro que el estandar legal (AA); la prueba de hover es una heuristica; "frases de relleno" es una pista debil; nota mia sin validar con personas.
- Siguiente paso posible: arreglos en el kit (Python, $0): min-height 44px en celular, estado hover en .sn-btn y guarda de contraste.

### 9.193 Compuerta nivel 1: decidir si un paso opcional vale la pena (10-dic-2026)

**Idea:** antes de un paso opcional que cuesta una llamada extra, comparar su costo estimado con lo que se espera ganar, y decidir ejecutar o saltar. Nivel 1 = reglas fijas en Python ($0, sin modelo extra). Niveles 2 (aprender de los registros) y 3 (un modelo decide) NO se hicieron.

**Que se hizo**
- `src/core/compuerta.py` (nuevo): `regla()` pura, `estimar_costo()`, `consultar()` (antes del paso), `cerrar()` (despues), `resumen()` (agrega el registro por paso). Registro en `registros/compuerta.jsonl` (una linea por decision y por resultado).
- `src/core/orchestrator.py` (backup `.bak_pre_compuerta`): conectada en UN solo punto, la llamada de correccion al crear una pagina/proyecto (paso `correccion_pagina`). Las otras dos llamadas de correccion (en ediciones) y la revision visual OJOS NO se tocaron.
- `test_compuerta.py`: 25 comprobaciones, 0 fallos. `verificar_sovnode.py`: 10 de 11 OK; el unico fallo es que esta maquina de pruebas no tiene PyQt6 (no es de este cambio; en tu Windows no ocurre).

**Reglas** (numeros iniciales = SUPOSICIONES, no medidas)
1. Con algun problema grave el paso siempre se ejecuta.
2. Con solo problemas blandos: se salta si el costo estimado pasa de 0.005 USD (`SOVNODE_COMPUERTA_UMBRAL`) o si el gasto del turno mas la llamada pasa del tope (`SOVNODE_COMPUERTA_TOPE`, sin tope por defecto).
3. Sin problemas no hay nada que decidir.

**Modos (`SOVNODE_COMPUERTA`)**: `0` apagada (identica a antes, sin registro); por defecto `observar` (registra lo que HABRIA decidido y hace todo igual); `1` activa (salta de verdad).

**Estado honesto:** NO medido con paginas reales. Hoy solo existe un caso de problema "blando" en el codigo (`no usa la caja de herramientas S3D`), asi que la regla casi no cambiaria nada todavia. El valor real del nivel 1 es el REGISTRO: despues de unas decenas de pedidos reales, `compuerta.resumen()` dira cuantas veces la correccion se ejecuto y cuantos problemas quito en promedio. Con eso se calibra el umbral o se decide pasar al nivel 2. Antes de activar el modo `1` hay que correr el bench con y sin compuerta (mismas 8 paginas) y comparar costo, nota estricta y peor pagina.

### 9.194 Calibrar la compuerta con registros reales + costo por 100 puntos en el bench (10-dic-2026)

**1. Calibracion de la compuerta (gratis, `calibrar_compuerta.py`).** Lee `logs/cloud_calls.jsonl` (solo llamadas reales a la API, 14-nov a 7-dic) y reconoce las llamadas de correccion del carril de proyectos por el final de su prompt ("problemas reales (revisados por Python)").
- Carril de proyectos: 78 llamadas = 65 pedidos + **13 correcciones (20 % de los pedidos)**. Una correccion cuesta $0.0011 a $0.0060 (mediana $0.0018). Las correcciones son el **9 %** del gasto del carril.
- 8 de 13 tenian algun problema GRAVE (se hacen siempre); 5 eran solo BLANDAS, todas "no usa la caja S3D", todas del 28-29 nov (despues no aparecen).
- Con el umbral inicial de $0.005 la regla **no habria saltado ninguna**; con $0.001 saltaria las 5 blandas y ahorraria $0.0119 en 3 semanas. Es decir: en este paso la compuerta casi no tiene dinero que ahorrar. **Decision: se deja en modo observar y NO se cambia el umbral** (no hay dato de cuanto mejora la pagina cada correccion; eso lo empieza a guardar `registros/compuerta.jsonl`).
- Hallazgo mas util, gasto por tipo de llamada en todo el registro: las llamadas de seguimiento de herramientas (`ToolCall-P2` a `P7`, el bucle del modo agente) suman ~46 % del gasto registrado; `LeanSingle` 18 %; `ProjectLane` 11 %; `LocalEditFileRescue` 11 % con solo 4 llamadas (Sonnet/Opus). **Ojo:** mezcla modelos (parte del bucle fue con Sonnet/Opus) y uso real con pruebas. Si se quiere ahorro real, la compuerta (o un cortacircuitos) tendria que ir en el bucle de herramientas, no en la correccion de paginas. Esto corrige lo que dije antes ("el cortacircuitos casi no aplica"): en el modo agente si aplica.

**2. Costo por 100 puntos (`bench_paginas.py`, backup `.bak_pre_ranking`).**
- `medir` ahora guarda e imprime `costo_por_100` = costo medio / nota media estricta x 100 (menos es mejor).
- `comparar` muestra tambien nota estricta, peor pagina estricta y costo por 100.
- Nuevo `ranking carpeta1 carpeta2 ... [--minimo 80]`: ordena por costo por 100 SOLO entre las aptas, marca las **dominadas** (otra es igual o mejor en nota Y igual o mas barata) y avisa si se mezclan varas o si las corridas no tienen las mismas paginas. El cociente solo no basta: una corrida barata y mala ganaria; por eso el minimo y la dominancia.
- Las notas estrictas del 9-dic (que estaban solo en la copia de la nube) quedaron guardadas como `bench_paginas_out/<corrida>/resultados_estricta.json` (base_v2, arq2_haiku, piezas_v1, arq_haiku, sonnet_x1); `resultados.json` no se toco.
- Resultado con esos datos: base_v2 $0.00306 por 100 puntos, en la frontera; piezas_v1 $0.00354, arq2_haiku $0.00367, arq_haiku $0.00552 y sonnet_x1 $0.09638, todas dominadas por base_v2 (sonnet_x1 tiene 7 paginas y codigo viejo: comparacion menos justa).
- Pruebas: `test_ranking_bench.py` 9/9; `test_compuerta.py` 25/25.

### 9.195 Revision del bucle del modo agente con los registros (10-dic-2026): hallazgos, SIN cambios de codigo

Datos: `logs/cloud_calls.jsonl`, pasos `ToolCall-P2` a `P8` (238 pasos, 14-nov a 1-dic). Costos estimados con la tabla de precios (escritura de cache 1.25x = supuesto).
- Gasto del bucle ~$1.73. Por modelo: Sonnet $1.05 (44 pasos), Opus $0.33 (7 pasos), Haiku $0.27 (184 pasos). Casi todo el gasto viene de usar Sonnet/Opus en el bucle.
- Componentes: entrada nueva $0.70, salida $0.66, escritura de cache $0.24, lectura de cache $0.03. La entrada crece en cada paso (mediana 6.4k tokens en P2 -> 17k en P6) porque cada paso reenvia todo el historial.
- **Bug de cache encontrado:** en ningun paso del bucle la lectura de cache pasa del prefijo fijo (sistema + herramientas, ~2-6k tokens). Desde el 19-nov el historial se ESCRIBE en cache en cada paso (hasta 85k tokens) pero nunca se LEE en el paso siguiente. Causa (leyendo el codigo): `_claude_user_content` solo reutiliza si el texto nuevo EMPIEZA con el anterior, y el prompt del bucle se rearma cada vez (`followup` = contexto + peticion + historial + `followup_context` + instruccion de cierre AL FINAL; ademas el recorte/deduplicado de herramientas viejas reescribe entradas anteriores). Por eso nunca coincide y se paga la escritura (1.25x) sin beneficio.
- Sobrecosto de esa escritura inutil: ~$0.049 (2.8 % del bucle). Potencial si cada paso reutilizara el anterior: hasta -27 % del bucle (simulado, TECHO optimista: supone que todo el historial previo es prefijo reutilizable).
- Pasos cortados por `max_tokens`: 9 (4 Sonnet, 3 Opus, 2 Haiku) que costaron $0.38 (~22 % del bucle); un turno de Opus tuvo dos cortes seguidos.
- Lo que ya existe: tope duro de costo por turno (`_turn_hard_cap_hit`), cierre compacto, deduplicado de lecturas y recorte de herramientas viejas.
- Pendiente de decidir: (A) no escribir cache del mensaje en pasos del bucle sin prefijo (seguro, ahorro chico ~3 %); (B) armar el prompt del bucle "solo agregando" (instruccion de cierre en un bloque final aparte, historial estable con su propio punto de cache) para que cada paso lea el anterior (ahorro posible grande, pero choca con el recorte de herramientas viejas y hay que medirlo con llamadas reales); (C) regla para no repetir un paso cortado por max_tokens.

### 9.196 Reglas A y C en el bucle del modo agente (10-dic-2026)

- **A (activa por defecto):** `_claude_user_content` ya no marca el mensaje para cache en los pasos del bucle (`ToolCall-P*`) cuando no hay un prefijo reutilizable. Antes se escribia todo el historial (1.25x) y nunca se leia (9.195). Si SI hay prefijo, se sigue marcando el tramo nuevo como antes. Fuera del bucle no cambia nada. `SOVNODE_CACHE_BUCLE=0` vuelve al comportamiento viejo. La etiqueta de la llamada se guarda en `self._etiqueta_llamada` (llamada normal y streaming). Backup: `orchestrator.py.bak_pre_cache_bucle`.
- **C (solo observa):** cuenta los pasos del bucle cortados por el limite de salida en el turno; desde el 2o deja `[COMPUERTA] ... la regla C pararia aqui` en la Terminal y una linea en `registros/compuerta.jsonl` (paso `bucle_cortes`). No para nada todavia.
- Pruebas: `test_cache_bucle.py` 6/6 (sin API); `test_compuerta.py` 25/25; `verificar_sovnode.py` 10/11 (el fallo es PyQt6 ausente en la maquina de pruebas).
- **Medicion con Haiku (pendiente, la lanza el usuario):** `python bench_cache.py --comparar=bucle` corre la misma conversacion de 15 turnos dos veces (regla A apagada y encendida) y compara escritos/leidos de cache y costo. Tope $0.15 por modo (`--tope=`). Estimado: ~$0.02-0.04 en total (la corrida del 21-nov con cache costo ~$0.01 por 15 turnos), pero no se sabe cuantos pasos de bucle usara el modelo. Una corrida por modo: el numero de pasos puede variar entre corridas.
- **Primera medicion (10-dic, Haiku, `bench_cache.py --comparar=bucle`, 1 corrida por modo):** viejo $0.0228 (41 llamadas, escritos 81.3k, leidos 51.9k, salida 17.2k) vs nuevo $0.0195 (46 llamadas, escritos 80.4k, leidos 69.0k, salida 7.3k). **El -14 % NO se puede atribuir a la regla A:** los tokens escritos en cache casi no cambiaron (-1 %), y la diferencia de costo sale de la salida (el modo viejo tuvo dos turnos con ~5.800 tokens de salida, el 3 y el 7). En esta conversacion los bucles son cortos (2-3 llamadas por turno, salvo un turno de 8) y no reproducen los bucles largos del registro real. Ademas el bench no guardaba la etiqueta de cada llamada, asi que no se puede saber si las escrituras vienen del bucle o de la primera llamada del turno. Se agrego ese detalle (`detalle` por llamada y tabla "por tipo de llamada" en el resumen) para la proxima corrida. Gasto de esta prueba: ~$0.042 (estimado por el bench).

### 9.197 Prueba completa del bucle, solo con Haiku (10-dic-2026): lista para correr

`python bench_cache.py --comparar=bucle --escenario=largo --repes=2 --tope-total=0.30` (backup `bench_cache.py.bak_pre_largo`):
- **Siempre Haiku** (`claude-haiku-5-5`), aunque haya otro modelo en el entorno.
- **Escenario largo:** el espacio de trabajo tiene 4 archivos (bench_game.py + precios.py, reportes.py, tienda.py que lo importan) y 6 turnos que obligan a varios pasos: 2 renombres en todo el proyecto, un comentario en 3 archivos, cambiar una constante y sus comentarios, una pregunta que lee 2 archivos y arreglar un bug creando un archivo de prueba.
- **Comprobacion de que el trabajo quedo bien** despues de cada turno (estatica: busca los cambios y que todo compile; NO ejecuta codigo escrito por el modelo). Las comprobaciones son acumulativas: si el turno 1 falla, el 6 tambien.
- **Solo los pasos del bucle** (`ToolCall-P*`): escritos, leidos, entrada nueva, costo de entrada y costo de entrada por paso (Haiku: 0.10 / 0.125 supuesto / 0.01 por millon).
- **Repeticiones alternadas** (viejo, nuevo, nuevo, viejo...) y promedio por modo.
- **Registro de la compuerta propio** de cada corrida: cuenta los avisos de la regla C.
- **Topes:** cada corrida se corta sola al pasar lo que queda del tope total (maximo $0.15 por corrida); entre corridas, si se llego al tope total, no se corren mas.
- Pruebas sin API: `test_bench_bucle.py` 14/14.

**Resultado de la prueba completa (10-dic, Haiku, escenario largo, 2 corridas alternadas por modo, gasto ~$0.050 estimado):**
- **A hace lo que se diseno:** en los pasos del bucle, tokens escritos en cache 23.6k -> 2.9k por corrida (-88 %). Lo leido del cache por paso no baja (~3.2k -> ~3.9k: es el prefijo fijo). El "+101 % leidos" del resumen es un artefacto: el modo nuevo hizo mas pasos (9 vs 5.5) y cada paso lee el mismo prefijo.
- **Cuanto ahorra A, aislado** (mismos tokens, sin la prima de escritura 1.25x -> 1.0x): en las 2 corridas viejas la prima de escritura del bucle fue 3.9 % y 6.6 % del costo total (promedio ~5 %); en las nuevas 0.5-0.6 %. Es decir, **A ahorra ~5 % del costo total en este escenario**, que coincide con lo estimado de los registros (~3 %). NO es el -27 % (ese techo requeria que el historial se LEYERA, es la opcion B).
- **Costo total no concluyente:** viejo $0.0111 vs nuevo $0.0138 de promedio, pero la variacion entre repeticiones del MISMO modo (nuevo: $0.0104 a $0.0172) es mayor que la diferencia. La causa es el camino que tomo el modelo (p. ej. nuevo r1 turno 5: 11 llamadas con 3 de FileSalvage), no la regla.
- **Entrada por paso -2 %:** no es una medida limpia de A, porque los pasos nuevos tenian prompts mas grandes (~9.1k vs ~6.6k tokens por paso, mas pasos con historial largo).
- **Reparto del gasto (4 corridas, $0.0499):** bucle ToolCall-P* 47 %, LeanSingle 17 %, EditPatch 12 %, SingleShot 11 %, Continuidad 6 %, EditLane 5 %, FileSalvage 2 %, Clasificador 1 %. La prima de escritura que queda en el modo nuevo (~6 % del costo total) esta en llamadas que NO son del bucle (primera llamada de cada turno: SingleShot/EditPatch/LeanSingle); no se sabe cuanto de eso se lee despues (parte es el prefijo fijo, que si se reutiliza).
- **Regla C:** 0 avisos en las 4 corridas (ningun paso cortado por limite). Sin datos para decidir si pasa de observar a parar.
- **Calidad:** A no la empeoro (2.5 de 5 comprobaciones en ambos modos), pero **los turnos 2 y 6 fallaron en las 4 corridas**: turno 2 (comentario "# revisado" en 3 archivos) uso el carril de edicion `EditLane`, que edita UN archivo; turno 6 (arreglar el bug y crear test_descuento.py) hizo una sola llamada con herramienta. Son hipotesis: tambien podria ser el comprobador. Se agrego `diag` por turno (`bench_cache.py.bak_pre_diag`): ahora, cuando una comprobacion falla, se imprime y guarda por que (archivos que siguen con el nombre viejo, primera linea de cada archivo, si existe test_descuento.py...). Hay que mirar eso en la proxima corrida antes de culpar al modelo o al producto.
- Con esto, la regla A se queda activa (seguro, ~5 %).

### 9.198 Carril de video: investigacion y decisiones (10-dic-2026). NO hay codigo todavia

**Contexto:** idea de un carril de video para SovNode (kit de arte + descripcion de escenas corta escrita por Haiku + Python arma, revisa y renderiza). Referencia: la guia "Coded 3D Shorts with Claude" (PDF del usuario): todo dibujado por codigo, `renderOut(t)` como funcion pura del tiempo, voz con tiempos por palabra, hojas de contacto para revisar, render con navegador oculto + ffmpeg. Las cifras de esa guia (107 s, 59 tomas, 50 s de render, ~45 min de trabajo de Claude) son de sus autores, no verificadas.

**Lo que existe (leido por subagentes, algunas partes de resumenes):** MoneyPrinterTurbo, ShortGPT, short-video-maker, OpenReels. Ninguno dibuja con un kit propio en codigo: pegan metraje de archivo (Pexels) o imagenes/video de IA. OpenReels declara ~$0.68 por video (LLM $0.003; el resto imagenes/video de IA). Licencias: ShortGPT y short-video-maker MIT segun sus paginas; la de MoneyPrinterTurbo no se leyo (un articulo dice MIT, sin verificar). Remotion: gratis hasta 3 empleados, de pago por encima (ver tambien la comparacion de kits en la conversacion: HyperFrames/html-video Apache-2.0, Revideo MIT).

**Reglas de YouTube (paginas oficiales + prensa, ver fuentes en la conversacion):**
- "Contenido inautentico" = masivo, generico o repetitivo (nombre vigente desde 15-jul-2025; hay una aclaracion en 2026 y dos fuentes no coinciden en la fecha). Es una regla de MONETIZACION (YPP); si afecta el alcance no esta dicho.
- Riesgo: plantillas con poca variacion, "historias con plantilla", texto/imagenes sin narrativa. Seguro: cada video con su propia historia o concepto; "el producto final debe seguir mostrando tu vision creativa". Permitido: misma intro/cierre con cuerpo distinto; usar IA para visualizar un personaje y una narrativa propios.
- No dicho en las paginas leidas: voz de IA, canales sin cara, aviso de contenido sintetico.
- Conclusion de diseno: las HISTORIAS no son el problema; la repeticion si. La herramienta debe empujar a que cada video tenga su idea (el usuario aporta premisa/guion/datos), no a repetir una formula.

**Shorts:** hasta 3 minutos, vertical o cuadrado, subida hasta 1080p. Un Short de mas de 1 minuto con un reclamo de derechos activo se bloquea. Musica de la Audioteca de YouTube no recibe reclamos de Content ID. Que el audio sintetizado por codigo evite reclamos es RAZONAMIENTO, no esta verificado.

**Voz:** ningun motor local da tiempos nativos por palabra; se alinean con Whisper sobre el audio generado (echogarden, OfflineTTS). Voces locales con espanol segun echogarden: Kokoro (pocas), Piper/VITS (ES, MX), Pico, eSpeak; calidad NO verificada. `edge-tts` usa un servicio que echogarden clasifica como no oficial ("puede ser retirado"); la guia del PDF tuvo cortes por limites. Licencias (articulo sin verificar): Kokoro Apache-2.0, Piper GPL-3.0 (cuidado al empaquetar), XTTS v2 y F5-TTS no comerciales.

**Arte:** segun un sitio comercial de iconos (con contradicciones internas; confirmar en cada sitio): CC0 Open Peeps, Open Doodles, Openclipart, FreeSVG, Highlights. NO sirven para empaquetar dentro de la app: unDraw (prohibe packs y entrenamiento de IA), Storyset (exige credito), DrawKit, ManyPixels, Absurd Design (enlace obligatorio). Humaaans e Illlustrations: senales mezcladas. OpenGameArt: no se pudo leer. Sonidos y musica: sin fuente verificada.

**Propuesta (sin construir):** kit de arte dibujado en codigo (sin licencias), plantillas de formato que NO fijen el contenido, una llamada de Haiku para la descripcion de escenas (estimado 1-2 centavos, SIN medir), voz local + alineacion Whisper (o tiempos estimados), dibujo como funcion solo del tiempo, hojas de contacto de revision, sonidos sinteticos, render con ffmpeg. Primer formato propuesto: historia corta de ~45 s con un personaje simple (formas geometricas, no rig) y un escenario. **Desconocido:** si Haiku escribe buenas historias/descripciones, tiempo de render en el PC del usuario, empaquetado de ffmpeg/Whisper para Windows, calidad de la voz en espanol.

### 9.199 Git local con guardia de claves (10-dic-2026)

Motivo (revision externa de este documento): el proyecto no tenia Git (no existe `.git`), orchestrator.py ~27.400 lineas, sovnode_qt.py ~13.500 y 979 copias `.bak`/`.pre_` como unico historial; ademas `benchmark.py` (linea 18) tenia una clave de Anthropic escrita y otra estaba dentro de `src/core/_patch_ojos/codigo_para_prueba.tgz`.
- `codigo_para_prueba.tgz` se MOVIO a `_to_delete/codigo_para_prueba_con_clave.tgz` (no se borro; el usuario decide).
- `.gitignore` nuevo: ignora respaldos, entornos, compilados, logs, resultados `*_out/`, bases de datos, archivos empaquetados, videos y secretos; SI versiona los scripts de prueba. Prueba en seco con un Git temporal fuera de la carpeta: **594 archivos, 22.2 MB** (sin la regla serian ~1 GB de respaldos y datos). No se creo `.git` en la carpeta.
- `revisar_claves_git.py`: revisa los archivos que Git guardaria y se detiene (codigo 1) si hay claves de Anthropic, Google/Gemini, tipo OpenAI o claves privadas; muestra archivo, linea y solo 8 caracteres. Resultado hoy: **bloquea por `benchmark.py` linea 18** (unico archivo).
- `Guardar version en Git.bat`: revisa claves, crea el repositorio la primera vez (`git init -b main`), pide una descripcion y hace el commit. Se detiene si Git no esta instalado o falta `user.name`.
- **Decision del usuario (10-dic):** NO rotar ni reemplazar la clave; lo unico requerido es que no aparezca al subir a GitHub. Hecho: `benchmark.py` (tiene la clave en texto plano) se agrego a `.gitignore`, asi no entra al Git local; el guardia de claves ahora da 593 archivos revisados, 0 claves. La subida a GitHub la protege ademas `preparar_github.py` (lista blanca que no incluye benchmark.py, blanquea `API_KEY` y borra la copia si queda alguna clave). Verificado por lectura de codigo, no ejecutado de punta a punta.
- La subida a GitHub sigue haciendose con `preparar_github.py` (copia limpia solo con la estructura de la app); este Git es el historial local completo.


### 9.200 Hallazgos de la prueba de codigo: turnos 2, 4 y 6 (10-dic-2026). SIN cambios en el producto todavia

Prueba pagada corrida por el usuario: `python bench_cache.py --comparar=bucle --escenario=largo --repes=2 --tope-total=0.30` (unos $0.053).

- **Turno 2** (poner `# revisado` en 3 archivos): en las 4 corridas solo se edito 1 archivo. Causa leida en el codigo: `objetivo_edicion` (project_lane.py) devuelve el PRIMER archivo nombrado y `_edit_lane` (orchestrator.py) edita un solo archivo por diseno.
- **Turno 6:** `test_descuento.py` nunca se creo (4 de 4); la proteccion para cantidad 0 aparecio en 2 de 4. El clasificador solo ofrece CREAR / EDITAR <archivo> / DUDA / OTRO.
- **Turno 4:** las 2 corridas "nuevo" fallaron y las 2 "viejo" pasaron; en una solo corrieron Continuidad y Clasificador (42 tokens de salida), probablemente una respuesta DUDA que cerro el turno sin editar. No es culpa de la regla A.
- Regla A: escritura de cache -94 %, costo total $0.0147 a $0.0119. No concluyente (pocas corridas).
- **Propuesta (no aplicada):** los pedidos que nombran 2 o mas archivos existentes van al bucle normal con herramientas; arreglar la creacion de archivos nuevos; revisar el caso DUDA. Despues, repetir la misma prueba (unos 5 centavos).

### 9.201 Kit de efectos EFX para portafolios (prototipo, 10-11 dic). Funciona en el navegador de prueba, NO esta conectado a SovNode

Carpeta `efx_prototipo/` (versiones vigentes: `efx_v07.js`, `efx_criterio_v07.py`, `test_efx_criterio_v07.py`, `test_credencial.py`, `test_efectos2.py`, `test_recorte.py`, `demo2.html`...`demo5.html`). Idea tomada de wowww.art (los efectos, no el diseno).

- El modelo solo escribe atributos `data-efx="..."`. Python (`efx_criterio`) aplica criterio y JS (three.js 0.160) los ejecuta, con version quieta si no hay WebGL o el usuario pide menos movimiento.
- Efectos: `texto3d` (UNA palabra 3D en linea, del tamano del texto que reemplaza; estilos paleta, cromo, oro, tornasol, vidrio), `acento`, `revelar`, `progreso`, `escribir`, `hundir` y `credencial` (disenos minimal, holografica, cristal y terminal).
- Criterio: presupuesto por tipo de pagina, maximo 1 efecto pesado, `data-motivo` obligatorio, color sacado de la pagina, tono (`efx-tono`) que decide si un estilo llamativo encaja (oro en una pagina tecnologica pasa a paleta), escala entre 0.6 y 1.3.
- Pruebas: criterio 32/32, efectos 18/18, credencial 14/14, recortes del 3D 0 en 16 medidas (1280 y 390 px).
- Fuente 3D: Droid Sans Bold (trae ñ y acentos; licencia Apache 2.0, conservar el aviso). Falta verificar la licencia MgOpen antes de publicar.
- Capturas: ![credenciales](efx_prototipo/captura_v07_credenciales.png) ![escribir](efx_prototipo/captura_v06_escribir.png)
- **Pendiente:** integrarlo en SovNode (insercion automatica como `inyectar_s3d`, guia en el prompt, medir tokens), recuadro de seleccion y cursores con nombre, probar en celular y GPU reales.

### 9.202 Vista del codigo en el chat y botones (11-dic)

- Archivo nuevo `src/ui/codigo_vista.py` y clase `CodeBlockWidget` renovada en `sovnode_qt.py`. Copias: `sovnode_qt.py.bak_pre_codigo_vista` y `.bak_pre_botones_codigo`.
- Colores de sintaxis con Pygments (no durante la escritura en vivo ni en diffs). El `<style id="sn-kit">` se pliega a una linea. El codigo largo se pliega con "Mostrar N lineas mas".
- Las paginas web salen como TARJETA: titulo, "HTML · N lineas (M del kit)", y botones Abrir, Codigo, Copiar y Guardar. Copiar siempre copia el codigo completo.
- Botones planos y minimalistas que siguen el tema (estilos en la hoja de la app). Solo "Abrir" lleva color, y el icono se quito a pedido del usuario.
- Probado con arnes PyQt6 offscreen y el tema real "Minimal Dark": 19/19.

![tarjeta de pagina](capturas/2026-12-11_sesion/vista_codigo_tarjeta.png)
![codigo abierto](capturas/2026-12-11_sesion/vista_codigo_abierto.png)

### 9.203 Chats separados de verdad (11-dic)

Problema del usuario: el primer chat quedaba fijado, "Crear" no abria otro chat, el chat que trabajaba de fondo tapaba la pantalla de Crear y lo escrito ahi caia en el chat viejo. Causa: todos los chats compartian UNA pantalla de mensajes.

- Cada chat tiene su propia pagina (QStackedWidget) y su propio estado de turno, que se guarda en `sess["ui"]`. Cambiar de chat ya no borra ni repinta. Las senales de un turno se atienden "dentro" de su chat (`_en_sesion`, `_en_s`).
- "Crear" abre un chat nuevo y vacio (reusa uno vacio si ya existe). La barra lateral resalta donde estas (Crear, Arte, Plugins o el chat) y un punto marca los chats que trabajan.
- Mientras un chat trabaja, lo que envias en otro queda en la cola de ESE chat. La carpeta del turno en curso queda congelada hasta que termina.
- Copia: `sovnode_qt.py.bak_pre_chats_separados`. Probado abriendo la ventana REAL de SovNode offscreen con un modelo falso ($0): 25/25 comprobaciones.
- **Pendiente (paso 2):** varios chats trabajando A LA VEZ. Necesita un orquestador por chat (hoy dos turnos se pisarian la memoria y la carpeta).

![chats separados](capturas/2026-12-11_sesion/chats_separados.png)

### 9.204 Paginas menos parecidas y texto resaltado con su letra (11-dic)

Problema: el portafolio y el gimnasio salian casi iguales. Causa: solo habia 2 temas oscuros (noche y grafito) y el modelo elegia siempre grafito. Ademas, ese portafolio se envio dentro del chat del gimnasio (el problema de 9.203) y salio sin el kit.

- 6 temas nuevos en el kit: tinta, selva, vino, neon (oscuros), papel y cobalto (claros). Contraste comprobado: texto 15 o mas, marca y acento 4.5 o mas.
- Python elige el tema (no el modelo) segun el tono y el negocio. Recuerda lo ultimo usado en `~/.sovnode_diseno_recientes.json` para no repetir tema, letra, hero ni resaltado seguidos.
- Resaltado `<span class="sn-resalta">` con `data-sn-resalta="tinta|marcador|subrayado|caja"`. Cada pareja de letras trae su letra de resaltado: moderna con Instrument Serif cursiva, tecnica con JetBrains Mono, divertida con Caveat, elegante con Playfair cursiva, editorial con DM Serif cursiva, calida con Fraunces cursiva, clasica con Lora cursiva y fuerte con Oswald.
- Python deja maximo 3 resaltados de 1 a 4 palabras, nunca en parrafos ni botones, y corrige el estilo si no combina con la letra o si el acento no se lee como texto. El marcador se dibuja al terminar la entrada animada.
- Pruebas: `test_resaltado.py` 33/33. Copias: `.bak_pre_resaltado` y `.bak_pre_resaltafix`.

![resaltado](capturas/2026-12-11_sesion/resaltado_letras.jpg)

### 9.205 Recetas por intencion (11-dic)

- `src/core/recetas_web.py`: 13 recetas (juegos, musica, portafolio, gimnasio, evento, belleza, salud, restaurante, tienda, turismo, educacion, app y profesional).
- Cada receta trae su nucleo de secciones en orden, opcionales (Python sortea 2), lo que NO va, la voz del texto, y los tonos, temas, heroes, composiciones y letras que le van.
- Va en el pedido (unos 100 a 150 tokens). El pedido del usuario manda. `SOVNODE_RECETAS=0` la apaga.
- Arreglo: "pagina de un estudio de videojuegos" ya no se descarta como "juego" (`_SITIO_JUEGOS_RE`). Copia: `.bak_pre_sitiojuegos`.
- Banco: `bench_paginas.py` tiene pedidos cortos (`--solo cortos`) y el comando `intenciones` (receta cumplida y parecido entre intenciones). Pruebas: `test_recetas.py` 32/32.
- Leccion: en PowerShell `set "X=0"` NO crea la variable de entorno; hay que usar `$env:X="0"`. La primera corrida "sin recetas" salio con recetas por eso.

### 9.206 Efectos automaticos y efectos que elige el modelo (11-dic)

- **Automaticos** (Python pone `<html data-sn-auto="...">` segun el tema y las piezas, sin tokens): linea que se dibuja (siempre), borde de luz en el plan destacado y tarjeta que se hunde (solo temas modernos), cinta que acelera con el scroll y botones iman (no en paginas sobrias: tema sobrio o salud, o receta de salud o profesional).
- **Los elige el modelo** (estan siempre en su guia con su condicion): comparador antes/despues (`data-sn-comparar`), cuenta regresiva (`data-sn-cuenta`, solo con fecha futura) y escribir al bajar (`data-sn-escribir`, 1 frase de hasta 20 palabras). Python los valida y quita los que no cumplen.
- Corregido al probar: la tarjeta se levantaba en vez de hundirse (giro invertido; comprobado midiendo que la esquina bajo el raton se ve mas pequena) y el "despues" del comparador quedaba tapado.
- Pruebas: `test_efectos_kit.py` 9/9, kit a medida 46/46, estilos 472/472. Copias: `.bak_pre_efectos`.

![efectos](capturas/2026-12-11_sesion/efectos_kit.png)
![comparador](capturas/2026-12-11_sesion/comparador.png)

### 9.207 Medicion: sin recetas vs con recetas y efectos (11-dic, Haiku 5.5, unos 6 centavos)

6 pedidos cortos x 2 versiones por corrida (`bench_paginas_out/sin_recetas_real` y `bench_paginas_out/con_todo`).

| Medida | Sin recetas | Con recetas + efectos |
|---|---|---|
| Receta cumplida | 64 % | 100 % |
| Cosas que no van y se colaron | 5 | 0 |
| Parecido entre intenciones distintas | 28 % | 25 % |
| Parecido entre versiones de la misma intencion | 33 % | 34 % |
| Paginas con comparador, cuenta o escribir | 0 de 12 | 5 de 12 |

- Sin recetas se colaron: WhatsApp flotante en la app, en los 2 de juegos y en un portafolio, y 3D en una clinica. Faltaron el horario en los 2 gimnasios, las preguntas frecuentes en una app y "abierto ahora" en un restaurante.
- Con recetas, el modelo puso comparador en los 2 gimnasios y en una clinica, y la frase que se escribe en los 2 portafolios. No puso cuenta regresiva porque ningun pedido tenia fecha.
- **Lectura honesta:** las recetas cumplen su trabajo (cada tipo trae lo que necesita y nada de lo que no va). La diferencia de parecido entre intenciones es chica y con 2 paginas por tipo puede ser ruido; en una corrida anterior con recetas dio 16-18 %. La variedad dentro de la misma intencion no cambio. Costo por pagina: unos 0.2 a 0.4 centavos.

![sin recetas vs con recetas](capturas/2026-12-11_sesion/benchmark_sin_vs_con_recetas.jpg)
