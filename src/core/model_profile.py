"""
model_profile.py - Perfil del modelo LOCAL elegido (Ollama).

Hoy el perfil solo describe el modelo y deja `overrides` vacio: eso significa "comportamiento
identico al de siempre". Los ajustes propios del modo local (prompt corto, sin herramientas JSON,
formato de parches, techos de salida) se iran agregando aqui UNO POR UNO, midiendo cada uno.
Interruptor: SOVNODE_LOCAL_MODEL_SELECT=0 desactiva la seleccion de modelo local.
"""
import json
import re
import urllib.request
from dataclasses import dataclass, field
from typing import Dict, List

_SIZE_RE = re.compile(r"(?<![\w.])(\d+(?:\.\d+)?)\s*b(?![a-z])", re.I)
COMPACT_MAX_B = 4.0       # modelos de 4B o menos se tratan como "compactos" (SUPUESTO, por medir)


@dataclass(frozen=True)
class LocalProfile:
    model: str
    size_b: float = 0.0          # 0 = no se pudo deducir del nombre
    compact: bool = False
    overrides: Dict[str, object] = field(default_factory=dict)   # vacio = igual que hoy


def guess_size_b(model: str) -> float:
    m = _SIZE_RE.search((model or "").split("/")[-1])
    try:
        return float(m.group(1)) if m else 0.0
    except Exception:
        return 0.0


def profile_for_local(model: str) -> LocalProfile:
    size = guess_size_b(model)
    return LocalProfile(model=(model or "").strip(), size_b=size, compact=bool(0 < size <= COMPACT_MAX_B))


def list_ollama_models(endpoint: str = "http://localhost:11434", timeout: float = 1.5) -> List[str]:
    """Nombres de los modelos instalados en Ollama (sin los de embeddings). [] si Ollama no responde."""
    try:
        with urllib.request.urlopen(endpoint.rstrip("/") + "/api/tags", timeout=timeout) as r:
            data = json.loads(r.read().decode("utf-8"))
        names = [m.get("name", "") for m in data.get("models", [])]
        return sorted(n for n in names if n and "embed" not in n.lower())
    except Exception:
        return []
