"""EFX - criterio de uso de efectos (Python puro, $0). Lo importante: el modelo propone, esto DECIDE cuantos efectos entran.

Cada efecto se marca en el HTML asi:   <span data-efx="texto3d" data-estilo="oro" data-motivo="es el nombre de la marca">WOWWW</span>
revisar_efectos(html, tipo_pagina) -> (html_limpio, informe)
  - quita los efectos desconocidos, sin motivo, fuera de presupuesto o incompatibles (el elemento y su texto se quedan, solo pierde el efecto)
  - corrige estilos que no existen (cae al estilo por defecto)
  - nunca lanza: ante cualquier fallo devuelve el HTML tal cual
"""
import re

# Ficha de cada efecto: cuando usarlo y cuando no (el texto 'cuando' tambien se puede pasar al modelo en su prompt).
CATALOGO = {
    "texto3d":  {"cuando": "UNA palabra con personalidad (marca, nombre) dentro de la frase principal; nunca frases largas",
                 "estilos": ("paleta", "cromo", "oro", "tornasol", "vidrio"), "estilo_defecto": "paleta", "max_palabras": 3, "pesado": True},
    "acento":   {"cuando": "una palabra con degradado de color dentro de un texto normal",
                 "estilos": ("paleta", "arcoiris", "calido", "frio"), "estilo_defecto": "paleta", "max_palabras": 4, "pesado": False},
    "revelar":  {"cuando": "un titulo o parrafo corto que aparece palabra por palabra al hacer scroll",
                 "estilos": (), "estilo_defecto": "", "max_palabras": 60, "pesado": False},
    "escribir": {"cuando": "UNA frase corta (portada o cita) que se escribe letra por letra al hacer scroll; nunca parrafos",
                 "estilos": (), "estilo_defecto": "", "max_palabras": 12, "pesado": False},
    "hundir":   {"cuando": "tarjetas de proyectos o productos que se inclinan y se hunden bajo el raton; no en botones ni en texto suelto",
                 "estilos": (), "estilo_defecto": "", "max_palabras": 0, "pesado": False},
    "credencial": {"cuando": "UNA tarjeta de identidad (seccion 'sobre mi'): dentro va <h3>nombre</h3>, <p>rol</p>, <img> opcional y <ul> con hasta 4 datos 'Clave: valor'",
                   "estilos": ("minimal", "holografica", "cristal", "terminal"), "estilo_defecto": "minimal", "max_palabras": 0, "pesado": False},
    "progreso": {"cuando": "una barra fina que muestra cuanto se ha bajado la pagina (una sola)",
                 "estilos": (), "estilo_defecto": "", "max_palabras": 0, "pesado": False},
}

# Presupuesto por tipo de pagina (maximo de usos por efecto). Valores iniciales: se ajustan con la opinion del usuario, NO estan medidos.
PRESUPUESTO = {
    "portafolio": {"credencial": 1, "texto3d": 1, "acento": 2, "revelar": 3, "progreso": 1, "escribir": 1, "hundir": 8},
    "landing":    {"credencial": 1, "texto3d": 1, "acento": 2, "revelar": 3, "progreso": 1, "escribir": 1, "hundir": 6},
    "tienda":     {"credencial": 0, "texto3d": 0, "acento": 1, "revelar": 1, "progreso": 0, "escribir": 0, "hundir": 12},
    "blog":       {"credencial": 0, "texto3d": 0, "acento": 0, "revelar": 1, "progreso": 1, "escribir": 0, "hundir": 0},
    "otro":       {"credencial": 1, "texto3d": 1, "acento": 1, "revelar": 2, "progreso": 1, "escribir": 1, "hundir": 6},
}
# Tono de la pagina que declara el modelo (<meta name="efx-tono" content="...">) y que estilos le sientan bien. 'paleta' (el color de la propia
# pagina) combina con todo y es el valor seguro; los estilos llamativos solo se permiten si el tono los pide.
TONOS = ("lujo", "tecnologia", "creativo", "sobrio", "calido")
ESTILO_TONOS = {
    "oro": ("lujo", "calido"), "cromo": ("tecnologia", "sobrio"), "tornasol": ("creativo",), "vidrio": ("sobrio", "tecnologia"),
    "holografica": ("creativo", "tecnologia"), "cristal": ("tecnologia", "sobrio", "creativo"), "terminal": ("tecnologia",),
    "arcoiris": ("creativo",), "calido": ("calido", "lujo"), "frio": ("tecnologia", "sobrio"),
}
ESCALA_MIN, ESCALA_MAX = 0.6, 1.3
MAX_PESADOS_TOTAL = 1     # como mucho un efecto con WebGL por pagina (rendimiento en celular)
MOTIVO_MIN = 8

_TAG = re.compile(r"<(?P<t>[a-zA-Z][\w-]*)(?P<attrs>[^<>]*?\sdata-efx\s*=\s*(?P<q>[\"'])(?P<efx>[^\"']*)(?P=q)[^<>]*)>", re.S)
_ATTR = lambda n: re.compile(r"\s%s\s*=\s*([\"'])(.*?)\1" % n, re.S)


def _attr(attrs, nombre):
    m = _ATTR(nombre).search(attrs)
    return m.group(2).strip() if m else ""


_META_TONO = re.compile(r"<meta\s+[^>]*name\s*=\s*[\"']efx-tono[\"'][^>]*content\s*=\s*[\"']([^\"']+)[\"']", re.I)
_META_TONO2 = re.compile(r"<meta\s+[^>]*content\s*=\s*[\"']([^\"']+)[\"'][^>]*name\s*=\s*[\"']efx-tono[\"']", re.I)
_HTML_TONO = re.compile(r"<html[^>]*\sdata-tono\s*=\s*[\"']([^\"']+)[\"']", re.I)


def leer_tono(html):
    for rx in (_META_TONO, _META_TONO2, _HTML_TONO):
        m = rx.search(html or "")
        if m and m.group(1).strip().lower() in TONOS:
            return m.group(1).strip().lower()
    return None


def _poner(tag, nombre, valor):
    """Pone/reemplaza un atributo en una etiqueta de apertura '<x ...>' ya escrita."""
    nuevo = '%s="%s"' % (nombre, valor)
    if _ATTR(nombre).search(tag):
        return _ATTR(nombre).sub(" " + nuevo, tag, count=1)
    return tag[:-1] + " " + nuevo + ">"


def _quitar_efecto(tag_attrs):
    out = tag_attrs
    for n in ("data-efx", "data-estilo", "data-motivo", "data-escala", "data-linea"):
        out = _ATTR(n).sub("", out)
    return out


def _texto_hasta_cierre(html, pos, tag):
    m = re.compile(r"</%s\s*>" % re.escape(tag), re.I).search(html, pos)
    return re.sub(r"<[^>]+>", "", html[pos:m.start()]) if m else ""


def revisar_efectos(html, tipo_pagina="otro", tono=None):
    informe = {"tipo": tipo_pagina, "tono": None, "usados": {}, "quitados": [], "corregidos": []}
    try:
        tono = (tono or leer_tono(html) or "").lower() or None
        informe["tono"] = tono
        presup = PRESUPUESTO.get(str(tipo_pagina).lower(), PRESUPUESTO["otro"])
        usados, pesados = {}, 0
        partes, ultimo = [], 0
        for m in _TAG.finditer(html):
            efx = m.group("efx").strip().lower()
            attrs = m.group("attrs")
            ficha = CATALOGO.get(efx)
            motivo = None
            if ficha is None:
                motivo = "efecto desconocido '%s'" % efx
            elif len(_attr(attrs, "data-motivo")) < MOTIVO_MIN:
                motivo = "sin motivo (data-motivo)"
            elif usados.get(efx, 0) >= presup.get(efx, 0):
                motivo = "fuera de presupuesto (%d permitidos en %s)" % (presup.get(efx, 0), tipo_pagina)
            elif ficha["pesado"] and pesados >= MAX_PESADOS_TOTAL:
                motivo = "ya hay un efecto pesado en la pagina"
            elif ficha["max_palabras"] and len(_texto_hasta_cierre(html, m.end(), m.group("t")).split()) > ficha["max_palabras"]:
                motivo = "texto demasiado largo para este efecto (maximo %d palabras)" % ficha["max_palabras"]
            if motivo:
                informe["quitados"].append({"efecto": efx, "motivo": motivo})
                nuevo = "<%s%s>" % (m.group("t"), _quitar_efecto(attrs))
            else:
                usados[efx] = usados.get(efx, 0) + 1
                pesados += 1 if ficha["pesado"] else 0
                nuevo = m.group(0)
                est = _attr(attrs, "data-estilo").lower()
                if ficha["estilos"]:
                    final = est
                    if est not in ficha["estilos"]:
                        final = ficha["estilo_defecto"]; why = "estilo inexistente"
                    elif est in ESTILO_TONOS and (not tono or tono not in ESTILO_TONOS[est]):
                        final = ficha["estilo_defecto"]; why = "el estilo '%s' no combina con el tono %s" % (est, ("'%s'" % tono) if tono else "(no declarado)")
                    if final != est:
                        nuevo = _poner(nuevo, "data-estilo", final)
                        informe["corregidos"].append({"efecto": efx, "estilo": est or "(vacio)", "ahora": final, "motivo": why})
                esc = _attr(attrs, "data-escala")
                if esc:
                    try:
                        v = float(esc); w = min(ESCALA_MAX, max(ESCALA_MIN, v))
                    except ValueError:
                        v, w = None, 1.0
                    if v is None or w != v:
                        nuevo = _poner(nuevo, "data-escala", "%g" % w)
                        informe["corregidos"].append({"efecto": efx, "escala": esc, "ahora": w, "motivo": "tamaño fuera de rango (%g a %g)" % (ESCALA_MIN, ESCALA_MAX)})
            partes.append(html[ultimo:m.start()]); partes.append(nuevo); ultimo = m.end()
        partes.append(html[ultimo:])
        informe["usados"] = usados
        return "".join(partes), informe
    except Exception as e:   # nunca romper la pagina por el criterio
        informe["error"] = repr(e)
        return html, informe


def guia_para_modelo(tipo_pagina="otro"):
    """Texto corto para el prompt del modelo: que efectos existen, cuando usarlos y cuantos."""
    presup = PRESUPUESTO.get(str(tipo_pagina).lower(), PRESUPUESTO["otro"])
    L = ["EFECTOS (opcionales; menos es mejor; cada uno lleva data-motivo con una razon de una linea):"]
    for k, f in CATALOGO.items():
        if presup.get(k, 0) > 0:
            est = (" estilos: " + "/".join(f["estilos"])) if f["estilos"] else ""
            L.append("- data-efx=\"%s\" (max %d): %s.%s" % (k, presup[k], f["cuando"], est))
    return "\n".join(L)
