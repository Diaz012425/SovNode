"""
progreso_panel.py - Panel "Progreso" de SovNode (2-dic-2026, pedido del usuario: "como el de Cowork").

Un boton arriba a la derecha (icono de lista + cuantas salidas hay) abre un panel flotante con:
  * En curso: los pasos en vivo del pedido actual (Direccion > Escribiendo > Revision Python > Arreglos > Guardado).
  * Salidas: los archivos que SovNode creo o cambio en esta sesion (clic = abrir; clic derecho = abrir carpeta / copiar ruta).
  * Usado en esta sesion: archivos adjuntos, busquedas web y carpetas conectadas.

Solo MUESTRA datos: la ventana se los pasa con agregar_salida / agregar_adjunto / agregar_busqueda / set_carpetas
y una funcion que devuelve los pasos en vivo. No toca la generacion. La sesion = desde que se abrio SovNode.
"""
import os
import sys
import subprocess
import time
from typing import Callable, Dict, List, Optional, Tuple

from PyQt6.QtCore import QObject, QPointF, QRectF, QSize, Qt, QTimer, QUrl, pyqtSignal
from PyQt6.QtGui import QColor, QDesktopServices, QFontMetrics, QGuiApplication, QIcon, QPainter, QPainterPath, QPen, QPixmap
from PyQt6.QtWidgets import (QApplication, QFrame, QHBoxLayout, QLabel, QMenu, QScrollArea, QSizePolicy, QToolButton,
                             QVBoxLayout, QWidget)

_DEF = dict(bg="#171717", card="#1F1F1F", border="#2A2A2A", text="#E8E8E8", secondary="#8E8E8E", accent="#2EC5E0",
            danger="#E5605F", success="#4CC38A", input="#212121")

TXT = {
    "Español": {"titulo": "Progreso", "curso": "En curso", "salidas": "Salidas", "usado": "Usado en esta sesión",
                "vacio": "Todavía no hay salidas en esta sesión.", "nada_curso": "Nada en curso.",
                "adjuntos": "Archivos adjuntos", "busquedas": "Búsqueda web", "carpetas": "Carpetas",
                "n_busq": "{} búsqueda(s)", "n_carp": "{} carpeta(s)", "activa": "activa", "abrir": "Abrir",
                "abrir_carpeta": "Abrir carpeta", "copiar": "Copiar ruta", "mas": "y {} más", "editado": "editado",
                "ninguna_carpeta": "Ninguna carpeta conectada", "anadir": "Añadir carpeta…", "escribir": "Escribir archivos en la carpeta activa",
                "ninguno": "ninguno", "quitar": "Quitar esta carpeta", "tip_activar": "Clic: los archivos nuevos se guardan en esta carpeta",
                "tip_boton": "Progreso: lo que SovNode está haciendo y los archivos que creó"},
    "English": {"titulo": "Progress", "curso": "In progress", "salidas": "Outputs", "usado": "Used in this session",
                "vacio": "No outputs in this session yet.", "nada_curso": "Nothing running.",
                "adjuntos": "Attached files", "busquedas": "Web search", "carpetas": "Folders",
                "n_busq": "{} search(es)", "n_carp": "{} folder(s)", "activa": "active", "abrir": "Open",
                "abrir_carpeta": "Open folder", "copiar": "Copy path", "mas": "and {} more", "editado": "edited",
                "ninguna_carpeta": "No folder connected", "anadir": "Add folder…", "escribir": "Write files in the active folder",
                "ninguno": "none", "quitar": "Remove this folder", "tip_activar": "Click: new files are saved in this folder",
                "tip_boton": "Progress: what SovNode is doing and the files it created"},
}

_IMG = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".svg", ".ico"}
_CODE = {".py", ".js", ".ts", ".html", ".htm", ".css", ".json", ".java", ".c", ".cpp", ".cs", ".go", ".rs", ".lua", ".sh", ".bat", ".ps1", ".sql"}
_DOC = {".md", ".txt", ".pdf", ".docx", ".doc", ".csv", ".xlsx", ".pptx", ".rtf"}


def _rgba(c: str, a: float) -> str:
    q = QColor(c)
    return "rgba(%d,%d,%d,%.2f)" % (q.red(), q.green(), q.blue(), a)


def _tok(theme: Optional[Dict[str, str]]) -> Dict[str, str]:
    d = dict(_DEF)
    d.update({k: v for k, v in (theme or {}).items() if isinstance(v, str)})
    return d


def icono(kind: str, color: str, size: int = 16) -> QPixmap:
    """Iconos de linea dibujados a mano (mismo trazo que la barra de titulo)."""
    pm = QPixmap(size * 2, size * 2)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    pen = QPen(QColor(color), 1.6)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)
    p.scale(size * 2 / 18.0, size * 2 / 18.0)
    L = lambda a, b, c, d: p.drawLine(QPointF(a, b), QPointF(c, d))
    if kind == "lista":
        for y in (5, 9, 13):
            p.drawPoint(QPointF(4, y)); L(7, y, 14.5, y)
    elif kind == "imagen":
        p.drawRoundedRect(QRectF(2.5, 3.5, 13, 11), 2, 2)
        p.drawEllipse(QPointF(6.5, 7.5), 1.2, 1.2)
        L(3.5, 13.5, 7.5, 9.5); L(7.5, 9.5, 10, 12); L(10, 12, 12, 10); L(12, 10, 15, 13)
    elif kind == "codigo":
        L(6.5, 5, 3, 9); L(3, 9, 6.5, 13); L(11.5, 5, 15, 9); L(15, 9, 11.5, 13); L(10, 4, 8, 14)
    elif kind == "doc":
        path = QPainterPath(); path.moveTo(4, 2.5); path.lineTo(11, 2.5); path.lineTo(14, 5.5); path.lineTo(14, 15.5); path.lineTo(4, 15.5); path.closeSubpath()
        p.drawPath(path); L(6.5, 8, 11.5, 8); L(6.5, 10.5, 11.5, 10.5); L(6.5, 13, 9.5, 13)
    elif kind == "clip":
        path = QPainterPath(); path.moveTo(12, 6); path.lineTo(7, 11); path.cubicTo(5.5, 12.5, 7.5, 14.5, 9, 13); path.lineTo(14, 8)
        path.cubicTo(16.5, 5.5, 13, 2, 10.5, 4.5); path.lineTo(5, 10); path.cubicTo(1.5, 13.5, 6.5, 18.5, 10, 15); path.lineTo(14, 11)
        p.drawPath(path)
    elif kind == "globo":
        p.drawEllipse(QPointF(9, 9), 6.5, 6.5); p.drawEllipse(QPointF(9, 9), 2.8, 6.5); L(2.5, 9, 15.5, 9)
    elif kind == "carpeta":
        path = QPainterPath(); path.moveTo(2.5, 5); path.lineTo(7, 5); path.lineTo(8.5, 6.5); path.lineTo(15.5, 6.5); path.lineTo(15.5, 14); path.lineTo(2.5, 14); path.closeSubpath()
        p.drawPath(path)
    elif kind == "ok":
        L(4, 9.5, 7.5, 13); L(7.5, 13, 14, 5)
    elif kind == "error":
        L(5, 5, 13, 13); L(13, 5, 5, 13)
    elif kind == "salto":
        L(5, 9, 13, 9)
    elif kind == "pend":
        p.drawEllipse(QPointF(9, 9), 4, 4)
    elif kind == "act":
        p.drawArc(QRectF(4, 4, 10, 10), 90 * 16, -270 * 16)
    elif kind == "cerrar":
        L(4.5, 4.5, 13.5, 13.5); L(13.5, 4.5, 4.5, 13.5)
    elif kind == "mas":
        L(9, 4, 9, 14); L(4, 9, 14, 9)
    elif kind == "flecha":
        L(7, 5, 11, 9); L(11, 9, 7, 13)
    else:   # archivo
        path = QPainterPath(); path.moveTo(4, 2.5); path.lineTo(11, 2.5); path.lineTo(14, 5.5); path.lineTo(14, 15.5); path.lineTo(4, 15.5); path.closeSubpath()
        p.drawPath(path)
    p.end()
    pm.setDevicePixelRatio(2.0)
    return pm


def tipo_archivo(ruta: str) -> str:
    ext = os.path.splitext(ruta)[1].lower()
    if ext in _IMG:
        return "imagen"
    if ext in _CODE:
        return "codigo"
    if ext in _DOC:
        return "doc"
    return "archivo"


def nombre_bonito(ruta: str) -> str:
    """'kit_arte_6_estilos.png' -> 'Kit arte 6 estilos' (como en Cowork)."""
    b = os.path.splitext(os.path.basename(ruta))[0].replace("_", " ").replace("-", " ").strip()
    return (b[:1].upper() + b[1:]) if b else os.path.basename(ruta)


def abrir_carpeta(ruta: str) -> None:
    try:
        if sys.platform.startswith("win") and os.path.exists(ruta):
            subprocess.Popen(["explorer", "/select,", os.path.normpath(ruta)])
        else:
            QDesktopServices.openUrl(QUrl.fromLocalFile(os.path.dirname(ruta) or ruta))
    except Exception:
        pass


class _Fila(QFrame):
    """Una fila: icono | texto (recortado) | etiqueta a la derecha. Opcional: clic y menu contextual."""
    clicked = pyqtSignal()

    def __init__(self, kind: str, texto: str, derecha: str, t: Dict[str, str], tip: str = "", clicable: bool = False, parent=None):
        super().__init__(parent)
        self.setObjectName("progFila")
        self._clic = clicable
        lay = QHBoxLayout(self)
        lay.setContentsMargins(8, 5, 8, 5)
        lay.setSpacing(10)
        self.ico = QLabel()
        self.ico.setFixedSize(18, 18)
        self.ico.setPixmap(icono(kind, t["secondary"], 16))
        lay.addWidget(self.ico)
        self.lbl = QLabel()
        self.lbl.setObjectName("progFilaTexto")
        self.lbl.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.lbl.setMinimumWidth(0)
        self._texto = texto
        lay.addWidget(self.lbl, 1)
        self.der = QLabel(derecha)
        self.der.setObjectName("progFilaDer")
        lay.addWidget(self.der)
        if tip:
            self.setToolTip(tip)
        if clicable:
            self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._ajustar()

    def _ajustar(self):
        fm = QFontMetrics(self.lbl.font())
        self.lbl.setText(fm.elidedText(self._texto, Qt.TextElideMode.ElideRight, max(40, self.lbl.width())))

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._ajustar()

    def mouseReleaseEvent(self, e):
        if self._clic and e.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mouseReleaseEvent(e)


class PanelProgreso(QFrame):
    """Panel flotante (se cierra al hacer clic fuera). Llamar mostrar_bajo(boton) para abrirlo."""
    cambio = pyqtSignal(int)   # cuantas salidas hay (para el numero del boton)
    activar_carpeta = pyqtSignal(str)
    quitar_carpeta = pyqtSignal(str)
    anadir_carpeta = pyqtSignal()
    modo_workspace = pyqtSignal(bool)

    MAX_SALIDAS_VISIBLES = 12

    def __init__(self, parent: Optional[QWidget] = None, idioma: str = "Español"):
        super().__init__(parent, Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint | Qt.WindowType.NoDropShadowWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setObjectName("panelProgresoVentana")
        self.idioma = idioma if idioma in TXT else "Español"
        self.t = _tok(None)
        self.salidas: List[Dict[str, str]] = []      # [{ruta, accion}] la mas reciente primero
        self.adjuntos: List[Tuple[str, str]] = []    # [(nombre, ruta)]
        self.busquedas: List[str] = []
        self.carpetas: List[str] = []
        self.carpeta_activa: str = ""
        self.fuente_pasos: Optional[Callable[[], Optional[List[Tuple[str, str, str]]]]] = None
        self.setFixedWidth(340)

        fuera = QVBoxLayout(self)
        fuera.setContentsMargins(0, 0, 0, 0)
        self.caja = QFrame()
        self.caja.setObjectName("panelProgreso")
        fuera.addWidget(self.caja)
        lay = QVBoxLayout(self.caja)
        lay.setContentsMargins(14, 12, 14, 14)
        lay.setSpacing(6)

        cab = QHBoxLayout()
        self.lbl_titulo = QLabel()
        self.lbl_titulo.setObjectName("progTitulo")
        cab.addWidget(self.lbl_titulo)
        cab.addStretch(1)
        self.btn_cerrar = QToolButton()
        self.btn_cerrar.setObjectName("progCerrar")
        self.btn_cerrar.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_cerrar.clicked.connect(self.hide)
        cab.addWidget(self.btn_cerrar)
        lay.addLayout(cab)
        lay.addWidget(self._linea())

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.cuerpo = QWidget()
        self.cuerpo.setObjectName("progCuerpo")
        self.cl = QVBoxLayout(self.cuerpo)
        self.cl.setContentsMargins(0, 0, 0, 0)
        self.cl.setSpacing(2)
        self.scroll.setWidget(self.cuerpo)
        lay.addWidget(self.scroll, 1)

        self.timer = QTimer(self)
        self.timer.setInterval(400)
        self.timer.timeout.connect(self._tic_pasos)
        self._firma_pasos = None
        self.apply_theme(None)

    # ------------------------------------------------------------------ datos
    def agregar_salida(self, ruta: str, accion: str = "escrito") -> None:
        ruta = os.path.normpath(str(ruta or ""))
        if not ruta or ruta == ".":
            return
        self.salidas = [s for s in self.salidas if os.path.normcase(s["ruta"]) != os.path.normcase(ruta)]
        self.salidas.insert(0, {"ruta": ruta, "accion": accion})
        self.cambio.emit(len(self.salidas))
        self._rehacer_si_visible()

    def agregar_adjunto(self, nombre: str, ruta: str = "") -> None:
        nombre = str(nombre or os.path.basename(ruta or "") or "?")
        if (nombre, ruta) not in self.adjuntos:
            self.adjuntos.append((nombre, ruta))
            self._rehacer_si_visible()

    def agregar_busqueda(self, consulta: str) -> None:
        q = " ".join(str(consulta or "").split())[:120]
        if q:
            self.busquedas.append(q)
            self._rehacer_si_visible()

    def set_carpetas(self, carpetas: List[str], activa: str = "", modo_on: Optional[bool] = None) -> None:
        self.carpetas = [str(c) for c in (carpetas or [])]
        self.carpeta_activa = str(activa or "")
        if modo_on is not None:
            self.modo_on = bool(modo_on)
        self._rehacer_si_visible()

    def set_idioma(self, idioma: str) -> None:
        self.idioma = idioma if idioma in TXT else "Español"
        self._rehacer_si_visible()

    def reiniciar(self) -> None:
        self.salidas, self.adjuntos, self.busquedas = [], [], []
        self.cambio.emit(0)
        self._rehacer_si_visible()

    # ------------------------------------------------------------------ vista
    def _x(self, k: str) -> str:
        return TXT.get(self.idioma, TXT["Español"])[k]

    def _linea(self) -> QFrame:
        f = QFrame()
        f.setObjectName("progLinea")
        f.setFixedHeight(1)
        return f

    def _seccion(self, texto: str) -> QLabel:
        l = QLabel(texto)
        l.setObjectName("progSeccion")
        return l

    def _limpiar(self):
        while self.cl.count():
            it = self.cl.takeAt(0)
            w = it.widget()
            if w is not None:
                w.hide()              # se quita YA (si no, la fila vieja se sigue pintando encima hasta el proximo ciclo)
                w.setParent(None)
                w.deleteLater()

    def _pasos(self) -> Optional[List[Tuple[str, str, str]]]:
        if self.fuente_pasos is None:
            return None
        try:
            return self.fuente_pasos()
        except Exception:
            return None

    def _firma(self, pasos):
        """Firma de la estructura de los pasos SIN los segundos (asi el reloj no reconstruye todo el panel)."""
        if not pasos:
            return "none"
        return repr([(e, n, d.rsplit(" · ", 1)[0] if d.endswith("s") and d[:-1].rsplit(" ", 1)[-1].isdigit() else d) for e, n, d in pasos])

    def rehacer(self) -> None:
        t = self.t
        self.lbl_titulo.setText(self._x("titulo"))
        self._limpiar()
        self._filas_pasos = []
        # En curso (siempre visible)
        pasos = self._pasos()
        self._firma_pasos = self._firma(pasos)
        self.cl.addWidget(self._seccion(self._x("curso")))
        if not pasos:
            v = QLabel(self._x("nada_curso"))
            v.setObjectName("progVacio")
            self.cl.addWidget(v)
        for estado, nombre, detalle in (pasos or []):
            f = _Fila(estado if estado in ("ok", "error", "salto", "pend", "act") else "pend", nombre, detalle, t)
            col = {"ok": t["success"], "error": t["danger"], "act": t["accent"]}.get(estado, t["secondary"])
            f.ico.setPixmap(icono(estado, col, 16))
            if estado == "pend":
                f.lbl.setStyleSheet("color:%s;" % t["secondary"])
            self.cl.addWidget(f)
            self._filas_pasos.append(f)
        self.cl.addSpacing(6)
        self.cl.addWidget(self._linea())
        self.cl.addSpacing(4)
        # Salidas (siempre visible)
        self.cl.addWidget(self._seccion(self._x("salidas")))
        if not self.salidas:
            v = QLabel(self._x("vacio"))
            v.setObjectName("progVacio")
            v.setWordWrap(True)
            self.cl.addWidget(v)
        for s in self.salidas[:self.MAX_SALIDAS_VISIBLES]:
            ruta = s["ruta"]
            ext = os.path.splitext(ruta)[1][1:].upper() or "—"
            f = _Fila(tipo_archivo(ruta), nombre_bonito(ruta), ext, t, tip=ruta + ("  (%s)" % self._x("editado") if s.get("accion") == "editado" else ""), clicable=True)
            f.clicked.connect(lambda r=ruta: self._abrir(r))
            f.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
            f.customContextMenuRequested.connect(lambda pos, r=ruta, w=f: self._menu(r, w.mapToGlobal(pos)))
            self.cl.addWidget(f)
        if len(self.salidas) > self.MAX_SALIDAS_VISIBLES:
            m = QLabel(self._x("mas").format(len(self.salidas) - self.MAX_SALIDAS_VISIBLES))
            m.setObjectName("progVacio")
            m.setToolTip("\n".join(s["ruta"] for s in self.salidas[self.MAX_SALIDAS_VISIBLES:]))
            self.cl.addWidget(m)
        # Usado en esta sesion (siempre visible): carpetas (con activa, quitar, anadir y modo), adjuntos y busquedas
        self.cl.addSpacing(6)
        self.cl.addWidget(self._linea())
        self.cl.addSpacing(4)
        self.cl.addWidget(self._seccion(self._x("usado")))
        if not self.carpetas:
            self.cl.addWidget(_Fila("carpeta", self._x("ninguna_carpeta"), "", t))
        for c in self.carpetas:
            es_act = os.path.normcase(os.path.normpath(c)) == os.path.normcase(os.path.normpath(self.carpeta_activa)) if self.carpeta_activa else False
            f = _Fila("carpeta", os.path.basename(os.path.normpath(c)) or c, self._x("activa") if es_act else "", t,
                      tip=c + ("" if es_act else "\n" + self._x("tip_activar")), clicable=not es_act)
            if es_act:
                f.ico.setPixmap(icono("carpeta", t["accent"], 16))
                f.der.setStyleSheet("color:%s;" % t["accent"])
            else:
                f.clicked.connect(lambda r=c: self.activar_carpeta.emit(r))
            bq = QToolButton()
            bq.setObjectName("progCerrar")
            bq.setIcon(QIcon(icono("cerrar", t["secondary"], 12)))
            bq.setIconSize(QSize(12, 12))
            bq.setToolTip(self._x("quitar"))
            bq.setCursor(Qt.CursorShape.PointingHandCursor)
            bq.clicked.connect(lambda _=False, r=c: self.quitar_carpeta.emit(r))
            f.layout().addWidget(bq)
            self.cl.addWidget(f)
        fa = _Fila("mas", self._x("anadir"), "", t, clicable=True)
        fa.clicked.connect(self.anadir_carpeta.emit)
        self.cl.addWidget(fa)
        on = bool(getattr(self, "modo_on", False))
        fm = _Fila("ok" if on else "pend", self._x("escribir"), "ON" if on else "OFF", t, clicable=True)
        fm.ico.setPixmap(icono("ok" if on else "pend", t["accent"] if on else t["secondary"], 16))
        fm.der.setStyleSheet("color:%s;" % (t["accent"] if on else t["secondary"]))
        fm.clicked.connect(lambda: self.modo_workspace.emit(not bool(getattr(self, "modo_on", False))))
        self.cl.addWidget(fm)
        der = self._x("ninguno")
        if self.adjuntos:
            der = self.adjuntos[-1][0]
            der = (der[:16] + "…") if len(der) > 17 else der
            if len(self.adjuntos) > 1:
                der += " +%d" % (len(self.adjuntos) - 1)
        self.cl.addWidget(_Fila("clip", self._x("adjuntos"), der, t, tip="\n".join(n for n, _ in self.adjuntos)))
        self.cl.addWidget(_Fila("globo", self._x("busquedas"), self._x("n_busq").format(len(self.busquedas)), t,
                                tip="\n".join(self.busquedas[-15:])))
        self.cl.addStretch(1)
        self._ajustar_alto()
        QTimer.singleShot(0, self._ajustar_alto)

    def _ajustar_alto(self):
        """Alto = todo el contenido (para que el panel salga COMPLETO), con tope del 85% de la pantalla."""
        self.cl.activate()
        h = 0
        for i in range(self.cl.count()):
            it = self.cl.itemAt(i)
            w = it.widget()
            if w is not None:
                h += max(w.sizeHint().height(), w.minimumSizeHint().height())
            elif it.spacerItem() is not None:
                h += it.spacerItem().sizeHint().height()
            h += self.cl.spacing()
        h += 76   # cabecera, linea y margenes
        scr = QGuiApplication.primaryScreen()
        tope = int(scr.availableGeometry().height() * 0.85) if scr else 800
        self.setFixedHeight(max(200, min(tope, h)))

    def _rehacer_si_visible(self):
        if self.isVisible():
            self.rehacer()

    def _tic_pasos(self):
        if not self.isVisible():
            return
        pasos = self._pasos()
        if self._firma(pasos) != self._firma_pasos:
            self.rehacer()
            return
        for f, (_e, _n, det) in zip(getattr(self, "_filas_pasos", []), pasos or []):   # solo el reloj: se actualiza en su lugar
            if f.der.text() != det:
                f.der.setText(det)

    def _abrir(self, ruta: str):
        if os.path.exists(ruta):
            QDesktopServices.openUrl(QUrl.fromLocalFile(ruta))
        else:
            abrir_carpeta(ruta)

    def _menu(self, ruta: str, pos):
        m = QMenu(self)
        m.addAction(self._x("abrir"), lambda: self._abrir(ruta))
        m.addAction(self._x("abrir_carpeta"), lambda: abrir_carpeta(ruta))
        m.addAction(self._x("copiar"), lambda: QApplication.clipboard().setText(ruta))
        m.exec(pos)

    def mostrar_bajo(self, boton: QWidget) -> None:
        self.rehacer()
        g = boton.mapToGlobal(boton.rect().bottomRight())
        x = g.x() - self.width()
        scr = QGuiApplication.screenAt(g) or QGuiApplication.primaryScreen()
        if scr:
            x = max(scr.availableGeometry().left() + 8, x)
        self.move(x, g.y() + 6)
        self.show()
        self.raise_()
        self.timer.start()

    def hideEvent(self, e):
        self.timer.stop()
        self.oculto_en = time.time()   # el clic en el boton que lo cierra no debe volver a abrirlo
        super().hideEvent(e)

    def alternar(self, boton: QWidget) -> None:
        if self.isVisible():
            self.hide()
        elif time.time() - getattr(self, "oculto_en", 0.0) > 0.25:
            self.mostrar_bajo(boton)

    def apply_theme(self, theme: Optional[Dict[str, str]]) -> None:
        t = self.t = _tok(theme)
        self.btn_cerrar.setIcon(QIcon(icono("cerrar", t["secondary"], 16)))
        self.btn_cerrar.setIconSize(QSize(16, 16))
        self.setStyleSheet(
            "QFrame#panelProgreso {{ background:{card}; border:1px solid {border}; border-radius:14px; }}"
            "QFrame#panelProgreso QLabel {{ background:transparent; border:none; }}"
            "QFrame#panelProgreso QScrollArea, QFrame#panelProgreso QScrollArea > QWidget > QWidget {{ background:transparent; border:none; }}"
            "QLabel#progTitulo {{ color:{text}; font-size:14px; font-weight:600; }}"
            "QLabel#progSeccion {{ color:{secondary}; font-size:12px; padding:6px 8px 4px 8px; }}"
            "QLabel#progVacio {{ color:{secondary}; font-size:12px; padding:4px 8px; }}"
            "QLabel#progFilaTexto {{ color:{text}; font-size:13px; }}"
            "QLabel#progFilaDer {{ color:{secondary}; font-size:11px; }}"
            "QFrame#progFila {{ border-radius:8px; background:transparent; }}"
            "QFrame#progFila:hover {{ background:{hover}; }}"
            "QFrame#progLinea {{ background:{border}; border:none; }}"
            "QWidget#progCuerpo {{ background:transparent; }}"
            "QScrollArea {{ background:transparent; }}"
            "QToolButton#progCerrar {{ border:none; padding:4px; border-radius:6px; background:transparent; }}"
            "QToolButton#progCerrar:hover {{ background:{hover}; }}"
            .format(hover=_rgba(t["text"], 0.08), **t))
        self._rehacer_si_visible()


class BotonProgreso(QToolButton):
    """Icono de lista + numero de salidas (como el de Cowork). Va en la barra de titulo."""

    def __init__(self, parent=None, idioma: str = "Español"):
        super().__init__(parent)
        self.setObjectName("botonProgreso")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.setFixedHeight(30)
        self.t = _tok(None)
        self.n = 0
        self.set_idioma(idioma)
        self.apply_theme(None)

    def set_idioma(self, idioma: str) -> None:
        self.setToolTip(TXT.get(idioma, TXT["Español"])["tip_boton"])

    def set_numero(self, n: int) -> None:
        self.n = int(n or 0)
        self.setText((" %d" % self.n) if self.n else "")

    def apply_theme(self, theme: Optional[Dict[str, str]]) -> None:
        t = self.t = _tok(theme)
        self.setIcon(QIcon(icono("lista", t["text"], 16)))
        self.setIconSize(QSize(16, 16))
        self.setStyleSheet(
            "QToolButton#botonProgreso {{ color:{text}; border:none; border-radius:8px; padding:3px 8px; background:transparent; font-size:12px; }}"
            "QToolButton#botonProgreso:hover {{ background:{hover}; }}".format(hover=_rgba(t["text"], 0.12), **t))
        self.set_numero(self.n)


class PuenteEventos(QObject):
    """Recibe avisos de sesion_eventos desde cualquier hilo y los pasa a la ventana por senal (hilo de la interfaz)."""
    evento = pyqtSignal(str, object)

    def emitir(self, tipo: str, datos: dict) -> None:
        try:
            self.evento.emit(str(tipo), dict(datos or {}))
        except Exception:
            pass
