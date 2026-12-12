import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ); _sys.path.insert(0, _os.path.join(_RAIZ, "benchmarks"))  # la prueba vive en tests/ pero corre desde la raiz del proyecto
import os, sys, time
os.environ["QT_QPA_PLATFORM"]="offscreen"
sys.path[:0]=['.', 'src/ui', 'src/core']
from PyQt6.QtWidgets import QApplication, QPushButton
app=QApplication([])
import lanzador_juego as LJ
def pump(ms):
    t=time.time()
    while time.time()-t<ms/1000: app.processEvents(); time.sleep(0.005)
res={}
qs=[{"id":"a","titulo":"P1?","opciones":[("A1","i1"),("A2","i2")]},{"id":"b","titulo":"P2?","opciones":[("B1","j1"),("B2","j2")]},{"id":"probar","titulo":"Ejecutar?","opciones":[("Si","§PROBAR_SI"),("No","§PROBAR_NO")]}]
p=LJ.PanelPreguntas(qs,"Español",{"accent":"#00e5ff"}); p.confirmado.connect(lambda i,e:res.update(ok=(i,e))); p.omitido.connect(lambda:res.update(omit=True))
p.show(); p.aparecer(); pump(450)
def clic(k):
    bs=[b for b in p.findChildren(QPushButton) if b.text().startswith(f"{k+1}    ")]
    assert bs, "sin boton %d"%k; bs[0].click()
clic(1); pump(400)   # P1 -> A2
assert p._i==1, p._i
p._atras.click(); pump(400); assert p._i==0
clic(0); pump(400)   # A1
clic(1); pump(400)   # B2
clic(0); pump(900)   # Si
print("panel:",res)
assert res.get("ok")==(["i1","j2","§PROBAR_SI"],["A1","B2","Si"]),res
# omitir
res.clear(); p2=LJ.PanelPreguntas(qs,"English"); p2.omitido.connect(lambda:res.update(omit=True)); p2.show(); p2.aparecer(); pump(400)
[b for b in p2.findChildren(QPushButton) if "Skip" in b.text()][0].click(); pump(500); assert res.get("omit")
# tarjeta
c=LJ.TarjetaProbar("juego.py"); c.show(); pump(50)
# vista html sin motor
open("t.html","w").write("<html><body>hola</body></html>")
v=LJ.VentanaVista(os.path.abspath("t.html"),"html","Español",{"accent":"#00e5ff"}); done={}
v.cerrado.connect(lambda:done.update(c=1)); print("abrir:",v.abrir()); pump(700)
print("geo",v.geometry().width(),v.geometry().height(),"opac",round(v.windowOpacity(),2), "engine",LJ.webengine_disponible())
v._dispositivo(390,720); pump(500); print("movil",v.geometry().width(),v.geometry().height())
v.cerrar_animado(); pump(800); print("cerrado:",done)
assert done.get("c")
# vista texto
open("t.md","w").write("# hola\ncontenido")
v2=LJ.VentanaVista(os.path.abspath("t.md"),"texto"); v2.abrir(); pump(500); print("texto ok", v2._texto.toPlainText()[:12]); open("t.md","a").write("\nmas"); pump(1200); print("recarga:", "mas" in v2._texto.toPlainText())
v2.cerrar_animado(); pump(600)
# aclaraciones
import aclaraciones as A
print("ACL motor",A.motor("t.html"))
print("TODO OK")
