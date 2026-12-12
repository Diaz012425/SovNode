"""Mide si el dibujo 3D toca el borde de su caja (= se recorta) en distintos momentos y tamaños de ventana, y que tan grande es la palabra frente al texto."""
import threading, socketserver, http.server, os, io, sys
from playwright.sync_api import sync_playwright
from PIL import Image
os.chdir(os.path.dirname(os.path.abspath(__file__)))
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
socketserver.TCPServer.allow_reuse_address=True
srv=socketserver.TCPServer(("127.0.0.1",8795),Q); threading.Thread(target=srv.serve_forever,daemon=True).start()
GL=["--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader","--ignore-gpu-blocklist"]
def lados(png, bg):
    im=Image.open(io.BytesIO(png)).convert("RGB"); w,h=im.size; px=im.load()
    d=lambda c: abs(c[0]-bg[0])+abs(c[1]-bg[1])+abs(c[2]-bg[2])>45
    return {"arriba":sum(d(px[x,0]) for x in range(w)),"abajo":sum(d(px[x,h-1]) for x in range(w)),
            "izq":sum(d(px[0,y]) for y in range(h)),"der":sum(d(px[w-1,y]) for y in range(h)),"tam":(w,h)}
def toca_borde(png, bg):
    im=Image.open(io.BytesIO(png)).convert("RGB"); w,h=im.size; px=im.load(); n=0
    dif=lambda c: abs(c[0]-bg[0])+abs(c[1]-bg[1])+abs(c[2]-bg[2])
    for x in range(w):
        for y in (0,1,h-2,h-1):
            if dif(px[x,y])>45: n+=1
    for y in range(h):
        for x in (0,1,w-2,w-1):
            if dif(px[x,y])>45: n+=1
    return n
def medir(pg):
    cv=pg.query_selector('.efx-caja canvas'); cv.scroll_into_view_if_needed(); pg.wait_for_timeout(700)
    r=cv.bounding_box(); vw=pg.viewport_size["width"]; vh=pg.viewport_size["height"]
    x0=max(0,r["x"]); y0=max(0,r["y"]); x1=min(vw,r["x"]+r["width"]); y1=min(vh,r["y"]+r["height"])
    png=pg.screenshot(clip={"x":x0,"y":y0,"width":x1-x0,"height":y1-y0})   # captura de pagina (la de elemento sale en blanco si el lienzo roza el borde de la ventana)
    bg=pg.evaluate("()=>getComputedStyle(document.body).backgroundColor.match(/\\d+/g).slice(0,3).map(Number)")
    im=Image.open(io.BytesIO(png)).convert("RGB"); px=im.load(); w,h=im.size
    dib=sum(1 for x in range(0,w,3) for y in range(0,h,3) if sum(abs(px[x,y][i]-bg[i]) for i in range(3))>45)
    return toca_borde(png,bg), dib, lados(png,bg)
pagina=sys.argv[1] if len(sys.argv)>1 else "demo3.html"
malos=0
with sync_playwright() as p:
    b=p.chromium.launch(args=GL)
    for ancho in (1280, 390):
        pg=b.new_page(viewport={"width":ancho,"height":800}); pg.goto("http://127.0.0.1:8795/"+pagina)
        pg.wait_for_selector('[data-efx-listo="1"]', timeout=15000)
        pg.add_style_tag(content='h1,h1 *:not(canvas),p,span{color:transparent!important;-webkit-text-fill-color:transparent!important;background:none!important}')
        for t in (0.15,0.5,1.0,2.5,5.0):
            pg.wait_for_timeout(int(t*1000) if t==0.15 else 400)
            n,dib,_=medir(pg)
            m=pg.evaluate("""()=>{const el=document.querySelector('[data-efx=texto3d]');const c=el.querySelector('.efx-caja').getBoundingClientRect();
              return {fs:parseFloat(getComputedStyle(el).fontSize), caja_alto:c.height, caja_ancho:c.width}}""")
            fallo = n>0 or dib==0; malos += fallo
            print("ventana %4d t~%.1f  borde:%4d  dibujado:%5d  caja %dx%d  fuente %dpx %s" % (ancho,t,n,dib,m["caja_ancho"],m["caja_alto"],m["fs"], "<-- FALLO" if fallo else ""))
        for nombre,(mx,my) in (("raton esquina sup-izq",(0,0)),("raton esquina inf-der",(ancho-1,799)),("raton centro-der",(ancho-1,400))):
            pg.mouse.move(mx,my); pg.wait_for_timeout(1500)
            n,dib,l=medir(pg); fallo = n>0 or dib==0; malos += fallo
            print("ventana %4d %-22s borde:%4d  dibujado:%5d %s %s" % (ancho,nombre,n,dib,l if n else "", "<-- FALLO" if fallo else ""))
        pg.close()
    b.close()
srv.shutdown(); print("MOMENTOS CON RECORTE:", malos); sys.exit(1 if malos else 0)
