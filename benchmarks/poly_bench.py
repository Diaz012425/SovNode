# -*- coding: utf-8 -*-
import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ)  # vive en benchmarks/ pero corre desde la raiz del proyecto
"""
Benchmark estilo "Aider Polyglot" (solo Python) para SovNode.

Usa los 34 ejercicios de Python del repositorio publico Aider-AI/polyglot-benchmark (ejercicios de Exercism).
Protocolo (ADAPTADO de Aider, NO identico):
  - El modelo recibe el enunciado y los archivos "stub". Los TESTS NO estan en su workspace (son "ocultos").
  - Intento 1: se verifica con los tests. Si falla, intento 2: se le pasa la salida de los tests y se verifica otra vez.
  - Se reporta pass@1 y pass@2 (Aider publica el de despues del 2do intento).

  python poly_bench.py                 -> corre los 34 en orden aleatorio fijo, se detiene al llegar al limite de costo
  python poly_bench.py --limite 1.50   -> limite de gasto en USD (por defecto 1.50)
  python poly_bench.py --n 10          -> solo los primeros 10 del orden fijo
  python poly_bench.py --solo zipper,pov
  python poly_bench.py --si            -> sin cuenta regresiva
  python poly_bench.py --modo crudo    -> LINEA BASE: una sola llamada por intento, sin herramientas ni orquestacion (el "piso" de costo)
  python poly_bench.py --modo carril   -> PROTOTIPO del carril de tiro unico: como crudo, pero con revision local, 1 reintento y
                                          caida automatica al camino completo de SovNode si no se puede usar la respuesta
  python poly_bench.py --verificar     -> $0: comprueba que el empaquetado y los tests funcionan (sin llamar a ningun modelo)

Deja los resultados en benchmark_out/poly_<fecha>/  (POLY_REPORTE.md, un archivo por ejercicio con TODO lo que paso,
y FALLOS.md con POR QUE fallo cada ejercicio: tests completos, esperado/obtenido, categoria y pista; ver poly_fallos.py).
"""
import os, sys, re, json, time, random, shutil, tempfile, subprocess, warnings

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import benchmark as B

DATA = os.path.join(ROOT, "polyglot_py")
SEMILLA = 7
ESFUERZO = int(B.PRESUPUESTO)


SYS_DIRECTO = (
    "You are an expert Python programmer. You receive an exercise and the current content of the file(s) to modify. "
    "Reply with the COMPLETE new content of every file you modify, using exactly this format:\n"
    "FILE: <filename>\n```python\n<full file content>\n```\n"
    "After the files add ONE short sentence summarizing the change. Do not change the names of existing functions or "
    "classes, as they may be called by hidden unit tests. Use only the Python standard library."
)


def _parsear_archivos(texto, archivos):
    """{nombre: contenido} a partir de bloques 'FILE: x' + codigo. Si hay un solo archivo esperado y un bloque sin nombre, lo usa."""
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


def _errores_sintaxis(contenidos):
    import ast
    errs = []
    for nombre, txt in contenidos.items():
        try:
            ast.parse(txt)
        except SyntaxError as e:
            errs.append("%s: %s (linea %s)" % (nombre, e.msg, e.lineno))
    return errs


def cargar():
    ex = {}
    for name in sorted(os.listdir(DATA)):
        d = os.path.join(DATA, name)
        if not os.path.isdir(d):
            continue
        meta = json.load(open(os.path.join(d, "meta.json"), encoding="utf-8"))
        ex[name] = dict(dir=d, meta=meta,
                        instr=open(os.path.join(d, "instructions.md"), encoding="utf-8").read())
    return ex


REGLAS_EXTRA = (
    "\nRules that make your fixes work:\n"
    "- If the instructions or the test errors show an exact error message or exception type, use it LITERALLY (same words, same type).\n"
    "- Give every class you write that can be compared with == a readable __repr__ showing its fields, so a failing comparison shows what differs.\n"
    "- When fixing, keep everything that already works and change only what the errors point to."
)
RETRO = {"modo": "corta", "ant": ""}   # "corta" = ultimos 2500 caracteres (protocolo original) | "completa" = resumen de TODOS los fallos


def retro_compacta(s, limite=6000):
    """2-dic: resumen de TODOS los tests que fallan, agrupados por error, en vez de cortar la salida.
    Por cada grupo: cuantos tests, sus nombres, la linea del test que fallo (sale en la salida normal de unittest),
    donde se cayo en TU codigo y la diferencia esperado/obtenido. No usa el archivo de tests: solo la salida."""
    s = s or ""
    bloques = [b for b in re.split(r"^=+\s*$", s, flags=re.M) if re.search(r"^(FAIL|ERROR): ", b, re.M)]
    if not bloques:
        return s[-2500:]
    resumen = ""
    m = re.search(r"Ran (\d+) tests?", s)
    m2 = re.search(r"FAILED \((.*?)\)", s)
    if m:
        resumen = "Ran %s tests%s." % (m.group(1), (": " + m2.group(1)) if m2 else "")
    grupos, orden = {}, []
    for b in bloques:
        h = re.search(r"^(FAIL|ERROR): (\w+)", b, re.M)
        tipo, test = h.group(1), h.group(2)
        lineas = b.splitlines()
        err, dif, linea_test, en_codigo = "", [], "", ""
        for i, ln in enumerate(lineas):
            mf = re.match(r'\s*File "(.*?)", line (\d+), in (\w+)', ln)
            if mf:
                fuente = lineas[i + 1].strip() if i + 1 < len(lineas) else ""
                if re.search(r"_test\.py$", mf.group(1)):
                    linea_test = fuente
                elif "unittest" not in mf.group(1).replace("\\", "/") and "/lib/" not in mf.group(1).replace("\\", "/"):
                    en_codigo = "%s line %s in %s: %s" % (os.path.basename(mf.group(1)), mf.group(2), mf.group(3), fuente)
            if re.match(r"^\w+(?:\.\w+)*(?:Error|Exception|Exit)\b", ln):
                err = re.sub(r" at 0x[0-9a-fA-F]+", "", ln.strip())
                dif = [x for x in lineas[i + 1:i + 60] if x[:2] in ("- ", "+ ", "? ")][:16]
        clave = (tipo, err[:160], en_codigo)
        if clave not in grupos:
            grupos[clave] = dict(tests=[], lineas=[], dif=dif)
            orden.append(clave)
        g = grupos[clave]
        g["tests"].append(test)
        if linea_test and linea_test not in g["lineas"] and len(g["lineas"]) < 3:
            g["lineas"].append(linea_test)
    out = ["%s %d tests fail, grouped by identical error (ALL failing tests are listed):" % (resumen, len(bloques))]
    usados = len(out[0])
    for k, clave in enumerate(orden):
        tipo, err, en_codigo = clave
        g = grupos[clave]
        nombres = ", ".join(g["tests"][:12]) + (" (+%d more)" % (len(g["tests"]) - 12) if len(g["tests"]) > 12 else "")
        blq = ["", "[%s x%d] %s" % (tipo, len(g["tests"]), err or "(no error line)"), "  tests: " + nombres]
        for lt in g["lineas"]:
            blq.append("  test line: " + lt)
        if en_codigo:
            blq.append("  in your code: " + en_codigo)
        if g["dif"]:
            blq.append("  diff (- got, + expected):")
            blq += ["    " + x for x in g["dif"]]
        texto = "\n".join(blq)
        if usados + len(texto) > limite:
            out.append("\n(+%d more groups not shown: %s)" % (len(orden) - k, ", ".join(t for c in orden[k:] for t in grupos[c]["tests"])[:600]))
            break
        out.append(texto)
        usados += len(texto)
    return "\n".join(out)


def _fallos(s):
    """{test: linea de error} de una salida de unittest (sin direcciones de memoria)."""
    out = {}
    for b in re.split(r"^=+\s*$", s or "", flags=re.M):
        h = re.search(r"^(FAIL|ERROR): (\w+)", b, re.M)
        if not h:
            continue
        err = ""
        for ln in b.splitlines():
            if re.match(r"^\w+(?:\.\w+)*(?:Error|Exception|Exit)\b", ln):
                err = re.sub(r" at 0x[0-9a-fA-F]+", "", ln.strip())
        out[h.group(2)] = err
    return out


def retro_guiada(s, ant):
    """2-dic: retroalimentacion completa + dos avisos: tests ATASCADOS (mismo error que en la ronda anterior)
    y tests ROTOS (pasaban en la ronda anterior y ahora fallan)."""
    txt = retro_compacta(s)
    if not ant:
        return txt
    ahora, antes = _fallos(s), _fallos(ant)
    m1, m2 = re.search(r"Ran (\d+) tests?", s or ""), re.search(r"Ran (\d+) tests?", ant or "")
    notas = []
    atasc = [t for t in ahora if t in antes and ahora[t] == antes[t]]
    if atasc:
        notas.append("STUCK: %d test(s) still fail with EXACTLY the same error as before your last fix: %s. "
                     "Your last change did not touch the real cause. Re-read the instructions for that part and change the approach "
                     "(do not just patch the same lines again)." % (len(atasc), ", ".join(atasc[:10]) + (" ..." if len(atasc) > 10 else "")))
    if m1 and m2 and m1.group(1) == m2.group(1):
        rotos = [t for t in ahora if t not in antes]
        if rotos:
            notas.append("BROKEN: %d test(s) PASSED before your last change and FAIL now: %s. Keep the behavior that made them pass." % (
                len(rotos), ", ".join(rotos[:10])))
    return txt + ("\n\n" + "\n".join(notas) if notas else "")


def _retro(s):
    if RETRO["modo"] == "guiada":
        return retro_guiada(s, RETRO.get("ant", ""))
    return retro_compacta(s) if RETRO["modo"] == "completa" else (s or "")[-2500:]


def verificar_tests(ws, d, meta, timeout=90):
    """Copia lo que hay en el workspace + los tests a una carpeta aparte y los corre. (ok, salida)."""
    t = tempfile.mkdtemp(prefix="poly_ver_")
    try:
        for f in os.listdir(ws):
            fp = os.path.join(ws, f)
            if os.path.isfile(fp):
                shutil.copy(fp, os.path.join(t, f))
        tests = os.path.join(d, "tests")
        for f in os.listdir(tests):
            shutil.copy(os.path.join(tests, f), os.path.join(t, f))
        r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", t, "-p", meta["test"][0], "-q"],
                           capture_output=True, text=True, timeout=timeout, cwd=t,
                           env=dict(os.environ, PYTHONUTF8="1"))
        out = ((r.stdout or "") + "\n" + (r.stderr or "")).strip()
        return r.returncode == 0, out
    except subprocess.TimeoutExpired:
        return False, "TIMEOUT: los tests tardaron mas de %ds (posible bucle infinito)" % timeout
    except Exception as e:
        return False, "error al verificar: %r" % (e,)
    finally:
        shutil.rmtree(t, ignore_errors=True)


def verificar_paquete():
    """$0: con los stubs sin resolver los tests deben FALLAR (si pasan, el ejercicio no mide nada)."""
    ex = cargar()
    ws = tempfile.mkdtemp(prefix="poly_ws_")
    pasan = []
    for name, e in ex.items():
        for f in os.listdir(ws):
            os.remove(os.path.join(ws, f))
        for f in os.listdir(os.path.join(e["dir"], "stub")):
            shutil.copy(os.path.join(e["dir"], "stub", f), os.path.join(ws, f))
        ok, _ = verificar_tests(ws, e["dir"], e["meta"], timeout=60)
        if ok:
            pasan.append(name)
    print("Ejercicios: %d. Con el stub sin resolver, tests que PASAN (deberian ser 0): %s" % (len(ex), pasan or "ninguno"))
    return 0 if not pasan else 1


def _snap(ws):
    """Contenido actual de los archivos del workspace (para saber si un intento cambio algo)."""
    d = {}
    for f in sorted(os.listdir(ws)):
        fp = os.path.join(ws, f)
        if os.path.isfile(fp):
            try:
                d[f] = open(fp, encoding="utf-8", errors="replace").read()
            except Exception:
                d[f] = ""
    return d


def _resumen_tests(s):
    """De la salida de unittest: cuantos corrieron/fallaron y cual fue el primer fallo (nombre, tipo, mensaje)."""
    r = dict(ran=None, fallos=0, errores=0, primero="", mensaje="", tipo="")
    s = s or ""
    m = re.search(r"Ran (\d+) tests?", s)
    if m:
        r["ran"] = int(m.group(1))
    m = re.search(r"FAILED \((.*?)\)", s)
    if m:
        f = re.search(r"failures=(\d+)", m.group(1))
        e = re.search(r"errors=(\d+)", m.group(1))
        r["fallos"] = int(f.group(1)) if f else 0
        r["errores"] = int(e.group(1)) if e else 0
    m = re.search(r"^(FAIL|ERROR): (\w+)", s, re.M)
    if m:
        r["primero"] = m.group(2)
        e2 = re.search(r"^(\w*(?:Error|Exception)\w*)(?:: (.*))?$", s[m.end():], re.M)
        if e2:
            r["tipo"] = e2.group(1)
            r["mensaje"] = (e2.group(2) or "").replace("\n", " ")[:180]
    return r


_TOOL_FALLO_RE = re.compile(r"no se (?:pudo|encontr)|not found|no coincide|ERROR|fall[oó]|error", re.I)


def _causa(ok, s, rs, cambio, filas, herr):
    """Clasifica POR QUE termino asi el intento. Devuelve (codigo, explicacion en palabras)."""
    if ok:
        return "ok", "los tests pasan"
    fallos_tool = [h for h in herr if h.startswith("TOOL_CALL_RESULT") and _TOOL_FALLO_RE.search(h[:300])
                   and not re.search(r"exitosamente|successfully", h[:300], re.I)]
    if not cambio:
        if fallos_tool:
            return "herramienta_fallo", "la herramienta de edicion fallo y el archivo quedo igual que antes: " + fallos_tool[0][18:150].replace("\n", " ")
        return "sin_cambio", "el archivo quedo exactamente igual que antes: el modelo no aplico ninguna edicion"
    if (s or "").startswith("TIMEOUT"):
        return "timeout", "los tests tardaron demasiado (posible bucle infinito)"
    if any((x.get("finish_reason") or "") in ("max_tokens", "length") for x in filas):
        return "cortado", "una llamada se corto por max_tokens: el archivo pudo quedar incompleto"
    t = rs.get("tipo", "")
    if t in ("SyntaxError", "IndentationError", "ImportError", "ModuleNotFoundError", "NameError") or "Failed to import test module" in (s or ""):
        return "no_importa", "el archivo no se puede importar/ejecutar (%s: %s)" % (t or "error de importacion", rs.get("mensaje", ""))
    if t and t != "AssertionError":
        return "excepcion", "el codigo se cae con %s en %s: %s" % (t, rs.get("primero", "?"), rs.get("mensaje", ""))
    n = rs.get("fallos", 0) + rs.get("errores", 0)
    if n:
        return "logica", "el codigo corre pero %d de %s tests no dan el resultado esperado (error de logica)" % (n, rs.get("ran") or "?")
    return "otro", "los tests no pasan y no pude clasificar la causa (mira la salida completa en el .md)"


def _explica(num, filas, herr, snap_antes, snap_despues, ok, s, causa, rs):
    """Lineas de texto que cuentan, paso a paso, que paso en un intento y por que termino bien o mal."""
    L = ["Intento %d: %d llamada(s) al modelo" % (num, len(filas))]
    for i, r in enumerate(filas, 1):
        L.append("  llamada %d [%s]: %s tok de entrada nuevos + %s leidos de cache + %s escritos a cache -> %s tok de salida, termino por '%s', %ss"
                 % (i, r.get("label", "?"), r.get("in_tok", "?"), r.get("cache_read_tok", 0), r.get("cache_creation_tok", 0),
                    r.get("visible_out_tok", "?"), r.get("finish_reason", "?"), r.get("seconds", "?")))
    for h in herr:
        if h.startswith("TOOL_CALL_START"):
            t = re.search(r"'tool': '(\w+)'", h)
            pth = re.search(r"'path': '([^']+)'", h)
            L.append("  herramienta %s sobre %s" % (t.group(1) if t else "?", pth.group(1) if pth else "?"))
        elif h.startswith("TOOL_CALL_RESULT"):
            txt = re.sub(r"```toolresult-\w+\n?|```", "", h[len("TOOL_CALL_RESULT: "):]).strip().replace("\n", " ")
            L.append("    -> " + txt[:150])
        elif h.startswith("ESCRITO:"):
            L.append("  " + h)
        elif h.startswith("REVISION LOCAL"):
            L.append("  " + h[:200])
    for nm, txt in snap_despues.items():
        antes = snap_antes.get(nm)
        if antes is None:
            L.append("  archivo %s: NUEVO, %d lineas" % (nm, len(txt.splitlines())))
        elif antes == txt:
            L.append("  archivo %s: SIN CAMBIOS (%d lineas)" % (nm, len(txt.splitlines())))
        else:
            L.append("  archivo %s: %d -> %d lineas" % (nm, len(antes.splitlines()), len(txt.splitlines())))
    if rs.get("ran") is not None:
        L.append("  tests: %d corridos, %d fallan, %d con error" % (rs["ran"], rs["fallos"], rs["errores"]))
    if not ok and rs.get("primero"):
        L.append("  primer fallo: %s -> %s %s" % (rs["primero"], rs.get("tipo", ""), rs.get("mensaje", "")))
    L.append("  RESULTADO del intento: %s -- %s" % ("PASA" if ok else "FALLA", causa[1]))
    return L


def main():
    argv = sys.argv[1:]
    if "--verificar" in argv:
        return verificar_paquete()
    limite = float(argv[argv.index("--limite") + 1]) if "--limite" in argv else 1.50
    modo = argv[argv.index("--modo") + 1] if "--modo" in argv else "completo"
    if modo not in ("completo", "crudo", "carril"):
        print("--modo debe ser completo, crudo o carril")
        return 2
    ex = cargar()
    orden = sorted(ex)
    random.Random(SEMILLA).shuffle(orden)
    if "--solo" in argv:
        pedidos = [x.strip() for x in argv[argv.index("--solo") + 1].split(",")]
        orden = [n for n in orden if n in pedidos]
    if "--fallados" in argv:
        # solo los que NO pasaron en una corrida anterior (ruta a su resultados.json); sirve para medir el techo barato
        _prev = json.load(open(argv[argv.index("--fallados") + 1], encoding="utf-8"))
        _malos = {r["ejercicio"] for r in _prev.get("resultados", []) if not r.get("pass2")}
        orden = [n for n in orden if n in _malos]
    if "--n" in argv:
        orden = orden[:int(argv[argv.index("--n") + 1])]
    techoK = int(argv[argv.index("--techo") + 1]) if "--techo" in argv else 0
    rondasR = int(argv[argv.index("--rondas") + 1]) if "--rondas" in argv else 2
    RETRO["modo"] = argv[argv.index("--retro") + 1] if "--retro" in argv else "corta"
    REGLAS_ON = "--reglas" in argv
    if RETRO["modo"] not in ("corta", "completa", "guiada"):
        print("--retro debe ser corta (protocolo original), completa (resumen de todos los fallos) o guiada (completa + avisos de atasco y rotura)")
        return 2
    if techoK and modo != "crudo":
        print("--techo solo funciona con --modo crudo (mide cuantos ejercicios resuelve el modelo SOLO con hasta K intentos)")
        return 2
    key = (B.API_KEY or os.environ.get("GEMINI_API_KEY") or os.environ.get("ANTHROPIC_API_KEY") or "").strip()
    if not key:
        print("Falta la API key en benchmark.py")
        return 2

    out = os.path.join(B.OUT, "poly_" + (modo + "_" if modo != "completo" else "") + time.strftime("%Y%m%d_%H%M%S"))
    os.makedirs(out, exist_ok=True)
    print("Modo: %s | ejercicios a correr (maximo): %d | limite de gasto: $%.2f | modelo: %s | carpeta: %s"
          % (modo, len(orden), limite, B.MODELO or "(el de la app)", out))
    print("Reglas extra en el system: %s" % ("SI" if REGLAS_ON else "no"))
    print("Retroalimentacion: %s | rondas: %d (1 = primer intento, 2 = el reintento normal%s)" % (RETRO["modo"], rondasR, ", mas rondas extra con los errores" if rondasR > 2 else ""))
    if "--si" not in argv:
        print(">>> EMPIEZA SOLO en 10 segundos (gasta dinero real). Ctrl+C cancela.", flush=True)
        for i in range(10, 0, -1):
            print("    %d..." % i, flush=True)
            time.sleep(1)

    work = tempfile.mkdtemp(prefix="sovnode_poly_")
    call_log = os.path.join(out, "llamadas.jsonl")
    os.environ["SOVNODE_CALL_LOG"] = call_log
    for sub in ("src", os.path.join("src", "core"), os.path.join("src", "tools")):
        sys.path.insert(0, os.path.join(ROOT, sub))
    os.chdir(work)
    warnings.filterwarnings("ignore")
    from orchestrator import Orchestrator
    from pipeline import EventType
    from wal import WriteAheadLog
    orch = Orchestrator(wal=WriteAheadLog())
    motor = "claude" if key.startswith("sk-ant") else "gemini"
    prov = orch.CLOUD_PROVIDER_GEMINI if motor == "gemini" else orch.CLOUD_PROVIDER_ANTHROPIC
    model = B.MODELO or (orch.GEMINI_DEFAULT_MODEL if motor == "gemini" else orch.CLOUD_DEFAULT_MODEL)
    orch.set_cloud_backend(True, api_key=key, model_id=model, provider=prov)
    orch.set_cloud_output_budget(ESFUERZO)
    orch.set_language("Español")
    orch.workspace_tools_enabled = True
    orch._llm_router_classify = lambda *_a, **_k: None
    ws = os.path.join(work, "ws")
    os.makedirs(ws)
    orch.tools.sandbox.set_root(ws)
    try:
        orch.formula_synthesizer.stop()
    except Exception:
        pass

    if modo != "completo":
        orch._cloud_tools_schema_for_gemini = lambda *a, **k: None      # sin herramientas en la llamada

    api_error = []
    _orig_llm = orch._call_llm_raw

    def _watch(*a, **k):
        r = _orig_llm(*a, **k)
        s = str(r[0] if isinstance(r, tuple) and r else r)
        if s.lstrip().startswith("[ERROR]") and "HTTP" in s[:120]:
            api_error.append(s[:200])
        return r
    orch._call_llm_raw = _watch

    def turno(texto, carpeta_ej):
        n0 = B._n_lines(call_log)
        ans, herr = [], []
        for ev in B._quiet(orch.run_turn(texto, web_search_fn=lambda q, l, cb=None: {})):
            if ev.type.name in ("TOOL_CALL_START", "TOOL_CALL_RESULT"):
                herr.append("%s: %s" % (ev.type.name, str(ev.payload)[:6000]))
            if ev.type == EventType.TOKEN:
                p = ev.payload
                ans.append(p[0] if isinstance(p, (tuple, list)) and p else str(p))
            elif ev.type == EventType.DONE and isinstance(ev.payload, dict):
                fin = str(getattr(ev.payload.get("trace"), "final_response", "") or "").strip()
                if fin:
                    ans = [fin]
        rows = B._read_rows(call_log, n0)
        costo = sum((B._call_cost(r, orch) or 0) for r in rows)
        turno.filas = rows
        return "".join(ans), herr, len(rows), costo, sum(int(r.get("in_tok") or 0) for r in rows)

    def turno_directo(pedido_orq, instr, archivos, errores_tests, estricto):
        """Una llamada (sin herramientas) que devuelve el/los archivos completos. estricto=True => carril con red de seguridad."""
        n0 = B._n_lines(call_log)
        herr, fallback = [], False

        def archivos_actuales():
            blq = []
            for nm in archivos_lista:
                fp = os.path.join(ws, nm)
                txt = open(fp, encoding="utf-8").read() if os.path.exists(fp) else ""
                blq.append("FILE: %s\n```python\n%s\n```" % (nm, txt.rstrip("\n")))
            return "\n\n".join(blq)

        archivos_lista = list(archivos)
        cuerpo = instr.rstrip() + "\n\n####\n\nFiles to modify: " + ", ".join(archivos_lista) + "\n\nCurrent content:\n\n" + archivos_actuales()
        if errores_tests:
            cuerpo += "\n\n####\n\nThe hidden unit tests failed with:\n```\n" + _retro(errores_tests) + "\n```\nThe tests are correct, don't try and change them. Fix the code in the files above."

        def llamar(prompt):
            txt, _n, _d = orch._call_llm_raw(prompt, system_override=SYS_DIRECTO + (REGLAS_EXTRA if REGLAS_ON else ""), num_predict_override=8192, perf_label="Crudo")
            herr.append("RESPUESTA DEL MODELO (recortada): " + str(txt)[:3000].replace("\n", "\\n"))
            return str(txt)

        txt = llamar(cuerpo)
        cont = _parsear_archivos(txt, archivos_lista)
        if estricto:
            errs = _errores_sintaxis(cont) if cont else ["no se encontro ningun archivo en el formato pedido"]
            if errs:
                herr.append("REVISION LOCAL FALLO: " + "; ".join(errs) + " -> 1 reintento")
                txt = llamar(cuerpo + "\n\nYour previous reply could not be used (" + "; ".join(errs) + "). Reply again with the complete file(s) in the exact format.")
                cont = _parsear_archivos(txt, archivos_lista)
                errs = _errores_sintaxis(cont) if cont else ["no se encontro ningun archivo en el formato pedido"]
                if errs:
                    herr.append("REVISION LOCAL FALLO OTRA VEZ: " + "; ".join(errs) + " -> CAIDA AL CAMINO COMPLETO de SovNode")
                    fallback = True
                    a, h, _c, _k, _t = turno(pedido_orq, out)
                    herr += h
                    rows = B._read_rows(call_log, n0)
                    turno_directo.filas = rows
                    return a, herr, len(rows), sum((B._call_cost(r, orch) or 0) for r in rows), sum(int(r.get("in_tok") or 0) for r in rows), fallback
        for nm, contenido in cont.items():
            open(os.path.join(ws, nm), "w", encoding="utf-8").write(contenido)
            herr.append("ESCRITO: %s (%d caracteres)" % (nm, len(contenido)))
        rows = B._read_rows(call_log, n0)
        turno_directo.filas = rows
        if not rows:
            herr.append("AVISO: no se registro ninguna llamada: el costo de este intento no es confiable")
        return txt, herr, len(rows), sum((B._call_cost(r, orch) or 0) for r in rows), sum(int(r.get("in_tok") or 0) for r in rows), fallback

    fallbacks = [0]

    def _reset_ws(e_):
        for f_ in os.listdir(ws):
            fp_ = os.path.join(ws, f_)
            if os.path.isfile(fp_):
                os.remove(fp_)
            else:
                shutil.rmtree(fp_, ignore_errors=True)
        for f_ in os.listdir(os.path.join(e_["dir"], "stub")):
            shutil.copy(os.path.join(e_["dir"], "stub", f_), os.path.join(ws, f_))

    res, total = [], 0.0
    parado = ""
    causas = {}
    detalle = "--silencioso" not in argv
    cancelar = [False]
    try:
        import signal as _sg

        def _al_cancelar(_n, _f):
            if cancelar[0]:
                raise KeyboardInterrupt
            cancelar[0] = True
            print("\n>>> Ctrl+C: termino el ejercicio en curso, guardo el reporte y paro (otro Ctrl+C lo corta ya).", flush=True)
        _sg.signal(_sg.SIGINT, _al_cancelar)
    except Exception:
        pass
    for i, name in enumerate(orden, 1):
        e = ex[name]
        gastos = [r["costo"] for r in res]
        prom = (sum(gastos) / len(gastos)) if gastos else 0.0
        if cancelar[0]:
            parado = "cancelado por el usuario (Ctrl+C)"
            break
        if total >= limite:
            parado = "limite de gasto alcanzado ($%.4f >= $%.2f)" % (total, limite)
            break
        if gastos and total + prom > limite * 1.15:
            parado = "el siguiente ejercicio (~$%.3f en promedio) pasaria del limite ($%.2f)" % (prom, limite)
            break
        # preparar workspace limpio con los stubs (SIN tests)
        for f in os.listdir(ws):
            fp = os.path.join(ws, f)
            if os.path.isfile(fp):
                os.remove(fp)
            else:
                shutil.rmtree(fp, ignore_errors=True)
        for f in os.listdir(os.path.join(e["dir"], "stub")):
            shutil.copy(os.path.join(e["dir"], "stub", f), os.path.join(ws, f))
        snap0 = _snap(ws)
        try:
            orch.clear_conversation_memory()
        except Exception:
            pass
        archivos = ", ".join(e["meta"]["solution"])
        p1 = (e["instr"].rstrip() + "\n\n####\n\nUse the above instructions to modify the supplied files: " + archivos +
              "\nDon't change the names of existing functions or classes, as they may be called by hidden unit tests."
              "\nOnly use standard python libraries, don't suggest installing any packages.")
        print("[%2d/%d] %-22s ... " % (i, len(orden), name), end="", flush=True)
        api_error.clear()
        log = ["# %s" % name, "", "## Pedido 1", p1, ""]
        if modo == "completo":
            a1, h1, c1, k1, t1 = turno(p1, out)
        else:
            a1, h1, c1, k1, t1, fb1 = turno_directo(p1, e["instr"], e["meta"]["solution"], "", modo == "carril")
            fallbacks[0] += int(fb1)
        ok1, s1 = verificar_tests(ws, e["dir"], e["meta"])
        snap1 = _snap(ws)
        filas1 = list((turno if modo == "completo" else turno_directo).filas)
        rs1 = _resumen_tests(s1)
        cau1 = _causa(ok1, s1, rs1, snap1 != snap0, filas1, h1)
        expl = _explica(1, filas1, h1, snap0, snap1, ok1, s1, cau1, rs1)
        cau_final = cau1
        log += ["## Herramientas (intento 1)"] + h1 + ["", "## Respuesta (intento 1)", a1, "", "## Tests (intento 1): %s" % ("PASAN" if ok1 else "FALLAN"), s1[-3000:], ""]
        log += ["## Codigo final (intento 1)"] + ["FILE: %s\n```python\n%s\n```" % (f_, snap1.get(f_, "").rstrip("\n")) for f_ in e["meta"]["solution"]] + [""]
        ok2, c2, k2, t2, s2 = ok1, 0, 0.0, 0, ""
        if api_error:
            print("SE DETUVO: la API devolvio un error: " + api_error[0])
            parado = "error de API: " + api_error[0]
            break
        RETRO["ant"] = ""
        if not ok1:
            p2 = ("```\n" + _retro(s1) + "\n```\n\nSee the testing errors above.\nThe tests are correct, don't try and change them.\n"
                  "Fix the code in " + archivos + " to resolve the errors.")
            log += ["## Pedido 2 (con los errores)", p2, ""]
            if modo == "completo":
                a2, h2, c2, k2, t2 = turno(p2, out)
            else:
                a2, h2, c2, k2, t2, fb2 = turno_directo(p2, e["instr"], e["meta"]["solution"], s1, modo == "carril")
                fallbacks[0] += int(fb2)
            ok2, s2 = verificar_tests(ws, e["dir"], e["meta"])
            snap2 = _snap(ws)
            filas2 = list((turno if modo == "completo" else turno_directo).filas)
            rs2 = _resumen_tests(s2)
            cau2 = _causa(ok2, s2, rs2, snap2 != snap1, filas2, h2)
            expl += _explica(2, filas2, h2, snap1, snap2, ok2, s2, cau2, rs2)
            if ok2 and not ok1:
                expl.append("  CORRIGIO: el intento 1 fallaba por '%s' y el intento 2 lo arreglo al ver la salida de los tests" % cau1[0])
            cau_final = cau2
            log += ["## Herramientas (intento 2)"] + h2 + ["", "## Respuesta (intento 2)", a2, "", "## Tests (intento 2): %s" % ("PASAN" if ok2 else "FALLAN"), s2[-3000:], ""]
            log += ["## Codigo final (intento 2)"] + ["FILE: %s\n```python\n%s\n```" % (f_, snap2.get(f_, "").rstrip("\n")) for f_ in e["meta"]["solution"]] + [""]
        # TECHO: si fallo en 1 y 2, intentos 3..K INDEPENDIENTES (desde el stub limpio, sin ver los tests) -> pass@K del modelo solo
        techo_ok, techo_n, c3, k3 = bool(ok2), (1 if ok1 else (2 if ok2 else 0)), 0, 0.0
        # 2-dic: RONDAS extra (3..R): siguen desde el codigo actual y cada una ve los errores de la anterior
        ronda_ok, ronda_n, s_prev = bool(ok2), (1 if ok1 else (2 if ok2 else 0)), s2
        s_ant = s1
        if rondasR > 2 and not ok2:
            print(" [rondas", end="", flush=True)
            for j in range(3, rondasR + 1):
                if cancelar[0] or total + k1 + k2 + k3 >= limite:
                    break
                RETRO["ant"] = s_ant
                pj = ("```\n" + _retro(s_prev) + "\n```\n\nSee the testing errors above.\nThe tests are correct, don't try and change them.\n"
                      "Fix the code in " + archivos + " to resolve the errors.")
                log += ["## Pedido %d (con los errores)" % j, pj, ""]
                if modo == "completo":
                    aj, hj, cj, kj, tj = turno(pj, out)
                else:
                    aj, hj, cj, kj, tj, fbj = turno_directo(pj, e["instr"], e["meta"]["solution"], s_prev, modo == "carril")
                    fallbacks[0] += int(fbj)
                c3 += cj
                k3 += kj
                okj, sj = verificar_tests(ws, e["dir"], e["meta"])
                snapj = _snap(ws)
                print(" %d:%s" % (j, "OK" if okj else "x"), end="", flush=True)
                log += ["## Herramientas (intento %d)" % j] + hj + ["", "## Respuesta (intento %d)" % j, aj, "", "## Tests (intento %d): %s" % (j, "PASAN" if okj else "FALLAN"), sj[-3000:], ""]
                log += ["## Codigo final (intento %d)" % j] + ["FILE: %s\n```python\n%s\n```" % (f_, snapj.get(f_, "").rstrip("\n")) for f_ in e["meta"]["solution"]] + [""]
                s_ant, s_prev = s_prev, sj
                if okj:
                    ronda_ok, ronda_n = True, j
                    break
            print("]", end="", flush=True)
        if techoK > 2 and not ok2 and not ronda_ok:
            print(" [techo", end="", flush=True)
            for j in range(3, techoK + 1):
                if cancelar[0] or total + k1 + k2 + k3 >= limite:
                    break
                _reset_ws(e)
                a3, h3, cc3, kk3, _t3, _fb3 = turno_directo(p1, e["instr"], e["meta"]["solution"], "", False)
                c3 += cc3
                k3 += kk3
                okj, _sj = verificar_tests(ws, e["dir"], e["meta"])
                print(" %d:%s" % (j, "OK" if okj else "x"), end="", flush=True)
                log += ["## Intento independiente %d" % j, a3[:1500], "## Tests: %s" % ("PASAN" if okj else "FALLAN"), ""]
                if okj:
                    techo_ok, techo_n = True, j
                    break
            print("]", end="", flush=True)
        costo = k1 + k2 + k3
        c2 = c2 + c3
        total += costo
        res.append(dict(ejercicio=name, pass1=bool(ok1), pass2=bool(ok2), llamadas=c1 + c2, costo=costo,
                        techo_ok=bool(techo_ok), techo_intento=techo_n,
                        pass_rondas=bool(ronda_ok), ronda_intento=ronda_n, rondas=rondasR, retro=RETRO["modo"], reglas=REGLAS_ON,
                        entrada=t1 + t2, ultimo_error=("" if ok2 else (s2 or s1)[-400:])))
        log.insert(1, "RESULTADO: pass@1=%s pass@2=%s costo=$%.4f llamadas=%d" % (ok1, ok2, costo, c1 + c2))
        veredicto = ("OK en 1er intento" if ok1 else ("OK en 2do intento" if ok2 else "FALLA: " + cau_final[1]))
        expl.append("VEREDICTO: " + veredicto)
        log[2:2] = ["", "## Resumen explicado (que paso y por que)"] + expl + [""]
        causas.setdefault(cau_final[0] if not ok2 else ("ok_2do" if not ok1 else "ok_1ro"), []).append(name)
        with open(os.path.join(out, "TRAZA.md"), "a", encoding="utf-8") as _tz:
            _tz.write("\n### %s\n%s\n" % (name, "\n".join(expl)))
        if detalle:
            print()
            for _l in expl:
                print("   " + _l)
        open(os.path.join(out, "%s.md" % name), "w", encoding="utf-8").write("\n".join(log))
        print(("   => " if detalle else "") + "%s ($%.4f, %d llamadas) acumulado $%.3f" % ("OK en 1er intento" if ok1 else ("OK en 2do intento" if ok2 else "FALLA"), costo, c1 + c2, total), flush=True)
        json.dump(dict(modelo=model, resultados=res, costo_total=total), open(os.path.join(out, "resultados.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    n = len(res)
    p1n = sum(r["pass1"] for r in res)
    p2n = sum(r["pass2"] for r in res)
    L = ["# Benchmark estilo Aider Polyglot (solo Python) - SovNode - modo: %s" % modo, "",
         "Modelo: %s. Ejercicios corridos: %d de %d disponibles (orden aleatorio fijo, semilla %d)." % (model, n, len(ex), SEMILLA),
         "Protocolo ADAPTADO de Aider (no identico): tests ocultos, 2 intentos, el 2do con la salida de los tests.", ""]
    if n:
        L += ["| medida | valor |", "|---|---|",
              "| pass@1 (1er intento) | %d/%d = %.0f%% |" % (p1n, n, 100.0 * p1n / n),
              "| pass@2 (tras ver los errores) | %d/%d = %.0f%% |" % (p2n, n, 100.0 * p2n / n),
              ("| pass@%d (con %d rondas de correccion) | %d/%d = %.0f%% |" % (rondasR, rondasR, sum(r.get("pass_rondas", r["pass2"]) for r in res), n, 100.0 * sum(r.get("pass_rondas", r["pass2"]) for r in res) / n)) if rondasR > 2 else "| rondas | 2 (protocolo normal) |",
              "| retroalimentacion | %s |" % RETRO["modo"],
              "| reglas extra | %s |" % ("si" if REGLAS_ON else "no"),
              "| costo total | $%.4f |" % total,
              "| costo promedio por ejercicio | $%.4f |" % (total / n),
              "| costo por ejercicio resuelto (pass@2) | %s |" % ("$%.4f" % (total / p2n) if p2n else "n/a"),
              "| llamadas promedio por ejercicio | %.1f |" % (sum(r["llamadas"] for r in res) / n), ""]
    if techoK and n:
        tn = sum(r.get("techo_ok", False) for r in res)
        L += ["## TECHO del modelo solo (hasta %d intentos independientes por ejercicio)" % techoK, "",
              "Resueltos en algun intento: %d/%d = %.0f%%. Nunca resueltos en %d intentos: %s." % (
                  tn, n, 100.0 * tn / n, techoK, ", ".join(r["ejercicio"] for r in res if not r.get("techo_ok")) or "ninguno"),
              "Los intentos 1 y 2 son los normales (el 2 ve los tests); del 3 en adelante son muestras nuevas sin ver los tests. "
              "Es una COTA aproximada del techo: con mas intentos podria subir un poco.", ""]
    if modo == "carril":
        L += ["Caidas al camino completo (la revision local no pudo usar la respuesta): %d intentos." % fallbacks[0], ""]
    if modo != "completo":
        L += ["Modo %s: SIN herramientas; se manda el archivo completo y el modelo devuelve el archivo completo. "
              "Solo mide la mitad 'archivo chico o nuevo' del carril (no los bloques buscar/reemplazar de archivos grandes)." % modo, ""]
    if parado:
        L += ["Se detuvo antes de terminar: %s." % parado, ""]
    L += ["## Por ejercicio", "", "| ejercicio | 1er intento | 2do intento | llamadas | costo |", "|---|---|---|---|---|"]
    for r in res:
        L.append("| %s | %s | %s | %d | $%.4f |" % (r["ejercicio"], "OK" if r["pass1"] else "falla", "OK" if r["pass2"] else "FALLA", r["llamadas"], r["costo"]))
    _nombres = {"ok_1ro": "pasan al 1er intento", "ok_2do": "pasan al 2do intento (corrigio al ver los tests)",
                "logica": "error de logica (el codigo corre pero el resultado no coincide)",
                "no_importa": "el archivo no se puede importar / error de sintaxis o nombres",
                "excepcion": "el codigo se cae con una excepcion", "sin_cambio": "el modelo no edito el archivo",
                "herramienta_fallo": "la herramienta de edicion fallo", "cortado": "respuesta cortada por max_tokens",
                "timeout": "timeout / bucle infinito", "otro": "otra causa"}
    if causas:
        L += ["", "## Por que termino cada ejercicio (clasificacion automatica, heuristica)", "",
              "| causa | cantidad | ejercicios |", "|---|---|---|"]
        for k, v in sorted(causas.items(), key=lambda kv: -len(kv[1])):
            L.append("| %s | %d | %s |" % (_nombres.get(k, k), len(v), ", ".join(v)))
    fallos = [r for r in res if not r["pass2"]]
    if fallos:
        L += ["", "## Fallos: ultimo error de los tests", ""]
        for r in fallos:
            L += ["### " + r["ejercicio"], "```", r["ultimo_error"], "```", ""]
    L += ["", "Costos = tabla de precios de SovNode (precio promocional de gemini-3.6-flash hasta 2026-12-31), no factura. "
              "Una sola corrida: la variacion entre corridas puede ser de varios puntos."]
    open(os.path.join(out, "POLY_REPORTE.md"), "w", encoding="utf-8").write("\n".join(L))
    # 2-dic: POR QUE fallo cada ejercicio (FALLOS.md), sin llamar al modelo
    if n and sum(r.get("pass_rondas", r["pass2"]) for r in res) < n:
        try:
            import poly_fallos
            _rf, _pr = poly_fallos.generar(out, ex=ex)
            print("\nPOR QUE FALLARON (detalle en FALLOS.md):")
            for _c, _v in sorted(_pr.items(), key=lambda x: -len(x[1])):
                print("  %-15s %s" % (_c, ", ".join(_v)))
        except Exception as _e:
            print("(no se pudo generar FALLOS.md: %r)" % (_e,))
    if causas:
        print("\nPOR QUE TERMINO CADA EJERCICIO:")
        for k, v in sorted(causas.items(), key=lambda kv: -len(kv[1])):
            print("  %-60s %2d  %s" % (_nombres.get(k, k), len(v), ", ".join(v)))
    if parado:
        print("\nSE DETUVO ANTES DE TERMINAR: " + parado)
    print("\nListo: %d/%d en 1er intento, %d/%d tras el 2do. Costo $%.4f. Reporte: %s" % (p1n, n, p2n, n, total, os.path.join(out, "POLY_REPORTE.md")))
    if rondasR > 2:
        print("Con %d rondas: %d/%d. Retroalimentacion: %s." % (rondasR, sum(r.get("pass_rondas", r["pass2"]) for r in res), n, RETRO["modo"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
