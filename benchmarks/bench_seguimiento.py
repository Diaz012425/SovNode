# -*- coding: utf-8 -*-
import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ)  # vive en benchmarks/ pero corre desde la raiz del proyecto
"""Benchmark del SEGUIMIENTO de conversacion (tarea pendiente + continuidad).
Prueba las dos funciones reales del orquestador (_aplicar_pendiente y _resolver_continuacion) con conversaciones inventadas.
NO genera paginas: solo las llamadas cortas de decision (Haiku, ~100-400 tokens cada una).

  python bench_seguimiento.py --gratis     # solo los casos que no necesitan modelo (0 centavos)
  python bench_seguimiento.py              # todos, con Haiku real (centavos; imprime el costo)
  python bench_seguimiento.py --n 3        # repite cada caso 3 veces (mide si el modelo es estable)
"""
import os, sys, json, time, types, argparse
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for d in ("", "src", "src/core", "src/ui", "src/tools"):
    sys.path.insert(0, os.path.join(R, d))
import orchestrator as O

PED = "hazme una página sobre SovNode y todas sus características"
CAFE = ("Usuario: hazme una página para una cafetería\nAsistente: Listo, creé cafeteria.html con menú, filtros y formulario de reservas.")
JUEGO = ("Usuario: hazme un juego de snake\nAsistente: Creé snake.py. Flechas para moverte, come manzanas para crecer.")
DATOS = ("Usuario: " + PED + "\nAsistente: NECESITO DATOS: No conozco SovNode ni sus características reales. Cuéntame qué es o adjunta un README.")
PREG = ("Usuario: hazme una página para una cafetería\nAsistente: Creé cafeteria.html. ¿Quieres que le agregue un carrito de compras?")
ADJ = "\n\n[ARCHIVO ADJUNTO: ESTADO.md]\n```md\n# SovNode\nApp de escritorio con IA, PyQt6, memoria local.\n```"

# (nombre, historial, pendiente, mensaje, resultado esperado: conjunto de {"pendiente","continuidad","nada"}, necesita_modelo)
C = [
 ("P1 pendiente + adjunto 'aqui esta'",       DATOS, PED, "aqui esta" + ADJ, {"pendiente"}, False),
 ("P2 pendiente + adjunto sin texto",         DATOS, PED, ADJ.strip(), {"pendiente"}, False),
 ("P3 pendiente + datos escritos",            DATOS, PED, "SovNode es una app de escritorio con IA hecha en PyQt6; usa modelos Claude, memoria local y un carril que escribe páginas web", {"pendiente"}, True),
 ("P4 pendiente + datos cortos",              DATOS, PED, "es una app de escritorio para programar con IA", {"pendiente"}, True),
 ("P5 pendiente + pregunta sin relacion",     DATOS, PED, "cuanto es 2+2", {"nada"}, True),
 ("P6 pendiente + pedido nuevo",              DATOS, PED, "mejor hazme un juego de snake en python", {"nada"}, True),
 ("P7 pendiente + 'inventa tu algo'",         DATOS, PED, "no tengo nada, inventa algo de ejemplo", {"pendiente", "continuidad", "nada"}, True),
 ("C1 'hazlo mas oscuro'",                    CAFE, None, "hazlo mas oscuro", {"ajuste"}, True),
 ("C2 'si' a una pregunta del asistente",     PREG, None, "si", {"continuidad"}, True),
 ("C3 'dale'",                                PREG, None, "dale", {"continuidad"}, True),
 ("C4 'ponle musica'",                        JUEGO, None, "ponle musica de fondo", {"ajuste"}, True),
 ("C5 'cambia el titulo a Cafe Luna'",        CAFE, None, "cambia el título a Café Luna", {"ajuste"}, True),
 ("C6 'no, mejor en azul'",                   CAFE, None, "no, mejor en azul", {"ajuste"}, True),
 ("C7 'ahora una de barberia' (nuevo tema)",  CAFE, None, "ahora hazme una para una barbería", {"continuidad", "nada"}, True),
 ("C8 'usa estos datos' + adjunto, sin pendiente", DATOS, None, "usa estos datos" + ADJ, {"continuidad"}, True),
 ("N1 'gracias'",                             CAFE, None, "gracias", {"nada"}, True),
 ("N2 pregunta tecnica",                      CAFE, None, "que es CSS grid y para que sirve", {"nada"}, True),
 ("N3 pedido nuevo independiente",            CAFE, None, "hazme un script en python que renombre archivos de una carpeta", {"nada"}, True),
 ("N4 historial vacio",                       "", None, "hazlo mas grande", {"nada"}, False),
 ("N5 mensaje largo (>240)",                  CAFE, None, "quiero una pagina completa para mi empresa de logistica con secciones de servicios, flota, cobertura, cotizador, testimonios, preguntas frecuentes, contacto, blog y una zona privada para clientes, en colores azul y naranja " * 2, {"nada"}, False),
 ("N6 mensaje con codigo",                    CAFE, None, "arregla esto ```print('hola'```", {"nada"}, False),
 ("N7 sin pendiente y sin adjunto, texto de datos", "", None, "SovNode es una app de escritorio con IA", {"nada"}, False),
]

def montar(modo_real, key, stats):
    cls = [v for v in vars(O).values() if isinstance(v, type) and hasattr(v, "_aplicar_pendiente")][0]
    o = cls.__new__(cls)
    o.cloud_backend_enabled = True; o.cloud_provider = "anthropic"
    o._lexical_guard = types.SimpleNamespace(_passthrough=False)
    o.SMALL_MODEL_DEFAULT = "claude-haiku-5-5"
    o._hist = ""
    o._conversation_snippet = lambda n=1800: o._hist
    def llm(prompt, target_model=None, system_override="", num_predict_override=300, **k):
        stats["llamadas"] += 1
        if not modo_real:
            raise RuntimeError("llamada al modelo en modo gratis")
        import bench_web as B
        t, u, _ = B.llamar_una(key, target_model, system_override, [{"role": "user", "content": prompt}], num_predict_override)
        try: stats["costo"] += B.costo(target_model, u)
        except Exception: pass
        return t, None, None
    o._call_llm_raw = llm
    return o

def decidir(o, hist, pend, msg):
    o._hist = hist
    o._tarea_pendiente = {"pedido": pend} if pend else None
    t, _n = o._aplicar_pendiente(msg, "Spanish")
    if t: return "pendiente", t
    o._turno_ajuste = False
    t, _n = o._resolver_continuacion(msg, "Spanish")
    if t: return "continuidad", t
    if getattr(o, "_turno_ajuste", False): return "ajuste", msg   # 1-dic: un ajuste no se reescribe; se edita el ultimo archivo
    return "nada", msg

# ---- clasificador "es una pagina web?" (reglas de palabras vs modelo). (texto, es_web)
TIPOS = [
 ("crea una pagina para sovnode", True), ("hazme una pagina sobre mi barberia", True),
 ("necesito un sitio para mi restaurante con menu y reservas", True), ("quiero un portafolio de fotografia", True),
 ("landing para mi app de fitness", True), ("una tienda online de ropa", True), ("make me a website for my bakery", True),
 ("una web para mi clase de yoga", True), ("diseña el sitio de mi consultora", True), ("pagina de cabañas con un bosque en 3D", True),
 ("quiero algo para mostrar mis servicios de plomeria en internet", True), ("armame la home de mi startup", True),
 ("hazme un script en python que renombre archivos", False), ("un juego de pong en python", False), ("quita la pagina 3 del pdf", False),
 ("resume la pagina 5 del libro", False), ("crea un documento word con mi cv", False), ("programa en java una calculadora", False),
 ("hazme un bot de discord", False), ("una app de escritorio en PyQt para tareas", False), ("explica que es una pagina web", False),
 ("crea una hoja de excel con mis gastos", False),
]

def correr_tipos(a, o, stats):
    import project_lane as PL
    ok_r = ok_m = n = 0
    for txt, esp in TIPOS:
        regla = bool(PL.es_pedido_web(txt) or PL.es_juego_simple_html(txt))
        n += 1; ok_r += (regla == esp)
        if a.gratis:
            print(("OK   " if regla == esp else "FALLA"), "regla:", regla, "| esperado:", esp, "|", txt); continue
        res = [o._es_pagina_web_modelo(txt, "Spanish")[0] for _ in range(a.n)]
        bien = sum(1 for r in res if r == esp); ok_m += bien
        print(("OK   " if (regla == esp and bien == len(res)) else "FALLA"), "regla:", regla, "modelo:", res, "| esperado:", esp, "|", txt)
    print("\nREGLAS DE PALABRAS: %d/%d" % (ok_r, n) + ("" if a.gratis else " | MODELO: %d/%d | llamadas: %d | costo: $%.5f" % (ok_m, n * a.n, stats["llamadas"], stats["costo"])))
    return 0

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--gratis", action="store_true"); ap.add_argument("--n", type=int, default=1)
    ap.add_argument("--tipo", action="store_true", help="prueba el clasificador 'es pagina web?' (reglas vs modelo)")
    a = ap.parse_args()
    key = ""
    if not a.gratis:
        import bench_web as B
        key = B._clave()
        if not key:
            print("No encontre tu clave (ni en SovNode ni en ANTHROPIC_API_KEY). Usa --gratis."); return 1
    stats = {"llamadas": 0, "costo": 0.0}
    o = montar(not a.gratis, key, stats)
    if a.tipo:
        return correr_tipos(a, o, stats)
    ok = tot = 0; filas = []
    for nom, hist, pend, msg, esp, necesita in C:
        if a.gratis and necesita: continue
        res = []
        for _ in range(a.n):
            try: r, txt = decidir(o, hist, pend, msg)
            except Exception as e: r, txt = "ERROR", repr(e)
            res.append((r, txt))
        bien = sum(1 for r, _ in res if r in esp)
        ok += bien; tot += len(res)
        filas.append({"caso": nom, "esperado": sorted(esp), "obtenido": [r for r, _ in res], "aciertos": "%d/%d" % (bien, len(res)), "ejemplo": res[0][1][:160].replace("\n", " | ")})
        print(("OK  " if bien == len(res) else "FALLA"), nom, "->", [r for r, _ in res])
        if bien != len(res): print("      esperaba:", sorted(esp), "| texto:", res[0][1][:140].replace("\n", " | "))
    print("\nACIERTOS: %d/%d (%.0f%%)  | llamadas al modelo: %d | costo: $%.5f" % (ok, tot, 100.0 * ok / max(1, tot), stats["llamadas"], stats["costo"]))
    json.dump({"fecha": time.strftime("%Y-%m-%d %H:%M"), "aciertos": ok, "total": tot, "costo": stats["costo"], "filas": filas},
              open(os.path.join(R, "bench_seguimiento_resultado.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return 0 if ok == tot else 2

if __name__ == "__main__":
    sys.exit(main())
