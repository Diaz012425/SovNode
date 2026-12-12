import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ); _sys.path.insert(0, _os.path.join(_RAIZ, "benchmarks"))  # la prueba vive en tests/ pero corre desde la raiz del proyecto
"""Prueba: el carril de edicion no reescribe el archivo equivocado (hallazgo de SWE-bench, 12-dic)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src", "core"))
import project_lane as PL
ok = mal = 0
def chk(n, obtenido, esperado):
    global ok, mal
    c = obtenido == esperado
    print(("OK   " if c else "FALLA"), n, "->", obtenido); ok += c; mal += (not c)
dos = [("django/contrib/admin/widgets.py", 2.0), ("django/forms/widgets.py", 1.0), ("django/forms/fields.py", 1.0)]
chk("nombre repetido sin ruta: no adivina", PL.objetivo_edicion("mejora el archivo widgets.py para que use_required_attribute funcione con FileInput y se vea bien en el admin", dos), None)
chk("con la ruta completa: elige ese", PL.objetivo_edicion("mejora django/forms/widgets.py para que use_required_attribute funcione con FileInput y se vea bien", dos), "django/forms/widgets.py")
chk("proyecto grande sin ruta: no adivina", PL.objetivo_edicion("mejora el programa para que sea mas rapido y mas claro de leer", dos, proyecto_grande=True), None)
chk("proyecto grande con ruta: elige ese", PL.objetivo_edicion("mejora django/forms/fields.py para que sea mas rapido y mas claro de leer", dos, proyecto_grande=True), "django/forms/fields.py")
uno = [("index.html", 1.0), ("juego.py", 2.0)]
chk("workspace chico: 'mejora la pagina' sigue eligiendo index.html", PL.objetivo_edicion("mejora la pagina para que se vea mas moderna y con mas color", uno), "index.html")
chk("workspace chico: nombre unico sigue funcionando", PL.objetivo_edicion("mejora juego.py para que los enemigos sean mas rapidos", uno), "juego.py")
print("\n%d OK, %d fallas" % (ok, mal)); sys.exit(1 if mal else 0)
