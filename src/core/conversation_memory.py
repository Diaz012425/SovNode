"""
Memoria de conversacion en 3 bloques (2026-11-16).

    ANCLA   (detallada, casi fija): objetivo, reglas y decisiones de los primeros mensajes.
    MEDIO   (poco detalle):         lo ocurrido entre el inicio y los mensajes recientes.
    RECIENTES (completos):          los ultimos RECENT_N mensajes, sin resumir.

El resumen lo escribe el modelo LOCAL (costo en nube $0) en segundo plano, DESPUES de
responder. Nunca bloquea un turno ni lanza: ante cualquier fallo conserva la memoria anterior.
Un resumen puede omitir detalles: el bloque se etiqueta como tal para que el modelo de nube
no lo trate como texto literal. Guarda el estado en la tabla `conversation_summary`.
"""
from __future__ import annotations

import logging
import re
import threading
import time
from typing import Callable, List, Optional, Tuple

logger = logging.getLogger(__name__)

RECENT_N = 8              # mensajes recientes que se mandan completos
COMPACT_MIN_NEW = 8       # cuantos mensajes viejos sin resumir disparan una compresion
MAX_RECENT_WINDOW = 12    # tope de mensajes completos (recientes + aun sin resumir)
BACKLOG_MAX = 24          # historial viejo acumulado: solo se resumen los ultimos 24 (el resto sigue buscable)
MAX_MSGS_PER_COMPACT = 12  # lote chico: los modelos locales pequenos pierden datos con lotes grandes
INPUT_CHAR_BUDGET = 6000  # texto maximo de mensajes nuevos por compresion (cabe en el ctx local)
PER_TURN_CHARS = 520      # cada mensaje viejo se recorta (inicio + final) antes de resumir
ANCHOR_MAX = 1300
MIDDLE_MAX = 1600

_TOOL_RE = re.compile(r"```toolresult-([\w\-]+)\n.*?```", re.S)

SYSTEM_PROMPT = (
    "Eres un archivista exacto. Resumes conversaciones sin inventar nada. Conservas nombres "
    "de archivos, funciones, numeros y decisiones tal cual. Respondes en español."
)


def _clean(role_content: str) -> str:
    t = _TOOL_RE.sub(lambda m: f"[herramienta {m.group(1)}]", role_content or "")
    t = re.sub(r"\n{3,}", "\n\n", t).strip()
    if len(t) > PER_TURN_CHARS:
        half = PER_TURN_CHARS // 2
        t = t[:half].rstrip() + " [...] " + t[-half:].lstrip()
    return t


def _cap(text: str, limit: int) -> str:
    text = (text or "").strip()
    return text if len(text) <= limit else text[:limit].rsplit("\n", 1)[0].rstrip()


_EMPTYISH = re.compile(r"\W*(sin datos( todavia| aun)?|vac[ií]o|vac[ií]a|no hay|ninguno|ninguna|n/?a)\W*", re.I)


def _as_text(v) -> str:
    if isinstance(v, str):
        return v.strip()
    if isinstance(v, (list, tuple)):
        return "\n".join("- " + _as_text(x) for x in v if _as_text(x))
    if isinstance(v, dict):
        return "\n".join(f"{k}: {_as_text(x)}" for k, x in v.items() if _as_text(x))
    return str(v).strip() if v is not None else ""


def _valid(anchor: str, middle: str) -> bool:
    return all(len(t) >= 15 and not _EMPTYISH.fullmatch(t) for t in (anchor, middle))


def _parse_json(raw: str) -> Optional[Tuple[str, str]]:
    import json
    i, j = raw.find("{"), raw.rfind("}")
    if i == -1 or j <= i:
        return None
    try:
        data = json.loads(raw[i:j + 1])
    except Exception:
        return None
    if not isinstance(data, dict):
        return None
    low = {str(k).lower().strip(): v for k, v in data.items()}
    anchor, middle = _as_text(low.get("ancla")), _as_text(low.get("medio"))
    return (anchor, middle) if _valid(anchor, middle) else None


def _sentences(text: str) -> List[str]:
    parts = re.split(r"(?<=[.!?])\s+|\n+", text or "")
    return [p.strip() for p in parts if p and p.strip()]


def _norm(sent: str) -> str:
    return re.sub(r"[\W_]+", " ", sent.lower()).strip()


def dedupe(anchor: str, middle: str) -> Tuple[str, str]:
    """Quita frases repetidas dentro de cada bloque y del MEDIO las que ya estan en el ANCLA.
    Ahorra tokens y evita que el relleno del modelo local llene el resumen. Si el MEDIO queda
    demasiado corto, se conserva el original."""
    seen, a_out = set(), []
    for sent in _sentences(anchor):
        k = _norm(sent)
        if k and k not in seen:
            seen.add(k); a_out.append(sent)
    m_out = []
    for sent in _sentences(middle):
        k = _norm(sent)
        if k and k not in seen:
            seen.add(k); m_out.append(sent)
    new_a, new_m = " ".join(a_out), " ".join(m_out)
    if len(new_a) < 15:
        new_a = anchor
    if len(new_m) < 15:
        new_m = middle
    return new_a, new_m


def _salvage_json(raw: str) -> Optional[Tuple[str, str]]:
    """Rescata ancla/medio de un JSON CORTADO a la mitad (el modelo llego al tope de tokens)."""
    m = re.search(r'"ancla"\s*:\s*"(.*?)"\s*,\s*"medio"\s*:\s*"(.*)', raw or "", re.S | re.I)
    if not m:
        return None
    unesc = lambda t: t.replace("\\n", "\n").replace('\\"', '"').strip()
    anchor = unesc(m.group(1))
    middle = unesc(re.sub(r'"?\s*\}?\s*$', "", m.group(2).rstrip()))
    return (anchor, middle) if _valid(anchor, middle) else None


def parse_sections(raw: str) -> Optional[Tuple[str, str]]:
    """Extrae (ancla, medio): primero como JSON {"ancla":..., "medio":...} (modo recomendado,
    Ollama lo fuerza con format=json) y, si no, como secciones de texto ('### ANCLA', '**MEDIO**',
    'Ancla:' ...). None si el formato no es valido o los campos son vacios/de relleno."""
    raw = raw or ""
    got = _parse_json(raw) or _salvage_json(raw)
    if got:
        got = dedupe(*got)
        return _cap(got[0], ANCHOR_MAX), _cap(got[1], MIDDLE_MAX)
    hdr = r"^[ \t]*(?:#{1,6}[ \t]*)?(?:\*\*|__)?[ \t]*@@NAME@@[ \t]*(?:\*\*|__)?[ \t]*:?[ \t]*(?:\*\*|__)?[ \t]*$"
    ma = re.search(hdr.replace("@@NAME@@", "ANCLA"), raw, re.M | re.I)
    mm = re.search(hdr.replace("@@NAME@@", "MEDIO"), raw, re.M | re.I)
    if not ma or not mm or mm.start() < ma.end():
        return None
    anchor = raw[ma.end():mm.start()].strip()
    middle = raw[mm.end():].strip()
    if not _valid(anchor, middle):
        return None
    anchor, middle = dedupe(anchor, middle)
    return _cap(anchor, ANCHOR_MAX), _cap(middle, MIDDLE_MAX)


def with_suppress(fn, *args) -> None:
    try:
        fn(*args)
    except Exception:
        pass


class ConversationMemory:
    def __init__(self, memory_graph) -> None:
        self.mg = memory_graph
        self._thread_lock = threading.Lock()
        self.last_error = ""
        self._ensure()

    # -- almacenamiento --------------------------------------------------
    def _ensure(self) -> None:
        try:
            with self.mg._get_connection() as conn:
                conn.execute(
                    "CREATE TABLE IF NOT EXISTS conversation_summary ("
                    "id INTEGER PRIMARY KEY CHECK(id=1), anchor TEXT NOT NULL DEFAULT '', "
                    "middle TEXT NOT NULL DEFAULT '', covered_until REAL NOT NULL DEFAULT 0, "
                    "updated_at REAL)"
                )
                # Un resumen POR CONVERSACION (la tabla vieja de una sola fila queda sin uso).
                conn.execute(
                    "CREATE TABLE IF NOT EXISTS conversation_summary_s ("
                    "session_id TEXT PRIMARY KEY, anchor TEXT NOT NULL DEFAULT '', "
                    "middle TEXT NOT NULL DEFAULT '', covered_until REAL NOT NULL DEFAULT 0, "
                    "updated_at REAL)"
                )
                conn.commit()
        except Exception as exc:
            logger.debug("conversation_summary no disponible: %s", exc)

    def _sid(self, sid: Optional[str] = None) -> str:
        return sid if sid is not None else getattr(self.mg, "session_id", "")

    def _state(self, sid: Optional[str] = None) -> Tuple[str, str, float]:
        sid = self._sid(sid)
        try:
            with self.mg._get_connection() as conn:
                row = conn.execute(
                    "SELECT anchor, middle, covered_until FROM conversation_summary_s WHERE session_id=?", (sid,)
                ).fetchone()
                if not row:
                    return "", "", 0.0
                anchor, middle, cov = row[0], row[1], float(row[2] or 0.0)
                if cov > 0:
                    still = conn.execute(
                        "SELECT COUNT(*) FROM conversation_turns WHERE timestamp <= ? AND session_id = ?", (cov, sid)
                    ).fetchone()[0]
                    if not still:  # el historial se borro: el resumen ya no corresponde
                        conn.execute("DELETE FROM conversation_summary_s WHERE session_id=?", (sid,))
                        conn.commit()
                        return "", "", 0.0
                return anchor or "", middle or "", cov
        except Exception:
            return "", "", 0.0

    def _older_uncovered(self, sid: Optional[str] = None) -> List[Tuple[str, str, float]]:
        sid = self._sid(sid)
        _a, _m, cov = self._state(sid)
        try:
            with self.mg._get_connection() as conn:
                rows = conn.execute(
                    "SELECT role, content, timestamp FROM conversation_turns "
                    "WHERE timestamp > ? AND session_id = ? ORDER BY timestamp ASC", (cov, sid)
                ).fetchall()
        except Exception:
            return []
        rows = [(r[0], r[1], float(r[2])) for r in rows]
        return rows[:-RECENT_N] if len(rows) > RECENT_N else []

    def recent_window(self) -> List[str]:
        """Mensajes COMPLETOS que se mandan al modelo: todos los que aun no estan en el resumen
        (siempre incluye los ultimos RECENT_N), con tope MAX_RECENT_WINDOW. Asi ningun mensaje
        queda invisible entre el resumen y los recientes."""
        sid = self._sid()
        _a, _m, cov = self._state(sid)
        try:
            with self.mg._get_connection() as conn:
                rows = conn.execute(
                    "SELECT role, content FROM conversation_turns WHERE timestamp > ? AND session_id = ? "
                    "ORDER BY timestamp DESC LIMIT ?", (cov, sid, MAX_RECENT_WINDOW)
                ).fetchall()
        except Exception:
            return []
        return [f"{str(r[0]).capitalize()}: {r[1]}" for r in reversed(rows)]

    # -- lectura para el prompt -----------------------------------------
    def global_block(self) -> str:
        """MEMORIA GENERAL: lo que el usuario pidio recordar para todas las conversaciones."""
        try:
            items = self.mg.list_global_memories(30)
        except Exception:
            items = []
        if not items:
            return ""
        body, used = [], 0
        for t in reversed(items):  # las mas nuevas primero si hay que recortar
            t = " ".join(str(t).split())
            if used + len(t) > 2500:
                break
            body.append("- " + t)
            used += len(t)
        return ("[MEMORIA GENERAL — cosas que el usuario pidio recordar en TODAS las conversaciones; "
                "usalas solo si vienen al caso]\n" + "\n".join(reversed(body)) + "\n[FIN MEMORIA GENERAL]\n\n")

    def block(self) -> str:
        g = self.global_block()
        anchor, middle, _cov = self._state()
        if not anchor and not middle:
            return g
        parts = [
            "[MEMORIA DE LA CONVERSACION — resumen automatico de mensajes anteriores; "
            "puede omitir detalles, no es texto literal]"
        ]
        if anchor:
            parts.append("ANCLA (objetivo, reglas y decisiones del inicio):\n" + anchor)
        if middle:
            parts.append("RESUMEN DEL MEDIO:\n" + middle)
        parts.append("[FIN MEMORIA — abajo van los mensajes recientes completos]")
        return g + "\n".join(parts) + "\n\n"

    # -- compresion -------------------------------------------------------
    def needs_compaction(self, sid: Optional[str] = None) -> bool:
        return len(self._older_uncovered(sid)) >= COMPACT_MIN_NEW

    def _dump_failure(self, reason: str, prompt: str, raw: str) -> None:
        """Guarda la ultima falla en <carpeta de la BD>/logs/memoria_fallo.txt para diagnosticar."""
        self.last_error = reason
        try:
            import os
            d = os.path.join(str(self.mg.db_path.resolve().parent), "logs")
            os.makedirs(d, exist_ok=True)
            with open(os.path.join(d, "memoria_fallo.txt"), "w", encoding="utf-8") as f:
                f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} | {reason}\n"
                        f"prompt: {len(prompt)} caracteres\n\n--- PROMPT (primeros 2500) ---\n{prompt[:2500]}"
                        f"\n\n--- RESPUESTA CRUDA ({len(raw or '')} car.) ---\n{(raw or '')[:3500]}\n")
        except Exception:
            pass

    def compact(self, llm: Callable[[str], str], sid: Optional[str] = None) -> bool:
        """Actualiza ancla+medio con los mensajes viejos sin resumir. True si avanzo."""
        self.last_error = ""
        sid = self._sid(sid)  # fijo: aunque el usuario cambie de pestaña mientras se comprime
        older = self._older_uncovered(sid)
        if len(older) < COMPACT_MIN_NEW:
            return False
        if len(older) > BACKLOG_MAX:
            older = older[-BACKLOG_MAX:]
        chunk, used = [], 0
        for role, content, ts in older:
            line = f"{role.capitalize()}: {_clean(content)}"
            if (used + len(line) > INPUT_CHAR_BUDGET or len(chunk) >= MAX_MSGS_PER_COMPACT) and chunk:
                break
            chunk.append((line, ts))
            used += len(line)
        anchor, middle, _cov = self._state(sid)
        prompt = (
            "Tarea: actualizar la memoria de una conversacion. Responde SOLO con un JSON de este tipo:\n"
            '{"ancla": "texto", "medio": "texto"}\n'
            '- "ancla": objetivo del usuario, reglas o preferencias que dio, decisiones importantes y '
            "nombres exactos de archivos/funciones. Maximo 6 lineas. Conserva lo de la MEMORIA PREVIA; "
            "cambialo solo si los mensajes nuevos traen reglas o decisiones nuevas.\n"
            '- "medio": hechos, resultados y pendientes de la conversacion, incluyendo lo que ya habia '
            "en la memoria previa. Maximo 6 lineas. No inventes nada. Conserva nombres, numeros y rutas tal cual.\n"
            '- Escribe UNA linea por cada dato concreto. NO omitas reglas, preferencias, decisiones, '
            'numeros, nombres ni tareas pendientes (marca estas ultimas con "Pendiente:"). '
            'Ignora saludos y mensajes de relleno como "ok", "gracias" o "sigue".\n'
            '- Nunca dejes un campo vacio ni escribas "vacio": si no hay datos nuevos, repite la memoria previa.\n\n'
            f"MEMORIA PREVIA - ancla: {anchor or 'sin datos todavia'}\n"
            f"MEMORIA PREVIA - medio: {middle or 'sin datos todavia'}\n\n"
            "MENSAJES NUEVOS:\n" + "\n".join(l for l, _ in chunk)
        )
        try:
            raw = llm(prompt)
        except Exception as exc:
            logger.debug("Compresion de conversacion fallo: %s", exc)
            self._dump_failure(f"excepcion al llamar al modelo: {exc!r}", prompt, "")
            return False
        parsed = parse_sections(raw or "")
        if not parsed:
            if not (raw or "").strip():
                self._dump_failure("el modelo local no respondio (Ollama ocupado, apagado o timeout)", prompt, raw)
            else:
                self._dump_failure("la respuesta no tenia el formato pedido (JSON con ancla y medio)", prompt, raw)
            return False
        new_anchor, new_middle = parsed
        try:
            with self.mg._get_connection() as conn:
                conn.execute("DELETE FROM conversation_summary_s WHERE session_id=?", (sid,))
                conn.execute(
                    "INSERT INTO conversation_summary_s (session_id, anchor, middle, covered_until, updated_at) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (sid, new_anchor, new_middle, chunk[-1][1], time.time()),
                )
                conn.commit()
        except Exception as exc:
            self._dump_failure(f"no se pudo guardar el resumen: {exc!r}", prompt, raw)
            return False
        return True

    def schedule(
        self,
        llm: Callable[[str], str],
        log: Optional[Callable[[str], None]] = None,
        on_state: Optional[Callable[..., None]] = None,
    ) -> None:
        """Comprime en un hilo de fondo (no bloquea). Si ya hay una en curso, no hace nada."""
        if not self._thread_lock.acquire(blocking=False):
            return

        sid = self._sid()

        def _run() -> None:
            t0 = time.monotonic()
            try:
                if self.needs_compaction(sid):
                    if on_state:
                        with_suppress(on_state, "start", True, 0.0, "")
                    ok = self.compact(llm, sid)
                    if on_state:
                        with_suppress(on_state, "done", ok, time.monotonic() - t0, self.last_error)
                    if log:
                        log(f"[MEMORIA] compresion de conversacion {'OK' if ok else 'omitida: ' + self.last_error} "
                            f"({time.monotonic() - t0:.1f}s, modelo local, $0)")
            except Exception as exc:
                logger.debug("schedule memoria: %s", exc)
            finally:
                self._thread_lock.release()

        threading.Thread(target=_run, name="conv-memory", daemon=True).start()
