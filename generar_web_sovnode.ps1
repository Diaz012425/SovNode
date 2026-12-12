[CmdletBinding()]
param(
    [switch]$Force
)

$ErrorActionPreference = "Stop"

$Root       = $PSScriptRoot
$SourceCore = Join-Path $Root "src\core"
$SourceWeb  = Join-Path $Root "sovnode_web"
$OutDir     = Join-Path (Split-Path -Parent $Root) "SovNode-Web"

function Write-Utf8NoBom {
    param([string]$Path, [string]$Content)
    $enc = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::WriteAllText($Path, $Content, $enc)
}

Write-Host "== Generador de la web de SovNode ==" -ForegroundColor Cyan
Write-Host "Origen (motor + corpus): $SourceCore"
Write-Host "Origen (frontend):       $SourceWeb"
Write-Host "Destino:                 $OutDir"
Write-Host ""

if (-not (Test-Path $SourceCore)) {
    Write-Host "ERROR: no encontre '$SourceCore'. Corre este script desde adentro de la carpeta MonolitoPersonal (junto a src\core y sovnode_web)." -ForegroundColor Red
    exit 1
}
if (-not (Test-Path $SourceWeb)) {
    Write-Host "ERROR: no encontre '$SourceWeb'. Corre este script desde adentro de la carpeta MonolitoPersonal (junto a src\core y sovnode_web)." -ForegroundColor Red
    exit 1
}

if (Test-Path $OutDir) {
    if (-not $Force) {
        Write-Host "Ya existe '$OutDir'." -ForegroundColor Yellow
        Write-Host "Volve a correr este script con -Force para regenerarla (se borra y se crea de nuevo), o movela/borrala vos mismo primero."
        exit 1
    }
    Write-Host "Borrando version anterior de '$OutDir' (pasaste -Force)..." -ForegroundColor Yellow
    Remove-Item -Recurse -Force $OutDir
}

New-Item -ItemType Directory -Path $OutDir | Out-Null
New-Item -ItemType Directory -Path (Join-Path $OutDir "static") | Out-Null
New-Item -ItemType Directory -Path (Join-Path $OutDir "engine") | Out-Null
New-Item -ItemType Directory -Path (Join-Path $OutDir "corpus") | Out-Null

# --- frontend ---
Copy-Item (Join-Path $SourceWeb "static\index.html") (Join-Path $OutDir "static\index.html") -Force

# --- motor RAG real (infraestructura -- se importa como modulo, nunca se indexa) ---
foreach ($f in @("rag_faiss.py", "embeddings.py", "relevance.py")) {
    $src = Join-Path $SourceCore $f
    if (Test-Path $src) {
        Copy-Item $src (Join-Path $OutDir "engine\$f") -Force
    } else {
        Write-Host "AVISO: no encontre $src, lo salteo." -ForegroundColor Yellow
    }
}

# --- corpus: elegiste "todo src/core" (incluye orchestrator.py) ---
# OJO -- vos ya sabes esto, pero queda documentado en el propio README que
# se genera: esto expone codigo real de tu producto en el panel "ver
# contexto recuperado" de la demo. Si despues preferis un corpus sin ese
# riesgo, dejá en corpus\ solo los 3 archivos que tambien estan en engine\
# (rag_faiss.py, embeddings.py, relevance.py) y borra el resto, o apunta
# SOVNODE_CORPUS_DIR a otra carpeta antes de arrancar el server.
Get-ChildItem -Path $SourceCore -Filter "*.py" -File | ForEach-Object {
    Copy-Item $_.FullName (Join-Path $OutDir "corpus\$($_.Name)") -Force
}
$nCorpus = (Get-ChildItem (Join-Path $OutDir "corpus") -Filter "*.py").Count
Write-Host "Corpus: $nCorpus archivos .py copiados desde src\core (incluye orchestrator.py)." -ForegroundColor Yellow

# =====================================================================
# app.py
# =====================================================================
$appPy = @'
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SovNode Web -- generado automaticamente por generar_web_sovnode.ps1
(MonolitoPersonal). Si editas ESTE archivo a mano, actualiza tambien el
bloque $appPy de generar_web_sovnode.ps1 -- si no, la proxima vez que
alguien corra el generador (por ejemplo para refrescar corpus/ con
codigo nuevo) te pisa estos cambios.

Estructura de esta carpeta (autocontenida, no depende de MonolitoPersonal):
    app.py            <- este archivo
    static/index.html <- frontend
    engine/           <- motor RAG real (rag_faiss.py, embeddings.py,
                         relevance.py) -- codigo de infraestructura, se
                         importa como modulo, NUNCA se indexa como corpus
    corpus/           <- codigo que la demo indexa y sobre el que se
                         puede preguntar (podes cambiar SOVNODE_CORPUS_DIR
                         para apuntar a otra carpeta sin regenerar nada)

BYOK real: la API key (Anthropic o Gemini) viaja en cada request y NUNCA
se guarda en disco, en logs, ni en ningun lado -- vive solo en la memoria
del proceso durante esa llamada puntual. Los mensajes de error tampoco
la incluyen (se scrubea defensivamente, ver `_scrub`).

Endurecimiento para exponerla publicamente (ver README.md):
    - Rate limit simple por IP en /api/ask (en memoria, alcanza para un
      solo proceso; configurable con SOVNODE_RATE_LIMIT_MAX y
      SOVNODE_RATE_LIMIT_WINDOW).
    - Limites de longitud en pregunta/API key/modelo para evitar abuso.
    - Nunca se filtra un traceback crudo al cliente (handler generico).
    - Si lo deployas detras de un reverse proxy (nginx/Caddy), setea
      SOVNODE_TRUST_PROXY_HEADERS=1 para que el rate limit cuente la IP
      real del visitante (X-Forwarded-For) en vez de la del proxy.

Arranque:
    pip install -r requirements.txt
    python -m uvicorn app:app --reload --port 8000
Despues abri http://localhost:8000 en el navegador.
"""
import os
import re
import sys
import threading
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import tiktoken

# --- motor RAG (infraestructura, nunca se expone como corpus) ---
ENGINE_DIR = Path(__file__).resolve().parent / "engine"
sys.path.insert(0, str(ENGINE_DIR))

import rag_faiss  # noqa: E402
import embeddings as embeddings_mod  # noqa: E402

# --- corpus (lo que la demo indexa y sobre lo que se puede preguntar) ---
CORPUS_DIR = Path(os.environ.get("SOVNODE_CORPUS_DIR") or (Path(__file__).resolve().parent / "corpus"))

ENC = tiktoken.get_encoding("cl100k_base")


def count_tokens(text: str) -> int:
    return len(ENC.encode(text or "", disallowed_special=()))


# --- lookup lexico exacto (identico al validado en benchmark_rag_savings.py) ---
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
        combined = combined[:max_context_chars] + "\n...[Contexto truncado por limite de ventana]"
    return combined, candidates


# --- estado del indice (se arma una sola vez al arrancar) ---
LOCK = threading.Lock()
WORKSPACE_RAG = rag_faiss.LocalVectorRAG(vector_dim=384)
ALL_CHUNKS = []
FILE_TOKENS = {}
INDEX_STATUS = {"ready": False, "n_files": 0, "n_chunks": 0, "embedding_mode": "unknown"}

LIMIT = 3
MAX_CONTEXT_CHARS = 1200


def build_index():
    py_files = sorted(CORPUS_DIR.glob("*.py"))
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


app = FastAPI(title="SovNode Web", lifespan=lifespan)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    # Defensa en profundidad: pase lo que pase, nunca se filtra un traceback
    # crudo (con rutas de disco, etc.) al cliente. El detalle real queda
    # solo en la consola/logs del server.
    return JSONResponse(status_code=500, content={"error": "Error interno del servidor."})


GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"
GEMINI_DEFAULT_MODEL = "gemini-3.6-flash"  # mismo default que orchestrator.py


def build_prompt(context: str, question: str) -> str:
    """Unica fuente de verdad del prompt real -- se usa tanto para contar
    tokens (para que el numero de ahorro sea honesto y comparable 1 a 1
    con el uso real que reporta la API) como para las llamadas de verdad
    a Claude/Gemini, asi nunca pueden desincronizarse."""
    return (
        f"Contexto de codigo relevante (proyecto SovNode):\n\n{context}\n\n"
        f"Pregunta del usuario: {question}\n\n"
        "Responde basandote SOLO en el contexto de arriba. "
        "Si el contexto no alcanza para responder con precision, decilo explicitamente."
    )


def _scrub(text: str, secret: Optional[str]) -> str:
    """Defensa en profundidad: si por lo que sea la excepcion de la libreria
    HTTP terminara incluyendo la API key en su mensaje (no deberia, viaja
    por header, no por URL ni body-eco), esto la tapa antes de que llegue
    al cliente."""
    if secret:
        text = text.replace(secret, "***")
    return text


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
    piensa por defecto y esas partes NO son la respuesta real)."""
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
        raise RuntimeError(f"Gemini API devolvio HTTP {resp.status_code}: {detail}")
    data = resp.json()
    candidates = data.get("candidates", []) or []
    if not candidates:
        block_reason = (data.get("promptFeedback", {}) or {}).get("blockReason", "")
        raise RuntimeError(f"Gemini no devolvio candidatos (blockReason: {block_reason})")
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


# =====================================================================
# Rate limiting simple por IP (en memoria -- alcanza para un solo
# proceso; si algun dia esto corre con varios workers/replicas hace
# falta un backend compartido tipo Redis, pero para esta demo un dict
# en memoria es honesto y suficiente).
# =====================================================================
RATE_LIMIT_MAX_REQUESTS = int(os.environ.get("SOVNODE_RATE_LIMIT_MAX", "20"))
RATE_LIMIT_WINDOW_SECONDS = int(os.environ.get("SOVNODE_RATE_LIMIT_WINDOW", "60"))
TRUST_PROXY_HEADERS = os.environ.get("SOVNODE_TRUST_PROXY_HEADERS", "").strip().lower() in ("1", "true", "yes")

MAX_QUESTION_CHARS = 2000
MAX_API_KEY_CHARS = 512
MAX_MODEL_CHARS = 128

_rate_limit_lock = threading.Lock()
_rate_limit_hits = defaultdict(deque)


def _client_ip(request: Request) -> str:
    if TRUST_PROXY_HEADERS:
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def check_rate_limit(request: Request) -> Optional[str]:
    ip = _client_ip(request)
    now = time.monotonic()
    with _rate_limit_lock:
        hits = _rate_limit_hits[ip]
        while hits and now - hits[0] > RATE_LIMIT_WINDOW_SECONDS:
            hits.popleft()
        if len(hits) >= RATE_LIMIT_MAX_REQUESTS:
            return "Demasiadas preguntas seguidas desde tu conexión. Esperá un minuto y volvé a intentar."
        hits.append(now)
    return None


@app.get("/api/status")
def status():
    return INDEX_STATUS


@app.post("/api/ask")
def ask(req: AskRequest, request: Request):
    limit_error = check_rate_limit(request)
    if limit_error:
        return {"error": limit_error}

    if not INDEX_STATUS["ready"]:
        return {"error": "El indice todavia se esta construyendo, espera unos segundos y reintenta."}

    q = req.question.strip()
    if not q:
        return {"error": "Escribi una pregunta."}
    if len(q) > MAX_QUESTION_CHARS:
        return {"error": f"Tu pregunta es demasiado larga (máximo {MAX_QUESTION_CHARS} caracteres)."}

    if req.provider not in ("anthropic", "gemini"):
        return {"error": f"Proveedor desconocido: {req.provider!r}. Usá 'anthropic' o 'gemini'."}
    if req.api_key and len(req.api_key) > MAX_API_KEY_CHARS:
        return {"error": "Esa API key no tiene un formato válido."}
    if req.model and len(req.model) > MAX_MODEL_CHARS:
        return {"error": "Ese nombre de modelo no tiene un formato válido."}

    exact_ctx, symbols = exact_symbol_context(q, ALL_CHUNKS, limit=LIMIT, max_context_chars=MAX_CONTEXT_CHARS)
    if exact_ctx:
        context, method = exact_ctx, f"lexico exacto ({', '.join(symbols)})"
    else:
        context = rag_faiss.fetch_hybrid_context(
            q, memory_graph=None, vector_rag=None,
            workspace_vector_rag=WORKSPACE_RAG, longterm_vector_rag=None,
            lock=LOCK, limit=LIMIT, max_context_chars=MAX_CONTEXT_CHARS,
        )
        method = "semantico" if not symbols else "semantico (simbolo no encontrado literal)"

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
            msg = f"No se pudo llamar a {provider_label}: {type(exc).__name__}: {exc}"
            result["error"] = _scrub(msg, req.api_key)

    return result


_static_dir = Path(__file__).resolve().parent / "static"
if _static_dir.exists():
    app.mount("/", StaticFiles(directory=str(_static_dir), html=True), name="static")
'@
Write-Utf8NoBom -Path (Join-Path $OutDir "app.py") -Content $appPy

# =====================================================================
# requirements.txt
# =====================================================================
$reqTxt = @'
fastapi>=0.110
uvicorn[standard]>=0.29
pydantic>=2.6
tiktoken>=0.7
numpy>=1.26
faiss-cpu>=1.8
fastembed>=0.3
anthropic>=0.34
requests>=2.31
'@
Write-Utf8NoBom -Path (Join-Path $OutDir "requirements.txt") -Content $reqTxt

# =====================================================================
# README.md
# =====================================================================
$readme = @'
# SovNode Web

Carpeta autocontenida, generada por `generar_web_sovnode.ps1` desde
MonolitoPersonal. No depende de esa carpeta para correr -- se puede
copiar entera a donde vaya a vivir la web oficial de SovNode.

## Que es esto

Una demo real (no una maqueta) del motor de RAG hibrido de SovNode:
en vez de mandarle a un modelo de IA todo el codigo de un proyecto,
recupera solo el fragmento relevante para la pregunta (lookup lexico
exacto + busqueda semantica vectorial) y muestra en vivo cuantos
tokens se ahorra eso, comparado con pegar todo el codigo.

BYOK (Bring Your Own Key): quien la usa pone su propia API key de
Anthropic o de Gemini. Esa key viaja en cada pedido y nunca se guarda
en disco, en logs, ni en ningun lado -- solo vive en memoria durante
esa llamada puntual.

## Estructura

- `app.py` -- backend (FastAPI).
- `static/index.html` -- frontend (una sola pagina, sin build step).
- `engine/` -- el motor de RAG en si (`rag_faiss.py`, `embeddings.py`,
  `relevance.py`). Es codigo de infraestructura: se importa como
  modulo de Python, nunca se indexa ni se muestra como resultado.
- `corpus/` -- el codigo sobre el que la demo responde preguntas. Se
  puede reemplazar por otra carpeta sin tocar nada de codigo, seteando
  la variable de entorno `SOVNODE_CORPUS_DIR` antes de arrancar.

## Nota importante sobre el corpus (leelo antes de publicar)

Esta version se genero con el corpus = TODO `src/core` de
MonolitoPersonal, incluido `orchestrator.py` (tu logica de producto).
Eso significa que la demo, ante la pregunta correcta, puede devolver
en el panel "ver contexto recuperado" fragmentos reales de ese codigo
-- fue una decision explicita al generar esta carpeta, pero conviene
tenerla presente antes de subir esto a un dominio publico. El rate
limit y los demas endurecimientos de abajo bajan el riesgo de abuso
masivo (costos, DoS), pero NO evitan que alguien paciente, con pocas
preguntas bien elegidas y repartidas en el tiempo, vaya reconstruyendo
fragmentos reales de ese codigo -- eso solo lo resuelve el punto 1 de
la lista siguiente.

Si mas adelante preferis que la demo publica no pueda exponer nada
sensible, hay dos formas rapidas de lograrlo sin tocar `app.py`:

1. Vaciar `corpus/` y dejar copiados ahi solo los archivos que ya estan
   en `engine/` (`rag_faiss.py`, `embeddings.py`, `relevance.py`). La
   demo sigue siendo 100% real, solo que pregunta sobre el motor en
   vez del producto completo.
2. Arrancar el server con `SOVNODE_CORPUS_DIR` apuntando a cualquier
   otra carpeta de codigo que quieras usar como ejemplo.

## Seguridad

Lo que ya trae `app.py` de fabrica, pensado para poder exponerla en
un dominio publico sin supervision constante:

- **Rate limit por IP en `/api/ask`**, en memoria (alcanza para un
  solo proceso). Default: 20 preguntas por minuto por IP. Se ajusta
  con las variables de entorno `SOVNODE_RATE_LIMIT_MAX` y
  `SOVNODE_RATE_LIMIT_WINDOW` (segundos) antes de arrancar el server.
  Si el deploy real esta detras de un reverse proxy (nginx, Caddy),
  seteá `SOVNODE_TRUST_PROXY_HEADERS=1` para que el limite cuente la
  IP real del visitante (header `X-Forwarded-For`) en vez de la del
  proxy -- sin esa variable, todos los pedidos por detras del proxy
  compartirian el mismo contador.
- **Limites de longitud**: preguntas de hasta 2000 caracteres, API
  keys y nombres de modelo con un tope razonable -- para no permitir
  pedidos absurdamente grandes que gasten CPU/memoria de mas.
- **Nunca se filtra un traceback crudo al cliente**: cualquier error
  no previsto devuelve un mensaje generico (`Error interno del
  servidor`) con status 500; el detalle real queda solo en la consola
  del server, nunca en la respuesta HTTP.
- **La API key nunca se guarda ni se loguea**, y los mensajes de error
  la scrubean defensivamente antes de devolverlos, por si alguna
  libreria llegara a incluirla en una excepcion.

Lo que sigue siendo responsabilidad de donde la deployes (no de
`app.py`): HTTPS (lo pone el reverse proxy), y la decision del corpus
de arriba si te importa no exponer codigo de producto.

## Como correrla

```
pip install -r requirements.txt
python -m uvicorn app:app --reload --port 8000
```

Despues abri `http://localhost:8000` en el navegador.

En Windows, si `uvicorn` no se reconoce como comando (pasa cuando la
carpeta de Scripts de Python no esta en el PATH), usa
`python -m uvicorn app:app --reload --port 8000` como arriba en vez
de `uvicorn app:app ...` a secas.

## Para deployarla en un dominio real

Esto corre como cualquier app FastAPI/ASGI: detras de un
reverse proxy (nginx, Caddy) con `uvicorn`/`gunicorn+uvicorn workers`,
o containerizada. El rate limit y los demas endurecimientos de arriba
ya vienen incluidos; lo unico que agrega el reverse proxy es HTTPS y,
si corresponde, reenviar `X-Forwarded-For` (ver la nota de
`SOVNODE_TRUST_PROXY_HEADERS` arriba).
'@
Write-Utf8NoBom -Path (Join-Path $OutDir "README.md") -Content $readme

Write-Host ""
Write-Host "Listo. Carpeta generada en: $OutDir" -ForegroundColor Green
Write-Host "Para probarla:"
Write-Host "  cd `"$OutDir`""
Write-Host "  pip install -r requirements.txt"
Write-Host "  python -m uvicorn app:app --reload --port 8000"
Write-Host ""

try { Invoke-Item $OutDir } catch { }
