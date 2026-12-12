# -*- coding: utf-8 -*-
"""arte_panel.py -- Seccion "Arte" de SovNode (v2, 4-dic-2026): una PAGINA dentro de la ventana principal (no una ventana aparte),
como "Artefactos" en Claude: titulo, pestañas por tipo, "Crea algo nuevo" y una cuadricula de tarjetas con miniatura.

Las miniaturas se dibujan aqui mismo, sin navegador: una pagina muestra su titulo y su texto como una hoja; un juego o script, sus
primeras lineas de codigo; una imagen, la imagen. Solo dibuja: los datos vienen de core/arte_galeria.py.
Señales: `abrir(ruta)` (la ventana principal usa su vista previa de siempre) y `crear(texto)` (empieza un chat con ese pedido)."""
from __future__ import annotations

import html
import os
import re
import subprocess
import sys
import time
from typing import Dict, List, Optional, Tuple

from PyQt6.QtCore import QRectF, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QFontMetrics, QIcon, QPainter, QPainterPath, QPen, QPixmap
from PyQt6.QtWidgets import (QFrame, QGridLayout, QHBoxLayout, QInputDialog, QLabel, QLineEdit, QMenu, QMessageBox,
                             QPushButton, QScrollArea, QVBoxLayout, QWidget)

import arte_galeria as G

try:
    import ajustes_ui as AJ
except Exception:
    AJ = None

# color propio de cada tipo: el mosaico de "Crea algo nuevo" y el fondo de la miniatura usan el mismo, asi se reconocen
TIPOS = {
    "pagina": {"es": "Página", "en": "Page", "plural": ("Páginas", "Pages"), "color": "#3B6FE0", "icono": "globe",
               "pedido": ("Crea una página web de ", "Make a web page for ")},
    "juego": {"es": "Juego", "en": "Game", "plural": ("Juegos", "Games"), "color": "#2FA36B", "icono": "pieza",
              "pedido": ("Hazme un juego de ", "Make me a game about ")},
    "script": {"es": "Script", "en": "Script", "plural": ("Scripts", "Scripts"), "color": "#D07A2C", "icono": "terminal",
               "pedido": ("Escribe un script en Python que ", "Write a Python script that ")},
    "imagen": {"es": "Imagen", "en": "Image", "plural": ("Imágenes", "Images"), "color": "#9257D9", "icono": "imagen",
               "pedido": ("Recorta los sprites de esta imagen y ", "Cut the sprites from this image and ")},
}
_MESES = ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sept", "oct", "nov", "dic")
_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def _c(t: Optional[dict], k: str, d: str) -> str:
    try:
        return str((t or {}).get(k) or d)
    except Exception:
        return d


def _mezcla(a: str, b: str, f: float) -> QColor:
    ca, cb = QColor(a), QColor(b)
    return QColor(int(ca.red() * (1 - f) + cb.red() * f), int(ca.green() * (1 - f) + cb.green() * f), int(ca.blue() * (1 - f) + cb.blue() * f))


def _fecha(ts: float, en: bool) -> str:
    try:
        t = time.localtime(ts)
        return ("%s %d" % (_MONTHS[t.tm_mon - 1], t.tm_mday)) if en else ("%d %s" % (t.tm_mday, _MESES[t.tm_mon - 1]))
    except Exception:
        return ""


def _lupa(color: str) -> QIcon:
    pm = QPixmap(32, 32)
    pm.setDevicePixelRatio(2.0)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    pen = QPen(QColor(color), 1.6)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    p.setPen(pen)
    p.drawEllipse(QRectF(2.5, 2.5, 8.5, 8.5))
    p.drawLine(10, 10, 14, 14)
    p.end()
    return QIcon(pm)


# ------------------------------------------------------------------------------------------ miniaturas
def _texto_html(ruta: str) -> Tuple[str, List[str]]:
    try:
        t = open(ruta, encoding="utf-8", errors="ignore").read(60000)
    except OSError:
        return "", []
    m = re.search(r"<title[^>]*>(.*?)</title>", t, re.I | re.S)
    titulo = html.unescape(re.sub(r"\s+", " ", m.group(1))).strip() if m else ""
    cuerpo = re.sub(r"(?is)<(script|style|head|svg)[^>]*>.*?</\1>", " ", t)
    partes = [html.unescape(re.sub(r"\s+", " ", x)).strip() for x in re.split(r"<[^>]+>", cuerpo)]
    partes = [x for x in partes if len(x) > 2]
    if not titulo and partes:
        titulo = partes.pop(0)
    return titulo[:70], partes[:14]


def _lineas_codigo(ruta: str) -> List[str]:
    try:
        with open(ruta, encoding="utf-8", errors="ignore") as f:
            ls = [l.rstrip("\n").replace("\t", "    ") for l, _ in zip(f, range(40))]
    except OSError:
        return []
    return [l for l in ls if l.strip()][:16]


def miniatura(ficha: Dict, base: str, w: int, h: int, tema: dict) -> QPixmap:
    """Dibuja la miniatura de una pieza: una hoja que asoma desde abajo, sobre el color de su tipo."""
    tipo = ficha.get("tipo") if ficha.get("tipo") in TIPOS else "script"
    col = TIPOS[tipo]["color"]
    card = _c(tema, "card", "#1F1F1F")
    pm = QPixmap(w * 2, h * 2)
    pm.setDevicePixelRatio(2.0)
    pm.fill(_mezcla(card, col, 0.22))
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    ruta = G.ruta_principal(ficha, base)
    if tipo == "imagen":
        img = QPixmap(ruta)
        if not img.isNull():
            chica = max(img.width(), img.height()) < 200   # pixel art: se agranda sin suavizar
            esc = img.scaled(int(w * 1.6), int(h * 1.6), Qt.AspectRatioMode.KeepAspectRatio,
                             Qt.TransformationMode.FastTransformation if chica else Qt.TransformationMode.SmoothTransformation)
            r = QRectF((w - esc.width() / 2) / 2, (h - esc.height() / 2) / 2, esc.width() / 2, esc.height() / 2)
            p.drawPixmap(r, esc, QRectF(0, 0, esc.width(), esc.height()))
        p.end()
        return pm
    hoja = QColor("#16181C") if tipo == "pagina" else _mezcla("#121212", col, 0.08)
    x0, y0, hw = w * 0.13, h * 0.20, w * 0.74
    p.setPen(QPen(QColor(255, 255, 255, 34), 1))
    p.setBrush(_mezcla("#202226", col, 0.12))
    p.drawRoundedRect(QRectF(x0 + 8, y0 - 7, hw - 16, h), 5, 5)
    p.setBrush(hoja)
    p.drawRoundedRect(QRectF(x0, y0, hw, h), 6, 6)
    p.setClipRect(QRectF(x0 + 1, y0 + 1, hw - 2, h - y0 - 1))
    tx, ty, tw = x0 + 12, y0 + 14, hw - 24
    if tipo == "pagina":
        titulo, texto = _texto_html(ruta)
        titulo = titulo or ficha.get("titulo", "")
        f = QFont("Georgia")
        f.setPixelSize(13)
        p.setFont(f)
        p.setPen(QColor("#ECECEC"))
        r = QFontMetrics(f).boundingRect(0, 0, int(tw), 200, int(Qt.TextFlag.TextWordWrap), titulo)
        p.drawText(QRectF(tx, ty, tw, r.height() + 2), int(Qt.TextFlag.TextWordWrap), titulo)
        y = ty + min(r.height(), 34) + 10
        f2 = QFont()
        f2.setPixelSize(6)
        p.setFont(f2)
        p.setPen(QColor(220, 220, 220, 150))
        fm2 = QFontMetrics(f2)
        for linea in texto:
            if y > h:
                break
            r2 = fm2.boundingRect(0, 0, int(tw), 60, int(Qt.TextFlag.TextWordWrap), linea)
            p.drawText(QRectF(tx, y, tw, r2.height() + 1), int(Qt.TextFlag.TextWordWrap), linea)
            y += min(r2.height(), 24) + 4
    else:
        f = QFont("Consolas")
        f.setStyleHint(QFont.StyleHint.Monospace)
        f.setPixelSize(7)
        p.setFont(f)
        y = ty - 2
        for linea in _lineas_codigo(ruta):
            if y > h:
                break
            s = linea.strip()
            p.setPen(QColor(col) if re.match(r"(def|class|import|from|function|const|let)\b", s) else
                     QColor(140, 140, 140) if s.startswith(("#", "//")) else QColor(225, 225, 225, 190))
            p.drawText(QRectF(tx, y, tw * 1.5, 10), int(Qt.AlignmentFlag.AlignLeft), linea[:70])
            y += 9.5
    p.end()
    return pm


# ------------------------------------------------------------------------------------------ piezas de la pagina
class _Mosaico(QPushButton):
    """'Crea algo nuevo': cuadro del color del tipo con su icono, y el nombre debajo."""

    def __init__(self, tipo: str, en: bool, tema: dict):
        super().__init__()
        d = TIPOS[tipo]
        self.setObjectName("arteMosaico")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedSize(96, 92)
        col, card = d["color"], _c(tema, "card", "#1F1F1F")
        self._f, self._fh = _mezcla(card, col, 0.38).name(), _mezcla(card, col, 0.55).name()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        self._cuadro = QLabel()
        self._cuadro.setObjectName("arteCuadro")
        self._cuadro.setFixedSize(96, 66)
        self._cuadro.setAlignment(Qt.AlignmentFlag.AlignCenter)
        if AJ is not None:
            self._cuadro.setPixmap(AJ.icono(d["icono"], _mezcla(col, "#FFFFFF", 0.45).name(), 28).pixmap(28, 28))
        self._pintar(False)
        lay.addWidget(self._cuadro)
        n = QLabel(d["en"] if en else d["es"])
        n.setObjectName("arteMosaicoNombre")
        lay.addWidget(n)

    def _pintar(self, encima: bool) -> None:
        self._cuadro.setStyleSheet("QLabel#arteCuadro { background: %s; border-radius: 10px; }" % (self._fh if encima else self._f))

    def enterEvent(self, ev):
        self._pintar(True)
        super().enterEvent(ev)

    def leaveEvent(self, ev):
        self._pintar(False)
        super().leaveEvent(ev)


class _Tarjeta(QFrame):
    """Una pieza: miniatura arriba, titulo y 'Tipo · fecha' abajo. Clic = abrir; clic derecho = mas opciones."""
    clic = pyqtSignal()
    menu = pyqtSignal(object)
    W, H = 236, 118

    def __init__(self, ficha: Dict, base: str, en: bool, tema: dict):
        super().__init__()
        self.ficha = ficha
        self.setObjectName("arteTarjeta")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedWidth(self.W)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(1, 1, 1, 0)
        lay.setSpacing(0)
        mini = QLabel()
        mini.setFixedSize(self.W - 2, self.H)
        try:
            pm = miniatura(ficha, base, self.W - 2, self.H, tema)
            r = QPixmap(pm.size())
            r.setDevicePixelRatio(2.0)
            r.fill(Qt.GlobalColor.transparent)
            pp = QPainter(r)
            pp.setRenderHint(QPainter.RenderHint.Antialiasing)
            path = QPainterPath()
            path.addRoundedRect(QRectF(0, 0, self.W - 2, self.H + 14), 11, 11)   # solo las esquinas de arriba quedan redondas
            pp.setClipPath(path)
            pp.drawPixmap(0, 0, pm)
            pp.end()
            mini.setPixmap(r)
        except Exception:
            pass
        lay.addWidget(mini)
        pie = QWidget()
        pie.setObjectName("artePie")
        pl = QVBoxLayout(pie)
        pl.setContentsMargins(12, 9, 12, 10)
        pl.setSpacing(2)
        t = QLabel()
        t.setObjectName("arteTitulo")
        t.setText(t.fontMetrics().elidedText(ficha.get("titulo", ""), Qt.TextElideMode.ElideRight, self.W - 34))
        t.setToolTip(ficha.get("titulo", ""))
        pl.addWidget(t)
        tipo = TIPOS.get(ficha.get("tipo"), TIPOS["script"])
        v = int(ficha.get("version", 1))
        m = QLabel("%s · %s%s" % (tipo["en"] if en else tipo["es"], _fecha(ficha.get("actualizado", 0), en), ("  ·  v%d" % v) if v > 1 else ""))
        m.setObjectName("arteMeta")
        pl.addWidget(m)
        lay.addWidget(pie)

    def mouseReleaseEvent(self, ev):
        if ev.button() == Qt.MouseButton.LeftButton and self.rect().contains(ev.position().toPoint()):
            self.clic.emit()
        super().mouseReleaseEvent(ev)

    def contextMenuEvent(self, ev):
        self.menu.emit(ev.globalPos())


def _qss(t: dict) -> str:
    bg, card, border = _c(t, "bg", "#171717"), _c(t, "card", "#1F1F1F"), _c(t, "border", "#2A2A2A")
    acc, fg, sec, inp = _c(t, "accent", "#2EC5E0"), _c(t, "text", "#E8E8E8"), _c(t, "secondary", "#8E8E8E"), _c(t, "input", "#212121")
    d = "QWidget#artePagina"
    return (
        f"{d} {{ background: {bg}; }}"
        f"{d} QLabel {{ color: {fg}; background: transparent; }}"
        f"{d} QScrollArea {{ border: none; background: {bg}; }} {d} QScrollArea > QWidget > QWidget {{ background: {bg}; }}"
        f"{d} QLabel#arteTituloPag {{ font-size: 24px; font-weight: 600; }}"
        f"{d} QLabel#arteEtiqueta {{ font-size: 12px; color: {sec}; }}"
        f"{d} QLabel#arteVacio {{ font-size: 13px; color: {sec}; }}"
        f"{d} QPushButton#artePest {{ background: transparent; border: none; border-bottom: 2px solid transparent; color: {sec}; padding: 4px 1px 6px 1px; font-size: 13px; }}"
        f"{d} QPushButton#artePest:hover {{ color: {fg}; }}"
        f"{d} QPushButton#artePest:checked {{ color: {fg}; border-bottom: 2px solid {fg}; }}"
        f"{d} QPushButton#arteIcono {{ background: transparent; border: none; border-radius: 6px; padding: 5px; }}"
        f"{d} QPushButton#arteIcono:hover {{ background: {inp}; }}"
        f"{d} QLineEdit {{ background: {inp}; color: {fg}; border: 1px solid {border}; border-radius: 8px; padding: 5px 9px; }}"
        f"{d} QLineEdit:focus {{ border-color: {acc}; }}"
        f"{d} QPushButton#arteMosaico {{ background: transparent; border: none; }}"
        f"{d} QLabel#arteMosaicoNombre {{ font-size: 12px; color: {fg}; }}"
        f"{d} QFrame#arteTarjeta {{ background: {card}; border: 1px solid {border}; border-radius: 12px; }}"
        f"{d} QFrame#arteTarjeta:hover {{ border-color: {sec}; }}"
        f"{d} QWidget#artePie {{ background: transparent; }}"
        f"{d} QLabel#arteTitulo {{ font-size: 13px; font-weight: 500; }}"
        f"{d} QLabel#arteMeta {{ font-size: 11px; color: {sec}; }}"
        f"QMenu {{ background: {card}; color: {fg}; border: 1px solid {border}; border-radius: 10px; padding: 6px; }}"
        f"QMenu::item {{ padding: 6px 16px; border-radius: 6px; }} QMenu::item:selected {{ background: {inp}; }}"
    )


class ArtePagina(QWidget):
    abrir = pyqtSignal(str)
    crear = pyqtSignal(str)

    def __init__(self, lang: str = "Español", tema: Optional[dict] = None, parent=None, base: Optional[str] = None):
        super().__init__(parent)
        self.en = lang == "English"
        self.tema = dict(tema or {})
        self.base = base or G.carpeta_arte()
        self._filtro, self._texto = "", ""
        self.setObjectName("artePagina")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(_qss(self.tema))
        L = self._L
        ext = QVBoxLayout(self)
        ext.setContentsMargins(0, 0, 0, 0)
        sc = QScrollArea()
        sc.setWidgetResizable(True)
        ext.addWidget(sc)
        host = QWidget()
        sc.setWidget(host)
        centro = QHBoxLayout(host)
        centro.setContentsMargins(32, 40, 32, 40)
        cuerpo = QWidget()
        cuerpo.setFixedWidth(3 * _Tarjeta.W + 2 * 18)
        centro.addStretch(1)
        centro.addWidget(cuerpo, 0)
        centro.addStretch(1)
        lay = QVBoxLayout(cuerpo)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        t = QLabel(L("Arte", "Art"))
        t.setObjectName("arteTituloPag")
        lay.addWidget(t)
        lay.addSpacing(14)
        fila = QHBoxLayout()
        fila.setSpacing(18)
        self._pest: Dict[str, QPushButton] = {}
        for clave, nombre in [("", L("Todo", "All"))] + [(k, v["plural"][1 if self.en else 0]) for k, v in TIPOS.items()]:
            b = QPushButton(nombre)
            b.setObjectName("artePest")
            b.setCheckable(True)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _=False, k=clave: self._poner_filtro(k))
            fila.addWidget(b)
            self._pest[clave] = b
        self._pest[""].setChecked(True)
        fila.addStretch(1)
        self.busca = QLineEdit()
        self.busca.setPlaceholderText(L("Buscar por nombre", "Search by name"))
        self.busca.setFixedWidth(190)
        self.busca.setVisible(False)
        self.busca.textChanged.connect(self._al_buscar)
        fila.addWidget(self.busca)
        self.b_buscar = QPushButton()
        self.b_buscar.setObjectName("arteIcono")
        self.b_buscar.setCursor(Qt.CursorShape.PointingHandCursor)
        self.b_buscar.setToolTip(L("Buscar", "Search"))
        self.b_buscar.setIcon(_lupa(_c(self.tema, "text", "#E8E8E8")))
        self.b_buscar.setIconSize(QSize(16, 16))
        self.b_buscar.clicked.connect(self._mostrar_busqueda)
        fila.addWidget(self.b_buscar)
        lay.addLayout(fila)
        lay.addSpacing(30)
        e = QLabel(L("Crea algo nuevo", "Make something new"))
        e.setObjectName("arteEtiqueta")
        lay.addWidget(e)
        lay.addSpacing(10)
        mos = QHBoxLayout()
        mos.setSpacing(10)
        for k in TIPOS:
            m = _Mosaico(k, self.en, self.tema)
            m.clicked.connect(lambda _=False, kk=k: self.crear.emit(TIPOS[kk]["pedido"][1 if self.en else 0]))
            m.setToolTip(L("Empieza un chat para crear: ", "Start a chat to make: ") + (TIPOS[k]["en"] if self.en else TIPOS[k]["es"]).lower())
            mos.addWidget(m)
        mos.addStretch(1)
        lay.addLayout(mos)
        lay.addSpacing(36)
        self.grid = QGridLayout()
        self.grid.setHorizontalSpacing(18)
        self.grid.setVerticalSpacing(18)
        self.grid.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        lay.addLayout(self.grid)
        self.vacio = QLabel()
        self.vacio.setObjectName("arteVacio")
        self.vacio.setWordWrap(True)
        lay.addWidget(self.vacio)
        lay.addStretch(1)
        self.recargar()

    def _L(self, es: str, en: str) -> str:
        return en if self.en else es

    def _mostrar_busqueda(self) -> None:
        v = not self.busca.isVisible()
        self.busca.setVisible(v)
        if v:
            self.busca.setFocus()
        else:
            self.busca.clear()

    def _poner_filtro(self, k: str) -> None:
        self._filtro = k
        for c, b in self._pest.items():
            b.setChecked(c == k)
        self.recargar()

    def _al_buscar(self, t: str) -> None:
        self._texto = t.strip().lower()
        self.recargar()

    def recargar(self) -> None:
        while self.grid.count():
            w = self.grid.takeAt(0).widget()
            if w is not None:
                w.setParent(None)
                w.deleteLater()
        todas = G.listar(self.base)
        piezas = [p for p in todas if (not self._filtro or p.get("tipo") == self._filtro)
                  and (not self._texto or self._texto in p.get("titulo", "").lower())]
        for i, p in enumerate(piezas):
            tj = _Tarjeta(p, self.base, self.en, self.tema)
            tj.clic.connect(lambda f=p: self._abrir(f))
            tj.menu.connect(lambda pos, f=p: self._menu(f, pos))
            self.grid.addWidget(tj, i // 3, i % 3)
        self.vacio.setVisible(not piezas)
        self.vacio.setText("" if piezas else (
            self._L("Nada coincide con este filtro.", "Nothing matches this filter.") if todas else
            self._L("Lo que SovNode crea aparece aquí: páginas, juegos, scripts e imágenes. Empieza con una de las opciones de arriba.",
                    "What SovNode makes shows up here: pages, games, scripts and images. Start with one of the options above.")))

    def _abrir(self, f: Dict) -> None:
        self.abrir.emit(G.ruta_principal(f, self.base))

    def _menu(self, f: Dict, pos) -> None:
        L = self._L
        m = QMenu(self)
        m.addAction(L("Abrir", "Open"), lambda: self._abrir(f))
        m.addAction(L("Mostrar en la carpeta", "Show in folder"), lambda: self._carpeta(f))
        m.addAction(L("Renombrar…", "Rename…"), lambda: self._renombrar(f))
        m.addSeparator()
        m.addAction(L("Quitar de Arte", "Remove from Art"), lambda: self._borrar(f))
        m.exec(pos)

    def _carpeta(self, f: Dict) -> None:
        d = os.path.dirname(G.ruta_principal(f, self.base))
        try:
            if sys.platform == "win32":
                os.startfile(d)  # type: ignore[attr-defined]
            elif sys.platform == "darwin":
                subprocess.Popen(["open", d])
            else:
                subprocess.Popen(["xdg-open", d])
        except Exception:
            pass

    def _renombrar(self, f: Dict) -> None:
        t, ok = QInputDialog.getText(self, self._L("Renombrar", "Rename"), self._L("Nombre:", "Name:"), text=f.get("titulo", ""))
        if ok and t.strip():
            G.renombrar(f["id"], t, self.base)
            self.recargar()

    def _borrar(self, f: Dict) -> None:
        msg = self._L("¿Quitar “%s” de Arte? Tu archivo original no se toca.", "Remove “%s” from Art? Your original file is not touched.") % f.get("titulo", "")
        if QMessageBox.question(self, self._L("Arte", "Art"), msg) == QMessageBox.StandardButton.Yes:
            G.borrar(f["id"], self.base)
            self.recargar()


ArteDialog = ArtePagina   # nombre viejo, por compatibilidad
