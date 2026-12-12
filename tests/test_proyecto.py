import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ); _sys.path.insert(0, _os.path.join(_RAIZ, "benchmarks"))  # la prueba vive en tests/ pero corre desde la raiz del proyecto
"""Prueba offline ($0) del carril de proyecto con un modelo falso. python test_proyecto.py"""
import os, sys, types, pathlib, tempfile
sys.path[:0] = ["src", "src/core", "src/tools"]
os.environ.pop("SOVNODE_PROJECT_LANE", None)
import orchestrator as O
import project_lane as PL

MALO = "PLAN: pygame\nFILE: j.py\n```python\nimport sys\ndef f():\n    return zzz\nf()\n```\nlisto"
BUENO = "FILE: j.py\n```python\nimport sys\nprint('ok')\nsys.exit(0)\n```\n"
class Sb:
    def __init__(s, r): s.root_dir = r
    def validate_path(s, n): return pathlib.Path(s.root_dir) / n
class Guard: _passthrough = False
class Fake:
    CLOUD_PROVIDER_ANTHROPIC = "anthropic"
    def __init__(s, resp):
        s.cloud_backend_enabled = True; s.cloud_api_key = "x"; s.cloud_provider = "anthropic"
        s.tools = types.SimpleNamespace(sandbox=Sb(tempfile.mkdtemp())); s._lexical_guard = Guard()
        s.resp = list(resp); s.llamadas = 0; s._no_tools_once = False
        s._edit_lane = types.MethodType(O.Orchestrator._edit_lane, s)
        s._pos_adjunto = O.Orchestrator._pos_adjunto
    def _local_profile_active(s): return False
    def _workspace_tools_are_enabled(s): return True
    def _call_llm_raw(s, pr, **k):
        s.llamadas += 1; return s.resp.pop(0), 1, "stop"
f = O.Orchestrator._project_lane
ok = True
fk = Fake([MALO, BUENO]); r = f(fk, "crea un juego de poker con 3 oponentes", "Español", "m")
ok &= fk.llamadas == 2 and r and "write_file" in r and "PLAN" in r; print("falla->corrige:", fk.llamadas, bool(r))
fk = Fake([BUENO]); r = f(fk, "crea un juego de snake", "Español", "m"); ok &= fk.llamadas == 1 and bool(r); print("bien a la primera:", fk.llamadas)
fk = Fake([BUENO]); r = f(fk, "ordena esta lista de numeros", "Español", "m"); ok &= r is None and fk.llamadas == 0; print("no aplica:", r)
fk = Fake(["no hay codigo", "tampoco"]); r = f(fk, "crea un juego de snake", "Español", "m"); ok &= r is None; print("sin archivo->normal:", r)

HTML0 = "<!DOCTYPE html><html><body><div id=\"a\">hola</div><script>var x=1;</script>" + "<p>texto</p>" * 30 + "</body></html>"
HTML1 = "PLAN: mejoro\nFILE: p.html\n```html\n" + HTML0.replace("hola", "hola mundo mejorado") + "\n```\n**Resumen**\n- cambie el titulo del hero de forma concreta"
fk = Fake([HTML1]); open(os.path.join(fk.tools.sandbox.root_dir, "p.html"), "w").write(HTML0)
r = f(fk, "mejora la pagina con un diseno mas profesional", "Espanol", "m")
ok &= fk.llamadas == 1 and bool(r) and '"path": "p.html"' in r and "Resumen" in r
print("edicion 1 llamada:", fk.llamadas, bool(r), os.path.isdir(os.path.join(fk.tools.sandbox.root_dir, ".sovnode_backups")))
ok &= os.path.isdir(os.path.join(fk.tools.sandbox.root_dir, ".sovnode_backups"))
CORTO = "FILE: p.html\n```html\n<html><body>hola</body></html>\n```"
fk = Fake([CORTO, CORTO]); open(os.path.join(fk.tools.sandbox.root_dir, "p.html"), "w").write(HTML0)
r = f(fk, "mejora la pagina con un diseno mas profesional", "Espanol", "m")
ok &= fk.llamadas == 2 and r is None; print("edicion corta -> 2 llamadas y camino normal:", fk.llamadas, r)
fk = Fake([HTML1]); open(os.path.join(fk.tools.sandbox.root_dir, "p.html"), "w").write(HTML0)
r = f(fk, "arregla el error de la pagina", "Espanol", "m")
ok &= fk.llamadas == 0 and r is None; print("bug -> no entra:", fk.llamadas)
os.environ["SOVNODE_PROJECT_LANE"] = "0"
fk = Fake([BUENO]); r = f(fk, "crea un juego de snake", "Español", "m"); ok &= r is None and fk.llamadas == 0; print("apagado:", r)
print("TODO OK" if ok else "FALLO"); sys.exit(0 if ok else 1)
