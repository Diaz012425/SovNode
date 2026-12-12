import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ); _sys.path.insert(0, _os.path.join(_RAIZ, "benchmarks"))  # la prueba vive en tests/ pero corre desde la raiz del proyecto
"""Prueba offline ($0) de src/core/sprites.py con una hoja sintetica. python test_sprites.py"""
import os, sys, tempfile
sys.path[:0] = ["src/core", "."]
from PIL import Image, ImageDraw
import sprites as SP

S = 4; W, H = 420, 300
im = Image.new("RGB", (W * S, H * S), (255, 255, 255)); d = ImageDraw.Draw(im)
e = lambda a, b, c_, d_, col: d.ellipse([a * S, b * S, c_ * S, d_ * S], fill=col)
r = lambda a, b, c_, d_, col: d.rectangle([a * S, b * S, c_ * S, d_ * S], fill=col)
for i in range(4):
    x = 20 + i * 70; y = 30 + (i % 2) * 4
    e(x, y, x + 44, y + 50, (200, 40, 40)); e(x + 10, y + 12, x + 18, y + 22, (255, 255, 255))
e(30, 130, 100, 200, (30, 110, 200)); e(50, 150, 80, 180, (255, 255, 255))
r(130, 140, 160, 200, (60, 160, 60)); r(163, 150, 169, 180, (160, 160, 160))
e(210, 150, 250, 190, (240, 190, 30))
d.rectangle([300 * S, 250 * S, 300 * S + 5, 250 * S + 5], fill=(0, 0, 0))   # polvo
im = im.resize((W, H), Image.LANCZOS)
tmp = tempfile.mkdtemp(); ruta = os.path.join(tmp, "hoja.png"); im.save(ruta)
ok = True
def chk(n, c):
    global ok; ok &= bool(c); print(("OK   " if c else "FALLA"), n)
m = SP.procesar(ruta, os.path.join(tmp, "out"))
chk("7 sprites (el polvo no cuenta, la pieza pegada al sprite no se corta)", len(m["sprites"]) == 7)
chk("2 filas; la 1a tiene 4 cuadros iguales", m["filas"] == 2 and sum(1 for s in m["sprites"] if s["fila"] == 1) == 4
    and len({(s["ancho"], s["alto"]) for s in m["sprites"] if s["fila"] == 1}) == 1)
a = Image.open(os.path.join(tmp, "out", "sprite_01.png")).convert("RGBA")
chk("fondo transparente en la esquina", a.getpixel((0, 0))[3] == 0)
chk("los ojos blancos DENTRO del dibujo se conservan", any(a.getpixel((x, y))[3] == 255 and a.getpixel((x, y))[:3] == (255, 255, 255) for x in range(a.width) for y in range(a.height)))
chk("manifest y hoja de contacto creados", all(os.path.isfile(os.path.join(tmp, "out", f)) for f in ("manifest.json", "_contacto.png")))
t = SP.resumen_para_modelo(m)
chk("resumen para el modelo con rutas exactas", "imagenes/sprite_01.png" in t and "fila 1" in t)
m2 = SP.procesar(ruta, os.path.join(tmp, "out2"), hueco=1)
chk("con hueco mas chico (1) la pieza pegada se separa: mas sprites", len(m2["sprites"]) > 7)
# imagen que ya trae transparencia: no se toca el fondo
tr = Image.new("RGBA", (60, 60), (0, 0, 0, 0)); ImageDraw.Draw(tr).ellipse([10, 10, 50, 50], fill=(255, 0, 0, 255)); p2 = os.path.join(tmp, "t.png"); tr.save(p2)
m3 = SP.procesar(p2, os.path.join(tmp, "out3"))
chk("PNG con transparencia real: 1 sprite y nota correcta", len(m3["sprites"]) == 1 and "transparencia" in m3["nota"])
# sprites que se TOCAN: 3 figuras pegadas deben separarse por el valle
j = Image.new("RGB", (400, 120), (255, 255, 255)); dj = ImageDraw.Draw(j)
for i in range(5):   # 5 separadas (para que la mediana sea el ancho de UN sprite)
    dj.ellipse([10 + i * 50, 10, 50 + i * 50, 50], fill=(200, 40, 40))
for i in range(3):   # 3 pegadas (se tocan) en la fila de abajo
    dj.ellipse([20 + i * 34, 70, 60 + i * 34, 110], fill=(30, 110, 200))
dj.rectangle([20, 85, 130, 95], fill=(30, 110, 200))   # las une
p3 = os.path.join(tmp, "pegados.png"); j.save(p3)
m4 = SP.procesar(p3, os.path.join(tmp, "out4"))
f2 = [s for s in m4["sprites"] if s["fila"] == 2]
chk("3 sprites pegados se parten en 3 (marcados 'partido')", len(f2) == 3 and all(s.get("partido") for s in f2))
print("\nTODO OK" if ok else "\nHAY FALLAS"); sys.exit(0 if ok else 1)
