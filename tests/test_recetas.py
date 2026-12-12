import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ); _sys.path.insert(0, _os.path.join(_RAIZ, "benchmarks"))  # la prueba vive en tests/ pero corre desde la raiz del proyecto
"""Prueba offline ($0) de las recetas por intencion. python test_recetas.py"""
import os, sys, random, tempfile
sys.path[:0] = ["src/core", "src"]
import project_lane as PL
import recetas_web as RW
PL._RECIENTES_ARCHIVO = os.path.join(tempfile.mkdtemp(), "r.json")
F = []
def ok(c, m):
    print(("OK   " if c else "FALLA"), m)
    if not c: F.append(m)
casos = {"crea una pagina de un gimnasio": "gimnasio", "crea una pagina para mi portafolio, me llamo stephen diaz": "portafolio",
         "crea una pagina de un estudio de videojuegos indie": "juegos", "crea una pagina para un restaurante": "restaurante",
         "crea una landing para una app de tareas": "app", "crea una pagina para una clinica dental": "salud",
         "Haz un portafolio para Ana Rios, fotografa de bodas": "portafolio", "pagina sobre mi gimnasio": "gimnasio",
         "organiza mi boda": "evento", "barberia moderna": "belleza", "escuela de surf": "turismo", "despacho de abogados": "profesional",
         "tienda de ropa urbana": "tienda", "curso online de programacion": "educacion", "pagina de mi banda de rock": "musica"}
for t, esp in casos.items():
    r = RW.detectar(t)
    ok((r and r["id"]) == esp, "%s -> %s" % (t, r and r["id"]))
ok(RW.detectar("pagina del sistema solar") is None, "sin receta para un tema que no es negocio")
ok(RW.detectar("hazme un gym\n\n[PLUGINS: Frontend design ... portfolio ...]")["id"] == "gimnasio", "los bloques agregados (plugins) no confunden")
for t, esp in list(casos.items())[:6]:
    txt, res = PL.direccion_creativa(t, rnd=random.Random(7))
    r = RW.por_id(esp)
    ok("RECETA «%s»" % esp in txt and res.startswith("receta " + esp), "la direccion lleva la receta %s" % esp)
    tema = res.split("| tema ")[1].split(" |")[0]
    ok(tema in r["temas"], "tema de la receta (%s)" % tema)
    ok(len(txt) < 2400, "direccion corta (%d caracteres)" % len(txt))
os.environ["SOVNODE_RECETAS"] = "0"
txt, res = PL.direccion_creativa("crea una pagina de un gimnasio", rnd=random.Random(7))
ok("RECETA" not in txt, "SOVNODE_RECETAS=0 vuelve al guion general")
os.environ.pop("SOVNODE_RECETAS")
print("FALLOS:", len(F))
