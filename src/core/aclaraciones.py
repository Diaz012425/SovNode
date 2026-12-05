"""Preguntas de aclaración por plantilla ($0, sin modelo) y detección del
archivo creado para el botón "probar ahora". Funciones puras, sin Qt.

Apagar todo: variable de entorno SOVNODE_ACLARACIONES=0
"""
from __future__ import annotations

import os
import re
from typing import Dict, List, Optional, Tuple

_RE_JUEGO = re.compile(r"\b(juego|game|3d|mario|zelda|minecraft|pacman|flappy|plataformas?|enemigos|laberinto|carreras?|nave|fps|pong|snake|tetris|poker|ajedrez|chess|plataformas?|platformer|rpg|shooter|arcade)\b", re.I)
_RE_HTML = re.compile(r"\b(html|p[aá]gina|navegador|web)\b", re.I)
_RE_SITIO = re.compile(r"\b(landing|portafolio|portfolio|tienda|blog|restaurante|cafeter[ií]a|empresa|negocio|e-?commerce|cat[aá]logo|sitio web|web ?site|website|coffee shop|curr[ií]culum)\b", re.I)
_RE_VISUAL = re.compile(r"\b(3d|three(?:\.?js)?|webgl|animaci[oó]n|animation|simulaci[oó]n|simulation|part[ií]culas|particles|canvas|reloj|cubo|sistema solar|f[ií]sicas?|physics|gelatina|jelly|shader|escena)\b", re.I)
_RE_WIDGET = re.compile(r"\b(calculadora|calculator|clima|weather|conversor|converter|cron[oó]metro|temporizador|timer|reloj despertador|gestor|organizador|to-?do|lista de tareas)\b", re.I)
_RE_UNJUGADOR = re.compile(r"\b(snake|serpiente|tetris|flappy|mario|pac-?man|plataformas?|platformer|laberinto|maze|salt\w+|obst[aá]culos|runner|puzzle|rompecabezas|buscaminas|minesweeper|memoria|ahorcado|hangman)\b", re.I)
_RE_JUEGO_SIN3D = re.compile(_RE_JUEGO.pattern.replace("|3d|", "|"), re.I)
_RE_MODELO = re.compile(r"\b(modelo|model|maqueta|render|realista|realistic|3d)\b", re.I)
_RE_JUEGO_REAL = re.compile(r"\b(juego|juegos|game|games|jugar|play|shooter|arcade|enemigos|nivel|niveles|puntos|score|videojuego|fps|rpg)\b", re.I)
_RE_3D = re.compile(r"\b3d\b", re.I)
_RE_WEB = re.compile(r"\b(p[aá]gina|animaci[oó]n|simulaci[oó]n|canvas|sitio web|web ?site|landing|portafolio|portfolio|html|tienda online|blog)\b", re.I)
_RE_APP = re.compile(r"\b(app|aplicaci[oó]n|programa|calculadora|editor|dashboard|panel de|tkinter|gestor|organizador|to-?do)\b", re.I)

# (id, titulo_es, titulo_en, patron "ya lo dijo", [(etiqueta_es, etiqueta_en, instruccion para el modelo)])
_Q = Tuple[str, str, str, str, List[Tuple[str, str, str]]]

_JUEGO: List[_Q] = [
    ("dim", "¿En 2D o en 3D?", "2D or 3D?", r"\b(2d|3d|tres dimensiones|dos dimensiones|pygame|ursina|three\.?js|consola|console|terminal)\b", [
        ("2D", "2D", "Hazlo en 2D con pygame."),
        ("3D", "3D", "Hazlo en 3D con Ursina."),
        ("Consola", "Console", "Hazlo de texto en la consola (sin ventana gráfica)."),
    ]),
    ("jug", "¿Cuántos jugadores?", "How many players?", r"\b(un jugador|dos jugadores|multijugador|2 jugadores|contra la (m[aá]quina|cpu|ia))\b", [
        ("Uno (contra la máquina)", "One (vs computer)", "Un jugador contra la máquina."),
        ("Dos (mismo teclado)", "Two (same keyboard)", "Dos jugadores en el mismo teclado."),
    ]),
    ("est", "¿Qué estilo visual?", "Visual style?", r"\b(retro|pixel|ne[oó]n|minimalista|caricatura|osc[uo]r[oa]s?|colorid[oa]s?)\b", [
        ("Retro pixel", "Retro pixel", "Estilo visual retro pixel."),
        ("Neón oscuro", "Dark neon", "Estilo visual neón sobre fondo oscuro."),
        ("Colorido", "Colorful", "Estilo visual colorido y alegre."),
        ("Minimalista", "Minimal", "Estilo visual minimalista y limpio."),
    ]),
    ("alc", "¿Qué tan completo?", "How complete?", r"\b(men[uú]|niveles|puntaje|r[eé]cord|sonidos?)\b", [
        ("Simple y pulido", "Simple and polished", "Mantenlo simple pero pulido y que funcione bien."),
        ("Con menú, puntaje y niveles", "Menu, score, levels", "Incluye menú de inicio, puntaje con récord y dificultad creciente."),
    ]),
]

_WEB: List[_Q] = [
    ("tipo", "¿Qué tipo de página?", "What kind of page?", r"\b(landing|portafolio|portfolio|tienda|blog|dashboard|restaurante|cafeter[ií]a|cv|curr[ií]culum|e-?commerce|cat[aá]logo|coffee shop)\b", [
        ("Landing de producto", "Product landing", "Es una landing page de un producto o servicio."),
        ("Portafolio personal", "Personal portfolio", "Es un portafolio personal."),
        ("Tienda / catálogo", "Store / catalog", "Es una tienda o catálogo de productos."),
        ("Blog / informativa", "Blog / info", "Es una página informativa tipo blog."),
    ]),
    ("est", "¿Qué estilo?", "Style?", r"\b(osc[uo]r[oa]s?|clar[oa]s?|minimalista|colorid[oa]s?|modern[oa]s?|elegante|dark|light|colorful|modern|minimal)\b", [
        ("Oscuro moderno", "Modern dark", "Diseño oscuro y moderno."),
        ("Claro y limpio", "Light and clean", "Diseño claro, limpio y minimalista."),
        ("Colorido", "Colorful", "Diseño colorido con gradientes."),
    ]),
    ("sec", "¿Cuántas secciones?", "How many sections?", r"\b(secciones|una sola p[aá]gina|sections|men[uú]|contacto|reservas|proyectos)\b", [
        ("Una página corta", "One short page", "Una sola página corta (hero, 2-3 secciones y contacto)."),
        ("Completa", "Full", "Página completa con navegación, varias secciones, testimonios y formulario de contacto."),
    ]),
]

_APP: List[_Q] = [
    ("ui", "¿Qué tipo de interfaz?", "Interface type?", r"\b(tkinter|pyqt|consola|terminal|ventana|p[aá]gina|web|html|navegador|browser)\b", [
        ("Ventana (Tkinter)", "Window (Tkinter)", "Interfaz de escritorio con Tkinter."),
        ("Consola", "Console", "Aplicación de consola (texto)."),
        ("Página web (HTML)", "Web page (HTML)", "Hazla como un único archivo HTML con CSS y JS."),
    ]),
    ("est", "¿Qué estilo?", "Style?", r"\b(osc[uo]r[oa]s?|clar[oa]s?|minimalista|modern[oa]s?|dark|light|minimal|modern)\b", [
        ("Oscuro moderno", "Modern dark", "Aspecto oscuro y moderno."),
        ("Claro y limpio", "Light and clean", "Aspecto claro y limpio."),
    ]),
    ("alc", "¿Qué tan completa?", "How complete?", r"\b(guardar|exportar|historial)\b", [
        ("Básica y que funcione", "Basic and working", "Funciones básicas, que todo funcione bien."),
        ("Con guardado y extras", "With saving and extras", "Incluye guardado de datos y funciones extra útiles."),
    ]),
]

_JUEGO_WEB: List[_Q] = [
    ("jug", "¿Cómo se juega?", "How is it played?", r"\b(contra la (m[aá]quina|cpu|ia)|por turnos|misma pantalla|un jugador)\b", [
        ("Contra la máquina", "Vs computer", "Un jugador contra la máquina, todo en el navegador."),
        ("Por turnos en la misma pantalla", "Hot-seat", "Dos o mas jugadores por turnos en la misma pantalla del navegador."),
    ]),
    ("est", "¿Qué estilo visual?", "Visual style?", r"\b(retro|pixel|ne[oó]n|minimalista|caricatura|oscuro|elegante)\b", [
        ("Neón oscuro", "Dark neon", "Estilo neón sobre fondo oscuro."),
        ("Casino elegante", "Elegant casino", "Estilo elegante de casino: fieltro verde, dorado y madera."),
        ("Colorido", "Colorful", "Estilo colorido y alegre."),
        ("Minimalista", "Minimal", "Estilo minimalista y limpio."),
    ]),
    ("alc", "¿Qué tan completo?", "How complete?", r"\b(men[uú]|niveles|puntaje|r[eé]cord|sonidos?|animaciones)\b", [
        ("Simple y pulido", "Simple and polished", "Mantenlo simple pero pulido y que funcione bien."),
        ("Con animaciones y sonido", "Animations and sound", "Incluye animaciones suaves, efectos de sonido sintetizados con WebAudio, puntaje y mejor jugada guardados."),
    ]),
]


_PLANTILLAS = {"juego": _JUEGO, "web": _WEB, "app": _APP}


def activo() -> bool:
    return os.environ.get("SOVNODE_ACLARACIONES", "1") != "0"


def tipo_pedido(texto: str, archivos_existentes: Optional[List[str]] = None) -> Optional[str]:
    """'juego' | 'web' | 'app' si es un pedido grande de crear algo; si no, None."""
    if not activo() or not texto:
        return None
    # un pedido largo ya viene detallado: preguntar "que tipo de pagina?" solo estorba
    if len(texto) > int(os.environ.get("SOVNODE_ACLAR_MAXCHARS", "600")):
        return None
    try:
        import project_lane as PL
        # puerta propia: un pedido corto y vago ("crea un conversor", "hazme un pong") tambien merece preguntas,
        # aunque no entre al carril de proyecto (29-nov)
        if not PL.es_pedido_grande(texto, archivos_existentes or []):
            _t = PL.normalizar(texto)
            if not (PL._CREAR_RE.search(_t) or PL._CREAR_RE.search(texto)):
                return None
            if archivos_existentes:
                return None
            if not (_RE_JUEGO_SIN3D.search(_t) or _RE_UNJUGADOR.search(_t) or _RE_WIDGET.search(_t)
                    or _RE_APP.search(_t) or _RE_WEB.search(_t) or _RE_SITIO.search(_t)
                    or re.search(r"\b(pong|weather)\b", _t)):
                return None
    except Exception:
        return None
    try:
        _n = PL.normalizar(texto)
    except Exception:
        _n = texto
    # un pedido muy detallado ya dice lo que quiere: preguntar estorba
    if len(texto.split()) > int(os.environ.get("SOVNODE_ACLAR_MAXWORDS", "28")):
        return None
    ver = lambda rx: bool(rx.search(_n) or rx.search(texto))
    # un MODELO / render 3D de un objeto (nave, tanque, auto...) no es un juego aunque la palabra se parezca (29-nov)
    if ver(_RE_MODELO) and not ver(_RE_JUEGO_REAL):
        return None
    if ver(_RE_JUEGO_SIN3D):
        return "juego"
    # "3d" solo NO hace un juego, y una pagina visual (3d, animacion, simulacion, reloj...) no tiene "tipo de pagina": ninguna tarjeta (29-nov)
    if ver(_RE_VISUAL) and not ver(_RE_SITIO):
        return None
    if ver(_RE_SITIO):
        return "web"
    if ver(_RE_WIDGET) or ver(_RE_APP):
        return "app"
    if ver(_RE_WEB):
        return "web"
    return None


def preguntas(tipo: str, texto: str, lang: str = "Español") -> List[Dict]:
    """Preguntas de la plantilla, sin las que el usuario ya contestó en su texto."""
    en = lang == "English"
    out: List[Dict] = []
    plantilla = _JUEGO_WEB if (tipo == "juego" and _RE_HTML.search(texto or "")) else _PLANTILLAS.get(tipo, [])
    for qid, tes, ten, ya, ops in plantilla:
        if re.search(ya, texto or "", re.I):
            continue
        if qid == "jug" and _RE_UNJUGADOR.search(texto or ""):   # snake, tetris, mario... son de un jugador
            continue
        out.append({
            "id": qid,
            "titulo": ten if en else tes,
            "opciones": [(oen if en else oes, ins) for oes, oen, ins in ops],
        })
    out.append({
        "id": "probar",
        "titulo": "Do you want me to run it for you when it's ready?" if en else "¿Quieres que lo ejecute para que lo pruebes cuando esté listo?",
        "opciones": [
            ("Yes, run it when ready" if en else "Sí, ejecútalo al terminar", "§PROBAR_SI"),
            ("No, just create it" if en else "No, solo créalo", "§PROBAR_NO"),
        ],
    })
    return out


def componer(respuestas: List[str]) -> str:
    """Texto extra para el modelo a partir de las instrucciones elegidas."""
    ins = [r.strip() for r in respuestas if r and r.strip() and not r.startswith("§")]
    if not ins:
        return ""
    return "Preferencias del usuario (aclaradas antes de crear): " + " ".join(ins)


def resumen(etiquetas: List[str]) -> str:
    e = [x for x in etiquetas if x]
    return " · ".join(e)


# ---------- archivo creado ("probar ahora") ----------
_IGNORAR = re.compile(r"(_ayudas\.py$|^runtime_|^test_|\.bak|^__)", re.I)


def instantanea(root: str, profundidad: int = 2) -> Dict[str, float]:
    snap: Dict[str, float] = {}
    root = str(root) if root else ""
    if not root or not os.path.isdir(root):
        return snap
    base = root.rstrip(os.sep).count(os.sep)
    for d, dirs, files in os.walk(root):
        if d.count(os.sep) - base >= profundidad:
            dirs[:] = []
        dirs[:] = [x for x in dirs if not x.startswith((".", "__", "node_modules"))]
        for f in files:
            if f.lower().endswith((".py", ".html", ".htm")) and not _IGNORAR.search(f):
                p = os.path.join(d, f)
                try:
                    snap[p] = os.path.getmtime(p)
                except OSError:
                    pass
    return snap


def buscar_creado(root: str, antes: Dict[str, float]) -> Optional[str]:
    """Archivo nuevo o modificado desde `antes` que se pueda lanzar; el más probable primero."""
    ahora = instantanea(root)
    nuevos = [p for p, m in ahora.items() if p not in antes or m > antes[p] + 0.001]
    if not nuevos:
        return None

    def puntos(p: str) -> float:
        s = 0.0
        try:
            txt = open(p, encoding="utf-8", errors="ignore").read(200000)
        except OSError:
            return -1
        if p.lower().endswith(".py"):
            if re.search(r"__main__|\.run\(\)|mainloop\(|pygame\.init|Ursina\(", txt):
                s += 5
        else:
            s += 3
        if os.path.basename(p).lower() in ("main.py", "juego.py", "game.py", "app.py", "index.html"):
            s += 1
        return s + ahora[p] / 1e12

    nuevos.sort(key=puntos, reverse=True)
    best = nuevos[0]
    return best if puntos(best) >= 3 else None


def motor(path: str) -> str:
    """'pygame' | 'ursina' | 'tk' | 'html' | 'otro' | 'consola'"""
    if path.lower().endswith((".html", ".htm")):
        return "html"
    try:
        t = open(path, encoding="utf-8", errors="ignore").read(200000)
    except OSError:
        return "otro"
    if re.search(r"\bfrom ursina\b|\bimport ursina\b", t):
        return "ursina"
    if re.search(r"\bimport pygame\b|\bfrom pygame\b", t):
        return "pygame"
    if re.search(r"\btkinter\b", t):
        return "tk"
    return "consola"


# ---------- DECIDE EL MODELO (29-nov): en vez de reglas de palabras, una llamada minima que decide si preguntar ----------
SISTEMA_DECIDIR = (
    "Decides si un asistente de programacion debe hacerle UNA tarjeta de preguntas al usuario antes de crear lo que pide. "
    "Responde SOLO un JSON, sin texto extra.\n"
    "PREGUNTA solo si: el pedido es crear algo desde cero Y falta un dato que cambia MUCHO el resultado y NO se puede asumir bien "
    "(ej. juego: de cuantos jugadores / contra quien; app: ventana o consola o web). Un detalle que se arregla despues con un mensaje NO justifica preguntar.\n"
    "NO preguntes (preguntar=false) si: es un modelo, render, escena o pagina VISUAL 3D de un objeto (tanque, nave, animal, auto, casa...); "
    "es una animacion o simulacion; es editar/arreglar/explicar/traducir algo existente; es una pregunta o charla; el pedido ya es detallado; "
    "o puedes elegir un valor razonable por tu cuenta. Una 'nave', 'tanque' o 'auto' en un modelo 3D NO es un juego salvo que diga juego/jugar.\n"
    "Si preguntas: maximo 2 preguntas, cada una con 2 o 3 opciones, en el idioma del usuario. SE BREVE: titulo de maximo 6 palabras, texto de opcion de maximo 3 palabras, instruccion de maximo 12 palabras. "
    "Formato: {\"preguntar\": true, \"preguntas\": [{\"id\": \"x\", \"titulo\": \"...\", \"opciones\": [{\"texto\": \"...\", \"instruccion\": \"frase para el asistente\"}]}]} "
    "o {\"preguntar\": false}."
)


def _parsear_decision(raw: str, lang: str = "Español") -> Optional[List[Dict]]:
    """JSON del modelo -> mismas tarjetas que usa la interfaz. [] = no preguntar; None = respuesta inservible (usar las reglas)."""
    import json
    t = (raw or "").strip()
    if t.startswith("```"):
        t = re.sub(r"^```[a-z]*\s*|\s*```$", "", t, flags=re.I).strip()
    i, j = t.find("{"), t.rfind("}")
    if i < 0 or j <= i:
        return None
    try:
        d = json.loads(t[i:j + 1])
    except Exception:
        return None
    if not isinstance(d, dict) or "preguntar" not in d:
        return None
    if not d.get("preguntar"):
        return []
    out: List[Dict] = []
    for q in (d.get("preguntas") or [])[:2]:
        try:
            ops = [(str(o["texto"])[:60], str(o.get("instruccion") or o["texto"])[:200]) for o in (q.get("opciones") or [])[:3]]
            if len(ops) >= 2 and q.get("titulo"):
                out.append({"id": str(q.get("id") or "q")[:12], "titulo": str(q["titulo"])[:80], "opciones": ops})
        except Exception:
            continue
    return out if out else []


def decidir(texto: str, llamar, lang: str = "Español") -> Optional[List[Dict]]:
    """llamar(sistema, usuario) -> texto del modelo (barato, ~150 tokens de salida). Devuelve las tarjetas ([] = no preguntar) o
    None si el modelo falla o contesta mal (quien llama cae a las reglas de palabras: nunca se queda sin respuesta)."""
    if not activo() or not (texto or "").strip():
        return []
    # filtro gratis: pedidos largos o claramente 3D/visual sin la palabra juego nunca preguntan: no hace falta ni llamar
    if len(texto) > int(os.environ.get("SOVNODE_ACLAR_MAXCHARS", "600")) or len(texto.split()) > int(os.environ.get("SOVNODE_ACLAR_MAXWORDS", "28")):
        return []
    try:
        raw = llamar(SISTEMA_DECIDIR, "Idioma de la interfaz: %s\nPedido del usuario: %s" % (lang, texto.strip()[:600]))
    except Exception:
        return None
    return _parsear_decision(str(raw or ""), lang)


def modelo_activo() -> bool:
    """El modelo decide si preguntar (apagar con SOVNODE_ACLAR_MODELO=0: vuelven las reglas de palabras)."""
    return activo() and os.environ.get("SOVNODE_ACLAR_MODELO", "1") != "0"


def vale_llamar(texto: str) -> bool:
    """Filtro gratis antes de gastar una llamada: tiene que ser un pedido de crear y no ser largo/detallado."""
    t = (texto or "").strip()
    if not t or len(t) > int(os.environ.get("SOVNODE_ACLAR_MAXCHARS", "600")) or len(t.split()) > int(os.environ.get("SOVNODE_ACLAR_MAXWORDS", "28")):
        return False
    try:
        import project_lane as PL
        return bool(PL._CREAR_RE.search(PL.normalizar(t)) or PL._CREAR_RE.search(t))
    except Exception:
        return False


def llamar_anthropic(clave: str, modelo: str, timeout: float = 12.0):
    """Devuelve llamar(sistema, usuario) -> texto, con una peticion HTTPS minima a la API de Anthropic (la clave no se imprime ni se guarda)."""
    import json
    import urllib.request

    def _f(sistema: str, usuario: str) -> str:
        body = json.dumps({"model": modelo, "max_tokens": 800, "system": sistema,
                           "messages": [{"role": "user", "content": usuario}]}).encode()
        req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=body, headers={
            "x-api-key": clave, "anthropic-version": "2023-06-01", "content-type": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            d = json.loads(r.read())
        return "".join(b.get("text", "") for b in d.get("content", []))
    return _f
