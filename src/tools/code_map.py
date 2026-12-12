# -*- coding: utf-8 -*-
"""Mapa de bloques de un archivo .py: UNA sola fuente para `read_file` (y, mas adelante, el RAG).
Cada bloque = (inicio, fin, etiqueta, nivel) + conexiones 'lee/escribe' con nombres especificos (por ambito).
Todo por AST: gratis, sin IA, se calcula una vez por contenido (cache) y nunca lanza."""
import ast
import hashlib
import os
import threading
from collections import OrderedDict

_CACHE = OrderedDict()
_CACHE_MAX = 32
_LOCK = threading.Lock()
HEAD_LINES = 30


def block_dependencies(tree, entries, max_names: int = 5):
    """Conexiones entre bloques con NOMBRES ESPECIFICOS (con su ambito): una variable local de una funcion NUNCA se
    confunde con otra del mismo nombre en otra funcion; globales, funciones, clases y atributos `self.x` (por clase)
    se distinguen por su identidad. Devuelve {(inicio, fin): "lee: ... | escribe: ..."}. Gratis (AST). Nunca lanza."""
    try:
        import ast as _ast
        import builtins as _bt
        noise = set(dir(_bt)) | {"self", "cls", "pygame", "math", "random", "os", "sys", "time", "np", "pg"}
        FUNCS = (_ast.FunctionDef, _ast.AsyncFunctionDef)

        def _scope_nodes(root):
            """Nodos del ambito de `root` SIN entrar al cuerpo de defs/clases anidadas (pero si a sus nombres)."""
            stack = list(_ast.iter_child_nodes(root))
            while stack:
                n = stack.pop()
                yield n
                if isinstance(n, FUNCS + (_ast.ClassDef, _ast.Lambda)):
                    continue
                stack.extend(_ast.iter_child_nodes(n))

        locals_of = {}
        for n in _ast.walk(tree):
            if isinstance(n, FUNCS + (_ast.ClassDef,)):
                names, declared_global = set(), set()
                if isinstance(n, FUNCS):
                    for a in n.args.posonlyargs + n.args.args + n.args.kwonlyargs:
                        names.add(a.arg)
                    if n.args.vararg: names.add(n.args.vararg.arg)
                    if n.args.kwarg: names.add(n.args.kwarg.arg)
                for m in _scope_nodes(n):
                    if isinstance(m, _ast.Name) and isinstance(m.ctx, (_ast.Store, _ast.Del)):
                        names.add(m.id)
                    elif isinstance(m, FUNCS + (_ast.ClassDef,)):
                        names.add(m.name)
                    elif isinstance(m, (_ast.Global, _ast.Nonlocal)):
                        declared_global.update(m.names)
                locals_of[id(n)] = names - declared_global

        events = []   # (lineno, key, display, es_escritura)

        def _key(name, stack):
            for i in range(len(stack) - 1, -1, -1):
                sc = stack[i]
                if isinstance(sc, _ast.ClassDef) and i != len(stack) - 1:
                    continue            # los metodos no ven los nombres del cuerpo de la clase
                if name in locals_of.get(id(sc), ()):
                    return f"{getattr(sc, 'name', '?')}@{sc.lineno}::{name}"
            return name

        def _visit(node, stack):
            if isinstance(node, FUNCS + (_ast.ClassDef,)):
                events.append((node.lineno, _key(node.name, stack), node.name, True))
                for x in getattr(node, "decorator_list", []) + (getattr(node, "bases", []) or []):
                    _visit(x, stack)
                if isinstance(node, FUNCS):
                    for d in node.args.defaults + [d for d in node.args.kw_defaults if d is not None]:
                        _visit(d, stack)
                inner = stack + [node]
                for child in node.body:
                    _visit(child, inner)
                return
            if isinstance(node, _ast.Name):
                events.append((node.lineno, _key(node.id, stack), node.id, isinstance(node.ctx, (_ast.Store, _ast.Del))))
                return
            if (isinstance(node, _ast.Attribute) and isinstance(node.value, _ast.Name) and node.value.id == "self"):
                cls = next((sc for sc in reversed(stack) if isinstance(sc, _ast.ClassDef)), None)
                if cls is not None:
                    events.append((node.lineno, f"{cls.name}.{node.attr}", f"{cls.name}.{node.attr}",
                                   isinstance(node.ctx, (_ast.Store, _ast.Del))))
                    return
            for child in _ast.iter_child_nodes(node):
                _visit(child, stack)

        for top in tree.body:
            _visit(top, [])

        from bisect import bisect_left, bisect_right
        from collections import Counter
        display = {k: d for _, k, d, _ in events}
        events.sort(key=lambda t: t[0])
        lns = [t[0] for t in events]
        tot_st, tot_ld = Counter(), Counter()
        for _, k, _, st in events:
            (tot_st if st else tot_ld)[k] += 1
        out = {}
        for (a, b) in {(e[0], e[1]) for e in entries}:
            sl = events[bisect_left(lns, a):bisect_right(lns, b)]
            in_st, in_ld = Counter(), Counter()
            for _, k, _, st in sl:
                (in_st if st else in_ld)[k] += 1
            def _ok(k):
                d = display.get(k, k)
                return d not in noise and (len(d) > 2 or "." in d)
            reads = sorted({display[k] for k in in_ld if tot_st[k] - in_st[k] > 0 and k not in in_st and _ok(k)})
            writes = sorted({display[k] for k in in_st if tot_ld[k] - in_ld[k] > 0 and _ok(k)})
            parts = []
            if reads:
                parts.append("lee: " + ", ".join(reads[:max_names]) + (", ..." if len(reads) > max_names else ""))
            if writes:
                parts.append("escribe: " + ", ".join(writes[:max_names]) + (", ..." if len(writes) > max_names else ""))
            if parts:
                out[(a, b)] = " | ".join(parts)
        return out
    except Exception:
        return {}



def _compute(content: str):
    tree = ast.parse(content)
    lines = content.splitlines()
    total = len(lines)
    entries = []   # (inicio, fin, etiqueta, nivel, tipo)   nivel: 0 top-level, 1 metodo, 2 seccion

    def _doc(node):
        d = (ast.get_docstring(node) or "").strip()
        return (" - " + d.splitlines()[0][:70]) if d else ""

    def _args(node):
        try:
            a = [x.arg for x in node.args.args][:5]
            return "(" + ", ".join(a) + (", ..." if len(node.args.args) > 5 else "") + ")"
        except Exception:
            return "()"

    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            entries.append((node.lineno, node.end_lineno, "class " + node.name + _doc(node), 0, "class"))
            for sub in node.body:
                if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    entries.append((sub.lineno, sub.end_lineno, "  def " + sub.name + _args(sub) + _doc(sub), 1, "def"))
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            entries.append((node.lineno, node.end_lineno, "def " + node.name + _args(node) + _doc(node), 0, "def"))
    # Codigo de PRIMER NIVEL que no es def/class (p. ej. el `while running:` de un juego): antes no salia en el
    # mapa y el modelo no encontraba la fisica, las colisiones ni el dibujo (bug real, sesion mario.py 20 nov).
    COMPOUND = (ast.While, ast.For, ast.AsyncFor, ast.If, ast.With, ast.AsyncWith, ast.Try)

    def _head(node):
        t = lines[node.lineno - 1].strip() if node.lineno - 1 < total else ""
        return (t[:60] + ("..." if len(t) > 60 else "")) or type(node).__name__

    def _sub(node, depth):
        # hijos compuestos grandes (>= 6 lineas) hasta 3 niveles: "for e in enemies:", "for m in mushrooms[:]:", ...
        if depth > 3:
            return
        bodies = [getattr(node, "body", [])] + [getattr(node, "orelse", []) or []] + \
                 [h.body for h in getattr(node, "handlers", []) or []]
        for body in bodies:
            for ch in body:
                _pl = (node.end_lineno or node.lineno) - node.lineno + 1
                _cl = (ch.end_lineno or ch.lineno) - ch.lineno + 1
                if isinstance(ch, COMPOUND) and _cl >= 6 and not (_cl >= 0.9 * _pl and depth > 1):
                    entries.append((ch.lineno, ch.end_lineno, "  " * depth + _head(ch), 1, "sub"))
                    _sub(ch, depth + 1)

    for node in tree.body:
        if isinstance(node, COMPOUND) and (node.end_lineno or node.lineno) - node.lineno + 1 >= 6:
            entries.append((node.lineno, node.end_lineno, _head(node), 0, "block"))
            _sub(node, 1)
    sec = []
    for i, ln in enumerate(lines, start=1):
        st = ln.strip()
        if st.startswith("# ") and len(ln) - len(ln.lstrip()) <= 12 and 4 <= len(st) <= 70:
            prev_c = i >= 2 and lines[i - 2].strip().startswith("#")
            next_c = i < total and lines[i].strip().startswith("#")
            if prev_c or next_c:
                continue        # bloque de comentario explicativo de varias lineas: no es un titulo de seccion
            sec.append((i, "# " + st[2:].strip()[:55]))
    defs = [(e[0], e[1]) for e in entries if e[4] in ("def", "class")]
    for k, (i, label) in enumerate(sec):
        nxt = sec[k + 1][0] - 1 if k + 1 < len(sec) else total
        for _a, _b in defs:          # una seccion no puede salirse de la funcion que la contiene
            if _a < i <= _b:
                nxt = min(nxt, _b)
        if any(_a == i - 1 for _a, _b in defs):
            continue        # comentario en la 1a linea de una funcion: ya esta su def
        entries.append((i, max(i, nxt), label, 2, "sec"))
    entries.sort(key=lambda e: (e[0], -e[1]))
    deps = block_dependencies(tree, [(e[0], e[1]) for e in entries]) if os.environ.get("SOVNODE_READ_MAP_DEPS", "1") != "0" else {}
    return {"total": total, "entries": entries, "deps": deps,
            "head": "\n".join(lines[:min(HEAD_LINES, total)])}


def get_map(path: str, content: str):
    """Mapa en cache (clave = ruta + hash del contenido). None si no es .py valido o tiene < 3 bloques."""
    try:
        if not str(path).lower().endswith((".py", ".pyw")):
            return None
        key = (str(path), hashlib.md5(content.encode("utf-8", "ignore")).hexdigest())
        with _LOCK:
            if key in _CACHE:
                _CACHE.move_to_end(key)
                return _CACHE[key]
        m = _compute(content)
        if len(m["entries"]) < 3:
            m = None
        with _LOCK:
            _CACHE[key] = m
            while len(_CACHE) > _CACHE_MAX:
                _CACHE.popitem(last=False)
        return m
    except Exception:
        return None


def _line(e, deps):
    a, b, label = e[0], e[1], e[2]
    d = deps.get((a, b))
    return f"L{a}-{b} {label}" + (f"  [{d}]" if d else "")


def render_map_body(m, zone=None, max_chars: int = 6000):
    """Texto del mapa. Sin `zona`: mapa completo si cabe, y si no un NIVEL 1 (solo clases/funciones de primer nivel, con
    cuantos metodos tiene cada clase). Con `zona=(a, b)`: el detalle de los bloques dentro de ese rango."""
    ents, deps = m["entries"], m["deps"]
    if zone:
        za, zb = zone
        ents = [e for e in ents if e[1] >= za and e[0] <= zb]
        out, used = [], 0
        for e in ents:
            p = _line(e, deps)
            if used + len(p) + 1 > max_chars:
                out.append(f"... (hay mas bloques; pide un rango menor dentro de L{za}-{zb})")
                break
            out.append(p); used += len(p) + 1
        return "\n".join(out), "zona"
    full, used, fits = [], 0, True
    for e in ents:
        p = _line(e, deps)
        if used + len(p) + 1 > max_chars:
            fits = False
            break
        full.append(p); used += len(p) + 1
    if fits:
        return "\n".join(full), "completo"
    deps0 = {k: v for k, v in deps.items() if any(e[0] == k[0] and e[1] == k[1] and e[3] == 0 for e in ents)}
    full, used, fits = [], 0, True
    for e in ents:
        p = _line(e, deps0)
        if used + len(p) + 1 > max_chars:
            fits = False
            break
        full.append(p); used += len(p) + 1
    if fits:
        return "\n".join(full), "completo"
    # NIVEL 1: solo primer nivel, y cuantos metodos tiene cada clase
    top = [e for e in ents if e[3] == 0]
    out, used = [], 0
    for e in top:
        n_m = sum(1 for x in ents if x[3] == 1 and e[0] <= x[0] <= e[1]) if e[4] == "class" else 0
        p = f"L{e[0]}-{e[1]} {e[2]}" + (f"  [{n_m} metodos]" if n_m else "")
        if used + len(p) + 1 > max_chars:
            last = out[-1].split()[0] if out else "L1"
            out.append(f"... (hay mas bloques despues de {last}; pide read_file con un rango grande, p. ej. start_line=N end_line=M, para ver el mapa detallado de esa zona)")
            break
        out.append(p); used += len(p) + 1
    return "\n".join(out), "nivel1"
