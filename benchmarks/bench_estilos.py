# -*- coding: utf-8 -*-
import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ)  # vive en benchmarks/ pero corre desde la raiz del proyecto
"""
bench_estilos.py -- Experimento: ¿una guia de estilo tipo DESIGN.md (VoltAgent/awesome-design-md) mejora las paginas que genera Haiku?  (3-dic-2026)

Como funciona (todo lo puedes revisar en este archivo):
  1. TU descargas el repositorio (git clone https://github.com/VoltAgent/awesome-design-md) o solo las carpetas que quieras.
     Este script NO baja nada de internet: lee los DESIGN.md de la carpeta que le digas.
  2. Comprime cada DESIGN.md a ~1.600 caracteres con reglas fijas (sin modelo): tema, paleta con hex, tipografia, componentes, que hacer/evitar, espaciado.
  3. Genera las MISMAS paginas con Haiku SIN guia y CON cada guia (el prompt le pide usar el lenguaje visual, no copiar marcas ni logos).
  4. Arma comparar.html: cada pagina de un mismo pedido aparece con una letra al azar (A, B, C...). Tu eliges la mejor de cada pedido
     y al final pulsas "Revelar": ahi ves cuantas victorias tuvo cada condicion. A CIEGAS: el nombre del estilo no se ve hasta revelar.
  5. Ademas mide algo objetivo: cuantos de los colores hex de la guia aparecen en la pagina (si es 0, el modelo ignoro la guia).

  python bench_estilos.py --repo C:\\ruta\\awesome-design-md --estilos linear,vercel,notion,stripe,supabase --dry      # $0: comprueba que todo se conecta
  python bench_estilos.py --repo C:\\ruta\\awesome-design-md --estilos linear,vercel,notion --paginas 3 --si         # gasta dinero real (se avisa antes)
  python bench_estilos.py --repo ... --estilos linear --solo-comprimir                                              # solo muestra la guia comprimida

Costo estimado: ~ $0,003 por pagina con Haiku. 6 pedidos x (sin guia + 5 estilos) = 36 paginas = ~ $0,10-0,15.
Limites honestos: 1 pagina por condicion y pedido (el modelo varia entre corridas); el juez eres tu; la guia comprimida pierde detalle del original.
Licencia: el repo es MIT, pero las marcas no lo son. Esto es un experimento interno: no se publica nada ni se pide "hazlo como <marca>".
"""
import os, sys, re, json, time, random, base64, html as _html

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _d in ("", "src", "src/core", "src/tools"):
    _p = os.path.join(AQUI, _d)
    if _p not in sys.path:
        sys.path.insert(0, _p)

MODELO = "claude-haiku-5-5"
MAX_GUIA = 2400

PEDIDOS = [
    ("panaderia", "Una pagina de aterrizaje para una panaderia artesanal llamada Horno 9, con menu, horarios y contacto."),
    ("finanzas", "Un panel de control (dashboard) para una app de finanzas personales, con tarjetas de resumen, un grafico simple en SVG y una tabla de movimientos."),
    ("portafolio", "Un portafolio personal para un desarrollador web junior, con proyectos, habilidades y un formulario de contacto."),
    ("precios", "Una pagina de precios con 3 planes para un software de gestion de tareas, con tabla comparativa y preguntas frecuentes."),
    ("docs", "Una pagina de documentacion tecnica para una API ficticia, con barra lateral, ejemplos de codigo y un buscador."),
    ("tienda", "Una tienda en linea de una sola pagina para audifonos, con grilla de productos y un carrito simple."),
]

SYSTEM_BASE = ("Eres un disenador y programador web experto. Escribes UNA pagina web completa en un solo archivo HTML (CSS y JS dentro), "
               "responsive (se ve bien en celular y en computador), accesible, con textos reales en espanol (nada de lorem ipsum) y sin dependencias externas "
               "salvo Google Fonts si hace falta. Responde SOLO con el archivo dentro de un bloque ```html.")
SYSTEM_GUIA = ("\n\nGUIA DE ESTILO (usala como lenguaje visual de la pagina: paleta, tipografia, forma de botones y tarjetas, espaciado, tono). "
               "Aplicala con criterio; NO copies logos, nombres ni textos de ninguna marca.\n")


# ---------------------------------------------------------------- 1) leer y comprimir DESIGN.md
def buscar_guias(repo: str, nombres: list) -> dict:
    """{nombre: ruta del DESIGN.md}: busca archivos llamados DESIGN.md cuya carpeta (en cualquier nivel) contenga el nombre."""
    todos = []
    for d, dirs, files in os.walk(repo):
        dirs[:] = [x for x in dirs if x not in (".git", "node_modules")]
        for f in files:
            if f.lower() == "design.md":
                todos.append(os.path.join(d, f))
    res = {}
    for n in nombres:
        cand = [p for p in todos if n.lower() in os.path.relpath(p, repo).lower().replace("\\", "/").split("/design.md")[0].lower() or n.lower() in p.lower()]
        cand.sort(key=lambda p: len(p))
        if cand:
            res[n] = cand[0]
    return res


def _secciones(md: str) -> list:
    out, tit, cuerpo = [], "", []
    for l in md.splitlines():
        m = re.match(r"^#{1,3}\s+(.*)", l)
        if m:
            if tit or cuerpo:
                out.append((tit, cuerpo))
            tit, cuerpo = m.group(1).strip(), []
        else:
            cuerpo.append(l)
    out.append((tit, cuerpo))
    return out


def _limpia(l: str) -> str:
    if l.strip().startswith("|"):   # fila de tabla: "| Accent | #5E6AD2 | boton |" -> "Accent #5E6AD2 boton"
        l = " ".join(c.strip() for c in l.strip().strip("|").split("|") if c.strip())
    l = re.sub(r"\s+", " ", l.strip())
    l = re.sub(r"[*_`]{1,3}", "", l)
    return l[:150]


# (palabras del titulo, etiqueta, maximo de lineas) en orden de prioridad
REGLAS = [(("theme", "atmosphere", "visual"), "Tema", 3), (("color", "palette"), "Colores", 16), (("typograph", "font"), "Tipografia", 10),
          (("component", "button", "styling"), "Componentes", 9), (("do's", "dos and", "don't", "dont"), "Hacer/evitar", 8),
          (("layout", "spacing", "grid"), "Espaciado", 6), (("depth", "elevation", "shadow"), "Sombras", 3)]


def _comprimir_secciones(md: str, max_chars: int = MAX_GUIA) -> str:
    secs = _secciones(md)
    partes = []
    for claves, etiqueta, tope in REGLAS:
        for tit, cuerpo in secs:
            if tit and any(c in tit.lower() for c in claves):
                lineas = [_limpia(l) for l in cuerpo if l.strip() and not re.match(r"^\s*\|?\s*[-:| ]+\|?\s*$", l)]
                lineas = [l for l in lineas if not re.fullmatch(r"(?i)(name|nombre|token|color)\s+(hex|value|valor)\b.*", l)]   # encabezados de tabla
                # primero lo que tiene datos concretos (hex, px, rem, nombres de fuente); luego lo demas
                con_dato = [l for l in lineas if re.search(r"#[0-9a-fA-F]{3,8}\b|\d+\s?(px|rem|em|%)|font|Inter|Geist|Sans|Serif|Mono", l)]
                resto = [l for l in lineas if l not in con_dato]
                elegidas = (con_dato + resto)[:tope] if etiqueta != "Tema" else lineas[:tope]
                if elegidas:
                    partes.append((etiqueta, elegidas))
                break
    texto = ""
    for etiqueta, lineas in partes:
        bloque = "%s:\n" % etiqueta + "\n".join("- " + l.lstrip("-* ").strip() for l in lineas) + "\n"
        if len(texto) + len(bloque) <= max_chars:
            texto += bloque
        else:   # entra recortado, linea por linea, mientras quepa
            texto += "%s:\n" % etiqueta if len(texto) + len(etiqueta) + 3 < max_chars else ""
            for l in lineas:
                if len(texto) + len(l) + 3 > max_chars:
                    break
                texto += "- " + l.lstrip("-* ").strip() + "\n"
    return texto.strip()


def _front_matter(md: str):
    """(dict, cuerpo): el DESIGN.md real empieza con un bloque YAML entre --- (colors, typography, rounded, spacing, components)."""
    if not md.lstrip().startswith("---"):
        return None, md
    partes = md.lstrip().split("\n---", 2)
    if len(partes) < 2:
        return None, md
    yaml = partes[0].lstrip("-").strip("\n")
    cuerpo = md.lstrip()[len(partes[0]) + 4:]
    top, cur_top, cur_item = {}, None, None
    for l in yaml.splitlines():
        if not l.strip() or l.strip().startswith("#"):
            continue
        ind = len(l) - len(l.lstrip())
        m = re.match(r"^\s*([\w.-]+):\s*(.*)$", l)
        if not m:
            continue
        k, v = m.group(1), m.group(2).strip().strip('"').strip("'")
        if ind == 0:
            top[k] = {"_v": v, "items": {}}; cur_top, cur_item = k, None
        elif ind <= 2 and cur_top:
            if v:
                top[cur_top]["items"][k] = v; cur_item = None
            else:
                top[cur_top]["items"][k] = {}; cur_item = k
        elif cur_top and cur_item is not None and isinstance(top[cur_top]["items"].get(cur_item), dict):
            top[cur_top]["items"][cur_item][k] = v
    return top, cuerpo


def comprimir(md: str, max_chars: int = MAX_GUIA) -> str:
    """Guia corta con lo MAS util: descripcion, colores (hex), tipografia, radios, espaciado, 3-4 componentes resueltos y reglas de 'Hacer / No hacer'.
    Si el archivo no trae el bloque YAML, se usa el metodo por secciones."""
    fm, cuerpo = _front_matter(md)
    if not fm or "colors" not in fm:
        return _comprimir_secciones(md, max_chars)
    cols = fm["colors"]["items"]
    rad = {k: v for k, v in fm.get("rounded", {"items": {}})["items"].items() if isinstance(v, str)}
    esp = {k: v for k, v in fm.get("spacing", {"items": {}})["items"].items() if isinstance(v, str)}

    def res(v):   # {colors.primary} -> #5e6ad2 ; {rounded.md} -> 8px
        def f(m):
            grupo, nom = m.group(1), m.group(2)
            if grupo == "colors":
                return str(cols.get(nom, m.group(0)))
            if grupo == "rounded":
                return str(rad.get(nom, m.group(0)))
            if grupo == "spacing":
                return str(esp.get(nom, m.group(0)))
            if grupo == "typography":
                return nom
            return m.group(0)
        out = re.sub(r"\{(\w+)\.([\w-]+)\}", f, str(v))
        return re.sub(r"(#[0-9a-fA-F]{3,8}) \(\1\)", r"\1", out)
    partes = []
    desc = re.sub(r"\s+", " ", fm.get("description", {"_v": ""})["_v"])[:330]
    if desc:
        partes.append(("Tema", desc))
    solo = {k: v for k, v in cols.items() if isinstance(v, str) and v.startswith("#")}
    if solo:
        partes.append(("Colores", "; ".join("%s %s" % (k, v) for k, v in list(solo.items())[:24])))
    tipo = fm.get("typography", {"items": {}})["items"]
    fams = []
    for t in tipo.values():
        if isinstance(t, dict) and t.get("fontFamily") and t["fontFamily"] not in fams:
            fams.append(t["fontFamily"])
    niveles = []
    for k, t in tipo.items():
        if isinstance(t, dict) and any(x in k for x in ("display-xl", "display-lg", "headline", "title", "body", "button", "caption")) and len(niveles) < 7:
            niveles.append("%s %s/%s" % (k, t.get("fontSize", "?"), t.get("fontWeight", "?")))
    if fams or niveles:
        partes.append(("Tipografia", ("fuentes: " + ", ".join(fams[:3]) + ". " if fams else "") + "; ".join(niveles)))
    if rad:
        partes.append(("Radios", "; ".join("%s %s" % (k, v) for k, v in list(rad.items())[:8])))
    if esp:
        partes.append(("Espaciado", "; ".join("%s %s" % (k, v) for k, v in list(esp.items())[:9])))
    comp = fm.get("components", {"items": {}})["items"]
    comps = []
    for pref in ("button-primary", "button-secondary", "card", "input", "nav"):
        nom = next((k for k in comp if k == pref or k.startswith(pref)), None)
        if nom and isinstance(comp[nom], dict):
            comps.append("%s: %s" % (nom, ", ".join("%s %s" % (a, res(b)) for a, b in comp[nom].items() if a in ("backgroundColor", "textColor", "rounded", "padding", "height", "border"))))
    if comps:
        partes.append(("Componentes", " | ".join(comps)))
    reglas = []
    for etiqueta, patron in (("Hacer", r"^###\s+Do\s*$"), ("No hacer", r"^###\s+Don'?t\s*$")):
        m = re.search(patron + r"(.*?)(?=^#{1,3}\s|\Z)", cuerpo, re.S | re.M)
        if m:
            bl = [re.sub(r"\s+", " ", re.sub(r"[`*]", "", b.strip()[1:].strip()))[:130] for b in m.group(1).splitlines() if b.strip().startswith("-")][:5]
            bl = [res(b) for b in bl]
            if bl:
                reglas.append("%s: %s" % (etiqueta, " / ".join(bl)))
    if reglas:
        partes.append(("Reglas", "\n".join(reglas)))
    texto = ""
    for etiqueta, contenido in partes:
        bloque = "%s: %s\n" % (etiqueta, contenido)
        if len(texto) + len(bloque) <= max_chars:
            texto += bloque
        elif len(texto) + 120 < max_chars:   # entra recortado
            texto += (bloque[:max_chars - len(texto) - 4].rstrip() + " ...\n")
    return texto.strip()


def hex_de(texto: str) -> list:
    vistos, out = set(), []
    for h in re.findall(r"#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b", texto):
        k = h.lower()
        if k not in vistos:
            vistos.add(k); out.append(k)
    return out


def uso_paleta(pagina: str, guia: str) -> float:
    hs = hex_de(guia)
    if not hs:
        return -1.0
    p = pagina.lower()
    return sum(1 for h in hs if h in p) / len(hs)


# ---------------------------------------------------------------- 2) generar
def extraer_html(t: str) -> str:
    m = re.search(r"```html\s*\n(.*?)```", t, re.S) or re.search(r"```\s*\n(<!DOCTYPE.*?)```", t, re.S | re.I)
    if m:
        return m.group(1).strip()
    m = re.search(r"(<!DOCTYPE html.*</html>)", t, re.S | re.I) or re.search(r"(<html.*</html>)", t, re.S | re.I)
    return (m.group(1) if m else t).strip()


def _falsa(system, mensajes, mx):
    guia = "GUIA DE ESTILO" in system
    col = "#112233" if guia else "#999999"
    pagina = "<!DOCTYPE html><html><head><meta charset='utf-8'><title>x</title><style>body{background:%s;font-family:sans-serif}</style></head><body><h1>Pagina de prueba</h1></body></html>" % col
    return "```html\n%s\n```" % pagina, {"input_tokens": len(system) // 4, "output_tokens": 120}, "end_turn"


def main(argv):
    def arg(n, d):
        return type(d)(argv[argv.index(n) + 1]) if n in argv else d
    repo = arg("--repo", "")
    estilos = [x.strip() for x in arg("--estilos", "linear,vercel,notion,stripe,supabase").split(",") if x.strip()]
    n_pag = max(1, min(len(PEDIDOS), arg("--paginas", len(PEDIDOS))))
    dry = "--dry" in argv
    semilla = arg("--semilla", 7)
    max_tok = arg("--max-tokens", 12000)   # techo de salida por pagina; si una pagina sale "HTML CORTADO" llego a este techo
    if not repo or not os.path.isdir(repo):
        print("Falta --repo con la carpeta donde clonaste awesome-design-md.\n  git clone https://github.com/VoltAgent/awesome-design-md\n  python bench_estilos.py --repo awesome-design-md --estilos linear,vercel,notion --dry"); return 2
    guias_ruta = buscar_guias(repo, estilos)
    faltan = [e for e in estilos if e not in guias_ruta]
    if faltan:
        print("No encontre DESIGN.md para: %s" % ", ".join(faltan))
    if not guias_ruta:
        print("Ningun estilo encontrado. Ejemplos de lo que hay en la carpeta:")
        n = 0
        for d, _dirs, files in os.walk(repo):
            if any(f.lower() == "design.md" for f in files) and n < 30:
                print("   ", os.path.relpath(d, repo)); n += 1
        return 2
    guias = {}
    for e, ruta in guias_ruta.items():
        guias[e] = comprimir(open(ruta, encoding="utf-8", errors="replace").read())
        print("estilo %-12s %s -> guia comprimida %d car., %d colores hex" % (e, os.path.relpath(ruta, repo), len(guias[e]), len(hex_de(guias[e]))))
    if "--solo-comprimir" in argv:
        for e, g in guias.items():
            print("\n===== %s =====\n%s" % (e, g))
        return 0
    condiciones = ["sin"] + list(guias)
    pedidos = PEDIDOS[:n_pag]
    total = len(pedidos) * len(condiciones)
    print("\nPaginas a generar: %d pedidos x %d condiciones = %d  (costo estimado ~ $%.2f)  modelo: %s" % (len(pedidos), len(condiciones), total, total * 0.003, "SIMULADO" if dry else MODELO))
    if dry:
        llamar = lambda s, m, mx: _falsa(s, m, mx)
        costo = lambda u: 0.0
    else:
        import bench_web as B
        key = B._clave()
        if not key:
            print("No encontre la clave de API (ni ANTHROPIC_API_KEY ni la guardada por SovNode)."); return 2
        llamar = lambda s, m, mx: B.llamar_una(key, MODELO, s, m, mx)
        costo = lambda u: B.costo(MODELO, u)
        if "--si" not in argv:
            print(">>> EMPIEZA en 10 segundos (gasta dinero real). Ctrl+C cancela.", flush=True); time.sleep(10)
    out = os.path.join(AQUI, "benchmark_out", "estilos_" + ("dry_" if dry else "") + time.strftime("%Y%m%d_%H%M%S"))
    os.makedirs(os.path.join(out, "paginas"), exist_ok=True)
    rnd = random.Random(semilla)
    clave, filas, total_costo = {}, [], 0.0
    for pid, texto in pedidos:
        orden = condiciones[:]
        rnd.shuffle(orden)
        letras = "ABCDEFGHIJ"[:len(orden)]
        for letra, cond in zip(letras, orden):
            system = SYSTEM_BASE + ((SYSTEM_GUIA + guias[cond]) if cond != "sin" else "")
            t0 = time.time()
            try:
                r = llamar(system, [{"role": "user", "content": texto}], max_tok)
                txt, u = r[0], r[1]
            except Exception as ex:
                print("[%s %s] ERROR: %s" % (pid, cond, str(ex)[:150])); continue
            pagina = extraer_html(txt)
            nombre = "%s_%s.html" % (pid, letra)
            open(os.path.join(out, "paginas", nombre), "w", encoding="utf-8").write(pagina)
            c = costo(u); total_costo += c
            up = uso_paleta(pagina, guias.get(cond, ""))
            filas.append({"pedido": pid, "condicion": cond, "letra": letra, "archivo": nombre, "car": len(pagina), "costo": round(c, 5), "salida": int(u.get("output_tokens", 0)),
                          "uso_paleta": None if up < 0 else round(up, 2), "seg": round(time.time() - t0, 1), "cierra_html": "</html>" in pagina.lower()})
            clave[nombre] = cond
            print("[%-10s %-9s -> %s] %6d car  $%.4f  paleta usada: %s%s" % (pid, cond, letra, len(pagina), c, "-" if up < 0 else "%d%%" % int(up * 100), "" if "</html>" in pagina.lower() else "  (HTML CORTADO)"), flush=True)
    json.dump({"filas": filas, "clave": clave, "guias": guias}, open(os.path.join(out, "resultados.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    _comparador(out, pedidos, filas, clave, condiciones)
    # reporte objetivo (lo que NO depende de tu gusto)
    lin = ["# Experimento de estilos (guia tipo DESIGN.md)\n", "| condicion | paginas | HTML completo | chars promedio | costo promedio | paleta de la guia usada |", "|---|---|---|---|---|---|"]
    for c in condiciones:
        fs = [f for f in filas if f["condicion"] == c]
        if not fs:
            continue
        ups = [f["uso_paleta"] for f in fs if f["uso_paleta"] is not None]
        lin.append("| %s | %d | %d/%d | %d | $%.4f | %s |" % (c, len(fs), sum(1 for f in fs if f["cierra_html"]), len(fs), sum(f["car"] for f in fs) // len(fs),
                                                              sum(f["costo"] for f in fs) / len(fs), ("%d%%" % int(100 * sum(ups) / len(ups))) if ups else "-"))
    lin += ["", "Costo total: $%.4f." % total_costo, "La CALIDAD visual la decides tu en comparar.html (a ciegas). 'paleta usada' = fraccion de los colores hex de la guia que aparecen en la pagina.",
            "Honestidad: 1 pagina por condicion y pedido; con tan pocas muestras, una victoria de diferencia es ruido."]
    open(os.path.join(out, "REPORTE.md"), "w", encoding="utf-8").write("\n".join(lin) + "\n")
    print("\n" + "\n".join(lin[2:3 + len(condiciones)]))
    print("\nAbre esto en tu navegador y elige a ciegas:  " + os.path.join(out, "comparar.html"))
    return 0


# ---------------------------------------------------------------- 3) comparador a ciegas
def _comparador(out, pedidos, filas, clave, condiciones):
    por_pedido = {}
    for f in filas:
        por_pedido.setdefault(f["pedido"], []).append(f)
    bloques = []
    for pid, texto in pedidos:
        fs = sorted(por_pedido.get(pid, []), key=lambda f: f["letra"])
        if not fs:
            continue
        cel = "".join('<figure><figcaption>%s</figcaption><iframe src="paginas/%s" loading="lazy"></iframe></figure>' % (f["letra"], f["archivo"]) for f in fs)
        opts = '<option value="">- elige la mejor -</option>' + "".join('<option value="%s">%s</option>' % (f["archivo"], f["letra"]) for f in fs)
        bloques.append('<section><h2>%s</h2><p class="pedido">%s</p><div class="grid">%s</div><label>La mejor: <select data-pedido="%s">%s</select></label></section>'
                       % (_html.escape(pid), _html.escape(texto), cel, pid, opts))
    clave_b64 = base64.b64encode(json.dumps(clave).encode()).decode()
    pagina = """<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Comparar estilos a ciegas</title>
<style>:root{color-scheme:light dark;--bg:#fff;--fg:#1a1a1a;--bd:#ccc}@media(prefers-color-scheme:dark){:root{--bg:#161616;--fg:#eee;--bd:#444}}
body{font-family:system-ui,sans-serif;margin:0;padding:16px;background:var(--bg);color:var(--fg)}h1{font-size:1.3rem}section{border-top:2px solid var(--bd);padding:16px 0}
.pedido{opacity:.8}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(420px,1fr));gap:12px}figure{margin:0}figcaption{font-weight:700;padding:4px 0}
iframe{width:100%;height:520px;border:1px solid var(--bd);background:#fff}select,button{font-size:1rem;padding:6px 10px}#res{white-space:pre-wrap;font-family:ui-monospace,monospace;margin-top:16px}</style></head><body>
<h1>Comparar a ciegas</h1><p>Cada pedido tiene varias paginas con una letra al azar. Abre cada una, desplazate, mira el celular (achica la ventana) y elige la mejor. Al final, pulsa <b>Revelar</b>.</p>
__BLOQUES__<p><button id="rev">Revelar resultado</button></p><div id="res"></div>
<script>var CLAVE=JSON.parse(atob("__CLAVE__"));
document.getElementById("rev").onclick=function(){var v={},n=0;document.querySelectorAll("select[data-pedido]").forEach(function(s){if(s.value){var c=CLAVE[s.value];v[c]=(v[c]||0)+1;n++}});
var t="Pedidos juzgados: "+n+"\\n\\n";Object.keys(v).sort(function(a,b){return v[b]-v[a]}).forEach(function(c){t+=(c==="sin"?"SIN guia":"estilo "+c)+": "+v[c]+" victoria(s)\\n"});
if(!n)t="Elige al menos una pagina.";document.getElementById("res").textContent=t};</script></body></html>""".replace("__BLOQUES__", "\n".join(bloques)).replace("__CLAVE__", clave_b64)
    open(os.path.join(out, "comparar.html"), "w", encoding="utf-8").write(pagina)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
