"""Vista del codigo en el chat (11-dic-2026). Logica pura + un resaltador de sintaxis; CodeBlockWidget (sovnode_qt.py) la usa.

- plegar_kit(code):      el bloque <style id="sn-kit">...</style> se muestra como UNA linea; copiar/guardar usan el codigo completo
- recortar(texto, n):    primeras n lineas + cuantas quedan ocultas (boton "Mostrar todo")
- es_pagina_web / titulo_pagina: para la tarjeta de archivo
- extension_para(lang):  html -> .html (antes se proponia .txt)
- ResaltadorPygments:    colores de sintaxis; tokeniza el documento entero UNA vez (CSS/JS dentro de HTML salen bien)
Nunca lanza hacia la ventana: ante cualquier fallo, el codigo se ve como antes (texto plano).
"""
import bisect
import os
import re
import tempfile

LINEAS_PLEGADO = 40      # a partir de cuantas lineas se pliega
LINEAS_VISIBLES = 24     # cuantas se ven plegado

_KIT_RE = re.compile(r"(<style\b[^>]*\bid\s*=\s*[\"']sn-kit[\"'][^>]*>)(.*?)(</style>)", re.S | re.I)
_TITULO_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.S | re.I)


def plegar_kit(code):
    """(texto_para_mostrar, lineas_ocultas). Solo cambia la VISTA."""
    try:
        m = _KIT_RE.search(code or "")
        if not m:
            return code, 0
        n = m.group(2).strip("\n").count("\n") + 1
        linea = "%s/* kit de SovNode: %d lineas ocultas (Copiar y Guardar incluyen todo) */%s" % (m.group(1), n, m.group(3))
        return code[:m.start()] + linea + code[m.end():], n
    except Exception:
        return code, 0


def recortar(texto, n=LINEAS_VISIBLES, umbral=LINEAS_PLEGADO):
    """(texto_visible, lineas_ocultas). Si el texto no pasa del umbral, no se recorta."""
    lineas = (texto or "").split("\n")
    if len(lineas) <= umbral:
        return texto, 0
    return "\n".join(lineas[:n]), len(lineas) - n


def es_pagina_web(code, language=""):
    l = (language or "").lower()
    if l in ("html", "htm"):
        return True
    head = (code or "").lstrip()[:400].lower()
    return head.startswith("<!doctype html") or head.startswith("<html")


def titulo_pagina(code):
    m = _TITULO_RE.search(code or "")
    t = re.sub(r"\s+", " ", m.group(1)).strip() if m else ""
    return t[:80]


_EXT = {"python": "py", "py": "py", "json": "json", "markdown": "md", "md": "md", "csv": "csv", "html": "html", "htm": "html",
        "css": "css", "javascript": "js", "js": "js", "typescript": "ts", "ts": "ts", "jsx": "jsx", "tsx": "tsx", "sql": "sql",
        "bash": "sh", "sh": "sh", "shell": "sh", "powershell": "ps1", "ps1": "ps1", "yaml": "yml", "yml": "yml", "xml": "xml",
        "c": "c", "cpp": "cpp", "c++": "cpp", "java": "java", "go": "go", "rust": "rs", "lua": "lua", "gml": "gml", "toml": "toml"}


def extension_para(language, code=""):
    e = _EXT.get((language or "").lower().strip())
    if e:
        return e
    return "html" if es_pagina_web(code) else "txt"


def guardar_temporal_html(code):
    """Escribe la pagina en la carpeta temporal del sistema y devuelve la ruta (para abrirla en el navegador)."""
    carpeta = os.path.join(tempfile.gettempdir(), "sovnode_vistas")
    os.makedirs(carpeta, exist_ok=True)
    fd, ruta = tempfile.mkstemp(prefix="pagina_", suffix=".html", dir=carpeta)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(code or "")
    return ruta


# ------------------------------------------------------------------ colores
_OSCURO = {"kw": "#C792EA", "str": "#C3E88D", "num": "#F78C6C", "com": "#7F8C98", "fn": "#82AAFF", "cls": "#FFCB6B",
           "tag": "#F07178", "attr": "#FFCB6B", "op": "#89DDFF", "bi": "#82AAFF", "prop": "#B2CCD6"}
_CLARO = {"kw": "#8E44AD", "str": "#2E7D32", "num": "#C0392B", "com": "#7A8590", "fn": "#1F5FBF", "cls": "#B7791F",
          "tag": "#C0392B", "attr": "#B7791F", "op": "#0E7C86", "bi": "#1F5FBF", "prop": "#37474F"}


def _clave_token(tt):
    """Tipo de token de Pygments -> clave de color (o None = color normal)."""
    from pygments import token as T
    if tt in T.Comment:
        return "com"
    if tt in T.Literal.String:
        return "str"
    if tt in T.Literal.Number:
        return "num"
    if tt in T.Name.Tag:
        return "tag"
    if tt in T.Name.Attribute:
        return "attr"
    if tt in T.Keyword:
        return "kw"
    if tt in T.Name.Function:
        return "fn"
    if tt in T.Name.Class or tt in T.Name.Namespace:
        return "cls"
    if tt in T.Name.Builtin:
        return "bi"
    if tt in T.Name.Property or tt in T.Name.Variable:
        return "prop"
    if tt in T.Operator or tt in T.Punctuation:
        return "op"
    return None


def lexer_para(language, code=""):
    from pygments.lexers import get_lexer_by_name, guess_lexer
    from pygments.util import ClassNotFound
    l = (language or "").lower().strip()
    alias = {"py": "python", "js": "javascript", "ts": "typescript", "htm": "html", "sh": "bash", "shell": "bash", "c++": "cpp", "yml": "yaml"}
    l = alias.get(l, l)
    if l and l not in ("text", "txt", "plain"):
        try:
            return get_lexer_by_name(l, stripnl=False, ensurenl=False)
        except ClassNotFound:
            pass
    if es_pagina_web(code):
        return get_lexer_by_name("html", stripnl=False, ensurenl=False)
    if l in ("text", "txt", "plain"):
        return None
    try:
        lx = guess_lexer(code or "")
        return None if lx.name.lower() in ("text only", "text") else lx
    except Exception:
        return None


def tramos_color(code, language="", oscuro=True, tope=400_000):
    """Lista ordenada de (inicio, largo, color) sobre el texto completo. [] si no hay lexer o el texto es enorme."""
    if not code or len(code) > tope:
        return []
    lx = lexer_para(language, code)
    if lx is None:
        return []
    pal = _OSCURO if oscuro else _CLARO
    out, pos = [], 0
    for tt, val in lx.get_tokens(code):
        k = _clave_token(tt)
        if k and val:
            out.append((pos, len(val), pal[k]))
        pos += len(val)
    return out


try:
    from PyQt6.QtGui import QColor, QSyntaxHighlighter, QTextCharFormat, QFont

    class ResaltadorPygments(QSyntaxHighlighter):
        """Colorea por posiciones calculadas una vez sobre el texto entero (asi el CSS/JS dentro del HTML tambien se colorea)."""

        def __init__(self, documento, language="", oscuro=True):
            super().__init__(documento)
            self._lang, self._oscuro = language, oscuro
            self._inicios, self._tramos, self._fmt = [], [], {}
            self.preparar(documento.toPlainText())

        def preparar(self, texto):
            try:
                self._tramos = tramos_color(texto, self._lang, self._oscuro)
            except Exception:
                self._tramos = []
            self._inicios = [t[0] for t in self._tramos]

        def _formato(self, color):
            f = self._fmt.get(color)
            if f is None:
                f = QTextCharFormat(); f.setForeground(QColor(color))
                if color in (_OSCURO["kw"], _CLARO["kw"]):
                    f.setFontWeight(QFont.Weight.DemiBold)
                self._fmt[color] = f
            return f

        def highlightBlock(self, text):
            if not self._tramos:
                return
            ini = self.currentBlock().position()
            fin = ini + len(text)
            i = max(0, bisect.bisect_right(self._inicios, ini) - 1)
            while i < len(self._tramos):
                s, n, color = self._tramos[i]
                if s >= fin:
                    break
                a, b = max(s, ini), min(s + n, fin)
                if b > a:
                    self.setFormat(a - ini, b - a, self._formato(color))
                i += 1
except Exception:   # sin PyQt6 (pruebas de la logica pura)
    ResaltadorPygments = None
