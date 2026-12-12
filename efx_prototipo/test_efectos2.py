"""Prueba en navegador: 'escribir' (avanza con el scroll, sin saltos de pagina, accesible) y 'hundir' (se hunde bajo el raton)."""
import threading, socketserver, http.server, os, sys, json
from playwright.sync_api import sync_playwright
os.chdir(os.path.dirname(os.path.abspath(__file__)))
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
socketserver.TCPServer.allow_reuse_address=True
srv=socketserver.TCPServer(("127.0.0.1",8798),Q); threading.Thread(target=srv.serve_forever,daemon=True).start()
ok=n=0
def chk(nombre,cond,extra=""):
    global ok,n; n+=1; ok+=bool(cond); print(("OK    " if cond else "FALLO ")+nombre+(("  "+str(extra)) if extra else ""))
Z_BAJO_RATON = """(sel)=>{ // z (hacia el que mira) del punto de la tarjeta que esta bajo el raton, aplicando la transformacion real
  const el=document.querySelector(sel); const m=new DOMMatrix(getComputedStyle(el).transform);
  const w=el.offsetWidth,h=el.offsetHeight; const px=window.__mx*w - w/2, py=window.__my*h - h/2;
  const p=m.transformPoint(new DOMPoint(px,py,0)); return p.z; }"""
with sync_playwright() as p:
    b=p.chromium.launch()
    # --- escribir ---
    pg=b.new_page(viewport={"width":1280,"height":800}); pg.goto("http://127.0.0.1:8798/demo4.html"); pg.wait_for_timeout(800)
    texto=pg.eval_on_selector("#frase","e=>e.getAttribute('aria-label')")
    total=len(texto)
    alturas=[]; escritos=[]
    for y in (0, 500, 750, 900, 1100, 1400):
        pg.evaluate("y=>window.scrollTo(0,y)", y); pg.wait_for_timeout(250)
        escritos.append(int(pg.eval_on_selector("#frase","e=>e.dataset.efxEscrito||'0'")))
        alturas.append(pg.eval_on_selector("#frase","e=>Math.round(e.getBoundingClientRect().height)"))
    chk("escribir: el texto completo queda en aria-label", texto.startswith("Construyo herramientas"))
    chk("escribir: al principio no hay nada escrito", escritos[0]==0, escritos)
    chk("escribir: avanza con el scroll (nunca retrocede al bajar) y pasa por puntos intermedios", all(a<=b2 for a,b2 in zip(escritos,escritos[1:])) and any(0<v<total for v in escritos), escritos)
    chk("escribir: al final esta completo", escritos[-1]==total, (escritos[-1],total))
    chk("escribir: la frase NO cambia de alto mientras se escribe (sin saltos)", len(set(alturas))==1, alturas)
    pg.evaluate("window.scrollTo(0,0)"); pg.wait_for_timeout(250)
    chk("escribir: al volver arriba se borra (sigue al scroll)", int(pg.eval_on_selector("#frase","e=>e.dataset.efxEscrito"))==0)
    # --- hundir ---
    chk("hundir: activo con raton", pg.eval_on_selector("#t1","e=>e.dataset.efxHundir")=="activo")
    pg.eval_on_selector("#t1","e=>e.scrollIntoView({block:'center'})"); pg.wait_for_timeout(300)
    r=pg.eval_on_selector("#t1","e=>{const r=e.getBoundingClientRect();return {x:r.left,y:r.top,w:r.width,h:r.height}}")
    for nombre,(fx,fy) in (("derecha",(0.9,0.5)),("izquierda",(0.1,0.5)),("arriba",(0.5,0.1)),("abajo",(0.5,0.9)),("abajo-izq",(0.15,0.85)),("arriba-der",(0.85,0.15))):
        pg.mouse.move(r["x"]+r["w"]*fx, r["y"]+r["h"]*fy); pg.wait_for_timeout(300)
        pg.evaluate("([a,b])=>{window.__mx=a;window.__my=b}", [fx,fy])
        z=pg.evaluate(Z_BAJO_RATON, "#t1")
        chk("hundir: con el raton en %s, ese punto se hunde (z<0)" % nombre, z < -1, round(z,1))
    luz=pg.eval_on_selector("#t1","e=>e.lastElementChild.style.opacity")
    chk("hundir: la luz aparece bajo el raton", luz=="1")
    pg.mouse.move(5,5); pg.wait_for_timeout(700)
    chk("hundir: al salir vuelve plana", pg.eval_on_selector("#t1","e=>getComputedStyle(e).transform") in ("none","matrix(1, 0, 0, 1, 0, 0)"))
    pg.close()
    # --- tactil y menos movimiento ---
    pt=b.new_page(viewport={"width":390,"height":800}, has_touch=True, is_mobile=True); pt.goto("http://127.0.0.1:8798/demo4.html"); pt.wait_for_timeout(600)
    chk("hundir: en pantalla tactil queda quieto", pt.eval_on_selector("#t1","e=>e.dataset.efxHundir")=="quieto")
    pt.close()
    ctx=b.new_context(viewport={"width":1280,"height":800}, reduced_motion="reduce"); pq=ctx.new_page(); pq.goto("http://127.0.0.1:8798/demo4.html"); pq.wait_for_timeout(600)
    e=int(pq.eval_on_selector("#frase","e=>e.dataset.efxEscrito||'0'"))
    chk("menos movimiento: la frase sale completa y sin cursor", e==total and pq.eval_on_selector("#frase .efx-cursor","e=>e.style.display")=="none", e)
    chk("menos movimiento: la tarjeta no se mueve", pq.eval_on_selector("#t1","e=>e.dataset.efxHundir")=="quieto")
    ctx.close(); b.close()
srv.shutdown(); print("%d/%d"%(ok,n)); sys.exit(0 if ok==n else 1)
