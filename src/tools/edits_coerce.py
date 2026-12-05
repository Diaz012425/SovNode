"""Convierte 'edits' que llega como TEXTO (JSON dentro de JSON) en una lista.
Repara comillas sin escapar y claves sueltas. Devuelve None si no puede."""
import json, re

_SPLIT = re.compile(r'"\s*\}\s*,\s*\{\s*"old_str"\s*:\s*"')


def _unescape(raw):
    fixed = re.sub(r'(?<!\\)"', r'\\"', raw)
    try:
        return json.loads('"' + fixed + '"', strict=False)
    except Exception:
        return None


def coerce_edits(edits):
    if isinstance(edits, list):
        return edits
    if not isinstance(edits, str):
        return None
    try:
        v = json.loads(edits, strict=False)
        return v if isinstance(v, list) else None
    except Exception:
        pass
    s = edits.strip()
    m = re.match(r'^\[\s*\{\s*"old_str"\s*:\s*"', s)
    if not m or not re.search(r'"\s*\}\s*\]$', s):
        return None
    body = s[m.end():]
    body = re.sub(r'"\s*\}\s*\]$', '', body)
    out = []
    for part in _SPLIT.split(body):
        k = part.rfind('"new_str": "')
        if k < 0:
            k = part.rfind('"new_str":"')
            if k < 0:
                return None
            sep = '"new_str":"'
        else:
            sep = '"new_str": "'
        old_raw = part[:k]
        new_raw = part[k + len(sep):]
        old_raw = re.sub(r'"\s*,\s*(?:"[a-z_]+"\s*:\s*"[^"]*"\s*,\s*)*$', '', old_raw)
        o, n = _unescape(old_raw), _unescape(new_raw)
        if o is None or n is None:
            return None
        out.append({"old_str": o, "new_str": n})
    return out or None
