# -*- coding: utf-8 -*-
import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ)  # vive en benchmarks/ pero corre desde la raiz del proyecto
"""Corre los MISMOS 34 ejercicios (polyglot_py) con Aider real, mismo modelo, y suma el costo que reporta Aider.

Uso (PowerShell, desde la carpeta del proyecto):
    $env:ANTHROPIC_API_KEY = "tu-clave"     # la de Claude; este script NO la imprime ni la guarda
    python aider_bench.py --n 2              # ensayo barato (2 ejercicios)
    python aider_bench.py --n 12 --si        # los mismos 12 que corre poly_bench.py --n 12 (mismo orden fijo)
    python aider_bench.py --si               # los 34 (con tope de gasto --max-usd)
Por defecto usa claude-haiku-5-5 ($0.10 / $0.50 por millon, precio oficial). Otro modelo: --modelo gemini/gemini-3.6-flash --precio-in 0.75 --precio-out 3.75
Salida: benchmark_out/aider_<fecha>/AIDER_REPORTE.md y resultados.json
"""
import os, sys, re, json, time, shutil, tempfile, subprocess, argparse, datetime
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import poly_bench as P

MODELO = "anthropic/claude-haiku-5-5"
PRECIO_IN, PRECIO_OUT = 0.10, 0.50          # USD por millon de tokens (Haiku 5.5, precio oficial)
META = {}
SETTINGS_PATH = ""
LOG_DIR = ""
COST_RE = re.compile(r"Cost:\s*\$([0-9.]+)\s*message,\s*\$([0-9.]+)\s*session")


def correr_aider(cmd, ws, archivos, mensaje, meta_path, timeout=240):
    args = cmd + ["--model", MODELO, "--model-metadata-file", meta_path, "--yes-always", "--no-git",
                  "--no-auto-commits", "--no-stream", "--no-pretty", "--no-check-update",
                  "--analytics-disable", "--no-show-model-warnings", "--no-auto-lint", "--no-detect-urls",
                  "--model-settings-file", SETTINGS_PATH,
                  "--message", mensaje] + archivos
    t0 = time.time()
    print("      (Aider trabajando, hasta %ds...)" % timeout, flush=True)
    try:
        # stdin=DEVNULL: si Aider hace una pregunta, falla en vez de quedarse esperando para siempre
        r = subprocess.run(args, cwd=ws, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL,
                           env=dict(os.environ, PYTHONUTF8="1"), encoding="utf-8", errors="replace")
        out = (r.stdout or "") + "\n" + (r.stderr or "")
    except subprocess.TimeoutExpired as e:
        parcial = ((e.stdout or b"") if isinstance(e.stdout, (bytes, str)) else b"")
        parcial = parcial.decode("utf-8", "replace") if isinstance(parcial, bytes) else parcial
        print("      TIMEOUT tras %ds. Ultimas lineas de Aider:\n      | %s" % (timeout, "\n      | ".join(parcial.strip().splitlines()[-8:]) or "(sin salida)"), flush=True)
        return 0.0, "TIMEOUT"
    print("      Aider termino en %.0fs." % (time.time() - t0), flush=True)
    if LOG_DIR:
        with open(os.path.join(LOG_DIR, "aider_log.txt"), "a", encoding="utf-8") as _f:
            _f.write("\n=========== %s ===========\n%s\n" % (time.strftime("%H:%M:%S"), out))
    _malas = [l for l in out.splitlines() if re.search(r"error|exception|not found|invalid|unknown|authentication", l, re.I)]
    if _malas:
        print("      AVISOS de Aider: " + " | ".join(l.strip()[:400] for l in _malas[:3]), flush=True)
    costos = COST_RE.findall(out)
    costo = float(costos[-1][1]) if costos else 0.0   # el ultimo "session" es el acumulado de esta corrida
    return costo, out


def main():
    global MODELO, META
    ap = argparse.ArgumentParser()
    ap.add_argument("--limite", type=int, default=0, help="(igual que --n)")
    ap.add_argument("--n", type=int, default=0, help="solo los primeros N del orden fijo (el mismo de poly_bench.py)")
    ap.add_argument("--modelo", default=MODELO)
    ap.add_argument("--precio-in", type=float, default=PRECIO_IN)
    ap.add_argument("--precio-out", type=float, default=PRECIO_OUT)
    ap.add_argument("--solo", default="")
    ap.add_argument("--si", action="store_true", help="confirma el gasto")
    ap.add_argument("--max-usd", type=float, default=1.5)
    ap.add_argument("--aider-cmd", default="aider")
    a = ap.parse_args()
    MODELO = a.modelo
    META = {MODELO: {"max_input_tokens": 200000, "max_output_tokens": 64000,
                     "input_cost_per_token": a.precio_in / 1e6, "output_cost_per_token": a.precio_out / 1e6,
                     "litellm_provider": MODELO.split("/")[0], "mode": "chat"}}
    _env = "ANTHROPIC_API_KEY" if MODELO.startswith("anthropic/") else "GEMINI_API_KEY"
    if not os.environ.get(_env):
        print("Falta %s en el entorno (no la escribas en el script)." % _env); return 2
    try:
        v = subprocess.run(a.aider_cmd.split() + ["--version"], capture_output=True, text=True, timeout=60)
        print("Aider:", (v.stdout or v.stderr).strip())
    except Exception as e:
        print("No encuentro Aider (%r). Instalalo: python -m pip install aider-install ; aider-install" % (e,)); return 2
    ex = P.cargar()
    import random
    nombres = sorted(ex)
    random.Random(P.SEMILLA).shuffle(nombres)          # MISMO orden fijo que poly_bench.py
    if a.solo:
        nombres = [n for n in nombres if n in a.solo.split(",")]
    _cuantos = a.n or a.limite
    if _cuantos:
        nombres = nombres[:_cuantos]
    if not a.si and not _cuantos:
        print("Son %d ejercicios, tope $%.2f. Repite con --si para confirmar." % (len(nombres), a.max_usd)); return 0
    out_dir = os.path.join("benchmark_out", "aider_" + datetime.datetime.now().strftime("%Y%m%d_%H%M%S"))
    os.makedirs(out_dir, exist_ok=True)
    meta_path = os.path.join(tempfile.mkdtemp(prefix="aider_meta_"), "model.metadata.json")
    json.dump(META, open(meta_path, "w"))
    global SETTINGS_PATH, LOG_DIR
    LOG_DIR = out_dir
    SETTINGS_PATH = os.path.join(tempfile.mkdtemp(prefix="aider_set_"), "model.settings.yml")
    # Claude 5.x rechaza `temperature` (error de la API en la 1.a prueba): use_temperature: false. edit_format diff = el
    # que Aider usa por defecto con modelos Claude.
    open(SETTINGS_PATH, "w", encoding="utf-8").write("- name: %s\n  edit_format: diff\n  use_temperature: false\n" % MODELO)
    cmd = a.aider_cmd.split()
    res, total = [], 0.0
    for i, n in enumerate(nombres, 1):
        e = ex[n]
        ws = tempfile.mkdtemp(prefix="aider_ws_")
        try:
            for f in os.listdir(os.path.join(e["dir"], "stub")):
                shutil.copy(os.path.join(e["dir"], "stub", f), os.path.join(ws, f))
            sol = e["meta"]["solution"]
            msg = e["instr"] + "\n\nUse the above instructions to modify the supplied files: " + ", ".join(sol) + \
                  "\nKeep and implement the existing function or class stubs, they will be called from unit tests. " \
                  "Only use standard libraries, don't suggest installing any packages."
            c1, log1 = correr_aider(cmd, ws, sol, msg, meta_path)
            ok1, sal = P.verificar_tests(ws, e["dir"], e["meta"])
            c2, ok2 = 0.0, ok1
            if not ok1:
                msg2 = sal[-2500:] + "\n\nSee the testing errors above.\nThe tests are correct, don't try and change them.\nFix the code in " + ", ".join(sol) + " to resolve the errors."
                c2, log2 = correr_aider(cmd, ws, sol, msg2, meta_path)
                ok2, _ = P.verificar_tests(ws, e["dir"], e["meta"])
            costo = c1 + c2
            total += costo
            res.append(dict(ejercicio=n, pass1=ok1, pass2=ok2, costo=costo, costo_intento1=c1, costo_intento2=c2))
            print("[%2d/%d] %-28s p1=%s p2=%s  $%.4f  (acum $%.4f)" % (i, len(nombres), n, "OK" if ok1 else "NO", "OK" if ok2 else "NO", costo, total))
            if total > a.max_usd:
                print("TOPE de $%.2f superado: paro." % a.max_usd); break
        finally:
            shutil.rmtree(ws, ignore_errors=True)
    n = len(res) or 1
    p1, p2 = sum(r["pass1"] for r in res), sum(r["pass2"] for r in res)
    json.dump(res, open(os.path.join(out_dir, "resultados.json"), "w", encoding="utf-8"), indent=1)
    rep = ("# Aider real, %d ejercicios\n\nModelo: %s (precio %.2f/%.2f por MTok, segun el archivo de metadatos)\n\n"
           "- pass@1: %d/%d - pass@2: %d/%d\n- Costo total segun Aider: $%.4f ($%.4f por ejercicio)\n\n"
           "Comparar con la misma lista: python poly_bench.py --n %d --si (SovNode completo), --modo crudo (llamada cruda).\n\n"
           "Aviso: Aider puede no contar los tokens de pensamiento ni el caché; el costo es el que Aider calcula con esos precios.\n"
           % (len(res), MODELO, a.precio_in, a.precio_out, p1, len(res), p2, len(res), total, total / n, len(res)))
    open(os.path.join(out_dir, "AIDER_REPORTE.md"), "w", encoding="utf-8").write(rep)
    print("\n" + rep + "Reporte: " + os.path.join(out_dir, "AIDER_REPORTE.md"))

if __name__ == "__main__":
    sys.exit(main() or 0)
