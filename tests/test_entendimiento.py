import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ); _sys.path.insert(0, _os.path.join(_RAIZ, "benchmarks"))  # la prueba vive en tests/ pero corre desde la raiz del proyecto
"""Mide cuantos pedidos mal escritos entiende la capa 1 (gratis, sin modelo). Uso: python test_entendimiento.py"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src", "core"))
import project_lane as PL

CANDS = [("sovnode_pagina.html", 2.0), ("snake.py", 1.0)]
CASOS = [
 ("crear", "quiero que crees una pagina donde haya una gelatina de sandia"),
 ("crear", "hazme un juego de snake"),
 ("crear", "aaa necesito una pajina web pa mi restaurante"),
 ("crear", "creame un jeugo de pong en pygame"),
 ("crear", "quiero un juego 3d de carros porfa"),
 ("crear", "armame una app de notas con tkinter"),
 ("crear", "haz una calculadora q se vea bonita"),
 ("crear", "me puedes hacer una pagina de portafolio?"),
 ("crear", "kiero una landing para vender zapatos"),
 ("crear", "programame un dashboard de ventas"),
 ("crear", "dame un juego de ajedres"),
 ("crear", "necesito una simulacion de particulas con fisica"),
 ("crear", "crea un jueguito de naves espaciales"),
 ("crear", "make me a snake game"),
 ("crear", "pone una pagina web con animacion de lluvia"),
 ("crear", "genera un shooter 2d que sea divertido"),
 ("crear", "quiero hacer una app pa llevar mis gastos"),
 ("crear", "una pagina de sandia que se mueva con fisicas"),
 ("editar", "mejora la pagina de sovnode"),
 ("editar", "mejorala, ponle mas colores a la pagina"),
 ("editar", "cambia el diseño de la pajina de sovnode y agrega un footer"),
 ("editar", "mejora el juego snake y agregale niveles"),
 ("editar", "rediseña la pagina sovnode para que se vea mas pro"),
 ("editar", "agregale un menu a la pagina de sovnode"),
 ("otro", "que es una pagina web?"),
 ("otro", "explicame como funciona pygame"),
 ("otro", "hola como estas"),
 ("otro", "por que me sale error en mi codigo"),
 ("otro", "arregla el bug de snake.py"),
 ("otro", "cuanto cuesta usar claude haiku"),
 ("otro", "resume este texto: la historia de panama es larga"),
 ("otro", "como hago una pagina web?"),
 ("otro", "quiero entender como funciona esta app"),
 ("otro", "gracias"),
 ("otro", "dime 3 ideas de juegos que pueda hacer"),
 ("otro", "traduceme esto al ingles: hola mundo"),
]

def etiqueta(t):
    if PL.objetivo_edicion(t, CANDS):
        return "editar"
    if PL.es_pedido_grande(t, [c[0] for c in CANDS]):
        return "crear"
    return "otro"

if __name__ == "__main__":
    ok = 0
    for esp, t in CASOS:
        got = etiqueta(t)
        ok += got == esp
        print(("OK  " if got == esp else "FALLA"), f"esperado={esp:6} obtuvo={got:6} | {t}")
    print(f"\nCAPA 1: {ok}/{len(CASOS)} correctos")
