"""Visor de imagenes de SovNode: pantalla completa dentro de la app, zoom suave
(rueda / botones / teclado), arrastrar para mover, doble clic = ajustar/100 %.
Solo depende de PyQt6."""
from __future__ import annotations

from typing import List, Optional

from PyQt6.QtCore import QEasingCurve, QPointF, QSize, Qt, QVariantAnimation, pyqtSignal
from PyQt6.QtGui import QColor, QPainter, QPainterPath, QPixmap
from PyQt6.QtWidgets import (
    QApplication, QDialog, QFrame, QGraphicsPixmapItem, QGraphicsScene,
    QGraphicsView, QHBoxLayout, QLabel, QToolButton, QWidget,
)


def hires_rounded(path: str, max_w: int, max_h: int, radius: int = 14,
                  crop_square: bool = False) -> Optional[QPixmap]:
    """Carga la imagen y la deja nitida en pantallas HiDPI: se escala al tamano
    REAL en pixeles (logico x ratio) con bordes redondeados y se marca con el ratio."""
    src = QPixmap(path)
    if src.isNull():
        return None
    screen = QApplication.primaryScreen()
    dpr = float(screen.devicePixelRatio()) if screen is not None else 1.0
    dpr = max(1.0, dpr)
    tw, th = int(max_w * dpr), int(max_h * dpr)
    if crop_square:
        pm = src.scaled(tw, th, Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                        Qt.TransformationMode.SmoothTransformation)
        x, y = max(0, (pm.width() - tw) // 2), max(0, (pm.height() - th) // 2)
        pm = pm.copy(x, y, tw, th)
    else:
        if src.width() <= tw and src.height() <= th:
            pm = QPixmap(src)  # nunca agrandar: se ve mas borrosa
        else:
            pm = src.scaled(tw, th, Qt.AspectRatioMode.KeepAspectRatio,
                            Qt.TransformationMode.SmoothTransformation)
    out = QPixmap(pm.size())
    out.fill(Qt.GlobalColor.transparent)
    p = QPainter(out)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    clip = QPainterPath()
    clip.addRoundedRect(0.0, 0.0, float(pm.width()), float(pm.height()),
                        radius * dpr, radius * dpr)
    p.setClipPath(clip)
    p.drawPixmap(0, 0, pm)
    p.end()
    out.setDevicePixelRatio(dpr)
    return out


class ClickableImageLabel(QLabel):
    clicked = pyqtSignal()

    def __init__(self, tip: str = "", parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setStyleSheet("background: transparent; border: none;")
        if tip:
            self.setToolTip(tip)

    def mouseReleaseEvent(self, ev) -> None:
        if ev.button() == Qt.MouseButton.LeftButton and self.rect().contains(ev.position().toPoint()):
            self.clicked.emit()
        super().mouseReleaseEvent(ev)


class _ZoomView(QGraphicsView):
    wheel_zoom = pyqtSignal(float, QPointF)
    double_clicked = pyqtSignal()

    def wheelEvent(self, ev) -> None:
        dy = ev.angleDelta().y()
        if dy:
            self.wheel_zoom.emit(1.0016 ** dy, ev.position())
            ev.accept()

    def mouseDoubleClickEvent(self, ev) -> None:
        self.double_clicked.emit()
        ev.accept()


class ImageViewerDialog(QDialog):
    MAX_SCALE = 8.0

    def __init__(self, paths: List[str], index: int = 0, parent: Optional[QWidget] = None,
                 lang: str = "Español") -> None:
        super().__init__(parent)
        self._paths = [p for p in paths if p]
        self._idx = max(0, min(index, len(self._paths) - 1))
        self._lang = lang
        self._scale = 1.0
        self._target = 1.0
        self._fit_scale = 1.0
        self._item: Optional[QGraphicsPixmapItem] = None
        self._anim: Optional[QVariantAnimation] = None

        self.setObjectName("imageViewer")
        self.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        self.setStyleSheet("QDialog#imageViewer { background: #0C0C0C; }")

        self._scene = QGraphicsScene(self)
        self._scene.setBackgroundBrush(QColor("#0C0C0C"))
        self._view = _ZoomView(self._scene, self)
        self._view.setFrameShape(QFrame.Shape.NoFrame)
        self._view.setStyleSheet("background: #0C0C0C; border: none;")
        self._view.setRenderHints(QPainter.RenderHint.Antialiasing
                                  | QPainter.RenderHint.SmoothPixmapTransform)
        self._view.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._view.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._view.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self._view.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self._view.setResizeAnchor(QGraphicsView.ViewportAnchor.AnchorViewCenter)
        self._view.wheel_zoom.connect(self._on_wheel)
        self._view.double_clicked.connect(self._toggle_fit_100)

        # Barra flotante (arriba a la derecha)
        self._bar = QWidget(self)
        self._bar.setStyleSheet(
            "QWidget { background: rgba(30,30,30,235); border-radius: 12px; }"
            "QToolButton { background: transparent; color: #E6E6E6; border: none; border-radius: 8px;"
            " font-size: 17px; padding: 0; }"
            "QToolButton:hover { background: #3A3A3A; }"
            "QLabel { background: transparent; color: #BDBDBD; font-size: 12px; }")
        row = QHBoxLayout(self._bar)
        row.setContentsMargins(8, 6, 8, 6)
        row.setSpacing(4)

        def mk(text: str, tip: str, slot) -> QToolButton:
            b = QToolButton()
            b.setText(text)
            b.setToolTip(tip)
            b.setFixedSize(34, 30)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(slot)
            return b

        en = (lang == "English")
        if len(self._paths) > 1:
            row.addWidget(mk("‹", "Previous" if en else "Anterior", lambda: self._go(-1)))
            self._count = QLabel()
            row.addWidget(self._count)
            row.addWidget(mk("›", "Next" if en else "Siguiente", lambda: self._go(1)))
        else:
            self._count = QLabel()
        row.addWidget(mk("−", "Zoom out (-)" if en else "Alejar (-)", lambda: self.zoom_by(1 / 1.35)))
        self._pct = QLabel("100%")
        self._pct.setFixedWidth(46)
        self._pct.setAlignment(Qt.AlignmentFlag.AlignCenter)
        row.addWidget(self._pct)
        row.addWidget(mk("+", "Zoom in (+)" if en else "Acercar (+)", lambda: self.zoom_by(1.35)))
        row.addWidget(mk("⤢", "Fit (0)" if en else "Ajustar (0)", self.fit))
        row.addWidget(mk("✕", "Close (Esc)" if en else "Cerrar (Esc)", self.close))
        self._bar.adjustSize()

        self._load(self._idx)
        self.setWindowOpacity(0.0)

    # ---- apertura / posicion --------------------------------------------------------------
    def showEvent(self, ev) -> None:
        super().showEvent(ev)
        host = self.parentWidget().window() if self.parentWidget() else None
        if host is not None:
            self.setGeometry(host.geometry())
        else:
            scr = QApplication.primaryScreen()
            if scr is not None:
                self.setGeometry(scr.availableGeometry())
        self._layout_children()
        self.fit(animated=False)
        a = QVariantAnimation(self)
        a.setStartValue(0.0)
        a.setEndValue(1.0)
        a.setDuration(160)
        a.valueChanged.connect(lambda v: self.setWindowOpacity(float(v)))
        a.start()
        self._open_anim = a
        self.setFocus()

    def resizeEvent(self, ev) -> None:
        super().resizeEvent(ev)
        self._layout_children()

    def _layout_children(self) -> None:
        self._view.setGeometry(0, 0, self.width(), self.height())
        self._bar.adjustSize()
        self._bar.move(self.width() - self._bar.width() - 18, 16)
        self._bar.raise_()

    # ---- contenido ----------------------------------------------------------------------------
    def _load(self, idx: int) -> None:
        pm = QPixmap(self._paths[idx])
        self._scene.clear()
        self._item = None
        if pm.isNull():
            return
        self._item = self._scene.addPixmap(pm)
        self._item.setTransformationMode(Qt.TransformationMode.SmoothTransformation)
        self._scene.setSceneRect(self._item.boundingRect())
        if len(self._paths) > 1:
            self._count.setText("%d / %d" % (idx + 1, len(self._paths)))

    def _go(self, step: int) -> None:
        if len(self._paths) < 2:
            return
        self._idx = (self._idx + step) % len(self._paths)
        self._load(self._idx)
        self.fit(animated=False)

    # ---- zoom ---------------------------------------------------------------------------------------
    def _compute_fit(self) -> float:
        if self._item is None:
            return 1.0
        r = self._item.boundingRect()
        vw, vh = max(1, self._view.viewport().width() - 80), max(1, self._view.viewport().height() - 110)
        return min(vw / max(1.0, r.width()), vh / max(1.0, r.height()), 1.0)

    def _apply_scale(self, s: float) -> None:
        self._scale = s
        self._view.resetTransform()
        self._view.scale(s, s)
        self._pct.setText("%d%%" % round(s * 100))

    def _animate_to(self, target: float, anchor_center: bool = False, ms: int = 150) -> None:
        lo = self._fit_scale * 0.6
        target = max(lo, min(self.MAX_SCALE, target))
        self._target = target
        self._view.setTransformationAnchor(
            QGraphicsView.ViewportAnchor.AnchorViewCenter if anchor_center
            else QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        if self._anim is not None:
            self._anim.stop()
        a = QVariantAnimation(self)
        a.setStartValue(float(self._scale))
        a.setEndValue(float(target))
        a.setDuration(ms)
        a.setEasingCurve(QEasingCurve.Type.OutCubic)
        a.valueChanged.connect(lambda v: self._apply_scale(float(v)))
        a.start()
        self._anim = a

    def _on_wheel(self, factor: float, _pos: QPointF) -> None:
        self._animate_to(self._target * factor)

    def zoom_by(self, factor: float) -> None:
        self._animate_to(self._target * factor, anchor_center=True)

    def fit(self, animated: bool = True) -> None:
        self._fit_scale = self._compute_fit()
        self._view.centerOn(self._item) if self._item is not None else None
        if animated:
            self._animate_to(self._fit_scale, anchor_center=True, ms=200)
        else:
            self._target = self._fit_scale
            self._apply_scale(self._fit_scale)
            if self._item is not None:
                self._view.centerOn(self._item)

    def _toggle_fit_100(self) -> None:
        if abs(self._target - self._fit_scale) < 0.02 and self._fit_scale < 0.999:
            self._animate_to(1.0, anchor_center=False, ms=220)
        else:
            self.fit()

    # ---- teclado ----------------------------------------------------------------------------------
    def keyPressEvent(self, ev) -> None:
        k = ev.key()
        if k == Qt.Key.Key_Escape:
            self.close()
        elif k in (Qt.Key.Key_Plus, Qt.Key.Key_Equal):
            self.zoom_by(1.35)
        elif k == Qt.Key.Key_Minus:
            self.zoom_by(1 / 1.35)
        elif k == Qt.Key.Key_0:
            self.fit()
        elif k == Qt.Key.Key_Right:
            self._go(1)
        elif k == Qt.Key.Key_Left:
            self._go(-1)
        else:
            super().keyPressEvent(ev)
