# -*- coding: utf-8 -*-
import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ)  # vive en benchmarks/ pero corre desde la raiz del proyecto
"""
polyglot.py - Adaptador de SovNode al conjunto "Aider Polyglot" (solo los 34 ejercicios de Python, de Exercism).

USO (en la misma carpeta que benchmark.py; la API key se lee de benchmark.py):
    python polyglot.py            -> corre hasta gastar LIMITE_USD (o hasta terminar los 34)
    python polyglot.py anagrama   -> (opcional) solo ejercicios cuyo nombre contenga ese texto

HONESTIDAD SOBRE LA COMPARACION:
  * Los ejercicios y las pruebas (tests) son los REALES del repositorio Aider-AI/polyglot-benchmark.
  * El "arnes" (como se le entrega el ejercicio al modelo y como se reintenta) es MIO, inspirado en el de Aider,
    NO es el oficial. Por eso el numero NO es oficialmente comparable con el ranking de Aider; sirve como
    referencia aproximada. Se reportan 'intento 1' e 'intento 2' por separado.
  * El costo sale de la tabla de precios de SovNode, no de una factura.
"""
import os, sys, json, time, random, shutil, subprocess, tempfile, warnings

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import benchmark as B            # reutiliza API_KEY, MODELO, PRESUPUESTO y el calculo de costo

ESFUERZO = 4                     # techo de salida de SovNode: 1=Bajo(~1200 tok/llamada), 2=Medio, 4=Alto, 8=Extra. Aqui 4 (antes se uso 1 y truncaba)
LIMITE_USD = 1.50                # se detiene solo al pasar de esto
INTENTOS = 2                     # 1 = solo primer intento; 2 = si falla, se le muestra el error de las pruebas y reintenta
SEMILLA = 7                      # orden aleatorio fijo: si se corta por presupuesto, la muestra no esta sesgada por el alfabeto
REPO = os.path.join(B.OUT, "polyglot-benchmark", "python", "exercises", "practice")


def _rd(p):
    try:
        return open(p, encoding="utf-8").read()
    except Exception:
        return ""


def cargar(nombre):
    d = os.path.join(REPO, nombre)
    cfg = json.loads(_rd(os.path.join(d, ".meta", "config.json")) or "{}")
    sol = cfg.get("files", {}).get("solution", [])
    tst = cfg.get("files", {}).get("test", [])
    intro = _rd(os.path.join(d, ".docs", "introduction.md"))
    instr = _rd(os.path.join(d, ".docs", "instructions.md"))
    ap = _rd(os.path.join(d, ".docs", "instructions.append.md"))
    return d, sol, tst, "\n\n".join(x for x in (intro, instr, ap) if x.strip())


def prompt_oficial(sol, instr):
    # Plantillas de aider/benchmark/prompts.py (parafraseadas de la lectura del repo; ver nota abajo)
    return (instr + "\n\n####\n\nUse the above instructions to modify the supplied files: " + ", ".join(sol) +
            "\nDon't change the names of existing functions or classes, as they may be referenced from other code like unit tests, etc."
            "\nOnly use standard libraries, don't suggest installing any packages.")


def prompt_fallo(sol, salida):
    return (salida + "\n\n####\n\nSee the testing errors above.\nThe tests are correct, don't try and change them.\nFix the code in " +
            ", ".join(sol) + " to resolve the errors.")


ETIQ = []


def correr_tests(ws, tests):
    try:
        p = subprocess.run([sys.executable, "-m", "pytest", "-q", "--no-header", "-p", "no:cacheprovider"] + tests,
                           cwd=ws, capture_output=True, text=True, timeout=180)
        out = (p.stdout or "") + (p.stderr or "")
        return p.returncode == 0, out[-6000:]
    except subprocess.TimeoutExpired:
        return False, "TIMEOUT: las pruebas tardaron mas de 3 minutos (posible bucle infinito)."


def main():
    global REPO
    args = [a for a in sys.argv[1:] if a != "--inedito"]
    etiqueta = "polyglot"
    if "--inedito" in sys.argv:
        REPO = os.path.join(B.OUT, "inedito")      # 20 tareas nuevas, escritas para esta prueba (no son publicas)
        etiqueta = "inedito"
    filtro = args[0].lower() if args else ""
    if not os.path.isdir(REPO):
        print("No encuentro los ejercicios en:\n  " + REPO + "\nDescargalos con:\n  git clone --depth 1 https://github.com/Aider-AI/polyglot-benchmark.git benchmark_out/polyglot-benchmark")
        return 2
    try:
        import pytest  # noqa
    except Exception:
        print("Falta pytest. Instalalo con:   python -m pip install pytest")
        return 2
    key = (B.API_KEY or os.environ.get("GEMINI_API_KEY") or "").strip()
    if not key:
        print("Falta la API key en benchmark.py")
        return 2
    nombres = sorted(n for n in os.listdir(REPO) if os.path.isdir(os.path.join(REPO, n)))
    random.Random(SEMILLA).shuffle(nombres)
    if filtro:
        nombres = [n for n in nombres if filtro in n]

    work = tempfile.mkdtemp(prefix="sovnode_poly_")
    call_log = os.path.join(work, "cloud_calls.jsonl")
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
    orch.set_cloud_output_budget(int(ESFUERZO))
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

    def turn(text):
        n0 = B._n_lines(call_log)
        ans = []
        err = ""
        for intento in range(10):                       # 503/429 = Google saturado: esperar y reintentar
            ans, err = [], ""
            for ev in B._quiet(orch.run_turn(text, web_search_fn=lambda q, l, cb=None: {})):
                if ev.type == EventType.TOKEN:
                    p = ev.payload
                    ans.append(p[0] if isinstance(p, (tuple, list)) and p else str(p))
                elif ev.type == EventType.DONE and isinstance(ev.payload, dict) and ev.payload.get("error"):
                    err = str(ev.payload["error"])
            if err and ("HTTP 503" in err or "HTTP 429" in err) and intento < 9:
                espera = min(20 * (intento + 1), 120)
                print("\n   (Google saturado, espero %ds y reintento %d/9)" % (espera, intento + 1), end="", flush=True)
                time.sleep(espera)
                continue
            break
        if err and not "".join(ans).strip():
            ans = [err if "Gemini API devolvi" in err else "[ERROR] Gemini API devolvi " + err]
        rows = B._read_rows(call_log, n0)
        cost = sum((B._call_cost(r, orch) or 0) for r in rows)
        ETIQ.extend("%s(in=%s,out=%s,%s)" % (r.get("label"), r.get("in_tok"), r.get("visible_out_tok"), r.get("finish_reason")) for r in rows)
        return "".join(ans), len(rows), cost

    os.makedirs(B.OUT, exist_ok=True)
    stamp = time.strftime("%Y%m%d_%H%M%S")
    csvp = os.path.join(B.OUT, "%s_%s.csv" % (etiqueta, stamp))
    open(csvp, "w", encoding="utf-8").write("ejercicio,intento1,intento2,llamadas,costo_usd,segundos,nota\n")
    print("Motor: %s - modelo: %s - esfuerzo: %d - ejercicios: %d - limite: $%.2f - intentos: %d\n" % (motor, model, ESFUERZO, len(nombres), LIMITE_USD, INTENTOS), flush=True)

    t_ini = time.time()
    total, hechos, ok1, ok2, parar = 0.0, 0, 0, 0, False
    for nombre in nombres:
        d, sol, tst, instr = cargar(nombre)
        if not sol or not tst:
            continue
        for f in os.listdir(ws):
            fp = os.path.join(ws, f)
            shutil.rmtree(fp, ignore_errors=True) if os.path.isdir(fp) else os.remove(fp)
        for s in sol:
            txt = _rd(os.path.join(d, s))
            open(os.path.join(ws, s), "w", encoding="utf-8").write(txt)
            try:
                orch.index_document_for_rag(s, txt)
            except Exception:
                pass
        try:
            orch.clear_conversation_memory()
        except Exception:
            pass
        print("[%d/%d] %s ... " % (hechos + 1, len(nombres), nombre), end="", flush=True)
        t0 = time.perf_counter()
        calls, cost, nota = 0, 0.0, ""
        del ETIQ[:]
        prompt = prompt_oficial(sol, instr)
        p1 = p2 = False
        try:
            ans, n, c = turn(prompt)
            calls += n; cost += c
            if "[ERROR] Gemini API devolvi" in ans:
                print("\nSE DETUVO: error de la API (no es fallo de SovNode): " + ans[:200]); parar = True; break
            for t in tst:                                  # copiar las pruebas reales justo antes de correrlas
                shutil.copy(os.path.join(d, t), os.path.join(ws, t))
            p1, out = correr_tests(ws, tst)
            if not p1 and INTENTOS >= 2:
                for t in tst:
                    try: os.remove(os.path.join(ws, t))
                    except Exception: pass
                ans, n, c = turn(prompt_fallo(sol, out))
                calls += n; cost += c
                if "[ERROR] Gemini API devolvi" in ans:
                    print("\nSE DETUVO: error de la API: " + ans[:200]); parar = True; break
                for t in tst:
                    shutil.copy(os.path.join(d, t), os.path.join(ws, t))
                p2, out = correr_tests(ws, tst)
            else:
                p2 = p1
            if not p2:
                nota = out.strip().splitlines()[-1][:120] if out.strip() else ""
        except KeyboardInterrupt:
            print("interrumpido"); parar = True; break
        except Exception as e:
            nota = "error: " + repr(e)[:120]
        seg = time.perf_counter() - t0
        hechos += 1; ok1 += int(p1); ok2 += int(p2); total += cost
        print("%s  $%.4f  %d llamadas  %.0fs %s" % ("OK(1er intento)" if p1 else ("OK(2do intento)" if p2 else "MAL"), cost, calls, seg, nota), flush=True)
        if calls >= 3:
            print("     llamadas: " + " | ".join(ETIQ), flush=True)
        open(csvp, "a", encoding="utf-8").write("%s,%d,%d,%d,%.5f,%.0f,\"%s\"\n" % (nombre, p1, p2, calls, cost, seg, nota.replace('"', "'")))
        if total > LIMITE_USD:
            print("\nSe alcanzo el limite de costo ($%.2f)." % LIMITE_USD); break
    if hechos:
        print("\n===== RESULTADO (%d ejercicios de Python, %s, arnes propio) =====" % (hechos, "tareas ineditas escritas para esta prueba" if etiqueta == "inedito" else "Aider Polyglot"))
        print("Correctos al 1er intento: %d/%d (%.1f%%)" % (ok1, hechos, 100.0 * ok1 / hechos))
        if INTENTOS >= 2:
            print("Correctos con hasta 2 intentos: %d/%d (%.1f%%)" % (ok2, hechos, 100.0 * ok2 / hechos))
        print("Costo medido: $%.4f en total, $%.4f por ejercicio (tabla de precios de SovNode, no factura)" % (total, total / hechos))
        print("Detalle: " + csvp)
        import hashlib
        try:
            h = hashlib.sha1(open(os.path.join(ROOT, "src", "core", "orchestrator.py"), "rb").read()).hexdigest()[:10]
        except Exception:
            h = "?"
        resumen = dict(fecha=stamp, modelo=model, esfuerzo=int(ESFUERZO), ejercicios=hechos, tries=INTENTOS, semilla=SEMILLA,
                       pass_rate_1=round(100.0 * ok1 / hechos, 1), pass_rate_2=round(100.0 * ok2 / hechos, 1),
                       total_cost_usd=round(total, 4), cost_per_case_usd=round(total / hechos, 4),
                       seconds_per_case=round((time.time() - t_ini) / hechos, 1), orchestrator_sha1=h,
                       nota="arnes propio alineado a Aider (ver cabecera de polyglot.py); costo = tabla de SovNode, no factura")
        jp = csvp.replace(".csv", "_resumen.json")
        json.dump(resumen, open(jp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        print("Resumen reproducible: " + jp)
    shutil.rmtree(work, ignore_errors=True)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\nDetenido por ti.")
