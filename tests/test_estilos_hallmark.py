import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ); _sys.path.insert(0, _os.path.join(_RAIZ, "benchmarks"))  # la prueba vive en tests/ pero corre desde la raiz del proyecto
# test_estilos_hallmark.py -- la biblioteca de estilos con los temas de Hallmark (5-dic-2026). Uso: python test_estilos_hallmark.py
import os, re, sys
os.environ["SOVNODE_ESTILOS"] = "1"
AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(AQUI, "src", "core"))
import estilos_biblioteca as E
import hallmark_temas as H

OK = [0]; FALLOS = []


def chk(c, m):
    if c:
        OK[0] += 1
    else:
        FALLOS.append(m); print("FALLO:", m)


# OKLCH -> hex con valores de referencia
for v, ref in (("oklch(62.8% 0.2577 29.23)", "#ff0000"), ("oklch(100% 0 0)", "#ffffff"), ("oklch(0% 0 0)", "#000000"), ("oklch(86.6% 0.295 142.5)", "#00ff00")):
    chk(H.oklch_a_hex(v) == ref, "oklch %s -> %s (esperado %s)" % (v, H.oklch_a_hex(v), ref))
chk(H.oklch_a_hex("oklch(var(--x) 0 0)") is None, "oklch con var() debe dar None")

lib = E.cargar()
chk(len(lib) == 50, "temas cargados: %d" % len(lib))
for e in lib.values():
    v = e["vars"]
    chk(E.contraste(v["--texto"], v["--fondo"]) >= 4.5, "%s texto/fondo %.2f" % (e["id"], E.contraste(v["--texto"], v["--fondo"])))
    chk(E.contraste(v["--marca"], v["--fondo"]) >= 4.5, "%s marca/fondo %.2f" % (e["id"], E.contraste(v["--marca"], v["--fondo"])))
    chk(E.contraste(v["--acento"], v["--fondo"]) >= 3, "%s acento/fondo %.2f" % (e["id"], E.contraste(v["--acento"], v["--fondo"])))
    chk(E.contraste(v["--sobre-marca"], v["--marca"]) >= 4.5, "%s boton marca %.2f" % (e["id"], E.contraste(v["--sobre-marca"], v["--marca"])))
    chk(E.contraste(v["--sobre-acento-vivo"], v["--acento-vivo"]) >= 4.5, "%s relleno vivo %.2f" % (e["id"], E.contraste(v["--sobre-acento-vivo"], v["--acento-vivo"])))
    chk(E.contraste(v["--texto"], v["--tarjeta"]) >= 4.5, "%s texto/tarjeta" % e["id"])
    chk(all(u.startswith(("https://fonts.googleapis.com/", "https://api.fontshare.com/")) for u in e["links"]) and e["links"], "%s enlaces de fuentes" % e["id"])
    chk(not re.search(r"[<>\"]", e["vars"]["--fuente-titulo"] + e["vars"]["--fuente"]), "%s fuente sin caracteres raros" % e["id"])
    chk(len(e["palabras"]) >= 10, "%s pocas palabras clave" % e["id"])

# eleccion por el tema del pedido
cand = list(lib.values())
for pedido, esperado in (("Crea una pagina web para mi cafeteria", "hm-vellum"), ("landing de un gimnasio con planes", "hm-sport"),
                         ("pagina para una clinica dental", "hm-dose"), ("landing para una app de meditacion y sueno", "hm-ribbon"),
                         ("portafolio de fotografia", "hm-darkroom"), ("tienda online de stickers", "hm-sticker"),
                         ("make a landing page for my bakery", "hm-vellum"), ("web de un festival de musica en vivo", "hm-overprint")):
    ids = [e["id"] for e in E.afines_al_pedido(pedido, cand)]
    chk(esperado in ids, "%r -> %s (esperado %s)" % (pedido, ids, esperado))
chk(E.afines_al_pedido("hola", cand) == [], "un saludo no elige tema")
chk(E.afines_al_pedido("crea una pagina web", cand) == [], "palabras generales no eligen tema")
e1 = E.elegir("pagina de un bar de vinos oscura")
chk(e1 is not None and e1["tono"] == "oscuro", "pedido oscuro -> tema oscuro (%s)" % (e1 and e1["id"]))

# aplicar a una pagina del kit
pag = '<html lang="es" data-sn-tema="sobrio" data-sn-estilo="hm-cobalt"><head><title>x</title></head><body><a class="sn-btn">a</a></body></html>'
h = E.aplicar_estilo(pag)
chk('<style id="sn-estilo">' in h and "--marca:" in h and "fonts.googleapis.com" in h, "aplicar_estilo inserta variables y fuentes")
chk(E.aplicar_estilo(h).count('<style id="sn-estilo">') == 1, "aplicar dos veces no duplica")
chk("sn-estilo" not in E.quitar_estilo(h).split("<body")[0].replace('data-sn-estilo', ''), "quitar_estilo")
oscura = pag.replace('data-sn-tema="sobrio"', 'data-sn-tema="grafito"')
chk('<style id="sn-estilo">' not in E.aplicar_estilo(oscura), "tema claro NO se aplica sobre una pagina armada en tono oscuro")
viva = E.css_de(lib["hm-brutal"])
chk("--acento-vivo" in viva and ".sn-btn-alt" in viva, "acento vivo para rellenos (brutal)")
print("OK %d, fallos %d" % (OK[0], len(FALLOS)))
sys.exit(1 if FALLOS else 0)
