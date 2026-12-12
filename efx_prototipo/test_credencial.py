import threading, socketserver, http.server, os, sys
from playwright.sync_api import sync_playwright
os.chdir(os.path.dirname(os.path.abspath(__file__)))
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
socketserver.TCPServer.allow_reuse_address=True
srv=socketserver.TCPServer(("127.0.0.1",8800),Q); threading.Thread(target=srv.serve_forever,daemon=True).start()
ok=n=0
def chk(nombre,cond,extra=""):
    global ok,n; n+=1; ok+=bool(cond); print(("OK    " if cond else "FALLO ")+nombre+(("  "+str(extra)) if extra else ""))
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1440,"height":900})
    err=[]; pg.on("pageerror",lambda e: err.append(str(e)[:200])); pg.on("console",lambda m: err.append(m.text[:200]) if m.type in ("error","warning") else None)
    pg.goto("http://127.0.0.1:8800/demo5.html"); pg.wait_for_timeout(900)
    chk("sin errores en consola", not err, err[:3])
    dis=[pg.eval_on_selector("#c%d"%i,"e=>e.dataset.efxCredencial") for i in range(1,5)]
    chk("los 4 disenos se arman", dis==["minimal","holografica","cristal","terminal"], dis)
    chk("el nombre es texto real (accesible)", pg.eval_on_selector("#c1 .efx-cred-nombre","e=>e.textContent")=="Stephen")
    chk("maximo 4 datos (el 5o no sale)", pg.eval_on_selector("#c1","e=>e.querySelectorAll('dd').length")==4)
    chk("dato 'Clave: valor' se separa", pg.eval_on_selector("#c1 dt","e=>e.textContent")=="Ciudad" and pg.eval_on_selector("#c1 dd","e=>e.textContent")=="Panamá")
    chk("sin foto: avatar geometrico con iniciales", pg.eval_on_selector("#c3 .efx-cred-foto svg text","e=>e.textContent")=="AM")
    chk("codigo de barras marcado como decorativo", pg.eval_on_selector("#c1 .efx-cred-codigo","e=>e.getAttribute('aria-hidden')")=="true")
    chk("cinta solo donde se pidio", pg.eval_on_selector("#c2",'e=>!!e.querySelector(".efx-cred-cinta")') and not pg.eval_on_selector("#c1",'e=>!!e.querySelector(".efx-cred-cinta")'))
    # el texto no se sale de la tarjeta
    fuera=pg.evaluate("""()=>{const out=[];document.querySelectorAll('.efx-cred').forEach((c,i)=>{const r=c.getBoundingClientRect();
       c.querySelectorAll('.efx-cred-nombre,.efx-cred-rol,dd,dt,.efx-cred-top').forEach(t=>{const q=t.getBoundingClientRect();if(q.right>r.right+1||q.bottom>r.bottom+1)out.push(i+':'+t.className)})});return out}""")
    chk("ningun texto se sale de su tarjeta", not fuera, fuera)
    chk("proporcion de credencial (54:85.6)", abs(pg.eval_on_selector("#c1 .efx-cred","e=>{const r=e.getBoundingClientRect();return r.height/r.width}")-85.6/54)<0.02)
    # inclinacion con raton
    pg.screenshot(path="d5_reposo.png")
    r=pg.eval_on_selector("#c2 .efx-cred","e=>{const r=e.getBoundingClientRect();return [r.left,r.top,r.width,r.height]}")
    pg.mouse.move(r[0]+r[2]*0.85, r[1]+r[3]*0.2); pg.wait_for_timeout(300)
    chk("con raton: se inclina y se activa el brillo", pg.eval_on_selector("#c2 .efx-cred","e=>e.style.transform.includes('rotateY')") and pg.eval_on_selector("#c2 .efx-cred-env","e=>e.classList.contains('efx-activa')"))
    pg.screenshot(path="d5_credenciales.png")
    pg.mouse.move(2,2); pg.wait_for_timeout(600)
    chk("al salir vuelve recta", pg.eval_on_selector("#c2 .efx-cred","e=>e.style.transform")=="")
    pg.close()
    pt=b.new_page(viewport={"width":390,"height":900},has_touch=True,is_mobile=True); pt.goto("http://127.0.0.1:8800/demo5.html"); pt.wait_for_timeout(600)
    chk("tactil: se ve pero no se inclina", pt.eval_on_selector("#c1","e=>e.dataset.efxInclina")=="quieto" and pt.eval_on_selector("#c1","e=>e.dataset.efxCredencial")=="minimal")
    chk("celular: no desborda la pagina", pt.evaluate("()=>document.documentElement.scrollWidth<=innerWidth"))
    pt.screenshot(path="d5_movil.png", full_page=False); b.close()
srv.shutdown(); print("%d/%d"%(ok,n)); sys.exit(0 if ok==n else 1)
