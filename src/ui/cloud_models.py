# -*- coding: utf-8 -*-
"""Lista de modelos de Nube desde la API del propio proveedor (sin nombres inventados en el código).

`fetch_model_ids(provider, api_key)` pide la lista real; `clean_*` filtran lo que no sirve para chatear
y ordenan lo más nuevo primero. Nunca lanza: ante cualquier fallo devuelve [] y la UI se queda con lo que tenía.
"""
import json
import re
import urllib.request

MAX_MODELS = 14


def _version_key(model_id):
    nums = [int(n) for n in re.findall(r"\d+", model_id)[:3]]
    return tuple(nums + [0] * (3 - len(nums)))


def clean_gemini(payload):
    ids = []
    for m in (payload or {}).get("models", []):
        name = str(m.get("name", "")).replace("models/", "")
        methods = m.get("supportedGenerationMethods") or []
        low = name.lower()
        if not name.startswith("gemini") or "generateContent" not in methods:
            continue
        if any(x in low for x in ("embedding", "image", "tts", "live", "audio", "robotics", "computer-use", "aqa")):
            continue
        ids.append(name)
    return sorted(set(ids), key=lambda s: (_version_key(s), s), reverse=True)[:MAX_MODELS]


def clean_anthropic(payload):
    ids = [str(m.get("id", "")) for m in (payload or {}).get("data", []) if str(m.get("id", "")).startswith("claude")]
    return sorted(set(ids), key=lambda s: (_version_key(s), s), reverse=True)[:MAX_MODELS]


def fetch_model_ids(provider, api_key, timeout=12):
    if not api_key:
        return []
    try:
        if provider == "gemini":
            req = urllib.request.Request(
                "https://generativelanguage.googleapis.com/v1beta/models?pageSize=200",
                headers={"x-goog-api-key": api_key})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return clean_gemini(json.loads(r.read().decode("utf-8")))
        req = urllib.request.Request(
            "https://api.anthropic.com/v1/models?limit=100",
            headers={"x-api-key": api_key, "anthropic-version": "2023-06-01"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return clean_anthropic(json.loads(r.read().decode("utf-8")))
    except Exception:
        return []
