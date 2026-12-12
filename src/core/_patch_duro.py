p='project_lane.py'
s=open(p,encoding='utf-8').read()
nuevo = r'''
# ---- Objetos DUROS (tanque, auto, casa, robot...): se carga SOLO su juego de herramientas, no el de animales (28-nov) ----
_DURO_RE = re.compile(r"\b(tanque|tanques|tank|blindado|auto|autos|carro|carros|coche|coches|car|camion|camiones|truck|bus|autobus|moto|motocicleta|bicicleta|tren|train|locomotora|"
                      r"avion|avioneta|helicoptero|helicopter|jet|cohete|rocket|nave|barco|ship|submarino|casa|casas|house|edificio|building|castillo|castle|torre|tower|puente|bridge|"
                      r"robot|mech|maquina|machine|mesa|silla|chair|table|sofa|lampara|reloj|clock|telefono|phone|computadora|laptop|camara|camera|tractor|excavadora|grua|crane|"
                      r"cañon|canon|cannon|espada|sword|arma|gun|cofre|chest|caja|box|molino|windmill|faro|lighthouse)\b", re.IGNORECASE)
_ORGANICO_RE = re.compile(r"\b(elefante|elephant|perro|dog|gato|cat|caballo|horse|caballito|seahorse|pez|fish|tiburon|shark|ballena|whale|pulpo|octopus|medusa|jellyfish|"
                          r"animal|criatura|creature|dinosaurio|dino|dragon|serpiente|snake|pajaro|bird|rana|frog|tortuga|turtle|oso|bear|leon|lion|tigre|tiger|jirafa|giraffe|"
                          r"conejo|rabbit|vaca|cow|cerdo|pig|raton|mouse|personaje|character|humano|persona|gelatina|jelly|slime|planta|flor|flower|arbol|tree)\b", re.IGNORECASE)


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
    "- S3D.caja(ancho X, alto Y, fondo Z, {radio, bisel, material}) -> caja con bordes redondeados, centrada en su origen. Es la pieza principal: cascos, cabinas, torretas (radio grande = redondeada), paredes, bloques. Los bordes biselados son lo que da aspecto de objeto real.\n"
    "- S3D.cilindro(radio, largo, {eje:'x'|'y'|'z', radioFin, material}) -> cilindro centrado. eje 'x' = tumbado hacia adelante (canones, tubos de escape, ejes), 'y' = vertical (torres, chimeneas, escotillas), 'z' = hacia la camara (ruedas). radioFin distinto = cono truncado.\n"
    "- S3D.rueda(radio, ancho, {llanta:'#9aa0a6'}) -> rueda con neumatico, llanta y centro, gira sobre Z. S3D.oruga(largo, alto, ancho, {ruedas:6}) -> banda de oruga con dientes y ruedas (mira a +X); una a cada lado (z = +-media anchura).\n"
    "- S3D.esfera(radio,{escala:[sx,sy,sz]}), S3D.tubo(puntos3D, radio) (cables, tuberias), S3D.aleta(puntos2D) (placas planas), S3D.ojo(radio) (faros, sensores, ojos de robot), S3D.espiral para resortes.\n"
    "- S3D.pegar(padre, hijo, [x,y,z], [rx,ry,rz]) une piezas; S3D.apoyar(E.root, 0) lo deja en la mesa; E.encuadrar(E.root, 1.3) lo muestra entero.\n"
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
    "// 1) pieza principal y piezas grandes: const p = S3D.caja(...); p.position.set(x,y,z); obj.add(p); ... (en pares donde haya simetria)\n"
    "// 2) piezas mecanicas y detalles reconocibles: S3D.cilindro / S3D.rueda / S3D.oruga / S3D.ojo ...\n"
    "E.root.add(obj);\n"
    "S3D.apoyar(E.root, 0);\nE.encuadrar(E.root, 1.3);\nS3D.girar(E.root);\n"
    "E.loop((dt, t) => { <lecturas en pantalla y animaciones propias> });\n"
)

'''
marca = "\ndef recordatorio_s3d("
assert marca in s and "API_S3D_DURO" not in s
s = s.replace(marca, nuevo + marca, 1)
a = "            base = PISTA_3D_S3D + API_S3D\n"
assert a in s
s = s.replace(a, "            base = PISTA_3D_S3D + (API_S3D_DURO if es_objeto_duro(user_input) else API_S3D)\n", 1)
# recordatorio duro
a2 = "    if en:\n        return (\"\\n\\n[SovNode] S3D is NOT an external library"
assert a2 in s
s = s.replace(a2, "    if es_objeto_duro(user_input):\n        if en:\n            return (\"\\n\\n[SovNode] S3D is NOT an external library: it is local code already in your file, so 'no other libraries' does not forbid it. \"\n                    \"Use S3D.escena, S3D.caja, S3D.cilindro, S3D.rueda/oruga, S3D.girar. Do not declare S3D yourself.\")\n        return (\"\\n\\n[SovNode] S3D NO es una libreria externa: es codigo local ya incluido en tu archivo, asi que 'sin otras librerias' no la prohibe. \"\n                \"Usa S3D.escena, S3D.caja, S3D.cilindro, S3D.rueda/oruga, S3D.girar. No declares S3D tu.\")\n" + a2, 1)
open(p,'w',encoding='utf-8').write(s)
