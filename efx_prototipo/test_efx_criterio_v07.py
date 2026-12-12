import sys; sys.path.insert(0,".")
from efx_criterio_v07 import revisar_efectos as R, guia_para_modelo as G
ok=0; n=0
def chk(nombre, cond):
    global ok,n; n+=1; ok+=bool(cond); print(("OK  " if cond else "FALLO "), nombre)

h='<h1>Hola <span data-efx="texto3d" data-estilo="oro" data-motivo="es el nombre de la marca">Stephen</span></h1>'
o,i=R(h,"portafolio",tono="lujo"); chk("un 3d valido (oro + tono lujo) se queda tal cual", o==h and i["usados"]=={"texto3d":1} and not i["quitados"] and not i["corregidos"])

h2=h+'<p><span data-efx="texto3d" data-estilo="cromo" data-motivo="otro mas por si acaso">Otro</span></p>'
o,i=R(h2,"portafolio"); chk("el segundo 3d se quita (presupuesto) y conserva el texto", i["quitados"] and "data-efx" not in o.split("</h1>")[1] and ">Otro<" in o)

o,i=R(h,"tienda"); chk("en tienda no hay 3d", i["quitados"] and "data-efx" not in o and "Stephen" in o)

h3='<span data-efx="texto3d" data-estilo="oro">Hola</span>'
o,i=R(h3,"portafolio"); chk("sin motivo se quita", i["quitados"][0]["motivo"].startswith("sin motivo") and "data-efx" not in o)

h4='<span data-efx="brillos" data-motivo="porque se ve bonito siempre">x</span>'
o,i=R(h4,"portafolio"); chk("efecto desconocido se quita", i["quitados"] and "data-efx" not in o)

h5='<b data-efx="texto3d" data-estilo="neon" data-motivo="palabra de marca principal">Zeta</b>'
o,i=R(h5,"portafolio"); chk("estilo inexistente cae a paleta", 'data-estilo="paleta"' in o and i["corregidos"])

h6='<h1 data-efx="texto3d" data-estilo="oro" data-motivo="titulo de la pagina entera">una frase muy larga con muchas palabras seguidas</h1>'
o,i=R(h6,"portafolio"); chk("frase larga en 3d se quita", i["quitados"] and "palabras" in i["quitados"][0]["motivo"])

h7='<span data-efx="texto3d" data-estilo="oro" data-motivo="marca principal aqui">A</span><span data-efx="acento" data-estilo="frio" data-motivo="palabra clave del hero">B</span>'
o,i=R(h7,"portafolio"); chk("3d + acento a la vez se permiten", i["usados"]=={"texto3d":1,"acento":1})

o,i=R("<p>sin efectos</p>","portafolio"); chk("pagina sin efectos intacta", o=="<p>sin efectos</p>" and i["usados"]=={})
o,i=R(None,"portafolio"); chk("entrada rara no lanza", i.get("error") is not None)
chk("guia no menciona efectos prohibidos en tienda", "texto3d" not in G("tienda") and "texto3d" in G("portafolio"))

# ---- CASOS MALOS conocidos (cada vez que el usuario diga "esto se ve mal", se agrega uno aqui) ----
base='<span data-efx="texto3d" data-estilo="%s" data-motivo="el nombre de la marca principal">Stephen</span>'
o,i=R(base%"oro","portafolio",tono="tecnologia"); chk("MALO: oro en pagina tecnologica -> paleta", 'data-estilo="paleta"' in o and i["corregidos"][0]["ahora"]=="paleta")
o,i=R(base%"oro","portafolio"); chk("MALO: oro sin tono declarado -> paleta (valor seguro)", 'data-estilo="paleta"' in o)
o,i=R(base%"tornasol","portafolio",tono="sobrio"); chk("MALO: tornasol en pagina sobria -> paleta", 'data-estilo="paleta"' in o)
o,i=R(base%"cromo","portafolio",tono="tecnologia"); chk("BUENO: cromo en pagina tecnologica se respeta", 'data-estilo="cromo"' in o and not i["corregidos"])
o,i=R(base%"paleta","portafolio"); chk("BUENO: paleta siempre vale", 'data-estilo="paleta"' in o and not i["corregidos"])
g='<span data-efx="texto3d" data-estilo="paleta" data-escala="%s" data-motivo="el nombre de la marca principal">X</span>'
o,i=R(g%"3","portafolio"); chk("MALO: palabra 3D gigante (escala 3) se limita a 1.3", 'data-escala="1.3"' in o)
o,i=R(g%"0.1","portafolio"); chk("MALO: palabra 3D diminuta (0.1) sube al minimo 0.6", 'data-escala="0.6"' in o)
o,i=R(g%"abc","portafolio"); chk("MALO: escala no numerica -> 1", 'data-escala="1"' in o)
html_meta='<html><head><meta name="efx-tono" content="lujo"></head><body>'+base%"oro"+'</body></html>'
o,i=R(html_meta,"portafolio"); chk("el tono se lee de <meta name=efx-tono>", i["tono"]=="lujo" and 'data-estilo="oro"' in o)
e='<h1 data-efx="escribir" data-motivo="frase de bienvenida de la portada">%s</h1>'
o,i=R(e%"Hola, construyo herramientas con IA","portafolio"); chk("escribir: frase corta se queda", i["usados"].get("escribir")==1)
o,i=R(e%" ".join(["palabra"]*20),"portafolio"); chk("MALO: escribir en un parrafo largo se quita", i["quitados"] and "data-efx" not in o)
o,i=R(e%"Hola"+e%"Otra frase","portafolio"); chk("MALO: dos textos que se escriben -> solo uno", i["usados"].get("escribir")==1 and len(i["quitados"])==1)
k='<div class="tarjeta" data-efx="hundir" data-motivo="tarjeta de proyecto interactiva">%s</div>'
o,i=R("".join(k%("Proyecto %d con una descripcion larga de muchas palabras que no importa"%j) for j in range(10)),"portafolio")
chk("hundir: hasta 8 tarjetas en portafolio, sin limite de palabras", i["usados"].get("hundir")==8 and len(i["quitados"])==2)
o,i=R(k%"x","blog"); chk("MALO: hundir en un blog se quita", i["quitados"])
chk("la guia del modelo ya lista escribir y hundir", "escribir" in G("portafolio") and "hundir" in G("portafolio"))
cr='<div data-efx="credencial" data-estilo="%s" data-motivo="tarjeta de identidad en sobre mi"><h3>Stephen</h3><p>Dev</p></div>'
o,i=R(cr%"minimal","portafolio"); chk("credencial minimal vale sin tono", 'data-estilo="minimal"' in o and not i["corregidos"])
o,i=R(cr%"terminal","portafolio",tono="tecnologia"); chk("credencial terminal en tono tecnologia se respeta", 'data-estilo="terminal"' in o and not i["corregidos"])
o,i=R(cr%"terminal","portafolio",tono="lujo"); chk("MALO: credencial terminal en pagina de lujo -> minimal", 'data-estilo="minimal"' in o)
o,i=R(cr%"holografica"+cr%"cristal","portafolio",tono="creativo"); chk("MALO: dos credenciales -> solo una", i["usados"].get("credencial")==1 and len(i["quitados"])==1)
o,i=R(cr%"minimal","tienda"); chk("MALO: credencial en tienda se quita", i["quitados"])
o,i=R(cr%"inventado","portafolio"); chk("credencial con diseno inexistente -> minimal", 'data-estilo="minimal"' in o)
print("%d/%d"%(ok,n)); sys.exit(0 if ok==n else 1)
