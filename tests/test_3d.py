import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ); _sys.path.insert(0, _os.path.join(_RAIZ, "benchmarks"))  # la prueba vive en tests/ pero corre desde la raiz del proyecto
"""Prueba offline ($0) de la base 3D para paginas: pista en el prompt + revision gratis de errores tipicos. python test_3d.py"""
import os, sys, types, pathlib, tempfile
sys.path[:0] = ["src", "src/core", "src/tools"]
import orchestrator as O
import project_lane as PL

ok = True
def chk(n, c):
    global ok; ok &= bool(c); print(("OK    " if c else "FALLA ") + n)

THREE = '<script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>'
MALO2D = "<html><body>" + THREE + "<script>const scene=new THREE.Scene();scene.background=new THREE.Color(0xeeeeee);let pts=[{x:0,y:0,px:0,py:0}];function step(){p.y+=G;}function loop(){requestAnimationFrame(loop);renderer.render(scene,camera);}</script></body></html>"
BUENO = "<html><body>" + THREE + "<script>const scene=new THREE.Scene();scene.background=new THREE.Color(0xeeeeee);let pts=[{x:0,y:0,z:0,px:0,py:0,pz:0}];function loop(){requestAnimationFrame(loop);renderer.render(scene,camera);}</script></body></html>"
SINSCRIPT = "<html><body><script>const s=new THREE.Scene();new THREE.OrbitControls(camera);renderer.render(s,c);requestAnimationFrame(f)</script></body></html>"
PEDIDO = "haz que la pagina sea 3D"
r = PL.revisar_3d_html(PEDIDO, MALO2D)
chk("simulacion 2D (px,py sin pz) se detecta", any("pz" in x for x in r))
chk("pagina 3D bien hecha no da problemas", PL.revisar_3d_html(PEDIDO, BUENO) == [])
r = PL.revisar_3d_html(PEDIDO, SINSCRIPT)
chk("OrbitControls inexistente + sin script de three.js", any("OrbitControls" in x for x in r) and any("no carga" in x for x in r))
chk("pedido 3D sin three.js", PL.revisar_3d_html(PEDIDO, "<html><canvas></canvas></html>") != [])
chk("pedido que no es 3D y pagina normal: no revisa", PL.revisar_3d_html("mejora los colores", "<html><body>hola</body></html>") == [])
chk("pista 3D solo para html 3D", PL.pista_3d_html(PEDIDO, "a.html") == PL.PISTA_3D_S3D + PL.API_S3D + PL.GUIA_MODELADO and PL.pista_3d_html(PEDIDO, "a.py") == "" and PL.pista_3d_html("mejora colores", "a.html") == "")
chk("pista menciona gravedad en Y, z real y r128", "SOLO sobre Y" in PL.PISTA_3D_WEB and "x, y, z" in PL.PISTA_3D_WEB and "r128" in PL.PISTA_3D_WEB)
chk("efecto 3D con CSS no cuenta como escena 3D", not PL.es_pedido_3d("ponle un efecto 3D a las tarjetas con css") and PL.pista_3d_html("ponle un efecto 3D a las tarjetas", "a.html") == "")
chk("detecta 'tres dimensiones' y 'tridimensional'", PL.es_pedido_3d("quiero en tres dimensiones") and PL.es_pedido_3d("algo tridimensional") and not PL.es_pedido_3d("hazlo mas rapido"))

# flujo del carril de edicion: la 1a respuesta es 2D disfrazado -> 1 llamada de correccion -> queda aceptada
class Sb:
    def __init__(s, r): s.root_dir = r
    def validate_path(s, n): return pathlib.Path(s.root_dir) / n
class Guard: _passthrough = False
class Fake:
    CLOUD_PROVIDER_ANTHROPIC = "anthropic"
    def __init__(s, resp):
        s.cloud_backend_enabled = True; s.cloud_api_key = "x"; s.cloud_provider = "anthropic"
        s.tools = types.SimpleNamespace(sandbox=Sb(tempfile.mkdtemp())); s._lexical_guard = Guard()
        s.resp = list(resp); s.llamadas = 0; s.prompts = []; s.systems = []; s._no_tools_once = False
        s._edit_lane = types.MethodType(O.Orchestrator._edit_lane, s)
        s._pos_adjunto = O.Orchestrator._pos_adjunto
        s._clasificar_pedido = types.MethodType(O.Orchestrator._clasificar_pedido, s)
    def _local_profile_active(s): return False
    def _workspace_tools_are_enabled(s): return True
    def _call_llm_raw(s, pr, **k):
        s.llamadas += 1; s.prompts.append(pr); s.systems.append(k.get("system_override", "")); return s.resp.pop(0), 1, "stop"
ORIG = "<!DOCTYPE html><html><body><canvas id=\"c\"></canvas><div id=\"ui\"></div><script>var x=1;</script>" + "<p>texto</p>" * 40 + "</body></html>"
def resp(cuerpo): return "PLAN: 3D\nFILE: g.html\n```html\n%s\n```\n**Resumen**\n- cambio concreto" % cuerpo
RELLENO = "<!-- " + "x" * 600 + " -->"
M2 = ORIG.replace("<script>var x=1;</script>", THREE + "<script>const sc=new THREE.Scene();scene.background=new THREE.Color(0xeeeeee);let p={x:0,y:0,px:0,py:0};function l(){requestAnimationFrame(l);renderer.render(s,c);}</script>") + RELLENO
B3 = ORIG.replace("<script>var x=1;</script>", THREE + "<script>const sc=new THREE.Scene();scene.background=new THREE.Color(0xeeeeee);let p={x:0,y:0,z:0,px:0,py:0,pz:0};function l(){requestAnimationFrame(l);renderer.render(s,c);}</script>") + RELLENO
fk = Fake([resp(M2), resp(B3)]); open(os.path.join(fk.tools.sandbox.root_dir, "g.html"), "w").write(ORIG)
r = O.Orchestrator._project_lane(fk, "haz que la pagina g.html sea 3D", "Español", "m")
chk("edicion 3D: 2D disfrazado -> 2 llamadas y se acepta la corregida", fk.llamadas == 2 and r and '"path": "g.html"' in r and "pz" in r)
chk("   el system prompt llevo la base 3D", "BASE 3D PARA PAGINAS WEB" in fk.systems[0])
chk("   la correccion recibio el problema concreto", "pz" in fk.prompts[1])
fk = Fake([resp(B3)]); open(os.path.join(fk.tools.sandbox.root_dir, "g.html"), "w").write(ORIG)
r = O.Orchestrator._project_lane(fk, "haz que la pagina g.html sea 3D", "Español", "m")
chk("edicion 3D buena a la primera: 1 llamada", fk.llamadas == 1 and r)
fk = Fake([resp(ORIG.replace("hola", "hola") + RELLENO)]); open(os.path.join(fk.tools.sandbox.root_dir, "g.html"), "w").write(ORIG)
r = O.Orchestrator._project_lane(fk, "mejora la pagina g.html con mas colores", "Español", "m")
chk("edicion NO 3D: sin base 3D en el prompt", fk.llamadas >= 1 and "BASE 3D" not in fk.systems[0])

# revision de EJECUCION (proceso aparte): se simula con un revisor falso
def con_rt(fk, resultados):
    seq = list(resultados)
    fk.rt_llamadas = 0
    def f(root, rel, contenido, log_cb=None):
        fk.rt_llamadas += 1
        return seq.pop(0) if seq else []
    fk._revisar_ejecucion = f
    return fk
ERR = ["error al EJECUTAR la pagina en el navegador: Uncaught ReferenceError: NODE_RADIUS_TENT is not defined (linea 10)"]
# a) la 1a version da error de ejecucion, la correccion corre limpia -> 2 llamadas y se acepta la corregida
fk = con_rt(Fake([resp(B3), resp(B3 + "<!-- arreglado -->")]), [ERR, []]); open(os.path.join(fk.tools.sandbox.root_dir, "g.html"), "w").write(ORIG)
r = O.Orchestrator._project_lane(fk, "haz que la pagina g.html sea 3D", "Español", "m")
chk("ejecucion: error en la 1a -> 1 correccion y se acepta", fk.llamadas == 2 and r and "arreglado" in r and fk.rt_llamadas == 2)
chk("   la correccion recibio el error de ejecucion", "NODE_RADIUS_TENT" in fk.prompts[1])
# b) siempre falla y el original corria limpio -> se rechaza (no devuelve la pagina rota)
fk = con_rt(Fake([resp(B3), resp(B3 + "<!-- otra -->")]), [ERR, ERR, []]); open(os.path.join(fk.tools.sandbox.root_dir, "g.html"), "w").write(ORIG)
r = O.Orchestrator._project_lane(fk, "haz que la pagina g.html sea 3D", "Español", "m")
chk("ejecucion: sigue fallando y el original estaba limpio -> se rechaza", r is None and fk.llamadas == 2)
# c) el original TAMBIEN fallaba -> la edicion no lo empeora y se acepta
fk = con_rt(Fake([resp(B3), resp(B3 + "<!-- otra -->")]), [ERR, ERR, ERR]); open(os.path.join(fk.tools.sandbox.root_dir, "g.html"), "w").write(ORIG)
r = O.Orchestrator._project_lane(fk, "haz que la pagina g.html sea 3D", "Español", "m")
chk("ejecucion: el original ya fallaba -> se acepta", r is not None and '"path": "g.html"' in r)
# d) no se pudo revisar (None) -> no cuenta como error
fk = con_rt(Fake([resp(B3)]), [None]); open(os.path.join(fk.tools.sandbox.root_dir, "g.html"), "w").write(ORIG)
r = O.Orchestrator._project_lane(fk, "haz que la pagina g.html sea 3D", "Español", "m")
chk("ejecucion: None (no se pudo revisar) -> 1 llamada y se acepta", fk.llamadas == 1 and r)
# e) el revisor real, aqui sin QtWebEngine, devuelve None sin romper
real = types.SimpleNamespace()
res = O.Orchestrator._revisar_ejecucion(real, tempfile.mkdtemp(), "g.html", "<html></html>")
chk("ejecucion: revisor real sin QtWebEngine -> None (no se pudo revisar)", res is None)
print("TODO OK" if ok else "FALLO"); sys.exit(0 if ok else 1)
