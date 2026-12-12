# -*- coding: utf-8 -*-
import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ)  # vive en benchmarks/ pero corre desde la raiz del proyecto
"""
swebench_mini.py -- SovNode contra SWE-bench Verified Mini (50 fallos reales de proyectos grandes).  (12-dic-2026)

Es el MISMO cerebro de SovNode que usa la ventana (Orchestrator.run_turn_small: clasificador, bucle de herramientas,
cache, prompts), llamado desde un script: cada tarea recibe exactamente el mismo pedido y se guarda el parche que entrega.

  1) PREPARAR (gratis; baja la lista de 50 tareas):
        python benchmarks/swebench_mini.py preparar
     Guarda swebench_out/tareas.json (si no hay internet hacia Hugging Face, descarga a mano y usa --archivo ruta.json).

  2) GENERAR (usa TU clave de Claude; cada tarea es una conversacion nueva de SovNode con Haiku 5.5):
        python benchmarks/swebench_mini.py generar --solo 3 --tope-tarea 0.25      # piloto: 3 tareas
        python benchmarks/swebench_mini.py generar --tope-tarea 0.25 --tope-total 8  # las 50 (sigue donde quedo)
     Por cada tarea: baja el repositorio en el commit exacto (solo ese commit, sin historial), lo pone como carpeta de
     trabajo de SovNode, le pasa el reporte del fallo y guarda el parche (git diff). Resultado:
        swebench_out/predicciones.jsonl  (formato oficial de SWE-bench)   y   swebench_out/tareas/<id>/ (registro y costo)
     Si una tarea pasa de --tope-tarea, se detiene esa tarea (se guarda lo que haya hecho) y sigue con la siguiente.

  3) ESTADO (gratis): python benchmarks/swebench_mini.py estado      -> cuantas tareas hechas, con parche, costo total

  4) CORREGIR: lo hace la herramienta oficial de SWE-bench con Docker (se corre aparte, ver el final del estado).

NOTA HONESTA: no es el agente que usan las tablas publicas (SWE-agent, HAL); es SovNode. El resultado se reporta como
"SovNode + Claude Haiku 5.5" y con esa aclaracion.
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile, time, urllib.request, urllib.parse

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(AQUI, "swebench_out")
TAREAS = os.path.join(OUT, "tareas.json")
PRED = os.path.join(OUT, "predicciones.jsonl")
REPOS = os.path.join(OUT, "repos")
MODELO = "claude-haiku-5-5"
NOMBRE = "SovNode+claude-haiku-5-5"
DATASET = "MariusHobbhahn/swe-bench-verified-mini"

PEDIDO = (
    "Arregla este problema del repositorio {repo}. El repositorio completo esta en la carpeta de trabajo, en el commit exacto del reporte.\n"
    "Como hacerlo: 1) busca el codigo relacionado con el problema usando `git grep -n \"texto\"` (no listes todo el proyecto: es enorme); "
    "2) lee los archivos que importan antes de cambiar nada; 3) haz el cambio MINIMO en el codigo fuente para que el problema quede resuelto "
    "(no modifiques las pruebas existentes, no crees archivos de prueba ni documentacion); 4) termina con un resumen corto de lo que cambiaste.\n\n"
    "REPORTE DEL PROBLEMA (en ingles, tal como lo escribio quien lo reporto):\n{problema}"
)


# ------------------------------------------------------------------ utilidades
def git(args, cwd, check=True, timeout=600):
    r = subprocess.run(["git"] + args, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
    if check and r.returncode != 0:
        raise RuntimeError("git %s: %s" % (" ".join(args), (r.stderr or r.stdout).strip()[:400]))
    return r.stdout


def leer_tareas():
    if not os.path.exists(TAREAS):
        sys.exit("Falta swebench_out/tareas.json. Corre primero: python benchmarks/swebench_mini.py preparar")
    with open(TAREAS, encoding="utf-8") as fh:
        return json.load(fh)


def predicciones():
    hechas = {}
    if os.path.exists(PRED):
        with open(PRED, encoding="utf-8") as fh:
            for l in fh:
                l = l.strip()
                if l:
                    d = json.loads(l)
                    hechas[d["instance_id"]] = d
    return hechas


def costo_filas(filas, precios):
    """Costo de las llamadas registradas por SovNode (cloud_calls). Una llamada con mas de 100 mil tokens de entrada se cuenta
    a precio x5 (estimacion conservadora del recargo de contexto largo de Haiku 5.5)."""
    total, largas = 0.0, 0
    for r in filas:
        pin, pout = precios.get(r.get("model") or MODELO, precios.get(MODELO, (0.10, 0.50)))
        nuevos, leidos, escritos = r.get("in_tok", 0) or 0, r.get("cache_read_tok", 0) or 0, r.get("cache_creation_tok", 0) or 0
        salida = (r.get("visible_out_tok", 0) or 0) + (r.get("thinking_tok", 0) or 0)
        mult = 5.0 if nuevos + leidos + escritos > 100_000 else 1.0
        largas += mult > 1
        total += mult * (nuevos * pin + leidos * pin * 0.10 + escritos * pin * 1.25 + salida * pout) / 1e6
    return total, largas


def leer_filas(ruta, desde=0):
    filas = []
    try:
        with open(ruta, encoding="utf-8") as fh:
            for i, l in enumerate(fh):
                if i >= desde and l.strip():
                    try:
                        filas.append(json.loads(l))
                    except Exception:
                        pass
    except FileNotFoundError:
        pass
    return filas


# ------------------------------------------------------------------ 1) preparar
def preparar(args):
    os.makedirs(OUT, exist_ok=True)
    if args.archivo:
        with open(args.archivo, encoding="utf-8") as fh:
            datos = json.load(fh)
        filas = datos if isinstance(datos, list) else [r.get("row", r) for r in datos.get("rows", [])]
    else:
        url = ("https://datasets-server.huggingface.co/rows?dataset=%s&config=default&split=test&offset=0&length=100"
               % urllib.parse.quote(DATASET, safe=""))
        print("Bajando la lista de tareas de Hugging Face...")
        with urllib.request.urlopen(url, timeout=60) as r:
            filas = [x["row"] for x in json.load(r)["rows"]]
    for f in filas:
        for k in ("FAIL_TO_PASS", "PASS_TO_PASS"):
            if isinstance(f.get(k), str):
                try:
                    f[k] = json.loads(f[k])
                except Exception:
                    pass
    with open(TAREAS, "w", encoding="utf-8") as fh:
        json.dump(filas, fh, ensure_ascii=False, indent=1)
    por_repo = {}
    for f in filas:
        por_repo[f["repo"]] = por_repo.get(f["repo"], 0) + 1
    print("Listo: %d tareas -> %s" % (len(filas), TAREAS))
    for r, n in sorted(por_repo.items(), key=lambda x: -x[1]):
        print("   %-28s %d" % (r, n))


# ------------------------------------------------------------------ diagnostico: DONDE del turno se choco
# Cada hallazgo dice: que paso, en que ETAPA del turno de SovNode, y DONDE mirar en el codigo.
# (los numeros de linea son de 12-dic-2026; si el archivo cambio, buscar por el nombre de la funcion)
PUNTOS = {
    "EXCEPCION": ("turno entero (run_turn_small)", "ver 'ultimo punto' del detalle; el traceback completo queda en traceback.txt"),
    "EDIT_IDENTICA_ACEPTADA": ("herramienta edit_file", "src/tools/tools.py edit_file_safely: aceptaba old_str == new_str y decia 'editado exitosamente' (YA arreglado el 12-dic; si sale de nuevo, el arreglo no esta)"),
    "EDIT_IDENTICA_RECHAZADA": ("herramienta edit_file", "el arreglo funciono (edit_file lo rechazo); mirar si el modelo despues SI leyo y edito, o se rindio: bucle de herramientas en src/core/orchestrator.py ~5600-6110"),
    "ESCRIBIO_SIN_LEER": ("camino del turno (LeanSingle / bucle de herramientas)", "el modelo pidio editar antes de usar read_file/git_grep: prompt del camino LeanSingle (src/core/orchestrator.py ~5619) o la regla que exige leer antes de editar"),
    "REESCRIBIO_ARCHIVO_AJENO": ("carril de edicion (EditLane / EditPatch)", "src/core/orchestrator.py _edit_lane (~18812): eligio el archivo (objetivo_edicion) y lo reescribio ENTERO con write_file sin leerlo; el archivo correcto era otro"),
    "EDIT_NO_COINCIDE": ("herramienta edit_file", "el old_str escrito de memoria no existe en el archivo (src/tools/tools.py edit_file_safely devuelve 'no se encontro'): falta leer antes o copiar el texto exacto"),
    "HERRAMIENTAS_PERDIDAS": ("ejecucion de herramientas del modelo", "src/core/orchestrator.py: si el modelo pide 2 herramientas y alguna escribe/ejecuta, SovNode corre solo la primera y pierde las demas (busca 'NO es de solo lectura' / FileSalvage ~16600)"),
    "CIRCUIT_BREAKER": ("filtro de respuesta slow_path", "src/core/orchestrator.py ~10348 (eco de schema / etiqueta interna): descarto la respuesta y devolvio el mensaje generico 'Perdon, me perdi'"),
    "DESVIO_A_FORMULAS": ("camino FileSalvage / modulo de formulas", "src/core/orchestrator.py ~15371: el pedido de codigo cayo en el sintetizador de formulas y devolvio 'Formula nueva verificada' sin tocar el repositorio"),
    "RUTA_FORMULAS": ("router de intencion (antes de elegir camino)", "src/core/router.py ~782: un reporte de codigo en ingles con un verbo (create/find/generate) + 'new/never' + 'relation/law/formula' se etiqueto FORMULA_DISCOVERY y el turno se fue al motor de formulas (src/core/orchestrator.py ~15241) en vez de al carril de codigo. Tambien le pasaria a un usuario que pida 'crear una nueva relacion' en un modelo"),
    "RUTA_INEXISTENTE": ("herramienta read_file / edit_file (ruta)", "el modelo pidio un archivo que no existe (p. ej. una URL de GitHub copiada del reporte). Desde el 12-dic src/tools/tools.py validate_path convierte '<dueno>/<repo>/blob/<rama>/<ruta>' en la ruta real; si sale de nuevo, ver que forma tenia la ruta"),
    "NUNCA_LEYO_CONTENIDO": ("bucle de herramientas (antes de editar)", "no hubo ningun read_file con contenido: solo listo carpetas o busco. Mirar el aviso [YA LEISTE SUFICIENTE] (src/core/orchestrator.py, busca _lecturas_con_contenido) y si el modelo encontro el archivo"),
    "EXPLICO_SIN_APLICAR": ("cierre del turno", "leyo el archivo y termino con una explicacion SIN intentar editar: el bucle acepto texto como respuesta final (src/core/orchestrator.py, bloque [FILE ACTION REQUIRED] ~6540-6610)"),
    "HERRAMIENTAS_AJENAS": ("bucle de herramientas (pasadas gastadas)", "el modelo llamo system_telemetry / web_search en un pedido de codigo. Desde el 12-dic no gastan pasada de accion (max 2) y su resultado le recuerda usar git_grep/read_file (src/core/orchestrator.py, busca _pasadas_ajenas)"),
    "HERRAMIENTAS_DESCARTADAS": ("ejecucion de herramientas del modelo", "pidio lectura + otra herramienta juntas: se ejecutaron primero las lecturas y el modelo fue avisado de lo que no se ejecuto (src/core/orchestrator.py _ordenar_herramientas)"),
    "TOPE_DE_PASOS": ("bucle de herramientas", "MAX_AUTONOMOUS_TOOL_PASSES (src/core/orchestrator.py ~6004): llego a la ultima pasada permitida sin terminar"),
    "TOPE_DE_COSTO": ("limite del benchmark", "la tarea paso --tope-tarea y se detuvo; no es falla de SovNode"),
    "SIN_HERRAMIENTAS": ("clasificador / ruta del turno", "el modelo respondio solo con texto, sin leer ni editar nada; mirar la ruta (ROUTE_DECIDED) y la etiqueta [MEDIDA] de eventos.txt"),
    "ARCHIVO_DISTINTO_AL_OFICIAL": ("eleccion del archivo a cambiar", "el parche toca archivos que la solucion oficial no toca (busqueda del archivo correcto: git_grep / objetivo_edicion)"),
    "FALTAN_ARCHIVOS_OFICIALES": ("alcance del cambio", "la solucion oficial cambia mas archivos que SovNode (el carril de edicion edita UN solo archivo)"),
    "PARCHE_SIN_CAMBIO_REAL": ("escritura de archivos", "el archivo cambio solo en finales de linea o espacios; no hay cambio de codigo"),
    "ADMITE_NO_RESUELTO": ("respuesta final", "la propia respuesta de SovNode dice que no resolvio el problema"),
    "EDICIONES_SIN_RESULTADO": ("herramienta edit_file", "hubo intentos de edicion pero el repositorio quedo igual"),
}
_GRAVES = {"EDIT_IDENTICA_ACEPTADA", "REESCRIBIO_ARCHIVO_AJENO", "EXCEPCION", "DESVIO_A_FORMULAS", "RUTA_FORMULAS"}
_AVISOS = {"HERRAMIENTAS_DESCARTADAS", "EDIT_IDENTICA_RECHAZADA", "TOPE_DE_COSTO", "FALTAN_ARCHIVOS_OFICIALES", "ADMITE_NO_RESUELTO"}
_INICIO_EV = re.compile(r"^(LOG|STATUS|INTENT|TOOL_CALL_START|TOOL_CALL_RESULT|ERROR|ROUTE_DECIDED) ")


def _archivos_de_parche(p):
    return sorted(set(re.findall(r"(?m)^diff --git a/(\S+)", p or "")))


def cambios_reales(parche):
    """Lineas de codigo que de verdad cambian (ignora que el archivo entero aparezca cambiado por finales de linea)."""
    import difflib
    total = 0
    for parte in re.split(r"(?m)^diff --git ", parche or "")[1:]:
        lin = parte.split("\n")
        m = [l[1:].rstrip("\r") for l in lin if l.startswith("-") and not l.startswith("---")]
        a = [l[1:].rstrip("\r") for l in lin if l.startswith("+") and not l.startswith("+++")]
        total += sum(1 for l in difflib.unified_diff(m, a, lineterm="", n=0) if l[:1] in "+-" and l[:3] not in ("+++", "---"))
    return total


def _leer_eventos(txt):
    recs = []
    for linea in (txt or "").split("\n"):
        m = _INICIO_EV.match(linea)
        if m:
            recs.append([m.group(1), linea[m.end():]])
        elif recs:
            recs[-1][1] += "\n" + linea
    return recs


def _parametros(texto):
    """Del texto de un TOOL_CALL_START saca (herramienta, parametros). Si el texto esta cortado, rescata lo que se pueda."""
    import ast
    m = re.match(r"(\{.*\}) \{", texto, re.S)
    try:
        d = ast.literal_eval(m.group(1)) if m else None
        if isinstance(d, dict):
            return d.get("tool", "?"), (d.get("parameters") or {})
    except Exception:
        pass
    t = re.search(r"'tool': '(\w+)'", texto)
    p = {}
    for k in ("path", "old_str", "new_str"):
        v = re.search(r"'%s': '((?:[^'\\]|\\.)*)'" % k, texto)
        if v:
            p[k] = v.group(1)
    return (t.group(1) if t else "?"), p


def _es_lectura(t):
    return t.startswith(("read_", "list_", "git_", "grep", "search", "find")) or t in ("system_telemetry",)


def _es_escritura(t):
    return t in ("edit_file", "write_file") or t.startswith(("edit_", "write_", "apply_", "delete_"))


def diagnosticar(res, eventos_txt, respuesta, parche, traza, oficial):
    """Devuelve (lista de hallazgos, resumen de la ruta). Cada hallazgo: codigo, gravedad, etapa, donde, detalle."""
    H = []

    def hallazgo(cod, detalle):
        etapa, donde = PUNTOS[cod]
        H.append({"codigo": cod, "gravedad": "GRAVE" if cod in _GRAVES else ("AVISO" if cod in _AVISOS else "FALLA"),
                  "etapa": etapa, "donde": donde, "detalle": detalle})

    recs = _leer_eventos(eventos_txt)
    gold = _archivos_de_parche(oficial)
    mios = _archivos_de_parche(parche)
    real = cambios_reales(parche)
    rutas = []
    for tipo, txt in recs:
        if tipo == "LOG" and txt.startswith("[MEDIDA]"):
            m = re.match(r"\[MEDIDA\] (\w+)", txt)
            if m and (not rutas or rutas[-1] != m.group(1)):
                rutas.append(m.group(1))
    llamadas = []   # (herramienta, parametros, resultado)
    for k, (tipo, txt) in enumerate(recs):
        if tipo == "TOOL_CALL_START":
            t, p = _parametros(txt)
            r = next((x[1] for x in recs[k + 1:k + 4] if x[0] == "TOOL_CALL_RESULT"), "")
            llamadas.append((t, p, r))
    resumen_ruta = " > ".join(rutas) or "(sin etiqueta)"

    if res.get("error") or traza:
        punto = ""
        marcos = re.findall(r'File "([^"]+)", line (\d+), in (\w+)', traza or "")
        marcos = [x for x in marcos if "swebench_mini" not in x[0]]
        if marcos:
            f, ln, fn = marcos[-1]
            punto = " | ultimo punto: %s:%s en %s()" % (os.path.basename(f), ln, fn)
        hallazgo("EXCEPCION", (res.get("error") or "")[:160] + punto)
    for t, p, r in llamadas:
        if t == "edit_file" and p.get("old_str") is not None and p.get("old_str") == p.get("new_str"):
            if "IDENTICOS" in r:
                hallazgo("EDIT_IDENTICA_RECHAZADA", "edit_file sobre %s con texto viejo = texto nuevo; la herramienta lo rechazo" % p.get("path", "?"))
            elif "editado exitosamente" in r:
                hallazgo("EDIT_IDENTICA_ACEPTADA", "edit_file sobre %s con texto viejo = texto nuevo; respondio: %s" % (p.get("path", "?"), r.strip().splitlines()[-2:-1] or r[:80]))
    primero_lee = next((i for i, (t, _p, _r) in enumerate(llamadas) if _es_lectura(t) and t != "system_telemetry"), None)
    primero_escribe = next((i for i, (t, _p, _r) in enumerate(llamadas) if _es_escritura(t)), None)
    if primero_escribe is not None and (primero_lee is None or primero_escribe < primero_lee):
        t, p, _r = llamadas[primero_escribe]
        hallazgo("ESCRIBIO_SIN_LEER", "primera accion: %s sobre %s, sin haber leido ni buscado antes (ruta: %s)" % (t, p.get("path", "?"), resumen_ruta))
    leidos = {p.get("path") for t, p, _r in llamadas if t == "read_file"}
    for t, p, _r in llamadas:
        if t == "write_file" and p.get("path") and p["path"] not in gold and p["path"] not in leidos:
            hallazgo("REESCRIBIO_ARCHIVO_AJENO", "write_file reescribio %s completo sin leerlo; la solucion oficial toca %s" % (p["path"], ", ".join(gold) or "?"))
            break
    no_coincide = sum(1 for _t, _p, r in llamadas if "no se encontr" in r and "old_str" in r)
    if no_coincide:
        hallazgo("EDIT_NO_COINCIDE", "%d edicion(es) con texto viejo que no existe en el archivo" % no_coincide)
    textos = "\n".join(x[1] for x in recs)
    if "[BUCLE] herramientas descartadas" in textos:
        hallazgo("HERRAMIENTAS_DESCARTADAS", "descartadas: " + ", ".join(sorted(set(re.findall(r"herramientas descartadas[^:]*: ([\w, ]+)", textos)))))
    ajenas = [t for t, _p, _r in llamadas if t in ("system_telemetry", "web_search")]
    if ajenas and not real:
        hallazgo("HERRAMIENTAS_AJENAS", "%d llamada(s) a %s en vez de leer o editar" % (len(ajenas), ", ".join(sorted(set(ajenas)))))
    if re.search(r"pidio \d+ herramientas a la vez y alguna NO es de solo lectura", textos):
        hallazgo("HERRAMIENTAS_PERDIDAS", "el modelo pidio varias herramientas juntas y SovNode ejecuto solo la primera")
    if "Circuit-breaker" in textos:
        hallazgo("CIRCUIT_BREAKER", "respuesta final: " + (respuesta or "").strip()[:100])
    if any(tipo == "ROUTE_DECIDED" and "FORMULA_DISCOVERY" in txt.upper().replace("FORMULA_DISCOVERY:", "FORMULA_DISCOVERY") for tipo, txt in recs):
        hallazgo("RUTA_FORMULAS", "el router marco el pedido como 'descubrir una formula' (ruta: %s); el reporte es de codigo" % resumen_ruta)
    if re.search(r"F[oó]rmula nueva verificada|New verified formula", respuesta or ""):
        hallazgo("DESVIO_A_FORMULAS", "la respuesta fue una formula de fisica, no una edicion (ruta: %s)" % resumen_ruta)
    pasos = [(int(a), int(b)) for a, b in re.findall(r'"pass": (\d+), "max_passes": (\d+)', textos)]
    if pasos and not real and max(a for a, _b in pasos) >= pasos[0][1]:
        hallazgo("TOPE_DE_PASOS", "llego a la pasada %d de %d permitidas sin dejar un cambio" % (max(a for a, _b in pasos), pasos[0][1]))
    for t, p, r in llamadas:
        if t in ("read_file", "edit_file") and re.search(r"no existe|does not exist|not found", r[:400]) and "old_str" not in r:
            hallazgo("RUTA_INEXISTENTE", "%s pidio '%s', que no existe en el repositorio" % (t, p.get("path", "?")))
            break
    lecturas_ok = sum(1 for t, _p, r in llamadas if t == "read_file" and not re.search(r"\[SANDBOX[^\]]*ERROR\]|no existe|not found", r[:300]))
    if not real and llamadas and lecturas_ok == 0 and any(t in ("list_dir", "git_grep", "grep", "search_code", "find_files") for t, _p, _r in llamadas):
        hallazgo("NUNCA_LEYO_CONTENIDO", "uso %s pero nunca leyo el contenido de un archivo" % ", ".join(sorted({t for t, _p, _r in llamadas})))
    if not real and lecturas_ok and not any(_es_escritura(t) for t, _p, _r in llamadas):
        hallazgo("EXPLICO_SIN_APLICAR", "leyo %d archivo(s) y cerro con texto, sin ningun intento de edicion" % lecturas_ok)
    if res.get("cortado_por_tope"):
        hallazgo("TOPE_DE_COSTO", "paso el tope de dolares por tarea")
    if not llamadas and not real:
        hallazgo("SIN_HERRAMIENTAS", "0 herramientas usadas (ruta: %s)" % resumen_ruta)
    if parche.strip() and not real:
        hallazgo("PARCHE_SIN_CAMBIO_REAL", "el parche toca %s pero no cambia ninguna linea de codigo" % ", ".join(mios))
    elif real and gold:
        if not set(mios) & set(gold):
            hallazgo("ARCHIVO_DISTINTO_AL_OFICIAL", "cambio %s; la solucion oficial cambia %s" % (", ".join(mios), ", ".join(gold)))
        elif set(gold) - set(mios):
            hallazgo("FALTAN_ARCHIVOS_OFICIALES", "no toco: %s" % ", ".join(sorted(set(gold) - set(mios))))
    if not real and llamadas and any(_es_escritura(t) for t, _p, _r in llamadas):
        hallazgo("EDICIONES_SIN_RESULTADO", "%d intento(s) de escritura y el repositorio quedo igual" % sum(1 for t, _p, _r in llamadas if _es_escritura(t)))
    if re.search(r"(?i)no (est[aá] )?resuelto|no resuelve|sin cambios funcionales|no llegu[eé]|no pude", respuesta or "") and not real:
        hallazgo("ADMITE_NO_RESUELTO", "la respuesta final lo reconoce")
    return H, resumen_ruta, real


def _guardar_diagnostico(carpeta_t, res, eventos_txt, respuesta, parche, traza, oficial):
    H, ruta, real = diagnosticar(res, eventos_txt, respuesta, parche, traza, oficial)
    with open(os.path.join(carpeta_t, "diagnostico.json"), "w", encoding="utf-8") as fh:
        json.dump({"ruta": ruta, "lineas_de_codigo_cambiadas": real, "hallazgos": H}, fh, ensure_ascii=False, indent=1)
    return H, ruta, real


def _imprimir_hallazgos(H, ruta, real, sangria="   ", completo=True):
    """completo=False (durante la corrida): una linea de veredicto y SOLO los problemas que explican un fallo.
    Con cambio real no se listan avisos: la tarea salio bien y el detalle queda en diagnostico.json."""
    if not completo:
        if real > 0:
            graves = [h for h in H if h["gravedad"] == "GRAVE"]
            print("%sOK  cambio real de %d linea(s)%s" % (sangria, real, (" | ojo: " + ", ".join(h["codigo"] for h in graves)) if graves else ""))
            return
        malos = [h for h in H if h["gravedad"] != "AVISO"] or H
        print("%sXX  sin cambio real | ruta: %s" % (sangria, ruta))
        for h in malos[:2]:
            print("%s    causa: %s -- %s" % (sangria, h["codigo"], h["detalle"][:150]))
            print("%s    mirar: %s" % (sangria, h["donde"][:150]))
        return
    print("%scambio real: %d linea(s) | ruta del turno: %s" % (sangria, real, ruta))
    for h in H:
        print("%s[%s] %s -- etapa: %s" % (sangria, h["gravedad"], h["codigo"], h["etapa"]))
        print("%s      %s" % (sangria, h["detalle"][:220]))
        print("%s      mirar: %s" % (sangria, h["donde"][:220]))


def diagnostico(args):
    """Vuelve a analizar lo ya guardado (gratis, sin llamar al modelo) y resume POR QUE fallo cada tarea."""
    tareas = {t["instance_id"]: t for t in leer_tareas()}
    carpeta = os.path.join(OUT, "tareas")
    conteo, por_tarea = {}, {}
    for iid in sorted(tareas):
        c = os.path.join(carpeta, iid)
        if not os.path.exists(os.path.join(c, "resultado.json")):
            continue
        rd = lambda n: open(os.path.join(c, n), encoding="utf-8", errors="replace").read() if os.path.exists(os.path.join(c, n)) else ""
        res = json.load(open(os.path.join(c, "resultado.json"), encoding="utf-8"))
        H, ruta, real = _guardar_diagnostico(c, res, rd("eventos.txt"), rd("respuesta.txt"), rd("parche.diff"), rd("traceback.txt"), tareas[iid].get("patch", ""))
        por_tarea[iid] = (H, ruta, real)
        for h in H:
            conteo.setdefault(h["codigo"], []).append(iid)
        if args.detalle or args.id == iid:
            print("\n%s" % iid)
            _imprimir_hallazgos(H, ruta, real)
    n = len(por_tarea)
    con_cambio = sum(1 for v in por_tarea.values() if v[2])
    print("\nTareas analizadas: %d | con cambio real de codigo: %d | sin cambio real: %d" % (n, con_cambio, n - con_cambio))
    print("\nPOR QUE FALLARON (cuantas tareas, en que parte del turno, donde mirar):")
    for cod, ids in sorted(conteo.items(), key=lambda x: -len(x[1])):
        etapa, donde = PUNTOS[cod]
        print("\n  %2d  %-26s [%s]" % (len(ids), cod, "GRAVE" if cod in _GRAVES else ("AVISO" if cod in _AVISOS else "FALLA")))
        print("      etapa: %s" % etapa)
        print("      mirar: %s" % donde)
        print("      tareas: %s" % ", ".join(i.split("__")[-1] for i in ids[:14]) + (" ..." if len(ids) > 14 else ""))
    print("\nDetalle de una tarea: python benchmarks/swebench_mini.py diagnostico --id django__django-12304")


# ------------------------------------------------------------------ 2) generar
def repo_en_commit(repo, commit):
    """Una carpeta por repositorio; para cada tarea se baja SOLO ese commit y se deja el arbol limpio."""
    carpeta = os.path.join(REPOS, repo.replace("/", "__"))
    if not os.path.isdir(os.path.join(carpeta, ".git")):
        os.makedirs(carpeta, exist_ok=True)
        git(["init", "-q"], carpeta)
        git(["remote", "add", "origin", "https://github.com/%s.git" % repo], carpeta)
    git(["config", "core.autocrlf", "false"], carpeta)   # en Windows: que el parche no cambie los finales de linea
    git(["fetch", "-q", "--depth", "1", "origin", commit], carpeta, timeout=1200)
    git(["checkout", "-q", "-f", commit], carpeta)
    git(["clean", "-q", "-fdx"], carpeta)
    return carpeta


_FUERA_DEL_PARCHE = re.compile(r"(^|/)(\.sovnode[^/]*|__pycache__|\.pytest_cache)(/|$)|\.pyc$|\.bak[^/]*$|\.orig$|\.rej$")
_PRUEBA = re.compile(r"(^|/)(tests?|testing)/|(^|/)test_[^/]*\.py$|_tests?\.py$")


def _git_bytes(args, cwd):
    r = subprocess.run(["git"] + args, cwd=cwd, capture_output=True, timeout=600)
    if r.returncode != 0:
        raise RuntimeError("git %s: %s" % (" ".join(args), r.stderr.decode("utf-8", "replace")[:400]))
    return r.stdout


def _finales_como_el_original(carpeta, nombres):
    """En Windows SovNode guarda con CRLF: el archivo entero aparecia cambiado (parche gigante). Si el original usaba LF,
    se devuelve a LF antes de sacar el parche (el contenido no cambia)."""
    for n in nombres:
        ruta = os.path.join(carpeta, n)
        if not os.path.isfile(ruta):
            continue
        try:
            original = _git_bytes(["show", "HEAD:" + n], carpeta)
        except Exception:
            original = b""   # archivo nuevo
        datos = open(ruta, "rb").read()
        if b"\r\n" in datos and b"\r\n" not in original:
            open(ruta, "wb").write(datos.replace(b"\r\n", b"\n"))


def sacar_parche(carpeta):
    """El cambio de SovNode como diff de git. Fuera: archivos internos de SovNode y cambios en pruebas (la correccion oficial
    aplica sus propias pruebas encima; si SovNode toco el mismo archivo de prueba, la tarea fallaria por choque)."""
    git(["add", "-A"], carpeta)
    nombres = [n for n in git(["diff", "--cached", "--name-only"], carpeta).splitlines() if n.strip()]
    _finales_como_el_original(carpeta, nombres)
    git(["add", "-A"], carpeta)
    nombres = [n for n in git(["diff", "--cached", "--name-only"], carpeta).splitlines() if n.strip()]   # un archivo que solo cambio finales de linea ya no aparece
    quedan = [n for n in nombres if not _FUERA_DEL_PARCHE.search(n) and not _PRUEBA.search(n)]
    quitados = [n for n in nombres if n not in quedan]
    parche = _git_bytes(["diff", "--cached", "--"] + quedan, carpeta).decode("utf-8", "replace") if quedan else ""
    git(["reset", "-q"], carpeta)
    return parche, quedan, quitados


def generar(args):
    tareas = leer_tareas()
    if args.ids:
        pedidas = set(x.strip() for x in args.ids.split(","))
        tareas = [t for t in tareas if t["instance_id"] in pedidas]
    hechas = predicciones()
    pendientes = [t for t in tareas if t["instance_id"] not in hechas or args.rehacer]
    if args.solo:
        pendientes = pendientes[:args.solo]
    if not pendientes:
        print("No queda nada por hacer (usa --rehacer para repetir).")
        return
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    for sub in ("src", os.path.join("src", "core"), os.path.join("src", "tools")):
        sys.path.insert(0, os.path.join(AQUI, sub))
    trabajo = tempfile.mkdtemp(prefix="sovnode_swe_")
    call_log = os.path.join(trabajo, "cloud_calls.jsonl")
    os.environ["SOVNODE_CALL_LOG"] = call_log
    os.environ["SOVNODE_COMPUERTA_LOG"] = os.path.join(trabajo, "compuerta.jsonl")
    os.chdir(trabajo)   # SovNode no debe ver su propio codigo como carpeta de trabajo
    import warnings
    warnings.filterwarnings("ignore")
    from orchestrator import Orchestrator
    from wal import WriteAheadLog

    clave = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if not clave:
        try:
            from PyQt6.QtCore import QSettings
            st = QSettings("SovNode", "SovNode")
            clave = (st.value("cloud/api_key_anthropic", "", type=str) or st.value("cloud/api_key", "", type=str) or "").strip()
        except Exception:
            clave = ""
    if not clave and not args.falso:
        sys.exit("No encontre tu clave de Claude (ni ANTHROPIC_API_KEY ni la guardada por SovNode).")

    os.makedirs(OUT, exist_ok=True)
    gastado = sum(json.load(open(os.path.join(OUT, "tareas", d, "resultado.json"), encoding="utf-8")).get("costo_usd", 0)
                  for d in (os.listdir(os.path.join(OUT, "tareas")) if os.path.isdir(os.path.join(OUT, "tareas")) else [])
                  if os.path.exists(os.path.join(OUT, "tareas", d, "resultado.json")))
    print("Tareas a correr: %d | ya gastado en corridas anteriores: $%.4f | tope por tarea $%.2f | tope total $%.2f"
          % (len(pendientes), gastado, args.tope_tarea, args.tope_total))

    fallos_red = 0
    for n, t in enumerate(pendientes, 1):
        if n < args.desde:
            continue
        iid = t["instance_id"]
        if gastado >= args.tope_total:
            print("Se alcanzo el tope total ($%.2f). Para seguir, sube --tope-total." % args.tope_total)
            break
        carpeta_t = os.path.join(OUT, "tareas", iid)
        os.makedirs(carpeta_t, exist_ok=True)
        print("\n[%d/%d] %s" % (n, len(pendientes), iid), flush=True)
        t0 = time.time()
        repo, err_repo = None, None
        for _intento in range(3):   # un corte breve de red no debe perder la tarea
            try:
                repo = repo_en_commit(t["repo"], t["base_commit"])
                break
            except Exception as e:
                err_repo = e
                time.sleep(5 * (_intento + 1))
        if repo is None:
            print("   no pude preparar el repositorio (3 intentos): %s" % err_repo)
            fallos_red += 1
            if fallos_red >= 2:
                print("\nPARADO: 2 tareas seguidas sin poder bajar el repositorio (sin internet o GitHub no responde).")
                print("Las tareas que faltan NO se corrieron y conservan su resultado anterior. Cuando vuelva la conexion:")
                print("   python benchmarks/swebench_mini.py generar --rehacer --desde %d --tope-tarea %.2f --tope-total %.2f" % (n - 1, args.tope_tarea, args.tope_total))
                break
            continue
        fallos_red = 0
        orch = Orchestrator(wal=WriteAheadLog())   # conversacion NUEVA por tarea, como un chat nuevo de SovNode
        if not args.falso:
            orch.set_cloud_backend(True, api_key=clave, model_id=MODELO, provider=orch.CLOUD_PROVIDER_ANTHROPIC)
        orch.set_language("Español")
        orch.workspace_tools_enabled = True
        orch.workspace_has_folder = True
        orch.tools.sandbox.set_root(repo)
        for nombre in ("formula_synthesizer", "knowledge_synthesizer", "cognitive_governor"):
            try:
                getattr(orch, nombre).stop()
            except Exception:
                pass
        try:
            orch.clear_conversation_memory()
        except Exception:
            pass
        precios = dict(getattr(orch, "CLOUD_PRICING_USD_PER_MTOK", {}) or {})
        n0 = len(leer_filas(call_log))
        estado = {"cortado": False}

        def cancelar():
            c, _l = costo_filas(leer_filas(call_log, n0), precios)
            if c > args.tope_tarea:
                estado["cortado"] = True
            return estado["cortado"]

        class Cancel:
            def is_set(self):
                return cancelar()

        pedido = PEDIDO.format(repo=t["repo"], problema=t["problem_statement"].strip())
        eventos, texto, error, traza = [], [], "", ""
        try:
            gen = (args.falso_fn(orch, pedido) if args.falso else
                   orch.run_turn_small(pedido, web_search_fn=lambda q, l, cb=None: {}, cancel_flag=Cancel()))
            for ev in gen:
                nombre = getattr(ev.type, "name", str(ev.type))
                if nombre == "TOKEN":
                    p = ev.payload
                    texto.append(p[0] if isinstance(p, (tuple, list)) and p else str(p))
                elif nombre in ("LOG", "STATUS", "INTENT", "TOOL_CALL_START", "TOOL_CALL_RESULT", "ERROR", "ROUTE_DECIDED"):
                    eventos.append("%s %s %s" % (nombre, str(ev.payload)[:600], json.dumps(ev.meta or {}, ensure_ascii=False, default=str)[:200]))
                elif nombre == "DONE":
                    error = str((ev.payload or {}).get("error") or "")
        except Exception as e:
            error = "excepcion: %r" % (e,)
            traza = __import__("traceback").format_exc()
        filas = leer_filas(call_log, n0)
        costo, largas = costo_filas(filas, precios)
        try:
            parche, archivos, quitados = sacar_parche(repo)
        except Exception as e:
            parche, archivos, quitados = "", [], []
            error = (error + " | " if error else "") + "no pude sacar el parche: %s" % e
        gastado += costo
        res = {"instance_id": iid, "repo": t["repo"], "costo_usd": round(costo, 5), "llamadas": len(filas), "llamadas_largas_x5": largas,
               "segundos": round(time.time() - t0, 1), "archivos": archivos, "quitados_del_parche": quitados,
               "cortado_por_tope": estado["cortado"], "error": error, "lineas_parche": parche.count("\n")}
        with open(os.path.join(carpeta_t, "resultado.json"), "w", encoding="utf-8") as fh:
            json.dump(res, fh, ensure_ascii=False, indent=1)
        with open(os.path.join(carpeta_t, "respuesta.txt"), "w", encoding="utf-8") as fh:
            fh.write("".join(texto))
        with open(os.path.join(carpeta_t, "eventos.txt"), "w", encoding="utf-8") as fh:
            fh.write("\n".join(eventos))
        with open(os.path.join(carpeta_t, "llamadas.jsonl"), "w", encoding="utf-8") as fh:
            for r in filas:
                fh.write(json.dumps({k: r.get(k) for k in ("label", "model", "in_tok", "cache_read_tok", "cache_creation_tok", "visible_out_tok", "seconds")}, ensure_ascii=False) + "\n")
        with open(os.path.join(carpeta_t, "parche.diff"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(parche)
        if traza:
            with open(os.path.join(carpeta_t, "traceback.txt"), "w", encoding="utf-8") as fh:
                fh.write(traza)
        try:
            hall, ruta_t, real_t = _guardar_diagnostico(carpeta_t, res, "\n".join(eventos), "".join(texto), parche, traza, t.get("patch", ""))
        except Exception as e:
            hall, ruta_t, real_t = [], "?", -1
            print("   (no pude hacer el diagnostico: %r)" % (e,))
        hechas[iid] = {"instance_id": iid, "model_name_or_path": NOMBRE, "model_patch": parche}
        with open(PRED, "w", encoding="utf-8", newline="\n") as fh:
            for d in hechas.values():
                fh.write(json.dumps(d, ensure_ascii=False) + "\n")
        print("   %s | %d archivo(s) cambiado(s) %s | %d llamadas | $%.4f | %.0f s%s%s" % (
            "PARCHE" if parche else "SIN PARCHE", len(archivos), ", ".join(archivos)[:80], len(filas), costo, res["segundos"],
            " | CORTADO POR TOPE" if estado["cortado"] else "", (" | " + error[:120]) if error else ""), flush=True)
        if real_t >= 0:
            _imprimir_hallazgos(hall, ruta_t, real_t, completo=False)
        if largas:
            print("   aviso: %d llamada(s) con mas de 100 mil tokens de entrada (contadas a precio x5)" % largas)
    print("\nTotal gastado (todas las corridas): $%.4f" % gastado)
    print("Siguiente: python benchmarks/swebench_mini.py diagnostico   (resume POR QUE fallo cada tarea y donde mirar)")


# ------------------------------------------------------------------ 3) estado
def estado(args):
    tareas = leer_tareas()
    hechas = predicciones()
    carpeta = os.path.join(OUT, "tareas")
    res = []
    for t in tareas:
        p = os.path.join(carpeta, t["instance_id"], "resultado.json")
        if os.path.exists(p):
            res.append(json.load(open(p, encoding="utf-8")))
    con = sum(1 for r in res if r.get("lineas_parche"))
    print("Tareas: %d | hechas: %d | con parche: %d | sin parche: %d | cortadas por tope: %d"
          % (len(tareas), len(res), con, len(res) - con, sum(1 for r in res if r.get("cortado_por_tope"))))
    print("Costo total: $%.4f | promedio por tarea: $%.4f" % (sum(r.get("costo_usd", 0) for r in res), sum(r.get("costo_usd", 0) for r in res) / max(1, len(res))))
    print("Predicciones para la correccion oficial: %s (%d)" % (PRED, len(hechas)))


def main():
    ap = argparse.ArgumentParser(description="SovNode contra SWE-bench Verified Mini")
    sp = ap.add_subparsers(dest="cmd")
    p = sp.add_parser("preparar"); p.add_argument("--archivo", help="lista de tareas descargada a mano (json)")
    g = sp.add_parser("generar")
    g.add_argument("--solo", type=int, default=0, help="correr solo las primeras N pendientes (piloto)")
    g.add_argument("--ids", default="", help="solo estas tareas (instance_id separados por coma)")
    g.add_argument("--tope-tarea", dest="tope_tarea", type=float, default=0.25, help="dolares maximos por tarea")
    g.add_argument("--tope-total", dest="tope_total", type=float, default=1.0, help="dolares maximos en total (sumando corridas)")
    g.add_argument("--rehacer", action="store_true", help="repetir tareas ya hechas")
    g.add_argument("--desde", type=int, default=1, help="empezar por la tarea N de la lista (para seguir una corrida cortada)")
    g.add_argument("--falso", action="store_true", help=argparse.SUPPRESS)
    sp.add_parser("estado")
    d = sp.add_parser("diagnostico"); d.add_argument("--id", default="", help="detalle de una tarea"); d.add_argument("--detalle", action="store_true", help="detalle de todas")
    a = ap.parse_args()
    a.falso_fn = None
    if a.cmd == "preparar":
        preparar(a)
    elif a.cmd == "generar":
        generar(a)
    elif a.cmd == "estado":
        estado(a)
    elif a.cmd == "diagnostico":
        diagnostico(a)
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
