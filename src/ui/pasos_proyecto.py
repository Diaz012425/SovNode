"""
Paso a paso en vivo del carril de proyecto, para la terminal de SovNode (1-dic-2026).

Solo ESCUCHA las lineas de log que el orquestador ya emite ([PROYECTO], [DIRECCION],
[REVISION PAGINA], ...): no toca la generacion ni agrega llamadas al modelo.

    Direccion -> Escribiendo -> Revision Python -> Arreglos -> Guardado

Cada paso tiene un estado: pendiente, activo (con segundos en vivo), hecho, saltado o error.
Uso desde la ventana:
    self.pasos_proyecto = PasosProyecto()
    ... en _on_worker_log_message:  self.pasos_proyecto.evento(mensaje, idioma)
    ... en _on_turn_completed:      self.pasos_proyecto.cerrar(error=bool(error_msg))
    ... al empezar otro turno:      self.pasos_proyecto.ocultar()
Interruptor: SOVNODE_PASOS=0 lo apaga (el widget nunca se muestra).
"""
import os
import re
import time
import html as _html

from PyQt6.QtCore import QTimer, Qt
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QSizePolicy

PASOS = ("dir", "esc", "rev", "arr", "gua")
NOMBRES = {
    "Español": {"dir": "Dirección", "esc": "Escribiendo", "rev": "Revisión del código", "arr": "Arreglos", "gua": "Guardado",
                "listo": "listo en", "fallo": "camino normal", "sin_err": "sin errores", "ninguno": "ninguno",
                "cont": "continúa", "corr": "1 corrección", "probl": "problema(s)", "ejec": "error al ejecutar",
                "arte": "pasada de arte", "rechazada": "corrección descartada", "arreglos": "arreglo(s)", "avisos": "aviso(s)", "en_chat": "en el chat (sin carpeta)"},
    "English": {"dir": "Direction", "esc": "Writing", "rev": "Code check", "arr": "Fixes", "gua": "Saved",
                "listo": "done in", "fallo": "normal path", "sin_err": "no errors", "ninguno": "none",
                "cont": "continuing", "corr": "1 fix call", "probl": "problem(s)", "ejec": "runtime error",
                "arte": "art pass", "rechazada": "fix discarded", "arreglos": "fix(es)", "avisos": "warning(s)", "en_chat": "in the chat (no folder)"},
}
GIRO = "◐◓◑◒"
ICONO = {"pend": "○", "ok": "✓", "salto": "–", "error": "✕"}


class PasosProyecto(QFrame):
    def __init__(self, parent=None, acento: str = "#2EC5E0"):
        super().__init__(parent)
        self.setObjectName("pasosProyecto")
        self.colores = {"acento": acento, "ok": "#5BD18B", "error": "#FF6B6B", "pend": "#6E6E6E",
                        "texto": "#D8D8D8", "suave": "#8A8A8A"}
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 2, 0, 4)
        lay.setSpacing(10)
        # una sola etiqueta: si la terminal es angosta se recorta por la derecha (no ensancha la ventana)
        self.lbl = QLabel("")
        self.lbl.setTextFormat(Qt.TextFormat.RichText)
        self.lbl.setWordWrap(False)
        self.lbl.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.lbl.setMinimumWidth(0)
        lay.addWidget(self.lbl, 1)
        self.lbl_total = QLabel("")
        self.lbl_total.setTextFormat(Qt.TextFormat.RichText)
        lay.addWidget(self.lbl_total)
        self.timer = QTimer(self)
        self.timer.setInterval(250)
        self.timer.timeout.connect(self._tic)
        self.idioma = "Español"
        self.activo = False
        self._reset()
        self.setVisible(False)

    # ---------------------------------------------------------------- estado
    def _reset(self):
        self.estado = {p: {"e": "pend", "d": "", "t0": 0.0, "t": 0.0, "tip": ""} for p in PASOS}
        self.t0 = time.time()
        self.fin = None
        self.final_txt = ""
        self.n_arreglos = 0
        self.n_avisos = 0
        self.giro = 0

    def _n(self, k):
        return NOMBRES.get(self.idioma, NOMBRES["Español"])[k]

    def _poner(self, p, e, detalle=None, tip=None):
        s = self.estado[p]
        if e == "act" and s["e"] != "act":
            s["t0"] = time.time()
        if s["e"] == "act" and e != "act":
            s["t"] = time.time() - s["t0"]
        s["e"] = e
        if detalle is not None:
            s["d"] = detalle
        if tip is not None:
            s["tip"] = tip

    def _cerrar_hasta(self, p):
        """Todo lo anterior a p que siga activo queda hecho; lo pendiente, saltado. p pasa a activo si estaba pendiente."""
        for q in PASOS[:PASOS.index(p)]:
            if q == "dir" and self.estado[q]["e"] == "act" and not self.estado[q]["d"]:
                self._poner(q, "salto")
            elif self.estado[q]["e"] == "act":
                self._poner(q, "ok")
            elif self.estado[q]["e"] == "pend":
                self._poner(q, "salto")

    def _arr_detalle(self):
        if not self.n_arreglos and not self.n_avisos:
            return self._n("ninguno")
        bits = []
        if self.n_arreglos:
            bits.append("%d %s" % (self.n_arreglos, self._n("arreglos")))
        if self.n_avisos:
            bits.append("%d %s" % (self.n_avisos, self._n("avisos")))
        return " · ".join(bits)

    # ---------------------------------------------------------------- API
    def ocultar(self):
        self.timer.stop()
        self.activo = False
        self.setVisible(False)

    def evento(self, mensaje: str, idioma: str = None) -> bool:
        """Lee una linea de log. Devuelve True si la uso."""
        if os.environ.get("SOVNODE_PASOS", "1") == "0":
            return False
        m = str(mensaje or "")
        if idioma in NOMBRES:
            self.idioma = idioma
        if "[PROYECTO] escribiendo el proyecto" in m:
            self._reset()
            self.activo = True
            self._poner("dir", "act")
            self.setVisible(True)
            self.timer.start()
            self._pintar()
            return True
        if not self.activo:
            return False
        usado = True
        if "[DIRECCION]" in m:
            res = m.split("[DIRECCION]", 1)[1].strip()
            partes = [x.strip() for x in res.split("|") if x.strip()]
            self._poner("dir", "ok", " · ".join(partes[:2]), " | ".join(partes))
            self._poner("esc", "act")
        elif "[PROYECTO] la respuesta se corto" in m:
            mm = re.search(r"\((\d+)/(\d+)\)", m)
            self._cerrar_hasta("esc")
            self._poner("esc", "act", "%s %s" % (self._n("cont"), mm.group(0)[1:-1] if mm else ""))
        elif "[PROYECTO] arreglo gratis" in m:
            self._cerrar_hasta("rev")
            if self.estado["esc"]["e"] in ("act", "pend"):
                self._poner("esc", "ok")
            self.n_arreglos += 1
            self.estado["arr"]["d"] = self._arr_detalle()
        elif "[PROYECTO] la pagina da error al ejecutarse" in m:
            self._cerrar_hasta("rev")
            self._poner("rev", "act", self._n("ejec"))
        elif "[PROYECTO] la revision de Python encontro" in m:
            self._cerrar_hasta("rev")
            mm = re.search(r"encontro (\d+)", m)
            self._poner("rev", "act", "%s %s → %s" % (mm.group(1) if mm else "?", self._n("probl"), self._n("corr")),
                        m.split("encontro", 1)[1].strip()[:300])
        elif "[PROYECTO] la correccion rompia la pagina" in m:
            self._poner("rev", "act", self._n("rechazada"))
        elif "[PROYECTO] pasada de arte" in m:
            self._cerrar_hasta("rev")
            if self.estado["rev"]["e"] == "pend":
                self._poner("rev", "act", self._n("arte"))
        elif "[CALIDAD]" in m or "[KIT]" in m:
            self._cerrar_hasta("rev")
            if self.estado["rev"]["e"] == "pend":
                self._poner("rev", "ok", self._n("sin_err"))
        elif "[REVISION PAGINA]" in m:
            self._cerrar_hasta("arr")
            if self.estado["rev"]["e"] in ("pend", "salto"):
                self._poner("rev", "ok", self._n("sin_err"))
            if ": aviso:" in m:
                self.n_avisos += 1
            else:
                self.n_arreglos += 1
            tip = (self.estado["arr"]["tip"] + "\n" if self.estado["arr"]["tip"] else "") + m.split("[REVISION PAGINA]", 1)[1].strip()[:200]
            self._poner("arr", "act", self._arr_detalle(), tip)
        elif "[PROYECTO] nombre del archivo:" in m:
            nombre = m.split("nombre del archivo:", 1)[1].split("(")[0].strip()
            self._cerrar_hasta("gua")
            for q in ("rev",):
                if self.estado[q]["e"] in ("pend", "salto"):
                    self._poner(q, "ok", self._n("sin_err"))
            if self.estado["arr"]["e"] in ("pend", "salto", "act"):
                self._poner("arr", "ok", self._arr_detalle())
            self._poner("gua", "ok", os.path.basename(nombre))
        elif re.search(r"\[PROYECTO\] (?:\(chat\) )?\d+ archivo\(s\)", m):
            if "(chat)" in m and self.estado["gua"]["e"] == "pend":   # 5-dic: sin carpeta no se guarda: decirlo
                self._poner("gua", "salto", self._n("en_chat"))
            self._terminar(ok=True)
        elif ("[PROYECTO] no se pudo completar" in m or "[PROYECTO] no quedo un archivo valido" in m
              or "[PROYECTO] error interno" in m):
            self._terminar(ok=False)
        else:
            usado = False
        self._pintar()
        return usado

    def cerrar(self, error: bool = False):
        """Fin del turno: si el paso a paso seguia vivo, se cierra."""
        if self.activo:
            self._terminar(ok=not error)
            self._pintar()

    # ---------------------------------------------------------------- interno
    def _terminar(self, ok: bool):
        self.fin = time.time()
        if ok:
            for p in PASOS:
                if self.estado[p]["e"] == "act":
                    self._poner(p, "ok")
                elif self.estado[p]["e"] == "pend":
                    if p == "rev":
                        self._poner(p, "ok", self._n("sin_err"))
                    elif p == "arr":
                        self._poner(p, "ok", self._arr_detalle())
                    else:
                        self._poner(p, "salto")
            self.final_txt = "%s %.1f s" % (self._n("listo"), self.fin - self.t0)
        else:
            for p in PASOS:
                if self.estado[p]["e"] == "act":
                    self._poner(p, "error")
            self.final_txt = "✕ " + self._n("fallo")
        self.activo = False
        self.timer.stop()

    def _tic(self):
        self.giro = (self.giro + 1) % len(GIRO)
        # sin [DIRECCION] en 1.5 s (juegos, 3D, paginas sin kit): la direccion no aplica y ya se esta escribiendo
        d = self.estado["dir"]
        if self.activo and d["e"] == "act" and time.time() - d["t0"] > 1.5:
            self._poner("dir", "salto")
            if self.estado["esc"]["e"] == "pend":
                self._poner("esc", "act")
        self._pintar()

    @staticmethod
    def _corta(t, n):
        t = str(t or "")
        return t if len(t) <= n else t[:n - 1].rstrip(" ·|,") + "…"

    def _pintar(self):
        c = self.colores
        estrecho = 0 < self.width() < 820
        partes, tips = [], []
        for p in PASOS:
            s = self.estado[p]
            e = s["e"]
            if e == "act":
                ico, col, ncol = GIRO[self.giro], c["acento"], c["acento"]
                det = (self._corta(s["d"], 34) + " · " if s["d"] else "") + "%d s" % (time.time() - s["t0"])
            else:
                ico = ICONO.get(e, "○")
                col = {"ok": c["ok"], "error": c["error"]}.get(e, c["pend"])
                ncol = c["texto"] if e in ("ok", "error") else c["pend"]
                det = "" if (estrecho and e != "error") else self._corta(s["d"], 40)
                if e == "ok" and s["t"] >= 1 and not estrecho:
                    det = (det + " · " if det else "") + "%d s" % round(s["t"])
            txt = '<span style="color:%s">%s</span>&nbsp;<span style="color:%s">%s</span>' % (col, ico, ncol, _html.escape(self._n(p)))
            if det:
                txt += '&nbsp;<span style="color:%s">%s</span>' % (c["suave"], _html.escape(det))
            partes.append(txt)
            if s["tip"] or s["d"]:
                tips.append("%s: %s" % (self._n(p), s["tip"] or s["d"]))
        sep = '&nbsp;<span style="color:%s">›</span>&nbsp;' % c["pend"]
        self.lbl.setText(sep.join(partes))
        self.lbl.setToolTip("\n".join(tips))
        if self.fin:
            col = c["ok"] if not self.final_txt.startswith("✕") else c["error"]
            self.lbl_total.setText('<span style="color:%s">%s</span>' % (col, _html.escape(self.final_txt)))
        elif self.activo:
            self.lbl_total.setText('<span style="color:%s">%.1f s</span>' % (c["suave"], time.time() - self.t0))
        else:
            self.lbl_total.setText("")
