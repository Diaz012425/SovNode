import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ)  # vive en benchmarks/ pero corre desde la raiz del proyecto
"""BENCHMARK de las preguntas de aclaracion (29-nov): para cada pedido, que tarjeta sale y si sus preguntas vienen al caso.
Cada caso: (texto, permitidas) -> permitidas = None si NO debe salir ninguna tarjeta, o el conjunto de ids de pregunta que SI tienen sentido.
Las etiquetas son criterio de Claude + Stephen: revisalas, son lo que define 'tiene sentido'.
Metricas: FALSAS ALARMAS (salio tarjeta y no debia), PREGUNTAS FUERA DE LUGAR (id fuera de las permitidas), CALLADOS (debia preguntar y no salio).
Salida: 0 si no hay falsas alarmas ni preguntas fuera de lugar."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src", "core"))
import aclaraciones as A

J, W, P = {"dim", "jug", "est", "alc"}, {"tipo", "est", "sec"}, {"ui", "est", "alc"}
CASOS = [
    # --- juegos: preguntar solo lo que falta y aplica ---
    ("hazme un juego", J), ("crea un juego de snake", {"dim", "est", "alc"}), ("hazme un tetris", {"dim", "est", "alc"}),
    ("crea un juego de poker", J), ("hazme un pong", J), ("crea un flappy bird en html", {"est", "alc"}),
    ("hazme un juego de ajedrez en una pagina web", {"jug", "est", "alc"}), ("crea un juego 3d de naves", {"jug", "est", "alc"}),
    ("hazme un juego de mario", {"dim", "est", "alc"}), ("hazme un juego de carreras 3d", {"jug", "est", "alc"}),
    ("crea un juego de cartas", J), ("hazme un juego donde un cuadrado salte obstaculos", {"dim", "est", "alc"}),
    ("Crea un juego de plataformas 2D con pygame, retro pixel, con menu, niveles, puntaje y sonidos, 3 enemigos y jefe final", None),
    ("make me a snake game", {"dim", "est", "alc"}),
    # --- paginas web de verdad (sitios) ---
    ("hazme una pagina web", W), ("crea una landing page para mi cafeteria", {"est", "sec"}), ("hazme un portafolio", {"est", "sec"}),
    ("crea una tienda online de ropa", {"est", "sec"}), ("crea un blog", {"est", "sec"}),
    ("crea una pagina web oscura y moderna para mi restaurante con menu y reservas", {"sec"}),
    ("quiero una pagina web para mi empresa de construccion", W),
    ("crea un sitio web de mi portafolio con proyectos, sobre mi y contacto, estilo minimalista claro", {"sec"}),
    ("create a landing page for a coffee shop", {"est", "sec"}),
    # --- paginas visuales / 3D / animaciones / widgets: NINGUNA pregunta de 'tipo de pagina' ---
    ("Crea una pagina web de un solo archivo con un tanque de guerra 3D realista, usando three.js. El tanque debe verse de lado y un poco en angulo, apoyado sobre una mesa, con casco largo y bajo, torreta redondeada, canon largo con freno de boca, orugas con ruedas a ambos lados y 3 detalles pequenos que lo hagan reconocible (escotilla, ametralladora, caja de herramientas). Colores verde militar con partes metalicas oscuras. Que se pueda girar arrastrando con el mouse y acercar con la rueda. No other libraries, single file.", None),
    ("crea una pagina 3d de un elefante", None), ("hazme una pagina de un perro en 3d con gelatina", None), ("crea una pagina web con un tanque 3d", None),
    ("hazme una pagina con una animacion de particulas", None), ("crea una simulacion del sistema solar en html", None),
    ("crea una pagina con un reloj analogico", None), ("crea una pagina con un cubo 3d que gira", None), ("haz una animacion de lluvia con canvas", None),
    ("build a 3D elephant page", None), ("crea una pagina web que muestre el clima", {"est", "alc"}),
    # --- apps ---
    ("crea una calculadora", P), ("hazme una app de to-do con tkinter", {"est", "alc"}), ("crea un gestor de gastos", P),
    ("crea una calculadora en una pagina web", {"est", "alc"}), ("crea un editor de texto con ventana", {"est", "alc"}), ("hazme un dashboard de ventas", P),
    ("make a calculator app", P),
    ("Crea una calculadora cientifica con tkinter, tema oscuro, historial, exportar a txt, botones de memoria y atajos de teclado", None),
    # --- NO son 'crear desde cero': ninguna tarjeta ---
    ("arregla el bug del login", None), ("explicame que es un decorador", None), ("cambia el color del boton a azul", None),
    ("agrega un boton de borrar a mi app", None), ("que opinas de mi codigo?", None), ("hola", None),
    ("crea un script que renombre archivos", None), ("crea un archivo README", None),
]

# --- SEGUNDA TANDA (escrita DESPUES de ajustar las reglas con la primera: mide si lo ajustado generaliza) ---
CASOS += [
    ("hazme un juego de buscaminas", {"dim", "est", "alc"}), ("crea un shooter 2d con pygame", {"jug", "est", "alc"}), ("crea un juego de memoria con cartas", {"dim", "est", "alc"}),
    ("hazme un juego de domino", J), ("make a platformer game with pygame", {"est", "alc"}),
    ("crea una pagina para mi gimnasio", W), ("hazme una landing para mi app de meditacion", {"est", "sec"}), ("crea mi curriculum en una pagina web", {"est", "sec"}),
    ("quiero una pagina de una pizzeria con menu y mapa", {"est", "sec", "tipo"}), ("hazme un sitio web para vender zapatos", {"est", "sec", "tipo"}),
    ("crea una pagina con un auto 3d que se pueda girar", None), ("hazme una pagina con una casa 3d", None), ("crea una pagina web de una medusa 3d de gelatina", None),
    ("hazme una pagina con una simulacion de gravedad con pelotas", None), ("crea una animacion de fuegos artificiales en una pagina", None),
    ("crea un conversor de monedas", P), ("hazme un cronometro con ventana", {"est", "alc"}), ("crea una app para llevar mis gastos", P),
    ("create a todo app in tkinter", {"est", "alc"}), ("build a weather page", {"est", "alc"}),
    ("mejora el diseno de mi pagina", None), ("por que me sale un error en mi juego?", None), ("traduce este texto al ingles", None), ("agrega sonido a mi juego de snake", None),
    ("hazme un resumen de este archivo", None), ("crea una funcion en python que ordene una lista", None), ("hazme un bot de discord", None),
]


def tarjeta(texto):
    t = A.tipo_pedido(texto, [])
    if not t:
        return None, set()
    return t, {q["id"] for q in A.preguntas(t, texto) if q["id"] != "probar"}


def main():
    falsas = fuera = callados = 0
    filas = []
    for texto, perm in CASOS:
        tipo, ids = tarjeta(texto)
        if perm is None:
            est = "OK" if (not tipo or not ids) else "FALSA ALARMA"   # tarjeta sin preguntas (solo "quieres probarlo?") no cuenta
            falsas += bool(tipo and ids)
        else:
            sobran = ids - perm
            if sobran:
                est = "FUERA DE LUGAR " + ",".join(sorted(sobran)); fuera += 1
            elif not tipo:
                est = "calla (debia preguntar %s)" % ",".join(sorted(perm)); callados += 1
            else:
                est = "OK"
        filas.append((est, tipo or "-", ",".join(sorted(ids)) or "-", texto[:70]))
    for est, tipo, ids, tx in filas:
        print("%-26s %-6s %-14s %s" % (est, tipo, ids, tx))
    n = len(CASOS)
    mal = falsas + fuera
    print("\n%d casos | falsas alarmas: %d | preguntas fuera de lugar: %d | callados: %d | bien: %d/%d (%.0f%%)" % (n, falsas, fuera, callados, n - mal - callados, n, 100 * (n - mal - callados) / n))
    sys.exit(0 if mal == 0 else 1)


if __name__ == "__main__":
    main()
