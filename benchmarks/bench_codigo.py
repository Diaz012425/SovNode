# -*- coding: utf-8 -*-
import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ)  # vive en benchmarks/ pero corre desde la raiz del proyecto
"""
bench_codigo.py -- ¿Python o HTML? ¿cuanto cuesta cada uno y ayuda un limite de tamano?  (creado 2026-11-30)
Solo Haiku 5.5. Reusa llamar/costo/clave de bench_web.py (misma carpeta).

  python bench_codigo.py generar                 # 2 pedidos x 4 variantes = 8 llamadas (~4 centavos en total)
  python bench_codigo.py generar --solo mario    # un pedido
  python bench_codigo.py medir benchmark_codigo_out/<fecha>   # sintaxis, ejecucion corta, errores JS (si hay Playwright/pygame)

VARIANTES: py_base | py_corto (Python/pygame)  y  html_base | html_corto (un .html con canvas).
'corto' = presupuesto de lineas + codigo compacto. Mide: tokens de salida, costo, lineas, si funciona.
Sin ejecutar el juego a mano NO se sabe si juega bien: la medicion automatica solo ve si arranca sin errores.
"""
import os, sys, re, json, time, argparse, datetime, ast, subprocess
AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, AQUI)
import bench_web as B

MODELO = "claude-haiku-5-5"
PEDIDOS = {
    "mario": {"py": "Hazme un juego de Mario basico en Python con pygame: salto, monedas, enemigos, un nivel y puntaje.",
              "html": "Hazme un juego de Mario basico en una pagina HTML con canvas: salto, monedas, enemigos, un nivel y puntaje."},
    "agar": {"py": "Hazme un juego tipo agar.io en Python con pygame: una celula que sigue al mouse, comida, enemigos mas grandes y mas chicos, puntaje.",
             "html": "Hazme un juego tipo agar.io en una pagina HTML con canvas: una celula que sigue al mouse, comida, enemigos mas grandes y mas chicos, puntaje."},
}
CORTO_PY = ("\n\n[PRESUPUESTO] Planea antes de escribir y NO pases de 250-350 lineas: datos del nivel en listas/tablas, funciones reutilizables, "
            "sin comentarios largos ni codigo repetido, sin clases innecesarias. Debe funcionar completo y terminar con el RESUMEN FINAL corto.")
CORTO_HTML = ("\n\n[PRESUPUESTO] Planea antes de escribir y NO pases de 250-350 lineas en total: CSS minimo, datos del nivel en listas/tablas, "
              "funciones reutilizables, sin comentarios largos ni codigo repetido. Debe funcionar completo y terminar con </html> y el RESUMEN FINAL corto.")
VARIANTES = {"py_base": ("py", False), "py_corto": ("py", True), "html_base": ("html", False), "html_corto": ("html", True)}


def sistema(tipo, corto, pedido):
    import project_lane as PL
    import orchestrator as O
    s = PL.SYSTEM_WEB_ES if tipo == "html" else PL.SYSTEM_ES
    s += O._guia_codigo(pedido, "Español")
    s += O._estilo_guia(pedido, "Español", ayudas_ok=False)
    return s + ((CORTO_HTML if tipo == "html" else CORTO_PY) if corto else "")


def sacar(txt, tipo):
    if tipo == "html":
        return B.sacar_html(txt)
    m = re.search(r"FILE:[^\n]*\n```python\n(.*?)```", txt, re.S) or re.search(r"```python\n(.*?)```", txt, re.S)
    if m:
        return m.group(1).strip()
    m = re.search(r"```python\n(.*)", txt, re.S)   # cortada: se rescata
    return m.group(1).strip() if m else ""


def generar(a):
    key = B._clave()
    if not key:
        print("No encontre tu clave de API."); return 1
    solo = a.solo.split(",") if a.solo else list(PEDIDOS)
    carpeta = os.path.join(AQUI, "benchmark_codigo_out", datetime.datetime.now().strftime("%Y%m%d_%H%M%S"))
    os.makedirs(carpeta, exist_ok=True)
    print("Carpeta:", carpeta)
    filas, total = [], 0.0
    for nombre in solo:
        for v, (tipo, corto) in VARIANTES.items():
            if total >= a.tope:
                print("TOPE de gasto alcanzado."); break
            ped = PEDIDOS[nombre][tipo]
            t0 = time.time()
            try:
                txt, u, fin, nc = B.llamar(key, MODELO, sistema(tipo, corto, ped), ped, a.max_tokens)
            except KeyboardInterrupt:
                print("\nInterrumpido."); total = 1e9; break
            except Exception as e:
                print("  ERROR", nombre, v, repr(e)); continue
            cod = sacar(txt, tipo)
            ext = "html" if tipo == "html" else "py"
            arch = "%s__%s.%s" % (nombre, v, ext)
            open(os.path.join(carpeta, "%s__%s.crudo.txt" % (nombre, v)), "w", encoding="utf-8").write(txt)
            if cod:
                open(os.path.join(carpeta, arch), "w", encoding="utf-8").write(cod)
            c = B.costo(MODELO, u); total += c
            lin = len(cod.splitlines())
            sint = ""
            if tipo == "py" and cod:
                try: ast.parse(cod); sint = "sintaxis ok"
                except SyntaxError as e: sint = "ERROR de sintaxis l.%s" % e.lineno
            filas.append({"pedido": nombre, "variante": v, "archivo": arch if cod else None, "salida_tokens": u.get("output_tokens", 0),
                          "costo_usd": round(c, 5), "lineas": lin, "segundos": round(time.time() - t0, 1), "fin": fin, "continuaciones": nc, "sintaxis": sint})
            print("  %-6s %-11s $%.4f  %5d tok  %4d lineas  %s%s" % (nombre, v, c, u.get("output_tokens", 0), lin, sint,
                  "  (+%d cont)" % nc if nc else ""))
            json.dump(filas, open(os.path.join(carpeta, "gastos.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\nGASTO TOTAL: $%.4f" % total)
    print("Resumen por variante:")
    for v in VARIANTES:
        f = [x for x in filas if x["variante"] == v]
        if f:
            print("  %-11s costo medio $%.4f  tokens medios %d  lineas medias %d" % (v, sum(x["costo_usd"] for x in f) / len(f),
                  sum(x["salida_tokens"] for x in f) / len(f), sum(x["lineas"] for x in f) / len(f)))
    print("Siguiente:  python bench_codigo.py medir \"%s\"" % carpeta)
    return 0


def medir(a):
    filas = json.load(open(os.path.join(a.carpeta, "gastos.json"), encoding="utf-8"))
    pw = None
    try:
        from playwright.sync_api import sync_playwright; pw = sync_playwright
    except Exception:
        print("(sin Playwright: no se miden las paginas HTML)")
    for f in filas:
        if not f["archivo"]:
            f["arranca"] = "sin codigo"; continue
        ruta = os.path.join(a.carpeta, f["archivo"])
        if f["archivo"].endswith(".py"):
            env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
            try:
                r = subprocess.run([sys.executable, ruta], capture_output=True, text=True, timeout=4, env=env, cwd=a.carpeta)
                f["arranca"] = "TERMINO con error: " + (r.stderr.strip().splitlines() or ["?"])[-1][:120] if r.returncode else "termino solo (codigo 0)"
            except subprocess.TimeoutExpired:
                f["arranca"] = "corre 4 s sin errores"
            except Exception as e:
                f["arranca"] = "no se pudo correr: %r" % e
        elif pw:
            with pw() as p:
                br = p.chromium.launch(); pg = br.new_page(viewport={"width": 1000, "height": 700}); errs = []
                pg.on("pageerror", lambda e: errs.append(str(e)[:100])); pg.on("console", lambda m: errs.append(m.text[:100]) if m.type == "error" else None)
                pg.goto("file:///" + os.path.abspath(ruta).replace("\\", "/")); pg.wait_for_timeout(1500)
                pg.mouse.move(300, 300); pg.keyboard.press("ArrowRight"); pg.keyboard.press("Space"); pg.wait_for_timeout(1000)
                f["canvas"] = pg.evaluate("document.querySelectorAll('canvas').length")
                pg.screenshot(path=ruta + ".png"); br.close()
            f["arranca"] = ("ERRORES JS: " + "; ".join(errs[:2])) if errs else "sin errores JS"
        print("%-6s %-11s $%.4f %5d tok %4d lin | %s" % (f["pedido"], f["variante"], f["costo_usd"], f["salida_tokens"], f["lineas"], f.get("arranca", "-")))
    json.dump(filas, open(os.path.join(a.carpeta, "resultados.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest="cmd", required=True)
    g = sp.add_parser("generar"); g.add_argument("--solo"); g.add_argument("--tope", type=float, default=0.15); g.add_argument("--max-tokens", type=int, default=10000, dest="max_tokens")
    m = sp.add_parser("medir"); m.add_argument("carpeta")
    a = ap.parse_args(); sys.exit(generar(a) if a.cmd == "generar" else medir(a))
