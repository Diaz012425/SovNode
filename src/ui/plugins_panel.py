# -*- coding: utf-8 -*-
"""plugins_panel.py -- Pantalla "Plugins" de SovNode (v2, 4-dic-2026).

Como el directorio de plugins de Claude: tus plugins (con interruptor), un catalogo con logos y sello de oficial, y "Agregar" desde
GitHub o un .zip. Instala plugins en el formato REAL de Claude (skills/*/SKILL.md) y tambien el formato propio de SovNode.
Solo dibuja: la logica esta en core/plugins_sov.py. Nunca ejecuta codigo de un plugin."""
from __future__ import annotations

import hashlib
import webbrowser
from typing import Dict, List, Optional

from PyQt6.QtCore import QRectF, QThread, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QPainter, QPainterPath, QPixmap
from PyQt6.QtWidgets import (QCheckBox, QDialog, QFileDialog, QFrame, QGridLayout, QHBoxLayout, QInputDialog, QLabel,
                             QLineEdit, QMenu, QMessageBox, QPushButton, QScrollArea, QVBoxLayout, QWidget)

import plugins_sov as P

try:
    import ajustes_ui as AJ
except Exception:  # la pantalla funciona igual, con casillas normales
    AJ = None


def _c(t: Optional[dict], k: str, d: str) -> str:
    try:
        return str((t or {}).get(k) or d)
    except Exception:
        return d


_VIVAS: List["_Tarea"] = []   # hilos sin padre: si la ventana se cierra a mitad de una descarga, el hilo termina tranquilo


class _Tarea(QThread):
    """Descargas y logos en segundo plano (la ventana no se congela)."""
    listo = pyqtSignal(object)

    def __init__(self, fn, parent=None):
        super().__init__(None)
        self.fn = fn
        _VIVAS.append(self)
        self.finished.connect(lambda: _VIVAS.remove(self) if self in _VIVAS else None)

    def run(self) -> None:
        try:
            r = self.fn()
        except Exception as e:
            r = e
        self.listo.emit(r)


# ------------------------------------------------------------------------------------------ logo
def _monograma(texto: str, lado: int, radio: float) -> QPixmap:
    h = int(hashlib.md5(texto.lower().encode()).hexdigest()[:6], 16)
    pm = QPixmap(lado * 2, lado * 2)
    pm.setDevicePixelRatio(2.0)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor.fromHsv(h % 360, 90, 150))
    p.drawRoundedRect(QRectF(0, 0, lado, lado), radio, radio)
    f = QFont()
    f.setPixelSize(int(lado * 0.46))
    f.setWeight(QFont.Weight.DemiBold)
    p.setFont(f)
    p.setPen(QColor("#FFFFFF"))
    p.drawText(QRectF(0, 0, lado, lado), Qt.AlignmentFlag.AlignCenter, (texto[:1] or "?").upper())
    p.end()
    return pm


def _redondear(ruta: str, lado: int, radio: float) -> Optional[QPixmap]:
    src = QPixmap(ruta)
    if src.isNull():
        return None
    pm = QPixmap(lado * 2, lado * 2)
    pm.setDevicePixelRatio(2.0)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    path = QPainterPath()
    path.addRoundedRect(QRectF(0, 0, lado, lado), radio, radio)
    p.setClipPath(path)
    p.drawPixmap(QRectF(0, 0, lado, lado), src, QRectF(0, 0, src.width(), src.height()))
    p.end()
    return pm


class Logo(QLabel):
    """Avatar de GitHub del dueño; hasta que llega (o si no hay red), su inicial sobre un color propio."""

    def __init__(self, dueno: str, nombre: str, lado: int = 36):
        super().__init__()
        self.lado = lado
        self.setFixedSize(lado, lado)
        self.setPixmap(_monograma(nombre or dueno, lado, lado * 0.24))

    def poner(self, ruta: Optional[str]) -> None:
        pm = _redondear(ruta, self.lado, self.lado * 0.24) if ruta else None
        if pm is not None:
            self.setPixmap(pm)


class _Linea(QLabel):
    """Texto de UNA linea que se corta con "…" segun el ancho disponible (el texto completo queda en el tooltip)."""

    def __init__(self, texto: str, nombre: str):
        super().__init__()
        self._completo = texto or ""
        self.setObjectName(nombre)
        self.setToolTip(self._completo if len(self._completo) > 40 else "")
        self.setMinimumWidth(40)
        from PyQt6.QtWidgets import QSizePolicy
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.setText(self._completo)

    def resizeEvent(self, ev) -> None:
        super().resizeEvent(ev)
        fm = self.fontMetrics()
        self.setText(fm.elidedText(self._completo, Qt.TextElideMode.ElideRight, max(20, self.width())))


def _sello(en: bool, dueno: str) -> QLabel:
    s = QLabel("✓")
    s.setObjectName("plgSello")
    s.setFixedSize(16, 16)
    s.setAlignment(Qt.AlignmentFlag.AlignCenter)
    s.setToolTip(("Official: published by the %s account on GitHub" if en else "Oficial: lo publica la cuenta de %s en GitHub") % dueno)
    return s


def _origen_txt(p: Dict, en: bool) -> str:
    if p.get("incluido"):
        return "Included with SovNode" if en else "Incluido con SovNode"
    if p.get("formato") == "claude":
        n = len(p.get("unidades", []))
        return "%d skill%s, %s %s GitHub" % (n, "" if n == 1 else "s", p.get("dueno", "") or p.get("repo", ""), "on" if en else "en")
    return ("SovNode format" if en else "Formato de SovNode") + (", " + p["autor"] if p.get("autor") else "")


def _cabecera(nombre: str, verificado: bool, dueno: str, en: bool) -> QHBoxLayout:
    cab = QHBoxLayout()
    cab.setSpacing(6)
    n = QLabel(nombre)
    n.setObjectName("plgNombre")
    cab.addWidget(n)
    if verificado:
        cab.addWidget(_sello(en, dueno))
    cab.addStretch(1)
    return cab


class _Fila(QFrame):
    """Un plugin instalado: logo, nombre (+ sello), descripcion, de donde viene, interruptor y menu."""

    def __init__(self, p: Dict, en: bool, tema: dict):
        super().__init__()
        self.p = p
        self.setObjectName("plgFila")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(16, 13, 12, 13)
        lay.setSpacing(14)
        self.logo = Logo(p.get("dueno", ""), p.get("nombre", ""), 36)
        if p.get("incluido") and AJ is not None:
            self.logo.setPixmap(AJ.icono("pieza" if p.get("tipo") == "skill" else "chip", _c(tema, "secondary", "#8E8E8E"), 22).pixmap(22, 22))
            self.logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self.logo, 0, Qt.AlignmentFlag.AlignTop)
        col = QVBoxLayout()
        col.setSpacing(2)
        col.addLayout(_cabecera(p.get("nombre", ""), bool(p.get("verificado")), p.get("dueno", ""), en))
        col.addWidget(_Linea(p.get("descripcion", ""), "plgDesc"))
        col.addWidget(_Linea(_origen_txt(p, en), "plgOrigen"))
        lay.addLayout(col, 1)
        self.sw = QCheckBox()
        self.sw.setChecked(bool(p.get("activo")))
        self.sw.setCursor(Qt.CursorShape.PointingHandCursor)
        self.sw.setToolTip("On / Off" if en else "Activo / Apagado")
        lay.addWidget(self.sw, 0, Qt.AlignmentFlag.AlignVCenter)
        self.mas = QPushButton("···")
        self.mas.setObjectName("plgMas")
        self.mas.setCursor(Qt.CursorShape.PointingHandCursor)
        self.mas.setFixedWidth(34)
        lay.addWidget(self.mas, 0, Qt.AlignmentFlag.AlignVCenter)


class _Tarjeta(QFrame):
    """Un plugin del catalogo: logo, nombre (+ sello), descripcion, de donde viene y boton Instalar."""

    def __init__(self, c: Dict, en: bool):
        super().__init__()
        self.c = c
        self.setObjectName("plgTarjeta")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(16, 14, 14, 14)
        lay.setSpacing(12)
        self.logo = Logo(c.get("dueno", ""), c.get("nombre", ""), 36)
        lay.addWidget(self.logo, 0, Qt.AlignmentFlag.AlignTop)
        col = QVBoxLayout()
        col.setSpacing(3)
        col.addLayout(_cabecera(c.get("nombre", ""), bool(c.get("verificado")), c.get("dueno", ""), en))
        col.addWidget(_Linea(c.get("descripcion", ""), "plgDesc"))
        col.addWidget(_Linea(("%s on GitHub" if en else "%s en GitHub") % c.get("dueno", ""), "plgOrigen"))
        lay.addLayout(col, 1)
        inst = bool(c.get("instalado"))
        self.boton = QPushButton(("Installed" if en else "Instalado") if inst else ("Install" if en else "Instalar"))
        self.boton.setObjectName("plgInstalado" if inst else "plgInstalar")
        self.boton.setEnabled(not inst)
        self.boton.setCursor(Qt.CursorShape.PointingHandCursor)
        lay.addWidget(self.boton, 0, Qt.AlignmentFlag.AlignTop)


def _qss(t: dict) -> str:
    bg, card, border = _c(t, "bg", "#171717"), _c(t, "card", "#1F1F1F"), _c(t, "border", "#2A2A2A")
    acc, fg, sec, inp = _c(t, "accent", "#2EC5E0"), _c(t, "text", "#E8E8E8"), _c(t, "secondary", "#8E8E8E"), _c(t, "input", "#212121")
    d = "QWidget#pluginsDialog"
    s = (
        f"{d} {{ background: {bg}; }}"
        f"{d} QLabel {{ color: {fg}; background: transparent; }}"
        f"{d} QLabel#plgTitulo {{ font-size: 24px; font-weight: 600; }}"
        f"{d} QLabel#plgSub {{ font-size: 13px; color: {sec}; }}"
        f"{d} QLabel#plgSeccion {{ font-size: 14px; font-weight: 600; }}"
        f"{d} QLabel#plgNombre {{ font-size: 13px; font-weight: 600; }}"
        f"{d} QLabel#plgDesc {{ font-size: 12px; color: {sec}; }}"
        f"{d} QLabel#plgOrigen {{ font-size: 11px; color: {sec}; }}"
        f"{d} QLabel#plgSello {{ background: {acc}; color: {bg}; border-radius: 8px; font-size: 10px; font-weight: 700; }}"
        f"{d} QLabel#plgVacio {{ font-size: 12px; color: {sec}; padding: 2px; }}"
        f"{d} QLineEdit {{ background: {inp}; color: {fg}; border: 1px solid {border}; border-radius: 8px; padding: 7px 10px; }}"
        f"{d} QLineEdit:focus {{ border-color: {acc}; }}"
        f"{d} QScrollArea {{ border: none; background: {bg}; }} {d} QScrollArea > QWidget > QWidget {{ background: {bg}; }}"
        f"{d} QFrame#plgGrupo {{ background: {card}; border: 1px solid {border}; border-radius: 12px; }}"
        f"{d} QFrame#plgFila {{ background: transparent; border: none; border-top: 1px solid {border}; }}"
        f"{d} QFrame#plgFila[primera=\"1\"] {{ border-top: none; }}"
        f"{d} QFrame#plgTarjeta {{ background: transparent; border: none; border-top: 1px solid {border}; }}"
        f"{d} QFrame#plgTarjeta[arriba=\"1\"] {{ border-top: none; }}"
        f"{d} QFrame#plgTarjeta[derecha=\"1\"] {{ border-left: 1px solid {border}; }}"
        f"{d} QPushButton {{ background: transparent; color: {fg}; border: 1px solid {border}; border-radius: 8px; padding: 6px 12px; }}"
        f"{d} QPushButton:hover {{ border-color: {sec}; background: {inp}; }}"
        f"{d} QPushButton#plgChip {{ border-radius: 15px; padding: 6px 13px; color: {sec}; }}"
        f"{d} QPushButton#plgChip:checked {{ color: {fg}; border-color: {fg}; }}"
        f"{d} QPushButton#plgAgregar {{ background: {acc}; color: {bg}; border: none; font-weight: 600; padding: 8px 16px; }}"
        f"{d} QPushButton#plgAgregar::menu-indicator {{ image: none; width: 0; }}"
        f"{d} QPushButton#plgAgregar:disabled {{ background: {border}; color: {sec}; }}"
        f"{d} QPushButton#plgInstalar {{ color: {acc}; border-color: {acc}; }}"
        f"{d} QPushButton#plgInstalar:hover {{ background: {acc}; color: {bg}; }}"
        f"{d} QPushButton#plgInstalado {{ color: {sec}; border-color: transparent; }}"
        f"{d} QPushButton#plgMas {{ border: none; color: {sec}; font-weight: 700; padding: 4px; }}"
        f"{d} QPushButton#plgMas:hover {{ color: {fg}; background: {inp}; }}"
        f"QMenu {{ background: {card}; color: {fg}; border: 1px solid {border}; border-radius: 10px; padding: 6px; }}"
        f"QMenu::item {{ padding: 6px 16px; border-radius: 6px; }} QMenu::item:selected {{ background: {inp}; }}"
        f"QMenu::item:disabled {{ color: {sec}; }}"
    )
    if AJ is not None:
        s += AJ.qss_switches(t, d)
    return s


class PluginsDialog(QWidget):
    """Pagina Plugins (vive dentro de la ventana principal, no es una ventana aparte)."""
    def __init__(self, lang: str = "Español", tema: Optional[dict] = None, parent=None):
        super().__init__(parent)
        self.en = lang == "English"
        self.tema = dict(tema or {})
        self._filtro, self._texto = "", ""
        self._tareas: List[_Tarea] = []
        self._logos: Dict[str, List[Logo]] = {}
        self._rutas_logo: Dict[str, Optional[str]] = {}
        self.setObjectName("pluginsDialog")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(_qss(self.tema))
        L = self._L
        ext = QVBoxLayout(self)
        ext.setContentsMargins(0, 0, 0, 0)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        ext.addWidget(self.scroll)
        host = QWidget()
        self.scroll.setWidget(host)
        centro = QHBoxLayout(host)
        centro.setContentsMargins(32, 40, 32, 40)
        cuerpo = QWidget()
        cuerpo.setMaximumWidth(780)
        centro.addStretch(1)
        centro.addWidget(cuerpo, 100)
        centro.addStretch(1)
        lay = QVBoxLayout(cuerpo)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        t = QLabel("Plugins")
        t.setObjectName("plgTitulo")
        lay.addWidget(t)
        lay.addSpacing(6)
        sub = QLabel(L("Le enseñan a SovNode a trabajar con otras herramientas. SovNode usa sus instrucciones; nunca ejecuta su código.",
                       "They teach SovNode to work with other tools. SovNode uses their instructions; it never runs their code."))
        sub.setObjectName("plgSub")
        sub.setWordWrap(True)
        lay.addWidget(sub)
        lay.addSpacing(20)
        barra = QHBoxLayout()
        barra.setSpacing(6)
        self.busca = QLineEdit()
        self.busca.setPlaceholderText(L("Buscar plugins", "Search plugins"))
        self.busca.setClearButtonEnabled(True)
        self.busca.textChanged.connect(self._al_buscar)
        barra.addWidget(self.busca, 1)
        barra.addSpacing(4)
        self._chips: Dict[str, QPushButton] = {}
        for clave, nombre in (("", L("Todo", "All")), ("tuyos", L("Instalados", "Installed")), ("catalogo", L("Catálogo", "Catalog"))):
            b = QPushButton(nombre)
            b.setObjectName("plgChip")
            b.setCheckable(True)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _=False, k=clave: self._poner_filtro(k))
            barra.addWidget(b)
            self._chips[clave] = b
        self._chips[""].setChecked(True)
        barra.addSpacing(4)
        self.b_agregar = QPushButton(L("Agregar", "Add") + "  ▾")
        self.b_agregar.setObjectName("plgAgregar")
        self.b_agregar.setCursor(Qt.CursorShape.PointingHandCursor)
        menu = QMenu(self)
        menu.addAction(L("Desde GitHub…", "From GitHub…"), self._desde_github)
        menu.addAction(L("Desde un archivo .zip…", "From a .zip file…"), self._desde_zip)
        self.b_agregar.setMenu(menu)
        barra.addWidget(self.b_agregar)
        lay.addLayout(barra)
        self.estado = QLabel("")
        self.estado.setObjectName("plgSub")
        self.estado.setWordWrap(True)
        lay.addSpacing(8)
        lay.addWidget(self.estado)
        lay.addSpacing(6)
        self.col = QVBoxLayout()
        self.col.setSpacing(0)
        lay.addLayout(self.col)
        lay.addStretch(1)
        self.recargar()

    def _L(self, es: str, en: str) -> str:
        return en if self.en else es

    # -- lista
    def _poner_filtro(self, k: str) -> None:
        self._filtro = k
        for c, b in self._chips.items():
            b.setChecked(c == k)
        self.recargar()

    def _al_buscar(self, t: str) -> None:
        self._texto = t.strip().lower()
        self.recargar()

    def _coincide(self, d: Dict) -> bool:
        return not self._texto or self._texto in (d.get("nombre", "") + " " + d.get("descripcion", "") + " " + d.get("repo", "")).lower()

    def _seccion(self, titulo: str, primera: bool) -> None:
        if not primera:
            self.col.addSpacing(28)
        l = QLabel(titulo)
        l.setObjectName("plgSeccion")
        self.col.addWidget(l)
        self.col.addSpacing(10)

    def _grupo(self) -> QVBoxLayout:
        g = QFrame()
        g.setObjectName("plgGrupo")
        v = QVBoxLayout(g)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        self.col.addWidget(g)
        return v

    def _limpiar(self) -> None:
        def vaciar(layout):
            while layout.count():
                it = layout.takeAt(0)
                w = it.widget()
                if w is not None:
                    w.setParent(None)
                    w.deleteLater()
                elif it.layout():
                    vaciar(it.layout())
        vaciar(self.col)
        self._logos = {}

    def recargar(self) -> None:
        self._limpiar()
        L = self._L
        instalados = [p for p in P.listar() if self._coincide(p)]
        tuyos = [p for p in instalados if not p.get("incluido")]
        incluidos = [p for p in instalados if p.get("incluido")]
        cat = [c for c in P.catalogo() if self._coincide(c)]
        primera = True
        if self._filtro in ("", "tuyos"):
            self._seccion(L("Tus plugins", "Your plugins"), primera)
            primera = False
            if tuyos:
                g = self._grupo()
                for i, p in enumerate(tuyos):
                    g.addWidget(self._fila(p, i == 0))
            else:
                v = QLabel(L("Todavía no instalaste ninguno. Elige uno del catálogo o usa Agregar.", "You haven't installed any yet. Pick one from the catalog or use Add.")
                           if not self._texto else L("Ninguno coincide con la búsqueda.", "Nothing matches your search."))
                v.setObjectName("plgVacio")
                self.col.addWidget(v)
        if self._filtro in ("", "catalogo"):
            for clave, titulo in (("mas_usados", L("Más usados", "Most used")), ("flujos", L("Flujos de trabajo populares", "Popular workflows"))):
                grupo = [c for c in cat if c.get("categoria") == clave]
                if not grupo:
                    continue
                self._seccion(titulo, primera)
                primera = False
                g = QFrame()
                g.setObjectName("plgGrupo")
                grid = QGridLayout(g)
                grid.setContentsMargins(0, 0, 0, 0)
                grid.setSpacing(0)
                for i, c in enumerate(grupo):
                    tj = _Tarjeta(c, self.en)
                    tj.setProperty("arriba", "1" if i < 2 else "0")
                    tj.setProperty("derecha", "1" if i % 2 else "0")
                    tj.boton.clicked.connect(lambda _=False, cc=c: self._instalar_catalogo(cc))
                    self._registrar_logo(c.get("dueno", ""), tj.logo)
                    grid.addWidget(tj, i // 2, i % 2)
                if len(grupo) % 2:   # celda vacia con el mismo borde, para que la cuadricula no quede coja
                    rel = QFrame()
                    rel.setObjectName("plgTarjeta")
                    rel.setProperty("arriba", "1" if len(grupo) < 2 else "0")
                    rel.setProperty("derecha", "1")
                    grid.addWidget(rel, len(grupo) // 2, 1)
                grid.setColumnStretch(0, 1)
                grid.setColumnStretch(1, 1)
                self.col.addWidget(g)
        if self._filtro in ("", "tuyos") and incluidos:
            self._seccion(L("Incluidos con SovNode", "Included with SovNode"), primera)
            g = self._grupo()
            for i, p in enumerate(incluidos):
                g.addWidget(self._fila(p, i == 0))
        self._pedir_logos()

    def _fila(self, p: Dict, primera: bool) -> _Fila:
        f = _Fila(p, self.en, self.tema)
        f.setProperty("primera", "1" if primera else "0")
        f.sw.toggled.connect(lambda v, pid=p["id"]: P.poner_activo(pid, v))
        f.mas.clicked.connect(lambda _=False, ff=f: self._menu_fila(ff))
        if not p.get("incluido"):
            self._registrar_logo(p.get("dueno", ""), f.logo)
        return f

    def _menu_fila(self, f: _Fila) -> None:
        p, L = f.p, self._L
        m = QMenu(self)
        if p.get("formato") == "claude":
            m.addAction(L("Qué trae (%d skills)…", "What's inside (%d skills)…") % len(p.get("unidades", [])), lambda: self._detalle(p))
            if p.get("repo"):
                m.addAction(L("Ver en GitHub", "View on GitHub"), lambda: webbrowser.open("https://github.com/" + p["repo"]))
        if not p.get("incluido"):
            m.addAction(L("Desinstalar", "Uninstall"), lambda: self._quitar(p))
        else:
            a = m.addAction(L("Viene con SovNode: solo se puede apagar", "Comes with SovNode: can only be turned off"))
            a.setEnabled(False)
        m.exec(f.mas.mapToGlobal(f.mas.rect().bottomLeft()))

    def _detalle(self, p: Dict) -> None:
        L = self._L
        us = p.get("unidades", [])
        txt = L("Skills que SovNode puede usar:\n", "Skills SovNode can use:\n") + "\n".join("• " + u["nombre"] for u in us[:40]) + ("\n…" if len(us) > 40 else "")
        if p.get("no_soportado"):
            txt += "\n\n" + L("No se usa (SovNode no ejecuta código de plugins):\n", "Not used (SovNode never runs plugin code):\n") + "\n".join("• " + x for x in p["no_soportado"])
        if p.get("nota"):
            txt += "\n\n" + p["nota"]
        QMessageBox.information(self, p.get("nombre", "Plugin"), txt)

    # -- logos en segundo plano
    def _registrar_logo(self, dueno: str, w: Logo) -> None:
        if not dueno:
            return
        if self._rutas_logo.get(dueno):
            w.poner(self._rutas_logo[dueno])
        else:
            self._logos.setdefault(dueno, []).append(w)

    def _pedir_logos(self) -> None:
        for dueno in list(self._logos):
            if dueno in self._rutas_logo:
                continue
            self._rutas_logo[dueno] = None
            t = _Tarea(lambda d=dueno: (d, P.logo(d)), self)
            t.listo.connect(lambda r: self._seguro(self._logo_listo, r))
            self._tareas.append(t)
            t.start()

    def _logo_listo(self, r) -> None:
        if isinstance(r, tuple) and r[1]:
            dueno, ruta = r
            self._rutas_logo[dueno] = ruta
            for w in self._logos.get(dueno, []):
                try:
                    w.poner(ruta)
                except RuntimeError:   # la fila ya se borro al recargar
                    pass

    # -- instalar
    def _seguro(self, fn, *a) -> None:
        try:   # la ventana pudo cerrarse mientras el hilo trabajaba
            fn(*a)
        except RuntimeError:
            pass

    def _ocupado(self, texto: str) -> None:
        self.estado.setText(texto)
        self.b_agregar.setEnabled(not texto)

    def _bajar(self, repo: str, c: Optional[Dict]) -> None:
        self._ocupado(self._L("Descargando %s de GitHub…", "Downloading %s from GitHub…") % ((c or {}).get("nombre") or repo))
        t = _Tarea(lambda: P.descargar_repo(repo), self)
        t.listo.connect(lambda r: self._seguro(self._descargado, r, repo, c))
        self._tareas.append(t)
        t.start()

    def _instalar_catalogo(self, c: Dict) -> None:
        self._bajar(c["repo"], c)

    def _desde_github(self) -> None:
        L = self._L
        url, ok = QInputDialog.getText(self, "GitHub", L("Dirección del repositorio (https://github.com/usuario/repositorio):",
                                                         "Repository address (https://github.com/user/repo):"))
        if not ok or not url.strip():
            return
        par = P.url_github(url)
        if not par:
            QMessageBox.warning(self, "Plugins", L("Solo se aceptan direcciones de github.com.", "Only github.com addresses are accepted."))
            return
        self._bajar("%s/%s" % par, None)

    def _desde_zip(self) -> None:
        ruta, _ = QFileDialog.getOpenFileName(self, "Plugin", "", "Zip (*.zip)")
        if not ruta:
            return
        try:
            with open(ruta, "rb") as f:
                datos = f.read(P.MAX_ZIP_REPO + 1)
        except OSError as e:
            QMessageBox.warning(self, "Plugins", str(e))
            return
        self._descargado((datos, ""), "", None)

    def _descargado(self, r, repo: str, c: Optional[Dict]) -> None:
        self._ocupado("")
        L = self._L
        if not isinstance(r, tuple) or r[0] is None:
            QMessageBox.warning(self, "Plugins", (r[1] if isinstance(r, tuple) else str(r)) or L("No se pudo descargar.", "Download failed."))
            return
        datos = r[0]
        if len(datos) > P.MAX_ZIP_REPO:
            QMessageBox.warning(self, "Plugins", L("El archivo pesa más de 25 MB.", "The file is over 25 MB."))
            return
        if c is None:   # formato propio de SovNode (plugin.json en la raiz, el de ayer)
            man, _arch, prob_propio = P.revisar(datos)
            if man and not prob_propio:
                return self._confirmar_propio(datos, man)
        subdir = (c or {}).get("subdir", "")
        if not subdir:
            opciones = P.marketplace(datos)
            _info, prob = P.revisar_claude(datos, "")
            if prob and opciones:
                nombres = [o["name"] + (": " + o["description"][:70] if o.get("description") else "") for o in opciones]
                el, ok = QInputDialog.getItem(self, "Plugins", L("Este repositorio es un catálogo con varios plugins. ¿Cuál instalas?",
                                                                 "This repository is a catalog with several plugins. Which one?"), nombres, 0, False)
                if not ok:
                    return
                subdir = opciones[nombres.index(el)]["subdir"]
        if not c and repo:   # si lo que pegaste esta en el catalogo, usa sus datos (nombre, sello, palabras)
            c = next((x for x in P.catalogo() if x.get("repo", "").lower() == repo.lower() and x.get("subdir", "") == subdir), None)
        info, prob = P.revisar_claude(datos, subdir)
        if prob or not info:
            QMessageBox.warning(self, "Plugins", L("No se puede instalar:\n\n• ", "Can't install:\n\n• ") + "\n• ".join(prob or ["?"]))
            return
        c = c or {}
        cuerpo = (L("%s  (v%s, %s)\n%s\n\nTrae %d skill(s) que SovNode puede usar.", "%s  (v%s, %s)\n%s\n\nIncludes %d skill(s) SovNode can use.")
                  % (c.get("nombre") or info["nombre"], info["version"], info["autor"] or repo or "zip", c.get("descripcion") or info["descripcion"], len(info["unidades"])))
        if info["no_soportado"]:
            cuerpo += L("\n\nNo se usa (SovNode no ejecuta código de plugins): ", "\n\nNot used (SovNode never runs plugin code): ") + ", ".join(info["no_soportado"]) + "."
        if c.get("nota"):
            cuerpo += "\n\n" + c["nota"]
        if not c.get("verificado"):
            cuerpo += L("\n\nNo viene de una cuenta oficial. Sus instrucciones guían al modelo: instálalo solo si confías en quien lo publica.",
                        "\n\nNot from an official account. Its instructions steer the model: install it only if you trust the publisher.")
        if QMessageBox.question(self, "Plugins", cuerpo + L("\n\n¿Instalar?", "\n\nInstall?")) != QMessageBox.StandardButton.Yes:
            return
        ok, msg, _pid = P.instalar_claude(datos, repo, subdir, c.get("palabras"), bool(c.get("verificado")),
                                          c.get("nombre", ""), c.get("descripcion", ""), c.get("nota", ""))
        self.estado.setText(msg)
        if not ok:
            QMessageBox.warning(self, "Plugins", msg)
        self.recargar()

    def _confirmar_propio(self, datos: bytes, man: Dict) -> None:
        L = self._L
        if QMessageBox.question(self, "Plugins", "%s\n%s\n\n%s" % (man.get("nombre"), man.get("descripcion", ""), L("¿Instalar?", "Install?"))) != QMessageBox.StandardButton.Yes:
            return
        ok, msg, _ = P.instalar(datos)
        self.estado.setText(msg)
        self.recargar()

    def _quitar(self, p: Dict) -> None:
        if QMessageBox.question(self, "Plugins", self._L("¿Desinstalar %s?", "Uninstall %s?") % p["nombre"]) == QMessageBox.StandardButton.Yes:
            P.quitar(p["id"])
            self.recargar()


PluginsPagina = PluginsDialog
