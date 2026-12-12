# -*- coding: utf-8 -*-
import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ)  # vive en benchmarks/ pero corre desde la raiz del proyecto
"""Calibra la compuerta (nivel 1) con los registros REALES, sin gastar nada.

Lee logs/cloud_calls.jsonl (solo llamadas reales a la API; las pruebas con modelo falso van a otro archivo) y busca las llamadas de
CORRECCION del carril de proyectos (su prompt termina con "problemas reales (revisados por Python)"). Para cada una calcula el costo
con la tabla de precios y si sus problemas eran GRAVES o solo BLANDOS. Luego muestra cuantas correcciones (y cuanto dinero) saltaria
la regla con distintos umbrales.

Lo que NO puede saber: si la correccion mejoro la pagina (el registro de llamadas no guarda el resultado). Eso lo empieza a guardar
registros/compuerta.jsonl desde el 10-dic; este script tambien lo resume si existe.

Uso:  python calibrar_compuerta.py            python calibrar_compuerta.py --log=otra/ruta.jsonl
"""
import json, os, sys

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(R, "src", "core"))
import compuerta as C  # noqa: E402

# USD por millon: (entrada, salida, escritura de cache, lectura de cache). Haiku: lectura 0.10x; Sonnet/Opus 0.05x (tabla oficial
# leida por un sub-agente, ver 2.18). Escritura 1.25x: SUPUESTO segun la doc (cache de 5 minutos).
PRECIOS = {"haiku": (0.10, 0.50, 0.125, 0.01), "sonnet": (2.0, 10.0, 2.5, 0.10), "opus": (4.0, 20.0, 5.0, 0.20)}
MARCA = "problemas reales (revisados por Python)"
BLANDO = "no usa la caja de herramientas S3D"


def _n(r, k):
    try:
        return int(r.get(k) or 0)
    except Exception:
        return 0


def costo(r):
    m = str(r.get("model") or "").lower()
    p = next((v for k, v in PRECIOS.items() if k in m), None)
    if p is None:
        return None
    return (_n(r, "in_tok") * p[0] + _n(r, "visible_out_tok") * p[1] + _n(r, "cache_creation_tok") * p[2] + _n(r, "cache_read_tok") * p[3]) / 1e6


def problemas(tail):
    t = str(tail or "")
    i = t.find(MARCA)
    if i < 0:
        return []
    cuerpo = t[i + len(MARCA):].split("\nResponde de nuevo")[0]
    return [x.strip()[2:].strip() for x in cuerpo.splitlines() if x.strip().startswith("- ")]


def main():
    log = next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--log=")), os.path.join(R, "logs", "cloud_calls.jsonl"))
    filas = []
    with open(log, encoding="utf-8", errors="ignore") as fh:
        for lin in fh:
            try:
                filas.append(json.loads(lin))
            except Exception:
                pass
    pl = [r for r in filas if r.get("label") == "ProjectLane"]
    corr = [r for r in pl if MARCA in str(r.get("req_prompt_tail") or "")]
    print("Registro: %s" % log)
    print("Llamadas del carril de proyectos: %d (%s a %s)" % (len(pl), pl[0]["ts"] if pl else "-", pl[-1]["ts"] if pl else "-"))
    primeras = len(pl) - len(corr)
    print("Correcciones: %d de %d pedidos = %.0f%% de los pedidos necesito una 2a llamada" % (len(corr), primeras, 100.0 * len(corr) / max(1, primeras)))
    if not corr:
        return
    datos = []
    for r in corr:
        ps = problemas(r.get("req_prompt_tail"))
        graves = sum(1 for p in ps if not p.startswith(BLANDO))
        datos.append({"ts": r.get("ts"), "modelo": r.get("model"), "costo": costo(r), "problemas": ps, "graves": graves, "blandos": len(ps) - graves})
    cs = sorted(d["costo"] for d in datos if d["costo"] is not None)
    print("Costo de una correccion: minimo $%.4f | mediana $%.4f | maximo $%.4f | total $%.4f" % (cs[0], cs[len(cs) // 2], cs[-1], sum(cs)))
    costo_pl = [costo(r) for r in pl if costo(r) is not None]
    print("Las correcciones son el %.0f%% del gasto del carril ($%.4f de $%.4f)" % (100 * sum(cs) / max(1e-9, sum(costo_pl)), sum(cs), sum(costo_pl)))
    n_bl = sum(1 for d in datos if d["graves"] == 0 and d["blandos"] > 0)
    print("Con algun problema GRAVE: %d | solo BLANDOS: %d (la regla solo puede saltar estas)" % (len(datos) - n_bl, n_bl))
    print("\nDetalle:")
    for d in datos:
        print("  %s  %-18s $%s  %s" % (d["ts"], d["modelo"], ("%.4f" % d["costo"]) if d["costo"] is not None else "?",
                                       "; ".join(p[:70] for p in d["problemas"])[:150] or "(sin lista)"))
    print("\nQue saltaria la regla con cada umbral (solo correcciones con problemas blandos; las graves siempre se hacen):")
    for u in (0.001, 0.002, 0.003, 0.005, 0.01):
        sal = [d for d in datos if d["costo"] is not None and C.regla(d["graves"], d["blandos"], d["costo"], umbral=u)[0] == "saltar"]
        print("  umbral $%.3f -> saltaria %d de %d correcciones, ahorro $%.4f" % (u, len(sal), len(datos), sum(d["costo"] for d in sal)))
    print("\nGasto por tipo de llamada en todo el registro (para ver donde una compuerta podria ahorrar de verdad):")
    tipos = {}
    for r in filas:
        c = costo(r)
        if c is None:
            continue
        t = tipos.setdefault(str(r.get("label") or "?"), [0, 0.0])
        t[0] += 1
        t[1] += c
    total = sum(v[1] for v in tipos.values()) or 1e-9
    for k, (n, c) in sorted(tipos.items(), key=lambda kv: -kv[1][1])[:10]:
        print("  %-30s %4d llamadas  $%.4f  (%2.0f%%)" % (k, n, c, 100 * c / total))
    res = C.resumen()
    print("\nRegistro propio de la compuerta (registros/compuerta.jsonl): %s" % (res if res else "todavia vacio (se llena al usar SovNode)"))


if __name__ == "__main__":
    main()
