# -*- coding: utf-8 -*-
"""Control del 'pensamiento' de Gemini en pasadas CORTAS (cierre/decisión).

Hecho verificado en la documentación de Google: los tokens de pensamiento cuentan contra maxOutputTokens
y se facturan como salida. Con un tope de 250 el modelo gastaba todo pensando y devolvía ~3 tokens visibles.
Qué hacemos (solo si el tope pedido es corto): 1) pedir poco pensamiento (thinkingConfig.thinkingLevel='low');
2) dar margen extra al tope; 3) si la API rechaza thinkingConfig (HTTP 400), reintentar sin él y recordarlo.
"""
SHORT_PASS_MAX = 600          # topes <= esto se consideran "pasada corta"
THINKING_HEADROOM = 768       # margen para el pensamiento residual
_unsupported = set()          # modelos que rechazaron thinkingConfig
_supported = set()            # modelos que la API aceptó con thinkingConfig (verificado en vivo)

# Presupuesto del usuario ("Cloud budget per turn": 1=Low, 2=Medium, 4=High, 8=Extra) -> nivel de razonamiento.
# Low/Medium limitan el pensamiento; High/Extra lo dejan libre (comportamiento por defecto del modelo).
_LEVEL_BY_CENTS = {1: "low", 2: "medium"}


def apply_short_pass_limits(generation_config, model_id, num_predict):
    """Modifica generation_config in situ. Devuelve True si agregó thinkingConfig."""
    if not num_predict or int(num_predict) > SHORT_PASS_MAX:
        return False
    generation_config["maxOutputTokens"] = int(num_predict) + THINKING_HEADROOM
    if model_id in _unsupported:
        return False
    generation_config["thinkingConfig"] = {"thinkingLevel": "low"}
    return True


import os as _os
import re as _re

# Pensamiento ADAPTATIVO (20 nov 2026): el selector del usuario pasa a ser un TECHO y cada llamada
# usa el nivel minimo que su dificultad aparente pide. Heuristica simple (no es un clasificador):
#   - hard  -> hay senales de fallo/depuracion en el prompt (traceback, error, "falló", tests rojos)
#   - medium-> pedido de editar/crear/refactorizar, o prompt largo (mucho contexto)
#   - low   -> todo lo demas
# Interruptor: APAGADO por defecto (no ahorro nada con esfuerzo 1, medido 20 nov). SOVNODE_ADAPTIVE_THINK=1 lo enciende.
_HARD_RE = _re.compile(r"traceback|exception|assertionerror|syntaxerror|nameerror|typeerror|\bfailed\b|"
                       r"test(s)? (fall|fail)|no pas[oó]|fall[oó]|\[error\]|verificaci[oó]n fall", _re.I)
_EDIT_RE = _re.compile(r"refactor|implement|agrega|a[ñn]ade|crea |modifica|edita|cambia|arregla|corrige|"
                       r"mejora|optimiza|add |create |modify|edit |change |fix |improve|optimi[sz]e", _re.I)
LONG_PROMPT_CHARS = 14000
_LEVELS = ("low", "medium", "high")


def adaptive_level(prompt, budget_cents):
    """Devuelve 'low'/'medium'/'high' o None (None = sin limite, comportamiento del modelo).
    Techo por selector: 1->medium como maximo, 2->medium... 4/8 -> puede subir a None (libre) en lo dificil."""
    p = (prompt or "")
    tail = p[-4000:]
    if _HARD_RE.search(tail):
        want = "high"
    elif _EDIT_RE.search(tail) or len(p) > LONG_PROMPT_CHARS:
        want = "medium"
    else:
        want = "low"
    cents = int(budget_cents or 1)
    ceiling = {1: "low", 2: "medium"}.get(cents)  # 1/2: nunca mas que el nivel fijo anterior; 4/8: sin techo
    if ceiling is not None and _LEVELS.index(want) > _LEVELS.index(ceiling):
        want = ceiling
    if want == "high" and cents >= 4:
        return None
    return want


def apply_budget_limits(generation_config, model_id, num_predict, budget_cents, require_verified=False, prompt=None):
    """Une el límite de razonamiento al selector de presupuesto del usuario. Devuelve True si agregó thinkingConfig.
    require_verified=True (streaming): solo si ya sabemos que la API acepta thinkingConfig para este modelo."""
    short = bool(num_predict) and int(num_predict) <= SHORT_PASS_MAX
    if short:
        generation_config["maxOutputTokens"] = int(num_predict) + THINKING_HEADROOM
    if short:
        level = "low"
    elif prompt is not None and _os.environ.get("SOVNODE_ADAPTIVE_THINK", "0").strip() not in ("0", "off", "false"):
        level = adaptive_level(prompt, budget_cents)
    else:
        level = _LEVEL_BY_CENTS.get(int(budget_cents or 1))
    if not level or model_id in _unsupported:
        return False
    if require_verified and model_id not in _supported:
        return False
    generation_config["thinkingConfig"] = {"thinkingLevel": level}
    return True


def mark_accepted(generation_config, model_id):
    if "thinkingConfig" in generation_config:
        _supported.add(model_id)


def should_retry_without_thinking(status_code, detail, generation_config, model_id):
    """True (y quita thinkingConfig) si un HTTP 400 apunta al ajuste de pensamiento."""
    if status_code != 400 or "thinkingConfig" not in generation_config:
        return False
    if "think" not in (detail or "").lower():
        return False
    generation_config.pop("thinkingConfig", None)
    _unsupported.add(model_id)
    return True


def billed_output_tokens(usage):
    """Salida facturable = tokens visibles + tokens de pensamiento."""
    usage = usage or {}
    return int(usage.get("candidatesTokenCount", 0) or 0) + int(usage.get("thoughtsTokenCount", 0) or 0)
