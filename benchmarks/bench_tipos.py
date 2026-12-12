# -*- coding: utf-8 -*-
import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ)  # vive en benchmarks/ pero corre desde la raiz del proyecto
"""
bench_tipos.py -- nuevos tipos de pedido: HERRAMIENTAS WEB y SCRIPTS DE PYTHON  (creado 2026-11-30)
Compara, solo con Haiku 5.5, lo que SovNode hace HOY ("actual") contra una guia candidata ("guia").
Solo se reemplaza lo actual si la candidata mide mejor (nota o costo). Reusa bench_web.py / bench_codigo.py (misma carpeta).

  python bench_tipos.py generar --tipo herramientas [--n 2]    # 3 pedidos x 2 configs (~2 centavos)
  python bench_tipos.py generar --tipo scripts [--n 2]
  python bench_tipos.py medir benchmark_tipos_out/<fecha>      # scripts: se ejecutan sobre archivos de ejemplo
  (herramientas: luego  python bench_web.py medir <carpeta>   -> necesita Playwright; si no, pasame los .html)

Que mide en SCRIPTS (automatico, sin juicio humano): sintaxis, --help con codigo 0, ejecucion sobre datos de ejemplo sin
Traceback, que imprima algo, lineas, tokens y costo. NO verifica que el resultado sea el correcto: eso se revisa a mano.
"""
import os, sys, re, json, time, argparse, datetime, ast, subprocess, tempfile, shutil
AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, AQUI)
import bench_web as B
import bench_codigo as C

MODELO = "claude-haiku-5-5"
HERR = {
    "propinas": "Hazme una calculadora de propinas en una pagina web: monto de la cuenta, porcentaje de propina y numero de personas; muestra propina, total y lo que paga cada uno.",
    "pomodoro": "Hazme un temporizador pomodoro en una pagina web: 25 minutos de trabajo y 5 de descanso, iniciar, pausar, reiniciar y un contador de sesiones completadas.",
    "conversor": "Hazme un conversor de unidades en una pagina web: longitud, peso y temperatura, con selector de unidades y resultado al escribir.",
}
SCRIPTS = {
    "organizar": "Hazme un script de Python que organice los archivos de una carpeta en subcarpetas segun su extension (imagenes, documentos, otros). La ruta de la carpeta se recibe como primer argumento.",
    "renombrar": "Hazme un script de Python que renombre todos los archivos de una carpeta con el prefijo de su fecha de modificacion (AAAA-MM-DD_nombre). La ruta de la carpeta se recibe como primer argumento.",
    "csv": "Hazme un script de Python que lea un archivo CSV y muestre por cada columna numerica el minimo, el maximo y el promedio. La ruta del CSV se recibe como primer argumento.",
}
GUIA_HERR = ("\n\n[HERRAMIENTA] Es una herramienta pequena y util, no una pagina de marketing: una sola tarjeta centrada (max-width 480px) con titulo, "
             "campos con <label> visible, resultado grande y claro, calculo en tiempo real (evento input) sin recargar. Valida entradas (vacio, negativo, texto) "
             "con mensaje de error visible en vez de NaN. Boton de reiniciar. Variables CSS, 1 color de marca, buen contraste, responsive sin desborde a 390px, "
             "sin librerias ni emojis. NO pases de 200-250 lineas en total; termina con </html>.")
GUIA_SCRIPT = ("\n\n[SCRIPT] Utilidad de consola robusta y corta: argparse con descripcion y --help; pathlib; sin dependencias externas; funcion main() y "
               "if __name__ == '__main__'. Antes de actuar valida la ruta (existe, es carpeta/archivo) y si falla imprime un mensaje claro en espanol y sale con codigo 1, sin traceback. "
               "Si modifica o mueve archivos: opcion --simular (dry-run) que solo muestra lo que haria, nunca pisa un archivo existente y al final imprime un resumen (cuantos archivos y que hizo). "
               "NO pases de 120 lineas; sin comentarios largos.")


def sistema(tipo, cfg, pedido):
    import project_lane as PL
    import orchestrator as O
    s = PL.SYSTEM_WEB_ES if tipo == "herramientas" else PL.SYSTEM_ES
    s += O._guia_codigo(pedido, "Español") + O._estilo_guia(pedido, "Español", ayudas_ok=False)
    if cfg == "guia":
        s += GUIA_HERR if tipo == "herramientas" else GUIA_SCRIPT
    return s


def generar(a):
    key = B._clave()
    if not key:
        print("No encontre tu clave de API."); return 1
    peds = HERR if a.tipo == "herramientas" else SCRIPTS
    carpeta = os.path.join(AQUI, "benchmark_tipos_out", "%s_%s" % (a.tipo, datetime.datetime.now().strftime("%Y%m%d_%H%M%S")))
    os.makedirs(carpeta, exist_ok=True); print("Carpeta:", carpeta)
    filas, total = [], 0.0
    for nombre, ped in peds.items():
        for cfg in ("actual", "guia"):
            for i in range(1, a.n + 1):
                if total >= a.tope:
                    print("TOPE alcanzado."); break
                t0 = time.time()
                try:
                    txt, u, fin, nc = B.llamar(key, MODELO, sistema(a.tipo, cfg, ped), ped, a.max_tokens)
                except KeyboardInterrupt:
                    print("\nInterrumpido."); total = 1e9; break
                except Exception as e:
                    print("  ERROR", nombre, cfg, repr(e)); continue
                cod = B.sacar_html(txt) if a.tipo == "herramientas" else C.sacar(txt, "py")
                ext = "html" if a.tipo == "herramientas" else "py"
                arch = "%s__%s__%d.%s" % (nombre, cfg, i, ext)
                open(os.path.join(carpeta, arch[:-len(ext) - 1] + ".crudo.txt"), "w", encoding="utf-8").write(txt)
                if cod:
                    open(os.path.join(carpeta, arch), "w", encoding="utf-8").write(cod)
                c = B.costo(MODELO, u); total += c
                filas.append({"pedido": nombre, "config": cfg, "n": i, "archivo": arch if cod else None, "salida_tokens": u.get("output_tokens", 0),
                              "costo_usd": round(c, 5), "lineas": len(cod.splitlines()), "fin": fin, "continuaciones": nc, "segundos": round(time.time() - t0, 1)})
                print("  %-10s %-7s #%d $%.4f %5d tok %4d lineas%s" % (nombre, cfg, i, c, u.get("output_tokens", 0), len(cod.splitlines()), "  (+%d cont)" % nc if nc else ""))
                json.dump(filas, open(os.path.join(carpeta, "gastos.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\nGASTO TOTAL: $%.4f" % total)
    for cfg in ("actual", "guia"):
        f = [x for x in filas if x["config"] == cfg]
        if f:
            print("  %-7s costo medio $%.4f  tokens %d  lineas %d" % (cfg, sum(x["costo_usd"] for x in f) / len(f), sum(x["salida_tokens"] for x in f) / len(f), sum(x["lineas"] for x in f) / len(f)))
    print("Siguiente: " + ("python bench_tipos.py medir" if a.tipo == "scripts" else "python bench_web.py medir") + ' "%s"' % carpeta)
    return 0


def _datos(d):
    os.makedirs(d, exist_ok=True)
    for n in ("foto1.jpg", "foto2.png", "informe.pdf", "notas.txt", "datos.xlsx", "musica.mp3"):
        open(os.path.join(d, n), "w").write("x")
    csv = os.path.join(d, "..", "ejemplo.csv")
    open(csv, "w", encoding="utf-8").write("nombre,edad,sueldo\nAna,30,1200.5\nLuis,41,1500\nEva,25,\nTomas,36,980.25\n")
    return os.path.abspath(csv)


def medir(a):
    filas = json.load(open(os.path.join(a.carpeta, "gastos.json"), encoding="utf-8"))
    for f in filas:
        if not f.get("archivo"):
            f["ok"] = {"sin_codigo": True}; continue
        ruta = os.path.abspath(os.path.join(a.carpeta, f["archivo"])); r = {}
        try:
            ast.parse(open(ruta, encoding="utf-8").read()); r["sintaxis"] = True
        except SyntaxError:
            r["sintaxis"] = False
        def correr(args):
            return subprocess.run([sys.executable, ruta] + args, capture_output=True, text=True, timeout=15, encoding="utf-8", errors="replace")
        try:
            r["help_ok"] = correr(["--help"]).returncode == 0
        except Exception:
            r["help_ok"] = False
        tmp = tempfile.mkdtemp()
        try:
            d = os.path.join(tmp, "carpeta"); csv = _datos(d)
            objetivo = csv if f["pedido"] == "csv" else d
            p = correr([objetivo])
            r["ejecuta_sin_traceback"] = p.returncode == 0 and "Traceback" not in p.stderr
            r["imprime_algo"] = bool(p.stdout.strip())
            p2 = correr([os.path.join(tmp, "no_existe")])   # ruta mala: debe fallar con mensaje claro, no con traceback
            r["error_claro"] = "Traceback" not in p2.stderr and (p2.returncode != 0 or bool(p2.stdout.strip()))
        except Exception as e:
            r["error_medicion"] = repr(e)[:80]
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        f["ok"] = r
        marcas = " ".join("%s=%s" % (k, "si" if v else "NO") for k, v in r.items() if isinstance(v, bool))
        print("%-10s %-7s #%d $%.4f %4d lin | %s" % (f["pedido"], f["config"], f["n"], f["costo_usd"], f["lineas"], marcas))
    json.dump(filas, open(os.path.join(a.carpeta, "resultados.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\nPOR CONFIG:")
    for cfg in ("actual", "guia"):
        f = [x for x in filas if x["config"] == cfg and x.get("archivo")]
        if f:
            n = len(f)
            print("  %-7s n=%d  help=%d  ejecuta=%d  imprime=%d  error_claro=%d  lineas medias %d  costo medio $%.4f" % (cfg, n,
                  sum(x["ok"].get("help_ok", 0) for x in f), sum(x["ok"].get("ejecuta_sin_traceback", 0) for x in f), sum(x["ok"].get("imprime_algo", 0) for x in f),
                  sum(x["ok"].get("error_claro", 0) for x in f), sum(x["lineas"] for x in f) / n, sum(x["costo_usd"] for x in f) / n))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest="cmd", required=True)
    g = sp.add_parser("generar"); g.add_argument("--tipo", choices=["herramientas", "scripts"], required=True); g.add_argument("--n", type=int, default=2)
    g.add_argument("--tope", type=float, default=0.15); g.add_argument("--max-tokens", type=int, default=10000, dest="max_tokens")
    m = sp.add_parser("medir"); m.add_argument("carpeta")
    a = ap.parse_args(); sys.exit(generar(a) if a.cmd == "generar" else medir(a))
