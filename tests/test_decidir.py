import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ); _sys.path.insert(0, _os.path.join(_RAIZ, "benchmarks"))  # la prueba vive en tests/ pero corre desde la raiz del proyecto
"""Prueba sin red de aclaraciones.decidir con un modelo FALSO: parseo, fallos y filtros gratis."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src", "core"))
import aclaraciones as A
fallos = []
def ok(c, m):
    print(("OK    " if c else "FALLO ") + m)
    if not c: fallos.append(m)
llamadas = []
def falso(resp):
    def f(s, u):
        llamadas.append(u); return resp
    return f
r = A.decidir("hazme un tetris", falso('{"preguntar": false}'))
ok(r == [], "el modelo dice no preguntar -> []")
r = A.decidir("crea un conversor", falso('```json\n{"preguntar": true, "preguntas": [{"id":"ui","titulo":"Interfaz?","opciones":[{"texto":"Ventana","instruccion":"Tkinter"},{"texto":"Web","instruccion":"HTML"}]}]}\n```'))
ok(r and r[0]["opciones"][0] == ("Ventana", "Tkinter"), "con cercas ``` y 1 pregunta -> tarjeta en el formato de la interfaz")
ok(A.componer([r[0]["opciones"][0][1]]).endswith("Tkinter"), "la opcion elegida llega al modelo principal")
ok(A.decidir("crea algo", falso("no se")) is None, "respuesta inservible -> None (cae a las reglas)")
ok(A.decidir("crea algo", lambda s, u: 1 / 0) is None, "falla la llamada -> None")
ok(A.decidir("x", falso('{"preguntar": true, "preguntas": [{"id":"a","titulo":"t","opciones":[{"texto":"solo una"}]}]}')) == [], "una pregunta con 1 sola opcion se descarta")
n = len(llamadas)
A.decidir(" ".join(["palabra"] * 40), falso('{"preguntar": true}'))
ok(len(llamadas) == n, "pedido largo: ni se llama al modelo (gratis)")
ok(A.SISTEMA_DECIDIR.count("nave") >= 1, "el prompt cubre el caso 'nave' de 3D")
print("\nTODO OK" if not fallos else "\n%d FALLO(S)" % len(fallos)); sys.exit(1 if fallos else 0)
