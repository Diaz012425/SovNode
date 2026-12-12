# -*- coding: utf-8 -*-
"""
recetas_web.py -- RECETAS POR INTENCION para las paginas de SovNode (11-dic-2026).

Antes todas las paginas salian del mismo guion general (una linea de "ideas por negocio" dentro de una guia larga) y un
portafolio se parecia a un gimnasio. Ahora Python detecta la INTENCION del pedido (gimnasio, portafolio, juegos...) y
le manda al modelo SOLO su receta (unos 150 tokens):
  - nucleo: las secciones que esa pagina necesita, en orden aproximado;
  - opcionales: Python sortea 2 (asi dos gimnasios no salen iguales);
  - evitar: lo que no tiene sentido ahi (un portafolio no lleva WhatsApp ni carrito);
  - voz: como se escribe el texto;
  - tonos, temas, heroes, composiciones, letras, entradas y extras que le van.
El pedido del usuario siempre gana: si pide algo de "evitar", se hace.
marcas/prohibidas = lo que bench_paginas.py revisa para medir si la receta se siguio (no se le muestra al modelo).
SOVNODE_RECETAS=0 lo apaga (vuelve el guion general).
"""
import os
import re
import unicodedata

H_DOS, H_CENTRO, H_FULL, H_TIPO = "sn-hero", "sn-hero sn-hero-centro", "sn-hero sn-hero-full", "sn-hero sn-hero-tipo"
H_DIAG, H_MALLA = "sn-hero sn-hero-diagonal", "sn-hero sn-hero-malla"
TODOS_TONOS = ["claro y luminoso", "oscuro y elegante", "colorido, con contraste fuerte", "suave y minimalista"]

RECETAS = [
    {"id": "juegos",
     "patron": r"videojuego|\bjuegos\b|\bgaming\b|\bgamer|esports|e-sports|torneo|\bclan\b|estudio de juegos|tienda de juegos|indie game|game studio|\bgames\b",
     "nucleo": ["hero con el juego o lanzamiento destacado como portada grande y botones Jugar / Ver trailer",
                "catalogo de juegos con filtros por genero (sn-chips + sn-card con data-sn-cat); cada tarjeta: genero, plataforma y data-sn-etiqueta=\"Nuevo\" en alguna",
                "comunidad: unirse al Discord o newsletter (sn-banda o sn-cta)"],
     "opcionales": ["cuenta regresiva al proximo lanzamiento (sn-cuenta)", "ranking de jugadores o puntuaciones (sn-tabla)", "proximos lanzamientos o eventos (sn-linea)",
                    "noticias o parches en carril (sn-carril)", "cifras de la comunidad (sn-cifras): jugadores, partidas, servidores",
                    "plataformas y requisitos en pestanas (data-sn-tabs)", "preguntas frecuentes (sn-faq)"],
     "evitar": "WhatsApp flotante, horario de atencion, sn-abierto, tono corporativo",
     "voz": "emocionante y directa, como un trailer; nombres de juegos inventados pero creibles",
     "tonos": ["oscuro y colorido", "colorido, con contraste fuerte", "oscuro y elegante"],
     "temas": ["neon", "noche", "vino", "tinta", "energia", "selva"],
     "heroes": [H_FULL, H_TIPO, H_MALLA, H_CENTRO], "comps": ["foco", "pila", "mosaico", "collage", "cel"],
     "letras": ["fuerte", "tecnica", "divertida"],
     "marcas": [r"data-sn-filtro|sn-chips", r"data-sn-cat"], "prohibidas": [r"sn-wa\b", r"sn-abierto"]},

    {"id": "musica",
     "patron": r"musica|\bbanda\b|cantante|\bdj\b|rapero|productor musical|artista musical|musico|\bband\b|singer",
     "nucleo": ["hero con el NOMBRE artistico gigante y el ultimo lanzamiento", "lanzamientos o discos (sn-card con plataformas para escuchar)",
                "fechas de gira o shows (sn-tabla o sn-linea) con boton de entradas", "contacto para contrataciones (booking) con formulario"],
     "opcionales": ["cuenta regresiva al proximo lanzamiento o show (sn-cuenta)", "biografia corta (sn-split)", "frase de una letra o lema en cinta (sn-cinta)", "galeria de fotos de shows (sn-gallery)",
                    "newsletter o fans (sn-banda)", "videos destacados en carril (sn-carril)"],
     "evitar": "WhatsApp flotante, carrito, planes mensual/anual, sn-abierto",
     "voz": "con personalidad, primera persona del artista o de la banda",
     "tonos": ["oscuro y colorido", "oscuro y elegante", "colorido, con contraste fuerte"],
     "temas": ["neon", "vino", "noche", "grafito", "papel", "tinta"],
     "heroes": [H_TIPO, H_FULL, H_CENTRO, H_MALLA], "comps": ["foco", "collage", "pila", "arco"],
     "letras": ["fuerte", "editorial", "tecnica", "elegante"],
     "marcas": [r"sn-tabla|sn-linea", r"sn-form"], "prohibidas": [r"sn-wa\b", r"sn-cart\b"]},

    {"id": "portafolio",
     "patron": r"portafolio|portfolio|hoja de vida|curriculum|\bcv\b|fotograf|ilustrador|disenador|desarrollador|programador|freelance|mi trabajo",
     "nucleo": ["hero con el NOMBRE de la persona como protagonista y lo que hace en una linea (si dio su nombre, usalo tal cual)",
                "proyectos destacados: 3 a 6 casos (sn-card sn-card-h o sn-bento) con el problema, lo que hizo y el resultado; filtros (sn-chips) si hay varias disciplinas",
                "sobre mi corto (sn-split) con habilidades (sn-check)", "contacto directo: correo y redes (y un formulario corto opcional)"],
     "opcionales": ["trayectoria o experiencia (sn-linea)", "servicios que ofrece (sn-feature) sin precios inventados",
                    "herramientas en cinta (sn-cinta sn-cinta-suave)", "proceso de trabajo en seccion fija (sn-fija)",
                    "una frase grande y personal antes de los proyectos"],
     "evitar": "WhatsApp flotante, carrito, cifras infladas (\"1000 clientes\"), opiniones con estrellas, horarios, sn-abierto",
     "voz": "primera persona, cercana y concreta; nada de frases genericas como 'soluciones innovadoras'",
     "tonos": ["suave y minimalista", "oscuro y elegante", "claro y luminoso", "colorido, con contraste fuerte"],
     "temas": ["papel", "tinta", "grafito", "cobalto", "neon", "crema"],
     "heroes": [H_TIPO, H_CENTRO, H_DOS], "comps": ["pila", "mosaico", "collage", "arco"],
     "letras": ["editorial", "moderna", "elegante", "tecnica"],
     "marcas": [r"sn-card|sn-bento|sn-gallery"], "prohibidas": [r"sn-wa\b", r"sn-cart\b", r"sn-abierto", r"sn-estrellas"]},

    {"id": "gimnasio",
     "patron": r"gimnasio|gymnas|\bgym\b|crossfit|fitness|entrenamiento|entrenador personal|\bbox\b|boxeo|artes marciales|\byoga\b|pilates|calistenia|spinning",
     "nucleo": ["hero con la promesa y boton a la clase de prueba",
                "planes (sn-planes con data-sn-periodo mensual/anual; el mas elegido con sn-dest)",
                "horario semanal de clases (sn-tabla, o pestanas data-sn-tabs por dia) con sn-abierto",
                "formulario de clase de prueba (sn-form)"],
     "opcionales": ["comparador antes/despues de una transformacion (sn-comparar)", "entrenadores (sn-card sn-card-min) con su especialidad", "cifras (sn-cifras): socios, clases por semana, metros",
                    "transformaciones u opiniones (sn-carrusel)", "cinta con frases de energia (sn-cinta)",
                    "instalaciones en carril (sn-carril)", "preguntas frecuentes (sn-faq)"],
     "evitar": "carrito, galeria de fotos inventadas, tono suave o de spa",
     "voz": "frases cortas en imperativo y con energia (Entrena, Empieza hoy)",
     "tonos": ["colorido, con contraste fuerte", "oscuro y elegante", "oscuro y colorido"],
     "temas": ["energia", "selva", "neon", "grafito", "cobalto"],
     "heroes": [H_FULL, H_TIPO, H_DIAG, H_CENTRO], "comps": ["dato", "collage", "pila", "mosaico"],
     "letras": ["fuerte", "moderna", "tecnica"],
     "marcas": [r"sn-planes", r"sn-tabla|data-sn-tabs", r"sn-form"], "prohibidas": [r"sn-cart\b"]},

    {"id": "evento",
     "patron": r"\bbodas?\b|evento|fiesta|concierto|festival|conferencia|congreso|graduacion|cumpleanos|quinceanera|lanzamiento de|meetup|summit|wedding",
     "nucleo": ["hero con la FECHA grande y el lugar (composicion dato con la fecha o la cuenta regresiva)",
                "programa o agenda (sn-linea, o pestanas data-sn-tabs si hay varios dias)", "lugar y como llegar (sn-rows)",
                "entradas o confirmar asistencia (sn-planes sin data-sn-periodo, o sn-form)"],
     "opcionales": ["cuenta regresiva a la fecha (sn-cuenta)", "invitados, ponentes o artistas (sn-card sn-card-min)", "preguntas frecuentes (sn-faq)", "patrocinadores o datos en cinta (sn-cinta)",
                    "galeria de ediciones anteriores (sn-gallery)", "cifras (sn-cifras): asistentes, charlas, horas"],
     "evitar": "carrito, horario de atencion, sn-abierto, WhatsApp flotante (salvo que lo pida)",
     "voz": "invitacion calida y concreta: que, cuando, donde y por que ir",
     "tonos": TODOS_TONOS + ["oscuro y colorido"],
     "temas": ["neon", "vino", "floral", "papel", "energia", "noche", "crema"],
     "heroes": [H_CENTRO, H_FULL, H_TIPO, H_DIAG], "comps": ["dato", "arco", "collage", "foco"],
     "letras": ["editorial", "elegante", "fuerte", "divertida"],
     "marcas": [r"sn-linea|data-sn-tabs", r"sn-form|sn-planes"], "prohibidas": [r"sn-cart\b", r"sn-abierto"]},

    {"id": "belleza",
     "patron": r"barberia|peluqueria|\bsalon\b|\bspa\b|unas|estetica|maquillaje|pestanas|masajes|cejas|manicure|nail|barber",
     "nucleo": ["hero con sn-abierto y boton de reservar", "servicios con precios (sn-rows o sn-card)", "galeria de trabajos (sn-gallery)",
                "reservar por WhatsApp o formulario"],
     "opcionales": ["comparador antes/despues de un trabajo (sn-comparar)", "opiniones (sn-carrusel)", "equipo (sn-card sn-card-min)", "paquetes (sn-planes sin data-sn-periodo)",
                    "cinta con servicios (sn-cinta)", "preguntas frecuentes (sn-faq)"],
     "evitar": "planes mensual/anual, cifras de empresa, tono tecnico",
     "voz": "cuidada y cercana; habla del resultado que se lleva el cliente",
     "tonos": ["oscuro y elegante", "suave y minimalista", "claro y luminoso"],
     "temas": ["floral", "vino", "grafito", "bosque", "papel", "crema"],
     "heroes": [H_DOS, H_CENTRO, H_FULL], "comps": ["arco", "collage", "foco", "pila"],
     "letras": ["elegante", "editorial", "calida"],
     "marcas": [r"sn-gallery", r"sn-abierto"], "prohibidas": [r"data-sn-periodo"]},

    {"id": "salud",
     "patron": r"clinica|dentista|dental|odontolog|medic|doctor|salud|farmacia|veterinaria|fisioterapia|psicolog|nutricion|optica|laboratorio",
     "nucleo": ["hero con boton de pedir cita y sn-abierto", "tratamientos o especialidades (sn-card)", "equipo de profesionales (sn-card sn-card-min)",
                "pedir cita (sn-form con fecha data-sn-futuro)"],
     "opcionales": ["comparador antes/despues de un tratamiento (sn-comparar)", "preguntas frecuentes (sn-faq)", "seguros o metodos de pago en cinta suave (sn-cinta sn-cinta-suave)",
                    "horario y ubicacion (sn-rows)", "opiniones (sn-opiniones)", "como es la primera visita (sn-pasos)"],
     "evitar": "data-sn-3d, particulas, sn-aurora, entrada letras o maquina, tono alarmista",
     "voz": "tranquila y clara, sin jerga medica innecesaria",
     "tonos": ["claro y luminoso", "suave y minimalista"],
     "temas": ["salud", "bosque", "cobalto", "sobrio"],
     "heroes": [H_DOS, H_CENTRO, H_MALLA], "comps": ["dato", "mosaico", "web", "vidrio"],
     "letras": ["moderna", "clasica"], "entradas": ["palabras", "lineas"], "extras": ["sin extras de fondo", "ola (sn-ola) arriba de una seccion"],
     "marcas": [r"sn-form"], "prohibidas": [r"data-sn-3d", r"sn-particulas"]},

    {"id": "restaurante",
     "patron": r"restaurante|cafeteria|\bcafe\b|panaderia|pasteleria|heladeria|pizzeria|comida|cocina|parrilla|\bbar\b|bistro|sushi|tacos|food truck|reposteria",
     "nucleo": ["hero con un plato o bebida estrella, sn-flotante y sn-abierto", "carta por categorias con filtros y precios (sn-chips + sn-card)",
                "horario y ubicacion (sn-rows)", "reservas (sn-form) o pedido por WhatsApp"],
     "opcionales": ["historia del lugar (sn-split)", "plato estrella destacado (sn-card sn-card-color)", "opiniones (sn-carrusel)",
                    "cinta con frases del lugar (sn-cinta)", "galeria de platos con iconos (sn-gallery)", "preguntas frecuentes (sn-faq)"],
     "evitar": "planes mensual/anual, cifras de empresa, tono corporativo",
     "voz": "sensorial, con nombres de platos concretos y apetitosos",
     "tonos": ["claro y luminoso", "oscuro y elegante", "suave y minimalista"],
     "temas": ["crema", "tierra", "vino", "grafito", "papel"],
     "heroes": [H_DOS, H_CENTRO, H_FULL], "comps": ["collage", "pila", "arco", "foco", "mancha"],
     "letras": ["calida", "editorial", "elegante", "clasica"],
     "marcas": [r"data-sn-filtro|sn-chips", r"sn-abierto"], "prohibidas": [r"data-sn-periodo"]},

    {"id": "tienda",
     "patron": r"tienda|catalogo|boutique|ropa|perfum|joyer|cosmetic|zapat|accesorio|e-?commerce|vender productos|\bshop\b|\bstore\b",
     "nucleo": ["hero con el producto estrella y su precio", "catalogo con filtros (sn-chips) y carrito (data-sn-add + sn-cart)",
                "beneficios: envio, cambios y pago seguro (sn-feature)"],
     "opcionales": ["cuenta regresiva de la oferta del momento (sn-cuenta)", "coleccion destacada (sn-bento)", "opiniones (sn-carrusel)", "cinta con la oferta del momento (sn-cinta)",
                    "preguntas frecuentes (sn-faq)", "newsletter con descuento (sn-banda)"],
     "evitar": "horarios de clases, planes mensual/anual",
     "voz": "directa y deseable, que dan ganas de comprar; precios claros",
     "tonos": TODOS_TONOS,
     "temas": ["papel", "crema", "pastel", "grafito", "vino", "cobalto"],
     "heroes": [H_DOS, H_FULL, H_DIAG], "comps": ["foco", "pila", "collage", "arco"],
     "letras": ["moderna", "editorial", "elegante", "fuerte"],
     "marcas": [r"data-sn-add", r"sn-cart\b"], "prohibidas": [r"data-sn-periodo"]},

    {"id": "turismo",
     "patron": r"hotel|hostal|turismo|\btours?\b|viaje|cabana|playa|\bsurf|resort|airbnb|alojamiento|glamping|excursion",
     "nucleo": ["hero a pantalla completa con el destino", "habitaciones, tours o planes con precio (sn-card)",
                "ubicacion y como llegar (sn-rows)", "reserva con fechas (sn-form con data-sn-futuro y data-sn-despues)"],
     "opcionales": ["galeria (sn-gallery)", "opiniones (sn-carrusel)", "actividades en carril (sn-carril)", "preguntas frecuentes (sn-faq)",
                    "cifras (sn-cifras): huespedes, playas, anos"],
     "evitar": "planes mensual/anual, tono corporativo",
     "voz": "evocadora, que se sienta el lugar",
     "tonos": ["claro y luminoso", "oscuro y elegante", "suave y minimalista"],
     "temas": ["oceano", "tierra", "bosque", "tinta", "crema"],
     "heroes": [H_FULL, H_MALLA, H_CENTRO], "comps": ["vidrio", "arco", "collage", "foco"],
     "letras": ["elegante", "calida", "editorial", "moderna"],
     "marcas": [r"sn-form"], "prohibidas": [r"data-sn-periodo"]},

    {"id": "educacion",
     "patron": r"\bcurso|academia|escuela|clases de|tutor|bootcamp|taller de|universidad|colegio|aprende|capacitacion|course|academy",
     "nucleo": ["hero con el resultado que consigue el alumno", "temario (sn-faq como acordeon, o sn-pasos)",
                "precio e inscripcion (sn-planes)", "formulario de inscripcion (sn-form)"],
     "opcionales": ["instructor (sn-split)", "testimonios (sn-opiniones)", "cifras (sn-cifras): alumnos, horas, proyectos",
                    "beneficios (sn-bento)", "horarios o modalidades en pestanas (data-sn-tabs)"],
     "evitar": "carrito, WhatsApp flotante sin pedirlo, sn-abierto",
     "voz": "motivadora y concreta: que vas a saber hacer al terminar",
     "tonos": ["claro y luminoso", "colorido, con contraste fuerte", "suave y minimalista"],
     "temas": ["cobalto", "tecno", "crema", "salud", "pastel"],
     "heroes": [H_DOS, H_FULL, H_MALLA, H_TIPO], "comps": ["dato", "mosaico", "cel", "collage"],
     "letras": ["moderna", "calida", "divertida"],
     "marcas": [r"sn-faq|sn-pasos", r"sn-form"], "prohibidas": [r"sn-cart\b"]},

    {"id": "app",
     "patron": r"\bapp\b|aplicacion|software|saas|plataforma|startup|herramienta digital|extension|\bia\b|inteligencia artificial|landing",
     "nucleo": ["hero con boton de descargar o probar gratis", "beneficios (sn-bento o sn-feature)", "como funciona (sn-pasos o data-sn-tabs)",
                "planes (sn-planes)", "preguntas frecuentes (sn-faq)"],
     "opcionales": ["cifras (sn-cifras): usuarios, tiempo ahorrado", "opiniones (sn-opiniones)", "integraciones en cinta (sn-cinta)",
                    "comparacion con la competencia (sn-tabla)", "seccion fija con el flujo (sn-fija)"],
     "evitar": "WhatsApp flotante, sn-abierto, carrito",
     "voz": "clara y segura; beneficios antes que funciones",
     "tonos": ["claro y luminoso", "oscuro y colorido", "colorido, con contraste fuerte", "suave y minimalista"],
     "temas": ["tecno", "noche", "neon", "tinta", "cobalto"],
     "heroes": [H_FULL, H_MALLA, H_DOS, H_CENTRO], "comps": ["cel", "web", "dato", "vidrio"],
     "letras": ["tecnica", "moderna"],
     "marcas": [r"sn-planes", r"sn-faq"], "prohibidas": [r"sn-wa\b", r"sn-abierto"]},

    {"id": "profesional",
     "patron": r"abogad|bufete|contador|contab|consultor|asesor|finanz|seguros|inmobiliaria|notaria|arquitect|ingenier|despacho|agencia de",
     "nucleo": ["hero sobrio con boton de agendar una consulta", "servicios (sn-feature)", "por que elegirnos o como trabajamos (sn-pasos)",
                "contacto con formulario (sn-form)"],
     "opcionales": ["cifras (sn-cifras): anos, casos, clientes", "equipo (sn-card sn-card-min)", "opiniones (sn-opiniones)",
                    "preguntas frecuentes (sn-faq)", "llamada final en banda de color (sn-banda)"],
     "evitar": "data-sn-3d, particulas, sn-aurora, entrada letras o maquina, tono exagerado",
     "voz": "profesional y concreta, sin promesas exageradas",
     "tonos": ["suave y minimalista", "claro y luminoso", "oscuro y elegante"],
     "temas": ["sobrio", "cobalto", "papel", "tinta"],
     "heroes": [H_DOS, H_CENTRO, H_TIPO], "comps": ["dato", "web", "mosaico", "vidrio"],
     "letras": ["clasica", "elegante", "editorial", "moderna"], "entradas": ["palabras", "lineas", "cortina lineas"],
     "extras": ["sin extras de fondo", "patron de puntos (sn-fondo-puntos) en una seccion"],
     "marcas": [r"sn-form"], "prohibidas": [r"data-sn-3d", r"sn-particulas"]},
]
_POR_ID = {r["id"]: r for r in RECETAS}


def activo() -> bool:
    return os.environ.get("SOVNODE_RECETAS", "1") != "0"


def _simple(t: str) -> str:
    t = unicodedata.normalize("NFKD", str(t or "").lower())
    return "".join(c for c in t if not unicodedata.combining(c))


def solo_pedido(user_input: str) -> str:
    """El texto del usuario, sin bloques que SovNode agrega despues (plugins, adjuntos, direccion)."""
    t = str(user_input or "")
    m = re.search(r"\n\s*\[(?:PLUGINS|ARCHIVO ADJUNTO|DIRECCION|DESIGN|imagenes del usuario)", t, re.I)
    return t[:m.start()] if m else t[:600]


def detectar(user_input: str):
    """La receta que corresponde al pedido (la primera que coincide: de la mas especifica a la mas general), o None."""
    if not activo():
        return None
    t = _simple(solo_pedido(user_input))
    for r in RECETAS:
        if re.search(r["patron"], t):
            return r
    return None


def por_id(ident: str):
    return _POR_ID.get(ident)


def texto(receta, opcionales, en: bool = False) -> str:
    """Las instrucciones cortas de la receta para el pedido (en espanol: el modelo las entiende igual y asi no hay dos copias)."""
    nuc = "; ".join("%d) %s" % (i + 1, x) for i, x in enumerate(receta["nucleo"]))
    return ("RECETA «%s» (lo que esta pagina necesita; el pedido del usuario manda si pide otra cosa): secciones en este orden aproximado: %s; "
            "agrega tambien: %s; NO pongas: %s; voz del texto: %s" % (receta["id"], nuc, " y ".join(opcionales), receta["evitar"], receta["voz"]))


def revisar(html: str, ident: str) -> dict:
    """Para el banco de pruebas: cuantas marcas de la receta aparecen y cuantas cosas prohibidas se colaron."""
    r = _POR_ID.get(ident)
    if not r:
        return {}
    h = str(html or "")
    tiene = [p for p in r.get("marcas", []) if re.search(p, h)]
    colado = [p for p in r.get("prohibidas", []) if re.search(p, h)]
    return {"marcas": len(tiene), "de": len(r.get("marcas", [])), "faltan": [p for p in r.get("marcas", []) if p not in tiene], "coladas": colado}
