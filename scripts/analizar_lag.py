import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ)  # vive en scripts/ pero corre desde la raiz del proyecto
"""
analizar_lag.py - Analiza TODOS los congelamientos que SovNode anota solos (logs/ui_lag.jsonl) y explica, en palabras
simples, por que se dan y que conviene arreglar primero.

Uso:  python analizar_lag.py            (todo lo registrado con el detector actual)
      python analizar_lag.py --hoy      (solo hoy)
      python analizar_lag.py --desde "2026-11-19 08:00"
      python analizar_lag.py --todo     (incluye registros viejos del detector anterior, que culpaban a 'notify')
"""
import collections
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NOMBRES = {
    "main_codigo": "La interfaz estaba ocupada en su propio código/dibujo",
    "hilo_trabajando": "Un hilo de fondo acaparó el procesador o el intérprete",
    "qt_evento": "Qt tardó en dibujar/ordenar widgets",
    "nativo": "Una librería nativa acaparó el procesador",
    "externo": "Esperaba algo externo (disco, red, otro programa)",
}
EVENTOS = {
    "PolishRequest": "preparar los estilos de widgets nuevos (burbujas, indicador «Trabajó…»)",
    "Polish": "preparar los estilos de widgets nuevos",
    "UpdateRequest": "dibujar la ventana",
    "Paint": "dibujar la ventana",
    "Expose": "mostrar/redibujar la ventana completa",
    "Resize": "reacomodar el chat al cambiar de tamaño (diseño)",
    "LayoutRequest": "reacomodar el diseño",
    "MetaCall": "ejecutar una señal/respuesta pendiente de la interfaz",
    "Timer": "un temporizador de la interfaz",
    "StyleChange": "cambio de estilos",
}


def barra(x, total, ancho=24):
    n = int(round(ancho * x / total)) if total else 0
    return "█" * n + "·" * (ancho - n)


def main():
    path = os.path.join(ROOT, "logs", "ui_lag.jsonl")
    if not os.path.exists(path):
        print("Aun no hay logs/ui_lag.jsonl: se crea cuando SovNode detecta el primer congelamiento (con la version nueva).")
        return
    desde = ""
    if "--hoy" in sys.argv:
        desde = time.strftime("%Y-%m-%d")
    if "--desde" in sys.argv:
        desde = sys.argv[sys.argv.index("--desde") + 1]
    todos = []
    for ln in open(path, encoding="utf-8", errors="ignore"):
        try:
            r = json.loads(ln)
        except Exception:
            continue
        if r.get("hora", "") >= desde:
            todos.append(r)
    viejos = [r for r in todos if "notify" in r.get("diagnostico", "") and "_sistema" not in r.get("estado", {})]
    recs = todos if "--todo" in sys.argv else [r for r in todos if r not in viejos]
    if not recs:
        print("Sin congelamientos para analizar en ese rango." + (" (%d son del detector viejo: usa --todo)" % len(viejos) if viejos else ""))
        return
    tot = sum(r["ms"] for r in recs)
    print("=" * 72)
    print(" CONGELAMIENTOS: %d    tiempo total congelado: %.1f s    el peor: %.1f s    promedio: %.1f s" % (
        len(recs), tot / 1000.0, max(r["ms"] for r in recs) / 1000.0, tot / 1000.0 / len(recs)))
    if viejos and "--todo" not in sys.argv:
        print(" (se ignoraron %d registros del detector anterior; --todo los incluye)" % len(viejos))
    print("=" * 72)

    # ---- 1) la RAM
    con_ram = [r for r in recs if r["estado"].get("_sistema")]
    if con_ram:
        alta = [r for r in con_ram if r["estado"]["_sistema"]["ram_pct"] >= 90]
        baja = [r for r in con_ram if r["estado"]["_sistema"]["ram_pct"] < 90]
        ta, tb = sum(r["ms"] for r in alta), sum(r["ms"] for r in baja)
        print("\n1) ¿ES LA RAM?")
        print("   RAM >= 90%%: %2d congelamientos, %5.1f s en total, promedio %.1f s" % (len(alta), ta / 1000.0, (ta / len(alta) / 1000.0) if alta else 0))
        print("   RAM  < 90%%: %2d congelamientos, %5.1f s en total, promedio %.1f s" % (len(baja), tb / 1000.0, (tb / len(baja) / 1000.0) if baja else 0))
        mx = max((r["estado"]["_sistema"]["ram_pct"] for r in con_ram))
        print("   RAM más alta vista: %d%%" % mx)
        top = collections.defaultdict(list)
        for r in recs:
            for n, mb in r.get("top_ram") or []:
                top[n].append(mb)
        if top:
            print("   Quién usa la RAM (MB, promedio cuando estaba casi llena):")
            for n, v in sorted(top.items(), key=lambda kv: -sum(kv[1]) / len(kv[1]))[:7]:
                print("      %-26s %6d MB" % (n, sum(v) / len(v)))

    # ---- 2) que hace Qt
    ev = collections.defaultdict(lambda: [0, 0])
    for r in recs:
        for e in r.get("eventos_qt", []):
            k = e["evento"]
            if e.get("nivel", 0) == 0:               # solo el nivel exterior, para no contar dos veces
                ev[k][0] += e["ms"]
                ev[k][1] += 1
    if ev:
        total_ev = sum(v[0] for v in ev.values())
        print("\n2) ¿EN QUÉ SE PIERDE EL TIEMPO DENTRO DE LA INTERFAZ? (eventos de Qt lentos)")
        for k, (ms, n) in sorted(ev.items(), key=lambda kv: -kv[1][0])[:7]:
            print("   %5.1f s %s %3d veces  %-14s %s" % (ms / 1000.0, barra(ms, total_ev), n, k, EVENTOS.get(k, "")))
    ws = collections.defaultdict(lambda: [0, 0])
    for r in recs:
        for e in r.get("eventos_qt", []):
            if e["evento"] in ("PolishRequest", "Polish", "UpdateRequest", "Paint", "Resize") and e.get("nivel", 0) == 0:
                ws[e["clase"] + (" «%s»" % e["nombre"] if e["nombre"] else "")][0] += e["ms"]
                ws[e["clase"] + (" «%s»" % e["nombre"] if e["nombre"] else "")][1] += 1
    if ws:
        print("   Los widgets que más tiempo piden:")
        for k, (ms, n) in sorted(ws.items(), key=lambda kv: -kv[1][0])[:6]:
            print("      %5.1f s  %3d veces  %s" % (ms / 1000.0, n, k))

    # ---- 3) por categoria / culpable
    por = collections.defaultdict(lambda: [0, 0])
    for r in recs:
        por[r["categoria"]][0] += 1
        por[r["categoria"]][1] += r["ms"]
    print("\n3) SEGÚN EL DIAGNÓSTICO AUTOMÁTICO")
    for c, (n, ms) in sorted(por.items(), key=lambda kv: -kv[1][1]):
        print("   %5.1f s  %3d veces  %s" % (ms / 1000.0, n, NOMBRES.get(c, c)))
    cul = collections.defaultdict(lambda: [0, 0])
    for r in recs:
        d = r["diagnostico"].split(" FACTOR")[0]
        clave = d.split(". ")[0][:140]
        cul[clave][0] += 1
        cul[clave][1] += r["ms"]
    print("   Culpables concretos:")
    for k, (n, ms) in sorted(cul.items(), key=lambda kv: -kv[1][1])[:6]:
        print("      %5.1f s  %3d veces  %s" % (ms / 1000.0, n, k))

    # ---- 4) cuando
    en = [r for r in recs if r["estado"].get("procesando_turno")]
    print("\n4) CUÁNDO PASA")
    print("   Respondiendo un turno : %2d congelamientos, %.1f s" % (len(en), sum(r["ms"] for r in en) / 1000.0))
    print("   Sin turno en curso    : %2d congelamientos, %.1f s (arranque, mostrar mensajes, redimensionar)" % (
        len(recs) - len(en), sum(r["ms"] for r in recs if r not in en) / 1000.0))

    # ---- 5) los peores
    print("\n5) LOS 5 PEORES")
    for r in sorted(recs, key=lambda r: -r["ms"])[:5]:
        sy = r["estado"].get("_sistema") or {}
        print("   [%s] %.1f s  RAM %s%%\n      %s" % (r["hora"], r["ms"] / 1000.0, sy.get("ram_pct", "?"), r["diagnostico"][:330]))

    # ---- 6) conclusion
    print("\n" + "=" * 72)
    print(" CONCLUSIÓN")
    if con_ram and sum(r["ms"] for r in alta) >= 0.6 * sum(r["ms"] for r in con_ram):
        print(" Casi todo el tiempo congelado ocurre con la RAM >= 90%. El problema principal es la MEMORIA del PC:")
        print(" Windows usa el disco como RAM y hasta dibujar un mensaje tarda segundos. Primero baja el uso de RAM")
        print(" (cierra programas, mira la lista de arriba) y vuelve a medir antes de tocar la interfaz.")
    elif ev:
        k = max(ev.items(), key=lambda kv: kv[1][0])[0]
        print(" La RAM no parece ser la causa principal. Lo que más tiempo quita es: %s (%s)." % (k, EVENTOS.get(k, "")))
    else:
        print(" No hay un patrón claro todavía; manda 3-4 mensajes más y vuelve a correr este análisis.")
    print("=" * 72)
    print("Detalle de cada congelamiento (hilos, líneas de código): logs/ui_lag.log")


if __name__ == "__main__":
    main()
