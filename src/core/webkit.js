/* SNKIT v1 (1.9) - kit web de SovNode: 10 composiciones de hero (collage, pila, cel, web, dato, mosaico, foco, arco, vidrio, mancha) y secciones diagonal/malla, explorador para temas (escena + fichas), piezas de estructura (bento, cinta, carril, seccion fija), planetas 3D, entradas animadas, particulas, WhatsApp, abierto ahora, visor, opiniones, cabecera inteligente, menu movil, filtros, aparicion al scroll, formularios validados, carrito, profundidad 3D, contadores, pestanas, precios mensual/anual y preguntas. Se activa solo por atributos data-sn-*. */
const SN = (() => {
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  function menu() {
    $$('[data-sn-menu]').forEach(b => {
      const nav = $('.sn-nav', b.closest('header') || document) || $('.sn-nav');
      if (!nav) return;
      b.setAttribute('aria-expanded', 'false');
      b.addEventListener('click', () => { const o = nav.classList.toggle('open'); b.setAttribute('aria-expanded', String(o)); });
      $$('a', nav).forEach(a => a.addEventListener('click', () => { nav.classList.remove('open'); b.setAttribute('aria-expanded', 'false'); }));
    });
  }
  function filtros() {
    $$('[data-sn-filtro]').forEach(ch => ch.addEventListener('click', () => {
      const grupo = ch.parentElement;
      $$('[data-sn-filtro]', grupo).forEach(c => c.classList.toggle('on', c === ch));
      const f = ch.dataset.snFiltro, ambito = ch.closest('section') || document;
      let n = 0;
      $$('[data-sn-cat]', ambito).forEach(c => {
        const ok = f === 'todos' || c.dataset.snCat.split(/\s+/).includes(f);
        c.style.display = ok ? '' : 'none';
        if (ok) n++;
      });
      const e = $('.sn-empty', ambito);
      if (e) e.style.display = n ? 'none' : 'block';
    }));
  }
  function reveal() {
    const els = $$('[data-sn-reveal]');
    if (!els.length || !('IntersectionObserver' in window)) return;
    document.documentElement.classList.add('sn-js');
    const io = new IntersectionObserver(es => es.forEach(e => {
      if (!e.isIntersecting) return;
      e.target.classList.add('in');
      io.unobserve(e.target);
      setTimeout(() => { e.target.removeAttribute('data-sn-reveal'); e.target.classList.remove('in'); }, 800);
    }), { threshold: 0.12 });
    els.forEach(el => io.observe(el));
  }
  function forms() {
    $$('form[data-sn-form]').forEach(f => {
      f.noValidate = true;
      let ok = $('.sn-ok', f);
      if (!ok) { ok = document.createElement('div'); ok.className = 'sn-ok'; ok.setAttribute('role', 'status'); f.appendChild(ok); }
      const campos = $$('input,select,textarea', f).filter(x => x.type !== 'submit' && x.type !== 'hidden' && x.type !== 'button');
      const marcar = (x, msg) => {
        const w = x.closest('.sn-field') || x.parentElement;
        w.classList.toggle('bad', !!msg);
        let s = $('.sn-err', w);
        if (!s) { s = document.createElement('span'); s.className = 'sn-err'; w.appendChild(s); }
        s.textContent = msg || '';
        return !msg;
      };
      const revisar = x => {
        const v = (x.value || '').trim();
        if (x.type === 'checkbox') return marcar(x, x.required && !x.checked ? 'Debes aceptar para continuar.' : '');
        if (x.required && !v) return marcar(x, 'Completa este campo.');
        if (!v) return marcar(x, '');
        if (x.type === 'email' && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v)) return marcar(x, 'Escribe un correo válido.');
        if (x.dataset.snMin && v.length < Number(x.dataset.snMin)) return marcar(x, 'Mínimo ' + x.dataset.snMin + ' caracteres.');
        if (x.type === 'number' && (x.min !== '' || x.max !== '')) {
          const n = Number(v);
          if (isNaN(n) || (x.min !== '' && n < Number(x.min)) || (x.max !== '' && n > Number(x.max))) return marcar(x, 'Debe estar entre ' + (x.min || '0') + ' y ' + (x.max || '...') + '.');
        }
        if (x.type === 'date') {
          const d = new Date(v + 'T00:00:00'), hoy = new Date(); hoy.setHours(0, 0, 0, 0);
          if (x.hasAttribute('data-sn-futuro') && d < hoy) return marcar(x, 'Elige una fecha de hoy en adelante.');
          if (x.dataset.snDespues) {
            const o = $(x.dataset.snDespues, f);
            if (o && o.value && d <= new Date(o.value + 'T00:00:00')) return marcar(x, 'Debe ser posterior a la fecha de llegada.');
          }
        }
        return marcar(x, '');
      };
      campos.forEach(x => x.addEventListener('input', () => marcar(x, '')));
      f.addEventListener('submit', e => {
        e.preventDefault();
        ok.classList.remove('show');
        let bien = true;
        campos.forEach(x => { if (!revisar(x)) bien = false; });
        if (!bien) { const primero = $('.bad input,.bad select,.bad textarea', f); if (primero) primero.focus(); return; }
        const val = {};
        campos.forEach(x => { val[x.name || x.id] = x.value; });
        const plantilla = f.dataset.snOk || 'Gracias, recibimos tu solicitud (demostración: no se envía nada).';
        ok.textContent = plantilla.replace(/\{(\w+)\}/g, (m, k) => (val[k] !== undefined ? val[k] : ''));
        ok.classList.add('show');
        f.reset();
      });
    });
  }
  function carrito() {
    const botones = $$('[data-sn-add]');
    if (!botones.length) return;
    const items = [];
    const panel = $('.sn-cart');
    const moneda = document.body.dataset.snMoneda || '$';
    const fmt = n => moneda + n.toFixed(2);
    function pintar() {
      const lista = $('[data-sn-cart-list]'), total = $('[data-sn-cart-total]'), vacio = $('.sn-cart-empty');
      if (lista) {
        lista.textContent = '';
        items.forEach((it, i) => {
          const li = document.createElement('li');
          const a = document.createElement('span'); a.textContent = it.nombre + ' x' + it.cant;
          const b = document.createElement('span'); b.textContent = fmt(it.precio * it.cant) + ' ';
          const x = document.createElement('button'); x.className = 'sn-btn sn-btn-ghost'; x.textContent = 'x'; x.setAttribute('aria-label', 'Quitar ' + it.nombre);
          x.style.padding = '2px 10px';
          x.addEventListener('click', () => { items.splice(i, 1); pintar(); });
          b.appendChild(x); li.append(a, b); lista.appendChild(li);
        });
      }
      const suma = items.reduce((s, it) => s + it.precio * it.cant, 0), cuenta = items.reduce((s, it) => s + it.cant, 0);
      if (total) total.textContent = fmt(suma);
      $$('[data-sn-cart-count]').forEach(c => { c.textContent = String(cuenta); });
      if (vacio) vacio.style.display = items.length ? 'none' : 'block';
    }
    botones.forEach(b => b.addEventListener('click', () => {
      const nombre = b.dataset.snAdd, precio = parseFloat(b.dataset.price) || 0;
      const ya = items.find(i => i.nombre === nombre);
      if (ya) ya.cant++; else items.push({ nombre, precio, cant: 1 });
      pintar();
      const t = b.textContent; b.textContent = 'Agregado'; setTimeout(() => { b.textContent = t; }, 900);
    }));
    $$('[data-sn-cart-toggle]').forEach(t => t.addEventListener('click', () => { if (panel) panel.classList.toggle('open'); }));
    $$('[data-sn-cart-close]').forEach(t => t.addEventListener('click', () => { if (panel) panel.classList.remove('open'); }));
    $$('[data-sn-checkout]').forEach(t => t.addEventListener('click', () => {
      const m = $('[data-sn-cart-msg]');
      if (!items.length) { if (m) m.textContent = 'Tu carrito está vacío.'; return; }
      items.length = 0; pintar();
      if (m) m.textContent = 'Gracias por tu compra (demostración: no se cobró nada).';
    }));
    pintar();
  }
  function profundidad() {
    // atributo data-sn-3d en el body: relieve (CSS), inclinacion de tarjetas y capas del hero con paralaje. data-sn-tilt sirve suelto en cualquier elemento.
    const todo = document.body.hasAttribute('data-sn-3d');
    if (todo) $$('.sn-card, .sn-feature').forEach(c => { if (!c.hasAttribute('data-sn-tilt')) c.setAttribute('data-sn-tilt', ''); });
    const fino = window.matchMedia && matchMedia('(hover: hover) and (pointer: fine)').matches && !matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (!fino) return;   // en celulares y con 'reducir movimiento' solo queda el relieve, sin movimiento
    $$('[data-sn-tilt]').forEach(el => {
      const max = parseFloat(el.dataset.snTilt) || 6;
      let raf = 0;
      el.addEventListener('pointermove', e => {
        const r = el.getBoundingClientRect(), x = (e.clientX - r.left) / r.width, y = (e.clientY - r.top) / r.height;
        cancelAnimationFrame(raf);
        raf = requestAnimationFrame(() => {
          el.style.transform = 'perspective(900px) rotateX(' + ((0.5 - y) * max * 2).toFixed(2) + 'deg) rotateY(' + ((x - 0.5) * max * 2).toFixed(2) + 'deg) translateY(-4px)';
          el.style.setProperty('--sn-gx', (x * 100).toFixed(1) + '%');
          el.style.setProperty('--sn-gy', (y * 100).toFixed(1) + '%');
        });
      });
      el.addEventListener('pointerleave', () => { cancelAnimationFrame(raf); el.style.transform = ''; });
    });
    if (!todo) return;
    $$('.sn-ilus').forEach(il => {
      const zona = il.closest('section') || il, capas = $$(':scope > .sn-i', il);
      let raf = 0;
      zona.addEventListener('pointermove', e => {
        const r = zona.getBoundingClientRect(), x = (e.clientX - r.left) / r.width - 0.5, y = (e.clientY - r.top) / r.height - 0.5;
        cancelAnimationFrame(raf);
        raf = requestAnimationFrame(() => capas.forEach((c, i) => {
          const k = i === 0 ? 12 : 26 + i * 8;   // el icono grande se mueve poco (lejos), los flotantes mas (cerca)
          c.style.translate = (x * k).toFixed(1) + 'px ' + (y * k).toFixed(1) + 'px';
        }));
      });
      zona.addEventListener('pointerleave', () => { cancelAnimationFrame(raf); capas.forEach(c => { c.style.translate = ''; }); });
    });
  }
  function contadores() {
    // <b data-sn-contar="1200" data-sn-prefijo="$" data-sn-sufijo="+">1200+</b>: cuenta desde 0 al verse (el HTML ya trae el numero final)
    const els = $$('[data-sn-contar]');
    if (!els.length) return;
    const lang = document.documentElement.lang || 'es';
    const pinta = (el, v) => {
      const dec = (String(el.dataset.snContar).split('.')[1] || '').length;
      el.textContent = (el.dataset.snPrefijo || '') + Number(v).toLocaleString(lang, { minimumFractionDigits: dec, maximumFractionDigits: dec }) + (el.dataset.snSufijo || '');
    };
    const quieto = !('IntersectionObserver' in window) || (window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches);
    if (quieto) { els.forEach(el => pinta(el, Number(el.dataset.snContar) || 0)); return; }   // el HTML ya trae el numero final: se deja hasta que se vea
    const io = new IntersectionObserver(es => es.forEach(e => {
      if (!e.isIntersecting) return;
      io.unobserve(e.target);
      const el = e.target, fin = Number(el.dataset.snContar) || 0, t0 = performance.now(), dur = 1400;
      const paso = t => { const k = Math.min(1, (t - t0) / dur), f = 1 - Math.pow(1 - k, 3); pinta(el, fin * f); if (k < 1) requestAnimationFrame(paso); else pinta(el, fin); };
      requestAnimationFrame(paso);
    }), { threshold: 0.4 });
    els.forEach(el => io.observe(el));
  }
  function pestanas() {
    // <div data-sn-tabs><div class="sn-tablist"><button data-sn-tab="a" class="on">..</button>..</div><div data-sn-panel="a">..</div><div data-sn-panel="b" hidden>..</div></div>
    $$('[data-sn-tabs]').forEach(caja => {
      const tabs = $$('[data-sn-tab]', caja), panels = $$('[data-sn-panel]', caja);
      if (!tabs.length) return;
      const lista = tabs[0].parentElement; lista.setAttribute('role', 'tablist');
      const activar = (b, foco) => {
        tabs.forEach(t => { const on = t === b; t.classList.toggle('on', on); t.setAttribute('aria-selected', String(on)); t.tabIndex = on ? 0 : -1; });
        panels.forEach(p => { p.hidden = p.dataset.snPanel !== b.dataset.snTab; });
        if (foco) b.focus();
      };
      tabs.forEach((t, i) => {
        t.setAttribute('role', 'tab');
        t.addEventListener('click', () => activar(t));
        t.addEventListener('keydown', e => {
          if (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft') return;
          e.preventDefault();
          activar(tabs[(i + (e.key === 'ArrowRight' ? 1 : tabs.length - 1)) % tabs.length], true);
        });
      });
      panels.forEach(p => p.setAttribute('role', 'tabpanel'));
      activar(tabs.find(t => t.classList.contains('on')) || tabs[0]);
    });
  }
  function periodo() {
    // <div class="sn-periodo" data-sn-periodo><button data-sn-p="mensual" class="on">Mensual</button><button data-sn-p="anual">Anual</button></div>
    // y en los planes: <span data-sn-mensual="$19" data-sn-anual="$190"></span> (cualquier elemento con esos atributos dentro de la seccion)
    $$('[data-sn-periodo]').forEach(sel => {
      const botones = $$('[data-sn-p]', sel), ambito = sel.closest('section') || document;
      const poner = b => {
        botones.forEach(x => { x.classList.toggle('on', x === b); x.setAttribute('aria-pressed', String(x === b)); });
        const k = b.dataset.snP === 'anual' ? 'snAnual' : 'snMensual';
        $$('[data-sn-mensual],[data-sn-anual]', ambito).forEach(el => { if (el.dataset[k] !== undefined) el.textContent = el.dataset[k]; });
      };
      botones.forEach(b => b.addEventListener('click', () => poner(b)));
      if (botones.length) poner(botones.find(b => b.classList.contains('on')) || botones[0]);
    });
  }
  function faq() {
    // <div class="sn-faq" data-sn-uno>: al abrir una pregunta se cierran las demas
    $$('.sn-faq[data-sn-uno]').forEach(f => $$('details', f).forEach(d => d.addEventListener('toggle', () => {
      if (d.open) $$('details', f).forEach(o => { if (o !== d) o.open = false; });
    })));
  }
  const ES = () => !/^en/i.test(document.documentElement.lang || 'es');
  function aviso(texto) {
    let a = $('.sn-aviso');
    if (!a) { a = document.createElement('div'); a.className = 'sn-aviso'; a.setAttribute('role', 'status'); document.body.appendChild(a); }
    a.textContent = texto; a.classList.add('ver');
    clearTimeout(aviso._t); aviso._t = setTimeout(() => a.classList.remove('ver'), 3200);
  }
  function whatsapp() {
    // <a class="sn-wa" data-sn-wa="50760000000" data-sn-wa-texto="Hola">..</a>. Un numero de ejemplo (0000..., menos de 8 digitos) NO abre
    // WhatsApp: podria ser el de una persona real. Avisa que hay que cambiarlo.
    $$('[data-sn-wa]').forEach(a => {
      const num = String(a.dataset.snWa || '').replace(/\D/g, '');
      const ejemplo = num.length < 8 || /^(\d)\1+$/.test(num) || /12345678/.test(num) || /(\d)\1{6,}/.test(num) || /0{6,}$/.test(num);   // 0000000000, 5555555555, +507 1234-5678...
      if (!a.querySelector('svg')) {
        a.insertAdjacentHTML('afterbegin', '<svg viewBox="0 0 24 24" aria-hidden="true"><path class="sn-wa-b" d="M7 3h10a5 5 0 0 1 5 5v5a5 5 0 0 1-5 5h-1.5l2.5 4-6.5-4H7a5 5 0 0 1-5-5V8a5 5 0 0 1 5-5z"/><path class="sn-wa-t" d="M9.4 7.4c-.5.4-.7 1.1-.4 1.9.7 1.8 2 3.1 3.8 3.8.8.3 1.5.1 1.9-.4"/><rect class="sn-wa-p" x="8.3" y="6.1" width="2.6" height="2.1" rx=".8" transform="rotate(-45 9.6 7.15)"/><rect class="sn-wa-p" x="13.9" y="11.7" width="2.6" height="2.1" rx=".8" transform="rotate(-45 15.2 12.75)"/></svg>');
      }
      const txt = a.lastChild && a.lastChild.nodeType === 3 ? a.lastChild : null;
      if (txt && txt.textContent.trim()) { const s = document.createElement('span'); s.textContent = txt.textContent.trim(); a.replaceChild(s, txt); }
      if (!a.getAttribute('aria-label')) a.setAttribute('aria-label', 'WhatsApp');
      if (ejemplo) {
        a.setAttribute('href', '#');
        a.addEventListener('click', e => { e.preventDefault(); aviso(ES() ? 'Número de WhatsApp de ejemplo: cámbialo por el real.' : 'Sample WhatsApp number: replace it with the real one.'); });
      } else {
        a.href = 'https://wa.me/' + num + (a.dataset.snWaTexto ? '?text=' + encodeURIComponent(a.dataset.snWaTexto) : '');
        a.target = '_blank'; a.rel = 'noopener';
      }
    });
  }
  const DIAS = { dom: 0, sun: 0, lun: 1, mon: 1, mar: 2, tue: 2, mie: 3, wed: 3, jue: 4, thu: 4, vie: 5, fri: 5, sab: 6, sat: 6 };
  const NOMBRES = { es: ['domingo', 'lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado'], en: ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'] };
  function leerHorario(txt) {
    // "lun-vie 08:00-20:00; sab 09:00-14:00 16:00-19:00; dom cerrado" -> [[[ini,fin]...] x 7 dias] en minutos (fin > 1440 si pasa la medianoche)
    const sem = [[], [], [], [], [], [], []];
    const dia = s => DIAS[s.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().slice(0, 3)];
    String(txt || '').split(/[;\n|]/).forEach(seg => {
      seg = seg.trim(); if (!seg) return;
      const m = seg.match(/^([^\d]+?)\s*[:]?\s*((?:\d|cerrad|closed).*)$/i);
      if (!m) return;
      const dTxt = m[1].trim().toLowerCase(), hTxt = m[2];
      let dias = [];
      if (/todos|diario|daily|every|cada dia/.test(dTxt)) dias = [0, 1, 2, 3, 4, 5, 6];
      else dTxt.split(/\s*(?:,|\by\b|\band\b)\s*/).forEach(p => {
        const r = p.split(/\s*(?:-|a|to)\s+|\s*-\s*/).map(dia);
        if (r.length > 1 && r[0] !== undefined && r[r.length - 1] !== undefined) { let d = r[0]; for (let k = 0; k < 7; k++) { dias.push(d); if (d === r[r.length - 1]) break; d = (d + 1) % 7; } }
        else if (r[0] !== undefined) dias.push(r[0]);
      });
      if (/cerrad|closed/i.test(hTxt)) { dias.forEach(d => { sem[d] = []; }); return; }
      const tramos = [];
      hTxt.replace(/(\d{1,2})(?::(\d{2}))?\s*(am|pm)?\s*(?:-|a|to|–)\s*(\d{1,2})(?::(\d{2}))?\s*(am|pm)?/gi, (_, h1, m1, p1, h2, m2, p2) => {
        const aMin = (h, mi, p) => { h = Number(h) % 24; if (p) { p = p.toLowerCase(); if (p === 'pm' && h < 12) h += 12; if (p === 'am' && h === 12) h = 0; } return h * 60 + Number(mi || 0); };
        const ini = aMin(h1, m1, p1 || p2); let fin = aMin(h2, m2, p2);
        if (fin <= ini) fin += 1440;
        tramos.push([ini, fin]);
      });
      dias.forEach(d => { sem[d] = tramos.slice(); });
    });
    return sem;
  }
  function ahoraEn(zona) {
    try {
      if (zona) {
        const p = new Intl.DateTimeFormat('en-US', { timeZone: zona, weekday: 'short', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }).formatToParts(new Date());
        const v = t => (p.find(x => x.type === t) || {}).value;
        return { dia: ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'].indexOf(v('weekday')), min: Number(v('hour')) * 60 + Number(v('minute')) };
      }
    } catch (e) { /* zona invalida: hora del visitante */ }
    const d = new Date(); return { dia: d.getDay(), min: d.getHours() * 60 + d.getMinutes() };
  }
  function abierto() {
    const els = $$('[data-sn-horario]');
    if (!els.length) return;
    const hhmm = m => { m = ((m % 1440) + 1440) % 1440; return String(Math.floor(m / 60)).padStart(2, '0') + ':' + String(m % 60).padStart(2, '0'); };
    const pintar = () => els.forEach(el => {
      const sem = leerHorario(el.dataset.snHorario), es = ES(), n = es ? NOMBRES.es : NOMBRES.en, ah = ahoraEn(el.dataset.snZona);
      if (!sem.some(d => d.length)) return;
      let cierre = null;
      sem[ah.dia].forEach(([a, b]) => { if (ah.min >= a && ah.min < b) cierre = b; });
      sem[(ah.dia + 6) % 7].forEach(([a, b]) => { if (b > 1440 && ah.min < b - 1440) cierre = b - 1440; });
      el.classList.toggle('si', cierre !== null); el.classList.toggle('no', cierre === null);
      if (cierre !== null) { el.textContent = (es ? 'Abierto ahora · cierra a las ' : 'Open now · closes at ') + hhmm(cierre); return; }
      for (let k = 0; k < 8; k++) {
        const d = (ah.dia + k) % 7, prox = sem[d].map(t => t[0]).filter(a => k > 0 || a > ah.min).sort((x, y) => x - y)[0];
        if (prox === undefined) continue;
        const cuando = k === 0 ? (es ? 'hoy' : 'today') : k === 1 ? (es ? 'mañana' : 'tomorrow') : (es ? 'el ' + n[d] : 'on ' + n[d]);
        el.textContent = (es ? 'Cerrado · abre ' : 'Closed · opens ') + cuando + (es ? ' a las ' : ' at ') + hhmm(prox);
        return;
      }
      el.textContent = es ? 'Cerrado' : 'Closed';
    });
    pintar(); setInterval(pintar, 60000);
  }
  function visor() {
    // galerias: clic en una foto/tile la amplia; flechas, teclado y Esc
    const tiles = $$('.sn-gallery .sn-tile');
    if (!tiles.length) return;
    let caja = null, actual = 0, lista = [], volver = null;
    const pie = t => (t.querySelector('figcaption') || {}).textContent || t.dataset.snTitulo || t.getAttribute('aria-label') || '';
    const mostrar = i => {
      actual = (i + lista.length) % lista.length;
      const marco = $('.sn-visor-marco', caja); marco.textContent = '';
      const copia = lista[actual].cloneNode(true); copia.removeAttribute('tabindex'); marco.appendChild(copia);
      $('.sn-visor-pie', caja).textContent = pie(lista[actual]);
    };
    const cerrar = () => { if (!caja) return; caja.classList.remove('open'); setTimeout(() => { caja.hidden = true; }, 200); document.removeEventListener('keydown', teclas); if (volver) volver.focus(); };
    const teclas = e => { if (e.key === 'Escape') cerrar(); else if (e.key === 'ArrowRight') mostrar(actual + 1); else if (e.key === 'ArrowLeft') mostrar(actual - 1); };
    const abrir = (t) => {
      if (!caja) {
        caja = document.createElement('div'); caja.className = 'sn-visor'; caja.setAttribute('role', 'dialog'); caja.setAttribute('aria-modal', 'true');
        caja.innerHTML = '<div><div class="sn-visor-marco"></div><p class="sn-visor-pie"></p></div><button class="sn-v-ant" aria-label="Anterior">&#8249;</button><button class="sn-v-sig" aria-label="Siguiente">&#8250;</button><button class="sn-v-cerrar" aria-label="Cerrar">&#215;</button>';
        document.body.appendChild(caja);
        $('.sn-v-cerrar', caja).addEventListener('click', cerrar);
        $('.sn-v-ant', caja).addEventListener('click', () => mostrar(actual - 1));
        $('.sn-v-sig', caja).addEventListener('click', () => mostrar(actual + 1));
        caja.addEventListener('click', e => { if (e.target === caja) cerrar(); });
      }
      lista = $$('.sn-tile', t.closest('.sn-gallery')); volver = t;
      const una = lista.length < 2; $('.sn-v-ant', caja).hidden = una; $('.sn-v-sig', caja).hidden = una;
      caja.hidden = false; mostrar(lista.indexOf(t)); requestAnimationFrame(() => caja.classList.add('open'));
      document.addEventListener('keydown', teclas); $('.sn-v-cerrar', caja).focus();
    };
    tiles.forEach(t => {
      t.tabIndex = 0; t.setAttribute('role', 'button');
      if (!t.getAttribute('aria-label')) t.setAttribute('aria-label', (ES() ? 'Ampliar ' : 'Enlarge ') + pie(t));
      t.addEventListener('click', () => abrir(t));
      t.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); abrir(t); } });
    });
  }
  function opiniones() {
    $$('[data-sn-nota]').forEach(s => {
      const n = Math.max(0, Math.min(5, parseFloat(String(s.dataset.snNota).replace(',', '.')) || 0));
      s.style.setProperty('--p', (n / 5 * 100) + '%'); s.setAttribute('role', 'img');
      s.setAttribute('aria-label', String(n).replace('.', ES() ? ',' : '.') + (ES() ? ' de 5 estrellas' : ' out of 5 stars'));
    });
    $$('.sn-quote cite').forEach(c => { const t = c.textContent.trim(); if (t && !c.dataset.inicial) c.dataset.inicial = t.charAt(0).toUpperCase(); });
    $$('[data-sn-carrusel]').forEach(car => {
      if ($(':scope > .sn-pista', car)) return;
      const items = Array.from(car.children); if (!items.length) return;
      const pista = document.createElement('div'); pista.className = 'sn-pista'; items.forEach(i => pista.appendChild(i)); car.appendChild(pista);
      const ctrl = document.createElement('div'); ctrl.className = 'sn-carrusel-ctrl';
      ctrl.innerHTML = '<button aria-label="Anterior">&#8249;</button><div class="sn-puntos"></div><button aria-label="Siguiente">&#8250;</button>';
      car.appendChild(ctrl);
      const puntos = $('.sn-puntos', ctrl);
      items.forEach((_, k) => { const b = document.createElement('button'); b.setAttribute('aria-label', (ES() ? 'Opinión ' : 'Review ') + (k + 1)); b.addEventListener('click', () => ir(k)); puntos.appendChild(b); });
      const paso = () => (items[1] ? items[1].offsetLeft - items[0].offsetLeft : pista.clientWidth);
      const indice = () => Math.round(pista.scrollLeft / Math.max(1, paso()));
      const ir = k => { const max = Math.max(0, items.length - Math.round(pista.clientWidth / Math.max(1, paso()))); k = k > max ? 0 : (k < 0 ? max : k); pista.scrollTo({ left: k * paso() }); };
      const marcar = () => { const i = indice(); $$('button', puntos).forEach((b, k) => b.classList.toggle('on', k === i)); };
      const [ant, sig] = $$(':scope > button', ctrl);
      ant.addEventListener('click', () => ir(indice() - 1)); sig.addEventListener('click', () => ir(indice() + 1));
      pista.addEventListener('scroll', () => { cancelAnimationFrame(marcar._r); marcar._r = requestAnimationFrame(marcar); }, { passive: true });
      marcar();
      // 1-dic (banco): en computadora las 3 opiniones caben a la vez y los puntos y flechas no hacian nada. Solo se muestran
      // tantos puntos como posiciones reales haya, y ningun control si todo cabe.
      const ajustar = () => {
        const vis = Math.max(1, Math.round(pista.clientWidth / Math.max(1, paso()))), pos = Math.max(1, items.length - vis + 1);
        $$('button', puntos).forEach((b, k) => { b.style.display = k < pos ? '' : 'none'; });
        ctrl.style.display = pos > 1 ? '' : 'none';
        car._snPos = pos;
      };
      ajustar();
      if ('ResizeObserver' in window) new ResizeObserver(ajustar).observe(pista); else window.addEventListener('resize', ajustar);
      const seg = parseFloat(car.dataset.snAuto);
      if (seg > 0 && !(window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches)) {
        let quieto = false;
        car.addEventListener('pointerenter', () => { quieto = true; }); car.addEventListener('pointerleave', () => { quieto = false; });
        car.addEventListener('focusin', () => { quieto = true; }); car.addEventListener('focusout', () => { quieto = false; });
        setInterval(() => { if (!quieto && !document.hidden && car._snPos > 1) ir(indice() + 1); }, seg * 1000);
      }
    });
  }
  function cabecera() {
    const h = $('.sn-header'); if (!h) return;
    const mirar = () => h.classList.toggle('sn-chico', window.scrollY > 30);
    window.addEventListener('scroll', mirar, { passive: true }); mirar();
    const enlaces = $$('.sn-nav a[href^="#"]').filter(a => a.getAttribute('href').length > 1 && document.getElementById(decodeURIComponent(a.getAttribute('href').slice(1))));
    if (!enlaces.length || !('IntersectionObserver' in window)) return;
    const io = new IntersectionObserver(es => es.forEach(e => {
      if (!e.isIntersecting) return;
      enlaces.forEach(a => { const on = a.getAttribute('href') === '#' + e.target.id; a.classList.toggle('on', on); if (on) a.setAttribute('aria-current', 'true'); else a.removeAttribute('aria-current'); });
    }), { rootMargin: '-45% 0px -50% 0px' });
    enlaces.forEach(a => io.observe(document.getElementById(decodeURIComponent(a.getAttribute('href').slice(1)))));
  }
  /* 1.5: entrada animada. <html data-sn-entrada="palabras|letras|lineas|maquina [cortina|cargador] [zoom]"> */
  function partir(el, modo) {
    const piezas = [];
    el.setAttribute('aria-label', el.textContent.trim().replace(/\s+/g, ' '));
    const recorrer = nodo => Array.from(nodo.childNodes).forEach(n => {
      if (n.nodeType === 3) {
        const frag = document.createDocumentFragment();
        n.textContent.split(/(\s+)/).forEach(tok => {
          if (!tok) return;
          if (/^\s+$/.test(tok)) { frag.appendChild(document.createTextNode(tok)); return; }
          const pal = document.createElement('span'); pal.className = 'sn-pal'; pal.setAttribute('aria-hidden', 'true');
          if (modo === 'letras' || modo === 'maquina') {
            Array.from(tok).forEach(ch => { const l = document.createElement('span'); l.className = 'sn-letra'; l.textContent = ch; pal.appendChild(l); piezas.push(l); });
          } else if (modo === 'lineas') {
            const i = document.createElement('span'); i.className = 'sn-pal-in'; i.textContent = tok; pal.classList.add('sn-mascara'); pal.appendChild(i); piezas.push(i);
          } else { pal.textContent = tok; piezas.push(pal); }
          frag.appendChild(pal);
        });
        n.replaceWith(frag);
      } else if (n.nodeType === 1 && !/^(svg|img|br|picture|video)$/i.test(n.nodeName)) recorrer(n);
    });
    recorrer(el);
    return piezas;
  }
  function cargador(listo) {
    const c = document.createElement('div'); c.className = 'sn-cargador'; c.setAttribute('aria-hidden', 'true');
    const logo = $('.sn-logo'); const nombre = ((logo && (logo.textContent.trim() || (logo.querySelector('img') || {}).alt)) || document.title || '').slice(0, 40);
    c.innerHTML = '<span class="sn-cargador-nombre"></span><b class="sn-cargador-num">0</b><i class="sn-cargador-barra"></i>';
    c.firstChild.textContent = nombre;
    document.body.appendChild(c);
    const num = c.querySelector('b'), barra = c.querySelector('i'), t0 = performance.now(), dur = 1300;
    const paso = t => {
      const k = Math.max(0, Math.min(1, (t - t0) / dur)), e = 1 - Math.pow(1 - k, 3);
      num.textContent = String(Math.round(e * 100)); barra.style.transform = 'scaleX(' + e + ')';
      if (k < 1) requestAnimationFrame(paso); else { c.classList.add('fuera'); listo(); setTimeout(() => c.remove(), 1500); }
    };
    requestAnimationFrame(paso);
  }
  function entrada() {
    const html = document.documentElement;
    const v = (html.getAttribute('data-sn-entrada') || document.body.getAttribute('data-sn-entrada') || '').toLowerCase().trim();
    if (!v) return;
    html.setAttribute('data-sn-entrada', v);
    const fin = () => { html.classList.add('sn-listo'); html.classList.remove('sn-entrando'); };
    const t = v.split(/\s+/);
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) { fin(); return; }
    const hero = $('.sn-hero') || (($('h1') || {}).closest ? $('h1').closest('section,header,main') : null);
    if (!hero) { fin(); return; }
    const modo = ['letras', 'maquina', 'lineas', 'palabras'].find(x => t.includes(x)) || 'palabras';
    const cubre = t.includes('cargador') ? 'cargador' : (t.includes('cortina') ? 'cortina' : '');
    html.classList.add('sn-entrando', 'sn-anim');
    const marcar = (el, d, extra) => { el.classList.add('sn-e'); if (extra) el.classList.add(extra); el.style.setProperty('--sn-d', d.toFixed(3) + 's'); el.removeAttribute('data-sn-reveal'); };
    const d0 = cubre ? 0.7 : 0.08;
    const header = $('.sn-header'); if (header) marcar(header, d0 + 0.05, 'sn-e-baja');
    let tt = d0 + 0.15;
    const h1 = $('h1', hero);
    if (h1) {
      const cs = getComputedStyle(h1);
      if (/text/.test((cs.webkitBackgroundClip || '') + (cs.backgroundClip || '')) || h1.querySelector('[data-sn-contar]')) { marcar(h1, tt); tt += 0.5; }
      else {
        const piezas = partir(h1, modo); const n = Math.max(1, piezas.length);
        h1.classList.add('sn-titulo-' + modo);
        let paso = modo === 'letras' ? Math.min(0.03, 1.1 / n) : modo === 'maquina' ? Math.min(0.055, 1.8 / n) : modo === 'lineas' ? 0.14 : Math.min(0.08, 0.9 / n);
        let idx = piezas.map((_, i) => i);
        if (modo === 'lineas') {   // las palabras de una misma linea suben juntas
          const tops = piezas.map(p => Math.round(p.parentNode.offsetTop)); const unicos = Array.from(new Set(tops)).sort((a, b) => a - b);
          idx = tops.map(x => unicos.indexOf(x));
        }
        piezas.forEach((p, i) => marcar(p, tt + idx[i] * paso));
        tt += (Math.max.apply(null, idx) + 1) * paso + (modo === 'maquina' ? 0.1 : 0.3);
        if (modo === 'maquina') setTimeout(() => { h1.classList.add('sn-maquina-cursor'); setTimeout(() => h1.classList.remove('sn-maquina-cursor'), 3200); }, (tt + (cubre === 'cargador' ? 1.4 : 0)) * 1000);
      }
      Array.from(h1.parentElement.children).forEach(el => { if (el !== h1) { if (el.compareDocumentPosition(h1) & 4) { marcar(el, d0 + 0.1); } else { marcar(el, tt); tt += 0.12; } } });
    }
    $$('.sn-art, .sn-particulas, .sn-foto', hero).filter(el => !el.parentElement.closest('.sn-art, .sn-particulas')).forEach(el => marcar(el, d0 + 0.25, t.includes('zoom') ? 'sn-e-zoom' : 'sn-e-arte'));
    const listo = () => requestAnimationFrame(() => requestAnimationFrame(fin));
    if (cubre === 'cargador') cargador(listo); else listo();
    setTimeout(() => html.classList.remove('sn-anim'), (tt + 2.6 + (cubre === 'cargador' ? 1.4 : 0)) * 1000);
  }
  /* 1.5: particulas. <div class="sn-particulas" data-sn-particulas="helado | texto:Hola | imagenes/logo.png | #forma-propia" data-sn-efecto="alejar|atraer|remolino|onda" data-sn-modo="armar|lluvia|explosion|remolino" data-sn-color="marca|acento|texto|imagen"> */
  function particulas() { $$('[data-sn-particulas]').forEach(c => { try { unaNube(c); } catch (e) { /* nunca romper la pagina */ } }); }
  function unaNube(caja) {
    if (caja.querySelector('.sn-particulas-lienzo')) return;
    const fuente = (caja.getAttribute('data-sn-particulas') || '').trim();
    const modo = (caja.getAttribute('data-sn-modo') || 'armar').toLowerCase();
    const colorModo = (caja.getAttribute('data-sn-color') || 'marca').toLowerCase();
    const efecto = (caja.getAttribute('data-sn-efecto') || 'alejar').toLowerCase();
    const reducir = matchMedia('(prefers-reduced-motion: reduce)').matches;
    const propia = /^#/.test(fuente) && !/^#sn-i-/i.test(fuente);   // forma dibujada por la pagina: <svg id="..." hidden>
    const esImg = !propia && (/\.(png|jpe?g|webp|gif|svg|avif)([?#].*)?$/i.test(fuente) || /^data:image\//i.test(fuente) || fuente.indexOf('/') >= 0);
    const cv = document.createElement('canvas'); cv.className = 'sn-particulas-lienzo'; cv.setAttribute('aria-hidden', 'true');
    caja.appendChild(cv);
    if (!caja.getAttribute('role')) { caja.setAttribute('role', 'img'); caja.setAttribute('aria-label', caja.getAttribute('aria-label') || fuente.replace(/^texto:/i, '')); }
    const ctx = cv.getContext('2d');
    let W = 0, H = 0, pts = [], raf = 0, vis = false, inicio = 0, mx = -1e5, my = -1e5, src = null, arrancado = false;
    const html = document.documentElement, ent = html.getAttribute('data-sn-entrada') || '';
    const espera = /cargador/.test(ent) ? 1900 : /cortina/.test(ent) ? 650 : 0;
    const respaldo = () => {
      cv.remove();
      if (esImg) { const im = document.createElement('img'); im.className = 'sn-particulas-respaldo'; im.alt = ''; im.src = caja.getAttribute('data-sn-particulas-src') || fuente; caja.appendChild(im); }
    };
    function cargar() {
      return new Promise(res => {
        if (/^texto:/i.test(fuente)) { res({ tipo: 'texto', txt: fuente.slice(6).trim() || 'SN' }); return; }
        let url;
        if (esImg) url = caja.getAttribute('data-sn-particulas-src') || fuente;
        else if (propia) {
          const el = document.getElementById(fuente.slice(1));
          if (!el) { res(null); return; }
          (el.closest('svg') || el).style.display = 'none';   // la forma original no se ve: solo sus particulas
          const svgEl = el.nodeName.toLowerCase() === 'svg' ? el : null;
          const vb = el.getAttribute('viewBox') || (svgEl ? '0 0 ' + (parseFloat(svgEl.getAttribute('width')) || 100) + ' ' + (parseFloat(svgEl.getAttribute('height')) || 100) : '0 0 24 24');
          const svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="' + vb + '" width="512" height="512">' + el.innerHTML + '</svg>';
          url = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svg);
        } else {
          const sym = document.getElementById('sn-i-' + fuente.replace(/^#?sn-i-/, ''));
          if (!sym) { res(null); return; }
          const svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="' + (sym.getAttribute('viewBox') || '0 0 24 24') + '" width="512" height="512"><g fill="none" stroke="#000" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">' + sym.innerHTML + '</g></svg>';
          url = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svg);
        }
        const im = new Image(); im.onload = () => res({ tipo: esImg ? 'imagen' : 'icono', im }); im.onerror = () => res(null); im.src = url;
      });
    }
    function color() {
      const cs = getComputedStyle(caja);
      return (cs.getPropertyValue('--' + (colorModo === 'acento' ? 'acento' : colorModo === 'texto' ? 'texto' : 'marca')).trim()) || cs.color || '#888';
    }
    function objetivos() {
      const r = caja.getBoundingClientRect(); W = Math.max(60, r.width); H = Math.max(60, r.height);
      const dpr = Math.min(2, window.devicePixelRatio || 1);
      cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr); ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      const gap = W < 420 ? 4 : 5, cw = Math.ceil(W / gap), ch = Math.ceil(H / gap), pad = 0.06;
      const o = document.createElement('canvas'); o.width = cw; o.height = ch;
      const ox = o.getContext('2d', { willReadFrequently: true });
      if (src.tipo === 'texto') {
        const fam = getComputedStyle(caja).getPropertyValue('--fuente-titulo') || 'sans-serif';
        let fs = ch * 0.55; ox.font = '800 ' + fs + 'px ' + fam;
        fs = Math.min(fs, fs * cw * (1 - 2 * pad) / Math.max(1, ox.measureText(src.txt).width));
        ox.font = '800 ' + fs + 'px ' + fam; ox.textAlign = 'center'; ox.textBaseline = 'middle'; ox.fillStyle = '#000'; ox.fillText(src.txt, cw / 2, ch / 2);
      } else {
        const iw = src.im.naturalWidth || 512, ih = src.im.naturalHeight || 512, s = Math.min(cw * (1 - 2 * pad) / iw, ch * (1 - 2 * pad) / ih);
        ox.drawImage(src.im, (cw - iw * s) / 2, (ch - ih * s) / 2, iw * s, ih * s);
      }
      let d; try { d = ox.getImageData(0, 0, cw, ch).data; } catch (e) { return null; }   // imagen bloqueada (file://): se muestra la imagen normal
      const out = [];
      let modoAlfa = src.tipo !== 'imagen', bg = 0;
      if (src.tipo === 'imagen') {
        let trans = 0, tot = 0, suma = 0, nb = 0;
        for (let y = 0; y < ch; y++) for (let x = 0; x < cw; x++) {
          const i = (y * cw + x) * 4; tot++; if (d[i + 3] < 200) trans++;
          if ((x < 2 || y < 2 || x > cw - 3 || y > ch - 3) && d[i + 3] > 200) { suma += d[i] * .3 + d[i + 1] * .59 + d[i + 2] * .11; nb++; }
        }
        modoAlfa = trans / tot > 0.12; bg = nb ? suma / nb : 255;
      }
      for (let y = 0; y < ch; y++) for (let x = 0; x < cw; x++) {
        const i = (y * cw + x) * 4, a = d[i + 3];
        let p;
        if (modoAlfa) p = a > 110 ? 1 : 0;
        else { const lum = d[i] * .3 + d[i + 1] * .59 + d[i + 2] * .11, dif = Math.abs(lum - bg) / 255; p = a < 60 ? 0 : colorModo === 'imagen' ? (dif < 0.03 ? 0.25 : 0.95) : Math.min(1, Math.max(0, (dif - 0.07) * 2.2)); }   // con los colores de la foto: mosaico denso; con el color de marca: solo lo que contrasta
        if (p > 0 && Math.random() < p) out.push({ tx: x * gap + gap / 2 + (Math.random() - .5) * gap * .6, ty: y * gap + gap / 2 + (Math.random() - .5) * gap * .6, c: colorModo === 'imagen' ? 'rgb(' + d[i] + ',' + d[i + 1] + ',' + d[i + 2] + ')' : null, al: .45 + Math.random() * .55 });
      }
      const max = colorModo === 'imagen' ? (W < 500 ? 2600 : 5200) : (W < 500 ? 1500 : 2800);
      while (out.length > max) out.splice(Math.floor(Math.random() * out.length), 1);
      return out;
    }
    function salida(p) {
      const cx = W / 2, cy = H / 2, R = Math.max(W, H);
      if (modo === 'lluvia') { p.x = p.tx + (Math.random() - .5) * 30; p.y = -Math.random() * H * 1.3 - 10; p.vx = 0; p.vy = 0; }
      else if (modo === 'explosion') { const a = Math.random() * 6.283; p.x = cx + Math.cos(a) * 3; p.y = cy + Math.sin(a) * 3; p.vx = Math.cos(a) * (6 + Math.random() * 10); p.vy = Math.sin(a) * (6 + Math.random() * 10); }
      else if (modo === 'remolino') { const a = Math.random() * 6.283, rr = R * (.55 + Math.random() * .3); p.x = cx + Math.cos(a) * rr; p.y = cy + Math.sin(a) * rr; p.vx = -Math.sin(a) * 9; p.vy = Math.cos(a) * 9; }
      else { p.x = (Math.random() * 1.4 - .2) * W; p.y = (Math.random() * 1.4 - .2) * H; p.vx = 0; p.vy = 0; }
    }
    function construir() {
      const nuevos = objetivos();
      if (!nuevos || !nuevos.length) { respaldo(); return false; }
      nuevos.forEach((p, i) => { const v = pts[i]; if (v) { p.x = v.x; p.y = v.y; p.vx = v.vx; p.vy = v.vy; } else if (reducir) { p.x = p.tx; p.y = p.ty; p.vx = p.vy = 0; } else salida(p); p.f = Math.random() * 6.283; });
      pts = nuevos; return true;
    }
    function pintar(t) {
      ctx.clearRect(0, 0, W, H);
      const base = color(), s = (W < 420 ? 2 : 2.4) * (colorModo === 'imagen' ? 1.35 : 1);
      ctx.fillStyle = base;
      for (const p of pts) { ctx.globalAlpha = p.al; if (p.c) ctx.fillStyle = p.c; ctx.fillRect(p.x - s / 2, p.y - s / 2, s, s); }
      ctx.globalAlpha = 1;
    }
    function cuadro(t) {
      raf = 0;
      if (!vis) return;
      const e = Math.max(0, t - inicio), k = 0.012 + 0.05 * Math.min(1, e / 1500), R = Math.max(50, Math.min(W, H) * .16), R2 = R * R;
      for (const p of pts) {
        const tx = p.tx + Math.sin(t * .0011 + p.f) * 1.3, ty = p.ty + Math.cos(t * .0013 + p.f) * 1.3;
        if (e > 0) {
          const dx = p.x - mx, dy = p.y - my, d2 = dx * dx + dy * dy;
          if (efecto === 'onda') {   // anillos que salen del cursor
            if (d2 < R2 * 5) { const dd = Math.sqrt(d2) || 1, f = Math.sin(dd * .06 - t * .012) * (1 - dd / (R * 2.24)) * 2.2; p.vx += dx / dd * f; p.vy += dy / dd * f; }
          } else if (d2 < R2 * (efecto === 'atraer' ? 2.2 : 1)) {
            const dd = Math.sqrt(d2) || 1, f = (1 - dd / (R * (efecto === 'atraer' ? 1.48 : 1))) * 4.5;
            if (efecto === 'atraer') { p.vx -= dx / dd * f * .55; p.vy -= dy / dd * f * .55; }
            else if (efecto === 'remolino') { p.vx += (-dy / dd * 1.1 + dx / dd * .25) * f; p.vy += (dx / dd * 1.1 + dy / dd * .25) * f; }
            else { p.vx += dx / dd * f; p.vy += dy / dd * f; }
          }
          p.vx += (tx - p.x) * k; p.vy += (ty - p.y) * k; p.vx *= .86; p.vy *= .86; p.x += p.vx; p.y += p.vy;
        }
      }
      pintar(t);
      raf = requestAnimationFrame(cuadro);
    }
    const mover = ev => { const r = cv.getBoundingClientRect(); mx = ev.clientX - r.left; my = ev.clientY - r.top; };
    window.addEventListener('pointermove', mover, { passive: true });
    caja.addEventListener('pointerleave', () => { mx = my = -1e5; });
    caja.addEventListener('click', () => { pts.forEach(p => { const a = Math.random() * 6.283, v = 8 + Math.random() * 14; p.vx += Math.cos(a) * v; p.vy += Math.sin(a) * v; }); if (!raf && vis) raf = requestAnimationFrame(cuadro); });
    cargar().then(s => {
      if (!s) { respaldo(); return; }
      src = s;
      if (!construir()) return;
      if (reducir) { pintar(0); return; }
      const io = new IntersectionObserver(es => es.forEach(en => {
        vis = en.isIntersecting;
        if (vis && !arrancado) { arrancado = true; inicio = performance.now() + (html.classList.contains('sn-listo') ? 0 : espera); }
        if (vis && !raf) raf = requestAnimationFrame(cuadro);
      }), { threshold: 0.05 });
      io.observe(caja);
      pintar(0);
      let tm = 0;
      if ('ResizeObserver' in window) new ResizeObserver(() => { clearTimeout(tm); tm = setTimeout(() => { const r = caja.getBoundingClientRect(); if (Math.abs(r.width - W) > 2 || Math.abs(r.height - H) > 2) { if (construir() && reducir) pintar(0); } }, 150); }).observe(caja);
    });
  }
  /* 1.5b: guardian de contraste. Solo texto CASI INVISIBLE (contraste < 2 contra un fondo solido conocido): se le pone el color
     del tema, o blanco/negro si el del tema tampoco se lee. No toca textos sobre degradados o imagenes. html[data-sn-contraste] = cuantos arreglo. */
  function contraste() {
    const rgb = c => { const m = /rgba?\(([^)]+)\)/.exec(c || ''); if (!m) return null; const p = m[1].split(/[ ,\/]+/).filter(Boolean).map(Number); return [p[0], p[1], p[2], p.length > 3 ? p[3] : 1]; };
    const lum = c => { const f = v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }; return .2126 * f(c[0]) + .7152 * f(c[1]) + .0722 * f(c[2]); };
    const ratio = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + .05) / (Math.min(x, y) + .05); };
    const fondo = el => { if (el.closest && el.closest('.sn-hero-diagonal .sn-art')) { const v = aRgb(getComputedStyle(document.documentElement).getPropertyValue('--marca')); if (v) return [v[0], v[1], v[2], 1]; }
      for (let e = el; e && e.nodeType === 1; e = e.parentElement) { const s = getComputedStyle(e);
        if (s.backgroundImage && s.backgroundImage !== 'none') return degradadoKit(e, s.backgroundImage); const c = rgb(s.backgroundColor); if (c && c[3] > .9) return c; }
      return rgb(getComputedStyle(document.body).backgroundColor) || [255, 255, 255, 1]; };
    /* 1-dic: los degradados del kit (hero, malla, aurora) son tintes suaves sobre --fondo: se estima el fondo como --fondo,
       salvo que los colores del degradado se alejen mucho de el (degradado propio del modelo): entonces no se sabe y se salta */
    const degradadoKit = (e, img) => {
      if (/url\(/.test(img) || !/gradient/.test(img) || !e.matches('.sn-hero, .sn-hero-malla, .sn-hero-full, .sn-fondo-degradado, .sn-aurora, .sn-explorar')) return null;
      const f = aRgb(getComputedStyle(document.documentElement).getPropertyValue('--fondo')); if (!f) return null;
      const paradas = (img.match(/rgba?\([^)]+\)/g) || []).map(rgb).filter(Boolean); if (!paradas.length) return [f[0], f[1], f[2], 1];
      const lf = lum(f), lejos = paradas.some(c => { const m = [0, 1, 2].map(i => c[i] * c[3] + f[i] * (1 - c[3])); return Math.abs(lum(m) - lf) > .3; });
      return lejos ? null : [f[0], f[1], f[2], 1];
    };
    const vistos = new Set(); let n = 0;
    /* botones y bandas usan --marca con el texto --sobre-marca (y --acento con --sobre-acento): si el par no llega a 4.5 se ajusta el color de fondo conservando su tono */
    const cv = document.createElement('canvas').getContext('2d');
    const aRgb = v => { v = (v || '').trim(); if (!v) return null; cv.fillStyle = '#010203'; cv.fillStyle = v; const x = cv.fillStyle; if (x === '#010203') return null;
      if (x[0] === '#') return [parseInt(x.slice(1, 3), 16), parseInt(x.slice(3, 5), 16), parseInt(x.slice(5, 7), 16)]; const p = x.match(/\d+(\.\d+)?/g); return p ? [+p[0], +p[1], +p[2]] : null; };
    const par = (fondoVar, textoVar) => {
      const cs = getComputedStyle(document.documentElement), b = aRgb(cs.getPropertyValue(fondoVar)), t = aRgb(cs.getPropertyValue(textoVar));
      if (!b || !t) return;
      /* de [texto declarado, casi negro, blanco] se usa el que mejor se lee; solo si ninguno llega a 4.5 se mueve el fondo (hacia negro si el texto es blanco, hacia blanco si es oscuro) */
      const cand = [t, [17, 17, 17], [255, 255, 255]].sort((x, y) => ratio(b, y) - ratio(b, x))[0];
      let col = b;
      if (ratio(b, cand) < 4.5) {
        const hacia = lum(cand) > .4 ? [0, 0, 0] : [255, 255, 255];
        for (let k = 1; k <= 20; k++) { const u = k / 20; col = [0, 1, 2].map(i => Math.round(b[i] * (1 - u) + hacia[i] * u)); if (ratio(col, cand) >= 4.5) break; }
      }
      const cambio = col !== b, otro = cand !== t && (cand[0] !== t[0] || cand[1] !== t[1] || cand[2] !== t[2]);
      if (!cambio && !otro) return;
      if (cambio) document.documentElement.style.setProperty(fondoVar, 'rgb(' + col.join(',') + ')');
      if (otro) document.documentElement.style.setProperty(textoVar, 'rgb(' + cand.join(',') + ')');
      n++;
    };
    /* sin transiciones mientras se revisa: si no, el color que se lee es el de la mitad de una animacion */
    const sinTrans = document.createElement('style'); sinTrans.textContent = '*,*::before,*::after{transition:none!important}'; document.head.appendChild(sinTrans);
    setTimeout(() => { try { sinTrans.remove(); } catch (e) {} }, 120);
    /* 1-dic (banco comp_v1): el modelo puso --marca casi negra en un tema oscuro y el titulo (color --marca) desaparecio.
       Marca y acento tambien son color de TEXTO sobre --fondo: deben llegar a 3 (titulos) conservando su tono. */
    const sobreFondo = v => {
      const cs = getComputedStyle(document.documentElement), c = aRgb(cs.getPropertyValue(v)), f = aRgb(cs.getPropertyValue('--fondo'));
      if (!c || !f || ratio(c, f) >= 3) return;
      const hacia = lum(f) < .4 ? [255, 255, 255] : [0, 0, 0]; let col = c;
      for (let k = 1; k <= 20; k++) { const u = k / 20; col = [0, 1, 2].map(i => Math.round(c[i] * (1 - u) + hacia[i] * u)); if (ratio(col, f) >= 3) break; }
      document.documentElement.style.setProperty(v, 'rgb(' + col.join(',') + ')'); n++;
    };
    try { sobreFondo('--marca'); sobreFondo('--acento'); par('--marca', '--sobre-marca'); par('--acento', '--sobre-acento'); } catch (e) { /* nunca romper la pagina */ }
    const tw = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    for (let t = tw.nextNode(); t; t = tw.nextNode()) { const el = t.parentElement; if (el && t.textContent.trim().length > 1) vistos.add(el); }
    vistos.forEach(el => {
      if (el.closest('script,style,svg,[aria-hidden="true"],.sn-cargador')) return;
      const s = getComputedStyle(el); if ((s.webkitTextFillColor || '').indexOf('0)') > 0) return;
      const c = rgb(s.color), f = fondo(el); if (!c || !f) return;
      const a = c[3], mezcla = [c[0] * a + f[0] * (1 - a), c[1] * a + f[1] * (1 - a), c[2] * a + f[2] * (1 - a)];
      const gr = ratio(mezcla, f), px = parseFloat(s.fontSize), grande = px >= 24 || (px >= 18.6 && parseInt(s.fontWeight, 10) >= 700), meta = grande ? 3 : 4.5;
      if (gr >= meta) return;
      const negro = [17, 17, 17], blanco = [255, 255, 255], hacia = ratio(negro, f) >= ratio(blanco, f) ? negro : blanco;
      if (gr < 2) { el.style.setProperty('color', hacia === negro ? '#111' : '#fff', 'important'); n++; return; }
      /* entre 2 y la meta: se acerca poco a poco a negro/blanco conservando el tono de la marca */
      let col = mezcla;
      for (let k = 1; k <= 20; k++) { const t = k / 20; col = [0, 1, 2].map(i => Math.round(mezcla[i] * (1 - t) + hacia[i] * t)); if (ratio(col, f) >= meta) break; }
      el.style.setProperty('color', 'rgb(' + col.join(',') + ')', 'important'); n++;
    });
    if (n) document.documentElement.setAttribute('data-sn-contraste', String(n));
  }
  /* 1.6: planetas 3D. <div class="sn-planeta" data-sn-tipo="gas|rocoso|tierra|hielo|lava|luna" data-sn-color="#ff7eb6" data-sn-anillos data-sn-lunas="1"></div>
     Esfera dibujada pixel a pixel (textura propia, luz, borde de atmosfera) que gira; se arrastra con el mouse o el dedo.
     Sistema: <div class="sn-sistema"><span data-sn-astro="Mercurio" data-sn-color="#b8a99a" data-sn-tam="4"></span>...</div> */
  const sn3d = { lista: [], raf: 0 };
  function snAzar(seed) { let s = seed >>> 0 || 1; return () => { s ^= s << 13; s ^= s >>> 17; s ^= s << 5; return ((s >>> 0) % 100000) / 100000; }; }
  function snHash(t) { let h = 2166136261; for (let i = 0; i < t.length; i++) { h ^= t.charCodeAt(i); h = Math.imul(h, 16777619); } return h >>> 0; }
  function snColor(c, el) {
    const cv = document.createElement('canvas').getContext('2d');
    cv.fillStyle = '#888'; cv.fillStyle = (c || '').trim() || getComputedStyle(el).getPropertyValue('--acento').trim() || '#e07a5f';
    const v = cv.fillStyle; if (v[0] === '#') return [parseInt(v.slice(1, 3), 16), parseInt(v.slice(3, 5), 16), parseInt(v.slice(5, 7), 16)];
    const m = /\d+(\.\d+)?/g; const p = v.match(m) || [136, 136, 136]; return [+p[0], +p[1], +p[2]];
  }
  function snRuido(W, H, rnd, oct) {   // ruido suave envolvente (se repite en X para que la esfera no tenga costura)
    const capas = [];
    for (let o = 0; o < oct; o++) {
      const gw = 4 << o, gh = 2 << o, g = new Float32Array(gw * (gh + 1));
      for (let i = 0; i < g.length; i++) g[i] = rnd();
      capas.push({ gw, gh, g, a: 1 / (1 << o) });
    }
    const out = new Float32Array(W * H); let suma = 0; capas.forEach(c => { suma += c.a; });
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
      let v = 0;
      for (const c of capas) {
        const fx = x / W * c.gw, fy = y / H * c.gh, x0 = Math.floor(fx), y0 = Math.floor(fy), tx = fx - x0, ty = fy - y0;
        const sx = tx * tx * (3 - 2 * tx), sy = ty * ty * (3 - 2 * ty), x1 = (x0 + 1) % c.gw, y1 = Math.min(c.gh, y0 + 1);
        const a = c.g[y0 * c.gw + x0 % c.gw], b = c.g[y0 * c.gw + x1], d = c.g[y1 * c.gw + x0 % c.gw], e = c.g[y1 * c.gw + x1];
        v += c.a * ((a + (b - a) * sx) * (1 - sy) + (d + (e - d) * sx) * sy);
      }
      out[y * W + x] = v / suma;
    }
    return out;
  }
  function snTextura(tipo, base, seed) {
    const W = 256, H = 128, rnd = snAzar(seed), n = snRuido(W, H, rnd, 5), n2 = snRuido(W, H, snAzar(seed * 7 + 3), 3);
    const tex = new Uint8ClampedArray(W * H * 3), luz = new Uint8ClampedArray(W * H);
    const mez = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
    const claro = mez(base, [255, 255, 255], .45), oscuro = mez(base, [0, 0, 0], .45);
    const crat = []; if (tipo === 'luna' || tipo === 'rocoso') for (let i = 0; i < 26; i++) crat.push([rnd() * W, rnd() * H, 2 + rnd() * 9]);
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
      const i = y * W + x, v = n[i], lat = Math.abs(y / H - .5) * 2; let c = base, em = 0;
      if (tipo === 'gas') { const b = Math.sin((y / H) * 24 + v * 7 + n2[i] * 3) * .5 + .5; c = mez(mez(oscuro, claro, b), base, .35); }
      else if (tipo === 'tierra') { const tierra = v + (n2[i] - .5) * .15 > .53; c = tierra ? mez([62, 130, 70], [150, 125, 80], Math.max(0, (v - .55) * 4)) : mez([18, 60, 140], [40, 110, 190], v);
        if (lat > .82 + (v - .5) * .2) c = [235, 240, 245]; if (n2[i] > .66) c = mez(c, [255, 255, 255], Math.min(.6, (n2[i] - .66) * 6)); }
      else if (tipo === 'hielo') { c = mez(mez(base, [235, 245, 255], .55), [150, 190, 220], Math.abs(Math.sin(v * 30)) < .08 ? .8 : v * .4); }
      else if (tipo === 'lava') { const grieta = Math.abs(Math.sin(v * 22 + n2[i] * 6)) < .12; c = grieta ? [255, 140, 40] : mez([40, 20, 18], oscuro, v * .6); em = grieta ? 255 : 0; }
      else { c = mez(oscuro, claro, v); }
      if (crat.length) for (const k of crat) { let dx = Math.abs(x - k[0]); dx = Math.min(dx, W - dx); const d = Math.hypot(dx, (y - k[1]) * 1.6) / k[2]; if (d < 1) c = mez(c, d > .78 ? claro : oscuro, d > .78 ? .35 : .22); }
      tex[i * 3] = c[0]; tex[i * 3 + 1] = c[1]; tex[i * 3 + 2] = c[2]; luz[i] = em;
    }
    return { W, H, tex, luz };
  }
  function unPlaneta(caja) {
    if (caja._sn3d) return;
    const tipo = (caja.getAttribute('data-sn-tipo') || 'rocoso').toLowerCase();
    const base = snColor(caja.getAttribute('data-sn-color'), caja);
    const anillos = caja.hasAttribute('data-sn-anillos'), lunas = Math.min(3, parseInt(caja.getAttribute('data-sn-lunas') || '0') || 0);
    const t = snTextura(tipo, base, snHash(tipo + base.join(',') + (caja.getAttribute('aria-label') || '')));
    const cv = document.createElement('canvas'); cv.className = 'sn-planeta-lienzo'; cv.setAttribute('aria-hidden', 'true'); caja.appendChild(cv);
    if (!caja.getAttribute('role')) caja.setAttribute('role', 'img');
    const ctx = cv.getContext('2d'), esfera = document.createElement('canvas'), ectx = esfera.getContext('2d');
    const st = { caja, cv, ctx, giro: Math.random() * 6.28, vel: tipo === 'gas' ? .0045 : .003, arr: null, vis: true, pre: null, N: 0, R: 0, lunas: [] };
    for (let k = 0; k < lunas; k++) st.lunas.push({ a: k * 2.4, r: 1.55 + k * .32, v: .012 - k * .003, s: .13 - k * .02 });
    const inclin = .38;   // inclinacion del eje
    function preparar() {
      const r = caja.getBoundingClientRect(), dpr = Math.min(2, window.devicePixelRatio || 1);
      cv.width = Math.max(40, Math.round(r.width * dpr)); cv.height = Math.max(40, Math.round(r.height * dpr));
      const lado = Math.min(cv.width, cv.height) * (anillos ? .45 : (lunas ? .66 : .78));
      const N = Math.max(48, Math.min(300, Math.round(lado)));   // la esfera se calcula a esta resolucion y se escala
      esfera.width = esfera.height = N; st.N = N; st.R = lado / 2;
      const img = ectx.createImageData(N, N), pre = [];
      const Lx = -.55, Ly = -.45, Lz = .7, Ll = Math.hypot(Lx, Ly, Lz), ci = Math.cos(inclin), si = Math.sin(inclin);
      for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
        const nx = (x + .5) / N * 2 - 1, ny = (y + .5) / N * 2 - 1, d = nx * nx + ny * ny, lim = 1 + 2.5 / N; if (d > lim * lim) continue;
        const nz = Math.sqrt(Math.max(0, 1 - d)), alfa = Math.max(0, Math.min(1, (1 - Math.sqrt(d)) * N / 2.5 + 1)) * 255;
        const y2 = ny * ci - nx * si, x2 = nx * ci + ny * si;   // se inclina el eje en la pantalla
        const lon = Math.atan2(x2, nz), lat = Math.asin(Math.max(-1, Math.min(1, y2)));
        let sh = (nx * Lx + ny * Ly + nz * Lz) / Ll; sh = Math.max(0, sh) * .95 + .07;
        const borde = Math.pow(1 - nz, 3);
        pre.push(((y * N + x) * 4), lon, (lat / Math.PI + .5), sh, borde, alfa);
      }
      st.img = img; st.pre = pre;
    }
    function pintarEsfera() {
      const { img, pre } = st, d = img.data, W = t.W, H = t.H, at = base.map(v => v * .5 + 127);
      for (let k = 0; k < pre.length; k += 6) {
        const o = pre[k]; let u = (pre[k + 1] + st.giro) / 6.2832; u -= Math.floor(u);
        const ti = (Math.min(H - 1, Math.floor(pre[k + 2] * H)) * W + Math.floor(u * W)), sh = pre[k + 3], b = pre[k + 4];
        const em = t.luz[ti] / 255;
        for (let c = 0; c < 3; c++) d[o + c] = t.tex[ti * 3 + c] * Math.max(sh, em) + at[c] * b * .9;
        d[o + 3] = pre[k + 5];
      }
      ectx.putImageData(img, 0, 0);
    }
    function anillo(fr) {
      const { ctx, cv } = st, cx = cv.width / 2, cy = cv.height / 2, R = st.R;
      ctx.save(); ctx.translate(cx, cy); ctx.rotate(-inclin * .9);
      for (let i = 0; i < 26; i++) {
        const rr = R * (1.3 + i * .03), al = (.22 + .25 * Math.abs(Math.sin(i * 1.7))) * (i % 5 === 3 ? .25 : 1);
        ctx.strokeStyle = 'rgba(' + base.map(v => Math.round(v * .6 + 100)).join(',') + ',' + al + ')';
        ctx.lineWidth = R * .03; ctx.beginPath();
        ctx.ellipse(0, 0, rr, rr * .26, 0, fr ? 0 : Math.PI, fr ? Math.PI : Math.PI * 2); ctx.stroke();
      }
      ctx.restore();
    }
    function luna(l, frente) {
      const z = Math.sin(l.a); if ((z > 0) !== frente) return;
      const { ctx, cv } = st, R = st.R, x = cv.width / 2 + Math.cos(l.a) * R * l.r, y = cv.height / 2 + Math.sin(l.a) * R * l.r * .3 - Math.cos(l.a) * R * .12;
      const r = R * l.s * (1 + z * .12), g = ctx.createRadialGradient(x - r * .4, y - r * .4, r * .1, x, y, r);
      g.addColorStop(0, '#f2f2f2'); g.addColorStop(1, '#5a5a62'); ctx.fillStyle = g; ctx.beginPath(); ctx.arc(x, y, r, 0, 6.2832); ctx.fill();
    }
    st.dibujar = () => {
      const { ctx, cv } = st, cx = cv.width / 2, cy = cv.height / 2, R = st.R;
      ctx.clearRect(0, 0, cv.width, cv.height);
      const halo = ctx.createRadialGradient(cx, cy, R * .9, cx, cy, R * 1.45);
      halo.addColorStop(0, 'rgba(' + base.join(',') + ',.35)'); halo.addColorStop(1, 'rgba(' + base.join(',') + ',0)');
      ctx.fillStyle = halo; ctx.beginPath(); ctx.arc(cx, cy, R * 1.45, 0, 6.2832); ctx.fill();
      st.lunas.forEach(l => luna(l, false));
      if (anillos) anillo(false);
      pintarEsfera(); ctx.imageSmoothingEnabled = true; ctx.drawImage(esfera, cx - R, cy - R, R * 2, R * 2);
      if (anillos) anillo(true);
      st.lunas.forEach(l => luna(l, true));
    };
    st.paso = () => { if (st.arr === null) st.giro += st.vel; st.lunas.forEach(l => { l.a += l.v; }); };
    // arrastrar para girar
    cv.style.touchAction = 'pan-y'; cv.style.cursor = 'grab';
    cv.addEventListener('pointerdown', e => { st.arr = { x: e.clientX, g: st.giro }; cv.setPointerCapture(e.pointerId); cv.style.cursor = 'grabbing'; });
    cv.addEventListener('pointermove', e => { if (st.arr) st.giro = st.arr.g - (e.clientX - st.arr.x) * .012; });
    const soltar = () => { st.arr = null; cv.style.cursor = 'grab'; }; cv.addEventListener('pointerup', soltar); cv.addEventListener('pointercancel', soltar);
    preparar(); st.dibujar();
    if ('ResizeObserver' in window) { let tm = 0; new ResizeObserver(() => { clearTimeout(tm); tm = setTimeout(() => { preparar(); st.dibujar(); }, 120); }).observe(caja); }
    caja._sn3d = st; sn3d.lista.push(st); snVigilar(st);
  }
  function unSistema(caja) {
    if (caja._sn3d) return;
    const astros = Array.from(caja.querySelectorAll('[data-sn-astro]')).map((e, i) => ({
      nombre: e.getAttribute('data-sn-astro'), color: snColor(e.getAttribute('data-sn-color'), caja), tam: parseFloat(e.getAttribute('data-sn-tam')) || 6,
      anillos: e.hasAttribute('data-sn-anillos'), ir: e.getAttribute('data-sn-ir') || (e.getAttribute('data-sn-item') ? '#' + e.getAttribute('data-sn-item') : null), a: i * 1.9 + .6, i
    }));
    if (!astros.length) return;
    astros.forEach(a => { a.el = null; });
    const sol = snColor(caja.getAttribute('data-sn-sol') || '#ffb547', caja);
    const cv = document.createElement('canvas'); cv.className = 'sn-planeta-lienzo'; cv.setAttribute('aria-hidden', 'true'); caja.appendChild(cv);
    if (!caja.getAttribute('role')) { caja.setAttribute('role', 'img'); caja.setAttribute('aria-label', astros.map(a => a.nombre).join(', ')); }
    const etiqueta = document.createElement('span'); etiqueta.className = 'sn-sistema-nombre'; caja.appendChild(etiqueta);
    const ctx = cv.getContext('2d'); const st = { caja, cv, ctx, vis: true, mx: -1, my: -1, sobre: null };
    function preparar() { const r = caja.getBoundingClientRect(), dpr = Math.min(2, window.devicePixelRatio || 1); cv.width = Math.max(60, r.width * dpr); cv.height = Math.max(60, r.height * dpr); st.dpr = dpr; }
    st.paso = () => { astros.forEach(a => { a.a += .006 / Math.pow(1 + a.i * .45, 1.2); }); };
    st.dibujar = () => {
      const W = cv.width, H = cv.height, cx = W / 2, cy = H / 2, inc = .34, maxR = Math.min(W * .47, H * .47 / inc), dpr = st.dpr;
      ctx.clearRect(0, 0, W, H);
      const lugar = astros.map(a => { const R = maxR * (.2 + .8 * (a.i + 1) / astros.length); return { a, R, x: cx + Math.cos(a.a) * R, y: cy + Math.sin(a.a) * R * inc, z: Math.sin(a.a) }; });
      ctx.lineWidth = 1 * dpr; lugar.forEach(p => { ctx.strokeStyle = 'rgba(255,255,255,.12)'; ctx.beginPath(); ctx.ellipse(cx, cy, p.R, p.R * inc, 0, 0, 6.2832); ctx.stroke(); });
      const rs = Math.min(W, H) * .075, gs = ctx.createRadialGradient(cx, cy, rs * .2, cx, cy, rs * 2.6);
      gs.addColorStop(0, 'rgba(' + sol.join(',') + ',1)'); gs.addColorStop(.35, 'rgba(' + sol.join(',') + ',.55)'); gs.addColorStop(1, 'rgba(' + sol.join(',') + ',0)');
      const plano = (p, atras) => {
        if ((p.z < 0) !== atras) return;
        const esc = 1 + p.z * .18, r = Math.max(2.5 * dpr, p.a.tam * dpr * esc * Math.min(W, H) / 520);
        const lx = (cx - p.x), ly = (cy - p.y), ll = Math.hypot(lx, ly) || 1;   // la luz viene del Sol
        const g = ctx.createRadialGradient(p.x + lx / ll * r * .5, p.y + ly / ll * r * .5, r * .1, p.x, p.y, r);
        const c = p.a.color; g.addColorStop(0, 'rgb(' + c.map(v => Math.min(255, v + 70)).join(',') + ')'); g.addColorStop(.55, 'rgb(' + c.join(',') + ')'); g.addColorStop(1, 'rgb(' + c.map(v => v * .18).join(',') + ')');
        if (p.a.anillos) { ctx.strokeStyle = 'rgba(' + c.map(v => v * .6 + 90).join(',') + ',.6)'; ctx.lineWidth = r * .28; ctx.beginPath(); ctx.ellipse(p.x, p.y, r * 1.9, r * .55, -.3, 0, 6.2832); ctx.stroke(); }
        ctx.fillStyle = g; ctx.beginPath(); ctx.arc(p.x, p.y, r, 0, 6.2832); ctx.fill();
        p.r = r;
      };
      lugar.forEach(p => plano(p, true));
      ctx.fillStyle = gs; ctx.beginPath(); ctx.arc(cx, cy, rs * 2.6, 0, 6.2832); ctx.fill();
      ctx.fillStyle = 'rgb(' + sol.map(v => Math.min(255, v + 40)).join(',') + ')'; ctx.beginPath(); ctx.arc(cx, cy, rs, 0, 6.2832); ctx.fill();
      lugar.slice().sort((a, b) => a.z - b.z).forEach(p => plano(p, false));
      let sobre = null; lugar.forEach(p => { if (p.r && Math.hypot(st.mx - p.x, st.my - p.y) < p.r + 8 * dpr) sobre = p; });
      st.sobre = sobre; cv.style.cursor = sobre && sobre.a.ir ? 'pointer' : 'default';
      if (sobre) { etiqueta.textContent = sobre.a.nombre; etiqueta.style.left = (sobre.x / dpr) + 'px'; etiqueta.style.top = (sobre.y / dpr - sobre.r / dpr - 8) + 'px'; etiqueta.classList.add('on'); }
      else etiqueta.classList.remove('on');
    };
    cv.addEventListener('pointermove', e => { const r = cv.getBoundingClientRect(); st.mx = (e.clientX - r.left) * st.dpr; st.my = (e.clientY - r.top) * st.dpr; });
    cv.addEventListener('pointerleave', () => { st.mx = st.my = -1; });
    cv.addEventListener('click', () => { const s = st.sobre; if (s && s.a.ir) { if (snExp.abrir(s.a.ir.replace(/^#/, ''))) return; const d = document.querySelector(s.a.ir); if (d) d.scrollIntoView({ behavior: 'smooth' }); } });
    preparar(); st.dibujar();
    if ('ResizeObserver' in window) { let tm = 0; new ResizeObserver(() => { clearTimeout(tm); tm = setTimeout(() => { preparar(); st.dibujar(); }, 120); }).observe(caja); }
    caja._sn3d = st; sn3d.lista.push(st); snVigilar(st);
  }
  function snVigilar(st) {
    if ('IntersectionObserver' in window) new IntersectionObserver(es => es.forEach(e => { st.vis = e.isIntersecting; if (st.vis) snBucle(); }), { rootMargin: '80px' }).observe(st.caja);
    snBucle();
  }
  function snBucle() {
    if (sn3d.raf || (window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches)) return;
    let ult = 0;
    const cuadro = t => {
      sn3d.raf = 0;
      const activos = sn3d.lista.filter(s => s.vis && !document.hidden);
      if (!activos.length) return;
      if (t - ult > 30) { ult = t; activos.forEach(s => { try { s.paso(); s.dibujar(); } catch (e) { /* nunca romper la pagina */ } }); }   // ~30 cuadros por segundo
      sn3d.raf = requestAnimationFrame(cuadro);
    };
    sn3d.raf = requestAnimationFrame(cuadro);
  }
  function planetas() {
    $$('.sn-planeta').forEach(c => { try { unPlaneta(c); } catch (e) { /* nunca romper la pagina */ } });
    $$('.sn-sistema').forEach(c => { try { unSistema(c); } catch (e) { /* nunca romper la pagina */ } });
  }
  /* 1.7: piezas de estructura. Cinta: <div class="sn-cinta"><span>..</span><span>..</span></div> (el kit la duplica para que no se corte).
     Carril: <div class="sn-carril">tarjetas</div> (se arrastra con el mouse). Fija: <div class="sn-fija"><div class="sn-fija-lado">..</div>
     <div class="sn-fija-pasos"><article>..</article>...</div></div> (el paso visible se resalta; .sn-fija-num muestra su numero). */
  function estructura() {
    $$('.sn-cinta').forEach(c => {
      if ($(':scope > .sn-cinta-pista', c)) return;
      const items = Array.from(c.children); if (!items.length) return;
      const pista = document.createElement('div'); pista.className = 'sn-cinta-pista';
      const grupo = document.createElement('div'); items.forEach(i => grupo.appendChild(i)); pista.appendChild(grupo);
      let n = 1; while (n < 4) { const copia = grupo.cloneNode(true); copia.setAttribute('aria-hidden', 'true'); pista.appendChild(copia); n++; }
      c.appendChild(pista);
      const largo = grupo.textContent.length; c.style.setProperty('--sn-cinta-t', Math.max(18, Math.min(60, largo * .35)) + 's');
    });
    $$('.sn-bento').forEach(g => {   // si las cajas no llenan la ultima fila, la ultima caja se estira (sin huecos)
      const ajustar = () => {
        const cajas = $$(':scope > *', g); if (!cajas.length) return;
        const cols = getComputedStyle(g).gridTemplateColumns.split(' ').filter(Boolean).length || 1;
        cajas.forEach(c => { c.style.gridColumn = ''; });
        if (cols < 2) return;
        let celdas = 0;
        cajas.forEach(c => { const cl = c.classList, ancho = (cl.contains('sn-caja-grande') || cl.contains('sn-caja-ancha')) ? 2 : 1, alto = (cl.contains('sn-caja-grande') || cl.contains('sn-caja-alta')) ? 2 : 1; celdas += Math.min(ancho, cols) * (cols > 2 ? alto : 1); });
        const falta = (cols - celdas % cols) % cols, ult = cajas[cajas.length - 1];
        if (falta) { const ya = (ult.classList.contains('sn-caja-ancha') || ult.classList.contains('sn-caja-grande')) ? 2 : 1; ult.style.gridColumn = 'span ' + Math.min(cols, ya + falta); }
      };
      ajustar(); window.addEventListener('resize', ajustar);
    });
    $$('.sn-carril').forEach(c => {
      let ini = null;
      c.addEventListener('pointerdown', e => { if (e.pointerType !== 'mouse') return; ini = { x: e.clientX, s: c.scrollLeft, mov: false }; });
      window.addEventListener('pointermove', e => { if (!ini) return; const dx = e.clientX - ini.x; if (Math.abs(dx) > 4) { ini.mov = true; c.classList.add('arrastrando'); } c.scrollLeft = ini.s - dx; });
      window.addEventListener('pointerup', () => { if (!ini) return; const mov = ini.mov; ini = null; c.classList.remove('arrastrando');
        if (mov) { const bloquear = ev => { ev.preventDefault(); ev.stopPropagation(); }; c.addEventListener('click', bloquear, { capture: true, once: true }); setTimeout(() => c.removeEventListener('click', bloquear, { capture: true }), 50); } });
    });
    $$('.sn-fija').forEach(f => {
      const pasos = $$('.sn-fija-pasos > *', f), num = $('.sn-fija-num', f); if (!pasos.length) return;
      const activar = i => { pasos.forEach((p, k) => p.classList.toggle('on', k === i)); if (num) num.textContent = String(i + 1).padStart(2, '0'); };
      activar(0);
      if (!('IntersectionObserver' in window)) { pasos.forEach(p => p.classList.add('on')); return; }
      const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) activar(pasos.indexOf(e.target)); }), { rootMargin: '-45% 0px -45% 0px' });
      pasos.forEach(p => io.observe(p));
    });
  }
  /* 1.8: EXPLORADOR para temas (no negocios). <section class="sn-explorar" data-sn-explorar>
       <div class="sn-explorar-intro"><h1>..</h1><p>..</p></div>
       <div class="sn-explorar-escena">objetos con data-sn-item="id" (o astros de un sn-sistema con data-sn-item)</div>
       <div class="sn-detalles" hidden><article data-sn-detalle="id"><h2>..</h2>..</article>...</div></section>
     Clic en un objeto (o en su boton de la lista que crea el kit) = ficha en un panel (al lado en compu, desde abajo en celular),
     anterior/siguiente, flechas, Esc y enlace #id. Variante sn-explorar-lado: la ficha queda fija a la derecha en compu. */
  const snExp = { abrir: () => false };
  function explorar() {
    $$('[data-sn-explorar]').forEach(ex => {
      if (ex._snExp) return; ex._snExp = true;
      const fichas = $$('[data-sn-detalle]', ex).map(a => ({ id: a.getAttribute('data-sn-detalle'), html: a.innerHTML,
        nombre: (a.getAttribute('data-sn-nombre') || (($('h2,h3', a) || {}).textContent || '') || a.getAttribute('data-sn-detalle')).trim() }));
      $$('.sn-detalles', ex).forEach(d => d.remove()); $$('[data-sn-detalle]', ex).forEach(d => d.remove());
      if (!fichas.length) return;
      const lado = ex.classList.contains('sn-explorar-lado'), angosto = () => matchMedia('(max-width:899px)').matches;
      const en = (document.documentElement.lang || '').toLowerCase().startsWith('en');
      const panel = document.createElement('aside');
      panel.className = 'sn-panel' + (lado ? ' sn-panel-lado' : ''); panel.setAttribute('tabindex', '-1'); panel.setAttribute('aria-live', 'polite');
      panel.innerHTML = '<div class="sn-panel-barra"><button type="button" class="sn-panel-ant">‹</button><span class="sn-panel-cuenta"></span>' +
        '<button type="button" class="sn-panel-sig">›</button><button type="button" class="sn-panel-cerrar">×</button></div><div class="sn-panel-cuerpo"></div>';
      $('.sn-panel-ant', panel).setAttribute('aria-label', en ? 'Previous' : 'Anterior');
      $('.sn-panel-sig', panel).setAttribute('aria-label', en ? 'Next' : 'Siguiente');
      $('.sn-panel-cerrar', panel).setAttribute('aria-label', en ? 'Close' : 'Cerrar');
      (lado ? ex : document.body).appendChild(panel);
      const cuerpo = $('.sn-panel-cuerpo', panel), cuenta = $('.sn-panel-cuenta', panel);
      if (!$('.sn-explorar-lista', ex) && ex.getAttribute('data-sn-lista') !== 'no') {   // botones con los nombres: teclado y celular
        const lista = document.createElement('nav'); lista.className = 'sn-explorar-lista'; lista.setAttribute('aria-label', en ? 'Choose' : 'Elegir');
        fichas.forEach(f => { const b = document.createElement('button'); b.type = 'button'; b.className = 'sn-chip'; b.setAttribute('data-sn-item', f.id); b.textContent = f.nombre; lista.appendChild(b); });
        if (lado) lista.style.gridColumn = '1';
        ex.appendChild(lista);
      }
      const items = () => $$('[data-sn-item]', ex);
      items().forEach(el => {
        if (!/^(BUTTON|A)$/.test(el.tagName)) { el.setAttribute('role', 'button'); el.setAttribute('tabindex', '0'); }
        if (!el.getAttribute('aria-label') && !el.textContent.trim()) { const f = fichas.find(x => x.id === el.getAttribute('data-sn-item')); if (f) el.setAttribute('aria-label', f.nombre); }
      });
      let actual = -1, origen = null;
      const marcar = id => items().forEach(el => { const on = el.getAttribute('data-sn-item') === id; el.classList.toggle('sn-sel', on); el.setAttribute('aria-pressed', String(on)); });
      function abrir(id, desde, quieto) {
        const i = fichas.findIndex(f => f.id === id); if (i < 0) return false;
        actual = i; if (desde) origen = desde;
        cuerpo.innerHTML = fichas[i].html; cuenta.textContent = (i + 1) + ' / ' + fichas.length;
        sn3d.lista = sn3d.lista.filter(s => !s.caja || s.caja.isConnected);   // planetas de la ficha anterior
        $$('.sn-planeta', cuerpo).forEach(c => { try { unPlaneta(c); } catch (e) { /* nunca romper la pagina */ } });
        panel.classList.add('on'); ex.classList.add('sn-explorando'); marcar(id); cuerpo.scrollTop = 0;
        if (!quieto) { try { history.replaceState(null, '', '#' + id); } catch (e) { /* file:// en algunos navegadores */ }
          if (!lado || angosto()) { const c = $('.sn-panel-cerrar', panel); if (c) c.focus({ preventScroll: true }); } }
        return true;
      }
      function cerrar() {
        if (lado && !angosto()) return;
        panel.classList.remove('on'); ex.classList.remove('sn-explorando'); marcar(null);
        try { history.replaceState(null, '', location.pathname + location.search); } catch (e) { /* nada */ }
        if (origen && origen.focus) origen.focus({ preventScroll: true });
      }
      const mover = d => abrir(fichas[(actual + d + fichas.length) % fichas.length].id);
      ex.addEventListener('click', e => { const it = e.target.closest('[data-sn-item]'); if (it && ex.contains(it)) abrir(it.getAttribute('data-sn-item'), it); });
      ex.addEventListener('keydown', e => { const it = e.target.closest('[data-sn-item]'); if (it && (e.key === 'Enter' || e.key === ' ') && !/^(BUTTON|A)$/.test(it.tagName)) { e.preventDefault(); abrir(it.getAttribute('data-sn-item'), it); } });
      $('.sn-panel-ant', panel).addEventListener('click', () => mover(-1));
      $('.sn-panel-sig', panel).addEventListener('click', () => mover(1));
      $('.sn-panel-cerrar', panel).addEventListener('click', cerrar);
      document.addEventListener('keydown', e => {
        if (!panel.classList.contains('on') || /^(INPUT|TEXTAREA|SELECT)$/.test((e.target || {}).tagName || '')) return;
        if (e.key === 'Escape') cerrar(); else if (e.key === 'ArrowRight') mover(1); else if (e.key === 'ArrowLeft') mover(-1);
      });
      const previo = snExp.abrir; snExp.abrir = id => abrir(id, null) || previo(id);
      const h = decodeURIComponent((location.hash || '').slice(1));
      if (h && fichas.some(f => f.id === h)) setTimeout(() => abrir(h, null, true), 250);
      else if (lado && !angosto()) abrir(fichas[0].id, null, true);
    });
  }
  /* 11-dic: EFECTOS AUTOMATICOS. Python pone <html data-sn-auto="linea borde cinta hundir iman"> segun el tema y lo que la pagina tiene. */
  function autoEfectos() {
    const html = document.documentElement;
    const lista = (html.getAttribute('data-sn-auto') || '').split(/\s+/);
    if (!lista[0]) return;
    const quieto = matchMedia('(prefers-reduced-motion: reduce)').matches;
    const fino = matchMedia('(hover: hover) and (pointer: fine)').matches;
    if (lista.includes('linea')) autoLinea(quieto);
    if (lista.includes('borde')) { const t = $$('.sn-card[data-sn-etiqueta]')[0]; if (t && !$('.sn-plan.sn-dest')) t.classList.add('sn-brillo'); }
    if (lista.includes('cinta') && !quieto) autoCinta();
    if (lista.includes('hundir') && fino && !quieto && !document.body.hasAttribute('data-sn-3d')) autoHundir();
    if (lista.includes('iman') && fino && !quieto) autoIman();
  }
  function autoLinea(quieto) {
    const lineas = $$('.sn-linea'), pasos = $$('.sn-pasos > li');
    if (!lineas.length && !pasos.length) return;
    const items = $$('.sn-linea > li').concat(pasos);
    if (quieto) { lineas.forEach(l => l.style.setProperty('--sn-avance', '1')); items.forEach(i => i.classList.add('sn-pasado')); return; }
    let pend = false;
    const medir = () => {
      pend = false;
      const h = innerHeight, marca = h * 0.62;
      lineas.forEach(l => { const r = l.getBoundingClientRect(); const k = Math.max(0, Math.min(1, (marca - r.top) / Math.max(1, r.height))); l.style.setProperty('--sn-avance', k.toFixed(3)); });
      items.forEach(i => i.classList.toggle('sn-pasado', i.getBoundingClientRect().top < marca));
    };
    addEventListener('scroll', () => { if (!pend) { pend = true; requestAnimationFrame(medir); } }, { passive: true });
    addEventListener('resize', medir);
    medir();
  }
  function autoCinta() {
    const cintas = $$('.sn-cinta');
    if (!cintas.length) return;
    let ultimo = scrollY, vel = 0, corriendo = false;
    const paso = () => {
      const dy = scrollY - ultimo; ultimo = scrollY;
      vel = vel * 0.86 + dy * 0.14;
      const k = Math.max(-5, Math.min(5, vel / 6));
      cintas.forEach(c => {
        const p = $('.sn-cinta-pista', c); if (!p || !p.getAnimations) return;
        p.getAnimations().forEach(a => { a.playbackRate = Math.abs(k) < 0.15 ? 1 : (k > 0 ? 1 + k : Math.min(-1, -1 + k)); });
        c.style.transform = Math.abs(k) < 0.15 ? '' : 'skewY(' + (-k * 0.6).toFixed(2) + 'deg)';
      });
      if (Math.abs(vel) > 0.05) requestAnimationFrame(paso); else { corriendo = false; cintas.forEach(c => { c.style.transform = ''; const p = $('.sn-cinta-pista', c); if (p && p.getAnimations) p.getAnimations().forEach(a => { a.playbackRate = 1; }); }); }
    };
    addEventListener('scroll', () => { if (!corriendo) { corriendo = true; requestAnimationFrame(paso); } }, { passive: true });
  }
  function autoHundir() {
    $$('.sn-card, .sn-feature, .sn-plan, .sn-caja').forEach(el => {
      if (el.hasAttribute('data-sn-tilt') || el.closest('.sn-carril')) return;
      el.classList.add('sn-hunde');
      el.addEventListener('pointermove', e => {
        const r = el.getBoundingClientRect(), x = (e.clientX - r.left) / r.width - 0.5, y = (e.clientY - r.top) / r.height - 0.5;
        el.style.transform = 'perspective(900px) rotateX(' + (-y * 7).toFixed(2) + 'deg) rotateY(' + (x * 7).toFixed(2) + 'deg) scale(.985)';   /* el punto bajo el raton se aleja (se hunde) */
        el.style.setProperty('--sn-hx', ((x + 0.5) * 100).toFixed(1) + '%'); el.style.setProperty('--sn-hy', ((y + 0.5) * 100).toFixed(1) + '%');
      });
      el.addEventListener('pointerleave', () => { el.style.transform = ''; });
    });
  }
  function autoIman() {
    $$('.sn-hero .sn-btn:not(.sn-btn-ghost), .sn-cta .sn-btn:not(.sn-btn-ghost), .sn-banda .sn-btn:not(.sn-btn-ghost)').forEach(b => {
      b.classList.add('sn-iman');
      const zona = b.parentElement || b;
      zona.addEventListener('pointermove', e => {
        const r = b.getBoundingClientRect(), dx = e.clientX - (r.left + r.width / 2), dy = e.clientY - (r.top + r.height / 2), d = Math.hypot(dx, dy);
        if (d > 110) { b.style.transform = ''; return; }
        const f = (1 - d / 110) * 0.35; b.style.transform = 'translate(' + (dx * f).toFixed(1) + 'px,' + (dy * f).toFixed(1) + 'px)';
      });
      zona.addEventListener('pointerleave', () => { b.style.transform = ''; });
    });
  }
  /* 11-dic: COMPARADOR antes/despues. <div class="sn-comparar" data-sn-comparar><div class="sn-antes">..</div><div class="sn-despues">..</div></div> */
  function comparar() {
    $$('[data-sn-comparar]').forEach(c => {
      if ($('.sn-comparar-control', c)) return;
      const en = (document.documentElement.lang || '').startsWith('en');
      const et = (c.getAttribute('data-sn-etiquetas') || (en ? 'Before|After' : 'Antes|Después')).split('|');
      const a = $('.sn-antes', c), d = $('.sn-despues', c);
      if (!a || !d) return;
      a.setAttribute('data-sn-et', et[0] || ''); d.setAttribute('data-sn-et', et[1] || '');
      const linea = document.createElement('span'); linea.className = 'sn-comparar-linea'; linea.setAttribute('aria-hidden', 'true');
      const r = document.createElement('input'); r.type = 'range'; r.min = '0'; r.max = '100'; r.value = '50'; r.className = 'sn-comparar-control';
      r.setAttribute('aria-label', en ? 'Compare before and after' : 'Comparar antes y después');
      const poner = v => c.style.setProperty('--sn-corte', v + '%');
      r.addEventListener('input', () => poner(r.value));
      c.append(linea, r); poner(50);
    });
  }
  /* 11-dic: CUENTA REGRESIVA. <div class="sn-cuenta" data-sn-cuenta="2027-03-14T20:00" data-sn-fin="Ya empezo"></div> */
  function cuenta() {
    $$('[data-sn-cuenta]').forEach(c => {
      const meta = new Date(c.getAttribute('data-sn-cuenta')).getTime();
      if (isNaN(meta)) return;
      const en = (document.documentElement.lang || '').startsWith('en');
      const nombres = en ? ['days', 'hours', 'min', 'sec'] : ['días', 'horas', 'min', 'seg'];
      c.setAttribute('role', 'timer'); c.innerHTML = '';
      let t = null;
      const cajas = nombres.map(n => { const b = document.createElement('div'); b.className = 'sn-cuenta-caja'; b.innerHTML = '<b>0</b><small></small>'; b.lastChild.textContent = n; c.appendChild(b); return b.firstChild; });
      const tick = () => {
        let s = Math.max(0, Math.floor((meta - Date.now()) / 1000));
        if (s <= 0) { c.textContent = c.getAttribute('data-sn-fin') || (en ? 'It has started!' : '¡Ya empezó!'); c.classList.add('sn-cuenta-fin'); if (t) clearInterval(t); return; }
        const v = [Math.floor(s / 86400), Math.floor(s % 86400 / 3600), Math.floor(s % 3600 / 60), s % 60];
        v.forEach((n, i) => { const txt = i ? String(n).padStart(2, '0') : String(n); if (cajas[i].textContent !== txt) cajas[i].textContent = txt; });
      };
      t = setInterval(tick, 1000); tick();
    });
  }
  /* 11-dic: ESCRIBIR AL BAJAR. <h2 data-sn-escribir>Una frase clave</h2>: se escribe letra a letra mientras se baja (sin JS se ve completa). */
  function escribir() {
    const quieto = matchMedia('(prefers-reduced-motion: reduce)').matches;
    $$('[data-sn-escribir]').forEach(el => {
      if (quieto || el.querySelector('.sn-esc-letras')) return;
      const txt = el.textContent.replace(/\s+/g, ' ').trim();
      if (!txt) return;
      el.setAttribute('aria-label', txt);
      const caja = document.createElement('span'); caja.className = 'sn-esc-letras'; caja.setAttribute('aria-hidden', 'true');
      const letras = Array.from(txt).map(ch => { const s = document.createElement('span'); s.textContent = ch; caja.appendChild(s); return s; });
      const cur = document.createElement('span'); cur.className = 'sn-esc-cursor'; cur.setAttribute('aria-hidden', 'true');
      el.textContent = ''; el.append(caja); caja.appendChild(cur);
      let pend = false, ultimo = -1;
      const medir = () => {
        pend = false;
        const r = el.getBoundingClientRect(), h = innerHeight;
        const k = Math.max(0, Math.min(1, (h * 0.92 - r.top) / (h * 0.5)));
        const n = Math.round(k * letras.length);
        if (n === ultimo) return; ultimo = n;
        letras.forEach((s, i) => s.classList.toggle('on', i < n));
        caja.insertBefore(cur, letras[n] || null);
        el.classList.toggle('sn-esc-listo', n >= letras.length);
      };
      addEventListener('scroll', () => { if (!pend) { pend = true; requestAnimationFrame(medir); } }, { passive: true });
      medir();
    });
  }
  function init() { try { contraste(); } catch (e) { /* nunca romper la pagina */ } entrada(); menu(); filtros(); reveal(); forms(); carrito(); profundidad(); contadores(); pestanas(); periodo(); faq(); whatsapp(); abierto(); visor(); opiniones(); cabecera(); particulas(); explorar(); planetas(); estructura(); autoEfectos(); comparar(); cuenta(); escribir(); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
  return { init, aviso, leerHorario };
})();
