# RUBRICA DE CALIDAD (núcleo universal + módulos)

Cómo usarla: puntúa A y B **a ciegas** (sin saber cuál es SovNode y cuál es Claude web).
Cada pregunta: 1 = sí, 0 = no. Suma por sección. Las marcadas [AUTO] se pueden medir con código (gratis).

## NÚCLEO UNIVERSAL (sirve para juego, web, app)

### 1. Funciona
- [ ] Arranca sin errores
- [ ] Responde a lo que el usuario hace (teclas, clics)
- [ ] No se rompe tras 2 minutos de uso

### 2. Claridad
- [ ] Se entiende qué hacer sin leer explicación
- [ ] Lo peligroso / lo importante se distingue a primera vista
- [ ] Hay texto o indicador del estado (puntos, vidas, página actual)

### 3. Coherencia visual
- [ ] Usa 6 colores principales o menos [AUTO]
- [ ] Los elementos del mismo tipo tienen el mismo estilo (botones iguales, enemigos iguales)
- [ ] Formas consistentes (todas redondeadas o todas angulares)
- [ ] Contornos o sombras aplicados de forma uniforme (estilo "Brawl Stars")

### 4. Jerarquía
- [ ] Lo principal es lo más grande o contrastado
- [ ] El fondo no compite con lo importante
- [ ] El texto se lee bien (contraste suficiente) [AUTO]

### 5. Retroalimentación ("jugo")
- [ ] Algo reacciona al interactuar (hover, animación, temblor, partículas)
- [ ] Hay un cambio visible al ganar / perder / completar
- [ ] Sonido o equivalente (opcional: cuenta si existe)

### 6. Economía de recursos
- [ ] Se ve bien sin ser recargado (pocas piezas bien combinadas)
- [ ] No parpadea ni se ve lento

### 7. Usabilidad
- [ ] Controles / navegación cómodos
- [ ] Se puede reiniciar o volver atrás fácilmente
- [ ] En web: se ve bien en pantalla de celular [AUTO con captura a 390px]

## MÓDULO JUEGO
- [ ] Hay objetivo claro
- [ ] La dificultad sube o hay variedad
- [ ] Perder tiene consecuencia y reiniciar es fácil
- [ ] Los controles se sienten bien (sin retraso, sin atravesar paredes)
- [ ] Colisiones razonables

## MÓDULO PÁGINA WEB
- [ ] Un botón o acción principal evidente
- [ ] Tipografía: máximo 2 familias [AUTO]
- [ ] Espaciado consistente entre secciones
- [ ] Carga en menos de 3 s [AUTO]
- [ ] Sin texto cortado ni desbordado en celular [AUTO]

## MÓDULO CÓDIGO
- [ ] Compila / corre
- [ ] Pasa los tests ocultos [AUTO]
- [ ] Funciones con nombres claros
- [ ] Sin código repetido evidente
- [ ] No rompe las funciones existentes (firmas) [AUTO: aduana]

## PROTOCOLO
1. Mismo pedido, idéntico, para A y B. Guardar con nombres neutros.
2. Puntuar a ciegas (idealmente 2 personas). Anotar la nota por sección.
3. Destapar A/B al final. Sumar. Guardar capturas lado a lado.
4. Mínimo 5 pedidos distintos. Con menos es anécdota, no medición.
5. Reportar: puntaje total, número de pedidos, quién puntuó, y qué NO se pudo comprobar.

## LÍMITES HONESTOS
- Es subjetiva: las preguntas [AUTO] son las fiables; el resto depende de quien puntúa.
- 5-6 pedidos es muestra pequeña: sirve para portafolio, no como prueba fuerte.
- Para afirmar mejora objetiva, usar también poly_bench (34 ejercicios con tests).
