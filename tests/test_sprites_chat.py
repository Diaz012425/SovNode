import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ); _sys.path.insert(0, _os.path.join(_RAIZ, "benchmarks"))  # la prueba vive en tests/ pero corre desde la raiz del proyecto
"""Prueba offline ($0) de Orchestrator._sprites_para_juego con modelo falso. python test_sprites_chat.py"""
import os, sys, types, pathlib, tempfile, shutil
sys.path[:0] = ["src", "src/core", "src/tools"]
import orchestrator as O
ok = True
def chk(n, c):
    global ok; ok &= bool(c); print(("OK   " if c else "FALLA"), n)
class Sb:
    def __init__(s, r): s.root_dir = r
class Guard: _passthrough = False
class Fake:
    def __init__(s, desc="F1: 1-6 quieto; 7-12 golpe"):
        s.tools = types.SimpleNamespace(sandbox=Sb(tempfile.mkdtemp())); s._lexical_guard = Guard(); s._no_tools_once = False
        s.workspace_tools_enabled = True; s.desc = desc; s.llamadas = 0; s.imagenes = 0
        s._pos_adjunto = O.Orchestrator._pos_adjunto
        s._es_pedido_con_sprites = O.Orchestrator._es_pedido_con_sprites
        s._usa_kit_plataformas = O.Orchestrator._usa_kit_plataformas
        s._guia_kit_plataformas = O.Orchestrator._guia_kit_plataformas
        s._animaciones_kit = types.MethodType(O.Orchestrator._animaciones_kit, s)
        s._workspace_tools_are_enabled = types.MethodType(O.Orchestrator._workspace_tools_are_enabled, s)
    def _call_llm_raw(s, pr, **k):
        s.llamadas += 1; s.imagenes += len(k.get("images") or []); return s.desc, 1, "stop"
f = O.Orchestrator._sprites_para_juego
hoja = os.path.abspath("sprites_prueba/hoja.png")
fk = Fake(); t, nota = f(fk, "hazme un juego de plataformas con este personaje", [hoja], "Español")
root = fk.tools.sandbox.root_dir
chk("pedido de juego + hoja -> bloque con rutas", bool(t) and "imagenes/hoja1/sprite_01.png" in t and "[ARCHIVO ADJUNTO: hoja de sprites" in t)
chk("43 sprites guardados en imagenes/hoja1", len([x for x in os.listdir(os.path.join(root, "imagenes", "hoja1")) if x.startswith("sprite_")]) == 43)
chk("kit: 1 llamada de vision; copia sn_plataformas.js y escribe sprites.js con los pies", fk.llamadas == 1 and fk.imagenes == 1 and os.path.isfile(os.path.join(root, "sn_plataformas.js")) and "pie_x" in open(os.path.join(root, "imagenes", "hoja1", "sprites.js")).read())
chk("kit: el pedido trae la forma del html con el kit y las animaciones (respaldo por filas si la vision no da JSON)", "SNPlataformas.iniciar" in t and '"quieto"' in t)
chk("el texto del usuario queda primero (los detectores lo ven)", t.startswith("hazme un juego de plataformas"))
chk("no queda la carpeta temporal", not os.path.exists(os.path.join(root, "imagenes", "_tmp_hoja")))
t2, _ = f(fk, "otro juego con este personaje", [hoja], "Español")
chk("2a hoja va a imagenes/hoja2 (no pisa)", bool(t2) and "imagenes/hoja2/" in t2 and os.path.isdir(os.path.join(root, "imagenes", "hoja1")))
fk = Fake(); t, _ = f(fk, "describe esta imagen", [hoja], "Español")
chk("sin pedido de juego -> None (camino normal)", t is None and fk.llamadas == 0)
fk = Fake(); fk.workspace_has_folder = False; t, _ = f(fk, "hazme un juego con este personaje", [hoja], "Español")
chk("sin carpeta asignada -> None", t is None)
from PIL import Image, ImageDraw
im = Image.new("RGB", (200, 200), (255, 255, 255)); ImageDraw.Draw(im).ellipse([40, 40, 160, 160], fill=(200, 0, 0))
p = os.path.join(tempfile.mkdtemp(), "logo.png"); im.save(p)
fk = Fake(); t, _ = f(fk, "hazme un juego con este logo", [p], "Español")
chk("imagen con 1 solo dibujo (logo) -> None, y no deja carpetas", t is None and not os.path.isdir(os.path.join(fk.tools.sandbox.root_dir, "imagenes", "hoja1")))
fk = Fake(desc="[ERROR] Claude API devolvio HTTP 529"); t, _ = f(fk, "hazme un juego de peleas con este personaje", [hoja], "Español")
chk("genero de pelea: sin kit; si la vision falla, igual sale el bloque sin descripcion", bool(t) and "QUE MUESTRA" not in t and "sprite_01.png" in t and "SNPlataformas" not in t)
fk = Fake(); t, _ = f(fk, "hazme un juego en pygame con este personaje", [hoja], "Español")
chk("pygame: sin kit, con la descripcion por vision", bool(t) and "1-6 quieto" in t and "SNPlataformas" not in t)
fk = Fake(desc='{"quieto":[1,2,3,4,5,6],"correr":[19,20,21,22,23,24],"saltar":[35],"caer":[36],"herido":[99]}'); t, _ = f(fk, "hazme un plataformero con este personaje", [hoja], "Español")
chk("kit: usa el JSON de la vision y descarta numeros que no existen", "sprite_35.png" in t and "sprite_99" not in t)
# 3-dic (prueba real de Stephen): "plataformero" sin la palabra "juego", y la hoja usada en el mensaje SIGUIENTE
fk = Fake(); t, _ = f(fk, "hazme un plataformero para este personaje", [hoja], "Español")
chk("'hazme un plataformero para este personaje' se reconoce como juego", bool(t) and "sprite_01.png" in t)
E = O.Orchestrator._es_pedido_con_sprites
chk("no confunde 'pagina de una playa' ni 'describe esta foto' con juego", not E("hazme una pagina de una playa") and not E("describe esta foto"))
fk = Fake(); fk._rutas = types.MethodType(O.Orchestrator._rutas_para_sprites, fk)
r1 = fk._rutas("que ves en esta imagen", hoja, [])
r2 = fk._rutas("adelante, usa ese personaje, todos sus sprites", None, [])
r3 = fk._rutas("cuentame un chiste", None, [])
chk("recuerda la imagen del turno anterior cuando se habla del personaje/sprites", r1 == [hoja] and r2 == [hoja] and r3 is None)
print("\nTODO OK" if ok else "\nHAY FALLAS"); sys.exit(0 if ok else 1)
