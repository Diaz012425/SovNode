# verificar_sovnode.py -- revisa SovNode sin usar la API ni gastar dinero.
# Uso (desde la carpeta MonolitoPersonal):  python verificar_sovnode.py
# Crea la ventana en modo invisible (offscreen), prueba lo que se puede automatizar y dice OK / FALLO.
# No toca tus chats, plugins ni Arte reales (usa carpetas temporales).
import os, sys, time, tempfile, traceback, subprocess, shutil

RAIZ = os.path.dirname(os.path.abspath(__file__))
TMP = tempfile.mkdtemp(prefix="sov_verif_")
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["SOVNODE_PLUGINS_DIR"] = os.path.join(TMP, "plugins")
os.environ["SOVNODE_ARTE_DIR"] = os.path.join(TMP, "arte")
for s in ("src", "src/core", "src/tools", "src/ui"):
    sys.path.insert(0, os.path.join(RAIZ, s))
os.chdir(RAIZ)

RES = []   # (nombre, ok, detalle)


def chk(nombre, fn):
    t = time.time()
    try:
        d = fn()
        RES.append((nombre, True, d if isinstance(d, str) else ""))
        print("  OK     %s %s" % (nombre, ("- " + d) if isinstance(d, str) and d else ""))
    except Exception as e:
        RES.append((nombre, False, "%s: %s" % (type(e).__name__, e)))
        print("  FALLO  %s -> %s: %s" % (nombre, type(e).__name__, e))
        tb = traceback.format_exc().strip().splitlines()
        print("         " + "\n         ".join(tb[-4:]))


def ok(cond, msg="condicion falsa"):
    if not cond:
        raise AssertionError(msg)


print("== 1. La ventana arranca")
S = None
w = None
app = None


def _abrir():
    global S, w, app
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    from PyQt6.QtCore import QObject, QEvent
    from PyQt6.QtWidgets import QWidget as _QW

    class _Fantasmas(QObject):   # ventanas que aparecen ANTES de la principal (parpadeos al arrancar)
        def eventFilter(self, o, e):
            if e.type() == QEvent.Type.Show and isinstance(o, _QW) and o.isWindow():
                FANTASMAS.append(type(o).__name__ + ("#" + o.objectName() if o.objectName() else ""))
            return False
    global _filtro_f
    _filtro_f = _Fantasmas()
    app.installEventFilter(_filtro_f)
    import sovnode_qt as S_
    S = S_
    w = S.MainWindow()
    app.removeEventFilter(_filtro_f)
    w.resize(1440, 900)
    w.show()
    app.processEvents()
    return "ventana creada"


FANTASMAS = []
chk("importar y crear MainWindow", _abrir)
chk("sin ventanas sueltas al arrancar", lambda: (ok(not FANTASMAS, "se abrieron %d ventanas antes de la principal: %s" % (len(FANTASMAS), FANTASMAS[:6])), "0 ventanas")[1])
if w is None:
    print("\nLa ventana no abre: lo demas de la interfaz no se puede probar. Pega el error de arriba.")


def esperar(n=10):
    for _ in range(n):
        app.processEvents()
        time.sleep(0.03)


if w is not None:
    from PyQt6.QtWidgets import QPushButton, QListWidget, QWidget

    print("== 2. Ajustes")

    def _ajustes():
        dlg = w._settings_dialog   # se muestra con show() (el boton usa exec(), que bloquearia el script)
        dlg.show()
        esperar()
        cats = dlg.findChild(QListWidget, "settingsCats")
        ok(cats is not None and cats.count() >= 5, "faltan paginas en Ajustes")
        for i in range(cats.count()):
            cats.setCurrentRow(i)
            esperar(3)
        # ningun widget movido fue borrado por Qt
        muertos = 0
        for ref in getattr(w, "_aj_refs", []) or []:
            try:
                ref.isVisible()
            except RuntimeError:
                muertos += 1
        ok(muertos == 0, "%d widgets borrados por Qt" % muertos)
        return "%d paginas recorridas" % cats.count()

    chk("abrir Ajustes y recorrer todas las paginas", _ajustes)

    print("== 3. Arte y Plugins como secciones")

    def _vistas():
        w.btn_arte.click(); esperar()
        ok(w._vista_actual == "arte", "no cambio a Arte")
        w.btn_plugins.click(); esperar(20)
        ok(w._vista_actual == "plugins", "no cambio a Plugins")
        extra = [x for x in app.topLevelWidgets() if x.isVisible() and x is not w and x is not getattr(w, "_settings_dialog", None)]
        ok(not extra, "se abrieron ventanas aparte: %s" % [x.objectName() for x in extra])
        w._on_new_tab_clicked(); esperar()
        ok(w._vista_actual == "chat", "Crear no vuelve al chat")
        return "arte -> plugins -> chat sin ventanas extra"

    chk("cambiar entre chat / Arte / Plugins", _vistas)

    def _tema_idioma():
        for _ in range(2):
            w._on_theme_changed("Cyberpunk Dark"); esperar()
            w.btn_arte.click(); esperar()
            w._on_theme_changed("Dark"); esperar()
            w.btn_plugins.click(); esperar()
        w._on_lang_changed("English"); esperar(8)
        w.btn_arte.click(); esperar(); w.btn_plugins.click(); esperar(15)
        w._on_lang_changed("Español"); esperar(8)
        w.btn_arte.click(); esperar(); w._on_new_tab_clicked(); esperar()
        return "tema e idioma cambiados con las secciones abiertas"

    chk("cambiar tema e idioma con Arte/Plugins", _tema_idioma)

    def _reabrir_plugins():
        for _ in range(4):
            w.btn_plugins.click(); esperar(2)
            w._on_new_tab_clicked(); esperar(2)
        esperar(40)  # deja que terminen los hilos de logos
        return "reabrir Plugins 4 veces sin cerrarse"

    chk("reabrir Plugins rapido (hilos de logos)", _reabrir_plugins)

    print("== 4. Caja de chat")

    def _caja():
        ok(hasattr(w, "send_button") and hasattr(w, "stop_button"), "faltan botones")
        ok(w.send_button.parent() is not None and w.send_button.parent().objectName() != "", "boton enviar sin padre")
        # el boton de la bocina ya no debe verse
        bocinas = [b for b in w.findChildren(QPushButton) if b.isVisibleTo(w) and ("speak" in b.objectName().lower() or "tts" in b.objectName().lower())]
        ok(not bocinas, "sigue visible el boton de voz: %s" % [b.objectName() for b in bocinas])
        # el texto largo no queda tapado por el boton
        w.input_field.setPlainText("linea larga " * 80); esperar(3)
        g = w.input_field.geometry()
        ok(g.width() > 100, "caja sin ancho")
        w.input_field.clear()
        return "enviar dentro de la caja, sin bocina"

    chk("flecha enviar / sin bocina", _caja)

    print("== 5. Carpetas por chat")

    def _carpetas():
        A = os.path.join(TMP, "carpA"); B = os.path.join(TMP, "carpB")
        os.makedirs(A); os.makedirs(B)
        w._chat_sessions[w._active_session_index]["title"] = "chat de prueba"   # un chat sin mensajes no crea otro nuevo
        w._aplicar_carpetas([A], A); w._snapshot_current_session()
        ok(w._chat_sessions[w._active_session_index]["carpetas"] == [A], "el chat 1 no guardo su carpeta")
        w._on_new_tab_clicked(); esperar()
        ok(w._lista_carpetas() == [], "un chat nuevo debe empezar sin carpetas, tiene: %s" % w._lista_carpetas())
        w._aplicar_carpetas([B], B)
        ok(w._lista_carpetas() == [B], "no se aplico la carpeta del chat 2")
        ok(A not in w._lista_carpetas(), "la carpeta del chat 1 aparece en el chat 2")
        return "chat nuevo vacio, carpetas separadas"

    chk("cada chat con sus carpetas", _carpetas)

if w is not None:
    print("== 5b. Caja: chip de carpeta, cola, soltar archivos (5-dic)")

    def _caja2():
        from unittest.mock import MagicMock
        from PyQt6.QtTest import QTest
        from PyQt6.QtCore import Qt as _Qt
        f = w.input_field
        ok(f.verticalScrollBarPolicy() == _Qt.ScrollBarPolicy.ScrollBarAlwaysOff, "sigue la barra de scroll en la caja")
        C = os.path.join(TMP, "carpC"); os.makedirs(C, exist_ok=True)
        w._aplicar_carpetas([C], C); esperar()
        ok(not w._chip_carpeta.isHidden() and "carpC" in w._chip_carpeta.text(), "no sale el chip de la carpeta")
        enviados = []
        real = S.StreamTurnWorker
        S.StreamTurnWorker = lambda *a, **k: (enviados.append(1), MagicMock())[1]   # sin llamar a la API
        clave = getattr(w.orchestrator, "cloud_api_key", None)
        if not clave:
            w.orchestrator.cloud_api_key = "x"
        try:
            w._aclar_saltar = True
            f.setPlainText("prueba uno"); QTest.keyClick(f, _Qt.Key.Key_Return); esperar()
            ok(len(enviados) == 1, "Enter no envio")
            f.setPlainText("prueba dos"); QTest.keyClick(f, _Qt.Key.Key_Return); esperar()
            ok(len(w._cola) == 1 and len(enviados) == 1, "el segundo mensaje no quedo en cola")
            w._on_turn_completed(None, ""); esperar(50)
            ok(len(enviados) == 2 and not w._cola, "la cola no salio al terminar el turno")
            w._on_turn_completed(None, ""); esperar(5)
        finally:
            S.StreamTurnWorker = real
            if not clave:
                w.orchestrator.cloud_api_key = clave
        from PyQt6.QtCore import QMimeData, QUrl, QPointF
        from PyQt6.QtGui import QDropEvent, QDragEnterEvent
        ruta = os.path.join(C, "pagina.html"); open(ruta, "w").write("<html></html>")
        md = QMimeData(); md.setUrls([QUrl.fromLocalFile(ruta)])
        vp = w.chat_scroll.viewport(); pos = QPointF(vp.width() / 2, vp.height() / 2)
        app.sendEvent(vp, QDragEnterEvent(pos.toPoint(), _Qt.DropAction.CopyAction, md, _Qt.MouseButton.NoButton, _Qt.KeyboardModifier.NoModifier))
        app.sendEvent(vp, QDropEvent(pos, _Qt.DropAction.CopyAction, md, _Qt.MouseButton.NoButton, _Qt.KeyboardModifier.NoModifier)); esperar()
        ok(any(a["name"] == "pagina.html" for a in w._attachments), "soltar un .html en el chat no lo adjunto")
        w._clear_attachment(); w._aplicar_carpetas([], ""); esperar()
        return "chip, Enter, cola y soltar archivos"

    chk("caja de chat nueva", _caja2)

print("== 6. Plugins, kit, idioma (sin ventana)")


def _plugins():
    import plugins_sov as P
    lst = P.listar()
    ok(len(lst) >= 4, "pocos plugins incluidos: %d" % len(lst))
    cat = P.catalogo()
    ok(len(cat) >= 7, "catalogo con %d" % len(cat))
    ok(any(c.get("verificado") for c in cat), "ningun plugin verificado")
    return "%d incluidos, %d en catalogo" % (len(lst), len(cat))


chk("listar plugins y catalogo", _plugins)


def _plugin_ingles():
    import plugins_sov as P
    c = P.candidatos("build a gym landing page with modern design")
    # sin instalar nada puede venir vacio; lo importante es que no falle
    return "candidatos sin instalar: %d (si instalas Frontend design deberia salir 1)" % len(c)


chk("seleccion de plugin con pedido en ingles", _plugin_ingles)


def _kit():
    import kit_dinamico as K
    pc = os.path.join(RAIZ, "src/core/webkit.css"); pj = os.path.join(RAIZ, "src/core/webkit.js")
    ok(os.path.exists(pc) and os.path.exists(pj), "no encontre webkit.css/js en src/core")
    css = open(pc, encoding="utf-8").read(); js = open(pj, encoding="utf-8").read()
    pagina = '<html><body><button class="sn-btn" data-sn-count="3">hola</button></body></html>'
    c2, j2, info = K.kit_a_medida(pagina, css, js)
    ok(len(c2) < len(css), "el CSS a medida no es mas chico")
    ok(len(c2) > 0, "CSS vacio")
    if shutil.which("node") and j2:
        p = os.path.join(TMP, "k.js"); open(p, "w", encoding="utf-8").write(j2)
        r = subprocess.run(["node", "--check", p], capture_output=True, text=True)
        ok(r.returncode == 0, "JS a medida con error de sintaxis: " + r.stderr[:200])
    return "CSS %d -> %d bytes, JS %d -> %d" % (len(css), len(c2), len(js), len(j2 or ""))


chk("kit a medida", _kit)


def _lang():
    import langfix as LF
    LF.poner_idioma("English")
    orig = "[OJOS] abriendo la pagina escondida, sacando una captura y mirandola contra la lista de calidad"
    t = LF.traducir(orig)
    LF.poner_idioma("Español")
    ok(t and t != orig and "EYES" in t, "no traduce")
    return repr(t)


chk("langfix traduce al ingles", _lang)

print("== 7. Tests automaticos existentes")
for t in ("test_arte_galeria", "test_plugins_sov", "test_plugins_claude", "test_langfix", "test_kit_dinamico"):
    def _t(t=t):
        if not os.path.isfile(os.path.join(RAIZ, t + ".py")):
            return "no esta en esta carpeta (se salta)"
        r = subprocess.run([sys.executable, t + ".py"], capture_output=True, text=True, cwd=RAIZ, timeout=170,
                           env=dict(os.environ, QT_QPA_PLATFORM="offscreen"))
        ult = (r.stdout.strip().splitlines() or [""])[-1]
        ok(r.returncode == 0 and "fallos 0" in ult, ult or r.stderr[-200:])
        return ult
    chk(t, _t)

print("\n================ RESUMEN ================")
malos = [r for r in RES if not r[1]]
print("%d pruebas, %d OK, %d con FALLO" % (len(RES), len(RES) - len(malos), len(malos)))
for n, _, d in malos:
    print("  FALLO:", n, "->", d)
print("\nLo que este script NO puede revisar (miralo tu con los ojos):")
print("  - que los logos de GitHub se vean   - que el plugin se use de verdad (log [PLUGINS] active...)")
print("  - que una pagina generada se vea bien con el kit a medida (log [KIT] tailored...)")
print("  - todo en ingles al generar con la API   - el aspecto visual en general")
shutil.rmtree(TMP, ignore_errors=True)
sys.exit(1 if malos else 0)
