# -*- coding: utf-8 -*-
import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ)  # vive en benchmarks/ pero corre desde la raiz del proyecto
"""
Mini banco de codigo de la APP REAL (carril de proyectos): programas hechos con el system de SovNode, revisados con
project_lane.verificar (sintaxis, nombres sin definir y EJECUTAR el programa 8 s sin ventana).

Mide el cambio "mandar mas del error": cuando el programa se cae al ejecutarse, la correccion recibe el error con
6 lineas (antes) o 20 lineas (ahora). Los dos casos usan el MISMO programa fallado y el MISMO error de origen.

  python bench_codigo_app.py --si                 (10 pedidos x 3 muestras, 3 repeticiones por variante; cuesta unos centavos)
  python bench_codigo_app.py --muestras 2 --reps 2 --si
  python bench_codigo_app.py --limite 0.50 --si   (limite de gasto en USD)
  python bench_codigo_app.py --dry                ($0, sin modelo: solo comprueba que todo se conecta)

Limites (honestos): solo mide si el programa CORRE sin caerse; no mide si hace lo que se pidio. Solo programas de consola con la
libreria estandar (los juegos con pygame/tkinter no entran). Con pocas caidas la diferencia 6 vs 20 es ruido: el reporte dice cuantas hubo.
"""
import os, sys, re, json, time, tempfile, warnings

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import benchmark as B

COLA = ("\n\nDebe terminar sola en pocos segundos, sin pedir datos por teclado (usa datos de ejemplo escritos dentro del codigo) "
        "y usar solo la libreria estandar de Python.")
PEDIDOS = [
    ("blackjack", "Simula 2000 partidas de blackjack: el jugador sigue la estrategia basica y la banca pide hasta 17. Imprime el porcentaje de victorias, empates y derrotas."),
    ("vida", "Juego de la vida de Conway en un tablero de 40x20 con toroide: patron inicial con un planeador y un oscilador, 30 generaciones, imprime el tablero final y el conteo de celulas vivas por generacion."),
    ("laberinto", "Resuelve un laberinto dibujado con texto (muros #, inicio S, salida E) con busqueda en anchura: imprime el laberinto con el camino marcado y la longitud. Incluye 3 laberintos, uno sin solucion."),
    ("inventario", "Gestor de inventario con clases (Producto, Inventario, Movimiento): datos de ejemplo, entradas y salidas de stock, alerta de stock bajo, y un reporte final con totales por categoria y valor del inventario."),
    ("sudoku", "Resuelve sudokus con backtracking y comprobacion de validez: incluye 2 tableros de ejemplo (uno facil y uno dificil) e imprime la solucion y el tiempo."),
    ("tictactoe", "Tres en raya: una IA con minimax juega 200 partidas contra un jugador aleatorio, alternando quien empieza. Imprime victorias, empates y derrotas de la IA."),
    ("markdown", "Conversor de mini-markdown a HTML: titulos con #, listas con -, negrita **, cursiva *, enlaces [texto](url) y parrafos. Incluye un texto de ejemplo, imprime el HTML y comprueba la salida con asserts."),
    ("lru", "Cache LRU escrita a mano (con diccionario y lista doblemente enlazada) y un decorador que la usa. Demuestra con fibonacci recursivo y una funcion lenta simulada, e imprime aciertos, fallos y tiempos."),
    ("logs", "Analizador de logs: genera 500 lineas de log sinteticas con fechas, niveles y mensajes (semilla fija), las analiza con expresiones regulares e imprime los errores mas frecuentes, el conteo por hora y la hora pico."),
    ("calculadora", "Calculadora de expresiones con parser recursivo descendente: + - * / ^, parentesis, numeros negativos y decimales, funciones sqrt y abs, y errores claros (division por cero, parentesis sin cerrar). Incluye una bateria de pruebas con asserts y la imprime."),
]


def main(argv):
    def arg(n, d):
        return type(d)(argv[argv.index(n) + 1]) if n in argv else d
    muestras = arg("--muestras", 3)
    reps = arg("--reps", 3)
    limite = arg("--limite", 0.60)
    dry = "--dry" in argv
    solo = arg("--solo", "").split(",") if "--solo" in argv else None
    pedidos = [p for p in PEDIDOS if not solo or p[0] in solo]
    key = (B.API_KEY or os.environ.get("ANTHROPIC_API_KEY") or "").strip()
    if not key and not dry:
        print("Falta la API key en benchmark.py"); return 2
    out = os.path.join(B.OUT, "codigo_app_" + time.strftime("%Y%m%d_%H%M%S"))
    os.makedirs(out, exist_ok=True)
    print("Mini banco de codigo de la app | pedidos: %d x %d muestras | reps por variante: %d | limite $%.2f | carpeta: %s"
          % (len(pedidos), muestras, reps, limite, out))
    if "--si" not in argv and not dry:
        print(">>> EMPIEZA SOLO en 10 segundos (gasta dinero real). Ctrl+C cancela.", flush=True)
        for i in range(10, 0, -1):
            print("    %d..." % i, flush=True); time.sleep(1)

    for sub in ("src", os.path.join("src", "core"), os.path.join("src", "tools")):
        sys.path.insert(0, os.path.join(ROOT, sub))
    import project_lane as PL
    gasto = [0.0]
    if dry:
        def llamar(prompt):
            return ("PLAN: prueba\nFILE: main.py\n```python\nimport os\ndef f():\n    return g()\ndef g():\n    return 1/0\nf()\n```\n"
                    if "problemas reales" not in prompt else "FILE: main.py\n```python\nprint('ok')\n```\n")
    else:
        call_log = os.path.join(out, "llamadas.jsonl")
        os.environ["SOVNODE_CALL_LOG"] = call_log
        work = tempfile.mkdtemp(prefix="sovnode_codapp_")
        os.chdir(work)
        warnings.filterwarnings("ignore")
        from orchestrator import Orchestrator
        from wal import WriteAheadLog
        orch = Orchestrator(wal=WriteAheadLog())
        prov = orch.CLOUD_PROVIDER_ANTHROPIC
        model = B.MODELO or orch.CLOUD_DEFAULT_MODEL
        orch.set_cloud_backend(True, api_key=key, model_id=model, provider=prov)
        orch.set_cloud_output_budget(int(B.PRESUPUESTO))
        orch.set_language("Español")
        orch._llm_router_classify = lambda *_a, **_k: None
        orch._cloud_tools_schema_for_gemini = lambda *a, **k: None
        try:
            orch.formula_synthesizer.stop()
        except Exception:
            pass

        def llamar(prompt):
            n0 = len(B._read_rows(call_log, 0))
            txt, _n, _d = orch._call_llm_raw(prompt, system_override=PL.SYSTEM_ES, num_predict_override=8192, perf_label="CodigoApp")
            for r in B._read_rows(call_log, n0):
                gasto[0] += (B._call_cost(r, orch) or 0)
            return str(txt)

    def revisar(txt, lineas):
        os.environ["SOVNODE_TRAZA_LINEAS"] = str(lineas)
        _p, arch = PL.parsear(txt)
        errs, _av = PL.verificar(arch, segundos=8)
        return arch, list(errs)

    def se_cae(errs):
        return any(e.startswith("al ejecutarlo sin ventana se cae") for e in errs)

    casos, filas = [], []
    for nombre, pedido in pedidos:
        for m in range(muestras):
            if gasto[0] >= limite:
                print("   limite de gasto alcanzado ($%.3f)" % gasto[0]); break
            prompt = pedido + COLA
            txt = llamar(prompt)
            arch, e20 = revisar(txt, 20)
            estado = "OK" if not e20 else ("SE_CAE" if se_cae(e20) else "OTRO_ERROR")
            fila = {"pedido": nombre, "muestra": m, "primer_intento": estado, "errores": [x[:400] for x in e20]}
            print("[%-11s #%d] primer intento: %s  (gasto $%.3f)" % (nombre, m + 1, estado, gasto[0]))
            if estado == "SE_CAE":
                _a, e6 = revisar(txt, 6)
                fila["traza6"] = e6[0] if e6 else ""
                fila["traza20"] = e20[0]
                fila["traza_distinta"] = (e6 != e20)
                casos.append((nombre, m, prompt, txt, e6, e20, fila))
            filas.append(fila)
            open(os.path.join(out, "%s_%d.md" % (nombre, m)), "w", encoding="utf-8").write("# %s\n\n%s\n\n## Respuesta\n\n%s\n\n## Errores\n\n%s\n" % (nombre, pedido, txt, "\n".join(e20)))

    print("\nCaidas al ejecutar: %d de %d programas. Con traza distinta entre 6 y 20 lineas: %d."
          % (len(casos), len(filas), sum(1 for c in casos if c[6]["traza_distinta"])))
    res = {"6": [0, 0], "20": [0, 0]}      # [corregidos, intentos]
    for nombre, m, prompt, txt, e6, e20, fila in casos:
        if not fila["traza_distinta"]:
            fila["nota"] = "traza corta: 6 y 20 lineas dan lo mismo, no entra en la comparacion"
            continue
        fila["correcciones"] = {"6": [], "20": []}
        for rep in range(reps):
            for v, errs in (("6", e6), ("20", e20)):
                if gasto[0] >= limite:
                    break
                txt2 = llamar(PL.prompt_correccion(prompt, txt, errs))
                _a2, e2 = revisar(txt2, 20)
                ok = bool(_a2) and not e2
                res[v][1] += 1
                res[v][0] += 1 if ok else 0
                fila["correcciones"][v].append(ok)
        print("[%-11s #%d] corrige con 6 lineas: %s | con 20 lineas: %s" % (nombre, m + 1, fila["correcciones"]["6"], fila["correcciones"]["20"]))

    lineas = ["# Banco de codigo de la app: traza de 6 vs 20 lineas\n",
              "- Programas generados: %d | caidas al ejecutar: %d | con traza distinta: %d" % (len(filas), len(casos), sum(1 for c in casos if c[6]["traza_distinta"])),
              "- Correcciones con 6 lineas: %d/%d | con 20 lineas: %d/%d" % (res["6"][0], res["6"][1], res["20"][0], res["20"][1]),
              "- Gasto: $%.4f" % gasto[0], "",
              "Lectura honesta: solo cuenta si el programa corre sin caerse tras corregir (no si hace lo pedido). Con pocas caidas, una diferencia de 1-2 es ruido."]
    open(os.path.join(out, "REPORTE.md"), "w", encoding="utf-8").write("\n".join(lineas) + "\n")
    json.dump({"filas": filas, "res": res, "gasto": gasto[0]}, open(os.path.join(out, "resultados.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\n".join(lineas[1:4]))
    print("Reporte: " + os.path.join(out, "REPORTE.md"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
