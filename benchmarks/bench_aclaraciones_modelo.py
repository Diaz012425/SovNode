import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ)  # vive en benchmarks/ pero corre desde la raiz del proyecto
"""Mide la decision del MODELO (Haiku) con los mismos 77 casos de bench_aclaraciones.py, para compararlo con las reglas de palabras.
Uso (PowerShell, en esta carpeta):   python bench_aclaraciones_modelo.py
Usa la MISMA clave que ya guardaste en SovNode (panel Motor): la lee de los ajustes de la app, sin que la pegues. Si prefieres otra,
define la variable ANTHROPIC_API_KEY. Cuesta unos centavos en total (77 llamadas de ~150 tokens). La clave nunca se imprime ni se guarda.
Nota: aqui 'debia preguntar' = el caso tiene un conjunto de preguntas permitidas; los ids del modelo no se comparan, solo si pregunta o calla."""
import os, sys, json, urllib.request
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src", "core"))
import aclaraciones as A
import bench_aclaraciones as B

MODELO = os.environ.get("SOVNODE_MODELO_ACLAR", "claude-haiku-5-5")
def _clave():
    k = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if k:
        return k
    try:   # la clave que SovNode ya guarda (QSettings "SovNode"/"SovNode", panel Motor)
        try:
            from PyQt6.QtCore import QSettings
        except Exception:
            from PySide6.QtCore import QSettings
        st = QSettings("SovNode", "SovNode")
        return (st.value("cloud/api_key_anthropic", "", type=str) or st.value("cloud/api_key", "", type=str) or "").strip()
    except Exception:
        return ""


KEY = _clave()
if not KEY:
    sys.exit("No encontre la clave de Anthropic guardada en SovNode (panel Motor). Guardala ahi, o define ANTHROPIC_API_KEY.")
usado = {"in": 0, "out": 0, "stop": "", "raw": ""}


def llamar(sistema, usuario):
    body = json.dumps({"model": MODELO, "max_tokens": 800, "system": sistema,
                       "messages": [{"role": "user", "content": usuario}]}).encode()
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=body, headers={
        "x-api-key": KEY, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        d = json.loads(r.read())
    usado["in"] += d.get("usage", {}).get("input_tokens", 0); usado["out"] += d.get("usage", {}).get("output_tokens", 0)
    txt = "".join(b.get("text", "") for b in d.get("content", []))
    usado["stop"] = d.get("stop_reason", ""); usado["raw"] = txt
    return txt


falsas = callados = bien = malas = 0
for texto, perm in B.CASOS:
    r = A.decidir(texto, llamar)
    if r is None:
        malas += 1; print("RESPUESTA INSERVIBLE", texto, "| fin:", usado["stop"], "| empieza:", repr(usado["raw"][:90]), "| termina:", repr(usado["raw"][-40:])); continue
    pregunta = bool(r)
    if perm is None and pregunta:
        falsas += 1; print("FALSA ALARMA ", texto, "->", [q["titulo"] for q in r])
    elif perm is not None and not pregunta:
        callados += 1; print("CALLADO      ", texto)
    else:
        bien += 1
n = len(B.CASOS)
print("\n%d casos | falsas alarmas: %d | callados: %d | respuestas inservibles: %d | bien: %d/%d (%d%%)" % (n, falsas, callados, malas, bien, n, 100 * bien // n))
print("tokens usados: %d de entrada, %d de salida (el costo exacto: multiplica por el precio de Haiku de tu consola de Anthropic)" % (usado["in"], usado["out"]))
