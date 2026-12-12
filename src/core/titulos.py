"""Titulo corto para un chat a partir del primer pedido (29-nov). Funcion pura, gratis, sin modelo.
'Crea una pagina web de un solo archivo con un tanque de guerra 3D realista, usando three.js...' -> 'Tanque de guerra 3D realista'.
SOVNODE_TITULOS=0 lo apaga (vuelve al primer mensaje cortado)."""
from __future__ import annotations

import os
import re
import unicodedata

_ORDEN = (r"(?:por favor|porfa|porfavor|please|hola|hey|oye|ok|okay|ahora|entonces)[ ,]*")
_VERBO = (r"(?:crea|crear|creame|cr[eé]ame|haz|hazme|hacer|genera|generame|genérame|construye|construyeme|escribe|escr[ií]beme|desarrolla|dise[nñ]a|"
          r"arma|armame|prepara|programa|programame|dame|ponme|quiero|necesito|me gustaria|me gustar[ií]a|puedes|podr[ií]as|"
          r"make|create|build|write|generate|design|give|i want|i need|i'd like|can you|could you|please make)")
_RELLENO = r"(?:\s+(?:me|nos|un|una|unos|unas|el|la|los|las|a|an|the|some|algo|que|crear|hacer|make|create|build|de|del|para|mi|mis|your|tu|tus))*"
_FORMATO = (r"(?:p[aá]gina(?:s)? web|p[aá]gina|sitio web|web ?page|website|web app|aplicaci[oó]n web|aplicaci[oó]n|app|programa|script|archivo|"
            r"single[- ]file|html|proyecto|project)")
_COLA_RE = re.compile(r"\s*[,;:.]\s*|\s+(?:usando|utilizando|using|con las siguientes|que se pueda|que pueda|que se|en un solo|en una sola|single file|no other|sin otras|"
                      r"el \w+ debe|debe|should|must|the \w+ should)\b", re.I)
_STOP_FIN = {"de", "del", "la", "el", "los", "las", "un", "una", "con", "y", "e", "en", "para", "por", "a", "al", "que", "the", "of", "and", "with", "in", "to", "an", "contra", "sobre", "entre", "sin", "for", "from", "on", "about", "by", "is", "es"}


def _quitar_acentos(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn")


def titulo_chat(texto: str, max_chars: int = 34, max_palabras: int = 6) -> str:
    """Titulo corto con el TEMA del pedido; '' si no logra nada util (el llamador usa su respaldo)."""
    if os.environ.get("SOVNODE_TITULOS", "1") == "0":
        return ""
    t = re.sub(r"\s+", " ", str(texto or "")).strip()
    if len(t) < 3:
        return ""
    t = re.sub(r"https?://\S+", "", t)
    # 1) quitar cortesia y verbo de orden al inicio ("Crea una pagina web de un solo archivo con ...")
    t = re.sub(r"^(?:" + _ORDEN + r")*" + _VERBO + _RELLENO + r"\b\s*", "", t, flags=re.I)
    # 2) quitar el 'formato' ("pagina web", "app", "single file") y su cola de enlace ("de un solo archivo con")
    t = re.sub(r"^(?:" + _FORMATO + r")\b(?:\s+(?:de|en|con|para|that|of|with))?(?:\s+(?:un solo archivo|una sola pagina|single[- ]file))?(?:\s+(?:con|de|para|que|sobre|about|of|with))?\s*", "", t, flags=re.I)
    t = re.sub(r"^(?:de un solo archivo|un solo archivo|single[- ]file)\s*(?:con|de|para)?\s*", "", t, flags=re.I)
    t = re.sub(r"^(?:(?:con|de|para|sobre|que|un|una|el|la|the|a|an|of|about|with)\s+)+", "", t, flags=re.I)
    sufijo = ""
    m3 = re.match(r"^3d\s+(?:de|del)\s+(?:(?:un|una|el|la)\s+)?", t, re.I)   # 'pagina 3d de un elefante' -> 'Elefante ... 3D'
    if m3:
        t, sufijo = t[m3.end():], " 3D"
    # 3) cortar en la primera coma / "usando ..." / "que se pueda ..."
    t = _COLA_RE.split(t, maxsplit=1)[0].strip()
    pal = t.split()
    if len(pal) < 1:
        return ""
    pal = pal[:max_palabras]
    while len(pal) > 1 and _quitar_acentos(pal[-1]).lower().strip(".,;:") in _STOP_FIN:
        pal.pop()
    t = " ".join(pal).strip(" .,;:-") + sufijo
    if len(t) > max_chars:
        t = t[:max_chars].rsplit(" ", 1)[0].rstrip(" ,.;:-") if " " in t[:max_chars] else t[:max_chars]
    if len(t) < 3:
        return ""
    return t[0].upper() + t[1:]
