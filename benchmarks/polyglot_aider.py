# -*- coding: utf-8 -*-
import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ)  # vive en benchmarks/ pero corre desde la raiz del proyecto
"""
polyglot_aider.py - Corre AIDER (la herramienta real) sobre los MISMOS 34 ejercicios, con el MISMO modelo,
el MISMO texto, las MISMAS pruebas y la MISMA regla de 2 intentos que polyglot.py. Asi la unica diferencia es la herramienta.

PREPARACION (una vez; usa un entorno virtual para no chocar con tu Python):
    python -m venv aider_env
    aider_env\\Scripts\\python -m pip install aider-chat pytest
USO:
    aider_env\\Scripts\\python polyglot_aider.py            (corre todo hasta el limite)
    aider_env\\Scripts\\python polyglot_aider.py wordy      (solo uno, para probar)

LIMITACIONES (dichas de frente):
  * Es mi arnes, no el oficial de Aider. Pero es el MISMO para las dos herramientas.
  * El costo se estima con los tokens que Aider imprime (vienen redondeados, p. ej. "1.2k") y la MISMA tabla de precios
    de SovNode. Puede no contar los tokens de "pensamiento"; por eso es aproximado y favorece algo a Aider.
  * El 2do intento de Aider es un proceso nuevo (no conserva el chat del 1ro); el de SovNode si conserva su memoria.
  * Que Aider reconozca el modelo 'gemini-4-hydrogen' no esta verificado: si falla, el script lo dice.
"""
import os, sys, re, time, shutil, tempfile, random, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import benchmark as B
import polyglot as P

LIMITE_USD = 0.60
_ES_CLAUDE = (B.API_KEY or "").strip().startswith("sk-ant")
if _ES_CLAUDE:
    # Misma tabla de precios que SovNode (CLOUD_PRICING_USD_PER_MTOK en orchestrator.py)
    _PRECIOS = {"claude-haiku-5-5": (0.10, 0.50), "claude-haiku-4-5": (1.0, 5.0),
                "claude-sonnet-5": (2.0, 10.0), "claude-sonnet-5-5": (2.0, 10.0)}
    _M = B.MODELO or "claude-haiku-5-5"
    PRECIO_IN, PRECIO_OUT = _PRECIOS.get(_M, (2.0, 10.0))
    MODELO_AIDER = "anthropic/" + _M
else:
    _PG = {"gemini-4-hydrogen": (1.50, 7.50), "gemini-3.8-flash": (0.75, 3.75)}
    PRECIO_IN, PRECIO_OUT = _PG.get(B.MODELO or "gemini-4-hydrogen", (1.50, 7.50))  # $/millon de tokens
    MODELO_AIDER = "gemini/" + (B.MODELO or "gemini-4-hydrogen")


def _num(s):
    s = s.strip().replace(",", "")
    m = 1000.0 if s.lower().endswith("k") else (1e6 if s.lower().endswith("m") else 1.0)
    return float(s.rstrip("kKmM")) * m


def tokens(out):
    ti = to = 0.0
    for a, b in re.findall(r"Tokens:\s*([\d.,]+[kKmM]?)\s*sent,\s*([\d.,]+[kKmM]?)\s*received", out):
        ti += _num(a); to += _num(b)
    return ti, to


def aider(ws, archivos, mensaje):
    env = dict(os.environ, AIDER_ANALYTICS="false")
    env["ANTHROPIC_API_KEY" if _ES_CLAUDE else "GEMINI_API_KEY"] = B.API_KEY.strip()
    cmd = [sys.executable, "-m", "aider", "--model", MODELO_AIDER, "--yes-always", "--no-git", "--no-auto-commits",
           "--no-check-update", "--no-show-model-warnings", "--no-pretty", "--no-stream", "--message", mensaje] + archivos
    try:
        p = subprocess.run(cmd, cwd=ws, env=env, capture_output=True, text=True, timeout=300, encoding="utf-8", errors="replace")
        out = (p.stdout or "") + (p.stderr or "")
    except subprocess.TimeoutExpired:
        return "TIMEOUT", 0.0
    ti, to = tokens(out)
    return out, (ti * PRECIO_IN + to * PRECIO_OUT) / 1e6


def main():
    args = [x for x in sys.argv[1:] if x != "--inedito"]
    etiqueta = "polyglot_AIDER"
    if "--inedito" in sys.argv:
        P.REPO = os.path.join(B.OUT, "inedito")
        etiqueta = "inedito_AIDER"
    filtro = args[0].lower() if args else ""
    try:
        import aider  # noqa
    except Exception:
        print("Falta aider. Mira la PREPARACION al inicio de este archivo."); return 2
    nombres = sorted(n for n in os.listdir(P.REPO) if os.path.isdir(os.path.join(P.REPO, n)))
    random.Random(P.SEMILLA).shuffle(nombres)          # mismo orden que polyglot.py
    if filtro:
        _f = [x.strip() for x in filtro.split(",") if x.strip()]
        nombres = [n for n in nombres if any(x in n for x in _f)]
    work = tempfile.mkdtemp(prefix="aider_poly_")
    ws = os.path.join(work, "ws"); os.makedirs(ws)
    stamp = time.strftime("%Y%m%d_%H%M%S")
    csvp = os.path.join(B.OUT, "%s_%s.csv" % (etiqueta, stamp))
    open(csvp, "w", encoding="utf-8").write("ejercicio,intento1,intento2,costo_usd_aprox,segundos,nota\n")
    print("Aider - modelo: %s - ejercicios: %d - limite: $%.2f\n" % (MODELO_AIDER, len(nombres), LIMITE_USD), flush=True)
    total = 0.0; hechos = ok1 = ok2 = 0
    for nombre in nombres:
        d, sol, tst, instr = P.cargar(nombre)
        if not sol or not tst:
            continue
        for f in os.listdir(ws):
            fp = os.path.join(ws, f)
            shutil.rmtree(fp, ignore_errors=True) if os.path.isdir(fp) else os.remove(fp)
        for s in sol:
            shutil.copy(os.path.join(d, s), os.path.join(ws, s))
        print("[%d/%d] %s ... " % (hechos + 1, len(nombres), nombre), end="", flush=True)
        t0 = time.perf_counter(); cost = 0.0; nota = ""; p1 = p2 = False
        prompt = P.prompt_oficial(sol, instr)
        out, c = aider(ws, sol, prompt); cost += c
        if out == "TIMEOUT" or "AuthenticationError" in out or "NotFoundError" in out or "BadRequestError" in out:
            print("\nSE DETUVO: Aider no pudo llamar al modelo (revisa nombre del modelo / clave):\n" + out[-500:]); break
        for t in tst:
            shutil.copy(os.path.join(d, t), os.path.join(ws, t))
        p1, res = P.correr_tests(ws, tst)
        if not p1:
            for t in tst:
                try: os.remove(os.path.join(ws, t))
                except Exception: pass
            out, c = aider(ws, sol, P.prompt_fallo(sol, res)); cost += c
            for t in tst:
                shutil.copy(os.path.join(d, t), os.path.join(ws, t))
            p2, res = P.correr_tests(ws, tst)
        else:
            p2 = True
        if not p2:
            nota = res.strip().splitlines()[-1][:120] if res.strip() else ""
        hechos += 1; ok1 += int(p1); ok2 += int(p2); total += cost
        print("%s  ~$%.4f  %.0fs %s" % ("OK(1er intento)" if p1 else ("OK(2do intento)" if p2 else "MAL"), cost, time.perf_counter() - t0, nota), flush=True)
        open(csvp, "a", encoding="utf-8").write("%s,%d,%d,%.5f,%.0f,\"%s\"\n" % (nombre, p1, p2, cost, time.perf_counter() - t0, nota.replace('"', "'")))
        if total > LIMITE_USD:
            print("\nSe alcanzo el limite ($%.2f)." % LIMITE_USD); break
    if hechos:
        print("\n===== AIDER: %d ejercicios =====" % hechos)
        print("1er intento: %d/%d (%.1f%%)   hasta 2 intentos: %d/%d (%.1f%%)" % (ok1, hechos, 100.0 * ok1 / hechos, ok2, hechos, 100.0 * ok2 / hechos))
        print("Costo aprox: $%.4f total, $%.4f por ejercicio (tokens redondeados de Aider x tabla de SovNode)" % (total, total / hechos))
        print("Detalle: " + csvp)
    shutil.rmtree(work, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
