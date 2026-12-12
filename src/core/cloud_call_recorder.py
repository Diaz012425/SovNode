# -*- coding: utf-8 -*-
"""Grabador de llamadas a la API de Nube: UNA línea JSON por llamada en logs/cloud_calls.jsonl.
Guarda solo NÚMEROS y etiquetas (tokens, razonamiento, finishReason, tope pedido, segundos, largos de texto).
NO guarda el texto de tus mensajes ni de las respuestas. Nunca lanza: si falla, la app sigue igual."""
import json
import os
import threading
import time

_LOCK = threading.Lock()
_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LOG_PATH = os.environ.get("SOVNODE_CALL_LOG") or os.path.join(_ROOT, "logs", "cloud_calls.jsonl")
_MAX_BYTES = 5 * 1024 * 1024


def record_gemini_call(*, label, model, usage, finish_reason, generation_config, started,
                       prompt_chars, text_chars, streaming, done_reason="", console_cb=None):
    try:
        u = usage or {}
        gc = generation_config or {}
        row = {
            "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
            "label": label, "model": model, "streaming": bool(streaming),
            "in_tok": int(u.get("promptTokenCount", 0) or 0),
            "cache_read_tok": int(u.get("cachedContentTokenCount", 0) or 0),
            "visible_out_tok": int(u.get("candidatesTokenCount", 0) or 0),
            "thinking_tok": int(u.get("thoughtsTokenCount", 0) or 0),
            "tool_prompt_tok": int(u.get("toolUsePromptTokenCount", 0) or 0),
            "total_tok": int(u.get("totalTokenCount", 0) or 0),
            "finish_reason": finish_reason or "", "done_reason": done_reason or "",
            "max_output_requested": gc.get("maxOutputTokens"),
            "thinking_config": gc.get("thinkingConfig"),
            "seconds": round(time.perf_counter() - started, 2),
            "prompt_chars": int(prompt_chars or 0), "text_chars": int(text_chars or 0),
        }
        os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
        with _LOCK:
            if os.path.exists(LOG_PATH) and os.path.getsize(LOG_PATH) > _MAX_BYTES:
                os.replace(LOG_PATH, LOG_PATH + ".old")
            with open(LOG_PATH, "a", encoding="utf-8") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
        _emit_console(row, console_cb)
        return row
    except Exception:
        return None


def record_claude_call(*, label, model, in_tok, out_tok, cache_read_tok, cache_creation_tok,
                       stop_reason, max_tokens, started, prompt_chars, text_chars, streaming, blocks=None, extra=None, raw_dump=None, console_cb=None):
    """Mismo archivo y mismas columnas que Gemini (Claude no separa 'pensamiento': sus output_tokens ya lo incluyen)."""
    try:
        row = {
            "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
            "label": label, "model": model, "provider": "anthropic", "streaming": bool(streaming),
            "in_tok": int(in_tok or 0), "cache_read_tok": int(cache_read_tok or 0),
            "cache_creation_tok": int(cache_creation_tok or 0),
            "visible_out_tok": int(out_tok or 0), "thinking_tok": 0,
            "finish_reason": stop_reason or "", "done_reason": "length" if stop_reason == "max_tokens" else "stop",
            "max_output_requested": max_tokens, "thinking_config": None,
            "seconds": round(time.perf_counter() - started, 2),
            "prompt_chars": int(prompt_chars or 0), "text_chars": int(text_chars or 0),
        }
        if blocks is not None:
            row["blocks"] = blocks
        if isinstance(extra, dict):
            row.update(extra)
        _u = row.get("usage_full") or row.get("usage_end") or {}
        try:
            row["thinking_tok"] = int(((_u.get("output_tokens_details") or {}).get("thinking_tokens")) or 0)
        except Exception:
            pass
        # Alarmas calculadas aqui para que cada renglon se explique solo.
        _out = int(out_tok or 0); _txt = int(text_chars or 0)
        _flags = []
        if _out >= 2000: _flags.append("SALIDA_GRANDE")
        if _out >= 100 and _txt < 20: _flags.append("SALIDA_SIN_TEXTO")
        if stop_reason == "max_tokens": _flags.append("CORTADA_POR_TOPE")
        if _out and _txt and _out > 4 * (_txt / 3.3) + 300: _flags.append("TOKENS_MUY_SUPERIORES_AL_TEXTO")
        row["flags"] = _flags
        if _flags and raw_dump is not None:
            try:
                _d = os.path.join(os.path.dirname(LOG_PATH), "cloud_raw")
                os.makedirs(_d, exist_ok=True)
                _fn = os.path.join(_d, time.strftime("%Y%m%d_%H%M%S") + "_" + str(label).replace("/", "_") + ".json")
                with open(_fn, "w", encoding="utf-8") as _f:
                    json.dump({"row": row, "raw": raw_dump}, _f, ensure_ascii=False, indent=1, default=str)
                row["raw_dump_file"] = os.path.basename(_fn)
            except Exception:
                pass
        os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
        with _LOCK:
            if os.path.exists(LOG_PATH) and os.path.getsize(LOG_PATH) > _MAX_BYTES:
                os.replace(LOG_PATH, LOG_PATH + ".old")
            with open(LOG_PATH, "a", encoding="utf-8") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
        _emit_console(row, console_cb)
        return row
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Consola: una linea de medidas por llamada + lineas de ALARMA con el motivo.
# ---------------------------------------------------------------------------
_SESSION = {"calls": 0, "in": 0, "cached": 0, "out": 0, "think": 0, "slow": 0}


def _split_tokens(row):
    """(facturados_salida, visibles, pensamiento) igual para Claude y Gemini."""
    think = int(row.get("thinking_tok") or 0)
    vis = int(row.get("visible_out_tok") or 0)
    if row.get("provider") == "anthropic":   # en Claude output_tokens YA incluye el pensamiento
        return vis, max(0, vis - think), think
    return vis + think, vis, think          # en Gemini son campos separados


def alarms_for(row):
    out, vis, think = _split_tokens(row)
    txt = int(row.get("text_chars") or 0)
    fin = str(row.get("finish_reason") or "").lower()
    cap = row.get("max_output_requested")
    al = []
    if out >= 2000:
        al.append(f"salida grande: {out} tokens facturados")
    if think >= 150 and think >= vis:
        al.append(f"pensamiento oculto {think} tok (>= la parte visible {vis})")
    if out >= 100 and txt < 20:
        al.append(f"gasto {out} tokens y no salio texto util ({txt} caracteres)")
    if fin in ("max_tokens", "length"):
        al.append(f"cortada por el tope ({cap} tokens)")
    if (row.get("seconds") or 0) >= 30:
        al.append(f"tardo {row.get('seconds')} s")
    big_in = int(row.get("in_tok") or 0) + int(row.get("cache_read_tok") or 0) + int(row.get("cache_creation_tok") or 0)
    if big_in >= 15000:
        al.append(f"prompt grande: {big_in} tokens de entrada")
    est = row.get("resp_est_tok_visible")
    # El codigo se parte en mas tokens por caracter que la prosa (~2.2 car/token), asi
    # que la estimacion usa ese factor para no dar falsas alarmas.
    if est is not None and row.get("provider") == "anthropic":
        est_code = int(est * 3.3 / 2.2)
        if out - est_code - think > 500:
            al.append(f"{out - est_code - think} tokens facturados sin explicar (ni texto, ni herramienta, ni pensamiento)")
    tus = [b for b in (row.get("resp_blocks") or []) if b.get("type") == "tool_use"]
    _lect = ("read_file", "list_dir", "git_grep", "grep", "search_code", "find_files")   # 12-dic: git_grep tambien solo lee
    if len(tus) > 1 and not (all(b.get("name") in _lect for b in tus) or all(b.get("name") == "edit_file" for b in tus)):
        al.append(f"el modelo pidio {len(tus)} herramientas a la vez mezclando lectura y otras; SovNode ejecuta primero las lecturas y avisa al modelo de las demas")
    for b in row.get("resp_blocks") or []:
        if b.get("type") == "tool_use" and (b.get("new_chars") or 0) > 6000:
            al.append(f"edicion con new_str de {b.get('new_chars')} caracteres (bloque grande)")
    return al


def format_console_line(row):
    out, vis, think = _split_tokens(row)
    sess = _SESSION
    sess["calls"] += 1
    sess["secs"] = float(sess.get("secs", 0.0)) + float(row.get("seconds") or 0)
    sess["in"] += int(row.get("in_tok") or 0)
    sess["cached"] += int(row.get("cache_read_tok") or 0)
    sess["out"] += out
    sess["think"] += think
    cap = row.get("max_output_requested")
    pct = f" ({round(100 * out / cap)}% del tope)" if cap else ""
    blocks = ""
    parts = []
    for b in row.get("resp_blocks") or []:
        t = b.get("type")
        if t == "tool_use":
            d = f"tool_use:{b.get('name')}"
            if b.get("edit_pairs") is not None:
                d += f"[{b.get('edit_pairs')} pares, old {b.get('old_chars')} / new {b.get('new_chars')} car.]"
            elif b.get("input_chars") is not None:
                d += f"[{b.get('input_chars')} car.]"
        else:
            d = f"{t}[{b.get('chars', 0)} car.]"
        parts.append(d)
    if parts:
        blocks = " | bloques: " + ", ".join(parts)
    tp = row.get("req_thinking_param")
    tp_txt = f" | thinking enviado: {tp.get('type') if isinstance(tp, dict) else ('si' if row.get('thinking_config') else 'no')}"
    if row.get("provider") != "anthropic":
        tc = row.get("thinking_config")
        tp_txt = f" | thinkingConfig: {tc}" if tc else " | thinkingConfig: ninguno"
    cache_new = int(row.get("cache_creation_tok") or 0)
    return (
        f"[MEDIDA] {row.get('label')} | {row.get('model')} | {row.get('seconds')}s"
        f" | ENTRADA {row.get('in_tok')} nuevos + {row.get('cache_read_tok')} de cache"
        + (f" + {cache_new} escritos en cache" if cache_new else "")
        + f" | SALIDA {out} = {vis} visibles + {think} pensamiento{pct}"
        f" | texto util {row.get('text_chars')} car. | fin: {row.get('finish_reason') or '?'}"
        + tp_txt + blocks
        + f" | SESION: {sess['calls']} llamadas, salida {sess['out']} (pensamiento {sess['think']})"
    )


def _emit_console(row, cb):
    if cb is None:
        return
    try:
        cb(format_console_line(row))
        al = alarms_for(row)
        if al:
            extra = f" -> detalle en logs/cloud_raw/{row['raw_dump_file']}" if row.get("raw_dump_file") else ""
            cb("[ALARMA] " + str(row.get("label")) + ": " + "; ".join(al) + extra)
    except Exception:
        pass
