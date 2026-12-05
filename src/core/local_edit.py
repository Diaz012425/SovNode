"""
local_edit.py - Carril "tipografo" para el modo LOCAL (modelos chicos en Ollama).

Idea: el modelo local NUNCA recibe el archivo entero ni lo reescribe. Python hace el trabajo mecanico:
  1) encuentra el archivo del pedido ("mario py" -> mario.py) y lo lee,
  2) arma un indice (funciones/clases con sus lineas) y el modelo solo ELIGE cuales tocar,
  3) le muestra solo esas funciones y el modelo responde bloques BUSCAR / REEMPLAZAR,
  4) Python busca el texto exacto (tolerando sangria), lo reemplaza, comprueba que el archivo siga
     siendo Python valido y, si algo falla, no toca nada (se vuelve al camino normal).
Interruptor: SOVNODE_LOCAL_TYPO=0.
"""
import ast
import os
import re
from typing import Dict, List, Optional, Tuple

EDIT_INTENT_RE = re.compile(
    r"\b(mejor[ae]r?|mejor[aá]|arregl[ae]r?|corrig[ae]r?|corrige|cambi[ae]r?|modific[ae]r?|agreg[ae]r?|a[nñ]ad[ei]r?|"
    r"quit[ae]r?|elimin[ae]r?|optimiz[ae]r?|actualiz[ae]r?|edit[ae]r?|ponle|pon|haz que|haz|hacer que|"
    r"improve|fix|change|modify|add|remove|update|edit|optimize|refactor)\b", re.I)
_QUESTION_START_RE = re.compile(r"^\s*[¿]?\s*(c[oó]mo|qu[eé]|por qu[eé]|cu[aá]l|d[oó]nde|how|what|why|which|where)\b", re.I)
_CODE_EXTS = (".py",)


# Pedidos vagos muy comunes que NO traen un verbo de edicion: "hazlo mas divertido", "que sea mas rapido",
# "quiero que salte mas", "dale mas vidas", "no me gusta como se ve", "esta muy facil".
_VAGUE_EDIT_RE = re.compile(
    r"\b(haz(?:lo|la|le|les|los|las)\b.*\b(m[aá]s|menos|mejor|peor)\b|"
    r"(?:que|q)\s+(?:sea|se\s+vea|se\s+vean|se\s+sienta|est[eé]|quede|tenga|haya|salte|corra|vaya|sean)\b|"
    r"(?:quiero|necesito|me\s+gustar[ií]a|prefiero|deseo)\s+(?:que|un|una|algo|mas|m[aá]s)\b|"
    r"(?:dale|dales|ponle|ponles|hazle|hazles|agr[eé]gale|agr[eé]gales|ay[uú]dame\s+a)\b|"
    r"no\s+me\s+gust[ao]|"
    r"(?:arr[eé]gl|mej[oó]r|c[aá]mbi|corr[ií]g)[aeoi]?l[aeo]s?\b)", re.I)
_COMPLAINT_RE = re.compile(
    r"\b(est[aá]n?|es|son|se\s+ve[n]?|queda[n]?|funciona[n]?|va[n]?)\s+(muy|demasiado|poco|tan|medio|algo)\b", re.I)


def is_edit_request(text: str) -> bool:
    t = (text or "").strip()
    if not t:
        return False
    if _QUESTION_START_RE.search(t):
        # "que sea mas rapido" empieza con "que" pero es un pedido, no una pregunta (sin "?" y con verbo de deseo)
        return bool(re.match(r"^\s*que\s+(sea|se\s+vea|se\s+vean|se\s+sienta|est[eé]|quede|tenga|haya|salte|corra|vaya|sean)\b", t, re.I)) and "?" not in t
    if EDIT_INTENT_RE.search(t) or _VAGUE_EDIT_RE.search(t):
        return True
    return bool(_COMPLAINT_RE.search(t)) and "?" not in t       # "esta muy facil" (sin pregunta)


def find_target_file(text: str, files: List[str], strict: bool = False) -> Optional[str]:
    """Archivo del workspace que el usuario nombra, con o sin extension ("mario.py", "mario py", "el mario").
    Solo devuelve algo si hay UNA coincidencia clara. strict=True exige "nombre.py" o "nombre py" (sin la
    extension, una palabra comun como "calculadora" no cuenta)."""
    low = (text or "").lower()
    cands = [f for f in files if f.lower().endswith(_CODE_EXTS)]
    exact = [f for f in cands if re.search(r"(?<![\w.])" + re.escape(f.lower()) + r"(?![\w])", low)]
    if len(exact) == 1:
        return exact[0]
    hits = []
    for f in cands:
        stem = f.rsplit("/", 1)[-1].rsplit(".", 1)[0].lower()
        if len(stem) < 3:
            continue
        variants = {stem, stem.replace("_", " "), stem.replace("_", "")}
        tail = r"\s*\.?\s*py" if strict else r"(?:\s*\.?\s*py)?"
        if any(re.search(r"(?<![\w])" + re.escape(v) + tail + r"(?![\w])", low) for v in variants):
            hits.append(f)
    return hits[0] if len(hits) == 1 else None


def outline_python(src: str) -> List[Dict]:
    """[{name, kind, start, end}] de funciones/clases de primer nivel y metodos (Clase.metodo)."""
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return []
    out = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            out.append(dict(name=node.name, kind="def", start=node.lineno, end=getattr(node, "end_lineno", node.lineno)))
        elif isinstance(node, ast.ClassDef):
            out.append(dict(name=node.name, kind="class", start=node.lineno, end=getattr(node, "end_lineno", node.lineno)))
            for sub in node.body:
                if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    out.append(dict(name=node.name + "." + sub.name, kind="def", start=sub.lineno,
                                    end=getattr(sub, "end_lineno", sub.lineno)))
    return out


def outline_text(items: List[Dict]) -> str:
    return "\n".join("%s (lineas %d-%d)" % (i["name"], i["start"], i["end"]) for i in items if i["kind"] == "def")


def names_mentioned(answer: str, items: List[Dict], limit: int = 3) -> List[str]:
    found = []
    for i in items:
        if i["kind"] != "def":
            continue
        short = i["name"].split(".")[-1]
        if re.search(r"(?<![\w])" + re.escape(i["name"]) + r"(?![\w])", answer) or \
           re.search(r"(?<![\w])" + re.escape(short) + r"(?![\w])", answer):
            if i["name"] not in found:
                found.append(i["name"])
    return found[:limit]


_GRAPHICS_RE = re.compile(r"gr[aá]fic|visual|dibuj|pantalla|color|sprite|dise[nñ]o|apariencia|animaci|draw|render|graphic|paint|look", re.I)
_DRAW_NAME_RE = re.compile(r"draw|render|paint|gfx|fx|sprite|overlay|scene|screen|background|hud", re.I)


def fallback_names(request: str, items: List[Dict], limit: int = 2) -> List[str]:
    """Si el modelo no eligio nada util: para pedidos de graficos, las funciones con nombre de dibujo."""
    if not _GRAPHICS_RE.search(request or ""):
        return []
    return [i["name"] for i in items if i["kind"] == "def" and _DRAW_NAME_RE.search(i["name"])][:limit]


def region_text(src: str, items: List[Dict], names: List[str], max_chars: int = 3500) -> Tuple[str, List[str]]:
    lines = src.splitlines()
    by = {i["name"]: i for i in items}
    parts, used, total = [], [], 0
    for n in names:
        it = by.get(n)
        if not it:
            continue
        chunk = "\n".join(lines[it["start"] - 1: it["end"]])
        if parts and total + len(chunk) > max_chars:
            break
        if not parts and len(chunk) > max_chars:
            chunk = chunk[:max_chars]
        parts.append("# --- %s ---\n%s" % (n, chunk))
        used.append(n)
        total += len(chunk)
    return "\n\n".join(parts), used


_BLOCK_RE = re.compile(r"<<<\s*BUSCAR\s*>>>\n?(.*?)\n?<<<\s*REEMPLAZAR\s*>>>\n?(.*?)(?:\n?<<<\s*FIN\s*>>>|\Z)", re.S)


_REGION_HDR_RE = re.compile(r"^[ \t]*#\s*---\s*[\w.]+\s*---[ \t]*\n?", re.M)


def _sin_cabecera(t: str) -> str:
    """Quita las etiquetas `# --- nombre ---` que SovNode antepone a cada trozo mostrado: no existen en el archivo y
    el modelo local las copia dentro del bloque BUSCAR (entonces nunca se encuentra)."""
    return _REGION_HDR_RE.sub("", t or "")


def parse_blocks(text: str) -> List[Tuple[str, str]]:
    out = []
    for m in _BLOCK_RE.finditer(text or ""):
        old, new = _sin_cabecera(m.group(1)).strip("\n"), _sin_cabecera(m.group(2)).strip("\n")
        new = re.split(r"<<<\s*BUSCAR\s*>>>", new)[0].strip("\n")
        if old.strip() and old != new:
            out.append((old, new))
    return out


def _fence_clean(s: str) -> str:
    return re.sub(r"^```\w*\n|\n```$", "", s.strip("\n"))


def locate(src: str, old: str) -> Optional[Tuple[int, int, str]]:
    """(inicio, fin, texto_original_exacto) de `old` en `src`, unico. Tolera diferencias de sangria."""
    old = _fence_clean(old)
    if src.count(old) == 1:
        i = src.index(old)
        return i, i + len(old), old
    if src.count(old) > 1:
        return None
    s_lines = src.split("\n")
    o_lines = [l.strip() for l in old.split("\n") if l.strip()]
    if not o_lines:
        return None
    norm = [l.strip() for l in s_lines]
    matches = []
    for i in range(len(s_lines)):
        if not norm[i]:
            continue  # un inicio en linea en blanco duplicaba la coincidencia
        j, k = i, 0
        while j < len(s_lines) and k < len(o_lines):
            if not norm[j]:
                j += 1
                continue
            if norm[j] != o_lines[k]:
                break
            j += 1
            k += 1
        if k == len(o_lines):
            matches.append((i, j))
    if len(matches) != 1:
        return None
    a, b = matches[0]
    start = sum(len(l) + 1 for l in s_lines[:a])
    end = sum(len(l) + 1 for l in s_lines[:b]) - 1
    return start, end, src[start:end]


def reindent(new: str, original: str) -> str:
    """Si el bloque nuevo viene sin la sangria del original, se la pone."""
    new = _fence_clean(new)
    o_first = next((l for l in original.split("\n") if l.strip()), "")
    n_first = next((l for l in new.split("\n") if l.strip()), "")
    o_ind = len(o_first) - len(o_first.lstrip())
    n_ind = len(n_first) - len(n_first.lstrip())
    if o_ind == n_ind:
        return new
    if n_ind > o_ind:
        cut = n_ind - o_ind
        return "\n".join(l[cut:] if l[:cut].strip() == "" else l for l in new.split("\n"))
    pad = " " * (o_ind - n_ind)
    return "\n".join((pad + l) if l.strip() else l for l in new.split("\n"))


def build_edits(src: str, blocks: List[Tuple[str, str]]) -> Optional[List[Dict[str, str]]]:
    """Lista [{old_str,new_str}] con el texto ORIGINAL exacto, o None si algun bloque no se puede ubicar
    o el resultado ya no es Python valido."""
    edits, cur = [], src
    for old, new in blocks:
        loc = locate(cur, old)
        if loc is None:
            return None
        a, b, exact = loc
        new_fixed = reindent(new, exact)
        if exact == new_fixed:
            continue
        edits.append({"old_str": exact, "new_str": new_fixed})
        cur = cur[:a] + new_fixed + cur[b:]
    if not edits:
        return None
    try:
        ast.parse(cur)
    except SyntaxError:
        return None
    return edits


def why_edits_failed(src: str, raw: str) -> str:
    """Explica en palabras simples POR QUE build_edits rechazo la respuesta del modelo (para el log)."""
    blocks = parse_blocks(raw)
    if not blocks:
        return "el modelo no uso el formato <<<BUSCAR>>>/<<<REEMPLAZAR>>> (escribio otra cosa)"
    cur = src
    for i, (old, new) in enumerate(blocks, 1):
        loc = locate(cur, old)
        if loc is None:
            first = (old.strip().splitlines() or [""])[0][:80]
            return "bloque %d: el texto a BUSCAR no existe en el archivo (empieza con: %r)" % (i, first)
        a, b, exact = loc
        new_fixed = reindent(new, exact)
        cur = cur[:a] + new_fixed + cur[b:]
    if cur == src:
        return "el reemplazo es identico al original (no cambia nada)"
    try:
        ast.parse(cur)
    except SyntaxError as e:
        return "el archivo resultante no compila (linea %s: %s)" % (e.lineno, e.msg)
    return "motivo desconocido"


# ---------------------------------------------------------------------------------------------
# Segunda tanda: analisis (carril lector), confirmaciones ("hazlo") y referencias ("este").
# ---------------------------------------------------------------------------------------------
ANALYSIS_RE = re.compile(
    r"\b(analiz\w*|analic\w*|an[aá]lisis|explic\w*|revis\w*|resum\w*|describ\w*|l[eé]e\w*|leer|"
    r"qu[eé] hace|de qu[eé] trata|analy[sz]e|explain|review|summari[sz]e|describe|read)\b", re.I)
CONFIRM_RE = re.compile(
    r"^\s*(hazlo|h[aá]zlo|dale|d[aá]le|s[ií]|si,? hazlo|ok(?:ey)?|adelante|proceed|do it|go ahead|aplica(?:lo)?|"
    r"apl[ií]ca(?:lo)?|ejec[uú]talo|procede|continua|contin[uú]a|hazlo ya)[\s.!¡]*$", re.I)
REFERS_RE = re.compile(r"\b(este|ese|esto|eso|ah[ií]|el archivo|el c[oó]digo|this|that|it|the file)\b", re.I)


def is_analysis_request(text: str) -> bool:
    t = (text or "").strip()
    return bool(t) and not is_edit_request(t) and bool(ANALYSIS_RE.search(t))


def is_confirmation(text: str) -> bool:
    return bool(CONFIRM_RE.match(text or ""))


def refers_to_previous(text: str) -> bool:
    t = text or ""
    return bool(REFERS_RE.search(t)) or len(t.split()) <= 8


def _first_doc_line(node) -> str:
    try:
        d = ast.get_docstring(node)
    except Exception:
        d = None
    return (d or "").strip().split("\n")[0][:110]


_NOISE_CALLS = {"len", "range", "int", "float", "str", "print", "max", "min", "abs", "list", "dict", "set", "tuple",
                "append", "get", "format", "join", "sum", "enumerate", "zip", "isinstance", "super", "round", "sorted"}


def _calls_in(node, limit: int = 7):
    """Nombres de las llamadas mas distintivas dentro de `node` (sin ruido tipo len/range), en orden de aparicion."""
    seen, out = set(), []
    for sub in ast.walk(node):
        if isinstance(sub, ast.Call):
            f = sub.func
            n = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", "")
            if n and n not in _NOISE_CALLS and n not in seen:
                seen.add(n)
                out.append(n)
                if len(out) >= limit:
                    break
    return out


def _const_hints(tree, limit: int = 8):
    """CONSTANTE=valor para constantes con valor corto y simple (numero, texto, tupla)."""
    out = []
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            nm = node.targets[0].id
            if nm.isupper():
                try:
                    v = repr(ast.literal_eval(node.value))
                except Exception:
                    continue
                if len(v) <= 22 and not re.fullmatch(r"\(\d+, \d+, \d+\)", v):
                    out.append("%s=%s" % (nm, v))
                    if len(out) >= limit:
                        break
    return out


def _behavior_lines(tree, src: str):
    """Pistas de COMPORTAMIENTO: que llama cada funcion, que teclas/eventos usa el codigo, textos visibles."""
    lines = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            c = _calls_in(node)
            if c:
                lines.append("- %s() usa: %s" % (node.name, ", ".join(c)))
        elif isinstance(node, ast.ClassDef):
            for sub in node.body:
                if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    c = _calls_in(sub, 5)
                    if c:
                        lines.append("- %s.%s() usa: %s" % (node.name, sub.name, ", ".join(c)))
    for node in tree.body:
        if type(node) in (ast.While, ast.For) and getattr(node, "end_lineno", node.lineno) - node.lineno >= 4:
            c = _calls_in(node, 12)
            if c:
                lines.append("- el bucle principal (linea %d) usa: %s" % (node.lineno, ", ".join(c)))
            break
    keys = sorted(set(re.findall(r"\bK_[A-Za-z0-9_]+", src)))
    if keys:
        names = {"K_LEFT": "flecha izquierda", "K_RIGHT": "flecha derecha", "K_UP": "flecha arriba", "K_DOWN": "flecha abajo",
                 "K_SPACE": "espacio", "K_RETURN": "Enter", "K_ESCAPE": "Esc", "K_LSHIFT": "Shift", "K_RSHIFT": "Shift"}
        human = []
        for k in keys[:14]:
            h = names.get(k) or (k[2:].upper() if len(k) == 3 else k[2:].lower())
            if h not in human:
                human.append(h)
        lines.append("Controles: el juego se maneja con el teclado (teclas: " + ", ".join(human) + ")")
    texts = []
    for sub in ast.walk(tree):
        if isinstance(sub, ast.Constant) and isinstance(sub.value, str):
            v = sub.value.strip()
            if 4 <= len(v) <= 40 and " " in v and not v.startswith(("#", "http")) and v not in texts:
                texts.append(v)
    if texts:
        lines.append("Mensajes que muestra al usuario: " + " | ".join(texts[:10]))
    return lines


def digest_python(src: str, name: str, max_chars: int = 3500) -> str:
    """Resumen estructural del archivo (imports, constantes, clases y funciones con lineas y su 1ra frase)."""
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return "(no se pudo analizar la estructura: el archivo tiene un error de sintaxis)"
    n_lines = src.count("\n") + 1
    imports, consts, body = [], [], []
    for node in tree.body:
        if isinstance(node, ast.Import):
            imports += [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            imports.append(node.module or "")
        elif isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name) and t.id.isupper():
                    consts.append(t.id)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            doc = _first_doc_line(node)
            body.append("- def %s (lineas %d-%d)%s" % (node.name, node.lineno, getattr(node, "end_lineno", node.lineno),
                                                        (": " + doc) if doc else ""))
        elif isinstance(node, ast.ClassDef):
            doc = _first_doc_line(node)
            body.append("- class %s (lineas %d-%d)%s" % (node.name, node.lineno, getattr(node, "end_lineno", node.lineno),
                                                          (": " + doc) if doc else ""))
            for sub in node.body:
                if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    body.append("    - %s.%s (lineas %d-%d)" % (node.name, sub.name, sub.lineno,
                                                                getattr(sub, "end_lineno", sub.lineno)))
    flow = []
    for node in tree.body:
        kind = {ast.While: "bucle while", ast.For: "bucle for", ast.If: "bloque if", ast.With: "bloque with",
                ast.Try: "bloque try"}.get(type(node))
        if kind and getattr(node, "end_lineno", node.lineno) - node.lineno >= 4:
            flow.append("- %s (lineas %d-%d)" % (kind, node.lineno, node.end_lineno))
    heads = []
    for i, ln in enumerate(src.splitlines(), 1):
        t = ln.strip()
        if t.startswith("#") and len(t) > 6 and re.match(r"#\s*[-=#*]{2,}|#\s*[A-ZÁÉÍÓÚ].{3,}", t) and not ln.startswith(" "):
            heads.append("L%d %s" % (i, t.lstrip("# -=*").strip()[:70]))
    out = ["Archivo %s: %d lineas." % (name, n_lines)]
    if imports:
        out.append("Imports: " + ", ".join(sorted(set(i for i in imports if i)))[:300])
    if consts:
        ch = _const_hints(tree)
        out.append("Constantes: " + (", ".join(ch) if ch else ", ".join(consts[:40])))
    out.append("Estructura:")
    out += body
    if flow:
        out.append("Codigo suelto (fuera de funciones):")
        out += flow[:12]
    heads = [h for h in heads if len(h) > 6][:25]
    if heads:
        out.append("Comentarios de seccion: " + " | ".join(heads))
    beh = _behavior_lines(tree, src)
    if beh:
        out.append("Que hace cada parte (pistas sacadas del codigo):")
        out += beh
    text = "\n".join(out)
    return text if len(text) <= max_chars else text[:max_chars] + "\n[... recortado ...]"


# ---------------------------------------------------------------------------------------------------------------
# EMPAQUETADOR: Python (sin modelo) elige los trozos del archivo que hacen falta para el pedido.
# ---------------------------------------------------------------------------------------------------------------
import unicodedata

_STOP_WORDS = set("""agrega agregar agregale agregarle anade anadir añade añadir crea crear mejora mejorar mejoralo quiero haz hazlo
hacer cambia cambiar cambialo pon poner sobre desde favor puedes puede codigo archivo juego programa funcion funciones
este esta esto ese esa eso para mas muy que los las del una uno con por the como pero porque tambien mas muy todo toda todos todas nuevo nueva nuevos nuevas
unas unos algo cosas cosa con los las del una uno que por the and for with into from this that make add create""".split())
_ADD_RE = re.compile(
    r"\b(agrega\w*|a[nñ]ad\w*|crea\w*|inclu\w*|add|create|append)\b.{0,50}\b(funci\w+|m[eé]todo\w*|clase\w*|mec[aá]nica\w*|"
    r"function\w*|method\w*|feature\w*|sistema\w*)", re.I | re.S)


def is_add_request(text: str) -> bool:
    return bool(_ADD_RE.search(text or ""))


def _norm_word(w: str) -> str:
    """Raiz simple: quita plurales (bots->bot, enemies->enemy, tuberias->tuberia) y unifica -y/-i (enemy~enemi)."""
    if len(w) > 4 and w.endswith("ies"):
        w = w[:-3] + "y"
    elif len(w) > 4 and w.endswith("es") and w[-3] in "csxz":
        w = w[:-2]
    elif len(w) > 3 and w.endswith("s"):
        w = w[:-1]
    if len(w) > 3 and w.endswith("y"):
        w = w[:-1] + "i"
    return w


def _stems(text: str) -> set:
    s = re.sub(r"([a-z])([A-Z])", r"\1 \2", text or "")
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn").replace("_", " ")
    out = set()
    for w in re.findall(r"[a-z]{3,}", s):
        if w in _STOP_WORDS:
            continue
        w = _norm_word(w)
        if w[:5] not in _STOP_WORDS:
            out.add(w[:5])
    return out


# El codigo suele estar en ingles y los pedidos en español: palabras de juego comunes -> sus nombres en codigo.
_ES_EN = {
    "cielo": "sky", "fondo": "background bg", "suelo": "ground floor", "piso": "ground floor", "nube": "cloud",
    "colina": "hill", "montana": "hill mountain", "salt": "jump", "brinc": "jump", "velocidad": "speed vel",
    "rapid": "speed vel", "lent": "speed vel", "gravedad": "gravity", "enemig": "enemy goomba", "moneda": "coin",
    "nivel": "level", "jugador": "player", "personaje": "player", "punt": "score points", "ranking": "rank score",
    "vida": "life lives", "tubo": "pipe", "tuberia": "pipe", "bandera": "flag", "hongo": "mushroom",
    "champinon": "mushroom", "pantalla": "screen", "bloque": "block", "muer": "death die dead game_over",
    "reinici": "reset restart", "dibuj": "draw render", "camara": "camera", "comida": "food", "bots": "bot",
    "tamano": "size radius", "color": "color", "texto": "text font render", "letra": "font text", "fuente": "font",
    "sonido": "sound", "musica": "music", "escalera": "stair", "meta": "flag goal", "cuadricul": "grid",
    "mensaje": "message msg text string render", "cartel": "message text", "titulo": "title caption text",
    "boton": "button btn", "tiempo": "time timer clock limit", "pregunta": "question", "respuesta": "answer",
    "acert": "correct score streak bonus", "pierd": "game_over lose lives", "perd": "game_over lose lives",
    "gan": "win won", "inicial": "init start", "barra": "bar", "sombra": "shadow", "brillo": "glow light",
    "animaci": "anim step phase timer", "disparo": "shoot bullet", "bala": "bullet", "arma": "weapon gun",
    "vidas": "lives", "dano": "damage hit", "salud": "health hp", "poder": "power powerup", "item": "item pickup",
    "menu": "menu", "pausa": "pause", "record": "best high score",
}
# Pedidos vagos: la categoria sugiere QUE partes del codigo mirar aunque el pedido no diga ninguna palabra del codigo.
_CATEGORIES = {
    "dificil": "enemy speed lives damage level limit timer random gap spawn",
    "facil": "lives life level limit speed",
    "divertid": "coin powerup bonus score streak level enemy spawn random combo",
    "bonit": "color draw render sprite background shadow glow screen font",
    "grafic": "draw render color sprite screen background shadow blit fill",
    "visual": "draw render color screen background font",
    "aspecto": "draw render color screen font",
    "mejor": "",
}


def _expand_request(request: str) -> str:
    t = unicodedata.normalize("NFD", (request or "").lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    extra = [en for es, en in _ES_EN.items() if es in t]
    extra += [en for es, en in _CATEGORIES.items() if es in t and en]
    return (request or "") + " " + " ".join(extra)


def _stem_counts(text: str) -> Dict[str, int]:
    s = re.sub(r"([a-z])([A-Z])", r"\1 \2", text or "")
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn").replace("_", " ")
    out: Dict[str, int] = {}
    for w in re.findall(r"[a-z]{3,}", s):
        if w in _STOP_WORDS:
            continue
        w = _norm_word(w)
        k = w[:5]
        if k not in _STOP_WORDS:
            out[k] = out.get(k, 0) + 1
    return out


def _string_literals(body: str) -> str:
    return " ".join(a or b for a, b in re.findall(r'"([^"\n]{3,80})"|\'([^\'\n]{3,80})\'', body))


def _is_big_parent(it: Dict, items: List[Dict]) -> bool:
    return it["kind"] == "def" and it["end"] - it["start"] + 1 > BIG_DEF_LINES and \
        any(o.get("parent") == it["name"] for o in items)


def rank_chunks(request: str, src: str, items: List[Dict], limit: int = 2) -> List[str]:
    """Trozos del archivo (funciones, bloques sueltos, partes de funciones grandes) que mas se parecen al pedido, sin modelo.
    Puntaje: palabras del pedido (y su traduccion al ingles + pistas de categoria) que aparecen en el trozo, pesando mas las
    palabras raras del archivo, las que estan en textos visibles (\"GAME OVER\") y las que forman parte de un nombre
    (speed dentro de bspeed)."""
    import math as _m
    explicit = names_mentioned(request, items, limit)
    if explicit:
        return explicit
    req = _stems(_expand_request(request))
    lines = src.splitlines()
    cands = [it for it in items if it["kind"] in ("def", "loop") and not _is_big_parent(it, items)]
    if not cands or not req:
        return []
    bodies = {it["name"]: "\n".join(lines[it["start"] - 1: it["end"]]) for it in cands}
    counts = {n: _stem_counts(b) for n, b in bodies.items()}
    lits = {n: set(_stem_counts(_string_literals(b))) for n, b in bodies.items()}
    flat = {n: re.sub(r"[^a-z]", "", b.lower()) for n, b in bodies.items()}     # para "speed" dentro de "bspeed"
    present = {w: {n for n in counts if w in counts[n] or (len(w) >= 4 and w in flat[n])} for w in req}
    n_all = len(cands)
    scored = []
    graphics = bool(_GRAPHICS_RE.search(request or ""))
    for it in cands:
        nm = it["name"]
        name_st = _stems(it["name"]) if it["kind"] == "def" else set()
        sc = 0.0
        for w in req:
            df = len(present[w])
            if not df:
                continue
            idf = _m.log(1.0 + n_all / df)
            if w in counts[nm]:
                sc += idf * (1.0 + _m.log(counts[nm][w]))
            elif nm in present[w]:
                sc += 0.6 * idf                       # la palabra va dentro de un nombre (bspeed)
            if w in lits[nm]:
                sc += 1.0 * idf                       # esta en un texto que ve el jugador
            if w in name_st:
                sc += 2.0 * idf
        if graphics:
            if it["kind"] == "def" and _DRAW_NAME_RE.search(it["name"]):
                sc += 1.5
            sc += min(3.0, 0.3 * len(_DRAW_CALL_RE.findall(bodies[nm])))
        if sc > 0:
            scored.append((sc, nm))
    scored.sort(key=lambda t: -t[0])
    if not scored or scored[0][0] < 2.0:
        return []
    return [nm for sc, nm in scored[:limit] if sc >= scored[0][0] * 0.6]


def chunk_embed_text(src_lines: List[str], it: Dict) -> str:
    """Texto corto que representa un trozo para los embeddings: nombre, comentarios, textos visibles e identificadores."""
    body = "\n".join(src_lines[it["start"] - 1: it["end"]])
    cm = [l.strip().lstrip("# ") for l in body.splitlines() if l.strip().startswith("#")][:4]
    uniq: List[str] = []
    for w in re.findall(r"[A-Za-z_][A-Za-z_0-9]{3,}", body):
        if w not in uniq:
            uniq.append(w)
    return ("%s. %s. %s. %s" % (it["name"], " ".join(cm), _string_literals(body)[:160], " ".join(uniq[:40])))[:900]


def rank_chunks_hybrid(request: str, src: str, items: List[Dict], embed_batch, embed_one, cache: Optional[Dict] = None,
                       limit: int = 2) -> List[str]:
    """Palabras + significado (embeddings), mezclados por posicion (RRF). `embed_batch(textos)->vectores` y
    `embed_one(texto)->vector` los pone el llamador. Si los embeddings fallan, devuelve solo el resultado de palabras."""
    import math as _m
    explicit = names_mentioned(request, items, limit)
    if explicit:
        return explicit
    by_words = rank_chunks(request, src, items, limit=len(items))
    cands = [it for it in items if it["kind"] in ("def", "loop") and not _is_big_parent(it, items)]
    try:
        lines = src.splitlines()
        texts = [chunk_embed_text(lines, it) for it in cands]
        cache = cache if cache is not None else {}
        miss = [t for t in texts if t not in cache]
        if miss:
            for t, v in zip(miss, embed_batch(miss)):
                cache[t] = v
        qv = embed_one(request)
        if not qv or any(cache.get(t) is None for t in texts):
            raise ValueError("sin embeddings")

        def cos(a, b):
            na = _m.sqrt(sum(x * x for x in a)) or 1.0
            nb = _m.sqrt(sum(y * y for y in b)) or 1.0
            return sum(x * y for x, y in zip(a, b)) / (na * nb)
        sem = [n for _s, n in sorted(((cos(qv, cache[t]), it["name"]) for t, it in zip(texts, cands)), reverse=True)]
    except Exception:
        return by_words[:limit]
    rrf: Dict[str, float] = {}
    for lst in (by_words, sem):
        for pos, n in enumerate(lst):
            rrf[n] = rrf.get(n, 0.0) + 1.0 / (60 + pos)
    mixed = sorted(rrf, key=lambda n: -rrf[n])
    if is_vague_request(request):
        # Pedido vago: el mejor de palabras y el mejor de significado (se complementan); luego el resto de la mezcla.
        picks: List[str] = []
        for n in (by_words[0] if by_words else None, sem[0] if sem else None):
            if n and n not in picks:
                picks.append(n)
        for n in mixed:
            if n not in picks:
                picks.append(n)
        return picks[:limit]
    return mixed[:limit]


_VAGUE_RE = re.compile(r"^\s*(haz(lo|la)|ponlo|ponla|que\s+sea|que\s+quede|mejor[aá](lo|la)|arr[eé]gl[aá](lo|la)|"
                       r"hazle\s+(algo|mas|m[aá]s)|agrega\s+algo|a[nñ]ade\s+algo|mejora\s+(el\s+juego|todo|esto))\b", re.I)


def is_vague_request(request: str) -> bool:
    """Pedido sin un objeto concreto ("hazlo mas divertido", "mejoralo"): las palabras no bastan, hay que mezclar fuentes."""
    return bool(_VAGUE_RE.search(request or ""))


def insertion_line(src: str) -> int:
    """Linea (1-based) ANTES de la cual conviene pegar funciones nuevas: el primer bloque suelto largo (bucle principal /
    if __name__) o, si no hay, el final del archivo."""
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return 0
    for node in tree.body:
        if isinstance(node, (ast.While, ast.For, ast.If, ast.Try, ast.With)) and getattr(node, "end_lineno", node.lineno) - node.lineno >= 3:
            return node.lineno
    return len(src.splitlines()) + 1


def build_add_edit(src: str, new_code: str):
    """Arma UN reemplazo {old_str,new_str} que inserta `new_code` (solo funciones/clases nuevas) antes del bucle principal.
    Devuelve (edit, nombres_nuevos, linea) o None si algo no se puede verificar."""
    code = _fence_clean(new_code or "").strip("\n")
    if not code.strip():
        return None
    try:
        sub = ast.parse(code)
    except SyntaxError:
        return None
    names = [n.name for n in sub.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
    if not names or any(not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Import, ast.ImportFrom))
                        for n in sub.body):
        return None
    try:
        existing = {n.name for n in ast.parse(src).body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}
    except SyntaxError:
        return None
    if existing & set(names):
        return None
    lines = src.splitlines()
    at = insertion_line(src)
    if at <= 0:
        return None
    if at > len(lines):                       # final del archivo: se ancla en las ultimas lineas con texto
        k = len(lines)
        while k > 0 and not lines[k - 1].strip():
            k -= 1
        anchor = "\n".join(lines[max(0, k - 2): k])
        new = anchor + "\n\n\n" + code.rstrip("\n")
    else:                                      # antes del bloque principal: anclar en su 1ra linea (+2 siguientes si hace falta)
        anchor = lines[at - 1]
        j = at
        while src.count(anchor) != 1 and j < min(len(lines), at + 3):
            anchor += "\n" + lines[j]
            j += 1
        new = code.rstrip("\n") + "\n\n\n" + anchor
    if not anchor.strip() or src.count(anchor) != 1:
        return None
    applied = src.replace(anchor, new, 1)
    try:
        ast.parse(applied)
    except SyntaxError:
        return None
    return {"old_str": anchor, "new_str": new}, names, at


def add_context(src: str, items: List[Dict], name: str) -> str:
    """Contexto chico para escribir funciones NUEVAS: resumen del archivo + cabecera del bloque principal."""
    d = digest_python(src, name, max_chars=1500)
    lines = src.splitlines()
    at = insertion_line(src)
    head = "\n".join(lines[at - 1: at + 17]) if at <= len(lines) else ""
    return d + ("\n\nInicio del bloque principal (linea %d):\n%s" % (at, head) if head else "")


BIG_DEF_LINES = 70
_DRAW_CALL_RE = re.compile(r"pygame\.draw\.|\.blit\(|\.fill\(|render\(")


def loop_chunks(src: str, max_lines: int = 40) -> List[Dict]:
    """Parte el codigo SUELTO largo (bucle principal, if __name__) en trozos de hasta ~40 lineas siguiendo sus
    sentencias, para que el empaquetador tambien pueda elegir codigo que no esta dentro de una funcion."""
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return []
    out: List[Dict] = []

    def emit(a: int, b: int) -> None:
        out.append(dict(name="bucle[L%d-L%d]" % (a, b), kind="loop", start=a, end=b))

    def split(stmts) -> None:
        cur_a = cur_b = None
        for st in stmts:
            a, b = st.lineno, getattr(st, "end_lineno", st.lineno)
            if b - a + 1 > max_lines:
                if cur_a is not None:
                    emit(cur_a, cur_b)
                    cur_a = None
                inner = [x for f in ("body", "orelse", "finalbody") for x in (getattr(st, f, None) or [])]
                for h in getattr(st, "handlers", None) or []:
                    inner += h.body
                if inner:
                    split(inner)
                else:
                    emit(a, b)
                continue
            if cur_a is None:
                cur_a, cur_b = a, b
            elif b - cur_a + 1 > max_lines:
                emit(cur_a, cur_b)
                cur_a, cur_b = a, b
            else:
                cur_b = b
        if cur_a is not None:
            emit(cur_a, cur_b)

    consts = [n for n in tree.body if isinstance(n, (ast.Assign, ast.AnnAssign))]
    ca = cb = None                                  # bloques de constantes/variables globales (colores, tamanos...)
    for n in consts:
        a, b = n.lineno, getattr(n, "end_lineno", n.lineno)
        if ca is not None and (a - cb > 3 or b - ca + 1 > max_lines):
            out.append(dict(name="constantes[L%d-L%d]" % (ca, cb), kind="loop", start=ca, end=cb))
            ca = None
        if ca is None:
            ca = a
        cb = b
    if ca is not None:
        out.append(dict(name="constantes[L%d-L%d]" % (ca, cb), kind="loop", start=ca, end=cb))
    for node in tree.body:
        if isinstance(node, (ast.While, ast.For, ast.If, ast.With, ast.Try)) and \
                getattr(node, "end_lineno", node.lineno) - node.lineno >= 8:
            split([node])
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and \
                getattr(node, "end_lineno", node.lineno) - node.lineno + 1 > BIG_DEF_LINES:
            before = len(out)
            split(node.body)
            for c in out[before:]:                              # "main[L80-L110]" en vez de "bucle[...]"
                c["name"] = c["name"].replace("bucle[", node.name + "[", 1)
                c["parent"] = node.name
    return out
