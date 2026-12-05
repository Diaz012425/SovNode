# -*- coding: utf-8 -*-
"""kit_dinamico.py -- El kit web de SovNode, a medida de cada pagina (4-dic-2026).

Antes, toda pagina que usara UNA clase sn- recibia el kit COMPLETO (~70 KB de CSS + ~77 KB de JS): menus, carrito, planetas 3D,
temas... aunque fuera un juego en canvas. Ahora se mete solo lo que la pagina usa:
  - CSS: cada regla del kit se queda solo si TODAS las clases sn-* y atributos data-sn-* de su selector aparecen en la pagina
    (o las agrega el JS del kit que si se queda). Las reglas base (body, h1...) se quedan. Los temas [data-sn-tema="x"] solo el elegido.
    @keyframes solo si alguna regla que quedo los usa.
  - JS: cada funcion del kit (menu, carrito, planetas...) se queda solo si la pagina tiene algo de lo que ella busca. init() llama
    solo a esas. Si no queda ninguna y la pagina no usa SN/snExp, el JS no se mete.
Si algo no cuadra (llaves desparejas, formato inesperado), devuelve el kit completo: nunca rompe una pagina. SOVNODE_KIT_DINAMICO=0
vuelve al kit completo siempre. "Todas las direcciones": al editar, el kit se quita y se vuelve a calcular con la pagina nueva."""
from __future__ import annotations

import os
import re
from typing import Dict, List, Set, Tuple

_TOK_CLASE = re.compile(r"\bsn-[a-z0-9][a-z0-9_-]*")
_TOK_ATTR = re.compile(r"\bdata-sn-[a-z0-9][a-z0-9_-]*")
_ATTR_SEL = re.compile(r"\[\s*(data-sn-[a-z0-9_-]+)\s*(?:([~|^$*]?=)\s*[\"']?([^\"'\]]*)[\"']?)?\s*\]", re.I)
_CLASE_SEL = re.compile(r"\.(sn-[a-z0-9_-]+)", re.I)


def activo() -> bool:
    return os.environ.get("SOVNODE_KIT_DINAMICO", "1") != "0"


# --------------------------------------------------------------------------------------------- lo que usa la pagina
class Uso:
    def __init__(self, texto: str):
        t = texto or ""
        self.texto = t
        self.clases: Set[str] = self.clases_reales(t)          # sn-x como clase (no el pedazo de data-sn-x)
        self.attrs: Set[str] = set(_TOK_ATTR.findall(t))

    @staticmethod
    def clases_reales(t: str) -> Set[str]:
        """sn-x que aparecen como clase (no solo dentro de data-sn-x)."""
        return set(m.group(1) for m in re.finditer(r"(?<![\w-])(sn-[a-z0-9][a-z0-9_-]*)", t))

    def suma(self, otro_texto: str) -> None:
        self.clases |= set(re.findall(r"(?<![\w-])(sn-[a-z0-9][a-z0-9_-]*)", otro_texto))
        self.attrs |= set(_TOK_ATTR.findall(otro_texto))
        self.texto += "\n" + otro_texto


# --------------------------------------------------------------------------------------------- JS
def _bloques_js(js: str):
    """(cabeza, [(nombre, texto)], linea_init, pie) o None si el archivo no tiene la forma esperada."""
    lineas = js.split("\n")
    ini = next((i for i, l in enumerate(lineas) if re.match(r"^  (?:function |const [A-Za-z_]\w* = )", l)), None)
    i_init = next((i for i, l in enumerate(lineas) if l.startswith("  function init()")), None)
    if ini is None or i_init is None or i_init < ini:
        return None
    bloques, actual, nombre = [], [], None
    for l in lineas[ini:i_init]:
        m = re.match(r"^  (?:async )?function ([A-Za-z_]\w*)\s*\(|^  const ([A-Za-z_]\w*) = ", l)
        if m:
            if nombre is not None:
                bloques.append((nombre, "\n".join(actual)))
            nombre, actual = (m.group(1) or m.group(2)), [l]
        else:
            actual.append(l)
    if nombre is not None:
        bloques.append((nombre, "\n".join(actual)))
    return "\n".join(lineas[:ini]), bloques, lineas[i_init], "\n".join(lineas[i_init + 1:])


def _sin_textos(s: str) -> str:
    """Quita strings y comentarios (para contar llaves sin que una '{' dentro de un texto engañe)."""
    s = re.sub(r"/\*.*?\*/", "", s, flags=re.S)
    s = re.sub(r"//[^\n]*", "", s)
    s = re.sub(r"`(?:\\.|[^`\\])*`", "``", s, flags=re.S)
    s = re.sub(r"'(?:\\.|[^'\\\n])*'", "''", s)
    s = re.sub(r'"(?:\\.|[^"\\\n])*"', '""', s)
    return s


def _parejo(s: str) -> bool:
    t = _sin_textos(s)
    return t.count("{") == t.count("}")   # solo llaves: los parentesis dentro de expresiones regulares (/^(a|b)/) confunden la cuenta


def js_a_medida(js: str, uso: Uso) -> Tuple[str, List[str]]:
    """(js recortado, funciones que se quedaron). Si no puede recortar con seguridad devuelve (js, ['*'])."""
    partes = _bloques_js(js)
    if not partes:
        return js, ["*"]
    cabeza, bloques, linea_init, pie = partes
    nombres = [n for n, _ in bloques]
    cuerpo = dict(bloques)
    if not all(_parejo(t) for _, t in bloques):
        return js, ["*"]
    llamadas = re.findall(r"\b([A-Za-z_]\w*)\(\)", linea_init)
    llamadas = [c for c in llamadas if c in cuerpo and c != "init"]

    codigo = {n: _sin_textos(t) for n, t in bloques}   # sin strings ni comentarios: '.sn-particulas' no es llamar a particulas()

    def deps(n, vistos=None):
        vistos = vistos if vistos is not None else set()
        if n in vistos:
            return vistos
        vistos.add(n)
        for o in nombres:
            if o != n and o not in vistos and re.search(r"(?<![\w.$-])" + re.escape(o) + r"(?![\w-])", codigo[n]):
                deps(o, vistos)
        return vistos

    exportados = set(re.findall(r"return\s*\{([^}]*)\}", pie)[0].replace(" ", "").split(",")) if re.search(r"return\s*\{", pie) else set()
    quedan_feat = []
    for f in llamadas:
        texto = cuerpo[f]   # lo que busca ESTA funcion (no sus ayudantes: esos usan atributos de otras partes)
        # que BUSCA la funcion: el kit se activa por atributos data-sn-*; si no usa ninguno, las clases que consulta con $/$$/querySelector
        tokens = set(_TOK_ATTR.findall(texto))
        if True:   # tambien las clases que consulta: una funcion puede buscar data-sn-x Y .sn-y (estructura: .sn-cinta)
            consultas = " ".join(re.findall(r"(?:\$\$?|querySelector(?:All)?|closest|matches)\(\s*(['\"`])(.*?)\1", texto) and
                                 [m[1] for m in re.findall(r"(?:\$\$?|querySelector(?:All)?|closest|matches)\(\s*(['\"`])(.*?)\1", texto)])
            tokens |= set(re.findall(r"\.(sn-[a-z0-9][a-z0-9_-]*)", consultas))
        if not tokens:          # no sabemos que busca: se queda (seguro)
            quedan_feat.append(f)
        elif any((t in uso.attrs) if t.startswith("data-sn-") else (t in uso.clases) for t in tokens):
            quedan_feat.append(f)
    necesarios = set()
    for f in quedan_feat + [e for e in exportados if e in cuerpo]:
        necesarios |= deps(f)
    # constantes chicas (const X = ...) que usan las funciones que quedan
    for n in nombres:
        if n not in necesarios and cuerpo[n].lstrip().startswith("const ") and any(re.search(r"(?<![\w.$-])" + re.escape(n) + r"(?![\w-])", codigo[k]) for k in necesarios):
            necesarios |= deps(n)
    if not quedan_feat and not re.search(r"\b(SN|snExp)\b", uso.texto):
        return "", []
    nueva_init = "  function init() { " + " ".join(
        ("try { %s(); } catch (e) { /* nunca romper la pagina */ }" % f) if f == "contraste" else "%s();" % f for f in quedan_feat) + " }"
    if "try { contraste(); }" not in linea_init:
        nueva_init = nueva_init.replace("try { contraste(); } catch (e) { /* nunca romper la pagina */ }", "contraste();")
    salida = "\n".join([cabeza] + [t for n, t in bloques if n in necesarios] + [nueva_init, pie])
    if not _parejo(salida):
        return js, ["*"]
    return salida, quedan_feat


# --------------------------------------------------------------------------------------------- CSS
def _reglas(css: str) -> List[Tuple[str, str]]:
    """Reglas de primer nivel: [(prelude, cuerpo)] o [('', comentario)]. Respeta llaves anidadas (@media)."""
    out, i, n = [], 0, len(css)
    while i < n:
        if css.startswith("/*", i):
            j = css.find("*/", i + 2)
            j = n if j < 0 else j + 2
            out.append(("", css[i:j]))
            i = j
            continue
        if css[i].isspace():
            i += 1
            continue
        a = css.find("{", i)
        if a < 0:
            break
        prof, j = 1, a + 1
        while j < n and prof:
            if css[j] == "{":
                prof += 1
            elif css[j] == "}":
                prof -= 1
            elif css[j] in "\"'":
                q = css[j]
                j += 1
                while j < n and css[j] != q:
                    j += 2 if css[j] == "\\" else 1
            j += 1
        out.append((css[i:a].strip(), css[a + 1:j - 1]))
        i = j
    return out


def _partir_selectores(pre: str) -> List[str]:
    out, prof, cur = [], 0, ""
    for ch in pre:
        if ch in "([":
            prof += 1
        elif ch in ")]":
            prof -= 1
        if ch == "," and prof == 0:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    out.append(cur)
    return [s.strip() for s in out if s.strip()]


def _grupo(sel: str, ini: int) -> int:
    """Posicion del ')' que cierra el '(' en sel[ini]."""
    prof = 0
    for k in range(ini, len(sel)):
        if sel[k] == "(":
            prof += 1
        elif sel[k] == ")":
            prof -= 1
            if prof == 0:
                return k
    return -1


def _selector_vale(sel: str, uso: Uso, prof: int = 0) -> bool:
    """¿Puede este selector encontrar algo en la pagina? :where(a,b)/:is(a,b) valen si vale ALGUNA opcion;
    lo de dentro de :not(...) no se exige (".sn-card:not(.sn-card-color)" no necesita sn-card-color)."""
    if prof > 6:
        return True
    m = re.search(r":(?:where|is|not|has)\(", sel)
    if m:
        cierre = _grupo(sel, m.end() - 1)
        if cierre < 0:
            return True
        dentro, antes, despues = sel[m.end():cierre], sel[:m.start()], sel[cierre + 1:]
        if m.group(0).startswith(":not"):
            return _selector_vale(antes + despues, uso, prof + 1)
        if m.group(0).startswith(":has"):
            return _selector_vale(antes + despues, uso, prof + 1) and any(_selector_vale(o, uso, prof + 1) for o in _partir_selectores(dentro))
        return any(_selector_vale(antes + " " + o + " " + despues if antes.strip() and not antes.endswith((" ", ">", "+", "~")) else antes + o + despues, uso, prof + 1)
                   for o in _partir_selectores(dentro))
    return _selector_simple_vale(sel, uso)


def _selector_simple_vale(sel: str, uso: Uso) -> bool:
    for m in _ATTR_SEL.finditer(sel):
        attr, op, val = m.group(1).lower(), m.group(2), m.group(3)
        if attr not in uso.attrs:
            return False
        if op == "=" and val and not re.search(re.escape(attr) + r"""\s*=\s*["']?""" + re.escape(val) + r"""\b""", uso.texto) \
                and not re.search(r"""["']""" + re.escape(val) + r"""["']""", uso.texto):
            return False
    for c in _CLASE_SEL.findall(sel):
        if c.lower() not in uso.clases:
            return False
    return True


def css_a_medida(css: str, uso: Uso) -> str:
    reglas = _reglas(css)
    if not reglas:
        return css
    guardados, frames = [], {}

    def recortar(lista, nivel=0):
        out = []
        for pre, cuerpo in lista:
            if not pre:                                   # comentario: solo el primero (lleva la marca SNKIT v1)
                if nivel == 0 and not guardados and not out and "SNKIT" in cuerpo:
                    out.append(cuerpo)
                continue
            if pre.startswith("@keyframes") or pre.startswith("@-webkit-keyframes"):
                frames[pre.split()[-1]] = "%s{%s}" % (pre, cuerpo)
                continue
            if pre.startswith(("@media", "@supports", "@container", "@layer")):
                dentro = recortar(_reglas(cuerpo), nivel + 1)
                if dentro:
                    out.append("%s{%s}" % (pre, "\n".join(dentro)))
                continue
            if pre.startswith("@"):                       # @font-face, @property...: se quedan
                out.append("%s{%s}" % (pre, cuerpo))
                continue
            sels = [s for s in _partir_selectores(pre) if _selector_vale(s, uso)]
            if sels:
                out.append("%s{%s}" % (",".join(sels), cuerpo))
        return out

    cuerpo_final = recortar(reglas)
    texto = "\n".join(cuerpo_final)
    usados = [f for n, f in frames.items() if re.search(r"(?<![\w-])" + re.escape(n) + r"(?![\w-])", texto + uso.texto)]
    return "\n".join(cuerpo_final + usados)


# --------------------------------------------------------------------------------------------- todo junto
def kit_a_medida(pagina: str, css: str, js: str) -> Tuple[str, str, Dict]:
    """(css, js, info). `pagina` = el html SIN el kit (lo que escribio el modelo)."""
    if not activo():
        return css, js, {"dinamico": False}
    try:
        uso = Uso(pagina)
        js2, feats = js_a_medida(js, uso)
        if js2 and feats != ["*"]:
            # lo que el JS que se queda agrega al DOM (clases de estado, paneles) tambien cuenta para el CSS
            uso.suma(js2)
        elif feats == ["*"]:
            uso.suma(js)
        css2 = css_a_medida(css, uso)
        if "SNKIT v1" not in css2:
            css2 = "/* SNKIT v1 (a medida) */\n" + css2
        return css2, js2, {"dinamico": True, "funciones": feats, "css": (len(css), len(css2)), "js": (len(js), len(js2))}
    except Exception as e:   # nunca romper: kit completo
        return css, js, {"dinamico": False, "error": repr(e)}
