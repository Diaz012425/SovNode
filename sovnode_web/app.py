#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SovNode Web -- slice minimo (paso 2 del plan validado en
sovnode_patch/benchmark_rag_savings.py).

Backend liviano que envuelve el motor REAL de SovNode (rag_faiss.py,
embeddings.py, la misma lógica de lookup léxico exacto + RAG semántico
que ya midamos) para mostrar en vivo, en el navegador, el ahorro de
tokens frente a pegar el archivo completo.

BYOK real: la API key de Anthropic viaja en cada request y NUNCA se
guarda en disco, en logs, ni en ningún lado -- vive solo en la memoria
del proceso durante esa llamada puntual.

Arranque (en tu máquina, no en el sandbox de Claude):
    pip install fastapi uvicorn anthropic tiktoken
    uvicorn sovnode_web.app:app --reload --port 8000
Después abrí http://localhost:8000 en el navegador.
"""
import os
import re
import sys
import threading
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import tiktoken

CORE_DIR = Path(__file__).resolve().parent.parent / "src" / "core"
sys.path.insert(0, str(CORE_DIR))

import rag_faiss  # noqa: E402
import embeddings as embeddings_mod  # noqa: E402

ENC = tiktoken.get_encoding("cl100k_base")


def count_tokens(text: str) -> int:
    return len(ENC.encode(text or "", disallowed_special=()))


# --- lookup léxico exacto (idéntico al validado en benchmark_rag_savings.py) ---
_SYMBOL_RE = re.compile(r"\b_*[A-Za-z][A-Za-z0-9]*(?:_[A-Za-z0-9]+)+\b")


def extract_symbol_candidates(query: str):
    return sorted(set(_SYMBOL_RE.findall(query)), key=len, reverse=True)


def exact_symbol_context(query, chunks, limit=3, max_context_chars=1200):
    candidates = extract_symbol_candidates(query)
    if not candidates:
        return None, []
    chosen, chosen_set = [], set()
    for sym in candidates:
        best_chunk, best_score = None, 0
        for chunk in chunks:
            if sym in chunk:
                is_def = bool(re.search(rf"(?:def|class)\s+{re.escape(sym)}\b", chunk)) or bool(
                    re.search(rf"\b{re.escape(sym)}\s*[:=]", chunk)
                )
                score = (3 if is_def else 1) + chunk.count(sym)
                if score > best_score:
                    best_score, best_chunk = score, chunk
        if best_chunk is not None and best_chunk not in chosen_set:
            chosen.append(best_chunk)
            chosen_set.add(best_chunk)
        if len(chosen) >= limit:
            break
    if not chosen:
        return None, candidates
    combined = "\n---\n".join(chosen[:limit])
    if len(combined) > max_context_chars:
        combined = combined[:max_context_chars] + "\n...[Contexto truncado por límite de ventana]"
    return combined, candidates


# --- estado del índice (se arma una sola vez al arrancar) ---
LOCK = threading.Lock()
WORKSPACE_RAG = rag_faiss.LocalVectorRAG(vector_dim=384)
ALL_CHUNKS = []
FILE_TOKENS = {}
INDEX_STATUS = {"ready": False, "n_files": 0, "n_chunks": 0, "embedding_mode": "unknown"}

LIMIT = 3
MAX_CONTEXT_CHARS = 1200


def build_index():
    py_files = sorted(CORE_DIR.glob("*.py"))
    total_chunks = 0
    for fp in py_files:
        try:
            content = fp.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        FILE_TOKENS[str(fp)] = count_tokens(content)
        total_chunks += rag_faiss.index_document_for_rag(
            str(fp), content, workspace_vector_rag=WORKSPACE_RAG, lock=LOCK
        )
        ALL_CHUNKS.extend(rag_faiss.chunk_document(str(fp), content))
    _, mode = embeddings_mod.get_embedding_with_mode("healthcheck")
    INDEX_STATUS.update(ready=True, n_files=len(py_files), n_chunks=total_chunks, embedding_mode=mode)


@asynccontextmanager
async def lifespan(app: FastAPI):
    build_index()
    yield


app = FastAPI(title="SovNode Web -- slice mínimo", lifespan=lifespan)


GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"
GEMINI_DEFAULT_MODEL = "gemini-3.6-flash"  # mismo default que orchestrator.py


def build_prompt(context: str, question: str) -> str:
    """Única fuente de verdad del prompt real -- se usa tanto para contar
    tokens (para que el número de ahorro sea honesto y comparable 1 a 1
    con el uso real que reporta la API) como para las llamadas de verdad
    a Claude/Gemini, así nunca pueden desincronizarse."""
    return (
        f"Contexto de código relevante (proyecto SovNode):\n\n{context}\n\n"
        f"Pregunta del usuario: {question}\n\n"
        "Respondé basándote SOLO en el contexto de arriba. "
        "Si el contexto no alcanza para responder con precisión, decilo explícitamente."
    )


class AskRequest(BaseModel):
    question: str
    api_key: Optional[str] = None
    provider: str = "anthropic"  # "anthropic" | "gemini"
    model: Optional[str] = None


def call_anthropic(context: str, question: str, api_key: str, model: str):
    import anthropic
    client = anthropic.Anthropic(api_key=api_key)
    prompt = build_prompt(context, question)
    msg = client.messages.create(
        model=model or "claude-sonnet-4-5",
        max_tokens=800,
        messages=[{"role": "user", "content": prompt}],
    )
    answer = "".join(
        getattr(block, "text", "") for block in msg.content if getattr(block, "type", "") == "text"
    )
    usage = {"input_tokens": msg.usage.input_tokens, "output_tokens": msg.usage.output_tokens}
    return answer, usage


def call_gemini(context: str, question: str, api_key: str, model: str):
    """Llamada raw a la API de Gemini, replicando el mismo contrato que
    `_call_gemini_api_raw` en orchestrator.py (mismo endpoint, mismo header
    x-goog-api-key, y el mismo filtro de partes "thought" -- Gemini 3.x
    piensa por defecto y esas partes NO son la respuesta real, ver el
    BLINDAJE de patch_orchestrator111 en orchestrator.py)."""
    import requests

    _model = model or GEMINI_DEFAULT_MODEL
    url = f"{GEMINI_API_BASE}/{_model}:generateContent"
    prompt = build_prompt(context, question)
    body = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"maxOutputTokens": 800},
    }
    resp = requests.post(
        url,
        headers={"x-goog-api-key": api_key, "content-type": "application/json"},
        json=body,
        timeout=60,
    )
    if resp.status_code != 200:
        detail = ""
        try:
            detail = resp.json().get("error", {}).get("message", "")
        except Exception:
            pass
        raise RuntimeError(f"Gemini API devolvió HTTP {resp.status_code}: {detail}")
    data = resp.json()
    candidates = data.get("candidates", []) or []
    if not candidates:
        block_reason = (data.get("promptFeedback", {}) or {}).get("blockReason", "")
        raise RuntimeError(f"Gemini no devolvió candidatos (blockReason: {block_reason})")
    cand_parts = (candidates[0].get("content", {}) or {}).get("parts", []) or []
    answer = "".join(
        p.get("text", "") for p in cand_parts
        if isinstance(p, dict) and "text" in p and not p.get("thought")
    )
    usage_meta = data.get("usageMetadata", {}) or {}
    usage = {
        "input_tokens": int(usage_meta.get("promptTokenCount", 0) or 0),
        "output_tokens": int(usage_meta.get("candidatesTokenCount", 0) or 0),
    }
    return answer, usage


@app.get("/api/status")
def status():
    return INDEX_STATUS


@app.post("/api/ask")
def ask(req: AskRequest):
    if not INDEX_STATUS["ready"]:
        return {"error": "El índice todavía se está construyendo, esperá unos segundos y reintentá."}

    q = req.question.strip()
    if not q:
        return {"error": "Escribí una pregunta."}

    exact_ctx, symbols = exact_symbol_context(q, ALL_CHUNKS, limit=LIMIT, max_context_chars=MAX_CONTEXT_CHARS)
    if exact_ctx:
        context, method = exact_ctx, f"léxico exacto ({', '.join(symbols)})"
    else:
        context = rag_faiss.fetch_hybrid_context(
            q, memory_graph=None, vector_rag=None,
            workspace_vector_rag=WORKSPACE_RAG, longterm_vector_rag=None,
            lock=LOCK, limit=LIMIT, max_context_chars=MAX_CONTEXT_CHARS,
        )
        method = "semántico" if not symbols else "semántico (símbolo no encontrado literal)"

    full_prompt = build_prompt(context, q)
    context_only_tokens = count_tokens(context)
    context_tokens = count_tokens(full_prompt)  # lo que REALMENTE se manda (contexto + instrucciones + pregunta)
    prompt_overhead_tokens = context_tokens - context_only_tokens
    baseline_tokens = (sum(FILE_TOKENS.values()) + prompt_overhead_tokens) or 1
    savings_pct = 100.0 * (1 - context_tokens / baseline_tokens)

    result = {
        "method": method,
        "context": context,
        "context_tokens": context_tokens,
        "context_only_tokens": context_only_tokens,
        "baseline_tokens": baseline_tokens,
        "savings_pct": round(savings_pct, 2),
        "n_files_indexed": INDEX_STATUS["n_files"],
        "embedding_mode": INDEX_STATUS["embedding_mode"],
        "answer": None,
        "real_usage": None,
        "error": None,
    }

    if req.api_key:
        try:
            if req.provider == "gemini":
                answer, usage = call_gemini(context, q, req.api_key, req.model)
                provider_label = "Gemini"
            else:
                answer, usage = call_anthropic(context, q, req.api_key, req.model)
                provider_label = "Claude"
            result["answer"] = answer
            result["real_usage"] = usage
        except Exception as exc:  # BYOK: nunca tirar la key en el error
            provider_label = "Gemini" if req.provider == "gemini" else "Claude"
            result["error"] = f"No se pudo llamar a {provider_label}: {type(exc).__name__}: {exc}"

    return result


_static_dir = Path(__file__).resolve().parent / "static"
if _static_dir.exists():
    app.mount("/", StaticFiles(directory=str(_static_dir), html=True), name="static")
