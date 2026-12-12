"""Libreta de trabajo: recuerda los ultimos archivos que SovNode creo o edito, con el pedido y un resumen corto.
Vive en <workspace>/.sovnode_libreta.json, asi sobrevive a reiniciar SovNode y la escriben TODAS las rutas
(carriles y camino normal) desde las herramientas write_file / edit_file. Funciones puras; nunca lanzan.
Apagar: SOVNODE_LIBRETA=0
"""
from __future__ import annotations

import json
import os
import time
from typing import Dict, List, Optional

NOMBRE = ".sovnode_libreta.json"
MAX_ENTRADAS = 3
MAX_EDAD_S = 12 * 3600          # un archivo de hace mas de 12 h ya no cuenta como "el de hace un momento"
_EXT = (".html", ".htm", ".py", ".js", ".css")


def activa() -> bool:
    return os.environ.get("SOVNODE_LIBRETA", "1") != "0"


def _ruta(root) -> str:
    return os.path.join(str(root), NOMBRE)


def _cargar(root) -> List[Dict]:
    try:
        with open(_ruta(root), encoding="utf-8") as f:
            d = json.load(f)
        return [e for e in d if isinstance(e, dict) and e.get("archivo")] if isinstance(d, list) else []
    except Exception:
        return []


def _guardar(root, items: List[Dict]) -> None:
    try:
        tmp = _ruta(root) + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(items, f, ensure_ascii=False, indent=1)
        os.replace(tmp, _ruta(root))
    except Exception:
        pass


def registrar(root, archivo: str, pedido: str = "", resumen: str = "", origen: str = "") -> None:
    """Anota que `archivo` (relativo al workspace) acaba de crearse/editarse. Los mas nuevos primero, sin repetidos."""
    try:
        if not activa() or not archivo:
            return
        rel = str(archivo).replace("\\", "/")
        if not rel.lower().endswith(_EXT) or rel.startswith(".") or "/." in rel:
            return
        pedido = " ".join(str(pedido or "").split())[:240]
        resumen = " ".join(str(resumen or "").split())[:240]
        items = [e for e in _cargar(root) if e.get("archivo") != rel]
        previo = next((e for e in _cargar(root) if e.get("archivo") == rel), {})
        items.insert(0, {
            "archivo": rel,
            "pedido": pedido or previo.get("pedido", ""),
            "resumen": resumen or previo.get("resumen", ""),
            "origen": origen,
            "t": time.time(),
        })
        _guardar(root, items[:MAX_ENTRADAS])
    except Exception:
        pass


def recientes(root, max_edad_s: float = MAX_EDAD_S) -> List[Dict]:
    """Entradas cuyo archivo todavia existe y no son demasiado viejas, la mas nueva primero."""
    try:
        if not activa():
            return []
        ahora = time.time()
        return [e for e in _cargar(root)
                if os.path.isfile(os.path.join(str(root), e["archivo"])) and ahora - float(e.get("t", 0)) <= max_edad_s]
    except Exception:
        return []


def ultimo(root) -> Optional[Dict]:
    r = recientes(root)
    return r[0] if r else None


def contexto_texto(entrada: Optional[Dict]) -> str:
    """Frase para darle al modelo lo que paso antes con ese archivo."""
    if not entrada:
        return ""
    partes = []
    if entrada.get("pedido"):
        partes.append("pedido anterior del usuario sobre este archivo: '%s'" % entrada["pedido"])
    if entrada.get("resumen"):
        partes.append("lo que se hizo: %s" % entrada["resumen"])
    return ("[Contexto: " + "; ".join(partes) + "]") if partes else ""


_GENERICAS = {"pagina", "page", "juego", "game", "index", "main", "demo", "test", "nuevo", "final", "web", "app"}
_RE_WEB = r"\b(pagina|web|sitio|html|landing|portafolio)\b"
_RE_PROG = r"\b(juego|jueguito|programa|app|aplicacion|script|calculadora)\b"


def ambiguo(root, texto: str, max_edad_s: float = 2 * 3600) -> List[Dict]:
    """Si el mensaje podria referirse a MAS de un archivo reciente y no hay pista (nombre o tipo), devuelve esos candidatos; si no, []."""
    try:
        import re
        import unicodedata
        rec = recientes(root, max_edad_s)
        if len(rec) < 2:
            return []
        t = "".join(c for c in unicodedata.normalize("NFD", str(texto or "")) if unicodedata.category(c) != "Mn").lower()
        cand = list(rec)
        # 1) el mensaje nombra un archivo (o su nombre sin extension)
        for e in cand:
            base = os.path.basename(e["archivo"]).lower()
            stem = os.path.splitext(base)[0]
            if base in t or (len(stem) >= 4 and stem not in _GENERICAS and stem in t):
                return []
        # 2) pista de tipo: pagina/web -> html ; juego/programa -> py
        if re.search(_RE_WEB, t):
            cand = [e for e in cand if e["archivo"].lower().endswith((".html", ".htm"))] or cand
        elif re.search(_RE_PROG, t):
            cand = [e for e in cand if e["archivo"].lower().endswith(".py")] or cand
        return cand if len(cand) >= 2 else []
    except Exception:
        return []


def nombrado(root, texto: str, max_edad_s: float = MAX_EDAD_S) -> Optional[Dict]:
    """El archivo reciente que el mensaje nombra (archivo.ext o su nombre sin extension), o None."""
    try:
        import unicodedata
        t = "".join(c for c in unicodedata.normalize("NFD", str(texto or "")) if unicodedata.category(c) != "Mn").lower()
        for e in recientes(root, max_edad_s):
            base = os.path.basename(e["archivo"]).lower()
            stem = os.path.splitext(base)[0]
            if base in t or (len(stem) >= 4 and stem not in _GENERICAS and stem in t):
                return e
    except Exception:
        pass
    return None
