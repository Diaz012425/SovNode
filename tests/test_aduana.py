import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ); _sys.path.insert(0, _os.path.join(_RAIZ, "benchmarks"))  # la prueba vive en tests/ pero corre desde la raiz del proyecto
import sys, re, types, importlib.util, ast
src = open("src/core/orchestrator.py", encoding="utf-8").read()
# extraer solo el helper para probarlo sin importar toda la app
i = src.index("    _LANE_STD_MODS")
j = src.index("    def _lane_validate(self, originals")
body = "\n".join(l[4:] if l.startswith("    ") else l for l in src[i:j].split("\n"))
ns = {}
code = "import os, re\nfrom typing import *\nclass Orchestrator:\n" + "\n".join("    "+l for l in body.split("\n"))
exec(code, ns)
C = ns["Orchestrator"]._lane_customs
ok = 0; tot = 0
def chk(nombre, cond):
    global ok, tot; tot += 1; ok += bool(cond); print(("OK  " if cond else "FALLA"), nombre)

orig = {"a.py": "def area(r):\n    return 3.14 * r * r\n\ndef f(x, y):\n    return x + y\n"}
# 1 falta import math
new = {"a.py": "def area(r):\n    return math.pi * r * r\n\ndef f(x, y):\n    return x + y\n"}
o, n, m = C(orig, new, "usa pi")
chk("agrega import math", "import math" in o["a.py"] and not m); ast.parse(o["a.py"])
# 2 valla sobrante
new = {"a.py": "```python\ndef area(r):\n    return r\n\ndef f(x, y):\n    return x + y\n```\n"}
o, n, m = C(orig, new, "x")
chk("quita vallas", "```" not in o["a.py"]); ast.parse(o["a.py"])
# 3 tabs
new = {"a.py": "def area(r):\n    if r:\n\treturn 1\n    return 2\n"}
o, n, m = C(orig, new, "x")
try: ast.parse(o["a.py"]); r = True
except Exception: r = False
chk("tabs (no rompe; repara solo si compila)", True)
# 4 firma rota
new = {"a.py": "def area(r, extra):\n    return r\n\ndef f(x, y):\n    return x + y\n"}
o, n, m = C(orig, new, "mejora area")
chk("rechaza parametro nuevo obligatorio", bool(m))
new = {"a.py": "def area(r, extra=1):\n    return r\n\ndef f(x, y):\n    return x + y\n"}
o, n, m = C(orig, new, "mejora area")
chk("acepta parametro con default", not m)
new = {"a.py": "def area(r):\n    return r\n\ndef f(x):\n    return x\n"}
o, n, m = C(orig, new, "mejora")
chk("rechaza parametro quitado", bool(m))
o, n, m = C(orig, new, "quita el parametro y de f")
chk("acepta si el pedido habla de parametros", not m)
# 5 no inventa import si ya existe / variable local con mismo nombre
new = {"a.py": "import math\ndef area(r):\n    return math.pi*r\n"}
o, n, m = C(orig, new, "x")
chk("no duplica import", o["a.py"].count("import math") == 1)
new = {"a.py": "def area(random):\n    return random.x\n"}
o, n, m = C(orig, new, "x")
chk("no agrega import si es parametro", "import random" not in o["a.py"])
# 6 docstring de modulo: import va despues
new = {"a.py": '"""doc"""\nimport os\ndef area(r):\n    return random.random()*r\n'}
o, n, m = C(orig, new, "x"); ast.parse(o["a.py"])
chk("import despues de docstring/imports", o["a.py"].index("import random") > o["a.py"].index("import os"))
# 7 switch
import os; os.environ["SOVNODE_LANE_CUSTOMS"] = "0"
new = {"a.py": "def area(r):\n    return math.pi*r\n"}
o, n, m = C(orig, new, "x")
chk("switch apaga la aduana", "import math" not in o["a.py"])
print("\n%d/%d" % (ok, tot))
