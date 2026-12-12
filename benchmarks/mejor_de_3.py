import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ)  # vive en benchmarks/ pero corre desde la raiz del proyecto
"""¿El MEJOR de 3 paginas de Haiku le gana a UNA pagina de Sonnet? (6-dic-2026)
Uso, despues de generar y medir las dos corridas con bench_paginas.py:
    python mejor_de_3.py bench_paginas_out/haiku_x3 bench_paginas_out/sonnet_x1
Imprime, por pedido: nota de la 1a de Haiku, nota de la mejor de 3 (elegida por la nota automatica), nota de Sonnet y costos.
Ademas escribe bench_paginas_out/ciego.html: las capturas de 'la mejor de Haiku' contra Sonnet, lado al azar y SIN nombre,
para que TU elijas cual se ve mejor (la nota automatica solo cuenta defectos objetivos, no gusto)."""
import os, sys, json, random, re, html

if len(sys.argv) < 3:
    sys.exit(__doc__)
dir_h, dir_s = sys.argv[1], sys.argv[2]
def cargar(d):
    r = json.load(open(os.path.join(d, "resultados.json"), encoding="utf-8"))["paginas"]
    g = json.load(open(os.path.join(d, "gastos.json"), encoding="utf-8"))
    return r, g
rh, gh = cargar(dir_h)
rs, gs = cargar(dir_s)
grupos = {}
for nom, e in rh.items():
    base = re.sub(r"__\d+$", "", nom)
    grupos.setdefault(base, []).append((nom, e))
filas, pares = [], []
tot = {"h1": 0.0, "h3": 0.0, "s": 0.0}
notas = {"h1": [], "h3": [], "s": []}
for base in sorted(grupos):
    if base not in rs:
        continue
    reps = sorted(grupos[base])
    costo3 = sum(gh["paginas"].get(n, {}).get("costo", e.get("costo", 0)) or 0 for n, e in reps)
    primera = reps[0][1]
    mejor_nom, mejor = max(reps, key=lambda x: (x[1].get("nota", 0), -x[1].get("salida_tok", 0)))
    s = rs[base]
    cs = gs["paginas"].get(base, {}).get("costo", s.get("costo", 0)) or 0
    c1 = gh["paginas"].get(reps[0][0], {}).get("costo", primera.get("costo", 0)) or 0
    tot["h1"] += c1; tot["h3"] += costo3; tot["s"] += cs
    notas["h1"].append(primera.get("nota", 0)); notas["h3"].append(mejor.get("nota", 0)); notas["s"].append(s.get("nota", 0))
    filas.append("%-12s Haiku 1a: %5.1f | mejor de %d: %5.1f (%s) | Sonnet: %5.1f || costo Haiku x%d $%.4f  Sonnet $%.4f"
                 % (base, primera.get("nota", 0), len(reps), mejor.get("nota", 0), mejor_nom, s.get("nota", 0), len(reps), costo3, cs))
    pares.append((base, os.path.join(os.path.basename(os.path.normpath(dir_h)), mejor_nom + "_compu_completa.png"),
                  os.path.join(os.path.basename(os.path.normpath(dir_s)), base + "_compu_completa.png")))
if not filas:
    sys.exit("No hay pedidos en comun entre las dos carpetas (¿las mediste con 'bench_paginas.py medir'?).")
print("\n".join(filas))
m = lambda xs: sum(xs) / len(xs)
print("\nNota media  -> Haiku (1 pagina): %.1f | Haiku (mejor de 3): %.1f | Sonnet: %.1f" % (m(notas["h1"]), m(notas["h3"]), m(notas["s"])))
print("Costo total -> Haiku (1 pagina): $%.4f | Haiku (3 paginas): $%.4f | Sonnet: $%.4f" % (tot["h1"], tot["h3"], tot["s"]))
if tot["s"]:
    print("El mejor de 3 de Haiku cuesta el %.0f%% de Sonnet." % (100 * tot["h3"] / tot["s"]))
print("OJO: la nota es automatica (defectos objetivos), no gusto. Mira bench_paginas_out/ciego.html y vota tu.")

random.seed()
items = []
for base, ph, ps in pares:
    izq_es_h = random.random() < 0.5
    a, b = (ph, ps) if izq_es_h else (ps, ph)
    items.append({"base": base, "a": a.replace("\\", "/"), "b": b.replace("\\", "/"), "h": "a" if izq_es_h else "b"})
pagina = """<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Comparacion a ciegas</title><style>
body{font-family:system-ui,sans-serif;margin:0;background:#111;color:#eee}header{padding:16px 20px;position:sticky;top:0;background:#111;border-bottom:1px solid #333;z-index:2}
.par{display:none;padding:16px 20px}.par.on{display:block}.lados{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.lado{background:#1c1c1c;border-radius:10px;padding:10px}.lado img{width:100%;max-height:75vh;object-fit:cover;object-position:top;border-radius:6px;cursor:zoom-in}
button{font:inherit;padding:10px 18px;border-radius:8px;border:0;background:#2d6cdf;color:#fff;cursor:pointer;margin-top:10px}
button.neutro{background:#444}#fin{display:none;padding:20px}
</style></head><body><header><b>¿Cual pagina se ve mejor?</b> No sabes cual es de que modelo. Pedido <span id="n">1</span> de <span id="t"></span>.
Haz clic en una imagen para verla completa.</header>
<div id="pares"></div><div id="fin"></div>
<script>
const ITEMS = """ + json.dumps(items) + """;
const votos = [];
const cont = document.getElementById("pares");
document.getElementById("t").textContent = ITEMS.length;
ITEMS.forEach((it, i) => {
  const d = document.createElement("div"); d.className = "par" + (i === 0 ? " on" : "");
  d.innerHTML = `<h3>${it.base}</h3><div class="lados">
    <div class="lado"><b>A</b><a href="${it.a}" target="_blank"><img src="${it.a}" alt="A"></a><br><button data-v="a">Gana A</button></div>
    <div class="lado"><b>B</b><a href="${it.b}" target="_blank"><img src="${it.b}" alt="B"></a><br><button data-v="b">Gana B</button></div></div>
    <button class="neutro" data-v="=">Empate</button>`;
  d.querySelectorAll("button").forEach((btn) => btn.onclick = () => votar(i, btn.dataset.v));
  cont.appendChild(d);
});
function votar(i, v) {
  votos[i] = v;
  cont.children[i].classList.remove("on");
  if (i + 1 < ITEMS.length) { cont.children[i + 1].classList.add("on"); document.getElementById("n").textContent = i + 2; window.scrollTo(0, 0); return; }
  let h = 0, s = 0, e = 0; const filas = [];
  ITEMS.forEach((it, k) => { const w = votos[k]; const quien = w === "=" ? "empate" : (w === it.h ? "Haiku (mejor de 3)" : "Sonnet");
    if (quien === "empate") e++; else if (quien === "Sonnet") s++; else h++; filas.push(`<li>${it.base}: ${quien}</li>`); });
  const f = document.getElementById("fin"); f.style.display = "block";
  f.innerHTML = `<h2>Resultado</h2><p>Haiku (mejor de 3): <b>${h}</b> &nbsp; Sonnet: <b>${s}</b> &nbsp; Empates: <b>${e}</b></p><ul>${filas.join("")}</ul><p>Pega este resultado en el chat.</p>`;
}
</script></body></html>"""
salida = os.path.join(os.path.dirname(os.path.normpath(dir_h)), "ciego.html")
open(salida, "w", encoding="utf-8").write(pagina)
print("Comparacion a ciegas:", salida)
