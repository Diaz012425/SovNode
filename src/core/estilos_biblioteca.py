# -*- coding: utf-8 -*-
"""
estilos_biblioteca.py -- Biblioteca de ESTILOS VISUALES para las paginas de SovNode (3-dic-2026).

5-dic-2026: la biblioteca ahora sale de los 50 temas de HALLMARK (github.com/Nutlope/hallmark, MIT; ver hallmark_temas.py), no de
awesome-design-md (esas paletas copiaban marcas reales y el estilos.json nunca se llego a generar). Cada tema trae palabras clave
(ingles + español): elegir() toma el tema que mejor encaja con el pedido ("una API" -> Cobalt, "una cafeteria" -> Vellum).

Idea: el kit web de SovNode ya se pinta con variables CSS (--marca, --acento, --fondo, --texto, --suave, --borde, --tarjeta, --radio,
--fuente-titulo...) y trae 12 temas. Esta biblioteca agrega MUCHOS mas, convirtiendo archivos DESIGN.md (VoltAgent/awesome-design-md, licencia MIT)
a esas mismas variables. PYTHON aplica el estilo (un bloque <style id="sn-estilo"> con :root{...} al final del <head>), asi que no depende de que
el modelo obedezca una guia de 2.000 caracteres: el modelo solo disena la estructura y el texto con las variables del kit.

  - La conversion se hace UNA vez con generar_estilos.py -> src/core/estilos/estilos.json (se guarda dentro de la app, funciona sin internet).
  - Los ids son neutrales (est-001...): al usuario y al modelo nunca se les dice "como <marca>". El origen queda solo en el JSON (atribucion).
  - Contraste: cada estilo se corrige con WCAG (texto/fondo >= 4.5, titulos >= 3, botones >= 4.5); lo que se corrigio queda anotado.
  - Se usa en una pagina si <html data-sn-estilo="est-0xx">. Apagado por defecto: SOVNODE_ESTILOS=1 lo enciende (SOVNODE_ESTILOS_PROB = fraccion de
    paginas que lo usan, 0.6 por defecto; el resto usa los temas del kit, que ya estan medidos).
"""
import os, re, json, random
from typing import Dict, List, Optional, Tuple

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "estilos")
ARCHIVO = os.path.join(DIR, "estilos.json")

PENDIENTE: Optional[str] = None      # estilo sorteado para la pagina que se esta generando (por si el modelo olvida el atributo)
_RECIENTES: List[str] = []           # ultimos usados: para no repetir
_CACHE: Dict = {}


# ---------------------------------------------------------------- color
def hex_norm(h) -> Optional[str]:
    h = str(h or "").strip().lower()
    m = re.fullmatch(r"#([0-9a-f]{3,8})", h)
    if not m:
        return None
    d = m.group(1)
    if len(d) in (3, 4):
        d = "".join(c * 2 for c in d[:3])
    elif len(d) in (6, 8):
        d = d[:6]
    else:
        return None
    return "#" + d


def _rgb(h: str) -> Tuple[int, int, int]:
    return int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16)


def luminancia(h: str) -> float:
    def c(v):
        v /= 255.0
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = _rgb(h)
    return 0.2126 * c(r) + 0.7152 * c(g) + 0.0722 * c(b)


def contraste(a: str, b: str) -> float:
    la, lb = luminancia(a), luminancia(b)
    if la < lb:
        la, lb = lb, la
    return (la + 0.05) / (lb + 0.05)


def mezcla(a: str, b: str, t: float) -> str:
    ra, rb = _rgb(a), _rgb(b)
    return "#%02x%02x%02x" % tuple(int(round(x + (y - x) * t)) for x, y in zip(ra, rb))


def mejor_sobre(fondo: str, candidatos=("#ffffff", "#000000")) -> str:
    return max(candidatos, key=lambda c: contraste(c, fondo))


# ---------------------------------------------------------------- fuentes (solo familias de Google Fonts con pesos 400-700 comprobados)
GFONTS = {"inter": "Inter", "geist": "Geist", "dm sans": "DM Sans", "manrope": "Manrope", "space grotesk": "Space Grotesk",
          "plus jakarta sans": "Plus Jakarta Sans", "work sans": "Work Sans", "nunito": "Nunito", "raleway": "Raleway", "rubik": "Rubik",
          "outfit": "Outfit", "sora": "Sora", "lexend": "Lexend", "playfair display": "Playfair Display", "lora": "Lora",
          "source sans 3": "Source Sans 3", "source sans pro": "Source Sans 3", "ibm plex sans": "IBM Plex Sans", "ibm plex serif": "IBM Plex Serif",
          "jetbrains mono": "JetBrains Mono", "figtree": "Figtree", "mulish": "Mulish", "public sans": "Public Sans", "urbanist": "Urbanist",
          "albert sans": "Albert Sans", "hanken grotesk": "Hanken Grotesk", "barlow": "Barlow", "archivo": "Archivo", "poppins": "Poppins",
          "montserrat": "Montserrat"}
_SANS = "system-ui,'Segoe UI',Roboto,Helvetica,Arial,sans-serif"
_SERIF = "Georgia,'Times New Roman',serif"
_MONO = "ui-monospace,'SFMono-Regular',Menlo,Consolas,monospace"


def _pila(familia: str) -> Tuple[str, Optional[str]]:
    """('CSS font-family', 'nombre Google Fonts' o None). Las fuentes propias de una marca se cambian por la pila del sistema mas parecida."""
    partes = [p.strip().strip("'\"") for p in str(familia or "").split(",") if p.strip()]
    for p in partes:
        if p.lower() in GFONTS:
            g = GFONTS[p.lower()]
            return "'%s',%s" % (g, _MONO if "mono" in g.lower() else _SANS if "serif" not in g.lower() and g not in ("Playfair Display", "Lora") else _SERIF), g
    base = " ".join(partes).lower()
    if "mono" in base or "code" in base:
        return _MONO, None
    if ("serif" in base and "sans" not in base) or any(k in base for k in ("georgia", "times", "garamond", "playfair", "lora", "merriweather")):
        return _SERIF, None
    return _SANS, None


# ---------------------------------------------------------------- DESIGN.md -> variables del kit
def _yaml(md: str) -> Optional[Dict]:
    if not md.lstrip().startswith("---"):
        return None
    partes = md.lstrip().split("\n---", 2)
    if len(partes) < 2:
        return None
    top, cur_top, cur_item = {}, None, None
    for l in partes[0].lstrip("-").strip("\n").splitlines():
        if not l.strip() or l.strip().startswith("#"):
            continue
        ind = len(l) - len(l.lstrip())
        m = re.match(r"^\s*([\w.-]+):\s*(.*)$", l)
        if not m:
            continue
        k, v = m.group(1), m.group(2).strip().strip('"').strip("'")
        if ind == 0:
            top[k] = {"_v": v, "items": {}}
            cur_top, cur_item = k, None
        elif ind <= 2 and cur_top:
            if v:
                top[cur_top]["items"][k] = v
                cur_item = None
            else:
                top[cur_top]["items"][k] = {}
                cur_item = k
        elif cur_top and cur_item is not None and isinstance(top[cur_top]["items"].get(cur_item), dict):
            top[cur_top]["items"][cur_item][k] = v
    return top


def _elegir(cols: Dict[str, str], exactos: List[str], contiene: Tuple[str, ...] = (), evita: Tuple[str, ...] = ("inverse", "on-", "hover", "pressed", "focus", "deep", "soft", "tint")) -> Optional[str]:
    for n in exactos:
        if n in cols:
            return cols[n]
    for k, v in cols.items():
        if any(c in k for c in contiene) and not any(e in k for e in evita):
            return v
    return None


def convertir(md: str, origen: str = "") -> Optional[Dict]:
    """DESIGN.md -> {'tono', 'vars', 'fuentes', 'correcciones', ...} o None si no trae el bloque YAML con colores."""
    fm = _yaml(md)
    if not fm or "colors" not in fm:
        return None
    cols = {k: hex_norm(v) for k, v in fm["colors"]["items"].items() if isinstance(v, str)}
    cols = {k: v for k, v in cols.items() if v}
    if len(cols) < 4:
        return None
    corr: List[str] = []
    fondo = _elegir(cols, ["canvas", "background", "bg", "page", "paper", "surface-base"], ("canvas", "background")) or None
    texto = _elegir(cols, ["ink", "text", "foreground", "fg", "on-canvas"], ("ink", "text")) or None
    if not fondo or not texto:
        return None
    marca = _elegir(cols, ["primary", "brand", "brand-primary"], ("primary", "brand"), ("inverse", "on-", "hover", "pressed", "focus", "tint", "navy-deep"))
    marca = marca or texto
    acento = _elegir(cols, ["accent", "link", "secondary", "primary-hover"], ("accent", "link", "secondary"), ("inverse", "on-", "bg", "soft", "deep", "pressed", "tint"))
    if not acento or acento == marca:
        acento = next((v for k, v in cols.items() if v not in (marca, fondo, texto) and any(w in k for w in ("brand", "link", "accent", "success", "orange", "pink", "teal", "blue", "purple", "violet", "cyan"))
                       and not any(e in k for e in ("deep", "soft", "tint", "bg", "pressed", "inverse"))), marca)
    suave = _elegir(cols, ["canvas-soft", "surface-soft", "surface-1", "surface", "canvas-alt"], ("soft", "surface"), ("inverse", "on-", "hover", "focus"))
    borde = _elegir(cols, ["hairline", "border", "divider", "outline"], ("hairline", "border", "divider"), ("inverse", "on-", "strong", "tertiary"))
    tarjeta = _elegir(cols, ["card", "surface-card", "card-bg", "surface-2"], ("card",), ("inverse", "on-", "hover", "tint"))
    oscuro = luminancia(fondo) < 0.2
    pol = "#ffffff" if oscuro else "#000000"
    if not suave or suave == fondo or contraste(suave, fondo) < 1.02:
        suave = mezcla(fondo, texto, 0.05)
    if not borde or contraste(borde, fondo) < 1.05:
        borde = mezcla(fondo, texto, 0.14)
    if not tarjeta:
        tarjeta = suave if oscuro else "#ffffff"
    # ---- contraste (WCAG)
    if contraste(texto, fondo) < 7:
        mejor = mejor_sobre(fondo)
        if contraste(mejor, fondo) > contraste(texto, fondo):
            corr.append("texto %s -> %s (contraste %.1f)" % (texto, mejor, contraste(texto, fondo)))
            texto = mejor
    if contraste(marca, fondo) < 3.5:
        corr.append("marca %s -> texto (contraste %.1f)" % (marca, contraste(marca, fondo)))
        marca = texto
    if contraste(acento, fondo) < 3:
        corr.append("acento %s -> marca (contraste %.1f)" % (acento, contraste(acento, fondo)))
        acento = marca
    if contraste(texto, tarjeta) < 4.5:
        tarjeta = suave if contraste(texto, suave) >= 4.5 else fondo
    sobre_marca, sobre_acento = mejor_sobre(marca), mejor_sobre(acento)
    # ---- forma y letra
    rad = {k: v for k, v in fm.get("rounded", {"items": {}})["items"].items() if isinstance(v, str)}
    radio = 12
    for k in ("md", "lg", "sm"):
        m = re.match(r"(\d+)px", rad.get(k, ""))
        if m:
            radio = max(6, min(24, int(m.group(1))))
            break
    tipo = fm.get("typography", {"items": {}})["items"]
    fam_t = next((t.get("fontFamily") for k, t in tipo.items() if isinstance(t, dict) and any(x in k for x in ("display", "headline", "h1")) and t.get("fontFamily")), None)
    fam_c = next((t.get("fontFamily") for k, t in tipo.items() if isinstance(t, dict) and "body" in k and t.get("fontFamily")), None) or fam_t
    peso = next((t.get("fontWeight") for k, t in tipo.items() if isinstance(t, dict) and any(x in k for x in ("display", "headline")) and t.get("fontWeight")), "700")
    peso = peso if str(peso) in ("500", "600", "700", "800") else "700"
    ft, gt = _pila(fam_t)
    fc, gc = _pila(fam_c)
    vars_ = {"--marca": marca, "--acento": acento, "--fondo": fondo, "--texto": texto, "--suave": suave, "--borde": borde, "--tarjeta": tarjeta,
             "--sobre-marca": sobre_marca, "--sobre-acento": sobre_acento, "--radio": "%dpx" % radio, "--fuente-titulo": ft, "--fuente": fc, "--titulo-peso": str(peso)}
    if oscuro:
        vars_["--brillo"] = "rgba(255,255,255,.06)"
        vars_["--sombra"] = "0 8px 24px rgba(0,0,0,.45)"
    gfs = [g for g in dict.fromkeys([gt, gc]) if g]
    return {"origen": origen, "tono": "oscuro" if oscuro else "claro", "vars": vars_, "fuentes": gfs, "correcciones": corr}


def css_de(est: Dict) -> str:
    cuerpo = ";".join("%s:%s" % (k, v) for k, v in est["vars"].items())
    css = ":root{%s%s}" % (cuerpo, ";color-scheme:dark" if est["tono"] == "oscuro" else "")
    # titulos y botones: el kit ya usa las variables; solo se asegura que el fondo de la pagina siga a la variable
    css += "\nbody{background:var(--fondo);color:var(--texto);font-family:var(--fuente)}"
    if est.get("tracking"):   # 5-dic: espaciado de titulos del tema (Hallmark)
        css += "\n:where(h1,h2,h3){letter-spacing:%s}" % est["tracking"]
    v = est.get("vars", {})
    if v.get("--acento-vivo") and v.get("--acento-vivo") != v.get("--acento"):
        # el color de senal del tema no se lee como TEXTO sobre el fondo (amarillo sobre crema): --acento es su version legible,
        # y en los RELLENOS (botones alternos, etiquetas, insignias, figuras del hero) vuelve el color original con su tinta.
        css += ("\nhtml[data-sn-estilo] :where(.sn-btn-alt,.sn-badge,.sn-comp-collage>:nth-child(2),.sn-comp-pila>:nth-child(1),.sn-comp-mosaico>:nth-child(5))"
                "{background:var(--acento-vivo);border-color:var(--acento-vivo);color:var(--sobre-acento-vivo)}"
                "\nhtml[data-sn-estilo] :where([data-sn-etiqueta])::before{background:var(--acento-vivo);color:var(--sobre-acento-vivo)}"
                "\nhtml[data-sn-estilo] :where(.sn-puntos button.on,.sn-comp-collage>:nth-child(6)){background:var(--acento-vivo)}"
                "\nhtml[data-sn-estilo] :where(.sn-comp-dato)::after{background:var(--acento-vivo)}")
    return css


def link_fuentes(est: Dict) -> str:
    if est.get("links"):   # 5-dic: los temas de Hallmark traen sus propios enlaces (Google Fonts / Fontshare), ya filtrados al generar
        return "".join('<link id="sn-fuentes-estilo" rel="stylesheet" href="%s">\n' % u.replace("&", "&amp;") for u in est["links"]
                       if u.startswith(("https://fonts.googleapis.com/", "https://api.fontshare.com/")))
    gfs = est.get("fuentes") or []
    if not gfs:
        return ""
    fam = "&".join("family=%s:wght@400;500;600;700" % g.replace(" ", "+") for g in gfs)
    return '<link id="sn-fuentes-estilo" rel="stylesheet" href="https://fonts.googleapis.com/css2?%s&display=swap">\n' % fam


# ---------------------------------------------------------------- biblioteca (JSON en la app)
def cargar() -> Dict[str, Dict]:
    if "e" in _CACHE:
        return _CACHE["e"]
    try:
        with open(ARCHIVO, encoding="utf-8") as fh:
            lst = json.load(fh).get("estilos", [])
        _CACHE["e"] = {e["id"]: e for e in lst}
    except Exception:
        _CACHE["e"] = {}
    return _CACHE["e"]


def activo() -> bool:
    if os.environ.get("SOVNODE_ESTILOS", "0").strip() == "1":
        return True
    try:   # 4-dic: tambien se enciende desde la pantalla Plugins
        import plugins_sov as _P
        return bool(_P.activo("estilos-paginas", False))
    except Exception:
        return False


_OSCURO_RE = re.compile(r"oscur|noche|nocturn|dark|gaming|gamer|neon|bar\b|discoteca|lujo", re.I)
_CLARO_RE = re.compile(r"\bclar[oa]\b|luminos|blanco|minimalista|limpi|pastel|infantil|ninos|panaderia|floral|boda", re.I)


def elegir(user_input: str, rnd=None) -> Optional[Dict]:
    """Sortea un estilo para esta pagina (o None: usar un tema del kit). Guarda el id en PENDIENTE."""
    global PENDIENTE
    PENDIENTE = None
    if not activo():
        return None
    lib = cargar()
    if not lib:
        return None
    rnd = rnd or random.SystemRandom()
    try:
        prob = float(os.environ.get("SOVNODE_ESTILOS_PROB", "0.6"))
    except ValueError:
        prob = 0.6
    t = str(user_input or "")
    cand = list(lib.values())
    # 5-dic: primero, el tema que encaja con el TEMA del pedido (palabras clave de Hallmark + español)
    afines = afines_al_pedido(t, cand)
    if afines and _OSCURO_RE.search(t) and not _CLARO_RE.search(t):
        afines = [e for e in afines if e["tono"] == "oscuro"]
    elif afines and _CLARO_RE.search(t) and not _OSCURO_RE.search(t):
        afines = [e for e in afines if e["tono"] == "claro"]
    if afines:
        libres = [e for e in afines if e["id"] not in _RECIENTES[-6:]] or afines
        est = rnd.choice(libres)
        _RECIENTES.append(est["id"])
        del _RECIENTES[:-12]
        PENDIENTE = est["id"]
        return est
    if rnd.random() > prob:
        return None
    if _OSCURO_RE.search(t) and not _CLARO_RE.search(t):
        cand = [e for e in cand if e["tono"] == "oscuro"] or cand
    elif _CLARO_RE.search(t) and not _OSCURO_RE.search(t):
        cand = [e for e in cand if e["tono"] == "claro"] or cand
    libres = [e for e in cand if e["id"] not in _RECIENTES[-6:]] or cand
    est = rnd.choice(libres)
    _RECIENTES.append(est["id"])
    del _RECIENTES[:-12]
    PENDIENTE = est["id"]
    return est


import unicodedata as _ud

# palabras demasiado generales para decidir un tema
_GENERALES = {"make", "create", "build", "app", "product", "platform", "live", "light", "fresh", "human", "working", "order", "date", "close",
              "cut", "can", "active", "alive", "clean", "local", "warm", "dark", "night", "daily", "launch", "shop", "studio", "mobile",
              "print", "record", "events", "event", "data", "site", "review", "pink", "violet", "loud", "quiet", "slow", "bold", "heavy",
              "crear", "app", "movil", "tienda", "evento", "eventos", "datos", "producto", "plataforma", "noche", "pagina", "web"}


def _norm(t: str) -> str:
    t = _ud.normalize("NFKD", str(t or "").lower())
    return " " + re.sub(r"[^a-z0-9]+", " ", "".join(c for c in t if not _ud.combining(c))) + " "


def afines_al_pedido(user_input: str, cand: List[Dict]) -> List[Dict]:
    """Temas cuyas palabras clave aparecen en el pedido. Cada palabra pesa menos cuantos mas temas la comparten.
    Devuelve los que quedan cerca del mejor (para variar), o [] si nada encaja."""
    t = _norm(user_input)
    if len(t.strip()) < 3:
        return []
    frec: Dict[str, int] = {}
    for e in cand:
        for k in set(e.get("palabras") or []):
            frec[k] = frec.get(k, 0) + 1
    puntos = []
    for e in cand:
        p = 0.0
        for k in set(e.get("palabras") or []):
            kn = _norm(k).strip()
            if len(kn) < 2 or kn in _GENERALES:
                continue
            if (" %s " % kn) in t or (len(kn) >= 5 and (" %ss " % kn) in t):
                p += (1.0 + 0.5 * kn.count(" ")) / frec.get(k, 1)
        if p > 0:
            puntos.append((p, e))
    if not puntos:
        return []
    mejor = max(p for p, _ in puntos)
    return [e for p, e in puntos if p >= 0.75 * mejor]


_ATTR_RE = re.compile(r'\sdata-sn-estilo=["\']([\w-]+)["\']', re.I)


def aplicar_estilo(html: str) -> str:
    """Si <html data-sn-estilo="est-0xx"> (o el modelo olvido el atributo y hay un estilo sorteado pendiente): inserta el bloque de variables al final del
    <head>. Idempotente (reemplaza el bloque anterior). Si no encuentra el estilo, no toca nada."""
    global PENDIENTE
    h = str(html or "")
    try:
        mh = re.search(r"<html\b[^>]*>", h, re.I)
        if not mh:
            return h
        m = _ATTR_RE.search(mh.group(0))
        ident = m.group(1) if m else None
        if not ident:   # el modelo lo puso en <body>: se sube a <html>
            mb = re.search(r"<body\b[^>]*>", h, re.I)
            mm = _ATTR_RE.search(mb.group(0)) if mb else None
            if mm:
                ident = mm.group(1)
                h = h[:mb.start()] + mb.group(0).replace(mm.group(0), "", 1) + h[mb.end():]
                mh = re.search(r"<html\b[^>]*>", h, re.I)
        if not ident and PENDIENTE and re.search(r"class=[\"'][^\"']*\bsn-[a-z]|data-sn-", h):
            ident = PENDIENTE
        if not ident:
            return h
        est = cargar().get(ident)
        if not est:
            return h
        # 5-dic: si la pagina se armo sobre un tema base del tono contrario (oscuro vs claro), el modelo suele dejar fondos
        # propios de ese tono (un hero oscuro escrito a mano): aplicar la paleta dejaria texto oscuro sobre oscuro. Se respeta la pagina.
        mt = re.search(r'data-sn-tema=["\']([\w-]+)["\']', mh.group(0))
        if mt and mt.group(1).lower() in ("noche", "grafito", "tinta", "selva", "vino", "neon") and est["tono"] == "claro":
            return h
        if mt and est["tono"] == "oscuro" and mt.group(1).lower() not in ("noche", "grafito", "tinta", "selva", "vino", "neon"):
            return h
        PENDIENTE = None
        if not _ATTR_RE.search(mh.group(0)):
            h = h[:mh.start()] + mh.group(0)[:-1].rstrip() + ' data-sn-estilo="%s">' % ident + h[mh.end():]
        h = re.sub(r'<style id="sn-estilo">.*?</style>\n?', "", h, flags=re.S)
        h = re.sub(r'<link id="sn-fuentes-estilo"[^>]*>\s*', "", h)
        bloque = link_fuentes(est) + '<style id="sn-estilo">\n' + css_de(est) + "\n</style>\n"
        if re.search(r"</head>", h, re.I):
            return re.sub(r"</head>", lambda _m: bloque + "</head>", h, count=1, flags=re.I)
        return h
    except Exception:
        return h


def quitar_estilo(html: str) -> str:
    """Para mostrarle al modelo SOLO su pagina al editar (el atributo data-sn-estilo se queda: al guardar se vuelve a aplicar)."""
    h = re.sub(r'<style id="sn-estilo">.*?</style>\n?', "", str(html or ""), flags=re.S)
    return re.sub(r'<link id="sn-fuentes-estilo"[^>]*>\s*', "", h)


def texto_para_pedido(est: Dict) -> str:
    base = "noche" if est["tono"] == "oscuro" else "sobrio"
    if est.get("material"):   # 5-dic: tema de Hallmark: una linea de "material" para que la estructura combine con la paleta
        extra = " Caracter del tema «%s»: %s. Usa el acento con mesura (%s)." % (est.get("nombre", est["id"]), est["material"],
                                                                               "un solo color de senal" if est.get("postura") == "restrained" else "puede tener mas presencia")
    else:
        extra = ""
    return (extra + " ESTILO VISUAL DE LA BIBLIOTECA: SovNode ya aplica la paleta, los radios y las fuentes de «%s» (tono %s). Pon data-sn-estilo=\"%s\" y data-sn-tema=\"%s\" "
            "en <html>; NO pongas data-sn-fuente, NO escribas :root ni colores propios: usa SOLO las variables del kit (var(--marca), var(--acento), var(--fondo), "
            "var(--texto), var(--suave), var(--tarjeta), var(--borde), var(--radio)). Si necesitas un color extra, derivalo con color-mix() de esas variables."
            % (est["id"], est["tono"], est["id"], base))
