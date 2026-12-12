import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ); _sys.path.insert(0, _os.path.join(_RAIZ, "benchmarks"))  # la prueba vive en tests/ pero corre desde la raiz del proyecto
import sys, os, re, datetime
sys.path[:0] = [sys.argv[1]]
import project_lane as PL
F = []
def ok(c, m):
    print(("OK   " if c else "FALLA"), m)
    if not c: F.append(m)
fut = (datetime.datetime.now() + datetime.timedelta(days=30)).strftime("%Y-%m-%dT20:00")
base = '''<html lang="es" data-sn-tema="TEMA" data-sn-fuente="moderna"><head></head><body>
<section class="sn-hero"><h1>Hola</h1><a class="sn-btn">Ir</a></section>
<ol class="sn-linea"><li>a</li></ol><div class="sn-cinta"><span>x</span></div>
<div class="sn-planes"><div class="sn-plan sn-dest">p</div></div><article class="sn-card">c</article>
<h2 data-sn-escribir>Una frase clave corta</h2><p data-sn-escribir>Segunda frase que sobra</p>
<h2 data-sn-escribir>uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince dieciseis diecisiete dieciocho diecinueve veinte veintiuno</h2>
<div class="sn-cuenta" data-sn-cuenta="FUT"></div><div class="sn-cuenta" data-sn-cuenta="2020-01-01T10:00"></div><div class="sn-cuenta" data-sn-cuenta="pronto"></div>
<div class="sn-comparar" data-sn-comparar><div class="sn-antes">a</div><div class="sn-despues">b</div></div>
<div class="sn-comparar" data-sn-comparar><p>sin partes</p></div>
</body></html>'''.replace("FUT", fut)
PL._RECETA_PENDIENTE["v"] = None
o = PL.inyectar_extras(base.replace("TEMA", "neon"))
auto = re.search(r'data-sn-auto="([^"]*)"', o).group(1).split()
ok(auto == ["linea", "borde", "cinta", "hundir", "iman"], "tema moderno: todos los automaticos (%s)" % auto)
o2 = PL.inyectar_extras(base.replace("TEMA", "sobrio"))
ok(re.search(r'data-sn-auto="([^"]*)"', o2).group(1) == "linea", "tema sobrio: solo la linea")
o3 = PL.inyectar_extras(base.replace("TEMA", "crema"))
ok(re.search(r'data-sn-auto="([^"]*)"', o3).group(1).split() == ["linea", "cinta", "iman"], "tema calido: sin borde ni hundir")
PL._RECETA_PENDIENTE["v"] = "salud"
o4 = PL.inyectar_extras(base.replace("TEMA", "neon"))
ok(re.search(r'data-sn-auto="([^"]*)"', o4).group(1) == "linea", "receta salud: sobria aunque el tema sea moderno")
PL._RECETA_PENDIENTE["v"] = None
ok(o.count("data-sn-escribir") == 1, "escribir: solo 1 (y no la frase de 21 palabras)")
ok(fut in o and "2020-01-01" not in o and "pronto" not in o, "cuenta: queda la futura, se quitan la pasada y la invalida")
ok(o.count('data-sn-comparar>') + o.count('data-sn-comparar ') == 1 and "data-sn-x-comparar" in o, "comparador sin antes/despues se desactiva")
ok(PL.inyectar_extras(o) == o, "idempotente")
ok("data-sn-auto" not in PL.inyectar_extras('<html><head></head><body><p>sin kit</p></body></html>'), "pagina sin kit: no toca nada")
print("FALLOS:", len(F))
