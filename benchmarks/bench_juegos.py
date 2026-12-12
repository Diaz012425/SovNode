# -*- coding: utf-8 -*-
import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ)  # vive en benchmarks/ pero corre desde la raiz del proyecto
"""
bench_juegos.py -- banco de los JUEGOS 2D que hace SovNode (pagina HTML con canvas), CON y SIN el kit de arte (juegokit.js).  (2-dic)

Arma el prompt con las MISMAS funciones y en el MISMO orden que el carril real (_project_lane) y hace el mismo post-proceso
(inyectar_libs pega el kit si el juego usa ARTE.*). Asi se compara lo que el usuario recibiria.

  python bench_juegos.py todo                 # genera los 8 juegos con kit y sin kit (16 llamadas, unos 10-20 centavos) y los mide
  python bench_juegos.py generar --etiqueta con_kit
  python bench_juegos.py generar --etiqueta sin_kit --sin-kit
  python bench_juegos.py medir bench_juegos_out/con_kit      # gratis: capturas + errores de consola (necesita Playwright)

Mide: si el juego abre sin errores de consola, si usa el kit, el estilo y tema que eligio, y saca 2 capturas (al abrir y tras
pulsar teclas). NO mide si es divertido ni si las reglas estan bien: para lo visual estan las capturas y reporte.html.
"""
import os, sys, re, json, time, argparse, datetime

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _d in ("", "src", "src/core", "src/ui", "src/tools"):
    p = os.path.join(AQUI, _d)
    if p not in sys.path:
        sys.path.insert(0, p)

MODELO = "claude-haiku-5-5"
PEDIDOS = {
    "naves":      "Hazme un juego de naves espaciales que disparan a oleadas de enemigos.",
    "plataformas": "Haz un juego de plataformas: un personaje que salta, recoge monedas y esquiva enemigos.",
    "snake":      "Haz el juego de la serpiente (snake) con puntaje y niveles de velocidad.",
    "flappy":     "Haz un juego tipo flappy bird.",
    "ladrillos":  "Haz un juego de romper ladrillos con una pelota y una paleta.",
    "pez":        "Haz un juego de un pez que esquiva tiburones en el fondo del mar y come burbujas.",
    "zombis":     "Haz un juego de disparar a zombis que llegan desde los lados, de noche.",
    "carreras":   "Haz un juego de carreras de autos visto desde arriba, esquivando el trafico.",
}


def sistema_real(pedido):
    """Prompt de sistema del carril real para un JUEGO 2D simple (se hace como HTML). Orden copiado de _project_lane (2-dic)."""
    import project_lane as PL
    import orchestrator as O
    en = False
    system = PL.SYSTEM_WEB_ES
    kit = ""
    system += PL.pista_3d_html(pedido, "x.html")
    system += PL.pista_natura(pedido, en)
    system += PL.pista_datos(en)
    dw = PL.diseno_web(pedido, en, forzar=False)
    if dw:
        if "[KIT WEB DE SOVNODE]" in dw:
            kit = dw
            system = PL.adaptar_base_kit(system, en)
        else:
            system += dw
    try:
        system += O._guia_codigo(pedido, "Español")
    except Exception:
        pass
    guia = O._estilo_guia(pedido, "Español", ayudas_ok=True) or ""
    if guia and PL.guia_arte_juego(pedido, en):
        guia = ""
    system += guia
    try:
        system += PL.presupuesto_lineas(pedido, en)
    except Exception:
        pass
    arte_in = PL.arte_en_linea(pedido, "Español", kit=bool(kit)) or ""
    if PL.guia_arte_juego(pedido, en):
        arte_in = PL.ARTE_JUEGO_DIR_ES
    system += arte_in
    system += PL.guia_arte_juego(pedido, en)
    system += kit
    prompt = pedido.strip() + PL.recordatorio_s3d(pedido, en) + (PL.recordatorio_kit(en) if kit else "")
    return system, prompt


def generar(args):
    if args.sin_kit:
        os.environ["SOVNODE_ARTE_KIT"] = "0"
    else:
        os.environ.pop("SOVNODE_ARTE_KIT", None)
    import bench_web as B
    import project_lane as PL
    key = B._clave()
    if not key:
        sys.exit("No encontre la clave de API (ni ANTHROPIC_API_KEY ni la guardada por SovNode).")
    nombres = [n.strip() for n in (args.solo or ",".join(PEDIDOS)).split(",") if n.strip() in PEDIDOS]
    et = args.etiqueta or (("sin_kit_" if args.sin_kit else "con_kit_") + datetime.datetime.now().strftime("%Y%m%d_%H%M%S"))
    out = os.path.join(AQUI, "bench_juegos_out", et)
    os.makedirs(out, exist_ok=True)
    gastos, total = {}, 0.0
    for n in nombres:
        pedido = PEDIDOS[n]
        system, prompt = sistema_real(pedido)
        t0 = time.time(); uso = {}; llamadas = 0
        txt, u, stop = B.llamar_una(key, MODELO, system, [{"role": "user", "content": prompt}], 32000)
        llamadas += 1; uso = B._sumar(uso, u)
        k = 0
        while txt.count("```") % 2 == 1 and k < 3:   # respuesta cortada: se pide seguir (como el carril)
            k += 1
            pc = (prompt + "\n\n[Tu respuesta anterior se corto por el limite de salida. Termina el archivo: continua EXACTAMENTE desde el ultimo caracter, "
                  "sin repetir nada, sin abrir un bloque ``` nuevo, y cierra el bloque con ``` al terminar. Final de lo ya escrito:]\n" + txt[-1500:])
            t2, u2, stop = B.llamar_una(key, MODELO, system, [{"role": "user", "content": pc}], 32000)
            llamadas += 1; uso = B._sumar(uso, u2); txt += t2
        plan, archivos = PL.parsear(txt)
        htmls = {kk: v for kk, v in archivos.items() if kk.lower().endswith((".html", ".htm"))}
        errores = PL.verificar(htmls, extra_dir=out, correr=False)[0] if htmls else []
        if errores:   # una llamada de correccion, como el carril
            t3, u3, _s = B.llamar_una(key, MODELO, system, [{"role": "user", "content": PL.prompt_correccion(prompt, txt, errores)}], 32000)
            llamadas += 1; uso = B._sumar(uso, u3)
            h3 = {kk: v for kk, v in PL.parsear(t3)[1].items() if kk.lower().endswith((".html", ".htm"))}
            if h3:
                htmls = h3
        c = B.costo(MODELO, uso); total += c
        info = {"pedido": pedido, "kit": not args.sin_kit, "sistema_car": len(system), "llamadas": llamadas, "uso": uso, "costo": round(c, 5),
                "segundos": round(time.time() - t0, 1), "errores_python": errores, "plan": (plan or "")[:800]}
        if not htmls:
            info["fallo"] = "el modelo no devolvio un archivo HTML"
            open(os.path.join(out, n + ".crudo.txt"), "w", encoding="utf-8").write(txt)
        else:
            h0 = list(htmls.values())[0]
            h = PL.inyectar_libs(h0)
            info.update({"lineas_modelo": h0.count("\n") + 1, "usos_kit": len(re.findall(r"\bARTE\.[a-zA-Z]", h0)), "kit_pegado": "SNARTE v1" in h})
            open(os.path.join(out, n + ".html"), "w", encoding="utf-8").write(h)
        gastos[n] = info
        print("%-12s %s  $%.4f  %4.0fs  %d llamada(s)  salida %s tok  usos del kit: %s" % (n, "OK " if htmls else "FALLO", c, info["segundos"], llamadas, uso.get("output_tokens", 0), info.get("usos_kit", "-")))
    json.dump({"modelo": MODELO, "kit": not args.sin_kit, "fecha": datetime.datetime.now().isoformat(timespec="seconds"), "total": round(total, 5), "juegos": gastos},
              open(os.path.join(out, "gastos.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\nTotal: $%.4f -> %s" % (total, out))
    return out


def medir(carpeta):
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        sys.exit("Falta Playwright. Instala con:\n  pip install playwright\n  python -m playwright install chromium")
    res = {}
    archivos = sorted(f for f in os.listdir(carpeta) if f.endswith(".html") and f != "reporte.html")
    with sync_playwright() as pw:
        nav = pw.chromium.launch()
        for f in archivos:
            n = f[:-5]
            pg = nav.new_page(viewport={"width": 960, "height": 680})
            errs = []
            pg.on("pageerror", lambda e, errs=errs: errs.append("pageerror: " + str(e)[:200]))
            pg.on("console", lambda m, errs=errs: errs.append("console.%s: %s" % (m.type, m.text[:200])) if m.type in ("error",) else None)
            pg.goto("file:///" + os.path.abspath(os.path.join(carpeta, f)).replace("\\", "/"))
            pg.wait_for_timeout(1500)
            pg.screenshot(path=os.path.join(carpeta, n + "_1_abrir.png"))
            try:
                pg.mouse.click(480, 340)
                for tecla in ("Enter", "Space"):
                    pg.keyboard.press(tecla); pg.wait_for_timeout(150)
                for tecla in ("ArrowRight", "ArrowUp", "Space", "ArrowLeft", "Space", "ArrowUp"):
                    pg.keyboard.down(tecla); pg.wait_for_timeout(300); pg.keyboard.up(tecla)
                pg.wait_for_timeout(1200)
            except Exception as e:
                errs.append("teclas: %r" % e)
            pg.screenshot(path=os.path.join(carpeta, n + "_2_jugando.png"))
            info = pg.evaluate("() => ({kit: !!window.ARTE && window.ARTE.version === 'SNARTE v1', tema: window.ARTE ? window.ARTE.tema : null, estilo: window.ARTE ? window.ARTE.estilo : null, canvas: document.querySelectorAll('canvas').length})")
            info["errores"] = errs[:8]
            res[n] = info
            print("%-12s errores: %d  canvas: %d  kit: %s  %s/%s" % (n, len(errs), info["canvas"], info["kit"], info["tema"], info["estilo"]))
            pg.close()
        nav.close()
    json.dump(res, open(os.path.join(carpeta, "medida.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    filas = "".join('<tr><td><b>%s</b><br>errores: %d<br>%s</td><td><img src="%s_1_abrir.png"></td><td><img src="%s_2_jugando.png"></td></tr>'
                    % (n, len(i["errores"]), ("kit: %s / %s" % (i["tema"], i["estilo"])) if i["kit"] else "sin kit", n, n) for n, i in res.items())
    open(os.path.join(carpeta, "reporte.html"), "w", encoding="utf-8").write(
        "<!doctype html><meta charset=utf-8><style>body{font-family:sans-serif;background:#222;color:#eee}img{width:440px}td{padding:6px;vertical-align:top}</style><table>" + filas + "</table>")
    sin_err = sum(1 for i in res.values() if not i["errores"])
    print("Juegos sin errores de consola: %d/%d | reporte: %s" % (sin_err, len(res), os.path.join(carpeta, "reporte.html")))
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("accion", choices=["generar", "medir", "todo"])
    ap.add_argument("carpeta", nargs="?")
    ap.add_argument("--etiqueta")
    ap.add_argument("--solo")
    ap.add_argument("--sin-kit", action="store_true")
    a = ap.parse_args()
    if a.accion == "generar":
        generar(a)
    elif a.accion == "medir":
        medir(a.carpeta)
    else:
        et = datetime.datetime.now().strftime("%m%d_%H%M")
        a.sin_kit = False; a.etiqueta = "con_kit_" + et; c1 = generar(a)
        a.sin_kit = True; a.etiqueta = "sin_kit_" + et; c2 = generar(a)
        os.environ.pop("SOVNODE_ARTE_KIT", None)
        medir(c1); medir(c2)
        print("\nListo. Compara: %s\\reporte.html y %s\\reporte.html" % (c1, c2))


if __name__ == "__main__":
    main()
