# -*- coding: utf-8 -*-
import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ); _sys.path.insert(0, _os.path.join(_RAIZ, "benchmarks"))  # la prueba vive en tests/ pero corre desde la raiz del proyecto
"""Kit a medida: cada pagina recibe solo la parte del kit que usa; el JS que queda debe ser valido."""
import glob, os, re, shutil, subprocess, sys, tempfile
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(R, "src", "core"))
import kit_dinamico as K, project_lane as PL
ok = fallos = 0
def check(n, c):
    global ok, fallos
    if c: ok += 1
    else: fallos += 1; print("FALLA:", n)
css, js = PL.libreria_kit()
u = K.Uso('<div class="sn-cta sn-card"><h2>x</h2></div><section data-sn-tema="noche"></section>')
check(":where con varias opciones vale si una vale", K._selector_vale(":where(.sn-cta,.sn-banda)", u))
check(":not no exige lo de adentro", K._selector_vale(":where(.sn-card:not(.sn-card-color))", u))
check("clase que no esta -> fuera", not K._selector_vale(":where(.sn-banda)", u))
check("tema elegido se queda", K._selector_vale('[data-sn-tema="noche"]', u))
check("otro tema -> fuera", not K._selector_vale('[data-sn-tema="dia"]', u))
check("selector sin sn- (base) se queda", K._selector_vale(":where(h1,h2)", u))
c0, j0, i0 = K.kit_a_medida("<html><body><canvas></canvas></body></html>", css, js)
check("pagina sin kit: casi nada y sin JS", len(c0) < 6000 and j0 == "")
check("marca SNKIT v1 se conserva", "SNKIT v1" in c0)
os.environ["SOVNODE_KIT_DINAMICO"] = "0"
check("apagado: kit completo", K.kit_a_medida("<p class='sn-btn'>", css, js)[:2] == (css, js))
os.environ["SOVNODE_KIT_DINAMICO"] = "1"
check("JS con formato raro -> kit completo (nunca rompe)", K.js_a_medida("const SN = 1;", K.Uso("x"))[1] == ["*"])
node = shutil.which("node")
pags = [p for p in glob.glob(os.path.join(R, "workspace", "*.html")) + glob.glob(os.path.join(R, "bench_paginas_out", "*", "*.html"))]
antes = despues = n = 0
for p in pags[:40]:
    h = open(p, encoding="utf-8", errors="ignore").read()
    if "SNKIT v1" not in h:
        continue
    limpio = re.sub(r'<style id="sn-kit">.*?</style>\n?|<script id="sn-kit-js">.*?</script>\n?', "", h, flags=re.S)
    c2, j2, info = K.kit_a_medida(limpio, css, js)
    n += 1; antes += len(css) + len(js); despues += len(c2) + len(j2)
    if node and j2:
        f = os.path.join(tempfile.gettempdir(), "kd_check.js")
        open(f, "w", encoding="utf-8").write(j2)
        r = subprocess.run([node, "--check", f], capture_output=True, text=True)
        check("JS valido en " + os.path.basename(p), r.returncode == 0)
if n:
    print("paginas reales: %d; kit %d -> %d KB en total (%d%%)" % (n, antes // 1024, despues // 1024, 100 * despues // antes))
    check("el kit a medida pesa menos de la mitad", despues < antes / 2)
h = PL.inyectar_kit('<html><head><style>b{}</style></head><body><div class="sn-btn">x</div></body></html>')
check("inyectar_kit usa el kit a medida", "SNKIT v1" in h and len(h) < 60000)
print("OK %d, fallos %d" % (ok, fallos)); sys.exit(1 if fallos else 0)
