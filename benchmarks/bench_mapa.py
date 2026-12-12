# -*- coding: utf-8 -*-
import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ)  # vive en benchmarks/ pero corre desde la raiz del proyecto
"""
bench_mapa.py -- Editar proyectos de VARIOS archivos: con MAPA (2 pasos, solo los trozos elegidos) vs TODO (el proyecto entero).  (2-dic)

Usa src/core/mapa_proyecto.py. Dos proyectos de prueba en bench_mapa_proyectos/ (biblioteca en Python, tienda web en JS)
y 8 pedidos de cambio, cada uno con una comprobacion AUTOMATICA (pruebas en Python o en node). Nada lo juzga el modelo.

  python bench_mapa.py --si                   # 8 pedidos x 2 modos x 2 repeticiones (unos centavos)
  python bench_mapa.py --n 1 --solo T1,W1 --si
  python bench_mapa.py --modos mapa --si
  python bench_mapa.py --dry                  # $0: respuestas simuladas, solo comprueba que todo se conecta

Mide por pedido: si el cambio queda BIEN (la prueba pasa), si eligio los archivos correctos (modo mapa), llamadas,
tokens de entrada/salida, costo y cuantos caracteres de codigo vio el modelo.
Limites: proyectos chicos (11 y 8 archivos, ~500 lineas): la diferencia de costo crece con proyectos mas grandes.
"""
import os, sys, json, time, shutil, tempfile, subprocess

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _d in ("", "src", "src/core", "src/tools"):
    _p = os.path.join(AQUI, _d)
    if _p not in sys.path:
        sys.path.insert(0, _p)
import mapa_proyecto as MP

MODELO = "claude-haiku-5-5"
PROY = os.path.join(AQUI, "bench_mapa_proyectos")

# ---------------------------------------------------------------- pedidos: (proyecto, pedido, archivos que SI o SI hay que tocar, prueba)
PY_T1 = r'''
from prestamos import calcular_multa
assert abs(calcular_multa(3) - 0.75) < 1e-9, "multa(3)=%r" % calcular_multa(3)
assert abs(calcular_multa(100) - 10.0) < 1e-9, "multa(100)=%r" % calcular_multa(100)
assert calcular_multa(0) == 0
from datos_ejemplo import crear_biblioteca_ejemplo
from datetime import date
c, s, g = crear_biblioteca_ejemplo()
m = g.devolver(1, date(2027, 3, 1))
assert abs(m - 10.0) < 1e-9, "devolver con mucho retraso=%r" % m
'''
PY_T2 = r'''
from catalogo import Catalogo
from modelos import Libro
c = Catalogo()
c.agregar_libro(Libro("978-84-376-0494-7", "A", "B", 1967))
c.agregar_libro(Libro("0306406152", "C", "D", 1990))
for malo in ["123", "97884376049X7", "12345678901234", ""]:
    try:
        c.agregar_libro(Libro(malo, "T", "A", 2000))
        raise SystemExit("acepto un ISBN malo: %r" % malo)
    except ValueError:
        pass
from datos_ejemplo import crear_biblioteca_ejemplo
crear_biblioteca_ejemplo()
'''
PY_T3 = r'''
from datetime import date
from catalogo import Catalogo
from socios import RegistroSocios
from prestamos import GestorPrestamos
from modelos import Libro
c = Catalogo(); c.agregar_libro(Libro("9788437604947", "X", "Y", 1967, 50))
s = RegistroSocios(); e = s.agregar("E", "e@x.com", "estudiante"); d = s.agregar("D", "d@x.com", "docente")
g = GestorPrestamos(c, s); h = date(2026, 12, 1)
for i in range(3):
    g.prestar("9788437604947", e.id, h)
try:
    g.prestar("9788437604947", e.id, h); raise SystemExit("un estudiante paso de 3 prestamos")
except ValueError:
    pass
for i in range(10):
    g.prestar("9788437604947", d.id, h)
try:
    g.prestar("9788437604947", d.id, h); raise SystemExit("un docente paso de 10 prestamos")
except ValueError:
    pass
g.devolver(1, h)
g.prestar("9788437604947", e.id, h)
'''
PY_T4 = r'''
from datetime import date
from datos_ejemplo import crear_biblioteca_ejemplo
import reportes
c, s, g = crear_biblioteca_ejemplo()
r = reportes.reporte_morosos(g, s, date(2026, 12, 20))
assert [x[0] for x in r] == ["Ana Ruiz", "Luis Pardo"], r
assert abs(r[0][1] - 17.5) < 1e-6 and abs(r[1][1] - 8.0) < 1e-6, r
assert list(reportes.reporte_morosos(g, s, date(2026, 11, 2))) == [], "con nada vencido debe dar lista vacia"
'''
PY_T5 = r'''
import glob
from catalogo import Catalogo
assert hasattr(Catalogo, "buscar_libros_por_autor"), "no existe buscar_libros_por_autor"
assert not hasattr(Catalogo, "buscar_por_autor"), "sigue existiendo buscar_por_autor"
for f in glob.glob("*.py"):
    assert "buscar_por_autor" not in open(f, encoding="utf-8").read(), "%s todavia dice buscar_por_autor" % f
import cli, reportes
from datos_ejemplo import crear_biblioteca_ejemplo
c, s, g = crear_biblioteca_ejemplo()
assert reportes.libros_de_autor(c, "borges") == ["Ficciones (1944)"]
assert cli.main(["buscar", "--autor", "rulfo"]) == 0
'''
PY_T6 = r'''
import json, os, tempfile
from datetime import date
import persistencia, cli
from datos_ejemplo import crear_biblioteca_ejemplo
c, s, g = crear_biblioteca_ejemplo()
ruta = os.path.join(tempfile.mkdtemp(), "b.json")
persistencia.guardar(ruta, c, s, g)
d = json.load(open(ruta, encoding="utf-8"))
assert d.get("guardado_en") == date.today().isoformat(), "guardado_en=%r" % d.get("guardado_en")
r = persistencia.cargar(ruta)
assert len(r) == 4 and str(r[3]) == date.today().isoformat(), "cargar() devolvio %r" % (r[3:] if len(r) > 3 else len(r))
del d["guardado_en"]
json.dump(d, open(ruta, "w", encoding="utf-8"))
r = persistencia.cargar(ruta)
assert len(r) == 4 and r[3] is None, "archivo viejo: %r" % (r[3:] if len(r) > 3 else len(r))
assert cli.main(["--datos", ruta, "reporte"]) == 0
'''
JS_W1 = r'''
const c = new Carrito(); c.agregar(3, 1);
if (Math.abs(c.total() - 64.9) > 1e-6) throw new Error("total sin descuento = " + c.total());
c.agregar(4, 1);
if (Math.abs(c.subtotal() - 103.9) > 1e-6) throw new Error("subtotal = " + c.subtotal());
if (Math.abs(c.total() - 93.51) > 0.006) throw new Error("total con descuento = " + c.total());
'''
JS_W2 = r'''
if (!PRODUCTOS.every((p) => typeof p.stock === "number")) throw new Error("no todos los productos tienen stock");
if (buscarProducto(2).stock !== 0) throw new Error("la gorra debe tener stock 0: " + buscarProducto(2).stock);
if (buscarProducto(1).stock !== 5) throw new Error("stock por defecto 5: " + buscarProducto(1).stock);
const c = new Carrito();
if (c.agregar(2, 1) !== false || c.cantidadTotal() !== 0) throw new Error("agrego algo sin stock");
if (c.agregar(1, 5) !== true) throw new Error("no agrego 5 con stock 5");
if (c.agregar(1, 1) !== false || c.cantidadTotal() !== 5) throw new Error("se paso del stock contando lo del carrito");
'''
PEDIDOS = {
    "T1": ("biblioteca", "Cambia la multa: 0.25 dolares por dia de retraso, con un maximo de 10.0 por prestamo.", ["prestamos.py"], ("py", PY_T1)),
    "T2": ("biblioteca", "Agrega validacion de ISBN: solo se aceptan 10 o 13 digitos (los guiones se permiten y se ignoran). "
                         "Catalogo.agregar_libro debe lanzar ValueError si el ISBN no es valido.", ["catalogo.py"], ("py", PY_T2)),
    "T3": ("biblioteca", "Los socios de tipo 'estudiante' pueden tener como maximo 3 prestamos activos a la vez y los de tipo 'docente' 10. "
                         "GestorPrestamos.prestar debe lanzar ValueError si se pasa del limite.", ["prestamos.py"], ("py", PY_T3)),
    "T4": ("biblioteca", "Agrega en reportes.py una funcion reporte_morosos(gestor, socios, hoy) que devuelva una lista de tuplas "
                         "(nombre_del_socio, multa_total) de los socios con prestamos vencidos sin devolver (multa calculada a la fecha hoy), "
                         "ordenada de mayor a menor multa.", ["reportes.py"], ("py", PY_T4)),
    "T5": ("biblioteca", "Renombra el metodo buscar_por_autor de Catalogo a buscar_libros_por_autor y actualiza todos los lugares que lo usan.",
           ["catalogo.py", "cli.py", "reportes.py"], ("py", PY_T5)),
    "T6": ("biblioteca", "Al guardar, agrega al JSON un campo 'guardado_en' con la fecha de hoy (AAAA-MM-DD). cargar() debe devolver ademas esa fecha "
                         "como cuarto valor (o None si el archivo es viejo y no la tiene) y seguir funcionando con archivos viejos. Ajusta lo que use cargar().",
           ["persistencia.py", "cli.py"], ("py", PY_T6)),
    "W1": ("tienda", "El total del carrito debe aplicar un 10% de descuento cuando el subtotal supera $100. subtotal() sigue sin descuento.",
           ["carrito.js"], ("js", JS_W1)),
    "W2": ("tienda", "Agrega stock a cada producto (5 a todos, salvo la 'Gorra negra' con 0). Carrito.agregar debe devolver false y no agregar nada "
                     "si no hay stock suficiente contando lo que ya esta en el carrito; si agrega, devuelve true.",
           ["productos.js", "carrito.js"], ("js", JS_W2)),
}
JS_ORDEN = ["productos.js", "formato.js", "filtros.js", "carrito.js"]

# ---------------------------------------------------------------- pedidos de CREACION (proyecto nuevo): plan+contrato vs una sola llamada
PY_C1 = r'''
import os, sys, tempfile, subprocess
from servicio import crear_servicio
r = os.path.join(tempfile.mkdtemp(), "t.json")
s = crear_servicio(r)
a = s.agregar("Comprar pan"); b = s.agregar("Estudiar")
assert isinstance(a, int) and isinstance(b, int) and a != b, (a, b)
s.completar(a)
assert list(s.pendientes()) == ["Estudiar"], s.pendientes()
s2 = crear_servicio(r)
assert list(s2.pendientes()) == ["Estudiar"], "no se recupero del JSON: %r" % (s2.pendientes(),)
for f in ("modelos.py", "almacen.py", "servicio.py", "main.py"):
    assert os.path.exists(f), "falta " + f
o = subprocess.run([sys.executable, "main.py"], capture_output=True, text=True, timeout=30)
assert o.returncode == 0, "main.py fallo: " + (o.stderr or "")[-200:]
'''
JS_C2 = r'''
const l0 = [];
const l1 = agregarItem(l0, "Pan", 1.5);
const l2 = agregarItem(l1, "Leche", 2.25);
if (l0.length !== 0) throw new Error("agregarItem modifico la lista original");
if (l2.length !== 2 || l2[1].nombre !== "Leche") throw new Error("agregarItem no agrega bien: " + JSON.stringify(l2));
if (Math.abs(totalLista(l2) - 3.75) > 1e-9) throw new Error("totalLista = " + totalLista(l2));
if (formatear(12.5) !== "$12.50") throw new Error("formatear(12.5) = " + formatear(12.5));
'''
PY_C2_ARCH = r'''
import os, re
for f in ("index.html", "estilos.css", "app.js"):
    assert os.path.exists(f), "falta " + f
h = open("index.html", encoding="utf-8").read()
assert re.search(r"href=[\"']\.?/?estilos\.css", h), "index.html no enlaza estilos.css"
assert re.search(r"src=[\"']\.?/?app\.js", h), "index.html no enlaza app.js"
'''
PY_C3 = r'''
import os, sys, subprocess
from conversor import convertir
def cerca(a, b, t=1e-3): return abs(a - b) <= t
assert cerca(convertir(1, "km", "m"), 1000), convertir(1, "km", "m")
assert cerca(convertir(32, "F", "C"), 0), convertir(32, "F", "C")
assert cerca(convertir(0, "C", "K"), 273.15), convertir(0, "C", "K")
assert cerca(convertir(1, "kg", "lb"), 2.20462), convertir(1, "kg", "lb")
assert cerca(convertir(1, "mi", "km"), 1.609344), convertir(1, "mi", "km")
for de, a in (("kg", "m"), ("x", "m"), ("C", "kg")):
    try:
        convertir(1, de, a); raise SystemExit("no lanzo ValueError con %s -> %s" % (de, a))
    except ValueError:
        pass
src = open("conversor.py", encoding="utf-8").read()
assert all(m in src for m in ("longitud", "peso", "temperatura")), "conversor.py no usa los otros modulos"
o = subprocess.run([sys.executable, "main.py"], capture_output=True, text=True, timeout=30)
assert o.returncode == 0, "main.py fallo: " + (o.stderr or "")[-200:]
'''
CREAR = {
    "C1": ("Crea un gestor de tareas en Python en 4 archivos: modelos.py (la clase Tarea), almacen.py (guardar y cargar las tareas en un archivo JSON), "
           "servicio.py y main.py (una demo que corre sola, sin pedir datos, dentro de if __name__ == '__main__'). servicio.py debe tener "
           "crear_servicio(ruta_json) que devuelve un objeto con agregar(titulo) -> id (entero), completar(id) y pendientes() -> lista de los titulos sin completar; "
           "los datos se guardan en el JSON y se recuperan al crear otro servicio con la misma ruta. Solo la libreria estandar.",
           [("py", PY_C1)]),
    "C2": ("Crea una pagina de lista de compras en 3 archivos: index.html, estilos.css y app.js (index.html enlaza los otros dos). En app.js define, como "
           "funciones globales: agregarItem(lista, nombre, precio) que devuelve una lista NUEVA con {nombre, precio} agregado (sin modificar la original), "
           "totalLista(lista) que suma los precios y formatear(n) que devuelve texto como '$12.50'. Todo lo que toca la pagina va dentro de "
           "document.addEventListener('DOMContentLoaded', ...). La pagina permite agregar items con un formulario y muestra la lista y el total.",
           [("py", PY_C2_ARCH), ("js", JS_C2, ["app.js"])]),
    "C3": ("Crea un conversor de unidades en Python en 5 archivos: longitud.py, peso.py, temperatura.py, conversor.py y main.py (demo que corre sola dentro de "
           "if __name__ == '__main__'). conversor.py debe tener convertir(valor, de, a) que use los otros modulos; unidades: m, km, cm, mi (millas); kg, g, lb; "
           "C, F, K. Debe lanzar ValueError si las unidades no son del mismo tipo o no existen. Solo la libreria estandar.",
           [("py", PY_C3)]),
}


def probar_todas(root, pruebas):
    for pr in pruebas:
        ok, motivo = probar(root, pr)
        if not ok:
            return ok, motivo
    return True, ""


def probar(root: str, prueba) -> (bool, str):
    tipo, codigo = prueba[0], prueba[1]
    try:
        if tipo == "py":
            r = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, '.')\n" + codigo], cwd=root, capture_output=True, text=True, timeout=60)
        else:
            if not shutil.which("node"):
                return None, "no hay node instalado: no se puede probar"
            orden = prueba[2] if len(prueba) > 2 else JS_ORDEN
            js = ("const fs=require('fs'),vm=require('vm');"
                  "const doc={addEventListener(){},getElementById(){return null},querySelector(){return null},querySelectorAll(){return []},createElement(){return {}}};"
                  "const ctx=vm.createContext({console,document:doc,localStorage:{getItem(){return null},setItem(){}}});ctx.window=ctx;"
                  "for(const f of %s){vm.runInContext(fs.readFileSync(f,'utf8'),ctx,{filename:f});}"
                  "vm.runInContext(%s,ctx,{filename:'prueba.js'});console.log('OK');") % (json.dumps(orden), json.dumps(codigo))
            r = subprocess.run(["node", "-e", js], cwd=root, capture_output=True, text=True, timeout=60)
        if r.returncode == 0:
            return True, ""
        cola = [x for x in (r.stderr or r.stdout or "").strip().splitlines() if x.strip()]
        err = [x for x in cola if "Error" in x or "assert" in x.lower() or "SystemExit" in x]
        return False, ((err[-1] if err else cola[-1]) if cola else "fallo")[:300]
    except Exception as e:
        return False, "error al probar: %r" % (e,)


# ---------------------------------------------------------------- modelo simulado (--dry): respuestas correctas para T1 y W1, vacias para el resto
_FALSO_C3 = {
    "longitud.py": "FACTORES = {'m': 1.0, 'km': 1000.0, 'cm': 0.01, 'mi': 1609.344}\n\ndef a_metros(v, u):\n    return v * FACTORES[u]\n\ndef de_metros(v, u):\n    return v / FACTORES[u]\n",
    "peso.py": "FACTORES = {'kg': 1.0, 'g': 0.001, 'lb': 0.45359237}\n\ndef a_kg(v, u):\n    return v * FACTORES[u]\n\ndef de_kg(v, u):\n    return v / FACTORES[u]\n",
    "temperatura.py": "UNIDADES = ('C', 'F', 'K')\n\ndef a_c(v, u):\n    return v if u == 'C' else (v - 32) * 5 / 9 if u == 'F' else v - 273.15\n\ndef de_c(v, u):\n    return v if u == 'C' else v * 9 / 5 + 32 if u == 'F' else v + 273.15\n",
    "conversor.py": "import longitud, peso, temperatura\n\ndef convertir(valor, de, a):\n    if de in longitud.FACTORES and a in longitud.FACTORES:\n        return longitud.de_metros(longitud.a_metros(valor, de), a)\n"
                    "    if de in peso.FACTORES and a in peso.FACTORES:\n        return peso.de_kg(peso.a_kg(valor, de), a)\n    if de in temperatura.UNIDADES and a in temperatura.UNIDADES:\n"
                    "        return temperatura.de_c(temperatura.a_c(valor, de), a)\n    raise ValueError('unidades no compatibles: %s -> %s' % (de, a))\n",
    "main.py": "from conversor import convertir\n\nif __name__ == '__main__':\n    print(convertir(1, 'km', 'm'))\n",
}


def _texto(c):
    return c if isinstance(c, str) else "\n".join(x.get("text", "") for x in c)


def llamar_falso(system, mensajes, mx):
    txt = _texto(mensajes[-1]["content"])
    if system == MP.SYSTEM_PLAN:
        return json.dumps({"archivos": [{"ruta": r, "proposito": "x", "exporta": [{"nombre": "convertir", "firma": "convertir(valor, de, a)"}] if r == "conversor.py" else [],
                                         "usa": []} for r in _FALSO_C3], "orden": list(_FALSO_C3), "ejecutar": "main.py"}), {"input_tokens": 300, "output_tokens": 200}
    if system == MP.SYSTEM_ARCHIVO:
        r = txt.split("AHORA escribe SOLO: ", 1)[1].split(" --", 1)[0].strip()
        return "Plan.\nFILE: %s\n```python\n%s```\n" % (r, _FALSO_C3.get(r, "")), {"input_tokens": len(txt) // 4, "output_tokens": 150}
    if system == MP.SYSTEM_UNA:
        return "".join("FILE: %s\n```python\n%s```\n" % (r, c) for r, c in _FALSO_C3.items() if r != "main.py"), {"input_tokens": 200, "output_tokens": 600}
    if system == MP.SYSTEM_ELEGIR:
        if "multa" in txt and "0.25" in txt:
            return '{"archivos": {"prestamos.py": ["calcular_multa"]}, "nuevos": []}', {"input_tokens": len(txt) // 4, "output_tokens": 20}
        if "descuento" in txt:
            return '```json\n{"archivos": {"carrito.js": ["Carrito.total"]}, "nuevos": []}\n```', {"input_tokens": len(txt) // 4, "output_tokens": 20}
        return '{"archivos": {}, "nuevos": []}', {"input_tokens": len(txt) // 4, "output_tokens": 10}
    if "calcular_multa" in txt and "0.25" in txt:
        r = ("Plan: tope y nueva tarifa.\nFILE: prestamos.py\n<<<<<<< SEARCH\nMULTA_DIARIA = 0.5\n=======\nMULTA_DIARIA = 0.25\nMULTA_MAXIMA = 10.0\n>>>>>>> REPLACE\n"
             "<<<<<<< SEARCH\n    return round(dias_retraso * MULTA_DIARIA, 2)\n=======\n    return round(min(dias_retraso * MULTA_DIARIA, MULTA_MAXIMA), 2)\n>>>>>>> REPLACE\n")
        return r, {"input_tokens": len(txt) // 4, "output_tokens": 80}
    if "descuento" in txt:
        r = ("FILE: carrito.js\n<<<<<<< SEARCH\n  total() {\n    return Math.round(this.subtotal() * 100) / 100;\n=======\n  total() {\n    const s = this.subtotal();\n"
             "    return Math.round((s > 100 ? s * 0.9 : s) * 100) / 100;\n>>>>>>> REPLACE\n")
        return r, {"input_tokens": len(txt) // 4, "output_tokens": 60}
    return "No se.", {"input_tokens": len(txt) // 4, "output_tokens": 5}


def main_crear(argv, llamar_api, costo, out, n, dry):
    """Proyectos NUEVOS: plan+contrato (un archivo por llamada) vs una sola llamada. Los dos con la misma reparacion (mapa)."""
    sel = [x.strip() for x in (argv[argv.index("--solo") + 1] if "--solo" in argv else "").split(",") if x.strip() in CREAR] or list(CREAR)
    modos = [m for m in (argv[argv.index("--modos") + 1] if "--modos" in argv else "plan,una").split(",") if m in ("plan", "una")]
    print("Banco de CREACION | pedidos: %s | modos: %s | repeticiones: %d | modelo: %s | carpeta: %s" % (",".join(sel), ",".join(modos), n, "SIMULADO" if dry else MODELO, out))
    filas = []
    for k in sel:
        pedido, pruebas = CREAR[k]
        for modo in modos:
            for rep in range(n):
                tmp = tempfile.mkdtemp(prefix="sovnode_crear_")
                root = os.path.join(tmp, "proyecto")
                charla = []

                def llamar(system, mensajes, mx):
                    t, u = llamar_api(system, mensajes, mx)
                    nom = {MP.SYSTEM_PLAN: "PLAN", MP.SYSTEM_ARCHIVO: "ARCHIVO", MP.SYSTEM_UNA: "UNA", MP.SYSTEM_ELEGIR: "ELEGIR", MP.SYSTEM_EDITAR: "EDITAR"}.get(system, "?")
                    charla.append({"system": nom, "pide": _texto(mensajes[-1]["content"]), "responde": t, "uso": u})
                    return t, u
                t0 = time.time()
                res = (MP.crear_con_plan if modo == "plan" else MP.crear_una_llamada)(root, pedido, llamar)
                ok, motivo = probar_todas(root, pruebas)
                u = res.get("uso", {})
                fila = {"pedido": k, "modo": modo, "rep": rep + 1, "ok": ok, "motivo": motivo, "llamadas": res["llamadas"],
                        "in": int(u.get("input_tokens", 0)) + int(u.get("cache_read_input_tokens", 0)) + int(u.get("cache_creation_input_tokens", 0)),
                        "cache": int(u.get("cache_read_input_tokens", 0)), "out": int(u.get("output_tokens", 0)), "costo": round(costo(u), 6),
                        "archivos": sorted(MP.listar(root)) if os.path.isdir(root) else [], "errores_antes": len(res.get("errores_antes_de_reparar", [])),
                        "errores_despues": len(res.get("errores", [])), "errores": res.get("errores", [])[:4], "seg": round(time.time() - t0, 1)}
                filas.append(fila)
                with open(os.path.join(out, "%s_%s_%d.json" % (k, modo, rep + 1)), "w", encoding="utf-8") as fh:
                    json.dump({"fila": fila, "plan": res.get("plan"), "charla": charla}, fh, ensure_ascii=False, indent=1)
                print("[%s %-4s #%d] %s  llamadas %d  entrada %6d tok  salida %5d  $%.4f  archivos %d  errores revision %d -> %d%s" % (
                    k, modo, rep + 1, "OK   " if ok else ("SIN PRUEBA" if ok is None else "FALLA"), fila["llamadas"], fila["in"], fila["out"], fila["costo"],
                    len(fila["archivos"]), fila["errores_antes"], fila["errores_despues"], ("  -> " + motivo[:90]) if not ok else ""), flush=True)
                shutil.rmtree(tmp, ignore_errors=True)
    lineas = ["# Banco de creacion: plan+contrato vs una llamada\n", "| modo | bien | llamadas | tokens entrada | tokens salida | costo total | errores de revision (antes -> despues de reparar) |", "|---|---|---|---|---|---|---|"]
    for modo in modos:
        fs = [f for f in filas if f["modo"] == modo]
        if fs:
            lineas.append("| %s | %d/%d | %.1f | %d | %d | $%.4f | %d -> %d |" % (modo, sum(1 for f in fs if f["ok"]), len(fs), sum(f["llamadas"] for f in fs) / len(fs),
                          sum(f["in"] for f in fs) // len(fs), sum(f["out"] for f in fs) // len(fs), sum(f["costo"] for f in fs),
                          sum(f["errores_antes"] for f in fs), sum(f["errores_despues"] for f in fs)))
    lineas += ["", "Por pedido (bien / intentos):", ""] + ["- %s: " % k + ", ".join("%s %d/%d" % (m, sum(1 for f in filas if f["pedido"] == k and f["modo"] == m and f["ok"]),
                                                                                     sum(1 for f in filas if f["pedido"] == k and f["modo"] == m)) for m in modos) for k in sel]
    lineas += ["", "Lectura honesta: pocos pedidos y repeticiones; 1-2 de diferencia en 'bien' es ruido. Tokens = promedio por pedido."]
    open(os.path.join(out, "REPORTE_CREAR.md"), "w", encoding="utf-8").write("\n".join(lineas) + "\n")
    json.dump(filas, open(os.path.join(out, "resultados_crear.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\n" + "\n".join(lineas[1:3 + len(modos)]))
    print("\nReporte: " + os.path.join(out, "REPORTE_CREAR.md"))
    return 0


# ---------------------------------------------------------------- SESION: ediciones SEGUIDAS sobre el MISMO proyecto (el proyecto cambia entre pedidos)
SECUENCIA_SESION = ["T2", "T5", "T6", "T4", "T3"]   # pedidos compatibles entre si (no se pisan las pruebas)


def main_sesion(argv, llamar_api, costo, out, dry):
    """Simula a alguien editando: 5 pedidos seguidos aplicados al mismo proyecto (sin reiniciarlo). Mide cuanto del proyecto se lee de CACHE
    cuando el proyecto va cambiando, que es el caso real. Cada sesion lleva un id propio para que una sesion no aproveche el cache de otra."""
    grande = "--grande" in argv
    proy = "biblioteca_grande" if grande else "biblioteca"
    modos = [m for m in (argv[argv.index("--modos") + 1] if "--modos" in argv else "todo,todoc,mapa,mapac").split(",") if m in ("mapa", "todo", "todoc", "mapac", "auto")]
    pausa = float(argv[argv.index("--pausa") + 1]) if "--pausa" in argv else 0.0
    print("SESION | proyecto: %s | modos: %s | pedidos seguidos: %s | pausa entre pedidos: %.0f s | modelo: %s | carpeta: %s" % (
        proy, ",".join(modos), ",".join(SECUENCIA_SESION), pausa, "SIMULADO" if dry else MODELO, out))
    funcs = {"mapa": MP.editar_con_mapa, "todo": MP.editar_todo, "todoc": lambda *a: MP.editar_todo(*a, con_apariciones=True, cache=True),
             "mapac": lambda *a: MP.editar_con_mapa(*a, cache=True), "auto": MP.editar_auto}
    resumen = []
    for modo in modos:
        tmp = tempfile.mkdtemp(prefix="sovnode_sesion_")
        root = os.path.join(tmp, proy)
        shutil.copytree(os.path.join(PROY, proy), root)
        nonce = "%s-%s-%d" % (modo, time.strftime("%H%M%S"), int(time.time() * 1000) % 100000)
        filas = []
        for i, k in enumerate(SECUENCIA_SESION):
            _p, pedido, _nec, prueba = PEDIDOS[k]
            charla = []

            def llamar(system, mensajes, mx):
                t, u = llamar_api(system if dry else system + "\n\n[id de sesion: %s]" % nonce, mensajes, mx)
                charla.append({"system": "ELEGIR" if system == MP.SYSTEM_ELEGIR else "EDITAR", "pide": _texto(mensajes[-1]["content"]), "responde": t, "uso": u})
                return t, u
            t0 = time.time()
            res = funcs[modo](root, pedido, llamar)
            ok, motivo = probar(root, prueba)
            u = res.get("uso", {})
            ent = int(u.get("input_tokens", 0)) + int(u.get("cache_read_input_tokens", 0)) + int(u.get("cache_creation_input_tokens", 0))
            fila = {"modo": modo, "paso": i + 1, "pedido": k, "ok": ok, "motivo": motivo, "llamadas": res["llamadas"], "in": ent,
                    "cache": int(u.get("cache_read_input_tokens", 0)), "escrito": int(u.get("cache_creation_input_tokens", 0)), "out": int(u.get("output_tokens", 0)),
                    "costo": round(costo(u), 6), "cambiados": res.get("cambiados", []), "seg": round(time.time() - t0, 1)}
            filas.append(fila)
            with open(os.path.join(out, "sesion_%s_%d_%s.json" % (modo, i + 1, k)), "w", encoding="utf-8") as fh:
                json.dump({"fila": fila, "charla": charla}, fh, ensure_ascii=False, indent=1)
            print("[%-5s paso %d %s] %s  llamadas %d  entrada %6d (cache leido %6d, escrito %6d)  salida %5d  $%.4f%s" % (
                modo, i + 1, k, "OK   " if ok else ("SIN PRUEBA" if ok is None else "FALLA"), fila["llamadas"], ent, fila["cache"], fila["escrito"], fila["out"], fila["costo"],
                ("  -> " + motivo[:80]) if not ok else ""), flush=True)
            if pausa and i < len(SECUENCIA_SESION) - 1 and not dry:
                time.sleep(pausa)
        shutil.rmtree(tmp, ignore_errors=True)
        resumen.append((modo, filas))
    lin = ["# Sesion de %d ediciones seguidas (%s)\n" % (len(SECUENCIA_SESION), proy), "| modo | bien | entrada total | de cache | % cache | costo total |", "|---|---|---|---|---|---|"]
    for modo, fs in resumen:
        ent, ca = sum(f["in"] for f in fs), sum(f["cache"] for f in fs)
        lin.append("| %s | %d/%d | %d | %d | %.0f%% | $%.4f |" % (modo, sum(1 for f in fs if f["ok"]), len(fs), ent, ca, 100.0 * ca / max(1, ent), sum(f["costo"] for f in fs)))
    lin += ["", "El proyecto CAMBIA entre pedidos (cada edicion se aplica). 'de cache' = tokens leidos del cache a 10% del precio."]
    open(os.path.join(out, "REPORTE_SESION.md"), "w", encoding="utf-8").write("\n".join(lin) + "\n")
    print("\n" + "\n".join(lin[2:2 + 2 + len(resumen)]))
    print("\nReporte: " + os.path.join(out, "REPORTE_SESION.md"))
    return 0


def main(argv):
    def arg(n, d):
        return type(d)(argv[argv.index(n) + 1]) if n in argv else d
    dry = "--dry" in argv
    n = arg("--n", 1 if dry else 2)
    modos = [m for m in arg("--modos", "mapa,todo").split(",") if m in ("mapa", "todo", "todoap", "todoc", "mapac", "auto")]
    grande = "--grande" in argv   # mismos pedidos T1-T6, pero sobre biblioteca_grande (61 archivos, ~170 KB)
    solo = [x.strip() for x in arg("--solo", "").split(",") if x.strip()] or [k for k in PEDIDOS if not grande or PEDIDOS[k][0] == "biblioteca"]
    if grande:
        solo = [k for k in solo if PEDIDOS[k][0] == "biblioteca"]
        for k in solo:
            PEDIDOS[k] = ("biblioteca_grande",) + tuple(PEDIDOS[k][1:])
    out = os.path.join(AQUI, "benchmark_out", "mapa_" + ("grande_" if grande else "") + ("dry_" if dry else "") + time.strftime("%Y%m%d_%H%M%S"))
    os.makedirs(out, exist_ok=True)
    if dry:
        llamar_api, costo = llamar_falso, (lambda u: 0.0)
    else:
        import bench_web as B
        key = B._clave()
        if not key:
            print("No encontre la clave de API (ni ANTHROPIC_API_KEY ni la guardada por SovNode)."); return 2

        def llamar_api(system, mensajes, mx):
            t, u, _stop = B.llamar_una(key, MODELO, system, mensajes, mx)
            return t, u

        def costo(u):
            return B.costo(MODELO, u)
        if "--si" not in argv:
            print(">>> EMPIEZA en 10 segundos (gasta dinero real). Ctrl+C cancela.", flush=True)
            time.sleep(10)
    if "--sesion" in argv:
        return main_sesion(argv, llamar_api, costo, out, dry)
    if "--crear" in argv:
        return main_crear(argv, llamar_api, costo, out, n, dry)
    # antes de nada: las pruebas deben FALLAR en los proyectos originales (si no, el pedido no mide nada)
    for k in solo:
        ok, _ = probar(os.path.join(PROY, PEDIDOS[k][0]), PEDIDOS[k][3])
        if ok:
            print("AVISO: la prueba de %s ya pasa SIN cambios: ese pedido no mide nada" % k)
    print("Banco del mapa | pedidos: %s | modos: %s | repeticiones: %d | modelo: %s | carpeta: %s" % (",".join(solo), ",".join(modos), n, "SIMULADO" if dry else MODELO, out))
    filas = []
    for k in solo:
        proy, pedido, necesarios, prueba = PEDIDOS[k]
        for modo in modos:
            for rep in range(n):
                tmp = tempfile.mkdtemp(prefix="sovnode_mapa_")
                root = os.path.join(tmp, proy)
                shutil.copytree(os.path.join(PROY, proy), root)
                charla = []

                def llamar(system, mensajes, mx):
                    t, u = llamar_api(system, mensajes, mx)
                    charla.append({"system": "ELEGIR" if system == MP.SYSTEM_ELEGIR else "EDITAR", "pide": _texto(mensajes[-1]["content"]), "responde": t, "uso": u})
                    return t, u
                t0 = time.time()
                res = {"mapa": MP.editar_con_mapa, "todo": MP.editar_todo, "todoap": lambda *a: MP.editar_todo(*a, con_apariciones=True), "todoc": lambda *a: MP.editar_todo(*a, con_apariciones=True, cache=True), "mapac": lambda *a: MP.editar_con_mapa(*a, cache=True), "auto": MP.editar_auto}[modo](root, pedido, llamar)
                ok, motivo = probar(root, prueba)
                elegidos = set(res.get("eleccion", {})) | set(res.get("nuevos_pedidos", [])) | set(res.get("extra", []))
                bien_elegido = set(necesarios) <= elegidos if (modo in ("mapa", "mapac") or res.get("modo_auto") == "mapa") else None
                u = res.get("uso", {})
                fila = {"pedido": k, "modo": modo, "rep": rep + 1, "ok": ok, "motivo": motivo, "eligio_bien": bien_elegido,
                        "eligio": sorted(res.get("eleccion", {})), "extra": res.get("extra", []), "necesarios": necesarios,
                        "llamadas": res["llamadas"], "in": int(u.get("input_tokens", 0)) + int(u.get("cache_read_input_tokens", 0)) + int(u.get("cache_creation_input_tokens", 0)),
                        "cache": int(u.get("cache_read_input_tokens", 0)), "out": int(u.get("output_tokens", 0)), "costo": round(costo(u), 6), "chars_codigo": res.get("chars_contexto", 0),
                        "cambiados": res.get("cambiados", []), "fallos": res.get("fallos", [])[:3], "errores": res.get("errores", [])[:3], "seg": round(time.time() - t0, 1)}
                filas.append(fila)
                with open(os.path.join(out, "%s_%s_%d.json" % (k, modo, rep + 1)), "w", encoding="utf-8") as fh:
                    json.dump({"fila": fila, "charla": charla}, fh, ensure_ascii=False, indent=1)
                print("[%s %-5s #%d] %s  llamadas %d  entrada %6d tok (cache %6d)  salida %5d  $%.4f  codigo visto %6d car%s%s" % (
                    k, modo, rep + 1, "OK   " if ok else ("SIN PRUEBA" if ok is None else "FALLA"), fila["llamadas"], fila["in"], fila["cache"], fila["out"], fila["costo"], fila["chars_codigo"],
                    ("  eligio: " + ",".join(fila["eligio"]) + (" +" + ",".join(fila["extra"]) if fila["extra"] else "") + ("" if bien_elegido else "  (FALTO ALGUNO)")) if bien_elegido is not None else "",
                    ("  -> " + motivo[:90]) if not ok else ""), flush=True)
                shutil.rmtree(tmp, ignore_errors=True)
    # resumen
    lineas = ["# Banco del mapa: editar proyectos de varios archivos\n", "| modo | bien | eligio bien | llamadas | tokens entrada | tokens salida | costo | codigo visto (car) |", "|---|---|---|---|---|---|---|---|"]
    for modo in modos:
        fs = [f for f in filas if f["modo"] == modo]
        if not fs:
            continue
        nb = sum(1 for f in fs if f["ok"])
        eb = [f for f in fs if f["eligio_bien"] is not None]
        lineas.append("| %s | %d/%d | %s | %.1f | %d | %d | $%.4f | %d |" % (
            modo, nb, len(fs), ("%d/%d" % (sum(1 for f in eb if f["eligio_bien"]), len(eb))) if eb else "-",
            sum(f["llamadas"] for f in fs) / len(fs), sum(f["in"] for f in fs) // len(fs), sum(f["out"] for f in fs) // len(fs),
            sum(f["costo"] for f in fs), sum(f["chars_codigo"] for f in fs) // len(fs)))
    lineas += ["", "Por pedido (bien / intentos):", ""]
    for k in solo:
        lineas.append("- %s: " % k + ", ".join("%s %d/%d" % (m, sum(1 for f in filas if f["pedido"] == k and f["modo"] == m and f["ok"]),
                                                            sum(1 for f in filas if f["pedido"] == k and f["modo"] == m)) for m in modos))
    lineas += ["", "Tokens y costo son PROMEDIOS por pedido (costo: total de la corrida). 'eligio bien' = el paso de elegir incluyo los archivos que si o si habia que tocar.",
               "Lectura honesta: con 2 repeticiones por pedido, 1-2 de diferencia en 'bien' es ruido."]
    open(os.path.join(out, "REPORTE.md"), "w", encoding="utf-8").write("\n".join(lineas) + "\n")
    json.dump(filas, open(os.path.join(out, "resultados.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\n" + "\n".join(lineas[1:4 + len(modos)]))
    print("\nReporte: " + os.path.join(out, "REPORTE.md"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
