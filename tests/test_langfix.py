# -*- coding: utf-8 -*-
import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ); _sys.path.insert(0, _os.path.join(_RAIZ, "benchmarks"))  # la prueba vive en tests/ pero corre desde la raiz del proyecto
"""langfix: con la interfaz en ingles, la Terminal y los pasos salen en ingles; en español no cambia nada."""
import os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(R, "src", "core"))
import langfix as L, pensamientos_humanos as P
ok = fallos = 0
def check(n, c):
    global ok, fallos
    if c: ok += 1
    else: fallos += 1; print("FALLA:", n)
corpus = open(os.path.join(R, "_deploy_4dic", "langfix_corpus.txt"), encoding="utf-8").read().splitlines()
antes, despues, quedan = L.cobertura(corpus)
print("lineas reales con español: %d -> %d" % (antes, despues))
check("cobertura del log real (>= 95%%)", despues <= max(1, antes // 20))
L.poner_idioma("Español")
check("en español no toca nada", all(L.traducir(l) == l for l in corpus))
check("pasos en español", P.humanizar_paso("cost", "Llamada a x · $0.01").startswith("Consulté"))
L.poner_idioma("English")
check("pasos en ingles", P.humanizar_paso("cost", "Llamada a x · $0.01") == "Asked the model · $0.01")
check("pensamiento en ingles", P.humanizar_paso("model", "PLAN: algo") in P._MODELO_EN)
check("creado en ingles", P.humanizar_paso("tool_done", "Creó a.html") in ("Done, I built a.html", "Finished shaping a.html"))
check("etiqueta", L.traducir("[CALIDAD] lista que debe cumplir: a, b") == "[QUALITY] checklist it must meet: a, b")
check("varias lineas", L.traducir("[PASO] x\n[TIEMPO] turno 3 s en total: 1 s esperando al modelo (1 llamadas) y 2 s en el resto (Python, disco, pantalla, voz)").endswith("(Python, disk, screen, voice)"))
check("texto desconocido queda igual", L.traducir("hola mundo") == "hola mundo")
check("ingles queda igual", L.traducir("Turn completed successfully") == "Turn completed successfully")
check("nunca lanza", L.traducir(None) is None and L.traducir("") == "")
# 7-dic: la Terminal sigue el idioma del PEDIDO
lin = "[CALIDAD] lista que debe cumplir: a, b"
L.poner_idioma("Español"); L.poner_idioma_turno("English")
check("pedido en ingles + interfaz español -> ingles", L.traducir_log(lin).startswith("[QUALITY]"))
check("los pasos de la interfaz siguen en español", L.traducir(lin) == lin)
L.poner_idioma("English"); L.poner_idioma_turno("Spanish")
check("pedido en español + interfaz ingles -> español", L.traducir_log(lin) == lin)
L.poner_idioma_turno(None)
check("sin turno manda la interfaz", L.traducir_log(lin).startswith("[QUALITY]"))
L.poner_idioma("Español")
check("sin turno e interfaz español -> igual", L.traducir_log(lin) == lin)
check("traducir_log nunca lanza", L.traducir_log(None) is None and L.traducir_log("") == "")
L.poner_idioma("Español")
print("OK %d, fallos %d" % (ok, fallos)); sys.exit(1 if fallos else 0)
