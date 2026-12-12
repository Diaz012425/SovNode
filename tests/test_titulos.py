import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ); _sys.path.insert(0, _os.path.join(_RAIZ, "benchmarks"))  # la prueba vive en tests/ pero corre desde la raiz del proyecto
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src", "core"))
from titulos import titulo_chat as T
ok = True
def chk(n, c):
    global ok
    print(("OK    " if c else "FALLA ") + n); ok = ok and bool(c)
chk("tanque", T("Crea una página web de un solo archivo con un tanque de guerra 3D realista, usando three.js. El tanque debe verse de lado") == "Tanque de guerra 3D realista")
chk("elefante 3d", T("crea una pagina 3d de un elefante de gelatina que se arrastra") == "Elefante de gelatina 3D")
chk("poker", T("hazme un juego de poker contra la máquina") == "Juego de poker contra la máquina")
chk("calculadora", T("quiero una calculadora con historial") == "Calculadora con historial")
chk("ingles", T("Please create a snake game in pygame") == "Snake game in pygame")
chk("corto y sin cola", all(len(T(q)) <= 40 for q in ["Crea una pagina web de un solo archivo con " + "palabra " * 30]))
chk("vacio -> ''", T("") == "" and T("a") == "")
os.environ["SOVNODE_TITULOS"] = "0"; chk("apagable", T("hazme una calculadora") == "")
print("\nTODO OK" if ok else "\nHAY FALLAS"); sys.exit(0 if ok else 1)
