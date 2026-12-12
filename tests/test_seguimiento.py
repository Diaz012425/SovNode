import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ); _sys.path.insert(0, _os.path.join(_RAIZ, "benchmarks"))  # la prueba vive en tests/ pero corre desde la raiz del proyecto
"""Prueba offline ($0) del seguimiento: libreta + clasificador con contexto + pregunta cuando hay duda. python test_seguimiento.py"""
import os, sys, types, pathlib, tempfile
sys.path[:0] = ["src", "src/core", "src/tools"]
for k in ("SOVNODE_PROJECT_LANE", "SOVNODE_CLASIF", "SOVNODE_LIBRETA"):
    os.environ.pop(k, None)
import orchestrator as O
import project_lane as PL
import libreta as LB

HTML0 = "<!DOCTYPE html><html><body><div id=\"a\">hola</div><script>var x=1;</script>" + "<p>texto</p>" * 30 + "</body></html>"
THREE = '<script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script><script>const s=new THREE.Scene();s.background=new THREE.Color(0xeeeeee);function l(){requestAnimationFrame(l);renderer.render(s,c);}</script>'
def respuesta(nombre): return "PLAN: lo pongo en 3D\nFILE: %s\n```html\n%s\n```\n**Resumen**\n- cambie el contenido de forma concreta y visible" % (nombre, HTML0.replace("hola", "hola 3D").replace("<script>var x=1;</script>", THREE))

class Sb:
    def __init__(s, r): s.root_dir = r
    def validate_path(s, n): return pathlib.Path(s.root_dir) / n
class Guard: _passthrough = False
class Fake:
    CLOUD_PROVIDER_ANTHROPIC = "anthropic"
    def __init__(s, resp, archivos):
        s.cloud_backend_enabled = True; s.cloud_api_key = "x"; s.cloud_provider = "anthropic"
        s.tools = types.SimpleNamespace(sandbox=Sb(tempfile.mkdtemp())); s._lexical_guard = Guard()
        s.resp = list(resp); s.llamadas = 0; s.prompts = []; s._no_tools_once = False
        for a in archivos:
            open(os.path.join(s.tools.sandbox.root_dir, a), "w").write(HTML0)
        for a in archivos:   # el ultimo de la lista queda como el mas reciente
            LB.registrar(s.tools.sandbox.root_dir, a, "pedido de " + a, "resumen de " + a)
        s._edit_lane = types.MethodType(O.Orchestrator._edit_lane, s)
        s._pos_adjunto = O.Orchestrator._pos_adjunto
        s._clasificar_pedido = types.MethodType(O.Orchestrator._clasificar_pedido, s)
        s._texto_duda = O.Orchestrator._texto_duda
    def _local_profile_active(s): return False
    def _workspace_tools_are_enabled(s): return True
    def _call_llm_raw(s, pr, **k):
        s.llamadas += 1; s.prompts.append(pr); return s.resp.pop(0), 1, "stop"

f = O.Orchestrator._project_lane
ok = True
def chk(nombre, cond):
    global ok; ok &= bool(cond); print(("OK    " if cond else "FALLA ") + nombre)

# 1) un solo archivo reciente: el seguimiento va directo (0 llamadas extra) y recibe el contexto
fk = Fake([respuesta("p.html")], ["p.html"]); r = f(fk, "ok, quiero que sea 3D", "Español", "m")
chk("1 archivo: seguimiento directo, 1 llamada", fk.llamadas == 1 and r and '"path": "p.html"' in r)
chk("   el modelo recibio el contexto del pedido anterior", "pedido anterior del usuario sobre este archivo: 'pedido de p.html'" in fk.prompts[0])

# 2) dos archivos recientes y sin pista: pregunta, sin gastar ninguna llamada
fk = Fake([], ["a.html", "b.html"]); r = f(fk, "ok, quiero que sea 3D", "Español", "m")
chk("2 archivos sin pista: pregunta a cual (0 llamadas)", fk.llamadas == 0 and r and "a.html" in r and "b.html" in r and "cuál" in r)

# 3) con el nombre en el mensaje no hay duda
fk = Fake([respuesta("a.html")], ["a.html", "b.html"]); r = f(fk, "ok, que a.html sea 3D", "Español", "m")
chk("nombre en el mensaje: sin duda", fk.llamadas == 1 and r and '"path": "a.html"' in r)

# 4) el usuario eligio en el panel: marcador [Archivo objetivo: ...]
fk = Fake([respuesta("a.html")], ["a.html", "b.html"]); r = f(fk, "ok, quiero que sea 3D\n\n[Archivo objetivo: a.html]", "Español", "m")
chk("marcador del panel: edita ESE archivo", fk.llamadas == 1 and r and '"path": "a.html"' in r and "[Archivo objetivo" not in fk.prompts[0])

# 5) clasificador con contexto: 'mejor en tres dimensiones' no esta en la lista de palabras
fk = Fake(["EDITAR p.html", respuesta("p.html")], ["p.html"]); r = f(fk, "mejor en tres dimensiones", "Español", "m")
chk("clasificador -> EDITAR: 2 llamadas (1 minima + edicion)", fk.llamadas == 2 and r and '"path": "p.html"' in r)
chk("   el clasificador vio los archivos recientes", "Archivos recientes" in fk.prompts[0] and "pedido de p.html" in fk.prompts[0])

# 6) clasificador dice DUDA -> texto de pregunta
fk = Fake(["DUDA a.html b.html"], ["a.html", "b.html"]); r = f(fk, "mejor en tres dimensiones", "Español", "m")
chk("clasificador -> DUDA: pregunta", fk.llamadas == 1 and r and "a.html" in r and "b.html" in r)

# 7) clasificador dice OTRO -> camino normal (None)
fk = Fake(["OTRO"], ["p.html"]); r = f(fk, "gracias por la ayuda amigo", "Español", "m")
chk("charla: no clasifica ni toca nada", fk.llamadas == 0 and r is None)
fk = Fake(["OTRO"], ["p.html"]); r = f(fk, "una cosa mas sobre el clima de hoy", "Español", "m")
chk("clasificador -> OTRO: camino normal", fk.llamadas == 1 and r is None)

# 8) sin libreta no cambia nada
fk = Fake([], []); r = f(fk, "hola que tal como estas hoy", "Español", "m")
chk("sin archivos recientes: no llama", fk.llamadas == 0 and r is None)

# 9) respuestas de DUDA y EDITAR mal escritas
chk("leer DUDA", PL.leer_clasificacion("DUDA a.html, b.py", ["a.html", "b.py"]) == ("duda", ["a.html", "b.py"]))
chk("leer EDITAR con comillas", PL.leer_clasificacion("EDITAR `a.html`", ["a.html"]) == ("editar", "a.html"))
chk("leer basura -> otro", PL.leer_clasificacion("no se", ["a.html"]) == ("otro", None))

# 10) ambiguo(): pistas de tipo
d = tempfile.mkdtemp()
for n in ("sandia.html", "snake.py"): open(os.path.join(d, n), "w").write("x"); LB.registrar(d, n, "p")
chk("ambiguo: 'que sea 3D' -> 2 candidatos", len(LB.ambiguo(d, "que sea 3D")) == 2)
chk("ambiguo: 'la pagina en 3D' -> 1 (html) -> sin duda", LB.ambiguo(d, "la pagina en 3D") == [])
chk("ambiguo: 'el juego mas rapido' -> 1 (py) -> sin duda", LB.ambiguo(d, "el juego mas rapido") == [])
chk("ambiguo: nombra 'sandia' -> sin duda", LB.ambiguo(d, "ponle sandia mas grande") == [])

print("TODO OK" if ok else "FALLO"); sys.exit(0 if ok else 1)
