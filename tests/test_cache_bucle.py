# -*- coding: utf-8 -*-
import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ); _sys.path.insert(0, _os.path.join(_RAIZ, "benchmarks"))  # la prueba vive en tests/ pero corre desde la raiz del proyecto
"""Regla A (10-dic): en el bucle de herramientas, sin prefijo reutilizable, el mensaje NO se marca para cache. Sin API."""
import os, sys, types
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _s in ("src", "src/core", "src/tools", "src/ui"):
    sys.path.insert(0, os.path.join(R, _s))
import orchestrator as O
cls = next(v for v in vars(O).values() if isinstance(v, type) and hasattr(v, "_claude_user_content"))
ok = fallos = 0
def check(n, c):
    global ok, fallos
    if c: ok += 1
    else: fallos += 1; print("FALLA:", n)
def nuevo(etq):
    d = types.SimpleNamespace(CLAUDE_CACHE_MIN_PROMPT_CHARS=cls.CLAUDE_CACHE_MIN_PROMPT_CHARS, _etiqueta_llamada=etq)
    return d
def marcado(c):
    return isinstance(c, list) and any(isinstance(b, dict) and "cache_control" in b for b in c)
largo = "x" * 9000
os.environ.pop("SOVNODE_CACHE_BUCLE", None)
check("fuera del bucle se marca como antes", marcado(cls._claude_user_content(nuevo("ProjectLane"), largo, None)))
check("en el bucle sin prefijo NO se marca", cls._claude_user_content(nuevo("ToolCall-P3"), largo, None) == largo)
d = nuevo("ToolCall-P3"); cls._claude_user_content(d, largo, None)
c2 = cls._claude_user_content(d, largo + "y" * 500, None)
check("en el bucle CON prefijo se sigue marcando el tramo nuevo", marcado(c2) and c2[0]["text"] == largo)
check("corto: igual que antes (texto plano)", cls._claude_user_content(nuevo("ToolCall-P2"), "hola", None) == "hola")
os.environ["SOVNODE_CACHE_BUCLE"] = "0"
check("con SOVNODE_CACHE_BUCLE=0 vuelve a marcar", marcado(cls._claude_user_content(nuevo("ToolCall-P3"), largo, None)))
os.environ.pop("SOVNODE_CACHE_BUCLE", None)
img = cls._claude_user_content(nuevo("ToolCall-P3"), largo, ["AAAA"])
check("con imagen: bloques sin marca", isinstance(img, list) and img[0]["type"] == "image" and not marcado(img))
print("cache bucle: %d bien, %d fallos" % (ok, fallos))
sys.exit(1 if fallos else 0)
