import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ); _sys.path.insert(0, _os.path.join(_RAIZ, "benchmarks"))  # la prueba vive en tests/ pero corre desde la raiz del proyecto
import sys, os, glob
sys.path.insert(0, "src/tools")
import tools as T
ok=tot=0
def chk(n,c):
    global ok,tot; tot+=1; ok+=bool(c); print(("OK   " if c else "FALLA"), n)
stub=open("polyglot_py/grade-school/stub/grade_school.py").read()
nuevo='class School:\n    def __init__(self):\n        self._r = {}\n\n    def add_student(self, name, grade):\n        self._r[name]=grade\n\n    def roster(self):\n        return sorted(self._r)\n\n    def grade(self, g):\n        return [n for n,x in self._r.items() if x==g]\n'
r, rest = T._restaurar_defs(stub, nuevo)
chk("grade-school: restaura School.added", rest==["School.added"] and "def added" in r)
import ast; ast.parse(r)
chk("no restaura si el turno permite borrar", (setattr(T,"_TURN_ALLOWS_REMOVAL",True) or T._restaurar_defs(stub,nuevo)[1]==[]))
T._TURN_ALLOWS_REMOVAL=False
old='WHITE = "W"\nBLACK = "B"\n\nclass Board:\n    def f(self):\n        pass\n\ndef helper():\n    return 1\n'
new='import os\n\nclass Board:\n    def f(self):\n        return 2\n'
r,rest=T._restaurar_defs(old,new); ast.parse(r)
chk("restaura constantes y funcion de primer nivel", set(rest)=={"WHITE","BLACK","helper"} and r.index("WHITE")>r.index("import os"))
connect='class ConnectGame:\n    def __init__(self, b):\n        self.b=b\n    def get_winner(self):\n        starts = set()\n        for s in starts_set:\n            pass\n        return ""\n'
chk("connect: detecta starts_set", [n for n,_ in T._nombres_no_definidos(connect)]==["starts_set"])
chk("no marca nombres que si existen", T._nombres_no_definidos("import math\nX=1\ndef f(a, *b, **c):\n    g=lambda q: q+X\n    try:\n        pass\n    except Exception as e:\n        print(e)\n    return [i for i in range(a)], math.pi, g, len, __name__\nclass A:\n    y=f\n    def m(self):\n        return A, self.y\n")==[])
chk("ignora anotaciones (3.14 las difiere)", T._nombres_no_definidos("def f(x: List[int]) -> Dict:\n    return x\n")==[])
chk("global asignado en funcion cuenta", T._nombres_no_definidos("def a():\n    global Z\n    Z=1\ndef b():\n    return Z\n")==[])
chk("import * desactiva el chequeo", T._nombres_no_definidos("from m import *\nprint(zzz)\n")==[])
os.environ["SOVNODE_GUARD_NAMES"]="0"; chk("switch nombres", T._nombres_no_definidos(connect)==[]); del os.environ["SOVNODE_GUARD_NAMES"]
os.environ["SOVNODE_GUARD_DEFS"]="0"; chk("switch defs", T._restaurar_defs(stub,nuevo)[1]==[]); del os.environ["SOVNODE_GUARD_DEFS"]
# falsos positivos sobre codigo REAL que funciona
fp=[]
files=glob.glob("polyglot_py/*/stub/*.py")+glob.glob("src/**/*.py",recursive=True)+glob.glob("*.py")
for f in files:
    try: m=T._nombres_no_definidos(open(f,encoding="utf-8").read(), f)
    except Exception as e: m=[("ERR",0)]
    if m: fp.append((f,m[:3]))
print("archivos reales revisados:", len(files), "| con algun nombre marcado:", len(fp))
for f,m in fp[:15]: print("   ", f, m)
print("\n%d/%d"%(ok,tot))
