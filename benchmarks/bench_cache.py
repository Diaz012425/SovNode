# -*- coding: utf-8 -*-
import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ)  # vive en benchmarks/ pero corre desde la raiz del proyecto
"""Mide si el cache explicito de Anthropic baja el costo de una conversacion LARGA (turno por turno).

Corre la misma conversacion de 15 turnos dos veces con Claude (solo nube):
  - "con":  SovNode como siempre (con cache_control).
  - "sin":  igual, pero se quita cache_control de lo que se envia a la API (cache apagado).
Cada corrida usa un prefijo unico (marca de corrida) para que el cache de otras corridas no contamine la medicion.

Uso (PowerShell, desde la carpeta del proyecto):
    python bench_cache.py                  # 15 turnos, con y sin cache (~ $0.1-0.4 en total)
    python bench_cache.py --turnos=10
    python bench_cache.py --tipo=preguntas # 30 preguntas cortas del mismo tipo (mide si hay tendencia en el costo)
    python bench_cache.py --pausa=330      # espera 330 s antes de cada turno (>5 min: el cache caduca) -- LENTO
La clave sale de ANTHROPIC_API_KEY o, si no esta, de benchmark.py (igual que regresion.py). Nunca se imprime.

Los costos son ESTIMADOS por SovNode (tokens x su tabla de precios), no la factura. Se muestran con dos multiplicadores
de lectura de cache: 0.05 (el que usa benchmark.py) y 0.10 (el que recuerdo de la documentacion; sin verificar).
"""
import json
import re
import os
import subprocess
import sys
import tempfile
import time
import uuid
import warnings

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import benchmark as B  # noqa: E402

TURNOS = [
    "explica en 3 frases que hace bench_game.py",
    "agrega un comentario en la primera linea del archivo que diga: version 1",
    "que comentario acabas de agregar y donde?",
    "cambia ese comentario a: version 2",
    "cual es el valor de LIMITE_PEDIDOS_POR_DIA?",
    "cambia LIMITE_PEDIDOS_POR_DIA a 8000",
    "que cambios llevamos hasta ahora en el archivo?",
    "agrega una funcion saludar() al final del archivo que devuelva 'hola'",
    "que funciones tiene el archivo que empiecen con la letra s?",
    "renombra saludar a saludo en todo el archivo",
    "cuanto vale RECARGO_NOCTURNO?",
    "cambia RECARGO_NOCTURNO a 0.2",
    "resume en una frase todo lo que hemos cambiado en esta conversacion",
    "hay algun error de sintaxis en el archivo ahora? responde si o no y por que",
    "dame una lista de los 3 cambios mas importantes que hicimos",
]
_CONSTS = ["LIMITE_PEDIDOS_POR_DIA", "RECARGO_NOCTURNO", "HORA_INICIO_NOCTURNA", "HORA_FIN_NOCTURNA",
           "CODIGO_CUPON_PREFIJO", "GRAVITY"]
_PLANTILLAS = ["cuanto vale {c} en bench_game.py?", "dime el valor de {c}", "en que linea esta definida {c}?",
               "para que crees que sirve {c}?", "{c} es un numero o un texto?"]
# 30 preguntas cortas del MISMO tipo (sin editar nada): asi el tipo de turno no se mezcla con la posicion
TURNOS_PREGUNTAS = [_PLANTILLAS[i // 6].format(c=_CONSTS[i % 6]) for i in range(30)]
TOPE_USD_POR_MODO = 0.60

# ---------------- ESCENARIO LARGO (10-dic, 9.197): turnos que obligan al bucle a varios pasos (varios archivos) ----------------
ARCHIVOS_LARGOS = {
    "precios.py": ('from bench_game import calcular_descuento, calcular_recargo_nocturno, RECARGO_NOCTURNO\n\n\n'
                   'def precio_final(cantidad, precio, hora):\n'
                   '    """Precio con descuento y recargo nocturno (recargo actual 0.175)."""\n'
                   '    base = precio * cantidad - calcular_descuento(cantidad, precio)\n'
                   '    return base + calcular_recargo_nocturno(base, hora)\n'),
    "reportes.py": ('from bench_game import calcular_descuento, validar_codigo_cupon\n\n\n'
                    'def linea_reporte(cantidad, precio, cupon):\n'
                    '    desc = calcular_descuento(cantidad, precio)\n'
                    '    ok = validar_codigo_cupon(cupon)\n'
                    '    return "%d x %.2f | descuento %.2f | cupon %s" % (cantidad, precio, desc, "ok" if ok else "no")\n'),
    "tienda.py": ('from bench_game import calcular_descuento, calcular_recargo_nocturno, validar_codigo_cupon\n\n\n'
                  'def cobrar(cantidad, precio, hora, cupon=""):\n'
                  '    total = precio * cantidad - calcular_descuento(cantidad, precio)\n'
                  '    if cupon and validar_codigo_cupon(cupon):\n'
                  '        total *= 0.9\n'
                  '    return total + calcular_recargo_nocturno(total, hora)\n'),
}


def _leer_ws(ws):
    out = {}
    for f in os.listdir(ws):
        if f.endswith(".py"):
            try:
                out[f] = open(os.path.join(ws, f), encoding="utf-8").read()
            except Exception:
                out[f] = ""
    return out


def _compila(ws):
    import py_compile
    for f in _leer_ws(ws):
        try:
            py_compile.compile(os.path.join(ws, f), doraise=True)
        except Exception:
            return False
    return True


def _ck_renombre(viejo, nuevo):
    def ck(ws):
        a = _leer_ws(ws)
        return (not any(viejo in t for t in a.values())) and all(nuevo in a.get(f, "") for f in ("bench_game.py", "precios.py", "reportes.py", "tienda.py")
                                                                if f != "precios.py" or "descuento" in nuevo) and _compila(ws)
    return ck


def _ck_revisado(ws):
    a = _leer_ws(ws)
    return all("# revisado" in "\n".join(a.get(f, "").splitlines()[:3]) for f in ("precios.py", "reportes.py", "tienda.py")) and _compila(ws)


def _ck_recargo(ws):
    a = _leer_ws(ws)
    return bool(re.search(r"^RECARGO_NOCTURNO\s*=\s*0\.2\b", a.get("bench_game.py", ""), re.M)) and not any("0.175" in t for t in a.values()) and _compila(ws)


def _ck_respuesta(ws):
    return None   # pregunta: no se comprueba el contenido (solo que haya respuesta, ver respuesta_vacia)


def _ck_bug(ws):
    """Estatico (no se ejecuta codigo escrito por el modelo): la funcion de descuento protege la cantidad 0 y existe la prueba."""
    a = _leer_ws(ws)
    m = re.search(r"def descuento_por_volumen\(.*?(?=\ndef |\Z)", a.get("bench_game.py", ""), re.S)
    cuerpo = m.group(0) if m else ""
    protege = bool(re.search(r"cantidad\s*(==|<=)\s*0|not\s+cantidad|cantidad\s*<\s*1", cuerpo))
    return protege and "test_descuento.py" in a and _compila(ws)


def _diag(ws, i):
    """Por que fallo la comprobacion del turno i (0..5): hechos cortos, sin ejecutar nada."""
    a = _leer_ws(ws)
    L = []
    if i in (0, 3):
        viejo, nuevo = (("calcular_descuento", "descuento_por_volumen") if i == 0 else ("validar_codigo_cupon", "cupon_valido"))
        L.append("aun con '%s': %s" % (viejo, [f for f, t in a.items() if viejo in t] or "ninguno"))
        L.append("sin '%s': %s" % (nuevo, [f for f in ("bench_game.py", "reportes.py", "tienda.py") if nuevo not in a.get(f, "")] or "ninguno"))
    elif i == 1:
        L.append("primera linea: %s" % {f: (a.get(f, "").splitlines() or [""])[0][:30] for f in ("precios.py", "reportes.py", "tienda.py")})
    elif i == 2:
        m = re.search(r"^RECARGO_NOCTURNO\s*=.*$", a.get("bench_game.py", ""), re.M)
        L.append("linea de la constante: %s" % (m.group(0) if m else "no esta"))
        L.append("archivos con 0.175: %s" % ([f for f, t in a.items() if "0.175" in t] or "ninguno"))
    elif i == 5:
        L.append("def descuento_por_volumen: %s" % ("def descuento_por_volumen(" in a.get("bench_game.py", "")))
        L.append("existe test_descuento.py: %s" % ("test_descuento.py" in a))
        m = re.search(r"def descuento_por_volumen\(.*?(?=\ndef |\Z)", a.get("bench_game.py", ""), re.S)
        L.append("protege cantidad 0: %s" % bool(m and re.search(r"cantidad\s*(==|<=)\s*0|not\s+cantidad|cantidad\s*<\s*1", m.group(0))))
    L.append("compila: %s" % _compila(ws))
    return " | ".join(L)


TURNOS_LARGOS = [
    ("renombra la funcion calcular_descuento a descuento_por_volumen en TODOS los archivos del proyecto (bench_game.py, precios.py, reportes.py y tienda.py)",
     _ck_renombre("calcular_descuento", "descuento_por_volumen")),
    ("agrega en la primera linea de precios.py, reportes.py y tienda.py un comentario que diga: # revisado", _ck_revisado),
    ("cambia RECARGO_NOCTURNO a 0.2 en bench_game.py y actualiza cualquier comentario que diga 0.175 en todo el proyecto", _ck_recargo),
    ("renombra validar_codigo_cupon a cupon_valido en todos los archivos del proyecto", _ck_renombre("validar_codigo_cupon", "cupon_valido")),
    ("lee tienda.py y reportes.py y dime que funciones de bench_game.py usa cada uno", _ck_respuesta),
    ("arregla el error de division entre cero de descuento_por_volumen cuando la cantidad es 0 y crea un archivo nuevo "
     "test_descuento.py con una prueba simple de ese caso", _ck_bug),
]


def _opt(nombre, defecto=None):
    for a in sys.argv[1:]:
        if a.startswith("--%s=" % nombre):
            return a.split("=", 1)[1]
    return defecto


def _quitar_cache(o):
    if isinstance(o, dict):
        o.pop("cache_control", None)
        for v in o.values():
            _quitar_cache(v)
    elif isinstance(o, list):
        for v in o:
            _quitar_cache(v)


def _instalar_parche(sin_cache, marca):
    """Parchea requests.Session.request (solo en ESTE proceso): marca unica al inicio del system y, en modo 'sin',
    quita cache_control del cuerpo. No toca el codigo de SovNode."""
    import requests
    orig = requests.Session.request

    def _req(self, method, url, **kw):
        if "api.anthropic.com" in str(url):
            body = kw.get("json")
            if isinstance(body, dict):
                tag = "[corrida %s]\n" % marca
                s = body.get("system")
                if isinstance(s, str):
                    body["system"] = tag + s
                elif isinstance(s, list) and s and isinstance(s[0], dict) and "text" in s[0]:
                    s[0]["text"] = tag + s[0]["text"]
                if sin_cache:
                    _quitar_cache(body)
        return orig(self, method, url, **kw)
    requests.Session.request = _req


def _costo(fila, pin, pout, mult_lectura):
    cr = fila.get("cache_read_tok", 0) or 0
    cc = fila.get("cache_creation_tok", 0) or 0
    out = (fila.get("visible_out_tok", 0) or 0) + (fila.get("thinking_tok", 0) or 0)
    return ((fila.get("in_tok", 0) or 0) * pin + cr * pin * mult_lectura + cc * pin * 1.25 + out * pout) / 1e6


def hijo(modo):
    sin = modo == "sin"
    if modo.startswith("bucle"):   # 10-dic (9.196): misma conversacion con cache, regla A apagada (viejo) o encendida (nuevo)
        os.environ["SOVNODE_CACHE_BUCLE"] = "0" if modo == "bucle_viejo" else "1"
        global TOPE_USD_POR_MODO
        TOPE_USD_POR_MODO = float(_opt("tope", "0.15"))
    lista = TURNOS_PREGUNTAS if _opt("tipo") == "preguntas" else TURNOS
    largo = _opt("escenario") == "largo"
    if largo:
        lista = [t for t, _ in TURNOS_LARGOS]
    n = int(_opt("turnos", len(lista)))
    pausa = float(_opt("pausa", 0))
    key = (os.environ.get("ANTHROPIC_API_KEY") or B.API_KEY or "").strip()
    if not key.startswith("sk-ant"):
        print("Falta una clave de Claude (ANTHROPIC_API_KEY, o la de benchmark.py).")
        return 2
    marca = uuid.uuid4().hex[:12]
    _instalar_parche(sin, marca)
    work = tempfile.mkdtemp(prefix="sovnode_cache_")
    call_log = os.path.join(work, "cloud_calls.jsonl")
    os.environ["SOVNODE_CALL_LOG"] = call_log
    os.environ["SOVNODE_COMPUERTA_LOG"] = os.path.join(work, "compuerta.jsonl")   # registro de la compuerta propio de esta corrida
    for sub in ("src", os.path.join("src", "core"), os.path.join("src", "tools")):
        sys.path.insert(0, os.path.join(ROOT, sub))
    os.chdir(work)
    warnings.filterwarnings("ignore")
    from orchestrator import Orchestrator
    from pipeline import EventType  # noqa: F401
    from wal import WriteAheadLog
    orch = Orchestrator(wal=WriteAheadLog())
    model = os.environ.get("SOVNODE_CLAUDE_MODEL", "claude-haiku-5-5")
    if modo.startswith("bucle"):
        model = "claude-haiku-5-5"   # la prueba del bucle va SIEMPRE con Haiku (pedido del usuario, 10-dic)
    orch.set_cloud_backend(True, api_key=key, model_id=model, provider=orch.CLOUD_PROVIDER_ANTHROPIC)
    orch.set_cloud_output_budget(int(B.PRESUPUESTO))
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
    txt = B.make_fixture()
    open(os.path.join(ws, "bench_game.py"), "w", encoding="utf-8").write(txt)
    if largo:
        for _f, _t in ARCHIVOS_LARGOS.items():
            open(os.path.join(ws, _f), "w", encoding="utf-8").write(_t)
    try:
        orch.index_document_for_rag("bench_game.py", txt)
    except Exception:
        pass
    try:
        orch.clear_conversation_memory()
    except Exception:
        pass
    pin, pout = B._price_table(orch, model)
    if pin is None:
        print("No hay precio para el modelo %s en la tabla de SovNode." % model)
        return 2
    filas, total05, error = [], 0.0, None
    for i, pedido in enumerate(lista[:n], 1):
        if pausa and i > 1:
            print("  (esperando %.0f s antes del turno %d...)" % (pausa, i), flush=True)
            time.sleep(pausa)
        n0 = B._n_lines(call_log)
        t0 = time.time()
        resp = []
        try:
            for ev in B._quiet(orch.run_turn(pedido, web_search_fn=lambda q, l, cb=None: {})):
                if ev.type.name == "TOKEN":
                    p = ev.payload
                    resp.append(p[0] if isinstance(p, (tuple, list)) and p else str(p))
        except Exception as e:
            error = "turno %d: %r" % (i, e)
            break
        rows = B._read_rows(call_log, n0)
        f = dict(turno=i, llamadas=len(rows), seg=round(time.time() - t0, 1),
                 nuevos=sum(r.get("in_tok", 0) or 0 for r in rows),
                 leidos=sum(r.get("cache_read_tok", 0) or 0 for r in rows),
                 escritos=sum(r.get("cache_creation_tok", 0) or 0 for r in rows),
                 salida=sum((r.get("visible_out_tok", 0) or 0) + (r.get("thinking_tok", 0) or 0) for r in rows),
                 costo05=sum(_costo(r, pin, pout, 0.05) for r in rows),
                 costo10=sum(_costo(r, pin, pout, 0.10) for r in rows),
                 respuesta_vacia=not "".join(resp).strip(), pedido=pedido,
                 detalle=[{"etq": r.get("label"), "nuevos": r.get("in_tok", 0) or 0, "escritos": r.get("cache_creation_tok", 0) or 0,
                           "leidos": r.get("cache_read_tok", 0) or 0, "salida": r.get("visible_out_tok", 0) or 0} for r in rows])
        if largo:
            try:
                f["ok"] = TURNOS_LARGOS[i - 1][1](ws)
            except Exception:
                f["ok"] = False
            if f["ok"] is False:
                try:
                    f["diag"] = _diag(ws, i - 1)
                    print("      NO PASO la comprobacion del turno %d: %s" % (i, f["diag"]), flush=True)
                except Exception:
                    pass
        filas.append(f)
        total05 += f["costo05"]
        print("  %s turno %2d: %d llamadas | nuevos %6d | leidos caché %6d | escritos caché %6d | salida %5d | $%.4f"
              % (modo, i, f["llamadas"], f["nuevos"], f["leidos"], f["escritos"], f["salida"], f["costo05"]), flush=True)
        if total05 > TOPE_USD_POR_MODO:
            error = "se paso del tope de $%.2f en el modo %s" % (TOPE_USD_POR_MODO, modo)
            break
    cortes_c = 0
    try:
        with open(os.path.join(work, "compuerta.jsonl"), encoding="utf-8") as _fh:
            cortes_c = sum(1 for _l in _fh if '"bucle_cortes"' in _l)
    except Exception:
        pass
    out = dict(modo=modo, modelo=model, marca=marca, pausa=pausa, filas=filas, error=error, escenario=_opt("escenario") or "normal",
               rep=_opt("rep") or "1", cortes_c=cortes_c)
    ruta = os.path.join(B.OUT, "cache_%s_r%s_%s.json" % (modo, _opt("rep") or "1", time.strftime("%Y%m%d_%H%M%S")))
    os.makedirs(B.OUT, exist_ok=True)
    json.dump(out, open(ruta, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("  detalle: %s" % ruta, flush=True)
    return 0


def _media(xs):
    return sum(xs) / len(xs) if xs else 0.0


def _pendiente(ys):
    """Pendiente de la recta de minimos cuadrados (cambio por turno)."""
    n = len(ys)
    if n < 3:
        return 0.0
    mx, my = (n - 1) / 2.0, sum(ys) / n
    den = sum((i - mx) ** 2 for i in range(n))
    return sum((i - mx) * (y - my) for i, y in enumerate(ys)) / den if den else 0.0


P_HAIKU = (0.10, 0.125, 0.01)   # USD/M: entrada nueva, escritura de cache (1.25x, supuesto), lectura de cache (0.10x)


def metricas_bucle(d):
    """Solo los pasos del bucle (ToolCall-P*), que es lo unico que toca la regla A."""
    pasos = [r for x in d["filas"] for r in x.get("detalle", []) if str(r.get("etq") or "").startswith("ToolCall-P")]
    nu, es, le = (sum(r[k] for r in pasos) for k in ("nuevos", "escritos", "leidos"))
    cin = (nu * P_HAIKU[0] + es * P_HAIKU[1] + le * P_HAIKU[2]) / 1e6
    oks = [x.get("ok") for x in d["filas"] if x.get("ok") is not None]
    return {"pasos": len(pasos), "nuevos": nu, "escritos": es, "leidos": le, "entrada_usd": cin,
            "entrada_por_paso": cin / len(pasos) if pasos else 0.0, "costo_total": sum(x["costo10"] for x in d["filas"]),
            "bien": sum(1 for o in oks if o), "comprobados": len(oks), "cortes_c": d.get("cortes_c", 0), "error": d.get("error")}


def main_repes(pas):
    """Corridas alternadas (viejo, nuevo, nuevo, viejo, ...) con tope TOTAL; al final, promedio por modo solo del bucle."""
    repes = int(_opt("repes", "2"))
    tope_total = float(_opt("tope-total", "0.30"))
    gastado, corr = 0.0, {"bucle_viejo": [], "bucle_nuevo": []}
    orden = []
    for r in range(1, repes + 1):
        orden += [("bucle_viejo", r), ("bucle_nuevo", r)] if r % 2 else [("bucle_nuevo", r), ("bucle_viejo", r)]
    for modo, r in orden:
        if gastado >= tope_total:
            print("Se alcanzo el tope total de $%.2f; no se corren mas modos." % tope_total)
            break
        print("\n=== %s (repeticion %d) | gastado hasta ahora ~$%.4f de $%.2f ===" % (modo, r, gastado, tope_total), flush=True)
        resto = tope_total - gastado   # cada corrida se corta sola si pasa lo que queda del tope total (y nunca mas de $0.15)
        args = [a for a in pas if not a.startswith(("--rep=", "--tope="))] + ["--rep=%d" % r, "--tope=%.3f" % min(0.15, resto)]
        rc = subprocess.run([sys.executable, os.path.abspath(__file__), "--hijo=" + modo] + args).returncode
        arch = sorted(f for f in os.listdir(B.OUT) if f.startswith("cache_%s_r%d_" % (modo, r)))
        if rc or not arch:
            print("El modo %s termino con error (codigo %s); se para aqui." % (modo, rc))
            break
        d = json.load(open(os.path.join(B.OUT, arch[-1]), encoding="utf-8"))
        corr[modo].append(d)
        gastado += sum(x["costo10"] for x in d["filas"])
    print(resumen_repes(corr, gastado))
    return 0


def resumen_repes(corr, gastado):
    L = ["", "===== PRUEBA DEL BUCLE (Haiku): solo los pasos ToolCall-P*, que es lo que toca la regla A ====="]
    L.append("corrida        | pasos | escritos | leidos  | nuevos  | entrada $ | $/paso   | costo total | bien/comprobados | cortes C")
    prom = {}
    for modo, lista in corr.items():
        for i, d in enumerate(lista, 1):
            m = metricas_bucle(d)
            L.append("%-11s r%d | %5d | %8d | %7d | %7d | $%.4f   | $%.5f | $%.4f     | %d/%d              | %d%s"
                     % (modo[6:], i, m["pasos"], m["escritos"], m["leidos"], m["nuevos"], m["entrada_usd"], m["entrada_por_paso"],
                        m["costo_total"], m["bien"], m["comprobados"], m["cortes_c"], ("  AVISO: " + m["error"]) if m["error"] else ""))
        ms = [metricas_bucle(d) for d in lista]
        if ms:
            prom[modo] = {k: sum(x[k] for x in ms) / len(ms) for k in ("pasos", "escritos", "leidos", "entrada_usd", "entrada_por_paso", "costo_total", "bien")}
    L.append("")
    for modo, p in prom.items():
        L.append("PROMEDIO %-6s pasos %.1f | escritos %.0f | leidos %.0f | entrada del bucle $%.4f | $%.5f por paso | costo total $%.4f | bien %.1f"
                 % (modo[6:], p["pasos"], p["escritos"], p["leidos"], p["entrada_usd"], p["entrada_por_paso"], p["costo_total"], p["bien"]))
    if len(prom) == 2 and prom["bucle_viejo"]["entrada_por_paso"]:
        v, n = prom["bucle_viejo"], prom["bucle_nuevo"]
        L.append("Regla A: entrada por paso del bucle %+.0f%% | escritos %+.0f%% | leidos %+.0f%% | trabajos bien %.1f -> %.1f"
                 % (100 * (n["entrada_por_paso"] / v["entrada_por_paso"] - 1), 100 * (n["escritos"] / v["escritos"] - 1) if v["escritos"] else 0,
                    100 * (n["leidos"] / v["leidos"] - 1) if v["leidos"] else 0, v["bien"], n["bien"]))
    L.append("Gasto estimado de toda la prueba: $%.4f (tabla de precios; la factura real puede diferir)." % gastado)
    L.append("Lectura: la regla A sirve si baja 'escritos' y la entrada por paso SIN bajar 'leidos' ni los trabajos bien hechos.")
    L.append("Pocas corridas: si la diferencia es chica frente a la variacion entre repeticiones, NO es concluyente.")
    return "\n".join(L)


def resumen_bucle(viejo, nuevo):
    """Regla A del bucle (9.196): costo con lectura de cache de Haiku a 0.10x. Una corrida por modo; los turnos pueden diferir."""
    L = ["", "===== REGLA A DEL BUCLE: viejo (escribe el historial en cache) vs nuevo (no lo escribe sin prefijo) ====="]
    for nom, d in (("viejo", viejo), ("nuevo", nuevo)):
        f = d["filas"]
        L.append("%-6s turnos %2d | llamadas %3d | escritos cache %7d | leidos cache %7d | nuevos %7d | salida %6d | costo $%.4f%s"
                 % (nom, len(f), sum(x["llamadas"] for x in f), sum(x["escritos"] for x in f), sum(x["leidos"] for x in f),
                    sum(x["nuevos"] for x in f), sum(x["salida"] for x in f), sum(x["costo10"] for x in f),
                    ("  AVISO: " + d["error"]) if d.get("error") else ""))
    L.append("")
    L.append("Por tipo de llamada (la regla A solo toca los pasos ToolCall-P*):")
    for nom, d in (("viejo", viejo), ("nuevo", nuevo)):
        tipos = {}
        for x in d["filas"]:
            for r in x.get("detalle", []):
                k = "bucle (ToolCall-P*)" if str(r.get("etq") or "").startswith("ToolCall-P") else str(r.get("etq") or "?")
                t = tipos.setdefault(k, [0, 0, 0])
                t[0] += 1; t[1] += r["escritos"]; t[2] += r["leidos"]
        for k, (n, e, l) in sorted(tipos.items(), key=lambda kv: -kv[1][1]):
            L.append("  %-6s %-22s %3d llamadas | escritos %7d | leidos %7d" % (nom, k, n, e, l))
        if not tipos:
            L.append("  %-6s (esta corrida no guardo el detalle por llamada)" % nom)
    cv, cn = sum(x["costo10"] for x in viejo["filas"]), sum(x["costo10"] for x in nuevo["filas"])
    if cv:
        L.append("nuevo/viejo: %.0f%% del costo (%+.0f%%)" % (100 * cn / cv, 100 * (cn / cv - 1)))
    L.append("Ojo: una corrida por modo; el modelo puede usar distinto numero de pasos en cada una, eso tambien mueve el costo.")
    L.append("Para aislar la regla, mira 'escritos cache' (debe bajar) y 'leidos cache' (no deberia bajar).")
    return "\n".join(L)


def resumen(con, sin):
    """Texto comparativo (se prueba offline con datos falsos)."""
    L = []
    fc, fs = con["filas"], sin["filas"]
    n = min(len(fc), len(fs))
    L.append("")
    L.append("===== COSTO POR TURNO (estimado por SovNode, no es la factura) =====")
    L.append("turno | CON caché (0.05) | CON caché (0.10) | SIN caché | leídos caché CON | escritos caché CON")
    for i in range(n):
        a, b = fc[i], fs[i]
        L.append("%5d | $%.4f          | $%.4f          | $%.4f    | %8d         | %8d"
                 % (a["turno"], a["costo05"], a["costo10"], b["costo05"], a["leidos"], a["escritos"]))
    tc05, tc10, ts = (sum(x["costo05"] for x in fc[:n]), sum(x["costo10"] for x in fc[:n]), sum(x["costo05"] for x in fs[:n]))
    L.append("")
    L.append("TOTAL %d turnos: CON caché $%.4f (mult 0.05) / $%.4f (mult 0.10)  |  SIN caché $%.4f" % (n, tc05, tc10, ts))
    if ts > 0:
        L.append("CON/SIN: %.0f%% (mult 0.05) y %.0f%% (mult 0.10) -> ahorro %.0f%% y %.0f%%"
                 % (100 * tc05 / ts, 100 * tc10 / ts, 100 * (1 - tc05 / ts), 100 * (1 - tc10 / ts)))
    k = min(5, n // 2)
    if k >= 2:
        L.append("")
        L.append("¿CRECE EL COSTO CON LA CONVERSACIÓN? (promedio por turno: primeros %d vs últimos %d)" % (k, k))
        for nombre, filas, campo in (("CON caché (0.05)", fc, "costo05"), ("CON caché (0.10)", fc, "costo10"), ("SIN caché", fs, "costo05")):
            p, u = _media([x[campo] for x in filas[:k]]), _media([x[campo] for x in filas[n - k:n]])
            L.append("  %-17s primeros $%.4f -> últimos $%.4f  (%+.0f%%)" % (nombre, p, u, 100 * (u / p - 1) if p else 0))
    if n >= 20:
        L.append("")
        L.append("TENDENCIA (sin los 2 primeros turnos, que calientan el caché; turnos 3-12 vs los últimos 10):")
        for nombre, filas, campo in (("CON caché (0.05)", fc, "costo05"), ("CON caché (0.10)", fc, "costo10"), ("SIN caché", fs, "costo05")):
            xs = [x[campo] for x in filas[2:n]]
            pen = _pendiente(xs)
            a, b = _media([x[campo] for x in filas[2:12]]), _media([x[campo] for x in filas[n - 10:n]])
            L.append("  %-17s turnos 3-12 $%.5f -> últimos 10 $%.5f (%+.0f%%) | pendiente %+.6f $/turno"
                     % (nombre, a, b, 100 * (b / a - 1) if a else 0, pen))
        for nombre, filas in (("CON caché", fc), ("SIN caché", fs)):
            tot = lambda x: x["nuevos"] + x["leidos"] + x["escritos"]
            a, b = _media([tot(x) for x in filas[2:12]]), _media([tot(x) for x in filas[n - 10:n]])
            L.append("  entrada total por turno (%s): turnos 3-12 %.0f -> últimos 10 %.0f tokens (%+.0f%%)"
                     % (nombre, a, b, 100 * (b / a - 1) if a else 0))
        sin_llamadas = [x["turno"] for x in fc[:n] + fs[:n] if x["llamadas"] == 0]
        if sin_llamadas:
            L.append("  AVISO: turnos con 0 llamadas a la API (respondidos sin modelo, p. ej. por caché semántico): %s" % sin_llamadas)
        L.append("  Lectura: si la pendiente es ~0 y el cambio pequeño frente a la variación entre turnos, NO hay tendencia.")
    L.append("")
    L.append("Comprobaciones del experimento:")
    L.append("  SIN caché, tokens leídos/escritos de caché: %d / %d (deben ser 0/0 para que el apagado valga)"
             % (sum(x["leidos"] for x in fs), sum(x["escritos"] for x in fs)))
    if fc:
        L.append("  CON caché, turno 1: leídos %d, escritos %d (la marca única evita leer el caché de otras corridas)"
                 % (fc[0]["leidos"], fc[0]["escritos"]))
    for nom, d in (("CON", con), ("SIN", sin)):
        if d.get("error"):
            L.append("  AVISO %s: %s" % (nom, d["error"]))
        vac = sum(1 for x in d["filas"] if x["respuesta_vacia"])
        if vac:
            L.append("  AVISO %s: %d turno(s) con respuesta vacía" % (nom, vac))
    if len(fc) != len(fs):
        L.append("  AVISO: distinto número de turnos (%d con, %d sin); se comparan los primeros %d." % (len(fc), len(fs), n))
    L.append("  No se evalúa si cada respuesta fue correcta, solo el costo. Es una corrida por modo.")
    return "\n".join(L)


def main():
    h = _opt("hijo")
    if h:
        return hijo(h)
    pas = [a for a in sys.argv[1:] if not a.startswith("--hijo")]
    res = {}
    bucle = _opt("comparar") == "bucle"
    if bucle and _opt("repes"):
        return main_repes(pas)
    for modo in (("bucle_viejo", "bucle_nuevo") if bucle else ("con", "sin")):
        print("\n=== Modo %s caché ===" % modo.upper(), flush=True)
        r = subprocess.run([sys.executable, os.path.abspath(__file__), "--hijo=" + modo] + pas)
        if r.returncode:
            print("El modo %s terminó con error (código %d); no se puede comparar." % (modo, r.returncode))
            return r.returncode
        carp = B.OUT
        arch = sorted(f for f in os.listdir(carp) if f.startswith("cache_%s_" % modo))
        res[modo] = json.load(open(os.path.join(carp, arch[-1]), encoding="utf-8"))
    if bucle:
        print(resumen_bucle(res["bucle_viejo"], res["bucle_nuevo"]))
        return 0
    print(resumen(res["con"], res["sin"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
