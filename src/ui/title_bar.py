"""
title_bar.py - Barra superior propia de SovNode (reemplaza la barra de titulo de Windows) y ventanas con bordes suaves.

  * TitleBar: boton de panel lateral, nuevo chat, titulo del chat actual y botones minimizar/maximizar/cerrar.
    Arrastrar la barra mueve la ventana; doble clic maximiza (usa el sistema de Windows: tambien funcionan los anclajes).
  * EdgeResizer: permite cambiar el tamano arrastrando los bordes (la ventana ya no tiene marco nativo).
  * soften_dialog / soft_shell: ventanas de ajustes con esquinas redondeadas y cabecera propia (titulo + cerrar).
Colores: se toman del tema activo (dict con bg, card, border, text, secondary, accent, danger).
Apagar todo: variable de entorno SOVNODE_NATIVE_TITLEBAR=1 (vuelve a la barra de Windows).
"""
import sys
from typing import Callable, Dict, Optional

from PyQt6.QtCore import QObject, QEvent, QPoint, QPointF, QRectF, QSize, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QCursor, QIcon, QPainter, QPen, QPixmap
from PyQt6.QtWidgets import (QApplication, QFrame, QHBoxLayout, QLabel, QToolButton, QVBoxLayout, QWidget)

_DEFAULT = dict(bg="#171717", card="#1F1F1F", sidebar="#1B1B1B", border="#2A2A2A", text="#E8E8E8",
                secondary="#8E8E8E", accent="#2EC5E0", danger="#E5605F", accent_soft="#1B2B2E")


def _tok(theme: Optional[Dict[str, str]]) -> Dict[str, str]:
    d = dict(_DEFAULT)
    d.update({k: v for k, v in (theme or {}).items() if isinstance(v, str)})
    return d


def _paint_icon(kind: str, color: str, size: int = 18) -> QIcon:
    pm = QPixmap(size * 2, size * 2)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    pen = QPen(QColor(color), 2.0)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)
    p.scale(size * 2 / 18.0, size * 2 / 18.0)
    if kind == "sidebar":
        p.drawRoundedRect(QRectF(2.5, 3.5, 13, 11), 2.6, 2.6)
        p.drawLine(QPointF(7.2, 3.8), QPointF(7.2, 14.2))
    elif kind == "plus":
        p.drawLine(QPointF(9, 4), QPointF(9, 14))
        p.drawLine(QPointF(4, 9), QPointF(14, 9))
    elif kind == "min":
        p.drawLine(QPointF(4.5, 9), QPointF(13.5, 9))
    elif kind == "max":
        p.drawRoundedRect(QRectF(4.5, 4.5, 9, 9), 1.8, 1.8)
    elif kind == "restore":
        p.drawRoundedRect(QRectF(4.5, 6.5, 7.5, 7.5), 1.6, 1.6)
        p.drawLine(QPointF(6.5, 4.5), QPointF(13.5, 4.5))
        p.drawLine(QPointF(13.5, 4.5), QPointF(13.5, 11.5))
    elif kind == "close":
        p.drawLine(QPointF(4.8, 4.8), QPointF(13.2, 13.2))
        p.drawLine(QPointF(13.2, 4.8), QPointF(4.8, 13.2))
    elif kind == "chevron":
        p.drawLine(QPointF(5, 7), QPointF(9, 11))
        p.drawLine(QPointF(9, 11), QPointF(13, 7))
    p.end()
    return QIcon(pm)


class _IconButton(QToolButton):
    """Boton plano con icono dibujado; cambia de color al pasar el mouse."""

    def __init__(self, kind: str, tip: str, normal: str, hover_icon: str, size=(34, 30), icon_px=18, parent=None):
        super().__init__(parent)
        self._kind, self._px = kind, icon_px
        self._n, self._h = normal, hover_icon
        self.setFixedSize(*size)
        self.setIconSize(QSize(icon_px, icon_px))
        self.setToolTip(tip)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.set_kind(kind)

    def set_kind(self, kind: str) -> None:
        self._kind = kind
        self.setIcon(_paint_icon(kind, self._n, self._px))

    def recolor(self, normal: str, hover_icon: str) -> None:
        self._n, self._h = normal, hover_icon
        self.setIcon(_paint_icon(self._kind, self._n, self._px))

    def enterEvent(self, e) -> None:
        self.setIcon(_paint_icon(self._kind, self._h, self._px))
        super().enterEvent(e)

    def leaveEvent(self, e) -> None:
        self.setIcon(_paint_icon(self._kind, self._n, self._px))
        super().leaveEvent(e)


class TitleBar(QFrame):
    sidebar_toggle_requested = pyqtSignal()
    new_chat_requested = pyqtSignal()
    HEIGHT = 40

    def __init__(self, window: QWidget, title_provider: Optional[Callable[[], str]] = None, parent=None) -> None:
        super().__init__(parent or window)
        self._win = window
        self._provider = title_provider
        self._theme = _tok(None)
        self.setObjectName("sovTitleBar")
        self.setFixedHeight(self.HEIGHT)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(10, 0, 0, 0)
        lay.setSpacing(2)

        self.btn_sidebar = _IconButton("sidebar", "Panel de chats", "#8E8E8E", "#E8E8E8")
        self.btn_sidebar.clicked.connect(self.sidebar_toggle_requested)
        self.btn_new = _IconButton("plus", "Nuevo chat", "#8E8E8E", "#E8E8E8")
        self.btn_new.clicked.connect(self.new_chat_requested)
        lay.addWidget(self.btn_sidebar)
        lay.addWidget(self.btn_new)
        lay.addSpacing(10)

        self.logo = QLabel()
        self.logo.setFixedSize(18, 18)
        lay.addWidget(self.logo)
        lay.addSpacing(6)
        self.title = QLabel("SovNode")
        self.title.setObjectName("sovTitleText")
        lay.addWidget(self.title)
        self.chevron = QLabel()
        lay.addWidget(self.chevron)
        lay.addStretch(1)

        self.btn_min = _IconButton("min", "Minimizar", "#8E8E8E", "#E8E8E8", size=(46, self.HEIGHT), icon_px=16)
        self.btn_max = _IconButton("max", "Maximizar", "#8E8E8E", "#E8E8E8", size=(46, self.HEIGHT), icon_px=16)
        self.btn_close = _IconButton("close", "Cerrar", "#8E8E8E", "#FFFFFF", size=(46, self.HEIGHT), icon_px=16)
        self.btn_min.clicked.connect(self._win.showMinimized)
        self.btn_max.clicked.connect(self.toggle_maximized)
        self.btn_close.clicked.connect(self._win.close)
        for b in (self.btn_min, self.btn_max, self.btn_close):
            b.setObjectName("sovWinBtnClose" if b is self.btn_close else "sovWinBtn")
            lay.addWidget(b)

        self._timer = QTimer(self)
        self._timer.setInterval(800)
        self._timer.timeout.connect(self.refresh_title)
        self._timer.start()
        self.apply_theme({})

    # ---- aspecto -------------------------------------------------------------------------------
    def apply_theme(self, theme: Optional[Dict[str, str]]) -> None:
        d = self._theme = _tok(theme)
        self.setStyleSheet(f"""
            QFrame#sovTitleBar {{ background: {d['bg']}; border: none; }}
            QLabel#sovTitleText {{ color: {d['text']}; font-size: 12px; font-weight: 600; background: transparent; }}
            QToolButton {{ background: transparent; border: none; border-radius: 8px; }}
            QToolButton:hover {{ background: {d['border']}; }}
            QToolButton#sovWinBtn, QToolButton#sovWinBtnClose {{ border-radius: 0px; }}
            QToolButton#sovWinBtnClose:hover {{ background: {d['danger']}; }}
        """)
        for b in (self.btn_sidebar, self.btn_new, self.btn_min, self.btn_max):
            b.recolor(d["secondary"], d["text"])
        self.btn_close.recolor(d["secondary"], "#FFFFFF")
        self.chevron.setPixmap(_paint_icon("chevron", d["secondary"], 14).pixmap(QSize(14, 14)))
        ic = self._win.windowIcon()
        if not ic.isNull():
            self.logo.setPixmap(ic.pixmap(QSize(18, 18)))

    def set_title_provider(self, fn: Callable[[], str]) -> None:
        self._provider = fn
        self.refresh_title()

    def refresh_title(self) -> None:
        text = ""
        try:
            text = (self._provider() if self._provider else "") or ""
        except Exception:
            text = ""
        text = text.strip() or "SovNode"
        fm = self.title.fontMetrics()
        self.title.setText(fm.elidedText(text, Qt.TextElideMode.ElideRight, max(120, self.width() // 2)))
        self.title.setToolTip(text)
        self.btn_max.set_kind("restore" if self._win.isMaximized() else "max")
        self.btn_max.setToolTip("Restaurar" if self._win.isMaximized() else "Maximizar")

    # ---- ventana ---------------------------------------------------------------------------------
    def toggle_maximized(self) -> None:
        if self._win.isMaximized():
            self._win.showNormal()
        else:
            self._win.showMaximized()
        self.refresh_title()

    def mousePressEvent(self, e) -> None:
        if e.button() == Qt.MouseButton.LeftButton:
            h = self._win.windowHandle()
            if h is not None and not self._win.isMaximized():
                h.startSystemMove()
                return
        super().mousePressEvent(e)

    def mouseDoubleClickEvent(self, e) -> None:
        if e.button() == Qt.MouseButton.LeftButton:
            self.toggle_maximized()
            return
        super().mouseDoubleClickEvent(e)

    def showEvent(self, e) -> None:
        super().showEvent(e)
        _round_corners(self._win)


def _round_corners(win: QWidget) -> None:
    """Windows 11: pide esquinas redondeadas al sistema (en otros sistemas no hace nada)."""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        hwnd = int(win.winId())
        pref = ctypes.c_int(2)       # DWMWCP_ROUND
        ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 33, ctypes.byref(pref), ctypes.sizeof(pref))
    except Exception:
        pass


class EdgeResizer(QObject):
    """Cambiar el tamano arrastrando los bordes de una ventana sin marco."""
    MARGIN = 6

    def __init__(self, window: QWidget) -> None:
        super().__init__(window)
        self._win = window
        self._cursor_set = False
        QApplication.instance().installEventFilter(self)

    def _edges(self, gpos: QPoint):
        w = self._win
        if w.isMaximized() or w.isFullScreen() or not w.isVisible():
            return Qt.Edge(0)
        g = w.frameGeometry()
        if not g.adjusted(-2, -2, 2, 2).contains(gpos):
            return Qt.Edge(0)
        m, e = self.MARGIN, Qt.Edge(0)
        if gpos.x() <= g.left() + m:
            e |= Qt.Edge.LeftEdge
        if gpos.x() >= g.right() - m:
            e |= Qt.Edge.RightEdge
        if gpos.y() <= g.top() + m:
            e |= Qt.Edge.TopEdge
        if gpos.y() >= g.bottom() - m:
            e |= Qt.Edge.BottomEdge
        return e

    @staticmethod
    def _cursor(e) -> Qt.CursorShape:
        L, R, T, B = Qt.Edge.LeftEdge, Qt.Edge.RightEdge, Qt.Edge.TopEdge, Qt.Edge.BottomEdge
        if (e & L and e & T) or (e & R and e & B):
            return Qt.CursorShape.SizeFDiagCursor
        if (e & R and e & T) or (e & L and e & B):
            return Qt.CursorShape.SizeBDiagCursor
        if e & (L | R):
            return Qt.CursorShape.SizeHorCursor
        return Qt.CursorShape.SizeVerCursor

    def eventFilter(self, obj, ev) -> bool:
        try:
            t = ev.type()
            if t not in (QEvent.Type.MouseMove, QEvent.Type.MouseButtonPress):
                return False
            if not isinstance(obj, QWidget) or obj.window() is not self._win:
                return False
            gp = ev.globalPosition().toPoint()
            e = self._edges(gp)
            if t == QEvent.Type.MouseMove:
                if e:
                    if not self._cursor_set:
                        QApplication.setOverrideCursor(QCursor(self._cursor(e)))
                        self._cursor_set = True
                    else:
                        QApplication.changeOverrideCursor(QCursor(self._cursor(e)))
                elif self._cursor_set:
                    QApplication.restoreOverrideCursor()
                    self._cursor_set = False
            elif e and ev.button() == Qt.MouseButton.LeftButton:
                h = self._win.windowHandle()
                if h is not None:
                    h.startSystemResize(e)
                    return True
        except Exception:
            pass
        return False


# ---------------------------------------------------------------------------------------------------------------
# Ventanas de dialogo con bordes suaves
# ---------------------------------------------------------------------------------------------------------------
class _DragHeader(QFrame):
    def __init__(self, dlg: QWidget, title: str, theme: Dict[str, str]) -> None:
        super().__init__()
        self._dlg = dlg
        self.setObjectName("softHeader")
        self.setFixedHeight(40)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(16, 0, 6, 0)
        t = QLabel(title)
        t.setObjectName("softTitle")
        lay.addWidget(t)
        lay.addStretch(1)
        self.btn = _IconButton("close", "Cerrar", theme["secondary"], "#FFFFFF", size=(32, 28), icon_px=14)
        self.btn.setObjectName("softClose")
        self.btn.clicked.connect(dlg.reject if hasattr(dlg, "reject") else dlg.close)
        lay.addWidget(self.btn)

    def mousePressEvent(self, e) -> None:
        if e.button() == Qt.MouseButton.LeftButton:
            h = self._dlg.windowHandle()
            if h is not None:
                h.startSystemMove()
                return
        super().mousePressEvent(e)


def soften_dialog(dlg: QWidget, title: str = "", theme: Optional[Dict[str, str]] = None) -> QWidget:
    """Convierte un QDialog YA construido en una ventana con esquinas redondeadas, cabecera propia y sin marco de Windows.
    Devuelve el widget interior (donde quedo el contenido original)."""
    d = _tok(theme)
    lay = dlg.layout()
    body = QWidget()
    body.setObjectName("softBody")
    if lay is not None:
        body.setLayout(lay)            # Qt "roba" el layout al dialogo y reparenta sus widgets
    return _wrap(dlg, body, title or dlg.windowTitle(), d)


def soft_shell(dlg: QWidget, title: str, theme: Optional[Dict[str, str]] = None) -> QWidget:
    """Para dialogos que se estan construyendo: devuelve el widget interior donde crear el layout de contenido."""
    body = QWidget()
    body.setObjectName("softBody")
    return _wrap(dlg, body, title, _tok(theme))


def _wrap(dlg: QWidget, body: QWidget, title: str, d: Dict[str, str]) -> QWidget:
    dlg.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint)
    dlg.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
    outer = QVBoxLayout(dlg)
    outer.setContentsMargins(0, 0, 0, 0)
    frame = QFrame()
    frame.setObjectName("softFrame")
    fl = QVBoxLayout(frame)
    fl.setContentsMargins(0, 0, 0, 0)
    fl.setSpacing(0)
    fl.addWidget(_DragHeader(dlg, title, d))
    fl.addWidget(body, 1)
    outer.addWidget(frame)
    dlg.setStyleSheet((dlg.styleSheet() or "") + _soft_css(d))
    return body


def _soft_css(d: Dict[str, str]) -> str:
    return f"""
        QDialog {{ background: transparent; }}
        QDialog#settingsDialog {{ background: transparent; }}
        QDialog#settingsDialog QScrollArea, QDialog#settingsDialog QWidget#settingsPage, QDialog#settingsDialog QStackedWidget {{ background: transparent; border: none; }}
        QDialog#settingsDialog QListWidget#settingsCats {{ background: transparent; border: none; border-right: 1px solid {d['border']}; outline: none; padding: 6px 8px; }}
        QFrame#softFrame {{ background: {d['card']}; border: 1px solid {d['border']}; border-radius: 14px; }}
        QFrame#softHeader {{ background: transparent; border: none; }}
        QLabel#softTitle {{ color: {d['text']}; font-size: 13px; font-weight: 600; background: transparent; }}
        QWidget#softBody {{ background: transparent; }}
        QToolButton#softClose {{ background: transparent; border: none; border-radius: 8px; }}
        QToolButton#softClose:hover {{ background: {d['danger']}; }}
    """


def restyle_soft(dlg: QWidget, theme: Optional[Dict[str, str]]) -> None:
    """Reaplica los colores del tema a un dialogo ya suavizado (se llama al cambiar de tema)."""
    if dlg.findChild(QFrame, "softFrame") is not None:
        dlg.setStyleSheet((dlg.styleSheet() or "") + _soft_css(_tok(theme)))
