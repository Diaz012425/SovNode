# -*- coding: utf-8 -*-
import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ)  # vive en scripts/ pero corre desde la raiz del proyecto
"""Diagnostico de UNA sola corrida con Opus 5.5: corre grande_3d sin reintento, guarda el registro de llamadas y
explica en espanol que paso en cada llamada (pensamiento, tope de salida, costo). Gasta como maximo ~$0.15-0.30.
Uso:  python diag_opus.py            (escenario por defecto: grande_3d)
      python diag_opus.py grande_menu
El resultado tambien queda en benchmark_out/diag_opus_<fecha>.txt (Claude puede leerlo desde tu carpeta)."""
import os, sys, json, time, subprocess

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
esc = sys.argv[1] if len(sys.argv) > 1 else "grande_3d"
os.makedirs(os.path.join(AQUI, "logs"), exist_ok=True)
os.makedirs(os.path.join(AQUI, "benchmark_out"), exist_ok=True)
log = os.path.join(AQUI, "logs", "diag_opus_calls.jsonl")
if os.path.exists(log):
    os.remove(log)
env = dict(os.environ)
_sobras = {k: v for k, v in os.environ.items() if k.startswith("SOVNODE_") and k not in ("SOVNODE_CALL_LOG",)}
if _sobras:
    print("AVISO: tu ventana tiene variables SOVNODE_ puestas (se quitan SOLO para esta prueba, salvo la clave): " +
          ", ".join("%s=%s" % (k, ("***" if "KEY" in k.upper() else v)) for k, v in _sobras.items()))
    for k in list(env):
        if k.startswith("SOVNODE_") and "KEY" not in k.upper():
            env.pop(k)
env["SOVNODE_CLAUDE_MODEL"] = "claude-opus-5-5"
env["SOVNODE_SIN_TOPE_COSTO"] = "1"   # el tope de $0.12 del escenario es para Haiku; con Opus solo se quiere VER el costo real
env["SOVNODE_CALL_LOG"] = log
print("Corriendo %s con Opus 5.5 UNA vez, sin reintento (gasto maximo esperado: unos 15-30 centavos)..." % esc)
r = subprocess.run([sys.executable, os.path.join(AQUI, "benchmarks", "regresion.py"), "--solo", esc, "--sin-reintento"], env=env,
                   capture_output=True, text=True, cwd=AQUI)
out = []
def P(*a):
    t = " ".join(str(x) for x in a); print(t); out.append(t)

P("=== SALIDA DE LA PRUEBA ===")
for l in (r.stdout or "").splitlines()[-12:]:
    P(l)
rows = []
if os.path.exists(log):
    for l in open(log, encoding="utf-8", errors="ignore"):
        try: rows.append(json.loads(l))
        except Exception: pass
P("\n=== LLAMADAS A LA API (%d) ===" % len(rows))
tot = 0.0
PIN, POUT = 4.0, 20.0
trunc = 0; think_big = 0; sin_param = 0
for i, x in enumerate(rows, 1):
    vis = x.get("visible_out_tok") or 0; th = x.get("thinking_tok") or 0
    cost = ((x.get("in_tok") or 0) * PIN + (x.get("cache_read_tok") or 0) * PIN * 0.05 + (x.get("cache_creation_tok") or 0) * PIN * 1.25 + (vis + th) * POUT) / 1e6
    tot += cost
    P("%2d) %-22s tope_enviado=%-5s salida=%-5s pensamiento=%-5s fin=%-10s $%.3f %s" % (
        i, x.get("label"), x.get("req_max_tokens"), vis, th, x.get("finish_reason"), cost, ",".join(x.get("flags") or [])))
    _txt = sum((b.get("est_tok") or 0) for b in (x.get("resp_blocks") or []) if b.get("type") == "text")
    _tool_ok = sum((b.get("est_tok") or 0) for b in (x.get("resp_blocks") or []) if b.get("type") == "tool_use")
    P("     reparto de la salida (exacto del API): pensamiento=%s | texto~%s | herramienta guardada~%s | NO GUARDADO (contenido cortado)~%s" % (
        x.get("thinking_tok"), _txt, _tool_ok, max(0, (x.get("usage_full") or {}).get("output_tokens", vis) - (x.get("thinking_tok") or 0) - _txt - _tool_ok) if x.get("finish_reason") == "max_tokens" else 0))
    P("     param_pensamiento=%s | llaves=%s | bloques=%s" % (x.get("req_thinking_param"), [k for k in (x.get("req_body_keys") or []) if k in ("thinking", "output_config")], x.get("resp_block_counts")))
    if x.get("finish_reason") == "max_tokens": trunc += 1
    if vis and th / max(vis, 1) > 0.5: think_big += 1
    if not x.get("req_thinking_param"): sin_param += 1
P("\nCosto estimado de estas llamadas: $%.3f" % tot)
P("\n=== DIAGNOSTICO ===")
if not rows:
    P("No hay registro de llamadas: la prueba no llego a la API (mira la salida de arriba).")
else:
    P("- Llamadas cortadas por el tope de salida (max_tokens): %d de %d" % (trunc, len(rows)))
    P("- Llamadas donde el pensamiento ocupo mas de la mitad de la salida: %d" % think_big)
    P("- Llamadas SIN parametro de pensamiento enviado: %d" % sin_param)
    if think_big:
        P("  => CAUSA 1: el pensamiento oculto de Opus se come el presupuesto de salida. Falta limitarlo (esfuerzo mas bajo / subir el tope solo para Opus).")
    if trunc and not think_big:
        P("  => CAUSA 2: el codigo pedido no cabe en el tope; hay que subir el techo para reescrituras.")
    if sin_param:
        P("  => El arreglo de pensamiento adaptativo NO se esta aplicando en esas llamadas.")
    if not trunc and not think_big:
        P("  => No se vio el fallo en esta corrida (puede ser variabilidad); repetir si el costo fue alto.")
    resumen = [x.get("label") for x in rows]
    P("- Secuencia de llamadas: " + " > ".join(map(str, resumen)))
fn = os.path.join(AQUI, "benchmark_out", "diag_opus_%s.txt" % time.strftime("%Y%m%d_%H%M%S"))
open(fn, "w", encoding="utf-8").write("\n".join(out))
print("\nGuardado en: " + fn)
