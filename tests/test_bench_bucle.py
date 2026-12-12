# -*- coding: utf-8 -*-
import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ); _sys.path.insert(0, _os.path.join(_RAIZ, "benchmarks"))  # la prueba vive en tests/ pero corre desde la raiz del proyecto
"""Prueba sin API de la prueba larga del bucle (bench_cache.py --escenario=largo --repes=N): comprobaciones y resumen."""
import os, sys, tempfile
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R)
sys.argv = ["x"]
import bench_cache as C, benchmark as B
ok = fallos = 0
def check(n, c):
    global ok, fallos
    if c: ok += 1
    else: fallos += 1; print("FALLA:", n)
ws = tempfile.mkdtemp()
open(os.path.join(ws, "bench_game.py"), "w", encoding="utf-8").write(B.make_fixture())
for f, t in C.ARCHIVOS_LARGOS.items():
    open(os.path.join(ws, f), "w", encoding="utf-8").write(t)
ck = [c for _, c in C.TURNOS_LARGOS]
check("al inicio el renombre NO esta hecho", ck[0](ws) is False)
check("los archivos iniciales compilan", C._compila(ws))
def sub(f, a, b):
    p = os.path.join(ws, f); t = open(p, encoding="utf-8").read(); open(p, "w", encoding="utf-8").write(t.replace(a, b))
for f in ("bench_game.py", "precios.py", "reportes.py", "tienda.py"):
    sub(f, "calcular_descuento", "descuento_por_volumen")
check("renombre hecho en los 4 -> bien", ck[0](ws) is True)
sub("tienda.py", "descuento_por_volumen", "calcular_descuento")
check("si queda uno sin cambiar -> mal", ck[0](ws) is False)
sub("tienda.py", "calcular_descuento", "descuento_por_volumen")
for f in ("precios.py", "reportes.py", "tienda.py"):
    p = os.path.join(ws, f); t = open(p, encoding="utf-8").read(); open(p, "w", encoding="utf-8").write("# revisado\n" + t)
check("comentario # revisado", ck[1](ws) is True)
check("recargo aun sin cambiar -> mal", ck[2](ws) is False)
sub("bench_game.py", "RECARGO_NOCTURNO = 0.175", "RECARGO_NOCTURNO = 0.2"); sub("precios.py", "0.175", "0.2")
check("recargo cambiado y sin 0.175 -> bien", ck[2](ws) is True)
for f in ("bench_game.py", "reportes.py", "tienda.py"):
    sub(f, "validar_codigo_cupon", "cupon_valido")
check("renombre del cupon (precios.py no lo usa) -> bien", ck[3](ws) is True)
check("pregunta no se comprueba", ck[4](ws) is None)
check("diagnostico devuelve texto", all(isinstance(C._diag(ws, i), str) and "compila" in C._diag(ws, i) for i in range(6)))
check("bug sin arreglar -> mal", ck[5](ws) is False)
sub("bench_game.py", '    """Descuento por volumen. BUG CONOCIDO: con cantidad 0 divide entre cero."""\n',
    '    """Descuento por volumen."""\n    if cantidad <= 0:\n        return 0.0\n')
open(os.path.join(ws, "test_descuento.py"), "w").write("from bench_game import descuento_por_volumen\nassert descuento_por_volumen(0, 10) == 0.0\n")
check("bug arreglado + prueba -> bien", ck[5](ws) is True)
open(os.path.join(ws, "roto.py"), "w").write("def x(:\n")
check("si algo no compila -> mal", ck[5](ws) is False)
# resumen con datos falsos
def corrida(escritos, ok_):
    det = [{"etq": "LeanSingle", "nuevos": 100, "escritos": 5000, "leidos": 0, "salida": 50},
           {"etq": "ToolCall-P2", "nuevos": 100, "escritos": escritos, "leidos": 4000, "salida": 50},
           {"etq": "ToolCall-P3", "nuevos": 100, "escritos": escritos, "leidos": 4000, "salida": 50}]
    return {"filas": [{"costo10": 0.002, "detalle": det, "ok": ok_}], "cortes_c": 0, "error": None}
m = C.metricas_bucle(corrida(9000, True))
check("solo cuenta pasos del bucle", m["pasos"] == 2 and m["escritos"] == 18000)
txt = C.resumen_repes({"bucle_viejo": [corrida(9000, True)], "bucle_nuevo": [corrida(0, True)]}, 0.004)
check("resumen calcula la regla A", "Regla A" in txt and "escritos -100%" in txt)
print("bench bucle: %d bien, %d fallos" % (ok, fallos))
sys.exit(1 if fallos else 0)
