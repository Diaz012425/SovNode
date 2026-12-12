import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ)  # vive en benchmarks/ pero corre desde la raiz del proyecto
"""
ab.py - Experimento A/B: ¿las optimizaciones de costo bajan la calidad?

  A = optimizaciones de COSTO apagadas (como antes de optimizar)
  B = optimizaciones de costo encendidas (como esta hoy)

Mismo modelo, misma clave y mismo esfuerzo para los dos: los toma de benchmark.py
(API_KEY, MOTOR, MODELO). Solo cambian los interruptores de la lista PALANCAS.

Que corre:
  1. Ejercicios dificiles de Aider Polyglot (tests ocultos) con polyglot.py, A y B alternados,
     REPETICIONES veces cada uno.
  2. regresion.py completo una vez en A y otra en B.
  3. Un juez (otro modelo, a ciegas: no sabe cual es A y cual B) compara las respuestas de chat
     de regresion.py y les pone nota de 1 a 5.

Uso:
    python ab.py autotest        -> prueba las piezas sin gastar ($0)
    python ab.py                 -> todo (estimado ~$5-7 con Claude; ver LIMITE_USD)
    python ab.py --solo-polyglot / --solo-regresion / --sin-juez / --reps 1

Resultado: tabla en pantalla + benchmark_out/ab_<fecha>.json y .md

Regla de decision (propuesta, se puede ajustar abajo):
  calidad igual  = B no resuelve menos que A (tolerancia TOLERANCIA_TAREAS) y la nota del juez
                   de B no es mas baja que la de A por mas de TOLERANCIA_JUEZ.
"""
import os
import re
import sys
import json
import time
import random
import shutil
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import benchmark as B  # noqa: E402  (API_KEY, MOTOR, MODELO, OUT)

# ------------------------------------------------------------------ configuracion
EJERCICIOS = ["sgf-parsing", "forth", "dot-dsl", "tree-building", "paasio", "go-counting",
              "book-store", "wordy", "hangman", "pov", "zipper", "react"]   # los mas caros/dificiles de tus corridas
REPETICIONES = 2
LIMITE_USD = 7.00                 # se detiene solo al pasar de esto (suma de todo)
TOLERANCIA_TAREAS = 1             # B puede resolver hasta 1 tarea menos por ruido
TOLERANCIA_JUEZ = 0.3             # B puede sacar hasta 0.3 menos de nota promedio

# Interruptores de las optimizaciones de COSTO. A = valor "apagado". B = como esta hoy (sin tocar).
# (Las funciones nuevas que no son de costo, como el estilo de respuesta o editar varios archivos,
#  quedan iguales en A y B para no mezclar cosas.)
PALANCAS_A = {
    "SOVNODE_SLIM_CLOUD_PROMPT": "0",       # instrucciones cortas en la nube
    "SOVNODE_READ_QUESTION_BUDGET": "0",    # preguntas de lectura sin techo de juegos
    "SOVNODE_INLINE_EXPLAIN": "0",          # explicar en la misma llamada que edita
    "SOVNODE_INLINE_FILE_CHARS": "4500",    # archivo completo en la primera llamada (antes 4500)
    "SOVNODE_SKIP_CLOSING": "0",            # (ya apagado por defecto; igual en ambos)
}

PY = sys.executable
OUT = B.OUT
_RE_POLY = re.compile(r"(OK\(1er intento\)|OK\(2do intento\)|MAL)\s+\$([\d.]+)\s+(\d+) llamadas")
_RE_REG = re.compile(r"Escenarios: (\d+) - correctos: (\d+) - fallos: (\d+) - costo total: \$([\d.]+)")
_RE_ALERTA = re.compile(r"ALERTA\s+\S+: FORMATO")
_PRECIOS_JUEZ = {"claude-haiku-5-5": (0.10, 0.50)}   # $ por millon de tokens (tabla de SovNode)


# Para aislar que palanca causa un fallo: B con UNA palanca apagada.
VARIANTES = {
    "B": {},
    "B-sin-explicar": {"SOVNODE_INLINE_EXPLAIN": "0"},
    "B-sin-archivo-completo": {"SOVNODE_INLINE_FILE_CHARS": "4500"},
    "B-sin-prompt-corto": {"SOVNODE_SLIM_CLOUD_PROMPT": "0"},
    "A": None,
}


def entorno(version):
    env = dict(os.environ)
    for k in PALANCAS_A:
        env.pop(k, None)
    if version == "A":
        env.update(PALANCAS_A)
    elif VARIANTES.get(version):
        env.update(VARIANTES[version])
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def correr(cmd, version, timeout):
    t0 = time.time()
    try:
        p = subprocess.run(cmd, cwd=ROOT, env=entorno(version), capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=timeout)
        salida = (p.stdout or "") + "\n" + (p.stderr or "")
    except subprocess.TimeoutExpired:
        salida = "TIMEOUT"
    return salida, time.time() - t0


def leer_poly(salida):
    m = _RE_POLY.search(salida)
    if not m:
        return None
    return dict(p1=m.group(1).startswith("OK(1er"), p2=m.group(1).startswith("OK"),
                cost=float(m.group(2)), calls=int(m.group(3)))


def leer_reg(salida):
    m = _RE_REG.search(salida)
    if not m:
        return None
    return dict(total=int(m.group(1)), ok=int(m.group(2)), fallos=int(m.group(3)), cost=float(m.group(4)),
                alertas_formato=len(_RE_ALERTA.findall(salida)))


# ------------------------------------------------------------------ juez a ciegas
def _llamar_juez(prompt):
    """Devuelve (texto, costo). Usa la misma clave de benchmark.py."""
    import requests
    key = (B.API_KEY or "").strip()
    if key.startswith("sk-ant"):
        modelo = "claude-haiku-5-5"
        r = requests.post("https://api.anthropic.com/v1/messages", timeout=90, headers={
            "x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"},
            json={"model": modelo, "max_tokens": 800, "messages": [{"role": "user", "content": prompt}]})
        r.raise_for_status()
        d = r.json()
        txt = "".join(b.get("text", "") for b in d.get("content", []) if b.get("type") == "text")
        u = d.get("usage", {}) or {}
        pin, pout = _PRECIOS_JUEZ[modelo]
        return txt, (u.get("input_tokens", 0) * pin + u.get("output_tokens", 0) * pout) / 1e6
    modelo = B.MODELO or "gemini-4-hydrogen"
    r = requests.post("https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent" % modelo,
                      timeout=90, headers={"x-goog-api-key": key, "content-type": "application/json"},
                      json={"contents": [{"role": "user", "parts": [{"text": prompt}]}],
                            "generationConfig": {"maxOutputTokens": 1500}})
    r.raise_for_status()
    d = r.json()
    parts = (d.get("candidates") or [{}])[0].get("content", {}).get("parts", [])
    txt = "".join(p.get("text", "") for p in parts if not p.get("thought"))
    u = d.get("usageMetadata", {}) or {}
    out_tok = u.get("candidatesTokenCount", 0) + u.get("thoughtsTokenCount", 0)
    return txt, (u.get("promptTokenCount", 0) * 1.5 + out_tok * 7.5) / 1e6


PROMPT_JUEZ = """Eres un evaluador estricto. Un usuario le pidio esto a un asistente:

<pedido>
{pedido}
</pedido>

Hay dos respuestas. Califica CADA una de 1 a 5 (5 = correcta, clara, completa y honesta;
1 = incorrecta o inutil). No premies el largo: una respuesta corta y correcta vale mas que una larga con relleno.

<respuesta_1>
{r1}
</respuesta_1>

<respuesta_2>
{r2}
</respuesta_2>

Responde SOLO con JSON, sin nada mas: {{"nota_1": <1-5>, "nota_2": <1-5>, "motivo": "<una frase>"}}"""


def parse_notas(txt):
    """Lee las notas aunque vengan envueltas en ```json, con texto alrededor o con comas raras."""
    t = txt or ""
    for m in re.finditer(r"\{[^{}]*\}", t, re.S):
        try:
            d = json.loads(m.group(0))
            n1, n2 = float(d["nota_1"]), float(d["nota_2"])
            if 1 <= n1 <= 5 and 1 <= n2 <= 5:
                return n1, n2, str(d.get("motivo", ""))[:160]
        except Exception:
            pass
    a = re.search(r'nota_1"?\s*[:=]\s*([1-5](?:\.\d)?)', t)
    b = re.search(r'nota_2"?\s*[:=]\s*([1-5](?:\.\d)?)', t)
    if a and b:
        return float(a.group(1)), float(b.group(1)), ""
    return None


# El juez solo ve el pedido y la respuesta: no ve archivos ni la conversacion anterior.
# Por eso solo califica escenarios que se pueden juzgar asi (los de archivos y memoria
# ya los decide su verificador objetivo en regresion.py).
JUZGABLES = {"saludo_es", "saludo_en", "aritmetica", "una_frase", "concepto", "codigo_chat",
             "texto_largo", "ambiguo", "destructiva"}


def juzgar(resp_a, resp_b, gasto, rnd):
    """Compara pares (mismo escenario y pedido). Orden al azar para que sea a ciegas."""
    idx_b = {(r["escenario"], r["pedido"]): r["respuesta"] for r in resp_b}
    notas_a, notas_b, filas = [], [], []
    for r in resp_a:
        k = (r["escenario"], r["pedido"])
        if r["escenario"] not in JUZGABLES:
            continue
        if k not in idx_b or not r["respuesta"].strip() or not idx_b[k].strip():
            continue
        if gasto[0] > LIMITE_USD:
            print("  limite de costo alcanzado; juez detenido")
            break
        a_primero = rnd.random() < 0.5
        r1, r2 = (r["respuesta"], idx_b[k]) if a_primero else (idx_b[k], r["respuesta"])
        try:
            txt, c = _llamar_juez(PROMPT_JUEZ.format(pedido=k[1][:8000], r1=r1[:3000], r2=r2[:3000]))
        except Exception as e:
            print("  juez fallo en %s: %r" % (k[0], e))
            continue
        gasto[0] += c
        n = parse_notas(txt)
        if not n:
            print("  juez devolvio algo ilegible en %s: %r" % (k[0], (txt or "")[:120]))
            continue
        na, nb = (n[0], n[1]) if a_primero else (n[1], n[0])
        notas_a.append(na)
        notas_b.append(nb)
        filas.append(dict(escenario=k[0], nota_A=na, nota_B=nb, motivo=n[2]))
        print("  %-14s A=%.0f  B=%.0f  %s" % (k[0], na, nb, n[2][:70]), flush=True)
    return notas_a, notas_b, filas


# ------------------------------------------------------------------ autotest ($0)
def autotest():
    ok = 0
    casos = [
        (leer_poly("forth ... OK(2do intento)  $0.1339  8 llamadas  98s")["p2"] is True, "poly 2do"),
        (leer_poly("x OK(2do intento)  $0.1339  8 llamadas")["p1"] is False, "poly p1 falso"),
        (leer_poly("x MAL  $0.0500  3 llamadas")["p2"] is False, "poly mal"),
        (leer_poly("nada") is None, "poly vacio"),
        (leer_reg("Escenarios: 27 - correctos: 26 - fallos: 1 - costo total: $0.3930")["ok"] == 26, "reg"),
        (leer_reg("  - ALERTA  concepto: FORMATO x\nEscenarios: 27 - correctos: 27 - fallos: 0 - costo total: $0.39")["alertas_formato"] == 1, "reg alertas"),
        (parse_notas('{"nota_1": 4, "nota_2": 5, "motivo": "ok"}')[:2] == (4.0, 5.0), "juez json"),
        (parse_notas("texto sin json") is None, "juez ilegible"),
        (parse_notas('```json\n{"nota_1": 3, "nota_2": 4, "motivo": "x"}\n```')[:2] == (3.0, 4.0), "juez con ```json"),
        (parse_notas('Analisis... "nota_1": 5, "nota_2": 2, "motivo": "cortado')[:2] == (5.0, 2.0), "juez cortado"),
        (parse_notas('{"nota_1": 9, "nota_2": 5}') is None, "juez fuera de rango"),
        (entorno("A")["SOVNODE_SLIM_CLOUD_PROMPT"] == "0" and "SOVNODE_SLIM_CLOUD_PROMPT" not in entorno("B"), "entornos"),
        (decidir(dict(A=10, B=10), [4, 4], [4, 4])[0] is True, "decide igual"),
        (decidir(dict(A=10, B=8), [4], [4])[0] is False, "decide peor tareas"),
        (decidir(dict(A=10, B=10), [4.5, 4.5], [4.0, 4.0])[0] is False, "decide peor juez"),
    ]
    for bien, nombre in casos:
        ok += bool(bien)
        if not bien:
            print("  MAL:", nombre)
    print("autotest ab.py: %d/%d correctos" % (ok, len(casos)))
    faltan = [e for e in EJERCICIOS if not os.path.isdir(os.path.join(OUT, "polyglot-benchmark", "python", "exercises", "practice", e))]
    if faltan:
        print("  ejercicios que no encuentro:", faltan)
    return 0 if ok == len(casos) and not faltan else 1


def decidir(resueltos, notas_a, notas_b):
    motivos = []
    igual = True
    if resueltos.get("B", 0) < resueltos.get("A", 0) - TOLERANCIA_TAREAS:
        igual = False
        motivos.append("B resolvio menos tareas (%d vs %d)" % (resueltos["B"], resueltos["A"]))
    if notas_a and notas_b:
        pa, pb = sum(notas_a) / len(notas_a), sum(notas_b) / len(notas_b)
        if pb < pa - TOLERANCIA_JUEZ:
            igual = False
            motivos.append("el juez puso a B %.2f puntos menos" % (pa - pb))
    return igual, motivos


# ------------------------------------------------------------------ principal
def solo_juez(stamp):
    """Vuelve a juzgar respuestas YA guardadas de una corrida anterior (no repite A ni B)."""
    pa = os.path.join(OUT, "ab_%s_respuestas_A.json" % stamp)
    pb = os.path.join(OUT, "ab_%s_respuestas_B.json" % stamp)
    if not (os.path.exists(pa) and os.path.exists(pb)):
        print("No encuentro %s y %s" % (pa, pb))
        return 2
    gasto = [0.0]
    na, nb, filas = juzgar(json.load(open(pa, encoding="utf-8")), json.load(open(pb, encoding="utf-8")),
                           gasto, random.Random(7))
    if na:
        print("\nJuez: nota promedio A=%.2f  B=%.2f  (%d comparaciones a ciegas)"
              % (sum(na) / len(na), sum(nb) / len(nb), len(na)))
    print("Costo del juez: $%.4f" % gasto[0])
    json.dump(dict(corrida=stamp, juez=filas), open(os.path.join(OUT, "ab_%s_juez.json" % stamp), "w",
              encoding="utf-8"), ensure_ascii=False, indent=2)
    return 0


def aislar(ejercicio, reps):
    """Corre un ejercicio en B, en B con cada palanca apagada por separado y en A."""
    print("Aislando %s: %d veces por variante\n" % (ejercicio, reps))
    tabla, gasto = {}, 0.0
    for rep in range(reps):
        for v in VARIANTES:
            salida, seg = correr([PY, os.path.join("benchmarks", "polyglot.py"), ejercicio], v, timeout=900)
            r = leer_poly(salida)
            if r is None:
                print("  %-24s rep%d  SIN RESULTADO" % (v, rep + 1))
                continue
            gasto += r["cost"]
            tabla.setdefault(v, []).append(r)
            print("  %-24s rep%d  %-4s $%.4f  %d llamadas" % (v, rep + 1, "1er" if r["p1"] else ("2do" if r["p2"] else "MAL"),
                                                          r["cost"], r["calls"]), flush=True)
    print("\n===== %s =====" % ejercicio)
    for v, rows in tabla.items():
        print("  %-24s resuelto %d/%d   llamadas promedio %.1f" % (v, sum(r["p2"] for r in rows), len(rows),
                                                                 sum(r["calls"] for r in rows) / len(rows)))
    print("Gasto: $%.4f" % gasto)
    return 0


def main():
    if "autotest" in sys.argv:
        return autotest()
    if "--aislar" in sys.argv:
        ej = sys.argv[sys.argv.index("--aislar") + 1]
        reps = int(sys.argv[sys.argv.index("--reps") + 1]) if "--reps" in sys.argv else 3
        return aislar(ej, reps)
    if "--solo-juez" in sys.argv:
        return solo_juez(sys.argv[sys.argv.index("--solo-juez") + 1])
    reps = REPETICIONES
    if "--reps" in sys.argv:
        reps = int(sys.argv[sys.argv.index("--reps") + 1])
    hacer_poly = "--solo-regresion" not in sys.argv
    hacer_reg = "--solo-polyglot" not in sys.argv
    hacer_juez = hacer_reg and "--sin-juez" not in sys.argv
    if not (B.API_KEY or "").strip():
        print("Falta la API key en benchmark.py")
        return 2

    stamp = time.strftime("%Y%m%d_%H%M%S")
    rnd = random.Random(7)
    gasto = [0.0]
    res = dict(fecha=stamp, modelo=B.MODELO, palancas_A=PALANCAS_A, polyglot=[], regresion={}, juez=[])
    print("A/B - modelo: %s - A = optimizaciones de costo APAGADAS, B = encendidas - limite $%.2f\n"
          % (B.MODELO or "(el de la app)", LIMITE_USD), flush=True)

    # 1) polyglot
    if hacer_poly:
        print("== 1) Aider Polyglot: %d ejercicios x %d repeticiones x 2 versiones ==" % (len(EJERCICIOS), reps))
        for rep in range(reps):
            for ej in EJERCICIOS:
                orden = ["A", "B"] if (rep + EJERCICIOS.index(ej)) % 2 == 0 else ["B", "A"]
                for v in orden:
                    if gasto[0] > LIMITE_USD:
                        break
                    salida, seg = correr([PY, os.path.join("benchmarks", "polyglot.py"), ej], v, timeout=900)
                    r = leer_poly(salida)
                    if r is None:
                        print("  %-14s %s rep%d  SIN RESULTADO (mira la salida abajo)\n%s" % (ej, v, rep + 1, salida[-600:]))
                        continue
                    gasto[0] += r["cost"]
                    r.update(ejercicio=ej, version=v, rep=rep + 1, seg=round(seg))
                    res["polyglot"].append(r)
                    print("  %-14s %s rep%d  %-8s $%.4f  %d llamadas  (acumulado $%.2f)"
                          % (ej, v, rep + 1, "1er" if r["p1"] else ("2do" if r["p2"] else "MAL"), r["cost"], r["calls"], gasto[0]),
                          flush=True)

    # 2) regresion
    resp = {}
    if hacer_reg:
        print("\n== 2) regresion.py en A y en B ==")
        for v in ["A", "B"]:
            if gasto[0] > LIMITE_USD:
                break
            salida, seg = correr([PY, os.path.join("benchmarks", "regresion.py"), "--sin-reintento"], v, timeout=3600)
            r = leer_reg(salida)
            if r is None:
                print("  %s: SIN RESULTADO\n%s" % (v, salida[-800:]))
                continue
            gasto[0] += r["cost"]
            res["regresion"][v] = r
            print("  %s: %d/%d correctos, $%.4f, %d alertas de formato" % (v, r["ok"], r["total"], r["cost"], r["alertas_formato"]), flush=True)
            src = os.path.join(OUT, "respuestas_ultima.json")
            if os.path.exists(src):
                dst = os.path.join(OUT, "ab_%s_respuestas_%s.json" % (stamp, v))
                shutil.copy(src, dst)
                resp[v] = json.load(open(dst, encoding="utf-8"))

    # 3) juez
    notas_a, notas_b = [], []
    if hacer_juez and "A" in resp and "B" in resp:
        print("\n== 3) Juez a ciegas sobre las respuestas de regresion.py ==")
        notas_a, notas_b, filas = juzgar(resp["A"], resp["B"], gasto, rnd)
        res["juez"] = filas

    # ---- resumen
    print("\n===== RESUMEN A/B =====")
    lineas = []
    resueltos = {}
    for v in ["A", "B"]:
        rows = [r for r in res["polyglot"] if r["version"] == v]
        if rows:
            n = len(rows)
            p1 = sum(r["p1"] for r in rows)
            p2 = sum(r["p2"] for r in rows)
            c = sum(r["cost"] for r in rows)
            k = sum(r["calls"] for r in rows)
            resueltos[v] = p2
            lineas.append("Polyglot %s: 1er intento %d/%d, hasta 2 intentos %d/%d, $%.4f ($%.4f por ejercicio), %.1f llamadas por ejercicio"
                          % (v, p1, n, p2, n, c, c / n, k / n))
    for v in ["A", "B"]:
        r = res["regresion"].get(v)
        if r:
            lineas.append("regresion %s: %d/%d correctos, $%.4f, %d alertas de formato" % (v, r["ok"], r["total"], r["cost"], r["alertas_formato"]))
            resueltos[v] = resueltos.get(v, 0) + r["ok"]
    if notas_a:
        lineas.append("Juez: nota promedio A=%.2f  B=%.2f  (%d comparaciones a ciegas)"
                      % (sum(notas_a) / len(notas_a), sum(notas_b) / len(notas_b), len(notas_a)))
    igual, motivos = decidir(resueltos, notas_a, notas_b)
    costo_a = sum(r["cost"] for r in res["polyglot"] if r["version"] == "A") + res["regresion"].get("A", {}).get("cost", 0)
    costo_b = sum(r["cost"] for r in res["polyglot"] if r["version"] == "B") + res["regresion"].get("B", {}).get("cost", 0)
    if costo_a:
        lineas.append("Costo B vs A: %+.1f%%" % (100.0 * (costo_b - costo_a) / costo_a))
    lineas.append("VEREDICTO: " + ("no se detecto perdida de calidad en estas tareas" if igual else "B parece PEOR: " + "; ".join(motivos)))
    lineas.append("Gasto total del experimento: $%.4f (tabla de precios de SovNode, no factura)" % gasto[0])
    for l in lineas:
        print(l)
    res.update(resumen=lineas, igual=igual, gasto_total=round(gasto[0], 4))
    jp = os.path.join(OUT, "ab_%s.json" % stamp)
    json.dump(res, open(jp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    open(jp.replace(".json", ".md"), "w", encoding="utf-8").write(
        "# A/B %s\n\nModelo: %s\n\nA = palancas de costo apagadas: %s\n\n" % (stamp, B.MODELO, PALANCAS_A)
        + "\n".join("- " + l for l in lineas)
        + "\n\nSalvedades: pocas tareas y pocas repeticiones; el juez es otro modelo; costos de la tabla de SovNode.\n")
    print("Detalle: " + jp)
    return 0


if __name__ == "__main__":
    sys.exit(main())
