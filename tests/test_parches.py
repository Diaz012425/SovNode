import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ); _sys.path.insert(0, _os.path.join(_RAIZ, "benchmarks"))  # la prueba vive en tests/ pero corre desde la raiz del proyecto
"""Prueba offline ($0) de la edicion por PARCHES (SEARCH/REPLACE). python test_parches.py"""
import os, sys, types, pathlib, tempfile
sys.path[:0] = ["src", "src/core", "src/tools"]
import orchestrator as O
import project_lane as PL

ok = True
def chk(n, c):
    global ok; ok &= bool(c); print(("OK    " if c else "FALLA ") + n)

class Sb:
    def __init__(s, r): s.root_dir = r
    def validate_path(s, n): return pathlib.Path(s.root_dir) / n
class Guard: _passthrough = False
class Fake:
    CLOUD_PROVIDER_ANTHROPIC = "anthropic"
    def __init__(s, resp, rt=None):
        s.cloud_backend_enabled = True; s.cloud_api_key = "x"; s.cloud_provider = "anthropic"
        s.tools = types.SimpleNamespace(sandbox=Sb(tempfile.mkdtemp())); s._lexical_guard = Guard()
        s.resp = list(resp); s.llamadas = 0; s.prompts = []; s.systems = []; s.labels = []; s._no_tools_once = False
        s._edit_lane = types.MethodType(O.Orchestrator._edit_lane, s)
        s._pos_adjunto = O.Orchestrator._pos_adjunto
        s._clasificar_pedido = types.MethodType(O.Orchestrator._clasificar_pedido, s)
        if rt is not None:
            seq = list(rt)
            s._revisar_ejecucion = lambda root, rel, c, log_cb=None: (seq.pop(0) if seq else [])
    def _local_profile_active(s): return False
    def _workspace_tools_are_enabled(s): return True
    def _call_llm_raw(s, pr, **k):
        s.llamadas += 1; s.prompts.append(pr); s.systems.append(k.get("system_override", "")); s.labels.append(k.get("perf_label"))
        return s.resp.pop(0), 1, "stop"

CUERPO = "".join('<p id="p%d">parrafo numero %d con algo de texto de relleno para que el archivo sea grande</p>\n' % (i, i) for i in range(90))
ORIG = '<!DOCTYPE html>\n<html>\n<body>\n<h1 id="titulo">Hola</h1>\n<script>\nconst VEL = 1;\nfunction paso(){ return VEL; }\n</script>\n' + CUERPO + '</body>\n</html>\n'
assert len(ORIG) > 6000
def parche(a, b): return "<<<<<<< SEARCH\n%s\n=======\n%s\n>>>>>>> REPLACE\n" % (a, b)
RES = "**Resumen**\n- cambie el titulo y la velocidad de forma concreta"
def nuevo_fk(resp, rt=None):
    fk = Fake(resp, rt); open(os.path.join(fk.tools.sandbox.root_dir, "g.html"), "w").write(ORIG); return fk
PED = "mejora la pagina g.html: cambia el titulo a Adios y sube la velocidad a 2"

# a) parches correctos a la primera: 1 llamada, cambio aplicado, se uso el prompt de parches
fk = nuevo_fk(["PLAN: cambio titulo y velocidad\n" + parche('<h1 id="titulo">Hola</h1>', '<h1 id="titulo">Adios</h1>') + parche("const VEL = 1;", "const VEL = 2;") + RES])
r = O.Orchestrator._project_lane(fk, PED, "Español", "m")
chk("parches a la primera: 1 llamada", fk.llamadas == 1 and r is not None)
chk("   el archivo final lleva los 2 cambios y conserva el resto", r and "Adios" in r and "VEL = 2" in r and "parrafo numero 89" in r)
chk("   se uso el prompt de parches (no el de archivo completo)", "SEARCH" in fk.systems[0] and fk.labels[0] == "EditPatch")
chk("   el resumen del modelo llega al usuario", r and "cambie el titulo" in r)
# b) un bloque no coincide -> 1 llamada corta para repetir solo ese
fk = nuevo_fk(["PLAN: x\n" + parche('<h1 id="titulo">Hola</h1>', '<h1 id="titulo">Adios</h1>') + parche("const VEL = 9;", "const VEL = 2;") + RES,
               parche("const VEL = 1;", "const VEL = 2;")])
r = O.Orchestrator._project_lane(fk, PED, "Español", "m")
chk("un bloque falla -> 2 llamadas y quedan los 2 cambios", fk.llamadas == 2 and r and "Adios" in r and "VEL = 2" in r)
chk("   la 2a llamada pide solo el bloque que fallo", "const VEL = 9;" in fk.prompts[1] and "NO se pudieron aplicar" in fk.prompts[1])
# c) el modelo ignora el formato y devuelve el archivo entero -> se pasa al modo archivo completo
COMPLETO = "PLAN: x\nFILE: g.html\n```html\n%s\n```\n%s" % (ORIG.replace("Hola", "Adios"), RES)
fk = nuevo_fk(["PLAN: aqui va todo el archivo sin bloques", COMPLETO])
r = O.Orchestrator._project_lane(fk, PED, "Español", "m")
chk("sin bloques -> modo archivo completo (2 llamadas) y funciona", fk.llamadas == 2 and r and "Adios" in r and fk.labels[1] == "EditLane")
# d) error al EJECUTAR tras el parche -> 1 llamada corta de correccion con parches
ERR = ["error al EJECUTAR la pagina en el navegador: Uncaught ReferenceError: VELX is not defined (linea 7)"]
fk = nuevo_fk(["PLAN: x\n" + parche("const VEL = 1;", "const VEL = VELX;") + RES, parche("const VEL = VELX;", "const VEL = 2;")], rt=[ERR, []])
r = O.Orchestrator._project_lane(fk, PED, "Español", "m")
chk("error de ejecucion -> correccion con parches y se acepta", fk.llamadas == 2 and r and "VEL = 2" in r and "VELX" not in r)
chk("   la correccion pidio parches, no el archivo", "SEARCH/REPLACE" in fk.prompts[1] and "VELX is not defined" in fk.prompts[1])
# e) archivo chico (< 6000) sigue en modo archivo completo
fk = Fake([COMPLETO.replace(ORIG.replace("Hola", "Adios"), "<html><body><h1>Adios</h1>" + "<p>x</p>" * 30 + "</body></html>")])
open(os.path.join(fk.tools.sandbox.root_dir, "g.html"), "w").write("<html><body><h1>Hola</h1>" + "<p>x</p>" * 30 + "</body></html>")
r = O.Orchestrator._project_lane(fk, PED, "Español", "m")
chk("archivo chico: modo archivo completo, 1 llamada", fk.llamadas == 1 and fk.labels[0] == "EditLane")
# f) parches sobre el pulpo real (si existe): un cambio pequeno se aplica sin tocar lo demas
real = "workspace/octopus-jelly.html"
if os.path.exists(real):
    src = open(real, encoding="utf-8").read()
    n, f = PL.aplicar_parches(src, [("const NODE_RADIUS_TENT = 0.05;    // tentacle node radius in scene units (declared before use)",
                                     "const NODE_RADIUS_TENT = 0.06;    // tentacle node radius in scene units (declared before use)")])
    chk("pulpo real: el parche se aplica y el resto queda igual", not f and len(n) == len(src) and n.count("\n") == src.count("\n"))
print("TODO OK" if ok else "FALLO"); sys.exit(0 if ok else 1)
