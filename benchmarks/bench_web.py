# -*- coding: utf-8 -*-
import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ)  # vive en benchmarks/ pero corre desde la raiz del proyecto
"""
bench_web.py -- ¿que tan buenas salen las paginas web de SovNode y cuanto cuestan?  (creado 2026-11-29)

DOS pasos, para que cada uno corra donde puede:

  1) GENERAR (tu PC; usa tu clave de API; NO necesita navegador):
        python bench_web.py generar                      # 5 pedidos x 3 configuraciones (~15 llamadas)
        python bench_web.py generar --n 2                # repite cada pedido 2 veces
        python bench_web.py generar --config haiku_guia  # una sola configuracion
        python bench_web.py generar --solo tienda,landing
     Guarda en benchmark_web_out/<fecha>/: cada pagina .html + gastos.json (tokens, costo, tiempo).

  2) MEDIR (gratis, sin API; necesita Playwright: pip install playwright  &&  playwright install chromium):
        python bench_web.py medir benchmark_web_out/<fecha>
     Abre cada pagina en un Chromium escondido (escritorio 1280x800 y celular 390x844), la mide y
     escribe resultados.json + capturas .png + una tabla por configuracion.

CONFIGURACIONES (que se compara):
  haiku_guia   Haiku 5.5 + las guias de calidad/estilo de SovNode (lo que SovNode hace hoy)
  haiku_base   Haiku 5.5 con SOLO el prompt base (sin guias)  -> mide si las guias ayudan
  sonnet_guia  Sonnet 5.5 + guias                              -> referencia de "buena calidad"
  (opcional) --config opus_guia  Opus 5.5 + guias              -> techo

LA NOTA (0-100) es MIA, no esta validada contra humanos: son comprobaciones automaticas baratas.
Sirve para COMPARAR configuraciones entre si, no como verdad absoluta. No mide gusto estetico.
"""
import os, sys, re, json, time, argparse, datetime, urllib.request, urllib.error

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(AQUI, "src"), os.path.join(AQUI, "src", "core"), os.path.join(AQUI, "src", "tools")]

PRECIOS = {"claude-haiku-5-5": (0.10, 0.50), "claude-sonnet-5-5": (2.0, 10.0), "claude-opus-5-5": (4.0, 20.0)}
CONFIGS = {
    "haiku_guia": ("claude-haiku-5-5", True),
    "haiku_base": ("claude-haiku-5-5", False),
    "sonnet_guia": ("claude-sonnet-5-5", True),
    "opus_guia": ("claude-opus-5-5", True),
    "haiku_corta": ("claude-haiku-5-5", "corta"),   # guias + limite de tamano (palanca de costo: menos tokens de salida)
    "haiku_diseno": ("claude-haiku-5-5", "diseno"), # guias + SISTEMA DE DISENO + ilustraciones SVG (palanca de calidad visual)
}
DEFAULT_CONFIGS = ["haiku_corta", "haiku_diseno"]   # solo Haiku por defecto (Sonnet cuesta ~20x: pedir con --config)
TAMANO_ES = ("\n\n[TAMANO] La pagina completa debe caber en unas 400-550 lineas: CSS compacto (variables CSS, clases reutilizables, "
             "sin repetir estilos), 4-6 secciones, JavaScript corto y solo lo necesario. En el PLAN, junto a cada seccion, "
             "escribe su PRESUPUESTO de lineas (p. ej. 'hero 40, productos 120...') con total maximo 550, y respetalo al escribir. "
             "Mejor pulida y corta que larga: debe terminar SIEMPRE con </html>.")
DISENO_ES = ("""

[DISENO] Sistema de diseno OBLIGATORIO (defínelo en variables CSS en :root y reutilizalo en toda la pagina):
- PALETA: 1 color de marca + 1 de acento + neutros (fondo claro #fafafa con texto #1a1a1a, o fondo oscuro #0f1115 con texto #e8e8ea). Elige la paleta segun el negocio (ropa: negro+coral; restaurante: terracota+crema+verde hoja; fotografia: oscuro+dorado; finanzas: azul profundo+menta; academia: indigo+amarillo). Contraste de texto >= 4.5:1, nunca texto claro sobre fondo claro.
- TIPOGRAFIA: fuentes del sistema (system-ui, 'Segoe UI', sans-serif; Georgia para titulos elegantes). h1 clamp(2.2rem,5vw,3.6rem) peso 800, h2 2rem, texto 1rem con line-height 1.6, parrafos de max 65ch.
- ESPACIADO: contenedor max-width 1100px centrado, secciones con padding 72px 0 (40px en celular), gap 24px en rejillas. Mucho aire.
- COMPONENTES: tarjetas con radius 16px y sombra suave (0 8px 24px rgba(0,0,0,.08)) que suben 4px al pasar el mouse; botones con relleno de marca, hover mas oscuro y :focus-visible; chips para filtros; cabecera sticky con logo y menu (en celular el menu pasa a un boton).
- HERO: titular grande + subtitulo + 1-2 botones + una ILUSTRACION SVG grande a un lado (debajo en celular), con fondo en degradado sutil.
- IMAGENES: NO uses fotos ni emojis. Dibuja ilustraciones y fondos en SVG inline: formas geometricas, patrones (puntos, olas, circulos), iconos simples de trazo 2px, siluetas del producto con 2-3 formas y degradado propio. Reutiliza con <symbol> y <use> para ahorrar lineas. Cada tarjeta de producto/plato/curso/foto lleva su ilustracion SVG distinta.
- SECCIONES segun el tipo: tienda = hero, categorias, rejilla de productos (ilustracion, nombre, precio, boton), beneficios, resenas de ejemplo, contacto, pie. Restaurante = hero, menu por categorias, horarios, ubicacion (mapa dibujado en SVG), reservas, pie. Portafolio = hero, galeria en mosaico, sobre mi con cifras, servicios, contacto. Landing de app = hero con telefono dibujado en SVG, 3 beneficios con iconos, 3 planes de precio (uno destacado), preguntas frecuentes en acordeon, llamada final. Academia = hero, filtros por categoria, tarjetas de curso con nivel/duracion/precio, instructores, registro.
- DETALLES QUE SE NOTAN: aparicion suave al hacer scroll (IntersectionObserver: opacidad + translateY), transiciones de .2s, mensaje de exito visible al enviar formularios o agregar al carrito, estados vacios y de error con texto claro.
- TAMANO: 500-650 lineas en total; en el PLAN da un presupuesto de lineas por seccion. Debe terminar SIEMPRE con </html>.""")
MAX_CONTINUACIONES = 2
CONTINUAR_ES = ("Tu respuesta anterior se corto por el limite de longitud. Continua EXACTAMENTE desde la ultima palabra que escribiste, "
                "sin repetir nada y sin abrir otro bloque ```html (ya estas dentro del codigo). Termina la pagina con </html>, cierra el bloque ``` "
                "y escribe el RESUMEN FINAL corto.")

PEDIDOS = {
    "tienda": "Hazme una pagina web para una tienda online de ropa, con catalogo de productos, carrito de compras que funcione y contacto.",
    "restaurante": "Hazme una pagina web para un restaurante de comida panamena, con menu, horarios, ubicacion y un formulario de reservas.",
    "portafolio": "Hazme una pagina web de portafolio para un fotografo, con galeria, sobre mi y contacto.",
    "landing": "Hazme una landing page para una app de finanzas personales, con precios, preguntas frecuentes y boton de descarga.",
    "cursos": "Hazme una pagina web para una academia de cursos en linea, con lista de cursos, filtro por categoria y registro.",
}


# ----------------------------------------------------------------------------- generar
def _clave():
    k = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if k:
        return k
    try:
        try:
            from PyQt6.QtCore import QSettings
        except Exception:
            from PySide6.QtCore import QSettings
        st = QSettings("SovNode", "SovNode")
        return (st.value("cloud/api_key_anthropic", "", type=str) or st.value("cloud/api_key", "", type=str) or "").strip()
    except Exception:
        return ""


def costo(modelo, u):
    pin, pout = PRECIOS[modelo]
    return (u.get("input_tokens", 0) * pin + u.get("cache_creation_input_tokens", 0) * pin * 1.25
            + u.get("cache_read_input_tokens", 0) * pin * 0.10 + u.get("output_tokens", 0) * pout) / 1e6


def llamar_una(key, modelo, sistema, mensajes, max_tokens=10000):
    """UNA llamada a la API. mensajes = lista [{role, content}]."""
    if os.environ.get("SOVNODE_BENCH_FAKE"):  # solo para probar el flujo sin gastar
        corta = os.environ.get("SOVNODE_BENCH_FAKE") == "corta"
        if corta and len(mensajes) == 1:   # simula una respuesta CORTADA
            return "PLAN\nFILE: x.html\n```html\n<!DOCTYPE html><html><head><meta charset='utf-8'><title>t</title></head><body><h1>Pru", {"input_tokens": 100, "output_tokens": 200}, "max_tokens"
        if corta:
            return "eba</h1></body></html>\n```\nRESUMEN", {"input_tokens": 50, "cache_read_input_tokens": 100, "output_tokens": 30}, "end_turn"
        html = ("<!DOCTYPE html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
                "<title>t</title></head><body><h1>Prueba</h1></body></html>")
        return "FILE: x.html\n```html\n" + html + "\n```", {"input_tokens": 100, "output_tokens": 200}, "end_turn"
    cuerpo = {"model": modelo, "max_tokens": max_tokens,
              "system": [{"type": "text", "text": sistema, "cache_control": {"type": "ephemeral"}}],
              "messages": mensajes}
    # IGUAL QUE LA APP (orchestrator.py ~l.20380): SovNode NUNCA deja pensar al modelo antes de responder.
    # Sin este parametro Haiku 5.5 piensa por defecto y esos tokens se cobran como salida y se comen el techo
    # (corrida 1 de este benchmark: 15.000 tokens de salida para paginas de 13 KB). Sonnet 5.5 usa 'between_tools'.
    if os.environ.get("SOVNODE_BENCH_PENSAR") != "1":
        cuerpo["thinking"] = {"type": "between_tools"} if "sonnet-5-5" in modelo else {"type": "disabled"}
    for intento in range(2):
        req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=json.dumps(cuerpo).encode(), headers={
            "x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                d = json.loads(r.read())
            break
        except urllib.error.HTTPError as e:
            detalle = e.read().decode("utf-8", "replace")[:400]
            if intento == 0 and "thinking" in cuerpo and "thinking" in detalle.lower():
                cuerpo.pop("thinking", None)   # el modelo rechaza el parametro: se reintenta sin el, como la app
                continue
            raise RuntimeError("HTTP %s: %s" % (e.code, detalle))
    u = dict(d.get("usage", {}))
    u["thinking_tokens"] = (u.get("output_tokens_details") or {}).get("thinking_tokens", 0)
    u.pop("output_tokens_details", None)
    u.pop("cache_creation", None)
    return "".join(b.get("text", "") for b in d.get("content", [])), u, d.get("stop_reason", "")


def _sumar(a, b):
    return {k: a.get(k, 0) + b.get(k, 0) for k in set(a) | set(b) if isinstance(a.get(k, 0), (int, float)) and isinstance(b.get(k, 0), (int, float))}


def unir(antes, mas):
    """Pega la continuacion a lo ya escrito. BUG REAL (corrida 29-nov, 2 de 10 paginas rotas): Haiku empezaba la
    continuacion con ``` (cerrando el bloque en mitad del codigo) y REPETIA la ultima linea. Se quita el ``` inicial y
    el solapamiento (el final de 'antes' que 'mas' vuelve a escribir)."""
    mas = re.sub(r"^\s*```[A-Za-z]*[ \t]*\r?\n", "", mas)
    a, m = antes.rstrip(), mas.lstrip()
    for k in range(min(len(a), len(m), 600), 11, -1):
        if a.endswith(m[:k]):
            return a + m[k:]
    return antes + mas


def llamar(key, modelo, sistema, pedido, max_tokens=10000, continuar=True):
    """Pide la pagina; si se CORTA por max_tokens, pide que continue (hasta MAX_CONTINUACIONES veces).
    La parte ya escrita se manda como mensaje del asistente (se cobra como cache/entrada, no como salida).
    Devuelve (texto, uso_total, fin, n_continuaciones)."""
    txt, uso, fin = llamar_una(key, modelo, sistema, [{"role": "user", "content": pedido}], max_tokens)
    n = 0
    while continuar and fin == "max_tokens" and n < MAX_CONTINUACIONES:
        n += 1
        msgs = [{"role": "user", "content": pedido},
                {"role": "assistant", "content": [{"type": "text", "text": txt.rstrip(), "cache_control": {"type": "ephemeral"}}]},
                {"role": "user", "content": CONTINUAR_ES}]
        mas, u2, fin = llamar_una(key, modelo, sistema, msgs, max_tokens)
        txt = unir(txt, mas)
        uso = _sumar(uso, u2)
    return txt, uso, fin, n


def sacar_html(texto):
    m = re.search(r"FILE:[^\n]*\n```html\n(.*?)```", texto, re.S) or re.search(r"```html\n(.*?)```", texto, re.S)
    if m:
        return m.group(1).strip()
    m = re.search(r"```html\n(.*)", texto, re.S)   # respuesta CORTADA por max_tokens: se rescata lo que haya
    if m:
        return m.group(1).strip()
    m = re.search(r"(<!DOCTYPE html.*</html>)", texto, re.S | re.I)
    return m.group(1).strip() if m else ""


def sistema_para(pedido, con_guias):
    import project_lane as PL
    import orchestrator as O
    s = PL.SYSTEM_WEB_ES
    if con_guias:
        s += O._guia_codigo(pedido, "Español")
        s += O._estilo_guia(pedido, "Español", ayudas_ok=False)
    if con_guias == "corta":
        s += TAMANO_ES
    elif con_guias == "diseno":
        s += DISENO_ES
    return s


def generar(args):
    key = _clave()
    if not key and not os.environ.get("SOVNODE_BENCH_FAKE"):
        print("No encontre tu clave de API (ni en SovNode ni en ANTHROPIC_API_KEY)."); return 1
    cfgs = args.config.split(",") if args.config else DEFAULT_CONFIGS
    for c in cfgs:
        if c not in CONFIGS:
            print("configuracion desconocida:", c, "| validas:", ",".join(CONFIGS)); return 1
    solo = args.solo.split(",") if args.solo else list(PEDIDOS)
    carpeta = os.path.join(AQUI, "benchmark_web_out", datetime.datetime.now().strftime("%Y%m%d_%H%M%S"))
    os.makedirs(carpeta, exist_ok=True)
    gastos, total = [], 0.0
    print("Carpeta:", carpeta)
    for nombre in solo:
        for c in cfgs:
            modelo, guias = CONFIGS[c]
            for i in range(1, args.n + 1):
                if total >= args.tope:
                    print("TOPE de gasto alcanzado ($%.2f). Paro aqui." % args.tope); break
                t0 = time.time()
                try:
                    txt, u, fin, ncont = llamar(key, modelo, sistema_para(PEDIDOS[nombre], guias), PEDIDOS[nombre], args.max_tokens,
                                                continuar=not args.sin_continuar)
                except KeyboardInterrupt:
                    print("\nInterrumpido (Ctrl+C). Lo ya generado queda guardado."); total = 1e9; break
                except Exception as e:
                    print("  ERROR %s %s: %r" % (nombre, c, e)); continue
                with open(os.path.join(carpeta, "%s__%s__%d.crudo.txt" % (nombre, c, i)), "w", encoding="utf-8") as f:
                    f.write(txt)
                dt = time.time() - t0
                html = sacar_html(txt)
                cst = costo(modelo, u)
                total += cst
                arch = "%s__%s__%d.html" % (nombre, c, i)
                if html:
                    with open(os.path.join(carpeta, arch), "w", encoding="utf-8") as f:
                        f.write(html)
                gastos.append({"pedido": nombre, "config": c, "modelo": modelo, "n": i, "archivo": arch if html else None,
                               "salida_tokens": u.get("output_tokens", 0), "pensamiento_tokens": u.get("thinking_tokens", 0), "costo_usd": round(cst, 5), "segundos": round(dt, 1),
                               "fin": fin, "html_bytes": len(html), "continuaciones": ncont})
                print("  %-11s %-12s #%d  %s  $%.4f  %d tok salida (%d de pensamiento)  %.0fs%s" % (
                    nombre, c, i, "ok" if html else "SIN HTML", cst, u.get("output_tokens", 0), u.get("thinking_tokens", 0), dt,
                    "  (CORTADA por max_tokens)" if fin == "max_tokens" else ("  (+%d continuacion)" % ncont if ncont else "")))
                json.dump(gastos, open(os.path.join(carpeta, "gastos.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\nGASTO TOTAL: $%.4f  (precios oficiales de Anthropic, verificados 2026-11-29)" % total)
    print("Siguiente paso:  python bench_web.py medir \"%s\"" % carpeta)
    return 0


# ----------------------------------------------------------------------------- medir
JS_MEDIR = r"""
() => {
  const vis = e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e);
    return r.width > 1 && r.height > 1 && s.visibility !== 'hidden' && s.display !== 'none' && parseFloat(s.opacity) > 0.05; };
  const rgba = c => { const m = c.match(/rgba?\(([^)]+)\)/); if (!m) return null; const p = m[1].split(',').map(x => parseFloat(x));
    return [p[0], p[1], p[2], p.length > 3 ? p[3] : 1]; };
  const lum = c => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
    return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2]); };
  const fondo = e => { let n = e; while (n) { const st = getComputedStyle(n);
      if (st.backgroundImage && st.backgroundImage !== 'none') return null;  // degradado/imagen: no se puede medir, se omite
      const c = rgba(st.backgroundColor); if (c && c[3] > 0.5) return c; n = n.parentElement; } return [255, 255, 255, 1]; };
  let textos = 0, bajoContraste = 0, diminutos = 0;
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  const vistos = new Set();
  while (w.nextNode()) {
    const t = w.currentNode; if (!t.nodeValue.trim()) continue;
    const e = t.parentElement; if (!e || vistos.has(e) || !vis(e)) continue; vistos.add(e);
    const s = getComputedStyle(e); const fg = rgba(s.color); if (!fg) continue;
    const bg = fondo(e); if (!bg) continue; const l1 = lum(fg), l2 = lum(bg);
    const ratio = (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
    const px = parseFloat(s.fontSize); const grande = px >= 24 || (px >= 18.66 && parseInt(s.fontWeight) >= 700);
    textos++; if (ratio < (grande ? 3 : 4.5)) bajoContraste++; if (px < 12) diminutos++;
  }
  const imgs = [...document.images]; const rotas = imgs.filter(i => i.complete && i.naturalWidth === 0).length;
  const css = [...document.styleSheets].map(s => { try { return [...s.cssRules].map(r => r.cssText).join(' '); } catch (e) { return ''; } }).join(' ');
  const botones = [...document.querySelectorAll('button, [role=button], input[type=button], input[type=submit], a.btn, a.button')].filter(vis);
  return {
    ancho: document.documentElement.scrollWidth, vw: innerWidth, alto: document.documentElement.scrollHeight,
    textos, bajoContraste, diminutos,
    h1: document.querySelectorAll('h1').length, nav: document.querySelectorAll('nav, header').length,
    footer: document.querySelectorAll('footer').length,
    secciones: document.querySelectorAll('section, article, main > div').length,
    viewportMeta: !!document.querySelector('meta[name=viewport]'),
    imgs: imgs.length, imgsRotas: rotas, svg: document.querySelectorAll('svg').length, canvas: document.querySelectorAll('canvas').length,
    gradientes: (css.match(/gradient\(/g) || []).length, sombras: (css.match(/box-shadow/g) || []).length,
    transiciones: (css.match(/transition|animation/g) || []).length, mediaQ: (css.match(/@media/g) || []).length,
    botones: botones.length, formularios: document.querySelectorAll('form').length,
    externos: [...document.querySelectorAll('script[src], link[rel=stylesheet][href], img[src^=http]')].filter(e => /^https?:/.test(e.src || e.href)).length,
    palabras: (document.body.innerText || '').split(/\s+/).filter(Boolean).length
  };
}
"""

JS_CLICS = r"""
async () => {
  const vis = e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e);
    return r.width > 1 && r.height > 1 && s.visibility !== 'hidden' && s.display !== 'none'; };
  document.addEventListener('click', e => { const a = e.target.closest && e.target.closest('a[href]');
    if (a && !(a.getAttribute('href') || '').startsWith('#')) e.preventDefault(); }, true);   // no salir de la pagina
  const bs = [...document.querySelectorAll('button, [role=button], input[type=button], a.btn, a.button')].filter(vis).slice(0, 10);
  let cambios = 0, muertos = 0, n = 0;
  for (const b of bs) {
    let mut = 0; const mo = new MutationObserver(m => { mut += m.length; });
    mo.observe(document.documentElement, {subtree: true, childList: true, attributes: true, characterData: true});
    const y0 = scrollY;
    try { b.click(); } catch (e) {}
    await new Promise(r => setTimeout(r, 120));
    mo.disconnect(); n++;
    if (mut > 0 || Math.abs(scrollY - y0) > 5) cambios++; else muertos++;
  }
  return {probados: n, cambios, muertos};
}
"""


def puntuar(d, m, clics, errores):
    """(nota, detalle). Pesos elegidos por mi, NO validados."""
    det, nota = {}, 0.0

    def pts(nombre, valor, maximo):
        nonlocal nota
        v = max(0.0, min(float(maximo), float(valor)))
        det[nombre] = round(v, 1); nota += v

    pts("sin_errores_js", 20 if not errores else max(0, 20 - 7 * len(errores)), 20)
    pts("celular_sin_desborde", 15 if m["ancho"] <= 392 else (7 if m["ancho"] <= 450 else 0), 15)  # celular = 390 px
    pts("viewport_y_media", (5 if d["viewportMeta"] else 0) + (5 if d["mediaQ"] >= 1 else 0), 10)
    frac = (d["bajoContraste"] / d["textos"]) if d["textos"] else 1
    pts("contraste", 12 * (1 - min(1, frac * 2.5)), 12)
    pts("texto_legible", 3 * (1 - min(1, (d["diminutos"] / d["textos"]) * 5 if d["textos"] else 1)), 3)
    est = (3 if d["h1"] == 1 else (1 if d["h1"] > 1 else 0)) + (3 if d["nav"] else 0) + (3 if d["footer"] else 0) + min(4, d["secciones"])
    pts("estructura", est, 13)
    if clics["probados"]:
        pts("botones_responden", 8 * clics["cambios"] / clics["probados"], 8)
    else:
        pts("botones_responden", 0, 8)
    pts("sin_dependencias_externas", 4 if d["externos"] == 0 else 0, 4)
    pts("sin_imagenes_rotas", 3 if d["imgsRotas"] == 0 else 0, 3)
    rico = min(2, d["gradientes"]) + min(2, d["sombras"]) + (2 if d["transiciones"] else 0) + min(2, d["svg"] + d["imgs"] + d["canvas"]) + (1 if d["formularios"] else 0)
    pts("riqueza_visual", rico, 9)
    pts("contenido", min(6, d["palabras"] / 60), 6)
    pts("completa", 5 if d.get("cierra") else 0, 5)
    return round(nota * 100 / 108.0, 1), det   # 108 = suma de los pesos


def medir(args):
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        print("Falta Playwright:  pip install playwright   y luego:   playwright install chromium"); return 1
    carpeta = os.path.abspath(args.carpeta)
    htmls = sorted(f for f in os.listdir(carpeta) if f.endswith(".html"))
    gastos = {}
    try:
        for g in json.load(open(os.path.join(carpeta, "gastos.json"), encoding="utf-8")):
            if g.get("archivo"):
                gastos[g["archivo"]] = g
    except Exception:
        pass
    res = []
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        for arch in htmls:
            ruta = os.path.join(carpeta, arch)
            errores = []
            out = {"archivo": arch}
            try:
                ctx = br.new_context(viewport={"width": 1280, "height": 800})
                pg = ctx.new_page()
                pg.on("pageerror", lambda e: errores.append(str(e)[:200]))
                pg.on("console", lambda msg: errores.append("console: " + msg.text[:160]) if msg.type == "error" and "ERR_" not in msg.text and "Failed to load resource" not in msg.text else None)
                pg.goto("file:///" + ruta.replace("\\", "/").lstrip("/"), wait_until="load", timeout=20000)
                pg.wait_for_timeout(600)
                d = pg.evaluate(JS_MEDIR)
                pg.screenshot(path=os.path.join(carpeta, arch[:-5] + "_escritorio.png"))
                try:
                    clics = pg.evaluate(JS_CLICS)
                except Exception:
                    clics = {"probados": 0, "cambios": 0, "muertos": 0}
                ctx.close()
                ctx = br.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, device_scale_factor=1)
                pm = ctx.new_page()
                pm.goto("file:///" + ruta.replace("\\", "/").lstrip("/"), wait_until="load", timeout=20000)
                pm.wait_for_timeout(400)
                m = pm.evaluate(JS_MEDIR)
                pm.screenshot(path=os.path.join(carpeta, arch[:-5] + "_celular.png"))
                ctx.close()
                d["cierra"] = open(ruta, encoding="utf-8", errors="replace").read().rstrip().lower().endswith("</html>")
                nota, det = puntuar(d, m, clics, errores)
                out.update({"nota": nota, "detalle": det, "errores_js": errores[:5], "medidas": d, "celular_ancho": m["ancho"], "clics": clics})
            except Exception as e:
                out.update({"nota": 0.0, "error_medicion": repr(e)[:200]})
            g = gastos.get(arch, {})
            out.update({"pedido": g.get("pedido") or arch.split("__")[0], "config": g.get("config") or arch.split("__")[1],
                        "costo_usd": g.get("costo_usd"), "salida_tokens": g.get("salida_tokens")})
            res.append(out)
            print("  %-34s nota %5.1f  $%s" % (arch, out["nota"], out["costo_usd"]))
        br.close()
    json.dump(res, open(os.path.join(carpeta, "resultados.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\n=== POR CONFIGURACION (promedio) ===")
    por = {}
    for r in res:
        por.setdefault(r["config"], []).append(r)
    ref = None
    for c, rs in por.items():
        nm = sum(r["nota"] for r in rs) / len(rs)
        cs = [r["costo_usd"] for r in rs if r["costo_usd"] is not None]
        cm = sum(cs) / len(cs) if cs else None
        por[c] = (nm, cm, len(rs))
    for c, (nm, cm, n) in por.items():
        print("  %-12s nota %5.1f   costo medio %s   (%d paginas)" % (c, nm, ("$%.4f" % cm) if cm is not None else "?", n))
    if "sonnet_guia" in por:
        ref = por["sonnet_guia"][0]
        for c, (nm, cm, n) in por.items():
            if c != "sonnet_guia" and ref:
                print("  %s alcanza %.0f%% de la nota de sonnet_guia" % (c, 100 * nm / ref))
    print("\nOJO: la nota es automatica y la diseñe yo (pesos no validados). Mira las capturas *_escritorio.png / *_celular.png: ahi se ve el gusto.")
    print("Resultados:", os.path.join(carpeta, "resultados.json"))
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd")
    g = sub.add_parser("generar")
    g.add_argument("--n", type=int, default=1)
    g.add_argument("--config", default="")
    g.add_argument("--solo", default="")
    g.add_argument("--tope", type=float, default=0.30, help="gasto maximo en USD (por defecto 0.30)")
    g.add_argument("--sin-continuar", action="store_true", help="no pedir continuacion si se corta (para medir cuanto se corta)")
    g.add_argument("--max-tokens", type=int, default=10000, help="techo de salida por pagina (por defecto 10000, como la app)")
    m = sub.add_parser("medir")
    m.add_argument("carpeta")
    a = ap.parse_args()
    if a.cmd == "generar":
        return generar(a)
    if a.cmd == "medir":
        return medir(a)
    ap.print_help(); return 1


if __name__ == "__main__":
    sys.exit(main())
