import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ); _sys.path.insert(0, _os.path.join(_RAIZ, "benchmarks"))  # la prueba vive en tests/ pero corre desde la raiz del proyecto
"""Prueba offline ($0) de los OJOS (captura + 1 llamada con imagen). python test_ojos.py"""
import os, sys, types, pathlib, tempfile, json
sys.path[:0] = ["src", "src/core", "src/tools"]
import orchestrator as O
import project_lane as PL
import subprocess

ok = True
def chk(n, c):
    global ok; ok &= bool(c); print(("OK    " if c else "FALLA ") + n)

class Guard: _passthrough = False
class Fake:
    def __init__(s, resp):
        s._lexical_guard = Guard(); s.resp = list(resp); s.llamadas = 0; s.imgs = []; s.labels = []; s._no_tools_once = False
        s._ojos = types.MethodType(O.Orchestrator._ojos, s)
        s._revisar_ejecucion = lambda root, rel, c, log_cb=None: []
    def _call_llm_raw(s, pr, **k):
        s.llamadas += 1; s.imgs.append(k.get("images")); s.labels.append(k.get("perf_label"))
        s.hilos = getattr(s, "hilos", []) + [getattr(s, "_hilo_previo", None)]; s.prompts = getattr(s, "prompts", []) + [pr]; s.systems = getattr(s, "systems", []) + [k.get("system_override")]
        return s.resp.pop(0), 1, "stop"

def parche(a, b): return "<<<<<<< SEARCH\n%s\n=======\n%s\n>>>>>>> REPLACE\n" % (a, b)
HTML = '<!DOCTYPE html>\n<html>\n<body>\n<canvas></canvas>\n<script type="module">\nimport * as THREE from "three";\nconst EYE_R = 0.9;\nscene.background = new THREE.Color(0xffffff);\nfunction loop(){ requestAnimationFrame(loop); renderer.render(scene, camera); }\nloop();\n</script>\n</body>\n</html>\n'

def con_captura(cap_ok):
    real = subprocess.run
    def fake(cmd, **kw):
        if "--captura" in cmd:
            if cap_ok:
                open(cmd[cmd.index("--captura") + 1], "wb").write(b"\x89PNG fake")
            return types.SimpleNamespace(stdout=json.dumps({"ok": True, "captura_ok": cap_ok}) + "\n", stderr="")
        return real(cmd, **kw)
    subprocess.run = fake
    return real

root = tempfile.mkdtemp()
open(os.path.join(root, "p.html"), "w").write(HTML)
real = con_captura(True)
try:
    # 1) dice OK: no cambia nada, una sola llamada, con imagen
    f = Fake(["OK"])
    nv, nota = f._ojos(root, "p.html", HTML, "pulpo 3d", "Spanish", "claude-haiku-5-5")
    chk("OK: no cambia el archivo", nv is None)
    chk("OK: 1 sola llamada y con imagen", f.llamadas == 1 and f.imgs[0] and f.labels[0] == "Ojos")
    chk("OK: nota honesta", "no vi defectos" in nota)
    # 2) parche visual valido (con 2 vueltas explicitas: ahora el defecto es 1 sola mirada)
    os.environ["SOVNODE_OJOS_VUELTAS"] = "2"
    f = Fake(["DEFECTOS: el ojo es enorme\n" + parche("const EYE_R = 0.9;", "const EYE_R = 0.35;"), "LISTA: ojo chico si\nOK"])
    nv, nota = f._ojos(root, "p.html", HTML, "pulpo 3d", "Spanish", "claude-haiku-5-5")
    chk("parche: aplica el cambio", nv is not None and "EYE_R = 0.35" in nv and "EYE_R = 0.9" not in nv)
    chk("parche: 2 miradas (corrige y VERIFICA) y nota honesta", f.llamadas == 2 and "el ojo es enorme" in nota and "volver a mirar" in nota)
    f = Fake(["DEFECTOS: el ojo es enorme\n" + parche("const EYE_R = 0.9;", "const EYE_R = 0.35;"), "DEFECTOS: la cola no es espiral\n" + parche("NO_EXISTE", "x")])
    nv, nota = f._ojos(root, "p.html", HTML, "pulpo 3d", "Spanish", "claude-haiku-5-5")
    chk("2a mirada ve otro defecto sin arreglar: lo dice", nv is not None and "todavía vi" in nota and "cola" in nota)
    os.environ["SOVNODE_OJOS_VUELTAS"] = "1"   # una sola vuelta (el defecto ahora es 2: la 2a se salta gratis si las medidas ya no ven defectos)
    f = Fake(["DEFECTOS: el ojo es enorme\n" + parche("const EYE_R = 0.9;", "const EYE_R = 0.35;")])
    nv, nota = f._ojos(root, "p.html", HTML, "pulpo 3d", "Spanish", "claude-haiku-5-5")
    chk("con 1 sola vuelta: avisa que no esta verificado", f.llamadas == 1 and "no está verificado" in nota)
    # 3) parche que no coincide: se conserva el original
    f = Fake([parche("const NO_EXISTE = 1;", "x")])
    nv, nota = f._ojos(root, "p.html", HTML, "pulpo 3d", "Spanish", "claude-haiku-5-5")
    chk("no coincide: se conserva el original", nv is None)
    # 4) parche que rompe la revision: se rechaza
    f = Fake([parche("requestAnimationFrame(loop); ", "")])
    nv, nota = f._ojos(root, "p.html", HTML, "pulpo 3d", "Spanish", "claude-haiku-5-5")
    chk("quita el bucle de animacion: rechazado", nv is None)
    # 5) modelo local: no se usa
    f = Fake(["OK"]); nv, nota = f._ojos(root, "p.html", HTML, "x", "Spanish", "llama3")
    chk("modelo local: omitido, 0 llamadas", f.llamadas == 0)
    # 6) apagado por variable
    os.environ["SOVNODE_OJOS"] = "0"; f = Fake(["OK"]); f._ojos(root, "p.html", HTML, "x", "Spanish", "claude-haiku-5-5")
    chk("SOVNODE_OJOS=0: 0 llamadas", f.llamadas == 0); del os.environ["SOVNODE_OJOS"]
finally:
    subprocess.run = real
# 7) sin captura util (pantalla en blanco): no llama al modelo
real = con_captura(False)
try:
    f = Fake(["OK"]); nv, nota = f._ojos(root, "p.html", HTML, "x", "Spanish", "claude-haiku-5-5")
    chk("captura en blanco: 0 llamadas (no gasta)", f.llamadas == 0 and nv is None)
finally:
    subprocess.run = real
# 8) mismo hilo: el modelo recibe su prompt anterior + lo que respondio, y un mensaje corto con la captura
real = con_captura(True)
try:
    f = Fake(["OK"])
    hilo = ("PEDIDO+ARCHIVO ORIGINAL", "<<<<<<< SEARCH\na\n=======\nb\n>>>>>>> REPLACE")
    nv, nota = f._ojos(root, "p.html", HTML, "pulpo 3d", "Spanish", "claude-haiku-5-5", hilo=hilo, system_prev="SYS PREVIO <<<<<<< SEARCH")
    chk("hilo: se pasa el intercambio previo", f.hilos[0] == [hilo])
    chk("hilo: prompt corto (no reenvia el archivo)", f.prompts[0].startswith("Esta es la CAPTURA") and "const EYE_R" not in f.prompts[0])
    chk("hilo: mismo system que la llamada anterior (cache)", f.systems[0] == "SYS PREVIO <<<<<<< SEARCH")
    chk("hilo: etiqueta Ojos+hilo", f.labels[0] == "Ojos+hilo")
    f = Fake(["OK"]); f._ojos(root, "p.html", HTML, "pulpo 3d", "Spanish", "claude-haiku-5-5")
    chk("sin hilo: prompt completo con el archivo", "const EYE_R" in f.prompts[0] and f.hilos[0] is None)
    os.environ["SOVNODE_OJOS_HILO"] = "0"; f = Fake(["OK"])
    f._ojos(root, "p.html", HTML, "pulpo 3d", "Spanish", "claude-haiku-5-5", hilo=hilo, system_prev="S")
    chk("SOVNODE_OJOS_HILO=0: vuelve al modo sin hilo", f.hilos[0] is None); del os.environ["SOVNODE_OJOS_HILO"]
finally:
    subprocess.run = real
# 8b) la lista de CALIDAD escrita antes de construir llega a los ojos (con y sin hilo)
real = con_captura(True)
try:
    f = Fake(["OK"]); f._ojos(root, "p.html", HTML, "x", "Spanish", "claude-haiku-5-5", calidad="hocico largo; ojo chico")
    chk("calidad: va en el prompt de los ojos", "hocico largo; ojo chico" in f.prompts[0] and "LISTA DE CALIDAD" in f.prompts[0])
    f = Fake(["OK"]); f._ojos(root, "p.html", HTML, "x", "Spanish", "claude-haiku-5-5", hilo=("a", "b"), system_prev="S", calidad="cola en espiral")
    chk("calidad: tambien en el modo hilo", "cola en espiral" in f.prompts[0])
finally:
    subprocess.run = real
chk("extraer_calidad", PL.extraer_calidad("PLAN: x\nCALIDAD: a; b\nFILE: y") == "a; b" and PL.extraer_calidad("sin lista") == "")
# 9) armado de mensajes de la API
class M: CLAUDE_CACHE_MIN_PROMPT_CHARS = 100
m = M(); m._claude_user_content = types.MethodType(O.Orchestrator._claude_user_content, m); m._claude_messages_con_hilo = types.MethodType(O.Orchestrator._claude_messages_con_hilo, m)
big = "x" * 5000
m._hilo_previo = [(big, "respuesta previa")]
msgs = m._claude_messages_con_hilo("mira", ["QUJD"])
chk("mensajes: user, assistant, user(con imagen)", [x["role"] for x in msgs] == ["user", "assistant", "user"])
chk("mensajes: la imagen va en el ultimo", any(isinstance(b, dict) and b.get("type") == "image" for b in msgs[2]["content"]))
chk("mensajes: el primero lleva cache_control", any(isinstance(b, dict) and b.get("cache_control") for b in msgs[0]["content"]))
chk("mensajes: el hilo se usa una sola vez", len(m._claude_messages_con_hilo("otra", None)) == 1)
chk("ojos_dice_ok / defectos", PL.ojos_dice_ok("OK") and not PL.ojos_dice_ok("OK\n<<<<<<< SEARCH") and PL.ojos_defectos("DEFECTOS: a b\nx") == "a b")
chk("archivos temporales borrados", not [x for x in os.listdir(root) if x.startswith(".sovnode_")])
print("\nTODO OK" if ok else "\nHAY FALLAS"); sys.exit(0 if ok else 1)
