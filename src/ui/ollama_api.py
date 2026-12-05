"""
ollama_api.py - Llamadas simples a la API de Ollama para el panel "Modelos locales":
listar instalados, ver cuales estan cargados en memoria, borrar e instalar (con progreso).
Sin PyQt: se puede probar aparte. Nunca lanza; devuelve (ok, mensaje).
"""
import json
import re
from typing import Callable, Dict, List, Set, Tuple

import requests

BASE = "http://localhost:11434"
_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._\-/]*(:[A-Za-z0-9._\-]+)?$")


def valid_model_name(name: str) -> bool:
    return bool(name) and len(name) <= 120 and bool(_NAME_RE.match(name.strip()))


def human_size(n: int) -> str:
    n = float(n or 0)
    if n >= 1e9:
        return "%.1f GB" % (n / 1e9)
    if n >= 1e6:
        return "%d MB" % round(n / 1e6)
    return "%d KB" % round(n / 1e3) if n else "-"


def list_installed(base: str = BASE, timeout: float = 4.0) -> List[Dict]:
    """[{name, size}] ordenado por nombre; [] si Ollama no responde."""
    try:
        data = requests.get(base + "/api/tags", timeout=timeout).json()
        out = [{"name": m.get("name", ""), "size": int(m.get("size", 0) or 0)} for m in data.get("models", [])]
        return sorted((m for m in out if m["name"]), key=lambda m: m["name"].lower())
    except Exception:
        return []


def list_loaded(base: str = BASE, timeout: float = 2.0) -> Set[str]:
    try:
        data = requests.get(base + "/api/ps", timeout=timeout).json()
        return {m.get("name", "") for m in data.get("models", [])}
    except Exception:
        return set()


def delete_model(name: str, base: str = BASE, timeout: float = 30.0) -> Tuple[bool, str]:
    try:
        r = requests.delete(base + "/api/delete", json={"model": name}, timeout=timeout)
        if r.status_code == 200:
            return True, "Modelo %s desinstalado." % name
        return False, "No se pudo desinstalar %s (HTTP %d)." % (name, r.status_code)
    except Exception as exc:
        return False, "No se pudo desinstalar %s: %s" % (name, exc)


def pull_model(name: str, on_progress: Callable[[str, int], None], cancelled: Callable[[], bool] = lambda: False,
               base: str = BASE) -> Tuple[bool, str]:
    """Instala `name`. on_progress(texto, porcentaje 0-100 o -1 si no se sabe)."""
    if not valid_model_name(name):
        return False, "Nombre de modelo no valido."
    try:
        with requests.post(base + "/api/pull", json={"model": name, "stream": True}, stream=True, timeout=(5, 600)) as r:
            if r.status_code != 200:
                return False, "Ollama rechazo la descarga (HTTP %d). Revisa el nombre del modelo." % r.status_code
            for line in r.iter_lines():
                if cancelled():
                    return False, "Descarga cancelada."
                if not line:
                    continue
                try:
                    ev = json.loads(line.decode("utf-8", "replace"))
                except Exception:
                    continue
                if ev.get("error"):
                    return False, str(ev["error"])
                total, done = int(ev.get("total", 0) or 0), int(ev.get("completed", 0) or 0)
                pct = int(done * 100 / total) if total else -1
                on_progress(str(ev.get("status", "")), pct)
                if ev.get("status") == "success":
                    return True, "Modelo %s instalado." % name
        return True, "Modelo %s instalado." % name
    except Exception as exc:
        return False, "No se pudo instalar %s: %s" % (name, exc)
