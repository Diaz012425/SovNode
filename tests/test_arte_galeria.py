# -*- coding: utf-8 -*-
import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ); _sys.path.insert(0, _os.path.join(_RAIZ, "benchmarks"))  # la prueba vive en tests/ pero corre desde la raiz del proyecto
import os, sys, tempfile, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src", "core"))
import arte_galeria as A

ok = fallos = 0
def check(nombre, cond):
    global ok, fallos
    if cond: ok += 1
    else: fallos += 1; print("FALLA:", nombre)

tmp = tempfile.mkdtemp(); base = os.path.join(tmp, "arte"); src = os.path.join(tmp, "ws"); os.makedirs(src)
def w(n, t, mode="w"):
    p = os.path.join(src, n)
    open(p, mode, **({} if "b" in mode else {"encoding": "utf-8"})).write(t); return p

html = w("pagina.html", "<html><head><title>Mi pagina</title></head><body>hola</body></html>")
juego = w("mario_clon.py", "import pygame\npygame.init()\n")
scr = w("util.py", "print('hola')\n")
img = w("hoja.png", b"\x89PNG\r\n", "wb")
w("estilo.css", "body{}")

check("tipos", [A.tipo_de(x) for x in (html, juego, scr, img)] == ["pagina", "juego", "script", "imagen"])
f = A.guardar(html, base=base)
check("guarda pagina", f and f["titulo"] == "Mi pagina" and f["version"] == 1)
check("copia el archivo y recursos", os.path.isfile(A.ruta_principal(f, base)) and os.path.isfile(os.path.join(base, f["id"], "estilo.css")))
f2 = A.guardar(html, base=base)
check("sin cambios: misma pieza y version", f2["id"] == f["id"] and f2["version"] == 1 and len(A.listar(base)) == 1)
time.sleep(0.01); w("pagina.html", "<html><head><title>Mi pagina</title></head><body>cambio</body></html>")
f3 = A.guardar(html, base=base)
check("con cambios: sube version, misma id", f3["id"] == f["id"] and f3["version"] == 2 and len(A.listar(base)) == 1)
check("conserva fecha de creacion", f3["creado"] == f["creado"])
A.guardar(juego, base=base); time.sleep(1.1); A.guardar(scr, base=base)
l = A.listar(base)
check("orden: mas reciente primero", len(l) == 3 and l[0]["titulo"] == "Util")
check("titulo del juego", any(x["titulo"] == "Mario clon" and x["tipo"] == "juego" for x in l))
check("renombrar", A.renombrar(l[0]["id"], "Mi util", base) and A.listar(base)[0]["titulo"] == "Mi util")
check("borrar quita copia, no el original", A.borrar(f["id"], base) and not os.path.exists(os.path.join(base, f["id"])) and os.path.isfile(html))
check("borrar id invalida (../) no hace nada", A.borrar("../ws", base) is False and os.path.isdir(src))
check("archivo inexistente -> None", A.guardar(os.path.join(src, "nada.html"), base=base) is None)
# pieza cuyo archivo desaparecio no se lista
x = A.listar(base)[0]; os.remove(A.ruta_principal(x, base))
check("pieza rota no se lista", all(y["id"] != x["id"] for y in A.listar(base)))
# indice corrupto no rompe
open(os.path.join(base, "indice.json"), "w").write("{{{")
check("indice corrupto -> lista vacia", A.listar(base) == [])
check("guardar tras corrupcion funciona", A.guardar(scr, base=base) is not None)
print("OK %d, fallos %d" % (ok, fallos)); sys.exit(1 if fallos else 0)
