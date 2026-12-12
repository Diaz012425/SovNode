# -*- coding: utf-8 -*-
import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ); _sys.path.insert(0, _os.path.join(_RAIZ, "benchmarks"))  # la prueba vive en tests/ pero corre desde la raiz del proyecto
"""compuerta nivel 1: reglas, modos (apagada / observar / activa), registro y resumen. No hace llamadas de pago."""
import os, sys, tempfile
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(R, "src", "core"))
import compuerta as C
ok = fallos = 0
def check(n, c):
    global ok, fallos
    if c: ok += 1
    else: fallos += 1; print("FALLA:", n)
tmp = os.path.join(tempfile.mkdtemp(), "c.jsonl")
os.environ["SOVNODE_COMPUERTA_LOG"] = tmp
for k in ("SOVNODE_COMPUERTA", "SOVNODE_COMPUERTA_TOPE", "SOVNODE_COMPUERTA_UMBRAL"):
    os.environ.pop(k, None)
# reglas puras
check("grave siempre ejecuta", C.regla(1, 0, 9.0)[0] == "ejecutar")
check("grave ejecuta aunque pase el tope", C.regla(2, 0, 9.0, gastado=5, tope=1)[0] == "ejecutar")
check("blando barato ejecuta", C.regla(0, 1, 0.002)[0] == "ejecutar")
check("blando caro salta", C.regla(0, 1, 0.02)[0] == "saltar")
check("blando pasa el tope salta", C.regla(0, 1, 0.002, gastado=0.009, tope=0.01)[0] == "saltar")
check("sin problemas salta", C.regla(0, 0, 0.001)[0] == "saltar")
check("umbral propio", C.regla(0, 1, 0.02, umbral=0.05)[0] == "ejecutar")
# costo
c = C.estimar_costo(7000, 3500)
check("costo ~ 2000 tok in + 1000 out = 0.0007", abs(c - 0.0007) < 1e-6)
check("costo nunca negativo", C.estimar_costo(-5, -5) == 0)
# modos
check("modo por defecto observa", C.modo() == "observar")
os.environ["SOVNODE_COMPUERTA"] = "0"; check("modo apagada", C.modo() == "apagada")
os.environ["SOVNODE_COMPUERTA"] = "1"; check("modo activa", C.modo() == "activa")
# apagada: no registra ni cambia nada
os.environ["SOVNODE_COMPUERTA"] = "0"
d = C.consultar("correccion_pagina", ["a"], 0, 100000, 100000)
check("apagada ejecuta", d["ejecutar"] is True); check("apagada no escribe", not os.path.exists(tmp))
# observar: caro y blando -> habria saltado pero se ejecuta
os.environ["SOVNODE_COMPUERTA"] = "observar"
d = C.consultar("correccion_pagina", ["no usa la caja de herramientas S3D"], 0, 100000, 100000)
check("observar: teorica saltar", d["teorica"] == "saltar"); check("observar: se ejecuta igual", d["ejecutar"] is True)
C.cerrar(d, ["x"], 1)
# activa: caro y blando salta; con grave ejecuta
os.environ["SOVNODE_COMPUERTA"] = "1"
d2 = C.consultar("correccion_pagina", ["no usa la caja de herramientas S3D"], 0, 100000, 100000)
check("activa: blando caro no ejecuta", d2["ejecutar"] is False)
C.cerrar(d2, ["x"], 0)
d3 = C.consultar("correccion_pagina", ["enlace roto"], 1, 100000, 100000)
check("activa: grave ejecuta", d3["ejecutar"] is True)
C.cerrar(d3, [], 1)
# registro y resumen
r = C.resumen(tmp)["correccion_pagina"]
check("3 decisiones", r["decisiones"] == 3); check("2 habrian saltado", r["habria_saltado"] == 2)
check("2 ejecutados (observar + grave)", r["ejecutados"] == 2)
check("quitados promedio = (0 + 1)/2", r["quitados_prom"] == 0.5)
# nunca lanza
check("consultar con basura no lanza", C.consultar("x", None, "no", None, None)["ejecutar"] in (True, False))
check("cerrar con None no lanza", C.cerrar(None, None) is None)
check("resumen de ruta mala no lanza", C.resumen("/no/existe.jsonl") == {})
print("compuerta: %d bien, %d fallos" % (ok, fallos))
sys.exit(1 if fallos else 0)
