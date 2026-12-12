"""Ayudas para escenas 3D con Ursina (SovNode). El modelo las importa con:
    from ursina_ayudas import textura_con_texto, carta_textura, etiqueta_sobre, panel_inferior, encuadrar_escena
Resuelven lo que mas falla al escribir 3D a ciegas: texto que no se ve, nombres encimados, botones que tapan la escena y camara mal puesta.
NOTA Ursina 8: color.rgb() usa 0-1; para 0-255 usa color.rgb32().
"""
import math
from ursina import *

_FUENTES = ("seguisym.ttf", "segoeui.ttf", "arial.ttf", "DejaVuSans.ttf", "LiberationSans-Regular.ttf")


def _fuente(px):
    from PIL import ImageFont
    for f in _FUENTES:
        try:
            return ImageFont.truetype(f, px)
        except Exception:
            continue
    try:
        return ImageFont.load_default(px)
    except Exception:
        return ImageFont.load_default()


def textura_con_texto(texto, fondo=(255, 255, 255), color_texto=(20, 20, 20), tam=(256, 256), borde=(40, 40, 40), px=None):
    """Textura (Texture) con texto centrado, dibujada con PIL. Colores 0-255. Sin simbolos Unicode raros: la fuente por defecto de Ursina no los tiene."""
    from PIL import Image, ImageDraw
    img = Image.new("RGB", tam, fondo)
    d = ImageDraw.Draw(img)
    if borde:
        d.rectangle([0, 0, tam[0] - 1, tam[1] - 1], outline=borde, width=max(2, tam[0] // 40))
    px = px or max(12, tam[1] // 3)
    f = _fuente(px)
    caja = d.textbbox((0, 0), str(texto), font=f)
    d.text(((tam[0] - (caja[2] - caja[0])) / 2 - caja[0], (tam[1] - (caja[3] - caja[1])) / 2 - caja[1]), str(texto), fill=color_texto, font=f)
    return Texture(img)


def _palo(d, palo, cx, cy, r, color):
    """Dibuja un palo con formas (no depende de ninguna fuente). palo: 'S' picas, 'H' corazones, 'D' rombos, 'C' treboles."""
    palo = str(palo).upper()[:1]
    if palo == "D":
        d.polygon([(cx, cy - r), (cx + r * 0.7, cy), (cx, cy + r), (cx - r * 0.7, cy)], fill=color)
    elif palo == "H":
        d.ellipse([cx - r, cy - r * 0.8, cx, cy + r * 0.2], fill=color)
        d.ellipse([cx, cy - r * 0.8, cx + r, cy + r * 0.2], fill=color)
        d.polygon([(cx - r, cy - r * 0.2), (cx + r, cy - r * 0.2), (cx, cy + r)], fill=color)
    elif palo == "S":
        d.ellipse([cx - r, cy - r * 0.2, cx, cy + r * 0.8], fill=color)
        d.ellipse([cx, cy - r * 0.2, cx + r, cy + r * 0.8], fill=color)
        d.polygon([(cx - r, cy + r * 0.2), (cx + r, cy + r * 0.2), (cx, cy - r)], fill=color)
        d.polygon([(cx - r * 0.25, cy + r * 0.6), (cx + r * 0.25, cy + r * 0.6), (cx + r * 0.45, cy + r), (cx - r * 0.45, cy + r)], fill=color)
    else:
        for dx, dy in ((0, -0.55), (-0.55, 0.2), (0.55, 0.2)):
            d.ellipse([cx + dx * r - r * 0.5, cy + dy * r - r * 0.5, cx + dx * r + r * 0.5, cy + dy * r + r * 0.5], fill=color)
        d.polygon([(cx - r * 0.2, cy), (cx + r * 0.2, cy), (cx + r * 0.45, cy + r), (cx - r * 0.45, cy + r)], fill=color)


def carta_textura(valor, palo, tam=(256, 356)):
    """Textura de una carta de baraja: valor ('A','K','10'...) y palo ('S','H','D','C'). Rojas para H y D. Devuelve Texture para un quad."""
    from PIL import Image, ImageDraw
    rojo = str(palo).upper()[:1] in ("H", "D")
    col = (200, 30, 30) if rojo else (20, 20, 20)
    img = Image.new("RGB", tam, (250, 250, 245))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, tam[0] - 1, tam[1] - 1], outline=(40, 40, 40), width=6)
    f = _fuente(tam[1] // 5)
    d.text((18, 10), str(valor), fill=col, font=f)
    _palo(d, palo, 36, tam[1] // 5 + 40, tam[0] // 12, col)
    _palo(d, palo, tam[0] // 2, tam[1] // 2, tam[0] // 4, col)
    return Texture(img)


_ETIQUETAS = []   # (posicion base, Text) de las etiquetas ya creadas, para separar las que quedan juntas


class _EtiquetaFlotante(Text):
    """Texto que mira a la camara y mantiene un tamano parecido en pantalla sin importar la distancia (limitado, para que no se vea enorme de cerca)."""
    def update(self):
        try:
            d = (self.world_position - camera.world_position).length()
            self.scale = max(self._esc_min, min(self._esc_max, self._esc_base * d / 20.0))
        except Exception:
            pass


def etiqueta_sobre(entidad, texto, altura=1.0, color=color.white, escala=14, separacion=0.0, fijo_en_pantalla=True):
    """Texto flotante que mira a la camara (billboard) sobre una entidad. Si ya hay otra etiqueta cerca la sube sola para que no se encimen
    (`separacion` suma altura extra a mano). Con fijo_en_pantalla=True el tamano se ajusta a la distancia (escala = tamano a 20 unidades)."""
    base = Vec3(entidad.world_position.x, entidad.world_position.y + altura + separacion, entidad.world_position.z)
    for _ in range(6):
        choca = any(abs(base.x - o.x) < 2.6 and abs(base.z - o.z) < 2.6 and abs(base.y - o.y) < 0.7 for o, _t in _ETIQUETAS)
        if not choca:
            break
        base = Vec3(base.x, base.y + 0.7, base.z)
    t = _EtiquetaFlotante(text=str(texto), parent=scene, billboard=True, origin=(0, 0), color=color, scale=escala)
    t._esc_base, t._esc_min, t._esc_max = escala, escala * 0.3, escala * 1.3
    if not fijo_en_pantalla:
        t._esc_min = t._esc_max = escala
    t.world_position = base
    _ETIQUETAS.append((base, t))
    return t


class _PanelBotones(Entity):
    """Contenedor de la barra de botones. Se comporta como UNA entidad: destroy(panel) quita fondo y botones. Tambien se puede desempaquetar:
    `panel, botones = panel_inferior(...)` (iterar da (panel, lista_de_botones))."""
    def __iter__(self):
        return iter((self, self.botones))

    def __getitem__(self, i):
        return (self, self.botones)[i]


def panel_inferior(botones, alto=0.14, color_panel=color.rgba(0, 0, 0, 0.6), ancho=0.9):
    """Barra de botones pegada abajo (camera.ui), sin tapar el centro. botones = [(texto, funcion, color), ...].
    Devuelve el panel (una Entity): `panel.botones` es la lista de Button. Para cambiar los botones: destroy(panel) y vuelve a llamar la funcion.
    (No es una lista: no hagas destroy() de cada elemento, basta destroy(panel).)"""
    y0 = -0.5 + alto / 2 + 0.02
    panel = _PanelBotones(parent=camera.ui)
    panel.botones = []
    Entity(parent=panel, model="quad", color=color_panel, scale=(ancho, alto), y=y0)
    n = max(1, len(botones))
    for i, (texto, fn, col) in enumerate(botones):
        b = Button(text=str(texto), color=col, parent=panel, scale=(ancho / n * 0.85, alto * 0.65))
        b.x = -ancho / 2 + ancho / n * (i + 0.5)
        b.y = y0
        b.on_click = fn
        b.z = -1
        panel.botones.append(b)
    return panel


def encuadrar_escena(objetos, angulo=35, margen=1.25):
    """Pone la camara para que TODOS los objetos queden dentro de la imagen: calcula una caja que los contiene y aleja la camara lo necesario.
    angulo = inclinacion hacia abajo en grados. Llamala DESPUES de crear los objetos y sin EditorCamera activo."""
    pts = []
    for e in objetos:
        s = e.world_scale
        p = e.world_position
        for sx in (-.5, .5):
            for sy in (-.5, .5):
                for sz in (-.5, .5):
                    pts.append(Vec3(p.x + sx * s.x, p.y + sy * s.y, p.z + sz * s.z))
    if not pts:
        return
    cx = sum(p.x for p in pts) / len(pts)
    cy = sum(p.y for p in pts) / len(pts)
    cz = sum(p.z for p in pts) / len(pts)
    centro = Vec3(cx, cy, cz)
    radio = max((p - centro).length() for p in pts)
    fov_v = math.radians(camera.fov if camera.fov else 40)
    fov_h = 2 * math.atan(math.tan(fov_v / 2) * (window.aspect_ratio or 1.78))
    dist = radio * margen / math.sin(min(fov_v, fov_h) / 2)
    a = math.radians(angulo)
    camera.position = centro + Vec3(0, math.sin(a), -math.cos(a)) * dist
    camera.look_at(centro)
    return centro, dist
