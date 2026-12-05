"""Widgets de la interfaz para: (1) preguntas de aclaración antes de crear,
(2) tarjeta "¿probar ahora?", (3) marco de SovNode con zoom-in al abrir y
achique a 1 píxel al cerrar donde se incrusta el juego.

NOTA HONESTA: la incrustación usa la API de Windows (SetParent) y no se pudo
probar en el entorno de desarrollo (sin Windows ni pantalla). Está pensada para
pygame y Tkinter; Ursina/Panda3D se anima como ventana ajena (sin incrustar).
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import webbrowser
from typing import Callable, Dict, List, Optional, Tuple

from PyQt6.QtCore import (QEasingCurve, QParallelAnimationGroup, QPoint, QPropertyAnimation,
                          QRect, Qt, QTimer, pyqtSignal)
from PyQt6.QtWidgets import (QApplication, QButtonGroup, QFrame, QHBoxLayout, QLabel, QLayout,
                             QPushButton, QVBoxLayout, QWidget)

_WIN = sys.platform == "win32"


def _t(tema: Optional[dict], k: str, d: str) -> str:
    try:
        return str((tema or {}).get(k) or d)
    except Exception:
        return d


# ----------------------------------------------------------------- Windows API
class _W32:
    ok = False
    if _WIN:
        try:
            import ctypes
            from ctypes import wintypes
            u = ctypes.windll.user32
            _PROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
            u.EnumWindows.argtypes = [_PROC, wintypes.LPARAM]
            u.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
            u.IsWindowVisible.argtypes = [wintypes.HWND]
            u.SetParent.argtypes = [wintypes.HWND, wintypes.HWND]
            u.SetParent.restype = wintypes.HWND
            u.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
            u.GetWindowLongPtrW.restype = ctypes.c_ssize_t
            u.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
            u.SetWindowLongPtrW.restype = ctypes.c_ssize_t
            u.MoveWindow.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                     ctypes.c_int, wintypes.BOOL]
            u.GetClientRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
            u.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
            u.SetFocus.argtypes = [wintypes.HWND]
            u.IsWindow.argtypes = [wintypes.HWND]
            ok = True
        except Exception:
            ok = False

    @classmethod
    def buscar(cls, pid: int) -> int:
        if not cls.ok:
            return 0
        import ctypes
        from ctypes import wintypes
        found: List[int] = []

        def cb(h, _l):
            p = wintypes.DWORD(0)
            cls.u.GetWindowThreadProcessId(h, ctypes.byref(p))
            if p.value == pid and cls.u.IsWindowVisible(h):
                r = wintypes.RECT()
                cls.u.GetWindowRect(h, ctypes.byref(r))
                if (r.right - r.left) > 80 and (r.bottom - r.top) > 80:
                    found.append(int(h or 0))
            return True

        try:
            cls.u.EnumWindows(cls._PROC(cb), 0)
        except Exception:
            return 0
        return found[0] if found else 0

    @classmethod
    def existe(cls, h: int) -> bool:
        return bool(cls.ok and h and cls.u.IsWindow(h))

    @classmethod
    def tam_cliente(cls, h: int) -> Tuple[int, int]:
        import ctypes
        from ctypes import wintypes
        r = wintypes.RECT()
        cls.u.GetClientRect(h, ctypes.byref(r))
        return int(r.right - r.left), int(r.bottom - r.top)

    @classmethod
    def rect(cls, h: int) -> Tuple[int, int, int, int]:
        import ctypes
        from ctypes import wintypes
        r = wintypes.RECT()
        cls.u.GetWindowRect(h, ctypes.byref(r))
        return int(r.left), int(r.top), int(r.right), int(r.bottom)

    @classmethod
    def incrustar(cls, h: int, padre: int, w: int, hh: int) -> bool:
        GWL_STYLE = -16
        quitar = 0x00C00000 | 0x00040000 | 0x80000000 | 0x00080000 | 0x00020000 | 0x00010000
        try:
            if not cls.u.SetParent(h, padre):
                return False
            st = cls.u.GetWindowLongPtrW(h, GWL_STYLE)
            st = (st & ~quitar) | 0x40000000 | 0x10000000  # WS_CHILD | WS_VISIBLE
            cls.u.SetWindowLongPtrW(h, GWL_STYLE, st)
            cls.u.MoveWindow(h, 0, 0, max(1, w), max(1, hh), True)
            cls.u.SetFocus(h)
            return True
        except Exception:
            return False

    @classmethod
    def mover(cls, h: int, x: int, y: int, w: int, hh: int) -> None:
        try:
            cls.u.MoveWindow(h, x, y, max(1, w), max(1, hh), True)
        except Exception:
            pass

    @classmethod
    def foco(cls, h: int) -> None:
        try:
            cls.u.SetFocus(h)
        except Exception:
            pass


def _python_exe() -> str:
    if not getattr(sys, "frozen", False):
        return sys.executable
    return shutil.which("python") or shutil.which("python3") or "python"


# ----------------------------------------------------------- tarjeta preguntas
class TarjetaAclaracion(QFrame):
    """Preguntas con botones; 'Continuar' manda las elegidas, 'Omitir' deja decidir a SovNode."""
    confirmado = pyqtSignal(list, list)  # instrucciones, etiquetas
    omitido = pyqtSignal()

    def __init__(self, preguntas: List[Dict], lang: str = "Español", tema: Optional[dict] = None, parent=None):
        super().__init__(parent)
        en = lang == "English"
        acc = _t(tema, "accent", "#00e5ff")
        fg = _t(tema, "text", "#e6e6e6")
        bg = _t(tema, "panel", _t(tema, "bg", "#14161c"))
        self.setObjectName("TarjetaAclaracion")
        self.setStyleSheet(
            f"#TarjetaAclaracion{{background:{bg};border:1px solid {acc};border-radius:10px;}}"
            f"#TarjetaAclaracion QLabel{{color:{fg};background:transparent;}}"
            f"#TarjetaAclaracion QPushButton{{color:{fg};background:transparent;border:1px solid {acc};"
            f"border-radius:12px;padding:4px 12px;}}"
            f"#TarjetaAclaracion QPushButton:checked{{background:{acc};color:#000;}}"
            f"#TarjetaAclaracion QPushButton:hover{{border-width:2px;}}"
        )
        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(8)
        tit = QLabel("Before I build it, a few quick choices (optional):" if en
                     else "Antes de crearlo, unas preguntas rápidas (opcionales):")
        tit.setStyleSheet("font-weight:bold;")
        lay.addWidget(tit)
        self._grupos: List[Tuple[QButtonGroup, List[Tuple[QPushButton, str, str]]]] = []
        for q in preguntas:
            lay.addWidget(QLabel(q["titulo"]))
            fila = QHBoxLayout()
            fila.setSpacing(6)
            g = QButtonGroup(self)
            g.setExclusive(False)
            btns: List[Tuple[QPushButton, str, str]] = []
            for etiqueta, ins in q["opciones"]:
                b = QPushButton(etiqueta)
                b.setCheckable(True)
                b.setCursor(Qt.CursorShape.PointingHandCursor)
                b.clicked.connect(lambda _c, bb=b, gg=g: self._excluir(gg, bb))
                g.addButton(b)
                fila.addWidget(b)
                btns.append((b, etiqueta, ins))
            fila.addStretch(1)
            lay.addLayout(fila)
            self._grupos.append((g, btns))
        pie = QHBoxLayout()
        pie.addStretch(1)
        omitir = QPushButton("Skip, you decide" if en else "Omitir, que decida SovNode")
        ok = QPushButton("Continue" if en else "Continuar")
        ok.setStyleSheet(f"background:{acc};color:#000;font-weight:bold;")
        omitir.clicked.connect(self.omitido.emit)
        ok.clicked.connect(self._enviar)
        pie.addWidget(omitir)
        pie.addWidget(ok)
        lay.addLayout(pie)

    @staticmethod
    def _excluir(g: QButtonGroup, elegido: QPushButton) -> None:
        for b in g.buttons():
            if b is not elegido:
                b.setChecked(False)

    def _enviar(self) -> None:
        ins: List[str] = []
        eti: List[str] = []
        for _g, btns in self._grupos:
            for b, e, i in btns:
                if b.isChecked():
                    ins.append(i)
                    eti.append(e)
        self.confirmado.emit(ins, eti)


class TarjetaProbar(QFrame):
    probar = pyqtSignal()
    luego = pyqtSignal()

    def __init__(self, nombre: str, lang: str = "Español", tema: Optional[dict] = None, parent=None):
        super().__init__(parent)
        en = lang == "English"
        acc = _t(tema, "accent", "#00e5ff")
        fg = _t(tema, "text", "#e6e6e6")
        bg = _t(tema, "panel", _t(tema, "bg", "#14161c"))
        self.setObjectName("TarjetaProbar")
        self.setStyleSheet(
            f"#TarjetaProbar{{background:{bg};border:1px solid {acc};border-radius:10px;}}"
            f"#TarjetaProbar QLabel{{color:{fg};background:transparent;}}"
            f"#TarjetaProbar QPushButton{{color:{fg};background:transparent;border:1px solid {acc};"
            f"border-radius:12px;padding:5px 14px;}}"
        )
        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 10, 14, 10)
        lay.addWidget(QLabel((f"Do you want to try {nombre} right now?" if en
                              else f"¿Quieres probar {nombre} ahora mismo?")))
        lay.addStretch(1)
        no = QPushButton("Later" if en else "Más tarde")
        si = QPushButton("Try it now" if en else "Probar ahora")
        si.setStyleSheet(f"background:{acc};color:#000;font-weight:bold;")
        no.clicked.connect(self.luego.emit)
        si.clicked.connect(self.probar.emit)
        lay.addWidget(no)
        lay.addWidget(si)


# ------------------------------------------------------------------- ventana
class _BarraTitulo(QFrame):
    def __init__(self, titulo: str, ventana: "VentanaJuego", acc: str, fg: str):
        super().__init__()
        self._v = ventana
        self._arr: Optional[QPoint] = None
        self.setFixedHeight(32)
        self.setStyleSheet(f"background:{acc};")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(10, 0, 4, 0)
        l = QLabel(titulo)
        l.setStyleSheet("color:#000;font-weight:bold;background:transparent;")
        x = QPushButton("✕")
        x.setFixedSize(28, 24)
        x.setCursor(Qt.CursorShape.PointingHandCursor)
        x.setStyleSheet("QPushButton{color:#000;background:transparent;border:none;font-size:14px;font-weight:bold;}"
                        "QPushButton:hover{background:#ff4d4d;color:#fff;border-radius:4px;}")
        x.clicked.connect(ventana.cerrar_animado)
        lay.addWidget(l)
        lay.addStretch(1)
        lay.addWidget(x)

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self._arr = e.globalPosition().toPoint() - self._v.frameGeometry().topLeft()

    def mouseMoveEvent(self, e):
        if self._arr is not None and not self._v.cerrando:
            self._v.move(e.globalPosition().toPoint() - self._arr)

    def mouseReleaseEvent(self, e):
        self._arr = None


class VentanaJuego(QWidget):
    """Marco de SovNode: barra con ✕, zoom-in al abrir, achique a 1 px al cerrar."""
    cerrado = pyqtSignal()
    MS_ABRIR = 380
    MS_CERRAR = 340
    ACENTO: Optional[str] = None
    _extra_alto = 0

    def _titulo_barra(self, nombre: str) -> str:
        return f"🎮 {nombre} — SovNode"

    def __init__(self, ruta: str, motor: str, lang: str = "Español", tema: Optional[dict] = None):
        super().__init__(None, Qt.WindowType.Window | Qt.WindowType.FramelessWindowHint)
        self.ruta = ruta
        self.motor = motor
        self.en = lang == "English"
        self.cerrando = False
        self._proc: Optional[subprocess.Popen] = None
        self._hwnd = 0
        self._incrustado = False
        self._intentos = 0
        self._anim = None
        self._anim2 = None
        self._ajeno = False
        acc = self.ACENTO or _t(tema, "accent", "#00e5ff")
        fg = _t(tema, "text", "#e6e6e6")
        bg = _t(tema, "bg", "#0b0d12")
        self.setStyleSheet(f"VentanaJuego{{background:{bg};border:2px solid {acc};}}")
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(2, 2, 2, 2)
        raiz.setSpacing(0)
        raiz.setSizeConstraint(QLayout.SizeConstraint.SetNoConstraint)
        self.setMinimumSize(1, 1)
        nombre = os.path.basename(ruta)
        self._barra = _BarraTitulo(self._titulo_barra(nombre), self, acc, fg)
        raiz.addWidget(self._barra)
        self._cont = QWidget()
        self._cont.setAttribute(Qt.WidgetAttribute.WA_NativeWindow, True)
        self._cont.setStyleSheet(f"background:{bg};")
        cl = QVBoxLayout(self._cont)
        self._msg = QLabel("Starting the game…" if self.en else "Iniciando el juego…")
        self._msg.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._msg.setWordWrap(True)
        self._msg.setStyleSheet(f"color:{fg};background:transparent;")
        cl.addWidget(self._msg)
        raiz.addWidget(self._cont, 1)
        self._web = None
        self._timer = QTimer(self)
        self._timer.setInterval(60)
        self._timer.timeout.connect(self._sondear)

    # ---- abrir
    def abrir(self) -> bool:
        """Lanza el juego y muestra el zoom-in. Devuelve False si no hay ventana que animar."""
        if self.motor == "html":
            return self._abrir_html()
        if self.motor == "consola" or not _W32.ok:
            self._lanzar(nueva_consola=(self.motor == "consola"))
            return False
        if self.motor == "ursina":      # los juegos 3D (Panda3D) no se incrustan bien: van en su propia ventana, sin marco
            self._lanzar()
            return False
        self._lanzar()
        if self._proc is None:
            return False
        self._zoom_in(880, 660)
        self._timer.start()
        QApplication.instance().aboutToQuit.connect(self._matar)
        return True

    def _lanzar(self, nueva_consola: bool = False) -> None:
        kw = {}
        if _WIN and nueva_consola:
            kw["creationflags"] = subprocess.CREATE_NEW_CONSOLE
        try:
            self._proc = subprocess.Popen([_python_exe(), self.ruta], cwd=os.path.dirname(self.ruta) or None, **kw)
        except Exception:
            self._proc = None

    def _abrir_html(self) -> bool:
        try:
            from PyQt6.QtWebEngineWidgets import QWebEngineView
            from PyQt6.QtCore import QUrl
        except Exception:
            webbrowser.open("file:///" + self.ruta.replace("\\", "/"))
            return False
        self._web = QWebEngineView()
        self._web.setUrl(QUrl.fromLocalFile(self.ruta))
        self._msg.hide()
        self._cont.layout().addWidget(self._web)
        self._zoom_in(900, 680)
        return True

    def _centro(self) -> QPoint:
        pantalla = QApplication.primaryScreen().availableGeometry()
        return pantalla.center()

    def _zoom_in(self, w: int, h: int) -> None:
        c = self._centro()
        fin = QRect(c.x() - w // 2, c.y() - h // 2, w, h)
        self.setGeometry(QRect(c.x(), c.y(), 1, 1))
        self.setWindowOpacity(0.0)
        self.show()
        self._animar(fin, 0.0, 1.0, self.MS_ABRIR, QEasingCurve.Type.OutCubic)

    def _animar(self, geo: QRect, o0: float, o1: float, ms: int, curva, al_terminar: Optional[Callable] = None) -> None:
        g = QParallelAnimationGroup(self)
        a1 = QPropertyAnimation(self, b"geometry")
        a1.setDuration(ms)
        a1.setStartValue(self.geometry())
        a1.setEndValue(geo)
        a1.setEasingCurve(curva)
        a2 = QPropertyAnimation(self, b"windowOpacity")
        a2.setDuration(ms)
        a2.setStartValue(o0)
        a2.setEndValue(o1)
        g.addAnimation(a1)
        g.addAnimation(a2)
        if al_terminar:
            g.finished.connect(al_terminar)
        self._anim = g
        g.start()

    # ---- sondeo: encontrar la ventana del juego e incrustarla
    def _sondear(self) -> None:
        if self.cerrando:
            return
        if self._proc is not None and self._proc.poll() is not None:
            self._timer.stop()
            self.cerrar_animado()  # el juego terminó solo: achicar y cerrar
            return
        if self._incrustado:
            if self._hwnd and not _W32.existe(self._hwnd):
                self._timer.stop()
                self.cerrar_animado()
            return
        self._intentos += 1
        h = _W32.buscar(self._proc.pid) if self._proc else 0
        if h:
            self._hwnd = h
            if self.motor == "ursina":  # Panda3D: no se incrusta de forma fiable
                self._timer.stop()
                self._modo_ajeno()
                return
            w, hh = _W32.tam_cliente(h)
            if _W32.incrustar(h, int(self._cont.winId()), w, hh):
                self._incrustado = True
                self._msg.hide()
                self._ajustar(w, hh)
            else:
                self._timer.stop()
                self._modo_ajeno()
        elif self._intentos > 400:  # ~24 s sin ventana
            self._timer.stop()
            self._msg.setText("The game did not open a window. Check its console/log." if self.en
                              else "El juego no abrió ninguna ventana. Revisa su consola o registro.")

    def _ajustar(self, w: int, h: int) -> None:
        total_w = w + 4
        total_h = h + self._barra.height() + 4 + self._extra_alto
        c = self.geometry().center()
        self._cont.setFixedSize(w, h)
        self._animar(QRect(c.x() - total_w // 2, c.y() - total_h // 2, total_w, total_h),
                     1.0, 1.0, 220, QEasingCurve.Type.OutCubic)

    def _modo_ajeno(self) -> None:
        """No se pudo incrustar (p. ej. Ursina): el juego queda en su propia ventana."""
        self._msg.setText(
            "This game runs in its own window (it can't be embedded). Close it with the ✕ here."
            if self.en else
            "Este juego corre en su propia ventana (no se puede incrustar). Ciérralo con la ✕ de aquí.")
        if self._hwnd and _W32.existe(self._hwnd):
            self._ajeno = True
            l, t, r, b = _W32.rect(self._hwnd)
            self._geo_ajena = (l, t, r - l, b - t)
            self._ajustar_junto(l, t, r - l, b - t)
            self._animar_ajena(True)
        self._timer.start()

    def _animar_ajena(self, entrando: bool) -> None:
        """Zoom-in / achique de la ventana del juego cuando no está incrustada."""
        from PyQt6.QtCore import QVariantAnimation
        if not self._hwnd or not _W32.existe(self._hwnd):
            return
        if not entrando:
            l, t, r, b = _W32.rect(self._hwnd)
            self._geo_ajena = (l, t, r - l, b - t)
        l, t, w, h = self._geo_ajena
        cx, cy = l + w // 2, t + h // 2
        a = QVariantAnimation(self)
        a.setDuration(self.MS_ABRIR if entrando else self.MS_CERRAR)
        a.setStartValue(0.0 if entrando else 1.0)
        a.setEndValue(1.0 if entrando else 0.0)
        a.setEasingCurve(QEasingCurve.Type.OutCubic if entrando else QEasingCurve.Type.InCubic)
        hw = self._hwnd

        def paso(v):
            v = float(v)
            ww, hh = max(1, int(w * v)), max(1, int(h * v))
            _W32.mover(hw, cx - ww // 2, cy - hh // 2, ww, hh)

        a.valueChanged.connect(paso)
        self._anim2 = a
        a.start()

    def _ajustar_junto(self, l: int, t: int, w: int, h: int) -> None:
        self.setGeometry(l, max(0, t - self._barra.height() - 4), w, 36)
        self._cont.hide()
        self.setFixedHeight(self._barra.height() + 4)
        self._incrustado = True  # el sondeo solo vigila que la ventana exista

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if self._incrustado and self._hwnd and not self.cerrando and self._cont.isVisible():
            w, h = self._cont.width(), self._cont.height()
            if w > 1 and h > 1:
                _W32.mover(self._hwnd, 0, 0, w, h)

    def mousePressEvent(self, e):
        super().mousePressEvent(e)
        if self._incrustado and self._hwnd:
            _W32.foco(self._hwnd)

    # ---- cerrar
    def cerrar_animado(self) -> None:
        if self.cerrando:
            return
        self.cerrando = True
        self._timer.stop()
        c = self.geometry().center()
        self._cont.setUpdatesEnabled(False)
        self.setMaximumSize(16777215, 16777215)
        self._cont.setMinimumSize(0, 0)
        self._cont.setMaximumSize(16777215, 16777215)
        if self._ajeno and self._hwnd and _W32.existe(self._hwnd):
            self._animar_ajena(False)
        self._animar(QRect(c.x(), c.y(), 1, 1), self.windowOpacity(), 0.0, self.MS_CERRAR,
                     QEasingCurve.Type.InCubic, self._fin_cierre)

    def _fin_cierre(self) -> None:
        self._matar()
        self.hide()
        self.cerrado.emit()
        self.deleteLater()

    def _matar(self) -> None:
        p, self._proc = self._proc, None
        if p is not None and p.poll() is None:
            try:
                p.terminate()
                p.wait(timeout=2)
            except Exception:
                try:
                    p.kill()
                except Exception:
                    pass

    def closeEvent(self, e):
        if not self.cerrando:
            e.ignore()
            self.cerrar_animado()
        else:
            e.accept()


# ------------------------------------------------- panel de preguntas (como Claude)
class PanelPreguntas(QFrame):
    """Una pregunta a la vez, encima del cuadro de texto: al elegir pasa a la siguiente, "Atrás" corrige la anterior.
    Aparece y desaparece con una transicion suave. Emite lo mismo que TarjetaAclaracion."""
    confirmado = pyqtSignal(list, list)
    omitido = pyqtSignal()

    def __init__(self, preguntas: List[Dict], lang: str = "Español", tema: Optional[dict] = None, parent=None,
                 texto_omitir: Optional[str] = None):
        super().__init__(parent)
        from PyQt6.QtWidgets import QGraphicsOpacityEffect
        self._qs = preguntas
        self._i = 0
        self._resp: List[int] = [-1] * len(preguntas)
        self._en = lang == "English"
        self._acc = _t(tema, "accent", "#00e5ff")
        self._fg = _t(tema, "text", "#e6e6e6")
        self._bg = _t(tema, "panel", _t(tema, "bg", "#14161c"))
        self._anim = None
        self._cerrando = False
        self.setObjectName("PanelPreguntas")
        self.setMaximumWidth(860)
        self.setStyleSheet(
            f"#PanelPreguntas{{background:{self._bg};border:1px solid rgba(255,255,255,40);border-radius:14px;}}"
            f"#PanelPreguntas QLabel{{color:{self._fg};background:transparent;}}"
            f"#PanelPreguntas QPushButton{{color:{self._fg};background:transparent;border:none;text-align:left;"
            f"padding:9px 12px;border-radius:9px;font-size:14px;}}"
            f"#PanelPreguntas QPushButton:hover{{background:rgba(255,255,255,22);}}"
            f"#PanelPreguntas QPushButton[sel='1']{{background:rgba(255,255,255,30);border:1px solid {self._acc};}}"
        )
        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(16, 12, 16, 10)
        raiz.setSpacing(6)
        cab = QHBoxLayout()
        self._titulo = QLabel("")
        self._titulo.setStyleSheet("font-weight:bold;font-size:15px;")
        self._paso = QLabel("")
        self._paso.setStyleSheet("color:#888;")
        x = QPushButton("✕")
        x.setFixedSize(26, 26)
        x.setCursor(Qt.CursorShape.PointingHandCursor)
        x.setStyleSheet("QPushButton{text-align:center;padding:0;}")
        x.clicked.connect(lambda: self.cerrar_suave(self.omitido.emit))
        cab.addWidget(self._titulo, 1)
        cab.addWidget(self._paso)
        cab.addWidget(x)
        raiz.addLayout(cab)
        self._cuerpo = QWidget()
        self._cl = QVBoxLayout(self._cuerpo)
        self._cl.setContentsMargins(0, 0, 0, 0)
        self._cl.setSpacing(2)
        self._ef = QGraphicsOpacityEffect(self._cuerpo)
        self._cuerpo.setGraphicsEffect(self._ef)
        raiz.addWidget(self._cuerpo)
        pie = QHBoxLayout()
        self._atras = QPushButton("← Back" if self._en else "← Atrás")
        self._atras.setCursor(Qt.CursorShape.PointingHandCursor)
        self._atras.clicked.connect(self._ir_atras)
        omitir = QPushButton(texto_omitir or ("Skip, you decide" if self._en else "Omitir, que decida SovNode"))
        omitir.setCursor(Qt.CursorShape.PointingHandCursor)
        omitir.setStyleSheet("QPushButton{color:#888;text-align:right;}")
        omitir.clicked.connect(lambda: self.cerrar_suave(self.omitido.emit))
        pie.addWidget(self._atras)
        pie.addStretch(1)
        pie.addWidget(omitir)
        raiz.addLayout(pie)
        self._llenar()

    # -- contenido
    def _llenar(self) -> None:
        while self._cl.count():
            it = self._cl.takeAt(0)
            w = it.widget()
            if w is not None:
                w.setParent(None)
                w.deleteLater()
        q = self._qs[self._i]
        self._titulo.setText(q["titulo"])
        self._paso.setText(f"{self._i + 1} / {len(self._qs)}" if len(self._qs) > 1 else "")
        self._atras.setVisible(self._i > 0)
        for k, (etiqueta, _ins) in enumerate(q["opciones"]):
            b = QPushButton(f"{k + 1}    {etiqueta}")
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setProperty("sel", "1" if self._resp[self._i] == k else "0")
            b.clicked.connect(lambda _c=False, kk=k: self._elegir(kk))
            self._cl.addWidget(b)

    def _transicion(self, cambio: Callable) -> None:
        a = QPropertyAnimation(self._ef, b"opacity", self)
        a.setDuration(110)
        a.setStartValue(1.0)
        a.setEndValue(0.0)

        def medio():
            cambio()
            b = QPropertyAnimation(self._ef, b"opacity", self)
            b.setDuration(170)
            b.setStartValue(0.0)
            b.setEndValue(1.0)
            self._anim = b
            b.start()

        a.finished.connect(medio)
        self._anim = a
        a.start()

    def _elegir(self, k: int) -> None:
        if self._cerrando:
            return
        self._resp[self._i] = k
        if self._i >= len(self._qs) - 1:
            self._llenar()  # muestra la marca de la ultima eleccion un instante
            QTimer.singleShot(220, self._terminar)
            return

        def sig():
            self._i += 1
            self._llenar()
        self._transicion(sig)

    def _ir_atras(self) -> None:
        if self._i <= 0 or self._cerrando:
            return

        def ant():
            self._i -= 1
            self._llenar()
        self._transicion(ant)

    def _terminar(self) -> None:
        ins: List[str] = []
        eti: List[str] = []
        for q, k in zip(self._qs, self._resp):
            if k >= 0:
                eti.append(q["opciones"][k][0])
                ins.append(q["opciones"][k][1])
        self.cerrar_suave(lambda: self.confirmado.emit(ins, eti))

    # -- aparecer / desaparecer suave
    def aparecer(self) -> None:
        self.adjustSize()
        alto = max(self.sizeHint().height(), 120)
        self.setMaximumHeight(0)
        a = QPropertyAnimation(self, b"maximumHeight", self)
        a.setDuration(260)
        a.setStartValue(0)
        a.setEndValue(alto + 20)
        a.setEasingCurve(QEasingCurve.Type.OutCubic)
        a.finished.connect(lambda: self.setMaximumHeight(16777215))
        self._ef.setOpacity(0.0)
        b = QPropertyAnimation(self._ef, b"opacity", self)
        b.setDuration(320)
        b.setStartValue(0.0)
        b.setEndValue(1.0)
        g = QParallelAnimationGroup(self)
        g.addAnimation(a)
        g.addAnimation(b)
        self._anim = g
        g.start()

    def cerrar_suave(self, despues: Optional[Callable] = None) -> None:
        if self._cerrando:
            return
        self._cerrando = True
        a = QPropertyAnimation(self, b"maximumHeight", self)
        a.setDuration(200)
        a.setStartValue(self.height())
        a.setEndValue(0)
        a.setEasingCurve(QEasingCurve.Type.InCubic)
        b = QPropertyAnimation(self._ef, b"opacity", self)
        b.setDuration(160)
        b.setStartValue(self._ef.opacity())
        b.setEndValue(0.0)
        g = QParallelAnimationGroup(self)
        g.addAnimation(a)
        g.addAnimation(b)
        if despues:
            g.finished.connect(despues)
        self._anim = g
        g.start()


# ------------------------------------------------------------ vista previa propia de SovNode
_ENGINE_OK: Optional[bool] = None


def webengine_disponible() -> bool:
    global _ENGINE_OK
    if _ENGINE_OK is None:
        try:
            from PyQt6.QtWebEngineWidgets import QWebEngineView  # noqa: F401
            _ENGINE_OK = True
        except Exception:
            _ENGINE_OK = False
    return _ENGINE_OK


class VentanaVista(VentanaJuego):
    """Ventana EXCLUSIVA de SovNode para ver y probar lo que crea (paginas HTML y archivos de texto), con su propio diseno
    (borde ambar, contrasta con el cian de SovNode), barra de herramientas (recargar, movil/tablet/escritorio, abrir en
    el navegador) y las mismas animaciones de zoom-in / achique a 1 px. Se recarga sola si el archivo cambia."""
    ACENTO = "#ffb454"
    _extra_alto = 38

    def _titulo_barra(self, nombre: str) -> str:
        return f"👁  VISTA PREVIA  ·  {nombre}"

    def __init__(self, ruta: str, motor: str, lang: str = "Español", tema: Optional[dict] = None):
        super().__init__(ruta, motor, lang, tema)
        self._mtime = self._mtime_actual()
        self._texto = None
        fg = _t(tema, "text", "#e6e6e6")
        tb = QFrame()
        tb.setFixedHeight(38)
        tb.setStyleSheet("background:#1b1710;")
        lay = QHBoxLayout(tb)
        lay.setContentsMargins(8, 4, 8, 4)
        lay.setSpacing(6)

        def boton(txt, tip, fn):
            b = QPushButton(txt)
            b.setToolTip(tip)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setStyleSheet("QPushButton{color:#ffb454;background:transparent;border:1px solid #6b4e1f;border-radius:8px;padding:3px 10px;}"
                            "QPushButton:hover{background:#ffb454;color:#1b1710;}")
            b.clicked.connect(fn)
            lay.addWidget(b)
            return b
        boton("↻", "Recargar" if not self.en else "Reload", self._recargar)
        if motor == "html":
            boton("📱", "Móvil" if not self.en else "Phone", lambda: self._dispositivo(390, 720))
            boton("📟", "Tablet", lambda: self._dispositivo(820, 760))
            boton("🖥", "Escritorio" if not self.en else "Desktop", lambda: self._dispositivo(1100, 720))
        lay.addStretch(1)
        etiqueta = QLabel("local · sin internet necesario" if not self.en else "local view")
        etiqueta.setStyleSheet("color:#8a7a5a;font-size:11px;background:transparent;")
        lay.addWidget(etiqueta)
        if motor == "html":
            boton("🌐", "Abrir en el navegador" if not self.en else "Open in browser", self._abrir_navegador)
        self.layout().insertWidget(1, tb)
        self._tb = tb
        self._vig = QTimer(self)
        self._vig.setInterval(900)
        self._vig.timeout.connect(self._vigilar)

    # -- utilidades
    def _mtime_actual(self) -> float:
        try:
            return os.path.getmtime(self.ruta)
        except OSError:
            return 0.0

    def _vigilar(self) -> None:
        m = self._mtime_actual()
        if m and m != self._mtime and not self.cerrando:
            self._mtime = m
            self._recargar()

    def _abrir_navegador(self) -> None:
        webbrowser.open("file:///" + self.ruta.replace("\\", "/"))

    def _recargar(self) -> None:
        try:
            if self._web is not None and hasattr(self._web, "reload"):
                self._web.reload()
            elif self._texto is not None:
                self._texto.setPlainText(self._leer_texto())
        except Exception:
            pass

    def _leer_texto(self) -> str:
        try:
            return open(self.ruta, encoding="utf-8", errors="replace").read(300000)
        except OSError as e:
            return f"No se pudo leer el archivo: {e}"

    def _dispositivo(self, w: int, h: int) -> None:
        if self.cerrando:
            return
        pant = QApplication.primaryScreen().availableGeometry()
        w = min(w, pant.width() - 60)
        h = min(h, pant.height() - 60 - self._barra.height() - self._extra_alto)
        self._cont.setFixedSize(w, h)
        self._ajustar(w, h)

    # -- abrir
    def abrir(self) -> bool:
        if self.motor == "html":
            if webengine_disponible():
                from PyQt6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile
                from PyQt6.QtWebEngineWidgets import QWebEngineView
                from PyQt6.QtCore import QUrl
                self._perfil = QWebEngineProfile(self)          # sin nombre = efimero: no guarda cookies ni cache
                self._web = QWebEngineView()
                self._web.setPage(QWebEnginePage(self._perfil, self._web))
                try:   # las paginas locales (file://) cargan librerias por CDN (three.js...) y pueden usar WebGL
                    from PyQt6.QtWebEngineCore import QWebEngineSettings as _QWS
                    _st = self._web.settings()
                    _st.setAttribute(_QWS.WebAttribute.LocalContentCanAccessRemoteUrls, True)
                    _st.setAttribute(_QWS.WebAttribute.WebGLEnabled, True)
                    _st.setAttribute(_QWS.WebAttribute.Accelerated2dCanvasEnabled, True)
                except Exception:
                    pass
                self._web.setUrl(QUrl.fromLocalFile(self.ruta))
                self._msg.hide()
                self._cont.layout().addWidget(self._web)
                self._zoom_in(1000, 720 + self._extra_alto)
                self._vig.start()
            else:
                self._sin_motor()
            return True
        # texto
        from PyQt6.QtWidgets import QPlainTextEdit
        self._texto = QPlainTextEdit()
        self._texto.setReadOnly(True)
        self._texto.setPlainText(self._leer_texto())
        self._texto.setStyleSheet("background:#0b0d12;color:#e6e6e6;font-family:Consolas,monospace;font-size:13px;border:none;")
        self._msg.hide()
        self._cont.layout().addWidget(self._texto)
        self._zoom_in(900, 640 + self._extra_alto)
        self._vig.start()
        return True

    def _sin_motor(self) -> None:
        cmd = "pip install PyQt6-WebEngine"
        self._msg.setText(
            ("To view pages INSIDE SovNode, install the web view once:\n\n    " + cmd + "\n\nthen restart SovNode. Meanwhile you can open it in your browser.")
            if self.en else
            ("Para ver páginas DENTRO de SovNode, instala una vez el motor web:\n\n    " + cmd + "\n\ny reinicia SovNode. Mientras tanto puedes abrirla en tu navegador."))
        fila = QHBoxLayout()
        b1 = QPushButton("Copiar comando" if not self.en else "Copy command")
        b2 = QPushButton("Abrir en el navegador" if not self.en else "Open in browser")
        for b in (b1, b2):
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setStyleSheet("QPushButton{color:#1b1710;background:#ffb454;border:none;border-radius:8px;padding:8px 14px;font-weight:bold;}")
            fila.addWidget(b)
        b1.clicked.connect(lambda: QApplication.clipboard().setText(cmd))
        b2.clicked.connect(self._abrir_navegador)
        self._cont.layout().addLayout(fila)
        self._zoom_in(700, 340 + self._extra_alto)

    def _fin_cierre(self) -> None:
        self._vig.stop()
        if self._web is not None:
            self._web.setParent(None)
            self._web.deleteLater()
            self._web = None
        super()._fin_cierre()
