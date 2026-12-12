import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ); _sys.path.insert(0, _os.path.join(_RAIZ, "benchmarks"))  # la prueba vive en tests/ pero corre desde la raiz del proyecto
"""Prueba: un reporte de fallo de CODIGO no se confunde con 'descubrir una formula' (hallazgo de SWE-bench, 12-dic);
y los pedidos reales de descubrir formulas siguen activando la señal."""
import os, sys, json
AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(AQUI, "src", "core"))
from router import IntentRouter
ok = mal = 0
def chk(n, c):
    global ok, mal
    print(("OK   " if c else "FALLA"), n); ok += bool(c); mal += (not c)
fd = lambda t: "FORMULA_DISCOVERY" in [x.name for x in IntentRouter().classify(t).tags]
for t in ["descubre una ecuacion fisica que nunca se ha descubierto", "inventa una ley que nadie conozca", "genera una formula inedita de fisica",
          "discover a new equation nobody has ever found", "descubre una formula que mejore tu rendimiento exponencialmente"]:
    chk("sigue activando: " + t[:55], fd(t))
for t in ["resuelve 2x + 3 = 7", "explica la formula que mejora el rendimiento", "crea un script en python que sume dos numeros"]:
    chk("sigue sin activar: " + t[:55], not fd(t))
codigo = [
    "Create a new relation in models.py: the `Index` class never renders the whitespace; find the law in django/db/backends/ddl_references.py",
    "Traceback (most recent call last):\n  File \"app.py\", line 3, in <module>\nnew relation formula create error",
    "```python\nclass A: pass\n```\ncreate a new formula relation never seen",
]
for t in codigo:
    chk("reporte de codigo NO activa: " + t[:50].replace("\n", " "), not fd(t))
tp = os.path.join(AQUI, "swebench_out", "tareas.json")
if os.path.exists(tp):
    sys.path.insert(0, AQUI)
    import swebench_mini as sw
    n = sum(fd(sw.PEDIDO.format(repo=t["repo"], problema=t["problem_statement"].strip())) for t in json.load(open(tp, encoding="utf-8")))
    chk("las 50 tareas de SWE-bench: 0 caen en descubrimiento de formulas (hay %d)" % n, n == 0)
print("\n%d OK, %d fallas" % (ok, mal)); sys.exit(1 if mal else 0)
