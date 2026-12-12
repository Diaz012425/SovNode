# -*- coding: utf-8 -*-
import os as _os, sys as _sys; _RAIZ = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))); _os.chdir(_RAIZ); _sys.path.insert(0, _RAIZ)  # vive en benchmarks/ pero corre desde la raiz del proyecto
"""
bench_paginas.py -- banco de prueba de las PAGINAS que hace SovNode HOY (carril de proyecto + kit).  (creado 2026-12-01)

A diferencia de bench_web.py (29-nov, anterior al kit), este arma el prompt con LAS MISMAS funciones y en el MISMO orden
que el carril real (_project_lane en orchestrator.py) y hace el mismo post-proceso (kit, iconos, fuentes, metadatos,
particulas, revision conservadora). Asi lo que se mide es lo que el usuario recibe.

  1) GENERAR (tu PC, usa tu clave; ~8 llamadas a Haiku, unos 3-4 centavos en total):
        python bench_paginas.py generar                   # los 8 pedidos fijos
        python bench_paginas.py generar --solo barberia,tienda
        python bench_paginas.py generar --etiqueta kit15  # nombre de la carpeta (por defecto la fecha)
     Guarda en bench_paginas_out/<etiqueta>/: cada pagina .html + gastos.json

  2) MEDIR (gratis, sin API; necesita Playwright:  pip install playwright  y luego  python -m playwright install chromium):
        python bench_paginas.py medir bench_paginas_out/<etiqueta>
     Abre cada pagina en computadora (1280x800) y celular (390x844), la revisa y escribe resultados.json,
     tabla.md, capturas .png y reporte.html (todas las capturas lado a lado).

  3) COMPARAR dos corridas (antes / despues de un cambio):
        python bench_paginas.py comparar bench_paginas_out/A bench_paginas_out/B

LA NOTA (0-100) ES MIA, NO ESTA VALIDADA CONTRA PERSONAS: son comprobaciones automaticas y objetivas (errores, desbordes,
contraste, enlaces, secciones vacias, tamano de toque...). Sirve para COMPARAR versiones de SovNode entre si.
NO mide gusto estetico: para eso estan las capturas y el reporte.
"""
import os, sys, re, json, time, argparse, datetime

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _d in ("", "src", "src/core", "src/ui", "src/tools"):
    p = os.path.join(AQUI, _d)
    if p not in sys.path:
        sys.path.insert(0, p)

MODELO = "claude-haiku-5-5"
PEDIDOS = {
    "barberia":    'Haz una página web para "Navaja Norte", una barbería moderna en Ciudad de Panamá. Incluye servicios con precios, galería, horario con abierto ahora, opiniones y WhatsApp.',
    "tienda":      'Haz una página web para "Trama", una tienda de ropa urbana. Quiero catálogo con filtros por categoría, carrito, beneficios (envío, cambios) y opiniones de clientes.',
    "gimnasio":    'Haz una página web para "Pulso Fit", un gimnasio. Planes mensual y anual, horarios de clases, entrenadores, cifras del gimnasio y un formulario para la clase de prueba.',
    "app":         'Haz una landing page para "Lumo", una app para organizar tareas en equipo. Beneficios, cómo funciona en 3 pasos, planes de precios, preguntas frecuentes y botón de descarga.',
    "restaurante": 'Haz una página web para "Brasa y Sal", un restaurante de parrilla. Carta por categorías con precios, horarios, ubicación, reservas con formulario y opiniones.',
    "portafolio":  'Haz un portafolio para "Ana Ríos", fotógrafa de bodas y retratos. Galería de trabajos, sobre mí, servicios con precios, línea de tiempo de su carrera y contacto.',
    "clinica":     'Haz una página web para "Sonrisa Clara", una clínica dental. Tratamientos, equipo de doctores, preguntas frecuentes, horario y formulario para pedir cita.',
    "curso":       'Haz una página para "Código Cero", un curso online de programación para principiantes. Temario, beneficios, testimonios, precios con descuento y formulario de inscripción.',
}



# ------------------------------------------------------------------ MOTOR LOCAL (llama.cpp / LM Studio: API compatible con OpenAI)
def llamar_local(url, system, mensajes, max_tokens, espera=1800):
    """UNA llamada a un servidor local. Devuelve (texto, uso, fin, tiempos). Sin pensar (enable_thinking=false)."""
    import urllib.request, urllib.error
    cuerpo = {"messages": [{"role": "system", "content": system}] + mensajes, "max_tokens": max_tokens, "stream": False,
              "temperature": float(os.environ.get("SOVNODE_LOCAL_TEMP", "0.7")), "top_p": float(os.environ.get("SOVNODE_LOCAL_TOPP", "0.8")),
              "top_k": int(os.environ.get("SOVNODE_LOCAL_TOPK", "20")),
              "chat_template_kwargs": {"enable_thinking": False}}
    req = urllib.request.Request(url.rstrip("/") + "/v1/chat/completions", data=json.dumps(cuerpo).encode(), headers={"content-type": "application/json"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=espera) as r:
            d = json.loads(r.read().decode("utf-8"))
    except urllib.error.URLError as e:
        sys.exit("No pude hablar con el servidor local en %s (%s). Esta abierto llama-server?" % (url, e))
    ch = d["choices"][0]
    msg = ch.get("message", {})
    txt = msg.get("content") or ""          # reasoning_content (si viene) se descarta
    u = d.get("usage", {})
    tm = d.get("timings", {}) or {}
    uso = {"input_tokens": u.get("prompt_tokens", 0), "output_tokens": u.get("completion_tokens", 0)}
    fin = "max_tokens" if ch.get("finish_reason") == "length" else "end_turn"
    return txt, uso, fin, {"seg": round(time.time() - t0, 1), "tok_s": round(tm.get("predicted_per_second", 0) or 0, 1),
                           "lectura_tok_s": round(tm.get("prompt_per_second", 0) or 0, 1)}


# pedidos extra para probar la libertad creativa: NO entran en la corrida normal (solo con --solo)
EXTRA = {
    "planetas":  'Haz una página web para "Orbita", un planetario educativo. Quiero mostrar los planetas del sistema solar con datos de cada uno, horarios de funciones, entradas y un formulario de reserva.',
    "panaderia": 'Haz una página web para "Horno 9", una panadería artesanal. Productos por categoría con precios, pedidos por WhatsApp, horario, ubicación y opiniones.',
    "surf":      'Haz una página web para "Marea Club", una escuela de surf. Clases con precios, instructores, horarios de playa, galería y un formulario para reservar una clase.',
    # 1-dic: temas para explorar (formato explorador del kit 1.8)
    "sistema_solar": 'Quiero una página del sistema solar que me muestre el espacio con los planetas para elegir, y que cada vez que le doy clic a uno me salga su información.',
    "cuerpo":        'Haz una página interactiva del cuerpo humano: los órganos principales y que al tocar cada uno muestre para qué sirve y datos curiosos.',
    "dinosaurios":   'Haz una página sobre dinosaurios donde pueda explorar las especies más famosas y ver la información de cada una.',
}
# 11-dic: pedidos CORTOS, como los escribe un usuario real (las recetas por intencion se notan mas aqui). Usar: --solo cortos
CORTOS = {
    "gimnasio_c":    "crea una pagina de un gimnasio",
    "portafolio_c":  "crea una pagina para mi portafolio, me llamo stephen diaz",
    "juegos_c":      "crea una pagina de un estudio de videojuegos indie",
    "restaurante_c": "crea una pagina para un restaurante",
    "app_c":         "crea una landing para una app de tareas",
    "clinica_c":     "crea una pagina para una clinica dental",
}
EXTRA.update(CORTOS)
PEDIDOS.update(EXTRA)


# ------------------------------------------------------------------ GENERAR
def sistema_real(pedido, rnd=None):
    """El prompt de sistema del carril real para una PAGINA WEB nueva sin adjuntos (orden copiado de _project_lane)."""
    import project_lane as PL
    import orchestrator as O
    en = False
    system = PL.SYSTEM_WEB_ES
    kit = ""
    system += PL.pista_3d_html(pedido, "x.html")
    system += PL.pista_natura(pedido, en)
    system += PL.pista_datos(en)
    dw = PL.diseno_web(pedido, en, forzar=False)
    if dw:
        if "[KIT WEB DE SOVNODE]" in dw:
            kit = dw
            system = PL.adaptar_base_kit(system, en)
        else:
            system += dw
    try:
        system += O._guia_codigo(pedido, "Español")
    except Exception:
        pass
    system += O._estilo_guia(pedido, "Español", ayudas_ok=True) or ""
    try:
        system += PL.presupuesto_lineas(pedido, en)
    except Exception:
        pass
    system += PL.arte_en_linea(pedido, "Español", kit=bool(kit)) or ""
    system += kit
    prompt = pedido.strip() + PL.recordatorio_s3d(pedido, en) + (PL.recordatorio_kit(en) if kit else "")
    direccion = ""
    if kit:
        try:
            dtxt, direccion = PL.direccion_creativa(pedido, en, rnd=rnd)
            prompt += dtxt
        except Exception:
            pass
    return system, prompt, bool(kit), direccion


def postproceso(html, base_dir):
    """Lo mismo que hace el carril antes de escribir el archivo."""
    import project_lane as PL
    h, _ = PL.quitar_s3d_propia(html)
    h, _ = PL.quitar_natura_propia(h)
    h = PL.inyectar_s3d(h)
    h = PL.inyectar_libs(h)
    h = PL.incrustar_particulas(h, base_dir)
    h, cambios, avisos = PL.revisar_pagina(h)
    return h, cambios, avisos


def generar(args):
    global MODELO
    if getattr(args, "modelo", None):
        MODELO = args.modelo   # p.ej. claude-sonnet-5-5 para comparar contra 'el mejor de 3' de Haiku (6-dic)
    import bench_web as B
    import project_lane as PL
    local = getattr(args, "motor", "haiku") == "local"
    key = "" if local else B._clave()
    if not local and not key and not os.environ.get("SOVNODE_BENCH_FAKE"):
        sys.exit("No encontre la clave de API (ni ANTHROPIC_API_KEY ni la guardada por SovNode).")
    modelo = ("local:" + (args.nombre_modelo or "modelo")) if local else MODELO
    tiempos = []
    def LL(system, msgs, mx):
        """Una llamada, con el motor elegido. Devuelve (texto, uso, fin)."""
        if not local:
            return B.llamar_una(key, MODELO, system, msgs, mx)
        t, u, f, tm = llamar_local(args.url, system, msgs, min(mx, args.max_salida))
        tiempos.append(tm)
        return t, u, f
    _solo = (args.solo or "").replace("cortos", ",".join(CORTOS))
    nombres = [n.strip() for n in (_solo or ",".join(k for k in PEDIDOS if k not in EXTRA)).split(",") if n.strip() in PEDIDOS]
    et = args.etiqueta or datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    out = os.path.join(AQUI, "bench_paginas_out", et)
    os.makedirs(out, exist_ok=True)
    gastos = {}
    total = 0.0
    for n in nombres:
        pedido = PEDIDOS[n]
        for rep_i in range(1, max(1, args.n) + 1):
          nom = n if args.n <= 1 else "%s__%d" % (n, rep_i)
          import random, zlib
          rnd = random.Random(args.semilla + zlib.crc32(nom.encode())) if getattr(args, 'semilla', None) is not None else None
          system, prompt, con_kit, direccion = sistema_real(pedido, rnd)
          tiempos.clear()
          t0 = time.time()
          uso = {}
          llamadas = 0
          costo_arq = 0.0
          if getattr(args, "arquitecto", None) and not local:   # 6-dic: el arquitecto planea, MODELO escribe (igual que la app)
              pa, ua, _sa = B.llamar_una(key, args.arquitecto, PL.SYSTEM_ARQUITECTO_ES, [{"role": "user", "content": PL.prompt_arquitecto(pedido, web=True)}], PL.ARQUITECTO_MAX_TOKENS)
              llamadas += 1
              costo_arq = B.costo(args.arquitecto, ua)
              prompt = prompt + PL.plan_para_escritor(pa)
              with open(os.path.join(out, nom + ".plan_arquitecto.txt"), "w", encoding="utf-8") as fh:
                  fh.write(pa)
          txt, u, stop = LL(system, [{"role": "user", "content": prompt}], 48000)
          llamadas += 1; uso = B._sumar(uso, u)
          k = 0
          while txt.count("```") % 2 == 1 and k < 3:   # respuesta cortada: se pide seguir (como el carril)
              k += 1
              pc = (prompt + "\n\n[Tu respuesta anterior se corto por el limite de salida. Termina el archivo: continua EXACTAMENTE desde el ultimo caracter, "
                    "sin repetir nada, sin abrir un bloque ``` nuevo, y cierra el bloque con ``` al terminar. Final de lo ya escrito:]\n" + txt[-1500:])
              t2, u2, stop = LL(system, [{"role": "user", "content": pc}], 48000)
              llamadas += 1; uso = B._sumar(uso, u2)
              txt += t2
          with open(os.path.join(out, nom + ".respuesta.txt"), "w", encoding="utf-8") as fh:   # 6-dic: respuesta cruda SIEMPRE (para medir plan/codigo/resumen)
              fh.write(txt)
          plan, archivos = PL.parsear(txt)
          n_piezas = sum(txt.count(x) for x in ("<sn-opiniones", "<sn-preguntas", "<sn-tarjetas"))
          htmls = {kk: v for kk, v in archivos.items() if kk.lower().endswith((".html", ".htm"))}
          errores = []
          if htmls:
              errores, _av = PL.verificar(htmls, extra_dir=out, correr=False)
          if errores:   # una llamada de correccion, como el carril
              t3, u3, _s = LL(system, [{"role": "user", "content": PL.prompt_correccion(prompt, txt, errores)}], 48000)
              llamadas += 1; uso = B._sumar(uso, u3)
              _p3, a3 = PL.parsear(t3)
              h3 = {kk: v for kk, v in a3.items() if kk.lower().endswith((".html", ".htm"))}
              if h3:
                  htmls = h3
          seg = time.time() - t0
          c = 0.0 if local else B.costo(MODELO, uso) + costo_arq
          total += c
          info = {"pedido": pedido, "direccion": direccion, "kit_en_prompt": con_kit, "sistema_car": len(system), "llamadas": llamadas,
                  "uso": uso, "costo": round(c, 5), "segundos": round(seg, 1), "errores_python": errores, "plan": (plan or "")[:1500], "piezas": n_piezas}
          if tiempos:
              tot_s = sum(x["seg"] for x in tiempos)
              info["tok_s_escritura"] = round(sum(x["tok_s"] * x["seg"] for x in tiempos) / tot_s, 1) if tot_s else 0
              info["tok_s_lectura"] = round(max(x["lectura_tok_s"] for x in tiempos), 1)
          if not htmls:
              info["fallo"] = "el modelo no devolvio un archivo HTML"
              with open(os.path.join(out, nom + ".crudo.txt"), "w", encoding="utf-8") as fh:
                  fh.write(txt)
          else:
              html0 = list(htmls.values())[0]
              html, cambios, avisos = postproceso(html0, out)
              info.update({"car_modelo": len(html0), "lineas_modelo": html0.count("\n") + 1, "car_final": len(html),
                           "revision_cambios": cambios, "revision_avisos": avisos})
              with open(os.path.join(out, nom + ".html"), "w", encoding="utf-8") as fh:
                  fh.write(html)
          gastos[nom] = info
          print("%-14s %s  $%.4f  %4.0fs  %d llamada(s)  salida %s tok  piezas %d%s" % (nom, "OK " if htmls else "FALLO", c, seg, llamadas, uso.get("output_tokens", 0), n_piezas, ("  %s tok/s" % info["tok_s_escritura"]) if tiempos else ""))
    with open(os.path.join(out, "gastos.json"), "w", encoding="utf-8") as fh:
        json.dump({"modelo": modelo, "fecha": datetime.datetime.now().isoformat(timespec="seconds"), "total": round(total, 5), "paginas": gastos}, fh, ensure_ascii=False, indent=1)
    print("\nTotal: $%.4f -> %s" % (total, out))
    print("Siguiente paso: python bench_paginas.py medir \"%s\"" % out)


# ------------------------------------------------------------------ MEDIR
JS_MEDIR = r"""
() => {
  const W = innerWidth, H = innerHeight, out = {};
  const vis = el => { const r = el.getBoundingClientRect(), s = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none' && parseFloat(s.opacity) > 0.05; };
  // 1) desborde horizontal
  out.desborde = Math.max(0, document.documentElement.scrollWidth - W);
  const anchos = [];
  if (out.desborde > 1) document.querySelectorAll('body *').forEach(el => { const r = el.getBoundingClientRect();
    if (r.right > W + 2 && r.width > 0 && !el.closest('.sn-cart,.sn-nav,[aria-hidden="true"]')) anchos.push((el.className && el.className.baseVal === undefined ? el.className : el.nodeName).toString().slice(0, 40)); });
  out.desborde_de = Array.from(new Set(anchos)).slice(0, 5);
  // 2) contraste del texto (color del texto contra el primer fondo solido hacia arriba)
  const rgb = c => { const m = c.match(/rgba?\(([^)]+)\)/); if (!m) return null; const p = m[1].split(/[ ,\/]+/).filter(Boolean).map(Number); return [p[0], p[1], p[2], p.length > 3 ? p[3] : 1]; };
  const lum = c => { const f = v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }; return .2126 * f(c[0]) + .7152 * f(c[1]) + .0722 * f(c[2]); };
  const marcaRgb = () => { const cv = document.createElement('canvas').getContext('2d'); cv.fillStyle = '#010203'; cv.fillStyle = getComputedStyle(document.documentElement).getPropertyValue('--marca').trim() || '#010203'; const x = cv.fillStyle; return x[0] === '#' && x !== '#010203' ? [parseInt(x.slice(1, 3), 16), parseInt(x.slice(3, 5), 16), parseInt(x.slice(5, 7), 16), 1] : null; };
  const varRgb = n => { const cv = document.createElement('canvas').getContext('2d'); cv.fillStyle = '#010203'; cv.fillStyle = getComputedStyle(document.documentElement).getPropertyValue(n).trim() || '#010203'; const x = cv.fillStyle; return x[0] === '#' && x !== '#010203' ? [parseInt(x.slice(1, 3), 16), parseInt(x.slice(3, 5), 16), parseInt(x.slice(5, 7), 16), 1] : null; };
  const degradadoKit = (e, img) => {
    if (/url\(/.test(img) || !/gradient/.test(img) || !e.matches('.sn-hero, .sn-hero-malla, .sn-hero-full, .sn-fondo-degradado, .sn-aurora, .sn-explorar')) return null;
    const f = varRgb('--fondo'); if (!f) return null;
    const paradas = (img.match(/rgba?\([^)]+\)/g) || []).map(rgb).filter(Boolean);
    const lejos = paradas.some(c => { const m = [0, 1, 2].map(i => c[i] * c[3] + f[i] * (1 - c[3])); return Math.abs(lum(m) - lum(f)) > .3; });
    return lejos ? null : f;
  };
  const fondo = el => { if (el.closest('.sn-hero-diagonal .sn-art')) { const m = marcaRgb(); if (m) return m; }
    for (let e = el; e; e = e.parentElement) { const s = getComputedStyle(e);
      if (s.backgroundImage && s.backgroundImage !== 'none') return degradadoKit(e, s.backgroundImage);   // degradado del kit = --fondo; imagen o degradado propio: se salta
      const c = rgb(s.backgroundColor); if (c && c[3] > 0.9) return c; }
    return [255, 255, 255, 1]; };
  let nt = 0, malos = 0; const ejemplos = [];
  const textos = new Set();
  const tw = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n = tw.nextNode(); n; n = tw.nextNode()) { if (n.textContent.trim().length > 1 && n.parentElement) textos.add(n.parentElement); }
  // 1-dic: los titulos partidos por la entrada animada (letras/palabras con aria-hidden) se miden enteros
  document.querySelectorAll('h1, h2').forEach(h => { if (h.textContent.trim().length > 1) textos.add(h); });
  textos.forEach(el => {
    if (!vis(el) || el.closest('script,style,svg,.sn-cart,.sn-cargador,[aria-hidden="true"]:not(.sn-pal)')) return;
    const s = getComputedStyle(el), c = rgb(s.color), f = fondo(el); if (!c || !f) return;
    if (s.webkitTextFillColor && s.webkitTextFillColor.indexOf('0)') > 0) return;   // texto con degradado (background-clip:text)
    nt++;
    const a = c[3], mezcla = [c[0] * a + f[0] * (1 - a), c[1] * a + f[1] * (1 - a), c[2] * a + f[2] * (1 - a)];
    const l1 = lum(mezcla), l2 = lum(f), ratio = (Math.max(l1, l2) + .05) / (Math.min(l1, l2) + .05);
    const grande = parseFloat(s.fontSize) >= 24 || (parseFloat(s.fontSize) >= 18.6 && parseInt(s.fontWeight) >= 700);
    if (el.tagName === 'H1') out.h1_contraste = Math.min(out.h1_contraste || 99, Math.round(ratio * 10) / 10);
    if (ratio < (grande ? 3 : 4.5)) { malos++; if (ejemplos.length < 4) ejemplos.push(el.textContent.trim().slice(0, 30) + ' (' + ratio.toFixed(1) + ')'); }
  });
  out.textos = nt; out.contraste_malo = malos; out.contraste_ej = ejemplos;
  // 3) texto muy chico
  let chicos = 0; textos.forEach(el => { if (vis(el) && !el.closest('svg,[aria-hidden="true"]') && parseFloat(getComputedStyle(el).fontSize) < 12) chicos++; });
  out.texto_chico = chicos;
  // 4) enlaces: a ids que no existen y href="#" sin funcion
  const ids = new Set(Array.from(document.querySelectorAll('[id]')).map(e => e.id));
  let rotos = [], vacios = 0;
  document.querySelectorAll('a[href^="#"]').forEach(a => { const h = a.getAttribute('href').slice(1);
    if (!h) { if (!Array.from(a.attributes).some(x => /^data-sn-|^onclick$|^role$/.test(x.name))) vacios++; }
    else if (!ids.has(decodeURIComponent(h)) && h !== 'top') rotos.push(h); });
  out.enlaces_rotos = Array.from(new Set(rotos)); out.enlaces_vacios = vacios;
  // 5) imagenes rotas
  out.imagenes_rotas = Array.from(document.images).filter(i => i.complete && i.naturalWidth === 0 && !i.closest('[hidden]')).length;
  // 6) secciones vacias (casi sin contenido)
  out.secciones = 0; out.secciones_vacias = [];
  document.querySelectorAll('section, main > div').forEach(s => { if (!vis(s)) return; out.secciones++;
    const txt = s.innerText.trim().length, media = s.querySelectorAll('img,svg,canvas,video,iframe').length;
    if (txt < 25 && media === 0) out.secciones_vacias.push(s.id || s.className.toString().slice(0, 30)); });
  // 7) botones o enlaces muy chicos para el dedo (solo importa en celular)
  let peq = 0; document.querySelectorAll('a,button,input,select,textarea').forEach(e => { if (!vis(e) || e.closest('.sn-nav:not(.open),[hidden],.sn-cart')) return;
    const r = e.getBoundingClientRect(); if (r.height < 30 && r.width < 30) peq++; });
  out.toques_chicos = peq;
  // 8) primer vistazo: h1 y un boton dentro de la primera pantalla
  const h1 = document.querySelector('h1'); const r1 = h1 && h1.getBoundingClientRect();
  out.h1_visible = !!(h1 && r1.top < H && r1.bottom > 0);
  out.boton_visible = Array.from(document.querySelectorAll('.sn-btn, a.btn, button, a[class*="btn"]')).some(b => { const r = b.getBoundingClientRect(); return vis(b) && r.top < H && r.bottom > 0 && r.top >= 0; });
  // 9) piezas usadas (variedad)
  const cls = new Set(); document.querySelectorAll('[class]').forEach(e => String(e.className.baseVal !== undefined ? e.className.baseVal : e.className).split(/\s+/).forEach(c => { if (/^sn-/.test(c)) cls.add(c); }));
  out.clases_sn = cls.size;
  const html = document.documentElement;
  out.entrada = html.getAttribute('data-sn-entrada') || '';
  out.tema = html.getAttribute('data-sn-tema') || '';
  out.fuente = html.getAttribute('data-sn-fuente') || '';
  out.extras = ['sn-particulas', 'sn-aurora', 'sn-grano', 'sn-carrusel', 'sn-planes', 'sn-faq', 'sn-cifras', 'sn-pasos', 'sn-linea', 'sn-tabla', 'sn-gallery', 'sn-wa', 'sn-abierto', 'sn-cart', 'sn-form'].filter(c => document.querySelector('.' + c));
  out.alto_pagina = document.documentElement.scrollHeight;
  out.contraste_arreglado = parseInt(html.getAttribute('data-sn-contraste') || '0');
  // 1-dic (kit 1.9): que composicion de hero uso y en que variante de seccion
  { const h = document.querySelector('.sn-hero'), art = h && (h.querySelector('.sn-art > .sn-comp, .sn-art > .sn-ilus') || h.querySelector('.sn-comp, .sn-ilus'));
    const m = art && String(art.className.baseVal || art.className).match(/sn-comp-([a-z]+)/);
    out.hero_arte = art ? (m ? m[1] : 'mancha') : (h ? ((h.querySelector('svg:not(.sn-ico),img,canvas,video') || Array.from(h.querySelectorAll('[class]')).some(e => /pila|collage|mosaico|foco|vidrio|arco|comp|arte|ilus|visual|mockup|device/i.test(String(e.className.baseVal !== undefined ? e.className.baseVal : e.className)))) ? 'propio' : 'ninguno') : null);
    out.hero_var = h ? (String(h.className).match(/sn-hero-(centro|full|tipo|diagonal|malla|imagen)/) || [null, 'normal'])[1] : null; }
  // 1-dic: explorador (kit 1.8): al hacer clic en un objeto, ¿se abre su ficha?
  out.explorador = null;
  const ex = document.querySelector('[data-sn-explorar]');
  if (ex) {
    const pan = document.querySelector('.sn-panel');
    const fichas = new Set(Array.from(ex.querySelectorAll('.sn-explorar-lista [data-sn-item]')).map(e => e.getAttribute('data-sn-item')));
    const escena = Array.from(ex.querySelectorAll('.sn-explorar-escena [data-sn-item]'));
    const sinFicha = Array.from(new Set(escena.map(e => e.getAttribute('data-sn-item')))).filter(i => !fichas.has(i));
    const blanco = escena.find(e => e.getClientRects().length) || ex.querySelector('.sn-explorar-lista [data-sn-item]');
    let abre = false, titulo = '';
    if (blanco && pan) {
      blanco.dispatchEvent(new MouseEvent('click', { bubbles: true }));
      abre = pan.classList.contains('on');
      const h = pan.querySelector('.sn-panel-cuerpo h2, .sn-panel-cuerpo h3'); titulo = h ? h.textContent.trim().slice(0, 40) : '';
      const c = pan.querySelector('.sn-panel-cerrar'); if (c && !ex.classList.contains('sn-explorar-lado')) c.click();
    }
    out.explorador = { fichas: fichas.size, objetos_escena: escena.length, sin_ficha: sinFicha.slice(0, 6), abre, titulo, lado: ex.classList.contains('sn-explorar-lado') };
  }
  return out;
}
"""


# ------------------------------------------------------------------ VARA ALTA (1-dic)
JS_EXIGENTE = r"""
() => {
  const W = innerWidth, H = innerHeight, o = {};
  const vis = el => { const r = el.getBoundingClientRect(), s = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none' && parseFloat(s.opacity) > 0.05; };
  const plegado = el => { const d = el.closest('details:not([open])'); return !!(d && !el.closest('summary')); };
  const fx = el => plegado(el) || !!el.closest('.sn-cart,.sn-cargador,[aria-hidden="true"]:not(.sn-pal),svg,script,style,noscript,.sn-nav,nav,header,.sn-comp,.sn-ilus,.sn-cinta,[class*="pila"],[class*="collage"],[class*="mosaico"],[class*="foco"]');
  const fijo = el => { for (let e = el; e && e !== document.body; e = e.parentElement) { const p = getComputedStyle(e).position; if (p === 'fixed' || p === 'sticky') return true; } return false; };
  const med = a => { a = a.slice().sort((x, y) => x - y); return a.length ? a[Math.floor(a.length / 2)] : 0; };
  // tipografia
  const ps = Array.from(document.querySelectorAll('p, li')).filter(e => vis(e) && !fx(e) && e.innerText.trim().length > 40);
  o.cuerpo_px = Math.round(med(ps.map(e => parseFloat(getComputedStyle(e).fontSize))));
  const h1 = document.querySelector('h1'); o.h1_px = h1 ? Math.round(parseFloat(getComputedStyle(h1).fontSize)) : 0;
  o.parrafos_largos = ps.filter(e => { const r = e.getBoundingClientRect(), f = parseFloat(getComputedStyle(e).fontSize); return e.innerText.trim().length > 120 && r.width / (f * .5) > 100; }).length;
  // texto encima de texto
  const hojas = []; const tw = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n = tw.nextNode(); n; n = tw.nextNode()) { const e = n.parentElement; if (e && n.textContent.trim().length > 2 && vis(e) && !fx(e) && !fijo(e) && !e.closest('[data-sn-carrusel],.sn-carrusel,.sn-marquee')) hojas.push(e); }
  const uni = Array.from(new Set(hojas)); let sup = 0; const ejs = [];
  const R = uni.map(e => { const r = e.getBoundingClientRect(); return { e, l: r.left + scrollX, t: r.top + scrollY, r: r.right + scrollX, b: r.bottom + scrollY }; });
  for (let i = 0; i < R.length; i++) for (let j = i + 1; j < R.length; j++) { const a = R[i], b = R[j];
    if (a.e.contains(b.e) || b.e.contains(a.e)) continue;
    const w = Math.min(a.r, b.r) - Math.max(a.l, b.l), h = Math.min(a.b, b.b) - Math.max(a.t, b.t); if (w <= 2 || h <= 2) continue;
    const mi = Math.min((a.r - a.l) * (a.b - a.t), (b.r - b.l) * (b.b - b.t)); if (w * h > .3 * mi) { sup++; if (ejs.length < 3) ejs.push((a.e.textContent.trim().slice(0, 16) + ' / ' + b.e.textContent.trim().slice(0, 16))); } }
  o.superpuestos = sup; o.superpuestos_ej = ejs;
  // texto cortado por un contenedor con overflow oculto
  let cort = 0; uni.forEach(e => { const r = e.getBoundingClientRect(), area = r.width * r.height; if (!area) return;
    for (let a = e.parentElement; a && a !== document.body; a = a.parentElement) { const s = getComputedStyle(a);
      if (/hidden|clip/.test(s.overflowX + s.overflowY) && !a.matches('[data-sn-carrusel],.sn-carrusel,.sn-marquee,.sn-panel,.sn-cinta')) { const q = a.getBoundingClientRect();
        const w = Math.min(r.right, q.right) - Math.max(r.left, q.left), h = Math.min(r.bottom, q.bottom) - Math.max(r.top, q.top);
        if (w > 0 && h > 0 && w * h < .75 * area && q.width > 0) { cort++; if (!o.cortados_ej) o.cortados_ej = e.textContent.trim().slice(0, 20) + ' en ' + String(a.className).slice(0, 24); break; } } } });
  o.cortados = cort;
  // alineacion del encabezado: titulo, parrafo y botones deben compartir borde izquierdo o centro
  o.hero_desalineado = 0; o.hero_desal_ej = '';
  { const hh = document.querySelector('.sn-hero h1'); if (hh) {
      const caja = e => { const g = document.createRange(); g.selectNodeContents(e); const r = g.getBoundingClientRect(); return { l: r.left, c: (r.left + r.right) / 2, w: r.width }; };
      const ref = caja(hh); const hero = hh.closest('.sn-hero');
      const grupo = e => (e.matches('.sn-btn, a[class*="btn"]') && e.parentElement && e.parentElement !== hero && !e.parentElement.matches('.sn-hero-grid,.sn-wrap')) ? e.parentElement : e;
      const otros = Array.from(new Set(Array.from(hero.querySelectorAll('p, .sn-btn, a[class*="btn"]')).filter(e => vis(e) && !fx(e) && e.innerText.trim().length > 3 && !e.closest('.sn-comp,.sn-ilus')).map(grupo)));
      for (const e of otros.slice(0, 4)) { const q = caja(e); if (Math.abs(q.l - ref.l) > 28 && Math.abs(q.c - ref.c) > 28) { o.hero_desalineado++; o.hero_desal_ej = e.innerText.trim().slice(0, 18); } } } }
  // secciones: gigantes y vacias, monotonia, solo texto
  const secs = Array.from(document.querySelectorAll('body > section, main > section, main > div, body > div > section')).filter(s => vis(s) && !fx(s));
  o.secciones_gigantes = secs.filter(s => s.getBoundingClientRect().height > 1.3 * H && s.innerText.trim().length < 120 && !s.querySelector('canvas,video,iframe,svg')).length;
  const firma = s => Array.from(s.querySelectorAll('[class]')).slice(0, 12).map(e => String(e.className.baseVal !== undefined ? e.className.baseVal : e.className).split(/\s+/).filter(c => /^sn-/.test(c))[0] || '').filter(Boolean).slice(0, 4).join('|');
  let run = 1, mx = 1, ult = null; secs.forEach(s => { const f = firma(s); if (f && f === ult) { run++; mx = Math.max(mx, run); } else run = 1; ult = f; });
  o.racha_igual = secs.length >= 4 ? mx : 1;
  const conTexto = secs.filter(s => s.innerText.trim().length > 40);
  const sinMedia = conTexto.filter(s => !s.querySelector('img,svg,canvas,video,iframe,[class*="sn-comp"],[class*="sn-ilus"],[style*="background-image"]'));
  o.sin_visual = conTexto.length >= 4 ? Math.round(100 * sinMedia.length / conTexto.length) : 0;
  // semantica y metadatos
  const hs = Array.from(document.querySelectorAll('h1,h2,h3,h4')).filter(vis).map(h => +h.tagName[1]);
  o.n_h1 = document.querySelectorAll('h1').length;
  o.salto_titulos = hs.some((v, i) => i && v - hs[i - 1] > 1) ? 1 : 0;
  o.img_sin_alt = Array.from(document.images).filter(i => !i.hasAttribute('alt') && !i.closest('[aria-hidden="true"]')).length;
  o.sin_lang = document.documentElement.getAttribute('lang') ? 0 : 1;
  o.sin_title = (document.title || '').trim().length < 3 ? 1 : 0;
  o.sin_viewport = document.querySelector('meta[name=viewport]') ? 0 : 1;
  o.sin_descripcion = document.querySelector('meta[name=description]') ? 0 : 1;
  const tx = document.body.innerText;
  o.placeholders = (tx.match(/lorem|ipsum|texto aqu|t[ií]tulo aqu|your text|\[\s*(nombre|texto|t[ií]tulo|descripci)[^\]]*\]|xxx|\bTODO\b(?=:)/gi) || []).length;
  // fuentes y repeticiones
  const fam = new Set(); uni.forEach(e => { const f = getComputedStyle(e).fontFamily.split(',')[0].replace(/["']/g, '').trim().toLowerCase(); if (f) fam.add(f); });
  o.fuentes = fam.size; o.fuentes_lista = Array.from(fam).slice(0, 6);
  const cont = {}; document.querySelectorAll('p, h3, li').forEach(e => { if (!vis(e) || fx(e)) return; const t = e.innerText.trim(); if (t.length > 40) cont[t] = (cont[t] || 0) + 1; });
  o.duplicados = Object.values(cont).filter(v => v > 1).length;
  o.alto_pantallas = Math.round(10 * document.documentElement.scrollHeight / H) / 10;
  o.toques_44 = Array.from(document.querySelectorAll('.sn-btn, button, a[class*="btn"], input:not([type=hidden]), select')).filter(e => vis(e) && !e.closest('.sn-nav:not(.open),[hidden],.sn-cart') && e.getBoundingClientRect().height < 40).length;
  return o;
}
"""


# ------------------------------------------------------------------ VARA ESTRICTA (7-dic)
# Doble de exigente: lo que ya restaba, resta el doble, MAS medidas nuevas (ritmo de fondos, hover real, relleno generico,
# jerarquia de tamanos, espaciado, contraste AAA, toques de 44 px). La nota de siempre (nota / nota_v1) NO cambia.
JS_ESTRICTO = r"""
() => {
  const o = {}, H = innerHeight;
  const vis = el => { const r = el.getBoundingClientRect(), s = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none' && parseFloat(s.opacity) > 0.05; };
  const fx = el => !!el.closest('svg,script,style,noscript,[aria-hidden="true"],.sn-cargador,.sn-cart,details:not([open])');
  const px = e => parseFloat(getComputedStyle(e).fontSize);
  const med = a => { a = a.slice().sort((x, y) => x - y); return a.length ? a[Math.floor(a.length / 2)] : 0; };
  const rgba = c => { const m = c.match(/rgba?\(([^)]+)\)/); if (!m) return null; const p = m[1].split(',').map(parseFloat); return { r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1 }; };
  const lum = c => { const f = v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }; return .2126 * f(c.r) + .7152 * f(c.g) + .0722 * f(c.b); };
  // ritmo de fondos entre secciones
  const secs = Array.from(document.querySelectorAll('body > section, main > section, main > div, body > div > section')).filter(vis);
  const fondo = s => { for (let e = s; e; e = e.parentElement) { const c = getComputedStyle(e); if (c.backgroundImage !== 'none') return 'img:' + c.backgroundImage.slice(0, 40);
      const q = rgba(c.backgroundColor); if (q && q.a > .05) return [q.r, q.g, q.b].join(','); } return 'base'; };
  const fs = secs.map(fondo);
  o.n_secs = secs.length; o.fondos_distintos = new Set(fs).size; o.fondo_cambios = fs.filter((f, i) => i && f !== fs[i - 1]).length;
  // jerarquia de tamanos y espacio vertical
  const h1 = document.querySelector('h1'); o.h1_px = h1 ? Math.round(px(h1)) : 0;
  o.h2_px = Math.round(med(Array.from(document.querySelectorAll('h2')).filter(e => vis(e) && !fx(e)).map(px)));
  const ps = Array.from(document.querySelectorAll('p, li')).filter(e => vis(e) && !fx(e) && e.innerText.trim().length > 40);
  o.cuerpo_px = Math.round(med(ps.map(px)));
  const pads = secs.filter(s => !s.matches('.sn-hero')).map(s => { const c = getComputedStyle(s); return parseFloat(c.paddingTop) + parseFloat(c.paddingBottom); });
  if (pads.length >= 3) { const m = pads.reduce((a, b) => a + b, 0) / pads.length; const sd = Math.sqrt(pads.reduce((a, b) => a + (b - m) * (b - m), 0) / pads.length); o.espaciado_cv = m ? Math.round(100 * sd / m) / 100 : 0; } else o.espaciado_cv = 0;
  // relleno generico (una pista, no una prueba)
  const tx = document.body.innerText.toLowerCase();
  const gen = ['calidad y servicio', 'atención personalizada', 'atencion personalizada', 'los mejores', 'la mejor ', 'el mejor ', 'lo mejor para ti', 'tu satisfacción', 'tu satisfaccion', 'de primera calidad', 'productos de calidad', 'servicio de calidad', 'somos líderes', 'somos lideres', 'quality and service', 'personalized attention', 'world-class', 'state-of-the-art', 'cutting-edge', 'we are passionate', 'tailored to your needs', 'your satisfaction'];
  o.genericas = gen.filter(g => tx.includes(g));
  // contraste AAA (7:1; 4.5:1 en texto grande) solo donde el fondo es un color liso
  let tot = 0, malos = 0; const vistos = Array.from(document.querySelectorAll('p,li,h1,h2,h3,h4,a,button,label,span,small,td,th')).filter(e => vis(e) && !fx(e) &&
      Array.from(e.childNodes).some(n => n.nodeType === 3 && n.textContent.trim().length > 2)).slice(0, 500);
  vistos.forEach(e => { const cs = getComputedStyle(e); const fg = rgba(cs.color); if (!fg) return;
    let bg = null, capas = [], liso = true;
    for (let a = e; a; a = a.parentElement) { const c = getComputedStyle(a); if (c.backgroundImage !== 'none') { liso = false; break; }
      const q = rgba(c.backgroundColor); if (q && q.a > 0) { capas.push(q); if (q.a >= .99) break; } }
    if (!liso) return; bg = { r: 255, g: 255, b: 255 };
    for (let i = capas.length - 1; i >= 0; i--) { const q = capas[i]; bg = { r: q.a * q.r + (1 - q.a) * bg.r, g: q.a * q.g + (1 - q.a) * bg.g, b: q.a * q.b + (1 - q.a) * bg.b }; }
    const f = { r: fg.a * fg.r + (1 - fg.a) * bg.r, g: fg.a * fg.g + (1 - fg.a) * bg.g, b: fg.a * fg.b + (1 - fg.a) * bg.b };
    const L1 = lum(f), L2 = lum(bg), rt = (Math.max(L1, L2) + .05) / (Math.min(L1, L2) + .05);
    const grande = px(e) >= 24 || (px(e) >= 18.66 && parseInt(cs.fontWeight) >= 700);
    tot++; if (rt < (grande ? 4.5 : 7)) malos++; });
  o.aaa_total = tot; o.aaa_malos = malos;
  // celular: toques y letra
  o.toques_44b = Array.from(document.querySelectorAll('.sn-btn, button, a[class*="btn"], input:not([type=hidden]), select')).filter(e => vis(e) && !e.closest('.sn-nav:not(.open),[hidden],.sn-cart') && e.getBoundingClientRect().height < 44).length;
  o.texto_menor14 = ps.filter(e => px(e) < 14).length;
  return o;
}
"""


def prueba_hover(pg, maximo=5):
    """Pasa el cursor por los primeros botones visibles y mira si cambia algo (color, sombra, movimiento...). Devuelve {total, ok}."""
    tot = ok = 0
    try:
        els = pg.query_selector_all('.sn-btn, a[class*="btn"], main button, section button')
        for el in els:
            if tot >= maximo:
                break
            try:
                if not el.is_visible():
                    continue
                if el.evaluate("e => !!e.closest('.sn-nav:not(.open),[hidden],.sn-cart,.sn-cargador') || e.getBoundingClientRect().width < 20"):
                    continue
                el.scroll_into_view_if_needed(timeout=800)
                snap = "e => { const s = getComputedStyle(e); return [s.backgroundColor, s.color, s.transform, s.boxShadow, s.borderColor, s.filter, s.opacity, s.textDecorationLine, s.outlineStyle].join('|'); }"
                a = el.evaluate(snap)
                el.hover(timeout=1200)
                pg.wait_for_timeout(380)
                b = el.evaluate(snap)
                tot += 1
                ok += 1 if a != b else 0
                pg.mouse.move(0, 0)
            except Exception:
                continue
    except Exception:
        pass
    return {"total": tot, "ok": ok}


def puntuar_estricta(m, nota):
    """Nota estricta = 100 - 2 x (lo que ya restaba la vara alta) - medidas nuevas. Devuelve (nota, motivos nuevos) o (None, []) si faltan datos."""
    d, c = m["compu"], m["movil"]
    s, sm = d.get("st"), c.get("st")
    if not s or not sm:
        return None, []
    res = []
    def menos(n, motivo):
        if n > 0:
            res.append((round(n, 1), motivo))
    if s["n_secs"] >= 5:
        if s["fondos_distintos"] <= 1:
            menos(4, "todas las secciones tienen el mismo fondo")
        elif s["fondo_cambios"] < max(2, s["n_secs"] // 4):
            menos(2, "pocos cambios de fondo entre secciones (%d en %d)" % (s["fondo_cambios"], s["n_secs"]))
    h = d.get("hover") or {}
    if h.get("total", 0) >= 2:
        f = h["ok"] / h["total"]
        menos(4 if f < .5 else (2 if f < .8 else 0), "botones sin reaccion al pasar el cursor: %d de %d" % (h["total"] - h["ok"], h["total"]))
    menos(min(5, len(s["genericas"])), "frases de relleno: %s" % ", ".join(s["genericas"][:3]))
    if s["h1_px"] and s["h2_px"] and s["h1_px"] < 1.5 * s["h2_px"]:
        menos(2, "el titulo principal casi no se distingue de los subtitulos (%dpx vs %dpx)" % (s["h1_px"], s["h2_px"]))
    if s["h2_px"] and s["cuerpo_px"] and s["h2_px"] < 1.4 * s["cuerpo_px"]:
        menos(2, "los subtitulos casi no se distinguen del texto (%dpx vs %dpx)" % (s["h2_px"], s["cuerpo_px"]))
    menos(2 if s["espaciado_cv"] > .5 else 0, "espacio entre secciones muy desparejo (variacion %s)" % s["espaciado_cv"])
    if s["aaa_total"] >= 10:
        pct = 100.0 * s["aaa_malos"] / s["aaa_total"]
        menos(min(8, pct / 4), "contraste por debajo de AAA en %d de %d textos" % (s["aaa_malos"], s["aaa_total"]))
    menos(min(6, sm["toques_44b"]), "botones de menos de 44px de alto en celular: %d" % sm["toques_44b"])
    menos(3 if sm["cuerpo_px"] and sm["cuerpo_px"] < 16 else 0, "texto de cuerpo de menos de 16px en celular (%dpx)" % sm["cuerpo_px"])
    menos(min(3, sm["texto_menor14"] * .5), "parrafos de menos de 14px en celular: %d" % sm["texto_menor14"])
    base = 100 - nota
    return max(0, round(100 - 2 * base - sum(x for x, _ in res))), [r for _, r in res]


def puntuar(m):
    """Nota 0-100 (MIA, no validada con personas). Empieza en 100 y resta por problemas objetivos. Devuelve (nota, detalle)."""
    d, c = m["compu"], m["movil"]
    res = []
    def menos(n, motivo):
        if n > 0:
            res.append((round(n, 1), motivo))
    menos(min(30, 15 * len(m["errores_js"])), "errores de JavaScript: %d" % len(m["errores_js"]))
    menos(20 if c["desborde"] > 4 else 0, "en celular la pagina se sale de la pantalla (%d px)" % c["desborde"])
    menos(10 if d["desborde"] > 4 else 0, "en computadora se sale de la pantalla (%d px)" % d["desborde"])
    tot = max(1, d["textos"])
    menos(min(20, 100.0 * d["contraste_malo"] / tot), "textos con poco contraste: %d de %d" % (d["contraste_malo"], d["textos"]))
    menos(min(10, 3 * len(d["enlaces_rotos"])), "enlaces a secciones que no existen: %s" % ", ".join(d["enlaces_rotos"][:5]))
    menos(min(5, d["enlaces_vacios"]), "enlaces href=\"#\" que no hacen nada: %d" % d["enlaces_vacios"])
    menos(min(10, 5 * d["imagenes_rotas"]), "imagenes rotas: %d" % d["imagenes_rotas"])
    menos(min(10, 4 * len(d["secciones_vacias"])), "secciones casi vacias: %s" % ", ".join(d["secciones_vacias"][:4]))
    menos(min(5, c["texto_chico"] * .5), "textos menores de 12 px en celular: %d" % c["texto_chico"])
    menos(min(5, c["toques_chicos"] * .5), "botones/enlaces muy chicos para el dedo: %d" % c["toques_chicos"])
    menos(0 if d["h1_visible"] else 5, "el titulo no se ve al abrir")
    menos(0 if d["boton_visible"] else 3, "no hay boton en la primera pantalla")
    menos(15 if (d.get("h1_contraste") or 99) < 3 else 0, "el titulo principal casi no se lee (contraste %s)" % d.get("h1_contraste"))
    ex = d.get("explorador")
    if ex:
        menos(15 if not ex.get("fichas") else 0, "el explorador no tiene fichas")
        menos(15 if ex.get("fichas") and not ex.get("abre") else 0, "el explorador no abre la ficha al hacer clic")
        menos(min(10, 2 * len(ex.get("sin_ficha") or [])), "objetos de la escena sin ficha: %s" % ", ".join(ex.get("sin_ficha") or []))
    v1 = max(0, round(100 - sum(x for x, _ in res)))
    m["nota_v1"] = v1
    e, em = d.get("ex"), c.get("ex")
    if e and em:
        if e["cuerpo_px"] and e["cuerpo_px"] < 16: menos(3, "texto de cuerpo chico en computadora (%dpx; lo normal es 16 o mas)" % e["cuerpo_px"])
        if em["cuerpo_px"] and em["cuerpo_px"] < 15: menos(3, "texto de cuerpo chico en celular (%dpx)" % em["cuerpo_px"])
        if e["h1_px"] and e["h1_px"] < 40: menos(3, "el titulo es chico para un hero (%dpx)" % e["h1_px"])
        menos(min(4, 2 * e["parrafos_largos"]), "parrafos con lineas demasiado largas: %d" % e["parrafos_largos"])
        menos(min(15, 5 * max(e["superpuestos"], em["superpuestos"])), "texto encima de otro texto: %s" % ", ".join(e["superpuestos_ej"] or em["superpuestos_ej"]))
        menos(min(6, 2 * max(e["cortados"], em["cortados"])), "texto cortado por su contenedor: %d (%s)" % (max(e["cortados"], em["cortados"]), e.get("cortados_ej") or em.get("cortados_ej") or ""))
        menos(min(6, 3 * e["secciones_gigantes"]), "secciones enormes casi vacias: %d" % e["secciones_gigantes"])
        menos(0 if e["racha_igual"] < 3 else (3 if e["racha_igual"] == 3 else 5), "%d secciones seguidas con el mismo formato" % e["racha_igual"])
        menos(4 if e["sin_visual"] >= 75 else 0, "pagina casi solo texto (%d%% de secciones sin imagen ni dibujo)" % e["sin_visual"])
        menos(3 if e["n_h1"] != 1 else 0, "hay %d titulos h1 (debe haber 1)" % e["n_h1"])
        menos(2 if e["salto_titulos"] else 0, "salta niveles de titulo (h1 a h3)")
        menos(min(4, e["img_sin_alt"]), "imagenes sin texto alternativo: %d" % e["img_sin_alt"])
        menos(min(3, e["sin_lang"] + e["sin_title"] + e["sin_viewport"] + e["sin_descripcion"]), "faltan datos basicos (lang/title/viewport/description)")
        menos(8 if e["placeholders"] else 0, "quedo texto de relleno (lorem, [nombre]...)")
        menos(3 if e["fuentes"] > 3 else 0, "usa %d tipografias distintas" % e["fuentes"])
        menos(min(4, 2 * e["duplicados"]), "textos repetidos identicos: %d" % e["duplicados"])
        menos(3 if e["alto_pantallas"] < 2.2 else 0, "pagina corta (%s pantallas)" % e["alto_pantallas"])
        menos(min(5, em["toques_44"]), "botones de menos de 40px de alto en celular: %d" % em["toques_44"])
        menos(4 if d.get("hero_arte") == "ninguno" else 0, "el hero no tiene arte")
        menos(5 if e.get("hero_desalineado") else 0, "el titulo del hero y su texto no estan alineados (%s)" % e.get("hero_desal_ej"))
    return max(0, round(100 - sum(x for x, _ in res))), [r for _, r in res]


def medir(args):
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        sys.exit("Falta Playwright. Instala con:\n  pip install playwright\n  python -m playwright install chromium")
    carpeta = os.path.abspath(args.carpeta)
    if not os.path.isdir(carpeta):
        sys.exit("No existe la carpeta %s.\nPrimero genera las paginas:  python bench_paginas.py generar --etiqueta %s" % (carpeta, os.path.basename(carpeta.rstrip("/\\"))))
    gastos = {}
    try:
        with open(os.path.join(carpeta, "gastos.json"), encoding="utf-8") as fh:
            gastos = json.load(fh).get("paginas", {})
    except Exception:
        pass
    paginas = sorted(f for f in os.listdir(carpeta) if f.endswith(".html") and f != "reporte.html")
    if not paginas:
        sys.exit("No hay paginas .html en " + carpeta)
    res = {}
    with sync_playwright() as pw:
        nav = pw.chromium.launch()
        for f in paginas:
            n = f[:-5]
            m = {"errores_js": []}
            for vista, (w, h) in (("compu", (1280, 800)), ("movil", (390, 844))):
                pg = nav.new_page(viewport={"width": w, "height": h}, device_scale_factor=1, is_mobile=(vista == "movil"), has_touch=(vista == "movil"))
                errs = []
                pg.on("pageerror", lambda e, errs=errs: errs.append(str(e)[:200]))
                pg.on("console", lambda msg, errs=errs: errs.append(msg.text[:200]) if msg.type == "error" and not re.search(r"fonts\.(googleapis|gstatic)|ERR_|Failed to load resource", msg.text) else None)
                pg.goto("file:///" + os.path.join(carpeta, f).replace("\\", "/"), wait_until="load")
                pg.wait_for_timeout(4500)   # que terminen la entrada animada, las particulas y los contadores
                pg.screenshot(path=os.path.join(carpeta, "%s_%s.png" % (n, vista)))
                # recorre la pagina para que aparezca todo lo que tiene data-sn-reveal y hace una captura completa
                pg.evaluate("async () => { for (let y = 0; y < document.documentElement.scrollHeight; y += 400) { scrollTo(0, y); await new Promise(r => setTimeout(r, 120)); } scrollTo(0, 0); }")
                pg.wait_for_timeout(900)
                m[vista] = pg.evaluate(JS_MEDIR)
                m[vista]["ex"] = pg.evaluate(JS_EXIGENTE)
                m[vista]["st"] = pg.evaluate(JS_ESTRICTO)
                pg.screenshot(path=os.path.join(carpeta, "%s_%s_completa.png" % (n, vista)), full_page=True)
                if vista == "compu":
                    pg.evaluate("scrollTo(0, 0)")
                    m[vista]["hover"] = prueba_hover(pg)
                for e in errs:
                    if e not in m["errores_js"]:
                        m["errores_js"].append(e)
                pg.close()
            nota, motivos = puntuar(m)
            nota_e, motivos_e = puntuar_estricta(m, nota)
            m["nota_estricta"], m["motivos_estrictos"] = nota_e, motivos_e
            g = gastos.get(n, {})
            m.update({"nota": nota, "motivos": motivos, "costo": g.get("costo"), "segundos": g.get("segundos"),
                      "salida_tok": (g.get("uso") or {}).get("output_tokens"), "lineas_modelo": g.get("lineas_modelo"),
                      "car_final": os.path.getsize(os.path.join(carpeta, f))})
            res[n] = m
            print("%-12s nota %3d  %s" % (n, nota, "; ".join(motivos) if motivos else "sin problemas detectados"))
        nav.close()
    notas = [r["nota"] for r in res.values()]
    notas1 = [r.get("nota_v1", r["nota"]) for r in res.values()]
    notas_e = [r["nota_estricta"] for r in res.values() if r.get("nota_estricta") is not None]
    costos = [r["costo"] for r in res.values() if r.get("costo") is not None]
    resumen = {"paginas": len(res), "nota_media": round(sum(notas) / len(notas), 1), "nota_media_v1": round(sum(notas1) / len(notas1), 1),
               "nota_media_estricta": round(sum(notas_e) / len(notas_e), 1) if notas_e else None,
               "costo_medio": round(sum(costos) / len(costos), 5) if costos else None,
               "costo_por_100": (round((sum(costos) / len(costos)) * 100 / (sum(notas_e) / len(notas_e)), 5)
                                 if costos and notas_e and sum(notas_e) else None),
               "con_errores_js": sum(1 for r in res.values() if r["errores_js"]),
               "desborde_movil": sum(1 for r in res.values() if r["movil"]["desborde"] > 4),
               "contraste_malo_total": sum(r["compu"]["contraste_malo"] for r in res.values()),
               "enlaces_rotos_total": sum(len(r["compu"]["enlaces_rotos"]) for r in res.values())}
    with open(os.path.join(carpeta, "resultados.json"), "w", encoding="utf-8") as fh:
        json.dump({"resumen": resumen, "paginas": res}, fh, ensure_ascii=False, indent=1)
    filas = ["| pagina | nota | costo | salida tok | lineas | entrada | piezas | problemas |", "|---|---|---|---|---|---|---|---|"]
    for n, r in res.items():
        filas.append("| %s | %d | %s | %s | %s | %s | %d | %s |" % (n, r["nota"], ("$%.4f" % r["costo"]) if r.get("costo") is not None else "-",
                     r.get("salida_tok") or "-", r.get("lineas_modelo") or "-", r["compu"]["entrada"] or "-", len(r["compu"]["extras"]),
                     "; ".join(r["motivos"]) or "-"))
    tabla = "\n".join(filas) + "\n\n**Nota media: %s** | costo medio: %s | paginas con errores JS: %d | desborde en celular: %d\n" % (
        resumen["nota_media"], ("$%.4f" % resumen["costo_medio"]) if resumen["costo_medio"] else "-", resumen["con_errores_js"], resumen["desborde_movil"])
    with open(os.path.join(carpeta, "tabla.md"), "w", encoding="utf-8") as fh:
        fh.write(tabla)
    reporte(carpeta, res, resumen)
    print("\n" + tabla)
    print("Nota con la vara anterior (v1): %s | con la vara alta: %s | con la vara ESTRICTA (doble + medidas nuevas): %s" % (resumen["nota_media_v1"], resumen["nota_media"], resumen["nota_media_estricta"]))
    for n, r in res.items():
        if r.get("nota_estricta") is not None:
            print("  estricta %-12s %3d  %s" % (n, r["nota_estricta"], "; ".join(r["motivos_estrictos"]) or "sin problemas nuevos"))
    if resumen.get("costo_por_100"):
        print("Costo por 100 puntos (vara estricta): $%.5f  = cuanto pagas por cada 100 puntos de nota; MENOS es mejor" % resumen["costo_por_100"])
    print("Abre %s para ver todas las capturas." % os.path.join(carpeta, "reporte.html"))


def reporte(carpeta, res, resumen):
    import html as _h
    tarjetas = []
    for n, r in res.items():
        mot = "".join("<li>%s</li>" % _h.escape(x) for x in r["motivos"]) or "<li>sin problemas detectados</li>"
        tarjetas.append(
            '<article><header><h2>%s</h2><b class="nota">%d</b></header><p class="meta">%s &middot; entrada: %s &middot; tema: %s &middot; %s</p>'
            '<div class="caps"><a href="%s_compu_completa.png"><img src="%s_compu.png" alt="computadora"></a>'
            '<a href="%s_movil_completa.png"><img class="m" src="%s_movil.png" alt="celular"></a></div><ul>%s</ul>'
            '<p class="meta">piezas: %s &middot; <a href="%s.html">abrir pagina</a></p></article>' % (
                n, r["nota"], ("$%.4f" % r["costo"]) if r.get("costo") is not None else "costo -", _h.escape(r["compu"]["entrada"] or "-"),
                _h.escape(r["compu"]["tema"] or "propio"), ("%s lineas" % r["lineas_modelo"]) if r.get("lineas_modelo") else "",
                n, n, n, n, mot, _h.escape(", ".join(x.replace("sn-", "") for x in r["compu"]["extras"])), n))
    pagina = """<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Banco de paginas</title><style>
body{margin:0;font:15px/1.5 system-ui,sans-serif;background:#f4f4f1;color:#1a1a1a}main{max-width:1200px;margin:auto;padding:24px 16px}
h1{margin:0 0 4px}.res{color:#555;margin:0 0 24px}article{background:#fff;border-radius:14px;padding:16px;margin:0 0 18px;box-shadow:0 2px 10px rgba(0,0,0,.06)}
article header{display:flex;justify-content:space-between;align-items:center}article h2{margin:0;font-size:1.2rem}
.nota{font-size:1.6rem}.meta{color:#666;font-size:.9rem;margin:4px 0}.caps{display:flex;gap:12px;align-items:flex-start;overflow-x:auto}
.caps img{width:640px;max-width:70vw;border:1px solid #ddd;border-radius:8px}.caps img.m{width:200px;max-width:24vw}ul{margin:8px 0;padding-left:20px}
</style></head><body><main><h1>Banco de paginas</h1><p class="res">%s</p>%s</main></body></html>""" % (
        _h.escape("Nota media %s | costo medio %s | %d paginas | errores JS en %d | desborde en celular en %d" % (
            resumen["nota_media"], ("$%.4f" % resumen["costo_medio"]) if resumen["costo_medio"] else "-", resumen["paginas"], resumen["con_errores_js"], resumen["desborde_movil"])),
        "".join(tarjetas))
    with open(os.path.join(carpeta, "reporte.html"), "w", encoding="utf-8") as fh:
        fh.write(pagina)


# ------------------------------------------------------------------ COSTO POR CALIDAD (10-dic)
def _extendido(datos, carpeta=None):
    """Resumen + peor pagina + costo por 100 puntos. Usa la vara ESTRICTA si existe (tambien desde resultados_estricta.json, que
    guarda solo notas estrictas medidas despues); si no, la vara alta, y lo dice en 'vara'."""
    r = dict(datos.get("resumen", {}))
    pags = datos.get("paginas", {})
    if carpeta and r.get("nota_media_estricta") is None:
        ruta = os.path.join(carpeta, "resultados_estricta.json")
        if os.path.exists(ruta):
            with open(ruta, encoding="utf-8") as fh:
                ex = json.load(fh)
            r.update({k: v for k, v in ex.get("resumen", {}).items() if v is not None})
            pags = {n: dict(pags.get(n, {}), **v) for n, v in ex.get("paginas", {}).items()} or pags
    est = [p.get("nota_estricta") for p in pags.values() if p.get("nota_estricta") is not None]
    alt = [p.get("nota") for p in pags.values() if p.get("nota") is not None]
    r["peor_estricta"] = min(est) if est else None
    r["peor_alta"] = min(alt) if alt else None
    nota = r.get("nota_media_estricta") if r.get("nota_media_estricta") is not None else r.get("nota_media")
    r["vara"] = "estricta" if r.get("nota_media_estricta") is not None else "alta"
    r["nota_usada"] = nota
    r["costo_por_100"] = round(r["costo_medio"] * 100 / nota, 5) if r.get("costo_medio") and nota else None
    return r


def ranking(args):
    """Ordena varias corridas por costo por 100 puntos, pero SOLO entre las aptas (nota media >= --minimo) y marca las DOMINADAS
    (otra corrida tiene nota igual o mayor Y costo igual o menor). El cociente solo no basta: una corrida barata y mala ganaria."""
    filas = []
    for c in args.carpetas:
        try:
            with open(os.path.join(c, "resultados.json"), encoding="utf-8") as fh:
                r = _extendido(json.load(fh), c)
        except Exception as e:
            print("%-16s sin resultados (%s)" % (os.path.basename(c.rstrip("/\\")), e))
            continue
        r["nombre"] = os.path.basename(c.rstrip("/\\"))
        filas.append(r)
    if len({f.get("paginas") for f in filas}) > 1:
        print("AVISO: no todas tienen las mismas paginas (%s); la comparacion es menos justa." % ", ".join("%s=%s" % (f["nombre"], f.get("paginas")) for f in filas))
    varas = {f["vara"] for f in filas}
    if len(varas) > 1:
        print("AVISO: mezcla de varas %s; solo se comparan entre si las que usan la misma (vuelve a medir con 'medir')." % sorted(varas))
    for f in filas:
        f["apta"] = f["nota_usada"] is not None and f["nota_usada"] >= args.minimo and f.get("costo_medio") is not None
        dom = [g["nombre"] for g in filas if g is not f and g["vara"] == f["vara"] and g.get("costo_medio") is not None
               and f.get("costo_medio") is not None and g["nota_usada"] >= f["nota_usada"] and g["costo_medio"] <= f["costo_medio"]
               and (g["nota_usada"] > f["nota_usada"] or g["costo_medio"] < f["costo_medio"])]
        f["dominada_por"] = dom
    filas.sort(key=lambda f: (not f["apta"], f["vara"] != "estricta", f["costo_por_100"] if f["costo_por_100"] is not None else 9e9))
    print("%-16s %-8s %5s %5s %9s %11s  %s" % ("corrida", "vara", "nota", "peor", "costo", "costo/100p", "veredicto"))
    for f in filas:
        peor = f["peor_estricta"] if f["vara"] == "estricta" else f["peor_alta"]
        if not f["apta"]:
            ver = "no apta (nota < %s)" % args.minimo
        elif f["dominada_por"]:
            ver = "dominada por " + ", ".join(f["dominada_por"])
        else:
            ver = "en la frontera (nadie es mejor y mas barata a la vez)"
        print("%-16s %-8s %5s %5s %9s %11s  %s" % (f["nombre"], f["vara"], f["nota_usada"], peor if peor is not None else "-",
              ("$%.4f" % f["costo_medio"]) if f.get("costo_medio") else "-", ("$%.5f" % f["costo_por_100"]) if f["costo_por_100"] else "-", ver))
    print("\ncosto/100p = costo medio por pagina / nota media x 100 (menos es mejor). Solo tiene sentido entre corridas aptas y con la misma vara.")


# ------------------------------------------------------------------ COMPARAR
def comparar(args):
    def leer(c):
        with open(os.path.join(c, "resultados.json"), encoding="utf-8") as fh:
            return json.load(fh)
    a, b = leer(args.a), leer(args.b)
    ra, rb = a["resumen"], b["resumen"]
    print("%-22s %10s %10s" % ("", os.path.basename(args.a.rstrip("/\\")), os.path.basename(args.b.rstrip("/\\"))))
    ra, rb = _extendido(a, args.a), _extendido(b, args.b)
    for k in ("nota_media", "nota_media_estricta", "peor_estricta", "costo_medio", "costo_por_100", "con_errores_js", "desborde_movil",
              "contraste_malo_total", "enlaces_rotos_total"):
        print("%-22s %10s %10s" % (k, ra.get(k), rb.get(k)))
    print()
    for n in sorted(set(a["paginas"]) | set(b["paginas"])):
        pa, pb = a["paginas"].get(n, {}), b["paginas"].get(n, {})
        print("%-12s nota %4s -> %4s   costo %s -> %s" % (n, pa.get("nota", "-"), pb.get("nota", "-"), pa.get("costo", "-"), pb.get("costo", "-")))


# ------------------------------------------------------------------ DIVERSIDAD (1-dic)
_PIEZAS_ORDEN = ["sn-bento", "sn-cinta", "sn-carril", "sn-fija", "sn-planes", "sn-faq", "sn-cifras", "sn-pasos", "sn-linea", "sn-gallery",
                 "sn-carrusel", "sn-opiniones", "sn-quote", "sn-tabla", "data-sn-tabs", "sn-form", "sn-chips", "sn-card", "sn-feature", "sn-rows",
                 "sn-split", "sn-cta", "sn-banda", "sn-particulas", "sn-planeta", "sn-sistema"]


def firma(html):
    """Estructura de una pagina: tipo de hero, secuencia de secciones (por la pieza principal de cada una) y rasgos sueltos."""
    import project_lane as PL
    h = PL.quitar_kit(html)
    m = re.search(r'<section\b[^>]*class="([^"]*\bsn-hero\b[^"]*)"', h)
    hero = " ".join(sorted(c for c in (m.group(1).split() if m else []) if c.startswith("sn-hero"))) or "sin-hero"
    cuerpo = h[h.lower().find("<body"):]
    bloques = re.split(r'(?=<section\b|<div class="sn-cinta)', cuerpo)[1:]
    seq = []
    for b in bloques:
        b = b[:6000]
        k = next((p for p in _PIEZAS_ORDEN if re.search(r'(?<![\w-])%s(?![\w-])' % re.escape(p), b)), "texto")
        if "sn-hero" in b[:300]:
            k = "hero"
        seq.append(k)
    mh = re.search(r"<html\b[^>]*>", h)
    tag = mh.group(0) if mh else ""
    rasgos = {"hero:" + hero}
    for at in ("data-sn-tema", "data-sn-fuente", "data-sn-entrada"):
        mm = re.search(at + r'="([^"]+)"', tag)
        rasgos.add(at[8:] + ":" + (mm.group(1) if mm else "-"))
    for c in ("sn-card-h", "sn-card-color", "sn-card-min", "sn-grano", "sn-aurora", "sn-ola", "sn-fondo-puntos", "sn-banda"):
        if re.search(r'(?<![\w-])%s(?![\w-])' % c, h):
            rasgos.add(c)
    return seq, rasgos


def diversidad(args):
    """Parecido entre las versiones de un MISMO pedido (archivos pedido__1.html, pedido__2.html...). 0 % = totalmente distintas, 100 % = iguales.
    Mezcla: orden de secciones (difflib) y rasgos (tema, letra, entrada, tipo de hero y de tarjeta, extras; Jaccard)."""
    import difflib, itertools
    carpeta = os.path.abspath(args.carpeta)
    grupos = {}
    for f in sorted(os.listdir(carpeta)):
        m = re.match(r"(.+)__(\d+)\.html$", f)
        if m:
            with open(os.path.join(carpeta, f), encoding="utf-8") as fh:
                grupos.setdefault(m.group(1), []).append(firma(fh.read()))
    if not grupos:
        sys.exit("No hay archivos pedido__N.html (genera con --n 3).")
    total = []
    print("%-12s %8s %8s %8s   heroes / temas / entradas" % ("pedido", "orden", "rasgos", "parecido"))
    for n, fs in grupos.items():
        o, r = [], []
        for a, b in itertools.combinations(fs, 2):
            o.append(difflib.SequenceMatcher(None, a[0], b[0]).ratio())
            r.append(len(a[1] & b[1]) / max(1, len(a[1] | b[1])))
        if not o:
            continue
        po, pr = sum(o) / len(o), sum(r) / len(r)
        par = (po + pr) / 2
        total.append(par)
        def lista(pref):
            return ",".join(sorted({x.split(":", 1)[1] for f in fs for x in f[1] if x.startswith(pref)}))
        print("%-12s %7.0f%% %7.0f%% %7.0f%%   %s / %s / %s" % (n, po * 100, pr * 100, par * 100, lista("hero:"), lista("tema:"), lista("entrada:")))
    print("\nParecido medio entre versiones del mismo pedido: %.0f%%  (mas bajo = mas variedad)" % (100 * sum(total) / len(total)))
    with open(os.path.join(carpeta, "diversidad.json"), "w", encoding="utf-8") as fh:
        json.dump({n: [{"orden": f[0], "rasgos": sorted(f[1])} for f in fs] for n, fs in grupos.items()}, fh, ensure_ascii=False, indent=1)


def intenciones(args):
    """11-dic: (1) si cada pagina siguio la RECETA de su intencion (marcas presentes, cosas prohibidas coladas) y
    (2) cuanto se parecen paginas de intenciones DISTINTAS (0 % = nada que ver, 100 % = iguales). Gratis, sin API."""
    import difflib, itertools
    import project_lane as PL
    try:
        import recetas_web as RW
    except Exception:
        sys.exit("Falta src/core/recetas_web.py")
    carpeta = os.path.abspath(args.carpeta)
    filas, firmas = [], {}
    for f in sorted(os.listdir(carpeta)):
        m = re.match(r"(.+?)(?:__(\d+))?\.html$", f)
        if not m or m.group(1) not in PEDIDOS:
            continue
        nombre = m.group(1)
        with open(os.path.join(carpeta, f), encoding="utf-8") as fh:
            h = fh.read()
        receta = RW.detectar(PEDIDOS[nombre]) if os.environ.get("SOVNODE_RECETAS", "1") != "0" else None
        if receta is None:   # con las recetas apagadas igual se revisa contra la receta que LE TOCARIA
            _old = os.environ.get("SOVNODE_RECETAS"); os.environ["SOVNODE_RECETAS"] = "1"
            receta = RW.detectar(PEDIDOS[nombre])
            if _old is None:
                os.environ.pop("SOVNODE_RECETAS", None)
            else:
                os.environ["SOVNODE_RECETAS"] = _old
        r = RW.revisar(PL.quitar_kit(h), receta["id"]) if receta else {}
        firmas.setdefault(nombre, []).append(firma(h))
        filas.append((f, receta["id"] if receta else "-", r))
    if not filas:
        sys.exit("No hay paginas .html de pedidos conocidos en esa carpeta.")
    print("%-26s %-12s %-8s %s" % ("pagina", "receta", "marcas", "faltan / coladas"))
    tot_m = tot_de = coladas = 0
    for f, rid, r in filas:
        if r:
            tot_m += r["marcas"]; tot_de += r["de"]; coladas += len(r["coladas"])
            print("%-26s %-12s %d de %d   %s / %s" % (f[:26], rid, r["marcas"], r["de"], ",".join(r["faltan"]) or "-", ",".join(r["coladas"]) or "-"))
    def sim(a, b):
        return (difflib.SequenceMatcher(None, a[0], b[0]).ratio() + len(a[1] & b[1]) / max(1, len(a[1] | b[1]))) / 2
    cruz = [sim(a, b) for (n1, f1), (n2, f2) in itertools.combinations(firmas.items(), 2) for a in f1 for b in f2]
    misma = [sim(a, b) for fs in firmas.values() for a, b in itertools.combinations(fs, 2)]
    res = {"receta_cumplida_pct": round(100.0 * tot_m / max(1, tot_de), 1), "prohibidas_coladas": coladas,
           "parecido_entre_intenciones_pct": round(100.0 * sum(cruz) / max(1, len(cruz)), 1),
           "parecido_misma_intencion_pct": round(100.0 * sum(misma) / max(1, len(misma)), 1) if misma else None, "paginas": len(filas)}
    print("\nReceta cumplida: %.0f%% de las marcas | cosas prohibidas coladas: %d" % (res["receta_cumplida_pct"], coladas))
    print("Parecido entre intenciones distintas: %.0f%%  (mas bajo = cada tipo de pagina tiene su personalidad)" % res["parecido_entre_intenciones_pct"])
    if misma:
        print("Parecido entre versiones de la misma intencion: %.0f%%  (mas bajo = mas variedad)" % res["parecido_misma_intencion_pct"])
    with open(os.path.join(carpeta, "intenciones.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=1)


def main():
    ap = argparse.ArgumentParser(description="Banco de prueba de las paginas de SovNode")
    sp = ap.add_subparsers(dest="cmd")
    g = sp.add_parser("generar"); g.add_argument("--solo"); g.add_argument("--etiqueta"); g.add_argument("--n", type=int, default=1, help="repeticiones de cada pedido (para medir variedad)")
    g.add_argument("--motor", choices=["haiku", "local"], default="haiku"); g.add_argument("--url", default="http://127.0.0.1:8080")
    g.add_argument("--nombre-modelo", dest="nombre_modelo", default="qwen3.5-9b-oq-q4km"); g.add_argument("--max-salida", dest="max_salida", type=int, default=14000)
    g.add_argument("--modelo", default=None, help="modelo de la nube (por defecto claude-haiku-5-5)")
    g.add_argument("--arquitecto", default=None, help="modelo que planea antes (p. ej. claude-sonnet-5-5); MODELO escribe")
    g.add_argument("--semilla", type=int, default=None, help="fija la direccion de diseno sorteada (mismas direcciones entre modelos)")
    dv = sp.add_parser("diversidad"); dv.add_argument("carpeta")
    it_ = sp.add_parser("intenciones"); it_.add_argument("carpeta")
    m = sp.add_parser("medir"); m.add_argument("carpeta")
    c = sp.add_parser("comparar"); c.add_argument("a"); c.add_argument("b")
    rk = sp.add_parser("ranking", help="ordena corridas por costo por 100 puntos y marca las dominadas")
    rk.add_argument("carpetas", nargs="+"); rk.add_argument("--minimo", type=float, default=80.0, help="nota media minima para ser apta")
    a = ap.parse_args()
    if a.cmd == "generar":
        generar(a)
    elif a.cmd == "medir":
        medir(a)
    elif a.cmd == "comparar":
        comparar(a)
    elif a.cmd == "ranking":
        ranking(a)
    elif a.cmd == "diversidad":
        diversidad(a)
    elif a.cmd == "intenciones":
        intenciones(a)
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
