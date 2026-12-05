/* SovNode - kit de PLATAFORMAS 2D (3-dic-2026). Motor probado: el modelo solo escribe el MAPA del nivel y que cuadros son cada animacion.
   Uso:
     SNPlataformas.iniciar({
       contenedor: '#juego',                 // donde va el juego (se crea el canvas dentro)
       mapa: ['....', '....'],               // una cadena por fila; ver LEYENDA
       tema: 'pradera',                      // pradera | atardecer | noche | cueva | nieve
       personaje: { animaciones: { quieto: ['imagenes/hoja1/sprite_01.png', ...], caminar: [...], correr: [...], saltar: [...], caer: [...], herido: [...], victoria: [...] },
                    alto: 1.8 },             // alto del personaje en bloques (1 bloque = tile)
       vidas: 3, textos: { titulo: 'Mi juego', instrucciones: '...' }
     });
   LEYENDA del mapa: '#' tierra (con pasto si arriba esta vacio)  'B' ladrillo  '=' plataforma de paso (se atraviesa desde abajo)
                     '^' pinchos  'o' moneda  '?' bloque sorpresa (golpealo desde abajo)  'e' enemigo  'P' inicio del jugador  'F' meta (bandera)
                     '.' o ' ' vacio
   Calcula solo: escala del personaje, hitbox (mas angosta que el dibujo, como en los juegos de verdad), alineacion por los pies
   (window.SN_SPRITES, lo inserta SovNode con los datos del recorte), colisiones por bloques, coyote time, salto variable, camara,
   fondos con profundidad, particulas, sonidos y controles de teclado y tactiles. */
(function () {
  'use strict';
  var TEMAS = {
    pradera:   { cielo: ['#5ec8ff', '#c6efff'], sol: '#fff3b0', capas: ['#9fd8a8', '#6fbf7f', '#4a9a5c'], tierra: '#9a6331', tierra2: '#7a4a22', pasto: '#57c247', pasto2: '#3e9a33', ladrillo: '#c8643b', nube: 'rgba(255,255,255,.9)', noche: false },
    atardecer: { cielo: ['#ff8a5c', '#ffd27a'], sol: '#fff0c0', capas: ['#d98a7a', '#a8607a', '#6d4566'], tierra: '#8a5a3c', tierra2: '#6a4028', pasto: '#d9a441', pasto2: '#b07f2a', ladrillo: '#b4563a', nube: 'rgba(255,235,220,.85)', noche: false },
    noche:     { cielo: ['#0c1030', '#2b2f6b'], sol: '#f4f1d0', capas: ['#2c3270', '#232858', '#1a1e44'], tierra: '#4a3d5c', tierra2: '#372c46', pasto: '#4c8f8a', pasto2: '#356b67', ladrillo: '#6a4a7a', nube: 'rgba(180,190,255,.25)', noche: true },
    cueva:     { cielo: ['#1b1512', '#3a2a22'], sol: null, capas: ['#3d2e26', '#30241e', '#241a15'], tierra: '#6b5444', tierra2: '#4f3c30', pasto: '#7aa06a', pasto2: '#587a4c', ladrillo: '#7d5a48', nube: null, noche: true },
    nieve:     { cielo: ['#9fc9ef', '#e9f4ff'], sol: '#ffffff', capas: ['#d6e6f5', '#b9d0e8', '#93b2d2'], tierra: '#8b7d8f', tierra2: '#6e6273', pasto: '#ffffff', pasto2: '#d7e6f2', ladrillo: '#9c8aa6', nube: 'rgba(255,255,255,.95)', noche: false }
  };
  var ANCHO = 960, ALTO = 540;

  function hash(x, y) { var h = (x * 374761393 + y * 668265263) | 0; h = (h ^ (h >>> 13)) * 1274126177; return ((h ^ (h >>> 16)) >>> 0) / 4294967295; }
  function lerp(a, b, t) { return a + (b - a) * t; }
  function clamp(v, a, b) { return v < a ? a : v > b ? b : v; }

  function iniciar(cfg) {
    cfg = cfg || {};
    var cont = typeof cfg.contenedor === 'string' ? document.querySelector(cfg.contenedor) : cfg.contenedor;
    if (!cont) { cont = document.createElement('div'); document.body.appendChild(cont); }
    var T = cfg.tile || 40;
    var tema = TEMAS[cfg.tema] || TEMAS.pradera;
    var mapa = (cfg.mapa || []).map(function (f) { return String(f); });
    if (!mapa.length) mapa = ['', '', '', '', '', '', '', '', '', '', 'P..........F', '############'];
    var filas = mapa.length, cols = 0;
    mapa.forEach(function (f) { cols = Math.max(cols, f.length); });
    var anchoNivel = cols * T, altoNivel = filas * T;
    var textos = cfg.textos || {};
    var info = cfg.sprites_info || window.SN_SPRITES || {};

    // ---------------------------------------------------------------- canvas
    cont.classList.add('snp-cont');
    var est = document.createElement('style');
    est.textContent = '.snp-cont{position:relative;width:100%;max-width:960px;margin:0 auto;aspect-ratio:16/9;user-select:none;-webkit-user-select:none;touch-action:none}' +
      '.snp-cont canvas{width:100%;height:100%;display:block;border-radius:12px;box-shadow:0 10px 40px rgba(0,0,0,.35)}' +
      '.snp-capa{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;color:#fff;' +
      'background:radial-gradient(ellipse at center,rgba(10,14,40,.55),rgba(10,14,40,.85));border-radius:12px;font-family:system-ui,Segoe UI,Arial,sans-serif;padding:16px}' +
      '.snp-capa h1{margin:0 0 6px;font-size:clamp(26px,6vw,54px);letter-spacing:.5px;text-shadow:0 4px 0 rgba(0,0,0,.35)}' +
      '.snp-capa p{margin:4px 0;font-size:clamp(13px,2.2vw,17px);opacity:.92;max-width:560px}' +
      '.snp-capa button{margin-top:14px;padding:12px 28px;font-size:18px;font-weight:700;border:0;border-radius:999px;background:#ffcf3d;color:#2a1d00;cursor:pointer;box-shadow:0 5px 0 #c99a12}' +
      '.snp-capa button:active{transform:translateY(3px);box-shadow:0 2px 0 #c99a12}' +
      '.snp-tactil{position:absolute;bottom:10px;display:none;gap:10px}.snp-tactil button{width:64px;height:64px;border-radius:50%;border:0;background:rgba(255,255,255,.28);color:#fff;font-size:26px}' +
      '@media (hover:none){.snp-tactil{display:flex}}';
    document.head.appendChild(est);
    var lienzo = document.createElement('canvas');
    var dpr = Math.min(2, window.devicePixelRatio || 1);
    lienzo.width = ANCHO * dpr; lienzo.height = ALTO * dpr;
    cont.appendChild(lienzo);
    var ctx = lienzo.getContext('2d');
    ctx.scale(dpr, dpr);
    ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = 'high';

    // ---------------------------------------------------------------- nivel
    var solidos = [], monedas = [], enemigos = [], inicio = { x: T, y: altoNivel - 3 * T }, meta = null;
    for (var y = 0; y < filas; y++) {
      solidos.push([]);
      for (var x = 0; x < cols; x++) {
        var c = mapa[y][x] || '.';
        var s = (c === '#' || c === 'B' || c === '=' || c === '?' || c === '^') ? c : null;
        solidos[y].push(s);
        if (c === 'o') monedas.push({ x: x * T + T / 2, y: y * T + T / 2, tomada: false, fase: hash(x, y) * 6 });
        if (c === 'e') enemigos.push({ x: x * T + 4, y: y * T + T * 0.35, w: T - 8, h: T * 0.65, vx: -(cfg.velocidad_enemigos || 55), vivo: true, aplastado: 0, fase: hash(y, x) * 6 });
        if (c === 'P') inicio = { x: x * T, y: y * T };
        if (c === 'F') meta = { x: x * T + T / 2, y: y * T + T };
      }
    }
    var usados = {};   // bloques ? ya golpeados
    function tile(tx, ty) { if (tx < 0 || tx >= cols) return '#'; if (ty < 0 || ty >= filas) return null; return solidos[ty][tx]; }

    // ---------------------------------------------------------------- texturas de bloques (se pintan una vez)
    function nuevoLienzo(w, h) { var c = document.createElement('canvas'); c.width = w * 2; c.height = h * 2; var g = c.getContext('2d'); g.scale(2, 2); return [c, g]; }
    function texTierra(conPasto, sx) {
      var r = nuevoLienzo(T, T), c = r[0], g = r[1];
      g.fillStyle = tema.tierra; g.fillRect(0, 0, T, T);
      for (var i = 0; i < 14; i++) { g.fillStyle = i % 2 ? tema.tierra2 : 'rgba(255,255,255,.08)'; var px = hash(i + sx, 3) * T, py = hash(7, i + sx) * T; g.beginPath(); g.ellipse(px, py, 2 + hash(i, i) * 3, 1.5 + hash(i, 2) * 2, 0, 0, 7); g.fill(); }
      if (conPasto) {
        var gr = g.createLinearGradient(0, 0, 0, T * 0.35); gr.addColorStop(0, tema.pasto); gr.addColorStop(1, tema.pasto2);
        g.fillStyle = gr; g.beginPath(); g.moveTo(0, 0); g.lineTo(T, 0); g.lineTo(T, T * 0.28);
        for (var k = 6; k >= 0; k--) g.lineTo(k * T / 6, T * 0.28 + (k % 2 ? 5 : 0) + hash(k, sx) * 3);
        g.closePath(); g.fill();
        g.fillStyle = 'rgba(255,255,255,.25)'; g.fillRect(0, 0, T, 3);
      }
      return c;
    }
    function texLadrillo() {
      var r = nuevoLienzo(T, T), c = r[0], g = r[1];
      g.fillStyle = tema.ladrillo; g.fillRect(0, 0, T, T);
      g.strokeStyle = 'rgba(0,0,0,.28)'; g.lineWidth = 2;
      for (var f = 0; f < 4; f++) { var yy = f * T / 4; g.beginPath(); g.moveTo(0, yy); g.lineTo(T, yy); g.stroke(); for (var k = 0; k < 2; k++) { var xx = (k * T / 2 + (f % 2) * T / 4); g.beginPath(); g.moveTo(xx, yy); g.lineTo(xx, yy + T / 4); g.stroke(); } }
      g.fillStyle = 'rgba(255,255,255,.12)'; g.fillRect(0, 0, T, 3);
      return c;
    }
    function texTabla() {
      var r = nuevoLienzo(T, T * 0.4), c = r[0], g = r[1];
      var gr = g.createLinearGradient(0, 0, 0, T * 0.4); gr.addColorStop(0, '#d8a25c'); gr.addColorStop(1, '#94622c');
      g.fillStyle = gr; g.fillRect(0, 0, T, T * 0.3);
      g.fillStyle = 'rgba(0,0,0,.25)'; g.fillRect(0, T * 0.3, T, 3); g.fillRect(T - 2, 0, 2, T * 0.3);
      g.fillStyle = '#6b4520'; g.beginPath(); g.arc(6, T * 0.15, 2, 0, 7); g.arc(T - 6, T * 0.15, 2, 0, 7); g.fill();
      return c;
    }
    function texSorpresa(usado) {
      var r = nuevoLienzo(T, T), c = r[0], g = r[1];
      var gr = g.createLinearGradient(0, 0, 0, T); gr.addColorStop(0, usado ? '#a08a74' : '#ffd84a'); gr.addColorStop(1, usado ? '#7a6654' : '#e8a51c');
      g.fillStyle = gr; g.beginPath(); g.roundRect ? g.roundRect(1, 1, T - 2, T - 2, 6) : g.rect(1, 1, T - 2, T - 2); g.fill();
      g.strokeStyle = 'rgba(0,0,0,.3)'; g.lineWidth = 2; g.stroke();
      if (!usado) { g.fillStyle = '#fff'; g.font = 'bold ' + Math.round(T * 0.6) + 'px system-ui,Arial'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('?', T / 2, T / 2 + 2); }
      return c;
    }
    function texPinchos() {
      var r = nuevoLienzo(T, T), c = r[0], g = r[1];
      for (var k = 0; k < 4; k++) {
        var x0 = k * T / 4, gr = g.createLinearGradient(x0, 0, x0 + T / 4, 0); gr.addColorStop(0, '#e8eef5'); gr.addColorStop(1, '#8a97a8');
        g.fillStyle = gr; g.beginPath(); g.moveTo(x0, T); g.lineTo(x0 + T / 8, T * 0.45); g.lineTo(x0 + T / 4, T); g.closePath(); g.fill();
      }
      return c;
    }
    var TEX = { tierraP: [texTierra(true, 1), texTierra(true, 2)], tierra: [texTierra(false, 3), texTierra(false, 4)], B: texLadrillo(), '=': texTabla(), '?': texSorpresa(false), '?u': texSorpresa(true), '^': texPinchos() };

    // ---------------------------------------------------------------- personaje
    var anims = {}, pj = cfg.personaje || {};
    var listas = pj.animaciones || {};
    var porCargar = 0, cargadas = 0;
    Object.keys(listas).forEach(function (k) {
      anims[k] = (listas[k] || []).map(function (src) {
        var im = new Image(); porCargar++;
        im.onload = im.onerror = function () { cargadas++; };
        im.src = src;
        var d = info[src] || info[src.split('/').pop()] || {};
        return { img: im, src: src, pie: d.pie_x };
      });
    });
    var RESERVA = { correr: ['caminar', 'quieto'], caminar: ['correr', 'quieto'], saltar: ['caer', 'quieto'], caer: ['saltar', 'quieto'], herido: ['caer', 'quieto'], victoria: ['saltar', 'quieto'], quieto: ['caminar', 'correr'] };
    function anim(nombre) {
      if (anims[nombre] && anims[nombre].length) return anims[nombre];
      var r = RESERVA[nombre] || [];
      for (var i = 0; i < r.length; i++) if (anims[r[i]] && anims[r[i]].length) return anims[r[i]];
      for (var k in anims) if (anims[k].length) return anims[k];
      return null;
    }
    var altoDibujo = (pj.alto || 1.8) * T;
    var escala = 1, hb = { w: T * 0.6, h: altoDibujo * 0.88 };
    function calibrar() {   // con las imagenes cargadas: escala para que mida `alto` bloques, hitbox mas angosta que el dibujo
      var a = anim('quieto');
      if (!a) return;
      var hs = [], ws = [];
      a.forEach(function (f) { if (f.img.naturalHeight) { hs.push(f.img.naturalHeight); ws.push(f.img.naturalWidth); } });
      if (!hs.length) return;
      hs.sort(function (p, q) { return p - q; }); ws.sort(function (p, q) { return p - q; });
      var h = hs[hs.length >> 1], w = ws[ws.length >> 1];
      escala = altoDibujo / h;
      hb = { w: Math.min(T * 0.85, w * escala * 0.55), h: altoDibujo * 0.86 };
    }

    var J = { x: 0, y: 0, vx: 0, vy: 0, suelo: false, mira: 1, coyote: 0, buffer: 0, herido: 0, inv: 0, cuadro: 0, tAnim: 0, estado: 'quieto', aterrizo: 0 };
    var vidas = cfg.vidas || 3, puntos = 0, totalMonedas = monedas.length, fase = 'inicio', temblor = 0, camX = 0, camY = 0, tiempo = 0;
    var particulas = [];
    var G = 2300, VMAX = (cfg.velocidad || 4.6) * T, ACEL = VMAX * 9, FRENO = VMAX * 11, VSALTO = Math.sqrt(2 * G * (cfg.salto || 3.3) * T);

    function colocar() {
      var tx0 = Math.floor((inicio.x + T / 2) / T), ty0 = Math.floor(inicio.y / T);
      while (ty0 < filas - 1 && !tile(tx0, ty0 + 1)) ty0++;   // apoyado en el suelo desde el principio (no flota en la pantalla de inicio)
      J.x = inicio.x + (T - hb.w) / 2; J.y = (ty0 + 1) * T - hb.h - 0.5; J.vx = J.vy = 0; J.inv = 1; J.herido = 0; camX = clamp(J.x - ANCHO / 2, 0, Math.max(0, anchoNivel - ANCHO)); }

    // ---------------------------------------------------------------- sonido
    var audio = null, mudo = false;
    function son(f, d, tipo, f2) {
      if (mudo) return;
      try {
        audio = audio || new (window.AudioContext || window.webkitAudioContext)();
        var o = audio.createOscillator(), v = audio.createGain(), t0 = audio.currentTime;
        o.type = tipo || 'square'; o.frequency.setValueAtTime(f, t0); if (f2) o.frequency.exponentialRampToValueAtTime(f2, t0 + d);
        v.gain.setValueAtTime(0.08, t0); v.gain.exponentialRampToValueAtTime(0.0008, t0 + d);
        o.connect(v); v.connect(audio.destination); o.start(t0); o.stop(t0 + d);
      } catch (e) {}
    }

    // ---------------------------------------------------------------- particulas
    function polvo(x, y, n, col) { for (var i = 0; i < n; i++) particulas.push({ x: x, y: y, vx: (Math.random() - 0.5) * 160, vy: -Math.random() * 120, v: 0.45 + Math.random() * 0.3, t: 0, r: 2 + Math.random() * 3, c: col || 'rgba(255,255,255,.75)' }); }
    function brillo(x, y) { for (var i = 0; i < 10; i++) { var a = i / 10 * 6.28; particulas.push({ x: x, y: y, vx: Math.cos(a) * 140, vy: Math.sin(a) * 140, v: 0.4, t: 0, r: 2.5, c: '#ffe56b' }); } }

    // ---------------------------------------------------------------- fisica
    function chocaRect(x, y, w, h, cb) {
      var x0 = Math.floor(x / T), x1 = Math.floor((x + w - 0.01) / T), y0 = Math.floor(y / T), y1 = Math.floor((y + h - 0.01) / T);
      for (var ty = y0; ty <= y1; ty++) for (var tx = x0; tx <= x1; tx++) { var t = tile(tx, ty); if (t && cb(t, tx, ty)) return true; }
      return false;
    }
    function moverJugador(dt) {
      // horizontal
      J.x += J.vx * dt;
      chocaRect(J.x, J.y, hb.w, hb.h, function (t, tx, ty) {
        if (t === '=' || t === '^') return false;
        if (J.vx > 0) J.x = tx * T - hb.w; else if (J.vx < 0) J.x = (tx + 1) * T;
        J.vx = 0; return true;
      });
      J.x = clamp(J.x, 0, anchoNivel - hb.w);
      // vertical
      var antesAbajo = J.y + hb.h;
      J.y += J.vy * dt;
      var estabaEnSuelo = J.suelo;
      J.suelo = false;
      chocaRect(J.x, J.y, hb.w, hb.h, function (t, tx, ty) {
        var top = ty * T;
        if (t === '^') return false;
        if (t === '=') {   // de paso: solo frena al caer desde arriba
          if (J.vy >= 0 && antesAbajo <= top + 2) { J.y = top - hb.h; J.vy = 0; J.suelo = true; return true; }
          return false;
        }
        if (J.vy > 0) { J.y = top - hb.h; J.vy = 0; J.suelo = true; }
        else if (J.vy < 0) {
          J.y = (ty + 1) * T; J.vy = 40;
          if (t === '?' && !usados[tx + ',' + ty]) { usados[tx + ',' + ty] = 1; puntos++; totalMonedas++; brillo(tx * T + T / 2, ty * T - 6); son(990, 0.18, 'square', 1500); rebote[tx + ',' + ty] = 0.18; }
          else son(140, 0.06, 'triangle');
        }
        return true;
      });
      if (J.suelo && !estabaEnSuelo && J.aterrizo <= 0) { polvo(J.x + hb.w / 2, J.y + hb.h, 7); J.aterrizo = 0.15; }
      // pinchos
      if (J.inv <= 0 && chocaRect(J.x + 4, J.y + hb.h * 0.5, hb.w - 8, hb.h * 0.5, function (t) { return t === '^'; })) danar();
    }
    var rebote = {};

    function danar() {
      if (J.inv > 0 || fase !== 'juego') return;
      vidas--; temblor = 0.35; J.herido = 0.45; J.inv = 1.6; J.vy = -VSALTO * 0.55; J.vx = -J.mira * VMAX * 0.8;
      son(220, 0.3, 'sawtooth', 70);
      if (vidas <= 0) terminar(false);
    }

    function actualizar(dt) {
      tiempo += dt;
      if (fase !== 'juego') { J.tAnim += dt; return; }
      var izq = teclas.izq, der = teclas.der, saltar = teclas.salto;
      var dir = (der ? 1 : 0) - (izq ? 1 : 0);
      if (J.herido > 0) { J.herido -= dt; dir = 0; }
      if (dir) { J.vx += dir * ACEL * dt; J.mira = dir; }
      else { var f = FRENO * dt; J.vx = Math.abs(J.vx) <= f ? 0 : J.vx - Math.sign(J.vx) * f; }
      J.vx = clamp(J.vx, -VMAX, VMAX);
      J.coyote = J.suelo ? 0.1 : J.coyote - dt;
      J.buffer = pulsoSalto ? 0.13 : J.buffer - dt; pulsoSalto = false;
      if (J.buffer > 0 && J.coyote > 0) { J.vy = -VSALTO; J.coyote = 0; J.buffer = 0; J.suelo = false; polvo(J.x + hb.w / 2, J.y + hb.h, 5); son(380, 0.15, 'square', 720); }
      if (!saltar && J.vy < -VSALTO * 0.45) J.vy = -VSALTO * 0.45;   // salto variable: soltar = salto corto
      J.vy = Math.min(J.vy + G * dt, 1100);
      moverJugador(dt);
      if (J.inv > 0) J.inv -= dt;
      if (J.aterrizo > 0) J.aterrizo -= dt;
      if (J.y > altoNivel + 200) { vidas--; temblor = 0.3; son(160, 0.4, 'sawtooth', 60); if (vidas <= 0) terminar(false); else colocar(); }
      // monedas
      monedas.forEach(function (m) {
        if (m.tomada) return;
        if (Math.abs(m.x - (J.x + hb.w / 2)) < hb.w / 2 + T * 0.3 && Math.abs(m.y - (J.y + hb.h / 2)) < hb.h / 2 + T * 0.3) { m.tomada = true; puntos++; brillo(m.x, m.y); son(1046, 0.12, 'square', 1568); }
      });
      // enemigos
      enemigos.forEach(function (e) {
        if (!e.vivo) { e.aplastado -= dt; return; }
        e.fase += dt * 8;
        var nx = e.x + e.vx * dt;
        var frente = e.vx > 0 ? nx + e.w : nx;
        var tx = Math.floor(frente / T), tyPie = Math.floor((e.y + e.h + 2) / T), tyCuerpo = Math.floor((e.y + e.h / 2) / T);
        var pared = tile(tx, tyCuerpo) && tile(tx, tyCuerpo) !== '=';
        var hueco = !tile(tx, tyPie);
        if (pared || hueco) e.vx = -e.vx; else e.x = nx;
        if (J.x < e.x + e.w && J.x + hb.w > e.x && J.y < e.y + e.h && J.y + hb.h > e.y) {
          if (J.vy > 60 && J.y + hb.h - e.y < e.h * 0.6) { e.vivo = false; e.aplastado = 0.5; J.vy = -VSALTO * 0.6; puntos++; polvo(e.x + e.w / 2, e.y + e.h, 10, 'rgba(160,255,140,.8)'); son(600, 0.15, 'square', 200); temblor = 0.1; }
          else danar();
        }
      });
      // meta
      if (meta && Math.abs(J.x + hb.w / 2 - meta.x) < T * 0.6 && J.y + hb.h > meta.y - 4 * T && J.y < meta.y) terminar(true);
      // particulas
      particulas = particulas.filter(function (p) { p.t += dt; p.x += p.vx * dt; p.y += p.vy * dt; p.vy += 500 * dt; return p.t < p.v; });
      Object.keys(rebote).forEach(function (k) { rebote[k] -= dt; if (rebote[k] <= 0) delete rebote[k]; });
      // estado de animacion
      var nuevo = J.herido > 0 ? 'herido' : !J.suelo ? (J.vy < 0 ? 'saltar' : 'caer') : Math.abs(J.vx) > VMAX * 0.65 ? 'correr' : Math.abs(J.vx) > 15 ? 'caminar' : 'quieto';
      if (nuevo !== J.estado) { J.estado = nuevo; J.cuadro = 0; J.tAnim = 0; }
      J.tAnim += dt;
      // camara con anticipacion hacia donde mira
      var objX = J.x + hb.w / 2 - ANCHO / 2 + J.mira * 80, objY = J.y + hb.h / 2 - ALTO * 0.55;
      camX = lerp(camX, clamp(objX, 0, Math.max(0, anchoNivel - ANCHO)), Math.min(1, dt * 5));
      camY = lerp(camY, clamp(objY, 0, Math.max(0, altoNivel - ALTO)), Math.min(1, dt * 4));
      if (temblor > 0) temblor -= dt;
    }

    // ---------------------------------------------------------------- dibujo
    function fondo() {
      var g = ctx.createLinearGradient(0, 0, 0, ALTO); g.addColorStop(0, tema.cielo[0]); g.addColorStop(1, tema.cielo[1]);
      ctx.fillStyle = g; ctx.fillRect(0, 0, ANCHO, ALTO);
      if (tema.noche) for (var i = 0; i < 70; i++) { ctx.fillStyle = 'rgba(255,255,255,' + (0.3 + 0.5 * Math.abs(Math.sin(tiempo * 1.5 + i))) + ')'; ctx.fillRect((hash(i, 1) * ANCHO * 1.5 - camX * 0.05) % ANCHO, hash(1, i) * ALTO * 0.6, 2, 2); }
      if (tema.sol) { var sx = ANCHO * 0.78 - camX * 0.03, sy = 95; var gs = ctx.createRadialGradient(sx, sy, 10, sx, sy, 120); gs.addColorStop(0, tema.sol); gs.addColorStop(0.35, tema.sol); gs.addColorStop(1, 'rgba(255,255,255,0)'); ctx.fillStyle = gs; ctx.fillRect(sx - 120, sy - 120, 240, 240); }
      if (tema.nube) for (var n = 0; n < 7; n++) {
        var nx = ((hash(n, 9) * 2400 - camX * 0.18 - tiempo * 8) % (ANCHO + 300) + ANCHO + 300) % (ANCHO + 300) - 150, ny = 50 + hash(9, n) * 140;
        ctx.fillStyle = tema.nube; ctx.beginPath(); ctx.moveTo(nx + 60, ny); ctx.ellipse(nx, ny, 60, 20, 0, 0, 6.2832); ctx.moveTo(nx + 75, ny - 12); ctx.ellipse(nx + 35, ny - 12, 40, 22, 0, 0, 6.2832); ctx.moveTo(nx + 4, ny - 6); ctx.ellipse(nx - 30, ny - 6, 34, 16, 0, 0, 6.2832); ctx.fill();
      }
      tema.capas.forEach(function (col, k) {   // colinas con profundidad (parallax)
        var fac = 0.15 + k * 0.2, base = ALTO * (0.55 + k * 0.12) - camY * fac * 0.3, amp = 70 - k * 15;
        ctx.fillStyle = col; ctx.beginPath(); ctx.moveTo(0, ALTO);
        for (var x = 0; x <= ANCHO + 20; x += 20) { var w = x + camX * fac; ctx.lineTo(x, base - Math.sin(w * 0.004 + k) * amp - Math.sin(w * 0.011 + k * 3) * amp * 0.35); }
        ctx.lineTo(ANCHO, ALTO); ctx.closePath(); ctx.fill();
      });
    }
    function bloques() {
      var x0 = Math.max(0, Math.floor(camX / T) - 1), x1 = Math.min(cols - 1, Math.ceil((camX + ANCHO) / T) + 1);
      var y0 = Math.max(0, Math.floor(camY / T) - 1), y1 = Math.min(filas - 1, Math.ceil((camY + ALTO) / T) + 1);
      for (var ty = y0; ty <= y1; ty++) for (var tx = x0; tx <= x1; tx++) {
        var t = solidos[ty][tx]; if (!t) continue;
        var px = Math.round(tx * T - camX), py = Math.round(ty * T - camY);
        if (t === '#') { var arriba = tile(tx, ty - 1); var conP = !arriba || arriba === '=' || arriba === '^'; ctx.drawImage((conP ? TEX.tierraP : TEX.tierra)[(tx + ty) % 2], px, py, T, T); }
        else if (t === '?') { var rb = rebote[tx + ',' + ty] || 0; ctx.drawImage(usados[tx + ',' + ty] ? TEX['?u'] : TEX['?'], px, py - Math.sin(rb / 0.18 * Math.PI) * 8, T, T); }
        else if (t === '=') ctx.drawImage(TEX['='], px, py, T, T * 0.4);
        else ctx.drawImage(TEX[t], px, py, T, T);
      }
    }
    function objetos() {
      monedas.forEach(function (m) {
        if (m.tomada) return;
        var px = m.x - camX, py = m.y - camY + Math.sin(tiempo * 3 + m.fase) * 3, w = Math.abs(Math.cos(tiempo * 3 + m.fase)) * T * 0.28 + 2;
        var g = ctx.createLinearGradient(px - w, 0, px + w, 0); g.addColorStop(0, '#f7b500'); g.addColorStop(0.5, '#fff19a'); g.addColorStop(1, '#e09200');
        ctx.fillStyle = g; ctx.beginPath(); ctx.ellipse(px, py, w, T * 0.3, 0, 0, 7); ctx.fill();
        ctx.strokeStyle = 'rgba(150,90,0,.6)'; ctx.lineWidth = 2; ctx.stroke();
      });
      enemigos.forEach(function (e) {
        if (!e.vivo && e.aplastado <= 0) return;
        var px = e.x - camX, py = e.y - camY, sq = e.vivo ? 1 + Math.sin(e.fase) * 0.06 : 0.35;
        var h = e.h * sq, w = e.w * (e.vivo ? 1 - Math.sin(e.fase) * 0.04 : 1.3), cx = px + e.w / 2, base = py + e.h;
        ctx.fillStyle = 'rgba(0,0,0,.18)'; ctx.beginPath(); ctx.ellipse(cx, base, w * 0.55, 4, 0, 0, 7); ctx.fill();
        var g = ctx.createRadialGradient(cx - w * 0.2, base - h * 0.75, 2, cx, base - h * 0.5, w * 0.7); g.addColorStop(0, '#b8ff8a'); g.addColorStop(1, '#3fae3a');
        ctx.fillStyle = g; ctx.beginPath(); ctx.moveTo(cx - w / 2, base); ctx.quadraticCurveTo(cx - w / 2, base - h * 1.05, cx, base - h); ctx.quadraticCurveTo(cx + w / 2, base - h * 1.05, cx + w / 2, base); ctx.closePath(); ctx.fill();
        if (e.vivo) { var d = e.vx > 0 ? 3 : -3; [-0.18, 0.18].forEach(function (o) { ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.ellipse(cx + o * w + d, base - h * 0.6, 4.5, 6, 0, 0, 6.2832); ctx.fill(); ctx.fillStyle = '#1b2b1b'; ctx.beginPath(); ctx.arc(cx + o * w + d * 1.6, base - h * 0.58, 2.4, 0, 6.2832); ctx.fill(); }); }
      });
      if (meta) {
        var mx = meta.x - camX, my = meta.y - camY;
        ctx.fillStyle = '#e9edf5'; ctx.fillRect(mx - 3, my - 4 * T, 6, 4 * T);
        ctx.fillStyle = '#ffd23f'; ctx.beginPath(); ctx.arc(mx, my - 4 * T, 7, 0, 7); ctx.fill();
        var ond = Math.sin(tiempo * 5) * 5;
        ctx.fillStyle = '#ff4d6d'; ctx.beginPath(); ctx.moveTo(mx + 3, my - 4 * T + 6); ctx.quadraticCurveTo(mx + 30, my - 4 * T + 14 + ond, mx + 56, my - 4 * T + 20); ctx.lineTo(mx + 3, my - 4 * T + 42); ctx.closePath(); ctx.fill();
      }
    }
    function personaje() {
      if (J.inv > 0 && fase === 'juego' && Math.floor(J.inv * 12) % 2 === 0) return;
      var cx = J.x + hb.w / 2 - camX, pie = J.y + hb.h - camY;
      if (J.suelo) { ctx.fillStyle = 'rgba(0,0,0,.2)'; ctx.beginPath(); ctx.ellipse(cx, pie, hb.w * 0.7, 4, 0, 0, 7); ctx.fill(); }
      var lista = anim(fase === 'gano' ? 'victoria' : J.estado);
      var fps = (pj.fps && pj.fps[J.estado]) || (J.estado === 'correr' ? 14 : J.estado === 'quieto' ? 7 : 10);
      if (!lista) {   // sin sprites: personaje simple dibujado
        ctx.fillStyle = '#ff5a5f'; ctx.beginPath(); ctx.roundRect ? ctx.roundRect(cx - hb.w / 2, pie - hb.h, hb.w, hb.h, 10) : ctx.rect(cx - hb.w / 2, pie - hb.h, hb.w, hb.h); ctx.fill();
        ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(cx + J.mira * hb.w * 0.2, pie - hb.h * 0.75, 5, 0, 7); ctx.fill();
        return;
      }
      var unaVez = J.estado === 'saltar' || J.estado === 'caer' || J.estado === 'herido';
      var i = Math.floor(J.tAnim * fps); i = unaVez ? Math.min(i, lista.length - 1) : i % lista.length;
      var f = lista[i], im = f.img;
      if (!im.naturalWidth) return;
      var w = im.naturalWidth * escala, h = im.naturalHeight * escala, pieX = (f.pie != null ? f.pie : im.naturalWidth / 2) * escala;
      ctx.save();
      ctx.translate(Math.round(cx), Math.round(pie + 1));
      var natural = pj.mira === 'izquierda' ? -1 : 1;
      if (J.mira * natural < 0) ctx.scale(-1, 1);
      ctx.drawImage(im, -pieX, -h, w, h);
      ctx.restore();
    }
    function hud() {
      ctx.save();
      for (var i = 0; i < Math.max(vidas, 0); i++) { var x = 22 + i * 30, y = 26; ctx.fillStyle = '#ff4d6d'; ctx.beginPath(); ctx.moveTo(x, y + 8); ctx.bezierCurveTo(x - 14, y - 4, x - 6, y - 14, x, y - 5); ctx.bezierCurveTo(x + 6, y - 14, x + 14, y - 4, x, y + 8); ctx.fill(); }
      ctx.font = 'bold 22px system-ui,Segoe UI,Arial'; ctx.textAlign = 'right'; ctx.fillStyle = 'rgba(0,0,0,.35)'; ctx.fillText('● ' + puntos, ANCHO - 18, 36); ctx.fillStyle = '#ffd23f'; ctx.fillText('● ' + puntos, ANCHO - 20, 34);
      ctx.restore();
    }
    function dibujar() {
      ctx.save();
      if (temblor > 0) ctx.translate((Math.random() - 0.5) * 10 * temblor / 0.35, (Math.random() - 0.5) * 10 * temblor / 0.35);
      fondo(); bloques(); objetos(); personaje();
      particulas.forEach(function (p) { ctx.globalAlpha = 1 - p.t / p.v; ctx.fillStyle = p.c; ctx.beginPath(); ctx.arc(p.x - camX, p.y - camY, p.r, 0, 7); ctx.fill(); });
      ctx.globalAlpha = 1;
      ctx.restore();
      hud();
    }

    // ---------------------------------------------------------------- pantallas
    var capa = document.createElement('div'); capa.className = 'snp-capa'; cont.appendChild(capa);
    function pantalla(titulo, texto, boton) {
      capa.innerHTML = '<h1></h1><p></p><button type="button"></button>';
      capa.querySelector('h1').textContent = titulo; capa.querySelector('p').textContent = texto; capa.querySelector('button').textContent = boton;
      capa.querySelector('button').onclick = empezar; capa.style.display = 'flex';
    }
    function empezar() {
      solidos = solidos; vidas = cfg.vidas || 3; puntos = 0; usados = {}; totalMonedas = monedas.length;
      monedas.forEach(function (m) { m.tomada = false; }); enemigos.forEach(function (e, k) { e.vivo = true; });
      enemigos = enemigosIniciales.map(function (e) { return Object.assign({}, e); });
      colocar(); fase = 'juego'; capa.style.display = 'none'; son(523, 0.1, 'square', 784);
    }
    function terminar(gano) {
      if (fase !== 'juego') return;
      fase = gano ? 'gano' : 'perdio';
      if (gano) { son(523, 0.15, 'square'); setTimeout(function () { son(659, 0.15, 'square'); }, 150); setTimeout(function () { son(784, 0.3, 'square'); }, 300); J.tAnim = 0; }
      setTimeout(function () {
        pantalla(gano ? (textos.ganar || '¡Nivel completado!') : (textos.perder || 'Fin del juego'), (gano ? 'Monedas: ' : 'Juntaste ') + puntos + (gano ? '' : ' moneda(s). ¡Intentalo otra vez!'), gano ? 'Jugar de nuevo' : 'Reintentar');
      }, gano ? 1100 : 500);
    }
    var enemigosIniciales = enemigos.map(function (e) { return Object.assign({}, e); });

    // ---------------------------------------------------------------- controles
    var teclas = { izq: false, der: false, salto: false }, pulsoSalto = false;
    var MAPA = { ArrowLeft: 'izq', KeyA: 'izq', ArrowRight: 'der', KeyD: 'der', Space: 'salto', ArrowUp: 'salto', KeyW: 'salto', KeyZ: 'salto' };
    window.addEventListener('keydown', function (e) {
      var a = MAPA[e.code];
      if (a) { if (a === 'salto' && !teclas.salto) pulsoSalto = true; teclas[a] = true; e.preventDefault(); }
      if (e.code === 'Enter' && fase !== 'juego') empezar();
      if (e.code === 'KeyM') mudo = !mudo;
    });
    window.addEventListener('keyup', function (e) { var a = MAPA[e.code]; if (a) teclas[a] = false; });
    var tactil = document.createElement('div'); tactil.className = 'snp-tactil'; tactil.style.left = '10px';
    var tactilD = document.createElement('div'); tactilD.className = 'snp-tactil'; tactilD.style.right = '10px';
    [['izq', '◀', tactil], ['der', '▶', tactil], ['salto', '▲', tactilD]].forEach(function (b) {
      var el = document.createElement('button'); el.type = 'button'; el.textContent = b[1];
      el.addEventListener('touchstart', function (e) { e.preventDefault(); if (b[0] === 'salto') pulsoSalto = true; teclas[b[0]] = true; });
      el.addEventListener('touchend', function (e) { e.preventDefault(); teclas[b[0]] = false; });
      b[2].appendChild(el);
    });
    cont.appendChild(tactil); cont.appendChild(tactilD);

    // ---------------------------------------------------------------- bucle (paso fijo: la fisica no depende de los fps)
    var previo = 0, acum = 0, PASO = 1 / 120;
    function bucle(t) {
      var dt = previo ? Math.min(0.05, (t - previo) / 1000) : 0; previo = t; acum += dt;
      while (acum >= PASO) { actualizar(PASO); acum -= PASO; }
      dibujar();
      requestAnimationFrame(bucle);
    }
    function listo() { calibrar(); colocar(); pantalla(textos.titulo || document.title || 'Plataformas', textos.instrucciones || 'Flechas o A/D para moverte, Espacio para saltar. Junta monedas, salta sobre los enemigos y llega a la bandera.', 'Empezar'); requestAnimationFrame(bucle); }
    var espera = 0;
    (function esperar() { if (cargadas >= porCargar || espera > 80) listo(); else { espera++; setTimeout(esperar, 50); } })();

    var api = { poner: function (tx, ty) { J.x = tx * T + (T - hb.w) / 2; J.y = (ty + 1) * T - hb.h - 1; J.vx = J.vy = 0; J.inv = 0; camX = clamp(J.x - ANCHO / 2, 0, Math.max(0, anchoNivel - ANCHO)); },
                teclas: teclas, saltar: function () { pulsoSalto = true; }, empezar: empezar, estado: function () { return { fase: fase, vidas: vidas, puntos: puntos, enemigosVivos: enemigos.filter(function (e) { return e.vivo; }).length, tileX: Math.floor((J.x + hb.w / 2) / T), tileY: Math.floor((J.y + hb.h - 1) / T), x: J.x, y: J.y, suelo: J.suelo, anim: J.estado, escala: escala, hitbox: hb }; } };
    window.SNP = api;
    return api;
  }
  window.SNPlataformas = { iniciar: iniciar, temas: Object.keys(TEMAS) };
})();
