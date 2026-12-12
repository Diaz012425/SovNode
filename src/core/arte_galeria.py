# -*- coding: utf-8 -*-
"""arte_galeria.py -- Seccion "Arte" de SovNode: guarda lo que SovNode crea (paginas, juegos, scripts, imagenes) para
abrirlo despues, sin buscar en carpetas. Cada pieza se COPIA a arte/<id>/ y se anota en arte/indice.json.
Sin dependencias de la interfaz (se puede probar sola)."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import time
from typing import Dict, List, Optional

TIPOS = ("pagina", "juego", "script", "imagen", "otro")
_EXT_IMG = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp")
_MAX_CARPETA = 25 * 1024 * 1024      # una pieza que sea carpeta no puede pasar de 25 MB
_IGNORAR = {"__pycache__", ".git", "node_modules", ".venv", "venv"}


def carpeta_arte() -> str:
    """Donde vive la galeria: SOVNODE_ARTE_DIR o <raiz del proyecto>/arte."""
    env = os.environ.get("SOVNODE_ARTE_DIR", "").strip()
    if env:
        return env
    aqui = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(os.path.dirname(os.path.dirname(aqui)), "arte")


def _indice_path(base: str) -> str:
    return os.path.join(base, "indice.json")


def _leer(base: str) -> List[Dict]:
    try:
        with open(_indice_path(base), encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, list) else []
    except (OSError, ValueError):
        return []


def _escribir(base: str, items: List[Dict]) -> None:
    os.makedirs(base, exist_ok=True)
    tmp = _indice_path(base) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=1)
    os.replace(tmp, _indice_path(base))      # escritura atomica: un corte no deja el indice a medias


def tipo_de(ruta: str) -> str:
    """pagina (html) | juego (py con pygame/ursina/tkinter) | script (otro py/js/..) | imagen | otro."""
    r = ruta.lower()
    if r.endswith((".html", ".htm")):
        return "pagina"
    if r.endswith(_EXT_IMG):
        return "imagen"
    if r.endswith(".py"):
        try:
            t = open(ruta, encoding="utf-8", errors="ignore").read(200000)
        except OSError:
            return "script"
        if re.search(r"\b(?:import|from)\s+(?:pygame|ursina|tkinter|panda3d|arcade)\b", t):
            return "juego"
        return "script"
    if r.endswith((".js", ".ts", ".sh", ".bat", ".ps1", ".css", ".json", ".md", ".txt")):
        return "script"
    return "otro"


def _hash(ruta: str) -> str:
    h = hashlib.sha1()
    try:
        with open(ruta, "rb") as f:
            for b in iter(lambda: f.read(1 << 20), b""):
                h.update(b)
    except OSError:
        return ""
    return h.hexdigest()


def _titulo_auto(ruta: str) -> str:
    """Titulo legible: <title> del html, o el nombre del archivo sin extension."""
    if ruta.lower().endswith((".html", ".htm")):
        try:
            t = open(ruta, encoding="utf-8", errors="ignore").read(20000)
            m = re.search(r"<title[^>]*>(.*?)</title>", t, re.I | re.S)
            if m and m.group(1).strip():
                return re.sub(r"\s+", " ", m.group(1)).strip()[:80]
        except OSError:
            pass
    nombre = os.path.splitext(os.path.basename(ruta))[0]
    return nombre.replace("_", " ").replace("-", " ").strip().capitalize()[:80] or "Sin titulo"


def guardar(ruta: str, titulo: Optional[str] = None, base: Optional[str] = None) -> Optional[Dict]:
    """Copia `ruta` (archivo) a la galeria. Si es el MISMO archivo de origen y cambio, actualiza la pieza y sube su
    version; si no cambio, no hace nada. Devuelve la ficha o None si no se pudo (nunca lanza excepcion)."""
    try:
        base = base or carpeta_arte()
        ruta = os.path.abspath(ruta)
        if not os.path.isfile(ruta):
            return None
        h = _hash(ruta)
        items = _leer(base)
        previa = next((it for it in items if it.get("origen") == ruta), None)
        if previa and previa.get("hash") == h:
            return previa
        ahora = time.time()
        if previa:
            pid, version = previa["id"], int(previa.get("version", 1)) + 1
        else:
            pid, version = "%d_%s" % (int(ahora), h[:6] or "x"), 1
        carpeta = os.path.join(base, pid)
        os.makedirs(carpeta, exist_ok=True)
        archivo = os.path.basename(ruta)
        shutil.copy2(ruta, os.path.join(carpeta, archivo))
        # recursos al lado (sprites, css, js) hasta el limite de tamano
        origen_dir, total = os.path.dirname(ruta), 0
        try:
            for nom in os.listdir(origen_dir):
                p = os.path.join(origen_dir, nom)
                if nom in _IGNORAR or p == ruta or not os.path.isfile(p):
                    continue
                if nom.lower().endswith((".png", ".jpg", ".jpeg", ".gif", ".webp", ".css", ".js", ".json", ".mp3", ".wav", ".ogg")):
                    total += os.path.getsize(p)
                    if total > _MAX_CARPETA:
                        break
                    shutil.copy2(p, os.path.join(carpeta, nom))
        except OSError:
            pass
        ficha = {
            "id": pid, "titulo": (titulo or (previa or {}).get("titulo") or _titulo_auto(ruta)),
            "tipo": tipo_de(ruta), "archivo": archivo, "origen": ruta, "hash": h,
            "version": version, "creado": (previa or {}).get("creado", ahora), "actualizado": ahora,
        }
        items = [it for it in items if it.get("id") != pid] + [ficha]
        _escribir(base, items)
        return ficha
    except Exception:
        return None


def listar(base: Optional[str] = None) -> List[Dict]:
    """Piezas que siguen existiendo, la mas reciente primero."""
    base = base or carpeta_arte()
    ok = [it for it in _leer(base) if os.path.isfile(ruta_principal(it, base))]
    ok.sort(key=lambda it: it.get("actualizado", 0), reverse=True)
    return ok


def ruta_principal(ficha: Dict, base: Optional[str] = None) -> str:
    return os.path.join(base or carpeta_arte(), ficha["id"], ficha["archivo"])


def renombrar(pid: str, titulo: str, base: Optional[str] = None) -> bool:
    base = base or carpeta_arte()
    items = _leer(base)
    for it in items:
        if it.get("id") == pid and titulo.strip():
            it["titulo"] = titulo.strip()[:80]
            _escribir(base, items)
            return True
    return False


def borrar(pid: str, base: Optional[str] = None) -> bool:
    """Quita la pieza de la galeria (solo la copia de arte/; el archivo original del usuario NO se toca)."""
    base = base or carpeta_arte()
    if not re.fullmatch(r"[0-9]+_[0-9a-f]{1,6}|[0-9]+_x", pid or ""):
        return False
    items = _leer(base)
    if not any(it.get("id") == pid for it in items):
        return False
    _escribir(base, [it for it in items if it.get("id") != pid])
    shutil.rmtree(os.path.join(base, pid), ignore_errors=True)
    return True
