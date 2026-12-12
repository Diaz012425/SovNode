# -*- coding: utf-8 -*-
import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ)  # vive en benchmarks/ pero corre desde la raiz del proyecto
"""
poly_fallos.py -- POR QUE fallo cada ejercicio del banco poly (creado 2-dic-2026).

  python poly_fallos.py benchmark_out/<carpeta>     -> reanaliza una corrida ya hecha ($0: no llama a ningun modelo)
  (poly_bench.py lo llama solo al terminar cada corrida)

Para cada ejercicio que NO paso, reconstruye el codigo de cada intento, vuelve a correr los tests ocultos en modo detallado y
escribe FALLOS.md con:
  - la lista COMPLETA de tests que fallan, con lo esperado frente a lo obtenido;
  - el codigo del test oculto que falla (SOLO para el humano: NUNCA se le manda al modelo, eso romperia el protocolo);
  - una categoria por test (mensaje exacto, tipo de retorno, nombre/atributo, excepcion, no lanza error, recursion, logica);
  - si el texto que el test exige aparece en el enunciado o SOLO en los tests (informacion que el modelo no podia saber);
  - que tests arreglo y cuales ROMPIO el 2do intento respecto del 1ro;
  - una pista de que palanca de la arquitectura podria arreglarlo (es una HEURISTICA, no un diagnostico verificado).
"""
import os, sys, re, ast, json, shutil, tempfile, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "polyglot_py")

CATS = {
    "info_oculta": "el test exige un texto exacto que el modelo NUNCA vio (ni en el enunciado ni en la salida de tests que se le mando)",
    "mensaje_exacto": "texto exacto distinto al pedido, y el modelo SI lo habia visto (enunciado o salida de tests)",
    "tipo_retorno": "devuelve otro tipo o forma (str en vez de lista, valor suelto en vez de lista, etc.)",
    "api": "nombre, atributo, argumento o import distinto al que usan los tests",
    "no_lanza": "debia lanzar un error y no lo lanzo (falta una validacion)",
    "tipo_error": "lanza un tipo de error distinto al que espera el test",
    "excepcion": "el codigo lanza un error donde no debia",
    "recursion": "recursion infinita, bucle o tiempo agotado",
    "logica": "el codigo corre pero el resultado no coincide",
}
PISTAS = {
    "info_oculta": "Ninguna arquitectura lo arregla sin ver los tests. Es un limite del BANCO, no del modelo; en la app real el usuario si veria el mensaje. Contarlo aparte.",
    "mensaje_exacto": "El modelo ya tenia el texto y no lo copio: regla 'copia LITERAL los mensajes que aparecen en el enunciado o en los errores', o revision en Python que compare textos entre comillas.",
    "tipo_retorno": "Que el modelo mire la firma y los ejemplos del enunciado antes de escribir. Un 2do intento suele arreglarlo al ver el error.",
    "api": "Revisar en Python, antes de entregar, que existan los nombres que define el stub (ya hay una guarda parecida en tools.py para el modo completo).",
    "tipo_error": "Si el tipo esta en el enunciado: regla de copiarlo literal. Si no, mostrar en la retroalimentacion el assertRaises(X) del fallo.",
    "no_lanza": "Pedir al modelo una lista de casos invalidos del enunciado y que cada uno tenga su validacion.",
    "excepcion": "Mas rondas con el error a la vista; suele ser un caso borde.",
    "recursion": "Mas rondas con el error; si se repite, un modelo mas fuerte.",
    "logica": "Mas rondas con retroalimentacion, que el modelo escriba sus propios casos del enunciado, o escalar a un modelo mas fuerte.",
}


def cargar():
    ex = {}
    for name in sorted(os.listdir(DATA)):
        d = os.path.join(DATA, name)
        if os.path.isdir(d):
            ex[name] = dict(dir=d, meta=json.load(open(os.path.join(d, "meta.json"), encoding="utf-8")),
                            instr=open(os.path.join(d, "instructions.md"), encoding="utf-8").read())
    return ex


def parsear(texto, archivos):
    out = {}
    for m in re.finditer(r"FILE:\s*`?([\w./\\-]+)`?\s*\n```[a-zA-Z]*\n(.*?)\n```", texto or "", re.S):
        nombre = os.path.basename(m.group(1).strip())
        if nombre in archivos:
            out[nombre] = m.group(2) + "\n"
    if not out and len(archivos) == 1:
        bloques = re.findall(r"```[a-zA-Z]*\n(.*?)\n```", texto or "", re.S)
        if bloques:
            out[archivos[0]] = max(bloques, key=len) + "\n"
    return out


def correr_detallado(codigo, e, timeout=60):
    """Corre los tests ocultos con -v sobre `codigo` ({archivo: texto}). Devuelve (estados {test: ok|FAIL|ERROR}, bloques {test: texto}, salida)."""
    t = tempfile.mkdtemp(prefix="poly_fallo_")
    try:
        for f in os.listdir(os.path.join(e["dir"], "stub")):
            shutil.copy(os.path.join(e["dir"], "stub", f), os.path.join(t, f))
        for nm, txt in codigo.items():
            open(os.path.join(t, nm), "w", encoding="utf-8").write(txt)
        for f in os.listdir(os.path.join(e["dir"], "tests")):
            shutil.copy(os.path.join(e["dir"], "tests", f), os.path.join(t, f))
        try:
            r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", t, "-p", e["meta"]["test"][0], "-v"],
                               capture_output=True, text=True, timeout=timeout, cwd=t, env=dict(os.environ, PYTHONUTF8="1"))
            s = (r.stdout or "") + "\n" + (r.stderr or "")
        except subprocess.TimeoutExpired:
            return {"(todos)": "TIMEOUT"}, {"(todos)": "TIMEOUT: los tests tardaron mas de %ds (posible bucle infinito)" % timeout}, ""
    finally:
        shutil.rmtree(t, ignore_errors=True)
    estados = {}
    for m in re.finditer(r"^(test_\w+) \(.*?\)(?:\n.*?)? \.\.\. (ok|FAIL|ERROR)\s*$", s, re.M):
        estados[m.group(1)] = m.group(2)
    bloques = {}
    for blq in re.split(r"^=+\s*$", s, flags=re.M):
        m = re.search(r"^(FAIL|ERROR): (\w+)", blq, re.M)
        if m:
            bloques[m.group(2)] = blq.strip()
            estados.setdefault(m.group(2), m.group(1))
    if not estados and re.search(r"ImportError|SyntaxError|ModuleNotFound", s):
        estados["(import)"] = "ERROR"
        bloques["(import)"] = s[-1500:]
    return estados, bloques, s


def fuente_tests(e):
    p = os.path.join(e["dir"], "tests", e["meta"]["test"][0])
    try:
        src = open(p, encoding="utf-8").read()
        arbol = ast.parse(src)
    except Exception:
        return {}
    out = {}
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.FunctionDef) and nodo.name.startswith("test_"):
            out[nodo.name] = (ast.get_source_segment(src, nodo) or "", [c.value for c in ast.walk(nodo) if isinstance(c, ast.Constant) and isinstance(c.value, str) and len(c.value) >= 6])
    return out


def _norm(x):
    return re.sub(r"\s+", " ", x).strip().lower()


def _esperado(ultima, bloque):
    """Texto esperado en un fallo de assertEqual entre cadenas: AssertionError: 'obtenido' != 'esperado'."""
    m = re.match(r"^AssertionError: (['\"])(.*?)\1 != (['\"])(.*?)\3\s*$", ultima)
    if m:
        return m.group(4)
    m = re.search(r'^AssertionError: "(.*?)" does not match "(.*?)"', ultima)
    if m:
        return m.group(1)
    return None


def clasificar(test, bloque, fuente, instr, visto=""):
    """visto = todo lo que el modelo ya tenia a la vista: enunciado + salida de tests que se le mando antes de ese intento."""
    src, cadenas = fuente.get(test, ("", []))
    b = bloque or ""
    ultima = ""
    for ln in b.splitlines():
        if re.match(r"^\w+(?:\.\w+)*(?:Error|Exception|Exit|Interrupt)\b", ln):
            ultima = ln
    contexto = _norm(instr + "\n" + (visto or ""))
    faltan = []
    if "TIMEOUT" in b or "RecursionError" in b:
        return "recursion", ultima, faltan
    exp = _esperado(ultima, b)
    if exp is not None and re.search(r"exception|err\b|assertRaises", src):
        faltan = [] if _norm(exp) in contexto else [exp]
        return ("info_oculta" if faltan else "mensaje_exacto"), ultima, faltan
    if "not raised" in ultima:
        return "no_lanza", ultima, faltan
    esperados = re.findall(r"assertRaises(?:Regex)?\((\w+)", src)
    tipo = (re.match(r"^(\w+)", ultima) or [None, ""])[1]
    if esperados and tipo and tipo not in esperados and tipo != "AssertionError" and not tipo.startswith(("AttributeError", "NameError", "ImportError", "TypeError")):
        faltan = [x for x in esperados if _norm(x) not in contexto]
        return "tipo_error", ultima, faltan
    if re.match(r"^(AttributeError|NameError|ImportError|ModuleNotFoundError|TypeError: .*(argument|positional|callable))", ultima):
        return "api", ultima, faltan
    if ultima.startswith("AssertionError"):
        if re.search(r"is not an instance of|^AssertionError: '[^']*' != \[|^AssertionError: \S+ != \[|^AssertionError: \[.*\] != '", ultima):
            return "tipo_retorno", ultima, faltan
        return "logica", ultima, faltan
    if ultima:
        return "excepcion", ultima, faltan
    return "logica", ultima, faltan


def retros_de_md(md):
    """{intento: salida de tests que el banco le mando al modelo ANTES de ese intento}."""
    return {m.group(1): m.group(2) for m in re.finditer(r"^## Pedido (\d+) \(con los errores\)\n(.*?)(?=^## )", md, re.S | re.M)}


def codigos_de_md(md, archivos):
    """{intento: {archivo: codigo}} desde el .md de un ejercicio (seccion '## Codigo final' o, si no, la respuesta del modelo)."""
    out = {}
    nums = sorted(set(re.findall(r"^## (?:Codigo final|Respuesta) \(intento (\d+)\)", md, re.M)), key=int)
    for n in nums:
        m = re.search(r"^## Codigo final \(intento %s\)\n(.*?)(?=^## |\Z)" % n, md, re.S | re.M)
        if m:
            c = parsear(m.group(1), archivos)
        else:
            m = re.search(r"^## Respuesta \(intento %s\)\n(.*?)^## Tests \(intento %s\)" % (n, n), md, re.S | re.M)
            c = parsear(m.group(1), archivos) if m else {}
        if c:
            out[n] = c
    return out


def analizar(nombre, e, codigos, retros=None):
    """codigos = {"1": {...}, "2": {...}}. Devuelve lineas markdown y un resumen por categoria."""
    fuente = fuente_tests(e)
    L = ["## %s" % nombre, ""]
    resumen, ult = {}, None
    previos = None
    retros = retros or {}
    for n in sorted(codigos, key=int):
        retro = retros.get(n, "")
        visto = "\n".join(retros[k] for k in retros if int(k) <= int(n))
        est, blq, _s = correr_detallado(codigos[n], e)
        malos = sorted(t for t, v in est.items() if v != "ok")
        total = len([t for t in est if t.startswith("test_")]) or len(est)
        L.append("### Intento %s: %d de %d tests fallan" % (n, len(malos), total))
        if previos is not None and retro:
            vistos = [t for t in previos if t in retro]
            L.append("- **Retroalimentacion:** de %d tests que fallaban en el intento anterior, el modelo vio %d en la salida que se le mando (%d caracteres)%s." % (
                len(previos), len(vistos), len(retro), "; los demas quedaron FUERA por el recorte" if len(vistos) < len(previos) else ""))
        if previos is not None:
            arreglo = sorted(set(previos) - set(malos))
            rompio = sorted(set(malos) - set(previos))
            L.append("- Respecto del intento anterior: arreglo %d (%s); **rompio %d** (%s)." % (
                len(arreglo), ", ".join(arreglo[:6]) or "-", len(rompio), ", ".join(rompio[:6]) or "-"))
        cats = {}
        filas = []
        for t in malos:
            cat, ultima, faltan = clasificar(t, blq.get(t, ""), fuente, e["instr"], visto)
            cats.setdefault(cat, []).append(t)
            filas.append((t, cat, ultima, faltan, blq.get(t, "")))
        L.append("- Por categoria: " + "; ".join("%s %d" % (c, len(v)) for c, v in sorted(cats.items(), key=lambda x: -len(x[1]))))
        L.append("")
        for t, cat, ultima, faltan, b in filas[:8]:
            L.append("**%s** -> `%s`: %s" % (t, cat, CATS[cat]))
            L.append("- Error: `%s`" % (ultima or "(sin linea de error)")[:300].replace("`", "'"))
            dif = [ln for ln in b.splitlines() if ln[:2] in ("- ", "+ ", "? ")][:6]
            if dif:
                L.append("- Diferencia (- obtenido / + esperado):\n```\n" + "\n".join(dif) + "\n```")
            if cat in ("info_oculta", "tipo_error") and faltan:
                L.append("- Lo que exige el test y el modelo NUNCA vio: " + ", ".join("'%s'" % x[:60] for x in faltan[:4]))
            src = fuente.get(t, ("", []))[0]
            if src:
                L.append("- Test oculto (solo para el humano, nunca se manda al modelo):\n```python\n" + "\n".join(src.splitlines()[:18]) + "\n```")
            L.append("")
        if len(filas) > 8:
            L.append("(%d tests mas con fallo; misma lista de categorias arriba)\n" % (len(filas) - 8))
        previos, ult = malos, cats
    if ult:
        for c, v in ult.items():
            resumen[c] = resumen.get(c, 0) + len(v)
        principal = max(ult.items(), key=lambda x: len(x[1]))[0]
        L += ["**Causa principal (ultimo intento): `%s`.** Pista: %s" % (principal, PISTAS[principal]), ""]
    else:
        principal = "sin_datos"
        L += ["No se pudo reconstruir el codigo de este ejercicio (en modo completo las corridas viejas no lo guardaban).", ""]
    return L, resumen, principal


def generar(carpeta, nombres=None, ex=None):
    ex = ex or cargar()
    res = []
    try:
        res = json.load(open(os.path.join(carpeta, "resultados.json"), encoding="utf-8")).get("resultados", [])
    except Exception:
        pass
    if nombres is None:
        nombres = [r["ejercicio"] for r in res if not r.get("pass_rondas", r.get("pass2"))]
    tot, principales = {}, {}
    cuerpo = []
    for nm in nombres:
        p = os.path.join(carpeta, nm + ".md")
        if nm not in ex or not os.path.exists(p):
            continue
        md = open(p, encoding="utf-8", errors="replace").read()
        cod = codigos_de_md(md, ex[nm]["meta"]["solution"])
        L, rsm, princ = analizar(nm, ex[nm], cod, retros_de_md(md))
        cuerpo += L
        principales.setdefault(princ, []).append(nm)
        for c, v in rsm.items():
            tot[c] = tot.get(c, 0) + v
    cab = ["# Por que fallo cada ejercicio", "",
           "Carpeta: %s. Ejercicios que no pasaron tras el 2do intento: %d." % (os.path.basename(carpeta.rstrip("/\\")), len(nombres)),
           "Generado sin llamar a ningun modelo ($0): se reconstruye el codigo de cada intento y se vuelven a correr los tests ocultos en modo detallado.",
           "Las categorias y las pistas son HEURISTICAS (reglas sobre el texto del error), no un diagnostico verificado: revisar el detalle de cada test.", "",
           "| causa principal | ejercicios | que la arreglaria (pista) |", "|---|---|---|"]
    for c, v in sorted(principales.items(), key=lambda x: -len(x[1])):
        cab.append("| %s | %s | %s |" % (c, ", ".join(v), PISTAS.get(c, "-")))
    cab += ["", "Tests que fallan en el ultimo intento, por categoria: " + (", ".join("%s %d" % (c, n) for c, n in sorted(tot.items(), key=lambda x: -x[1])) or "-"), ""]
    texto = "\n".join(cab + cuerpo)
    open(os.path.join(carpeta, "FALLOS.md"), "w", encoding="utf-8").write(texto)
    return os.path.join(carpeta, "FALLOS.md"), principales


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("Uso: python poly_fallos.py benchmark_out/<carpeta>")
    ruta, princ = generar(os.path.abspath(sys.argv[1]))
    for c, v in princ.items():
        print("%-15s %s" % (c, ", ".join(v)))
    print("Detalle completo: " + ruta)
