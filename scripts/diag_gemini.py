import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ)  # vive en scripts/ pero corre desde la raiz del proyecto
"""diag_gemini.py - 1 pregunta corta para ver por que polyglot.py hizo 0 llamadas. Costo: casi $0."""
import os, sys, warnings, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import benchmark as B
for sub in ("src", os.path.join("src", "core"), os.path.join("src", "tools")):
    sys.path.insert(0, os.path.join(ROOT, sub))
warnings.filterwarnings("ignore")
os.chdir(tempfile.mkdtemp())
from orchestrator import Orchestrator
from pipeline import EventType
from wal import WriteAheadLog
orch = Orchestrator(wal=WriteAheadLog())
key = (B.API_KEY or "").strip()
print("modelo:", B.MODELO, "| clave empieza con sk-ant:", key.startswith("sk-ant"), "| largo clave:", len(key))
orch.set_cloud_backend(True, api_key=key, model_id=B.MODELO, provider=orch.CLOUD_PROVIDER_GEMINI)
orch.set_language("Español")
r = []
for ev in orch.run_turn("Responde solo la palabra: hola", web_search_fn=lambda q, l, cb=None: {}):
    r.append((str(ev.type), str(ev.payload)[:300]))
for t, p in r[-12:]:
    print(t, "->", p)
