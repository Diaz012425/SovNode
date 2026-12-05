# -*- coding: utf-8 -*-
"""sprites.py -- Prepara hojas de sprites para juegos (3-dic-2026): quita el fondo de color liso (blanco normalmente), separa cada dibujo
(sprite) por los huecos vacios entre ellos, recorta los bordes sobrantes y guarda cada uno como PNG transparente, mas un manifest.json
(fila, columna, tamano) y una hoja de contacto numerada para revisar el corte de un vistazo.

Uso:  python sprites.py hoja.png [carpeta_salida] [--tol 40] [--hueco 3] [--fondo borde|todo] [--minimo 6]
  --tol     que tan parecido al color de fondo cuenta como fondo (0-255; sube si quedan restos blancos, baja si se come partes claras del dibujo)
  --hueco   cuantos pixeles vacios seguidos separan dos sprites (sube si un dibujo se corta en pedazos; baja si dos sprites quedan pegados)
  --fondo   borde = solo el fondo conectado con el borde de la imagen (conserva blancos DENTRO del dibujo, como ojos); todo = todo lo parecido al fondo
  --halo    pixeles del contorno que se comen para quitar el anillo claro de los bordes suavizados (0 = ninguno)
  --minimo  descarta manchas mas chicas que NxN pixeles (polvo)
Limites honestos: si los sprites se TOCAN o se solapan no se pueden separar solos; los bordes suavizados pueden dejar un halo claro;
un fondo con degradado o ruido (foto, JPG) no se quita bien. Pensado para PNG con fondo liso."""
import os, sys, json
from typing import Dict, List, Optional, Tuple
from PIL import Image, ImageDraw, ImageFont, ImageChops, ImageFilter

_MARCA = (1, 2, 3, 255)


def _color_fondo(im: Image.Image) -> Tuple[int, int, int]:
    """El color mas repetido entre las 4 esquinas (blanco casi siempre)."""
    w, h = im.size
    pts = [im.getpixel(p)[:3] for p in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1))]
    return max(set(pts), key=pts.count)


def quitar_fondo(img: Image.Image, tol: int = 40, modo: str = "borde", halo: int = 1) -> Tuple[Image.Image, str]:
    """Devuelve (imagen RGBA con fondo transparente, nota). Si ya trae transparencia real, no toca nada."""
    im = img.convert("RGBA")
    a = im.getchannel("A")
    if a.getextrema()[0] < 250:
        return im, "ya tenia transparencia: no se quito fondo"
    fondo = _color_fondo(im)
    rgb = im.convert("RGB")
    if modo == "todo":
        sol = Image.new("RGB", rgb.size, fondo)
        d = ImageChops.difference(rgb, sol).convert("L")
        # distancia maxima entre canales <= tol -> fondo
        mx = ImageChops.lighter(ImageChops.lighter(ImageChops.difference(rgb.getchannel(0), sol.getchannel(0)),
                                                   ImageChops.difference(rgb.getchannel(1), sol.getchannel(1))),
                                ImageChops.difference(rgb.getchannel(2), sol.getchannel(2)))
        es_fondo = mx.point(lambda v: 255 if v <= tol else 0)
    else:
        w, h = rgb.size
        tmp = rgb.copy()
        for p in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1), (w // 2, 0), (w // 2, h - 1), (0, h // 2), (w - 1, h // 2)):
            px = tmp.getpixel(p)
            if px == _MARCA[:3]:
                continue
            if max(abs(px[i] - fondo[i]) for i in range(3)) <= tol:
                ImageDraw.floodfill(tmp, p, _MARCA[:3], thresh=tol)
        es_fondo = Image.eval(ImageChops.difference(tmp, Image.new("RGB", tmp.size, _MARCA[:3])).convert("L"), lambda v: 255 if v == 0 else 0)
    alfa = ImageChops.subtract(Image.new("L", im.size, 255), es_fondo)
    out = im.copy()
    out.putalpha(alfa)
    return out, "fondo %s quitado (modo %s, tol %d)" % ("#%02x%02x%02x" % fondo, modo, tol)


def _tramos(proy: List[int], hueco: int) -> List[Tuple[int, int]]:
    """Tramos [ini, fin) con contenido; dos tramos separados por menos de `hueco` pixeles vacios se unen."""
    tr, ini, vacios = [], None, 0
    for i, v in enumerate(proy):
        if v:
            if ini is None:
                ini = i
            vacios = 0
            fin = i + 1
        elif ini is not None:
            vacios += 1
            if vacios >= hueco:
                tr.append((ini, fin))
                ini = None
    if ini is not None:
        tr.append((ini, fin))
    return tr


def separar(rgba: Image.Image, hueco: int = 3, minimo: int = 6, partir: bool = True) -> List[Dict]:
    """Corte XY: primero en filas (huecos horizontales vacios), luego cada fila en columnas. Devuelve cajas con fila/columna (desde 1)."""
    mask = rgba.getchannel("A").point(lambda v: 255 if v > 10 else 0)
    px, py = mask.getprojection()
    cajas = []
    for fi, (y0, y1) in enumerate(_tramos(list(py), hueco), 1):
        fila = mask.crop((0, y0, mask.width, y1))
        fx, _fy = fila.getprojection()
        ci = 0
        for (x0, x1) in _tramos(list(fx), hueco):
            bb = mask.crop((x0, y0, x1, y1)).getbbox()
            if not bb:
                continue
            bx0, by0, bx1, by1 = x0 + bb[0], y0 + bb[1], x0 + bb[2], y0 + bb[3]
            if (bx1 - bx0) < minimo and (by1 - by0) < minimo:
                continue   # polvo
            ci += 1
            cajas.append({"fila": fi, "col": ci, "caja": (bx0, by0, bx1, by1)})
    return _partir_anchos(mask, cajas) if partir else cajas


def _partir_anchos(mask: Image.Image, cajas: List[Dict], factor: float = 1.6) -> List[Dict]:
    """Sprites que se TOCAN quedan como una sola mancha ancha. Si una mancha mide mas de `factor` veces el ancho tipico (la mediana), se corta
    en k partes por las columnas con menos pixeles (el "valle" entre dos dibujos) cerca de donde deberian estar los cortes. Es una aproximacion:
    si el valle no es claro, el corte puede quedar un poco movido; por eso esas piezas se marcan con "partido": true y se revisan en _contacto.png."""
    if len(cajas) < 3:
        return cajas
    ancho = sorted(c["caja"][2] - c["caja"][0] for c in cajas)
    med = ancho[len(ancho) // 2]
    out: List[Dict] = []
    for c in cajas:
        x0, y0, x1, y1 = c["caja"]
        w = x1 - x0
        if w <= factor * med:
            out.append(c)
            continue
        k = max(2, int(round(w / float(med))))
        dens = list(mask.crop((x0, y0, x1, y1)).resize((w, 1), Image.BOX).tobytes())   # 0-255: cuanto del alto esta ocupado en cada columna
        cortes = [0]
        paso = w / float(k)
        for i in range(1, k):
            esp = int(round(i * paso))
            ven = int(paso * 0.3)
            lo, hi = max(cortes[-1] + 3, esp - ven), min(w - 3, esp + ven)
            if hi <= lo:
                cortes.append(esp)
                continue
            cortes.append(min(range(lo, hi + 1), key=lambda j: (dens[j], abs(j - esp))))
        cortes.append(w)
        for a, b in zip(cortes[:-1], cortes[1:]):
            bb = mask.crop((x0 + a, y0, x0 + b, y1)).getbbox()
            if bb:
                out.append({"fila": c["fila"], "col": 0, "caja": (x0 + a + bb[0], y0 + bb[1], x0 + a + bb[2], y0 + bb[3]), "partido": True})
    # volver a numerar las columnas de cada fila
    por_fila: Dict[int, List[Dict]] = {}
    for c in out:
        por_fila.setdefault(c["fila"], []).append(c)
    res: List[Dict] = []
    for f in sorted(por_fila):
        for n, c in enumerate(sorted(por_fila[f], key=lambda c: c["caja"][0]), 1):
            c["col"] = n
            res.append(c)
    return res


def _comer_halo(s: Image.Image, halo: int) -> Image.Image:
    """Los bordes suavizados dejan un anillo claro: se come `halo` pixel(es) del contorno de ESTE sprite (despues de separar, para no abrir huecos entre piezas)."""
    if halo <= 0:
        return s
    m = halo + 1
    lienzo = Image.new("RGBA", (s.width + 2 * m, s.height + 2 * m), (0, 0, 0, 0))
    lienzo.paste(s, (m, m))
    al = lienzo.getchannel("A").filter(ImageFilter.MinFilter(2 * halo + 1))
    lienzo.putalpha(al)
    bb = lienzo.getbbox()
    return lienzo.crop(bb) if bb else s


def _hoja_contacto(piezas: List[Tuple[str, Image.Image, int]], ruta: str) -> None:
    """Hoja para revisar el corte: UNA fila por cada fila de la hoja original, cada recorte con su numero (sprite_07 -> "7")."""
    if not piezas:
        return
    celda = max(max(p.width, p.height) for _n, p, _f in piezas) + 14
    filas: Dict[int, List[Tuple[str, Image.Image]]] = {}
    for n, p, f in piezas:
        filas.setdefault(f, []).append((n, p))
    cols = max(len(v) for v in filas.values())
    alto_fila = celda + 14
    hoja = Image.new("RGB", (cols * celda + 30, len(filas) * alto_fila), (60, 64, 72))
    d = ImageDraw.Draw(hoja)
    f_ = ImageFont.load_default()
    for r, fk in enumerate(sorted(filas)):
        y = r * alto_fila
        d.text((4, y + alto_fila // 2 - 6), "F%d" % fk, fill=(255, 220, 120), font=f_)
        for c, (n, p) in enumerate(filas[fk]):
            x = 30 + c * celda
            for ty in range(0, celda, 8):   # tablero de ajedrez detras: se ve la transparencia
                for tx in range(0, celda, 8):
                    col = (90, 94, 102) if ((tx // 8 + ty // 8) % 2) else (74, 78, 86)
                    d.rectangle([x + tx, y + 14 + ty, x + min(tx + 7, celda - 1), y + 14 + min(ty + 7, celda - 1)], fill=col)
            hoja.paste(p, (x + (celda - p.width) // 2, y + 14 + (celda - p.height) // 2), p)
            d.text((x + 3, y + 1), n.rsplit("_", 1)[-1].lstrip("0") or "0", fill=(255, 255, 255), font=f_)
    hoja.save(ruta)


def _pie_x(s: Image.Image) -> int:
    """Centro horizontal de los PIES (pixeles opacos del 20% de abajo): el punto que se apoya en el suelo. Sirve para alinear los cuadros
    de una animacion y que el personaje no 'tiemble' aunque cada recorte tenga otro ancho (brazos estirados, patadas)."""
    try:
        a = s.getchannel("A")
        y0 = int(s.height * 0.8)
        banda = a.crop((0, y0, s.width, s.height)).point(lambda v: 255 if v > 40 else 0)
        col = list(banda.resize((s.width, 1), Image.BOX).tobytes())
        tot = sum(col)
        return int(round(sum(i * v for i, v in enumerate(col)) / tot)) if tot else s.width // 2
    except Exception:
        return s.width // 2


def procesar(ruta: str, salida: Optional[str] = None, tol: int = 40, hueco: int = 3, modo: str = "borde", minimo: int = 6, prefijo: str = "sprite", halo: int = 1) -> Dict:
    img = Image.open(ruta)
    rgba, nota = quitar_fondo(img, tol, modo, halo)
    cajas = separar(rgba, hueco, minimo)
    salida = salida or os.path.join(os.path.dirname(os.path.abspath(ruta)), "imagenes")
    os.makedirs(salida, exist_ok=True)
    piezas, items = [], []
    for n, c in enumerate(cajas, 1):
        s = _comer_halo(rgba.crop(c["caja"]), halo)
        nombre = "%s_%02d" % (prefijo, n)
        s.save(os.path.join(salida, nombre + ".png"))
        piezas.append((nombre, s, c["fila"]))
        items.append({"archivo": nombre + ".png", "fila": c["fila"], "col": c["col"], "ancho": s.width, "alto": s.height, "pie_x": _pie_x(s),
                      "origen_xy": list(c["caja"][:2]), **({"partido": True} if c.get("partido") else {})})
    _hoja_contacto(piezas, os.path.join(salida, "_contacto.png"))
    man = {"origen": os.path.basename(ruta), "tamano_origen": list(img.size), "nota": nota, "sprites": items,
           "filas": max([i["fila"] for i in items] or [0]), "parametros": {"tol": tol, "hueco": hueco, "fondo": modo, "minimo": minimo, "halo": halo}}
    with open(os.path.join(salida, "manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(man, fh, ensure_ascii=False, indent=1)
    return man


def resumen_para_modelo(man: Dict, carpeta_rel: str = "imagenes") -> str:
    """Texto corto para ponerle al modelo en el pedido: que archivos hay, su tamano y como estan ordenados (cada fila suele ser una animacion)."""
    filas: Dict[int, List[Dict]] = {}
    for s in man["sprites"]:
        filas.setdefault(s["fila"], []).append(s)
    lin = ["SPRITES DEL USUARIO (ya recortados, PNG con fondo transparente, en la carpeta %s/; usalos con estas rutas exactas, NO dibujes figuras en su lugar):" % carpeta_rel]
    for f in sorted(filas):
        it = sorted(filas[f], key=lambda s: s["col"])
        lin.append("- fila %d (%d imagen(es); si son del mismo tamano suelen ser cuadros de UNA animacion en orden): %s" % (
            f, len(it), ", ".join("%s/%s (%dx%d)" % (carpeta_rel, s["archivo"], s["ancho"], s["alto"]) for s in it)))
    lin.append("No sabes que dibuja cada una: si el pedido no lo aclara, asigna por el orden y el tamano, y dilo en el resumen.")
    return "\n".join(lin)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="Separa y recorta sprites de una hoja con fondo liso.")
    ap.add_argument("hoja"); ap.add_argument("salida", nargs="?", default=None)
    ap.add_argument("--tol", type=int, default=40); ap.add_argument("--hueco", type=int, default=3)
    ap.add_argument("--fondo", choices=("borde", "todo"), default="borde"); ap.add_argument("--minimo", type=int, default=6); ap.add_argument("--halo", type=int, default=1)
    g = ap.parse_args()
    m = procesar(g.hoja, g.salida, g.tol, g.hueco, g.fondo, g.minimo, halo=g.halo)
    print(m["nota"]); print("Sprites:", len(m["sprites"]), "en", m["filas"], "fila(s)")
    print("Revisa _contacto.png en la carpeta de salida: cada numero es un recorte.")
