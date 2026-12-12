import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ); _sys.path.insert(0, _os.path.join(_RAIZ, "benchmarks"))  # la prueba vive en tests/ pero corre desde la raiz del proyecto
import os
"""Prueba offline ($0) de la caja de herramientas S3D (insercion, prompt, medidas). python test_s3d.py"""
import sys, re
sys.path[:0] = ["src", "src/core", "src/tools"]
import project_lane as PL

ok = True
def chk(n, c):
    global ok; ok &= bool(c); print(("OK    " if c else "FALLA ") + n)

MODELO = "<!DOCTYPE html><html><head><meta charset=\"UTF-8\"><title>Seahorse</title>\n<style>body{margin:0;background:#e9e4dc;font-family:sans-serif}#stage{width:720px;margin:20px auto;border-radius:12px;overflow:hidden}</style>\n<script type=\"importmap\">{\"imports\":{\"three\":\"https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js\"}}</script>\n</head><body><div id=\"stage\"></div>\n<script type=\"module\">\nimport * as THREE from 'three';\nconst E = S3D.escena({ contenedor: '#stage', fondo: '#f5f3ef' });\nconst azul = S3D.material('gelatina', '#2fa8c4');\n// silueta de perfil del caballito (mira a la derecha): corona, hocico, panza, cola\nconst perfil = [[0.05,3.1],[0.35,3.25],[0.55,3.05],[0.7,2.85],[1.45,2.95],[1.5,2.75],[0.75,2.55],[0.55,2.3],\n [0.6,1.9],[0.75,1.4],[0.7,0.95],[0.45,0.6],[0.2,0.45],[-0.05,0.6],[-0.25,1.0],[-0.35,1.5],[-0.3,2.0],[-0.2,2.45],[-0.15,2.85]];\nconst cuerpo = S3D.cuerpoDePerfil(perfil, { grosor: 0.55, material: azul });\nE.root.add(cuerpo);\nconst cola = S3D.tubo([[0.1,0.55,0],[-0.05,0.2,0], ...S3D.espiral([0.15,-0.05],0.32,1.4,{angulo:Math.PI,sentido:-1,puntos:24})], t=>0.16*(1-t)+0.03, { material: azul });\nE.root.add(cola);\nconst ojo = S3D.ojo(0.09); S3D.pegar(cuerpo, ojo, [0.62, 2.82, 0.28]);\nconst aleta = S3D.aleta([[0,0],[-0.45,0.15],[-0.5,0.5],[-0.1,0.4]], { color:'#ff8a70' }); S3D.pegar(cuerpo, aleta, [-0.28,1.55,0]);\nS3D.apoyar(E.root, 0); E.encuadrar(E.root, 1.35);\nconst gel = S3D.gelatina(E.root);\nE.loop(()=>{});\n</script></body></html>\n"
lib = PL.libreria_s3d()
chk("libreria encontrada", lib.startswith("/* SOVNODE3D v1") and "function cuerpoDePerfil" in lib and lib.rstrip().endswith("/* /SOVNODE3D */"))
h = PL.inyectar_s3d(MODELO)
chk("se inserta justo despues del import de THREE", re.search(r"import \* as THREE from 'three';\n/\* SOVNODE3D v1", h) is not None)
chk("no se inserta dos veces", PL.inyectar_s3d(h) == h)
chk("pagina sin S3D: no se toca", PL.inyectar_s3d("<html><script type=\"module\">import * as THREE from 'three';</script></html>").count("SOVNODE3D") == 0)
sin_map = MODELO.replace(re.search(r'<script type="importmap">.*?</script>', MODELO, re.S).group(0), "")
h2 = PL.inyectar_s3d(sin_map)
chk("sin import map: lo agrega", 'type="importmap"' in h2 and "SOVNODE3D v1" in h2)
sin_imp = MODELO.replace("import * as THREE from 'three';\n", "")
h3 = PL.inyectar_s3d(sin_imp)
chk("sin import de THREE: lo agrega con la libreria", "import * as THREE from 'three';\n/* SOVNODE3D v1" in h3)
chk("revision 3D ve la libreria (render y bucle)", PL.revisar_3d_html("caballito de mar 3d con three.js", MODELO) == [])
ped = "Create a 3D page with three.js using an import map: a jelly seahorse"
p = PL.pista_3d_html(ped, "x.html")
chk("prompt: base S3D + lista de funciones + guia", "CAJA DE HERRAMIENTAS S3D" in p and "cuerpoDePerfil" in p and "MODELADO DE FORMAS" in p and "r128" not in p)
chk("pedido con three.min.js r128: sin caja", "CAJA DE HERRAMIENTAS" not in PL.pista_3d_html("pagina 3d con three.min.js r128 de un cubo", "x.html"))
med = {"alto": 3.7, "ancho": 2.5, "altoSobreAncho": 1.48, "puntoMasBajo": 0.3, "piso": 0, "cortado": True, "ocupaDelCuadro": 0.28,
       "piezas": 7, "piezasSueltas": 2, "colorMedio": "#49909f"}
t = PL.texto_medidas(med)
chk("medidas: datos y defectos marcados", "1.48" in t and "#49909f" in t and "SUELTAS" in t and "CORTADO" in t and "FLOTA" in t)
chk("medidas vacias: nada", PL.texto_medidas(None) == "" and PL.texto_medidas({"vacio": True}) == "")
chk("ojos reciben las medidas", "MEDIDAS EXACTAS" in PL.prompt_ojos("x", "a.html", "<html></html>", False, "", t) and "MEDIDAS EXACTAS" in PL.prompt_ojos_hilo(False, "", "", t))
chk("plantilla obligatoria en el prompt", "PLANTILLA OBLIGATORIA" in p and "S3D.cuerpoDePerfil(perfil" in p and "YA EXISTE" in PL.falta_s3d(ped, "<html></html>")[0])
chk("creacion 3D sin S3D: se marca; con S3D o sin 3D: no", PL.falta_s3d(ped, "<html>THREE.Mesh</html>") != [] and PL.falta_s3d(ped, MODELO) == [] and PL.falta_s3d("mejora los colores", "<html>") == [])
x = "<script type=\"module\">import * as THREE from 'three';\nconst S3D = (()=>{})();\nS3D.escena({});</script>"
chk("el modelo declara su propia S3D: no se inserta la real (evita 'already declared') y se marca", PL.inyectar_s3d(x) == x and "declaraste tu propia S3D" in PL.falta_s3d(ped, x)[0])
chk("graves: el aviso de S3D es blando; un error al ejecutar es grave", PL.graves(PL.falta_s3d(ped, "<html>")) == 0 and PL.graves(["error al EJECUTAR la pagina: x"]) == 1)
chk("libreria: silueta por partes y rangos seguros de gelatina", "function siluetaPorPartes" in lib and "siluetaPorPartes," in lib and "Math.min(120" in lib)
chk("prompt: ensena siluetaPorPartes (ovalo, tubo, ejemplo) y los rangos de gelatina", "siluetaPorPartes" in p and "ovalo:" in p and "tubo:" in p and "rigidez 20-120" in p and "PLANTILLA OBLIGATORIA" in p)
chk("usar solo siluetaPorPartes cuenta como usar la caja", PL.falta_s3d(ped, "<html>S3D.siluetaPorPartes([]) THREE</html>") == [])
chk("recorte: la API y la libreria lo explican", "resta:true" in p and "pz.resta" in lib and "REGLAS CON NUMEROS" in p)
_lib_sin_marca = lib.replace("/* SOVNODE3D v1", "/* otra").replace("/* /SOVNODE3D */", "")
_html_propia = "<script type=\"module\">import * as THREE from 'three';\n" + _lib_sin_marca + "\nconst E = S3D.escena({});\nE.loop();</script>"
_h_sin, _h_ok = PL.quitar_s3d_propia(_html_propia)
chk("copia propia de S3D: se borra sola y deja el resto", _h_ok and "const S3D" not in _h_sin and "S3D.escena({})" in _h_sin and PL.falta_s3d(ped, _html_propia) != [])
_h_ins = PL.inyectar_s3d(_h_sin)
chk("tras borrarla se inserta la real una sola vez y el aviso desaparece", _h_ins.count("SOVNODE3D v1") == 1 and len(re.findall(r"const S3D\s*=", _h_ins)) == 1 and PL.falta_s3d(ped, _h_ins) == [])
chk("sin copia propia o con la real: no se toca", PL.quitar_s3d_propia(MODELO) == (MODELO, False) and PL.quitar_s3d_propia(h)[1] is False)
chk("algo corto llamado S3D no se borra", PL.quitar_s3d_propia("<script>const S3D = {a:1};\nS3D.a;</script>")[1] is False)
chk("patas: la libreria y el prompt las explican", "function patas" in lib and "S3D.patas" in p and "...S3D.patas" in p)
chk("recordatorio: solo en 3D con caja; bilingue; apagable", "NO es una libreria externa" in PL.recordatorio_s3d(ped) and "NOT an external library" in PL.recordatorio_s3d(ped, True)
    and PL.recordatorio_s3d("mejora los colores de mi pagina") == "" and PL.recordatorio_s3d("pagina 3d con three.min.js r128 de un cubo") == "")
chk("volumen 3D: libreria y prompt lo explican (elip, sim, resta, ejemplo) y la plantilla lo usa", "function volumenPorPartes" in lib and "volumenPorPartes," in lib and "S3D.volumenPorPartes" in p and "sim:true" in p and "elip:" in p)
chk("usar solo volumenPorPartes cuenta como usar la caja", PL.falta_s3d(ped, "<html>S3D.volumenPorPartes([]) THREE</html>") == [])
_pd = PL.pista_3d_html("hazme un tanque 3d en una pagina web", "x.html"); _po = PL.pista_3d_html("hazme un elefante 3d en una pagina web", "x.html")
chk("objetos duros: herramientas propias en libreria y prompt (caja, cilindro, rueda, oruga, girar)", all(f"function {n}" in lib for n in ("caja", "cilindro", "rueda", "oruga", "girar")) and "S3D.oruga" in _pd and "S3D.caja" in _pd)
chk("tanque/casa/robot cargan SOLO el juego duro; animales y gelatina el organico", PL.es_objeto_duro("hazme un tanque 3d") and PL.es_objeto_duro("una casa 3d") and PL.es_objeto_duro("un robot 3d")
    and not PL.es_objeto_duro("un elefante 3d") and not PL.es_objeto_duro("un perro de gelatina") and "OBJETOS DUROS" in _pd and "S3D.volumenPorPartes(partes" not in _pd and "OBJETOS DUROS" not in _po)
chk("el juego duro no pasa de 1.20x el organico (no se cargan las dos cajas; el duro suma loft/ala/proporciones/montar/carenado)", len(_pd) < len(_po) * 1.20)
chk("recordatorio duro nombra caja/cilindro", "S3D.caja" in PL.recordatorio_s3d("hazme un tanque 3d en una pagina web") and "volumenPorPartes" in PL.recordatorio_s3d(ped))
chk("piel: material y aviso para animales", "_pielMat" in lib and "'piel'" in p)
_qt = "Crea una pagina web de un solo archivo con un tanque de guerra 3D realista, usando three.js. Que se pueda girar con el mouse. No other libraries, single file."
chk("el prompt del tanque (con 'mouse' y 'mesa') carga el juego duro", PL.es_objeto_duro(_qt) and not PL.es_objeto_duro("un perro 3d de gelatina que se arrastra con el mouse"))
import aclaraciones as _ACL
chk("una pagina 3d de un objeto ya no pregunta 'como se juega'; un juego 3d si", _ACL.tipo_pedido(_qt) != "juego" and _ACL.tipo_pedido("hazme un juego 3d de naves") == "juego")
_pag = PL.inyectar_s3d('<html><head></head><body><script type="module">\nimport * as THREE from \'three\';\nconst E = S3D.escena({});\nconst x = 1;\n</script></body></html>')
_pe = PL.prompt_edicion("sube x", "a.html", _pag)
chk("ojos/edicion: el modelo NO recibe la libreria S3D (miles de tokens menos) pero si la pagina", len(_pe) < len(_pag) / 3 and "const x = 1;" in _pe and "SOVNODE3D v1" not in _pe and "omitida aqui" in _pe)
_nuevo, _fall = PL.aplicar_parches(_pag, [("const x = 1;", "const x = 2;")])
chk("un parche escrito viendo la pagina sin libreria se aplica al archivo real y conserva la libreria", not _fall and "const x = 2;" in _nuevo and _nuevo.count("SOVNODE3D v1") == 1)
chk("ojos: la pista 3d sin guia de modelado es mas corta", len(PL.pista_3d_html("hazme un tanque 3d", "x.html", guia=False)) < len(PL.pista_3d_html("hazme un tanque 3d", "x.html")))
chk("siluetas/loft: libreria y prompt duro los explican (plano tecnico, ejemplo de caza, torreta con sobre)", "function loft" in lib and "function desdeSiluetas" in lib and "S3D.desdeSiluetas" in _pd and "S3D.loft" in _pd and "TORRETA" in _pd and "S3D.desdeSiluetas" not in _po)
open("tests_s3d_salida.html", "w", encoding="utf-8").write(h)

# --- S3D.ala (29-nov): la libreria la trae y el prompt duro la explica (el ala izquierda faltaba por armarla a mano) ---
_okl = "function ala(" in PL.libreria_s3d()
_okp = "S3D.ala(" in PL.API_S3D_DURO and "scale=-1" in PL.API_S3D_DURO
print(("OK    " if _okl and _okp else "FALLO ") + "ala: libreria la trae y el prompt duro la explica (sin espejo a mano)")
ok = ok and _okl and _okp
# --- S3D.montar / carenado / calidad / sombra (29-nov) y lista de defectos para Ojos ---
_lib = PL.libreria_s3d()
_a = all(("function %s(" % f) in _lib for f in ("montar", "carenado", "calidad", "sombraContacto", "reparar"))
_b = "S3D.montar(" in PL.API_S3D_DURO and "S3D.carenado(" in PL.API_S3D_DURO
_t = PL.texto_calidad({"tamano": 3.2, "reparadasDetalle": [{"bajo": 0.33, "tam": [1, 0.1, 0.1], "centro": [0.5, 0.9, 0]}], "duplicados": 1, "asimetria": 0.2})
_c = ("FLOTABAN" in _t and "DUPLICADA" in _t and "desparejos" in _t and "S3D.montar" in _t)
_d = PL.texto_calidad(None) == "" and PL.texto_calidad({"tamano": 3, "duplicados": 0, "asimetria": 0.01}) == "" and PL.texto_calidad({"tamano": 3, "reparadasDetalle": [{"bajo": 0.01}]}) == ""
for _n, _v in (("montar/carenado/calidad/sombra/reparar estan en la libreria", _a), ("el prompt duro explica montar y carenado", _b), ("texto_calidad lista flotantes, duplicados y asimetria", _c), ("texto_calidad calla si no hay defectos o son minimos", _d)):
    print(("OK    " if _v else "FALLO ") + _n); ok = ok and _v
# --- piezas sueltas, forma del cuerpo y 2a vuelta gratis (29-nov) ---
_sj = "sueltasDetalle" in PL.libreria_s3d() and "out.cuerpo" in PL.libreria_s3d() and "'abajo'" in PL.libreria_s3d()
_h = "Hazme un modelo 3D realista de un helicoptero"
_t2 = PL.texto_calidad({"tamano": 8.5, "sueltasDetalle": [{"hueco": 0.21, "tam": [0.06, 0.5, 0.07], "centro": [6.3, 1.0, 0.3]}], "cuerpo": {"largo": 4.2, "ancho": 0.8, "alto": 0.3}}, False, _h)
_cc = "SUELTAS" in _t2 and "CUERPO PRINCIPAL" in _t2
_dd = PL.alertas_cuerpo(_h, {"largo": 4.2, "ancho": 0.8, "alto": 0.58}) == [] and PL.alertas_cuerpo("nada", {"largo": 1, "ancho": 1, "alto": 1}) == []
_oo = open(os.path.join("src", "core", "orchestrator.py"), encoding="utf-8").read()
_vv = "segunda vuelta gratis" in _oo and '"SOVNODE_OJOS_VUELTAS"' in _oo
for _n, _v in (("libreria: sueltas, cuerpo y montar abajo", _sj), ("texto_calidad avisa de sueltas y de cuerpo plano", _cc), ("alertas_cuerpo: calla en lo normal y en tipos sin tabla", _dd), ("orquestador: 2a vuelta gratis de medicion", _vv)):
    print(("OK    " if _v else "FALLO ") + _n); ok = ok and _v
# --- unir sueltos (29-nov): la libreria acerca grupos desconectados y Ojos recibe el aviso ---
_u1 = "function unirSueltos(" in PL.libreria_s3d() and "unidosDetalle" in PL.libreria_s3d()
_u2 = "DESCONECTADOS" in PL.texto_calidad({"tamano": 7.4, "unidosDetalle": [{"piezas": 2, "tam": [0.5, 0.6, 0.1], "centro": [-4.7, 0.7, 0], "hueco": 2.59}]})
_u3 = PL.texto_calidad({"tamano": 7.4, "unidosDetalle": [{"piezas": 1, "tam": [0.1, 0.1, 0.1], "centro": [0, 0, 0], "hueco": 0.02}]}) == ""
for _n, _v in (("libreria: unirSueltos", _u1), ("texto_calidad avisa de grupos desconectados", _u2), ("texto_calidad calla con huecos minimos", _u3)):
    print(("OK    " if _v else "FALLO ") + _n); ok = ok and _v
print("\nTODO OK" if ok else "\nHAY FALLAS"); sys.exit(0 if ok else 1)
