import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ); _sys.path.insert(0, _os.path.join(_RAIZ, "benchmarks"))  # la prueba vive en tests/ pero corre desde la raiz del proyecto
"""Prueba offline ($0): los filtros de pedidos reconocen lo mismo en espanol y en ingles. python test_bilingue.py"""
import sys; sys.path[:0] = ["src", "src/core", "src/tools"]
import project_lane as PL
SEA = open("tests_caballito_prompt.txt", encoding="utf-8").read()
c = [("octopus-jelly.html", 2.0), ("seahorse_jelly.html", 3.0), ("juego_3d.py", 1.0)]
ex = [x for x, _ in c]
mal = 0
def chk(n, r, esp):
    global mal; ok = r == esp; mal += not ok; print(("OK    " if ok else "FALLA ") + n, "->", r)
for q, esp in [("crea un juego 3d de autos", True), ("make a 3d racing game", True), ("build a website for my bakery", True),
               ("quiero una calculadora en html", True), ("I want a calculator web app", True), ("hola, crea un juego de ajedrez", True),
               ("hi, make me a chess game", True), ("explicame como funciona una pagina web", False), ("explain how a web page works", False),
               ("que es un juego 3d", False), ("what is a 3d game", False), ("how do I make a game in python", False),
               ("como hago un juego en python", False), ("tell me ideas for a game", False), ("dame ideas para un juego", False),
               ("translate this page", False), (SEA, True)]:
    chk("crear? " + q[:45], PL.es_pedido_grande(q, ex), esp)
for q, esp in [("Fix these problems in octopus-jelly.html, keep everything else: 1. The mantle is an open half-sphere: close it underneath so it looks solid.", "octopus-jelly.html"),
               ("mejora el diseño de la pagina del caballito seahorse", "seahorse_jelly.html"), ("improve the design of the seahorse page", "seahorse_jelly.html"),
               ("make another page, a new website about frogs", None), ("haz otra pagina nueva sobre ranas con animaciones", None),
               ("change the colors of the octopus page to green", "octopus-jelly.html"), (SEA, None)]:
    chk("editar? " + q[:45], PL.objetivo_edicion(q, c), esp)
for q, esp in [("ok, make it 3d", True), ("ok, que sea 3d", True), ("now add music", True), ("ahora ponle musica", True), ("make a new game about cats", False)]:
    chk("seguimiento? " + q, PL.es_seguimiento(q), esp)
for q in ["thanks for the help my friend", "gracias por la ayuda amigo"]:
    chk("charla (no clasificar) " + q, PL.parece_pedido(q), False)
print("\nTODO OK" if not mal else "\nHAY FALLAS"); sys.exit(1 if mal else 0)
