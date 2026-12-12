import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ); _sys.path.insert(0, _os.path.join(_RAIZ, "benchmarks"))  # la prueba vive en tests/ pero corre desde la raiz del proyecto
import os, sys, random, re, json, tempfile
sys.path[:0] = [sys.argv[1]]
import project_lane as PL
PL._RECIENTES_ARCHIVO = os.path.join(tempfile.mkdtemp(), "rec.json")
F = []
def ok(c, m):
    print(("OK   " if c else "FALLA"), m)
    if not c: F.append(m)

# 1) direccion: tema elegido por Python, variado, resaltado coherente
temas, letras, res_ = [], [], []
for i in range(40):
    txt, r = PL.direccion_creativa("crea una pagina para mi portafolio, me llamo stephen diaz", rnd=random.Random(i))
    m = re.search(r'data-sn-tema="(\w+)"', txt); temas.append(m.group(1) if m else None)
    letras.append(re.search(r'data-sn-fuente="(\w+)"', txt).group(1))
    mr = re.search(r'data-sn-resalta="(\w+)"', txt); res_.append(mr.group(1) if mr else None)
    if i < 3: print("   ", r)
ok(all(temas), "siempre trae un tema elegido por Python")
ok(len(set(temas)) >= 5, "portafolio: temas variados (%s)" % sorted(set(temas)))
ok(all(temas[i] != temas[i+1] for i in range(len(temas)-1)), "nunca el mismo tema dos veces seguidas")
ok(sum(1 for t in temas if t == "grafito") <= 12, "grafito ya no domina (%d de 40)" % temas.count("grafito"))
ok(all(r is None or r in PL._RESALTA_LETRA[l] for r, l in zip(res_, letras)), "el resaltado siempre combina con la letra")
ok(sum(1 for r in res_ if r) >= 12, "el resaltado aparece seguido (%d de 40)" % sum(1 for r in res_ if r))
# gimnasio: temas del negocio
tg = set()
for i in range(30):
    txt, r = PL.direccion_creativa("crea una pagina de un gymnasio", rnd=random.Random(100+i))
    tg.add(re.search(r'data-sn-tema="(\w+)"', txt).group(1))
ok(tg <= {"energia","selva","neon","grafito","cobalto","pastel","tecno","oceano","sobrio","papel","salud","bosque","crema","tinta","vino","noche","floral","tierra"}, "temas validos")
print("    gimnasio usa:", sorted(tg))
# 2) contraste: todos los temas tienen acento legible? (tinta se evita si no)
for t in ["crema","bosque","oceano","pastel","tecno","sobrio","salud","energia","floral","tierra","noche","grafito","tinta","selva","vino","neon","papel","cobalto"]:
    c = PL._colores_tema(t)
    ok(c.get("--acento") and c.get("--fondo"), "colores del tema %s leidos (acento/fondo %.1f)" % (t, PL._contraste_hex(c["--acento"], c["--fondo"])))
# 3) limitar
h = ('<html lang="es"><head></head><body><h1>Entrena <span class="sn-resalta">sin limites</span></h1>'
     '<p>Texto con <span class="sn-resalta">algo</span> en parrafo</p>'
     '<h2>Planes <span class="sn-resalta">claros</span></h2><h2>Una <span class="sn-resalta">frase demasiado larga para resaltar</span></h2>'
     '<h2>A <span class="sn-resalta">uno</span></h2><h2>B <span class="sn-resalta">dos</span></h2>'
     '<a class="sn-btn"><span class="sn-resalta">Boton</span></a></body></html>')
PL._RESALTA_PENDIENTE["v"] = "marcador"
o = PL.limitar_resaltados(h)
n = o.count('class="sn-resalta"')
print("   ", re.findall(r'<span class="sn-resalta">([^<]*)', o))
ok(n == 3, "quedan maximo 3 resaltados (%d)" % n)
ok("algo</span>" not in o and ">Boton</span>" not in o, "no en parrafos ni botones")
ok("frase demasiado larga para resaltar</span>" not in o and "frase demasiado larga para resaltar" in o, "el largo se quita pero el texto queda")
ok('data-sn-resalta="marcador"' in o, "si falta el estilo, se pone el sorteado")
ok(PL.limitar_resaltados(o) == o, "idempotente")
# 4) fuentes
o2 = PL.inyectar_fuentes('<html data-sn-fuente="moderna"><head></head><body></body></html>')
ok("Instrument+Serif" in o2, "la letra de resaltado se carga con la pareja")
print("FALLOS:", len(F))
