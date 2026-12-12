// EFX v0.1 - efectos listos y probados. El modelo NO escribe shaders: solo marca elementos con atributos.
//   <h1 data-efx="texto3d" data-estilo="cromo" data-escala="1">Hola</h1>
// Estilos: cromo | oro | tornasol | vidrio.   Si no hay WebGL o el usuario pide menos movimiento, queda el texto normal.
import * as THREE from 'three';
import { FontLoader } from 'three/addons/loaders/FontLoader.js';
import { TextGeometry } from 'three/addons/geometries/TextGeometry.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

const FUENTE = window.EFX_FUENTE || 'https://cdn.jsdelivr.net/npm/three@0.160.0/examples/fonts/droid/droid_sans_bold.typeface.json';

// El color 'paleta' sale de la propia pagina: data-color > --efx-acento > --accent > color del texto. Asi nunca choca con el diseño.
function colorDePagina(el) {
  const raiz = getComputedStyle(document.documentElement);
  const cand = [el.dataset.color, raiz.getPropertyValue('--efx-acento'), raiz.getPropertyValue('--accent'), getComputedStyle(el).color];
  for (const c of cand) {
    if (!c || !String(c).trim()) continue;
    try { const col = new THREE.Color().setStyle(String(c).trim()); return { col, css: String(c).trim() }; } catch (e) { /* siguiente */ }
  }
  return { col: new THREE.Color(0xdddddd), css: '#dddddd' };
}

const ESTILOS = {
  paleta:   { tinte: null, color: null, metalness: 0.55, roughness: 0.2, extra: {} },
  cromo:    { tinte: 0x7f96c0, color: 0xf2f5fa, metalness: 1.0, roughness: 0.06, extra: {} },
  oro:      { tinte: 0xc8903a, color: 0xffe08a, metalness: 1.0, roughness: 0.12, extra: {} },
  tornasol: { tinte: 0xb8a8e8, color: 0xffffff, metalness: 0.35, roughness: 0.1, extra: { iridescence: 1, iridescenceIOR: 1.8, iridescenceThicknessRange: [120, 700], sheen: 1, sheenColor: new THREE.Color(0xff88dd) } },
  vidrio:   { tinte: 0x9fb8d8, color: 0xffffff, metalness: 0.0, roughness: 0.05, extra: { transmission: 1, thickness: 1.2, ior: 1.45 } },
};

function webglDisponible() {
  try { const c = document.createElement('canvas'); return !!(c.getContext('webgl2') || c.getContext('webgl')); } catch (e) { return false; }
}
function menosMovimiento() {
  return window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
}

let _fuente = null;
function crearEntorno(tinte) {   // estudio: cielo con degradado suave (el metal plano lo refleja como degradado) + paneles de luz
  const e = new THREE.Scene();
  const cielo = new THREE.Mesh(new THREE.SphereGeometry(40, 48, 24), new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false,
    uniforms: { arriba: { value: new THREE.Color(0xffffff).multiplyScalar(3.2) }, medio: { value: new THREE.Color(tinte || 0x6f8fc4) },
                abajo: { value: new THREE.Color(0x07080c) } },
    vertexShader: 'varying vec3 vP; void main(){ vP = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
    fragmentShader: 'varying vec3 vP; uniform vec3 arriba; uniform vec3 medio; uniform vec3 abajo; void main(){ float h = vP.y; ' +
      'vec3 c = h > 0.0 ? mix(medio, arriba, smoothstep(0.0, 0.85, h)) : mix(medio, abajo, smoothstep(0.0, -0.5, h)); gl_FragColor = vec4(c, 1.0); }' }));
  e.add(cielo);
  const panel = (ancho, alto, x, y, z, inten, c) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(ancho, alto), new THREE.MeshBasicMaterial({ color: new THREE.Color(c || 0xffffff).multiplyScalar(inten), side: THREE.DoubleSide }));
    m.position.set(x, y, z); m.lookAt(0, 0, 0); e.add(m);
  };
  panel(16, 3, 0, 12, 6, 5);  panel(3, 14, -14, 2, 6, 4);  panel(3, 14, 14, 2, 6, 4);
  return e;
}
function cargarFuente() {
  if (!_fuente) _fuente = new Promise((ok, mal) => new FontLoader().load(FUENTE, ok, undefined, mal));
  return _fuente;
}

async function texto3d(el, renderer0) {
  const texto = (el.textContent || '').trim();
  if (!texto) return;
  const anchoTexto = el.getBoundingClientRect().width;   // lo que ocupa la palabra como texto normal: la palabra 3D no debe pasarse de eso
  el.dataset.efxAnchoTexto = String(Math.round(anchoTexto));
  const estilo0 = ESTILOS[el.dataset.estilo] || ESTILOS.paleta;
  const estilo = Object.assign({}, estilo0);
  if (!estilo.color) {   // paleta: el color de la pagina; el entorno se tiñe un poco hacia el mismo color para que el brillo no sea gris
    const { col } = colorDePagina(el);
    estilo.color = col.getHex();
    estilo.tinte = col.clone().lerp(new THREE.Color(0xffffff), 0.35).getHex();
  }
  const escala = parseFloat(el.dataset.escala || '1') || 1;
  const fuente = await cargarFuente();

  const caja = document.createElement('div');
  caja.className = 'efx-caja';
  caja.style.cssText = 'position:relative;width:100%;height:' + Math.round(Math.min(520, innerWidth * 0.35) * escala) + 'px;';
  const lienzo = document.createElement('canvas');
  lienzo.style.cssText = 'width:100%;height:100%;display:block;';
  caja.appendChild(lienzo);
  el.setAttribute('aria-label', texto);                        // lectores de pantalla siguen viendo el texto
  el.style.cssText += ';position:relative;';
  const respaldo = document.createElement('span');             // texto normal debajo (por si falla algo)
  respaldo.textContent = texto;
  respaldo.style.cssText = 'position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);';
  el.textContent = '';
  el.appendChild(respaldo);
  el.appendChild(caja);

  const renderer = new THREE.WebGLRenderer({ canvas: lienzo, antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio || 1, 2));
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05;
  const escena = new THREE.Scene();
  const pmrem = new THREE.PMREMGenerator(renderer);
  escena.environment = pmrem.fromScene(crearEntorno(estilo.tinte), 0.03).texture;

  // letra por letra, con un poco de espacio entre ellas: la extrusion y el bisel hacen que las letras se vean pegadas si no
  const TRACK = 0.04, esc = 1 / (fuente.data.resolution || 1000), partes = [];
  let pen = 0;
  for (const ch of texto) {
    const g = fuente.data.glyphs[ch] || fuente.data.glyphs['?'];
    const avance = ((g && g.ha) || 320) * esc;
    if (ch === ' ' || !g) { pen += avance + TRACK; continue; }
    const gl = new TextGeometry(ch, { font: fuente, size: 1, height: 0.2, curveSegments: 10,
      bevelEnabled: true, bevelThickness: 0.035, bevelSize: 0.022, bevelSegments: 5 });
    gl.translate(pen, 0, 0); partes.push(gl);
    pen += avance + TRACK;
  }
  if (!partes.length) throw new Error('sin letras dibujables');
  const geo = mergeGeometries(partes, false);
  geo.computeBoundingBox(); geo.center();
  const ancho = geo.boundingBox.max.x - geo.boundingBox.min.x;
  const enLinea = !/^(H[1-6]|P|DIV|SECTION|LI)$/.test(el.tagName) || el.dataset.linea === '1';
  // UNIDAD: 1 unidad 3D = el tamaño de la letra (em). En linea, la palabra mide ~1.15 veces el texto que la rodea (no mas) y no cambia el alto de la linea.
  // El lienzo es MAS GRANDE que el hueco que ocupa en la linea (margen para el giro y la perspectiva) y se compensa con margenes negativos.
  let unidadPx = 0, visU = 1.6, margenU = 1.0;
  if (enLinea) {
    const fs = parseFloat(getComputedStyle(el).fontSize) || 32;
    // 1 unidad = el tamaño de la letra (em). Se toma el MENOR de dos limites: no mas alta que ~1.05x el texto y no mas ancha que ~1.06x lo que
    // ocupaba la palabra como texto normal. Asi la relacion de aspecto con la frase se conserva, sea cual sea la fuente de la pagina.
    unidadPx = Math.min(fs * 1.05, anchoTexto > 0 ? (anchoTexto * 1.06) / ancho : Infinity);
    visU = 3.0;                                                   // alto visible del lienzo, en unidades
    const lienzoW = (ancho + 2 * margenU) * unidadPx, lienzoH = visU * unidadPx;
    const huecoW = ancho * unidadPx * 1.03, huecoH = fs * 1.15;
    caja.style.cssText = 'position:relative;display:inline-block;vertical-align:' + (-0.38 * unidadPx).toFixed(1) + 'px;pointer-events:none;'
      + 'width:' + lienzoW.toFixed(1) + 'px;height:' + lienzoH.toFixed(1) + 'px;'
      + 'margin:' + (-(lienzoH - huecoH) / 2).toFixed(1) + 'px ' + (-(lienzoW - huecoW) / 2).toFixed(1) + 'px;';
  }
  const mat = new THREE.MeshPhysicalMaterial(Object.assign({ color: estilo.color, metalness: estilo.metalness, roughness: estilo.roughness,
    clearcoat: 1, clearcoatRoughness: 0.05 }, estilo.extra));
  const malla = new THREE.Mesh(geo, mat);
  escena.add(malla);
  const luz = new THREE.DirectionalLight(0xffffff, 1.4); luz.position.set(2, 3, 4); escena.add(luz);

  const cam = new THREE.PerspectiveCamera(35, 1, 0.1, 100);
  const quieto = menosMovimiento();
  let px = 0, py = 0, objetivoX = 0, objetivoY = 0, visible = true, t0 = performance.now();

  function ajustar() {
    const w = caja.clientWidth || 600, h = caja.clientHeight || 300;
    renderer.setSize(w, h, false);
    cam.aspect = w / h;
    const t = Math.tan((cam.fov * Math.PI / 180) / 2);
    const distV = (visU / 2) / t;
    const distH = (((ancho + 2 * margenU) * 1.0) / 2) / (t * cam.aspect);
    cam.position.set(0, 0, enLinea ? distV : Math.max(distV * 1.35, distH * 1.25));   // fuera de linea: mas margen para el giro
    cam.updateProjectionMatrix();
  }
  ajustar();
  addEventListener('resize', ajustar);
  if (!quieto) addEventListener('pointermove', (e) => {
    objetivoY = ((e.clientX / innerWidth) - 0.5) * 0.5; objetivoX = ((e.clientY / innerHeight) - 0.5) * 0.28;
  });
  new IntersectionObserver((es) => { visible = es[0].isIntersecting; }).observe(caja);

  function cuadro(ahora) {
    requestAnimationFrame(cuadro);
    if (!visible) return;
    const t = (ahora - t0) / 1000;
    const prog = quieto ? 1 : Math.min(1, t / 1.4);                       // entrada: gira y sube hasta su sitio
    const suave = 1 - Math.pow(1 - prog, 3);
    px += (objetivoX - px) * 0.06; py += (objetivoY - py) * 0.06;
    malla.rotation.y = (1 - suave) * -1.2 + py + (quieto ? 0 : Math.sin(t * 0.6) * 0.04);
    malla.rotation.x = px;
    malla.position.y = (1 - suave) * -0.4;
    malla.scale.setScalar(0.85 + 0.15 * suave);
    renderer.render(escena, cam);
  }
  requestAnimationFrame(cuadro);
  el.dataset.efxListo = '1';
}


// ---------- efectos 2D ligados al scroll (livianos, sin WebGL) ----------
const GRADIENTES = {
  arcoiris: 'linear-gradient(90deg,#ff7ab6,#ffd36e,#7be3c5,#6aa8ff,#c08bff,#ff7ab6)',
  calido:   'linear-gradient(90deg,#ff6a3d,#ffb347,#ff5d8f,#ff6a3d)',
  frio:     'linear-gradient(90deg,#5ad1ff,#6a7bff,#b78bff,#5ad1ff)',
};
const limitar = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const dosD = { reveal: [], acento: [], progreso: [], escribir: [] };

function prepararRevelar(el) {
  const texto = (el.textContent || '').trim();
  el.setAttribute('aria-label', texto);
  el.textContent = '';
  const palabras = texto.split(/\s+/).map((w) => {
    const sp = document.createElement('span');
    sp.textContent = w; sp.setAttribute('aria-hidden', 'true');
    sp.style.cssText = 'display:inline-block;margin-right:0.28em;will-change:transform,opacity;';
    el.appendChild(sp); return sp;
  });
  dosD.reveal.push({ el, palabras });
}
function prepararAcento(el) {
  let g = GRADIENTES[el.dataset.estilo];
  if (!g) {   // 'paleta': degradado del color de acento de la propia pagina hacia una version mas clara
    const raiz = getComputedStyle(document.documentElement);
    const base = (el.dataset.color || raiz.getPropertyValue('--efx-acento') || raiz.getPropertyValue('--accent') || '#8aa4ff').trim();
    g = 'linear-gradient(90deg,' + base + ',color-mix(in srgb,' + base + ' 45%,white),' + base + ')';
  }
  el.style.cssText += ';background-image:' + g + ';background-size:300% 100%;-webkit-background-clip:text;background-clip:text;color:transparent;-webkit-text-fill-color:transparent;';
  dosD.acento.push(el);
}
// ESCRIBIR: la frase se escribe letra por letra segun se baja. El resto del texto existe pero invisible, asi la pagina no salta.
let _cssEfx = false;
function cssUnaVez() {
  if (_cssEfx) return; _cssEfx = true;
  const st = document.createElement('style');
  st.textContent = '@keyframes efx-parpadeo{0%,49%{opacity:1}50%,100%{opacity:0}}'
    + '.efx-cursor{display:inline-block;width:0.08em;height:1em;margin-left:0.04em;vertical-align:-0.12em;background:currentColor;animation:efx-parpadeo 1s steps(1) infinite}';
  document.head.appendChild(st);
}
function prepararEscribir(el) {
  cssUnaVez();
  const texto = (el.textContent || '').replace(/\s+/g, ' ').trim();
  el.setAttribute('aria-label', texto);
  el.textContent = '';
  const hecho = document.createElement('span'), cursor = document.createElement('span'), resto = document.createElement('span');
  hecho.setAttribute('aria-hidden', 'true'); resto.setAttribute('aria-hidden', 'true');
  cursor.className = 'efx-cursor'; cursor.setAttribute('aria-hidden', 'true');
  resto.style.visibility = 'hidden';
  resto.textContent = texto;
  el.append(hecho, cursor, resto);
  dosD.escribir.push({ el, texto, hecho, resto, cursor, n: -1 });
}
function pintarEscribir(r, p) {
  const n = Math.round(limitar(p) * r.texto.length);
  if (n === r.n) return;
  r.n = n;
  r.hecho.textContent = r.texto.slice(0, n);
  r.resto.textContent = r.texto.slice(n);
  r.el.dataset.efxEscrito = String(n);
}

// HUNDIR: la tarjeta se inclina y se hunde justo donde esta el raton, con una luz que lo sigue. Solo con raton (no en pantallas tactiles).
function prepararHundir(el) {
  if (!(window.matchMedia && matchMedia('(hover: hover) and (pointer: fine)').matches) || menosMovimiento()) { el.dataset.efxHundir = 'quieto'; return; }
  const cs = getComputedStyle(el);
  if (cs.position === 'static') el.style.position = 'relative';
  el.style.transition = 'transform 0.35s cubic-bezier(.2,.8,.2,1), box-shadow 0.35s';
  el.style.transformStyle = 'preserve-3d';
  el.style.willChange = 'transform';
  const luz = document.createElement('div');
  luz.setAttribute('aria-hidden', 'true');
  luz.style.cssText = 'position:absolute;inset:0;border-radius:inherit;pointer-events:none;opacity:0;transition:opacity 0.3s;'
    + 'background:radial-gradient(circle at var(--efx-x,50%) var(--efx-y,50%), rgba(255,255,255,0.18), rgba(255,255,255,0) 55%);';
  el.appendChild(luz);
  const MAX = 9;   // grados de inclinacion como maximo
  el.addEventListener('pointermove', (e) => {
    const r = el.getBoundingClientRect();
    const x = limitar((e.clientX - r.left) / r.width), y = limitar((e.clientY - r.top) / r.height);
    // el punto bajo el raton se aleja (se hunde): raton a la derecha -> el lado derecho va hacia atras
    el.style.transition = 'transform 0.08s linear, box-shadow 0.35s';
    el.style.transform = 'perspective(900px) rotateY(' + ((x - 0.5) * MAX * 2).toFixed(2) + 'deg) rotateX(' + ((0.5 - y) * MAX * 2).toFixed(2) + 'deg) scale(0.985)';
    el.style.boxShadow = ((0.5 - x) * 18).toFixed(1) + 'px ' + ((0.5 - y) * 18).toFixed(1) + 'px 40px rgba(0,0,0,0.35)';
    luz.style.setProperty('--efx-x', (x * 100).toFixed(1) + '%'); luz.style.setProperty('--efx-y', (y * 100).toFixed(1) + '%');
    luz.style.opacity = '1';
  });
  el.addEventListener('pointerleave', () => {
    el.style.transition = 'transform 0.45s cubic-bezier(.2,.8,.2,1), box-shadow 0.45s';
    el.style.transform = ''; el.style.boxShadow = ''; luz.style.opacity = '0';
  });
  el.dataset.efxHundir = 'activo';
}

// ---------- CREDENCIAL: plantilla de tarjeta de identidad ----------
// El modelo escribe SOLO el contenido:
//   <div data-efx="credencial" data-estilo="holografica" data-motivo="..." [data-cinta="1"] [data-etiqueta="Portafolio"]>
//     <img src="foto.jpg" alt="Stephen">   (opcional; sin foto se dibuja un avatar geometrico con las iniciales, nunca una cara)
//     <h3>Stephen</h3> <p>Desarrollador de IA</p> <ul><li>Ciudad: Panama</li><li>Desde: 2026</li></ul>   (hasta 4 datos)
//   </div>
// Diseños: minimal | holografica | cristal | terminal. Los colores salen de --efx-acento de la pagina.
const CSS_CRED = `
.efx-cred-env{position:relative;display:inline-block;padding-top:0;perspective:1000px}
.efx-cred-env[data-cinta="1"]{padding-top:110px}
.efx-cred-cinta{position:absolute;top:0;left:50%;width:30px;height:124px;transform:translateX(-50%);border-radius:3px;
  background:linear-gradient(180deg,color-mix(in srgb,var(--efx-a) 60%,#000),var(--efx-a));box-shadow:inset 0 0 0 1px rgba(255,255,255,.12)}
.efx-cred-cinta::after{content:"";position:absolute;bottom:-6px;left:50%;width:46px;height:16px;transform:translateX(-50%);border-radius:5px;background:#9aa3ad;box-shadow:inset 0 -3px 0 rgba(0,0,0,.25)}
.efx-cred{--efx-x:50%;--efx-y:50%;position:relative;width:clamp(240px,26vw,320px);aspect-ratio:54/85.6;border-radius:20px;padding:22px;box-sizing:border-box;
  display:flex;flex-direction:column;gap:10px;overflow:hidden;isolation:isolate;transform-style:preserve-3d;
  transition:transform .45s cubic-bezier(.2,.8,.2,1),box-shadow .45s;box-shadow:0 30px 60px -20px rgba(0,0,0,.6)}
.efx-cred *{position:relative;z-index:1}
.efx-cred-top{display:flex;justify-content:space-between;align-items:center;font-size:.68rem;letter-spacing:.16em;text-transform:uppercase;opacity:.75}
.efx-cred-chip{width:34px;height:26px;border-radius:6px;background:linear-gradient(135deg,#e6c46a,#a5813a 45%,#f2da92 70%,#a5813a);box-shadow:inset 0 0 0 1px rgba(0,0,0,.25)}
.efx-cred-foto{width:44%;aspect-ratio:1;border-radius:16px;overflow:hidden;margin-top:6px;background:#0002}
.efx-cred-foto img,.efx-cred-foto svg{width:100%;height:100%;object-fit:cover;display:block}
.efx-cred-nombre{margin:6px 0 0;font-size:1.55rem;line-height:1.05;font-weight:800;letter-spacing:-.01em;overflow-wrap:anywhere}
.efx-cred-rol{margin:0;font-size:.92rem;opacity:.8}
.efx-cred-datos{display:grid;grid-template-columns:1fr 1fr;gap:8px 12px;margin:6px 0 0}
.efx-cred-datos dt{font-size:.6rem;letter-spacing:.14em;text-transform:uppercase;opacity:.55}
.efx-cred-datos dd{margin:0;font-size:.82rem;font-weight:600;overflow-wrap:anywhere}
.efx-cred-pie{margin-top:auto;display:flex;justify-content:space-between;align-items:flex-end;gap:10px}
.efx-cred-num{font-size:.62rem;letter-spacing:.12em;opacity:.6;font-variant-numeric:tabular-nums}
.efx-cred-codigo{height:30px;flex:0 0 46%}
.efx-cred-brillo{position:absolute!important;inset:0;z-index:2!important;pointer-events:none;border-radius:inherit;transition:opacity .3s}
/* --- diseños --- */
.efx-cred--minimal{background:#f6f5f1;color:#16171a}
.efx-cred--minimal::before{content:"";position:absolute;left:0;top:0;bottom:0;width:7px;background:var(--efx-a)}
.efx-cred--minimal .efx-cred-brillo{background:radial-gradient(circle at var(--efx-x) var(--efx-y),rgba(255,255,255,.7),transparent 45%);mix-blend-mode:soft-light;opacity:.0}
.efx-cred--holografica{background:linear-gradient(160deg,#141523,#1d2134 60%,#121320);color:#fff}
.efx-cred--holografica::before{content:"";position:absolute;inset:0;opacity:.22;
  background:repeating-linear-gradient(115deg,#ff7ab6 0 8px,#ffd36e 8px 16px,#7be3c5 16px 24px,#6aa8ff 24px 32px,#c08bff 32px 40px);
  -webkit-mask:radial-gradient(circle at 80% 15%,#000 0 30%,transparent 70%);mask:radial-gradient(circle at 80% 15%,#000 0 30%,transparent 70%)}
.efx-cred--holografica .efx-cred-brillo{mix-blend-mode:color-dodge;opacity:.0;
  background:conic-gradient(from calc(var(--efx-giro,0) * 1deg) at var(--efx-x) var(--efx-y),#ff7ab6,#ffd36e,#7be3c5,#6aa8ff,#c08bff,#ff7ab6),
             radial-gradient(circle at var(--efx-x) var(--efx-y),rgba(255,255,255,.6),transparent 40%);background-blend-mode:overlay}
.efx-cred--cristal{background:linear-gradient(150deg,rgba(255,255,255,.16),rgba(255,255,255,.04));color:#fff;
  border:1px solid rgba(255,255,255,.28);-webkit-backdrop-filter:blur(16px) saturate(140%);backdrop-filter:blur(16px) saturate(140%)}
.efx-cred--cristal::before{content:"";position:absolute;width:70%;aspect-ratio:1;right:-20%;top:-15%;border-radius:50%;background:var(--efx-a);filter:blur(40px);opacity:.45}
.efx-cred--cristal .efx-cred-brillo{background:radial-gradient(circle at var(--efx-x) var(--efx-y),rgba(255,255,255,.35),transparent 50%);opacity:.0}
.efx-cred--terminal{background:#05080b;color:var(--efx-a);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
  border:1px solid color-mix(in srgb,var(--efx-a) 45%,transparent)}
.efx-cred--terminal::after{content:"";position:absolute;inset:0;z-index:3;pointer-events:none;opacity:.18;
  background:repeating-linear-gradient(0deg,rgba(255,255,255,.12) 0 1px,transparent 1px 3px)}
.efx-cred--terminal .efx-cred-nombre::before{content:"> ";opacity:.6}
.efx-cred--terminal .efx-cred-foto{filter:grayscale(1) contrast(1.1);border:1px solid color-mix(in srgb,var(--efx-a) 50%,transparent)}
.efx-cred--terminal .efx-cred-brillo{background:radial-gradient(circle at var(--efx-x) var(--efx-y),color-mix(in srgb,var(--efx-a) 35%,transparent),transparent 45%);opacity:.0}
.efx-cred-env.efx-activa .efx-cred-brillo{opacity:1}
.efx-cred-env.efx-activa .efx-cred--holografica .efx-cred-brillo{opacity:.5;
  -webkit-mask:radial-gradient(circle at var(--efx-x) var(--efx-y),#000 0 12%,transparent 55%);mask:radial-gradient(circle at var(--efx-x) var(--efx-y),#000 0 12%,transparent 55%)}
@media (prefers-reduced-motion: reduce){.efx-cred{transition:none}}
`;
const DISENOS_CRED = ['minimal', 'holografica', 'cristal', 'terminal'];
function hashTexto(t) { let h = 2166136261; for (const c of t) { h ^= c.codePointAt(0); h = Math.imul(h, 16777619); } return h >>> 0; }
function aleatorio(semilla) { let a = semilla || 1; return () => { a ^= a << 13; a ^= a >>> 17; a ^= a << 5; return ((a >>> 0) % 10000) / 10000; }; }
function avatarGeometrico(nombre, acento) {   // figuras + iniciales; nunca una cara inventada
  const r = aleatorio(hashTexto(nombre));
  const ini = nombre.split(/\s+/).filter(Boolean).slice(0, 2).map((w) => w[0].toUpperCase()).join('');
  let figs = '';
  for (let i = 0; i < 4; i++) {
    const x = (r() * 100).toFixed(0), y = (r() * 100).toFixed(0), t = (25 + r() * 45).toFixed(0), op = (0.25 + r() * 0.5).toFixed(2);
    figs += r() > 0.5 ? `<circle cx="${x}" cy="${y}" r="${t / 2}" fill="${acento}" opacity="${op}"/>`
                      : `<rect x="${x - t / 2}" y="${y - t / 2}" width="${t}" height="${t}" rx="6" fill="${acento}" opacity="${op}" transform="rotate(${(r() * 90).toFixed(0)} ${x} ${y})"/>`;
  }
  return `<svg viewBox="0 0 100 100" role="img" aria-label="Avatar de ${nombre.replace(/"/g, '')}"><rect width="100" height="100" fill="#11151c"/>${figs}`
    + `<text x="50" y="62" text-anchor="middle" font-size="34" font-weight="800" fill="#fff" font-family="system-ui,sans-serif">${ini.replace(/[<&]/g, '')}</text></svg>`;
}
function codigoDecorativo(nombre, color) {   // barras decorativas (no es un codigo real ni se puede escanear)
  const r = aleatorio(hashTexto(nombre) ^ 0x9e3779b9);
  let x = 0, barras = '';
  while (x < 200) { const w = 1 + Math.floor(r() * 4); if (r() > 0.35) barras += `<rect x="${x}" y="0" width="${w}" height="40" fill="${color}"/>`; x += w + 1 + Math.floor(r() * 2); }
  return `<svg class="efx-cred-codigo" viewBox="0 0 200 40" preserveAspectRatio="none" aria-hidden="true">${barras}</svg>`;
}
let _cssCred = false;
function prepararCredencial(el) {
  if (!_cssCred) { _cssCred = true; const st = document.createElement('style'); st.textContent = CSS_CRED; document.head.appendChild(st); }
  const diseno = DISENOS_CRED.includes(el.dataset.estilo) ? el.dataset.estilo : 'minimal';
  const nombre = ((el.querySelector('h1,h2,h3,h4,strong') || {}).textContent || '').trim() || 'Sin nombre';
  const rol = ((el.querySelector('p') || {}).textContent || '').trim();
  const datos = [...el.querySelectorAll('li')].slice(0, 4).map((li) => {
    const t = li.textContent.trim(); const i = t.indexOf(':');
    return i > 0 ? [t.slice(0, i).trim(), t.slice(i + 1).trim()] : ['', t];
  });
  const img = el.querySelector('img');
  const raiz = getComputedStyle(document.documentElement);
  const acento = (el.dataset.color || raiz.getPropertyValue('--efx-acento') || raiz.getPropertyValue('--accent') || '#8aa4ff').trim();
  const colorTexto = diseno === 'minimal' ? '#16171a' : (diseno === 'terminal' ? acento : '#ffffff');
  const esc = (t) => t.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const env = document.createElement('div');
  env.className = 'efx-cred-env';
  env.style.setProperty('--efx-a', acento);
  if (el.dataset.cinta === '1') { env.dataset.cinta = '1'; env.innerHTML = '<div class="efx-cred-cinta" aria-hidden="true"></div>'; }
  const tarjeta = document.createElement('article');
  tarjeta.className = 'efx-cred efx-cred--' + diseno;
  tarjeta.setAttribute('aria-label', 'Credencial de ' + nombre);
  const foto = img ? `<img src="${esc(img.getAttribute('src') || '')}" alt="${esc(img.getAttribute('alt') || nombre)}">` : avatarGeometrico(nombre, acento);
  tarjeta.innerHTML =
    `<div class="efx-cred-top"><span>${esc(el.dataset.etiqueta || 'ID')}</span><span class="efx-cred-chip" aria-hidden="true"></span></div>`
    + `<div class="efx-cred-foto">${foto}</div>`
    + `<h3 class="efx-cred-nombre">${esc(nombre)}</h3>` + (rol ? `<p class="efx-cred-rol">${esc(rol)}</p>` : '')
    + (datos.length ? '<dl class="efx-cred-datos">' + datos.map(([k, v]) => `<div><dt>${esc(k)}</dt><dd>${esc(v)}</dd></div>`).join('') + '</dl>' : '')
    + `<div class="efx-cred-pie"><span class="efx-cred-num" aria-hidden="true">N.º ${String(hashTexto(nombre) % 1000000).padStart(6, '0')}</span>${codigoDecorativo(nombre, colorTexto)}</div>`
    + '<div class="efx-cred-brillo" aria-hidden="true"></div>';
  env.appendChild(tarjeta);
  el.replaceChildren(env);
  el.dataset.efxCredencial = diseno;
  if (!(window.matchMedia && matchMedia('(hover: hover) and (pointer: fine)').matches) || menosMovimiento()) { el.dataset.efxInclina = 'quieto'; return; }
  const MAX = 12;
  tarjeta.addEventListener('pointermove', (e) => {
    const r = tarjeta.getBoundingClientRect();
    const x = limitar((e.clientX - r.left) / r.width), y = limitar((e.clientY - r.top) / r.height);
    tarjeta.style.transition = 'transform .08s linear, box-shadow .3s';
    tarjeta.style.transform = 'rotateY(' + ((x - 0.5) * MAX * 2).toFixed(2) + 'deg) rotateX(' + ((0.5 - y) * MAX * 2).toFixed(2) + 'deg)';
    tarjeta.style.boxShadow = ((0.5 - x) * 30).toFixed(0) + 'px ' + (30 + (0.5 - y) * 30).toFixed(0) + 'px 60px -20px rgba(0,0,0,.65)';
    tarjeta.style.setProperty('--efx-x', (x * 100).toFixed(1) + '%'); tarjeta.style.setProperty('--efx-y', (y * 100).toFixed(1) + '%');
    tarjeta.style.setProperty('--efx-giro', ((x + y) * 180).toFixed(0));
    env.classList.add('efx-activa');
  });
  tarjeta.addEventListener('pointerleave', () => {
    tarjeta.style.transition = ''; tarjeta.style.transform = ''; tarjeta.style.boxShadow = '';
    env.classList.remove('efx-activa');
  });
  el.dataset.efxInclina = 'activo';
}

function prepararProgreso(el) {
  el.style.cssText += ';position:fixed;left:0;top:0;height:3px;width:100%;transform-origin:0 50%;transform:scaleX(0);background:linear-gradient(90deg,#6aa8ff,#c08bff,#ff7ab6);z-index:50;pointer-events:none;';
  el.setAttribute('aria-hidden', 'true');
  dosD.progreso.push(el);
}
function actualizar2D() {
  const vh = innerHeight || 800;
  const total = Math.max(1, document.documentElement.scrollHeight - vh);
  const global = limitar(scrollY / total);
  for (const r of dosD.reveal) {
    const rect = r.el.getBoundingClientRect();
    const p = limitar((vh * 0.9 - rect.top) / (vh * 0.55));        // 0 cuando entra por abajo, 1 cuando ya esta a mitad de pantalla
    const n = r.palabras.length;
    r.palabras.forEach((w, i) => {
      const v = limitar(p * 1.3 - (i / n) * 0.9);
      w.style.opacity = (0.12 + 0.88 * v).toFixed(3);
      w.style.transform = 'translateY(' + ((1 - v) * 0.5).toFixed(3) + 'em)';
    });
  }
  for (const el of dosD.acento) el.style.backgroundPosition = Math.round(global * 300) + '% 50%';
  for (const el of dosD.progreso) el.style.transform = 'scaleX(' + global.toFixed(4) + ')';
  for (const r of dosD.escribir) {
    const rect = r.el.getBoundingClientRect();
    pintarEscribir(r, (vh * 0.92 - rect.top) / (vh * 0.5));     // empieza al asomar por abajo; completa a ~mitad de pantalla
  }
}
function iniciar2D() {
  document.querySelectorAll('[data-efx="revelar"]').forEach(prepararRevelar);
  document.querySelectorAll('[data-efx="acento"]').forEach(prepararAcento);
  document.querySelectorAll('[data-efx="progreso"]').forEach(prepararProgreso);
  document.querySelectorAll('[data-efx="escribir"]').forEach(prepararEscribir);
  document.querySelectorAll('[data-efx="hundir"]').forEach(prepararHundir);   // va por eventos del raton, no por scroll
  document.querySelectorAll('[data-efx="credencial"]').forEach((el) => { try { prepararCredencial(el); } catch (err) { console.warn('[EFX] credencial fallo, queda el contenido normal:', err); } });
  if (!(dosD.reveal.length + dosD.acento.length + dosD.progreso.length + dosD.escribir.length)) return;
  if (menosMovimiento()) {   // sin movimiento: todo visible y quieto
    dosD.escribir.forEach((r) => { pintarEscribir(r, 1); r.cursor.style.display = 'none'; });
    dosD.reveal.forEach((r) => r.palabras.forEach((w) => { w.style.opacity = 1; w.style.transform = 'none'; }));
    dosD.progreso.forEach((el) => { el.style.display = 'none'; });
    return;
  }
  let esperando = false;
  const pedir = () => { if (!esperando) { esperando = true; requestAnimationFrame(() => { esperando = false; actualizar2D(); }); } };
  addEventListener('scroll', pedir, { passive: true }); addEventListener('resize', pedir);
  actualizar2D();
}

export async function iniciar() {
  try { iniciar2D(); } catch (err) { console.warn('[EFX] 2D fallo, la pagina queda normal:', err); }
  const marcados = document.querySelectorAll('[data-efx="texto3d"]');
  if (!marcados.length) return;
  if (!webglDisponible()) { marcados.forEach((e) => { e.dataset.efxListo = 'respaldo'; }); return; }
  for (const el of marcados) {
    const original = (el.textContent || '').trim();
    try { await texto3d(el); } catch (err) { console.warn('[EFX] texto3d fallo, queda el texto normal:', err); el.textContent = original; el.dataset.efxListo = 'respaldo'; }
  }
}
if (document.readyState === 'loading') addEventListener('DOMContentLoaded', iniciar); else iniciar();
