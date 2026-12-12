"""Carril de PROYECTO: pedidos grandes de crear algo desde cero (juego, app) en ~1 llamada.

Idea: el modelo escribe un plan corto (motor + piezas) y enseguida el codigo completo, todo en la MISMA respuesta.
Python revisa gratis (sintaxis, nombres sin definir, imports, ejecucion sin ventana) y solo si algo falla
hace UNA segunda llamada con el error exacto. Apagar: SOVNODE_PROJECT_LANE=0 (por defecto apagado en esta copia).
Funciones puras (sin red) para poder probarlas sin gastar API.
"""
import ast
import difflib
import importlib.util
import os
import re
import json   # 11-dic: recientes del diseno
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from typing import Dict, List, Optional, Tuple

_GRANDE_RE = re.compile(
    r"pygame|\bjueg\w+|videojuego|video ?game|\b3d\b|tycoon|p[oó]ker|poker|blackjack|ajedrez|chess|plataformas?\b|shooter|"
    r"\brpg\b|simulador|simulator|\bfps\b|aplicaci[oó]n|\bapp\b|editor|dashboard|"
    r"p[aá]gina\b|sitio web|website|web ?page|\bweb\b|landing|portafolio|portfolio|\bhtml\b|panel de|calculadora|tkinter|"
    r"animaci[oó]n|simulaci[oó]n|f[ií]sicas?\b|canvas|three\.?js|webgl|simulation|single-file|interactive|"
    r"\bgames?\b|application|calculator|animation|physics|platformer|web ?app|\bsite\b", re.IGNORECASE)
_CREAR_RE = re.compile(r"\b(crea|crear|crees?|cr[eé]ame|hazme|haz|hagas|hacer|armame|programame|desarrolla|elabora|genera|generar|construye|construir|escribe|escribir|dise[nñ]a|"
                       r"make|create|build|generate|write|design|develop|craft|code (?:me|a|an)|program (?:me|a|an))\b", re.IGNORECASE)
_ARCHIVO_RE = re.compile(r"[\w.-]+\.(?:py|pyw|js|html?|css|json|md|txt)\b", re.IGNORECASE)
_EDITAR_RE = re.compile(r"\b(arregla\w*|corrig\w*|bug|fix\w*|modifica\w*|cambia\w*|a[nñ]ade|agrega\w*|mejora\w*|optimiza\w*|refactor\w*|"
                        r"repair\w*|correct (?:the|this|it|my)|modif\w*|chang\w*|add|improv\w*|optimi[sz]\w*|updat\w*|tweak\w*|adjust\w*)\b",
                        re.IGNORECASE)

SYSTEM_ES = (
    "Eres un programador experto. El usuario pide crear un programa COMPLETO desde cero. Responde en este orden exacto:\n"
    "1) PLAN: de 3 a 6 lineas cortas: el motor/libreria elegido y por que (si pide 3D real, elige un motor 3D que se instale con pip, "
    "por ejemplo ursina o panda3d, no simules 3D con pygame), las piezas principales y como se controla. Nada mas.\n"
    "2) El programa completo en UN solo archivo con este formato exacto:\nFILE: <nombre>.py\n```python\n<codigo completo>\n```\n"
    "3) RESUMEN FINAL para el usuario: SOLO 2 vinetas cortas (cada una empieza con '- '), sin titulo: (a) lo que quedo simple, de ejemplo o inventado (se honesto: si usaste cifras, nombres o testimonios de ejemplo, dilo claramente) y los controles si es un juego; (b) una sugerencia concreta de siguiente mejora. SovNode agrega solo el titulo, lo que contiene y como abrirlo.\n"
    "Reglas: el codigo debe ser COMPLETO y ejecutable (sin '...', sin TODO, sin partes por rellenar); implementa TODO lo que pidio el usuario, "
    "incluidos oponentes, reglas, interfaz y controles; no hay limite de entidades ni de funciones. No dejes nombres sin definir ni imports que falten. "
    "Si el proyecto tiene logica de reglas (por ejemplo evaluar manos de cartas), escribela con cuidado y revisa los casos limite. "
    "Nunca uses voseo. "
    "Si usas Ursina: los UNICOS modelos integrados son 'cube', 'sphere', 'quad', 'plane', 'circle', 'diamond', 'icosphere', 'arrow', 'line', "
    "'wireframe_cube', 'wireframe_quad' y 'sky_dome' (NO existen 'cylinder' ni 'torus'; una mesa se hace con un 'cube' o 'circle' escalado); "
    "la fuente por defecto NO dibuja simbolos Unicode como los palos de las cartas, usa letras o colores. En Ursina color.rgb() y color.rgba() usan valores de 0 a 1 (con 0-255 todo sale blanco): para 0-255 usa color.rgb32(r,g,b) o color.rgba32(r,g,b,a)."
)
SYSTEM_EN = (
    "You are an expert programmer. The user asks for a COMPLETE program built from scratch. Reply in exactly this order:\n"
    "1) PLAN: 3 to 6 short lines: the chosen engine/library and why (for real 3D pick a pip-installable 3D engine such as ursina or panda3d, "
    "do not fake 3D with pygame), the main pieces and the controls. Nothing else.\n"
    "2) The whole program in ONE file in this exact format:\nFILE: <name>.py\n```python\n<full code>\n```\n"
    "3) FINAL SUMMARY for the user: ONLY 2 short bullets (each starting with '- '), no title: (a) what is simple, sample or made-up (be honest: if you used sample numbers, names or testimonials, say so clearly) and the controls if it is a game; (b) one concrete next-improvement suggestion. SovNode adds the title, what it contains and how to open it by itself.\n"
    "Rules: the code must be COMPLETE and runnable (no '...', no TODO, nothing left to fill in); implement EVERYTHING the user asked for, "
    "including opponents, rules, UI and controls; there is no limit on entities or functions. Leave no undefined names or missing imports. "
    "If there is rules logic (for example card-hand evaluation) write it carefully and check edge cases. "
    "If you use Ursina: the ONLY built-in models are 'cube', 'sphere', 'quad', 'plane', 'circle', 'diamond', 'icosphere', 'arrow', 'line', "
    "'wireframe_cube', 'wireframe_quad' and 'sky_dome' (there is NO 'cylinder' or 'torus'; build a table from a scaled 'cube' or 'circle'); "
    "the default font does NOT draw Unicode symbols such as card suits, use letters or colors. In Ursina color.rgb() and color.rgba() take values from 0 to 1 (0-255 makes everything white): for 0-255 use color.rgb32(r,g,b) or color.rgba32(r,g,b,a)."
)


# ---- CAPA 1 de comprension: normalizar el texto (sin tildes, sin letras repetidas, tolera errores de ortografia) ----
_VOCAB = (
    "crea crear crees cree creame hazme haz hagas hacer genera generar construye construir escribe escribir disena disenar "
    "armame programame desarrolla elabora prepara monta quiero necesito dame ponme pone make create build generate write "
    "juego juegos videojuego jueguito pagina web sitio landing portafolio portfolio aplicacion calculadora dashboard simulacion "
    "simulador animacion fisica fisicas ajedrez poker blackjack tycoon shooter plataformas pygame tkinter canvas editor "
    "mejora mejorar mejorala agrega agregale cambia cambiar modifica redisena rediseno optimiza anade arregla corrige "
    "design develop craft game games page website application calculator animation physics simulation platformer "
    "improve change modify update redesign optimize optimise repair explain"
).split()
_ABREV = {"q": "que", "k": "que", "pa": "para", "xq": "porque", "pq": "porque", "porfa": "por favor", "pls": "please", "x": "por",
          "kiero": "quiero", "krear": "crear", "jwego": "juego"}
_PROTEGIDAS = {"hace", "haces", "hacen", "hacia", "creo", "creen", "crean", "pase", "pasa", "paso", "pone", "poner", "mejor", "mejores"}


def normalizar(texto: str) -> str:
    """minusculas, sin tildes, 'creaaa' -> 'crea', abreviaturas comunes y palabras casi iguales al vocabulario ('pajina' -> 'pagina')."""
    t = unicodedata.normalize("NFD", str(texto or ""))
    t = "".join(c for c in t if unicodedata.category(c) != "Mn").lower()
    t = re.sub(r"(.)\1{2,}", r"\1", t)
    partes = re.split(r"(\s+)", t)
    out = []
    for w in partes:
        if not w or w.isspace():
            out.append(w); continue
        nucleo = w.strip(".,;:!?¿¡()\"'")
        if nucleo in _ABREV:
            out.append(w.replace(nucleo, _ABREV[nucleo], 1)); continue
        if len(nucleo) >= 4 and nucleo.isalpha() and nucleo not in _VOCAB and nucleo not in _PROTEGIDAS:
            m = difflib.get_close_matches(nucleo, _VOCAB, n=1, cutoff=0.8)
            if m and abs(len(m[0]) - len(nucleo)) <= 2:
                out.append(w.replace(nucleo, m[0], 1)); continue
        out.append(w)
    return "".join(out)


_NOCREAR_RE = re.compile(r"\b(explic(?:a\w*|ar\w*|o|acion\w*)|que es|que son|que significa|que hace|para que sirve|como funciona|como (?:se )?(?:hago|hace|puedo|usa)|como hacer|"
                         r"por que|cual es|cuanto|cuando|resum\w*|traduc\w*|ideas?|dime|cuentame|diferencia|ayudame a entender|entender|entiendo|"
                         r"explain\w*|what is|what are|what's|whats|what does|what do|what is it for|how does|how do (?:i|you|we)|how can (?:i|you|we)|how to|"
                         r"why|which is|which one|how much|how many|when (?:is|was|did|does|do|will|should)|summar\w*|translat\w*|tell me|difference|"
                         r"help me understand|understand)\b")
# saludos y agradecimientos (charla): no frenan un pedido de crear ("hola, crea un juego"), pero un mensaje con ellos no se manda al clasificador
_SALUDO_RE = re.compile(r"\b(gracias|hola|buenas|thanks|thank you|thx|hello|hi|hey)\b")
_CREAR_DEBIL_RE = re.compile(r"\b(quiero|necesito|dame|ponme|pone|pon|armame|arma|desarrolla|elabora|prepara|monta|programame|"
                             r"i want|i need|give me|i'd like|i would like|i wanna|prepare|set up|put together)\b")


def parece_pedido(user_input: str) -> bool:
    """Heuristica barata: texto que podria ser un pedido de hacer/cambiar algo aunque la lista de palabras no lo reconozca (se confirma con el clasificador)."""
    raw = str(user_input or "")
    if "[ARCHIVO ADJUNTO" in raw.upper():
        return False
    t = normalizar(raw).strip()
    n = len(t.split())
    if n < 3 or n > 80 or len(t) > 1200:
        return False
    if _NOCREAR_RE.search(t) or _SALUDO_RE.search(t) or _EDIT_BUG_RE.search(t):
        return False
    if re.match(r"^(que|como|cual|cuales|por que|cuanto|cuando|donde|quien|puedes explicar|sabes|"
                r"what|how|which|why|when|where|who|can you explain|do you know)\b", t):
        return False
    return True


_SEGUIMIENTO_RE = re.compile(r"^(ok|okay|vale|bueno|listo|perfecto|dale|genial|ahora|y ahora|y si|pero|"
                            r"good|great|perfect|cool|nice|now|and now|what if|but)\b|"
                            r"\b(que sea|que se vea|hazlo|hazla|ponlo|ponla|pasalo|pasala|conviertelo|convertilo|cambialo|cambiala|"
                            r"mejoralo|mejorala|agregale|ponle|quitale|tambien|otra vez|de nuevo|lo mismo|esa pagina|ese juego|eso|"
                            r"make it|make them|let it|turn it into|convert it|change it|improve it|add to it|remove|also|again|the same|"
                            r"that page|that game|this page|this game)\b")
_OBJETO_NUEVO_RE = re.compile(r"\b(un|una|otro|otra)\s+(juego|pagina|sitio|app|aplicacion|programa|calculadora|dashboard|landing)\b|"
                              r"\b(a|an|another|new)\s+(game|page|site|website|web ?page|app|application|program|calculator|dashboard|landing)\b")


def es_seguimiento(user_input: str) -> bool:
    """Mensaje corto que habla de lo que SovNode acaba de hacer ('ok, quiero que sea 3D', 'ahora ponle musica'), sin pedir algo nuevo."""
    raw = str(user_input or "")
    if "[ARCHIVO ADJUNTO" in raw.upper():
        return False
    t = normalizar(raw).strip()
    if len(t.split()) > 14 or len(t.split()) < 2:
        return False
    if _OBJETO_NUEVO_RE.search(t) or _NOCREAR_RE.search(t) or _SALUDO_RE.search(t):
        return False
    return bool(_SEGUIMIENTO_RE.search(t))


def posible_seguimiento(user_input: str) -> bool:
    """Mensaje corto que PODRIA ser un seguimiento aunque la lista de palabras no lo reconozca ('en 3D', 'mas grande'). Se confirma con el clasificador."""
    raw = str(user_input or "")
    if "[ARCHIVO ADJUNTO" in raw.upper():
        return False
    t = normalizar(raw).strip()
    n = len(t.split())
    if n < 2 or n > 14 or _NOCREAR_RE.search(t) or _SALUDO_RE.search(t) or _EDIT_BUG_RE.search(t):
        return False
    return not re.match(r"^(que|como|cual|cuales|por que|cuanto|cuando|donde|quien)\b", t)


_RE_3D = re.compile(r"\b3d\b|tres dimensiones|tridimensional|three\.?js|webgl")

PISTA_3D_WEB = (
    "\n[BASE 3D PARA PAGINAS WEB] El usuario quiere 3D REAL en una pagina HTML. Reglas tecnicas (no cambian segun el tema; el diseno y los detalles los decides tu):\n"
    "1) Un solo archivo. Carga three.js con <script src=\"https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js\"></script>. "
    "En r128 NO existen OrbitControls, GLTFLoader ni FontLoader sin otro script: si quieres orbitar la camara, escribe tu propio control con el mouse (yaw/pitch/distancia y rueda).\n"
    "2) El estado del mundo es 3D de verdad: cada objeto o punto simulado tiene x, y, z (y su posicion anterior px, py, pz si usas Verlet). "
    "El eje Y es la ALTURA: la gravedad actua SOLO sobre Y, el suelo es un plano a una altura Y fija y el objeto se mueve libremente en X y Z. "
    "Prohibido reutilizar una simulacion 2D dibujando su 'y' como profundidad Z: eso hace que el objeto se trabe, se arrastre solo y no tenga libertad.\n"
    "3) Si hay fisica (gelatina, tela, cuerpo blando): reticula de puntos en 3D (por ejemplo 4x4x4 o la forma que necesite el objeto) con resortes estructurales y de cizalla, "
    "integracion Verlet con amortiguacion, limite de velocidad, colision con el suelo con friccion y rebote, y limites amplios del mapa (no paredes invisibles cerca). "
    "Empieza en reposo un poco sobre el suelo. Sin fuerzas fantasma: si nadie lo toca, solo cae por la gravedad y se asienta.\n"
    "4) La malla visible sigue a los puntos: actualiza los vertices desde la simulacion (interpolando o pegando cada vertice al punto mas cercano) y recalcula normales. "
    "La forma debe corresponder al sujeto pedido (si es una cuna, una cuna; no una losa o una caja).\n"
    "5) Interaccion: arrastrar sobre el objeto lo agarra (raycaster, mover el punto agarrado sobre un plano que mira a la camara); arrastrar en el fondo orbita la camara. No mezcles ambos.\n"
    "6) Calidad: luz ambiente + direccional con sombras, materiales con roughness, fondo/niebla coherentes, renderer.setPixelRatio, manejo de resize, "
    "requestAnimationFrame con dt limitado a 1/30 s, y un unico bucle (actualizar fisica, actualizar mallas, renderizar).\n"
    "7) Antes de escribir, revisa mentalmente: (a) gravedad solo en Y, (b) todo punto tiene z, (c) hay suelo, (d) nada se mueve sin una fuerza, (e) ninguna clase de three.js que no exista en r128. "
    "En el RESUMEN FINAL di con honestidad que no pudiste ejecutarlo ni verlo.\n"
)


_RE_3D_REAL = re.compile(r"\b(modelo|model|escena|render\w*|realista|three\.?js|webgl|maqueta|girar|rotar|orbitar)\b")
_RE_3D_CSS = re.compile(r"\b(css|efectos?|tarjetas?|botones?|boton|hover|transform\w*|perspectiva|titulos?|texto|logo|iconos?|menu)\b")


def es_pedido_3d(user_input: str) -> bool:
    """3D real (escena three.js). Un 'efecto 3D' en tarjetas/botones/CSS no cuenta."""
    t = normalizar(user_input)
    if es_pedido_natura(user_input):   # escena de naturaleza: la maneja NATURA, no la caja S3D
        return False
    if not _RE_3D.search(t):
        return False
    # "tarjeta/boton/texto" suelto no vuelve CSS a un MODELO 3D: si hay senales de 3D real (modelo, escena, render, three...) cuenta como 3D (29-nov)
    return not _RE_3D_CSS.search(t) or bool(_RE_3D_REAL.search(t))


_RE_THREE_PROPIO = re.compile(r"import ?map|es module|\bmodule\b|\br1[3-9]\d\b|three@|esm\.sh|unpkg|jsdelivr")


def usuario_fija_three(user_input: str) -> bool:
    return bool(_RE_THREE_PROPIO.search(str(user_input or "").lower()))


PISTA_3D_PROPIA = (
    "\n[BASE 3D PARA PAGINAS WEB] El usuario pidio 3D real y fijo su propia version/forma de cargar three.js: SIGUE SU ESPECIFICACION al pie de la letra "
    "(version, import map, modulos). Reglas tecnicas que si aplican siempre: estado 3D real x,y,z (gravedad solo en el eje vertical Y, suelo a altura fija, "
    "nunca una simulacion 2D con su 'y' dibujada como profundidad), sin fuerzas fantasma, malla que sigue a la simulacion y forma fiel al sujeto, "
    "agarrar el objeto distinto de orbitar la camara, un unico bucle con requestAnimationFrame y dt limitado, resize. "
    "Si la especificacion es demasiado grande para caber completa en una respuesta, entrega una version que FUNCIONE de principio a fin con las piezas mas importantes "
    "y dilo con honestidad en el RESUMEN FINAL (que quedo fuera). No dejes codigo cortado ni funciones vacias. En el RESUMEN FINAL di que no pudiste ejecutarlo.\n"
)


GUIA_MODELADO = (
    "\n[MODELADO DE FORMAS] Como construir el sujeto para que se vea como lo pedido (vale para cualquier tema):\n"
    "0) RECONOCIBLE A LA PRIMERA: lo que hace reconocible a un animal, personaje u objeto es su SILUETA DE PERFIL y 3-5 rasgos distintivos. "
    "En el PLAN escribe una linea 'RASGOS:' con esos rasgos tal como se ven de perfil (forma de la cabeza y su angulo con el cuerpo, apendices, cola, proporciones). "
    "El PRIMER punto de la lista CALIDAD es: 'se reconoce como <sujeto> a primera vista, de perfil'.\n"
    "0b) SILUETA PRIMERO: dibuja el contorno de perfil como THREE.Shape (30 a 80 puntos en el plano X-Y, con los RASGOS bien marcados) y dale volumen con "
    "ExtrudeGeometry (depth = grosor del cuerpo, bevelEnabled con bevelSize y bevelThickness grandes y bevelSegments 6-10 para que quede redondeado, centrada en Z), "
    "o, si el sujeto es tubular, un tubo cuya curva central va en el plano X-Y. Los detalles (ojos, aletas, crestas) se agregan despues sobre esa silueta.\n"
    "0c) CAMARA Y PLANO: la camara mira a lo largo del eje Z, asi que todo lo que define la forma (curvas en S, espirales, angulo de la cabeza, hocico hacia adelante) "
    "va en X-Y; una curva hecha en Z no se ve de frente. Muestra los animales de perfil.\n"
    "0d) COLOR: transmission alta oscurece y vuelve gris o verde el objeto sobre fondos claros; para gelatina usa transmission <= 0.3 (o MeshStandardMaterial "
    "transparente con opacity 0.85) y comprueba que el color visible sea el pedido.\n"
    "1) En el PLAN, lista las PARTES del sujeto con su tamano relativo (en fracciones del alto total) y su posicion y orientacion respecto a la parte que las sostiene "
    "(ej.: 'cabeza 0.25 del alto, inclinada 40 grados hacia adelante; hocico 1/3 de la cabeza, sobre el eje frontal de la cabeza'). La lista CALIDAD sale de aqui.\n"
    "2) Una funcion por parte (buildBody, buildHead, buildFin...) que crea la malla en coordenadas LOCALES. Jerarquia con THREE.Group: raiz -> cuerpo -> cabeza -> hocico/ojos; "
    "cada parte es HIJA de la parte a la que se une, con su pivote en la union. Asi nada flota ni se separa cuando el cuerpo se mueve.\n"
    "3) Formas organicas: no apiles esferas ni uses conos o cilindros tal cual. Cuerpos, cuellos, colas, tentaculos: TubeGeometry a lo largo de una CatmullRomCurve3 con radio variable "
    "(o una malla propia de anillos sobre la curva). Cabezas y bulbos: SphereGeometry deformada (escala no uniforme o vertices desplazados) o LatheGeometry con un perfil. "
    "Aletas, alas, hojas, orejas: ShapeGeometry o ExtrudeGeometry delgada con contorno curvo (no conos). Ojos: esfera chica con pupila, apenas hundida en la superficie, del lado que mira la camara.\n"
    "4) Uniones: cada parte se solapa un poco con la que la sostiene (sin huecos visibles) y los materiales combinan entre partes. Lo que apunta 'hacia adelante' usa el eje frontal de su padre, no el eje Y del mundo.\n"
    "5) Curvas (S, espirales, arcos): calcula sus puntos con una funcion clara y comprueba con numeros: alto frente a ancho, que la curva se vea (amplitud suficiente) y que el punto mas bajo quede justo sobre el suelo, no hundido.\n"
    "6) Fisica con partes: la simulacion mueve puntos de un ESQUELETO (la curva central); las mallas se reconstruyen o deforman siguiendo esos puntos y las partes hijas se recolocan cada frame "
    "desde el punto del esqueleto al que pertenecen. Nunca resortes sueltos por pieza. Arrastrar tira de un punto del esqueleto unido a sus vecinos, asi el cuerpo se dobla sin romperse.\n"
    "7) Encuadre: la camara apunta al centro de la caja del sujeto y lo muestra entero con margen; el sujeto apoyado en el suelo.\n"
    "8) Antes de entregar, repasa la lista CALIDAD contra tu codigo: cada parte pedida existe, se ve desde la camara, tiene el tamano y la orientacion del PLAN y esta unida.\n"
)


# ---------------------------------------------------------------------------------------------------------------
# CAJA DE HERRAMIENTAS S3D (28-nov): libreria JavaScript probada (src/core/sovnode3d.js) que SovNode INSERTA sola en la
# pagina. Al prompt solo va la lista de funciones. Escena, luces, mesa, perfil->volumen, tubos, ojos, aletas, materiales,
# uniones, apoyo, encuadre, fisica de gelatina sin piezas sueltas y medidas (que el revisor pasa a los ojos).
# ---------------------------------------------------------------------------------------------------------------
_S3D_INI, _S3D_FIN = "/* SOVNODE3D v1", "/* /SOVNODE3D */"
PISTA_3D_S3D = (
    "\n[BASE 3D PARA PAGINAS WEB] El usuario quiere 3D REAL en una pagina HTML. Un solo archivo. Carga three.js con un import map "
    "(\"three\": \"https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js\") y escribe tu codigo en <script type=\"module\"> "
    "que empiece con: import * as THREE from 'three';  Estado 3D real (x, y, z; gravedad solo en Y; la mesa es el suelo en y=0). "
    "Agarrar el objeto es distinto de orbitar la camara. En el RESUMEN FINAL di con honestidad que no pudiste verlo funcionando.\n"
)
API_S3D = (
    "\n[CAJA DE HERRAMIENTAS S3D] S3D NO es una libreria externa ni un CDN: es codigo local de SovNode que se pega DENTRO de tu mismo archivo "
    "(cuenta como codigo tuyo), asi que se usa aunque el usuario diga 'sin otras librerias' / 'no other libraries' / 'single file'. "
    "Es OBLIGATORIO en esta pagina: la escena se crea con S3D.escena, el cuerpo principal con S3D.volumenPorPartes (animales, criaturas, personajes) o S3D.cuerpoDePerfil (objetos rigidos con silueta), "
    "los ojos con S3D.ojo y la fisica con S3D.gelatina. Esta probada; lo que escribas a mano en su lugar sale peor. "
    "S3D YA EXISTE en la pagina: NO la declares (nada de 'const S3D ='), NO la copies ni la reescribas: solo llama a S3D.* despues del import de THREE.\n"
    "- const E = S3D.escena({contenedor:'#stage', fondo:'#f4f1ec', mesa:true}) -> {scene, camera, renderer, root, loop(fn), encuadrar(obj, margen)}. "
    "Incluye luces, sombras, mesa blanca (su cara de arriba en y=0) y resize. Pon tu sujeto dentro de E.root.\n"
    "- S3D.material(tipo, color): tipo 'gelatina' | 'plastico' | 'mate' | 'metal' | 'vidrio' | 'brillo' | 'piel'.\n"
    "  PARA ANIMALES REALES (elefante, rinoceronte, hipopotamo, perro...) USA 'piel': S3D.material('piel', '#8a9aa8', {arrugas:0.7, relieve:0.1}) "
    "-> arrugas, poros y sombra en los pliegues, como piel de verdad. Ajusta: arrugas 0-1 (elefante 0.7, perro 0.2), escala 2-6 (mas alto = arrugas mas finas). "
    "NO uses 'gelatina' para un animal que debe parecer real: se ve plastilina. Los ojos y colmillos van con material liso ('plastico').\n"
    "- S3D.cuerpoDePerfil(puntos, {grosor, redondeo, material | color}) -> Mesh. puntos = SILUETA DE PERFIL [[x,y],...] (12 a 40 puntos en orden alrededor del contorno, "
    "en el plano X-Y que ve la camara; se suaviza sola) con volumen redondeado en Z. Es la BASE de animales, personajes y objetos: dibuja ahi los RASGOS (cabeza, hocico, panza, crestas).\n"
    "- S3D.volumenPorPartes(partes, {fusion:0.25, detalle:64, material | color}) -> Mesh. ES LA MEJOR OPCION PARA ANIMALES, CRIATURAS Y PERSONAJES: describes el cuerpo con PIEZAS 3D simples y la caja las FUNDE en un volumen suave y redondo (panza, patas con volumen, cabeza, trompa), no en una silueta plana. "
    "Ejes: X hacia adelante (el animal mira a +X), Y arriba, Z hacia la camara. Piezas: {elip:[x,y,z], radios:[rx,ry,rz], angulo:grados} (cuerpo, cabeza, panza, orejas) y {tubo:[[x,y,z],...], radio:r, radioFin:r2} (patas, cuello, trompa, cola, hocico). "
    "sim:true repite la pieza al otro lado (z -> -z): orejas, colmillos, brazos. resta:true QUITA material (boca, huecos). Las piezas finas (cola, colmillos) con radio >= 0.05 y fusion baja; para detalles de otro color crea otra malla con volumenPorPartes y otro material. "
    "Las 4 patas: dos tubos verticales en z=+0.45 y dos en z=-0.45, escalonados en x (asi se ven las cuatro de perfil), radio 0.25-0.32. Ejemplo (perro de perfil, alto ~2): "
    "S3D.volumenPorPartes([{elip:[0,1.2,0],radios:[1.0,0.55,0.5]},{elip:[1.05,1.55,0],radios:[0.45,0.4,0.38],angulo:-10},{elip:[1.5,1.4,0],radios:[0.3,0.18,0.18]},{elip:[0.95,1.95,0.3],radios:[0.1,0.25,0.08],sim:true},"
    "{tubo:[[-0.6,1.0,0.3],[-0.6,0.15,0.3]],radio:0.18},{tubo:[[-0.3,1.0,-0.3],[-0.3,0.15,-0.3]],radio:0.18},{tubo:[[0.6,1.0,0.3],[0.6,0.15,0.3]],radio:0.16},{tubo:[[0.9,1.0,-0.3],[0.9,0.15,-0.3]],radio:0.16},{tubo:[[-0.95,1.4,0],[-1.4,1.9,0]],radio:0.09,radioFin:0.05}],{fusion:0.2,material:mat}). "
    "Si algo se ve mal, cambia UN numero de una pieza (posicion, radios, angulo), no rehagas todo.\n"
    "- S3D.siluetaPorPartes(partes, {fusion:0.15, grosor, material | color}) -> Mesh. Solo para formas PLANAS (carteles, siluetas, hojas); para animales usa volumenPorPartes:  en vez de listar puntos del contorno, describe el cuerpo con PIEZAS SIMPLES en el plano X-Y y se FUNDEN en una sola silueta suave con volumen. "
    "Piezas: {ovalo:[x,y], radios:[rx,ry], angulo:grados} (cabeza, panza, torso) y {tubo:[[x,y],[x,y],...], radio:r, radioFin:r2} (hocico, cuello, cola, patas; el radio va de r a r2 a lo largo). "
    "Para una cola enrollada anade al final de la lista de puntos del tubo los puntos de S3D.espiral (map(p=>[p[0],p[1]])) con radio fino. "
    "Ejemplo de un PEZ mirando a la derecha: S3D.siluetaPorPartes([{ovalo:[0,1.5],radios:[1.1,0.6],angulo:0},{ovalo:[1.0,1.55],radios:[0.45,0.38],angulo:-10},{tubo:[[-0.9,1.5],[-1.6,1.9]],radio:0.25,radioFin:0.05},{tubo:[[-0.9,1.5],[-1.6,1.1]],radio:0.25,radioFin:0.05}],{fusion:0.15,grosor:0.6,material:mat}). "
    "Si algo se ve mal, corrige UN numero de una pieza (posicion, radios, angulo), no rehagas el contorno. Deja separacion entre las vueltas de una espiral (si se juntan se rellenan).\n"
    "RECORTE: una pieza con resta:true QUITA material en vez de sumarlo. Se usa para ABRIR HUECOS: entre las patas ({ovalo:[x,0.5], radios:[0.2,0.75], resta:true}, uno entre cada par de patas, tan alto como las patas), bajo la panza o entre el cuello y la espalda. Sin recorte las patas se funden en un bloque.\n"
    "PATAS (animales de 4 patas, mesas, sillas): NO las calcules a mano; dentro de la lista de partes escribe ...S3D.patas({xs:[x1,x2,x3,x4], arriba:<y donde se unen al cuerpo>, abajo:0, radio:0.26}) "
    "y devuelve los tubos Y los recortes entre ellas, separando las que esten muy juntas. Ejemplo: S3D.siluetaPorPartes([{ovalo:[0,1.9],radios:[1.3,0.75]}, ...S3D.patas({xs:[-0.9,-0.4,0.5,1.0], arriba:1.7, radio:0.26})], {grosor:0.9, material:mat}).\n"
    "REGLAS CON NUMEROS (alto total ~3): (a) PATAS: usa S3D.patas (radio 0.25-0.3, largas: 0.4 del alto). "
    "(b) OREJAS, ALETAS y ALAS: S3D.aleta pegada al LADO de la cabeza (z = grosor/2), de tamano no mayor que la cabeza y SIN pasar por encima de ella (si sobresale parece un ala); no escales mas de 1.5 veces. "
    "(c) TROMPA, HOCICO y CUELLO: tubo que SALE de la cabeza hacia adelante o abajo, con radio de 0.15 a 0.3 y largo suficiente para sobresalir de la silueta; no lo dejes dentro de otra pieza. "
    "(d) COLAS, COLMILLOS, CUERNOS, ESPINAS: las piezas finas necesitan radio 0.1 o mas dentro de siluetaPorPartes (mas finas desaparecen) o van aparte con S3D.tubo; tubos de radio 0.07 o mas y largo 0.4 o mas, de color distinto (otro material), con z mayor que la mitad del grosor para que se vean. "
    "(e) Usa fusion 0.1 a 0.2 y detalle 300. Si un rasgo se ve mal, cambia UN numero de esa pieza (posicion, radio o angulo).\n"
    "- S3D.tubo(puntos3D, radio o t=>radio, {material}) -> Mesh por una curva [[x,y,z],...] con puntas cerradas: colas, cuellos, tentaculos, patas, tallos.\n"
    "- S3D.esfera(radio, {escala:[sx,sy,sz], material}); S3D.aleta(puntos2D, {color | material}) -> pieza plana (aletas, alas, orejas, hojas); "
    "S3D.ojo(radio) -> ojo completo que mira hacia +Z (la camara).\n"
    "- S3D.espiral([cx,cy], radio, vueltas, {angulo, sentido: 1 | -1, radioFinal}) -> puntos [[x,y,0],...] para colas enrolladas o caracoles (usalos con S3D.tubo).\n"
    "- S3D.pegar(padre, hijo, [x,y,z], [rx,ry,rz]) une piezas para que se muevan juntas; S3D.apoyar(E.root, 0) lo deja apoyado en la mesa; "
    "E.encuadrar(E.root, 1.3) pone la camara de frente y lo muestra entero.\n"
    "- const gel = S3D.gelatina(E.root, {rigidez, amortiguacion, inflar:true}) (rigidez 20-120, normal 55; amortiguacion 3-10, normal 5.5: NO uses 0.6) -> tiembla, se arrastra con el mouse y se infla con la rueda SIN separar piezas; "
    "gel.estado.inflado va de 0 a 0.35.\n"
    "- S3D.medir(E.root) -> {alto, ancho, altoSobreAncho, piezasSueltas, colorMedio}: sirve para lecturas en pantalla.\n"
    "- E.loop((dt, t) => { ... }) es el unico bucle (S3D ya actualiza la gelatina y renderiza).\n"
    "Orden: escena -> cuerpo con cuerpoDePerfil -> tubos y detalles -> pegar -> apoyar -> encuadrar -> gelatina -> loop. "
    "Si el pedido necesita algo que S3D no tiene, escribelo tu con THREE junto a S3D.\n"
    "PLANTILLA OBLIGATORIA: tu <script type=\"module\"> empieza EXACTAMENTE asi y tu completas lo marcado con <...>:\n"
    "import * as THREE from 'three';\n"
    "const E = S3D.escena({ contenedor: '#stage', fondo: '<color de fondo>' });\n"
    "const mat = S3D.material('<gelatina|plastico|mate|metal|vidrio>', '<color principal>');\n"
    "// 1) CUERPO del sujeto mirando a la derecha (+X), alto total ~3, descrito por PARTES 3D con los RASGOS bien marcados (cabeza, hocico/trompa, panza, patas, cola); ojos y orejas con sim:true\n"
    "const cuerpo = S3D.volumenPorPartes([ <{elip:[x,y,z], radios:[rx,ry,rz], angulo:g}, {tubo:[[x,y,z],[x,y,z]], radio:r, radioFin:r2}, ...> ], { fusion: 0.25, material: mat });\n"
    "// (objetos rigidos: S3D.cuerpoDePerfil(perfil, {grosor, material}) con 14 a 40 puntos [x,y])\n"
    "E.root.add(cuerpo);\n"
    "// 2) piezas aparte (otro color): colmillos o cuernos con otro S3D.volumenPorPartes, aletas con S3D.aleta, ojo con S3D.ojo (en el costado de la cabeza, z = radio de la cabeza); anillos o crestas = tubos finos S3D.tubo pegados al borde. Todo con S3D.pegar\n"
    "S3D.pegar(cuerpo, S3D.ojo(<radio>), [<x>, <y>, <grosor/2>]);\n"
    "// 3) apoyar, encuadrar, gelatina y bucle\n"
    "S3D.apoyar(E.root, 0);\nE.encuadrar(E.root, 1.3);\nconst gel = S3D.gelatina(E.root);\n"
    "E.loop((dt, t) => { <lecturas en pantalla y animaciones propias> });\n"
)


# ---- Objetos DUROS (tanque, auto, casa, robot...): se carga SOLO su juego de herramientas, no el de animales (28-nov) ----
_DURO_RE = re.compile(r"\b(tanque|tanques|tank|blindado|auto|autos|carro|carros|coche|coches|car|camion|camiones|truck|bus|autobus|moto|motocicleta|bicicleta|tren|train|locomotora|"
                      r"avion|avioneta|helicoptero|helicopter|jet|cohete|rocket|nave|barco|ship|submarino|casa|casas|house|edificio|building|castillo|castle|torre|tower|puente|bridge|"
                      r"robot|mech|maquina|machine|mesa|silla|chair|table|sofa|lampara|reloj|clock|telefono|phone|computadora|laptop|camara|camera|tractor|excavadora|grua|crane|"
                      r"cañon|canon|cannon|espada|sword|arma|gun|cofre|chest|caja|box|molino|windmill|faro|lighthouse)\b", re.IGNORECASE)
_ORGANICO_RE = re.compile(r"\b(elefante|elephant|perro|dog|gato|cat|caballo|horse|caballito|seahorse|pez|fish|tiburon|shark|ballena|whale|pulpo|octopus|medusa|jellyfish|"
                          r"animal|criatura|creature|dinosaurio|dino|dragon|serpiente|snake|pajaro|bird|rana|frog|tortuga|turtle|oso|bear|leon|lion|tigre|tiger|jirafa|giraffe|"
                          r"conejo|rabbit|vaca|cow|cerdo|pig|personaje|character|humano|persona|gelatina|jelly|slime|planta|flor|flower|arbol|tree)\b", re.IGNORECASE)


def es_objeto_duro(user_input: str) -> bool:
    """Objeto rigido (vehiculo, edificio, maquina, mueble) y NO un ser vivo/blando: usa las herramientas de objetos duros."""
    t = normalizar(user_input) if user_input else ""
    return bool(_DURO_RE.search(t)) and not _ORGANICO_RE.search(t)


API_S3D_DURO = (
    "\n[CAJA DE HERRAMIENTAS S3D - OBJETOS DUROS] S3D NO es una libreria externa ni un CDN: es codigo local de SovNode que se pega DENTRO de tu mismo archivo "
    "(cuenta como codigo tuyo), asi que se usa aunque el usuario diga 'sin otras librerias' / 'no other libraries'. S3D YA EXISTE: NO la declares ni la copies, solo llama a S3D.* despues del import de THREE. "
    "Es OBLIGATORIO en esta pagina. El objeto es RIGIDO (vehiculo, edificio, maquina, mueble): se arma con PIEZAS simples bien proporcionadas, no con una silueta ni con gelatina.\n"
    "- const E = S3D.escena({contenedor:'#stage', fondo:'#e9e6df'}) -> {scene, camera, renderer, root, loop(fn), encuadrar(obj, margen)}. Luces, sombras, reflejos, mesa (cara de arriba en y=0) y resize incluidos. Pon todo dentro de E.root.\n"
    "- S3D.material(tipo, color, {extra}): 'pintura' (carroceria, casco, paredes: brillo suave) | 'metal' (canones, ejes, llantas) | 'mate' | 'plastico' | 'vidrio' | 'brillo'.\n"
    "- S3D.desdeSiluetas({lado, bajo, arriba, forma, material}) -> FORMA PRINCIPAL desde un PLANO TECNICO (USALA para fuselaje, carroceria, casco, torreta, casco de barco, cabina): dibujas el contorno como listas de puntos [x, valor] de atras hacia adelante (nariz hacia +X) y la libreria arma el volumen liso: lado = borde de ARRIBA visto de lado (altura del techo en cada x); bajo = borde de ABAJO visto de lado (panza; si falta es plana en y=0); arriba = MEDIO ancho visto desde arriba; forma = que tan cuadrada es la seccion (2 ovalo, 3 redondeada, 5 auto, 9 caja; numero o [[x,forma],...]); suave:false deja aristas vivas (blindados). Pon VARIOS puntos donde la forma cambia (nariz que cae, cabina, cola que se afina). Ejemplo de CAZA (largo 3): S3D.desdeSiluetas({lado:[[0,0.30],[0.6,0.34],[1.4,0.36],[2.0,0.34],[2.5,0.28],[2.85,0.18],[3.0,0.13]], bajo:[[0,0.16],[0.4,0.08],[1.0,0.02],[2.0,0.03],[2.6,0.08],[3.0,0.12]], arriba:[[0,0.14],[0.3,0.18],[0.8,0.26],[1.6,0.26],[2.1,0.18],[2.6,0.11],[3.0,0.01]], forma:[[0,2.6],[1.5,3.2],[3,2.2]], material:casco}). Las piezas que van ENCIMA (cabina, torreta, techo con ventanas) son otro desdeSiluetas con bajo plano, puesto con S3D.sobre: const cab = S3D.desdeSiluetas({lado:[[1.85,0],[2.0,0.09],[2.25,0.12],[2.5,0.07],[2.7,0]], arriba:[[1.85,0.05],[2.1,0.11],[2.4,0.09],[2.7,0.02]], forma:2.2, material:vidrio}); nave.add(cab); S3D.sobre(cab, cuerpo, 2.27, 0, {hundir:0.05}). Un AUTO: carroceria hasta la cintura (forma 5) + techo con ventanas (forma 3.5) mas angosto encima. Un TANQUE: casco con suave:false y forma 9, placa frontal inclinada (lado baja y bajo sube hacia la proa) + TORRETA ovalada (forma 3) con S3D.sobre.\n"
    "- S3D.loft(secciones, {suave, material}) -> alternativa por cortes transversales [{x, y, ancho, alto, forma}, ...] cuando quieres controlar cada corte.\n"
    "- S3D.caja(ancho X, alto Y, fondo Z, {radio, bisel, material}) -> caja con bordes redondeados, centrada en su origen, con juntas de panel y remaches automaticos. Para piezas chicas y planas (cajas de herramientas, paneles, bloques, paredes); para casco, torreta y carroceria usa S3D.loft.\n"
    "- S3D.cilindro(radio, largo, {eje:'x'|'y'|'z', radioFin, material}) -> cilindro centrado. eje 'x' = tumbado hacia adelante (canones, tubos de escape, ejes), 'y' = vertical (torres, chimeneas, escotillas), 'z' = hacia la camara (ruedas). radioFin distinto = cono truncado.\n"
    "- S3D.rueda(radio, ancho, {llanta:'#9aa0a6'}) -> rueda con neumatico, llanta y centro, gira sobre Z. S3D.oruga(largo, alto, ancho, {ruedas:6}) -> banda de oruga con dientes y ruedas (mira a +X); una a cada lado (z = +-media anchura).\n"
    "- S3D.esfera(radio,{escala:[sx,sy,sz]}), S3D.tubo(puntos3D, radio) (cables, tuberias), S3D.aleta(puntos2D) (placas planas), S3D.ojo(radio) (faros, sensores, ojos de robot), S3D.espiral para resortes.\n"
    "- S3D.pegar(padre, hijo, [x,y,z], [rx,ry,rz]) une piezas; S3D.apoyar(E.root, 0) lo deja en la mesa; E.encuadrar(E.root, 1.3) lo muestra entero.\n"
    "- DETALLES LISTOS (usalos, un objeto real tiene MUCHAS piezas pequenas): S3D.escotilla(radio) tapa con aro y manija (+Y); S3D.rejilla(ancho, fondo) rejilla de ventilacion plana (+Y); S3D.faro(radio) faro con lente (+X); S3D.antena(alto); S3D.manija(largo). Cada uno devuelve un grupo: ponle .position y a\u00f1adelo.\n"
    "- S3D.ala({x, y, envergadura, raiz, punta, barrido, grosor, diedro, material}) -> las DOS alas (o planos) ya simetricas, delgadas y con perfil; x,y = donde nacen en el fuselaje (la nariz va a +X). Ej. jet: S3D.ala({x:0.15, y:0.02, envergadura:2.7, raiz:1.1, punta:0.3, barrido:0.7, grosor:0.05, diedro:0.05, material:casco}). Con vertical:true hace UNA aleta de cola (envergadura = altura): S3D.ala({x:-0.95, y:0.12, envergadura:0.55, raiz:0.5, punta:0.2, barrido:0.3, vertical:true, material:casco}). USALA para alas, deriva, estabilizadores y aletas: NO armes alas a mano con Shape/Extrude ni copies una con scale=-1 (se queda del mismo lado y falta un ala).\n"
    "- S3D.sobre(hijo, base, x, z) -> apoya `hijo` (cabina, antena, caja, escotilla) sobre la superficie REAL de `base`: el CENTRO de `hijo` queda en (x, z) (aunque lo hayas construido con coordenadas absolutas) y su parte baja toca la superficie, sin flotar ni hundirse. Llamalo cuando ya agregaste los dos al mismo grupo: S3D.sobre(cabina, fuselaje, 0.25, 0). Usalo para todo lo que va POSADO encima de otra pieza (si la pieza es larga, apoyala en su punto mas bajo o acortala).\n"
    "- ORDEN DE TRABAJO: 1) FORMA BASE primero, 2) detalles despues. La forma base es lo que hace reconocible al objeto: antes de escribir codigo decide su silueta vista de lado y de arriba (largo : ancho : alto reales, donde va lo mas ancho, donde se afina, que se curva) y construyela con S3D.desdeSiluetas (contornos de lado y de arriba con varios puntos) (nada de cilindro+cono ni cajas). Una nave/avion no es un cohete: fuselaje aplanado con nariz fina, cabina que sobresale, alas anchas y delgadas pegadas al cuerpo, deriva de cola. Un auto: cabina mas corta que el cuerpo y capo largo. Solo con la forma base ya debe reconocerse el objeto; los detalles (escotillas, luces, antenas) se agregan despues y NUNCA reemplazan una buena silueta.\n"
    "- NO DUPLICAR: un solo canon por torreta (nunca canon.clone() ni dos canones). Para el canon usa S3D.canon(torreta,{largo,radio,freno}) que lo pone bien sujeto al frente. Lo que va ENCIMA de otra pieza (escotilla, ametralladora, caja, faros) va con S3D.sobre(pieza, base, x, z), no con alturas absolutas inventadas. La torreta es una cupula con altura (no una capsula plana).\n"
    "- REGLA DE UNION: TODO lo que se une a otra pieza (aleta de cola al boom, cabina a la nariz, puntales al vientre, rotor al mastil, torreta al casco) se coloca con S3D.montar; calcular x/y a mano deja piezas desconectadas a metros de distancia.\n"
    "- MONTAR (sin inventar coordenadas): para pegar una pieza a otra usa S3D.montar(pieza, cuerpo, lugar, {dx,dy,dz,hundir}) con lugar = 'tope' (encima, sobre la superficie), 'frente' (+x), 'atras' (-x), 'izq' o 'der' (costados): la pieza queda unida al cuerpo y nunca flotando. Ej: S3D.montar(escotilla, torreta, 'tope', {dx:-0.2}); S3D.montar(canon, torreta, 'frente'); S3D.montar(caja, casco, 'der', {dx:-0.5}). NO escribas alturas (y) a mano para piezas que se apoyan en otras.\n"
    "- CARENADO (sin costuras): donde una pieza se apoya en otra (cabina sobre el fuselaje, torreta sobre el casco, raiz del ala) pon S3D.carenado(cuerpo, x, z, {largo, ancho, alto, material}) con el MISMO material del cuerpo; 'cuerpo' es la pieza donde nace (no todo el grupo). Asi la union se ve suave y no clavada.\n"
    "- PRESUPUESTO DE DETALLE: minimo 25 piezas visibles. Forma principal con loft de 6+ secciones (no una caja), casco Y torreta con curvas distintas, guardabarros/faldones sobre las orugas, mantelete, freno de boca, 2 escotillas, rejilla de motor, faros, antena, caja de herramientas con manija, tubo de escape, ganchos de remolque. Evita lo liso y cuadrado: varia la forma entre secciones.\n"
    "- CONTACTO (nada flotando): oruga.z = mitad del ancho del casco + mitad del ancho de la oruga (que se toquen o se solapen un poco); la parte alta de la oruga queda 0.02 DENTRO del casco; la torreta empieza en y = tope del casco - 0.03; cada detalle apoyado en la superficie donde se pone (y = altura real de esa superficie).\n"
    "- S3D.girar(E.root, {auto:0.25}) -> arrastrar con el mouse lo hace girar, la rueda acerca/aleja, y gira solo despacio. Usalo si el usuario no pidio otra interaccion. "
    "Solo si pidio fisica blanda o gelatina usa S3D.gelatina(E.root, {rigidez:55}) (NO en objetos rigidos normales).\n"
    "- S3D.volumenPorPartes / S3D.cuerpoDePerfil existen para formas organicas; aqui usalos solo para una pieza curva suelta (parabrisas, aletas de guardabarros).\n"
    "- S3D.medir(E.root) -> {alto, ancho, altoSobreAncho, piezasSueltas}.\n"
    "COMO CONSTRUIR (esto decide si se reconoce): (1) ejes: +X adelante, +Y arriba, Z ancho; alto total ~2-3 unidades; antes de codificar fija la LISTA DE PIEZAS con proporciones respecto al largo total "
    "(ej. tanque: casco largo y bajo, torreta ~1/3 del largo y sobre el centro-trasera del casco, canon ~0.7 del largo del casco, orugas a ambos lados, plano inclinado frontal). "
    "(2) Cada pieza se POSICIONA con numeros: su centro, sin que quede flotando ni hundida (la base de una pieza = la parte alta de la que la sostiene). Lo simetrico va en pares (z = +d y -d). "
    "(3) DETALLES que hacen reconocible: 3 a 6 piezas pequenas (escotillas, faros, ventanas, rejillas, antenas, tornillos = cilindros o cajas chicas con otro material), no omitas la silueta distintiva. "
    "(4) Materiales: 2 a 3 colores con 'pintura' para lo grande y 'metal'/'mate' oscuro para lo mecanico. "
    "(5) Si algo se ve mal, cambia UN numero de UNA pieza (posicion o tamano), no rehagas todo.\n"
    "PLANTILLA OBLIGATORIA: tu <script type=\"module\"> empieza EXACTAMENTE asi y tu completas lo marcado con <...>:\n"
    "import * as THREE from 'three';\n"
    "const E = S3D.escena({ contenedor: '#stage', fondo: '<color de fondo>' });\n"
    "const pintura = S3D.material('pintura', '<color principal>'), oscuro = S3D.material('metal', '<color mecanico>');\n"
    "const obj = new THREE.Group();\n"
    "// 1) FORMA principal con S3D.desdeSiluetas (contorno de lado + de arriba: fuselaje, carroceria, casco, torreta; lo que va encima con S3D.sobre), alas con S3D.ala, piezas chicas con S3D.caja; obj.add(...)\n"
    "// 2) piezas mecanicas y detalles reconocibles: S3D.cilindro / S3D.rueda / S3D.oruga / S3D.ojo ...\n"
    "E.root.add(obj);\n"
    "S3D.apoyar(E.root, 0);\nE.encuadrar(E.root, 1.3);\nS3D.girar(E.root);\n"
    "E.loop((dt, t) => { <lecturas en pantalla y animaciones propias> });\n"
)


def recordatorio_s3d(user_input: str, en: bool = False) -> str:
    """Linea corta para el FINAL del mensaje del usuario (donde el modelo mas obedece): en 4 de 4 corridas la 1a version ignoro S3D
    porque el pedido decia 'no other libraries'. Solo en paginas 3D con la caja activa. SOVNODE_S3D_RECORDATORIO=0 lo apaga."""
    if os.environ.get("SOVNODE_S3D_RECORDATORIO", "1") == "0":
        return ""
    if not (es_pedido_3d(user_input) and usa_caja_s3d(user_input)):
        return ""
    if es_objeto_duro(user_input):
        if en:
            return ("\n\n[SovNode] S3D is NOT an external library: it is local code already in your file, so 'no other libraries' does not forbid it. "
                    "Use S3D.escena, S3D.caja, S3D.cilindro, S3D.rueda/oruga, S3D.girar. Do not declare S3D yourself.")
        return ("\n\n[SovNode] S3D NO es una libreria externa: es codigo local ya incluido en tu archivo, asi que 'sin otras librerias' no la prohibe. "
                "Usa S3D.escena, S3D.caja, S3D.cilindro, S3D.rueda/oruga, S3D.girar. No declares S3D tu.")
    if en:
        return ("\n\n[SovNode] S3D is NOT an external library: it is local code already included in your file by SovNode, so 'no other libraries' does not forbid it. "
                "Use it: S3D.escena, S3D.volumenPorPartes (animals/creatures) or S3D.cuerpoDePerfil, S3D.ojo, S3D.gelatina. Do not declare S3D yourself.")
    return ("\n\n[SovNode] S3D NO es una libreria externa: es codigo local que SovNode ya incluye en tu archivo, asi que 'sin otras librerias' no la prohibe. "
            "Usala: S3D.escena, S3D.volumenPorPartes (animales/criaturas) o S3D.cuerpoDePerfil, S3D.ojo, S3D.gelatina. No declares S3D tu.")


def falta_s3d(user_input: str, html: str) -> List[str]:
    """Creacion de pagina 3D con la caja activa pero el modelo no la uso: se marca como problema para que la llamada de correccion
    que ya existe la rehaga con la PLANTILLA (solo cuando la ignora; si la usa, no cuesta nada)."""
    if not (es_pedido_3d(user_input) and usa_caja_s3d(user_input)):
        return []
    h = str(html or "")
    if _DECLARA_S3D.search(h) and _S3D_INI not in h:
        return ["no usa la caja de herramientas S3D: declaraste tu propia S3D. Borra tu copia entera (S3D YA EXISTE: SovNode la pega sola al guardar) "
                "y usa la real con la PLANTILLA OBLIGATORIA (S3D.escena, S3D.cuerpoDePerfil, S3D.ojo, S3D.pegar, S3D.apoyar, E.encuadrar, S3D.gelatina, E.loop)"]
    if "S3D.cuerpoDePerfil" in h or "S3D.siluetaPorPartes" in h or "S3D.volumenPorPartes" in h or "S3D.escena" in h:
        return []
    return ["no usa la caja de herramientas S3D: rehaz el script empezando por la PLANTILLA OBLIGATORIA (S3D.escena, la SILUETA DE PERFIL "
            "con S3D.cuerpoDePerfil, S3D.ojo, S3D.pegar, S3D.apoyar, E.encuadrar, S3D.gelatina y E.loop). S3D YA EXISTE en la pagina "
            "(SovNode la pega sola al guardar): NO la declares, NO la copies ni la reescribas, solo llama a S3D.*"]


_DECLARA_S3D = re.compile(r"(?:\b(?:const|let|var)\s+S3D\s*=|\bfunction\s+S3D\b|\bclass\s+S3D\b)")


def quitar_s3d_propia(html: str):
    """Si el modelo escribio SU PROPIA copia de S3D (const S3D = (()=>{...})();), la borra sin llamar al modelo para que SovNode
    inserte la real. Devuelve (html_nuevo, True) o (html, False) si no hay nada que borrar o no se puede borrar con seguridad."""
    h = str(html or "")
    if _S3D_INI in h:
        return h, False
    m = re.search(r"(?:\bconst|\blet|\bvar)\s+S3D\s*=", h)
    if not m:
        return h, False
    i, n, depth, vistos = m.end(), len(h), 0, False
    while i < n:
        c = h[i]
        two = h[i:i + 2]
        if two == "//":
            j = h.find("\n", i); i = n if j < 0 else j; continue
        if two == "/*":
            j = h.find("*/", i + 2)
            if j < 0:
                return h, False
            i = j + 2; continue
        if c in "'\"`":
            q, i = c, i + 1
            while i < n and h[i] != q:
                i += 2 if h[i] == "\\" else 1
            i += 1; continue
        if c in "([{":
            depth += 1; vistos = True
        elif c in ")]}":
            depth -= 1
            if depth < 0:
                return h, False
        elif depth == 0 and vistos:
            if c == ";":
                i += 1; break
            if c == "\n":
                k = i + 1
                while k < n and h[k] in " \t\r\n":
                    k += 1
                if k >= n or h[k] not in "(.[+-*/,?:=":
                    break
        i += 1
    else:
        return h, False
    if i - m.start() < 400:        # una copia de verdad es larga; algo corto no se toca
        return h, False
    nuevo = h[:m.start()] + h[i:]
    if _DECLARA_S3D.search(nuevo):
        return h, False
    return nuevo, True


def quitar_natura_propia(html: str):
    """Si el modelo escribio SU PROPIA copia de NATURA (const NATURA = (()=>{...})();), la borra sin llamar al modelo para que SovNode
    inserte la real. Devuelve (html_nuevo, True) o (html, False) si no hay nada que borrar o no se puede borrar con seguridad."""
    h = str(html or "")
    if "NATURA3D v1" in h:
        return h, False
    m = re.search(r"(?:\bconst|\blet|\bvar)\s+NATURA\s*=", h)
    if not m:
        return h, False
    i, n, depth, vistos = m.end(), len(h), 0, False
    while i < n:
        c = h[i]
        two = h[i:i + 2]
        if two == "//":
            j = h.find("\n", i); i = n if j < 0 else j; continue
        if two == "/*":
            j = h.find("*/", i + 2)
            if j < 0:
                return h, False
            i = j + 2; continue
        if c in "'\"`":
            q, i = c, i + 1
            while i < n and h[i] != q:
                i += 2 if h[i] == "\\" else 1
            i += 1; continue
        if c in "([{":
            depth += 1; vistos = True
        elif c in ")]}":
            depth -= 1
            if depth < 0:
                return h, False
        elif depth == 0 and vistos:
            if c == ";":
                i += 1; break
            if c == "\n":
                k = i + 1
                while k < n and h[k] in " \t\r\n":
                    k += 1
                if k >= n or h[k] not in "(.[+-*/,?:=":
                    break
        i += 1
    else:
        return h, False
    if i - m.start() < 400:        # una copia de verdad es larga; algo corto no se toca
        return h, False
    nuevo = h[:m.start()] + h[i:]
    if re.search(r"\b(?:const|let|var)\s+NATURA\s*=", nuevo):
        return h, False
    return nuevo, True


def graves(errores) -> int:
    """Problemas que rompen o estropean la pagina (todo menos el aviso blando de 'no usa la caja S3D')."""
    return sum(1 for e in (errores or []) if not str(e).startswith("no usa la caja de herramientas S3D"))


def usa_caja_s3d(user_input: str) -> bool:
    """La caja va en paginas 3D salvo que el usuario pida three.js clasico (r128 / three.min.js), donde no se puede insertar como modulo."""
    if os.environ.get("SOVNODE_S3D", "1") == "0":
        return False
    return not re.search(r"\br1[0-2]\d\b|three\.min\.js", str(user_input or "").lower())


def libreria_s3d() -> str:
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "sovnode3d.js"), encoding="utf-8") as fh:
            return fh.read()
    except Exception:
        return ""


def inyectar_s3d(html: str) -> str:
    """Si la pagina usa S3D.* y todavia no tiene la libreria, la inserta justo despues de 'import * as THREE' (y agrega el import map
    o el import si faltan). Si no hay donde insertarla, devuelve la pagina igual (el revisor vera el error y se corrige)."""
    h = str(html or "")
    if "S3D." not in h or _S3D_INI in h:
        return h
    if _DECLARA_S3D.search(h):      # el modelo escribio su propia S3D: insertar la real daria "S3D already declared"
        return h
    lib = libreria_s3d()
    if not lib:
        return h
    if not re.search(r"type=[\"']importmap[\"']", h, re.I):
        im = ('<script type="importmap">\n{"imports": {"three": "https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js", '
              '"three/addons/": "https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/"}}\n</script>\n')
        h = re.sub(r"(</head>)", im + r"\1", h, count=1, flags=re.I) if re.search(r"</head>", h, re.I) else im + h
    m = re.search(r"import\s+\*\s+as\s+THREE\s+from\s+['\"][^'\"]*three[^'\"]*['\"];?[^\n]*\n", h)
    if m:
        return h[:m.end()] + lib + "\n" + h[m.end():]
    m = re.search(r"<script[^>]*type=[\"']module[\"'][^>]*>\s*\n?", h, re.I)
    if m:
        return h[:m.end()] + "import * as THREE from 'three';\n" + lib + "\n" + h[m.end():]
    return h


# ---------- PROPORCIONES REALES por tipo de objeto (29-nov): la forma base es lo que hace reconocible un objeto duro ----------
# (regex sobre texto normalizado, nombre, ancho/largo (min,max), alto/largo (min,max), texto para el modelo)
# Valores APROXIMADOS tomados de medidas publicadas tipicas (ej. caza ~15 m de largo y ~10 m de envergadura); son rangos, no medidas exactas.
# "largo" = la mayor dimension horizontal del modelo; "ancho" = la menor. Asi no importa hacia donde mire el modelo.
_PROPORCIONES = [
    (re.compile(r"\b(helicoptero|helicopter|chopper|autogiro)\b"), "helicoptero", (0.30, 1.00), (0.12, 0.45),
     "(aproximado, de memoria) El fuselaje es un OVOIDE ALTO, no una lagrima plana: su alto ~0.30 de su largo y su ancho ~0.25. La cabina de cristal va INTEGRADA en la nariz (los 40% delanteros del fuselaje, "
     "el cristal es parte de la curva de la nariz, no una burbuja aparte encima). Mastil corto (~0.15 del alto del fuselaje) y rotor principal de diametro ~1.0-1.2 del largo del fuselaje (sin la cola), "
     "palas finas y planas. Boom de cola ~0.7 del largo del fuselaje, grueso en la raiz y afinandose; la deriva vertical NACE del extremo del boom (tocandolo) y el rotor de cola va PEGADO al costado de la deriva. "
     "Patines a ras bajo el vientre (S3D.montar(.., 'abajo')) unidos al fuselaje con 2 puntales por lado. "
     "UNION OBLIGATORIA con montar (no calcules x ni y a mano, es lo que deja la cola desconectada): S3D.montar(deriva, boom, 'atras'); S3D.montar(rotorCola, deriva, 'der'); S3D.montar(mastil, fuselaje, 'tope'); S3D.montar(patin, fuselaje, 'abajo'); los puntales de los patines deben TOCAR el vientre."),
    (re.compile(r"\b(avion comercial|avion de pasajeros|airliner|boeing|airbus|jumbo)\b"), "avion comercial", (0.70, 1.00), (0.15, 0.40),
     "largo : envergadura : alto = 1 : 0.95 : 0.30. Fuselaje largo y redondo (largo/diametro ~ 9), nariz corta y redondeada, alas barridas que nacen al 40-45% del largo desde la nariz, "
     "motores colgando bajo las alas, deriva alta (~0.15 del largo) y estabilizadores pequenos."),
    (re.compile(r"\b(tanque|tank|carro de combate|blindado|panzer|abrams|sherman)\b"), "tanque", (0.33, 0.60), (0.20, 0.42),
     "largo : ancho : alto = 1 : 0.45 : 0.30 sin canon (con el canon al frente, 1 : 0.38 : 0.24). Casco largo y bajo, ~0.55 del alto total; torreta ~0.35 del largo del casco, "
     "algo hacia atras del centro; canon ~0.5-0.7 del largo del casco; orugas en los costados, cubren ~1/3 del alto del casco."),
    (re.compile(r"\b(nave|spaceship|starship|caza|jet|fighter|shuttle|transbordador|avion|aeronave)\b"), "nave / jet", (0.45, 1.00), (0.12, 0.45),
     "largo : envergadura : alto = 1 : 0.65 : 0.28. Nariz fina (~25% del largo), cabina sobresaliendo entre el 20% y el 40% desde la nariz, "
     "alas anchas y MUY delgadas que nacen al 45-55% del largo, deriva de cola ~0.2 del largo, motores traseros pegados al fuselaje. No es un cohete: el cuerpo es aplanado, no un cilindro."),
    (re.compile(r"\b(auto|coche|carro|automovil|car|sedan|deportivo)\b"), "auto", (0.34, 0.52), (0.24, 0.42),
     "largo : ancho : alto = 1 : 0.40 : 0.32. Cabina ~45% del largo, capo largo, ruedas de diametro ~0.18 del largo con distancia entre ejes ~0.6 del largo, techo bajo."),
]


def clase_proporciones(user_input: str):
    """(nombre, rango ancho/largo, rango alto/largo, texto) del primer tipo de objeto reconocido, o None."""
    try:
        t = normalizar(user_input)
    except Exception:
        t = str(user_input or "").lower()
    for rx, nombre, rw, rh, txt in _PROPORCIONES:
        if rx.search(t):
            return nombre, rw, rh, txt
    return None


def texto_proporciones(user_input: str) -> str:
    c = clase_proporciones(user_input)
    if not c:
        return ""
    return "- PROPORCIONES REALES (%s): %s Respeta estas proporciones al decidir la escala de cada seccion.\n" % (c[0], c[3])


def alertas_proporciones(user_input: str, med, en: bool = False) -> List[str]:
    """Compara el tamano medido del modelo con las proporciones reales de su tipo. Gratis: no gasta llamadas."""
    c = clase_proporciones(user_input)
    if not c or not isinstance(med, dict) or med.get("vacio"):
        return []
    try:
        if med.get("largoPropio"):   # medido sin el giro de la pagina (si no, un modelo girado parece mas ancho)
            largo, ancho, h = float(med["largoPropio"]), float(med.get("anchoPropio") or 0), float(med.get("altoPropio") or med.get("alto") or 0)
        else:
            a, f, h = float(med.get("ancho") or 0), float(med.get("fondo") or 0), float(med.get("alto") or 0)
            largo, ancho = max(a, f), min(a, f)
    except Exception:
        return []
    if largo <= 1e-6:
        return []
    wr, hr = ancho / largo, h / largo
    nombre, rw, rh, _ = c
    out = []
    if wr < rw[0] * 0.8 or wr > rw[1] * 1.25:
        out.append(("its WIDTH/LENGTH is %.2f but a real %s is about %.2f-%.2f: rescale the widths of the sections" if en else
                    "su ANCHO/LARGO es %.2f y en un %s real ronda %.2f-%.2f: reescala el ancho de las secciones") % ((wr, nombre, rw[0], rw[1]) if not en else (wr, nombre, rw[0], rw[1])))
    if hr < rh[0] * 0.8 or hr > rh[1] * 1.25:
        out.append(("its HEIGHT/LENGTH is %.2f but a real %s is about %.2f-%.2f: fix the heights" if en else
                    "su ALTO/LARGO es %.2f y en un %s real ronda %.2f-%.2f: corrige las alturas") % (hr, nombre, rh[0], rh[1]))
    return out



def texto_vistas(vistas, en: bool = False) -> str:
    """Aviso para Ojos cuando la imagen es una hoja de varias vistas del mismo modelo."""
    if not vistas:
        return ""
    cuadros = ", ".join("%d = %s" % (i + 1, v) for i, v in enumerate(vistas))
    return (("\n\nTHE IMAGE IS A 2x2 SHEET of the SAME model from different angles (top-left to bottom-right): %s. "
             "Compare the silhouette in each view; check both sides are symmetric (no missing wing/wheel/track), that nothing floats or sinks, "
             "and that the proportions look like the real thing from the side and from above. Tell which view shows each defect."
             if en else
             "\n\nLA IMAGEN ES UNA HOJA 2x2 del MISMO modelo desde distintos angulos (de arriba-izquierda a abajo-derecha): %s. "
             "Compara la silueta en cada vista; revisa que los dos lados sean simetricos (que no falte un ala, rueda u oruga), que nada flote ni este hundido, "
             "y que las proporciones se parezcan a las reales de lado y desde arriba. Di en que vista se ve cada defecto.") % cuadros)


# Forma del CUERPO PRINCIPAL (la pieza opaca mas grande: casco, fuselaje, carroceria). (ancho/largo), (alto/largo). Rangos APROXIMADOS, de memoria, flojos a proposito:
# solo deben avisar de casos extremos (ej. un fuselaje de helicoptero casi plano). El largo del fuselaje puede incluir el boom de cola.
_CUERPO = {
    "tanque": ((0.30, 0.65), (0.09, 0.25)),
    "auto": ((0.34, 0.50), (0.14, 0.32)),
    "helicoptero": ((0.12, 0.45), (0.14, 0.45)),
    "avion comercial": ((0.07, 0.16), (0.07, 0.16)),
}


def alertas_cuerpo(pedido: str, cuerpo, en: bool = False) -> List[str]:
    c = clase_proporciones(pedido)
    if not c or c[0] not in _CUERPO or not isinstance(cuerpo, dict):
        return []
    try:
        L, A, H = float(cuerpo.get("largo") or 0), float(cuerpo.get("ancho") or 0), float(cuerpo.get("alto") or 0)
    except Exception:
        return []
    if L <= 1e-6:
        return []
    (wl, wh), (hl, hh) = _CUERPO[c[0]]
    out = []
    if A / L < wl * 0.8 or A / L > wh * 1.25:
        out.append(("the MAIN BODY is %.2f wide/long but in a real %s it is about %.2f-%.2f: rescale its width" if en else
                    "el CUERPO PRINCIPAL mide ancho/largo %.2f y en un %s real ronda %.2f-%.2f: reescala su ancho") % (A / L, c[0], wl, wh))
    if H / L < hl * 0.8 or H / L > hh * 1.25:
        out.append(("the MAIN BODY is %.2f high/long but in a real %s it is about %.2f-%.2f: fix its height (not a flat shape)" if en else
                    "el CUERPO PRINCIPAL mide alto/largo %.2f y en un %s real ronda %.2f-%.2f: corrige su altura (que no quede plano)") % (H / L, c[0], hl, hh))
    return out


def texto_calidad(cal, en: bool = False, pedido: str = "") -> str:
    """Defectos del CODIGO medidos gratis por S3D.calidad() (piezas que flotaban y la libreria bajo sola, piezas duplicadas, lado desparejo).
    Ojos los recibe para arreglarlos en el codigo con S3D.montar (la libreria ya tapo los flotantes en pantalla, pero el codigo sigue mal)."""
    if not isinstance(cal, dict):
        return ""
    G = float(cal.get("tamano") or 0) or 1.0
    partes = []
    rep = [m for m in (cal.get("reparadasDetalle") or []) if isinstance(m, dict) and float(m.get("bajo", 0)) / G >= 0.015]
    if rep:
        lista = "; ".join("pieza de tamano %s centrada en %s flotaba %.2f" % (m.get("tam"), m.get("centro"), float(m.get("bajo", 0))) for m in rep[:5])
        partes.append(("%d piece(s) were FLOATING in the code and the library moved them down by itself (fix their coordinates; use S3D.montar(piece, body, 'top'|'front'|'back'|'left'|'right')): %s" if en else
                       "%d pieza(s) FLOTABAN en el codigo y la libreria las bajo sola (arregla sus coordenadas en el codigo; usa S3D.montar(pieza, cuerpo, 'tope'|'frente'|'atras'|'izq'|'der')): %s") % (len(rep), lista))
    uni = [m for m in (cal.get("unidosDetalle") or []) if isinstance(m, dict) and float(m.get("hueco", 0)) / G >= 0.015]
    if uni:
        lista = "; ".join("grupo de %d pieza(s) de tamano %s centrado en %s estaba a %.2f del cuerpo" % (int(m.get("piezas", 1)), m.get("tam"), m.get("centro"), float(m.get("hueco", 0))) for m in uni[:4])
        partes.append(("%d group(s) were DISCONNECTED in the code and the library moved them to touch the body by itself (fix their coordinates in the code; use S3D.montar): %s" if en else
                       "%d grupo(s) estaban DESCONECTADOS en el codigo y la libreria los acerco sola hasta tocar el cuerpo (arregla sus coordenadas en el codigo; usa S3D.montar): %s") % (len(uni), lista))
    sue = [m for m in (cal.get("sueltasDetalle") or []) if isinstance(m, dict) and float(m.get("hueco", 0)) / G >= 0.015]
    if sue:
        lista = "; ".join("pieza de tamano %s centrada en %s, a %.2f de la pieza mas cercana" % (m.get("tam"), m.get("centro"), float(m.get("hueco", 0))) for m in sue[:5])
        partes.append(("%d piece(s) are LOOSE (touch nothing; e.g. a fin that does not reach its boom, a track apart from the hull): %s. Attach them (S3D.montar) or move them until they overlap slightly" if en else
                       "%d pieza(s) estan SUELTAS (no tocan nada; ej. una aleta que no llega a su boom, una oruga separada del casco): %s. Unelas (S3D.montar) o muevelas hasta que se solapen un poco") % (len(sue), lista))
    partes.extend(alertas_cuerpo(pedido, cal.get("cuerpo"), en))
    dup = int(cal.get("duplicados") or 0)
    if dup:
        partes.append(("%d DUPLICATED piece(s) (same shape almost in the same place, e.g. two cannons or a .clone()): remove the extra one" if en else
                       "%d pieza(s) DUPLICADA(S) (misma forma casi en el mismo lugar, ej. dos canones o un .clone()): quita la que sobra") % dup)
    asi = cal.get("asimetria")
    if isinstance(asi, (int, float)) and asi > 0.15:
        partes.append(("left and right sides are uneven (%.2f): a wing/wheel/track may be missing or misplaced" if en else
                       "los lados izquierdo y derecho estan desparejos (%.2f): puede faltar o estar mal puesta un ala/rueda/oruga") % asi)
    if not partes:
        return ""
    return ("\n\nCODE DEFECTS MEASURED BY CODE (exact, not a guess): " if en else "\n\nDEFECTOS DEL CODIGO MEDIDOS POR CODIGO (exactos, no una impresion): ") + " | ".join(partes) + "."


def texto_medidas(med, en: bool = False, pedido: str = "") -> str:
    """Medidas exactas que la libreria saca de la pagina corriendo, en texto para los ojos, con los defectos obvios ya marcados."""
    if not isinstance(med, dict) or med.get("vacio"):
        return ""
    def g(k, d=None):
        return med.get(k, d)
    alertas = []
    if g("piezasSueltas", 0):
        alertas.append(("%d piece(s) are DETACHED from the body" if en else "hay %d pieza(s) SUELTAS, separadas del cuerpo") % g("piezasSueltas"))
    if g("cortado"):
        alertas.append("the subject is CUT OFF by the frame" if en else "el sujeto sale CORTADO del cuadro")
    if g("ocupaDelCuadro") is not None and g("ocupaDelCuadro") < 0.08:
        alertas.append("the subject looks TOO SMALL in the frame" if en else "el sujeto se ve DEMASIADO CHICO en el cuadro")
    if pedido:
        alertas += alertas_proporciones(pedido, med, en)
    piso, bajo = g("piso", 0) or 0, g("puntoMasBajo")
    if bajo is not None and bajo > piso + 0.05:
        alertas.append("it FLOATS above the table" if en else "FLOTA sobre la mesa")
    if bajo is not None and bajo < piso - 0.05:
        alertas.append("it is SUNK into the table" if en else "esta HUNDIDO en la mesa")
    datos = (("height/width = %s; fills %s%% of the frame; pieces %s (detached %s); lowest point y=%s (table y=%s); average visible colour %s"
              if en else
              "alto/ancho = %s; ocupa %s%% del cuadro; piezas %s (sueltas %s); punto mas bajo y=%s (mesa en y=%s); color medio visible %s")
             % (g("altoSobreAncho"), int(round((g("ocupaDelCuadro") or 0) * 100)), g("piezas"), g("piezasSueltas"), bajo, piso, g("colorMedio", "?")))
    t = ("\n\nEXACT MEASUREMENTS of the running page (computed by code, trust them over your guess): " if en else
         "\n\nMEDIDAS EXACTAS de la pagina corriendo (calculadas por codigo, confia en ellas mas que en tu impresion): ") + datos + "."
    if alertas:
        t += (" DEFECTS ALREADY DETECTED: " if en else " DEFECTOS YA DETECTADOS: ") + "; ".join(alertas) + "."
    return t


def pista_3d_html(user_input: str, rel: str, guia: bool = True) -> str:
    """Base 3D para paginas HTML (se agrega al system prompt del carril; 0 llamadas extra) + caja S3D + guia de modelado de formas."""
    if str(rel).lower().endswith((".html", ".htm")) and es_pedido_3d(user_input):
        if usa_caja_s3d(user_input):
            base = PISTA_3D_S3D + ((API_S3D_DURO + texto_proporciones(user_input)) if es_objeto_duro(user_input) else API_S3D)
        else:
            base = PISTA_3D_PROPIA if usuario_fija_three(user_input) else PISTA_3D_WEB
        if guia and os.environ.get("SOVNODE_GUIA_MODELADO", "1") != "0":
            base += GUIA_MODELADO
        return base
    return ""


def revisar_3d_html(user_input: str, html: str) -> List[str]:
    """Revision gratis de errores tipicos de paginas 3D con three.js. Devuelve problemas (vacio si no aplica o esta bien)."""
    out: List[str] = []
    h = inyectar_s3d(str(html or ""))
    if not (es_pedido_3d(user_input) or re.search(r"three(\.min)?\.js", h)):
        return out
    usa_three = bool(re.search(r"\bTHREE\.", h)) or bool(re.search(r"import\s+\*\s+as\s+THREE|from\s+[\"'][^\"']*three", h))
    if not usa_three:
        return ["el pedido es 3D pero la pagina no usa three.js (THREE.*)"]
    carga = (re.search(r"<script[^>]+src=[\"'][^\"']*three[^\"']*\.js", h, re.I)
             or re.search(r"type=[\"']importmap[\"']", h, re.I)
             or re.search(r"import\s+[^;]*from\s+[\"'][^\"']*three[^\"']*[\"']", h))
    if not carga:
        out.append("usa THREE pero no carga three.js (script, import map o import)")
    _fondo_ok = (re.search(r"\b\w+\.background\s*=\s*(?!null)\S", h) or re.search(r"setClearColor\s*\(", h)
                 or re.search(r"alpha\s*:\s*true", h))
    if not _fondo_ok:
        out.append("no define el fondo de la escena (scene.background = new THREE.Color(...)) ni renderer.setClearColor: "
                   "arriba del suelo se vera NEGRO; ponle un fondo claro acorde al diseno")
    if usuario_fija_three(user_input):      # version propia: no se aplican las reglas de r128
        return out
    extra = re.findall(r"THREE\.(OrbitControls|GLTFLoader|OBJLoader|FontLoader|TextGeometry|EffectComposer|TransformControls|DragControls)\b", h)
    for nombre in sorted(set(extra)):
        if not re.search(nombre + r"[^\n]*\.js", h):
            out.append("usa THREE.%s, que NO existe en three.min.js r128: escribe tu propio control o quita su uso" % nombre)
    if "renderer.render" not in h:
        out.append("no llama a renderer.render(scene, camera)")
    if "requestAnimationFrame" not in h:
        out.append("no tiene bucle con requestAnimationFrame")
    if re.search(r"\bpx\b", h) and re.search(r"\bpy\b", h) and not re.search(r"\bpz\b", h):
        out.append("la simulacion tiene px,py pero no pz: el estado fisico debe ser 3D (x,y,z) con la gravedad solo en el eje vertical Y; "
                   "no uses una simulacion 2D dibujando su 'y' como profundidad Z")
    return out


def prompt_clasificar(user_input: str, archivos: List[str], recientes: Optional[List[Dict]] = None) -> Tuple[str, str]:
    sistema = ("Clasificas pedidos de un usuario a un asistente de programacion. El usuario puede escribir con faltas de ortografia, "
               "sin tildes, con jerga o desordenado: entiende la INTENCION. Si el mensaje continua lo que se acaba de hacer "
               "(ej. 'ahora que sea 3D', 'mas grande', 'ponle musica'), es un cambio al archivo reciente que corresponda. "
               "Responde SOLO una de estas opciones, sin explicar:\n"
               "CREAR  (pide hacer desde cero una pagina, juego, app o programa NUEVO)\n"
               "EDITAR <archivo>  (pide cambiar o mejorar uno de los archivos existentes; escribe el nombre exacto de la lista)\n"
               "DUDA <archivo1> <archivo2>  (podria referirse a varios archivos recientes y no hay forma de saber a cual)\n"
               "OTRO  (pregunta, charla, explicacion, arreglar errores, traduccion, ideas, resumen u otra cosa)")
    lista = ", ".join(archivos[:12]) if archivos else "(ninguno)"
    ctx = ""
    if recientes:
        ctx = "Archivos recientes (el primero es el mas nuevo):\n" + "\n".join(
            "- %s | pedido: %s | hecho: %s" % (e.get("archivo", ""), str(e.get("pedido", ""))[:100], str(e.get("resumen", ""))[:100])
            for e in recientes[:3]) + "\n"
    return sistema, f"Archivos existentes: {lista}\n{ctx}Mensaje nuevo: {str(user_input or '').strip()[:600]}"


def leer_clasificacion(resp: str, archivos: List[str]):
    """('crear'|'editar'|'duda'|'otro', archivo | [archivos] | None) a partir de la respuesta del clasificador."""
    r = (resp or "").strip().strip("`*'\" ")
    u = r.upper()
    if u.startswith("CREAR"):
        return "crear", None
    if u.startswith("DUDA"):
        cand = []
        for tok in r[4:].replace(",", " ").split():
            tok = tok.strip("`*'\"<>").lower()
            for a in archivos:
                if (a.lower() == tok or os.path.basename(a).lower() == os.path.basename(tok)) and a not in cand:
                    cand.append(a)
        return ("duda", cand) if len(cand) >= 2 else ("otro", None)
    if u.startswith("EDITAR"):
        nom = r[6:].strip().strip("`*'\"<> ").lower()
        for a in archivos:
            if a.lower() == nom or os.path.basename(a).lower() == os.path.basename(nom):
                return "editar", a
        return "otro", None
    return "otro", None


def es_pedido_grande(user_input: str, archivos_existentes: Optional[List[str]] = None) -> bool:
    """Crear desde cero algo grande: verbo de crear + tema de juego/app, sin nombrar un archivo que ya exista y sin pedir editar.
    Tolera faltas de ortografia y tildes (normalizar)."""
    raw = str(user_input or "")
    if len(raw) > int(os.environ.get("SOVNODE_LANE_MAXCHARS", "24000")):
        return False
    t = normalizar(raw)
    # en un pedido largo (una especificacion), "cuando...", "como funciona..." aparecen describiendo la app: solo cuenta el comienzo
    if _NOCREAR_RE.search(t[:200] if len(t) > 300 else t):
        return False
    if not (_CREAR_RE.search(t) or _CREAR_DEBIL_RE.search(t)) or not _GRANDE_RE.search(t):
        return False
    if _EDITAR_RE.search(t[:200] if len(t) > 300 else t) and not re.search(r"\b(crea|crear|crees?|creame|genera\w*|construye\w*|make|create|build|generate)\b", t, re.I):
        return False
    base = {os.path.basename(f).lower() for f in (archivos_existentes or [])}
    for n in _ARCHIVO_RE.findall(t):
        if os.path.basename(n).lower() in base:
            return False
    return True


# ---------------- AHORRO DE SALIDA (6-dic-2026): lo que Python puede deducir, el modelo no lo escribe ----------------
# Medido en las respuestas de Haiku (9.180/9.181): plan ~10%, resumen ~8%, cabecera ~5%, sangria ~6% de los caracteres.
_SEC_ID_RE = re.compile(r"<section\b([^>]*)>(.*?)</section\s*>", re.S | re.I)


def _texto_plano(h: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h or "")).strip()


_ID_LEGIBLE = {"faq": "Preguntas", "como": "Cómo funciona", "como-funciona": "Cómo funciona", "galeria": "Galería", "ubicacion": "Ubicación",
               "catalogo": "Catálogo", "menu": "Menú", "informacion": "Información", "inscripcion": "Inscripción", "about": "About"}


def completar_menu(html: str, en: bool = False) -> Tuple[str, int]:
    """Si la cabecera del kit no trae menu, lo arma con las secciones que tienen id y titulo (h2): enlaces que SIEMPRE existen.
    Devuelve (html, cuantos enlaces puso). Si ya hay <nav> o no hay cabecera del kit, no toca nada. Nunca lanza."""
    try:
        h = html or ""
        mh = re.search(r"<header\b[^>]*class\s*=\s*[\"'][^\"']*\bsn-header\b[^>]*>(.*?)</header\s*>", h, re.S | re.I)
        if not mh or re.search(r"<nav\b", mh.group(1), re.I):
            return h, 0
        items = []
        con_nav = len(re.findall(r"<section\b[^>]*\bdata-sn-nav\s*=", h, re.I)) >= 2   # el modelo eligio las etiquetas
        for m in _SEC_ID_RE.finditer(h):
            attrs, cuerpo = m.group(1), m.group(2)
            mid = re.search(r"\bid\s*=\s*[\"']([\w-]+)[\"']", attrs)
            if not mid or re.search(r"sn-hero", attrs) or mid.group(1).lower() in ("inicio", "top", "home", "hero"):
                continue
            mnav = re.search(r"\bdata-sn-nav\s*=\s*[\"']([^\"']+)[\"']", attrs)
            if con_nav and not mnav:
                continue
            if mnav:
                nombre = mnav.group(1).strip()
            else:
                mt = re.search(r"<h2\b[^>]*>(.*?)</h2\s*>", cuerpo, re.S | re.I)
                nombre = re.sub(r"[¿?¡!]", "", _texto_plano(mt.group(1))).strip() if mt else ""
                if not nombre or len(nombre) > 18:   # titulo largo: el id es mas corto y suele ser buena etiqueta
                    _idl = mid.group(1).lower()
                    nombre = _ID_LEGIBLE.get(_idl) or mid.group(1).replace("-", " ").replace("_", " ").capitalize()
            items.append('<li><a href="#%s">%s</a></li>' % (mid.group(1), nombre))
            if len(items) >= 5:
                break
        if len(items) < 2:
            return h, 0
        menu = ('<button class="sn-burger" data-sn-menu>%s</button><nav class="sn-nav"><ul>%s</ul></nav>' % ("Menu" if en else "Menú", "".join(items)))
        cab = mh.group(0)
        ml = re.search(r"<a\b[^>]*class\s*=\s*[\"'][^\"']*\bsn-logo\b[^>]*>.*?</a\s*>", cab, re.S | re.I)
        if ml:
            nueva = cab[:ml.end()] + menu + cab[ml.end():]
        else:
            mb = re.search(r"<div\b[^>]*class\s*=\s*[\"'][^\"']*\bsn-bar\b[^>]*>", cab, re.I)
            if not mb:
                return h, 0
            nueva = cab[:mb.end()] + menu + cab[mb.end():]
        return h[:mh.start()] + nueva + h[mh.end():], len(items)
    except Exception:
        return html, 0


_PIP_CONOCIDOS = ("pygame", "ursina", "panda3d", "numpy", "matplotlib", "pandas", "requests", "flask", "PIL", "pyqt6", "PyQt6", "tkinter")


def resumen_auto(archivos: Dict[str, str], en: bool = False) -> str:
    """Titulo, que contiene y como abrirlo, sacado del archivo (gratis). El modelo solo escribe lo que Python no puede saber:
    que quedo de ejemplo o simple y la siguiente mejora."""
    try:
        if not archivos:
            return ""
        nombre, cod = next(iter(archivos.items()))
        out = []
        if nombre.lower().endswith((".html", ".htm")):
            mt = re.search(r"<title\b[^>]*>(.*?)</title", cod, re.S | re.I)
            titulo = _texto_plano(mt.group(1)) if mt else nombre
            out.append("**%s**" % titulo[:80])
            secs = [_texto_plano(x) for x in re.findall(r"<h2\b[^>]*>(.*?)</h2\s*>", cod, re.S | re.I)]
            secs = [s for s in secs if s][:8]
            if secs:
                out.append(("- Sections: " if en else "- Secciones: ") + ", ".join(secs) + ".")
            rasgos = []
            for patron, es_, en_ in ((r"data-sn-cart|sn-cart\b", "carrito", "cart"), (r"data-sn-form", "formulario que valida (demostracion: no envia nada)", "form with validation (demo: sends nothing)"),
                                     (r"sn-abierto", "horario con 'abierto ahora'", "hours with 'open now'"), (r"data-sn-filtro", "filtros", "filters"),
                                     (r"sn-faq", "preguntas frecuentes", "FAQ"), (r"data-sn-carrusel", "carrusel de opiniones", "review carousel"),
                                     (r"sn-planes", "planes de precios", "pricing plans"), (r"data-sn-tabs", "pestanas", "tabs")):
                if re.search(patron, cod):
                    rasgos.append(en_ if en else es_)
            if re.search(r"data-sn-wa\s*=\s*[\"']0{6,}", cod):
                rasgos.append("WhatsApp button with a sample number (put yours)" if en else "boton de WhatsApp con numero de ejemplo (pon el tuyo)")
            elif "data-sn-wa" in cod:
                rasgos.append("WhatsApp button" if en else "boton de WhatsApp")
            if rasgos:
                out.append(("- Works: " if en else "- Funciona: ") + ", ".join(rasgos) + ".")
            out.append(("- Open `%s` with a double click (it opens in the browser)." if en else "- Abre `%s` con doble clic (se abre en el navegador).") % nombre)
        else:
            out.append("**%s**" % nombre)
            mods = sorted({m for m in re.findall(r"^\s*(?:import|from)\s+([A-Za-z_]\w*)", cod, re.M) if m in _PIP_CONOCIDOS and m != "tkinter"})
            if mods:
                pipn = " ".join({"PIL": "pillow", "PyQt6": "PyQt6"}.get(m, m) for m in mods)
                out.append(("- Install once: `pip install %s`." if en else "- Instala una vez: `pip install %s`.") % pipn)
            out.append(("- Run it: `python %s`." if en else "- Ejecutalo: `python %s`.") % nombre)
        return "\n".join(out)
    except Exception:
        return ""


def unir_resumen(auto: str, del_modelo: str) -> str:
    """Resumen final = lo que sabe Python + las 2 vinetas del modelo (si el modelo igual escribio titulo, se quita el suyo)."""
    m = "\n".join(l for l in str(del_modelo or "").splitlines() if not re.match(r"^\s*\*\*[^*]+\*\*\s*$", l)).strip()
    return "\n".join(x for x in (auto.strip(), m) if x).strip()


def parsear(texto: str) -> Tuple[str, Dict[str, str]]:
    """(plan, {archivo: codigo}). Acepta FILE: nombre + bloque; si no hay FILE usa el bloque mas largo como main.py."""
    texto = texto or ""
    archivos: Dict[str, str] = {}
    for m in re.finditer(r"FILE:\s*`?([\w./\\-]+)`?\s*\n```[a-zA-Z]*\n(.*?)\n```", texto, re.S):
        archivos[m.group(1).strip().replace("\\", "/")] = m.group(2) + "\n"
    if not archivos:
        bl = re.findall(r"```([a-zA-Z]*)\n(.*?)\n```", texto, re.S)
        if bl:
            leng, cod = max(bl, key=lambda x: len(x[1]))
            # 1-dic (banco comp_v1): el modelo olvido la linea FILE: y una pagina web se guardaba como main.py
            es_html = leng.lower() in ("html", "htm") or re.match(r"\s*(?:<!doctype html|<html\b)", cod, re.I)
            archivos["index.html" if es_html else "main.py"] = cod + "\n"
    plan = re.split(r"FILE:|```", texto, maxsplit=1)[0].strip()
    for _k in list(archivos):   # 6-dic: menu armado por Python (el modelo solo pone la marca en la cabecera)
        if _k.lower().endswith((".html", ".htm")) and "sn-header" in archivos[_k]:
            archivos[_k] = completar_menu(archivos[_k], en=bool(re.search(r"<html\b[^>]*\blang\s*=\s*[\"']en", archivos[_k], re.I)))[0]
    return plan, archivos


def plan_visible(plan: str) -> str:
    """El PLAN que ve el usuario: sin los criterios internos 'CALIDAD:' ni la direccion 'ARTE:' (siguen en el log y en la revision)."""
    t = str(plan or "")
    return re.split(r"\s*\b(?:CALIDAD|ARTE|IDEAS|QUALITY|ART|OWN IDEAS)\s*:", t, maxsplit=1)[0].strip()


def limpiar_cierre(c: str) -> str:
    """Resumen final para el chat: sin el rotulo 'RESUMEN FINAL' y con una vineta por linea (Haiku a veces las escribe
    seguidas en una sola linea: '- Incluye ... - Para abrirla ... - Los filtros ...')."""
    out = []
    for ln in str(c or "").splitlines():
        if re.match(r"^\s*[#*]*\s*(?:RESUMEN FINAL|FINAL SUMMARY)\s*:?\s*[*]*\s*$", ln, re.I):
            continue
        ln = re.sub(r"^\s*\**\s*(?:RESUMEN FINAL|FINAL SUMMARY)\s*\**\s*:\s*", "", ln, flags=re.I)
        m = re.match(r"^(\s*)[-\u2022*]\s+(.*)$", ln)
        if m and re.search(r"\s-\s+[A-Z\u00c1\u00c9\u00cd\u00d3\u00da\u00d1\u00bf\u00a1]", m.group(2)):
            for parte in re.split(r"\s+-\s+(?=[A-Z\u00c1\u00c9\u00cd\u00d3\u00da\u00d1\u00bf\u00a1])", m.group(2)):
                if parte.strip():
                    out.append(m.group(1) + "- " + parte.strip())
            continue
        out.append(ln)
    return "\n".join(out).strip()


def parsear_cierre(texto: str) -> str:
    """Texto que el modelo escribio DESPUES del ultimo bloque de codigo (el resumen final); '' si no hay."""
    t = texto or ""
    i = t.rfind("```")
    if i < 0:
        return ""
    c = t[i + 3:].strip()
    return c if len(c) > 20 else ""


def _modulos_externos(src: str) -> List[str]:
    out = []
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return out
    std = getattr(sys, "stdlib_module_names", None) or set()
    for n in ast.walk(tree):
        nombres = []
        if isinstance(n, ast.Import):
            nombres = [a.name.split(".")[0] for a in n.names]
        elif isinstance(n, ast.ImportFrom) and n.module and n.level == 0:
            nombres = [n.module.split(".")[0]]
        for x in nombres:
            if x not in std and x not in out:
                out.append(x)
    return out


def _tiene_sin_escribir(src: str) -> bool:
    """True si el .py tiene partes sin escribir. Mira solo COMENTARIOS reales (tokenize) y sentencias '...' (ast): antes una regex
    veia '#.' dentro de un texto como "#.#..#" (laberintos, tableros) y lo contaba como '# ...' (falsa alarma, 3 de 30 en el banco)."""
    try:
        import io, tokenize
        for t in tokenize.generate_tokens(io.StringIO(src).readline):
            if t.type == tokenize.COMMENT and re.match(r"#\s*(?:TODO\b|\.\.\.)", t.string):
                return True
        for nodo in ast.walk(ast.parse(src)):
            if isinstance(nodo, ast.Expr) and isinstance(nodo.value, ast.Constant) and nodo.value.value is Ellipsis:
                return True
        return False
    except Exception:
        return bool(re.search(r"^\s*(?:\.\.\.|pass\s*#\s*TODO)\s*$|#\s*TODO|#\s*\.\.\.", src, re.M))


def _clave_rel(r: str) -> str:
    return os.path.normcase(os.path.normpath(str(r or "").replace("\\", "/"))).replace("\\", "/")


_REF_LOCAL_RE = re.compile(r"<(?:link\b[^>]*?\bhref|script\b[^>]*?\bsrc)\s*=\s*[\"']([^\"']+)[\"']", re.I)


def enlaces_rotos_html(nombre: str, html: str, archivos: Dict[str, str], extra_dir: Optional[str] = None) -> List[str]:
    """Errores por cada <link href> / <script src> a un archivo LOCAL que no esta entre los archivos de la respuesta ni en la carpeta.
    (2-dic, bug real: una pagina 'de 3 archivos' enlazaba estilos.css y script.js que nunca se escribieron.)"""
    out = []
    try:
        claves = {_clave_rel(k) for k in (archivos or {})}
        d = os.path.dirname(str(nombre or ""))
        for ref in _REF_LOCAL_RE.findall(html or ""):
            r = ref.strip()
            if not r or re.match(r"(?:[a-z][a-z0-9+.-]*:|//|#)", r, re.I):
                continue
            r = r.split("?")[0].split("#")[0]
            k = _clave_rel(os.path.join(d, r))
            if k in claves or (extra_dir and os.path.exists(os.path.join(str(extra_dir), os.path.join(d, r)))):
                continue
            out.append("%s: enlaza '%s', pero ese archivo no existe (escribelo completo con su propio FILE: o quita el enlace)" % (nombre, ref.strip()))
    except Exception:
        pass
    return out[:5]


def incrustar_hermanos(html: str, archivos: Dict[str, str], nombre_html: str = "") -> str:
    """Copia de la pagina SOLO para revisarla en el navegador escondido: los .css/.js locales que vienen en la misma respuesta
    (todavia no escritos en disco) se pegan dentro, asi la revision ve la pagina completa y no 'ok' con archivos faltantes."""
    try:
        d = os.path.dirname(str(nombre_html or ""))
        mapa = {_clave_rel(k): v for k, v in (archivos or {}).items()}

        def buscar(ref):
            return mapa.get(_clave_rel(os.path.join(d, ref.split("?")[0])))

        def css(m):
            c = buscar(m.group(1))
            return ("<style>\n" + c + "\n</style>") if c is not None else m.group(0)

        def js(m):
            c = buscar(m.group(2))
            if c is None:
                return m.group(0)
            attrs = re.sub(r"\s*\bsrc\s*=\s*[\"'][^\"']*[\"']", "", m.group(1) + m.group(3))
            return "<script" + attrs + ">\n" + c.replace("</script", "<\\/script") + "\n</script>"

        h = re.sub(r"<link\b[^>]*?\bhref\s*=\s*[\"']([^\"':]+?\.css)[\"'][^>]*>", css, str(html or ""), flags=re.I)
        h = re.sub(r"<script\b([^>]*?)\bsrc\s*=\s*[\"']([^\"':]+?\.m?js)[\"']([^>]*)>\s*</script>", js, h, flags=re.I)
        return h
    except Exception:
        return html


def verificar(archivos: Dict[str, str], extra_dir: Optional[str] = None, correr: bool = True,
              segundos: int = 8) -> Tuple[List[str], List[str]]:
    """Revisa gratis. Devuelve (errores, avisos). errores => hace falta la segunda llamada; avisos => solo informar."""
    errores: List[str] = []
    avisos: List[str] = []
    if not archivos:
        return ["no se encontro ningun archivo en el formato FILE: nombre.py"], avisos
    for nombre, src in archivos.items():
        if nombre.lower().endswith((".html", ".htm")):
            if "<html" not in src.lower():
                errores.append("%s: no parece una pagina HTML completa (falta <html>)" % nombre)
            if src.lower().count("<script") != src.lower().count("</script"):
                errores.append("%s: hay un <script> sin cerrar" % nombre)
            if re.search(r'"tool"\s*:\s*"write_file"', src):
                errores.append("%s: el archivo contiene una llamada de herramienta en vez de HTML" % nombre)
            if re.search(r"#\s*TODO|<!--\s*TODO", src):
                errores.append("%s: tiene partes sin escribir (TODO)" % nombre)
            errores += enlaces_rotos_html(nombre, src, archivos, extra_dir)   # 2-dic: index.html enlazaba estilos.css/script.js que no existian
            continue
        if not nombre.endswith(".py"):
            continue
        try:
            ast.parse(src)
        except SyntaxError as e:
            errores.append("%s: error de sintaxis en la linea %s: %s" % (nombre, e.lineno, e.msg))
            continue
        if _tiene_sin_escribir(src):
            errores.append("%s: tiene partes sin escribir (TODO o '...')" % nombre)
        try:
            import tools as _t
            _ur = bool(re.search(r"^\s*(?:from|import)\s+ursina\b", src, re.M))
            for n, ln in [x for x in (_t._nombres_no_definidos(src, nombre) or []) if not (_ur and x[0] == "time")][:6]:
                errores.append("%s: linea %s usa el nombre '%s' que no esta definido" % (nombre, ln, n))
        except Exception:
            pass
    for nombre, src in archivos.items():
        if nombre.endswith(".py") and re.search(r"^\s*(?:from|import)\s+ursina\b", src, re.M):
            errores += _revisar_ursina(nombre, src)
    faltan = []
    for nombre, src in archivos.items():
        for mod in _modulos_externos(src):
            if any(os.path.splitext(os.path.basename(k))[0] == mod for k in archivos):
                continue
            if extra_dir and os.path.exists(os.path.join(extra_dir, mod + ".py")):
                continue
            try:
                if importlib.util.find_spec(mod) is None:
                    faltan.append(mod)
            except Exception:
                faltan.append(mod)
    if faltan:
        avisos.append("falta instalar con pip: " + ", ".join(sorted(set(faltan))))
    if correr and not errores and not faltan:
        err = _correr_sin_ventana(archivos, extra_dir, segundos)
        if err:
            errores.append(err)
    return errores, avisos


URSINA_MODELOS = ("arrow", "circle", "cube", "cube_uv_top", "diamond", "icosphere", "line", "plane", "quad", "sky_dome",
                  "sphere", "wireframe_cube", "wireframe_quad")
_SIMBOLOS_NAIPE = "\u2660\u2665\u2666\u2663\u2664\u2661\u2662\u2667"


def _revisar_ursina(nombre: str, src: str) -> List[str]:
    """Fallos de Ursina que solo se ven al abrir la ventana: modelos que no existen (queda invisible) y simbolos sin fuente."""
    out: List[str] = []
    malos = []
    for m in re.finditer(r"""model\s*=\s*["']([^"']+)["']""", src):
        mod = m.group(1)
        base = mod.rsplit("/", 1)[-1].rsplit(".", 1)[0]
        if base not in URSINA_MODELOS and not os.path.exists(mod) and mod not in malos:
            malos.append(mod)
    if malos:
        out.append("%s: Ursina no tiene los modelos %s (la pieza queda invisible). Modelos que SI existen: %s. "
                   "Para un cilindro/mesa redonda usa un 'circle' aplanado o un 'cube'/'sphere' escalado; para aros usa 'circle' o 'sphere' escalados"
                   % (nombre, ", ".join(repr(x) for x in malos), ", ".join(URSINA_MODELOS)))
    if any(c in src for c in _SIMBOLOS_NAIPE):
        out.append("%s: la fuente de Ursina no dibuja los simbolos de naipes (\u2660\u2665\u2666\u2663), salen vacios: usa letras (S, H, D, C) o colores" % nombre)
    return out


def _correr_sin_ventana(archivos: Dict[str, str], extra_dir: Optional[str], segundos: int) -> str:
    """Ejecuta el programa principal sin ventana. Cuelga vivo >N s = bien (es un bucle de juego). Devuelve '' o el error."""
    principal = next((n for n in archivos if n.endswith(".py")), None)
    if not principal or getattr(sys, "frozen", False):
        return ""
    py = shutil.which("python") or shutil.which("python3")
    if not py:
        return ""
    td = tempfile.mkdtemp(prefix="sovnode_proyecto_")
    try:
        if extra_dir and os.path.isdir(extra_dir):
            for f in os.listdir(extra_dir):
                if f.endswith(".py"):
                    shutil.copyfile(os.path.join(extra_dir, f), os.path.join(td, f))
        for n, src in archivos.items():
            ruta = os.path.join(td, n)
            os.makedirs(os.path.dirname(ruta), exist_ok=True)
            with open(ruta, "w", encoding="utf-8") as fh:
                fh.write(src)
        env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", PYTHONIOENCODING="utf-8")
        try:
            r = subprocess.run([py, principal], cwd=td, env=env, capture_output=True, text=True, timeout=segundos)
        except subprocess.TimeoutExpired:
            return ""
        if r.returncode != 0:
            # traceback mas completo (antes: 6 lineas): ultimas 20, sin la ruta de la carpeta temporal, para que el modelo vea el archivo y la linea
            _lin = (r.stderr or "").strip().splitlines()
            _lin = [re.sub(r'(?<=")[^"]*sovnode_proyecto_\w+[\\/]', "", x) for x in _lin]
            cola = "\n".join(_lin[-max(1, int(os.environ.get("SOVNODE_TRAZA_LINEAS", "20") or 20)):])   # 20 por defecto; el banco compara con 6
            return "al ejecutarlo sin ventana se cae: " + cola
        return ""
    finally:
        shutil.rmtree(td, ignore_errors=True)


def prompt_correccion(prompt: str, texto_previo: str, errores: List[str]) -> str:
    return (prompt + "\n\nTu respuesta anterior tiene estos problemas reales (revisados por Python):\n- " + "\n- ".join(errores) +
            "\nResponde de nuevo con el archivo COMPLETO corregido en el mismo formato FILE: (sin repetir el plan).")


def traza(msg: str) -> None:
    """Deja una linea en logs/proyecto_carril.txt (para saber por que el carril entro o no)."""
    try:
        import time as _t
        d = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "logs")
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "proyecto_carril.txt"), "a", encoding="utf-8") as fh:
            fh.write("%s %s\n" % (_t.strftime("%H:%M:%S"), msg))
    except Exception:
        pass


_NUM = r"(\d+(?:\.\d+)?)"
_RGB_RE = re.compile(r"\bcolor\.rgb\(\s*" + _NUM + r"\s*,\s*" + _NUM + r"\s*,\s*" + _NUM + r"\s*\)")
_RGBA_RE = re.compile(r"\bcolor\.rgba\(\s*" + _NUM + r"\s*,\s*" + _NUM + r"\s*,\s*" + _NUM + r"\s*,\s*" + _NUM + r"\s*\)")


def arreglar_ursina(archivos: Dict[str, str]) -> Tuple[Dict[str, str], List[str]]:
    """Arreglo gratis y seguro: en Ursina 8 `color.rgb(r,g,b)` espera valores 0-1; con 0-255 TODO sale blanco (visto en el poker 3D).
    Si algun canal pasa de 1, se cambia a color.rgb32 / color.rgba32 (que SI usan 0-255). Devuelve (archivos, notas)."""
    out: Dict[str, str] = {}
    notas: List[str] = []
    for n, s in archivos.items():
        if n.endswith(".py") and re.search(r"^\s*(?:from|import)\s+ursina\b", s, re.M):
            def f3(m):
                return "color.rgb32(%s, %s, %s)" % m.groups() if max(float(x) for x in m.groups()) > 1 else m.group(0)

            def f4(m):
                r, g, b, a = m.groups()
                if max(float(r), float(g), float(b)) <= 1:
                    return m.group(0)
                a32 = a if float(a) > 1 else str(int(round(float(a) * 255)))
                return "color.rgba32(%s, %s, %s, %s)" % (r, g, b, a32)
            s2 = _RGBA_RE.sub(f4, _RGB_RE.sub(f3, s))
            if s2 != s:
                notas.append("%s: color.rgb con valores 0-255 cambiado a rgb32 (en Ursina 0-255 deja todo blanco)" % n)
            s = s2
        out[n] = s
    return out, notas


_3D_RE = re.compile(r"\b3d\b|3-d|tridimension|ursina|primera persona|first.person", re.IGNORECASE)

AYUDAS_URSINA_ES = ("\n\n[AYUDAS 3D] Si usas Ursina, en esta carpeta YA existe `ursina_ayudas.py` (NO lo crees ni lo copies): "
    "`from ursina_ayudas import textura_con_texto, carta_textura, etiqueta_sobre, panel_inferior, encuadrar_escena`. "
    "textura_con_texto(texto, fondo=(r,g,b), color_texto=(r,g,b), tam=(256,256)) -> Texture con texto (colores 0-255) para ponerla en un quad; "
    "carta_textura('A','S') -> Texture de una carta de baraja (palos 'S','H','D','C', se dibujan con formas, sin fuente); "
    "etiqueta_sobre(entidad, 'Ana 1000', altura=1.5, separacion=0.0) -> texto flotante que mira a la camara (usa `separacion` para que dos no se encimen); "
    "panel_inferior([('Retirarse', funcion, color.red), ...]) -> devuelve UN panel (Entity) con la barra de botones abajo; para cambiar los botones haz destroy(panel) y vuelve a llamarla (nunca destroy() de una lista ni de una tupla); "
    "encuadrar_escena([mesa, ...], angulo=35) -> pone la camara para que todo quede dentro de la imagen (llamala al final, sin EditorCamera). "
    "Si la camara sigue al jugador: NO llames camera.look_at() en cada frame (inclina el horizonte); mueve solo camera.position y deja la rotacion fija. En Ursina `time.dt` ya esta disponible con `from ursina import *`, no hace falta importar time. "
    "Para TODO texto que flota sobre un objeto 3D usa etiqueta_sobre (no Text en el mundo a mano: se encima). Usalas en vez de escribir ese codigo a mano.")
AYUDAS_URSINA_EN = ("\n\n[3D HELPERS] If you use Ursina, the module `ursina_ayudas.py` ALREADY exists in this folder (do NOT create or copy it): "
    "`from ursina_ayudas import textura_con_texto, carta_textura, etiqueta_sobre, panel_inferior, encuadrar_escena`. "
    "textura_con_texto(text, fondo=(r,g,b), color_texto=(r,g,b), tam=(256,256)) -> Texture with text (0-255 colors) to put on a quad; "
    "carta_textura('A','S') -> playing-card Texture (suits 'S','H','D','C', drawn with shapes, no font needed); "
    "etiqueta_sobre(entity, 'Ana 1000', altura=1.5, separacion=0.0) -> floating text facing the camera (use `separacion` so two labels do not overlap); "
    "panel_inferior([('Fold', function, color.red), ...]) -> returns ONE panel (Entity) with the bottom button bar; to change buttons do destroy(panel) and call it again (never destroy() a list or tuple); "
    "encuadrar_escena([table, ...], angulo=35) -> places the camera so everything fits in view (call it last, without EditorCamera). "
    "For ALL text floating over a 3D object use etiqueta_sobre (do not hand-place world Text: it overlaps). Use them instead of hand-writing that code.")


def ayudas_3d(user_input: str, lang: str = "Español") -> str:
    """Texto de las ayudas 3D si el pedido es 3D; '' si no. Apagar: SOVNODE_3D_HELPERS=0."""
    if os.environ.get("SOVNODE_3D_HELPERS", "1") == "0" or not _3D_RE.search(str(user_input or "")):
        return ""
    return AYUDAS_URSINA_EN if lang == "English" else AYUDAS_URSINA_ES


SYSTEM_WEB_ES = (
    "Eres un desarrollador web experto. El usuario pide una pagina web COMPLETA desde cero. Responde en este orden exacto:\n"
    "1) PLAN: 1 o 2 lineas cortas con las secciones y el estilo.\n"
    "   Justo despues del PLAN escribe una linea 'CALIDAD:' con 4 a 6 criterios concretos que se puedan comprobar MIRANDO el resultado, sacados del pedido (partes que deben verse, proporciones, posiciones, colores, comportamientos), separados por ';'. Construye cumpliendolos TODOS; en el RESUMEN FINAL di con honestidad cuales no lograste.\n"
    "2) La pagina completa en UN solo archivo .html (CSS dentro de <style> y JavaScript dentro de <script>, sin librerias externas ni CDN) con este formato exacto:\n"
    "FILE: <nombre>.html\n```html\n<codigo completo>\n```\n"
    "3) RESUMEN FINAL para el usuario: SOLO 2 vinetas cortas (cada una empieza con '- '), sin titulo: (a) lo que quedo simple, de ejemplo o inventado (se honesto: si usaste cifras, nombres o testimonios de ejemplo, dilo claramente) y los controles si es un juego; (b) una sugerencia concreta de siguiente mejora. SovNode agrega solo el titulo, lo que contiene y como abrirlo.\n"
    "Reglas: completa (sin '...', sin TODO), todo lo que pidio el usuario funcionando, diseno limpio, responsive (viewport y media queries), "
    "textos y datos de ejemplo realistas y claramente de muestra, y el JavaScript sin errores. Nunca uses voseo.\n"
    "REGLA DE HONESTIDAD DEL RESUMEN: describe SOLO lo que el codigo que escribiste hace de verdad al ejecutarse. No afirmes una tecnica (fisica real, XPBD, IA, arrastre, rueda, colisiones) si el codigo no la usa para lo que se ve o se controla; si algo es una aproximacion, un adorno o un control que no cambia nada visible, dilo con esas palabras. Mejor poco y cierto que mucho y falso."
)
SYSTEM_WEB_EN = (
    "You are an expert web developer. The user asks for a COMPLETE web page built from scratch. Reply in exactly this order:\n"
    "1) PLAN: 1 or 2 short lines with the sections and the style.\n"
    "   Right after the PLAN write one line 'QUALITY:' with 4 to 6 concrete criteria that can be checked by LOOKING at the result, taken from the request (parts that must be visible, proportions, positions, colours, behaviours), separated by ';'. Build so that ALL of them are met; in the FINAL SUMMARY say honestly which ones you did not achieve.\n"
    "2) The whole page in ONE .html file (CSS inside <style>, JavaScript inside <script>, no external libraries or CDN) in this exact format:\n"
    "FILE: <name>.html\n```html\n<full code>\n```\n"
    "3) FINAL SUMMARY for the user: ONLY 2 short bullets (each starting with '- '), no title: (a) what is simple, sample or made-up (be honest: if you used sample numbers, names or testimonials, say so clearly) and the controls if it is a game; (b) one concrete next-improvement suggestion. SovNode adds the title, what it contains and how to open it by itself.\n"
    "Rules: complete (no '...', no TODO), everything the user asked for working, clean design, responsive (viewport and media queries), "
    "realistic and clearly sample text and data, and error-free JavaScript.\n"
    "SUMMARY HONESTY RULE: describe ONLY what the code you wrote actually does when it runs. Do not claim a technique (real physics, XPBD, AI, dragging, wheel, collisions) unless the code uses it for what is shown or controlled; if something is an approximation, decoration, or a control that changes nothing visible, say so in those words. Better little and true than much and false."
)
_WEB_RE = re.compile(r"p[aá]gina web|sitio web|website|web ?page|landing|portafolio|portfolio|\bhtml\b|panel web|three\.?js|webgl|import ?map|single[- ]file|\bcanvas\b", re.IGNORECASE)


# ---------------- Guia de DISENO para paginas de negocio (29-nov, medida con bench_web.py: Haiku 5.5, nota 91-97, ~$0.007/pagina) ----------------
DISENO_WEB_ES = """

[DISENO] Sistema de diseno OBLIGATORIO (defínelo en variables CSS en :root y reutilizalo en toda la pagina):
- PALETA: 1 color de marca + 1 de acento + neutros (fondo claro #fafafa con texto #1a1a1a, o fondo oscuro #0f1115 con texto #e8e8ea). Elige la paleta segun el negocio. Contraste de texto >= 4.5:1, nunca texto claro sobre fondo claro.
- TIPOGRAFIA: fuentes del sistema (system-ui, 'Segoe UI', sans-serif; Georgia para titulos elegantes). h1 clamp(2.2rem,5vw,3.6rem) peso 800, h2 2rem, texto 1rem con line-height 1.6, parrafos de max 65ch.
- ESPACIADO: contenedor max-width 1100px centrado, secciones con padding 72px 0 (40px en celular), gap 24px en rejillas. Mucho aire. Nada debe desbordar horizontalmente en celular (390px).
- COMPONENTES: tarjetas con radius 16px y sombra suave que suben 4px al pasar el mouse; botones con relleno de marca, hover mas oscuro y :focus-visible; chips para filtros; cabecera sticky con logo y menu (en celular el menu pasa a un boton).
- HERO: titular grande + subtitulo + 1-2 botones + una ILUSTRACION SVG grande a un lado (debajo en celular), con fondo en degradado sutil.
- IMAGENES: NO uses fotos ni emojis. Dibuja ilustraciones y fondos en SVG inline: formas geometricas, patrones, iconos simples de trazo 2px, siluetas del producto con 2-3 formas y degradado propio. Reutiliza con <symbol> y <use>. Cada tarjeta de producto/plato/curso/foto lleva su ilustracion SVG distinta y reconocible (el plato debe parecer comida, la prenda una prenda).
- SECCIONES segun el tipo: tienda = hero, categorias, rejilla de productos (ilustracion, nombre, precio, boton), beneficios, resenas de ejemplo, contacto, pie. Restaurante = hero, menu por categorias, horarios, ubicacion (mapa dibujado en SVG), reservas, pie. Portafolio = hero, galeria en mosaico, sobre mi con cifras, servicios, contacto. Landing de app = hero con telefono dibujado en SVG, 3 beneficios con iconos, 3 planes de precio (uno destacado), preguntas frecuentes en acordeon, llamada final. Academia = hero, filtros por categoria, tarjetas de curso con nivel/duracion/precio, instructores, registro.
- DETALLES QUE SE NOTAN: aparicion suave al hacer scroll (IntersectionObserver: opacidad + translateY), transiciones de .2s, mensaje de exito visible al enviar formularios o agregar al carrito, estados vacios y de error con texto claro. Todo boton debe hacer algo visible.
- TAMANO: 500-650 lineas en total. Debe terminar SIEMPRE con </html>."""

DISENO_WEB_EN = """

[DESIGN] MANDATORY design system (define it as CSS variables in :root and reuse it everywhere):
- PALETTE: 1 brand colour + 1 accent + neutrals (light #fafafa bg with #1a1a1a text, or dark #0f1115 bg with #e8e8ea text), chosen to fit the business. Text contrast >= 4.5:1.
- TYPOGRAPHY: system fonts (system-ui, 'Segoe UI', sans-serif; Georgia for elegant headings). h1 clamp(2.2rem,5vw,3.6rem) weight 800, h2 2rem, body 1rem / line-height 1.6, paragraphs max 65ch.
- SPACING: centred container max-width 1100px, sections padding 72px 0 (40px on mobile), 24px grid gaps. Nothing may overflow horizontally at 390px.
- COMPONENTS: cards radius 16px with soft shadow lifting 4px on hover; filled brand buttons with darker hover and :focus-visible; filter chips; sticky header with logo and menu (a button on mobile).
- HERO: big headline + subtitle + 1-2 buttons + a large inline SVG illustration beside it (below on mobile), subtle gradient background.
- IMAGES: NO photos or emojis. Draw illustrations and backgrounds as inline SVG (shapes, patterns, 2px-stroke icons, 2-3 shape silhouettes with gradients). Reuse with <symbol>/<use>. Each product/dish/course/photo card gets its own recognizable SVG.
- SECTIONS by type: shop = hero, categories, product grid, benefits, sample reviews, contact, footer. Restaurant = hero, menu by category, hours, location (SVG map), booking, footer. Portfolio = hero, mosaic gallery, about with figures, services, contact. App landing = hero with SVG phone, 3 benefits, 3 pricing plans (one highlighted), FAQ accordion, final CTA. Academy = hero, category filters, course cards, instructors, sign-up.
- NOTICEABLE DETAILS: scroll reveal (IntersectionObserver), .2s transitions, visible success message on form submit / add to cart, empty and error states. Every button must do something visible.
- SIZE: 500-650 lines total. ALWAYS end with </html>."""

_NO_SITIO_RE = re.compile(r"juego|game|simulaci|simulat|\bcanvas\b|three|webgl|shader|fisica|physics|editor|calculadora|calculator|dashboard|panel", re.IGNORECASE)


_SITIO_JUEGOS_RE = re.compile(r"(?:estudio|desarrolladora|tienda|catalogo|comunidad|clan|torneo|servidor|canal|blog|noticias|resenas|pagina|sitio|web|landing)"
                              r"\s+(?:de|para|sobre)\s+(?:un\s+|una\s+|mis\s+|mi\s+|los\s+)?(?:estudio\s+de\s+)?(?:video)?(?:juegos?|games?)(?:\s+indie)?|"
                              r"(?:video)?juegos?\s+indie|esports|e-sports|comunidad\s+gamer|game\s+studio", re.IGNORECASE)


def es_pagina_sitio(user_input: str) -> bool:
    """Pagina web de negocio/presentacion (tienda, restaurante, portafolio, landing, cursos...). No 3D, no juegos, no herramientas."""
    try:
        t = normalizar(user_input)
        if not es_pedido_web(user_input) or es_pedido_3d(user_input) or _NO_SITIO_RE.search(_SITIO_JUEGOS_RE.sub(" ", t)):
            return False   # 11-dic: un sitio SOBRE juegos (estudio, tienda, torneo, comunidad) si es pagina; "haz un juego" no
        return True
    except Exception:
        return False


DISENO_KIT_ES = '\n\n[KIT WEB DE SOVNODE] SovNode inserta en tu archivo un kit probado de CSS y JS (NO es libreria externa). USALO: NO escribas el CSS base ni el JS de menu, filtros, formularios, aparicion, carrito, contadores, pestanas ni precios: ya vienen hechos y probados en celular. Tu archivo lleva SOLO: (1) el TEMA y la LETRA como atributos de <html>; (2) un <style> corto solo con detalles unicos de este pedido; (3) el HTML con estas clases y atributos.\nTEMA Y LETRA: <html lang="es" data-sn-tema="T" data-sn-fuente="F">. Temas (contraste ya comprobado): crema (cafe, panaderia), bosque (natural, eco, spa), oceano (playa, turismo), pastel (heladeria, dulces, ninos), tecno (software, apps), sobrio (abogados, finanzas, consultoria), salud (clinica, dentista, farmacia), energia (gimnasio, deporte), floral (belleza, bodas), tierra (cabanas, rustico), noche (oscuro: tecnologia, gaming, nocturno), grafito (oscuro elegante: barberia, bar, lujo), tinta (oscuro azul con naranja: estudios, agencias, portafolios), selva (oscuro verde con lima: deporte, aventura, eco), vino (oscuro vino con rosa: restaurantes, vinos, belleza), neon (oscuro con violeta y cian: gaming, musica, eventos), papel (claro editorial blanco y negro con rojo: portafolios, revistas, arquitectura), cobalto (claro azul con ocre: consultoria, educacion, tecnologia). Letras: elegante, moderna, divertida, tecnica, calida, clasica, editorial, fuerte (deporte). Para ajustar un color: :root{--acento:#...} en tu <style>. Pagina OSCURA = tema noche, grafito, tinta, selva, vino o neon; NUNCA solo body{background:oscuro} con un tema claro (los textos del tema quedan oscuros sobre oscuro).\n- Cabecera: <header class="sn-header"><div class="sn-wrap sn-bar"><a class="sn-logo" href="#inicio">Marca</a></div></header> y NADA mas (SovNode arma solo el menu y el boton del celular con las secciones que lleven data-sn-nav="Texto corto" de 1 a 3 palabras, en el orden de la pagina, maximo 5: <section class="sn-sec" id="carta" data-sn-nav="Carta">; en tiendas agrega dentro de sn-bar el boton del carrito)\n- Hero: <section class="sn-hero"><div class="sn-wrap sn-hero-grid"><div><h1>..</h1><p>..</p><div class="sn-actions"><a class="sn-btn">..</a><a class="sn-btn sn-btn-ghost">..</a></div></div><div class="sn-art"><div class="sn-ilus"><svg class="sn-i"><use href="#sn-i-cafe"/></svg><svg class="sn-i"><use href="#sn-i-corazon"/></svg><svg class="sn-i"><use href="#sn-i-reloj"/></svg></div><div class="sn-flotante"><svg class="sn-i"><use href="#sn-i-estrella-llena"/></svg><div><b>4,9</b><small>320 opiniones</small></div></div></div></div></section> (eso es la composicion «mancha»; el kit trae 9 mas para el sn-art: <div class=\"sn-comp sn-comp-X\">, X = collage | pila | cel | web | dato | mosaico | foco | arco | vidrio: usa la que diga la DIRECCION DE DISENO con el HTML que trae; sn-flotante es opcional: un dato que da confianza). Variantes: sn-hero sn-hero-centro (todo centrado), sn-hero sn-hero-full (pantalla completa con fondo de color), sn-hero sn-hero-diagonal (bloque de color en diagonal detras del arte), sn-hero sn-hero-malla (fondo de degradado de malla).\n- Secciones: <section class="sn-sec" id=".."> (sn-sec-alt = fondo alterno; sn-banda = fondo del color de marca) con <div class="sn-wrap">, <h2 class="sn-title">, <p class="sn-lead">; dos columnas <div class="sn-split">; filas clave-valor <ul class="sn-rows"><li><span>..</span><b>..</b></li></ul>; lista con check <ul class="sn-check"><li>..</li></ul>. Extras de seccion: sn-ola (ola arriba), sn-fondo-puntos, sn-fondo-rejilla, sn-fondo-diagonal, sn-fondo-degradado.\n- Tarjetas: <div class="sn-grid"><article class="sn-card" data-sn-cat="cafe"><div class="sn-card-art"><svg class="sn-i"><use href="#sn-i-cafe"/></svg></div><div class="sn-card-body"><h3>..</h3><p>..</p><span class="sn-price">$8.00</span><button class="sn-btn">..</button></div></article></div>. Variantes: sn-card sn-card-h (horizontal), sn-card sn-card-color (fondo de color); data-sn-etiqueta="Nuevo" pone una etiqueta.\n- Beneficios o servicios: <div class="sn-grid"><div class="sn-feature" data-sn-reveal><span class="sn-icono"><svg class="sn-i"><use href="#sn-i-rayo"/></svg></span><h3>..</h3><p>..</p></div></div>.\n- Cifras: <div class="sn-cifras"><div class="sn-cifra"><b data-sn-contar="1200" data-sn-sufijo="+">1.200+</b><span>clientes</span></div></div> (cuentan solas al verse; data-sn-prefijo="$" si hace falta).\n- Pasos: <ol class="sn-pasos"><li><h3>..</h3><p>..</p></li></ol>. Linea de tiempo: <ol class="sn-linea"><li><time>2019</time><h3>..</h3><p>..</p></li></ol>.\n- Planes: <div class="sn-periodo" data-sn-periodo><button data-sn-p="mensual" class="on">Mensual</button><button data-sn-p="anual">Anual</button></div><div class="sn-planes"><div class="sn-plan sn-dest" data-sn-etiqueta="Popular"><h3>Pro</h3><p>..</p><span class="sn-monto"><span data-sn-mensual="$19" data-sn-anual="$190">$19</span> <small data-sn-mensual="/mes" data-sn-anual="/ano">/mes</small></span><ul><li>..</li></ul><a class="sn-btn">..</a></div></div> (sin data-sn-periodo si no hay precio anual).\n- Pestanas: <div data-sn-tabs><div class="sn-tablist"><button data-sn-tab="a" class="on">..</button><button data-sn-tab="b">..</button></div><div data-sn-panel="a">..</div><div data-sn-panel="b" hidden>..</div></div>.\n- Tabla: <div class="sn-tabla"><table><thead><tr><th>..</th></tr></thead><tbody><tr><td>..</td></tr></tbody></table></div> (class="sn-dest" resalta una celda).\n- Preguntas: <div class="sn-faq" data-sn-uno><details><summary>Pregunta</summary><p>Respuesta</p></details></div>.\n- ESTRUCTURA (para que no todas las paginas tengan el mismo guion; usa las que pida la DIRECCION): hero tipografico <section class="sn-hero sn-hero-tipo"> (titular gigante, ilustracion chica); bento <div class="sn-bento"><div class="sn-caja sn-caja-grande sn-caja-color"><svg class="sn-i"><use href="#sn-i-rayo"/></svg><h3>..</h3><p>..</p></div><div class="sn-caja">..</div><div class="sn-caja sn-caja-ancha">..</div></div> (4 columnas: sn-caja-grande 2x2, sn-caja-ancha 2x1, sn-caja-alta 1x2; 4-6 cajas que llenen la rejilla); cinta <div class="sn-cinta"><span>Frase corta</span><span>..</span></div> (entre dos secciones; sn-cinta-suave = sin fondo); carril <div class="sn-carril">tarjetas o figuras</div> (se desliza de lado); seccion fija <section class="sn-sec"><div class="sn-wrap sn-fija"><div class="sn-fija-lado"><span class="sn-fija-num">01</span><h2>..</h2><p>..</p></div><div class="sn-fija-pasos"><article><h3>..</h3><p>..</p></article>...</div></div></section> (3-5 pasos); tarjeta minima sn-card sn-card-min.\n- Llamada final: <section class="sn-cta"><div class="sn-wrap"><h2>..</h2><p>..</p><div class="sn-actions"><a class="sn-btn">..</a></div></div></section>.\n- Filtros: <div class="sn-chips"><button class="sn-chip on" data-sn-filtro="todos">Todos</button><button class="sn-chip" data-sn-filtro="cafe">..</button></div> (= data-sn-cat de las tarjetas) y despues <p class="sn-empty">No hay resultados.</p>. Galeria con visor (clic para ampliar): <div class="sn-gallery"><figure class="sn-tile"><svg class="sn-i"><use href="#sn-i-tijeras"/></svg><figcaption>..</figcaption></figure></div>.\n- Opiniones: <blockquote class="sn-quote"><span class="sn-estrellas" data-sn-nota="4.5"></span>texto<cite>Nombre</cite></blockquote>; varias en carrusel <div class="sn-carrusel" data-sn-carrusel data-sn-auto="6">..</div> o en rejilla <div class="sn-opiniones">..</div>.\n- Abierto ahora: <span class="sn-abierto" data-sn-horario="lun-vie 08:00-20:00; sab 09:00-14:00; dom cerrado"></span> (calcula solo si esta abierto y cuando abre; en el hero o junto al horario).\n- WhatsApp flotante (negocios): al final del body <a class="sn-wa" data-sn-wa="NUMERO" data-sn-wa-texto="Hola, quiero ...">Escribenos</a>. NUMERO = el real con codigo de pais; si el usuario no lo dio usa 0000000000 (el boton avisa que es de ejemplo) y dilo en el resumen. NUNCA inventes un numero.\n- La cabecera se encoge al bajar y marca la seccion visible: los enlaces del menu deben apuntar a ids reales. Escribe un <title> claro y <meta name="description" content="una frase">: SovNode completa la vista previa para redes, el color y el icono de pestana.\n- Formulario: <form class="sn-form" data-sn-form data-sn-ok="Gracias {nombre}, recibimos tu reserva (demostracion)."><label class="sn-field">Nombre<input name="nombre" required data-sn-min="2"></label> ... <button class="sn-btn" type="submit">Enviar</button></form> (valida solo: required, type=email, data-sn-futuro, data-sn-despues="#llegada", min/max).\n- Carrito (tiendas): <body data-sn-moneda="$">; <button class="sn-btn" data-sn-add="Nombre" data-price="18">Anadir</button>; en la cabecera <button class="sn-btn sn-btn-alt" data-sn-cart-toggle>Carrito <span class="sn-badge" data-sn-cart-count>0</span></button>; al final del body <aside class="sn-cart"><button class="sn-btn sn-btn-ghost" data-sn-cart-close>Cerrar</button><p class="sn-cart-empty">Carrito vacio.</p><ul data-sn-cart-list></ul><div class="sn-cart-total"><span>Total</span><span data-sn-cart-total>$0.00</span></div><button class="sn-btn" data-sn-checkout>Pagar</button><p data-sn-cart-msg role="status"></p></aside>.\n- ENTRADA ANIMADA (al abrir la pagina, ponla SIEMPRE): <html ... data-sn-entrada="ESTILO">; ESTILO = palabras | letras | lineas | maquina (como se arma el h1 del hero), opcional + cortina (paneles de color que suben) o cargador (contador 0-100 con el nombre), opcional + zoom (la imagen del hero llega desde cerca). Ej.: data-sn-entrada="cortina letras". Elige segun el tono: lujo/elegante = cortina lineas; divertido = letras; tecnologia = cargador maquina; sobrio (abogados, salud) = palabras sola.\n- PARTICULAS (efecto llamativo, en el sn-art del hero): <div class="sn-particulas" data-sn-particulas="FUENTE" data-sn-modo="armar"></div>; FUENTE = un nombre de icono (helado), texto:PALABRA corta, la RUTA de un LOGO del usuario con fondo transparente (una foto con fondo se ve como ruido: esa va con sn-foto), o #ID de una FORMA PROPIA que dibujes si el usuario pide algo que no es un icono (una cabeza, una guitarra): <svg id="forma-x" viewBox="0 0 200 200" hidden><path d=".."/></svg> = silueta RELLENA, grande, simple y reconocible (perfil, contorno), sin colores ni detalles finos. data-sn-modo = armar | lluvia | explosion | remolino; data-sn-efecto (al pasar el mouse) = alejar | atraer | remolino | onda; data-sn-color = marca | acento | imagen (colores de la foto). Se arman solas y reaccionan al mouse. Maximo 1 por pagina.\n- Extras de ambiente: <body class="sn-grano"> (grano de pelicula sutil, va bien con temas oscuros o editoriales); class="sn-aurora" en una seccion o el hero (manchas de color que se mueven lento).\n- Aparicion: data-sn-reveal en titulos y tarjetas. Footer: <footer class="sn-footer"><div class="sn-wrap">..</div></footer>. Todo se activa SOLO por esos atributos: no llames a nada.\nPROFUNDIDAD 3D (opcional): data-sn-3d en el <body> = relieve, tarjetas que se inclinan y hero en capas. Si el tema pide algo moderno, divertido o premium; NO en estilos sobrios (abogados, salud). Titulo con volumen: class="sn-3d-texto" en el h1, solo en temas divertidos.\nRESALTADO: <span class="sn-resalta">1 a 3 palabras</span> = la palabra que da sentido (el beneficio o lo que hace distinto al negocio). Maximo 1 en el h1 y 1-2 en titulos de seccion; NUNCA en parrafos, botones ni menus. El estilo va en <html data-sn-resalta="tinta|marcador|subrayado|caja"> (la DIRECCION dice cual); SovNode le pone la letra de resaltado que combina con la letra de la pagina.\nEFECTOS (usalos SOLO si se cumple su condicion; SovNode agrega solo los efectos de movimiento de lineas, cintas, tarjetas y botones): COMPARADOR antes/despues si hay fotos o datos de antes y despues: <div class="sn-comparar" data-sn-comparar><div class="sn-antes">..</div><div class="sn-despues">..</div></div> (mismo tipo de contenido en los dos; data-sn-etiquetas="Antes|Despues" opcional); CUENTA REGRESIVA si hay una fecha FUTURA (evento, lanzamiento, oferta): <div class="sn-cuenta" data-sn-cuenta="2027-03-14T20:00" data-sn-fin="Texto al llegar"></div>; ESCRIBIR AL BAJAR para UNA frase clave (hasta 20 palabras): data-sn-escribir en ese h2 o p. Maximo 1 de cada uno.\nICONOS: <svg class="sn-i"><use href="#sn-i-NOMBRE"/></svg>; SovNode inserta solo los que uses (no los dibujes). {ICONOS}. Si NINGUNO sirve, dibuja el tuyo igual: <svg class="sn-i" viewBox="0 0 24 24"><path d=".."/></svg> (24x24, solo trazo, sin colores).\nIMAGENES: NO fotos inventadas ni emojis; usa los ICONOS. Un dibujo grande propio solo para lo que no es un icono (mapa de ubicacion, escena unica). Si el usuario adjunto imagenes (bloque «imagenes del usuario»), usalas con esas rutas exactas: logo -> <a class="sn-logo"><img src="RUTA" alt="Nombre"></a> (el logo NO se repite en el hero); foto -> <img class="sn-foto" src="RUTA" alt=".."> en sn-art o una seccion; fondo -> <section class="sn-hero sn-hero-imagen" style="--sn-fondo:url(RUTA)">. Nunca inventes nombres de imagen.\nIDEAS por negocio (no son un orden fijo; si hay DIRECCION DE DISENO, manda ella): tienda = hero, filtros, tarjetas con carrito, beneficios, opiniones en carrusel, llamada final, WhatsApp; restaurante/cafeteria = hero con flotante y sn-abierto, carta con filtros, horarios (sn-rows), ubicacion, opiniones, reservas, WhatsApp; belleza/barberia = hero con sn-abierto, servicios con precios, galeria, opiniones, horario, WhatsApp; servicios profesionales = hero, servicios (sn-feature), pasos, cifras, opiniones, preguntas, contacto, WhatsApp; software/app = hero-full, beneficios, pestanas o pasos, cifras, planes, preguntas, llamada final; gimnasio = hero-full, planes, horarios con sn-abierto, cifras, opiniones, llamada final, WhatsApp; portafolio = hero-centro, galeria, linea de tiempo, servicios, contacto; cursos = hero, filtros, tarjetas, pasos, preguntas, inscripcion. Todo boton hace algo visible. Datos inventados: UNA nota en el pie, no "(ejemplo)" en cada dato. TAMANO: 250-400 lineas; termina SIEMPRE con </html>.'

DISENO_KIT_EN = '\n\n[SOVNODE WEB KIT] SovNode inserts a tested CSS+JS kit into your file (it is NOT an external library). USE IT: do NOT write base CSS or JS for menu, filters, forms, reveal, cart, counters, tabs or pricing: they are done and tested on mobile. Your file contains ONLY: (1) the THEME and FONT as attributes of <html>; (2) a short <style> with only the unique details of this request; (3) HTML using these classes/attributes.\nTHEME AND FONT: <html lang="en" data-sn-tema="T" data-sn-fuente="F">. Themes (contrast already checked): crema (cafe, bakery), bosque (natural, eco, spa), oceano (beach, travel), pastel (ice cream, sweets, kids), tecno (software, apps), sobrio (lawyers, finance, consulting), salud (clinic, dentist, pharmacy), energia (gym, sports), floral (beauty, weddings), tierra (cabins, rustic), noche (dark: tech, gaming, nightlife), grafito (dark elegant: barber, bar, luxury), tinta (dark navy with orange: studios, agencies, portfolios), selva (dark green with lime: sports, adventure, eco), vino (dark wine with rose: restaurants, wine, beauty), neon (dark with violet and cyan: gaming, music, events), papel (light editorial black and white with red: portfolios, magazines, architecture), cobalto (light blue with ochre: consulting, education, tech). Fonts: elegante, moderna, divertida, tecnica, calida, clasica, editorial, fuerte (sports). To tweak a color: :root{--acento:#...} in your <style>. DARK page = theme noche, grafito, tinta, selva, vino or neon; NEVER just body{background:dark} with a light theme (theme texts end up dark on dark).\n- Header: <header class="sn-header"><div class="sn-wrap sn-bar"><a class="sn-logo" href="#inicio">Brand</a></div></header> and NOTHING else (SovNode builds the menu and the mobile button by itself from the sections that carry data-sn-nav="Short text" of 1-3 words, in page order, at most 5: <section class="sn-sec" id="menu" data-sn-nav="Menu">; in shops add the cart button inside sn-bar)\n- Hero: <section class="sn-hero"><div class="sn-wrap sn-hero-grid"><div><h1>..</h1><p>..</p><div class="sn-actions"><a class="sn-btn">..</a><a class="sn-btn sn-btn-ghost">..</a></div></div><div class="sn-art"><div class="sn-ilus"><svg class="sn-i"><use href="#sn-i-cafe"/></svg><svg class="sn-i"><use href="#sn-i-corazon"/></svg><svg class="sn-i"><use href="#sn-i-reloj"/></svg></div><div class="sn-flotante"><svg class="sn-i"><use href="#sn-i-estrella-llena"/></svg><div><b>4.9</b><small>320 reviews</small></div></div></div></div></section> (that is the «mancha» composition; the kit has 9 more for sn-art: <div class=\"sn-comp sn-comp-X\">, X = collage | pila | cel | web | dato | mosaico | foco | arco | vidrio: use the one the DESIGN DIRECTION gives, with its HTML; sn-flotante is optional: a trust fact). Variants: sn-hero sn-hero-centro (centered), sn-hero sn-hero-full (full screen with color background), sn-hero sn-hero-diagonal (diagonal color block behind the art), sn-hero sn-hero-malla (mesh gradient background).\n- Sections: <section class="sn-sec" id=".."> (sn-sec-alt = alternate bg; sn-banda = brand color bg) with <div class="sn-wrap">, <h2 class="sn-title">, <p class="sn-lead">; two columns <div class="sn-split">; key-value rows <ul class="sn-rows"><li><span>..</span><b>..</b></li></ul>; check list <ul class="sn-check"><li>..</li></ul>. Section extras: sn-ola (wave on top), sn-fondo-puntos, sn-fondo-rejilla, sn-fondo-diagonal, sn-fondo-degradado.\n- Cards: <div class="sn-grid"><article class="sn-card" data-sn-cat="coffee"><div class="sn-card-art"><svg class="sn-i"><use href="#sn-i-cafe"/></svg></div><div class="sn-card-body"><h3>..</h3><p>..</p><span class="sn-price">$8.00</span><button class="sn-btn">..</button></div></article></div>. Variants: sn-card sn-card-h (horizontal), sn-card sn-card-color (color background); data-sn-etiqueta="New" adds a badge.\n- Benefits or services: <div class="sn-grid"><div class="sn-feature" data-sn-reveal><span class="sn-icono"><svg class="sn-i"><use href="#sn-i-rayo"/></svg></span><h3>..</h3><p>..</p></div></div>.\n- Stats: <div class="sn-cifras"><div class="sn-cifra"><b data-sn-contar="1200" data-sn-sufijo="+">1,200+</b><span>clients</span></div></div> (they count up when seen; data-sn-prefijo="$" if needed).\n- Steps: <ol class="sn-pasos"><li><h3>..</h3><p>..</p></li></ol>. Timeline: <ol class="sn-linea"><li><time>2019</time><h3>..</h3><p>..</p></li></ol>.\n- Pricing: <div class="sn-periodo" data-sn-periodo><button data-sn-p="mensual" class="on">Monthly</button><button data-sn-p="anual">Yearly</button></div><div class="sn-planes"><div class="sn-plan sn-dest" data-sn-etiqueta="Popular"><h3>Pro</h3><p>..</p><span class="sn-monto"><span data-sn-mensual="$19" data-sn-anual="$190">$19</span> <small data-sn-mensual="/mo" data-sn-anual="/yr">/mo</small></span><ul><li>..</li></ul><a class="sn-btn">..</a></div></div> (no data-sn-periodo if there is no yearly price).\n- Tabs: <div data-sn-tabs><div class="sn-tablist"><button data-sn-tab="a" class="on">..</button><button data-sn-tab="b">..</button></div><div data-sn-panel="a">..</div><div data-sn-panel="b" hidden>..</div></div>.\n- Table: <div class="sn-tabla"><table><thead><tr><th>..</th></tr></thead><tbody><tr><td>..</td></tr></tbody></table></div> (class="sn-dest" highlights a cell).\n- FAQ: <div class="sn-faq" data-sn-uno><details><summary>Question</summary><p>Answer</p></details></div>.\n- STRUCTURE (so pages do not all follow the same script; use the ones the DIRECTION asks for): typographic hero <section class="sn-hero sn-hero-tipo"> (giant headline, small illustration); bento <div class="sn-bento"><div class="sn-caja sn-caja-grande sn-caja-color"><svg class="sn-i"><use href="#sn-i-rayo"/></svg><h3>..</h3><p>..</p></div><div class="sn-caja">..</div><div class="sn-caja sn-caja-ancha">..</div></div> (4 columns: sn-caja-grande 2x2, sn-caja-ancha 2x1, sn-caja-alta 1x2; 4-6 boxes that fill the grid); marquee <div class="sn-cinta"><span>Short phrase</span><span>..</span></div> (between two sections; sn-cinta-suave = no background); rail <div class="sn-carril">cards or figures</div> (slides sideways); sticky section <section class="sn-sec"><div class="sn-wrap sn-fija"><div class="sn-fija-lado"><span class="sn-fija-num">01</span><h2>..</h2><p>..</p></div><div class="sn-fija-pasos"><article><h3>..</h3><p>..</p></article>...</div></div></section> (3-5 steps); minimal card sn-card sn-card-min.\n- Final call to action: <section class="sn-cta"><div class="sn-wrap"><h2>..</h2><p>..</p><div class="sn-actions"><a class="sn-btn">..</a></div></div></section>.\n- Filters: <div class="sn-chips"><button class="sn-chip on" data-sn-filtro="todos">All</button><button class="sn-chip" data-sn-filtro="coffee">..</button></div> (= cards\' data-sn-cat) and after it <p class="sn-empty">No results.</p>. Gallery with viewer (click to enlarge): <div class="sn-gallery"><figure class="sn-tile"><svg class="sn-i"><use href="#sn-i-tijeras"/></svg><figcaption>..</figcaption></figure></div>.\n- Reviews: <blockquote class="sn-quote"><span class="sn-estrellas" data-sn-nota="4.5"></span>text<cite>Name</cite></blockquote>; several as a carousel <div class="sn-carrusel" data-sn-carrusel data-sn-auto="6">..</div> or a grid <div class="sn-opiniones">..</div>.\n- Open now: <span class="sn-abierto" data-sn-horario="mon-fri 08:00-20:00; sat 09:00-14:00; sun closed"></span> (computes open/closed and next opening; in the hero or next to the hours).\n- Floating WhatsApp (businesses): at the end of body <a class="sn-wa" data-sn-wa="NUMBER" data-sn-wa-texto="Hi, I want ...">Message us</a>. NUMBER = the real one with country code; if the user gave none use 0000000000 (the button says it is a sample) and say so in the summary. NEVER invent a number.\n- The header shrinks on scroll and highlights the visible section: menu links must point to real ids. Write a clear <title> and <meta name="description" content="one sentence">: SovNode adds the social preview, color and tab icon.\n- Form: <form class="sn-form" data-sn-form data-sn-ok="Thanks {name}, booking received (demo)."><label class="sn-field">Name<input name="name" required data-sn-min="2"></label> ... <button class="sn-btn" type="submit">Send</button></form> (validates itself: required, type=email, data-sn-futuro, data-sn-despues="#arrival", min/max).\n- Cart (shops): <body data-sn-moneda="$">; <button class="sn-btn" data-sn-add="Name" data-price="18">Add</button>; in the header <button class="sn-btn sn-btn-alt" data-sn-cart-toggle>Cart <span class="sn-badge" data-sn-cart-count>0</span></button>; at the end of body <aside class="sn-cart"><button class="sn-btn sn-btn-ghost" data-sn-cart-close>Close</button><p class="sn-cart-empty">Cart is empty.</p><ul data-sn-cart-list></ul><div class="sn-cart-total"><span>Total</span><span data-sn-cart-total>$0.00</span></div><button class="sn-btn" data-sn-checkout>Pay</button><p data-sn-cart-msg role="status"></p></aside>.\n- INTRO ANIMATION (on page open, ALWAYS add it): <html ... data-sn-entrada="STYLE">; STYLE = palabras | letras | lineas | maquina (how the hero h1 builds), optional + cortina (color panels slide up) or cargador (0-100 counter with the name), optional + zoom (the hero image arrives from close up). E.g. data-sn-entrada="cortina letras". Match the tone: luxury/elegant = cortina lineas; playful = letras; tech = cargador maquina; sober (lawyers, health) = palabras alone.\n- PARTICLES (eye-catching effect, in the hero sn-art): <div class="sn-particulas" data-sn-particulas="SOURCE" data-sn-modo="armar"></div>; SOURCE = an icon name (helado), texto:SHORTWORD, the PATH of a user LOGO with a transparent background (a photo with a background looks like noise: use sn-foto for it), or #ID of a CUSTOM SHAPE you draw when the user asks for something that is not an icon (a head, a guitar): <svg id="forma-x" viewBox="0 0 200 200" hidden><path d=".."/></svg> = a FILLED silhouette, big, simple and recognizable (profile, outline), no colors or fine details. data-sn-modo = armar | lluvia | explosion | remolino; data-sn-efecto (on mouse hover) = alejar | atraer | remolino | onda; data-sn-color = marca | acento | imagen (photo colors). They assemble by themselves and react to the mouse. At most 1 per page.\n- Ambient extras: <body class="sn-grano"> (subtle film grain, good with dark or editorial themes); class="sn-aurora" on a section or the hero (slow moving color blobs).\n- Reveal: data-sn-reveal on titles and cards. Footer: <footer class="sn-footer"><div class="sn-wrap">..</div></footer>. Everything turns on BY ITSELF from those attributes: call nothing.\n3D DEPTH (optional): data-sn-3d on the <body> = relief, tilting cards and layered hero. For modern, playful or premium themes; NOT for sober styles (lawyers, health). Extruded title: class="sn-3d-texto" on the h1, only for playful themes.\nHIGHLIGHT: <span class="sn-resalta">1 to 3 words</span> = the word that carries the meaning (the benefit or what makes the business different). At most 1 in the h1 and 1-2 in section titles; NEVER in paragraphs, buttons or menus. The style goes on <html data-sn-resalta="tinta|marcador|subrayado|caja"> (the DIRECTION says which); SovNode gives it the highlight font that matches the page font.\nEFFECTS (use them ONLY when their condition holds; SovNode adds the motion effects of timelines, marquees, cards and buttons by itself): BEFORE/AFTER SLIDER when there are before/after photos or data: <div class="sn-comparar" data-sn-comparar><div class="sn-antes">..</div><div class="sn-despues">..</div></div> (same kind of content on both; optional data-sn-etiquetas="Before|After"); COUNTDOWN when there is a FUTURE date (event, launch, sale): <div class="sn-cuenta" data-sn-cuenta="2027-03-14T20:00" data-sn-fin="Text when it arrives"></div>; TYPE ON SCROLL for ONE key sentence (up to 20 words): data-sn-escribir on that h2 or p. At most 1 of each.\nICONS: <svg class="sn-i"><use href="#sn-i-NAME"/></svg>; SovNode inserts only the ones you use (do not draw them). Names (Spanish): {ICONOS}. If NONE fits, draw your own the same way: <svg class="sn-i" viewBox="0 0 24 24"><path d=".."/></svg> (24x24, stroke only, no colors).\nIMAGES: NO invented photos or emojis; use the ICONS. A big custom drawing only for what is not an icon (location map, a unique scene). If the user attached images (block «imagenes del usuario»), use them with those exact paths: logo -> <a class="sn-logo"><img src="PATH" alt="Name"></a> (do NOT repeat the logo in the hero); photo -> <img class="sn-foto" src="PATH" alt=".."> in sn-art or a section; background -> <section class="sn-hero sn-hero-imagen" style="--sn-fondo:url(PATH)">. Never invent image names.\nIDEAS per business (not a fixed order; if there is a DESIGN DIRECTION, it wins): shop = hero, filters, cards with cart, benefits, review carousel, final CTA, WhatsApp; restaurant/cafe = hero with flotante and sn-abierto, filtered menu, hours (sn-rows), location, reviews, booking, WhatsApp; beauty/barber = hero with sn-abierto, priced services, gallery, reviews, hours, WhatsApp; professional services = hero, services (sn-feature), steps, stats, reviews, FAQ, contact, WhatsApp; software/app = hero-full, benefits, tabs or steps, stats, pricing, FAQ, final CTA; gym = hero-full, pricing, hours with sn-abierto, stats, reviews, final CTA, WhatsApp; portfolio = hero-centro, gallery, timeline, services, contact; courses = hero, filters, cards, steps, FAQ, enrolment. Every button does something visible. Made-up data: ONE note in the footer, not "(sample)" on every item. SIZE: 250-400 lines; ALWAYS end with </html>.'


def kit_activo() -> bool:
    return os.environ.get("SOVNODE_KIT", "1") != "0"


def libreria_kit():
    """(css, js) del kit web; ('', '') si faltan los archivos."""
    base = os.path.dirname(os.path.abspath(__file__))
    try:
        with open(os.path.join(base, "webkit.css"), encoding="utf-8") as fh:
            c = fh.read()
        with open(os.path.join(base, "webkit.js"), encoding="utf-8") as fh:
            j = fh.read()
        return c, j
    except Exception:
        return "", ""


KIT_ULTIMO = {}


def inyectar_kit(html: str) -> str:
    """Si la pagina usa el kit (clases sn-* o atributos data-sn-*) y no lo trae, inserta el CSS antes del primer <style> (o antes de </head>)
    y el JS antes de </body>. Idempotente."""
    h = str(html or "")
    if "SNKIT v1" in h or not kit_activo():
        return h
    if not re.search(r"class=[\"'][^\"']*\bsn-[a-z]|data-sn-", h):
        return h
    css, js = libreria_kit()
    if not css or not js:
        return h
    global KIT_ULTIMO
    try:   # 4-dic: kit A MEDIDA: solo el CSS y el JS que esta pagina usa (kit_dinamico.py; SOVNODE_KIT_DINAMICO=0 = completo)
        import kit_dinamico as _KD
        _c0, _j0 = len(css), len(js)
        css, js, _info = _KD.kit_a_medida(h, css, js)
        KIT_ULTIMO = dict(_info, completo=_c0 + _j0, medida=len(css) + len(js))
    except Exception:
        KIT_ULTIMO = {}
    bloque_css = '<style id="sn-kit">\n' + css + '\n</style>\n'
    m = re.search(r"<style\b", h, re.I)
    if m:
        h = h[:m.start()] + bloque_css + h[m.start():]
    elif re.search(r"</head>", h, re.I):
        h = re.sub(r"</head>", lambda _m: bloque_css + "</head>", h, count=1, flags=re.I)
    else:
        h = bloque_css + h
    if not js:   # la pagina no usa ninguna parte con JS del kit
        return h
    bloque_js = '<script id="sn-kit-js">\n' + js + '\n</script>\n'
    if re.search(r"</body>", h, re.I):
        k = h.lower().rfind("</body>")
        return h[:k] + bloque_js + h[k:]
    return h + bloque_js


# ---------------- Iconos del kit web (webkit_iconos.svg): SovNode inserta SOLO los simbolos que la pagina usa ----------------
_ICONOS_CACHE = {}


def _iconos_libreria():
    """({nombre: '<symbol ...>...</symbol>'}, {sinonimo: nombre}). Vacio si faltan los archivos."""
    if _ICONOS_CACHE:
        return _ICONOS_CACHE["sym"], _ICONOS_CACHE["alias"]
    import json
    base = os.path.dirname(os.path.abspath(__file__))
    sym, alias = {}, {}
    try:
        with open(os.path.join(base, "webkit_iconos.svg"), encoding="utf-8") as fh:
            for m in re.finditer(r'<symbol id="sn-i-([a-z0-9-]+)"[^>]*>.*?</symbol>', fh.read(), re.S):
                sym[m.group(1)] = m.group(0)
        with open(os.path.join(base, "webkit_iconos_alias.json"), encoding="utf-8") as fh:
            alias = json.load(fh)
    except Exception:
        pass
    if sym:
        _ICONOS_CACHE["sym"], _ICONOS_CACHE["alias"] = sym, alias
    return sym, alias


def iconos_nombres():
    return list(_iconos_libreria()[0])


def _nombre_simple(t: str) -> str:
    """Minusculas y sin tildes, NADA mas. (normalizar() corrige hacia el vocabulario de pedidos: 'montana'->'monta', 'cama'->'cambia';
    sirve para entender pedidos, no para nombres de iconos, temas o fuentes.)"""
    t = unicodedata.normalize("NFD", str(t or ""))
    return "".join(c for c in t if unicodedata.category(c) != "Mn").lower().strip()


def _icono_resuelto(nombre: str):
    """(simbolo_real, modo) para un nombre pedido. modo: 'exacto', 'sinonimo' o 'generico' (no existe: se dibuja 'brillo')."""
    sym, alias = _iconos_libreria()
    n = _nombre_simple(nombre).replace(" ", "-").replace("_", "-")
    if n in sym:
        return n, "exacto"
    if n in alias:
        return alias[n], "sinonimo"
    if n.endswith("s") and n[:-1] in sym:
        return n[:-1], "sinonimo"
    return ("brillo" if "brillo" in sym else next(iter(sym), "")), "generico"


def iconos_info(html: str):
    """(usados, desconocidos) en la pagina, para el log."""
    h = re.sub(r'<svg id="sn-iconos"[^>]*>.*?</svg>', "", str(html or ""), flags=re.S)
    propios = set(re.findall(r'id=["\']sn-i-([A-Za-z0-9_\-]+)["\']', h))
    pedidos = sorted(set(re.findall(r'#sn-i-([A-Za-z0-9_\-]+)', h)))
    return pedidos, [p for p in pedidos if p not in propios and _icono_resuelto(p)[1] == "generico" and p != "brillo"]


def inyectar_iconos(html: str) -> str:
    """Inserta (o rehace) un sprite oculto con los simbolos #sn-i-* que la pagina usa, justo despues de <body>. Idempotente:
    si la pagina se edita y usa iconos nuevos, el sprite se rehace. Un nombre desconocido recibe un simbolo con ESE id y el dibujo
    del sinonimo o del icono generico, asi el <use> nunca queda vacio."""
    h = str(html or "")
    if not kit_activo() or ("#sn-i-" not in h and "data-sn-particulas" not in h):
        return h
    sym, _alias = _iconos_libreria()
    if not sym:
        return h
    h = re.sub(r'\n?<svg id="sn-iconos"[^>]*>.*?</svg>\n?', "", h, flags=re.S)   # quita exactamente lo que se inserto (idempotente)
    propios = set(re.findall(r'id=["\']sn-i-([A-Za-z0-9_\-]+)["\']', h))   # iconos que el modelo dibujo el mismo: se respetan
    pedidos = set(re.findall(r'#sn-i-([A-Za-z0-9_\-]+)', h))
    pedidos |= {re.sub(r"^#?sn-i-", "", x) for x in re.findall(r'data-sn-particulas=["\']((?:#sn-i-)?[A-Za-z0-9_\-]+)["\']', h)}   # '#otra-id' es una forma propia, no un icono   # nubes de particulas con forma de icono
    pedidos = sorted(pedidos - propios)
    piezas = []
    for p in pedidos:
        real, _ok = _icono_resuelto(p)
        s = sym.get(real, "")
        if s:
            piezas.append(s.replace('id="sn-i-%s"' % real, 'id="sn-i-%s"' % p, 1))
    if not piezas:
        return h
    sprite = ('<svg id="sn-iconos" xmlns="http://www.w3.org/2000/svg" aria-hidden="true" focusable="false" '
              'style="position:absolute;width:0;height:0;overflow:hidden">' + "".join(piezas) + "</svg>\n")
    _ini = h.lower().find("</head>")   # la etiqueta <body> real esta despues de </head> (no un texto dentro de un <style> o comentario)
    m = re.compile(r"<body\b[^>]*>", re.I).search(h, _ini if _ini >= 0 else 0)
    if m:
        return h[:m.end()] + "\n" + sprite + h[m.end():]
    return sprite + h


# ---------------- Kit 1.3: tema y letra en <html>, fuentes de Google, nombres de iconos para la guia ----------------
_FUENTES_GOOGLE = {   # 11-dic: cada pareja trae tambien su letra de RESALTADO (ver --fuente-resalta en webkit.css)
    "elegante": "family=Playfair+Display:ital,wght@0,600;0,700;1,600&family=Source+Sans+3:wght@400;600",
    "moderna": "family=Plus+Jakarta+Sans:wght@400;500;700;800&family=Instrument+Serif:ital@1",
    "divertida": "family=Fredoka:wght@500;600;700&family=Nunito:wght@400;600;700&family=Caveat:wght@700",
    "tecnica": "family=Space+Grotesk:wght@500;700&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@500",
    "calida": "family=Fraunces:ital,wght@0,600;0,700;1,600&family=Work+Sans:wght@400;500;600",
    "clasica": "family=Lora:ital,wght@0,600;0,700;1,600&family=Source+Sans+3:wght@400;600",
    "editorial": "family=DM+Serif+Display:ital@0;1&family=DM+Sans:wght@400;500;700",
    "fuerte": "family=Oswald:wght@500;600;700&family=Barlow:wght@400;500;600",
}


def _body_tag(h: str):
    """Match de la etiqueta <body ...> real (despues de </head>), o None."""
    ini = h.lower().find("</head>")
    return re.compile(r"<body\b[^>]*>", re.I).search(h, ini if ini >= 0 else 0)


def _bib():
    """Biblioteca de estilos (estilos_biblioteca.py). Apagada por defecto: SOVNODE_ESTILOS=1. Si falta el modulo, no pasa nada."""
    try:
        import estilos_biblioteca as _m
        return _m
    except Exception:
        try:
            import importlib.util as _u
            _p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "estilos_biblioteca.py")
            _sp = _u.spec_from_file_location("estilos_biblioteca", _p); _m = _u.module_from_spec(_sp); _sp.loader.exec_module(_m)
            return _m
        except Exception:
            return None


def _aplicar_estilo_bib(html: str) -> str:
    m = _bib()
    return m.aplicar_estilo(html) if m else html


def _quitar_estilo_bib(html: str) -> str:
    m = _bib()
    return m.quitar_estilo(html) if m else html


def _con_estilo(txt: str, res: str, user_input: str):
    """Si la biblioteca esta encendida, sortea un estilo y lo agrega a la direccion de diseno. Devuelve (txt, res)."""
    try:
        m = _bib()
        est = m.elegir(user_input) if m else None
        if est:
            return txt + m.texto_para_pedido(est), res + " | estilo " + est["id"] + " (" + est["tono"] + ")"
    except Exception:
        pass
    return txt, res


def subir_atributos_html(html: str) -> str:
    """data-sn-tema y data-sn-fuente van en <html> (asi el :root propio del modelo siempre gana sobre el tema).
    Si el modelo los puso en <body>, se mueven a <html>. Idempotente."""
    h = str(html or "")
    for at in ("data-sn-tema", "data-sn-fuente", "data-sn-entrada", "data-sn-resalta"):
        mb = _body_tag(h)
        if not mb:
            break
        ma = re.search(r'\s%s=["\']([A-Za-z -]+)["\']' % at, mb.group(0))
        if not ma:
            continue
        nueva_body = mb.group(0).replace(ma.group(0), "", 1)
        h = h[:mb.start()] + nueva_body + h[mb.end():]
        mh = re.search(r"<html\b[^>]*>", h, re.I)
        if mh and at not in mh.group(0):
            etiqueta = mh.group(0)[:-1].rstrip() + ' %s="%s">' % (at, " ".join(ma.group(1).lower().split()))
            h = h[:mh.start()] + etiqueta + h[mh.end():]
    return h


def inyectar_fuentes(html: str) -> str:
    """Si <html> lleva data-sn-fuente="X", inserta (o actualiza) el enlace a Google Fonts de esa pareja antes de </head>.
    Sin internet la pagina usa la letra de respaldo del kit (el CSS ya la trae)."""
    h = str(html or "")
    if not kit_activo():
        return h
    mh = re.search(r"<html\b[^>]*>", h, re.I)
    m = re.search(r'data-sn-fuente=["\']([A-Za-z-]+)["\']', mh.group(0)) if mh else None
    fam = _FUENTES_GOOGLE.get(_nombre_simple(m.group(1))) if m else None
    h = re.sub(r'<link rel="preconnect" href="https://fonts\.(?:googleapis|gstatic)\.com"[^>]*>\s*', "", h)
    h = re.sub(r'<link id="sn-fuentes"[^>]*>\s*', "", h)
    if not fam:
        return h
    enlace = ('<link rel="preconnect" href="https://fonts.googleapis.com">\n<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
              '<link id="sn-fuentes" rel="stylesheet" href="https://fonts.googleapis.com/css2?%s&display=swap">\n' % fam)
    k = h.lower().find("</head>")
    return (h[:k] + enlace + h[k:]) if k >= 0 else (enlace + h)


def inyectar_extras(html: str) -> str:
    """Lo que se rehace en cada escritura (tambien en ediciones): atributos en <html>, iconos, fuentes y datos para buscadores y redes."""
    return completar_meta(inyectar_fuentes(inyectar_iconos(_aplicar_estilo_bib(efectos_auto(validar_efectos(limitar_resaltados(subir_atributos_html(html))))))))


def iconos_texto() -> str:
    """Nombres de iconos agrupados por categoria (para la guia del modelo); se lee de webkit_iconos_cat.json."""
    try:
        import json
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "webkit_iconos_cat.json"), encoding="utf-8") as fh:
            cat = json.load(fh)
        return "; ".join("%s: %s" % (k, ", ".join(v.split())) for k, v in cat.items())
    except Exception:
        return ", ".join(iconos_nombres())


# ---------------- Kit 1.4: datos para buscadores y redes (titulo, descripcion, vista previa, color, icono de pestana) ----------------
def _texto_plano(t: str) -> str:
    import html as _h
    t = re.sub(r"<(script|style)\b.*?</\1>", " ", str(t or ""), flags=re.S | re.I)
    t = _h.unescape(re.sub(r"<[^>]+>", " ", t))
    return re.sub(r"\s+", " ", t).strip()


def _cortar(t: str, n: int = 155) -> str:
    if len(t) <= n:
        return t
    c = t[:n].rsplit(" ", 1)[0].rstrip(",.;:- ")
    return c + "…"


def _color_marca(h: str):
    """(marca, texto_sobre_marca) de la pagina: el :root propio del modelo gana; si no, el tema elegido; si no, None."""
    sin_kit = re.sub(r'<style id="sn-kit">.*?</style>', "", h, flags=re.S)
    m = re.search(r"--marca\s*:\s*(#[0-9a-fA-F]{6}|#[0-9a-fA-F]{3})\b", sin_kit)
    sobre = re.search(r"--sobre-marca\s*:\s*(#[0-9a-fA-F]{6}|#[0-9a-fA-F]{3})\b", sin_kit)
    if m:
        return m.group(1), (sobre.group(1) if sobre else "#FFFFFF")
    mh = re.search(r"<html\b[^>]*>", h, re.I)
    mt = re.search(r'data-sn-tema=["\']([A-Za-z-]+)', mh.group(0)) if mh else None
    if mt:
        try:
            import json
            with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "webkit_temas.json"), encoding="utf-8") as fh:
                t = json.load(fh).get(mt.group(1).lower())
            if t:
                return t["marca"], t["sobre_marca"]
        except Exception:
            pass
    return None, None


def completar_meta(html: str) -> str:
    """Completa SOLO lo que falte en el <head> para que la pagina se vea bien en buscadores y al compartirla: titulo, descripcion
    (si no hay, el primer parrafo con contenido), vista previa (og:/twitter:), color de la barra del navegador e icono de pestana
    (la inicial del negocio con el color del tema). Va entre <!--sn-meta--> y se rehace en cada escritura. Nunca pisa lo del modelo."""
    import html as _h
    h = str(html or "")
    if not kit_activo() or not re.search(r'class=["\'][^"\']*\bsn-|data-sn-', h):
        return h
    h = re.sub(r"<!--sn-meta-->.*?<!--/sn-meta-->\n?", "", h, flags=re.S)
    k = h.lower().find("</head>")
    if k < 0:
        return h
    head = h[:k]
    tiene = lambda pat: re.search(pat, head, re.I)
    esc = lambda t: _h.escape(t, quote=True)
    tags = []
    if not tiene(r'<meta[^>]+name=["\']viewport'):
        tags.append('<meta name="viewport" content="width=device-width, initial-scale=1">')
    mt = re.search(r"<title[^>]*>(.*?)</title>", head, re.S | re.I)
    titulo = _texto_plano(mt.group(1)) if mt else ""
    if not titulo:
        m1 = re.search(r"<h1[^>]*>(.*?)</h1>", h, re.S | re.I)
        titulo = _cortar(_texto_plano(m1.group(1)), 65) if m1 else ""
        if titulo:
            tags.append("<title>%s</title>" % esc(titulo))
    md = re.search(r'<meta[^>]+name=["\']description["\'][^>]*content=["\']([^"\']*)', head, re.I)
    desc = _h.unescape(md.group(1)).strip() if md else ""
    if not desc:
        for p in re.findall(r"<p\b[^>]*>(.*?)</p>", h[k:], re.S | re.I):
            t = _texto_plano(p)
            if len(t) >= 40:
                desc = _cortar(t)
                break
        if desc:
            tags.append('<meta name="description" content="%s">' % esc(desc))
    if titulo and not tiene(r'property=["\']og:title'):
        tags.append('<meta property="og:title" content="%s">' % esc(titulo))
    if desc and not tiene(r'property=["\']og:description'):
        tags.append('<meta property="og:description" content="%s">' % esc(desc))
    if not tiene(r'property=["\']og:type'):
        tags.append('<meta property="og:type" content="website">')
    if not tiene(r'name=["\']twitter:card'):
        tags.append('<meta name="twitter:card" content="summary">')
    marca, sobre = _color_marca(h)
    if marca and not tiene(r'name=["\']theme-color'):
        tags.append('<meta name="theme-color" content="%s">' % marca)
    if not tiene(r'rel=["\'](?:shortcut )?icon'):
        ml = re.search(r'class=["\'][^"\']*\bsn-logo\b[^"\']*["\'][^>]*>(.*?)</', h, re.S | re.I)
        base = _texto_plano(ml.group(1)) if ml else titulo
        letra = next((c for c in base if c.isalnum()), "")
        if letra:
            from urllib.parse import quote
            svg = ("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'><rect width='64' height='64' rx='14' fill='%s'/>"
                   "<text x='32' y='44' font-family='Arial,Helvetica,sans-serif' font-size='36' font-weight='700' text-anchor='middle' fill='%s'>%s</text></svg>"
                   % (marca or "#222222", sobre or "#FFFFFF", esc(letra.upper())))
            tags.append('<link rel="icon" href="data:image/svg+xml,%s">' % quote(svg, safe=":/=' ,"))
    if not tags:
        return h
    bloque = "<!--sn-meta-->\n" + "\n".join(tags) + "\n<!--/sn-meta-->\n"
    return h[:k] + bloque + h[k:]



def quitar_kit(html: str) -> str:
    """Lo que SovNode inserto en la pagina (CSS y JS del kit, iconos, fuentes, metadatos) se quita antes de mostrarsela al modelo
    para editarla: ve solo SU pagina (10-20 KB en vez de 60-75 KB). inyectar_libs() lo vuelve a poner igual al guardar."""
    h = str(html or "")
    h = re.sub(r'<style id="sn-kit">.*?</style>\n?', "", h, flags=re.S)
    h = re.sub(r'<script id="sn-kit-js">.*?</script>\n?', "", h, flags=re.S)
    h = re.sub(r'<script id="sn-arte">.*?</script>\n?', "", h, flags=re.S)   # kit de arte de juegos (80 KB): se vuelve a pegar al guardar
    h = re.sub(r'\n?<svg id="sn-iconos"[^>]*>.*?</svg>\n?', "", h, flags=re.S)
    h = re.sub(r"<!--sn-meta-->.*?<!--/sn-meta-->\n?", "", h, flags=re.S)
    h = re.sub(r'<link rel="preconnect" href="https://fonts\.(?:googleapis|gstatic)\.com"[^>]*>\s*', "", h)
    h = re.sub(r'<link id="sn-fuentes"[^>]*>\s*', "", h)
    h = _quitar_estilo_bib(h)
    h = re.sub(r'\s+data-sn-particulas-src="data:[^"]*"', "", h)   # la copia incrustada de la imagen (se rehace al guardar)
    return h


def incrustar_particulas(html: str, base_dir: str) -> str:
    """Las nubes de particulas hechas con una IMAGEN del usuario (data-sn-particulas="imagenes/x.png") necesitan leer sus pixeles,
    y el navegador lo bloquea en archivos locales (file://). Se agrega una copia chica (max. 200 px) incrustada como
    data-sn-particulas-src. Si no se puede (falta la imagen o no hay PIL/Qt), el kit muestra la imagen normal. Idempotente."""
    h = str(html or "")
    if "data-sn-particulas" not in h or not kit_activo():
        return h

    def _datos(ruta):
        import base64
        try:
            from PIL import Image
            import io as _io
            im = Image.open(ruta)
            alfa = im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info)
            im.thumbnail((140, 140) if alfa else (160, 160))
            b = _io.BytesIO()
            if alfa:
                im.convert("RGBA").save(b, "PNG", optimize=True)
                return "image/png", base64.b64encode(b.getvalue()).decode("ascii")
            im.convert("RGB").save(b, "JPEG", quality=82)     # sin transparencia: JPEG pesa ~8 veces menos
            return "image/jpeg", base64.b64encode(b.getvalue()).decode("ascii")
        except Exception:
            pass
        try:
            from PyQt6.QtGui import QImage
            from PyQt6.QtCore import QBuffer, QByteArray, QIODevice, Qt
            q = QImage(ruta)
            if q.isNull():
                return None
            alfa = q.hasAlphaChannel()
            lado = 140 if alfa else 160
            q = q.scaled(lado, lado, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            ba = QByteArray(); bf = QBuffer(ba); bf.open(QIODevice.OpenModeFlag.WriteOnly)
            q.save(bf, "PNG" if alfa else "JPG", -1 if alfa else 82)
            return ("image/png" if alfa else "image/jpeg"), base64.b64encode(bytes(ba)).decode("ascii")
        except Exception:
            return None

    def _tag(m):
        t = m.group(0)
        if "data-sn-particulas-src" in t:
            return t
        mm = re.search(r'data-sn-particulas=["\']([^"\']+\.(?:png|jpe?g|webp|gif))["\']', t, re.I)
        if not mm or re.match(r"(?:https?:|data:)", mm.group(1), re.I):
            return t
        ruta = os.path.normpath(os.path.join(base_dir or ".", mm.group(1).replace("/", os.sep)))
        if not os.path.isfile(ruta) or os.path.getsize(ruta) > 25 * 1024 * 1024:
            return t
        r = _datos(ruta)
        if not r:
            return t
        return t[:-1].rstrip("/").rstrip() + ' data-sn-particulas-src="data:%s;base64,%s">' % r

    return re.sub(r"<[a-zA-Z][^>]*\sdata-sn-particulas=[^>]*>", _tag, h)


def inyectar_libs(html: str) -> str:
    """Todas las bibliotecas locales de SovNode que una pagina puede usar (NATURA, el kit web, el kit de arte de juegos, iconos, tema y fuentes)."""
    return inyectar_extras(inyectar_kit(inyectar_arte(inyectar_natura(html))))


# ---------------- KIT DE ARTE para juegos en <canvas> (2-dic): juegokit.js, objeto global ARTE ----------------
# Solo HERRAMIENTAS (nada prefabricado, pedido del usuario): 6 estilos x paletas por tema, formas + pintar con estilo, sprites propios,
# patrones, fondos (cresta, salpicar, parallax), particulas, HUD. El modelo disena todo; SovNode pega la libreria (43 KB). Apagar: SOVNODE_ARTE_KIT=0.
_ARTE_CACHE = {}


def arte_kit_activo() -> bool:
    return os.environ.get("SOVNODE_ARTE_KIT", "1") != "0"


def libreria_arte() -> str:
    if "js" not in _ARTE_CACHE:
        try:
            with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "juegokit.js"), encoding="utf-8") as fh:
                _ARTE_CACHE["js"] = fh.read()
        except Exception:
            _ARTE_CACHE["js"] = ""
    return _ARTE_CACHE["js"]


def inyectar_arte(html: str) -> str:
    """Si la pagina usa ARTE.* y no trae la libreria, la pega ANTES del primer <script> (asi existe cuando corre el juego). Idempotente.
    Si el modelo declaro su propio ARTE, no se toca."""
    h = str(html or "")
    if "SNARTE v1" in h or not arte_kit_activo() or not re.search(r"\bARTE\.[a-zA-Z]", h):
        return h
    if re.search(r"\b(?:const|let|var|function|class)\s+ARTE\b", h):
        return h
    js = libreria_arte()
    if not js:
        return h
    bloque = '<script id="sn-arte">\n' + js + '\n</script>\n'
    m = re.search(r"<script\b", h, re.I)
    if m:
        return h[:m.start()] + bloque + h[m.start():]
    if re.search(r"</body>", h, re.I):
        k = h.lower().rfind("</body>")
        return h[:k] + bloque + h[k:]
    return h + bloque


GUIA_ARTE_JUEGO_ES = (
    "\n\n[KIT DE ARTE DE SOVNODE] Si el juego se dibuja en <canvas>, SovNode pega en tu pagina una libreria LOCAL llamada ARTE (no es CDN: NO la declares, NO la copies, NO uses <script src>). "
    "Son HERRAMIENTAS, no dibujos hechos: TU disenas cada personaje, enemigo, objeto y escenario segun el tema del juego, y el kit les da estilo, sombreado y colores coherentes. "
    "Usala para TODO lo visual en vez de fillRect/arc de color plano:\n"
    "- Al empezar: ARTE.iniciar({tema:'<tema en 2-4 palabras>'}) elige estilo (plano, contorno, suave, neon, papel o pixel) y paleta. Si el usuario pidio estilo o colores: ARTE.iniciar({tema, estilo, color:'#hex'}). "
    "Colores: ARTE.paleta.fondo1, fondo2, primario, secundario, acento, peligro, bien, oro, suelo, oscuro, claro, lista (6).\n"
    "- Formas: ARTE.forma.elipse(x,y,rx,ry), circulo(x,y,r), rect(x,y,w,h,radio), poligono([[x,y],...]), curva([[x,y],...]) (cerrada y suave), blob(x,y,r,irregularidad,semilla), estrella(x,y,r1,r2,n), corazon(x,y,tam). "
    "Pintar con el estilo: ARTE.pintar(ctx, forma, color). Lineas gruesas (patas, antenas, cuerdas): ARTE.trazo(ctx, [[x,y],...], color, grosor). Textura dentro de una forma: ARTE.rellenar(ctx, forma, 'grano|ruido|rayas|puntos|cuadros|ladrillos|ondas|escamas', color).\n"
    "- Sprites propios, creados UNA vez fuera del bucle: const heroe = ARTE.sprite(48, 48, (c, w, h) => { /* dibuja con ARTE.pintar y ARTE.trazo centrado en (0,0) */ }); "
    "para variedad crea varios con formas o colores distintos. Se dibujan centrados: ARTE.dibujar(ctx, heroe, x, y, {escala, rot, voltear, alfa, sombra:true}).\n"
    "- Bloques, fichas, casillas y plataformas: ARTE.rect(ctx,x,y,w,h,color,{radio, patron}) y ARTE.circulo(ctx,x,y,r,color).\n"
    "- Fondo: ARTE.degradado(ctx,0,0,W,H). Capas que se repiten: ARTE.cresta({ancho, alto, base:0.7, amplitud:0.15, forma:'suave|picos|escalones', color}) (montanas, dunas, olas, edificios), "
    "ARTE.salpicar({ancho, alto, n, tam, color}) (estrellas, nieve, polvo), ARTE.capa(ancho, alto, (c, w, h) => {...}) (lo que dibujes tu). "
    "Juntalas: const fondo = ARTE.parallax([{lienzo: capa1, factor: 0.1}, {lienzo: capa2, factor: 0.4, deriva: 10}]); en cada cuadro fondo.dibujar(ctx, camX). Relieve propio: ARTE.ruido(semilla)(u) da -1..1.\n"
    "- Efectos: ARTE.emitir(x,y,{n, color, vel, vida, tam, gravedad, forma:'circulo|cuadro|linea|estrella|humo', angulo, abanico}), ARTE.textoFlotante(x,y,'+10'), ARTE.sacudir(8). "
    "En cada cuadro: ctx.save(); ARTE.camara(ctx,dt); ...mundo...; ARTE.efectos(ctx,dt); ctx.restore(); (dt en segundos).\n"
    "- HUD: ARTE.texto(ctx,txt,x,y,{tam,color}), ARTE.panel(ctx,x,y,w,h), ARTE.barra(ctx,x,y,w,h,valor0a1), ARTE.brillo(ctx,x,y,radio,color), ARTE.sombra(ctx,x,y,ancho), ARTE.vineta(ctx,W,H).\n"
    "Las funciones existen tal como estan escritas aqui; no inventes otras. Los juegos de cartas o tablero hechos con HTML/CSS (no canvas) no necesitan el kit.")
GUIA_ARTE_JUEGO_EN = (
    "\n\n[SOVNODE ART KIT] If the game is drawn on <canvas>, SovNode pastes a LOCAL library called ARTE into your page (not a CDN: do NOT declare it, do NOT copy it, do NOT add <script src>). "
    "They are TOOLS, not ready-made drawings: YOU design every character, enemy, item and scenery for the game's theme, and the kit gives them a consistent style, shading and colors. "
    "Use it for ALL visuals instead of flat-colored fillRect/arc:\n"
    "- At start: ARTE.iniciar({tema:'<theme in 2-4 words>'}) picks a style (plano, contorno, suave, neon, papel or pixel) and palette. If the user asked for a style or colors: ARTE.iniciar({tema, estilo, color:'#hex'}). "
    "Colors: ARTE.paleta.fondo1, fondo2, primario, secundario, acento, peligro, bien, oro, suelo, oscuro, claro, lista (6).\n"
    "- Shapes: ARTE.forma.elipse(x,y,rx,ry), circulo(x,y,r), rect(x,y,w,h,radius), poligono([[x,y],...]), curva([[x,y],...]) (closed and smooth), blob(x,y,r,irregularity,seed), estrella(x,y,r1,r2,n), corazon(x,y,size). "
    "Paint in the style: ARTE.pintar(ctx, shape, color). Thick lines (legs, antennae, ropes): ARTE.trazo(ctx, [[x,y],...], color, width). Texture inside a shape: ARTE.rellenar(ctx, shape, 'grano|ruido|rayas|puntos|cuadros|ladrillos|ondas|escamas', color).\n"
    "- Your own sprites, created ONCE outside the loop: const hero = ARTE.sprite(48, 48, (c, w, h) => { /* draw with ARTE.pintar and ARTE.trazo centered at (0,0) */ }); "
    "for variety make several with different shapes or colors. Drawn centered: ARTE.dibujar(ctx, hero, x, y, {escala, rot, voltear, alfa, sombra:true}).\n"
    "- Blocks, tiles, cells and platforms: ARTE.rect(ctx,x,y,w,h,color,{radio, patron}) and ARTE.circulo(ctx,x,y,r,color).\n"
    "- Background: ARTE.degradado(ctx,0,0,W,H). Repeating layers: ARTE.cresta({ancho, alto, base:0.7, amplitud:0.15, forma:'suave|picos|escalones', color}) (mountains, dunes, waves, buildings), "
    "ARTE.salpicar({ancho, alto, n, tam, color}) (stars, snow, dust), ARTE.capa(width, height, (c, w, h) => {...}) (anything you draw). "
    "Combine: const bg = ARTE.parallax([{lienzo: layer1, factor: 0.1}, {lienzo: layer2, factor: 0.4, deriva: 10}]); every frame bg.dibujar(ctx, camX). Your own terrain: ARTE.ruido(seed)(u) gives -1..1.\n"
    "- Effects: ARTE.emitir(x,y,{n, color, vel, vida, tam, gravedad, forma:'circulo|cuadro|linea|estrella|humo', angulo, abanico}), ARTE.textoFlotante(x,y,'+10'), ARTE.sacudir(8). "
    "Every frame: ctx.save(); ARTE.camara(ctx,dt); ...world...; ARTE.efectos(ctx,dt); ctx.restore(); (dt in seconds).\n"
    "- HUD: ARTE.texto(ctx,txt,x,y,{tam,color}), ARTE.panel(ctx,x,y,w,h), ARTE.barra(ctx,x,y,w,h,value0to1), ARTE.brillo(ctx,x,y,radius,color), ARTE.sombra(ctx,x,y,width), ARTE.vineta(ctx,W,H).\n"
    "The functions exist exactly as written here; do not invent others. Card or board games built with HTML/CSS (not canvas) do not need the kit.")


ARTE_JUEGO_DIR_ES = ("\n\n[ARTE DEL JUEGO] Disena con el kit de arte (abajo) personajes, enemigos y escenario PROPIOS de este tema (con detalles que solo tengan sentido aqui, no figuras genericas). Si el usuario pidio un estilo, colores o tema concretos, "
    "pasalos a ARTE.iniciar (estilo: 'plano'|'contorno'|'suave'|'neon'|'papel'|'pixel'; color: '#hex' de base) y respetalos. "
    "Ademas: sonido sintetizado con WebAudio (sin archivos) con boton para silenciar, pantalla de inicio y de fin con reinicio, controles de teclado y tactiles. "
    "Que funcione y cumpla lo pedido va PRIMERO.")
ARTE_JUEGO_DIR_EN = ("\n\n[GAME ART] Use the art kit (below) to design characters, enemies and scenery OF THIS theme (with details that only make sense here, not generic figures). If the user asked for a specific style, colors or theme, "
    "pass them to ARTE.iniciar (estilo: 'plano'|'contorno'|'suave'|'neon'|'papel'|'pixel'; color: base '#hex') and respect them. "
    "Also: synthesized WebAudio sound (no files) with a mute button, start and game-over screens with restart, keyboard and touch controls. "
    "Working and doing what was asked comes FIRST.")


def guia_arte_juego(user_input: str, en: bool = False) -> str:
    """Guia del kit de arte para un JUEGO 2D que se hace como pagina HTML (canvas). '' si no aplica (3D, naturaleza, no es juego) o si esta apagado."""
    if not arte_kit_activo():
        return ""
    try:
        ui = str(user_input or "")
        if es_pedido_3d(ui) or es_pedido_natura(ui):
            return ""
        if es_juego_simple_html(ui) or (es_pedido_web(ui) and _JUEGO_RE.search(ui)):
            return GUIA_ARTE_JUEGO_EN if en else GUIA_ARTE_JUEGO_ES
    except Exception:
        pass
    return ""


PISTA_DATOS_ES = (
    "\n[DATOS] Si el pedido trata de algo ESPECIFICO que no puedes conocer (un producto, empresa, proyecto, persona o marca con nombre propio; "
    "p. ej. 'una pagina sobre MiApp y sus caracteristicas', 'la web de mi negocio X') y el usuario NO dio datos ni archivos adjuntos, NO escribas la pagina ni inventes "
    "sus caracteristicas: responde corto (sin codigo) con una linea 'NECESITO DATOS:' diciendo que no conoces eso, pidiendo que cuente que es y cuales son sus "
    "caracteristicas reales o que adjunte un documento (README, descripcion), y ofreciendo hacer una pagina de ejemplo marcada como ficticia si prefiere. "
    "Los negocios o temas GENERICOS (una cafeteria, una tienda de ropa, un portafolio de fotografo, un curso) NO necesitan datos: inventa contenido de ejemplo y marcalo como tal.\n"
)
PISTA_DATOS_EN = (
    "\n[DATA] If the request is about something SPECIFIC you cannot know (a product, company, project, person or brand with a proper name; "
    "e.g. 'a page about MyApp and all its features', 'the website for my business X') and the user gave NO data or attachments, do NOT write the page or invent "
    "its features: reply briefly (no code) with a line 'I NEED DATA:' saying you do not know it, asking them to tell you what it is and its real features or to attach a document (README, description), "
    "and offering to build an example page clearly marked as fictional if they prefer. "
    "GENERIC businesses or topics (a cafe, a clothing shop, a photographer portfolio, a course) do NOT need data: invent sample content and label it as such.\n"
)


def pista_datos(en: bool = False) -> str:
    return "" if os.environ.get("SOVNODE_PEDIR_DATOS", "1") == "0" else (PISTA_DATOS_EN if en else PISTA_DATOS_ES)


_ESPACIO_RE = re.compile(r"planet|espacio|astronom|galaxi|sistema solar|orbita|cosmos|universo|nebulosa|satelite|\bluna|\bmarte\b|saturno|jupiter|"
                         r"\bspace\b|solar system|\borbit|\bmoon|\bmars\b|saturn|jupiter")
GUIA_ESPACIO_ES = (
    "\n- PLANETAS 3D (este pedido es de espacio: USALOS en vez de dibujar planetas con CSS o SVG): <div class=\"sn-planeta\" data-sn-tipo=\"TIPO\" data-sn-color=\"#hex\" data-sn-anillos data-sn-lunas=\"1\" aria-label=\"Nombre\"></div> "
    "= esfera 3D real que gira y se arrastra. TIPO = gas (bandas, como Jupiter) | rocoso (crateres) | tierra (oceanos, continentes, nubes) | hielo | lava | luna. "
    "data-sn-anillos y data-sn-lunas son opcionales. Uno grande en el sn-art del hero y uno chico en el sn-card-art de cada tarjeta de planeta. "
    "SISTEMA con orbitas: <div class=\"sn-sistema\"><span data-sn-astro=\"Mercurio\" data-sn-color=\"#b8a99a\" data-sn-tam=\"4\" data-sn-ir=\"#mercurio\"></span>...</div> "
    "(en orden desde el Sol; data-sn-tam 3-14; data-sn-anillos para Saturno; muestra el nombre al pasar el mouse y data-sn-ir lleva a esa tarjeta). Tema noche.")
GUIA_ESPACIO_EN = (
    "\n- 3D PLANETS (this is a space request: USE them instead of drawing planets with CSS or SVG): <div class=\"sn-planeta\" data-sn-tipo=\"TYPE\" data-sn-color=\"#hex\" data-sn-anillos data-sn-lunas=\"1\" aria-label=\"Name\"></div> "
    "= a real 3D sphere that spins and can be dragged. TYPE = gas (bands, like Jupiter) | rocoso (craters) | tierra (oceans, continents, clouds) | hielo | lava | luna. "
    "data-sn-anillos and data-sn-lunas are optional. A big one in the hero sn-art and a small one in each planet card's sn-card-art. "
    "SYSTEM with orbits: <div class=\"sn-sistema\"><span data-sn-astro=\"Mercury\" data-sn-color=\"#b8a99a\" data-sn-tam=\"4\" data-sn-ir=\"#mercury\"></span>...</div> "
    "(in order from the Sun; data-sn-tam 3-14; data-sn-anillos for Saturn; shows the name on hover and data-sn-ir jumps to that card). Theme noche.")


# ---------------- 1-dic: FORMATO EXPLORADOR (temas para explorar, no negocios) ----------------
# Un tema (sistema solar, cuerpo humano, dinosaurios) no es una landing: la pantalla principal ES la escena y cada objeto abre su ficha.
# Ante la duda: landing (formato de siempre). SOVNODE_FORMATO=0 lo apaga; SOVNODE_FORMATO=explorar lo fuerza en toda pagina.
_TEMA_RE = re.compile(
    r"sistema solar|planetas|galaxia|constelacion|cuerpo humano|organos|huesos|esqueleto|musculos|celula|dinosaurio|animales|especies|"
    r"insectos|aves del|paises|continentes|capitales|banderas|tabla periodica|elementos quimicos|volcanes|maravillas del mundo|"
    r"pintores|obras de arte|mitologia|dioses|civilizaciones|imperios|inventos|inventores|cientificos|razas de|instrumentos musicales|"
    r"explorador|explorar|interactiv|educativ|aprende(?:r)? sobre|para aprender|enciclopedia|atlas|museo virtual|"
    r"solar system|planets|galaxy|human body|organs|skeleton|dinosaur|animals|species|countries|continents|periodic table|"
    r"mythology|civili[sz]ations|inventions|scientists|explore|interactive|educational|learn about|encyclopedia")
_CLIC_RE = re.compile(r"al (?:dar|hacer) clic|al darle clic|al tocar|clic en cada|toca(?:r)? cada|click(?:ing)? on (?:each|a|one)|tap (?:each|on)")
_NEGOCIO_RE = re.compile(
    r"tienda|restaurante|cafeteria|barberia|negocio|empresa|clinica|consultorio|gimnasio|hotel|agencia|despacho|abogad|landing|"
    r"startup|app para|aplicacion para|servicios|precios|reserva|entradas|comprar|vender|carrito|pedidos|portafolio|curso|academia|"
    r"escuela de|planetario|suscripcion|\bbar\b|discoteca|\bclub\b|\bspa\b|salon de|estetica|taller|veterinaria|farmacia|inmobiliaria|"
    r"constructora|panaderia|pasteleria|heladeria|pizzeria|hostal|cabanas|\btours?\b|mi marca|producto|evento|boda|"
    r"\bshop\b|\bstore\b|restaurant|\bcafe\b|business|company|clinic|\bgym\b|hotel|agency|pricing|booking|tickets|\bbuy\b|\bsell\b|"
    r"\bcart\b|portfolio|course|academy|school of|subscription|\bclub\b|\bspa\b|salon|bakery|brand|product|event|wedding")


def es_tema_explorable(user_input: str) -> bool:
    """True si el pedido es un TEMA para explorar (no un negocio). Solo con el kit; ante la duda, False."""
    f = os.environ.get("SOVNODE_FORMATO", "auto").strip().lower()
    if f == "0":
        return False
    if f == "explorar":
        return True
    t = _nombre_simple(user_input)
    if _NEGOCIO_RE.search(t):
        return False
    if re.search(r"[\"\u201c\u00ab][^\"\u201d\u00bb]{2,40}[\"\u201d\u00bb]", str(user_input or "")) and not _CLIC_RE.search(t):
        return False   # 'Haz la pagina de "Galaxia"...': un nombre propio entre comillas es casi siempre un negocio o una marca
    return bool(_TEMA_RE.search(t) or _CLIC_RE.search(t))


GUIA_EXPLORAR_ES = (
    "\n- FORMATO EXPLORADOR (este pedido es un TEMA para explorar, no un negocio: NO uses el guion de landing con hero, cifras, opiniones y llamada final). "
    "La pantalla principal ES la escena interactiva: <section class=\"sn-explorar\" id=\"explorar\" data-sn-explorar><div class=\"sn-explorar-intro\"><h1>..</h1><p>una frase</p></div>"
    "<div class=\"sn-explorar-escena\">LOS OBJETOS, cada uno con data-sn-item=\"id\"</div><div class=\"sn-detalles\" hidden><article data-sn-detalle=\"id\"><h2>Nombre</h2>"
    "<p>2-3 frases</p><ul class=\"sn-rows\"><li><span>Dato</span><b>valor</b></li>...</ul><p>un dato curioso</p></article>...</div></section>. "
    "El kit hace el resto: al hacer clic en un objeto se abre su ficha (panel al lado en computadora, desde abajo en el celular) con anterior/siguiente, Esc y enlace #id, "
    "y crea una fila de botones con los nombres (para teclado y celular). Variante class=\"sn-explorar sn-explorar-lado\" = la ficha queda fija a la derecha en computadora. "
    "OBJETOS: 6 a 12, cada id con su ficha (mismo id). Pueden ser planetas 3D (sn-planeta), los astros de un sn-sistema (data-sn-item en cada span), figuras con icono "
    "(<figure data-sn-item=\"x\"><svg class=\"sn-i\"><use href=\"#sn-i-..\"/></svg><figcaption>..</figcaption></figure>) o un dibujo SVG propio con partes clicables "
    "(<g data-sn-item=\"corazon\">..</g>). Elige lo que mejor cuente el tema, en una COMPOSICION propia (orbita, mapa, linea, constelacion, silueta), NO una rejilla de tarjetas. "
    "La ficha puede llevar su propio sn-planeta o un icono grande. Cabecera minima (logo y 2-3 enlaces) o ninguna; debajo del explorador 1 a 3 secciones cortas que sumen "
    "(comparacion en sn-tabla, curiosidades en sn-carril, linea de tiempo, preguntas). Sin carrito ni WhatsApp. El h1 es secundario frente a la escena.")
GUIA_EXPLORAR_EN = (
    "\n- EXPLORER FORMAT (this request is a TOPIC to explore, not a business: do NOT use the landing script with hero, stats, testimonials and final call). "
    "The main screen IS the interactive scene: <section class=\"sn-explorar\" id=\"explore\" data-sn-explorar><div class=\"sn-explorar-intro\"><h1>..</h1><p>one sentence</p></div>"
    "<div class=\"sn-explorar-escena\">THE OBJECTS, each with data-sn-item=\"id\"</div><div class=\"sn-detalles\" hidden><article data-sn-detalle=\"id\"><h2>Name</h2>"
    "<p>2-3 sentences</p><ul class=\"sn-rows\"><li><span>Fact</span><b>value</b></li>...</ul><p>a fun fact</p></article>...</div></section>. "
    "The kit does the rest: clicking an object opens its card (side panel on desktop, bottom sheet on mobile) with previous/next, Esc and #id link, "
    "and it builds a row of buttons with the names (keyboard and mobile). Variant class=\"sn-explorar sn-explorar-lado\" = the card stays fixed on the right on desktop. "
    "OBJECTS: 6 to 12, each id with its card (same id). They can be 3D planets (sn-planeta), the bodies of an sn-sistema (data-sn-item on each span), icon figures "
    "(<figure data-sn-item=\"x\"><svg class=\"sn-i\"><use href=\"#sn-i-..\"/></svg><figcaption>..</figcaption></figure>) or your own SVG drawing with clickable parts "
    "(<g data-sn-item=\"heart\">..</g>). Pick what tells the topic best, in your OWN composition (orbit, map, line, constellation, silhouette), NOT a card grid. "
    "The card can hold its own sn-planeta or a big icon. Minimal header (logo and 2-3 links) or none; below the explorer 1 to 3 short sections that add something "
    "(comparison in sn-tabla, fun facts in sn-carril, timeline, FAQ). No cart or WhatsApp. The h1 is secondary to the scene.")
GUIA_ESPACIO_EXP_ES = ("\n- En FORMATO EXPLORADOR lo de los planetas cambia: el sn-sistema (o planetas 3D que dispongas tu) es la escena; cada astro lleva "
                       "data-sn-item=\"id\" (en vez de data-sn-ir) y el planeta 3D grande va dentro de su ficha.")
GUIA_ESPACIO_EXP_EN = ("\n- In EXPLORER FORMAT the planet rule changes: the sn-sistema (or 3D planets you arrange) is the scene; each body gets "
                       "data-sn-item=\"id\" (instead of data-sn-ir) and the big 3D planet goes inside its card.")


# ---------------- 1-dic: DIRECCION DE DISENO sorteada (que no todas las paginas salgan con el mismo guion) ----------------
# Los modelos repiten su opcion favorita aunque se les pida variar: Python sortea una direccion y el modelo disena con ella.
# Va en el PEDIDO (no en el prompt de sistema) para que el sistema siga igual entre paginas y se lea de la cache. SOVNODE_DIRECCION=0 la apaga.
_DIR_HERO = [("dos columnas con ilustracion", "sn-hero"), ("centrado", "sn-hero sn-hero-centro"),
             ("pantalla completa con fondo de color", "sn-hero sn-hero-full"), ("tipografico gigante", "sn-hero sn-hero-tipo")]
_DIR_PIEZA = ["rejilla bento (sn-bento) para servicios, beneficios o destacados", "cinta deslizante (sn-cinta) con frases cortas del negocio entre dos secciones",
              "carril horizontal (sn-carril) para galeria, productos o testimonios", "seccion fija (sn-fija) para pasos, proceso o historia",
              "cifras (sn-cifras) justo despues del hero", "pestanas (data-sn-tabs) para organizar la oferta"]
_DIR_TARJ = ["normales (sn-card)", "horizontales (sn-card sn-card-h)", "de color (sn-card sn-card-color)", "minimas (sn-card sn-card-min)"]
_DIR_ORDEN = ["pon las opiniones antes de la oferta principal", "la llamada final en una banda de color (sn-banda)",
              "abre con una frase grande y corta antes de la primera seccion", "preguntas frecuentes justo antes del contacto",
              "alterna el fondo (sn-sec-alt) cada dos secciones"]
_DIR_ENTRADA = ["palabras", "letras", "lineas", "maquina", "cortina lineas", "cortina palabras", "cargador letras", "lineas zoom"]
_DIR_TONO = ["claro y luminoso", "oscuro y elegante", "colorido, con contraste fuerte", "suave y minimalista"]
# 11-dic: Python elige el TEMA (antes el modelo repetia su favorito: toda pagina oscura salia en grafito)
_TEMAS_TONO = {"claro y luminoso": ["crema", "oceano", "pastel", "tecno", "salud", "floral", "tierra", "bosque", "cobalto", "papel"],
               "oscuro y elegante": ["grafito", "tinta", "vino", "selva", "noche"],
               "oscuro y colorido": ["neon", "noche", "tinta", "selva"],
               "colorido, con contraste fuerte": ["energia", "pastel", "tecno", "cobalto", "oceano", "neon"],
               "suave y minimalista": ["sobrio", "papel", "salud", "bosque", "crema", "cobalto"]}
_TEMAS_NEG = [   # temas que van con el negocio (si alguno esta en el tono sorteado, se elige entre ellos)
    (r"gimnasio|gymnas|\bgym\b|crossfit|entrena|deporte|fitness|box|futbol|aventura", ["energia", "selva", "neon", "grafito", "cobalto"]),
    (r"portafolio|portfolio|fotograf|disen|artista|ilustr|estudio|agencia|arquitect", ["papel", "tinta", "grafito", "cobalto", "neon", "crema"]),
    (r"cafe|cafeteria|panaderia|pasteleria|restaurante|comida|cocina|vino|bar\b|bodega", ["crema", "tierra", "vino", "grafito", "papel"]),
    (r"belleza|barberia|spa|salon|unas|estetica|floral|flores|boda|maquillaje", ["floral", "vino", "grafito", "bosque", "papel"]),
    (r"\bapp\b|software|saas|plataforma|startup|tecnolog|digital|ia\b|datos", ["tecno", "noche", "neon", "tinta", "cobalto"]),
    (r"musica|dj|concierto|evento|fiesta|discoteca|gaming|gamer|juego", ["neon", "noche", "vino", "energia"]),
    (r"clinica|dent|medic|salud|farmacia|veterinaria", ["salud", "bosque", "cobalto", "sobrio"]),
    (r"abogad|contab|finanz|consultor|seguro|inmobiliaria|notaria", ["sobrio", "cobalto", "papel", "tinta"]),
    (r"playa|turismo|hotel|viaje|tour|surf", ["oceano", "tierra", "tinta", "bosque"]),
    (r"eco|natural|organico|jardin|plantas|campo|cabana", ["bosque", "tierra", "selva"]),
    (r"helado|dulce|ninos|infantil|jugueteria|fiesta infantil", ["pastel", "energia", "oceano"]),
]
# 11-dic: estilos de resaltado que combinan con cada letra (su letra de resaltado esta en webkit.css)
_RESALTA_LETRA = {"elegante": ["tinta", "subrayado"], "moderna": ["tinta", "marcador", "subrayado"], "divertida": ["marcador", "caja", "tinta"],
                  "tecnica": ["caja", "subrayado", "tinta"], "calida": ["tinta", "marcador"], "clasica": ["tinta", "subrayado"],
                  "editorial": ["tinta", "marcador"], "fuerte": ["caja", "marcador"]}
_RESALTA_PENDIENTE = {"v": None}   # el estilo sorteado para la pagina en curso (por si el modelo olvida el atributo)
_RECIENTES_ARCHIVO = os.path.join(os.path.expanduser("~"), ".sovnode_diseno_recientes.json")


def _recientes_leer() -> dict:
    try:
        with open(_RECIENTES_ARCHIVO, encoding="utf-8") as fh:
            d = json.load(fh)
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def _recientes_guardar(d: dict) -> None:
    try:
        with open(_RECIENTES_ARCHIVO, "w", encoding="utf-8") as fh:
            json.dump(d, fh)
    except Exception:
        pass


def _elegir_variado(rnd, opciones, clave: str, rec: dict, evitar: int = 2):
    """Elige al azar evitando los ultimos `evitar` usados en esa clave (si se puede). Anota la eleccion en rec."""
    ops = list(opciones)
    if not ops:
        return None
    usados = [str(x) for x in (rec.get(clave) or [])][-evitar:] if evitar > 0 else []
    libres = [o for o in ops if str(o) not in usados] or ops
    e = rnd.choice(libres)
    rec[clave] = ([str(x) for x in (rec.get(clave) or [])] + [str(e)])[-8:]
    return e


def _colores_tema(tema: str) -> dict:
    """--acento y --fondo del tema leidos del CSS del kit (para saber si el acento se lee como texto)."""
    try:
        css, _js = libreria_kit()
        m = re.search(r'html\[data-sn-tema="%s"\]\)\{([^}]*)\}' % re.escape(tema), css)
        return dict(re.findall(r"(--[a-z-]+):(#[0-9A-Fa-f]{6})", m.group(1))) if m else {}
    except Exception:
        return {}


def _contraste_hex(a: str, b: str) -> float:
    def lum(h):
        r, g, bb = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
        return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(bb)
    la, lb = sorted([lum(a), lum(b)], reverse=True)
    return (la + 0.05) / (lb + 0.05)


def elegir_tema(user_input: str, tono: str, rnd, rec: dict) -> str:
    cand = list(_TEMAS_TONO.get(tono) or _TEMAS_TONO["claro y luminoso"])
    t = _nombre_simple(user_input)
    for pat, lista in _TEMAS_NEG:
        if re.search(pat, t):
            afines = [x for x in cand if x in lista]
            if afines:
                cand = afines
            break
    return _elegir_variado(rnd, cand, "tema", rec, evitar=min(3, max(0, len(cand) - 1)))


def elegir_resalta(letra: str, tema: str, rnd, rec: dict) -> str:
    ops = list(_RESALTA_LETRA.get(letra) or ["tinta", "marcador"])
    col = _colores_tema(tema)
    if "tinta" in ops and col.get("--acento") and col.get("--fondo") and _contraste_hex(col["--acento"], col["--fondo"]) < 3.0:
        ops = [o for o in ops if o != "tinta"] or ["marcador"]   # el acento no se lee como texto en este fondo
    return _elegir_variado(rnd, ops, "resalta", rec, evitar=1)


_RECETA_PENDIENTE = {"v": None}   # 11-dic: la receta de la pagina en curso (para decidir los efectos automaticos)
_TEMAS_SOBRIOS = {"sobrio", "salud"}
_TEMAS_MODERNOS = {"tecno", "noche", "neon", "tinta", "energia", "grafito", "selva", "vino", "cobalto", "pastel"}


def efectos_auto(html: str) -> str:
    """11-dic: Python pone <html data-sn-auto="..."> con los efectos automaticos que van con esta pagina (sin gastar tokens):
    linea (lineas de tiempo y pasos se dibujan al bajar) siempre; cinta que acelera y botones iman salvo en paginas sobrias;
    borde de luz en el plan destacado y tarjeta que se hunde solo en temas modernos. Solo los de piezas que la pagina tiene.
    SOVNODE_EFECTOS_AUTO=0 lo apaga."""
    h = str(html or "")
    try:
        if os.environ.get("SOVNODE_EFECTOS_AUTO", "1") == "0" or not kit_activo() or not re.search(r'class=["\'][^"\']*\bsn-[a-z]', h):
            return h
        mh = re.search(r"<html\b[^>]*>", h, re.I)
        if not mh:
            return h
        tag = mh.group(0)
        mt = re.search(r'data-sn-tema=["\']([a-z]+)', tag)
        tema = mt.group(1) if mt else ""
        sobria = tema in _TEMAS_SOBRIOS or _RECETA_PENDIENTE.get("v") in ("profesional", "salud")
        moderno = tema in _TEMAS_MODERNOS and not sobria
        cuerpo = h[h.lower().find("</head>"):] if "</head>" in h.lower() else h
        tiene = lambda pat: re.search(pat, cuerpo) is not None
        lista = []
        if tiene(r"\bsn-linea\b|\bsn-pasos\b"):
            lista.append("linea")
        if moderno and (tiene(r'class=["\'][^"\']*\bsn-dest\b') or tiene(r"data-sn-etiqueta")):
            lista.append("borde")
        if not sobria and tiene(r"\bsn-cinta\b"):
            lista.append("cinta")
        if moderno and tiene(r"\bsn-(?:card|feature|plan|caja)\b"):
            lista.append("hundir")
        if not sobria and tiene(r"\bsn-btn\b"):
            lista.append("iman")
        tag2 = re.sub(r'\sdata-sn-auto=["\'][^"\']*["\']', "", tag)
        if lista:
            tag2 = tag2[:-1].rstrip() + ' data-sn-auto="%s">' % " ".join(lista)
        return h[:mh.start()] + tag2 + h[mh.end():] if tag2 != tag else h
    except Exception:
        return h


def validar_efectos(html: str) -> str:
    """11-dic: los efectos que elige el modelo solo si se cumple su condicion:
    escribir al bajar: 1 por pagina y frase de hasta 20 palabras; cuenta regresiva: fecha valida y FUTURA (si no, se quita);
    comparador: necesita .sn-antes y .sn-despues dentro (si no, queda como contenido normal)."""
    h = str(html or "")
    if not kit_activo() or "data-sn-" not in h:
        return h
    try:
        import datetime as _dt
        n_esc = {"n": 0}

        def esc(m):
            abre, cuerpo = m.group(1), m.group(3)
            texto = re.sub(r"<[^>]+>", " ", cuerpo)
            if n_esc["n"] >= 1 or len(texto.split()) > 20 or not texto.strip():
                abre = re.sub(r"\sdata-sn-escribir(?:=[\x22\x27][^\x22\x27]*[\x22\x27])?", "", abre, count=1)
                return abre + m.group(0)[len(m.group(1)):]
            n_esc["n"] += 1
            return m.group(0)
        h = re.sub(r"(<(h[1-6]|p|blockquote)\b[^>]*\sdata-sn-escribir\b[^>]*>)(.*?)</\2>", esc, h, flags=re.S | re.I)

        def cuenta(m):
            try:
                f = _dt.datetime.fromisoformat(m.group(3).strip().replace("Z", ""))
                if f > _dt.datetime.now():
                    return m.group(0)
            except Exception:
                pass
            return ""   # sin fecha futura no hay cuenta regresiva: se quita
        h = re.sub(r"<(div|p|span)\b([^>]*\sdata-sn-cuenta=[\"']([^\"']*)[\"'][^>]*)>[^<]*</\1>", cuenta, h, flags=re.I)

        def comp(m):
            bloque = m.group(0)
            if "sn-antes" in bloque and "sn-despues" in bloque:
                return bloque
            return bloque.replace(m.group(1), m.group(1).replace("data-sn-comparar", "data-sn-x-comparar"), 1)
        h = re.sub(r"(<div\b[^>]*\sdata-sn-comparar\b[^>]*>)(?:(?!<div\b[^>]*data-sn-comparar).){0,8000}", comp, h, flags=re.S | re.I)
        return h
    except Exception:
        return str(html or "")


def limitar_resaltados(html: str) -> str:
    """11-dic: el resaltado solo donde hace falta: maximo 3, de 1 a 4 palabras, nunca dentro de parrafos, botones ni enlaces.
    Los que sobran se quitan (queda el texto normal). Si la pagina resalta y no dice el estilo, se pone el sorteado."""
    h = str(html or "")
    if "sn-resalta" not in h or not kit_activo():
        return h
    try:
        ini = h.lower().find("<body")
        if ini < 0:
            return h
        cuerpo = h[ini:]
        pat = re.compile(r'<span\b([^>]*\bclass=["\'][^"\']*\bsn-resalta\b[^"\']*["\'][^>]*)>((?:(?!<span\b|</span>).)*)</span>', re.S | re.I)
        cuenta = {"n": 0}

        def dentro_de_prohibido(pos: int) -> bool:
            antes = cuerpo[:pos].lower()
            for et in ("p", "button", "a", "li", "small", "label"):
                if antes.rfind("<%s " % et) > antes.rfind("</%s>" % et) or antes.rfind("<%s>" % et) > antes.rfind("</%s>" % et):
                    return True
            return False

        def cambio(m):
            texto = re.sub(r"<[^>]+>", " ", m.group(2))
            palabras = len(texto.split())
            if palabras < 1 or palabras > 4 or cuenta["n"] >= 3 or dentro_de_prohibido(m.start()):
                return m.group(2)
            cuenta["n"] += 1
            return m.group(0)

        cuerpo = pat.sub(cambio, cuerpo)
        h = h[:ini] + cuerpo
        if cuenta["n"]:
            mh = re.search(r"<html\b[^>]*>", h, re.I)
            if mh:
                tag = mh.group(0)
                mf = re.search(r'data-sn-fuente=["\']([a-z]+)', tag)
                mt = re.search(r'data-sn-tema=["\']([a-z]+)', tag)
                ok = list(_RESALTA_LETRA.get(mf.group(1), [])) if mf else []
                if ok and mt and "tinta" in ok:   # 11-dic: el color de acento como texto solo si se lee bien en ese tema
                    col = _colores_tema(mt.group(1))
                    if col.get("--acento") and col.get("--fondo") and _contraste_hex(col["--acento"], col["--fondo"]) < 3.0:
                        ok = [x for x in ok if x != "tinta"] or ok
                ma = re.search(r'\sdata-sn-resalta=["\']([a-z]+)["\']', tag)
                actual = ma.group(1) if ma else None
                pend = _RESALTA_PENDIENTE.get("v")
                if not ok:
                    est = actual or pend or "tinta"
                elif actual in ok:
                    est = actual
                else:   # sin estilo, o uno que no combina con la letra de la pagina: Python pone uno que si
                    est = pend if pend in ok else ok[0]
                if est != actual:
                    tag2 = re.sub(r'\sdata-sn-resalta=["\'][a-z]*["\']', "", tag)
                    tag2 = tag2[:-1].rstrip() + ' data-sn-resalta="%s">' % est
                    h = h[:mh.start()] + tag2 + h[mh.end():]
        return h
    except Exception:
        return str(html or "")
_DIR_EXTRA = ["grano de pelicula (<body class=\"sn-grano\">)", "fondo vivo (sn-aurora) en el hero", "patron de puntos (sn-fondo-puntos) en una seccion",
              "ola (sn-ola) arriba de una seccion", "sin extras de fondo"]


_DIR_LETRA = {"claro y luminoso": ["moderna", "calida", "clasica", "divertida"], "oscuro y elegante": ["elegante", "editorial", "clasica", "tecnica"],
              "oscuro y colorido": ["fuerte", "moderna", "tecnica", "divertida"],
              "colorido, con contraste fuerte": ["fuerte", "divertida", "moderna"], "suave y minimalista": ["moderna", "editorial", "tecnica", "elegante"]}
_DIR_TITULO = ["RESALTA", "RESALTA", "RESALTA", "la palabra clave con contorno (<span class=\"sn-contorno\">)",
               "titular corto en mayusculas con letras espaciadas", "titular en dos lineas de tamano distinto (la segunda mas chica)"]   # 11-dic: RESALTA = 1 a 3 palabras en sn-resalta con el estilo sorteado
_DIR_EXP = [("escena a pantalla completa; la ficha se abre al lado", "sn-explorar"), ("escena a la izquierda y ficha fija a la derecha", "sn-explorar sn-explorar-lado")]
_DIR_EXP_COMP = ["los objetos en orbitas o circulos alrededor de un centro", "los objetos en un camino o linea que se recorre", "los objetos sobre un mapa o silueta dibujada por ti",
                 "los objetos dispersos como una constelacion, de tamanos distintos"]
_DIR_EXP_EXTRA = ["una comparacion en sn-tabla", "curiosidades en un carril (sn-carril)", "una linea de tiempo (sn-linea)", "preguntas frecuentes (sn-faq)"]
_DIR_EXP_TONO = ["oscuro y elegante", "oscuro y elegante", "colorido, con contraste fuerte", "claro y luminoso", "suave y minimalista"]


# 1-dic (kit 1.9): COMPOSICIONES DEL HERO. Antes todas las paginas usaban la misma mancha (.sn-ilus); ahora se sortea segun el negocio.
_ICO = '<svg class="sn-i"><use href="#sn-i-NOMBRE"/></svg>'
_COMP = {
    "mancha":  "la mancha clasica: <div class=\"sn-ilus\">3-4 ICONOS</div> (+ sn-flotante opcional)",
    "collage": "collage de formas de colores: <div class=\"sn-comp sn-comp-collage\"><span>ICONO</span><span>frase de 2 palabras</span><span>ICONO</span><span>ICONO</span><span>ICONO</span><span></span></div>",
    "pila":    "pila de 3 tarjetas inclinadas: <div class=\"sn-comp sn-comp-pila\"><article>ICONO<b>nombre</b><small>precio o dato</small></article> (x3, la ultima queda al frente: la mas importante)</div>",
    "cel":     "marco de celular con una mini pantalla del servicio: <div class=\"sn-comp sn-comp-cel\"><div class=\"sn-pantalla\"><b>titulo de la pantalla</b><p class=\"sn-fila\">ICONO texto corto</p> (3 filas) <a class=\"sn-btn\">accion</a></div></div>",
    "web":     "marco de navegador con un mini panel: <div class=\"sn-comp sn-comp-web\"><div class=\"sn-pantalla\"><b>titulo del panel</b><p class=\"sn-fila\">ICONO texto <b>valor</b></p> (3 filas)</div></div>",
    "dato":    "un dato enorme como protagonista: <div class=\"sn-comp sn-comp-dato\"><b data-sn-contar=\"N\" data-sn-sufijo=\"%\">N%</b><span>que significa</span><small>nota corta</small></div> (un dato creible; si es inventado, va en la nota de ejemplo del pie)",
    "mosaico": "mosaico de 7 iconos del negocio: <div class=\"sn-comp sn-comp-mosaico\"><span>ICONO</span> (x7)</div>",
    "foco":    "el producto o servicio estrella iluminado sobre un pedestal: <div class=\"sn-comp sn-comp-foco\">ICONO<span>nombre · precio</span></div>",
    "arco":    "ventana en forma de arco con el degradado de la marca: <div class=\"sn-comp sn-comp-arco\">ICONO<span>frase corta</span></div>",
    "vidrio":  "tarjeta de cristal con un dato: <div class=\"sn-comp sn-comp-vidrio\">ICONO<b>dato</b><small>que significa</small></div>",
}
_COMP_NEG = [   # orden: de lo mas especifico a lo mas general (la primera regla que coincide gana)
    (r"\bapp\b|software|saas|plataforma|startup|tecnolog|digital|aplicacion", ["cel", "web", "dato", "vidrio", "mosaico"]),
    (r"portafolio|fotograf|disen|artista|ilustr|estudio creativo|agencia", ["pila", "mosaico", "collage", "arco"]),
    (r"restaurante|cafe|cafeteria|panaderia|pasteleria|heladeria|pizzeria|comida|\bbar\b|cocina|parrilla|reposteria", ["collage", "pila", "arco", "foco", "mancha"]),
    (r"belleza|barberia|\bspa\b|salon|unas|pestanas|estetica|floral|flores|boda|maquillaje|peluqueria", ["arco", "collage", "foco", "pila", "mancha"]),
    (r"viaje|turismo|hotel|hostal|\btour|cabana|playa|surf", ["vidrio", "arco", "collage", "foco"]),
    (r"gimnasio|\bgym\b|crossfit|entrena|deporte|fitness|yoga|pilates|\bbox", ["dato", "collage", "pila", "mosaico"]),
    (r"clinica|dent|medic|salud|abogad|contab|finanz|consultor|seguro|inmobiliaria|notaria|arquitect", ["dato", "mosaico", "web", "vidrio"]),
    (r"tienda|ropa|perfum|joyer|cosmet|zapat|producto|catalogo|boutique|moda|accesorio|vino|licor", ["foco", "pila", "collage", "arco"]),
    (r"curso|academia|escuela|clases|tutor|educa", ["dato", "mosaico", "cel", "collage"]),
]
_COMP_TODAS = ["collage", "pila", "dato", "mosaico", "foco", "arco", "vidrio", "mancha"]
_COMP_DIAGONAL = {"dato", "vidrio"}                                       # sobre el bloque de color solo se leen bien estas
_COMP_MALLA = {"vidrio", "cel", "web", "dato", "collage", "mosaico"}


def _comp_para(user_input: str):
    t = _nombre_simple(user_input)
    for pat, lista in _COMP_NEG:
        if re.search(pat, t):
            return lista
    return _COMP_TODAS


def direccion_creativa(user_input: str, en: bool = False, rnd=None):
    """Devuelve (texto para el pedido, resumen para el registro). Sorteo nuevo en cada pagina; el pedido del usuario siempre gana.
    1-dic: tambien sortea la LETRA (entre las que van con el tono) y el TRATAMIENTO DEL TITULO; en temas para explorar sortea el
    formato del explorador en vez del guion de landing."""
    if os.environ.get("SOVNODE_DIRECCION", "1") == "0":
        return "", ""
    import random as _r
    rnd = rnd or _r.SystemRandom()
    cab = ("\n\n[DESIGN DIRECTION FOR THIS REQUEST] So pages do not all look the same, SovNode drew this direction; follow it unless the user's request says otherwise "
           "or it does not fit (then choose yourself): " if en else
           "\n\n[DIRECCION DE DISENO DE ESTE PEDIDO] Para que no todas las paginas salgan iguales, SovNode sorteo esta direccion; siguela salvo que el pedido "
           "del usuario diga otra cosa o no encaje (entonces elige tu): ")
    if es_tema_explorable(user_input):
        exp, comp = rnd.choice(_DIR_EXP), rnd.choice(_DIR_EXP_COMP)
        extras = rnd.sample(_DIR_EXP_EXTRA, 2)
        tono = rnd.choice(["oscuro y elegante", "oscuro y colorido"] if _ESPACIO_RE.search(_nombre_simple(user_input)) else _DIR_EXP_TONO)
        rec = _recientes_leer()
        tema = elegir_tema(user_input, tono, rnd, rec)
        letra, titulo = _elegir_variado(rnd, _DIR_LETRA[tono], "letra", rec, evitar=1), rnd.choice(_DIR_TITULO)
        resalta = None
        if titulo == "RESALTA":
            resalta = elegir_resalta(letra, tema, rnd, rec)
            titulo = "1 a 3 palabras clave dentro de <span class=\"sn-resalta\"> y data-sn-resalta=\"%s\" en <html>" % resalta
        _RESALTA_PENDIENTE["v"] = resalta
        _recientes_guardar(rec)
        extra = rnd.choice(_DIR_EXTRA)
        txt = cab + ("formato EXPLORADOR: %s (<section class=\"%s\" data-sn-explorar>); %s; debajo, %s y %s; tono %s con el tema data-sn-tema=\"%s\"; "
                     "letra data-sn-fuente=\"%s\"; titulo: %s; %s." % (exp[0], exp[1], comp, extras[0], extras[1], tono, tema, letra, titulo, extra))
        res = "formato explorador | %s | %s | %s + %s | tono %s | tema %s | letra %s | resalta %s | %s" % (
            exp[0].split(";")[0], comp, extras[0].split(" (")[0], extras[1].split(" (")[0], tono, tema, letra, resalta or "-", extra.split(" (")[0])
        return txt, res
    receta = None
    try:   # 11-dic: RECETA POR INTENCION (gimnasio, portafolio, juegos...): ver recetas_web.py; SOVNODE_RECETAS=0 la apaga
        import recetas_web as _RW
        receta = _RW.detectar(user_input)
    except Exception:
        receta = None
    rec = _recientes_leer()   # 11-dic: lo usado en las ultimas paginas (aunque se haya cerrado SovNode) no se repite seguido
    comp = _elegir_variado(rnd, receta["comps"], "comp", rec, evitar=1) if receta else rnd.choice(_comp_para(user_input))
    heroes = list(_DIR_HERO)
    if comp in _COMP_DIAGONAL:
        heroes.append(("con bloque de color en diagonal", "sn-hero sn-hero-diagonal"))
    if comp in _COMP_MALLA:
        heroes.append(("con fondo de malla de color", "sn-hero sn-hero-malla"))
    if comp == "vidrio":   # el cristal necesita color detras
        heroes = [h for h in heroes if "malla" in h[1] or "full" in h[1] or "diagonal" in h[1]]
    if receta:
        heroes = [h for h in heroes if h[1] in receta["heroes"]] or heroes
    hero = _elegir_variado(rnd, heroes, "hero", rec, evitar=1)
    piezas = rnd.sample(receta["opcionales"], 2) if receta else rnd.sample(_DIR_PIEZA, 2)
    tarj, orden, ent, extra = rnd.choice(_DIR_TARJ), rnd.choice(_DIR_ORDEN), rnd.choice(_DIR_ENTRADA), rnd.choice(_DIR_EXTRA)
    if receta:
        ent = rnd.choice(receta.get("entradas") or _DIR_ENTRADA)
        extra = rnd.choice(receta.get("extras") or _DIR_EXTRA)
        tono = _elegir_variado(rnd, receta["tonos"], "tono", rec, evitar=1)
        cand = [x for x in receta["temas"] if x in _TEMAS_TONO.get(tono, [])] or list(receta["temas"])
        tema = _elegir_variado(rnd, cand, "tema", rec, evitar=min(3, max(0, len(cand) - 1)))
        letras = [x for x in receta["letras"] if x in _DIR_LETRA.get(tono, [])] or list(receta["letras"])
        letra = _elegir_variado(rnd, letras, "letra", rec, evitar=1)
    else:
        tono = _elegir_variado(rnd, _DIR_TONO, "tono", rec, evitar=1)
        tema = elegir_tema(user_input, tono, rnd, rec)
        letra = _elegir_variado(rnd, _DIR_LETRA[tono], "letra", rec, evitar=1)
    titulo = rnd.choice(_DIR_TITULO)
    resalta = None
    if titulo == "RESALTA":
        resalta = elegir_resalta(letra, tema, rnd, rec)
        titulo = ("1 a 3 palabras clave dentro de <span class=\"sn-resalta\"> (lo que hace distinto al negocio) y data-sn-resalta=\"%s\" en <html>; "
                  "puedes resaltar tambien 1 palabra en 1 o 2 titulos de seccion, nunca en parrafos ni botones" % resalta)
    _RESALTA_PENDIENTE["v"] = resalta
    _RECETA_PENDIENTE["v"] = receta["id"] if receta else None
    _recientes_guardar(rec)
    estructura = (_RW.texto(receta, piezas, en) + "; tarjetas %s" % tarj) if receta else ("incluye %s y %s; tarjetas %s; %s" % (piezas[0], piezas[1], tarj, orden))
    txt = cab + ("hero %s (<section class=\"%s\">); %s; entrada data-sn-entrada=\"%s\"; tono %s con el tema data-sn-tema=\"%s\" "
                 "(SovNode lo eligio para que esta pagina no se parezca a las anteriores; usalo); "
                 "letra data-sn-fuente=\"%s\"; titulo del hero: %s; %s. ARTE DEL HERO (en el sn-art): %s; ICONO = %s con iconos de ESTE negocio%s." % (
                     hero[0], hero[1], estructura, ent, tono, tema, letra, titulo, extra, _COMP[comp], _ICO,
                     "" if comp == "mancha" else "; NO uses la mancha sn-ilus"))
    res = "%shero %s | arte %s | %s + %s | tarjetas %s | %s | entrada %s | tono %s | tema %s | letra %s | titulo %s | resalta %s | %s" % (
        ("receta %s | " % receta["id"]) if receta else "", hero[0], comp, piezas[0].split(" (")[0], piezas[1].split(" (")[0], tarj.split(" (")[0],
        "-" if receta else orden, ent, tono, tema, letra, titulo.split(" (")[0][:40], resalta or "-", extra.split(" (")[0])
    return _con_estilo(txt, res, user_input)

def diseno_web(user_input: str, en: bool = False, kit: bool = True, forzar: bool = False) -> str:
    """forzar=True: el clasificador (modelo) ya decidio que es una pagina web aunque las reglas de palabras no la reconozcan."""
    if os.environ.get("SOVNODE_DISENO_WEB", "1") == "0" or not (forzar or es_pagina_sitio(user_input)):
        return ""
    d = DISENO_WEB_EN if en else DISENO_WEB_ES
    if kit and kit_activo() and libreria_kit()[0]:   # el kit solo se inserta en el carril de proyecto: ahi se usa su guia
        d = (DISENO_KIT_EN if en else DISENO_KIT_ES).replace("{ICONOS}", iconos_texto())
    if kit and "[KIT" in d and _ESPACIO_RE.search(_nombre_simple(user_input)):   # 1-dic: planetas/espacio -> planetas 3D del kit (solo en esos pedidos)
        d += GUIA_ESPACIO_EN if en else GUIA_ESPACIO_ES
        if es_tema_explorable(user_input):
            d += GUIA_ESPACIO_EXP_EN if en else GUIA_ESPACIO_EXP_ES
    if kit and "[KIT" in d and es_tema_explorable(user_input):   # 1-dic: tema para explorar -> formato explorador (kit 1.8)
        d += GUIA_EXPLORAR_EN if en else GUIA_EXPLORAR_ES
    if es_pedido_natura(user_input):
        d += ("\n- HERO: la portada es la escena 3D de NATURA (NO una ilustracion SVG): el titular y los botones van encima, legibles."
              if not en else "\n- HERO: the hero is the NATURA 3D scene (NOT an SVG illustration): headline and buttons sit on top, readable.")
    return d


def unir_continuacion(antes: str, mas: str) -> str:
    """Pega la continuacion a lo ya escrito. Haiku a veces la empieza con ``` (cierra el bloque a media pagina) y REPITE la ultima linea:
    se quita el ``` inicial y el solapamiento (medido en bench_web.py: 2 de 10 paginas salian rotas sin esto)."""
    mas = re.sub(r"^\s*```[A-Za-z]*[ \t]*\r?\n", "", mas)
    a, m = antes.rstrip(), mas.lstrip()
    for k in range(min(len(a), len(m), 600), 11, -1):
        if a.endswith(m[:k]):
            return a + m[k:]
    return antes + mas


# ---------------- Juegos simples en HTML por defecto + presupuesto de lineas (30-nov, medido con bench_codigo.py, Haiku 5.5) ----------------
# Medido: Python y HTML cuestan casi lo mismo (~0.25 centavos); el presupuesto de lineas bajo HTML ~17% (n=2, poco concluyente).
# HTML se abre al instante en el navegador, sin instalar pygame y se puede compartir. Si el usuario nombra un lenguaje/motor, se respeta.
_JUEGO_SIMPLE_RE = re.compile(r"\bjuego\b|videojuego|\bgame\b|mario|agar[ .]?io|\bpong\b|snake|serpiente|tetris|flappy|buscaminas|minesweeper|"
                              r"space invaders|invasores|breakout|arkanoid|tres en raya|tic.?tac.?toe|2048|ahorcado|hangman|asteroids|pacman|pac-man", re.IGNORECASE)
_LENGUAJE_RE = re.compile(r"python|pygame|\.py\b|tkinter|pyqt|ursina|panda3d|godot|unity|unreal|\bc\+\+|\bc#|java\b(?!script)|\brust\b|lua|roblox|"
                          r"consola|terminal|pip install|three\.?js|webgl|\b3d\b|3-d|tridimension|multijugador|multiplayer|servidor|server", re.IGNORECASE)


def es_juego_simple_html(user_input: str) -> bool:
    """Pedido de un juego 2D simple SIN lenguaje/motor nombrado: se hace como pagina HTML con canvas. Apagar: SOVNODE_JUEGO_HTML=0."""
    if os.environ.get("SOVNODE_JUEGO_HTML", "1") == "0":
        return False
    t = str(user_input or "")
    if len(t) > 400:
        return False
    return bool(_JUEGO_SIMPLE_RE.search(t)) and not _LENGUAJE_RE.search(t)


PRESUPUESTO_ES = ("\n\n[PRESUPUESTO] Planea antes de escribir y NO pases de 250-350 lineas en total: datos del nivel/contenido en listas o tablas, "
                  "funciones reutilizables, sin comentarios largos ni codigo repetido, sin clases innecesarias. Debe funcionar completo y terminar con el RESUMEN FINAL corto.")
PRESUPUESTO_EN = ("\n\n[BUDGET] Plan before writing and do NOT exceed 250-350 lines in total: level/content data in lists or tables, "
                  "reusable functions, no long comments or repeated code, no needless classes. It must work completely and end with the short FINAL SUMMARY.")


def presupuesto_lineas(user_input: str, en: bool = False) -> str:
    """Tope de tamano para pedidos chicos (juego simple, pagina de negocio). No para 3D ni proyectos grandes. Apagar: SOVNODE_PRESUPUESTO=0."""
    if os.environ.get("SOVNODE_PRESUPUESTO", "1") == "0":
        return ""
    try:
        if es_pedido_3d(user_input) or len(str(user_input or "")) > 400:
            return ""
        if es_juego_simple_html(user_input) or _JUEGO_SIMPLE_RE.search(str(user_input)) or es_pagina_sitio(user_input):
            if es_pagina_sitio(user_input):
                return ""   # las paginas de negocio ya llevan su tamano (500-650) en la guia de diseno
            return PRESUPUESTO_EN if en else PRESUPUESTO_ES
    except Exception:
        pass
    return ""


# ---------------- Guia para SCRIPTS de consola en Python (30-nov, bench_tipos.py, Haiku 5.5, 6 scripts por config) ----------------
# Medido: --help 6/6 con la guia vs 0/6 sin ella, mismo costo ($0.0009) y menos lineas (81 vs 85). No verifica que el resultado sea correcto.
GUIA_SCRIPT_ES = ("\n\n[SCRIPT] Utilidad de consola robusta y corta: argparse con descripcion y --help; pathlib; sin dependencias externas; funcion main() y "
                  "if __name__ == '__main__'. Antes de actuar valida la ruta (existe, es carpeta/archivo) y si falla imprime un mensaje claro en espanol y sale con codigo 1, sin traceback. "
                  "Si modifica o mueve archivos: opcion --simular (dry-run) que solo muestra lo que haria, nunca pisa un archivo existente y al final imprime un resumen (cuantos archivos y que hizo). "
                  "NO pases de 120 lineas; sin comentarios largos.")
GUIA_SCRIPT_EN = ("\n\n[SCRIPT] Robust, short console utility: argparse with description and --help; pathlib; no external dependencies; main() and "
                  "if __name__ == '__main__'. Before acting, validate the path (exists, is folder/file); on failure print a clear message and exit with code 1, no traceback. "
                  "If it modifies or moves files: a --dry-run option that only shows what it would do, never overwrite an existing file, and print a final summary (how many files, what it did). "
                  "Do NOT exceed 120 lines; no long comments.")
_SCRIPT_RE = re.compile(r"\bscript\b|utilidad|automatiza|herramienta de (?:consola|l[ií]nea)|command.?line|\bcli\b|"
                        r"(?:organiz|renombr|ordena|mueve|copia|limpia|busca|cuenta|lee|analiza|convierte|rename|organi[sz]e|sort|move|clean|count|read|parse|convert)\w*.{0,60}(?:archivos|carpeta|csv|folder|files|directory)", re.IGNORECASE)
_SCRIPT_NO_RE = re.compile(r"juego|game|\bweb\b|p[aá]gina|html|\bapp\b|aplicaci|interfaz|gui|tkinter|pyqt|3d|bot\b|discord|telegram|servidor|server|api\b|pygame|"
                           r"javascript|node|bash|powershell|\.bat", re.IGNORECASE)


def es_script_python(user_input: str) -> bool:
    """Pedido de un script/utilidad de consola chico en Python (no juego, web, GUI ni servidor). Apagar: SOVNODE_GUIA_SCRIPT=0."""
    if os.environ.get("SOVNODE_GUIA_SCRIPT", "1") == "0":
        return False
    t = str(user_input or "")
    if len(t) > 500 or _SCRIPT_NO_RE.search(t) or not _SCRIPT_RE.search(t):
        return False
    # lenguaje: python explicito, o ninguno nombrado
    if re.search(r"\b(javascript|typescript|java|c\+\+|c#|rust|go|ruby|php|perl)\b", t, re.IGNORECASE):
        return False
    return True


def guia_script(user_input: str, en: bool = False) -> str:
    return (GUIA_SCRIPT_EN if en else GUIA_SCRIPT_ES) if es_script_python(user_input) else ""


# ---------------- ESCENA DE NATURALEZA 3D en la portada (30-nov): caja NATURA, como S3D pero para paisajes ----------------
# natura3d.js (src/core) = escena low-poly probada con capturas: montanas, lago, pinos, nubes, particulas, sol/luna, camara con mouse y scroll.
# El modelo solo la llama (NATURA.escena) y SovNode la pega en el archivo. Solo si el usuario la pide (SOVNODE_NATURA=0 la apaga).
_NATURA_RE = re.compile(
    r"(?:escena|escenario|paisaje|fondo|mundo|entorno|portada|intro|hero)\s+(?:en\s+)?(?:3d|tridimensional|de\s+naturaleza|natural|animad[oa])|"
    r"naturaleza\s+(?:3d|animada)|bosque\s+(?:3d|animado)|(?:3d|animad[oa])\s+(?:de\s+)?(?:naturaleza|bosque|paisaje|monta[nn]as)|low[- ]?poly|"
    r"(?:3d|animated)\s+(?:nature|forest|landscape)|nature\s+(?:scene|background)|(?:3d|animated)\s+(?:scene|background)\s+(?:of|with)\s+(?:nature|forest|mountains)", re.IGNORECASE)
_NATURA_NO_RE = re.compile(r"\bjuego\b|\bgame\b|videojuego|python|pygame|tanque|nave|avion|helicoptero|modelo\s+3d|personaje", re.IGNORECASE)

PISTA_NATURA_ES = (
    "\n[ESCENA DE NATURALEZA 3D] El usuario quiere una pagina con una escena 3D animada de naturaleza en la PORTADA. "
    "NATURA es codigo local de SovNode que se pega DENTRO de tu archivo (no es libreria externa ni CDN): NO la declares, NO la copies, NO escribas Three.js a mano. Esta probada y se ve muy bien. "
    "Estructura obligatoria: (1) en <head> un import map: <script type=\"importmap\">{\"imports\":{\"three\":\"https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js\"}}</script>. "
    "(2) en <body> una <section id=\"hero\"> con position:relative; height:100vh; min-height:560px; overflow:hidden; la escena se dibuja SOLA dentro como fondo; "
    "el contenido de la portada (marca, titular, subtitulo, botones) va en un <div class=\"hero-contenido\"> con position:relative; z-index:2, texto blanco con text-shadow (0 2px 18px rgba(0,0,0,.45)) y botones de relleno solido, para leerse sobre la escena. "
    "(3) al FINAL del body: <script type=\"module\">import * as THREE from 'three';  y despues, SIN declarar nada mas de 3D: const mundo = NATURA.escena({contenedor:'#hero', paleta:'bosque'}); "
    "y luego el JavaScript normal de la pagina (menu, carrito, formularios...) en el mismo script. "
    "Paletas: 'bosque' (dia verde), 'atardecer' (cielo naranja y sol bajo), 'nieve', 'noche' (luna, estrellas y luciernagas), 'otono'. Elige la que va con el tema o la que pida el usuario "
    "(cabanas/spa/camping: bosque; restaurante/cena/bodas: atardecer; ski/montana/invierno: nieve; astronomia/bar/musica: noche; cafe/cosecha: otono). "
    "Opciones: densidad (0.3 a 1.6, mas arboles) y scroll:false para que la camara no avance al bajar. La escena ya trae montanas, lago, pinos que se mecen, nubes, particulas, sol o luna, "
    "camara que sigue el mouse y avanza con el scroll, y se pausa cuando no se ve. El resto de la pagina (secciones debajo del hero) va con fondo solido y el diseno habitual. "
    "En el RESUMEN FINAL di con honestidad que la escena necesita internet para cargar three.js y que no pudiste verla funcionando.\n"
)
PISTA_NATURA_EN = (
    "\n[3D NATURE SCENE] The user wants a page with an animated 3D nature scene in the HERO. "
    "NATURA is local SovNode code pasted INSIDE your file (not an external library or CDN): do NOT declare it, do NOT copy it, do NOT hand-write Three.js. It is tested and looks great. "
    "Required structure: (1) in <head> an import map: <script type=\"importmap\">{\"imports\":{\"three\":\"https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js\"}}</script>. "
    "(2) in <body> a <section id=\"hero\"> with position:relative; height:100vh; min-height:560px; overflow:hidden; the scene draws itself inside as a background; "
    "the hero content (brand, headline, subtitle, buttons) goes in a <div class=\"hero-contenido\"> with position:relative; z-index:2, white text with text-shadow (0 2px 18px rgba(0,0,0,.45)) and solid buttons so it reads over the scene. "
    "(3) at the END of the body: <script type=\"module\">import * as THREE from 'three';  then, declaring nothing else 3D: const world = NATURA.escena({contenedor:'#hero', paleta:'bosque'}); "
    "followed by the page's normal JavaScript in the same script. "
    "Palettes: 'bosque' (green day), 'atardecer' (orange sky, low sun), 'nieve', 'noche' (moon, stars, fireflies), 'otono'. Pick the one that fits the topic or what the user asks. "
    "Options: densidad (0.3 to 1.6, more trees) and scroll:false so the camera does not advance on scroll. The scene already has mountains, a lake, swaying pines, clouds, particles, sun or moon, "
    "a mouse-following camera that advances on scroll, and pauses when off-screen. The rest of the page (sections below the hero) uses a solid background and the usual design. "
    "In the FINAL SUMMARY say honestly that the scene needs internet to load three.js and that you could not see it running.\n"
)


def es_pedido_natura(user_input: str) -> bool:
    if os.environ.get("SOVNODE_NATURA", "1") == "0":
        return False
    t = str(user_input or "")
    if len(t) > 700 or _NATURA_NO_RE.search(t):
        return False
    return bool(_NATURA_RE.search(normalizar(t)))


def pista_natura(user_input: str, en: bool = False) -> str:
    return (PISTA_NATURA_EN if en else PISTA_NATURA_ES) if es_pedido_natura(user_input) else ""


def libreria_natura() -> str:
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "natura3d.js"), encoding="utf-8") as fh:
            return fh.read()
    except Exception:
        return ""


def inyectar_natura(html: str) -> str:
    """Si la pagina usa NATURA.escena y no tiene la libreria, la pega despues de 'import * as THREE' (y agrega import map / import si faltan)."""
    h = str(html or "")
    if "NATURA.escena" not in h or "NATURA3D v1" in h:
        return h
    if re.search(r"\b(?:const|let|var)\s+NATURA\s*=", h):
        h, _ok = quitar_natura_propia(h)   # copia propia del modelo: se borra y se usa la real
        if not _ok:
            return h
    lib = libreria_natura()
    if not lib:
        return h
    if not re.search(r"type=[\"']importmap[\"']", h, re.I):
        im = ('<script type="importmap">\n{"imports": {"three": "https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js"}}\n</script>\n')
        h = re.sub(r"(</head>)", im + r"\1", h, count=1, flags=re.I) if re.search(r"</head>", h, re.I) else im + h
    m = re.search(r"import\s+\*\s+as\s+THREE\s+from\s+['\"][^'\"]*three[^'\"]*['\"];?[^\n]*\n", h)
    if m:
        return h[:m.end()] + lib + "\n" + h[m.end():]
    m = re.search(r"<script[^>]*type=[\"']module[\"'][^>]*>\s*\n?", h, re.I)
    if m:
        return h[:m.end()] + "import * as THREE from 'three';\n" + lib + "\n" + h[m.end():]
    return h


_PAGINA_RE = re.compile(r"\bp[aá]ginas?\b|\bweb\b|\bpages?\b|navegador|browser", re.IGNORECASE)


def es_pedido_web(user_input: str) -> bool:
    t = str(user_input or "")
    if _WEB_RE.search(t):
        return True
    if es_pedido_natura(t):
        return True
    # 30-nov: "hazme una pagina sobre X" (sin la palabra "web") tambien es una pagina web: antes caia al carril generico, sin guia de diseno, kit ni Ojos
    try:
        _nt = normalizar(t)
        if (re.search(r"\b(?:paginas?|pages?)\b", _nt)
                and re.search(r"\b(?:haz|hazme|hacer|crea|crear|creame|genera|generame|construye|construir|disena|disename|arma|armame|make|create|build|design|generate)\b", _nt)
                and not re.search(r"pagina\s*\d|page\s*\d|numero de pagina|paginas? (?:de|del) (?:un |el |este )?(?:libro|pdf|word|documento|manual|cuaderno)|\bpdf\b|\bword\b", _nt)):
            return True
    except Exception:
        pass
    # "un modelo 3D de una nave en pagina": sin la palabra "web", pero es una pagina 3D (29-nov)
    try:
        return bool(_PAGINA_RE.search(normalizar(t)) and es_pedido_3d(t))
    except Exception:
        return False


# ---------------- Pasada de ARTE (2a llamada, solo lo visual) ----------------
_ARTE_COMUN_ES = (
    "Eres un artista tecnico de videojuegos. Recibes un juego que YA funciona y lo dejas MUCHO MAS BONITO sin romper nada. "
    "REGLAS ESTRICTAS: (1) NO cambies la logica, las reglas, los controles, ni los nombres de funciones, clases y variables globales existentes; "
    "solo anade o mejora lo visual. (2) Devuelve el archivo COMPLETO, mismo nombre, en el formato:\nFILE: <nombre>.py\n```python\n<codigo completo>\n```\n"
    "Sin plan largo: una sola linea antes con lo que mejoraste. (3) Si no estas seguro de que una funcion exista en la libreria, NO la uses. "
    "(4) Nada de '...' ni TODO. (5) Que siga siendo fluido: nada pesado dentro del bucle por cuadro (crea las cosas una vez). "
)
SYSTEM_ARTE_URSINA_ES = _ARTE_COMUN_ES + (
    "Mejoras 3D a aplicar (Ursina 8): cielo con Sky(); luz con DirectionalLight (con shadows=True si lo usas) y AmbientLight de tono suave, "
    "y niebla suave con scene.fog_color / scene.fog_density; paleta de colores coherente de 4-5 tonos y variacion leve entre objetos parecidos; "
    "texturas integradas ('white_cube', 'brick', 'grass', 'noise') con color de tinte en suelo, paredes y plataformas; "
    "personajes y objetos hechos de VARIAS piezas (cubos y esferas: cuerpo, cabeza, ojos, brazos, sombrero) como hijos con parent=; "
    "efectos con animaciones de Ursina (animate_y/animate_scale/animate_color, loop=True, curve=curve.in_out_sine): monedas que giran y flotan, "
    "enemigos que rebotan, destellos o particulas pequenas (Entity pequenas con destroy(e, delay=...)) al recoger o golpear; "
    "sombra falsa bajo los personajes (quad oscuro aplanado); HUD limpio con texto con buen contraste. "
    "Solo los modelos integrados: 'cube', 'sphere', 'quad', 'plane', 'circle', 'diamond', 'icosphere', 'arrow'. En color.rgb() los valores van de 0 a 1 (usa color.rgb32 para 0-255). "
    "NO llames camera.look_at() en cada cuadro. Si ya existe ursina_ayudas, sigue usando sus funciones."
)
SYSTEM_ARTE_PYGAME_ES = _ARTE_COMUN_ES + (
    "Mejoras 2D a aplicar (pygame): fondo con degradado vertical y 2-3 capas de parallax o formas de fondo (nubes, montanas, estrellas segun el tema), "
    "dibuja los personajes y objetos con VARIAS formas con sombreado simple (luz arriba-izquierda, borde oscuro, brillo), sin cargar archivos de imagen; "
    "pre-renderiza los fondos y sprites a pygame.Surface una sola vez; particulas al golpear/recoger/morir (si existe juego_ayudas usa Particulas y Temblor); "
    "animaciones suaves (rebote, oscilacion con math.sin, parpadeo); sombras bajo los objetos; HUD con paneles redondeados y texto con sombra "
    "(si existe juego_ayudas usa texto/rect_contorno); paleta coherente de 4-5 colores. Usa una fuente por defecto de pygame, nunca archivos externos."
)
SYSTEM_ARTE_EN = (
    "You are a technical game artist. You receive a game that ALREADY works and make it MUCH prettier without breaking anything. STRICT RULES: "
    "(1) Do NOT change logic, rules, controls, or the names of existing functions, classes and globals; only add/improve visuals. "
    "(2) Return the COMPLETE file, same name, as:\nFILE: <name>.py\n```python\n<full code>\n```\nOne line before it saying what you improved. "
    "(3) If unsure a library function exists, do not use it. (4) No '...' or TODO. (5) Keep it smooth: build things once, nothing heavy per frame. "
    "Ursina 8: Sky(), DirectionalLight/AmbientLight, soft fog, coherent palette, built-in textures ('white_cube','brick','grass','noise') tinted, multi-part characters with parent=, "
    "animate_* effects, tiny particle Entities with destroy(e, delay=...), fake shadows, clean HUD; built-in models only; color.rgb is 0-1; never camera.look_at() every frame. "
    "pygame: gradient background + parallax, shaded multi-shape sprites pre-rendered once, particles, sine animations, shadows, rounded HUD; no external files."
)


def motor_codigo(archivos: Dict[str, str]) -> str:
    """'ursina' | 'pygame' | '' segun los imports de los .py."""
    for n, s in archivos.items():
        if n.endswith(".py"):
            if re.search(r"^\s*(?:from|import)\s+ursina\b", s, re.M):
                return "ursina"
    for n, s in archivos.items():
        if n.endswith(".py") and re.search(r"^\s*(?:from|import)\s+pygame\b", s, re.M):
            return "pygame"
    return ""


def system_arte(motor: str, lang: str = "Español") -> str:
    if lang == "English":
        return SYSTEM_ARTE_EN
    return SYSTEM_ARTE_URSINA_ES if motor == "ursina" else SYSTEM_ARTE_PYGAME_ES


def prompt_arte(pedido: str, archivos: Dict[str, str]) -> str:
    cuerpo = "\n\n".join("FILE: %s\n```python\n%s\n```" % (n, c) for n, c in archivos.items() if n.endswith(".py"))
    return "Pedido original del usuario: %s\n\nJuego actual (funciona, mejora SOLO lo visual):\n\n%s" % (pedido.strip(), cuerpo)


def _nombres_top(src: str) -> set:
    try:
        t = ast.parse(src)
    except SyntaxError:
        return set()
    out = set()
    for n in t.body:
        if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
            out.add(n.name)
        elif isinstance(n, ast.Assign):
            for tg in n.targets:
                if isinstance(tg, ast.Name):
                    out.add(tg.id)
    return out


def aceptar_arte(antes: Dict[str, str], despues: Dict[str, str], err_antes: List[str], err_despues: List[str]) -> Tuple[bool, str]:
    """Solo se acepta la version 'bonita' si: sin mas errores, mismos archivos .py, conserva TODOS los nombres de funciones/clases/globales
    y no perdio mas del 20% de las lineas (señal de que recorto logica)."""
    if len(err_despues) > len(err_antes):
        return False, "mas errores (%d vs %d)" % (len(err_despues), len(err_antes))
    for n, s in antes.items():
        if not n.endswith(".py"):
            continue
        d = despues.get(n)
        if d is None:
            return False, "falta el archivo " + n
        perdidos = _nombres_top(s) - _nombres_top(d)
        if perdidos:
            return False, "perdio nombres: " + ", ".join(sorted(perdidos)[:6])
        if d.count("\n") < 0.8 * s.count("\n"):
            return False, "el archivo quedo mucho mas corto en %s" % n
    return True, "ok"


_JUEGO_RE = re.compile(r"\b(juego|game|3d|mario|zelda|minecraft|pacman|flappy|plataformas?|enemigos|laberinto|carreras?|nave|fps|poker|ajedrez|snake|tetris|pong|rpg|arcade)\b", re.I)


_APP_RE = re.compile(r"\b(tkinter|pyqt|calculadora|editor|aplicaci[oó]n|app|programa|gestor|organizador|to-?do|ventana|dashboard|panel de)\b", re.I)
_PRIMERO_ES = " Si el usuario pidio un estilo, colores o tema concretos, RESPETALOS por encima de estas ideas. Que funcione y cumpla lo pedido va PRIMERO."
_PRIMERO_EN = " If the user asked for a specific style, colors or theme, RESPECT them over these ideas. Working and meeting the request comes FIRST."

ARTE_WEB_ES = ("\n\n[ARTE] Haz que se vea como una pagina profesional y moderna: paleta coherente de 3-4 colores con variables CSS, tipografia del sistema "
    "(system-ui, sans-serif) con jerarquia clara (titulos grandes, texto de 16-18px, buen interlineado), espacios generosos, secciones bien separadas, "
    "tarjetas con bordes redondeados y sombra suave, botones con hover y transicion, degradados sutiles, diseno responsive (flex/grid y media queries), "
    "contraste legible, y detalles como iconos hechos con emoji o SVG simple. Sin librerias externas ni imagenes remotas.")
ARTE_WEB_EN = ("\n\n[ART] Make it look like a professional modern page: coherent 3-4 color palette with CSS variables, system-ui font with clear hierarchy, "
    "generous spacing, well separated sections, rounded cards with soft shadow, buttons with hover transitions, subtle gradients, responsive layout (flex/grid, media queries), "
    "readable contrast, small details with emoji or simple SVG icons. No external libraries or remote images.")
ARTE_APP_ES = ("\n\n[ARTE] Haz que la interfaz se vea cuidada: paleta coherente (fondo oscuro o claro limpio con un color de acento), margenes y espacios "
    "uniformes, una sola familia de fuente con tamanos jerarquicos, botones con colores de estado y efecto al pasar el mouse, alineacion ordenada y "
    "mensajes claros al usuario. En Tkinter usa ttk con un tema y estilos propios; nada de widgets grises por defecto.")
ARTE_APP_EN = ("\n\n[ART] Make the interface look polished: coherent palette (clean dark or light with one accent), uniform margins and spacing, one font family with "
    "hierarchical sizes, buttons with state colors and hover effect, tidy alignment, clear user messages. In Tkinter use ttk with a theme and custom styles; no default gray widgets.")


ARTE_WEBJUEGO_ES = ("\n\n[ARTE] Es un JUEGO en el navegador: que se vea y se sienta como un juego terminado, aprovechando bien el espacio de codigo. "
    "(1) Escena: mesa o tablero con fondo trabajado (gradientes radiales, patrones repetidos con CSS, viñeta, brillos y sombras suaves) y paleta coherente con variables CSS. "
    "(2) Piezas con detalle dibujadas con CSS/SVG: por ejemplo cartas con esquinas y palo grande y dorso con patron, fichas con anillos y sombra, tablero con casillas marcadas. "
    "(3) Animaciones CSS/JS: repartir y voltear cartas o mover piezas con transition/keyframes, fichas que viajan al bote o puntaje que sube, resaltado de la jugada ganadora, pulso del turno actual. "
    "(4) Sonido sintetizado con WebAudio (clic, repartir, ganar, perder) con boton para silenciar; sin archivos externos. "
    "(5) Mensajes de estado ESPECIFICOS que digan exactamente quien hizo que y de quien es el turno (nada generico), historial de jugadas, atajos de teclado, botones deshabilitados claros, pantalla de fin con reinicio. "
    "(6) Reglas correctas y completas: revisa casos limite (empates, apuesta total, reparto del bote, turnos) antes de escribir. "
    "(7) Usable en celular (responsive). "
    "Si el usuario pide jugar entre varias personas en linea: un solo HTML no tiene servidor, asi que implementa jugar contra la maquina y por turnos en la misma pantalla, y DILO claramente en el plan (explica que el modo en linea necesita un servidor aparte).")
ARTE_WEBJUEGO_EN = ("\n\n[ART] This is a browser GAME: make it look and feel finished. (1) Rich scene: crafted table/board background (radial gradients, CSS patterns, vignette, soft shadows), coherent CSS-variable palette. "
    "(2) Detailed pieces drawn with CSS/SVG (cards with corners, big suit, patterned back; chips with rings; marked board). (3) CSS/JS animations: dealing/flipping/moving pieces, chips traveling to the pot, winning-hand highlight, current-turn pulse. "
    "(4) WebAudio synthesized sounds with a mute button, no external files. (5) SPECIFIC status messages (who did what, whose turn), move history, keyboard shortcuts, clear disabled buttons, game-over screen with restart. "
    "(6) Correct, complete rules; check edge cases first. (7) Mobile-friendly. If the user asks for online multi-person play: a single HTML has no server, so implement vs-computer and hot-seat, and SAY so clearly in the plan.")


def _arte_menu(user_input: str, lang: str = "Espanol") -> str:
    """Reglas de arte DENTRO de la llamada principal (0 llamadas extra), segun el TIPO de pedido: web, juego o app.
    Apagar: SOVNODE_ART_INLINE=0."""
    if os.environ.get("SOVNODE_ART_INLINE", "1") == "0":
        return ""
    ui = str(user_input or "")
    en = lang == "English"
    if es_pedido_web(ui) and _JUEGO_RE.search(ui):
        return (ARTE_WEBJUEGO_EN if en else ARTE_WEBJUEGO_ES) + (_PRIMERO_EN if en else _PRIMERO_ES)
    if es_pedido_web(ui):
        return (ARTE_WEB_EN if en else ARTE_WEB_ES) + (_PRIMERO_EN if en else _PRIMERO_ES)
    if _JUEGO_RE.search(ui):
        if en:
            return "\n\n[ART] While writing the game, make it look great from the first version. " + SYSTEM_ARTE_EN.split("Ursina 8:", 1)[-1] + _PRIMERO_EN
        cuerpo = (SYSTEM_ARTE_URSINA_ES if _3D_RE.search(ui) else SYSTEM_ARTE_PYGAME_ES)[len(_ARTE_COMUN_ES):]
        return "\n\n[ARTE] Mientras escribes el juego, hazlo ver muy bien desde la primera version. " + cuerpo + _PRIMERO_ES
    if _APP_RE.search(ui):
        return (ARTE_APP_EN if en else ARTE_APP_ES) + (_PRIMERO_EN if en else _PRIMERO_ES)
    return ""


_DIR_ES = ("\n\n[DIRECCION DE ARTE FLEXIBLE] Antes de escribir codigo, en el PLAN anade una linea que empiece con 'ARTE:' donde decidas la direccion visual "
    "propia de ESTE pedido: el tema o ambiente, una paleta de 4 colores con sus codigos y 3 detalles distintivos que solo tengan sentido para este tema "
    "(por ejemplo: un poker pide fieltro, fichas con anillos y cartas con dorso; un portafolio pide jerarquia tipografica y tarjetas de proyectos; un juego espacial pide fondo de estrellas y estelas). "
    "Si el usuario no especifico estilo, elige TU el mejor para el tema; si lo especifico, respetalo. Luego aplica esa direccion en todo el codigo. "
    "Lo que sigue es un MENU de tecnicas disponibles, no una lista obligatoria: usa las que encajen con tu direccion, adapta o ignora las demas.")
_DIR_EN = ("\n\n[FLEXIBLE ART DIRECTION] Before writing code, add a line to the PLAN starting with 'ART:' where you decide the visual direction specific to THIS request: "
    "the theme/mood, a 4-color palette with codes, and 3 distinctive details that only make sense for this theme (e.g. poker: felt, ringed chips, patterned card backs; portfolio: type hierarchy and project cards; space game: starfield and trails). "
    "If the user gave no style, choose the best one yourself; if they did, respect it. Then apply it throughout the code. "
    "What follows is a MENU of available techniques, not a mandatory list: use what fits your direction, adapt or ignore the rest.")


ARTE_WEB_KIT_ES = ("\n\n[ARTE] El kit de SovNode ya trae la base visual (cabecera, tarjetas, botones con hover, rejillas, responsive, menu movil): NO la reescribas. "
    "Tu trabajo visual es el TEMA y lo unico de este pedido: elige data-sn-tema y data-sn-fuente en <html> (o ajusta :root si ninguno encaja), las variantes y piezas que mejor sirvan al negocio, los ICONOS del kit que mejor cuenten el tema "
    "(hero, tarjetas, beneficios; SVG propio solo si ninguno sirve), y 2 o 3 detalles que solo tengan sentido para este tema. Si necesitas una pieza que el kit no trae (tabla, acordeon, linea de tiempo), "
    "escribe solo el CSS de esa pieza usando las variables del tema.")
ARTE_WEB_KIT_EN = ("\n\n[ART] The SovNode kit already provides the visual base (header, cards, hover buttons, grids, responsive layout, mobile menu): do NOT rewrite it. "
    "Your visual job is the THEME and what is unique to this request: pick data-sn-tema and data-sn-fuente on <html> (or tweak :root if none fits), the variants and pieces that best serve the business, the kit ICONS that best tell the theme "
    "(hero, cards, benefits; your own SVG only if none fits), and 2-3 details that only make sense for this theme. If you need a piece the kit lacks (table, accordion, timeline), "
    "write only the CSS for that piece using the theme variables.")


_IDEAS_ES = ("\n\n[IDEAS PROPIAS] Justo despues de la linea 'ARTE:' escribe una linea 'IDEAS:' con 3 ideas TUYAS, sacadas del tema de ESTE pedido, de las que un disenador humano pondria y que NO estan en la guia del kit: "
    "(1) una para el ENCABEZADO/hero: el ambiente o la escena del tema (ejemplos de como pensar: una panaderia puede amanecer con vapor subiendo detras del titulo; un club de surf, olas en el borde inferior del hero; un pedido de espacio, estrellas y una nebulosa detras del titulo); "
    "(2) una para como se ORGANIZA o se MUEVE una seccion segun el tema (ejemplos: los servicios de una barberia como una carta de menu; las etapas de un curso como un camino que se recorre al bajar); "
    "(3) un detalle sorpresa pequeno y coherente con el tema (cursor, separadores de seccion, microtextos, pie). Los ejemplos solo muestran COMO pensar desde el tema: NO los copies, inventa los de ESTE pedido. "
    "Despues REALIZALAS en la pagina: puedes escribir CSS y JS propios para ellas aunque el kit no traiga la pieza (en total ~40 lineas de CSS y ~25 de JS como maximo), usando las variables del tema (--marca, --acento, --fondo), "
    "con pointer-events:none en lo decorativo, sin tapar el titulo ni los botones, y respetando prefers-reduced-motion. Si una pieza del kit ya sirve a tu idea (planetas 3D, particulas, aurora, grano), usala en vez de reinventarla. "
    "Lo decorativo del hero debe NOTARSE a primera vista: colores que contrasten con el fondo (no un degradado casi igual al fondo), opacidad minima .35 y un tamano de al menos un cuarto del hero. Las clases que escribes en el CSS deben ser EXACTAMENTE las que pones en el HTML. Las ideas se ven en la pagina; no las expliques dentro de ella.")
_IDEAS_EN = ("\n\n[OWN IDEAS] Right after the 'ART:' line write an 'IDEAS:' line with 3 ideas of YOUR OWN, drawn from the theme of THIS request, of the kind a human designer would add and that are NOT in the kit guide: "
    "(1) one for the HEADER/hero: the mood or scene of the theme (examples of how to think: a bakery can dawn with steam rising behind the title; a surf club, waves along the bottom edge of the hero; a space request, stars and a nebula behind the title); "
    "(2) one for how a section is ORGANIZED or MOVES according to the theme (examples: a barbershop's services as a menu card; a course's stages as a path you walk down as you scroll); "
    "(3) a small surprise detail that fits the theme (cursor, section dividers, microcopy, footer). The examples only show HOW to think from the theme: do NOT copy them, invent the ones for THIS request. "
    "Then BUILD them in the page: you may write your own CSS and JS for them even if the kit lacks the piece (about 40 lines of CSS and 25 of JS in total at most), using the theme variables (--marca, --acento, --fondo), "
    "with pointer-events:none on decoration, without covering the title or the buttons, and respecting prefers-reduced-motion. If a kit piece already serves your idea (3D planets, particles, aurora, grain), use it instead of reinventing it. "
    "Decoration in the hero must be NOTICEABLE at first glance: colors that contrast with the background (not a gradient almost the same as the background), minimum opacity .35 and a size of at least a quarter of the hero. The classes you write in the CSS must be EXACTLY the ones you put in the HTML. The ideas show in the page; do not explain them inside it.")


def adaptar_base_kit(system: str, en: bool = False) -> str:
    """Con el kit activo, el prompt base ya no pide 'CSS dentro de <style> y JavaScript dentro de <script>' completos: eso contradice al kit."""
    if en:
        old = "(CSS inside <style>, JavaScript inside <script>, no external libraries or CDN)"
        new = "(one <style> with only the THEME and your own details, and only the JavaScript specific to this request; SovNode inserts the base CSS and the menu/filters/forms/cart/reveal JS; no external libraries or CDN)"
    else:
        old = "(CSS dentro de <style> y JavaScript dentro de <script>, sin librerias externas ni CDN)"
        new = "(un <style> solo con el TEMA y tus detalles propios, y solo el JavaScript propio de este pedido; SovNode inserta el CSS base y el JS de menu, filtros, formularios, carrito y aparicion; sin librerias externas ni CDN)"
    return system.replace(old, new, 1)


def recordatorio_kit(en: bool = False) -> str:
    """Linea corta para el FINAL del mensaje del usuario (donde el modelo mas obedece), igual que recordatorio_s3d. SOVNODE_KIT_RECORDATORIO=0 la apaga."""
    if os.environ.get("SOVNODE_KIT_RECORDATORIO", "1") == "0":
        return ""
    if en:
        return ("\n\n[REMINDER] SovNode inserts the base CSS and JS of its kit. Your file has ONLY data-sn-tema and data-sn-fuente on <html>, a short <style> with your own details, plus the HTML using the "
                "sn-... classes and data-sn-... attributes from the guide. Do not write CSS for header, cards, buttons, grids or JS for menu/forms/scroll. Use the kit icons (svg.sn-i + use #sn-i-name) instead of drawing SVG. Every button and link goes to a section that exists, the form or WhatsApp: never href=\"#\" (social networks without a real address: do not make them links). Every section has something visual (icons, cards, stats, illustration), not text only. Write the HTML WITHOUT indentation (every line starts at the left margin).")
    return ("\n\n[RECORDATORIO] SovNode inserta el CSS base y el JS de su kit. Tu archivo lleva SOLO data-sn-tema y data-sn-fuente en <html>, un <style> corto con tus detalles propios, y el HTML con las clases "
            "sn-... y atributos data-sn-... de la guia. No escribas CSS de cabecera, tarjetas, botones ni rejillas, ni JS de menu, formularios o aparicion al hacer scroll. Usa los iconos del kit (svg.sn-i con use #sn-i-nombre) en vez de dibujar SVG. Cada boton y enlace lleva a una seccion que exista, al formulario o a WhatsApp: nunca href=\"#\" (redes sociales sin direccion real: no las pongas como enlace). Cada seccion lleva algo visual (iconos, tarjetas, cifras, ilustracion), no solo texto. Escribe el HTML SIN sangria (cada linea pegada al margen izquierdo).")


def arte_en_linea(user_input: str, lang: str = "Espanol", kit: bool = False) -> str:
    """Arte FLEXIBLE dentro de la llamada principal (0 llamadas extra): el modelo decide una direccion de arte propia para el pedido
    y usa un menu de tecnicas segun el medio (web, juego web, juego 2D/3D, app). Apagar: SOVNODE_ART_INLINE=0.
    kit=True (pagina web con la guia del kit): el menu de CSS a mano se reemplaza por una version que solo pide el TEMA y lo propio del pedido."""
    if kit and os.environ.get("SOVNODE_ART_INLINE", "1") != "0":
        en_ = lang == "English"
        ideas = (_IDEAS_EN if en_ else _IDEAS_ES) if os.environ.get("SOVNODE_IDEAS", "1") != "0" else ""
        return (_DIR_EN if en_ else _DIR_ES) + (ARTE_WEB_KIT_EN if en_ else ARTE_WEB_KIT_ES) + ideas + (_PRIMERO_EN if en_ else _PRIMERO_ES)
    menu = _arte_menu(user_input, lang)
    if not menu:
        return ""
    return (_DIR_EN if lang == "English" else _DIR_ES) + menu


# ---------------- Carril de EDICION / REDISENO de 1 llamada (archivo unico existente) ----------------
_EDIT_VERBO_RE = re.compile(r"\b(mejor\w*|cambi\w*|modific\w*|ponle\w*|haz\s+que|hazl[oa]|convi\w+|transform\w+|pasa\w*\s+a|redise\w*|renuev\w*|reescrib\w*|rehaz\w*|rehac\w*|actualiz\w*|moderniz\w*|optimiz\w*|agreg\w*|a[nñ]ad\w*|"
                            r"implement\w*|ampl[ií]\w*|embellec\w*|pul[ei]\w*|completa\w*|enriquec\w*|"
                            r"improv\w*|chang\w*|modif\w*|updat\w*|add|make|fix|redesign\w*|rewrit\w*|refactor\w*|tweak\w*|adjust\w*|replac\w*|polish\w*|enhanc\w*|"
                            r"convert\w*|transform\w*|turn (?:it )?into|renew\w*|redo|remake|moderni[sz]\w*|optimi[sz]\w*|implement\w*|expand\w*|extend\w*|beautif\w*|enrich\w*)\b", re.I)
_EDIT_NUEVO_RE = re.compile(r"\b(crea\w*|cre[aá]me|haz(?:me)?\s+(?:un|una)|genera\w*|escrib\w*\s+(?:un|una)|construye\w*|"
                            r"build\w*|generat\w*|make\s+(?:me\s+)?(?:a|an)|write\s+(?:me\s+)?(?:a|an))\b", re.I)
_EDIT_BUG_RE = re.compile(r"\b(?:bug|corrig\w*|arregl\w*|falla(?:n)?|se\s+rompe|no\s+funciona|traceback|error|"
                          r"fix\w*|repair\w*|broken|crash\w*|doesn'?t work|does not work|not working|fails?|failing)\b", re.I)
_EDIT_WEB_RE = re.compile(r"\b(p[aá]gina|pagina|web|sitio|landing|html|portafolio|page|site|website|webpage|portfolio)\b", re.I)
_EDIT_PROG_RE = re.compile(r"\b(juego|programa|app|aplicaci[oó]n|script|calculadora|editor|games?|program|application|calculator)\b", re.I)
_AYUDAS_NOMBRES = ("_ayudas.py",)


def candidatos_edicion(root: str, maximo: int = 400) -> List[Tuple[str, float]]:
    """[(ruta_relativa, mtime)] de los .html/.htm/.py del workspace (para decidir si un pedido habla de un archivo que ya existe)."""
    out: List[Tuple[str, float]] = []
    try:
        for dp, dn, fn in os.walk(str(root)):
            dn[:] = [d for d in dn if not d.startswith(".") and d not in ("__pycache__", "node_modules", "venv", ".venv")]
            for f in fn:
                if f.lower().endswith((".html", ".htm", ".py")):
                    p = os.path.join(dp, f)
                    try:
                        out.append((os.path.relpath(p, str(root)).replace("\\", "/"), os.path.getmtime(p)))
                    except OSError:
                        pass
            if len(out) > maximo:
                break
    except Exception:
        pass
    return out


def objetivo_edicion(user_input: str, candidatos: List[Tuple[str, float]], max_chars: int = 60000, proyecto_grande: bool = False) -> Optional[str]:
    """Nombre del archivo unico a mejorar/redisenar (relativo), o None. candidatos = [(ruta_relativa, mtime)] de .html/.py del workspace."""
    t = normalizar(str(user_input or "").split("[ARCHIVO ADJUNTO", 1)[0].strip())
    if not t or not _EDIT_VERBO_RE.search(t):
        return None
    if len(t.split()) < 4:
        return None
    cands = [(r, m) for r, m in candidatos
             if not r.lower().endswith(_AYUDAS_NOMBRES) and not os.path.basename(r).lower().startswith(("runtime_", "test_"))]
    if not cands:
        return None
    base, _repetidos = {}, set()
    for r, _m in cands:
        _b = os.path.basename(r).lower()
        if _b in base:
            _repetidos.add(_b)
        base[_b] = r
    # 12-dic (SWE-bench): con dos archivos del mismo nombre (admin/widgets.py y forms/widgets.py) se quedaba con el ultimo del
    # diccionario y reescribia el equivocado. Manda la RUTA completa si aparece; un nombre repetido sin ruta no se adivina.
    _tl0 = str(user_input or "").split("[ARCHIVO ADJUNTO", 1)[0].lower().replace("\\", "/")
    _por_ruta = sorted([r for r, _m in cands if "/" in r and r.lower() in _tl0], key=len, reverse=True)
    _nombrado = bool(_por_ruta) or any(n.lower() in base for n in re.findall(r"\b([\w.-]+\.(?:html?|py))\b", t, re.I))
    # pedido de CREAR algo nuevo: solo es edicion si nombra un archivo que YA EXISTE ("index.html style" no cuenta)
    if _EDIT_NUEVO_RE.search(t) and not _nombrado:
        return None
    if _OBJETO_NUEVO_RE.search(t) and re.search(r"\b(otr[oa]|another|new|nuev[oa])\b", t) and not _nombrado:
        return None
    # arreglar errores va por el camino normal (revision y pruebas), salvo que nombre el archivo y traiga una lista concreta de cambios
    if _EDIT_BUG_RE.search(t) and not (_nombrado and len(t.split()) >= 15 and not re.search(r"\b(traceback|exception|syntaxerror|nameerror|typeerror)\b", t, re.I)):
        return None
    if _por_ruta:
        return _por_ruta[0]
    # proyecto grande (cientos de archivos): sin la ruta completa no se adivina el archivo; va por el camino normal, que busca y lee
    if proyecto_grande:
        return None
    for nom in re.findall(r"\b([\w.-]+\.(?:html?|py))\b", t, re.I):
        if nom.lower() in _repetidos:
            return None
        if nom.lower() in base:
            return base[nom.lower()]
    pool = None
    if _EDIT_WEB_RE.search(t):
        pool = [(r, m) for r, m in cands if r.lower().endswith((".html", ".htm"))]
    elif _EDIT_PROG_RE.search(t):
        pool = [(r, m) for r, m in cands if r.lower().endswith(".py")]
    if not pool:
        return None
    tl = t.lower()

    def _afin(r):   # el nombre del archivo (sovnode.html -> 'sovnode') aparece en el pedido
        toks = [x for x in re.split(r"[^a-z]+", os.path.splitext(os.path.basename(r))[0].lower()) if len(x) >= 4 and x not in ("pagina", "page", "juego", "game", "index", "main", "demo", "test", "nuevo", "final")]
        return 1 if any(x in tl for x in toks) else 0
    pool.sort(key=lambda x: (_afin(x[0]), x[1]), reverse=True)
    return pool[0][0]


SYSTEM_EDIT_ES = (
    "Eres un programador y disenador experto. Recibes un archivo que YA existe y un pedido para mejorarlo o rehacerlo. Responde en este orden exacto:\n"
    "1) PLAN: de 2 a 5 lineas: que vas a cambiar y por que (si el pedido es de gusto visual, incluye una linea 'ARTE:' con tu direccion visual propia: tema, paleta de 4 colores y 3 detalles propios del tema).\n"
    "   Justo despues del PLAN escribe una linea 'CALIDAD:' con 3 a 8 criterios concretos del cambio pedido que se puedan comprobar MIRANDO el resultado, separados por ';', y cumplelos todos.\n"
    "2) El archivo COMPLETO ya modificado, con el mismo nombre, en este formato exacto:\nFILE: <nombre>\n```<lenguaje>\n<contenido completo>\n```\n"
    "3) RESUMEN FINAL: una linea de titulo en negrita y de 4 a 6 vinetas cortas y concretas (cada una empieza con '- '): que cambiaste de forma especifica, "
    "que se conservo igual, como probarlo, y lo que quedo de ejemplo o inventado (se honesto: si hay cifras, nombres o testimonios de ejemplo, dilo), y una siguiente mejora.\n"
    "Reglas: devuelve el archivo ENTERO (sin '...', sin 'resto igual', sin TODO). Conserva lo que ya funciona: no borres funciones, secciones, controles ni nombres existentes salvo que el pedido lo pida. "
    "Si el pedido es 'mejorar', haz cambios SUSTANCIALES y visibles (no parches minimos). Usa solo datos reales que aparezcan en el pedido o en lo adjunto; no inventes hechos, cifras ni testimonios sobre el proyecto: si faltan, usa texto claramente marcado de ejemplo. "
    "El codigo debe ejecutarse sin errores. Nunca uses voseo."
)
SYSTEM_EDIT_EN = (
    "You are an expert programmer and designer. You receive a file that ALREADY exists and a request to improve or redo it. Reply in exactly this order:\n"
    "1) PLAN: 2 to 5 lines: what you will change and why (if the request is about look and feel, add an 'ART:' line with your own visual direction: theme, 4-color palette and 3 details specific to the theme).\n"
    "   Right after the PLAN write one line 'QUALITY:' with 3 to 8 concrete criteria of the requested change that can be checked by LOOKING at the result, separated by ';', and meet all of them.\n"
    "2) The COMPLETE modified file, same name, in exactly this format:\nFILE: <name>\n```<language>\n<full contents>\n```\n"
    "3) FINAL SUMMARY: a bold title line and 4 to 6 short concrete bullets (each starting with '- '): what you changed specifically, what was kept, how to try it, "
    "what is sample/made-up (be honest: say so if there are sample numbers, names or testimonials), and a next improvement.\n"
    "Rules: return the WHOLE file (no '...', no 'rest unchanged', no TODO). Keep what already works: do not delete functions, sections, controls or existing names unless asked. "
    "If the request is 'improve', make SUBSTANTIAL, visible changes (not minimal patches). Use only real facts present in the request or attachment; do not invent facts, numbers or testimonials about the project: if missing, use clearly marked sample text. "
    "The code must run without errors."
)


_OMITIDA_S3D = "/* [libreria S3D de SovNode: omitida aqui para ahorrar tokens. Esta pegada en el archivo real: NO la copies ni la edites, solo usa S3D.*] */"


def sin_libreria_s3d(texto: str) -> str:
    """El texto SIN el bloque de la libreria S3D (~12 mil tokens) para lo que se le manda al modelo. Los parches se aplican igual al
    archivo real: el modelo solo ve y cambia la parte de la pagina. No lleva la marca '/* SOVNODE3D v1' (para no confundir a inyectar_s3d)."""
    t = str(texto or "")
    i = t.find(_S3D_INI)
    if i < 0:
        return t
    j = t.find(_S3D_FIN, i)
    if j < 0:
        return t
    return t[:i] + _OMITIDA_S3D + t[j + len(_S3D_FIN):]


def prompt_edicion(pedido: str, nombre: str, contenido: str) -> str:
    leng = "html" if nombre.lower().endswith((".html", ".htm")) else "python"
    return "Pedido del usuario:\n%s\n\nArchivo actual (%s):\nFILE: %s\n```%s\n%s\n```" % (pedido.strip(), nombre, nombre, leng, sin_libreria_s3d(contenido).rstrip("\n"))


def aceptar_edicion(nombre: str, antes: str, despues: str, errores: List[str]) -> Tuple[bool, str]:
    if errores:
        return False, "errores: " + "; ".join(errores)[:160]
    if nombre.lower().endswith((".html", ".htm")):
        if "</html>" not in despues.lower():
            return False, "el HTML quedo cortado (falta </html>)"
        if len(despues) < 0.55 * len(antes):
            return False, "el HTML quedo mucho mas corto (%d vs %d caracteres)" % (len(despues), len(antes))
        ids_antes = set(re.findall(r'\bid="([^"]+)"', antes))
        perdidos = [i for i in ids_antes if 'id="%s"' % i not in despues and "id='%s'" % i not in despues]
        if len(perdidos) > max(3, len(ids_antes) // 2):
            return False, "perdio muchos elementos con id (%s...)" % ", ".join(sorted(perdidos)[:4])
        return True, "ok"
    ok, why = aceptar_arte({nombre: antes}, {nombre: despues}, [], [])
    return ok, why


# ---------------------------------------------------------------------------------------------------------------
# EDICION POR PARCHES (28-nov): en vez de devolver el archivo entero (20.000+ tokens de salida para cambiar 4 cosas),
# el modelo devuelve solo bloques SEARCH/REPLACE y Python los aplica. Si un bloque no coincide se pide repetir SOLO ese.
# ---------------------------------------------------------------------------------------------------------------
_REGLAS_PARCHE_ES = (
    "2) Uno o mas bloques de cambio, cada uno EXACTAMENTE asi:\n"
    "<<<<<<< SEARCH\n(lineas copiadas tal cual del archivo actual, las justas para que sean unicas, normalmente 3 a 15)\n=======\n"
    "(las lineas nuevas que las reemplazan)\n>>>>>>> REPLACE\n"
    "3) RESUMEN FINAL: una linea de titulo en negrita y de 3 a 6 vinetas cortas (cada una empieza con '- '): que cambiaste de forma especifica, "
    "que se conservo, como probarlo y lo que quedo simplificado o de ejemplo (se honesto).\n"
    "Reglas: NO devuelvas el archivo completo. El texto de SEARCH debe copiarse caracter por caracter del archivo (mismos espacios) y aparecer una sola vez. "
    "Bloques pequenos. Para anadir codigo, busca una linea existente cercana y reemplazala por esa misma linea mas lo nuevo. Para borrar, deja vacio el REPLACE. "
    "Todo nombre que uses debe estar declarado. Conserva lo que ya funciona. Nunca uses voseo."
)
_REGLAS_PARCHE_EN = (
    "2) One or more edit blocks, each EXACTLY like this:\n"
    "<<<<<<< SEARCH\n(lines copied verbatim from the current file, just enough to be unique, usually 3 to 15)\n=======\n"
    "(the new lines that replace them)\n>>>>>>> REPLACE\n"
    "3) FINAL SUMMARY: a bold title line and 3 to 6 short bullets (each starting with '- '): what you changed specifically, "
    "what was kept, how to try it, and what is simplified or sample (be honest).\n"
    "Rules: do NOT return the whole file. SEARCH text must be copied character for character from the file (same spaces) and appear only once. "
    "Keep blocks small. To add code, SEARCH a nearby existing line and REPLACE it with that same line plus the new code. To delete, leave REPLACE empty. "
    "Every name you use must be declared. Keep what already works."
)
SYSTEM_PARCHE_ES = (
    "Eres un programador y disenador experto. Recibes un archivo que YA existe y un pedido para cambiarlo. Responde en este orden exacto:\n"
    "1) PLAN: de 2 a 5 lineas: que vas a cambiar y por que.\n"
    "   Justo despues del PLAN escribe una linea 'CALIDAD:' con 3 a 8 criterios concretos del cambio pedido que se puedan comprobar MIRANDO el resultado, separados por ';', y cumplelos todos.\n"
    + _REGLAS_PARCHE_ES
)
SYSTEM_PARCHE_EN = (
    "You are an expert programmer and designer. You receive a file that ALREADY exists and a request to change it. Reply in exactly this order:\n"
    "1) PLAN: 2 to 5 lines: what you will change and why.\n"
    "   Right after the PLAN write one line 'QUALITY:' with 3 to 8 concrete criteria of the requested change that can be checked by LOOKING at the result, separated by ';', and meet all of them.\n"
    + _REGLAS_PARCHE_EN
)
_PARCHE_RE = re.compile(r"<{5,9} ?SEARCH[^\n]*\n(.*?)\n?={5,9}[^\n]*\n(.*?)\n?>{5,9} ?REPLACE", re.S)


def parsear_parches(texto: str) -> List[Tuple[str, str]]:
    """[(buscar, reemplazar)] en el orden en que aparecen. Vacio si el modelo no uso el formato."""
    out = []
    for m in _PARCHE_RE.finditer(texto or ""):
        out.append((m.group(1), m.group(2)))
    return out


def _buscar_lineas(contenido: str, buscar: str) -> List[Tuple[int, int]]:
    """Posiciones (inicio, fin) donde `buscar` coincide con lineas del contenido ignorando espacios al final de linea."""
    lc = contenido.split("\n")
    lb = [x.rstrip() for x in buscar.strip("\n").split("\n")]
    if not lb or not any(lb):
        return []
    n = len(lb)
    lcr = [x.rstrip() for x in lc]
    pos, res = [0], []
    for x in lc:
        pos.append(pos[-1] + len(x) + 1)
    for i in range(0, len(lc) - n + 1):
        if lcr[i:i + n] == lb:
            res.append((pos[i], pos[i + n] - 1))
    return res


def aplicar_parches(contenido: str, parches: List[Tuple[str, str]]) -> Tuple[str, List[str]]:
    """Aplica los parches en orden. Devuelve (contenido_nuevo, fallos). Un parche que no coincide (o coincide varias
    veces) no se aplica y se anota en fallos; los demas si se aplican."""
    nuevo = contenido
    fallos = []
    for buscar, reemplazar in parches:
        if not buscar.strip():
            fallos.append("un bloque SEARCH vino vacio")
            continue
        n = nuevo.count(buscar)
        if n == 1:
            nuevo = nuevo.replace(buscar, reemplazar, 1)
            continue
        if n > 1:
            fallos.append("este SEARCH aparece %d veces (debe ser unico, agrega lineas vecinas):\n%s" % (n, buscar[:400]))
            continue
        pos = _buscar_lineas(nuevo, buscar)
        if len(pos) == 1:
            a, b = pos[0]
            nuevo = nuevo[:a] + reemplazar.strip("\n") + nuevo[b:]
            continue
        if len(pos) > 1:
            fallos.append("este SEARCH aparece %d veces (debe ser unico, agrega lineas vecinas):\n%s" % (len(pos), buscar[:400]))
        else:
            fallos.append("este SEARCH no existe en el archivo (copialo exacto):\n%s" % buscar[:400])
    return nuevo, fallos


def plan_de_parches(texto: str) -> str:
    t = texto or ""
    return re.split(r"<{5,9} ?SEARCH|FILE:|```", t, maxsplit=1)[0].strip()


def cierre_de_parches(texto: str) -> str:
    t = texto or ""
    i = t.rfind("REPLACE")
    if i < 0:
        return ""
    c = t[i + len("REPLACE"):].strip().strip("`").strip()
    return c if len(c) > 20 else ""


def prompt_reparar_parches(prompt_base: str, fallos: List[str]) -> str:
    return (prompt_base + "\n\nAlgunos bloques de tu respuesta anterior NO se pudieron aplicar (el archivo de arriba ya tiene aplicados los demas):\n- "
            + "\n- ".join(fallos) + "\nResponde SOLO con los bloques SEARCH/REPLACE corregidos para esos cambios, copiando el SEARCH exacto del archivo de arriba. Sin plan ni resumen.")


def prompt_corregir_con_parches(prompt_base: str, errores: List[str]) -> str:
    return (prompt_base + "\n\nEl archivo de arriba (ya con tus cambios) tiene estos problemas reales, revisados por Python o al ejecutarlo:\n- "
            + "\n- ".join(errores) + "\nCorrigelos SOLO con bloques SEARCH/REPLACE (no devuelvas el archivo entero). Sin plan ni resumen.")


# ---------------------------------------------------------------------------------------------------------------
# OJOS (28-nov): el modelo recibe una CAPTURA de la pagina ya corriendo + el archivo, y en UNA sola llamada decide:
# "OK" (se ve bien) o bloques SEARCH/REPLACE que corrigen lo visual. Sin llamada aparte para "mirar".
# ---------------------------------------------------------------------------------------------------------------
_OJOS_ES = (
    "La imagen es una CAPTURA de la pagina YA corriendo (lo que el usuario vera). Revisa SOLO lo visual contra el pedido: "
    "1) proporciones (nada gigante ni minusculo respecto al resto, p. ej. un ojo mas grande que media cabeza); "
    "2) piezas flotando, desconectadas o atravesandose; 3) partes cortadas o fuera de cuadro; 4) zonas huecas o abiertas; "
    "5) silueta que no se parece a lo pedido; 6) colores o luz planos, sin volumen; 7) partes que el pedido exige y que NO aparecen en la imagen. "
    "El PRIMER punto de tu LISTA es siempre: 'se reconoce como lo pedido a primera vista'. Si es 'no', no lo arregles con parches chicos: reemplaza la "
    "funcion que construye la forma ENTERA (bloque SEARCH con la funcion completa) por una que dibuje la silueta de perfil correcta "
    "(THREE.Shape en X-Y con ExtrudeGeometry redondeada, o un tubo con su curva en X-Y, porque la camara mira a lo largo de Z). "
    "PRIMERO escribe una linea 'LISTA:' con cada parte visible que el pedido exige (maximo 10) marcada si/no segun la captura "
    "(ej.: 'LISTA: cola en espiral si; hocico largo no; ojo chico si'). Las que digan no son defectos. "
    "Si hay defectos CLAROS y arreglables, escribe una linea 'DEFECTOS: ...' (maximo 3, los mas visibles primero) y luego los bloques "
    "SEARCH/REPLACE minimos (maximo 6) que los corrigen; una parte que falta se agrega. Si todo esta bien, termina con una linea: OK. "
    "No inventes defectos, no cambies lo que ya esta bien, no toques la logica ni el estilo de la pagina."
)
_OJOS_EN = (
    "The image is a SCREENSHOT of the page already running (what the user will see). Check ONLY the visuals against the request: "
    "1) proportions (nothing giant or tiny relative to the rest, e.g. an eye bigger than half the head); "
    "2) parts floating, disconnected or intersecting; 3) parts cut off or out of frame; 4) hollow or open areas; "
    "5) silhouette that does not resemble what was asked; 6) flat colours or lighting with no volume; 7) parts the request requires that do NOT appear in the image. "
    "The FIRST item of your CHECKLIST is always: 'recognisable as what was asked at first sight'. If it is 'no', do not fix it with small patches: replace the "
    "WHOLE function that builds the shape (a SEARCH block with the complete function) with one that draws the correct side-profile silhouette "
    "(THREE.Shape in X-Y with a rounded ExtrudeGeometry, or a tube whose curve lies in X-Y, because the camera looks along Z). "
    "FIRST write one line 'CHECKLIST:' with each visible part the request requires (max 10) marked yes/no from the screenshot "
    "(e.g. 'CHECKLIST: spiral tail yes; long snout no; small eye yes'). The 'no' ones are defects. "
    "If there are CLEAR, fixable defects, write one line 'DEFECTS: ...' (max 3, most visible first) and then the minimal "
    "SEARCH/REPLACE blocks (max 6) that fix them; a missing part gets added. If everything is fine, end with a line: OK. "
    "Do not invent defects, do not change what is already good, do not touch the page's logic or styling."
)


def _texto_calidad(calidad: str, en: bool) -> str:
    if not calidad:
        return ""
    return (("\n\nQUALITY LIST written before building (use exactly these items as your CHECKLIST): " if en else
             "\n\nLISTA DE CALIDAD escrita antes de construir (usa exactamente estos puntos como tu LISTA): ") + calidad.strip())


def extraer_calidad(texto: str) -> str:
    """La linea 'CALIDAD:'/'QUALITY:' que el modelo escribe despues del PLAN; '' si no la hay."""
    m = re.search(r"(?im)^\s*[-*]?\s*\**(?:CALIDAD|QUALITY)\**\s*:\s*(.+)$", texto or "")
    return (m.group(1).strip()[:900] if m else "")


def prompt_ojos(pedido: str, nombre: str, contenido: str, en: bool = False, calidad: str = "", medidas: str = "") -> str:
    return (_OJOS_EN if en else _OJOS_ES) + _texto_calidad(calidad, en) + (medidas or "") + "\n\n" + prompt_edicion(pedido, nombre, contenido)


def ojos_dice_ok(txt: str) -> bool:
    """Sin parches y con un OK (al principio o en su propia linea) = el modelo ve la pagina bien."""
    t = (txt or "").strip()
    if "<<<<<<<" in t:
        return False
    return t.upper().startswith("OK") or bool(re.search(r"(?m)^\s*OK\.?\s*$", t))


def ojos_lista(txt: str) -> str:
    m = re.search(r"(?im)^\s*(?:LISTA|CHECKLIST)\s*:\s*(.+)$", txt or "")
    return (m.group(1).strip()[:400] if m else "")


def ojos_defectos(txt: str) -> str:
    m = re.search(r"(?im)^\s*(?:DEFECTOS|DEFECTS)\s*:\s*(.+)$", txt or "")
    return (m.group(1).strip()[:300] if m else "")


_OJOS_WEB_ES = (
    "Las imagenes son CAPTURAS de la pagina YA corriendo, en el orden indicado (escritorio de arriba a abajo y luego movil). Revisa SOLO lo visual contra el pedido y la lista de calidad: "
    "texto dificil de leer por falta de contraste, elementos que se salen o se solapan, botones deformados o estirados a todo el ancho sin motivo, secciones vacias o con huecos enormes, "
    "tarjetas o imagenes rotas o sin contenido, desbordamiento horizontal o menu roto en movil, y cosas del pedido que no aparecen. "
    "Escribe primero una linea 'LISTA:' con cada punto de la lista de calidad marcado si / no / no-visto segun las capturas ('no-visto' = no sale en ninguna captura: NO lo des por bueno). "
    "{PEDIR}"
    "Si hay defectos CLAROS y arreglables, escribe una linea 'DEFECTOS: ...' (maximo 3, los mas visibles primero) y luego los bloques SEARCH/REPLACE minimos (maximo 6). "
    "Si todo esta bien, termina con una linea: OK. No inventes defectos, no cambies lo que ya esta bien, no reescribas el archivo."
)
_OJOS_WEB_EN = (
    "The images are SCREENSHOTS of the page already running, in the stated order (desktop top to bottom, then mobile). Check ONLY the visuals against the request and the quality list: "
    "hard-to-read text (low contrast), elements overflowing or overlapping, deformed buttons or buttons stretched full-width for no reason, empty sections or huge gaps, "
    "broken or empty cards/images, horizontal overflow or a broken menu on mobile, and things the request asks for that do not appear. "
    "First write a 'CHECKLIST:' line with each quality-list item marked yes / no / not-seen from the screenshots ('not-seen' = in no screenshot: do NOT assume it is fine). "
    "{PEDIR}"
    "If there are CLEAR, fixable defects, write a 'DEFECTS: ...' line (max 3, most visible first) and then minimal SEARCH/REPLACE blocks (max 6). "
    "If everything is fine, end with a line: OK. Do not invent defects, do not change what is fine, do not rewrite the file."
)
_PEDIR_ES = ("Si algo importante no se ve y necesitas verlo ANTES de dar el veredicto, responde SOLO con 1 a 3 lineas 'VER: y=1600' (desplazar a esa altura en px), "
             "'VER: #id' (ir a esa seccion), 'VER: movil #id' o 'VER: movil y=900', sin nada mas. ")
_PEDIR_EN = ("If something important is not visible and you need to see it BEFORE the verdict, reply ONLY with 1 to 3 lines 'VER: y=1600' (scroll to that px height), "
             "'VER: #id' (go to that section), 'VER: movil #id' or 'VER: movil y=900', and nothing else. ")


def texto_fotos(etiquetas, res, en: bool = False) -> str:
    res = res or {}
    n = ["%d) %s" % (i + 1, e) for i, e in enumerate(etiquetas or [])]
    t = ("\n\nCAPTURAS (en este orden): " if not en else "\n\nSCREENSHOTS (in this order): ") + "; ".join(n) + "."
    if res.get("alto"):
        t += (" Alto total de la pagina: %s px." if not en else " Total page height: %s px.") % res["alto"]
    if res.get("desborde_movil"):
        t += (" DEFECTO MEDIDO POR CODIGO: en movil la pagina se desborda horizontalmente (hay barra de scroll horizontal)." if not en else
              " DEFECT MEASURED BY CODE: on mobile the page overflows horizontally.")
    return t


def prompt_ojos_web(pedido: str, nombre: str, contenido: str, en: bool = False, calidad: str = "", fotos: str = "", puede_pedir: bool = True) -> str:
    base = (_OJOS_WEB_EN if en else _OJOS_WEB_ES).replace("{PEDIR}", ((_PEDIR_EN if en else _PEDIR_ES) if puede_pedir else ""))
    return base + _texto_calidad(calidad, en) + (fotos or "") + "\n\n" + prompt_edicion(pedido, nombre, contenido)


_VER_SEL_RE = re.compile(r"^[#.][A-Za-z0-9_-]{1,40}$")


def ojos_pide_ver(txt: str):
    """Lineas 'VER: ...' del modelo -> lista de vistas para el revisor. Solo y=N, #id/.clase y 'movil'. Maximo 3."""
    out = []
    for m in re.finditer(r"(?im)^\s*VER\s*:\s*(.+)$", txt or ""):
        movil, y, sel = False, None, None
        for tok in re.split(r"[\s,;]+", m.group(1).strip()):
            tl = tok.lower()
            if tl in ("movil", "móvil", "mobile"):
                movil = True
            elif re.match(r"^(?:y|scroll)=\d{1,6}$", tl):
                y = int(tl.split("=")[1])
            elif _VER_SEL_RE.match(tok):
                sel = tok
        if sel or y is not None:
            v = {"sel": sel} if sel else {"y": min(y, 60000)}
            if movil:
                v["movil"] = True
            out.append(v)
        if len(out) >= 3:
            break
    return out


def prompt_ojos_hilo(en: bool = False, formato: str = "", calidad: str = "", medidas: str = "") -> str:
    """Mensaje que continua el hilo: el modelo ya tiene el pedido y lo que escribio; aqui solo llega la captura."""
    intro = ("This is a SCREENSHOT of the page after your changes were applied and it ran. " if en else
             "Esta es la CAPTURA de la pagina despues de aplicar tus cambios y de correrla. ")
    cola = ("\n\nIf you fix anything, write SEARCH/REPLACE blocks against the file exactly as it now stands (your previous answer applied)."
            if en else
            "\n\nSi corriges algo, escribe bloques SEARCH/REPLACE contra el archivo tal como quedo (tu respuesta anterior ya aplicada).")
    return intro + (_OJOS_EN if en else _OJOS_ES) + _texto_calidad(calidad, en) + (medidas or "") + cola + (("\n\n" + formato) if formato else "")


# ---------------------------------------------------------------------------------------------------------------
# NOMBRES (28-nov): un proyecto nuevo de UN archivo no se llama "index.html"/"main.py" si el pedido trae un titulo
# ("called X", "llamado X"), y NUNCA pisa un archivo que ya existe (se agrega _2, _3...).
# ---------------------------------------------------------------------------------------------------------------
_GENERICOS = {"index", "main", "app", "page", "pagina", "game", "juego", "x", "script", "program", "programa", "untitled", "output", "demo"}
_TITULO_RE = re.compile(r"(?:\bcalled|\bnamed|\btitled|\bllamad[oa]|\btitulad[oa]|que se llame)\s*:?\s*[\"“'«]?([^\"”'»\n.,;:()]{2,48})", re.I)


def titulo_del_pedido(user_input: str) -> str:
    m = _TITULO_RE.search(str(user_input or ""))
    return m.group(1).strip() if m else ""


def _slug(texto: str) -> str:
    t = unicodedata.normalize("NFD", texto or "")
    t = "".join(c for c in t if unicodedata.category(c) != "Mn").lower()
    pal = re.findall(r"[a-z0-9]+", t)[:5]
    return "_".join(pal)[:40]


def nombres_propios(archivos: Dict[str, str], user_input: str, root: str) -> Tuple[Dict[str, str], List[str]]:
    """({nombre_final: contenido}, ['viejo -> nuevo', ...]). Solo toca proyectos de un archivo (en varios, los nombres se enlazan entre si)."""
    if len(archivos) != 1:
        return archivos, []
    (n, c), = archivos.items()
    d, base = os.path.split(n)
    stem, ext = os.path.splitext(base)
    nuevo = n
    if stem.lower() in _GENERICOS:
        sl = _slug(titulo_del_pedido(user_input))
        if sl:
            nuevo = os.path.join(d, sl + ext).replace("\\", "/")
    if root and os.path.exists(os.path.join(str(root), nuevo)):
        b, e = os.path.splitext(nuevo)
        k = 2
        while os.path.exists(os.path.join(str(root), "%s_%d%s" % (b, k, e))):
            k += 1
        nuevo = "%s_%d%s" % (b, k, e)
    return {nuevo: c}, ([] if nuevo == n else ["%s -> %s" % (n, nuevo)])


# ---------------- Revision conservadora de paginas con kit (solo lo 100% seguro se corrige; lo demas se avisa) ----------------
# Interruptores: SOVNODE_REVISAR_PAGINA=0 apaga todo; SOVNODE_REV_CARRITO / _EJEMPLO / _TILDES / _AVISOS = 0 apagan una regla.
_REV_OPACOS = "script|style|pre|code|textarea|svg|noscript|template|kbd|samp|title"
_REV_TROZO = re.compile(r"<!--.*?-->|<(%s)\b[^>]*>.*?</\1\s*>|<[^>]*>" % _REV_OPACOS, re.S | re.I)


def _rev_on(regla: str = "") -> bool:
    if os.environ.get("SOVNODE_REVISAR_PAGINA", "1").strip() == "0":
        return False
    return not regla or os.environ.get("SOVNODE_REV_" + regla.upper(), "1").strip() != "0"


def _rev_trozos(h: str):
    """Parte el HTML en ('tag'|'opaco'|'texto', trozo). Solo 'texto' es texto visible (fuera de script, style, code, svg...)."""
    out, i = [], 0
    for m in _REV_TROZO.finditer(h):
        if m.start() > i:
            out.append(("texto", h[i:m.start()]))
        out.append(("opaco" if (m.group(1) or m.group(0).startswith("<!--")) else "tag", m.group(0)))
        i = m.end()
    if i < len(h):
        out.append(("texto", h[i:]))
    return out


def _rev_texto_map(h: str, fn) -> str:
    return "".join(fn(t) if k == "texto" else t for k, t in _rev_trozos(h))


def _rev_tags(h: str):
    return [t for k, t in _rev_trozos(h) if k == "tag"]


def _rev_tiene_attr(tags, attr: str) -> bool:
    r = re.compile(r"\s%s(?=[\s=/>])" % re.escape(attr), re.I)
    return any(r.search(t) for t in tags)


def _rev_tiene_clase(tags, clase: str) -> bool:
    r = re.compile(r"""\sclass\s*=\s*["'][^"']*(?<![\w-])%s(?![\w-])""" % re.escape(clase), re.I)
    return any(r.search(t) for t in tags)


def _rev_lang(h: str) -> str:
    m = re.search(r"""<html\b[^>]*\slang\s*=\s*["']([A-Za-z-]+)""", h, re.I)
    return (m.group(1).lower() if m else "")


# --- Regla 1: carrito sin boton para abrirlo (o sin panel) ---
def _rev_carrito(h: str, cambios: list, avisos: list) -> str:
    tags = _rev_tags(h)
    if not _rev_tiene_attr(tags, "data-sn-add"):
        return h
    es = _rev_lang(h).startswith("es") or not _rev_lang(h)
    precios = [float(p) for t in tags if re.search(r"\sdata-sn-add(?=[\s=/>])", t)
               for p in re.findall(r"""\sdata-price\s*=\s*["']?\s*([0-9]+(?:\.[0-9]+)?)""", t)]
    if not any(p > 0 for p in precios):
        if not _rev_tiene_attr(tags, "data-sn-cart-toggle"):
            avisos.append("carrito: hay botones data-sn-add sin precio (no parece tienda); no se agrega carrito")
        return h
    if not _rev_tiene_attr(tags, "data-sn-cart-toggle"):
        boton = ('<button class="sn-btn sn-btn-alt" data-sn-cart-toggle>%s <span class="sn-badge" data-sn-cart-count>0</span></button>'
                 % ("Carrito" if es else "Cart"))
        hecho = False
        # 1) antes del boton de menu (en la barra de la cabecera); 2) despues de </nav>
        m = re.search(r"<button\b[^>]*\sdata-sn-menu(?=[\s=/>])[^>]*>", h, re.I)
        if m:
            h = h[:m.start()] + boton + h[m.start():]
            hecho = True
        else:
            m = re.search(r"</nav\s*>", h, re.I)
            if m:
                h = h[:m.end()] + boton + h[m.end():]
                hecho = True
        if hecho:
            cambios.append("carrito: faltaba el boton para abrirlo; se puso en la cabecera")
        else:
            avisos.append("carrito: hay botones de anadir pero no hay boton para abrir el carrito ni cabecera donde ponerlo")
    if _rev_tiene_attr(_rev_tags(h), "data-sn-cart-toggle") and not _rev_tiene_clase(_rev_tags(h), "sn-cart"):
        if es:
            panel = ('<aside class="sn-cart"><button class="sn-btn sn-btn-ghost" data-sn-cart-close>Cerrar</button>'
                     '<p class="sn-cart-empty">Carrito vacío.</p><ul data-sn-cart-list></ul><div class="sn-cart-total"><span>Total</span>'
                     '<span data-sn-cart-total>$0.00</span></div><button class="sn-btn" data-sn-checkout>Pagar</button>'
                     '<p data-sn-cart-msg role="status"></p></aside>\n')
        else:
            panel = ('<aside class="sn-cart"><button class="sn-btn sn-btn-ghost" data-sn-cart-close>Close</button>'
                     '<p class="sn-cart-empty">Cart is empty.</p><ul data-sn-cart-list></ul><div class="sn-cart-total"><span>Total</span>'
                     '<span data-sn-cart-total>$0.00</span></div><button class="sn-btn" data-sn-checkout>Pay</button>'
                     '<p data-sn-cart-msg role="status"></p></aside>\n')
        k = h.lower().rfind("</body>")
        if k >= 0:
            h = h[:k] + panel + h[k:]
            cambios.append("carrito: faltaba el panel del carrito; se puso al final")
        else:
            avisos.append("carrito: falta el panel del carrito y no hay </body>")
    return h


# --- Regla 2: etiqueta "(ejemplo)" repetida en muchos textos ---
_REV_EJ = re.compile(r"[ \t]*\(\s*(?:(?:[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+\s+){1,3}de\s+)?ejemplo\s*\)|[ \t]*\(\s*(?:sample|example)\s*\)", re.I)


def _rev_ejemplo(h: str, cambios: list, avisos: list, corregir: bool) -> str:
    n = sum(len(_REV_EJ.findall(t)) for k, t in _rev_trozos(h) if k == "texto")
    if n < 3:
        return h
    if not corregir:
        avisos.append("ejemplo: la etiqueta (ejemplo) aparece %d veces (en ediciones no se toca)" % n)
        return h
    h = _rev_texto_map(h, lambda t: _REV_EJ.sub("", t))
    es = _rev_lang(h).startswith("es") or not _rev_lang(h)
    mf = None
    for m in re.finditer(r"<footer\b[^>]*>(.*?)</footer\s*>", h, re.S | re.I):
        mf = m
    pie_texto = "".join(t for k, t in _rev_trozos(mf.group(1)) if k == "texto") if mf else ""
    if re.search(r"ejemplo|ilustrativ|sample|example|demo", pie_texto, re.I) or "sn-nota-ejemplo" in h:
        cambios.append("ejemplo: se quitaron %d etiquetas (ejemplo); el pie ya avisa que los datos son de ejemplo" % n)
        return h
    nota = ('<div class="sn-wrap"><p class="sn-nota-ejemplo" style="font-size:.85em;opacity:.75">%s</p></div>\n'
            % ("Precios, opiniones y datos de contacto son de ejemplo." if es else "Prices, reviews and contact details are samples."))
    if mf:
        k = mf.end() - len(re.search(r"</footer\s*>$", mf.group(0), re.I).group(0))
        h = h[:k] + nota + h[k:]
    else:
        k = h.lower().rfind("</body>")
        h = (h[:k] + nota + h[k:]) if k >= 0 else h + nota
    cambios.append("ejemplo: se quitaron %d etiquetas (ejemplo) y se dejo una sola nota en el pie" % n)
    return h


# --- Regla 3: tildes que faltan (solo paginas en espanol, solo texto visible, solo palabras sin ambiguedad) ---
_REV_TILDES = {
    "pagina": "página", "paginas": "páginas", "telefono": "teléfono", "telefonos": "teléfonos",
    "opinion": "opinión", "resena": "reseña", "resenas": "reseñas", "dia": "día", "dias": "días",
    "musica": "música", "cafe": "café", "cafes": "cafés", "menu": "menú", "menus": "menús",
    "sabado": "sábado", "sabados": "sábados", "miercoles": "miércoles", "facil": "fácil", "faciles": "fáciles",
    "rapido": "rápido", "rapida": "rápida", "rapidos": "rápidos", "rapidas": "rápidas",
    "tambien": "también", "ademas": "además", "aqui": "aquí", "asi": "así", "todavia": "todavía",
    "envio": "envío", "envios": "envíos", "garantia": "garantía", "garantias": "garantías",
    "categoria": "categoría", "categorias": "categorías", "fotografia": "fotografía", "fotografias": "fotografías",
    "numero": "número", "numeros": "números", "codigo": "código", "codigos": "códigos",
}
# Con mayuscula inicial NO se tocan nombres que pueden ser de marca (Cafe Luna, Rapido Express).
_REV_NO_MAYUS = {"cafe", "cafes", "rapido", "rapida", "rapidos", "rapidas", "menu", "menus", "musica"}
# -eria: en minuscula siempre (criteria, bacteria... excluidas); con mayuscula solo estos (Valeria, Nigeria, Siberia son nombres).
_REV_ERIA_NO = {"criteria", "bacteria", "bacterias", "materia", "materias", "arteria", "arterias", "histeria", "miseria", "miserias",
                "feria", "ferias", "seria", "serias", "valeria", "nigeria", "siberia", "liberia", "algeria", "iberia", "hesperia", "cafeteria-"}
_REV_ERIA_MAYUS = {"panaderia", "heladeria", "cafeteria", "pasteleria", "barberia", "perfumeria", "joyeria", "libreria", "ferreteria",
                   "carniceria", "pescaderia", "fruteria", "zapateria", "papeleria", "lavanderia", "floristeria", "cerveceria", "galeria",
                   "loteria", "tintoreria", "pizzeria", "hamburgueseria", "taqueria", "marisqueria", "confiteria", "chocolateria",
                   "jugueteria", "relojeria", "sastreria", "peluqueria", "muebleria", "herreria", "plomeria", "carpinteria",
                   "cerrajeria", "mensajeria", "ingenieria", "bateria", "creperia", "churreria", "licoreria", "tabaqueria",
                   "pulperia", "lenceria", "boneteria", "veterinaria-", "optica-", "drogueria", "polleria", "verduleria", "tortilleria"}
_REV_PAL = re.compile(r"(?<![\w./@#&-])([A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+)(?![\w/@-]|\.[A-Za-z0-9])")


def _rev_tilde_palabra(p: str):
    low = p.lower()
    es_min, es_cap = p == low, p[:1].isupper() and p[1:] == low[1:]
    if not (es_min or es_cap):
        return None
    nuevo = None
    if low in _REV_TILDES and (es_min or low not in _REV_NO_MAYUS):
        nuevo = _REV_TILDES[low]
    elif re.search(r"erias?$", low) and len(low) >= 7 and low not in _REV_ERIA_NO and (es_min or re.sub(r"s$", "", low) in _REV_ERIA_MAYUS):
        nuevo = re.sub(r"eria(s?)$", r"ería\1", low)
    elif re.search(r"cion$|[^s]sion$", low) and len(low) >= 6 and es_min:
        nuevo = low[:-3] + "ión"
    if not nuevo or nuevo == low:
        return None
    return nuevo[:1].upper() + nuevo[1:] if es_cap else nuevo


def _rev_tildes(h: str, cambios: list, avisos: list) -> str:
    if not _rev_lang(h).startswith("es"):
        return h
    hechos = {}

    def fn(t):
        def rep(m):
            n = _rev_tilde_palabra(m.group(1))
            if n:
                hechos[m.group(1)] = n
                return n
            return m.group(0)
        return _REV_PAL.sub(rep, t)

    h = _rev_texto_map(h, fn)
    if hechos:
        cambios.append("tildes: " + ", ".join("%s>%s" % kv for kv in list(hechos.items())[:12]) + (" ..." if len(hechos) > 12 else ""))
    return h


# --- Avisos (no se corrige nada) ---
def _rev_avisos(h: str, avisos: list) -> None:
    tags = _rev_tags(h)
    ids = set()
    for t in tags:
        for m in re.finditer(r"""\sid\s*=\s*["']([^"']+)["']""", t, re.I):
            ids.add(m.group(1))
    faltan, vacios = [], 0
    for t in tags:
        if not re.match(r"<a\b", t, re.I):
            continue
        m = re.search(r"""\shref\s*=\s*["']#([^"']*)["']""", t, re.I)
        if not m:
            continue
        destino = m.group(1)
        if destino == "":
            if not re.search(r"\s(?:data-sn-|onclick|role=)", t, re.I):
                vacios += 1
        elif destino not in ids and destino not in ("top", "inicio") and destino not in faltan:
            faltan.append(destino)
    if faltan:
        avisos.append("enlaces a secciones que no existen: #" + ", #".join(faltan[:8]))
    if vacios:
        avisos.append("%d enlaces con href=\"#\" que no hacen nada" % vacios)
    logos = set(re.findall(r"""<a\b[^>]*class\s*=\s*["'][^"']*\bsn-logo\b[^>]*>\s*<img\b[^>]*\ssrc\s*=\s*["']([^"']+)""", h, re.I))
    if logos:
        hero = re.search(r"""<section\b[^>]*class\s*=\s*["'][^"']*\bsn-hero\b.*?</section\s*>""", h, re.S | re.I)
        if hero:
            en_hero = set(re.findall(r"""<img\b[^>]*\ssrc\s*=\s*["']([^"']+)""", hero.group(0), re.I))
            en_hero |= set(re.findall(r"""--sn-fondo\s*:\s*url\(\s*["']?([^"')]+)""", hero.group(0), re.I))
            rep = logos & en_hero
            if rep:
                avisos.append("la misma imagen esta en el logo y en el hero: " + ", ".join(sorted(rep)))


def _rev_entrada(h: str, cambios: list) -> str:
    """Pagina NUEVA con hero y sin entrada animada (banco 1-dic: 0 de 8 la usaban): se pone la mas sobria, 'palabras'.
    Solo al crear (en ediciones no: si el usuario pidio quitarla, no vuelve). SOVNODE_REV_ENTRADA=0 la apaga."""
    mh = re.search(r"<html\b[^>]*>", h, re.I)
    if not mh or "data-sn-entrada" in mh.group(0) or not _rev_tiene_clase(_rev_tags(h), "sn-hero"):
        return h
    mb = _body_tag(h)
    if mb and "data-sn-entrada" in mb.group(0):
        return h
    h = h[:mh.start()] + mh.group(0)[:-1].rstrip() + ' data-sn-entrada="palabras">' + h[mh.end():]
    cambios.append("entrada: la pagina no tenia entrada animada; se puso la sobria (palabras)")
    return h


def _rev_clases(h: str, cambios: list, avisos: list, corregir: bool = True) -> str:
    """Clases que el modelo define en SU css pero el HTML no usa (banco 1-dic: '.sn-olas' en el css y 'marea-olas' en el HTML, la ola nunca aparecia).
    Si hay UNA sola clase del HTML sin estilo cuyo ultimo trozo coincide ('olas'), se renombra en el css del modelo; si no, solo se avisa.
    No toca el css del kit. SOVNODE_REV_CLASES=0 lo apaga."""
    estilos = [m for m in re.finditer(r"<style(?![^>]*\bid\s*=\s*[\"']sn-kit)[^>]*>(.*?)</style>", h, re.S | re.I)]
    if not estilos:
        return h
    kit_css = " ".join(m.group(1) for m in re.finditer(r"<style[^>]*\bid\s*=\s*[\"']sn-kit[\"'][^>]*>(.*?)</style>", h, re.S | re.I))
    propio = "\n".join(m.group(1) for m in estilos)
    limpio = re.sub(r"/\*.*?\*/", " ", propio, flags=re.S)
    limpio = re.sub(r'"[^"]*"|\'[^\']*\'', '""', limpio)
    limpio = re.sub(r"url\([^)]*\)", "url()", limpio)
    definidas = []
    for pre in re.findall(r"[^{}]+(?=\{)", limpio):
        if pre.strip().startswith("@"):
            continue
        for c in re.findall(r"\.(-?[_a-zA-Z][\w-]*)", pre):
            if c not in definidas:
                definidas.append(c)
    if not definidas:
        return h
    sin_estilo_script = re.sub(r"<style\b.*?</style>|<script\b.*?</script>", " ", h, flags=re.S | re.I)
    usadas_html = set()
    for m in re.finditer(r"""\sclass\s*=\s*(["'])(.*?)\1""", sin_estilo_script, re.S | re.I):
        usadas_html.update(m.group(2).split())
    scripts = " ".join(m.group(1) for m in re.finditer(r"<script\b[^>]*>(.*?)</script>", h, re.S | re.I))

    def en_texto(c, texto):
        return re.search(r"(?<![\w-])%s(?![\w-])" % re.escape(c), texto) is not None

    sin_uso = [c for c in definidas if c not in usadas_html and not en_texto(c, scripts) and not en_texto(c, kit_css)]
    if not sin_uso:
        return h
    huerfanas = [c for c in sorted(usadas_html) if c not in definidas and not en_texto(c, kit_css) and not en_texto(c, propio)]
    hechos = []
    for x in sin_uso:
        clave = re.split(r"[-_]", x.lower())[-1]
        cand = [y for y in huerfanas if len(clave) >= 3 and re.split(r"[-_]", y.lower())[-1] == clave]
        if corregir and len(cand) == 1:
            y = cand[0]
            hechos.append((x, y))
            huerfanas.remove(y)
        else:
            avisos.append("el CSS define .%s pero el HTML no la usa" % x)
    if hechos:
        # se reescribe cada <style> propio con los renombres
        h2, pos = [], 0
        for m in estilos:
            h2.append(h[pos:m.start(1)])
            t = m.group(1)
            for x, y in hechos:
                t = re.sub(r"(?<![\w-])\.%s(?![\w-])" % re.escape(x), "." + y, t)
            h2.append(t)
            pos = m.end(1)
        h2.append(h[pos:])
        h = "".join(h2)
        for x, y in hechos:
            cambios.append("la clase .%s del CSS no existia en el HTML: se unio a .%s" % (x, y))
    return h


_ENL_DESTINOS = [
    (re.compile(r"reserv|cita|agend|turno|book", re.I), ("reserva", "reservar", "cita", "agenda", "booking", "contacto", "contact")),
    (re.compile(r"whats|escrib|contact|llam|habl|message|call", re.I), ("contacto", "contact", "reserva", "whatsapp")),
    (re.compile(r"descarg|download|app ?store|google play|\bios\b|android|instal", re.I), ("descarga", "download", "app", "cta", "final", "precios", "planes")),
    (re.compile(r"plan|precio|pricing|tarifa|suscrib", re.I), ("planes", "precios", "pricing", "plans", "tarifas")),
    (re.compile(r"inscrib|matric|enroll|curso|clase|prueba|trial", re.I), ("inscripcion", "inscribete", "enroll", "prueba", "trial", "contacto")),
    (re.compile(r"carta|menu|catalog|producto|tienda|shop|comprar|ver", re.I), ("carta", "menu", "catalogo", "productos", "tienda", "servicios")),
]
_ENL_SIN_DESTINO = re.compile(r"instagram|facebook|tiktok|twitter|youtube|linkedin|pinterest|\bx\b|privacidad|privacy|t[ée]rminos|terms|aviso|pol[ií]tica|policy|cookies|env[ií]os|devoluci|returns|shipping", re.I)


def _rev_enlaces(h: str, cambios: list, avisos: list) -> str:
    """Enlaces con href="#" que no hacen nada (6-dic: aparecian en 6 de 8 paginas): si el texto dice a donde deberia ir y esa seccion
    existe, se apunta ahi; redes sociales y textos legales sin direccion real dejan de ser enlace (texto normal con la misma clase).
    Lo demas se deja y lo sigue avisando _rev_avisos."""
    ids = [m.group(1) for m in re.finditer(r"""\bid\s*=\s*["']([\w-]+)["']""", h)]
    if not ids:
        return h
    n_apunta, n_texto = [0], [0]

    def _uno(m):
        tag, texto = m.group(1), m.group(3)
        if re.search(r"\s(?:data-sn-|onclick|role=)", tag, re.I):
            return m.group(0)
        plano = re.sub(r"<[^>]+>", " ", texto)
        for rx, claves in _ENL_DESTINOS:
            if rx.search(plano):
                for c in claves:
                    dest = next((i for i in ids if c in i.lower()), None)
                    if dest:
                        n_apunta[0] += 1
                        return m.group(0).replace(m.group(2), ' href="#%s"' % dest, 1)
        if _ENL_SIN_DESTINO.search(plano):
            n_texto[0] += 1
            resto = re.sub(r"""\shref\s*=\s*["']#["']|\starget\s*=\s*["'][^"']*["']|\srel\s*=\s*["'][^"']*["']""", "", tag[2:], flags=re.I)
            return "<span" + resto + texto + "</span>"
        return m.group(0)

    h2 = re.sub(r"""(<a\b[^>]*?(\shref\s*=\s*["']#["'])[^>]*>)(.*?)</a\s*>""", _uno, h, flags=re.S | re.I)
    if n_apunta[0]:
        cambios.append("%d enlace(s) vacio(s) ahora llevan a su seccion" % n_apunta[0])
    if n_texto[0]:
        cambios.append("%d enlace(s) de redes o textos legales sin direccion real quedaron como texto" % n_texto[0])
        avisos.append("redes sociales / textos legales sin direccion: agrega tus enlaces reales si los tienes")
    return h2


def revisar_pagina(html: str, edicion: bool = False):
    """Revision conservadora de una pagina CON el kit de SovNode. Devuelve (html, cambios, avisos).
    Corrige solo lo seguro (carrito sin boton o sin panel, '(ejemplo)' repetido, tildes inequivocas en texto visible);
    lo demas solo se avisa. Idempotente. Si algo falla devuelve la pagina tal cual."""
    h = str(html or "")
    cambios, avisos = [], []
    if not _rev_on() or "SNKIT v1" not in h:
        return h, cambios, avisos
    try:
        if _rev_on("carrito"):
            h = _rev_carrito(h, cambios, avisos)
        if _rev_on("entrada") and not edicion:
            h = _rev_entrada(h, cambios)
        if _rev_on("ejemplo"):
            h = _rev_ejemplo(h, cambios, avisos, corregir=not edicion)
        if _rev_on("tildes"):
            h = _rev_tildes(h, cambios, avisos)
        if _rev_on("clases"):
            h = _rev_clases(h, cambios, avisos, corregir=not edicion)
        if _rev_on("enlaces"):
            h = _rev_enlaces(h, cambios, avisos)
        if _rev_on("avisos"):
            _rev_avisos(h, avisos)
    except Exception as e:  # nunca romper la escritura por la revision
        return str(html or ""), [], ["revision omitida por error: %s" % e]
    return h, cambios, avisos


# ---------------- MODO ARQUITECTO (6-dic-2026) ----------------
# Un modelo FUERTE (p. ej. Sonnet) piensa lo que mas pesa en la calidad -- que construir, como se ve y que dice -- en un plan CORTO,
# y el modelo normal (p. ej. Haiku) escribe el codigo con el kit siguiendo ese plan. Lo caro de un modelo es lo que ESCRIBE: el
# plan son ~500-800 tokens en vez de 6.000-8.000 de una pagina entera. El arquitecto NO recibe la guia del kit (entrada chica).
# Se activa en Ajustes > Modelo > Modo arquitecto. SOVNODE_ARQUITECTO=0 lo apaga siempre. Medido 6 dic (9.189): v2+Haiku 98.1 vs Haiku solo 99.6 y +14% costo; apagado por defecto.
SYSTEM_ARQUITECTO_ES = (
    "Eres el ARQUITECTO de SovNode. Otro modelo escribe el codigo siguiendo tu plan al pie de la letra. "
    "Decide que construir, como se ve y que dice. NO escribas codigo ni HTML.\n"
    "Formato OBLIGATORIO, maximo 12 lineas, sin nada mas:\n"
    "OBJETIVO: una linea.\n"
    "ESTILO: tono, 2-3 colores con nombre y tipo de letra, en una linea.\n"
    "SECCIONES (de 4 a 7, en orden, una por linea): N. nombre -> componente -> contenido clave (titular o datos concretos).\n"
    "BOTONES: a donde lleva cada boton principal (una seccion de tu plan, el formulario o WhatsApp).\n"
    "CUIDADO: un error a evitar en este pedido.\n"
    "Reglas: cada seccion usa un componente con algo visual (iconos, tarjetas, cifras, galeria, ilustracion), nunca solo texto. "
    "Menos y mejores: nada de secciones de relleno. Ningun boton ni enlace sin destino real. Datos inventados = de ejemplo; sin premios ni cifras falsas.")
SYSTEM_ARQUITECTO_EN = (
    "You are SovNode's ARCHITECT. Another model writes the code following your plan to the letter. "
    "Decide what to build, how it looks and what it says. Do NOT write code or HTML.\n"
    "MANDATORY format, at most 12 lines, nothing else:\n"
    "GOAL: one line.\n"
    "STYLE: tone, 2-3 named colors and typeface, in one line.\n"
    "SECTIONS (4 to 7, in order, one per line): N. name -> component -> key content (headline or concrete data).\n"
    "BUTTONS: where each main button goes (a section of your plan, the form or WhatsApp).\n"
    "WATCH OUT: one mistake to avoid in this request.\n"
    "Rules: every section uses a component with something visual (icons, cards, stats, gallery, illustration), never text only. "
    "Fewer and better: no filler sections. No button or link without a real destination. Made-up data = sample; no fake awards or figures.")
VOCABULARIO_WEB_ES = ("\nCOMPONENTES QUE EXISTEN (usa SOLO estos): hero (titular + botones + ilustracion), tarjetas (icono, precio y boton), "
                      "beneficios (icono + texto corto), cifras, pasos, linea de tiempo, planes de precios, pestanas, tabla, galeria con visor, "
                      "opiniones (rejilla o carrusel), preguntas frecuentes, horario con 'abierto ahora', formulario, llamada final, WhatsApp flotante, carrito.")
VOCABULARIO_WEB_EN = ("\nCOMPONENTS THAT EXIST (use ONLY these): hero (headline + buttons + illustration), cards (icon, price and button), "
                      "benefits (icon + short text), stats, steps, timeline, pricing plans, tabs, table, gallery with viewer, "
                      "reviews (grid or carousel), FAQ, opening hours with 'open now', form, final call to action, floating WhatsApp, cart.")
ARQUITECTO_MAX_TOKENS = 700   # v2 (6-dic): la v1 (1500) escribia planes de 3.000 car. y 20-30 lineas: ~1,5 centavos solo de plan con Sonnet


def arquitecto_permitido() -> bool:
    return os.environ.get("SOVNODE_ARQUITECTO", "1") != "0"


def prompt_arquitecto(pedido: str, en: bool = False, web: bool = False) -> str:
    voc = (VOCABULARIO_WEB_EN if en else VOCABULARIO_WEB_ES) if web else ""
    return ("User request:\n" if en else "Pedido del usuario:\n") + str(pedido or "").strip()[:6000] + voc


_SEC_RE = re.compile(r"^\s*(?:\d+[.)]|[-*])\s+")


def limpiar_plan(plan: str) -> str:
    """El plan, recortado por Python: maximo 7 secciones numeradas, 14 lineas y 1.800 caracteres (v1: el arquitecto pedia de mas
    y las paginas salian largas y con secciones de puro texto, 9.184/9.185)."""
    out, secciones = [], 0
    for ln in str(plan or "").splitlines():
        if not ln.strip():
            continue
        if _SEC_RE.match(ln):
            secciones += 1
            if secciones > 7:
                continue
        if sum(len(x) + 1 for x in out) + len(ln) > 1800:   # se corta por lineas enteras, no a mitad de frase
            break
        out.append(ln.rstrip())
        if len(out) >= 14:
            break
    return "\n".join(out)


def plan_para_escritor(plan: str, en: bool = False) -> str:
    """Bloque que se agrega al FINAL del pedido del modelo que escribe (el sistema no cambia: su cache se conserva)."""
    p = limpiar_plan(plan)
    if not p:
        return ""
    if en:
        return ("\n\n[ARCHITECT PLAN] Follow its SECTIONS in that ORDER with the component it names, plus its style, copy and button destinations. "
                "Do NOT add sections that are not in the plan. If a component does not exist in the kit, use the closest one. Your own PLAN: 1 line.\n" + p)
    return ("\n\n[PLAN DEL ARQUITECTO] Sigue sus SECCIONES en ese ORDEN con el componente que dice, su estilo, sus textos y el destino de cada boton. "
            "NO agregues secciones que no esten en el plan. Si un componente no existe en el kit, usa el mas parecido. Tu propio PLAN: 1 linea.\n" + p)
