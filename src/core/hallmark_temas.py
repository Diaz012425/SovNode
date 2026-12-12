# -*- coding: utf-8 -*-
"""
hallmark_temas.py -- convierte los 50 temas de Hallmark (github.com/Nutlope/hallmark, licencia MIT) a las variables del kit web de SovNode (5-dic-2026).

Cada tema de Hallmark es un .md con frontmatter (name, slug, genre, posture, keywords...) y un bloque ```css con tokens:
--color-paper/-2/-3, --color-ink/-2, --color-muted, --color-rule, --color-accent, --color-accent-ink, --font-display, --font-body,
--radius-card, --display-weight, --tracking-display... en OKLCH. Aqui se pasan a hex y a las variables del kit (--fondo, --texto, --marca...).

Se toma: paleta, fuentes (con su <link> de Google Fonts / Fontshare), radio, peso y espaciado de titulos, palabras clave (ingles + español).
NO se toma: las texturas y componentes propios de cada tema (estan escritos para el HTML de Hallmark, no para las clases sn- del kit).
Lo corre generar_estilos.py UNA vez; el resultado vive en src/core/estilos/estilos.json.
"""
import math
import re
from typing import Dict, List, Optional

# ---------------------------------------------------------------- palabras en español (el pedido suele venir en español)
ES = {
    "almanac": "almanaque, anuario, guia de campo, referencia, manual, indice, catalogo, enciclopedia, datos, cifras, tablas, estadisticas, glosario",
    "arcade": "juego, videojuego, estudio de juegos, indie, retro, pixel, arcade, nostalgia, hackathon, gamer, gaming, torneo, lanzamiento de juego",
    "atelier": "moda, alta costura, perfume, fragancia, galeria, exposicion, museo, ceramica, muebles, hogar, arquitectura, lujo, boutique, joyeria",
    "bloom": "ia creativa, generativa, musica, cancion, video, imagen, voz, arte, crear, componer, prompt, generador",
    "blueprint": "arquitectura, arquitecto, ingenieria, construccion, estructural, interiores, planos, topografia, cad, dibujo tecnico",
    "broadside": "subasta, venta, mercado, feria, evento, anuncio, pueblo, aviso, cartel, maquinaria, herramientas, remate",
    "brutal": "brutalista, crudo, audaz, alto contraste, agencia, estudio de diseno, portafolio, ropa urbana, streetwear, zine, tipografia",
    "carnival": "sello discografico, podcast, comedia, indie, zine, cartel, ilustrador, juegos, salsa picante, merch, ropa urbana, casete, divertido",
    "cobalt": "api, sdk, cli, herramienta para desarrolladores, plataforma de desarrolladores, documentacion, infraestructura, backend, base de datos, webhooks, codigo abierto, programadores, software",
    "console": "laboratorio, protocolo, experimento, cuaderno, ciencia, investigacion, monitoreo, control de versiones, datos cientificos",
    "coral": "saas, plataforma, facturacion, pagos, facturas, panel, dashboard, b2b, startup, producto, precios, analitica, fintech, app web, empresa",
    "darkroom": "fotografo, fotografia, pelicula, analogico, cuarto oscuro, impresiones, portafolio, exposicion, galeria, retratos",
    "dose": "salud, medicamentos, farmacia, cuidado, cuidador, familia, recordatorios, horario, app, movil, medicina, pacientes, clinica, doctor, hospital",
    "dusk": "tesoreria, banco, banca, fintech, pagos, conciliacion, libro contable, contabilidad, cierre de mes, auditoria, finanzas, nomina",
    "editorial": "revista, editorial, reportaje, cultura, moda, entrevista, publicacion, numero, contemporaneo, articulos",
    "formwork": "construccion, concreto, cemento, skatepark, contratista, obra civil, paisajismo, fundicion, industrial, fabricacion, taller, soldadura",
    "furrow": "granja, agricultura, tierra, campo, ganado, ovejas, vacas, cultivos, registros, inspeccion, flota, agro",
    "garden": "granja, apicultura, miel, sidra, huerto, frutas, manzanas, semillas, vivero, herbolario, botanica, infusiones, conservas, jardin, organico",
    "grid": "identidad, sistema de marca, senaletica, estudio de diseno, especimen tipografico, reticula, institucion, museo, suizo",
    "halftone": "bebidas, refresco, soda, marca de comida, imprenta, zine, revista, empaque, campana, etiqueta, botella, lata, snack",
    "hedgerow": "destileria, ginebra, gin, cerveceria, recolector, botanicos, reserva natural, senderismo, sendero, plantas, vivero, naturaleza",
    "hum": "diario, habito, racha, practica, aprendizaje, lectura, curiosidad, animo, energia, amistad, comunidad, ninos, familia, app infantil",
    "ink": "biblioteca, prestamo, comunidad, civico, tablon de anuncios, catalogo, voluntarios, sin fines de lucro, ong, vecindario, barrio",
    "kiln": "horno, ceramica, alfareria, esmalte, calor, temperatura, taller de ceramica, artesania, sensor, monitor, hardware",
    "loom": "tejido, textil, lino, lana, telar, tela, artesania, atelier, hecho a mano, natural, indigo",
    "lumen": "inferencia, modelo, llm, herramienta de ia, agente, voz, sintesis, api, gpu, serverless, tokens, latencia, inteligencia artificial, ia",
    "manifesto": "manifiesto, declaracion, principios, creencias, mision, movimiento, protesta, causa, campana, peticion, activismo",
    "midnight": "render, 3d, animacion, vfx, efectos visuales, pelicula, video, pipeline, generativo, herramienta de ia, modo oscuro",
    "newsprint": "periodico, diario, periodismo, publicacion, revista, boletin, noticias locales, opinion, ensayo, columna",
    "overprint": "local de conciertos, conciertos, musica en vivo, festival, musica, sello, bar, club, discoteca, cartel, entradas, eventos, vida nocturna, fiesta",
    "pasteup": "zine, feria, mercado, festival, feria del libro, expositores, punk, hazlo tu mismo, colectivo, concierto, cartel, taller",
    "piste": "esqui, montana, resort, nieve, invierno, aire libre, deporte, sendero, carrera, alpino, entradas, pase de temporada",
    "refract": "piscina, natacion, spa, hotel, resort, agua, cuidado de la piel, protector solar, gafas, optica, vidrio, luz, playa",
    "ribbon": "sueno, dormir, sonido, paisaje sonoro, audio, noche, descanso, calma, bienestar, meditacion, ruido blanco, relajacion, audifonos",
    "rim": "espacio, satelite, observacion de la tierra, orbita, imagenes satelitales, estacion terrena, telemetria, hardware, astronomia, sistema solar, planetas, cohete",
    "riso": "risografia, riso, imprenta, feria de impresion, zine, editorial pequena, cartel, libro de arte, dos colores, indie",
    "solstice": "restaurante, cocina, comida casera, granja, huerto, sidra, vino, bodega, viñedo, cosecha, temporada, comida, productos frescos, calendario, mercado",
    "specimen": "tipografia, especimen tipografico, fundidora tipografica, letras, portafolio, editorial, revista, ensayo, estudio tipografico, agencia",
    "spore": "restaurante, cocina de autor, cultivador, hongos, setas, granja, comida, productor, fermentacion, vino, vino natural, bar de vinos, vinoteca, bodega",
    "sport": "correr, maraton, carrera, entrenamiento, fitness, gimnasio, gym, equipo, liga, partidos, tabla de posiciones, marcador, atletismo, deporte, futbol",
    "squeeze": "fruta, caja de comida, verduleria, mercado, delivery, entrega a domicilio, semanal, suscripcion, productos frescos, verduras, alegre, jugos",
    "sticker": "stickers, calcomanias, impresion, merch, tienda, creador, hazlo tu mismo, artesania, vinilo, empaque, etiquetas, pequeno negocio, tienda online",
    "studio": "estudio de diseno, estudio creativo, branding, identidad de marca, direccion de arte, agencia, portafolio, caso de estudio, trabajos",
    "terminal": "cli, terminal, consola, linea de comandos, autoalojado, codigo abierto, ssh, sysadmin, devops, homelab, programadores, hacker",
    "terrazzo": "materiales, muestras, catalogo, superficies, piedra, madera, terrazo, ceramica, azulejos, interiores, arquitectos, showroom",
    "ultraviolet": "musica, audio, stems, remix, dj, productor musical, reproductor, streaming, tempo, playlist, creador, app de musica",
    "vantage": "lidar, escaneo, topografia, mapas, 3d, espacial, nube de puntos, robotica, drones, construccion, gemelo digital",
    "vellum": "tostaduria, cafe, cafeteria, panaderia, pasteleria, vino, bodega, botica, libreria, imprenta, artesano, tradicion, gremio, herencia",
    "wayfind": "transporte, metro, tren, estacion, senaletica, salidas, horarios, en vivo, mapa, ciudad, viajes, aeropuerto, vuelos, bus",
    "werkstatt": "escuela, programa, taller, curso, bootcamp, academia, inscripcion, admisiones, matricula, horario, bauhaus, cursos, educacion, universidad",
}


# ---------------------------------------------------------------- OKLCH -> hex
def _num(t: str, pct_div: float = 100.0) -> float:
    t = t.strip()
    if t.endswith("%"):
        return float(t[:-1]) / pct_div
    if t in ("none", ""):
        return 0.0
    return float(t)


def oklch_a_hex(v: str) -> Optional[str]:
    """'oklch(52% 0.19 258)' o 'oklch(0.52 0.19 258 / .5)' -> '#rrggbb' (sin alfa; se recorta al rango sRGB)."""
    m = re.match(r"\s*oklch\(\s*([^)]*)\)", str(v or ""), re.I)
    if not m:
        return None
    partes = m.group(1).split("/")[0].split()
    if len(partes) < 3 or any("var(" in p or "calc(" in p for p in partes):
        return None
    try:
        L = _num(partes[0])
        C = _num(partes[1], 250.0) if partes[1].endswith("%") else _num(partes[1])   # 100% = 0.4 en el espacio OKLCH
        H = float(partes[2].replace("deg", "")) if partes[2] not in ("none",) else 0.0
    except ValueError:
        return None
    a, b = C * math.cos(math.radians(H)), C * math.sin(math.radians(H))
    l_ = L + 0.3963377774 * a + 0.2158037573 * b
    m_ = L - 0.1055613458 * a - 0.0638541728 * b
    s_ = L - 0.0894841775 * a - 1.2914855480 * b
    l, mm, s = l_ ** 3, m_ ** 3, s_ ** 3
    rgb = (4.0767416621 * l - 3.3077115913 * mm + 0.2309699292 * s,
           -1.2684380046 * l + 2.6097574011 * mm - 0.3413193965 * s,
           -0.0041960863 * l - 0.7034186147 * mm + 1.7076147010 * s)

    def gam(x):
        x = max(0.0, min(1.0, x))
        return 12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055
    return "#" + "".join("%02x" % int(round(gam(x) * 255)) for x in rgb)


def _color(v: str) -> Optional[str]:
    v = str(v or "").strip()
    if v.lower().startswith("oklch"):
        return oklch_a_hex(v)
    m = re.fullmatch(r"#([0-9a-fA-F]{6})", v)
    if m:
        return "#" + m.group(1).lower()
    m = re.fullmatch(r"#([0-9a-fA-F]{3})", v)
    if m:
        return "#" + "".join(c * 2 for c in m.group(1).lower())
    return None


# ---------------------------------------------------------------- lectura del .md
def frontmatter(md: str) -> Dict[str, str]:
    s = md.lstrip()
    if not s.startswith("---"):
        return {}
    cab = s[3:].split("\n---", 1)[0]
    return {k: v.strip() for k, v in re.findall(r"^(\w+):\s*(.*)$", cab, re.M)}


def tokens(md: str) -> Dict[str, str]:
    m = re.search(r"## Tokens.*?```css\n(.*?)```", md, re.S) or re.search(r"```css\n(.*?)```", md, re.S)
    if not m:
        return {}
    out = {}
    for k, v in re.findall(r"(--[\w-]+)\s*:\s*([^;]+);", m.group(1)):
        out[k] = v.strip()
    return out


_HOSTS_FUENTES = ("https://fonts.googleapis.com/", "https://api.fontshare.com/")


def links_fuentes(md: str) -> List[str]:
    """Los <link> de fuentes que el propio tema trae en su 'Build hint' (solo Google Fonts y Fontshare)."""
    out = []
    for href in re.findall(r'<link[^>]+href="([^"]+)"[^>]*rel="stylesheet"', md) + re.findall(r'<link[^>]+rel="stylesheet"[^>]*href="([^"]+)"', md):
        href = href.replace("&amp;", "&")
        if href.startswith(_HOSTS_FUENTES) and href not in out and not re.search(r"[<>\"'\s]", href):
            out.append(href)
    return out[:3]


def _familia(v: str, defecto: str) -> str:
    v = str(v or "").strip()
    if not v or "var(" in v:
        return defecto
    return v.replace('"', "'")


# ---------------------------------------------------------------- tema -> variables del kit
def convertir(md: str, contraste, mejor_sobre, mezcla, luminancia) -> Optional[Dict]:
    """Recibe las funciones de color de estilos_biblioteca (para no duplicarlas). Devuelve el estilo listo para estilos.json o None."""
    fm = frontmatter(md)
    tk = tokens(md)
    slug = fm.get("slug", "").strip()
    if not slug or "--color-paper" not in tk or "--color-ink" not in tk or "--color-accent" not in tk:
        return None
    col = {k: _color(v) for k, v in tk.items() if k.startswith("--color-")}
    fondo, texto, acento = col.get("--color-paper"), col.get("--color-ink"), col.get("--color-accent")
    if not (fondo and texto and acento):
        return None
    corr: List[str] = []
    suave = col.get("--color-paper-2") or mezcla(fondo, texto, 0.05)
    borde = col.get("--color-rule") or mezcla(fondo, texto, 0.14)
    oscuro = luminancia(fondo) < 0.2
    tarjeta = col.get("--color-card") or (mezcla(fondo, "#ffffff", 0.55) if not oscuro else suave)
    postura = fm.get("posture", "restrained")
    # el kit pinta titulos, botones y pie con --marca. Hallmark: titulos en tinta y UN color de senal.
    # restrained -> marca = tinta (el acento queda para lo puntual); el resto -> marca = acento si se lee como titulo.
    if postura != "restrained" and contraste(acento, fondo) >= 4.5:
        marca = acento
        acento2 = col.get("--color-accent-2") or col.get("--color-accent-deep") or texto
    else:
        marca = col.get("--color-accent-deep") if (col.get("--color-accent-deep") and contraste(col["--color-accent-deep"], fondo) >= 4.5 and postura != "restrained") else texto
        acento2 = acento
    # ---- contraste (WCAG): texto >= 4.5, marca >= 4.5 (titulos y botones), acento >= 3
    if contraste(texto, fondo) < 4.5:
        corr.append("texto %s -> %s (contraste %.1f)" % (texto, mejor_sobre(fondo), contraste(texto, fondo)))
        texto = mejor_sobre(fondo)
    def _hasta(c, minimo):
        """Oscurece (o aclara, en fondo oscuro) el color hacia la tinta hasta que se lea: conserva el tono del tema en vez de volverlo negro."""
        for i in range(1, 21):
            n = mezcla(c, texto, i * 0.05)
            if contraste(n, fondo) >= minimo:
                return n
        return texto
    if contraste(marca, fondo) < 4.5:
        nuevo = _hasta(marca, 4.5)
        corr.append("marca %s -> %s (contraste %.1f)" % (marca, nuevo, contraste(marca, fondo)))
        marca = nuevo
    if contraste(acento2, fondo) < 3:
        deep = col.get("--color-accent-deep")
        nuevo = deep if deep and contraste(deep, fondo) >= 3 else _hasta(acento2, 3)
        corr.append("acento %s -> %s (contraste %.1f; el original queda en --acento-vivo)" % (acento2, nuevo, contraste(acento2, fondo)))
        vivo = acento2
        acento2 = nuevo
    else:
        vivo = acento2
    if contraste(texto, tarjeta) < 4.5:
        tarjeta = fondo
    ink_acc = col.get("--color-accent-ink")
    sobre_marca = ink_acc if (marca == acento and ink_acc and contraste(ink_acc, marca) >= 4.5) else mejor_sobre(marca)
    sobre_acento = ink_acc if (acento2 == acento and ink_acc and contraste(ink_acc, acento2) >= 4.5) else mejor_sobre(acento2)
    # ---- forma y letra
    radio = 10
    mr = re.match(r"([\d.]+)px", tk.get("--radius-card", ""))
    if mr:
        radio = max(0, min(28, int(round(float(mr.group(1))))))
    peso = re.sub(r"[^\d]", "", tk.get("--display-weight", "700")) or "700"
    tracking = tk.get("--tracking-display", "")
    tracking = tracking if re.fullmatch(r"-?[\d.]+em", tracking) else ""
    vars_ = {"--marca": marca, "--acento": acento2, "--fondo": fondo, "--texto": texto, "--suave": suave, "--borde": borde, "--tarjeta": tarjeta,
             "--sobre-marca": sobre_marca, "--sobre-acento": sobre_acento, "--radio": "%dpx" % radio,
             "--fuente-titulo": _familia(tk.get("--font-display"), "system-ui,sans-serif"),
             "--fuente": _familia(tk.get("--font-body"), "system-ui,sans-serif"), "--titulo-peso": peso}
    vars_["--acento-vivo"] = vivo   # el color de senal original (para rellenos grandes, con --sobre-acento-vivo encima)
    vars_["--sobre-acento-vivo"] = ink_acc if (ink_acc and contraste(ink_acc, vivo) >= 4.5) else mejor_sobre(vivo)
    if oscuro:
        vars_["--brillo"] = "rgba(255,255,255,.06)"
        vars_["--sombra"] = "0 8px 24px rgba(0,0,0,.45)"
    palabras_en = [k.strip().lower() for k in fm.get("keywords", "").split(",") if k.strip()]
    palabras_es = [k.strip().lower() for k in ES.get(slug, "").split(",") if k.strip()]
    return {"id": "hm-" + slug, "nombre": fm.get("name", slug.title()), "origen": "hallmark/" + slug,
            "tono": "oscuro" if oscuro else "claro", "postura": postura, "genero": fm.get("genre", ""),
            "material": fm.get("material", "")[:260], "vars": vars_, "tracking": tracking,
            "links": links_fuentes(md), "fuentes": [], "palabras": palabras_en + palabras_es, "correcciones": corr}
