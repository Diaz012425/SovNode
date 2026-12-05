# -*- coding: utf-8 -*-
"""
mapa_proyecto.py - Editar proyectos de VARIOS archivos sin leerlos enteros (2-dic-2026, SovNode).

1) MAPA (gratis, sin modelo): cada archivo con sus funciones/clases, lineas, que importa y quien lo usa.
     .py   -> ast (exacto)          .js -> busqueda de texto + llaves (aproximado)
     .html -> enlaces, ids y funciones de sus <script>     .css -> reglas
2) EDITAR EN DOS PASOS (el tope lo pone SovNode, no la buena voluntad del modelo):
     a) ELEGIR: el modelo ve SOLO el mapa y el pedido y responde que archivos/funciones necesita (max 4 archivos).
        En esa llamada no hay herramientas: no puede leer nada.
     b) EDITAR: SovNode le manda SOLO esos trozos; el modelo responde con bloques SEARCH/REPLACE por archivo.
     c) REVISAR: sintaxis, imports, nombres que se quitaron y otro archivo sigue usando, enlaces rotos, node --check.
        Si algo falla: UNA reparacion, con permiso para ver UN archivo mas (el que nombra el error).
3) editar_todo(): la comparacion del banco (se le manda el proyecto entero).
4) CREAR con PLAN + CONTRATO (crear_con_plan): un plan corto decide archivos y que nombres ofrece/usa cada uno; luego se escribe
   UN archivo por llamada (cada uno ve el contrato y las firmas REALES de lo ya escrito, no su codigo); se revisa el contrato y,
   si algo falla, se repara con el paso 2 (mapa + trozos). crear_una_llamada() es la comparacion (todo en una respuesta, como hoy).

Funciones puras + `llamar(system, mensajes, max_tokens) -> (texto, uso)` que pone quien lo usa. Nunca lanza hacia afuera.
"""
import ast
import json
import os
import re
import shutil
import subprocess
import sys
from typing import Callable, Dict, List, Optional, Tuple

EXT = (".py", ".js", ".mjs", ".html", ".htm", ".css", ".json", ".md", ".txt")
IGNORAR_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "env", "dist", "build", ".idea", ".vscode", ".pytest_cache"}
MAX_ARCHIVOS = 400
MAX_BYTES = 400_000
MAX_ELEGIDOS = 4

# ============================================================================ listar
def listar(root: str) -> List[str]:
    out = []
    for d, dirs, files in os.walk(root):
        dirs[:] = sorted(x for x in dirs if x not in IGNORAR_DIRS and not x.startswith("."))
        for f in sorted(files):
            if f.startswith(".") or not f.lower().endswith(EXT):
                continue
            p = os.path.join(d, f)
            try:
                if os.path.getsize(p) > MAX_BYTES:
                    continue
            except OSError:
                continue
            out.append(os.path.relpath(p, root).replace("\\", "/"))
            if len(out) >= MAX_ARCHIVOS:
                return out
    return out


def leer(root: str, rel: str) -> str:
    try:
        with open(os.path.join(root, rel), encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except Exception:
        return ""


# ============================================================================ simbolos por lenguaje
def _firma_py(fn) -> str:
    a = fn.args
    nombres = [x.arg for x in getattr(a, "posonlyargs", [])] + [x.arg for x in a.args]
    if a.vararg:
        nombres.append("*" + a.vararg.arg)
    nombres += [x.arg for x in a.kwonlyargs]
    if a.kwarg:
        nombres.append("**" + a.kwarg.arg)
    if nombres and nombres[0] in ("self", "cls"):
        nombres = nombres[1:]
    return ", ".join(nombres)


def simbolos_py(src: str) -> Dict:
    info = {"simbolos": [], "importa": [], "error": ""}
    try:
        t = ast.parse(src)
    except SyntaxError as e:
        info["error"] = "error de sintaxis en la linea %s" % e.lineno
        return info
    for n in t.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            info["simbolos"].append({"nombre": n.name, "tipo": "def", "firma": _firma_py(n), "ini": n.lineno, "fin": n.end_lineno})
        elif isinstance(n, ast.ClassDef):
            met = [{"nombre": m.name, "firma": _firma_py(m), "ini": m.lineno, "fin": m.end_lineno}
                   for m in n.body if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))]
            ini = min([n.lineno] + [d.lineno for d in n.decorator_list])
            info["simbolos"].append({"nombre": n.name, "tipo": "class", "firma": "", "ini": ini, "fin": n.end_lineno, "metodos": met})
        elif isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) and n.targets[0].id.isupper():
            info["simbolos"].append({"nombre": n.targets[0].id, "tipo": "const", "firma": "", "ini": n.lineno, "fin": n.end_lineno})
        elif isinstance(n, ast.ImportFrom) and n.module and n.level == 0:
            info["importa"].append((n.module, [a.name for a in n.names]))
        elif isinstance(n, ast.ImportFrom) and n.level > 0:
            info["importa"].append(((n.module or ""), [a.name for a in n.names]))
        elif isinstance(n, ast.Import):
            for a in n.names:
                info["importa"].append((a.name, []))
    # decoradores de funciones sueltas: el trozo debe incluirlos
    for n in t.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.decorator_list:
            for s in info["simbolos"]:
                if s["nombre"] == n.name:
                    s["ini"] = min([n.lineno] + [d.lineno for d in n.decorator_list])
    return info


_JS_NO = {"if", "for", "while", "switch", "catch", "function", "return", "else", "do", "try", "with", "new", "typeof", "constructor_"}


def _fin_llaves(lineas: List[str], i0: int, abre: str = "{", cierra: str = "}") -> int:
    """Linea (1-based) donde se cierra la primera { que aparece desde la linea i0 (0-based). Ignora strings y comentarios simples."""
    prof, empezo = 0, False
    en_str, esc, en_bloque = None, False, False
    for i in range(i0, len(lineas)):
        s = lineas[i]
        j = 0
        while j < len(s):
            c = s[j]
            if en_bloque:
                if s.startswith("*/", j):
                    en_bloque = False
                    j += 1
            elif en_str:
                if esc:
                    esc = False
                elif c == "\\":
                    esc = True
                elif c == en_str:
                    en_str = None
            elif s.startswith("//", j):
                break
            elif s.startswith("/*", j):
                en_bloque = True
                j += 1
            elif c in "'\"`":
                en_str = c
            elif c == abre:
                prof += 1
                empezo = True
            elif c == cierra:
                prof -= 1
                if empezo and prof <= 0:
                    return i + 1
            j += 1
        if en_str in ("'", '"'):
            en_str = None   # una comilla simple/doble no cruza lineas
        if not empezo and i > i0 + 2:
            return i0 + 1
    return len(lineas)


_JS_DEF = [
    (re.compile(r"^\s*(?:export\s+(?:default\s+)?)?(?:async\s+)?function\s*\*?\s*([A-Za-z_$][\w$]*)\s*\(([^)]*)\)"), "def"),
    (re.compile(r"^\s*(?:export\s+)?(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?(?:function\b[^(]*)?\(([^)]*)\)\s*(?:=>)?"), "def"),
    (re.compile(r"^\s*(?:export\s+)?(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s+)?([A-Za-z_$][\w$]*)\s*=>"), "def"),
    (re.compile(r"^\s*(?:export\s+(?:default\s+)?)?class\s+([A-Za-z_$][\w$]*)"), "class"),
    (re.compile(r"^\s*(?:export\s+)?(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*[\[{]"), "dato"),
]
_JS_MET = re.compile(r"^\s+(?:static\s+)?(?:async\s+)?(?:get\s+|set\s+)?([A-Za-z_$][\w$]*)\s*\(([^)]*)\)\s*\{")


def simbolos_js(src: str, desfase: int = 0, solo_nivel_superior: bool = True) -> Dict:
    lineas = src.split("\n")
    info = {"simbolos": [], "importa": []}
    i = 0
    while i < len(lineas):
        s = lineas[i]
        if solo_nivel_superior and s[:1] in (" ", "\t") and not s.lstrip().startswith(("function", "async function", "class", "const", "let", "var", "export")):
            i += 1
            continue
        hecho = False
        for rx, tipo in _JS_DEF:
            m = rx.match(s)
            if not m:
                continue
            nombre = m.group(1)
            firma = m.group(2) if tipo == "def" and m.lastindex and m.lastindex >= 2 else ""
            if tipo == "def" and "=>" in s and "{" not in s[s.find("=>"):]:
                fin = i + 1   # flecha de una linea
                k = i
                while k + 1 < len(lineas) and not re.search(r"[;,)]\s*$", lineas[k]) and k - i < 12:
                    k += 1
                fin = k + 1
            elif tipo == "dato":
                q = s.find("=")
                ch = next((x for x in s[q + 1:] if x in "[{"), "{")
                fin = _fin_llaves(lineas, i, ch, "]" if ch == "[" else "}")
            else:
                fin = _fin_llaves(lineas, i)
            sim = {"nombre": nombre, "tipo": tipo, "firma": (firma or "").strip(), "ini": i + 1 + desfase, "fin": fin + desfase}
            if tipo == "class":
                met = []
                for k in range(i + 1, fin - 1):
                    mm = _JS_MET.match(lineas[k])
                    if mm and mm.group(1) not in _JS_NO:
                        met.append({"nombre": mm.group(1), "firma": mm.group(2).strip(), "ini": k + 1 + desfase, "fin": _fin_llaves(lineas, k) + desfase})
                sim["metodos"] = met
            info["simbolos"].append(sim)
            i = max(i + 1, fin) if tipo in ("def", "class", "dato") and fin > i + 1 else i + 1
            hecho = True
            break
        if not hecho:
            mi = re.search(r"""(?:import\s[^'"]*from\s*|import\s*\(\s*|require\s*\(\s*)['"](\.{1,2}/[^'"]+)['"]""", s)
            if mi:
                info["importa"].append((mi.group(1), []))
            i += 1
    return info


def info_html(src: str) -> Dict:
    info = {"simbolos": [], "importa": [], "ids": []}
    for ref in re.findall(r"<(?:link\b[^>]*?\bhref|script\b[^>]*?\bsrc)\s*=\s*[\"']([^\"']+)[\"']", src, re.I):
        if not re.match(r"(?:[a-z][a-z0-9+.-]*:|//|#)", ref.strip(), re.I):
            info["importa"].append((ref.strip().split("?")[0], []))
    info["ids"] = re.findall(r"\bid\s*=\s*[\"']([\w-]+)[\"']", src)[:14]
    # funciones de los <script> internos, con su linea real en el archivo (permite editar una pagina grande por partes)
    for m in re.finditer(r"<script\b(?![^>]*\bsrc=)[^>]*>(.*?)</script>", src, re.S | re.I):
        if len(m.group(1)) > 40000 and "SNARTE v1" in m.group(1) or 'id="sn-' in src[max(0, m.start() - 5):m.start() + 40]:
            continue   # bibliotecas que pega SovNode (kit, ARTE, NATURA): no son del usuario
        desfase = src.count("\n", 0, m.start(1))
        sub = simbolos_js(m.group(1), desfase=desfase, solo_nivel_superior=False)
        info["simbolos"] += [x for x in sub["simbolos"] if x["tipo"] in ("def", "class")][:40]
    # secciones grandes: <section id=...>, <header>, <footer>, <style>
    lineas = src.split("\n")
    for i, l in enumerate(lineas):
        m = re.search(r"<(section|header|footer|nav|main|style)\b([^>]*)>", l, re.I)
        if m:
            idm = re.search(r"\bid\s*=\s*[\"']([\w-]+)", m.group(2))
            nombre = "<%s%s>" % (m.group(1).lower(), ("#" + idm.group(1)) if idm else "")
            cierre = "</%s>" % m.group(1).lower()
            fin = next((k + 1 for k in range(i, min(len(lineas), i + 4000)) if cierre in lineas[k].lower()), i + 1)
            info["simbolos"].append({"nombre": nombre, "tipo": "bloque", "firma": "", "ini": i + 1, "fin": fin})
    return info


def info_css(src: str) -> Dict:
    info = {"simbolos": [], "importa": []}
    lineas = src.split("\n")
    i = 0
    while i < len(lineas):
        m = re.match(r"^([^{}@/][^{]*?)\s*\{", lineas[i]) or re.match(r"^(@media[^{]*)\{", lineas[i])
        if m:
            fin = _fin_llaves(lineas, i)
            info["simbolos"].append({"nombre": m.group(1).strip()[:60], "tipo": "regla", "firma": "", "ini": i + 1, "fin": fin})
            i = max(i + 1, fin)
        else:
            i += 1
    return info


# ============================================================================ mapa
def construir_mapa(root: str) -> Dict:
    mapa = {"root": root, "archivos": {}, "usos": {}}
    for rel in listar(root):
        src = leer(root, rel)
        ext = os.path.splitext(rel)[1].lower()
        if ext == ".py":
            inf = simbolos_py(src)
        elif ext in (".js", ".mjs"):
            inf = simbolos_js(src)
        elif ext in (".html", ".htm"):
            inf = info_html(src)
        elif ext == ".css":
            inf = info_css(src)
        else:
            inf = {"simbolos": [], "importa": []}
        inf["lineas"] = src.count("\n") + 1 if src else 0
        mapa["archivos"][rel] = inf
    _calcular_usos(mapa)
    return mapa


def _modulo_a_archivo(mapa: Dict, desde: str, mod: str) -> Optional[str]:
    arch = mapa["archivos"]
    base = os.path.dirname(desde)
    cands = []
    if mod.startswith("."):   # js relativo
        p = os.path.normpath(os.path.join(base, mod)).replace("\\", "/")
        cands = [p, p + ".js", p + ".mjs", p + "/index.js"]
    else:
        p = mod.replace(".", "/")
        cands = [p + ".py", os.path.join(base, p).replace("\\", "/") + ".py", p + "/__init__.py"]
    for c in cands:
        if c in arch:
            return c
    return None


def _calcular_usos(mapa: Dict) -> None:
    arch = mapa["archivos"]
    usos = {r: set() for r in arch}
    # 1) imports y enlaces explicitos
    for rel, inf in arch.items():
        for mod, _n in inf.get("importa", []):
            if rel.endswith((".html", ".htm")):
                dst = os.path.normpath(os.path.join(os.path.dirname(rel), mod)).replace("\\", "/")
            else:
                dst = _modulo_a_archivo(mapa, rel, mod)
            if dst and dst in usos and dst != rel:
                usos[dst].add(rel)
    # 2) js sin modulos (scripts de una pagina comparten nombres globales): A usa B si nombra algo que SOLO B define
    defs = {}
    for rel, inf in arch.items():
        if rel.endswith((".js", ".mjs")):
            for s in inf.get("simbolos", []):
                if len(s["nombre"]) >= 4:
                    defs.setdefault(s["nombre"], set()).add(rel)
    unicos = {n: list(r)[0] for n, r in defs.items() if len(r) == 1}
    if unicos:
        rx = re.compile(r"\b(" + "|".join(re.escape(n) for n in sorted(unicos, key=len, reverse=True)) + r")\b")
        for rel in arch:
            if rel.endswith((".js", ".mjs", ".html", ".htm")):
                for n in set(rx.findall(leer(mapa["root"], rel))):
                    dueno = unicos.get(n)
                    if dueno and dueno != rel:
                        usos[dueno].add(rel)
    mapa["usos"] = {k: sorted(v) for k, v in usos.items()}


def _linea_simbolo(s: Dict, detalle: int) -> str:
    if s["tipo"] == "class":
        mets = s.get("metodos", [])
        if detalle >= 2:
            ms = ", ".join("%s(%s)" % (m["nombre"], m["firma"]) for m in mets[:10])
        else:
            ms = ", ".join(m["nombre"] for m in mets[:10])
        base = "class %s%s" % (s["nombre"], (" L%d-%d" % (s["ini"], s["fin"])) if detalle >= 1 else "")
        return base + ((" [" + ms + (", ..." if len(mets) > 10 else "") + "]") if ms else "")
    if s["tipo"] in ("def",):
        return "%s(%s)%s" % (s["nombre"], s["firma"] if detalle >= 2 else ("..." if s["firma"] else ""), (" L%d-%d" % (s["ini"], s["fin"])) if detalle >= 1 else "")
    return "%s%s" % (s["nombre"], (" L%d-%d" % (s["ini"], s["fin"])) if detalle >= 1 else "")


def texto_mapa(mapa: Dict, max_chars: Optional[int] = None) -> str:
    """El mapa en pocas lineas por archivo. Si no cabe, se quitan firmas, luego lineas, luego simbolos de mas.
    El presupuesto crece con el numero de archivos (7000 + 150 por archivo pasado de 12, tope 20000) y, si aun asi no cabe,
    se acorta CADA linea por igual: nunca se corta el final del mapa (antes los ultimos archivos desaparecian)."""
    n_arch = len(mapa["archivos"])
    if max_chars is None:
        max_chars = min(20000, 7000 + 150 * max(0, n_arch - 12))
    for detalle, tope in ((2, 30), (1, 20), (0, 12), (0, 6), (0, 3)):
        filas = []
        for rel, inf in mapa["archivos"].items():
            partes = ["%s (%d l)" % (rel, inf.get("lineas", 0))]
            if inf.get("error"):
                partes.append("!! " + inf["error"])
            imp = [m for m, _ in inf.get("importa", [])]
            if rel.endswith(".py"):   # solo modulos del proyecto (la libreria estandar no aporta)
                imp = [m for m in imp if _modulo_a_archivo(mapa, rel, m)]
            if imp:
                partes.append(("enlaza: " if rel.endswith((".html", ".htm")) else "importa: ") + ", ".join(imp[:8]))
            u = mapa.get("usos", {}).get(rel)
            if u:
                partes.append("lo usan: " + ", ".join(u[:8]))
            if inf.get("ids"):
                partes.append("ids: " + ", ".join("#" + x for x in inf["ids"][:10]))
            sims = inf.get("simbolos", [])
            if rel.endswith(".css"):
                if sims:
                    partes.append("%d reglas: %s%s" % (len(sims), ", ".join(_linea_simbolo(s, min(detalle, 1)) for s in sims[:tope]), " ..." if len(sims) > tope else ""))
            elif sims:
                if len(sims) > tope:   # al acortar, primero clases y funciones; las constantes al final
                    sims = sorted(sims, key=lambda s: 0 if s["tipo"] in ("class", "def") else 1)
                partes.append("; ".join(_linea_simbolo(s, detalle) for s in sims[:tope]) + (" ..." if len(sims) > tope else ""))
            filas.append(" · ".join(partes))
        txt = "\n".join(filas)
        if len(txt) <= max_chars:
            return txt
    por_linea = max(60, max_chars // max(1, n_arch) - 1)
    return "\n".join(f if len(f) <= por_linea else f[:por_linea - 4] + " ..." for f in filas)


# ============================================================================ apariciones exactas (busqueda de texto, sin modelo)
_TOKEN_RE = re.compile(r"`([^`\s]{3,})`|([A-Za-z_][A-Za-z0-9_]{3,})")
_EXT_APAR = (".py", ".js", ".mjs", ".html", ".htm")


def _nombres_del_pedido(pedido: str) -> List[str]:
    """Identificadores que el pedido menciona y que parecen nombres de codigo: con _ , con mayuscula interior (camelCase) o entre `comillas`."""
    out: List[str] = []
    for m in _TOKEN_RE.finditer(pedido or ""):
        t = (m.group(1) or m.group(2) or "").strip("()")
        t = t.split(".")[-1] if "." in t and t.split(".")[-1] else t
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{2,}", t):
            continue
        if m.group(1) or "_" in t or re.search(r"[a-z][A-Z]", t):
            if t not in out:
                out.append(t)
    return out


def _simbolo_en(inf: Dict, linea: int) -> str:
    """'Clase.metodo' o 'funcion' que contiene esa linea (o '' si no cae dentro de ninguno)."""
    for s in inf.get("simbolos", []):
        if s["ini"] <= linea <= s["fin"]:
            for m in s.get("metodos", []):
                if m["ini"] <= linea <= m["fin"]:
                    return "%s.%s" % (s["nombre"], m["nombre"])
            return s["nombre"]
    return ""


def apariciones(root: str, mapa: Dict, pedido: str, max_archivos: int = 8, max_lineas: int = 30) -> Dict[str, List[Tuple[str, int, str]]]:
    """Para cada nombre de codigo que menciona el pedido: DONDE aparece (archivo, linea, simbolo) en TODO el proyecto.
    Es busqueda de texto exacta: no depende de que el modelo adivine quien llama a quien. Se ignoran nombres que no existen
    (nombres nuevos) o que aparecen por todas partes (demasiado ruido)."""
    res: Dict[str, List[Tuple[str, int, str]]] = {}
    nombres = _nombres_del_pedido(pedido)
    if not nombres:
        return res
    pats = {n: re.compile(r"(?<![A-Za-z0-9_$])" + re.escape(n) + r"(?![A-Za-z0-9_$])") for n in nombres}
    hallado: Dict[str, List[Tuple[str, int, str]]] = {n: [] for n in nombres}
    for rel, inf in mapa["archivos"].items():
        if not rel.endswith(_EXT_APAR):
            continue
        try:
            lineas = leer(root, rel).split("\n")
        except Exception:
            continue
        for i, l in enumerate(lineas, 1):
            for n, p in pats.items():
                if n in l and p.search(l):
                    hallado[n].append((rel, i, _simbolo_en(inf, i)))
    for n, hs in hallado.items():
        if hs and len({h[0] for h in hs}) <= max_archivos and len(hs) <= max_lineas:
            res[n] = hs
    return res


def texto_apariciones(ap: Dict[str, List[Tuple[str, int, str]]]) -> str:
    filas = []
    for n, hs in ap.items():
        filas.append("%s -> %s" % (n, "; ".join("%s:%d%s" % (r, l, (" (en %s)" % s) if s else "") for r, l, s in hs)))
    return "\n".join(filas)


def forzar_apariciones(elec: Dict[str, List[str]], ap: Dict[str, List[Tuple[str, int, str]]], tope: int) -> Dict[str, List[str]]:
    """Los archivos donde aparecen los nombres del pedido entran SIEMPRE (con el simbolo que los contiene); el resto de lo que
    eligio el modelo se queda solo mientras haya sitio (tope)."""
    forz: Dict[str, List[str]] = {}
    for hs in ap.values():
        for rel, _l, sim in hs:
            forz.setdefault(rel, [])
            if sim and sim not in forz[rel]:
                forz[rel].append(sim)
    sitio = max(tope, len(forz))
    out: Dict[str, List[str]] = {}
    for rel, sims in forz.items():
        modelo = elec.get(rel)
        if modelo is not None and not modelo:      # el modelo pidio el archivo completo: se respeta
            out[rel] = []
        else:
            out[rel] = sorted(set(sims) | set(modelo or []))
        if any(not s for _r, _l, s in [h for hs in ap.values() for h in hs if h[0] == rel]):   # una aparicion fuera de funciones/clases: archivo completo
            out[rel] = []
    for rel, sims in elec.items():
        if rel not in out and len(out) < sitio:
            out[rel] = sims
    return out


# ============================================================================ trozos
def _buscar_simbolo(inf: Dict, nombre: str) -> Optional[Tuple[int, int]]:
    nombre = str(nombre or "").strip().rstrip("()")
    if "." in nombre and not nombre.startswith("<"):
        cls, met = nombre.split(".", 1)
        for s in inf.get("simbolos", []):
            if s["nombre"] == cls:
                for m in s.get("metodos", []):
                    if m["nombre"] == met:
                        return (m["ini"], m["fin"])
                return (s["ini"], s["fin"])
    for s in inf.get("simbolos", []):
        if s["nombre"] == nombre:
            return (s["ini"], s["fin"])
    for s in inf.get("simbolos", []):
        for m in s.get("metodos", []):
            if m["nombre"] == nombre:
                return (m["ini"], m["fin"])
    for s in inf.get("simbolos", []):   # css: "carrito" encuentra ".carrito, .carrito-item"
        if s["tipo"] in ("regla", "bloque") and nombre.lower() in s["nombre"].lower():
            return (s["ini"], s["fin"])
    return None


def contexto(root: str, mapa: Dict, eleccion: Dict[str, List[str]], completo_hasta: int = 160, max_chars: int = 40000) -> Tuple[str, Dict[str, str]]:
    """Texto con SOLO las partes elegidas. Devuelve (texto, {archivo: 'completo'|'trozos'})."""
    bloques, modo = [], {}
    for rel, sims in eleccion.items():
        inf = mapa["archivos"].get(rel)
        if inf is None:
            continue
        src = leer(root, rel)
        lineas = src.split("\n")
        rangos = []
        for n in (sims or []):
            r = _buscar_simbolo(inf, n)
            if r:
                rangos.append(r)
        if len(lineas) <= completo_hasta or not rangos:
            if len(lineas) > 900 and not rangos:   # archivo enorme sin simbolos pedidos: solo el principio (el modelo puede pedir mas)
                bloques.append("### FILE: %s (primeras 150 de %d lineas; pide un simbolo si necesitas otra parte)\n%s" % (rel, len(lineas), "\n".join(lineas[:150])))
                modo[rel] = "trozos"
            else:
                bloques.append("### FILE: %s (completo, %d lineas)\n%s" % (rel, len(lineas), src))
                modo[rel] = "completo"
            continue
        cab = 0
        if rel.endswith(".py") or rel.endswith((".js", ".mjs")):
            for k, l in enumerate(lineas[:60]):   # cabecera con imports
                if re.match(r"\s*(import|from|const\s+\w+\s*=\s*require)\b", l):
                    cab = k + 1
        rs = ([(1, cab)] if cab else []) + [(max(1, a - 2), min(len(lineas), b + 1)) for a, b in sorted(rangos)]
        unidos = []
        for a, b in sorted(rs):
            if unidos and a <= unidos[-1][1] + 2:
                unidos[-1] = (unidos[-1][0], max(unidos[-1][1], b))
            else:
                unidos.append((a, b))
        partes = []
        prev = 0
        for a, b in unidos:
            if a > prev + 1:
                partes.append("... (lineas %d-%d sin mostrar: no cambian) ..." % (prev + 1, a - 1))
            partes.append("\n".join(lineas[a - 1:b]))
            prev = b
        if prev < len(lineas):
            partes.append("... (lineas %d-%d sin mostrar: no cambian) ..." % (prev + 1, len(lineas)))
        bloques.append("### FILE: %s (TROZOS de %d lineas; el resto no se muestra y no cambia)\n%s" % (rel, len(lineas), "\n".join(partes)))
        modo[rel] = "trozos"
    txt = "\n\n".join(bloques)
    return (txt[:max_chars] + "\n... (recortado)") if len(txt) > max_chars else txt, modo


def contexto_todo(root: str, mapa: Dict, max_chars: int = 400000) -> str:
    bl = []
    for rel in mapa["archivos"]:
        src = leer(root, rel)
        bl.append("### FILE: %s (completo, %d lineas)\n%s" % (rel, src.count("\n") + 1, src))
    t = "\n\n".join(bl)
    return t[:max_chars]


# ============================================================================ respuesta del modelo
_PARCHE_RE = re.compile(r"<{5,9} ?SEARCH[^\n]*\n(.*?)\n?={5,9}[^\n]*\n(.*?)\n?>{5,9} ?REPLACE", re.S)
_FILE_RE = re.compile(r"^\s*(?:#+\s*)?FILE:\s*`?([^\n`]+?)`?\s*(?:\(.*\))?\s*$", re.M)


def parsear(texto: str) -> Tuple[Dict[str, Dict], List[str]]:
    """({archivo: {"parches": [(buscar, reemplazar)], "nuevo": contenido|None}}, [lo que pide con NECESITO:])"""
    texto = texto or ""
    necesito = [x.strip() for x in re.findall(r"^\s*NECESITO:\s*(.+)$", texto, re.M)]
    out = {}
    ms = list(_FILE_RE.finditer(texto))
    for i, m in enumerate(ms):
        rel = m.group(1).strip().strip("'\"").replace("\\", "/").lstrip("./") if not m.group(1).strip().startswith("../") else m.group(1).strip()
        cuerpo = texto[m.end(): ms[i + 1].start() if i + 1 < len(ms) else len(texto)]
        parches = [(a, b) for a, b in _PARCHE_RE.findall(cuerpo)]
        nuevo = None
        if not parches:
            bl = re.search(r"```[a-zA-Z0-9]*\n(.*?)\n```", cuerpo, re.S)
            if bl:
                nuevo = bl.group(1) + "\n"
        if parches or nuevo is not None:
            d = out.setdefault(rel, {"parches": [], "nuevo": None})
            d["parches"] += parches
            if nuevo is not None:
                d["nuevo"] = nuevo
    return out, necesito


def _buscar_lineas(contenido: str, buscar: str) -> List[Tuple[int, int]]:
    lc = contenido.split("\n")
    lb = [x.rstrip() for x in buscar.strip("\n").split("\n")]
    if not lb or not any(lb):
        return []
    n = len(lb)
    lcr = [x.rstrip() for x in lc]
    pos, res = [0], []
    for x in lc:
        pos.append(pos[-1] + len(x) + 1)
    for i in range(0, len(lc) - n + 1):
        if lcr[i:i + n] == lb:
            res.append((pos[i], pos[i + n] - 1))
    return res


def aplicar_parches(contenido: str, parches: List[Tuple[str, str]]) -> Tuple[str, List[str]]:
    nuevo, fallos = contenido, []
    for buscar, reemplazar in parches:
        if not buscar.strip():
            fallos.append("un bloque SEARCH vino vacio")
            continue
        n = nuevo.count(buscar)
        if n == 1:
            nuevo = nuevo.replace(buscar, reemplazar, 1)
            continue
        if n > 1:
            fallos.append("este SEARCH aparece %d veces (agrega lineas vecinas para que sea unico):\n%s" % (n, buscar[:300]))
            continue
        pos = _buscar_lineas(nuevo, buscar)
        if len(pos) == 1:
            a, b = pos[0]
            nuevo = nuevo[:a] + reemplazar.strip("\n") + nuevo[b:]
        elif pos:
            fallos.append("este SEARCH aparece %d veces (agrega lineas vecinas para que sea unico):\n%s" % (len(pos), buscar[:300]))
        else:
            fallos.append("este SEARCH no existe en el archivo (copialo EXACTO de lo que viste):\n%s" % buscar[:300])
    return nuevo, fallos


def _dentro(root: str, rel: str) -> Optional[str]:
    p = os.path.normpath(os.path.join(root, rel))
    r = os.path.normpath(root)
    return p if (p == r or p.startswith(r + os.sep)) else None


def aplicar(root: str, cambios: Dict[str, Dict]) -> Tuple[List[str], List[str]]:
    cambiados, fallos = [], []
    for rel, c in cambios.items():
        p = _dentro(root, rel)
        if p is None:
            fallos.append("%s: ruta fuera del proyecto (no se toco)" % rel)
            continue
        if c.get("nuevo") is not None and not c.get("parches"):
            if os.path.exists(p) and os.path.getsize(p) > 0 and len(c["nuevo"]) < 0.5 * os.path.getsize(p):
                fallos.append("%s: mandaste el archivo COMPLETO pero mucho mas corto que el actual; usa bloques SEARCH/REPLACE" % rel)
                continue
            os.makedirs(os.path.dirname(p) or root, exist_ok=True)
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(c["nuevo"])
            cambiados.append(rel)
            continue
        if not os.path.exists(p):
            fallos.append("%s: no existe; para un archivo nuevo manda su contenido completo en un bloque ```" % rel)
            continue
        viejo = leer(root, rel)
        nuevo, f = aplicar_parches(viejo, c.get("parches", []))
        fallos += ["%s: %s" % (rel, x) for x in f]
        if nuevo != viejo:
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(nuevo)
            cambiados.append(rel)
    return cambiados, fallos


# ============================================================================ revision
def verificar(root: str, cambiados: List[str], mapa_antes: Optional[Dict] = None, ejecutar_imports: bool = True) -> List[str]:
    """Errores concretos tras editar: sintaxis, imports rotos, nombres quitados que otros archivos siguen usando,
    enlaces rotos y node --check. Solo mira lo cambiado y lo que depende de ello."""
    errores = []
    mapa = construir_mapa(root)
    arch = mapa["archivos"]
    for rel in cambiados:
        inf = arch.get(rel, {})
        if inf.get("error"):
            errores.append("%s: %s" % (rel, inf["error"]))
        if rel.endswith((".js", ".mjs")) and shutil.which("node"):
            try:
                r = subprocess.run(["node", "--check", os.path.join(root, rel)], capture_output=True, text=True, timeout=20)
                if r.returncode != 0:
                    errores.append("%s: node --check: %s" % (rel, (r.stderr or "").strip().splitlines()[-1][:200] if r.stderr.strip() else "error"))
            except Exception:
                pass
        if rel.endswith((".html", ".htm")):
            for ref, _n in inf.get("importa", []):
                q = os.path.normpath(os.path.join(root, os.path.dirname(rel), ref))
                if not os.path.exists(q):
                    errores.append("%s: enlaza '%s' que no existe" % (rel, ref))
    # python: from X import a  -> a debe existir en X (para modulos del proyecto)
    for rel, inf in arch.items():
        if not rel.endswith(".py"):
            continue
        for mod, nombres in inf.get("importa", []):
            dst = _modulo_a_archivo(mapa, rel, mod)
            if not dst or not nombres:
                continue
            definidos = {s["nombre"] for s in arch[dst].get("simbolos", [])}
            src_dst = leer(root, dst)
            for n in nombres:
                if n != "*" and n not in definidos and not re.search(r"^\s*%s\s*[:=]" % re.escape(n), src_dst, re.M) and not re.search(r"^(?:from|import)\b.*\b%s\b" % re.escape(n), src_dst, re.M):
                    if rel in cambiados or dst in cambiados:
                        errores.append("%s: importa '%s' de %s, pero %s ya no lo define" % (rel, n, dst, dst))
    # nombres que existian antes en un archivo cambiado y ahora no: ¿alguien los sigue usando?
    if mapa_antes:
        for rel in cambiados:
            def _nombres(inf):
                ns = set()
                for s in inf.get("simbolos", []):
                    if s["tipo"] in ("def", "class", "const"):
                        ns.add(s["nombre"])
                    ns |= {m["nombre"] for m in s.get("metodos", []) if not m["nombre"].startswith("__")}
                return ns
            antes = _nombres(mapa_antes["archivos"].get(rel, {}))
            ahora = _nombres(arch.get(rel, {}))
            quitados = [n for n in antes - ahora if len(n) >= 3]
            for n in quitados:
                rx = re.compile(r"\b%s\b" % re.escape(n))
                for otro in arch:
                    if otro == rel or not otro.endswith((".py", ".js", ".mjs", ".html", ".htm")):
                        continue
                    if rx.search(leer(root, otro)):
                        errores.append("%s sigue usando '%s', que ya no existe en %s" % (otro, n, rel))
    # imports de verdad (atrapa NameError/ImportError al cargar el modulo): solo modulos .py cambiados
    if ejecutar_imports:
        for rel in cambiados:
            if not rel.endswith(".py") or os.path.basename(rel).startswith("test_"):
                continue
            mod = rel[:-3].replace("/", ".")
            try:
                r = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, '.'); import importlib; importlib.import_module(%r)" % mod],
                                   cwd=root, capture_output=True, text=True, timeout=20)
                if r.returncode != 0:
                    cola = [x for x in (r.stderr or "").strip().splitlines() if x.strip()]
                    errores.append("%s: al importarlo falla: %s" % (rel, (cola[-1] if cola else "error")[:220]))
            except Exception:
                pass
    vistos, out = set(), []
    for e in errores:
        if e not in vistos:
            vistos.add(e)
            out.append(e)
    return out[:12]


# ============================================================================ prompts
SYSTEM_ELEGIR = (
    "Eres un programador experto. Recibes el MAPA de un proyecto (cada archivo con sus funciones/clases, numeros de linea, "
    "que importa y quien lo usa) y un PEDIDO de cambio. NO ves el codigo todavia.\n"
    "Responde SOLO con un JSON, sin texto alrededor:\n"
    '{"archivos": {"ruta/archivo.ext": ["funcion", "Clase.metodo"], "otro.ext": []}, "nuevos": ["ruta/nuevo.ext"]}\n'
    "Reglas: elige el MINIMO de archivos (maximo %d) y, en cada uno, solo las funciones/clases/reglas que vas a cambiar o necesitas ver. "
    "Lista vacia [] = archivo completo (solo si es corto o si el cambio lo recorre entero). "
    "Si vas a renombrar algo o cambiar su firma, incluye tambien los archivos de 'lo usan' que lo llaman. "
    "'nuevos' = archivos que hay que crear (o [] si ninguno)."
) % MAX_ELEGIDOS

SYSTEM_EDITAR = (
    "Eres un programador experto. Recibes un PEDIDO y SOLO las partes del proyecto que importan para hacerlo "
    "(las lineas que no ves no cambian y siguen en el archivo). Haz el cambio COMPLETO y correcto.\n"
    "Responde con una linea corta de plan y luego, por cada archivo que cambias:\n"
    "FILE: ruta/archivo.ext\n<<<<<<< SEARCH\n(lineas EXACTAS que ves, copiadas tal cual, suficientes para ser unicas)\n=======\n(lineas nuevas)\n>>>>>>> REPLACE\n"
    "Puedes poner varios bloques SEARCH/REPLACE bajo el mismo FILE. Para un archivo NUEVO: FILE: ruta y su contenido completo en un bloque ```. "
    "Reglas: el SEARCH debe copiarse EXACTO de lo mostrado (sin '...' ni lineas omitidas); no reescribas archivos enteros que ya existen; "
    "si cambias el nombre o la firma de algo, actualiza tambien a quien lo llama. "
    "Si de verdad necesitas ver otra parte del proyecto, responde SOLO una linea: NECESITO: ruta/archivo.ext:funcion (una sola vez)."
)


def contenido_cacheable(parte_fija: str, parte_variable: str) -> list:
    """Mensaje en 2 bloques: lo que NO cambia entre pedidos (proyecto o mapa) va primero y marcado para cache; el pedido va despues.
    Asi, en una sesion de ediciones seguidas, la parte fija se cobra al 10% (lectura de cache) en vez de al 100%."""
    return [{"type": "text", "text": parte_fija, "cache_control": {"type": "ephemeral"}}, {"type": "text", "text": parte_variable}]


def _json_de(texto: str) -> Optional[Dict]:
    t = texto or ""
    m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", t, re.S) or re.search(r"(\{.*\})", t, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(1))
    except Exception:
        try:
            return json.loads(re.sub(r",\s*([}\]])", r"\1", m.group(1)))
        except Exception:
            return None


def _sumar(a: Dict, b: Dict) -> Dict:
    out = dict(a or {})
    for k, v in (b or {}).items():
        if isinstance(v, (int, float)):
            out[k] = out.get(k, 0) + v
    return out


def _archivos_en_errores(errores: List[str], mapa: Dict, ya: List[str]) -> List[str]:
    out = []
    for e in errores:
        for rel in mapa["archivos"]:
            if rel not in ya and rel not in out and re.search(r"(?<![\w/.-])%s(?![\w-])" % re.escape(rel), e):
                out.append(rel)
            base = os.path.splitext(os.path.basename(rel))[0]
            if rel.endswith(".py") and rel not in ya and rel not in out and re.search(r"\bmodule named '%s'|\b%s\.py\b" % (re.escape(base), re.escape(base)), e):
                out.append(rel)
    return out


# ============================================================================ flujos
def editar_con_mapa(root: str, pedido: str, llamar: Callable, log: Optional[Callable] = None, max_tokens: int = 8000, cache: bool = False) -> Dict:
    """Dos pasos: elegir (solo mapa) -> editar (solo trozos) -> revisar -> 1 reparacion (puede ver 1 archivo mas)."""
    res = {"modo": "mapa", "llamadas": 0, "uso": {}, "eleccion": {}, "cambiados": [], "fallos": [], "errores": [], "necesito": [], "extra": [], "chars_contexto": 0}
    L = log or (lambda *_a: None)
    try:
        mapa = construir_mapa(root)
        tm = texto_mapa(mapa)
        res["chars_mapa"] = len(tm)
        ap = apariciones(root, mapa, pedido)
        tap = texto_apariciones(ap)
        res["apariciones"] = {n: sorted({h[0] for h in hs}) for n, hs in ap.items()}
        extra_ap = ("\n\nAPARICIONES EXACTAS (busqueda de texto en TODO el codigo de los nombres que menciona el pedido; son completas, no hay otras). "
                    "Esos archivos se incluyen solos: elige solo lo ADICIONAL que haga falta.\n" + tap) if tap else ""
        if cache:   # el mapa es lo mismo en pedidos seguidos: primero y cacheable
            c1 = contenido_cacheable("MAPA DEL PROYECTO:\n" + tm, (extra_ap + "\n\n" if extra_ap else "") + "PEDIDO: " + pedido)
        else:
            c1 = "MAPA DEL PROYECTO:\n" + tm + extra_ap + "\n\nPEDIDO: " + pedido
        t1, u1 = llamar(SYSTEM_ELEGIR, [{"role": "user", "content": c1}], 600)
        res["llamadas"] += 1
        res["uso"] = _sumar(res["uso"], u1)
        j = _json_de(t1) or {}
        elec = {}
        for rel, sims in (j.get("archivos") or {}).items():
            rel = str(rel).replace("\\", "/").lstrip("./")
            if rel in mapa["archivos"] and len(elec) < MAX_ELEGIDOS:
                elec[rel] = [str(s) for s in (sims or [])][:12]
        nuevos = [str(x) for x in (j.get("nuevos") or []) if str(x) not in mapa["archivos"]][:3]
        if ap:
            elec = forzar_apariciones(elec, ap, MAX_ELEGIDOS)
        res["eleccion"] = elec
        res["nuevos_pedidos"] = nuevos
        L("[MAPA] eligio: %s%s" % (", ".join("%s%s" % (k, (":" + ",".join(v)) if v else "") for k, v in elec.items()) or "(nada)", (" | nuevos: " + ", ".join(nuevos)) if nuevos else ""))
        if not elec and not nuevos:
            res["errores"] = ["el paso de elegir no devolvio archivos validos: %s" % (t1 or "")[:200]]
            return res
        ctx, modo = contexto(root, mapa, elec)
        res["chars_contexto"] = len(ctx)
        base = "PEDIDO: " + pedido + ("\n\nAPARICIONES EXACTAS de los nombres del pedido (debes revisar y actualizar TODAS las que haga falta):\n" + tap if tap else "") + "\n\nPARTES DEL PROYECTO (mapa completo al final):\n\n" + ctx + ("\n\nArchivos NUEVOS a crear: " + ", ".join(nuevos) if nuevos else "") + "\n\nMAPA (solo referencia):\n" + tm
        t2, u2 = llamar(SYSTEM_EDITAR, [{"role": "user", "content": base}], max_tokens)
        res["llamadas"] += 1
        res["uso"] = _sumar(res["uso"], u2)
        cambios, nec = parsear(t2)
        if nec and not cambios:   # pidio ver otra parte: se le da UNA vez
            res["necesito"] = nec
            extra = {}
            for n in nec[:1]:
                rel, _, sim = n.partition(":")
                rel = rel.strip().replace("\\", "/").lstrip("./")
                if rel in mapa["archivos"]:
                    extra[rel] = [sim.strip()] if sim.strip() else []
            if extra:
                elec2 = dict(elec)
                for k, v in extra.items():
                    elec2[k] = sorted(set(elec2.get(k, []) + v)) if k in elec2 and v else v
                ctx, modo = contexto(root, mapa, elec2)
                res["extra"] += list(extra)
                res["chars_contexto"] += len(ctx)
                t2, u2 = llamar(SYSTEM_EDITAR, [{"role": "user", "content": "PEDIDO: " + pedido + "\n\nPARTES DEL PROYECTO:\n\n" + ctx + "\n\n(Ya no puedes pedir mas partes.)"}], max_tokens)
                res["llamadas"] += 1
                res["uso"] = _sumar(res["uso"], u2)
                cambios, _ = parsear(t2)
        cambiados, fallos = aplicar(root, cambios)
        errores = verificar(root, cambiados, mapa) if cambiados else (["no se aplico ningun cambio"] if not fallos else [])
        L("[MAPA] cambio: %s | fallos: %d | errores: %d" % (", ".join(cambiados) or "-", len(fallos), len(errores)))
        if fallos or errores:   # UNA reparacion; puede ver UN archivo mas (el que nombra el error)
            ya = list(elec) + res["extra"]
            mas = _archivos_en_errores(errores, mapa, ya)[:2]   # tope: como mucho 2 archivos mas, solo los que nombra el error
            res["extra"] += mas
            elec3 = dict(elec)
            for k in cambiados:
                elec3.setdefault(k, elec.get(k, []))
            for k in mas:
                elec3[k] = []
            mapa2 = construir_mapa(root)
            ctx3, _ = contexto(root, mapa2, elec3)
            res["chars_contexto"] += len(ctx3)
            msg = ("PEDIDO: " + pedido + "\n\nYa aplique parte de tu respuesta. Lo que FALLO:\n- " + "\n- ".join((fallos + errores)[:10]) +
                   "\n\nPARTES ACTUALES DEL PROYECTO (con lo que ya se aplico):\n\n" + ctx3 + "\n\nResponde SOLO con los bloques FILE/SEARCH/REPLACE que arreglan esto.")
            t3, u3 = llamar(SYSTEM_EDITAR, [{"role": "user", "content": msg}], max_tokens)
            res["llamadas"] += 1
            res["uso"] = _sumar(res["uso"], u3)
            c3, _ = parsear(t3)
            cam3, fallos = aplicar(root, c3)
            cambiados = sorted(set(cambiados) | set(cam3))
            errores = verificar(root, cambiados, mapa) if cambiados else errores
        res.update({"cambiados": cambiados, "fallos": fallos, "errores": errores})
        return res
    except Exception as e:
        res["errores"].append("error interno: %r" % (e,))
        return res


def editar_todo(root: str, pedido: str, llamar: Callable, log: Optional[Callable] = None, max_tokens: int = 8000, con_apariciones: bool = False, cache: bool = False) -> Dict:
    """Se le manda el proyecto ENTERO en una llamada (+1 reparacion con el proyecto entero). con_apariciones=True: ademas se le lista donde
    aparecen (busqueda de texto exacta) los nombres de codigo que menciona el pedido, para que no se le pase ninguna llamada."""
    res = {"modo": ("todoc" if cache else "todoap") if (con_apariciones or cache) else "todo", "llamadas": 0, "uso": {}, "cambiados": [], "fallos": [], "errores": [], "chars_contexto": 0}
    try:
        mapa = construir_mapa(root)
        ctx = contexto_todo(root, mapa)
        res["chars_contexto"] = len(ctx)
        tap = texto_apariciones(apariciones(root, mapa, pedido)) if con_apariciones else ""
        if tap:
            res["apariciones"] = tap.count("->")
        ap_txt = ("\n\nAPARICIONES EXACTAS de los nombres del pedido (busqueda de texto; son todas; revisa y actualiza las que haga falta):\n" + tap) if tap else ""
        if cache:   # proyecto primero (cacheable), pedido despues
            contenido = contenido_cacheable("PROYECTO COMPLETO:\n\n" + ctx, "PEDIDO: " + pedido + ap_txt + "\n\n(Arriba ves todo el proyecto: no uses NECESITO.)")
        else:
            contenido = "PEDIDO: " + pedido + ap_txt + "\n\nPROYECTO COMPLETO:\n\n" + ctx + "\n\n(Ves todo el proyecto: no uses NECESITO.)"
        t, u = llamar(SYSTEM_EDITAR, [{"role": "user", "content": contenido}], max_tokens)
        res["llamadas"] += 1
        res["uso"] = _sumar(res["uso"], u)
        cambios, _ = parsear(t)
        cambiados, fallos = aplicar(root, cambios)
        errores = verificar(root, cambiados, mapa) if cambiados else (["no se aplico ningun cambio"] if not fallos else [])
        if fallos or errores:
            ctx2 = contexto_todo(root, construir_mapa(root))
            res["chars_contexto"] += len(ctx2)
            t3, u3 = llamar(SYSTEM_EDITAR, [{"role": "user", "content": "PEDIDO: " + pedido + "\n\nYa aplique parte de tu respuesta. Lo que FALLO:\n- " + "\n- ".join((fallos + errores)[:10]) +
                                             "\n\nPROYECTO ACTUAL COMPLETO:\n\n" + ctx2 + "\n\nResponde SOLO con los bloques FILE/SEARCH/REPLACE que arreglan esto."}], max_tokens)
            res["llamadas"] += 1
            res["uso"] = _sumar(res["uso"], u3)
            c3, _ = parsear(t3)
            cam3, fallos = aplicar(root, c3)
            cambiados = sorted(set(cambiados) | set(cam3))
            errores = verificar(root, cambiados, mapa) if cambiados else errores
        res.update({"cambiados": cambiados, "fallos": fallos, "errores": errores})
        return res
    except Exception as e:
        res["errores"].append("error interno: %r" % (e,))
        return res


UMBRAL_PROYECTO_GRANDE = 40_000   # caracteres de codigo: por debajo, el proyecto entero cabe barato en 1 llamada


def editar_auto(root: str, pedido: str, llamar: Callable, log: Optional[Callable] = None, max_tokens: int = 8000, umbral: int = UMBRAL_PROYECTO_GRANDE, cache: bool = False) -> Dict:
    """(cache=False por defecto: medido en sesion real el cache leyo 0% porque el proyecto cambia en cada edicion y cuesta +24%.)
    Elige solo: proyecto chico -> 1 llamada con TODO el codigo + lista exacta de apariciones; grande -> mapa en 2 pasos (con apariciones forzadas)."""
    mapa = construir_mapa(root)
    total = sum(len(leer(root, r)) for r in mapa["archivos"])
    if total <= umbral:
        res = editar_todo(root, pedido, llamar, log, max_tokens, con_apariciones=True, cache=cache)
    else:
        res = editar_con_mapa(root, pedido, llamar, log, max_tokens, cache=cache)
    res["modo_auto"] = res.get("modo")
    res["chars_proyecto"] = total
    return res


# ============================================================================ CREAR proyectos nuevos con PLAN + CONTRATO (2-dic)
MAX_PLAN = 12

SYSTEM_PLAN = (
    "Eres un arquitecto de software. Recibes el PEDIDO de un proyecto NUEVO de varios archivos. Antes de escribir codigo, "
    "decides los archivos y el CONTRATO entre ellos (los nombres que cada uno ofrece y usa), para que despues cada archivo se escriba "
    "por separado y TODO encaje.\n"
    "Responde SOLO con un JSON, sin texto alrededor:\n"
    '{"archivos": [{"ruta": "utils.py", "proposito": "una linea", '
    '"exporta": [{"nombre": "cargar_datos", "firma": "cargar_datos(ruta) -> list", "hace": "una linea"}], '
    '"usa": [{"de": "modelos.py", "nombres": ["Tarea"]}]}], '
    '"orden": ["modelos.py", "utils.py", "main.py"], "ejecutar": "main.py"}\n'
    "Reglas: entre 2 y %d archivos (los que el pedido pida; si nombra archivos o funciones, respetalos EXACTO). "
    "'exporta' = funciones, clases o constantes que OTROS archivos usan (en una clase pon sus metodos publicos en la firma: "
    "'Tarea(titulo) [completar(), a_dict()]'); en .html pon los ids importantes, en .css las clases. "
    "'usa' solo con nombres que otro archivo exporta. 'orden': primero los archivos que no dependen de nadie. "
    "En una pagina web, el .html enlaza sus .css y .js."
) % MAX_PLAN

SYSTEM_ARCHIVO = (
    "Eres un programador experto. Escribes UN archivo de un proyecto de varios archivos que se escriben por separado. "
    "Cumple el CONTRATO al pie de la letra: define TODOS los nombres que este archivo exporta, con esas firmas, y de los otros archivos usa "
    "SOLO los nombres del contrato (los ya escritos aparecen con sus firmas REALES: usalas tal cual). "
    "Codigo completo y funcionando (sin '...', sin TODO), sin dependencias externas salvo que el pedido las pida.\n"
    "Responde con una linea corta de plan y luego:\nFILE: <ruta>\n```<lenguaje>\n<contenido completo>\n```"
)

SYSTEM_UNA = (
    "Eres un programador experto. Escribe el proyecto COMPLETO que se pide, en varios archivos. Cada archivo asi:\n"
    "FILE: <ruta>\n```<lenguaje>\n<contenido completo>\n```\n"
    "Todos los archivos en esta misma respuesta, completos y funcionando, y que encajen entre si (mismos nombres y firmas)."
)


def texto_contrato(plan: Dict) -> str:
    filas = []
    for a in plan.get("archivos", []):
        ex = "; ".join((e.get("firma") or e.get("nombre") or "") + ((" -- " + e["hace"]) if e.get("hace") else "") for e in a.get("exporta", []) if isinstance(e, dict))
        us = "; ".join("%s de %s" % (", ".join(u.get("nombres", [])), u.get("de", "?")) for u in a.get("usa", []) if isinstance(u, dict))
        filas.append("- %s: %s%s%s" % (a["ruta"], a.get("proposito", ""), ("\n    exporta: " + ex) if ex else "", ("\n    usa: " + us) if us else ""))
    if plan.get("ejecutar"):
        filas.append("Se ejecuta/abre con: %s" % plan["ejecutar"])
    return "\n".join(filas)


def _limpiar_plan(plan: Optional[Dict]) -> Optional[Dict]:
    if not isinstance(plan, dict) or not isinstance(plan.get("archivos"), list):
        return None
    vistos, arch = set(), []
    for a in plan["archivos"]:
        if not isinstance(a, dict) or not a.get("ruta"):
            continue
        r = str(a["ruta"]).replace("\\", "/").lstrip("./")
        if r in vistos or r.startswith("../") or os.path.isabs(r):
            continue
        vistos.add(r)
        a["ruta"] = r
        a["exporta"] = [e if isinstance(e, dict) else {"nombre": str(e), "firma": str(e)} for e in (a.get("exporta") or [])]
        a["usa"] = [u for u in (a.get("usa") or []) if isinstance(u, dict)]
        arch.append(a)
        if len(arch) >= MAX_PLAN:
            break
    if not arch:
        return None
    plan["archivos"] = arch
    # orden: el que dio el modelo (solo rutas validas) + las que falten; si falta, por dependencias
    orden = [str(x).replace("\\", "/").lstrip("./") for x in (plan.get("orden") or [])]
    orden = [x for x in orden if x in vistos]
    resto = [a["ruta"] for a in arch if a["ruta"] not in orden]
    deps = {a["ruta"]: {str(u.get("de", "")).replace("\\", "/").lstrip("./") for u in a["usa"]} for a in arch}
    while resto:
        listos = [r for r in resto if not (deps[r] & set(resto))] or resto[:1]
        orden += listos
        resto = [r for r in resto if r not in listos]
    plan["orden"] = orden
    return plan


def _nombre_simple(firma_o_nombre: str) -> str:
    m = re.match(r"\s*(?:class\s+|def\s+|function\s+)?([A-Za-z_$][\w$]*)", str(firma_o_nombre or ""))
    return m.group(1) if m else ""


def revisar_contrato(root: str, plan: Dict) -> List[str]:
    """Lo que el contrato pide y el codigo no cumple: archivos que faltan y nombres exportados que no estan definidos."""
    errores = []
    mapa = construir_mapa(root)
    for a in plan.get("archivos", []):
        rel = a["ruta"]
        if not os.path.exists(os.path.join(root, rel)):
            errores.append("falta el archivo %s (el contrato lo pide)" % rel)
            continue
        if not rel.endswith((".py", ".js", ".mjs")):
            continue
        src = leer(root, rel)
        definidos = {s["nombre"] for s in mapa["archivos"].get(rel, {}).get("simbolos", [])}
        for e in a.get("exporta", []):
            bruto = str(e.get("nombre") or e.get("firma") or "")
            if re.search(r"(?:^|\s)[#.][\w-]", bruto) or re.match(r"\s*(?:id|clase|class|selector|regla)\s", bruto, re.I):
                continue   # ids de HTML o clases de CSS puestos en un .js: no son nombres de codigo (falsa alarma vista en el banco, C2)
            n = _nombre_simple(bruto)
            if n and n not in definidos and not re.search(r"^\s*(?:export\s+)?(?:const|let|var|def|class|function)?\s*%s\b\s*[=(:]" % re.escape(n), src, re.M) \
                    and not re.search(r"^\s*%s\s*=" % re.escape(n), src, re.M):
                errores.append("%s no define '%s', que el contrato dice que exporta" % (rel, n))
    return errores[:12]


def _todo_verificar(root: str) -> List[str]:
    rels = [r for r in listar(root)]
    return verificar(root, rels, None)


def _juntar(res: Dict, sub: Dict) -> None:
    res["llamadas"] += sub.get("llamadas", 0)
    res["uso"] = _sumar(res["uso"], sub.get("uso", {}))
    res["chars_contexto"] = res.get("chars_contexto", 0) + sub.get("chars_contexto", 0)


def crear_con_plan(root: str, pedido: str, llamar: Callable, log: Optional[Callable] = None, max_tokens: int = 12000, reparar: bool = True) -> Dict:
    """PLAN con contrato -> un archivo por llamada (cada uno ve el contrato y las firmas REALES de lo ya escrito, no su codigo)
    -> revisar contrato + imports/enlaces -> si algo falla, UNA reparacion con el mapa (editar_con_mapa: solo los trozos que importan)."""
    res = {"modo": "plan", "llamadas": 0, "uso": {}, "plan": None, "escritos": [], "fallos": [], "errores": [], "chars_contexto": 0}
    L = log or (lambda *_a: None)
    try:
        os.makedirs(root, exist_ok=True)
        t, u = llamar(SYSTEM_PLAN, [{"role": "user", "content": "PEDIDO: " + pedido}], 3000)
        res["llamadas"] += 1
        res["uso"] = _sumar(res["uso"], u)
        plan = _limpiar_plan(_json_de(t))
        if not plan:
            res["errores"] = ["el plan no vino en un JSON valido: %s" % (t or "")[:200]]
            return res
        res["plan"] = plan
        contrato = texto_contrato(plan)
        L("[PLAN] %d archivos: %s" % (len(plan["archivos"]), ", ".join(plan["orden"])))
        info = {a["ruta"]: a for a in plan["archivos"]}
        for rel in plan["orden"]:
            hechos = texto_mapa(construir_mapa(root), max_chars=5000) if res["escritos"] else "(todavia ninguno)"
            msg = ("PEDIDO DEL PROYECTO: " + pedido + "\n\nCONTRATO (todos los archivos):\n" + contrato +
                   "\n\nARCHIVOS YA ESCRITOS (firmas REALES):\n" + hechos +
                   "\n\nAHORA escribe SOLO: %s -- %s" % (rel, info[rel].get("proposito", "")))
            res["chars_contexto"] += len(msg)
            t2, u2 = llamar(SYSTEM_ARCHIVO, [{"role": "user", "content": msg}], max_tokens)
            res["llamadas"] += 1
            res["uso"] = _sumar(res["uso"], u2)
            cambios, _ = parsear(t2)
            c = cambios.get(rel)
            if c is None and len(cambios) == 1:   # lo nombro distinto: se usa igual con la ruta del plan
                c = list(cambios.values())[0]
            if c is None or c.get("nuevo") is None:
                bl = re.findall(r"```[a-zA-Z0-9]*\n(.*?)\n```", t2 or "", re.S)
                c = {"parches": [], "nuevo": (max(bl, key=len) + "\n")} if bl else None
            if c is None:
                res["fallos"].append("%s: el modelo no devolvio el archivo" % rel)
                continue
            p = _dentro(root, rel)
            if p is None:
                res["fallos"].append("%s: ruta fuera del proyecto" % rel)
                continue
            os.makedirs(os.path.dirname(p) or root, exist_ok=True)
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(c["nuevo"])
            res["escritos"].append(rel)
            L("[PLAN] escrito %s" % rel)
        errores = revisar_contrato(root, plan) + _todo_verificar(root)
        res["errores_antes_de_reparar"] = list(errores)
        if errores and reparar:
            sub = editar_con_mapa(root, "Arregla estos problemas del proyecto recien creado, sin cambiar lo que ya funciona:\n- " + "\n- ".join(errores[:10]) +
                                  "\n\nCONTRATO del proyecto:\n" + contrato, llamar, log=log, max_tokens=max_tokens)
            _juntar(res, sub)
            errores = revisar_contrato(root, plan) + _todo_verificar(root)
        res["errores"] = errores
        return res
    except Exception as e:
        res["errores"].append("error interno: %r" % (e,))
        return res


def crear_una_llamada(root: str, pedido: str, llamar: Callable, log: Optional[Callable] = None, max_tokens: int = 16000, reparar: bool = True) -> Dict:
    """Comparacion: todo el proyecto en UNA llamada (como el carril de hoy) -> revisar -> la misma reparacion con el mapa."""
    res = {"modo": "una", "llamadas": 0, "uso": {}, "escritos": [], "fallos": [], "errores": [], "chars_contexto": 0}
    try:
        os.makedirs(root, exist_ok=True)
        t, u = llamar(SYSTEM_UNA, [{"role": "user", "content": "PEDIDO: " + pedido}], max_tokens)
        res["llamadas"] += 1
        res["uso"] = _sumar(res["uso"], u)
        cambios, _ = parsear(t)
        escritos, fallos = aplicar(root, {k: v for k, v in cambios.items() if v.get("nuevo") is not None})
        res["escritos"], res["fallos"] = escritos, fallos
        errores = _todo_verificar(root) if escritos else ["el modelo no devolvio archivos"]
        res["errores_antes_de_reparar"] = list(errores)
        if errores and escritos and reparar:
            sub = editar_con_mapa(root, "Arregla estos problemas del proyecto recien creado, sin cambiar lo que ya funciona:\n- " + "\n- ".join(errores[:10]) +
                                  "\n\nPEDIDO ORIGINAL: " + pedido, llamar, max_tokens=max_tokens)
            _juntar(res, sub)
            errores = _todo_verificar(root)
        res["errores"] = errores
        return res
    except Exception as e:
        res["errores"].append("error interno: %r" % (e,))
        return res


if __name__ == "__main__":   # python mapa_proyecto.py <carpeta>  -> imprime el mapa
    r = sys.argv[1] if len(sys.argv) > 1 else "."
    m = construir_mapa(r)
    print(texto_mapa(m))
    print("\n(%d archivos, %d caracteres de mapa)" % (len(m["archivos"]), len(texto_mapa(m))))
