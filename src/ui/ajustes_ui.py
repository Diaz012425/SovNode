# -*- coding: utf-8 -*-
"""ajustes_ui.py -- Ventana de Ajustes rediseñada (4-dic-2026).

Idea: cada ajuste es una FILA (nombre + una linea que explica que hace, a la izquierda; el control a la derecha), las filas de un
mismo tema van juntas en un GRUPO (un panel con separadores finos), y cada pagina abre con su titulo y una frase de para que sirve.
Los interruptores (QCheckBox) se dibujan como switches con el color de acento del tema. Todo sale de los colores del tema activo,
asi funciona con los 4 temas.

No crea controles nuevos: MUEVE los que SovNode ya construye (combo de tema, clave API, casillas...), asi su logica, sus señales y
sus show/hide siguen igual. Si un control se oculta (p.ej. el campo de modelo cuando el proveedor no lo usa), su fila se oculta sola.
"""
from __future__ import annotations

import math
import os
import tempfile
from typing import Dict, List, Optional, Sequence, Tuple

from PyQt6.QtCore import QEvent, QObject, QPointF, QRectF, QSize, Qt
from PyQt6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap
from PyQt6.QtWidgets import (QFrame, QHBoxLayout, QLabel, QLayout, QScrollArea, QSizePolicy, QVBoxLayout, QWidget)


def _c(t: Optional[dict], k: str, d: str) -> str:
    try:
        return str((t or {}).get(k) or d)
    except Exception:
        return d


# --------------------------------------------------------------------------------------------- iconos propios
def _pen(color: str, size: int) -> QPen:
    p = QPen(QColor(color))
    p.setWidthF(max(1.4, size / 12.0))
    p.setCapStyle(Qt.PenCapStyle.RoundCap)
    p.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    return p


def _pt(r: QRectF, fx: float, fy: float) -> QPointF:
    return QPointF(r.left() + r.width() * fx, r.top() + r.height() * fy)


def _paleta(p, r, color, size):
    p.setPen(_pen(color, size))
    path = QPainterPath()
    path.moveTo(_pt(r, 0.50, 0.12))
    path.cubicTo(_pt(r, 0.06, 0.12), _pt(r, 0.04, 0.80), _pt(r, 0.44, 0.88))
    path.cubicTo(_pt(r, 0.58, 0.90), _pt(r, 0.56, 0.72), _pt(r, 0.64, 0.68))
    path.cubicTo(_pt(r, 0.78, 0.62), _pt(r, 0.92, 0.70), _pt(r, 0.90, 0.46))
    path.cubicTo(_pt(r, 0.88, 0.24), _pt(r, 0.70, 0.12), _pt(r, 0.50, 0.12))
    p.drawPath(path)
    p.setBrush(QColor(color))
    for fx, fy in ((0.32, 0.40), (0.50, 0.28), (0.68, 0.40)):
        p.drawEllipse(_pt(r, fx, fy), size * 0.055, size * 0.055)


def _chip(p, r, color, size):
    p.setPen(_pen(color, size))
    p.drawRoundedRect(QRectF(_pt(r, 0.26, 0.26), _pt(r, 0.74, 0.74)), size * 0.06, size * 0.06)
    p.drawRect(QRectF(_pt(r, 0.40, 0.40), _pt(r, 0.60, 0.60)))
    for f in (0.38, 0.62):
        p.drawLine(_pt(r, f, 0.10), _pt(r, f, 0.26))
        p.drawLine(_pt(r, f, 0.74), _pt(r, f, 0.90))
        p.drawLine(_pt(r, 0.10, f), _pt(r, 0.26, f))
        p.drawLine(_pt(r, 0.74, f), _pt(r, 0.90, f))


def _pieza(p, r, color, size):
    p.setPen(_pen(color, size))
    path = QPainterPath()
    path.moveTo(_pt(r, 0.16, 0.30))
    path.lineTo(_pt(r, 0.40, 0.30))
    path.cubicTo(_pt(r, 0.36, 0.10), _pt(r, 0.64, 0.10), _pt(r, 0.60, 0.30))
    path.lineTo(_pt(r, 0.84, 0.30))
    path.lineTo(_pt(r, 0.84, 0.50))
    path.cubicTo(_pt(r, 0.98, 0.46), _pt(r, 0.98, 0.74), _pt(r, 0.84, 0.70))
    path.lineTo(_pt(r, 0.84, 0.88))
    path.lineTo(_pt(r, 0.16, 0.88))
    path.closeSubpath()
    p.drawPath(path)


def _imagen(p, r, color, size):
    p.setPen(_pen(color, size))
    p.drawRoundedRect(QRectF(_pt(r, 0.12, 0.18), _pt(r, 0.88, 0.82)), size * 0.08, size * 0.08)
    path = QPainterPath()
    path.moveTo(_pt(r, 0.16, 0.76))
    path.lineTo(_pt(r, 0.42, 0.48))
    path.lineTo(_pt(r, 0.60, 0.64))
    path.lineTo(_pt(r, 0.70, 0.54))
    path.lineTo(_pt(r, 0.86, 0.72))
    p.drawPath(path)
    p.drawEllipse(_pt(r, 0.68, 0.34), size * 0.06, size * 0.06)


def _flecha(p, r, color, size):
    """Flecha hacia arriba (enviar)."""
    pen = _pen(color, size)
    pen.setWidthF(max(1.8, size / 8.5))
    p.setPen(pen)
    p.drawLine(_pt(r, 0.50, 0.80), _pt(r, 0.50, 0.22))
    path = QPainterPath()
    path.moveTo(_pt(r, 0.26, 0.45))
    path.lineTo(_pt(r, 0.50, 0.21))
    path.lineTo(_pt(r, 0.74, 0.45))
    p.drawPath(path)


def _cuadro(p, r, color, size):
    """Cuadrado lleno (detener)."""
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(color))
    p.drawRoundedRect(QRectF(_pt(r, 0.30, 0.30), _pt(r, 0.70, 0.70)), size * 0.06, size * 0.06)


_PROPIOS = {"paleta": _paleta, "chip": _chip, "pieza": _pieza, "imagen": _imagen, "flecha": _flecha, "cuadro": _cuadro}


def icono(kind: str, color: str, size: int = 18) -> QIcon:
    """Iconos de esta ventana y del panel (paleta, chip, pieza, imagen); el resto los pide a icons.py."""
    if kind not in _PROPIOS:
        try:
            import icons
            return icons.icon(kind, color, size)
        except Exception:
            return QIcon()
    pm = QPixmap(size * 2, size * 2)
    pm.setDevicePixelRatio(2.0)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    _PROPIOS[kind](p, QRectF(0, 0, size, size), color, size)
    p.end()
    return QIcon(pm)


# --------------------------------------------------------------------------------------------- switches
def _switch_png(ruta: str, on: bool, pista: str, perilla: str, borde: str) -> None:
    W, H = 38, 22
    pm = QPixmap(W * 2, H * 2)
    pm.setDevicePixelRatio(2.0)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(QPen(QColor(borde), 1.0) if not on else Qt.PenStyle.NoPen)
    p.setBrush(QColor(pista))
    p.drawRoundedRect(QRectF(0.5, 0.5, W - 1, H - 1), (H - 1) / 2, (H - 1) / 2)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(perilla))
    d = H - 6
    x = W - 3 - d if on else 3
    p.drawEllipse(QRectF(x, 3, d, d))
    p.end()
    pm.save(ruta)


def qss_switches(tema: dict, selector: str = "QDialog#settingsDialog") -> str:
    """Genera los PNG del switch con los colores del tema y devuelve el QSS para todas las casillas bajo `selector`."""
    carpeta = os.path.join(tempfile.gettempdir(), "sovnode_switch")
    os.makedirs(carpeta, exist_ok=True)
    acc, inp, sec = _c(tema, "accent", "#2EC5E0"), _c(tema, "input", "#212121"), _c(tema, "secondary", "#8E8E8E")
    border, bg = _c(tema, "border", "#2A2A2A"), _c(tema, "bg", "#171717")
    clave = "".join(ch for ch in (acc + inp + sec + border) if ch.isalnum())
    rutas = {}
    for nombre, on, pista, perilla, b in (
        ("off", False, inp, sec, border), ("off_h", False, inp, _c(tema, "text", "#E8E8E8"), sec),
        ("on", True, acc, bg, acc), ("on_h", True, acc, "#FFFFFF", acc),
        ("dis", False, bg, border, border),
    ):
        r = os.path.join(carpeta, "sw_%s_%s.png" % (clave, nombre))
        if not os.path.exists(r):
            _switch_png(r, on, pista, perilla, b)
        rutas[nombre] = r.replace("\\", "/")
    s = selector
    return (
        f"{s} QCheckBox {{ spacing: 12px; color: {_c(tema, 'text', '#E8E8E8')}; background: transparent; }}"
        f"{s} QCheckBox::indicator {{ width: 38px; height: 22px; border: none; background: transparent; image: url({rutas['off']}); }}"
        f"{s} QCheckBox::indicator:hover {{ image: url({rutas['off_h']}); }}"
        f"{s} QCheckBox::indicator:checked {{ image: url({rutas['on']}); }}"
        f"{s} QCheckBox::indicator:checked:hover {{ image: url({rutas['on_h']}); }}"
        f"{s} QCheckBox::indicator:disabled {{ image: url({rutas['dis']}); }}"
    )


# --------------------------------------------------------------------------------------------- filas y grupos
def _mostrar(w: QWidget, visible: bool) -> None:
    """5-dic: setVisible(True) sobre un widget SIN padre lo abre como ventana suelta (eran las ~14 ventanitas que parpadeaban al
    arrancar). Sin padre solo se anota; se aplica cuando la fila entra en su grupo o pagina (_aplicar_visible)."""
    w._quiere_visible = visible
    if w.parentWidget() is None:
        if not visible:
            w.setVisible(False)   # ocultar algo sin padre no abre nada
        return
    w.setVisible(visible)


def _aplicar_visible(w: QWidget) -> None:
    v = getattr(w, "_quiere_visible", None)
    if v is not None and w.parentWidget() is not None and w.isHidden() == v:
        w.setVisible(v)


class _Sigue(QObject):
    """La fila se muestra/oculta junto con su control (Qt no avisa por señal)."""

    def __init__(self, fila: "Fila", control: QWidget):
        super().__init__(fila)
        self.fila, self.control = fila, control
        control.installEventFilter(self)

    def eventFilter(self, obj, ev):
        if ev.type() in (QEvent.Type.ShowToParent, QEvent.Type.HideToParent):
            _mostrar(self.fila, not self.control.isHidden())
            g = self.fila.parent()
            if isinstance(g, Grupo):
                g.repintar_separadores()
        return False


class Fila(QFrame):
    def __init__(self, titulo: str, ayuda: str = "", control: Optional[QWidget] = None, extra: Sequence[QWidget] = (),
                 ancho_control: int = 260, apilado: bool = False, sigue: Optional[QWidget] = None):
        super().__init__()
        self.setObjectName("ajFila")
        lay = QVBoxLayout(self) if apilado else QHBoxLayout(self)
        lay.setContentsMargins(18, 14, 18, 14)
        lay.setSpacing(10 if apilado else 24)
        textos = QVBoxLayout()
        textos.setSpacing(3)
        t = QLabel(titulo)
        t.setObjectName("ajFilaTitulo")
        textos.addWidget(t)
        if ayuda:
            a = QLabel(ayuda)
            a.setObjectName("ajFilaAyuda")
            a.setWordWrap(True)
            textos.addWidget(a)
        lay.addLayout(textos, 1)
        if control is not None or extra:
            caja = QHBoxLayout()
            caja.setSpacing(8)
            if control is not None:
                if not apilado and ancho_control:
                    control.setFixedWidth(ancho_control)
                caja.addWidget(control)
            for e in extra:
                caja.addWidget(e)
            if apilado:
                caja.addStretch(1)
            lay.addLayout(caja, 0)
        objetivo = sigue if sigue is not None else control
        if objetivo is not None:
            _Sigue(self, objetivo)
            _mostrar(self, not objetivo.isHidden())


class Grupo(QFrame):
    def __init__(self, titulo: str = "", filas: Sequence[QWidget] = ()):
        super().__init__()
        self.setObjectName("ajGrupoCaja")
        self._filas: List[QWidget] = []
        ext = QVBoxLayout(self)
        ext.setContentsMargins(0, 0, 0, 0)
        ext.setSpacing(8)
        if titulo:
            t = QLabel(titulo)
            t.setObjectName("ajGrupoTitulo")
            ext.addWidget(t)
        self.panel = QFrame()
        self.panel.setObjectName("ajGrupo")
        self.col = QVBoxLayout(self.panel)
        self.col.setContentsMargins(0, 0, 0, 0)
        self.col.setSpacing(0)
        ext.addWidget(self.panel)
        for f in filas:
            self.agregar(f)

    def agregar(self, w: QWidget) -> None:
        w.setParent(self.panel)
        self.col.addWidget(w)
        _aplicar_visible(w)
        self._filas.append(w)
        self.repintar_separadores()

    def repintar_separadores(self) -> None:
        primera = True
        for f in self._filas:
            if f.isHidden():
                continue
            f.setProperty("primera", "1" if primera else "0")
            f.style().unpolish(f)
            f.style().polish(f)
            primera = False


def pagina(titulo: str, descripcion: str, bloques: Sequence[QWidget]) -> QScrollArea:
    sc = QScrollArea()
    sc.setWidgetResizable(True)
    sc.setFrameShape(QFrame.Shape.NoFrame)
    host = QWidget()
    host.setObjectName("settingsPage")
    lay = QVBoxLayout(host)
    lay.setContentsMargins(36, 30, 36, 30)
    lay.setSpacing(0)
    t = QLabel(titulo)
    t.setObjectName("ajTitulo")
    lay.addWidget(t)
    if descripcion:
        d = QLabel(descripcion)
        d.setObjectName("ajDescripcion")
        d.setWordWrap(True)
        lay.addSpacing(6)
        lay.addWidget(d)
    lay.addSpacing(24)
    for i, b in enumerate(bloques):
        if i:
            lay.addSpacing(26)
        lay.addWidget(b)
        _aplicar_visible(b)
    lay.addStretch(1)
    sc.setWidget(host)
    return sc


def qss(tema: dict) -> str:
    """Estilos de la ventana de Ajustes (filas, grupos, navegacion, botones). Se suman al QSS global."""
    bg, card, border = _c(tema, "bg", "#171717"), _c(tema, "card", "#1F1F1F"), _c(tema, "border", "#2A2A2A")
    acc, fg, sec = _c(tema, "accent", "#2EC5E0"), _c(tema, "text", "#E8E8E8"), _c(tema, "secondary", "#8E8E8E")
    inp, side, danger = _c(tema, "input", "#212121"), _c(tema, "sidebar", "#1B1B1B"), _c(tema, "danger", "#E5605F")
    soft = _c(tema, "accent_soft", "#1B2B2E")
    d = "QDialog#settingsDialog"
    return (
        f"{d} QLabel#ajTitulo {{ font-size: 21px; font-weight: 600; color: {fg}; }}"
        f"{d} QLabel#ajDescripcion {{ font-size: 13px; color: {sec}; }}"
        f"{d} QLabel#ajGrupoTitulo {{ font-size: 13px; font-weight: 600; color: {sec}; padding-left: 2px; }}"
        f"{d} QFrame#ajGrupo {{ background: {card}; border: 1px solid {border}; border-radius: 12px; }}"
        f"{d} QFrame#ajFila {{ background: transparent; border: none; border-top: 1px solid {border}; }}"
        f"{d} QFrame#ajFila[primera=\"1\"] {{ border-top: none; }}"
        f"{d} QLabel#ajFilaTitulo {{ font-size: 13px; font-weight: 500; color: {fg}; }}"
        f"{d} QLabel#ajFilaAyuda {{ font-size: 12px; color: {sec}; }}"
        f"{d} QLabel#ajEstado {{ font-size: 13px; color: {fg}; }}"
        # botones: de su tamaño, no barras que parecen campos
        f"{d} QPushButton {{ background: transparent; color: {fg}; border: 1px solid {border}; border-radius: 8px; padding: 7px 14px; text-align: center; }}"
        f"{d} QPushButton:hover {{ background: {inp}; border-color: {sec}; }}"
        f"{d} QPushButton#ajPeligro {{ color: {danger}; }}"
        f"{d} QPushButton#ajPeligro:hover {{ border-color: {danger}; }}"
        # navegacion: barra de acento a la izquierda del elegido
        f"QListWidget#settingsCats {{ background: {side}; border: none; border-right: 1px solid {border}; outline: none; padding: 14px 10px; color: {sec}; font-size: 13px; }}"
        f"QListWidget#settingsCats::item {{ padding: 9px 10px; border-radius: 8px; border-left: 2px solid transparent; margin: 1px 0; }}"
        f"QListWidget#settingsCats::item:hover {{ background: {inp}; color: {fg}; }}"
        f"QListWidget#settingsCats::item:selected {{ background: {soft}; color: {fg}; border-left: 2px solid {acc}; border-top-left-radius: 2px; border-bottom-left-radius: 2px; }}"
        + qss_switches(tema, d)
    )


def sin_marco(*ws: QWidget) -> None:
    """Saca un widget de su tarjeta vieja (sin borrar la tarjeta: puede tener mas cosas)."""
    for w in ws:
        if w is not None:
            w.setParent(None)
