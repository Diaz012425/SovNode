import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ); _sys.path.insert(0, _os.path.join(_RAIZ, "benchmarks"))  # la prueba vive en tests/ pero corre desde la raiz del proyecto
import sys, types
sys.path[:0]=["src/tools","src/core","src"]
import orchestrator as O
f=O.Orchestrator._claude_apply_thinking_policy
d=types.SimpleNamespace(cloud_model_id="claude-opus-5-5", _claude_adaptive_effort=True)
b={"max_tokens":4000}; f(d,b); print("opus:", b.get("thinking"), b.get("output_config"))
d.cloud_model_id="claude-haiku-5-5"; b={"max_tokens":4000}; f(d,b); print("haiku tras opus:", b.get("thinking"), b.get("output_config"))
b={"max_tokens":4000}; d.cloud_model_id="claude-opus-5-5"; f(d,b); print("opus otra vez (flag borrado, se reaprende con un 400):", b.get("thinking"))
