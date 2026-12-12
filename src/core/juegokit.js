/* SNARTE v1 - kit de arte 2D para juegos en <canvas> de SovNode (codigo local: SovNode lo pega en la pagina).
   Variedad: 6 estilos x paletas generadas por tema x fabricadores con semilla. Nunca lanza errores: ante datos raros dibuja algo simple. */
var ARTE = (function () {
  'use strict';
  var TAU = Math.PI * 2;

  // ---------------- azar con semilla ----------------
  function hash(s) { s = String(s == null ? '' : s); var h = 2166136261 >>> 0; for (var i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return h >>> 0; }
  function mulberry(a) { a = a >>> 0; return function () { a = (a + 0x6D2B79F5) | 0; var t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
  var R = mulberry(hash('sovnode'));
  var SEM = 'sovnode', contador = 0;
  function rg(g, a, b) { return a + (b - a) * g(); }
  function eg(g, arr) { return arr[Math.floor(g() * arr.length) % arr.length]; }
  function azar(a, b) { if (a === undefined) return R(); if (b === undefined) { b = a; a = 0; } return a + (b - a) * R(); }
  function genDe(op, tipo) {   // generador local: misma semilla => mismo dibujo; sin semilla => uno distinto cada vez
    var s = (op && op.semilla != null) ? op.semilla : (contador++);
    return mulberry(hash(SEM + '|' + tipo + '|' + s));
  }
  function clamp(v, a, b) { return v < a ? a : v > b ? b : v; }
  function num(v, d) { v = Number(v); return isFinite(v) ? v : d; }

  // ---------------- color ----------------
  var _cc = null, _colCache = {};
  function rgb2hsl(r, g, b) {
    r /= 255; g /= 255; b /= 255;
    var mx = Math.max(r, g, b), mn = Math.min(r, g, b), h = 0, s = 0, l = (mx + mn) / 2;
    if (mx !== mn) {
      var d = mx - mn; s = l > 0.5 ? d / (2 - mx - mn) : d / (mx + mn);
      h = mx === r ? (g - b) / d + (g < b ? 6 : 0) : mx === g ? (b - r) / d + 2 : (r - g) / d + 4; h *= 60;
    }
    return { h: h, s: s * 100, l: l * 100 };
  }
  function hsl2rgb(h, s, l) {
    h = ((h % 360) + 360) % 360 / 360; s = clamp(s, 0, 100) / 100; l = clamp(l, 0, 100) / 100;
    if (s === 0) return [l * 255, l * 255, l * 255];
    function f(p, q, t) { if (t < 0) t += 1; if (t > 1) t -= 1; if (t < 1 / 6) return p + (q - p) * 6 * t; if (t < 1 / 2) return q; if (t < 2 / 3) return p + (q - p) * (2 / 3 - t) * 6; return p; }
    var q = l < 0.5 ? l * (1 + s) : l + s - l * s, p = 2 * l - q;
    return [f(p, q, h + 1 / 3) * 255, f(p, q, h) * 255, f(p, q, h - 1 / 3) * 255];
  }
  function col(c) {
    if (c && typeof c === 'object' && 'h' in c) return { h: c.h, s: c.s, l: c.l, a: c.a == null ? 1 : c.a };
    if (typeof c === 'string' && P && P[c] && typeof P[c] === 'string') c = P[c];
    if (typeof c !== 'string') c = (P && P.primario) || '#4aa3ff';
    if (_colCache[c]) { var k = _colCache[c]; return { h: k.h, s: k.s, l: k.l, a: k.a }; }
    var s = c.trim(), m, o = null;
    if ((m = s.match(/^hsla?\(\s*([-\d.]+)(?:deg)?[\s,]+([\d.]+)%[\s,]+([\d.]+)%(?:[\s,\/]+([\d.]+)(%?))?\s*\)$/i))) {
      o = { h: +m[1], s: +m[2], l: +m[3], a: m[4] == null ? 1 : (m[5] ? m[4] / 100 : +m[4]) };
    } else {
      var r = 74, g = 163, b = 255, a = 1;
      if ((m = s.match(/^#([0-9a-f]{3,8})$/i))) {
        var x = m[1]; if (x.length === 3 || x.length === 4) x = x.split('').map(function (q) { return q + q; }).join('');
        r = parseInt(x.substr(0, 2), 16); g = parseInt(x.substr(2, 2), 16); b = parseInt(x.substr(4, 2), 16); if (x.length === 8) a = parseInt(x.substr(6, 2), 16) / 255;
      } else if ((m = s.match(/^rgba?\(\s*([\d.]+)[\s,]+([\d.]+)[\s,]+([\d.]+)(?:[\s,\/]+([\d.]+)(%?))?\s*\)$/i))) {
        r = +m[1]; g = +m[2]; b = +m[3]; if (m[4] != null) a = m[5] ? m[4] / 100 : +m[4];
      } else {   // nombre CSS ("red", "gold"...): el navegador lo traduce
        try {
          if (!_cc) _cc = document.createElement('canvas').getContext('2d');
          _cc.fillStyle = '#4aa3ff'; _cc.fillStyle = s; var t = _cc.fillStyle;
          if (t[0] === '#') { r = parseInt(t.substr(1, 2), 16); g = parseInt(t.substr(3, 2), 16); b = parseInt(t.substr(5, 2), 16); }
          else if ((m = t.match(/rgba?\(([\d.]+),\s*([\d.]+),\s*([\d.]+)(?:,\s*([\d.]+))?/))) { r = +m[1]; g = +m[2]; b = +m[3]; if (m[4] != null) a = +m[4]; }
        } catch (e) { }
      }
      var hh = rgb2hsl(r, g, b); o = { h: hh.h, s: hh.s, l: hh.l, a: a };
    }
    _colCache[c] = o; return { h: o.h, s: o.s, l: o.l, a: o.a };
  }
  function css(o) {
    return 'hsla(' + (((o.h % 360) + 360) % 360).toFixed(1) + ',' + clamp(o.s, 0, 100).toFixed(1) + '%,' + clamp(o.l, 0, 100).toFixed(1) + '%,' + clamp(o.a == null ? 1 : o.a, 0, 1).toFixed(3) + ')';
  }
  function aclarar(c, k) { var o = col(c); o.l = o.l + (100 - o.l) * (k == null ? 0.25 : k); return css(o); }
  function oscurecer(c, k) { var o = col(c); o.l = o.l * (1 - (k == null ? 0.25 : k)); return css(o); }
  function alfa(c, a) { var o = col(c); o.a = a; return css(o); }
  function girar(c, dh) { var o = col(c); o.h += dh; return css(o); }
  function saturar(c, k) { var o = col(c); o.s = clamp(o.s * (1 + k), 0, 100); return css(o); }
  function mezclar(c1, c2, t) {
    var a = col(c1), b = col(c2), x = hsl2rgb(a.h, a.s, a.l), y = hsl2rgb(b.h, b.s, b.l); t = clamp(num(t, 0.5), 0, 1);
    var hh = rgb2hsl(x[0] + (y[0] - x[0]) * t, x[1] + (y[1] - x[1]) * t, x[2] + (y[2] - x[2]) * t);
    hh.a = a.a + (b.a - a.a) * t; return css(hh);
  }

  // ---------------- temas, paletas y estilos ----------------
  var ESTILOS = ['plano', 'contorno', 'suave', 'neon', 'papel', 'pixel'];
  var TEMAS = {
    espacio: { h: [215, 290], fondo: 'espacio', estilos: ['neon', 'suave', 'pixel', 'plano', 'contorno'], oscuro: 1, planta: 'alien' },
    bosque: { h: [85, 150], fondo: 'bosque', estilos: ['contorno', 'papel', 'suave', 'pixel', 'plano'] },
    cielo: { h: [192, 215], fondo: 'cielo', estilos: ['contorno', 'plano', 'suave', 'papel', 'pixel'] },
    montanas: { h: [195, 230], fondo: 'montanas', estilos: ['suave', 'plano', 'papel', 'contorno'] },
    oceano: { h: [178, 212], fondo: 'oceano', estilos: ['suave', 'papel', 'contorno', 'plano'] },
    desierto: { h: [18, 42], fondo: 'desierto', estilos: ['papel', 'plano', 'pixel', 'contorno'], planta: 'seca' },
    lava: { h: [0, 22], fondo: 'cueva', estilos: ['neon', 'suave', 'pixel', 'contorno'], oscuro: 1, planta: 'alien' },
    hielo: { h: [182, 210], fondo: 'montanas', estilos: ['suave', 'plano', 'papel'], pastel: 1 },
    ciudad: { h: [225, 320], fondo: 'ciudad', estilos: ['neon', 'plano', 'pixel', 'contorno'], oscuro: 1 },
    cueva: { h: [240, 300], fondo: 'cueva', estilos: ['pixel', 'contorno', 'suave', 'neon'], oscuro: 1, planta: 'alien' },
    dulce: { h: [290, 350], fondo: 'cielo', estilos: ['contorno', 'suave', 'papel'], pastel: 1 },
    retro: { h: [0, 360], fondo: 'abstracto', estilos: ['pixel', 'neon'], oscuro: 1 },
    deporte: { h: [95, 140], fondo: 'cielo', estilos: ['plano', 'contorno', 'suave'] },
    abstracto: { h: [0, 360], fondo: 'abstracto', estilos: ['plano', 'neon', 'suave', 'papel', 'contorno'] }
  };
  var ALIAS = [
    [/espac|nave|galax|alien|asteroid|planet|cohete|estrella|space|star|rocket|invader|invasor|ovni|ufo/, 'espacio'],
    [/volcan|dragon|fuego|lava|infiern|fire|hell|demon/, 'lava'],
    [/nieve|hielo|pingu|invierno|navidad|snow|ice|winter|frozen|artic/, 'hielo'],
    [/mar\b|marin|oceano|submar|pez|peces|acuat|tiburon|pulpo|playa|sea|ocean|fish|shark|underwater|beach/, 'oceano'],
    [/zombi|terror|mazmorra|dungeon|castillo|cueva|mina\b|minero|fantasma|horror|cave|ghost|bruja|witch|vampir|calabaza|halloween/, 'cueva'],
    [/ciudad|cyber|neon|carrera|coche|auto\b|carro|moto|calle|policia|city|race|racing|car\b|street|trafico|synth/, 'ciudad'],
    [/dulce|caramel|candy|pastel|helado|chocolate|unicorn|cute|kawaii|gato|gatito|perrito|mascota/, 'dulce'],
    [/desiert|arena|egipt|oeste|vaquer|piramid|desert|sand|western|cowboy|safari/, 'desierto'],
    [/montan|escala|alpin|mountain|climb|cumbre/, 'montanas'],
    [/selva|jungla|bosque|granja|campo|jardin|planta|zoo|animal|forest|jungle|farm|garden|elfo|hada/, 'bosque'],
    [/futbol|deport|tenis|basket|golf|soccer|sport|pong|hockey/, 'deporte'],
    [/retro|arcade|8.?bit|pixel|pacman|pac-man|gameboy/, 'retro'],
    [/plataforma|mario|aventura|salt|platform|jump|pajaro|flappy|bird|globo|nube|cielo|sky/, 'cielo'],
    [/snake|serpiente|tetris|puzzle|rompecab|2048|memoria|buscamin|tres en raya|tic.?tac|ajedrez|damas|domino|sudoku|bloque|breakout|arkanoid|match|candy crush|cartas|poker|blackjack/, 'abstracto']
  ];
  function temaDe(t) {
    t = String(t || '').toLowerCase();
    if (TEMAS[t]) return t;
    try { t = t.normalize('NFD').replace(/[\u0300-\u036f]/g, ''); } catch (e) { }
    for (var i = 0; i < ALIAS.length; i++) if (ALIAS[i][0].test(t)) return ALIAS[i][1];
    return 'abstracto';
  }
  function distH(a, b) { var d = Math.abs((((a - b) % 360) + 360) % 360); return Math.min(d, 360 - d); }

  var P = null, ESTILO = 'contorno', TEMA = 'abstracto';
  function hacerPaleta(tema, g, base, forzarOsc) {
    var t = TEMAS[tema] || TEMAS.abstracto, osc = !!t.oscuro || !!forzarOsc, pas = !!t.pastel && !forzarOsc;
    var hb = base ? col(base).h : rg(g, t.h[0], t.h[1]);
    var arm = eg(g, ['analoga', 'complementaria', 'triada', 'dividida']);
    var off = { analoga: [rg(g, 35, 60), -rg(g, 35, 60)], complementaria: [180, 180 + rg(g, 25, 45)], triada: [120, 240], dividida: [150, 210] }[arm];
    var h1 = hb + off[0], h2 = hb + off[1];
    if (base) { h1 = hb; h2 = hb + off[0]; }
    var cands = [hb + 90, hb + 180, hb + 270, h1 + 180, h1 + 120], hA = cands[0], best = -1;
    cands.forEach(function (h) { var d = Math.min(distH(h, hb), distH(h, h1), distH(h, h2)); if (d > best) { best = d; hA = h; } });
    var sat = pas ? rg(g, 55, 72) : rg(g, 68, 88), lE = pas ? rg(g, 66, 74) : rg(g, 50, 58);
    var p = {
      tema: tema, armonia: arm,
      fondo1: css({ h: hb, s: osc ? rg(g, 40, 65) : rg(g, 50, 75), l: osc ? rg(g, 5, 10) : rg(g, 55, 68) }),
      fondo2: css({ h: hb + (osc ? rg(g, 25, 60) : -rg(g, 10, 30)), s: osc ? rg(g, 45, 70) : rg(g, 40, 70), l: osc ? rg(g, 16, 26) : rg(g, 82, 92) }),
      primario: css({ h: h1, s: sat, l: lE }),
      secundario: css({ h: h2, s: sat * 0.9, l: lE + (pas ? 4 : 6) }),
      acento: css({ h: hA, s: 92, l: pas ? 68 : 58 }),
      peligro: css({ h: rg(g, 352, 368), s: 85, l: 56 }),
      bien: css({ h: rg(g, 100, 140), s: 70, l: 50 }),
      oro: css({ h: rg(g, 42, 50), s: 95, l: 56 }),
      suelo: css({ h: tema === 'desierto' ? 34 : tema === 'hielo' ? 200 : hb + 25, s: tema === 'hielo' ? 35 : 38, l: osc ? 18 : tema === 'hielo' ? 82 : 40 }),
      planta: css(t.planta === 'alien' ? { h: h2, s: 65, l: 45 } : t.planta === 'seca' ? { h: rg(g, 60, 85), s: 40, l: 40 } : { h: rg(g, 95, 135), s: rg(g, 50, 70), l: rg(g, 36, 46) }),
      roca: css({ h: hb + 10, s: 12, l: osc ? 30 : 50 }),
      oscuro: css({ h: hb, s: 35, l: 10 }),
      claro: css({ h: hb, s: 40, l: 96 }),
      texto: '#ffffff'
    };
    if (tema === 'lava') { p.fondo1 = css({ h: hb - 5, s: 70, l: 7 }); p.fondo2 = css({ h: hb + 12, s: 85, l: 24 }); }
    p.lista = [p.primario, p.secundario, p.acento, girar(p.primario, 25), girar(p.secundario, -25), aclarar(p.acento, 0.2)];
    return p;
  }

  function iniciar(op) {
    op = (typeof op === 'string') ? { tema: op } : (op || {});
    TEMA = temaDe(op.tema || op.juego || '');
    SEM = String(op.semilla != null ? op.semilla : (op.tema || op.juego || 'sovnode'));
    contador = 0; R = mulberry(hash(SEM + '|azar'));
    var g = mulberry(hash(SEM + '|tema'));
    var t = TEMAS[TEMA];
    ESTILO = ESTILOS.indexOf(op.estilo) >= 0 ? op.estilo : eg(g, t.estilos);
    P = hacerPaleta(TEMA, g, op.color || op.base, ESTILO === 'neon');   // el neon solo luce sobre fondo oscuro
    _sprites = {}; _nSprites = 0;
    API.paleta = P; API.estilo = ESTILO; API.tema = TEMA;
    return { tema: TEMA, estilo: ESTILO, paleta: P };
  }
  function asegurar() { if (!P) iniciar({}); }

  // ---------------- lienzos y sprites ----------------
  function lienzo(w, h) { var c = document.createElement('canvas'); c.width = Math.max(1, Math.ceil(w)); c.height = Math.max(1, Math.ceil(h)); return c; }
  var _sprites = {}, _nSprites = 0;
  // Crea un sprite de tam x tam (unidades logicas) dibujado con fn(ctx, S) centrado en (0,0). Margen para brillos/sombras.
  function hacerSprite(w, h, fn) {
    asegurar();
    var pix = ESTILO === 'pixel', q = pix ? 1 / Math.max(2, Math.round(Math.max(w, h) / 20)) : 2;
    var m = Math.ceil(Math.max(w, h) * (ESTILO === 'neon' ? 0.3 : 0.12)) + 2;
    var W = w + 2 * m, H = h + 2 * m, c = lienzo(W * q, H * q), x = c.getContext('2d');
    x.scale(q, q); x.translate(W / 2, H / 2); x.lineJoin = 'round'; x.lineCap = 'round';
    try { fn(x, Math.max(w, h)); } catch (e) { if (!hacerSprite.av) { hacerSprite.av = 1; try { console.warn('[ARTE] error al dibujar un sprite: ' + (e && e.message)); } catch (_) { } } x.fillStyle = P.primario; x.beginPath(); x.arc(0, 0, Math.min(w, h) * 0.4, 0, TAU); x.fill(); }
    if (pix) {   // pixel: bordes duros (sin suavizado) y luego se agranda sin difuminar
      try {
        var d = x.getImageData(0, 0, c.width, c.height), a = d.data;
        for (var i = 3; i < a.length; i += 4) a[i] = a[i] < 110 ? 0 : 255;
        x.putImageData(d, 0, 0);
      } catch (e) { }
      var c2 = lienzo(W * 3, H * 3), x2 = c2.getContext('2d'); x2.imageSmoothingEnabled = false; x2.drawImage(c, 0, 0, c2.width, c2.height); c = c2;
    }
    return { lienzo: c, w: w, h: h, m: m, esSprite: true };
  }
  function cache(clave, crear) {
    var k = ESTILO + '|' + clave;
    if (_sprites[k]) return _sprites[k];
    if (_nSprites > 400) { _sprites = {}; _nSprites = 0; }
    _nSprites++; return (_sprites[k] = crear());
  }
  function dibujar(ctx, spr, x, y, op) {
    if (!ctx || !spr || spr.lienzo === null) return;
    op = op || {};
    var c = spr.lienzo || spr, w = spr.w || c.width, h = spr.h || c.height, m = spr.m || 0;
    var ex = num(op.escalaX, num(op.escala, 1)), ey = num(op.escalaY, num(op.escala, 1));
    if (op.ancho) { ex = op.ancho / w; if (!op.escalaY && !op.alto) ey = ex; }
    if (op.alto) { ey = op.alto / h; if (!op.escalaX && !op.ancho) ex = ey; }
    ctx.save();
    if (op.sombra) sombra(ctx, x, y + h * ey * 0.48, w * ex * 0.75);
    ctx.translate(x, y); if (op.rot) ctx.rotate(op.rot); if (op.voltear) ex = -ex;
    ctx.scale(ex, ey); if (op.alfa != null) ctx.globalAlpha *= clamp(op.alfa, 0, 1);
    if (ESTILO === 'pixel') ctx.imageSmoothingEnabled = false;
    ctx.drawImage(c, -w / 2 - m, -h / 2 - m, w + 2 * m, h + 2 * m);
    ctx.restore();
  }

  // ---------------- pintar con el estilo actual ----------------
  function pintar(ctx, path, color, bb, op) {
    asegurar(); op = op || {};
    var c = col(color), base = css(c), S = Math.max(4, bb ? Math.max(bb.w, bb.h) : 40);
    var x0 = bb ? bb.x : -S / 2, y0 = bb ? bb.y : -S / 2, w = bb ? bb.w : S, h = bb ? bb.h : S;
    var lw = op.borde != null ? op.borde : Math.max(1.5, Math.min(S * 0.07, 5));
    ctx.save();
    if (ESTILO === 'neon') {
      ctx.fillStyle = alfa(oscurecer(base, 0.55), 0.85); ctx.fill(path);
      ctx.shadowColor = base; ctx.shadowBlur = Math.max(6, S * 0.22);
      ctx.strokeStyle = aclarar(base, 0.15); ctx.lineWidth = Math.max(1.5, S * 0.05); ctx.stroke(path);
      ctx.shadowBlur = 0; ctx.strokeStyle = aclarar(base, 0.7); ctx.lineWidth = Math.max(0.8, S * 0.018); ctx.stroke(path);
    } else if (ESTILO === 'papel') {
      ctx.save(); ctx.translate(S * 0.035, S * 0.05); ctx.fillStyle = 'rgba(0,0,0,0.28)'; ctx.fill(path); ctx.restore();
      ctx.fillStyle = base; ctx.fill(path);
      ctx.save(); ctx.clip(path); ctx.fillStyle = grano(); ctx.globalAlpha = 0.18; ctx.fillRect(x0 - 2, y0 - 2, w + 4, h + 4);
      ctx.globalAlpha = 1; ctx.fillStyle = alfa(oscurecer(base, 0.3), 0.35); ctx.fillRect(x0 - 2, y0 + h * 0.72, w + 4, h);
      ctx.restore();
      ctx.strokeStyle = alfa(aclarar(base, 0.45), 0.6); ctx.lineWidth = Math.max(1, S * 0.02); ctx.stroke(path);
    } else if (ESTILO === 'suave') {
      var gr = ctx.createLinearGradient(x0, y0, x0 + w * 0.6, y0 + h);
      gr.addColorStop(0, aclarar(base, 0.28)); gr.addColorStop(0.55, base); gr.addColorStop(1, oscurecer(base, 0.32));
      ctx.fillStyle = gr; ctx.fill(path);
      ctx.save(); ctx.clip(path);
      var rg2 = ctx.createRadialGradient(x0 + w * 0.32, y0 + h * 0.25, 0, x0 + w * 0.32, y0 + h * 0.25, Math.max(w, h) * 0.45);
      rg2.addColorStop(0, 'rgba(255,255,255,0.45)'); rg2.addColorStop(1, 'rgba(255,255,255,0)'); ctx.fillStyle = rg2; ctx.fillRect(x0, y0, w, h);
      ctx.restore();
      ctx.strokeStyle = alfa(oscurecer(base, 0.45), 0.5); ctx.lineWidth = Math.max(1, S * 0.025); ctx.stroke(path);
    } else if (ESTILO === 'pixel') {
      ctx.fillStyle = base; ctx.fill(path);
      ctx.save(); ctx.clip(path);
      ctx.fillStyle = aclarar(base, 0.3); ctx.fillRect(x0, y0, w, h * 0.22);
      ctx.fillStyle = oscurecer(base, 0.3); ctx.fillRect(x0, y0 + h * 0.74, w, h * 0.3);
      ctx.restore();
      ctx.strokeStyle = oscurecer(base, 0.6); ctx.lineWidth = Math.max(1.5, S * 0.06); ctx.stroke(path);
    } else if (ESTILO === 'plano') {
      ctx.fillStyle = base; ctx.fill(path);
      ctx.save(); ctx.clip(path); ctx.fillStyle = alfa(oscurecer(base, 0.25), 0.9);
      ctx.beginPath(); ctx.ellipse(x0 + w * 0.65, y0 + h * 1.05, w * 0.75, h * 0.45, 0, 0, TAU); ctx.fill(); ctx.restore();
    } else {   // contorno (caricatura)
      ctx.fillStyle = base; ctx.fill(path);
      ctx.save(); ctx.clip(path);
      ctx.fillStyle = alfa(oscurecer(base, 0.3), 0.85); ctx.beginPath(); ctx.ellipse(x0 + w * 0.6, y0 + h * 1.02, w * 0.7, h * 0.42, 0, 0, TAU); ctx.fill();
      var sm = Math.min(w, h); ctx.fillStyle = 'rgba(255,255,255,0.55)'; ctx.beginPath(); ctx.ellipse(x0 + sm * 0.32, y0 + sm * 0.24, sm * 0.14, sm * 0.08, -0.6, 0, TAU); ctx.fill();
      ctx.restore();
      ctx.strokeStyle = op.contorno || 'hsla(' + c.h.toFixed(0) + ',40%,12%,1)'; ctx.lineWidth = lw; ctx.stroke(path);
    }
    ctx.restore();
  }
  var _grano = null;
  function grano() {
    if (_grano) return _grano;
    var c = lienzo(64, 64), x = c.getContext('2d'), g = mulberry(7);
    for (var i = 0; i < 900; i++) { x.fillStyle = g() < 0.5 ? 'rgba(0,0,0,0.5)' : 'rgba(255,255,255,0.5)'; x.fillRect(g() * 64, g() * 64, 1, 1); }
    _grano = x.createPattern(c, 'repeat'); return _grano;
  }

  // ---------------- formas (Path2D) ----------------
  function pElipse(x, y, rx, ry) { var p = new Path2D(); p.ellipse(x, y, Math.max(0.5, rx), Math.max(0.5, ry), 0, 0, TAU); return p; }
  function pRect(x, y, w, h, r) {
    var p = new Path2D(); r = clamp(num(r, 0), 0, Math.min(w, h) / 2);
    if (p.roundRect) { p.roundRect(x, y, w, h, r); return p; }
    p.moveTo(x + r, y); p.arcTo(x + w, y, x + w, y + h, r); p.arcTo(x + w, y + h, x, y + h, r); p.arcTo(x, y + h, x, y, r); p.arcTo(x, y, x + w, y, r); p.closePath(); return p;
  }
  function pSuave(pts) {   // curva cerrada suave que pasa cerca de los puntos
    var p = new Path2D(), n = pts.length; if (n < 3) return p;
    var m0 = [(pts[n - 1][0] + pts[0][0]) / 2, (pts[n - 1][1] + pts[0][1]) / 2]; p.moveTo(m0[0], m0[1]);
    for (var i = 0; i < n; i++) { var a = pts[i], b = pts[(i + 1) % n]; p.quadraticCurveTo(a[0], a[1], (a[0] + b[0]) / 2, (a[1] + b[1]) / 2); }
    p.closePath(); return p;
  }
  function pPoli(pts) { var p = new Path2D(); pts.forEach(function (q, i) { if (i) p.lineTo(q[0], q[1]); else p.moveTo(q[0], q[1]); }); p.closePath(); return p; }
  function blobPts(g, cx, cy, r, amp, n, aplastar) {
    var pts = [], fr = [], k;
    for (k = 0; k < 3; k++) fr.push({ f: k + 2, a: amp * rg(g, 0.4, 1) / (k + 1), p: g() * TAU });
    n = n || 18;
    for (var i = 0; i < n; i++) {
      var t = i / n * TAU, rr = r; fr.forEach(function (q) { rr += r * q.a * Math.sin(t * q.f + q.p); });
      var y = cy + Math.sin(t) * rr; if (aplastar && y > cy + r * aplastar) y = cy + r * aplastar;
      pts.push([cx + Math.cos(t) * rr, y]);
    }
    return pts;
  }
  function estrellaPts(cx, cy, r1, r2, n, rot) { var p = []; for (var i = 0; i < n * 2; i++) { var r = i % 2 ? r2 : r1, t = (rot || -Math.PI / 2) + i * Math.PI / n; p.push([cx + Math.cos(t) * r, cy + Math.sin(t) * r]); } return p; }
  function pCorazon(cx, cy, s) {
    var p = new Path2D(); p.moveTo(cx, cy + s * 0.42);
    p.bezierCurveTo(cx - s * 0.62, cy, cx - s * 0.5, cy - s * 0.48, cx, cy - s * 0.18);
    p.bezierCurveTo(cx + s * 0.5, cy - s * 0.48, cx + s * 0.62, cy, cx, cy + s * 0.42); p.closePath(); return p;
  }

  // ---------------- HERRAMIENTA: sprites propios ----------------
  // El juego dibuja SU propio personaje/objeto con fn(ctx, w, h), centrado en (0,0), usando ARTE.pintar, ARTE.trazo y ARTE.forma.
  // El kit lo guarda en un lienzo con el estilo actual (pixel: bordes duros, neon: brillo) UNA vez. Con 'clave' se reutiliza.
  function sprite(w, h, fn, clave) {
    asegurar();
    if (typeof w === 'function') { clave = h; fn = w; w = 48; h = 48; }
    else if (typeof h === 'function') { clave = fn; fn = h; h = w; }
    w = clamp(num(w, 48), 2, 1024); h = clamp(num(h, w), 2, 1024);
    if (typeof fn !== 'function') return null;
    var hacer = function () { return hacerSprite(w, h, function (x) { fn(x, w, h); }); };
    return clave != null ? cache('usr|' + clave + '|' + w + '|' + h, hacer) : hacer();
  }
  // Linea gruesa (abierta) con el estilo actual: patas, antenas, cuerdas, rayos, caminos. puntos = [[x,y],...] o un Path2D.
  function trazo(ctx, puntos, color, grosor) {
    asegurar(); if (!ctx) return;
    var p = (typeof Path2D !== 'undefined' && puntos instanceof Path2D) ? puntos : (function () { var q = new Path2D(); (puntos || []).forEach(function (pt, i) { if (i) q.lineTo(pt[0], pt[1]); else q.moveTo(pt[0], pt[1]); }); return q; })();
    var c = css(col(color)), gw = Math.max(0.5, num(grosor, 4));
    ctx.save(); ctx.lineCap = 'round'; ctx.lineJoin = 'round';
    if (ESTILO === 'neon') {
      ctx.shadowColor = c; ctx.shadowBlur = gw * 2.5; ctx.strokeStyle = c; ctx.lineWidth = gw; ctx.stroke(p);
      ctx.shadowBlur = 0; ctx.strokeStyle = aclarar(c, 0.7); ctx.lineWidth = Math.max(1, gw * 0.35); ctx.stroke(p);
    } else {
      if (ESTILO === 'contorno' || ESTILO === 'pixel') { ctx.strokeStyle = 'hsla(' + col(c).h.toFixed(0) + ',40%,12%,1)'; ctx.lineWidth = gw + Math.max(2, gw * 0.5); ctx.stroke(p); }
      if (ESTILO === 'papel') { ctx.save(); ctx.translate(gw * 0.3, gw * 0.45); ctx.strokeStyle = 'rgba(0,0,0,0.28)'; ctx.lineWidth = gw; ctx.stroke(p); ctx.restore(); }
      ctx.strokeStyle = c; ctx.lineWidth = gw; ctx.stroke(p);
      if (ESTILO === 'suave') { ctx.translate(-gw * 0.15, -gw * 0.15); ctx.strokeStyle = 'rgba(255,255,255,0.35)'; ctx.lineWidth = Math.max(1, gw * 0.3); ctx.stroke(p); }
    }
    ctx.restore();
  }
  function pBlob(x, y, r, irregular, semilla) { return pSuave(blobPts(mulberry(hash(SEM + '|blob|' + (semilla == null ? 0 : semilla))), x, y, num(r, 20), clamp(num(irregular, 0.1), 0, 0.5), 20)); }

  // ---------------- HERRAMIENTA: patrones (para rellenar suelos, paredes, bloques, cuerpos) ----------------
  var PATRONES = ['grano', 'ruido', 'rayas', 'puntos', 'cuadros', 'ladrillos', 'ondas', 'escamas'];
  function patron(tipo, color, tam) {
    asegurar(); tipo = PATRONES.indexOf(tipo) >= 0 ? tipo : 'grano';
    var S = clamp(Math.round(num(tam, 24)), 4, 256), c0 = css(col(color));
    return cache('pat|' + tipo + '|' + c0 + '|' + S, function () {
      var c = lienzo(S, S), x = c.getContext('2d'), g = mulberry(hash(tipo + c0)), osc = oscurecer(c0, 0.3), cl = aclarar(c0, 0.25);
      x.fillStyle = c0; x.fillRect(0, 0, S, S);
      if (tipo === 'grano' || tipo === 'ruido') { var n = S * S * (tipo === 'grano' ? 0.25 : 0.6); for (var i = 0; i < n; i++) { x.fillStyle = alfa(g() < 0.5 ? cl : osc, tipo === 'grano' ? 0.35 : 0.55); x.fillRect(Math.floor(g() * S), Math.floor(g() * S), 1, 1); } }
      else if (tipo === 'rayas') { x.fillStyle = osc; for (var r = 0; r < S; r += S / 4) x.fillRect(0, r, S, S / 8); }
      else if (tipo === 'puntos') { x.fillStyle = osc; [[0.25, 0.25], [0.75, 0.75]].forEach(function (p) { x.beginPath(); x.arc(p[0] * S, p[1] * S, S * 0.1, 0, TAU); x.fill(); }); }
      else if (tipo === 'cuadros') { x.fillStyle = osc; x.fillRect(0, 0, S / 2, S / 2); x.fillRect(S / 2, S / 2, S / 2, S / 2); }
      else if (tipo === 'ladrillos') { x.fillStyle = osc; var lw = Math.max(1, S / 16); x.fillRect(0, 0, S, lw); x.fillRect(0, S / 2, S, lw); x.fillRect(S / 2, 0, lw, S / 2); x.fillRect(0, S / 2, lw, S / 2); }
      else if (tipo === 'ondas') { x.strokeStyle = osc; x.lineWidth = Math.max(1, S / 12); for (var k = 0; k < 2; k++) { x.beginPath(); for (var xx = 0; xx <= S; xx += 2) x.lineTo(xx, S * (0.25 + k * 0.5) + Math.sin(xx / S * TAU) * S * 0.1); x.stroke(); } }
      else { x.strokeStyle = osc; x.lineWidth = Math.max(1, S / 14); for (var e = 0; e < 3; e++) for (var f = -1; f < 3; f++) { x.beginPath(); x.arc((f + (e % 2) * 0.5) * S / 2 + S / 4, e * S / 2, S / 4, 0, Math.PI); x.stroke(); } }
      return c;
    });
  }
  // Rellena un Path2D con un patron (dentro del dibujo de un sprite o directo en pantalla)
  function rellenar(ctx, path, tipo, color, tam, fuerza) {
    asegurar(); if (!ctx || !path) return;
    ctx.save(); ctx.clip(path); ctx.globalAlpha *= clamp(num(fuerza, 0.6), 0, 1);
    ctx.fillStyle = ctx.createPattern(patron(tipo, color || P.primario, tam), 'repeat'); ctx.fillRect(-8192, -8192, 16384, 16384); ctx.restore();
  }
  // Bloque/ficha con el estilo actual (tetris, snake, 2048, ladrillos, casillas, plataformas). Cacheado: barato por cuadro.
  function rect(ctx, x0, y0, w, h, color, op) {
    asegurar(); if (!ctx || !(w > 0) || !(h > 0)) return;
    op = (op != null && typeof op === 'object') ? op : { radio: op };
    var W = Math.round(w), H = Math.round(h), cc = css(col(color)), r = op.radio == null ? Math.min(W, H) * (ESTILO === 'pixel' ? 0 : 0.18) : num(op.radio, 0);
    var pt = PATRONES.indexOf(op.patron) >= 0 ? op.patron : '';
    var spr = cache('rect|' + W + '|' + H + '|' + cc + '|' + r + '|' + pt, function () {
      return hacerSprite(W, H, function (x) {
        var pr = pRect(-W / 2, -H / 2, W, H, r);
        if (pt) { pintar(x, pr, cc, { x: -W / 2, y: -H / 2, w: W, h: H }); rellenar(x, pr, pt, cc, op.tamPatron || Math.min(32, Math.max(8, H)), 0.55); }
        else pintar(x, pr, cc, { x: -W / 2, y: -H / 2, w: W, h: H });
      });
    });
    dibujar(ctx, spr, x0 + w / 2, y0 + h / 2, { escalaX: w / W, escalaY: h / H });
  }
  function circulo(ctx, x0, y0, r, color) {
    asegurar(); if (!ctx || !(r > 0)) return;
    var R2 = Math.max(2, Math.round(r)), cc = css(col(color));
    var spr = cache('circ|' + R2 + '|' + cc, function () { return hacerSprite(R2 * 2, R2 * 2, function (x) { pintar(x, pElipse(0, 0, R2, R2), cc, { x: -R2, y: -R2, w: 2 * R2, h: 2 * R2 }); }); });
    dibujar(ctx, spr, x0, y0, { escala: r / R2 });
  }

  // ---------------- HERRAMIENTAS de fondo: degradado, crestas, salpicado, capas y parallax ----------------
  function crestaFn(g, oct) {   // funcion periodica en [0,1): sirve para relieves que se repiten sin costura
    var cs = [], fs = [1, 2, 3, 5, 7, 11, 13];
    for (var k = 0; k < oct; k++) cs.push({ f: fs[k], a: 1 / Math.pow(k + 1, 1.25), p: g() * TAU });
    var tot = cs.reduce(function (s, c) { return s + c.a; }, 0);
    return function (u) { var s = 0; for (var i = 0; i < cs.length; i++) s += cs[i].a * Math.sin(u * TAU * cs[i].f + cs[i].p); return s / tot; };
  }
  // ruido(semilla, detalle) -> f(u) con u en [0,1) que devuelve -1..1 y se repite sin costura (terreno, olas, alturas)
  function ruido(semilla, detalle) { var f = crestaFn(mulberry(hash(SEM + '|ruido|' + semilla)), clamp(Math.round(num(detalle, 5)), 1, 7)); return function (u) { return f(((num(u, 0) % 1) + 1) % 1); }; }
  function degradado(ctx, x, y, w, h, c1, c2, horizontal) {
    asegurar(); if (!ctx) return;
    var g = horizontal ? ctx.createLinearGradient(x, y, x + w, y) : ctx.createLinearGradient(x, y, x, y + h);
    g.addColorStop(0, css(col(c1 || P.fondo1))); g.addColorStop(1, css(col(c2 || P.fondo2)));
    ctx.save(); ctx.fillStyle = g; ctx.fillRect(x, y, w, h); ctx.restore();
  }
  // capa(ancho, alto, fn): lienzo propio donde el juego dibuja algo una vez (ciudad, nubes, arboles lejanos...)
  function capa(ancho, alto, fn) {
    asegurar(); var c = lienzo(clamp(num(ancho, 800), 1, 8192), clamp(num(alto, 600), 1, 8192));
    if (typeof fn === 'function') { try { fn(c.getContext('2d'), c.width, c.height); } catch (e) { try { console.warn('[ARTE] capa: ' + (e && e.message)); } catch (_) { } } }
    return c;
  }
  // cresta({ancho, alto, base:0-1, amplitud:0-1, color, forma:'suave'|'picos'|'escalones', detalle, semilla}) -> lienzo con un relieve que se repite
  function cresta(op) {
    op = op || {}; asegurar();
    var W = clamp(num(op.ancho, 1200), 16, 8192), H = clamp(num(op.alto, 600), 16, 8192), g = genDe(op, 'cresta'), f = crestaFn(g, clamp(Math.round(num(op.detalle, 5)), 1, 7));
    var base = H * clamp(num(op.base, 0.7), 0, 1), amp = H * clamp(num(op.amplitud, 0.15), 0, 1), color = css(col(op.color || P.fondo2)), forma = op.forma || 'suave';
    var c = lienzo(W, H), x = c.getContext('2d'), gr = x.createLinearGradient(0, base - amp, 0, H);
    gr.addColorStop(0, color); gr.addColorStop(1, oscurecer(color, num(op.sombra, 0.25)));
    x.fillStyle = gr; x.beginPath(); x.moveTo(0, H);
    var paso = forma === 'escalones' ? Math.max(6, W / clamp(num(op.bloques, 40), 4, 400)) : 4;
    for (var i = 0; i <= W; i += paso) { var v = f(i / W); if (forma === 'picos') v = 1 - Math.abs(v) * 2; var y = base - v * amp; x.lineTo(i, y); if (forma === 'escalones') x.lineTo(i + paso, y); }
    x.lineTo(W, H); x.closePath(); x.fill();
    if (op.borde) { x.strokeStyle = css(col(op.borde)); x.lineWidth = num(op.grosorBorde, 2); x.stroke(); }
    return c;
  }
  // salpicar({ancho, alto, n, tam, color, forma:'circulo'|'cuadro'|'destello', desde:0-1, hasta:0-1, semilla}) -> lienzo (estrellas, nieve, polvo, burbujas fijas)
  function salpicar(op) {
    op = op || {}; asegurar();
    var W = clamp(num(op.ancho, 1200), 16, 8192), H = clamp(num(op.alto, 600), 16, 8192), g = genDe(op, 'salpicar'), n = clamp(Math.round(num(op.n, 150)), 1, 5000);
    var t = num(op.tam, 1.5), c0 = op.color ? css(col(op.color)) : '#ffffff', forma = op.forma || 'circulo', c = lienzo(W, H), x = c.getContext('2d');
    for (var i = 0; i < n; i++) {
      var s = t * rg(g, 0.4, 1.2), px = g() * W, py = rg(g, clamp(num(op.desde, 0), 0, 1), clamp(num(op.hasta, 1), 0, 1)) * H;
      x.globalAlpha = rg(g, 0.3, 1); x.fillStyle = c0;
      if (forma === 'cuadro') x.fillRect(px, py, s * 2, s * 2);
      else if (forma === 'destello') { x.fillRect(px - s * 2, py, s * 4, Math.max(1, s * 0.5)); x.fillRect(px, py - s * 2, Math.max(1, s * 0.5), s * 4); }
      else { x.beginPath(); x.arc(px, py, s, 0, TAU); x.fill(); }
    }
    return c;
  }
  // parallax([{lienzo, factor, deriva?, y?, alfa?}, ...]) -> {dibujar(ctx, camX, t)}: dibuja cada capa repetida en horizontal
  function parallax(capas) {
    capas = (capas || []).filter(function (L) { return L && (L.lienzo || L.width); }).map(function (L) { return L.lienzo ? L : { lienzo: L, factor: 0.5 }; });
    return {
      capas: capas,
      dibujar: function (ctx, camX, t) {
        if (!ctx) return; camX = num(camX, 0); t = num(t, (typeof performance !== 'undefined' ? performance.now() : Date.now()) / 1000);
        var vw = ctx.canvas ? ctx.canvas.width : 4096;
        for (var i = 0; i < capas.length; i++) {
          var L = capas[i], c = L.lienzo, W = Math.max(1, c.width), o = ((camX * num(L.factor, 0.5) + t * num(L.deriva, 0)) % W + W) % W;
          ctx.save(); if (L.alfa != null) ctx.globalAlpha *= clamp(num(L.alfa, 1), 0, 1);
          for (var xx = -o; xx < vw; xx += W) ctx.drawImage(c, xx, num(L.y, 0));
          ctx.restore();
        }
      }
    };
  }
  // ---------------- EFECTOS ----------------
  var parts = [], sac = { f: 0, t: 0, dur: 0 }, ultimo = 0;
  function emitir(x, y, op) {
    asegurar(); op = op || {};
    var n = clamp(num(op.n, 12), 1, 200), c = op.color ? css(col(op.color)) : null;
    for (var i = 0; i < n && parts.length < 800; i++) {
      var a = op.angulo != null ? op.angulo + (R() - 0.5) * num(op.abanico, 0.6) : R() * TAU, v = num(op.vel, 160) * (0.35 + R() * 0.75);
      parts.push({ x: x, y: y, vx: Math.cos(a) * v, vy: Math.sin(a) * v, vida: num(op.vida, 0.7) * (0.6 + R() * 0.6), max: 0, g: num(op.gravedad, 260), s: num(op.tam, 4) * (0.6 + R() * 0.8),
        c: c || eg(R, [P.acento, P.oro, P.claro, P.primario]), forma: op.forma || (ESTILO === 'pixel' ? 'cuadro' : 'circulo'), roce: num(op.roce, 0.9) });
      parts[parts.length - 1].max = parts[parts.length - 1].vida;
    }
  }
  function textoFlotante(x, y, txt, color) { parts.push({ x: x, y: y, vx: 0, vy: -55, vida: 0.9, max: 0.9, g: 0, s: 20, c: color || P.oro, forma: 'texto', txt: String(txt), roce: 1 }); }
  function sacudir(fuerza, dur) { sac.f = Math.max(sac.f, num(fuerza, 8)); sac.dur = Math.max(sac.dur, num(dur, 0.3)); sac.t = sac.dur; }
  function normDt(dt) {
    if (dt == null) { var ahora = (typeof performance !== 'undefined' ? performance.now() : Date.now()); dt = ultimo ? (ahora - ultimo) / 1000 : 1 / 60; ultimo = ahora; }
    dt = Number(dt); if (!isFinite(dt) || dt <= 0) dt = 1 / 60; if (dt > 1) dt /= 1000; return Math.min(dt, 0.1);
  }
  function camara(ctx, dt) {   // aplica el temblor: llamala justo despues de ctx.save() y antes de dibujar el mundo
    dt = normDt(dt); if (sac.t > 0 && ctx) { sac.t -= dt; var k = sac.f * (sac.t / sac.dur); ctx.translate((R() - 0.5) * 2 * k, (R() - 0.5) * 2 * k); }
  }
  function efectos(ctx, dt) {
    dt = normDt(dt);
    for (var i = parts.length - 1; i >= 0; i--) {
      var p = parts[i]; p.vida -= dt; if (p.vida <= 0) { parts.splice(i, 1); continue; }
      p.vy += p.g * dt; p.vx *= Math.pow(p.roce, dt * 60); p.vy *= Math.pow(p.roce, dt * 60); p.x += p.vx * dt; p.y += p.vy * dt;
    }
    if (!ctx) return;
    ctx.save();
    for (var j = 0; j < parts.length; j++) {
      var q = parts[j], k = clamp(q.vida / q.max, 0, 1); ctx.globalAlpha = q.forma === 'texto' ? Math.min(1, k * 2) : k;
      if (q.forma === 'texto') { texto(ctx, q.txt, q.x, q.y, { tam: q.s, color: q.c }); continue; }
      if (q.forma === 'onda') { ctx.strokeStyle = q.c; ctx.lineWidth = 3 * k; ctx.beginPath(); ctx.arc(q.x, q.y, q.s * (1 - k) * 2 + 2, 0, TAU); ctx.stroke(); continue; }
      if (ESTILO === 'neon' || q.forma === 'estrella') ctx.globalCompositeOperation = 'lighter'; else ctx.globalCompositeOperation = 'source-over';
      ctx.fillStyle = q.c; ctx.strokeStyle = q.c; var s = q.forma === 'humo' ? q.s * (1.6 - k) : q.s * (0.4 + 0.6 * k);
      if (q.forma === 'cuadro') ctx.fillRect(q.x - s / 2, q.y - s / 2, s, s);
      else if (q.forma === 'linea') { ctx.lineWidth = Math.max(1, s * 0.5); ctx.beginPath(); ctx.moveTo(q.x, q.y); ctx.lineTo(q.x - q.vx * 0.04, q.y - q.vy * 0.04); ctx.stroke(); }
      else if (q.forma === 'estrella') { ctx.beginPath(); estrellaPts(q.x, q.y, s, s * 0.4, 4).forEach(function (pt, ii) { if (ii) ctx.lineTo(pt[0], pt[1]); else ctx.moveTo(pt[0], pt[1]); }); ctx.closePath(); ctx.fill(); }
      else { ctx.beginPath(); ctx.arc(q.x, q.y, Math.max(0.5, s), 0, TAU); ctx.fill(); }
    }
    ctx.restore();
  }
  function sombra(ctx, x, y, ancho, fuerza) {
    if (!ctx) return; ancho = num(ancho, 30); ctx.save(); ctx.fillStyle = 'rgba(0,0,0,' + num(fuerza, 0.25) + ')'; ctx.beginPath(); ctx.ellipse(x, y, ancho / 2, ancho / 7, 0, 0, TAU); ctx.fill(); ctx.restore();
  }
  function brillo(ctx, x, y, radio, color, fuerza) {
    asegurar(); if (!ctx) return; radio = num(radio, 40);
    ctx.save(); ctx.globalCompositeOperation = 'lighter'; var gr = ctx.createRadialGradient(x, y, 0, x, y, radio);
    gr.addColorStop(0, alfa(color || P.acento, num(fuerza, 0.55))); gr.addColorStop(1, alfa(color || P.acento, 0)); ctx.fillStyle = gr; ctx.fillRect(x - radio, y - radio, radio * 2, radio * 2); ctx.restore();
  }
  function vineta(ctx, w, h, fuerza) {
    if (!ctx) return; w = num(w, ctx.canvas.width); h = num(h, ctx.canvas.height);
    ctx.save(); var gr = ctx.createRadialGradient(w / 2, h / 2, Math.min(w, h) * 0.35, w / 2, h / 2, Math.max(w, h) * 0.75);
    gr.addColorStop(0, 'rgba(0,0,0,0)'); gr.addColorStop(1, 'rgba(0,0,0,' + num(fuerza, 0.45) + ')'); ctx.fillStyle = gr; ctx.fillRect(0, 0, w, h); ctx.restore();
  }

  // ---------------- HUD: texto, paneles, barras ----------------
  function fuente(tam) {
    var f = ESTILO === 'pixel' ? '"Courier New", ui-monospace, monospace' : ESTILO === 'papel' ? '"Trebuchet MS", "Segoe UI", system-ui, sans-serif' : 'system-ui, "Segoe UI", Roboto, Arial, sans-serif';
    return (ESTILO === 'pixel' ? 'bold ' : '800 ') + Math.round(tam) + 'px ' + f;
  }
  function texto(ctx, txt, x, y, op) {
    asegurar(); if (!ctx) return; op = op || {};
    var tam = num(op.tam, 24), c = op.color ? css(col(op.color)) : '#ffffff';
    ctx.save(); ctx.font = op.fuente || fuente(tam); ctx.textAlign = op.alinear || 'center'; ctx.textBaseline = op.base || 'middle';
    txt = String(txt == null ? '' : txt);
    if (ESTILO === 'neon') { ctx.shadowColor = c === '#ffffff' ? P.acento : c; ctx.shadowBlur = tam * 0.6; }
    else { ctx.lineJoin = 'round'; ctx.strokeStyle = op.borde || 'rgba(15,10,30,0.85)'; ctx.lineWidth = Math.max(2, tam * 0.16); ctx.strokeText(txt, x, y); if (ESTILO !== 'plano') { ctx.fillStyle = 'rgba(0,0,0,0.35)'; ctx.fillText(txt, x + tam * 0.05, y + tam * 0.08); } }
    ctx.fillStyle = c; ctx.fillText(txt, x, y); ctx.restore();
  }
  function panel(ctx, x, y, w, h, op) {
    asegurar(); if (!ctx || !(w > 0) || !(h > 0)) return; op = op || {};
    var c = op.color ? css(col(op.color)) : P.oscuro, r = num(op.radio, ESTILO === 'pixel' ? 0 : 12);
    ctx.save(); var p = pRect(x, y, w, h, r);
    if (ESTILO === 'neon') { ctx.fillStyle = alfa(c, 0.72); ctx.fill(p); ctx.shadowColor = P.acento; ctx.shadowBlur = 14; ctx.strokeStyle = P.acento; ctx.lineWidth = 2; ctx.stroke(p); }
    else if (ESTILO === 'papel') { ctx.fillStyle = 'rgba(0,0,0,0.25)'; ctx.fill(pRect(x + 4, y + 5, w, h, r)); ctx.fillStyle = alfa(aclarar(c, 0.85), 0.95); ctx.fill(p); ctx.strokeStyle = alfa(c, 0.4); ctx.lineWidth = 1.5; ctx.stroke(p); }
    else { ctx.fillStyle = alfa(c, 0.65); ctx.fill(p); ctx.strokeStyle = ESTILO === 'contorno' || ESTILO === 'pixel' ? 'rgba(10,8,20,0.9)' : 'rgba(255,255,255,0.25)'; ctx.lineWidth = ESTILO === 'pixel' ? 3 : 2; ctx.stroke(p); }
    ctx.restore();
  }
  function barra(ctx, x, y, w, h, valor, color) {
    asegurar(); if (!ctx || !(w > 0) || !(h > 0)) return; valor = clamp(num(valor, 1), 0, 1); var c = color ? css(col(color)) : (valor > 0.5 ? P.bien : valor > 0.25 ? P.oro : P.peligro);
    var r = ESTILO === 'pixel' ? 0 : h / 2;
    ctx.save(); ctx.fillStyle = 'rgba(0,0,0,0.45)'; ctx.fill(pRect(x, y, w, h, r));
    if (valor > 0) { var p = pRect(x + 2, y + 2, Math.max(0, (w - 4) * valor), h - 4, Math.max(0, r - 2)); var gr = ctx.createLinearGradient(0, y, 0, y + h); gr.addColorStop(0, aclarar(c, 0.3)); gr.addColorStop(1, oscurecer(c, 0.15)); ctx.fillStyle = gr; if (ESTILO === 'neon') { ctx.shadowColor = c; ctx.shadowBlur = 10; } ctx.fill(p); }
    ctx.strokeStyle = ESTILO === 'neon' ? alfa(P.acento, 0.8) : 'rgba(255,255,255,0.35)'; ctx.lineWidth = 1.5; ctx.stroke(pRect(x, y, w, h, r)); ctx.restore();
  }

  // ---------------- animacion ----------------
  function oscila(t, vel, amp) { return Math.sin(num(t, 0) * num(vel, 3)) * num(amp, 1); }
  function rebote(t, vel) { return Math.abs(Math.sin(num(t, 0) * num(vel, 4))); }
  function aplastar(v, k) { v = clamp(num(v, 0) * num(k, 0.002), -0.35, 0.35); return { escalaX: 1 - v, escalaY: 1 + v }; }

  function ayuda() {
    return 'HERRAMIENTAS (nada prefabricado): iniciar({tema, estilo?, color?, semilla?}) | paleta | estilos: ' + ESTILOS.join(', ') +
      ' | pintar(ctx, forma, color) + forma.elipse/rect/poligono/curva/blob/estrella/corazon | trazo(ctx, puntos, color, grosor) | sprite(w, h, fn(ctx,w,h), clave?) + dibujar(ctx, sprite, x, y, {escala, rot, voltear, alfa, sombra})' +
      ' | rect(ctx,x,y,w,h,color,{radio,patron}) | circulo | patron(tipo,color,tam) + rellenar(ctx, forma, tipo, color) tipos: ' + PATRONES.join('/') +
      ' | fondo: degradado, ruido(semilla), cresta({forma:suave/picos/escalones}), salpicar, capa(w,h,fn), parallax([{lienzo,factor,deriva}]).dibujar(ctx,camX)' +
      ' | emitir(x,y,{n,color,vel,vida,tam,gravedad,forma,angulo,abanico}) + textoFlotante + efectos(ctx,dt) | sacudir + camara(ctx,dt) | texto/panel/barra | brillo/sombra/vineta | oscila/rebote/aplastar | aclarar/oscurecer/alfa/mezclar/girar';
  }

  // ---------------- API publica (todo envuelto: un error del kit nunca rompe el juego) ----------------
  function seguro(fn, nombre) {
    return function () {
      try { return fn.apply(null, arguments); }
      catch (e) { if (typeof console !== 'undefined' && !seguro.av[nombre]) { seguro.av[nombre] = 1; console.warn('[ARTE] ' + nombre + ': ' + (e && e.message)); } return null; }
    };
  }
  seguro.av = {};
  var API = { version: 'SNARTE v1', azar: azar, aclarar: aclarar, oscurecer: oscurecer, alfa: alfa, mezclar: mezclar, girar: girar, saturar: saturar, ayuda: ayuda, estilos: ESTILOS.slice(), temas: Object.keys(TEMAS) };
  var F = { iniciar: iniciar, sprite: sprite, dibujar: dibujar, pintar: pintar, trazo: trazo, rect: rect, circulo: circulo, patron: patron, rellenar: rellenar,
    degradado: degradado, ruido: ruido, cresta: cresta, salpicar: salpicar, capa: capa, parallax: parallax,
    emitir: emitir, textoFlotante: textoFlotante, sacudir: sacudir, camara: camara, efectos: efectos,
    sombra: sombra, brillo: brillo, vineta: vineta, texto: texto, panel: panel, barra: barra, oscila: oscila, rebote: rebote, aplastar: aplastar };
  Object.keys(F).forEach(function (k) { API[k] = seguro(F[k], k); });
  var VACIO = { lienzo: null, w: 1, h: 1, m: 0 };
  var fS = API.sprite; API.sprite = function () { return fS.apply(null, arguments) || VACIO; };
  var fP = API.parallax; API.parallax = function (c) { return fP(c) || { dibujar: function () { } }; };
  ['cresta', 'salpicar', 'capa'].forEach(function (k) { var f = API[k]; API[k] = function (o, a, b) { return f(o, a, b) || lienzo(1, 1); }; });
  API.iniciar({});   // valores por defecto: el kit funciona aunque el juego nunca llame a iniciar
  API.forma = { elipse: pElipse, circulo: function (x, y, r) { return pElipse(x, y, r, r); }, rect: pRect, poligono: pPoli, curva: pSuave, suave: pSuave, blob: pBlob,
    estrella: function (x, y, r1, r2, n) { return pPoli(estrellaPts(x, y, r1, r2, n || 5)); }, corazon: pCorazon };
  return API;
})();
if (typeof window !== 'undefined') window.ARTE = ARTE;
