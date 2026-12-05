"""Revisor de paginas: abre un .html ESCONDIDO con el motor del navegador de SovNode (QtWebEngine), espera unos segundos
y devuelve por stdout UNA linea JSON con los errores de consola. Corre como proceso aparte (si se cuelga o falla,
SovNode no se entera). Uso:  python revisor_pagina.py archivo.html [--segundos 4] [--captura salida.png]

Salida: {"ok": true|false|null, "errores": [...], "red": bool, "canvas": [ancho, alto]|null, "motivo": "..."}
  ok=null  -> no se pudo revisar (sin QtWebEngine, sin WebGL, tiempo agotado): NO es un error de la pagina.
  red=true -> hubo fallos de red (CDN sin internet): tampoco se puede culpar al codigo.
"""
import json
import os
import sys


def _salir(d):
    sys.stdout.write(json.dumps(d, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def main(argv):
    if len(argv) < 2:
        _salir({"ok": None, "motivo": "falta el archivo"}); return 0
    ruta = os.path.abspath(argv[1])
    seg = 4.0
    captura = None
    if "--segundos" in argv:
        seg = float(argv[argv.index("--segundos") + 1])
    if "--captura" in argv:
        captura = argv[argv.index("--captura") + 1]
    # MODO FOTOS (paginas web normales): varias capturas por scroll + movil, o las vistas que pida el modelo (--ver archivo.json).
    fotos_dir = argv[argv.index("--fotos") + 1] if "--fotos" in argv else None
    ver_plan = None
    if "--ver" in argv:
        try:
            with open(argv[argv.index("--ver") + 1], encoding="utf-8") as _fv:
                ver_plan = json.load(_fv)
        except Exception:
            ver_plan = None
    # NO se usa QT_QPA_PLATFORM=offscreen: ahi Chromium no tiene GPU y no hay WebGL (medido 28-nov: "WebGL2 not available").
    # Se usa una ventana normal marcada para no mostrarse en pantalla (WA_DontShowOnScreen). SOVNODE_REVISOR_OFFSCREEN=1 vuelve al modo viejo.
    if os.environ.get("SOVNODE_REVISOR_OFFSCREEN", "0") == "1":
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    os.environ.setdefault("QTWEBENGINE_CHROMIUM_FLAGS", "--ignore-gpu-blocklist --enable-unsafe-swiftshader --enable-webgl")
    try:
        from PyQt6.QtWidgets import QApplication
        from PyQt6.QtCore import QUrl, QTimer, Qt
        from PyQt6.QtWebEngineWidgets import QWebEngineView
        from PyQt6.QtWebEngineCore import QWebEnginePage, QWebEngineSettings
    except Exception as e:
        _salir({"ok": None, "motivo": "sin QtWebEngine: %r" % (e,)}); return 0

    errores, avisos = [], []

    class Pagina(QWebEnginePage):
        def javaScriptConsoleMessage(self, level, mensaje, linea, origen):
            if "fonts.googleapis.com" in str(origen) or "fonts.gstatic.com" in str(origen) or "fonts.googleapis.com" in str(mensaje):
                return   # fuentes de Google sin internet: la pagina usa la letra de respaldo; no es un error del codigo ni de la red de la pagina
            try:
                es_error = level == QWebEnginePage.JavaScriptConsoleMessageLevel.ErrorMessageLevel
            except Exception:
                es_error = False
            texto = "%s (linea %s)" % (str(mensaje)[:300], linea)
            (errores if es_error else avisos).append(texto)

    app = QApplication([argv[0]])
    vista = QWebEngineView()
    pagina = Pagina(vista)
    vista.setPage(pagina)
    st = pagina.settings()
    for nombre in ("LocalContentCanAccessRemoteUrls", "WebGLEnabled", "Accelerated2dCanvasEnabled"):
        with_attr = getattr(QWebEngineSettings.WebAttribute, nombre, None)
        if with_attr is not None:
            st.setAttribute(with_attr, True)
    vista.resize(1200, 800)
    vista.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)   # existe y pinta, pero no aparece en tu pantalla
    vista.show()
    estado = {"cargo": None, "canvas": None}

    def al_cargar(ok):
        estado["cargo"] = bool(ok)
    pagina.loadFinished.connect(al_cargar)

    def hacer_fotos():
        from PyQt6.QtCore import QTimer as _QT
        red = any(("net::err" in e.lower() or "failed to load resource" in e.lower() or "failed to fetch" in e.lower()
                   or "failed to resolve module" in e.lower()) for e in errores)
        res = {"ok": not errores, "errores": errores[:8], "red": red, "avisos": avisos[:5], "fotos": [], "modo": "fotos"}
        os.makedirs(fotos_dir, exist_ok=True)

        def fin_fotos():
            if estado["cargo"] is False:
                _salir({"ok": None, "motivo": "la pagina no cargo", "errores": errores[:8], "red": red})
            else:
                _salir(res)
            app.quit()

        def tomar(plan, i, v, movil):
            try:
                img = vista.grab().toImage()
                if not movil and img.width() > 800:
                    img = img.scaledToWidth(800, Qt.TransformationMode.SmoothTransformation)
                ruta_png = os.path.join(fotos_dir, "ojos_%d.png" % i)
                img.save(ruta_png)
                if "sel" in v:
                    et = "%s: seccion %s" % ("movil" if movil else "escritorio", str(v["sel"])[:40])
                else:
                    et = "%s: desplazada %d px" % ("movil" if movil else "escritorio", int(v.get("y", 0)))
                res["fotos"].append({"archivo": ruta_png, "etiqueta": et})
            except Exception:
                pass
            if movil and not res.get("desborde_movil_medido"):
                res["desborde_movil_medido"] = True
                pagina.runJavaScript("document.documentElement.scrollWidth>window.innerWidth+2",
                                     lambda r: (res.__setitem__("desborde_movil", bool(r)), paso(plan, i + 1)))
            else:
                paso(plan, i + 1)

        def paso(plan, i):
            if i >= len(plan):
                return fin_fotos()
            v = plan[i] if isinstance(plan[i], dict) else {}
            movil = bool(v.get("movil"))
            ancho, altov = (390, 844) if movil else (1200, 800)
            cambio = (vista.width(), vista.height()) != (ancho, altov)
            if cambio:
                vista.resize(ancho, altov)
            if "sel" in v:
                js = ("(function(){try{var e=document.querySelector(%s);if(!e)return false;e.scrollIntoView({block:'start',behavior:'instant'});return true}catch(x){return false}})()"
                      % json.dumps(str(v["sel"])))
            else:
                js = "(function(){window.scrollTo({top:%d,left:0,behavior:'instant'});return true})()" % max(0, int(v.get("y", 0)))
            pagina.runJavaScript(js, lambda _r: _QT.singleShot(1000 if cambio else 700, lambda: tomar(plan, i, v, movil)))

        def con_alto(alto):
            alto = int(alto or 800)
            res["alto"] = alto
            plan = ver_plan
            if not plan:
                n = max(1, min(5, -(-alto // 800)))
                ys = [0] if n == 1 else [round(k * (alto - 800) / (n - 1)) for k in range(n)]
                plan = [{"y": y} for y in ys] + [{"movil": True, "y": 0}, {"movil": True, "y": 1100}]
            paso(list(plan)[:8], 0)
        pagina.runJavaScript("Math.max(document.documentElement.scrollHeight,document.body?document.body.scrollHeight:0)", con_alto)

    def terminar():
        if fotos_dir:
            return hacer_fotos()
        def con_canvas(info):
            info = info if isinstance(info, dict) else {}
            v = info.get("canvas")
            estado["canvas"] = v
            sin_webgl = info.get("webgl2") is False or any("webgl" in e.lower() and ("not supported" in e.lower() or "not available" in e.lower() or "could not create" in e.lower() or "context" in e.lower())
                            for e in errores + avisos)
            red = any(("net::err" in e.lower() or "failed to load resource" in e.lower() or "failed to fetch" in e.lower()
                       or "failed to resolve module" in e.lower()) for e in errores)
            def fin(img_pre=None, nombres=None):
                cap_ok = None
                if captura:
                    cap_ok = False
                    try:
                        from PyQt6.QtCore import QRect
                        img = img_pre if img_pre is not None else vista.grab().toImage()
                        r = info.get("rect") if img_pre is None else None
                        if r and len(r) == 4 and r[2] > 80 and r[3] > 80:
                            x, y, w, h = [int(t) for t in r]
                            x, y = max(0, x), max(0, y)
                            rec = QRect(x, y, min(w, img.width() - x), min(h, img.height() - y))
                            if rec.width() > 80 and rec.height() > 80:
                                img = img.copy(rec)
                        if img_pre is None and img.width() > 900:
                            img = img.scaledToWidth(900, Qt.TransformationMode.SmoothTransformation)
                        # imagen en blanco/negra (el motor no pinto el 3D): no sirve para criticar
                        vistos = set()
                        for iy in range(0, img.height(), max(1, img.height() // 24)):
                            for ix in range(0, img.width(), max(1, img.width() // 24)):
                                c = img.pixelColor(ix, iy)
                                vistos.add((c.red() // 12, c.green() // 12, c.blue() // 12))
                        cap_ok = len(vistos) >= 8
                        if cap_ok:
                            img.save(captura)
                    except Exception:
                        cap_ok = False
                if estado["cargo"] is False:
                    _salir({"ok": None, "motivo": "la pagina no cargo", "errores": errores[:8], "red": red, "canvas": v})
                elif sin_webgl:
                    _salir({"ok": None, "motivo": "este equipo no dio WebGL al revisor", "errores": errores[:8], "red": red, "canvas": v})
                else:
                    _salir({"ok": not errores, "errores": errores[:8], "red": red, "canvas": v, "avisos": avisos[:5], "captura_ok": cap_ok,
                            "medidas": info.get("med"), "calidad": info.get("cal"), "vistas": nombres})
                app.quit()
            def multivista():
                """HOJA DE 4 VISTAS (3/4, lado, arriba, frente) en una sola imagen 2x2: Ojos ve el modelo desde varios angulos por el precio
                de una imagen. Si la pagina no tiene S3D.vista, o algo falla, se cae a la captura unica de siempre."""
                if os.environ.get("SOVNODE_OJOS_VISTAS", "1") == "0":
                    return fin()
                nombres = ["3/4", "lado", "arriba", "frente"]
                tiles = []

                def recortar():
                    from PyQt6.QtCore import QRect
                    img = vista.grab().toImage()
                    r = info.get("rect")
                    if r and len(r) == 4 and r[2] > 80 and r[3] > 80:
                        x, y, w, h = [int(t) for t in r]
                        x, y = max(0, x), max(0, y)
                        rec = QRect(x, y, min(w, img.width() - x), min(h, img.height() - y))
                        if rec.width() > 80 and rec.height() > 80:
                            img = img.copy(rec)
                    return img

                def componer():
                    try:
                        from PyQt6.QtGui import QImage, QPainter, QColor, QFont
                        ancho = 600
                        ts = [t.scaledToWidth(ancho, Qt.TransformationMode.SmoothTransformation) for t in tiles]
                        alto = min(t.height() for t in ts)
                        hoja = QImage(ancho * 2, alto * 2, QImage.Format.Format_RGB32)
                        hoja.fill(QColor("#101010"))
                        pt = QPainter(hoja)
                        for k, t in enumerate(ts):
                            x, y = (k % 2) * ancho, (k // 2) * alto
                            pt.drawImage(x, y, t.copy(0, 0, ancho, alto))
                            pt.setPen(QColor("#ffffff"))
                            pt.setFont(QFont("Arial", 11, QFont.Weight.Bold))
                            pt.drawText(x + 8, y + 20, "%d  %s" % (k + 1, nombres[k]))
                        pt.end()
                        fin(hoja, nombres)
                    except Exception:
                        fin()

                def tomar(i):
                    try:
                        tiles.append(recortar())
                    except Exception:
                        return fin()
                    paso(i + 1)

                def despues(i, ok):
                    if not ok:
                        return fin()                  # sin S3D.vista: captura unica
                    QTimer.singleShot(450, lambda: tomar(i))

                def paso(i):
                    if i >= len(nombres):
                        return componer()
                    pagina.runJavaScript(
                        "(function(){try{return !!(window.__S3D&&window.__S3D.vista&&window.__S3D.vista(%s))}catch(e){return false}})()" % json.dumps(nombres[i]),
                        lambda ok, i=i: despues(i, ok))
                paso(0)

            if captura:
                QTimer.singleShot(500, multivista)       # deja que el scroll y el dibujo terminen antes de fotografiar
            else:
                fin()
        js = ("(function(){var c=document.querySelector('canvas');var g=null;"
              "try{g=!!document.createElement('canvas').getContext('webgl2')}catch(e){g=false}"
              "var rc=null;if(c){try{c.scrollIntoView({block:'center'});var b=c.getBoundingClientRect();rc=[b.left,b.top,b.width,b.height]}catch(e){}}"
              "var md=null;try{if(window.__S3D&&window.__S3D.medir){md=window.__S3D.medir();}}catch(e){md=null}"
              "var ca=null;try{if(window.__S3D&&window.__S3D.calidad){ca=window.__S3D.calidad();}}catch(e){ca=null}"
              "return {canvas:c?[c.width,c.height]:null, webgl2:g, rect:rc, med:md, cal:ca}})()")
        pagina.runJavaScript(js, con_canvas)

    QTimer.singleShot(int(seg * 1000), terminar)

    def tiempo_agotado():
        _salir({"ok": None, "motivo": "tiempo agotado", "errores": errores[:8]})
        app.quit()
    QTimer.singleShot(int((seg + 20) * 1000), tiempo_agotado)
    vista.setUrl(QUrl.fromLocalFile(ruta))
    app.exec()
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv))
    except Exception as e:                           # nunca dejar al llamador sin respuesta
        _salir({"ok": None, "motivo": "fallo interno del revisor: %r" % (e,)})
        sys.exit(0)
