import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ); _sys.path.insert(0, _os.path.join(_RAIZ, "benchmarks"))  # la prueba vive en tests/ pero corre desde la raiz del proyecto
"""Prueba: edit_file rechaza ediciones sin cambio y conserva los finales de linea (hallazgo de SWE-bench)."""
import sys, os, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from tools.tools import ToolSandbox
ok = 0; mal = 0
def chk(nombre, cond):
    global ok, mal
    print(("OK   " if cond else "FALLA"), nombre); ok += cond; mal += (not cond)
d = tempfile.mkdtemp()
sb = ToolSandbox(d)
for eol, nombre in (("\n", "lf.py"), ("\r\n", "crlf.py")):
    ruta = os.path.join(d, nombre)
    open(ruta, "wb").write(("a = 1" + eol + "b = 2" + eol + "c = 3" + eol).encode())
    r = sb.edit_file_safely(nombre, old_str="b = 2", new_str="b = 2")
    chk(nombre + " idéntico se rechaza", "IDENTICOS" in r and "[SANDBOX WRITE ERROR]" in r)
    chk(nombre + " archivo intacto tras rechazo", open(ruta, "rb").read() == ("a = 1" + eol + "b = 2" + eol + "c = 3" + eol).encode())
    r = sb.edit_file_safely(nombre, old_str="b = 2", new_str="b = 20")
    chk(nombre + " edición real se aplica", "editado exitosamente" in r)
    chk(nombre + " conserva finales de línea", open(ruta, "rb").read() == ("a = 1" + eol + "b = 20" + eol + "c = 3" + eol).encode())
ruta = os.path.join(d, "f.py")
open(ruta, "w").write("a = 1\n" * 30 + "def f(x):\n    return x + 1\n")
r = sb.edit_file_safely("f.py", old_str="def f(x):\n    return x + 2", new_str="def f(x):\n    return x + 3")
chk("texto que no existe: el error trae las lineas reales", "TEXTO REAL" in r and "return x + 1" in r)
r = sb.edit_file_safely("f.py", old_str="    return x + 1", new_str="    return x + 1")
chk("texto identico: el error trae las lineas reales", "IDENTICOS" in r and "TEXTO REAL" in r)
os.makedirs(os.path.join(d, "django", "forms"), exist_ok=True)
open(os.path.join(d, "django", "forms", "widgets.py"), "w").write("x = 1\n")
rel = lambda r: os.path.relpath(str(sb.validate_path(r)), d).replace("\\", "/")
chk("ruta copiada de GitHub (blob/master) -> ruta real", rel("django/django/blob/master/django/forms/widgets.py") == "django/forms/widgets.py")
chk("URL completa de GitHub con #L -> ruta real", rel("https://github.com/django/django/blob/146086f/django/forms/widgets.py#L454") == "django/forms/widgets.py")
chk("ruta normal no cambia", rel("django/forms/widgets.py") == "django/forms/widgets.py")
chk("ruta de GitHub a archivo que no existe: no inventa", rel("django/django/blob/master/no_existe.py") == "django/django/blob/master/no_existe.py")
r = sb.edit_file_safely(".", old_str="x", new_str="x")
chk("editar una carpeta: dice que es carpeta, no 'Permission denied'", "CARPETA" in r and "Permission" not in r)
print("\n%d OK, %d fallas" % (ok, mal)); sys.exit(1 if mal else 0)
