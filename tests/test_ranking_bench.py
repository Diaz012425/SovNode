# -*- coding: utf-8 -*-
import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ); _sys.path.insert(0, _os.path.join(_RAIZ, "benchmarks"))  # la prueba vive en tests/ pero corre desde la raiz del proyecto
"""bench_paginas ranking: costo por 100 puntos, aptas y dominadas, con carpetas falsas (sin navegador ni API)."""
import io, json, os, sys, tempfile, contextlib, types
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R)
import bench_paginas as B
ok = fallos = 0
def check(n, c):
    global ok, fallos
    if c: ok += 1
    else: fallos += 1; print("FALLA:", n)
t = tempfile.mkdtemp()
def corrida(nombre, nota_e, costo, notas_pag):
    d = os.path.join(t, nombre); os.makedirs(d)
    pags = {"p%d" % i: {"nota": 99, "nota_estricta": n} for i, n in enumerate(notas_pag)}
    json.dump({"resumen": {"paginas": len(pags), "nota_media": 99, "nota_media_estricta": nota_e, "costo_medio": costo}, "paginas": pags},
              open(os.path.join(d, "resultados.json"), "w"))
    return d
a = corrida("buena", 90.0, 0.003, [80, 100])
b = corrida("cara", 85.0, 0.004, [85, 85])
c = corrida("barata_mala", 60.0, 0.001, [50, 70])
x = B._extendido(json.load(open(os.path.join(a, "resultados.json"))), a)
check("costo por 100 = 0.003*100/90", abs(x["costo_por_100"] - 0.00333) < 1e-5)
check("peor estricta", x["peor_estricta"] == 80)
check("vara estricta", x["vara"] == "estricta")
f = io.StringIO()
with contextlib.redirect_stdout(f):
    B.ranking(types.SimpleNamespace(carpetas=[a, b, c], minimo=80.0))
out = f.getvalue()
check("la barata y mala no es apta", "barata_mala" in out and "no apta" in out.split("barata_mala")[1].splitlines()[0])
check("cara dominada por buena", "dominada por buena" in out.split("cara")[1].splitlines()[0])
check("buena en la frontera", "frontera" in out.split("buena")[1].splitlines()[0])
check("buena aparece primero", out.index("buena") < out.index("cara"))
# resultados_estricta.json se usa si resultados.json no trae la vara estricta
d = os.path.join(t, "vieja"); os.makedirs(d)
json.dump({"resumen": {"paginas": 1, "nota_media": 99, "costo_medio": 0.002}, "paginas": {"p": {"nota": 99}}}, open(os.path.join(d, "resultados.json"), "w"))
check("sin estricta usa la alta", B._extendido(json.load(open(os.path.join(d, "resultados.json"))), d)["vara"] == "alta")
json.dump({"resumen": {"nota_media_estricta": 88}, "paginas": {"p": {"nota_estricta": 88}}}, open(os.path.join(d, "resultados_estricta.json"), "w"))
y = B._extendido(json.load(open(os.path.join(d, "resultados.json"))), d)
check("lee resultados_estricta.json", y["vara"] == "estricta" and y["peor_estricta"] == 88)
print("ranking: %d bien, %d fallos" % (ok, fallos))
sys.exit(1 if fallos else 0)
