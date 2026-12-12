"""PASO 1 (cuesta unos centavos): Haiku -- el "profesor" -- decide en cada pedido si SovNode deberia preguntar antes de crear.
Usa EXACTAMENTE la misma decision que la app (aclaraciones.decidir, mismo prompt). Etiqueta los pedidos nuevos y tambien
los 77 casos de bench_aclaraciones.py (para comparar a Haiku contra las etiquetas humanas).
Uso (PowerShell, en esta carpeta):   python etiquetar_con_haiku.py
La clave: la misma que SovNode guarda (panel Motor), o la variable ANTHROPIC_API_KEY. Nunca se imprime ni se guarda.
Se puede cortar y volver a correr: los pedidos ya etiquetados no se repiten (etiquetas_haiku.jsonl)."""
import os, sys, json, time, urllib.request
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI)); sys.path.insert(0, os.path.join(os.path.dirname(AQUI), "benchmarks")); sys.path.insert(0, os.path.join(os.path.dirname(AQUI), "src", "core"))
import aclaraciones as A
import bench_aclaraciones as B

MODELO = os.environ.get("SOVNODE_MODELO_ACLAR", "claude-haiku-5-5")
PRECIO_IN, PRECIO_OUT = 0.10, 0.50   # USD por millon, Haiku 5.5 con prompts de menos de 100k tokens (dic 2026)
SALIDA = os.path.join(AQUI, "etiquetas_haiku.jsonl")


def clave():
    k = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if k:
        return k
    try:
        from PyQt6.QtCore import QSettings
        st = QSettings("SovNode", "SovNode")
        return (st.value("cloud/api_key_anthropic", "", type=str) or st.value("cloud/api_key", "", type=str) or "").strip()
    except Exception:
        return ""


KEY = clave()
if not KEY:
    sys.exit("No encontre la clave de Anthropic de SovNode (panel Motor). Guardala ahi o define ANTHROPIC_API_KEY.")
tok = {"in": 0, "out": 0}


def llamar(sistema, usuario):
    body = json.dumps({"model": MODELO, "max_tokens": 800, "system": sistema, "messages": [{"role": "user", "content": usuario}]}).encode()
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=body, headers={
        "x-api-key": KEY, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        d = json.loads(r.read())
    tok["in"] += d.get("usage", {}).get("input_tokens", 0); tok["out"] += d.get("usage", {}).get("output_tokens", 0)
    return "".join(b.get("text", "") for b in d.get("content", []))


hechos = set()
if os.path.exists(SALIDA):
    for l in open(SALIDA, encoding="utf-8"):
        try:
            hechos.add(json.loads(l)["texto"])
        except Exception:
            pass
nuevos = [l.strip() for l in open(os.path.join(AQUI, "pedidos_nuevos.txt"), encoding="utf-8") if l.strip()]
todos = [(t, "nuevo") for t in nuevos] + [(t, "oro") for t, _ in B.CASOS]
pend = [(t, g) for t, g in todos if t not in hechos]
print(f"{len(todos)} pedidos ({len(nuevos)} nuevos + {len(B.CASOS)} de oro); faltan {len(pend)}. Modelo: {MODELO}")
inservibles = 0
with open(SALIDA, "a", encoding="utf-8") as f:
    for i, (t, g) in enumerate(pend, 1):
        t0 = time.time()
        try:
            r = A.decidir(t, llamar)
        except Exception as e:
            print("  error de red, se salta (vuelve a correr el script luego):", str(e)[:80]); continue
        ms = int((time.time() - t0) * 1000)
        if r is None:
            inservibles += 1
        f.write(json.dumps({"texto": t, "grupo": g, "pregunta": None if r is None else bool(r), "ms": ms}, ensure_ascii=False) + "\n"); f.flush()
        if i % 20 == 0 or i == len(pend):
            costo = (tok["in"] * PRECIO_IN + tok["out"] * PRECIO_OUT) / 1e6
            print(f"  {i}/{len(pend)}  costo estimado hasta ahora: ${costo:.4f}")
costo = (tok["in"] * PRECIO_IN + tok["out"] * PRECIO_OUT) / 1e6
print(f"\nListo. Respuestas inservibles: {inservibles}. Tokens: {tok['in']} entrada, {tok['out']} salida. Costo ESTIMADO: ${costo:.4f} (el real esta en tu consola de Anthropic).")
print("Siguiente paso: python entrenar_y_medir.py")
