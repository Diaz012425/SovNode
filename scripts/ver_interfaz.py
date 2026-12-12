import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ)  # vive en scripts/ pero corre desde la raiz del proyecto
"""
ver_interfaz.py - Fotos de las burbujas de chat REALES de SovNode, sin escribir en el chat ($0 de API).

Que hace:
  1. Abre las mismas clases de la interfaz (MessageBubble) en una ventana invisible.
  2. Les pone respuestas: unos casos fijos (diff, secciones, imagenes, respuesta vacia...)
     y, si existe, las respuestas reales de tu ultima corrida de regresion.py
     (benchmark_out/respuestas_ultima.json).
  3. Saca una foto de cada par (tu mensaje + respuesta) y arma paginas tipo collage en
     benchmark_out/interfaz/  ->  abre pagina_01.png, pagina_02.png... y revisa de un vistazo.

Uso:
    python ver_interfaz.py            -> casos fijos + ultima corrida de regresion.py
    python ver_interfaz.py --fijos    -> solo los casos fijos
"""
import os
import sys
import json
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for sub in ("src", os.path.join("src", "core"), os.path.join("src", "tools"), os.path.join("src", "ui")):
    sys.path.insert(0, os.path.join(ROOT, sub))

from PyQt6.QtWidgets import QApplication, QWidget, QVBoxLayout, QLabel  # noqa: E402
from PyQt6.QtGui import QImage, QPainter, QColor, QFont, QPixmap  # noqa: E402
from PyQt6.QtCore import Qt  # noqa: E402

OUT = os.path.join(ROOT, "benchmark_out", "interfaz")
ANCHO = 900
ALTO_PAGINA = 2600


def _imagen_prueba(color, w=640, h=420):
    img = QImage(w, h, QImage.Format.Format_RGB32)
    img.fill(QColor(color))
    p = os.path.join(tempfile.gettempdir(), "sovnode_ver_%s.png" % color.strip("#"))
    img.save(p, "PNG")
    return p


def casos_fijos():
    img1, img2 = _imagen_prueba("#3a7bd5"), _imagen_prueba("#e07a5f")
    return [
        dict(escenario="fijo: respuesta con secciones",
             pedido="por que falla mi juego?",
             respuesta="**Qué pasó**\n1. La variable `score` se reiniciaba en cada vuelta.\n2. Por eso el récord nunca subía.\n\n"
                       "**Arreglo**\nMoví `score = 0` fuera del bucle.\n\n**Para comprobarlo**\n1. Abre el juego.\n2. Gana dos rondas y mira el récord."),
        dict(escenario="fijo: cierre con diff",
             pedido="mejora el juego de la calculadora",
             respuesta="Listo: apliqué el cambio en `juego_calculadora.py`. Cambios:\n\n```diff\n+     best_score = 0\n"
                       "-     score += 10 * level + bonus\n+     score += 10 * level + bonus + speed_bonus\n```"),
        dict(escenario="fijo: codigo python", pedido="dame una funcion que invierta un texto",
             respuesta="Aquí está:\n\n```python\ndef invertir(s):\n    return s[::-1]\n```\n\nUsa el corte `[::-1]`."),
        dict(escenario="fijo: lista y tabla", pedido="compara listas y tuplas",
             respuesta="- **Lista**: se puede cambiar.\n- **Tupla**: no se puede cambiar.\n\n| Tipo | Cambia |\n|---|---|\n| list | sí |\n| tuple | no |"),
        dict(escenario="fijo: texto largo", pedido="explica que es una API",
             respuesta=("Una API es una forma acordada en que dos programas se hablan. " * 25).strip()),
        dict(escenario="fijo: 1 imagen adjunta", pedido="que hay en esta imagen?", imagenes=[img1],
             respuesta="Es un rectángulo azul."),
        dict(escenario="fijo: 2 imagenes adjuntas", pedido="compara estas dos", imagenes=[img1, img2],
             respuesta="La primera es azul y la segunda naranja."),
        dict(escenario="fijo: respuesta vacia (procesando)", pedido="mejora el juego", respuesta=""),
        dict(escenario="fijo: error", pedido="hola", respuesta="[ERROR] No pude contactar al modelo (500).", error=True),
    ]


def main():
    solo_fijos = "--fijos" in sys.argv
    app = QApplication(sys.argv)
    import sovnode_qt as S  # la interfaz real

    # Mismo tema que la app (por defecto "Minimal Dark"); otro: --tema "Cyberpunk Dark"
    tema = "Minimal Dark"
    if "--tema" in sys.argv:
        tema = sys.argv[sys.argv.index("--tema") + 1]
    if tema in S.THEMES:
        S._ACTIVE_THEME.clear()
        S._ACTIVE_THEME.update(S.THEMES[tema])
        try:
            S.math_render.set_equation_color(S.THEMES[tema]["text"])
        except Exception:
            pass
    print("Tema:", tema)
    fam = S.load_app_fonts()
    S._RESOLVED_FONT_FAMILY = fam
    app.setFont(QFont(fam, 10))
    try:
        app.setStyleSheet(S.build_style(S._ACTIVE_THEME, font_family=fam))
    except Exception as e:
        print("Aviso: no se pudo aplicar el estilo:", e)

    casos = casos_fijos()
    ultima = os.path.join(ROOT, "benchmark_out", "respuestas_ultima.json")
    if not solo_fijos and os.path.exists(ultima):
        try:
            casos += json.load(open(ultima, encoding="utf-8"))
            print("Incluye %s" % ultima)
        except Exception as e:
            print("No se pudo leer %s: %s" % (ultima, e))

    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        if f.endswith(".png"):
            os.remove(os.path.join(OUT, f))
    bg = QColor(S._ACTIVE_THEME.get("bg", "#171717"))
    fotos = []
    problemas = []
    for i, c in enumerate(casos, 1):
        host = QWidget()
        host.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
        host.setFixedWidth(ANCHO)
        host.setStyleSheet("background: %s;" % bg.name())
        lay = QVBoxLayout(host)
        lay.setContentsMargins(16, 10, 16, 10)
        titulo = QLabel("%02d  %s" % (i, c.get("escenario", "")))
        titulo.setStyleSheet("color: #E0B000; font-size: 12px; font-weight: bold;")
        lay.addWidget(titulo)
        try:
            u = S.MessageBubble(sender="user", content=c.get("pedido", ""), timestamp="12:00",
                                parent=host, image_paths=c.get("imagenes"))
            a = S.MessageBubble(sender="assistant", content=c.get("respuesta", ""), timestamp="12:00",
                                is_error=bool(c.get("error")), parent=host)
            lay.addWidget(u)
            lay.addWidget(a)
        except Exception as e:
            problemas.append("%02d %s: la burbuja fallo al crearse: %r" % (i, c.get("escenario"), e))
            continue
        host.show()
        for _ in range(6):
            app.processEvents()
        host.adjustSize()
        for _ in range(3):
            app.processEvents()
        pm = host.grab()
        ruta = os.path.join(OUT, "%02d.png" % i)
        pm.save(ruta, "PNG")
        fotos.append(pm)
        host.close()
        host.deleteLater()

    # collage en paginas
    paginas, actual, alto = [], [], 0
    for pm in fotos:
        if actual and alto + pm.height() > ALTO_PAGINA:
            paginas.append(actual)
            actual, alto = [], 0
        actual.append(pm)
        alto += pm.height() + 6
    if actual:
        paginas.append(actual)
    for n, grupo in enumerate(paginas, 1):
        h = sum(p.height() + 6 for p in grupo)
        hoja = QPixmap(ANCHO, max(h, 1))
        hoja.fill(QColor("#000000"))
        pt = QPainter(hoja)
        y = 0
        for p in grupo:
            pt.drawPixmap(0, y, p)
            y += p.height() + 6
        pt.end()
        hoja.save(os.path.join(OUT, "pagina_%02d.png" % n), "PNG")

    print("\nListo: %d fotos y %d paginas en %s" % (len(fotos), len(paginas), OUT))
    print("Abre pagina_01.png y revisa: textos, codigo, diff, imagenes redondeadas, el boton de tres puntos.")
    for p in problemas:
        print("PROBLEMA:", p)
    return 1 if problemas else 0


if __name__ == "__main__":
    sys.exit(main())
