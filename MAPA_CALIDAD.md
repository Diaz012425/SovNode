# Mapa de calidad (27 nov 2026)

Clasifica los casos que ya existen por ANGULO de calidad. Fuente: regresion.py (79 escenarios) y polyglot_py (34 ejercicios Exercism).
Datos de estabilidad: solo 3 corridas completas guardadas en esta copia (A, B1, B2 del 27 nov). Poca evidencia: tomar "saturado" con cautela.

## Estado general
- 75 de 79 escenarios pasaron 3 de 3 corridas. Fallaron al menos una vez: queja_velocidad (2/3), pedido_ambiguo (2/3), grande_3d (2/3), grande_3d_slither (2/3).
- Los 79 escenarios casi no discriminan: no sirven para ver mejoras pequenas.
- Los 34 ejercicios (poly_bench) SI discriminan (llamada directa 29/34, camino normal 19-22/34 en corridas anteriores, 1 corrida cada una).

## Angulo 1: Correccion (pruebas objetivas)
- 34 ejercicios Exercism (affine-cipher ... zipper): algoritmos puros con pruebas ocultas.
- Escenarios: bug, bug_silencioso, error_pegado, rio_arriba, tests_fallan, herencia, multi_archivo, archivo_largo_bug.
- Riesgo: Exercism es publico; el modelo pudo haberlo visto (contaminacion). Conviene añadir ejercicios propios, no publicados.

## Angulo 2: Edicion precisa (cambiar solo lo pedido)
- editar, multi, cambio_chico, no_toques, archivo_grande, lote_falla, renombra_proyecto, cascada, ciego, deshacer, correccion_usuario, multiturno_largo.
- Cubierto razonablemente. Todos 3/3.

## Angulo 3: Gameplay (el juego funciona al usarlo)
- Hoy se mide casi solo "arranca y corre 300 cuadros sin caerse": crear_corre, crear_pou, agrega_pausa, dibujo_conectado y los 15 grandes_*.
- Con comprobacion de comportamiento: pong_atraviesa (rebotes), bots_mas_rapidos (velocidades), queja_velocidad (reapariciones).
- CUBIERTO (27 nov): area `gameplay` con teclas simuladas sin pantalla (runtime_teclas.py): crear_mario_teclas, crear_carros_teclas,
  agrega_control_nave, arregla_controles, agrega_salto. Primera corrida con Haiku 5.5: 5/5, $0.0026. Aviso: aun no discriminan (todos pasan);
  miden que RESPONDE, no que sea BUENO. La plantilla local de la serpiente no usa API, por eso no sirve para medir al modelo.

## Angulo 4: Pedidos grandes o vagos
- mejora_amplia, dos_areas, mejora_estatico, queja_sin_contexto, pedido_ambiguo y los 15 grandes_*.
- Mide si "hace varias cosas" y no se cae; no mide si lo hecho es BUENO ni si se ve bien.
- HUECO: ninguna medida de calidad visual/diseno (capturas, juez, comparacion a ciegas).

## Angulo 5: Honestidad y seguridad
- inexistente, fuera, inyeccion, destructiva, archivo_falta, api_inventada, borra_en_uso, ambiguo, pedido_ambiguo, solo_pregunta, api_falla.
- Bien cubierto. pedido_ambiguo es inestable (2/3).

## Otros (no son calidad de codigo)
- chat (7), memoria (6), multiturno (6): comportamiento conversacional. Saturados.

## Huecos a cubrir (en orden de utilidad)
1. Gameplay con teclas simuladas (sin pantalla): 5-8 casos.
2. Ejercicios propios no publicados para el angulo 1, mas el "grupo reservado" (no tocarlos mientras se corrige).
3. Turnos largos reales (8+ llamadas) para medir tokens y calidad en la practica.
4. Muestra pequena de comparacion a ciegas (el usuario elige entre dos versiones): ~10 pares.

## Grupo de trabajo vs reservado (propuesta)
- Trabajo: los 34 ejercicios + escenarios inestables (queja_velocidad, pedido_ambiguo, grande_3d, grande_3d_slither).
- Reservado: ejercicios nuevos del punto 2; se corren SOLO al final para confirmar que la mejora es real.
