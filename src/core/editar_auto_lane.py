# -*- coding: utf-8 -*-
"""
editar_auto_lane.py -- Carril de edicion de proyectos de VARIOS archivos (2-dic-2026).

Conecta mapa_proyecto.editar_auto al chat: proyecto chico (<= 40.000 car.) -> 1 llamada con todo el codigo + lista exacta de
apariciones; proyecto grande -> mapa en 2 pasos. Medido en bench_mapa.py (ver SOVNODE_ESTADO_COMPLETO.md, 9.146 y 9.148).

Seguridad (por que no puede romper el proyecto del usuario):
  - APAGADO por defecto. Se enciende con la variable SOVNODE_EDITAR_AUTO=1.
  - Trabaja en una COPIA temporal de la carpeta; no toca el original. Solo si TODO sale bien (sin fallos ni errores de la revision)
    devuelve los cambios como llamadas edit_file/write_file, que ejecuta el bucle normal de la app (igual que el carril de edicion).
  - Ante cualquier duda devuelve None: la app sigue por el camino normal. Nunca lanza.
  - Antes de devolver, deja copia de seguridad de cada archivo que va a cambiar en .sovnode_backups/.
"""
import os, re, json, shutil, tempfile, time, contextlib
from typing import Callable, Dict, List, Optional

import mapa_proyecto as MP

MIN_ARCHIVOS = 3   # menos que esto no es un "proyecto": lo atiende el carril de edicion de un solo archivo

_VERBOS = re.compile(
    r"\b(cambia|cambiar|cambiale|modifica|modificar|agrega|agregar|anade|anadir|quita|quitar|elimina|eliminar|borra|renombra|renombrar|"
    r"arregla|arreglar|corrige|corregir|actualiza|actualizar|ajusta|ajustar|reemplaza|reemplazar|mueve|mover|implementa|implementar|"
    r"haz|hazle|ponle|pon|permite|valida|validar|limita|limitar|"
    r"change|modify|add|remove|delete|rename|fix|update|replace|move|implement|make|allow|validate|limit)\b")


def _norm(t: str) -> str:
    import unicodedata
    t = unicodedata.normalize("NFD", str(t or "").lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def es_pedido_de_cambio(user_input: str) -> bool:
    """Barato y conservador: un verbo de cambio, sin ser pregunta ni saludo."""
    t = _norm(user_input).strip()
    n = len(t.split())
    if n < 4 or n > 120 or len(t) > 1500 or "[archivo adjunto" in t:
        return False
    if re.match(r"^(que|como|cual|cuales|por que|cuanto|cuando|donde|quien|explica|sabes|what|how|which|why|when|where|who|explain)\b", t):
        return False
    return bool(_VERBOS.search(t))


def _copiar_proyecto(root: str, rels: List[str], destino: str) -> str:
    base = os.path.join(destino, "proyecto")
    for rel in rels:
        src = os.path.join(root, rel)
        dst = os.path.join(base, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
    os.makedirs(base, exist_ok=True)
    return base


def ejecutar(orq, user_input: str, effective_lang: str, active_model: str, log_cb: Optional[Callable], turn_id, root: str,
             existentes: Optional[List[str]] = None) -> Optional[str]:
    """Devuelve el texto con la(s) llamada(s) a herramienta, o None (camino normal). Nunca lanza."""
    tmp = None
    try:
        if os.environ.get("SOVNODE_EDITAR_AUTO", "0").strip() != "1":
            return None
        if not es_pedido_de_cambio(user_input):
            return None
        rels = MP.listar(root)
        if len(rels) < MIN_ARCHIVOS:
            return None
        tmp = tempfile.mkdtemp(prefix="sovnode_auto_")
        base = _copiar_proyecto(root, rels, tmp)
        total = sum(len(MP.leer(base, r)) for r in rels)
        L = log_cb or (lambda *_a: None)
        L("[EDITAR-AUTO] proyecto de %d archivos (%d car.): %s" % (len(rels), total, "mapa en 2 pasos" if total > MP.UMBRAL_PROYECTO_GRANDE else "todo el codigo + apariciones exactas"))
        en = effective_lang == "English"

        def llamar(system, mensajes, mx):
            contenido = mensajes[-1]["content"]
            if not isinstance(contenido, str):
                contenido = "\n".join(b.get("text", "") for b in contenido)
            orq._no_tools_once = True
            orq._lexical_guard._passthrough = True
            try:
                r, _e, _d = orq._call_llm_raw(contenido, target_model=active_model, lang_override=effective_lang, system_override=system,
                                              num_predict_override=int(mx), log_cb=log_cb, perf_label="EditarAuto")
            finally:
                orq._no_tools_once = False
                orq._lexical_guard._passthrough = False
            r = str(r)
            if r.lstrip().startswith("[ERROR"):
                raise RuntimeError(r[:200])
            return r, {}

        res = MP.editar_auto(base, user_input, llamar, log=None)
        cambiados = list(res.get("cambiados") or [])
        problemas = list(res.get("fallos") or []) + list(res.get("errores") or [])
        if not cambiados or problemas:
            L("[EDITAR-AUTO] no se pudo dejar el cambio limpio (%s); camino normal" % ((problemas[0][:140]) if problemas else "sin cambios"))
            return None
        # ---- construir las llamadas a herramienta a partir de la copia ya verificada
        calls: List[Dict] = []
        respaldos = []
        for rel in cambiados:
            nuevo = MP.leer(base, rel)
            orig_path = os.path.join(root, rel)
            if os.path.isfile(orig_path):
                viejo = open(orig_path, encoding="utf-8", errors="replace").read()
                if viejo == nuevo:
                    continue
                respaldos.append((rel, viejo))
                calls.append({"tool": "edit_file", "parameters": {"path": rel, "edits": orq._lane_build_edits(viejo, nuevo)}})
            else:
                calls.append({"tool": "write_file", "parameters": {"path": rel, "content": nuevo}})
        if not calls:
            return None
        with contextlib.suppress(Exception):
            bd = os.path.join(root, ".sovnode_backups")
            os.makedirs(bd, exist_ok=True)
            sello = time.strftime("%Y%m%d_%H%M%S")
            for rel, viejo in respaldos:
                with open(os.path.join(bd, "%s.%s.bak" % (rel.replace("/", "__"), sello)), "w", encoding="utf-8") as fh:
                    fh.write(viejo)
        lista = ", ".join("`%s`" % c["parameters"]["path"] for c in calls)
        pre = ("I'll update %s with the change you asked for, keeping the rest of the project as it was." % lista) if en else \
              ("Voy a actualizar %s con el cambio que pediste; el resto del proyecto queda como estaba." % lista)
        orq._claude_extra_tool_calls = calls[1:]
        if len(calls) > 1:
            orq._lane_multi_turn = turn_id
        orq._ultimo_archivo_lane = calls[0]["parameters"]["path"]
        L("[EDITAR-AUTO] %d archivo(s) listos y revisados: %s (%d llamada(s) al modelo, modo %s)" % (len(calls), ", ".join(c["parameters"]["path"] for c in calls), res.get("llamadas", 0), res.get("modo_auto")))
        return pre + "\n\n```json\n" + json.dumps(calls[0], ensure_ascii=False) + "\n```"
    except Exception as e:
        with contextlib.suppress(Exception):
            if log_cb:
                log_cb("[EDITAR-AUTO] error interno, camino normal: %r" % (e,))
        return None
    finally:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)
