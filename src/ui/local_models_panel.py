"""
local_models_panel.py - Panel "Modelos locales" para la seccion Motor de Generacion.

  * Modelo por tarea (elegir funcion / explicar codigo / escribir cambios), en vivo.
  * Instalados: lista con tamano, punto verde si esta cargado en memoria y papelera para desinstalar.
  * Instalar: escribes el nombre (p. ej. qwen2.5:3b) y se descarga con barra de progreso.
Los colores salen del tema de la ventana (apply_theme). Las llamadas a Ollama corren en hilos: no congelan la interfaz.
"""
from typing import Callable, Dict, List, Optional, Set

from PyQt6.QtCore import QObject, QPointF, QRectF, QSize, Qt, QThread, pyqtSignal
from PyQt6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap
from PyQt6.QtWidgets import (QFrame, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QProgressBar, QPushButton,
                             QToolButton, QVBoxLayout, QWidget, QComboBox)

import ollama_api as api

ROLES = (
    ("reader", "Explicar el código"),
    ("editor", "Escribir los cambios"),
)
SUGGESTIONS = ("qwen2.5:3b", "qwen2.5-coder:3b", "llama3.2:3b")
SAME = "Igual que el principal"


class _Job(QThread):
    done = pyqtSignal(object)

    def __init__(self, fn: Callable[[], object], parent: Optional[QObject] = None) -> None:
        super().__init__(parent)
        self._fn = fn

    def run(self) -> None:
        try:
            self.done.emit(self._fn())
        except Exception as exc:       # nunca debe tumbar la interfaz
            self.done.emit(exc)


class _PullJob(QThread):
    progress = pyqtSignal(str, int)
    finished_pull = pyqtSignal(bool, str)

    def __init__(self, name: str, parent: Optional[QObject] = None) -> None:
        super().__init__(parent)
        self.name = name
        self.cancel = False

    def run(self) -> None:
        ok, msg = api.pull_model(self.name, lambda t, p: self.progress.emit(t, p), lambda: self.cancel)
        self.finished_pull.emit(ok, msg)


def trash_icon(color: str, size: int = 16) -> QIcon:
    pm = QPixmap(size * 2, size * 2)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    pen = QPen(QColor(color), 2.2)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)
    s = size * 2 / 16.0
    p.scale(s, s)
    p.drawLine(QPointF(3, 4.5), QPointF(13, 4.5))                     # tapa
    p.drawLine(QPointF(6.5, 4.5), QPointF(6.5, 3))
    p.drawLine(QPointF(6.5, 3), QPointF(9.5, 3))
    p.drawLine(QPointF(9.5, 3), QPointF(9.5, 4.5))
    p.drawRoundedRect(QRectF(4.5, 6, 7, 7.5), 1.4, 1.4)               # cuerpo
    p.drawLine(QPointF(7, 8), QPointF(7, 11.5))
    p.drawLine(QPointF(9, 8), QPointF(9, 11.5))
    p.end()
    return QIcon(pm)


class _TrashButton(QToolButton):
    def __init__(self, normal: str, hover: str, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._n, self._h = trash_icon(normal), trash_icon(hover)
        self.setIcon(self._n)
        self.setIconSize(QSize(16, 16))
        self.setFixedSize(28, 28)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("Desinstalar")
        self.setObjectName("lmTrash")

    def enterEvent(self, e) -> None:
        self.setIcon(self._h)
        super().enterEvent(e)

    def leaveEvent(self, e) -> None:
        self.setIcon(self._n)
        super().leaveEvent(e)


class LocalModelsPanel(QFrame):
    roles_changed = pyqtSignal(dict)      # {"selector": "modelo", ...} (vacio = igual que el principal)
    models_changed = pyqtSignal()
    message = pyqtSignal(str)             # para el log de la terminal

    def __init__(self, parent: Optional[QWidget] = None, in_use: Optional[Callable[[], Set[str]]] = None) -> None:
        super().__init__(parent)
        self.setObjectName("localModelsPanel")
        self._in_use = in_use or (lambda: set())
        self._theme: Dict[str, str] = {}
        self._models: List[Dict] = []
        self._loaded: Set[str] = set()
        self._roles: Dict[str, str] = {}
        self._jobs: List[QThread] = []
        self._pull: Optional[_PullJob] = None

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 4, 0, 0)
        root.setSpacing(8)

        root.addWidget(self._title("Modelo por tarea"))
        self._role_combos: Dict[str, QComboBox] = {}
        for key, label in ROLES:
            row = QHBoxLayout()
            row.setSpacing(8)
            lab = QLabel(label)
            lab.setObjectName("lmRoleLabel")
            row.addWidget(lab, 1)
            cb = QComboBox()
            cb.setObjectName("lmCombo")
            cb.setMinimumWidth(130)
            cb.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
            cb.setMinimumContentsLength(12)
            cb.activated.connect(self._on_role_chosen)
            self._role_combos[key] = cb
            row.addWidget(cb, 2)
            root.addLayout(row)
        self._hint = QLabel("El modelo principal se elige abajo, junto a la caja de texto.")
        self._hint.setObjectName("lmHint")
        self._hint.setWordWrap(True)
        root.addWidget(self._hint)

        root.addSpacing(4)
        head = QHBoxLayout()
        head.addWidget(self._title("Instalados"), 1)
        self._btn_refresh = QPushButton("Actualizar")
        self._btn_refresh.setObjectName("lmGhost")
        self._btn_refresh.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_refresh.clicked.connect(self.refresh)
        head.addWidget(self._btn_refresh)
        root.addLayout(head)
        self._list = QVBoxLayout()
        self._list.setSpacing(6)
        root.addLayout(self._list)

        root.addSpacing(4)
        root.addWidget(self._title("Instalar un modelo"))
        inst = QHBoxLayout()
        inst.setSpacing(6)
        self._input = QLineEdit()
        self._input.setObjectName("lmInput")
        self._input.setPlaceholderText("Nombre, p. ej. qwen2.5:3b")
        self._input.returnPressed.connect(self._on_install_clicked)
        inst.addWidget(self._input, 1)
        self._btn_install = QPushButton("Instalar")
        self._btn_install.setObjectName("lmPrimary")
        self._btn_install.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_install.clicked.connect(self._on_install_clicked)
        inst.addWidget(self._btn_install)
        root.addLayout(inst)
        chips = QHBoxLayout()
        chips.setSpacing(6)
        for s in SUGGESTIONS:
            b = QPushButton(s)
            b.setObjectName("lmChip")
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _=False, name=s: self._input.setText(name))
            chips.addWidget(b)
        chips.addStretch(1)
        root.addLayout(chips)
        self._bar = QProgressBar()
        self._bar.setObjectName("lmBar")
        self._bar.setTextVisible(False)
        self._bar.setFixedHeight(6)
        self._bar.setRange(0, 100)
        self._bar.hide()
        root.addWidget(self._bar)
        self._status = QLabel("")
        self._status.setObjectName("lmStatus")
        self._status.setWordWrap(True)
        self._status.hide()
        root.addWidget(self._status)

        self.apply_theme({})

    # ---- aspecto -------------------------------------------------------------------------------
    def _title(self, text: str) -> QLabel:
        lab = QLabel(text)
        lab.setObjectName("sectionTitle")
        return lab

    def apply_theme(self, t: Dict[str, str]) -> None:
        d = dict(card="#1F1F1F", input="#212121", text="#E8E8E8", secondary="#8E8E8E", border="#2A2A2A",
                 accent="#2EC5E0", accent_soft="#1B2B2E", danger="#E5605F", success="#4CC38A")
        d.update({k: v for k, v in (t or {}).items() if isinstance(v, str)})
        self._theme = d
        self.setStyleSheet(f"""
            QFrame#localModelsPanel {{ background: transparent; }}
            QLabel#lmRoleLabel {{ color: {d['text']}; font-size: 12px; }}
            QLabel#lmHint, QLabel#lmStatus {{ color: {d['secondary']}; font-size: 11px; }}
            QLabel#lmName {{ color: {d['text']}; font-size: 12px; font-weight: 600; }}
            QLabel#lmSize {{ color: {d['secondary']}; font-size: 11px; }}
            QFrame#lmRow {{ background: {d['input']}; border: 1px solid {d['border']}; border-radius: 10px; }}
            QFrame#lmRow:hover {{ border: 1px solid {d['accent']}; }}
            QComboBox#lmCombo {{ background: {d['input']}; color: {d['text']}; border: 1px solid {d['border']};
                                 border-radius: 8px; padding: 5px 10px; font-size: 12px; }}
            QComboBox#lmCombo:hover {{ border: 1px solid {d['accent']}; }}
            QComboBox#lmCombo::drop-down {{ border: none; width: 18px; }}
            QLineEdit#lmInput {{ background: {d['input']}; color: {d['text']}; border: 1px solid {d['border']};
                                 border-radius: 8px; padding: 6px 10px; font-size: 12px; }}
            QLineEdit#lmInput:focus {{ border: 1px solid {d['accent']}; }}
            QPushButton#lmPrimary {{ background: {d['accent']}; color: #08171A; border: none; border-radius: 8px;
                                     padding: 6px 14px; font-size: 12px; font-weight: 700; }}
            QPushButton#lmPrimary:hover {{ background: #5BD8EE; }}
            QPushButton#lmPrimary:disabled {{ background: {d['border']}; color: {d['secondary']}; }}
            QPushButton#lmChip {{ background: transparent; color: {d['secondary']}; border: 1px solid {d['border']};
                                  border-radius: 11px; padding: 2px 9px; font-size: 11px; }}
            QPushButton#lmChip:hover {{ color: {d['accent']}; border: 1px solid {d['accent']}; }}
            QPushButton#lmGhost {{ background: transparent; color: {d['secondary']}; border: none; font-size: 11px; }}
            QPushButton#lmGhost:hover {{ color: {d['accent']}; }}
            QToolButton#lmTrash {{ background: transparent; border: none; border-radius: 8px; }}
            QToolButton#lmTrash:hover {{ background: {d['accent_soft']}; }}
            QProgressBar#lmBar {{ background: {d['border']}; border: none; border-radius: 3px; }}
            QProgressBar#lmBar::chunk {{ background: {d['accent']}; border-radius: 3px; }}
        """)
        self._render_list()

    # ---- datos ---------------------------------------------------------------------------------
    def _run(self, fn: Callable[[], object], cb: Callable[[object], None]) -> None:
        job = _Job(fn, self)
        self._jobs.append(job)

        def finish(res):
            if job in self._jobs:
                self._jobs.remove(job)
            cb(res)
        job.done.connect(finish)
        job.start()

    def refresh(self) -> None:
        self._run(lambda: (api.list_installed(), api.list_loaded()), self._on_listed)

    def _on_listed(self, res) -> None:
        if isinstance(res, Exception):
            return
        self.set_models(res[0], res[1])

    def set_models(self, models: List[Dict], loaded: Optional[Set[str]] = None) -> None:
        self._models = list(models)
        self._loaded = set(loaded or ())
        self._render_list()
        self._fill_role_combos()
        self.models_changed.emit()

    def installed_names(self) -> List[str]:
        return [m["name"] for m in self._models]

    def set_roles(self, roles: Dict[str, str]) -> None:
        self._roles = {k: v for k, v in (roles or {}).items() if v}
        self._fill_role_combos()

    def _fill_role_combos(self) -> None:
        names = [m["name"] for m in self._models if "embed" not in m["name"].lower()]
        for key, cb in self._role_combos.items():
            cb.blockSignals(True)
            cb.clear()
            cb.addItem(SAME, "")
            cur = self._roles.get(key, "")
            items = list(names)
            if cur and cur not in items:
                items.append(cur)
            for n in items:
                cb.addItem(n if n in names else n + "  (no instalado)", n)
            i = cb.findData(cur)
            cb.setCurrentIndex(i if i >= 0 else 0)
            cb.blockSignals(False)

    def _on_role_chosen(self, _i: int) -> None:
        self._roles = {k: cb.currentData() for k, cb in self._role_combos.items() if cb.currentData()}
        self.roles_changed.emit(dict(self._roles))

    def _render_list(self) -> None:
        while self._list.count():
            it = self._list.takeAt(0)
            w = it.widget()
            if w is not None:
                w.deleteLater()
        d = self._theme
        if not self._models:
            empty = QLabel("No hay modelos instalados (o Ollama no está abierto).")
            empty.setObjectName("lmHint")
            empty.setWordWrap(True)
            self._list.addWidget(empty)
            return
        for m in self._models:
            row = QFrame()
            row.setObjectName("lmRow")
            h = QHBoxLayout(row)
            h.setContentsMargins(10, 4, 4, 4)
            h.setSpacing(8)
            dot = QLabel("●")
            on = m["name"] in self._loaded
            dot.setStyleSheet("color: %s; font-size: 9px;" % (d["success"] if on else d["border"]))
            dot.setToolTip("Cargado en memoria" if on else "No está en memoria")
            h.addWidget(dot)
            name = QLabel(m["name"])
            name.setObjectName("lmName")
            name.setToolTip(m["name"])
            name.setMinimumWidth(40)
            name.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
            h.addWidget(name, 1)
            size = QLabel(api.human_size(m["size"]))
            size.setObjectName("lmSize")
            h.addWidget(size)
            tb = _TrashButton(d["secondary"], d["danger"])
            tb.clicked.connect(lambda _=False, n=m["name"]: self._on_delete(n))
            h.addWidget(tb)
            self._list.addWidget(row)

    # ---- acciones ------------------------------------------------------------------------------
    def _on_delete(self, name: str) -> None:
        extra = ""
        if name in self._in_use():
            extra = "\n\nOjo: este modelo se está usando ahora (como principal o en una tarea)."
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Warning)
        box.setWindowTitle("Desinstalar modelo")
        box.setText("¿Desinstalar «%s»?%s\n\nSe borra de tu disco; para usarlo otra vez habría que descargarlo de nuevo." % (name, extra))
        yes = box.addButton("Desinstalar", QMessageBox.ButtonRole.DestructiveRole)
        box.addButton("Cancelar", QMessageBox.ButtonRole.RejectRole)
        box.exec()
        if box.clickedButton() is not yes:
            return
        self._set_status("Desinstalando %s…" % name)
        self._run(lambda: api.delete_model(name), lambda r: self._after_delete(name, r))

    def _after_delete(self, name: str, res) -> None:
        ok, msg = (False, str(res)) if isinstance(res, Exception) else res
        self._set_status(msg, error=not ok)
        self.message.emit(msg)
        for k in [k for k, v in self._roles.items() if v == name and ok]:
            self._roles.pop(k, None)
        self.refresh()
        if ok:
            self.roles_changed.emit(dict(self._roles))

    def _on_install_clicked(self) -> None:
        if self._pull is not None:                       # el boton hace de "Cancelar" mientras se descarga
            self._pull.cancel = True
            self._btn_install.setEnabled(False)
            self._set_status("Cancelando…")
            return
        name = self._input.text().strip()
        if not api.valid_model_name(name):
            self._set_status("Escribe un nombre válido, por ejemplo qwen2.5:3b", error=True)
            return
        if name in self.installed_names():
            self._set_status("%s ya está instalado." % name)
            return
        self._pull = _PullJob(name, self)
        self._pull.progress.connect(self._on_pull_progress)
        self._pull.finished_pull.connect(self._on_pull_done)
        self._btn_install.setText("Cancelar")
        self._input.setEnabled(False)
        self._bar.setRange(0, 0)
        self._bar.show()
        self._set_status("Conectando con Ollama…")
        self._pull.start()

    def _on_pull_progress(self, text: str, pct: int) -> None:
        if pct >= 0:
            self._bar.setRange(0, 100)
            self._bar.setValue(pct)
            self._set_status("Descargando %s… %d%%" % (self._pull.name if self._pull else "", pct))
        else:
            self._bar.setRange(0, 0)
            self._set_status((text or "Preparando…")[:60])

    def _on_pull_done(self, ok: bool, msg: str) -> None:
        job, self._pull = self._pull, None
        self._bar.hide()
        self._input.setEnabled(True)
        self._btn_install.setText("Instalar")
        self._btn_install.setEnabled(True)
        self._set_status(msg, error=not ok)
        self.message.emit(msg)
        if ok:
            self._input.clear()
        if job is not None:
            job.deleteLater()
        self.refresh()

    def _set_status(self, text: str, error: bool = False) -> None:
        self._status.setText(text)
        color = self._theme.get("danger" if error else "secondary", "#8E8E8E")
        self._status.setStyleSheet("color: %s; font-size: 11px;" % color)
        self._status.setVisible(bool(text))
