# -*- coding: utf-8 -*-
import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ)  # vive en benchmarks/ pero corre desde la raiz del proyecto
"""Resume las ULTIMAS N corridas de regresion.py (benchmark_out/regresion_*.json): por escenario cuantas veces paso a la
primera / solo en el reintento / fallo, y el costo y las llamadas promedio. Solo lee archivos; no llama a ninguna API.

Uso:  python resumen_corridas.py            # las ultimas 3 corridas
      python resumen_corridas.py --ultimas=5
Importante: mezcla solo corridas con los MISMOS escenarios (usa las que tienen el conjunto de la ultima corrida).
"""
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def cargar(n):
    import re
    archivos = sorted(f for f in glob.glob(os.path.join(ROOT, "benchmark_out", "regresion_*.json"))
                      if re.search(r"regresion_\d{8}_\d{6}\.json$", f))      # solo corridas con fecha (no la linea base)
    if not archivos:
        return []
    datos = []
    for f in archivos:
        try:
            d = json.load(open(f, encoding="utf-8"))
            datos.append((os.path.basename(f), d))
        except Exception:
            continue
    if not datos:
        return []
    ref = set(datos[-1][1].get("escenarios", {}))
    mismos = [(f, d) for f, d in datos if set(d.get("escenarios", {})) == ref]
    return mismos[-n:]


def resumen(corridas):
    L = []
    nombres = list(corridas[-1][1]["escenarios"])
    L.append("Corridas incluidas (mismos %d escenarios): %s" % (len(nombres), ", ".join(f[10:25] for f, _ in corridas)))
    L.append("")
    L.append("%-22s %6s %8s %6s %10s %9s" % ("escenario", "1ra", "reintento", "fallo", "costo prom", "llam prom"))
    tot = dict(primera=0, retry=0, fallo=0)
    for nom in nombres:
        rs = [d["escenarios"][nom] for _, d in corridas if nom in d["escenarios"]]
        p = sum(1 for r in rs if r["ok"] and not r.get("inestable"))
        t = sum(1 for r in rs if r["ok"] and r.get("inestable"))
        f = sum(1 for r in rs if not r["ok"])
        tot["primera"] += p
        tot["retry"] += t
        tot["fallo"] += f
        c = sum(r["cost"] for r in rs) / len(rs)
        ll = sum(r["calls"] for r in rs) / len(rs)
        marca = "" if f == 0 and t == 0 else ("  <-- inestable" if f == 0 else "  <-- falla")
        L.append("%-22s %6d %8d %6d %10s %9.1f%s" % (nom, p, t, f, "$%.4f" % c, ll, marca))
    n = tot["primera"] + tot["retry"] + tot["fallo"]
    costos = [d.get("costo_total", sum(r["cost"] for r in d["escenarios"].values())) for _, d in corridas]
    L.append("")
    L.append("TOTAL %d ejecuciones (%d corridas x %d escenarios): %d a la primera (%.0f%%), %d solo con reintento, %d fallos"
             % (n, len(corridas), len(nombres), tot["primera"], 100.0 * tot["primera"] / n if n else 0, tot["retry"], tot["fallo"]))
    L.append("Costo por corrida completa: %s (promedio $%.4f)"
             % (", ".join("$%.4f" % c for c in costos), sum(costos) / len(costos)))
    L.append("Nota: costos ESTIMADOS por SovNode (tabla de precios sin verificar), no la factura.")
    return "\n".join(L)


def main():
    n = 3
    for a in sys.argv[1:]:
        if a.startswith("--ultimas="):
            n = int(a.split("=", 1)[1])
    c = cargar(n)
    if not c:
        print("No hay corridas en benchmark_out/.")
        return 2
    print(resumen(c))
    return 0


if __name__ == "__main__":
    sys.exit(main())
