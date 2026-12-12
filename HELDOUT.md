# Conjunto HELDOUT (27 nov 2026): 10 pedidos que NO se usaron para afinar nada

Objetivo: medir si las mejoras (carril de proyecto, ayudas, guias) sirven en pedidos distintos al poker 3D y la sala 3D, que son los que usamos para afinar.

## Reglas (para no autoengañarnos)
1. Los 10 pedidos y sus listas de piezas (en `regresion.py`, `_HELDOUT`) quedan CONGELADOS. No se editan despues de ver resultados.
2. Se corre una vez sin carril (A) y una con carril (B), un solo intento por pedido (`--sin-reintento`). Con 10 pedidos el ruido es grande: una diferencia de 1-2 no cuenta.
3. Si un fallo se arregla en el codigo, ese arreglo se mide con pedidos NUEVOS (se agregan otros 10); los de aqui ya no sirven como prueba "limpia" para ese arreglo.
4. Dos medidas: (a) automatica (compila, piezas por regex, corre 300 cuadros en pygame, sin los fallos conocidos de Ursina) = solo una pista; (b) la nota de Stephen en
   `HELDOUT_HOJA.csv` mirando/ejecutando cada resultado: arranca (0-2), se ve ordenado (0-2), hace lo pedido (0-2).
5. Se reporta TODO, incluso lo malo. Costos de la tabla de precios de SovNode, no de la factura.

## Los 10 pedidos
01 calculadora con historial (tkinter) · 02 plataformas con monedas y enemigos (pygame) · 03 editor de dibujo (pygame) · 04 web de barberia con reservas ·
05 laberinto 3D con WASD, meta y temporizador (ursina) · 06 app de tareas con json (tkinter) · 07 juego de memoria de parejas (pygame) ·
08 simulador de gravedad con planetas (pygame) · 09 juego de consola de adivinar el numero con puntuaciones · 10 panel web de gastos con grafico canvas.

## Uso
`.\heldout.ps1` en la carpeta del proyecto. Luego abrir cada resultado de `benchmark_out\heldout\` y llenar `HELDOUT_HOJA.csv`.
Nota: el carril de proyecto solo entra en pedidos de juego/app 3D/etc. que detecta; si en B un pedido sale igual que en A es porque el carril no entro (se ve en `logs\proyecto_carril.txt`).
