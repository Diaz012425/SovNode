"""Revision automatica DESPUES de editar un .py. Costo en la nube: $0 (solo Python local).
Detecta: error de sintaxis (con linea), nombres usados sin definir, y nombres de nivel
superior asignados pero nunca leidos (p.ej. `mushrooms` definido y jamas dibujado).
Es una ALERTA, no una garantia: puede dar falsos positivos (nombres usados desde otro archivo)."""
import ast
import builtins
import os

def _find(path, roots):
    for r in roots:
        for c in (path, os.path.join(r, path), os.path.join(r, "workspace", path),
                  os.path.join(r, "workspace", os.path.basename(path))):
            if c and os.path.isfile(c):
                return c
    return None

def analyze(src):
    """Devuelve (errores_sintaxis, sin_definir, sin_usar) para un texto de codigo."""
    try:
        tree = ast.parse(src)
    except SyntaxError as e:
        return ([f"linea {e.lineno}: {e.msg}"], [], [])
    defined, loaded, top_assigned = set(dir(builtins)), {}, {}
    # 26 nov (sesion real, ursina): con `from modulo import *` no se sabe que nombres trae el modulo; marcar Ursina, Vec2,
    # Entity... como "no definidos" eran falsos positivos que el modelo acababa explicandole al usuario.
    star = any(isinstance(n, ast.ImportFrom) and any(a.name == "*" for a in n.names) for n in ast.walk(tree))
    attr_bases = {}
    for n in ast.walk(tree):
        if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and isinstance(n.ctx, ast.Load):
            attr_bases.setdefault(n.value.id, n.lineno)
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            defined.add(n.name)
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                a = n.args
                for x in a.args + a.kwonlyargs + a.posonlyargs:
                    defined.add(x.arg)
                for x in (a.vararg, a.kwarg):
                    if x:
                        defined.add(x.arg)
        elif isinstance(n, ast.Name):
            if isinstance(n.ctx, ast.Load):
                loaded.setdefault(n.id, n.lineno)
            else:
                defined.add(n.id)
        elif isinstance(n, (ast.Import, ast.ImportFrom)):
            for al in n.names:
                defined.add((al.asname or al.name).split(".")[0])
        elif isinstance(n, ast.ExceptHandler) and n.name:
            defined.add(n.name)
        elif isinstance(n, ast.Lambda):
            for x in n.args.args:
                defined.add(x.arg)
    for st in tree.body:
        tg = []
        # `text = Text(...)` / `player = Entity(...)`: en motores como ursina crear el objeto ya lo dibuja; con import * no es "sin usar"
        if star and isinstance(st, (ast.Assign, ast.AnnAssign)) and isinstance(getattr(st, "value", None), ast.Call):
            f_ = st.value.func
            nm_ = f_.id if isinstance(f_, ast.Name) else (f_.attr if isinstance(f_, ast.Attribute) else "")
            if nm_[:1].isupper():
                continue
        if isinstance(st, ast.Assign):
            tg = st.targets
        elif isinstance(st, ast.AnnAssign):
            tg = [st.target]
        for t in tg:
            if isinstance(t, ast.Name):
                top_assigned.setdefault(t.id, st.lineno)
    _MODULOS = {"math", "random", "os", "sys", "time", "json", "re", "itertools", "collections", "datetime", "pathlib",
                "copy", "string", "functools", "heapq", "operator", "statistics"}
    undefined = sorted((v, k) for k, v in loaded.items() if k not in defined)
    if star:
        # solo se avisa de un modulo estandar usado como `math.sqrt(...)` sin importar (puede venir del import *: "posible")
        undefined = [(l, k) for l, k in undefined if k in _MODULOS and k in attr_bases]
    unused = sorted((v, k) for k, v in top_assigned.items() if k not in loaded and not k.startswith("_") and k != "__all__")
    return ([], [f"linea {l}: '{k}'" for l, k in undefined], [f"linea {l}: '{k}'" for l, k in unused])

def check_file(path, roots=(".",)):
    """Texto de reporte, o '' si todo esta limpio / no aplica."""
    if not str(path).lower().endswith(".py"):
        return ""
    f = _find(path, list(roots))
    if not f:
        return ""
    try:
        src = open(f, encoding="utf-8").read()
    except Exception:
        return ""
    syn, und, unu = analyze(src)
    lines = []
    if syn:
        lines.append("ERROR DE SINTAXIS: " + "; ".join(syn))
    if und:
        lines.append("Nombres usados pero NO definidos: " + ", ".join(und[:8]))
    if unu:
        lines.append("Definidos pero NUNCA usados (posible funcion a medio terminar): " + ", ".join(unu[:8]))
    if not lines:
        return ""
    return "[REVISION AUTOMATICA tras editar " + os.path.basename(f) + "]\n" + "\n".join(lines)
