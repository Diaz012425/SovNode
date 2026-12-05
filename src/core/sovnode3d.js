/* SOVNODE3D v1 -- caja de herramientas 3D probada. La inserta SovNode; no se edita a mano. Usa THREE del modulo. */
const S3D = (() => {
  const REG = { scene: null, root: null, camera: null, renderer: null, piso: 0, fondo: null, mesa: null, gelatinas: [] };
  const V = (a) => (Array.isArray(a) ? new THREE.Vector3(a[0] || 0, a[1] || 0, a[2] || 0) : a);

  // ---------- escena ----------
  function escena(op = {}) {
    const el = typeof op.contenedor === 'string' ? document.querySelector(op.contenedor) : (op.contenedor || document.body);
    const fondo = op.fondo || '#f4f1ec';
    const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.shadowMap.enabled = true;
    renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = op.exposicion ?? 1.1;   // luz de cine: sin blancos quemados
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    if ('outputColorSpace' in renderer) renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.domElement.style.display = 'block';
    renderer.domElement.style.width = '100%';
    renderer.domElement.style.height = '100%';
    if (el !== document.body && el.clientHeight < 40) el.style.aspectRatio = op.proporcion || '4 / 3';
    el.appendChild(renderer.domElement);
    const scene = new THREE.Scene();
    scene.background = new THREE.Color(fondo);
    const camera = new THREE.PerspectiveCamera(op.fov || 35, 1, 0.05, 500);
    camera.position.set(0, 1.5, 8);
    // reflejos de ambiente: un "estudio" procedural (sin archivos externos) para que el brillo se vea real
    try {
      const pm = new THREE.PMREMGenerator(renderer), es = new THREE.Scene();
      es.background = new THREE.Color(0x8a8f96);
      const caja = (w, h, d, x, y, z, col, it) => { const b = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), new THREE.MeshBasicMaterial({ color: new THREE.Color(col).multiplyScalar(it) })); b.position.set(x, y, z); es.add(b); };
      caja(14, 0.4, 6, 0, 8, 0, 0xffffff, 2.5); caja(0.4, 6, 8, -9, 3, 0, 0xcfe8ff, 3); caja(0.4, 5, 6, 9, 3, 2, 0xfff0dd, 4); caja(10, 4, 0.4, 0, 3, -9, 0xffffff, 2);
      scene.environment = pm.fromScene(es, 0.04).texture; scene.environmentIntensity = op.reflejos ?? 0.3; pm.dispose();
    } catch (e) {}
    scene.add(new THREE.HemisphereLight(0xffffff, 0xd8d0c4, 1.1));
    const key = new THREE.DirectionalLight(0xfff3e6, 2.0);
    key.position.set(4, 8, 6);
    key.castShadow = true;
    key.shadow.mapSize.set(2048, 2048);
    key.shadow.radius = 4;
    key.shadow.bias = -0.0004;
    Object.assign(key.shadow.camera, { left: -6, right: 6, top: 8, bottom: -4, near: 0.5, far: 40 });
    scene.add(key);
    const fill = new THREE.DirectionalLight(0xcfe8ff, 0.6);
    fill.position.set(-5, 3, 2);
    scene.add(fill);
    const rim = new THREE.DirectionalLight(0xffffff, 0.5);
    rim.position.set(0, 4, -6);
    scene.add(rim);
    let mesa = null;
    if (op.mesa !== false) {
      mesa = new THREE.Mesh(new THREE.CylinderGeometry(op.radioMesa || 6, (op.radioMesa || 6) + 0.2, 0.3, 96),
        new THREE.MeshStandardMaterial({ color: op.colorMesa || '#e9e5de', roughness: 0.85 }));
      mesa.position.y = -0.15;
      mesa.receiveShadow = true;
      scene.add(mesa);
    }
    const root = new THREE.Group();
    scene.add(root);
    function tam() {
      const w = el.clientWidth || window.innerWidth, h = el.clientHeight || Math.round(w * 0.75);
      renderer.setSize(w, h, false);
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
    }
    tam();
    if (window.ResizeObserver) new ResizeObserver(tam).observe(el); else window.addEventListener('resize', tam);
    Object.assign(REG, { scene, root, camera, renderer, piso: 0, fondo: scene.background.clone(), mesa });
    window.__S3D = { medir: () => medir(root), vista: (n) => vista(n), reparar: () => reparar(root), calidad: () => calidad(root), REG };
    const clock = new THREE.Clock();
    let t = 0;
    function loop(fn) {
      function paso() {
        requestAnimationFrame(paso);
        const dt = Math.min(clock.getDelta(), 1 / 30);
        t += dt;
        if (fn) fn(dt, t);
        for (const g of REG.gelatinas) g._paso(dt, t);
        for (const f of (REG.extra || [])) f(dt, t);
        renderer.render(scene, camera);
      }
      paso();
    }
    return { scene, camera, renderer, root, loop, encuadrar: (obj, m) => { try { if (!window.__S3D_SIN_REPARAR) reparar(obj || root); } catch (e) {} try { if (!window.__S3D_SIN_SOMBRA) sombraContacto(obj || root, mesa); } catch (e) {} return encuadrar(camera, obj || root, m); } };
  }


  // ---------- piel: arrugas, poros y sombras en los pliegues (sin texturas externas) ----------
  // Ruido 3D en el shader: da relieve de piel real a cualquier malla, sin UV.
  function _pielMat(c, op) {
    const m = new THREE.MeshPhysicalMaterial({ color: c, roughness: op.rugosidad ?? 0.62, metalness: 0,
      clearcoat: op.brillo ?? 0.25, clearcoatRoughness: 0.35, sheen: 0.6, sheenRoughness: 0.5,
      sheenColor: c.clone().lerp(new THREE.Color('#ffffff'), 0.4) });
    const esc = op.escala ?? 3.4, fza = op.arrugas ?? 0.7, poro = op.poros ?? 0.12, osc = op.oscurecer ?? 0.3, rel = op.relieve ?? 0.1;
    m.onBeforeCompile = (sh) => {
      sh.uniforms.uEsc = { value: esc }; sh.uniforms.uFza = { value: fza }; sh.uniforms.uPoro = { value: poro }; sh.uniforms.uOsc = { value: osc }; sh.uniforms.uRel = { value: rel };
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vOP;')
        .replace('#include <begin_vertex>', '#include <begin_vertex>\nvOP = (modelMatrix * vec4(transformed, 1.0)).xyz;');
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
varying vec3 vOP; uniform float uEsc, uFza, uPoro, uOsc, uRel; float gH;
float hs(vec3 p3){ p3 = fract(p3 * 0.1031); p3 += dot(p3, p3.zyx + 31.32); return fract((p3.x + p3.y) * p3.z); }
float vn(vec3 x){ vec3 i = floor(x), f = fract(x); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(hs(i), hs(i + vec3(1,0,0)), f.x), mix(hs(i + vec3(0,1,0)), hs(i + vec3(1,1,0)), f.x), f.y),
             mix(mix(hs(i + vec3(0,0,1)), hs(i + vec3(1,0,1)), f.x), mix(hs(i + vec3(0,1,1)), hs(i + vec3(1,1,1)), f.x), f.y), f.z); }
float pielH(vec3 p){
  vec3 q = p * uEsc; q.y *= 1.8;
  float r = 1.0 - abs(vn(q) * 2.0 - 1.0);
  r += 0.35 * (1.0 - abs(vn(q * 2.1 + 7.0) * 2.0 - 1.0));
  float poro = vn(p * uEsc * 7.0);
  return (r * uFza + poro * uPoro) * 0.5;
}`).replace('#include <color_fragment>', `#include <color_fragment>
gH = pielH(vOP); diffuseColor.rgb *= 1.0 - uOsc * (1.0 - smoothstep(0.1, 0.6, gH));`)
        .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
{ vec3 dpx = dFdx(-vViewPosition), dpy = dFdy(-vViewPosition); float hx = dFdx(gH), hy = dFdy(gH);
  vec3 r1 = cross(dpy, normal), r2 = cross(normal, dpx); float det = dot(dpx, r1);
  vec3 g = sign(det) * (hx * r1 + hy * r2); normal = normalize(abs(det) * normal - g * uRel); }`);
    };
    m.customProgramCacheKey = () => 'piel' + esc + fza + poro + osc + rel;
    return m;
  }


  // ---------- pintura: grano, desgaste en los bordes, suciedad abajo y rayones (sin texturas externas) ----------
  function _pinturaMat(c, op) {
    const m = new THREE.MeshPhysicalMaterial(Object.assign({ color: c, metalness: 0.2, roughness: 0.5, clearcoat: 0.35, clearcoatRoughness: 0.45 }, op.fisico || {}));
    const suc = op.suciedad ?? 0.55, des = op.desgaste ?? 0.6, rel = op.relieve ?? 0.04;
    m.onBeforeCompile = (sh) => {
      sh.uniforms.uSuc = { value: suc }; sh.uniforms.uDes = { value: des }; sh.uniforms.uRel = { value: rel };
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vOP;')
        .replace('#include <begin_vertex>', '#include <begin_vertex>\nvOP = (modelMatrix * vec4(transformed, 1.0)).xyz;');
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
varying vec3 vOP; uniform float uSuc, uDes, uRel; float gH;
float hs(vec3 p3){ p3 = fract(p3 * 0.1031); p3 += dot(p3, p3.zyx + 31.32); return fract((p3.x + p3.y) * p3.z); }
float vn(vec3 x){ vec3 i = floor(x), f = fract(x); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(hs(i), hs(i + vec3(1,0,0)), f.x), mix(hs(i + vec3(0,1,0)), hs(i + vec3(1,1,0)), f.x), f.y),
             mix(mix(hs(i + vec3(0,0,1)), hs(i + vec3(1,0,1)), f.x), mix(hs(i + vec3(0,1,1)), hs(i + vec3(1,1,1)), f.x), f.y), f.z); }`)
        .replace('#include <color_fragment>', `#include <color_fragment>
{
  float grano = vn(vOP * 14.0), manchas = vn(vOP * 2.5) * 0.65 + vn(vOP * 6.0) * 0.35;
  float borde = clamp(length(fwidth(normalize(vNormal))) * 18.0, 0.0, 1.0);          // aristas y biseles
  float lasca = smoothstep(0.66, 0.82, vn(vOP * 9.0 + 3.0)) * (0.02 + borde * 0.3) * uDes;  // pintura saltada: se ve el metal
  float rayon = smoothstep(0.95, 1.0, vn(vec3(vOP.x * 40.0, vOP.y * 2.0, vOP.z * 40.0))) * uDes * 0.35;
  float suelo = (1.0 - smoothstep(0.0, 0.7, vOP.y)) * (0.45 + 0.55 * vn(vOP * 7.0)); // polvo y barro cerca del suelo
  float chorro = smoothstep(0.55, 0.9, vn(vec3(vOP.x * 25.0, vOP.y * 1.2, vOP.z * 25.0))) * 0.18; // chorreados verticales
  diffuseColor.rgb *= 0.94 + 0.12 * manchas;                                   // variacion de tono
  diffuseColor.rgb *= 1.0 - uSuc * (suelo * 0.55 + chorro);
  diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.36, 0.35, 0.33), clamp(lasca + rayon, 0.0, 0.7));
  gH = grano * 0.12 + lasca * 0.5;
}`)
        .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
{ vec3 dpx = dFdx(-vViewPosition), dpy = dFdy(-vViewPosition); float hx = dFdx(gH), hy = dFdy(gH);
  vec3 r1 = cross(dpy, normal), r2 = cross(normal, dpx); float det = dot(dpx, r1);
  vec3 g = sign(det) * (hx * r1 + hy * r2); normal = normalize(abs(det) * normal - g * uRel); }`);
    };
    m.customProgramCacheKey = () => 'pintura' + suc + des + rel;
    return m;
  }

  // ---------- materiales ----------
  function material(tipo = 'gelatina', color = '#3fb6c9', extra = {}) {
    const c = new THREE.Color(color);
    if (tipo === 'gelatina') {
      return new THREE.MeshPhysicalMaterial(Object.assign({ color: c, roughness: 0.2, metalness: 0, transmission: 0.2,
        thickness: 0.5, ior: 1.33, clearcoat: 1, clearcoatRoughness: 0.1, sheen: 0.5,
        sheenColor: c.clone().lerp(new THREE.Color('#ffffff'), 0.6), transparent: true, opacity: 0.92 }, extra));
    }
    if (tipo === 'piel') return _pielMat(c, extra);
    if (tipo === 'pintura') return _pinturaMat(c, extra);
    if (tipo === 'vidrio') return new THREE.MeshPhysicalMaterial(Object.assign({ color: c, roughness: 0.05, transmission: 0.9, thickness: 0.4, ior: 1.45, transparent: true }, extra));
    if (tipo === 'metal') return new THREE.MeshStandardMaterial(Object.assign({ color: c, metalness: 0.9, roughness: 0.25 }, extra));
    if (tipo === 'mate') return new THREE.MeshStandardMaterial(Object.assign({ color: c, roughness: 0.9 }, extra));
    if (tipo === 'brillo') return new THREE.MeshStandardMaterial(Object.assign({ color: c, emissive: c, emissiveIntensity: 0.6, roughness: 0.4 }, extra));
    return new THREE.MeshStandardMaterial(Object.assign({ color: c, roughness: 0.35 }, extra)); // 'plastico'
  }
  const _mat = (op, def) => op.material || material(op.tipo || 'gelatina', op.color || def);
  function _malla(geo, mat) {
    const m = new THREE.Mesh(geo, mat);
    m.castShadow = true;
    m.receiveShadow = true;
    return m;
  }

  // ---------- formas ----------
  // contorno cerrado y suave a partir de pocos puntos [[x,y],...] (en el plano X-Y que ve la camara)
  function suavizar(puntos, n = 240) {
    const c = new THREE.CatmullRomCurve3(puntos.map((p) => new THREE.Vector3(p[0], p[1], 0)), true, 'centripetal');
    return c.getPoints(n).slice(0, -1).map((p) => [p.x, p.y]);
  }
  // cuerpo con la SILUETA de perfil dada: contorno [[x,y],...] -> volumen redondeado de 'grosor' en Z, centrado en z=0
  function cuerpoDePerfil(puntos, op = {}) {
    const grosor = op.grosor ?? 0.6, red = Math.min(op.redondeo ?? grosor * 0.4, grosor * 0.49);
    const pts = op.suave === false ? puntos : suavizar(puntos, op.detalle || 240);
    const shape = new THREE.Shape(pts.map((p) => new THREE.Vector2(p[0], p[1])));
    const geo = new THREE.ExtrudeGeometry(shape, { depth: Math.max(0.001, grosor - 2 * red), bevelEnabled: true,
      bevelThickness: red, bevelSize: red * 0.85, bevelSegments: op.segmentos || 10, curveSegments: 1, steps: 1 });
    geo.translate(0, 0, -(grosor - 2 * red) / 2);
    geo.computeVertexNormals();
    return _malla(geo, _mat(op, '#3fb6c9'));
  }

  // SILUETA POR PARTES: describe el animal con piezas simples (ovalos y tubos) y se funden en UN contorno suave con volumen.
  //  partes: [{ovalo:[x,y], radios:[rx,ry], angulo:grados}, {tubo:[[x,y],[x,y],...], radio:r, radioFin:r2}, ...]
  //  cualquier pieza con resta:true QUITA material en vez de sumarlo (huecos entre patas, bajo la panza)
  //  op: fusion (suavidad de las uniones, 0.05-0.4, def 0.15), grosor (Z), detalle (calidad), material/color/tipo
  function _dPieza(pt, pz) {
    if (pz.ovalo) {
      const a = -(pz.angulo || 0) * Math.PI / 180, ca = Math.cos(a), sa = Math.sin(a);
      const dx = pt[0] - pz.ovalo[0], dy = pt[1] - pz.ovalo[1];
      const rx = Math.max(1e-3, pz.radios ? pz.radios[0] : pz.radio || 0.3), ry = Math.max(1e-3, pz.radios ? pz.radios[1] : pz.radio || 0.3);
      const qx = (dx * ca - dy * sa) / rx, qy = (dx * sa + dy * ca) / ry;
      return (Math.hypot(qx, qy) - 1) * Math.min(rx, ry);
    }
    const L = pz.tubo || pz.puntos || [], r0 = pz.radio ?? 0.1, r1 = pz.radioFin ?? r0;
    let best = 1e9;
    const nseg = Math.max(1, L.length - 1);
    for (let i = 0; i < L.length - 1; i++) {
      const a = L[i], b = L[i + 1], ex = b[0] - a[0], ey = b[1] - a[1], ll = ex * ex + ey * ey || 1e-9;
      const h = Math.max(0, Math.min(1, ((pt[0] - a[0]) * ex + (pt[1] - a[1]) * ey) / ll));
      const r = r0 + (r1 - r0) * ((i + h) / nseg);
      best = Math.min(best, Math.hypot(pt[0] - a[0] - ex * h, pt[1] - a[1] - ey * h) - r);
    }
    return best;
  }
  function _campo(pt, partes, k) {
    let d = 1e9;
    for (const pz of partes) {
      if (pz.resta) continue;
      const e = _dPieza(pt, pz);
      const h = Math.max(k - Math.abs(d - e), 0) / k;
      d = Math.min(d, e) - h * h * k * 0.25; // union suave
    }
    for (const pz of partes) if (pz.resta) d = Math.max(d, -_dPieza(pt, pz)); // RECORTE: abre huecos (entre patas, bajo la panza)
    return d;
  }
  function _contorno(partes, k, res, inset = 0) {
    let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
    for (const pz of partes) {
      if (pz.resta) continue;
      const pts = pz.ovalo ? [pz.ovalo] : (pz.tubo || pz.puntos || []);
      const m = pz.ovalo ? Math.max(...(pz.radios || [pz.radio || 0.3])) : Math.max(pz.radio ?? 0.1, pz.radioFin ?? 0);
      for (const q of pts) { x0 = Math.min(x0, q[0] - m); y0 = Math.min(y0, q[1] - m); x1 = Math.max(x1, q[0] + m); y1 = Math.max(y1, q[1] + m); }
    }
    const mg = k + 0.05; x0 -= mg; y0 -= mg; x1 += mg; y1 += mg;
    const h = Math.max(x1 - x0, y1 - y0) / res, nx = Math.ceil((x1 - x0) / h) + 1, ny = Math.ceil((y1 - y0) / h) + 1;
    const F = new Float32Array(nx * ny);
    for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) F[j * nx + i] = _campo([x0 + i * h, y0 + j * h], partes, k) + inset;
    const segs = [], key = (x, y) => Math.round(x * 1e5) + ',' + Math.round(y * 1e5);
    const lerp = (a, b, fa, fb) => a + (b - a) * (fa / (fa - fb));
    for (let j = 0; j < ny - 1; j++) for (let i = 0; i < nx - 1; i++) {
      const f = [F[j * nx + i], F[j * nx + i + 1], F[(j + 1) * nx + i + 1], F[(j + 1) * nx + i]];
      const X = x0 + i * h, Y = y0 + j * h, pts = [];
      const e = [[0, 1, X, Y, X + h, Y], [1, 2, X + h, Y, X + h, Y + h], [3, 2, X, Y + h, X + h, Y + h], [0, 3, X, Y, X, Y + h]];
      for (const [a, b, ax, ay, bx, by] of e) if ((f[a] < 0) !== (f[b] < 0)) pts.push(ax === bx ? [ax, lerp(ay, by, f[a], f[b])] : [lerp(ax, bx, f[a], f[b]), ay]);
      if (pts.length === 2) segs.push(pts);
      else if (pts.length === 4) { segs.push([pts[0], pts[1]]); segs.push([pts[2], pts[3]]); }
    }
    const mapa = new Map();
    segs.forEach((sg, i) => sg.forEach((q) => { const kk = key(q[0], q[1]); if (!mapa.has(kk)) mapa.set(kk, []); mapa.get(kk).push(i); }));
    const usado = new Uint8Array(segs.length); let mejor = [];
    for (let s0 = 0; s0 < segs.length; s0++) {
      if (usado[s0]) continue;
      usado[s0] = 1; const lazo = [segs[s0][0], segs[s0][1]]; let fin = segs[s0][1];
      for (let guard = 0; guard < segs.length; guard++) {
        const sig = (mapa.get(key(fin[0], fin[1])) || []).find((i) => !usado[i]);
        if (sig === undefined) break;
        usado[sig] = 1; const sg = segs[sig];
        fin = key(sg[0][0], sg[0][1]) === key(fin[0], fin[1]) ? sg[1] : sg[0]; lazo.push(fin);
      }
      if (lazo.length > mejor.length) mejor = lazo;
    }
    return mejor;
  }
  function siluetaPorPartes(partes, op = {}) {
    const k = Math.max(0.03, Math.min(0.5, op.fusion ?? 0.15));
    // el borde redondeado (bevel) engorda la silueta; se achica el contorno la mitad de ese engorde para que los huecos y las partes finas se mantengan
    const grosor = op.grosor ?? 0.6, red = Math.min(op.redondeo ?? Math.min(0.14, grosor * 0.25), grosor * 0.49);
    let c = _contorno(partes, k, op.detalle || 220, red * 0.85 * 0.5);
    if (c.length < 8) throw new Error('siluetaPorPartes: las piezas no forman un contorno (revisa posiciones y radios)');
    const paso = Math.max(1, Math.floor(c.length / 260));
    c = c.filter((_, i) => i % paso === 0);
    // alisado ligero para quitar escalones de la rejilla
    for (let it = 0; it < 2; it++) c = c.map((p, i) => { const a = c[(i + c.length - 1) % c.length], b = c[(i + 1) % c.length]; return [(a[0] + 2 * p[0] + b[0]) / 4, (a[1] + 2 * p[1] + b[1]) / 4]; });
    const o = Object.assign({}, op, { suave: false, redondeo: red });
    const m = cuerpoDePerfil(c, o);
    m.userData.contorno = c;
    return m;
  }


  // PATAS: devuelve las piezas (tubos verticales + recortes entre ellas) para usarlas dentro de siluetaPorPartes con ...S3D.patas({...}).
  //  op: xs (posiciones x de cada pata), arriba (y donde se unen al cuerpo), abajo (y del suelo, def 0), radio (def 0.25), hueco (separacion minima entre patas, def 0.32)
  //  Separa solo las patas que esten demasiado juntas y calcula los recortes: el modelo no hace esas cuentas.
  function patas(op = {}) {
    const r = Math.max(0.05, op.radio ?? 0.25), rf = op.radioFin ?? r * 0.92, hueco = Math.max(0.15, op.hueco ?? 0.32);
    const y0 = op.abajo ?? 0, y1 = op.arriba ?? y0 + 1.2, alto = Math.max(0.3, y1 - y0);
    const xs = (op.xs || [-0.6, -0.2, 0.4, 0.8]).slice().sort((a, b) => a - b);
    for (let i = 1; i < xs.length; i++) xs[i] = Math.max(xs[i], xs[i - 1] + 2 * r + hueco);   // nunca mas juntas que el hueco minimo
    const out = xs.map((x) => ({ tubo: [[x, y1], [x, y0 + r]], radio: r, radioFin: rf }));
    for (let i = 0; i < xs.length - 1; i++) {
      const g = xs[i + 1] - xs[i] - 2 * r;          // hueco libre entre los bordes de las dos patas
      out.push({ ovalo: [(xs[i] + xs[i + 1]) / 2, y0], radios: [Math.max(0.05, g / 2), alto * 0.92], resta: true });
    }
    return out;
  }

  // VOLUMEN 3D POR PARTES: elipsoides y tubos en 3D que se FUNDEN en un volumen suave (surface nets sobre un campo de distancias).
    //  partes: [{elip:[x,y,z], radios:[rx,ry,rz], angulo:grados(giro en X-Y)}, {tubo:[[x,y,z],...], radio:r, radioFin:r2}, ...]
    //  sim:true en una pieza la repite en el lado opuesto (z -> -z): orejas, colmillos, brazos. resta:true QUITA material (huecos, bocas).
    //  op: fusion (0.1-0.4, def 0.25), detalle (resolucion, def 64, max 110), material | color | tipo. X = hacia adelante, Y = arriba, Z = hacia la camara.
  function _d3(p, pz) {
    let x = p[0], y = p[1], z = p[2];
    if (pz.sim && z < 0) z = -z;                      // simetria en Z: una sola definicion sirve para los dos lados
    if (pz.elip) {
      const c = pz.elip, rr = pz.radios, a = -(pz.angulo || 0) * Math.PI / 180, ca = Math.cos(a), sa = Math.sin(a);
      const dx = x - c[0], dy = y - c[1], dz = z - c[2];
      const qx = (dx * ca - dy * sa) / rr[0], qy = (dx * sa + dy * ca) / rr[1], qz = dz / rr[2];
      return (Math.sqrt(qx * qx + qy * qy + qz * qz) - 1) * Math.min(rr[0], rr[1], rr[2]);
    }
    const L = pz.tubo, r0 = pz.radio ?? 0.1, r1 = pz.radioFin ?? r0, nseg = Math.max(1, L.length - 1);
    let best = 1e9;
    for (let i = 0; i < L.length - 1; i++) {
      const a = L[i], b = L[i + 1], ex = b[0] - a[0], ey = b[1] - a[1], ez = (b[2] || 0) - (a[2] || 0);
      const ll = ex * ex + ey * ey + ez * ez || 1e-9;
      const h = Math.max(0, Math.min(1, ((x - a[0]) * ex + (y - a[1]) * ey + (z - (a[2] || 0)) * ez) / ll));
      const r = r0 + (r1 - r0) * ((i + h) / nseg);
      best = Math.min(best, Math.hypot(x - a[0] - ex * h, y - a[1] - ey * h, z - (a[2] || 0) - ez * h) - r);
    }
    return best;
  }
  function _campo3(p, partes, k) {
    let d = 1e9;
    for (const pz of partes) {
      if (pz.resta) continue;
      const e = _d3(p, pz), h = Math.max(k - Math.abs(d - e), 0) / k;
      d = Math.min(d, e) - h * h * k * 0.25;
    }
    for (const pz of partes) if (pz.resta) d = Math.max(d, -_d3(p, pz));
    return d;
  }
  function volumenPorPartes(partes, op = {}) {
    const k = Math.max(0.05, Math.min(0.6, op.fusion ?? 0.25)), res = Math.min(110, op.detalle || 64);
    let b = [1e9, 1e9, 1e9, -1e9, -1e9, -1e9];
    for (const pz of partes) {
      if (pz.resta) continue;
      const pts = pz.elip ? [pz.elip] : pz.tubo, m = pz.elip ? Math.max(...pz.radios) : Math.max(pz.radio ?? 0.1, pz.radioFin ?? 0);
      for (const q of pts) for (const zz of (pz.sim ? [q[2] || 0, -(q[2] || 0)] : [q[2] || 0])) {
        b[0] = Math.min(b[0], q[0] - m); b[1] = Math.min(b[1], q[1] - m); b[2] = Math.min(b[2], zz - m);
        b[3] = Math.max(b[3], q[0] + m); b[4] = Math.max(b[4], q[1] + m); b[5] = Math.max(b[5], zz + m);
      }
    }
    const mg = k + 0.08; for (let i = 0; i < 3; i++) { b[i] -= mg; b[i + 3] += mg; }
    const h = Math.max(b[3] - b[0], b[4] - b[1], b[5] - b[2]) / res;
    const nx = Math.ceil((b[3] - b[0]) / h) + 1, ny = Math.ceil((b[4] - b[1]) / h) + 1, nz = Math.ceil((b[5] - b[2]) / h) + 1;
    const F = new Float32Array(nx * ny * nz), I = (i, j, kk) => (kk * ny + j) * nx + i;
    for (let kk = 0; kk < nz; kk++) for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) F[I(i, j, kk)] = _campo3([b[0] + i * h, b[1] + j * h, b[2] + kk * h], partes, k);
    const vid = new Int32Array((nx - 1) * (ny - 1) * (nz - 1)).fill(-1), V = [], cI = (i, j, kk) => (kk * (ny - 1) + j) * (nx - 1) + i;
    const cor = [[0,0,0],[1,0,0],[1,1,0],[0,1,0],[0,0,1],[1,0,1],[1,1,1],[0,1,1]];
    const ar = [[0,1],[1,2],[2,3],[3,0],[4,5],[5,6],[6,7],[7,4],[0,4],[1,5],[2,6],[3,7]];
    for (let kk = 0; kk < nz - 1; kk++) for (let j = 0; j < ny - 1; j++) for (let i = 0; i < nx - 1; i++) {
      const f = cor.map((c) => F[I(i + c[0], j + c[1], kk + c[2])]);
      let m = 0; for (let q = 0; q < 8; q++) if (f[q] < 0) m |= 1 << q;
      if (m === 0 || m === 255) continue;
      let sx = 0, sy = 0, sz = 0, n = 0;
      for (const [a, c] of ar) if ((f[a] < 0) !== (f[c] < 0)) {
        const t = f[a] / (f[a] - f[c]);
        sx += cor[a][0] + (cor[c][0] - cor[a][0]) * t; sy += cor[a][1] + (cor[c][1] - cor[a][1]) * t; sz += cor[a][2] + (cor[c][2] - cor[a][2]) * t; n++;
      }
      vid[cI(i, j, kk)] = V.length / 3;
      V.push(b[0] + (i + sx / n) * h, b[1] + (j + sy / n) * h, b[2] + (kk + sz / n) * h);
    }
    const idx = [];
    const quad = (a, c, d, e, flip) => { if ([a, c, d, e].some((v) => v < 0)) return; if (flip) idx.push(a, d, c, a, e, d); else idx.push(a, c, d, a, d, e); };
    for (let kk = 1; kk < nz - 1; kk++) for (let j = 1; j < ny - 1; j++) for (let i = 0; i < nx - 1; i++) {   // aristas en X
      const s0 = F[I(i, j, kk)] < 0, s1 = F[I(i + 1, j, kk)] < 0;
      if (s0 !== s1) quad(vid[cI(i, j - 1, kk - 1)], vid[cI(i, j, kk - 1)], vid[cI(i, j, kk)], vid[cI(i, j - 1, kk)], s1);
    }
    for (let kk = 1; kk < nz - 1; kk++) for (let j = 0; j < ny - 1; j++) for (let i = 1; i < nx - 1; i++) {   // aristas en Y
      const s0 = F[I(i, j, kk)] < 0, s1 = F[I(i, j + 1, kk)] < 0;
      if (s0 !== s1) quad(vid[cI(i - 1, j, kk - 1)], vid[cI(i - 1, j, kk)], vid[cI(i, j, kk)], vid[cI(i, j, kk - 1)], s1);
    }
    for (let kk = 0; kk < nz - 1; kk++) for (let j = 1; j < ny - 1; j++) for (let i = 1; i < nx - 1; i++) {   // aristas en Z
      const s0 = F[I(i, j, kk)] < 0, s1 = F[I(i, j, kk + 1)] < 0;
      if (s0 !== s1) quad(vid[cI(i - 1, j - 1, kk)], vid[cI(i, j - 1, kk)], vid[cI(i, j, kk)], vid[cI(i - 1, j, kk)], s1);
    }
    const N = new Float32Array(V.length), e = h * 0.6;
    for (let q = 0; q < V.length; q += 3) {   // normales suaves = gradiente del campo
      const p = [V[q], V[q + 1], V[q + 2]];
      const gx = _campo3([p[0] + e, p[1], p[2]], partes, k) - _campo3([p[0] - e, p[1], p[2]], partes, k);
      const gy = _campo3([p[0], p[1] + e, p[2]], partes, k) - _campo3([p[0], p[1] - e, p[2]], partes, k);
      const gz = _campo3([p[0], p[1], p[2] + e], partes, k) - _campo3([p[0], p[1], p[2] - e], partes, k);
      const l = Math.hypot(gx, gy, gz) || 1; N[q] = gx / l; N[q + 1] = gy / l; N[q + 2] = gz / l;
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(V, 3));
    geo.setAttribute('normal', new THREE.BufferAttribute(N, 3));
    geo.setIndex(idx);
    return _malla(geo, _mat(op, '#3fb6c9'));
  }

  // tubo por una curva [[x,y,z],...] con radio fijo o funcion radio(t) (t de 0 a 1); puntas cerradas
  function tubo(puntos, radio = 0.2, op = {}) {
    const curva = new THREE.CatmullRomCurve3(puntos.map(V), !!op.cerrado, 'centripetal');
    const N = op.largo || 120, R = op.lados || 32;
    const fr = curva.computeFrenetFrames(N, !!op.cerrado);
    const pos = [], idx = [];
    const rf = typeof radio === 'function' ? radio : () => radio;
    for (let i = 0; i <= N; i++) {
      const t = i / N, p = curva.getPointAt(t);
      let r = rf(t);
      if (!op.cerrado && op.puntas !== false) r *= Math.min(1, Math.sqrt(Math.min(t, 1 - t) * N / 3 + 0.05));
      for (let j = 0; j <= R; j++) {
        const a = (j / R) * Math.PI * 2;
        const d = fr.normals[i].clone().multiplyScalar(Math.cos(a)).addScaledVector(fr.binormals[i], Math.sin(a));
        pos.push(p.x + d.x * r, p.y + d.y * r, p.z + d.z * r);
      }
    }
    for (let i = 0; i < N; i++) for (let j = 0; j < R; j++) {
      const a = i * (R + 1) + j, b = a + R + 1;
      idx.push(a, b, a + 1, b, b + 1, a + 1);
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    geo.setIndex(idx);
    geo.computeVertexNormals();
    const m = _malla(geo, _mat(op, '#3fb6c9'));
    m.userData.curva = curva;
    return m;
  }
  // esfera (o elipsoide con escala [sx,sy,sz])
  function esfera(radio = 0.5, op = {}) {
    const m = _malla(new THREE.SphereGeometry(radio, op.lados || 48, op.anillos || 32), _mat(op, '#3fb6c9'));
    if (op.escala) m.scale.set(op.escala[0], op.escala[1], op.escala[2]);
    return m;
  }
  // ojo que mira hacia +Z (hacia la camara): blanco, iris, pupila y brillo
  function ojo(radio = 0.1, op = {}) {
    const g = new THREE.Group();
    const blanco = new THREE.Mesh(new THREE.SphereGeometry(radio, 32, 24), new THREE.MeshStandardMaterial({ color: '#ffffff', roughness: 0.2 }));
    const iris = new THREE.Mesh(new THREE.SphereGeometry(radio * 0.62, 32, 24), new THREE.MeshStandardMaterial({ color: op.iris || '#3a2a1a', roughness: 0.3 }));
    iris.position.z = radio * 0.5;
    const pupila = new THREE.Mesh(new THREE.SphereGeometry(radio * 0.36, 24, 16), new THREE.MeshStandardMaterial({ color: '#050505', roughness: 0.1 }));
    pupila.position.z = radio * 0.78;
    const brillo = new THREE.Mesh(new THREE.SphereGeometry(radio * 0.13, 12, 8), new THREE.MeshBasicMaterial({ color: '#ffffff' }));
    brillo.position.set(radio * 0.25, radio * 0.25, radio * 1.02);
    g.add(blanco, iris, pupila, brillo);
    g.traverse((o) => { if (o.isMesh) o.castShadow = true; });
    return g;
  }
  // aleta, ala, hoja u oreja: contorno plano [[x,y],...] con un poco de grosor
  function aleta(puntos, op = {}) {
    const pts = op.suave === false ? puntos : suavizar(puntos, 120);
    const shape = new THREE.Shape(pts.map((p) => new THREE.Vector2(p[0], p[1])));
    const g = op.grosor ?? 0.03;
    const geo = new THREE.ExtrudeGeometry(shape, { depth: g, bevelEnabled: true, bevelThickness: g * 0.5, bevelSize: g * 0.5, bevelSegments: 3, curveSegments: 1 });
    geo.translate(0, 0, -g / 2);
    const mat = _mat(op, '#ff7f6b');
    mat.side = THREE.DoubleSide;
    return _malla(geo, mat);
  }
  // puntos de una espiral en el plano X-Y (colas enrolladas, caracoles): centro [x,y], radio inicial, vueltas
  function espiral(centro = [0, 0], radio = 0.5, vueltas = 1.5, op = {}) {
    const n = op.puntos || 40, out = [], fin = op.radioFinal ?? radio * 0.15, ang0 = op.angulo || 0, sentido = op.sentido || 1;
    for (let i = 0; i <= n; i++) {
      const t = i / n, a = ang0 + sentido * t * vueltas * Math.PI * 2, r = radio + (fin - radio) * t;
      out.push([centro[0] + Math.cos(a) * r, centro[1] + Math.sin(a) * r, op.z || 0]);
    }
    return out;
  }
  // une 'hijo' a 'padre' en una posicion/rotacion LOCAL del padre (se mueven juntos)
  function pegar(padre, hijo, posicion = [0, 0, 0], rotacion = [0, 0, 0]) {
    padre.add(hijo);
    hijo.position.copy(V(posicion));
    hijo.rotation.set(rotacion[0] || 0, rotacion[1] || 0, rotacion[2] || 0);
    return hijo;
  }
  // baja o sube el objeto para que su punto mas bajo toque y = piso
  function apoyar(obj, piso = 0) {
    obj.updateMatrixWorld(true);
    const b = new THREE.Box3().setFromObject(obj);
    if (isFinite(b.min.y)) obj.position.y += piso - b.min.y;
    obj.updateMatrixWorld(true);
    return obj;
  }
  // pone la camara de frente al objeto (mirando a lo largo de -Z) para verlo entero con margen
  function encuadrar(camera, obj, margen = 1.3) {
    obj.updateMatrixWorld(true);
    const b = new THREE.Box3().setFromObject(obj), c = b.getCenter(new THREE.Vector3()), s = b.getSize(new THREE.Vector3());
    const vfov = THREE.MathUtils.degToRad(camera.fov), hfov = 2 * Math.atan(Math.tan(vfov / 2) * camera.aspect);
    const d = Math.max((s.y / 2) / Math.tan(vfov / 2), (s.x / 2) / Math.tan(hfov / 2)) * margen + s.z / 2;
    camera.position.set(c.x, c.y + s.y * 0.08, c.z + d);
    camera.lookAt(c);
    camera.userData.objetivo = c;
    return camera;
  }

  // ---------- gelatina: tiembla, se arrastra y se infla SIN separar piezas ----------
  // Deforma todas las mallas de 'obj' con un mismo campo en coordenadas del mundo: nada se despega.
  function gelatina(obj, op = {}) {
    const renderer = op.renderer || REG.renderer, camera = op.camera || REG.camera;
    const k = Math.max(20, Math.min(120, op.rigidez ?? 55)), c = Math.max(3, Math.min(10, op.amortiguacion ?? 5.5)), maxEst = op.estiramiento ?? 0.8; // rangos seguros: rigidez 20-120, amortiguacion 3-10
    obj.updateMatrixWorld(true);
    const caja = new THREE.Box3().setFromObject(obj), centro = caja.getCenter(new THREE.Vector3()), tamano = caja.getSize(new THREE.Vector3());
    const R = Math.max(tamano.x, tamano.y, tamano.z) * (op.alcance ?? 0.2);
    const mallas = [];
    obj.traverse((m) => {
      if (!m.isMesh || !m.geometry || !m.geometry.attributes.position) return;
      const g = m.geometry, p = g.attributes.position, n = p.count;
      const restoW = new Float32Array(n * 3), v = new THREE.Vector3();
      for (let i = 0; i < n; i++) { v.fromBufferAttribute(p, i).applyMatrix4(m.matrixWorld); restoW.set([v.x, v.y, v.z], i * 3); }
      mallas.push({ m, restoW, inv: new THREE.Matrix4().copy(m.matrixWorld).invert() });
    });
    const D = new THREE.Vector3(), Vel = new THREE.Vector3(), meta = new THREE.Vector3(), agarre = centro.clone();
    const est = { arrastrando: false, inflado: 0, metaInflado: 0, plano: new THREE.Plane(), toque: new THREE.Vector3() };
    const ray = new THREE.Raycaster(), ndc = new THREE.Vector2();
    function rayo(e) {
      const r = renderer.domElement.getBoundingClientRect();
      ndc.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
      ray.setFromCamera(ndc, camera);
    }
    if (op.arrastre !== false && renderer) {
      const dom = renderer.domElement;
      dom.style.touchAction = 'none';
      dom.addEventListener('pointerdown', (e) => {
        rayo(e);
        const hit = ray.intersectObject(obj, true)[0];
        if (!hit) return;
        est.arrastrando = true;
        agarre.copy(hit.point);
        est.plano.setFromNormalAndCoplanarPoint(camera.getWorldDirection(new THREE.Vector3()).negate(), hit.point);
        meta.set(0, 0, 0);
        dom.setPointerCapture(e.pointerId);
        dom.style.cursor = 'grabbing';
      });
      dom.addEventListener('pointermove', (e) => {
        if (!est.arrastrando) return;
        rayo(e);
        if (ray.ray.intersectPlane(est.plano, est.toque)) {
          meta.copy(est.toque).sub(agarre);
          if (meta.length() > R * maxEst * 2) meta.setLength(R * maxEst * 2);
        }
      });
      const soltar = () => { est.arrastrando = false; meta.set(0, 0, 0); dom.style.cursor = ''; };
      dom.addEventListener('pointerup', soltar);
      dom.addEventListener('pointercancel', soltar);
      if (op.inflar !== false) {
        dom.addEventListener('wheel', (e) => {
          e.preventDefault();
          est.metaInflado = Math.max(0, Math.min(op.inflarMax ?? 0.35, est.metaInflado - e.deltaY * 0.0006));
        }, { passive: false });
      }
    }
    const zonaInflado = op.zonaInflado ?? 0.5;
    const anclar = op.anclarBase !== false;   // altura relativa (0 abajo, 1 arriba) donde se infla (la panza)
    const w = new THREE.Vector3();
    const api = {
      estado: est,
      _paso(dt, t) {
        const sub = 3, h = dt / sub;
        for (let s = 0; s < sub; s++) {
          const ax = k * (meta.x - D.x) - c * Vel.x, ay = k * (meta.y - D.y) - c * Vel.y, az = k * (meta.z - D.z) - c * Vel.z;
          Vel.x += ax * h; Vel.y += ay * h; Vel.z += az * h;
          D.addScaledVector(Vel, h);
        }
        est.inflado += (est.metaInflado - est.inflado) * Math.min(1, dt * 6);
        const resp = (op.respiracion ?? 0.012) * Math.sin(t * 1.6);
        for (const it of mallas) {
          const p = it.m.geometry.attributes.position, n = p.count, rw = it.restoW;
          for (let i = 0; i < n; i++) {
            const x = rw[i * 3], y = rw[i * 3 + 1], z = rw[i * 3 + 2];
            const dx = x - agarre.x, dy = y - agarre.y, dz = z - agarre.z;
            const peso = Math.exp(-(dx * dx + dy * dy + dz * dz) / (2 * R * R));
            const hy = tamano.y > 0 ? (y - caja.min.y) / tamano.y : 0.5;
            const panza = Math.exp(-Math.pow((hy - zonaInflado) / 0.22, 2)) * est.inflado + resp;
            const f = (peso * 0.97 + 0.03) * (anclar ? Math.min(1, hy * 2.5) : 1);   // la base queda apoyada en la mesa
            w.set(x + D.x * f + (x - centro.x) * panza,
              y + D.y * f,
              z + D.z * f + (z - centro.z) * panza).applyMatrix4(it.inv);
            p.setXYZ(i, w.x, w.y, w.z);
          }
          p.needsUpdate = true;
          it.m.geometry.computeVertexNormals();
          it.m.geometry.computeBoundingSphere();
        }
      },
    };
    REG.gelatinas.push(api);
    return api;
  }

  // ---------- medidas (las usa el revisor de SovNode; tambien sirven para lecturas en pantalla) ----------
  function medir(obj = REG.root) {
    if (!obj) return null;
    obj.updateMatrixWorld(true);
    const b = new THREE.Box3().setFromObject(obj);
    if (!isFinite(b.min.x)) return { vacio: true };
    const s = b.getSize(new THREE.Vector3());
    // dimensiones PROPIAS del modelo (sin el giro de la pagina): si no, un tanque girado 30 grados parece mas ancho de lo que es
    let dimX = s.x, dimZ = s.z, dimY = s.y;
    try {
      const q = obj.quaternion.clone(); obj.quaternion.identity(); obj.updateMatrixWorld(true);
      const bl = new THREE.Box3().setFromObject(obj).getSize(new THREE.Vector3());
      dimX = bl.x; dimZ = bl.z; dimY = bl.y;
      obj.quaternion.copy(q); obj.updateMatrixWorld(true);
    } catch (e) {}
    const out = { alto: +s.y.toFixed(3), ancho: +s.x.toFixed(3), fondo: +s.z.toFixed(3),
      largoPropio: +Math.max(dimX, dimZ).toFixed(3), anchoPropio: +Math.min(dimX, dimZ).toFixed(3), altoPropio: +dimY.toFixed(3),
      altoSobreAncho: +(s.y / Math.max(1e-6, s.x)).toFixed(2), puntoMasBajo: +b.min.y.toFixed(3), piso: REG.piso };
    const cam = REG.camera;
    if (cam) {
      let x0 = 1, y0 = 1, x1 = -1, y1 = -1;
      const v = new THREE.Vector3();
      for (const X of [b.min.x, b.max.x]) for (const Y of [b.min.y, b.max.y]) for (const Z of [b.min.z, b.max.z]) {
        v.set(X, Y, Z).project(cam);
        x0 = Math.min(x0, v.x); x1 = Math.max(x1, v.x); y0 = Math.min(y0, v.y); y1 = Math.max(y1, v.y);
      }
      out.cortado = x0 < -1.001 || x1 > 1.001 || y0 < -1.001 || y1 > 1.001;
      const cx0 = Math.max(-1, x0), cx1 = Math.min(1, x1), cy0 = Math.max(-1, y0), cy1 = Math.min(1, y1);
      out.ocupaDelCuadro = +(Math.max(0, cx1 - cx0) * Math.max(0, cy1 - cy0) / 4).toFixed(2);
      out.rect = [(cx0 + 1) / 2, (1 - cy1) / 2, (cx1 - cx0) / 2, (cy1 - cy0) / 2];
    }
    // piezas sueltas: grupos de mallas cuyas cajas no se tocan
    const cajas = [];
    obj.traverse((m) => { if (m.isMesh && m.visible) cajas.push(new THREE.Box3().setFromObject(m).expandByScalar(Math.max(s.x, s.y, s.z) * 0.006)); });
    const grupo = cajas.map((_, i) => i);
    const raiz = (i) => (grupo[i] === i ? i : (grupo[i] = raiz(grupo[i])));
    for (let i = 0; i < cajas.length; i++) for (let j = i + 1; j < cajas.length; j++) if (cajas[i].intersectsBox(cajas[j])) grupo[raiz(i)] = raiz(j);
    out.piezas = cajas.length;
    out.piezasSueltas = Math.max(0, new Set(cajas.map((_, i) => raiz(i))).size - 1);
    out.reparadas = REG.reparadas || 0;
    // color medio del sujeto en pantalla (sin el fondo ni la mesa)
    try {
      const r = REG.renderer, cv = r.domElement, W = cv.width, H = cv.height, rc = out.rect;
      if (rc && W > 0) {
        const c2 = document.createElement('canvas');
        c2.width = W; c2.height = H;
        const g = c2.getContext('2d', { willReadFrequently: true });
        g.drawImage(cv, 0, 0);
        const todo = g.getImageData(0, 0, W, H).data;
        const fondo = REG.fondo ? [REG.fondo.r * 255, REG.fondo.g * 255, REG.fondo.b * 255] : null;
        let R = 0, G = 0, B = 0, n = 0;
        for (let iy = 0; iy < 30; iy++) for (let ix = 0; ix < 30; ix++) {
          const sx = Math.floor((rc[0] + rc[2] * (ix + 0.5) / 30) * W), sy = Math.floor((rc[1] + rc[3] * (iy + 0.5) / 30) * H);
          const o = (Math.min(H - 1, sy) * W + Math.min(W - 1, sx)) * 4, d = [todo[o], todo[o + 1], todo[o + 2]];
          const gris = Math.max(d[0], d[1], d[2]) - Math.min(d[0], d[1], d[2]) < 14 && d[0] > 185;   // mesa blanca/gris claro
          const esFondo = fondo && Math.abs(d[0] - fondo[0]) + Math.abs(d[1] - fondo[1]) + Math.abs(d[2] - fondo[2]) < 40;
          if (gris || esFondo) continue;
          R += d[0]; G += d[1]; B += d[2]; n++;
        }
        if (n > 10) out.colorMedio = '#' + [R, G, B].map((x) => Math.round(x / n).toString(16).padStart(2, '0')).join('');
      }
    } catch (e) { /* sin lectura de pixeles */ }
    return out;
  }



  // ---------- loft: cascos, chasis, torretas y fuselajes por SECCIONES ----------
  // secciones: [{x, y, ancho, alto, forma}, ...] de atras hacia adelante (x creciente). Cada seccion es un corte transversal (plano Y-Z):
  //   x = posicion a lo largo, y = altura del CENTRO del corte, ancho (en Z), alto (en Y), forma = cuan cuadrada es (2 = ovalo, 3 = redondeada,
  //   5 = caja con esquinas suaves, 10 = casi caja). Entre secciones se interpola en linea recta: donde dos secciones cambian de golpe queda
  //   una ARISTA viva (placa inclinada, quiebre de la proa). Con op.suave:true las uniones se redondean. Los extremos se cierran solos.
  //   op: pasos (divisiones entre secciones, def 4), lados (puntos por corte, def 56), material | color | tipo

  // ---------- CUERPO DESDE SILUETAS (como un plano tecnico): perfil de LADO + planta vista desde ARRIBA -> volumen 3D ----------
  // S3D.desdeSiluetas({lado, bajo, arriba, forma, material}). Cada silueta es una lista de puntos [x, valor] de la cola a la nariz (nariz hacia +X):
  //   lado   = borde de ARRIBA visto de lado (altura del techo en cada x)
  //   bajo   = borde de ABAJO visto de lado (panza/quilla); si falta, la panza es plana en y=0
  //   arriba = MEDIO ancho visto desde arriba (de la linea central al borde) en cada x
  //   forma  = que tan cuadrada es la seccion: 2 ovalo, 3 redondeada, 6+ caja; numero o lista [[x, forma], ...]
  function _curva(pts, suave = true) {
    const P = (pts || []).map((q) => [+q[0], +q[1]]).sort((a, b) => a[0] - b[0]);
    const n = P.length;
    if (!n) return () => 0;
    if (n === 1) return () => P[0][1];
    const h = [], d = [];
    for (let i = 0; i < n - 1; i++) { h.push(Math.max(1e-6, P[i + 1][0] - P[i][0])); d.push((P[i + 1][1] - P[i][1]) / h[i]); }
    const m = new Array(n).fill(0);
    m[0] = d[0]; m[n - 1] = d[n - 2];
    for (let i = 1; i < n - 1; i++) {     // tangentes que no se pasan de los puntos (curva monotona por tramos)
      if (d[i - 1] * d[i] <= 0) m[i] = 0;
      else { const w1 = 2 * h[i] + h[i - 1], w2 = h[i] + 2 * h[i - 1]; m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i]); }
    }
    return (x) => {
      if (x <= P[0][0]) return P[0][1];
      if (x >= P[n - 1][0]) return P[n - 1][1];
      let i = 0; while (i < n - 2 && x > P[i + 1][0]) i++;
      const t = (x - P[i][0]) / h[i];
      if (!suave) return P[i][1] + (P[i + 1][1] - P[i][1]) * t;
      const t2 = t * t, t3 = t2 * t;
      return (2 * t3 - 3 * t2 + 1) * P[i][1] + (t3 - 2 * t2 + t) * h[i] * m[i] + (-2 * t3 + 3 * t2) * P[i + 1][1] + (t3 - t2) * h[i] * m[i + 1];
    };
  }
  function desdeSiluetas(op = {}) {
    if (!op.lado || !op.arriba) throw new Error('desdeSiluetas: faltan las siluetas "lado" y "arriba"');
    const suave = op.suave !== false;
    const fTop = _curva(op.lado, suave), fBot = op.bajo ? _curva(op.bajo, suave) : () => 0, fAn = _curva(op.arriba, suave);
    const fForma = Array.isArray(op.forma) ? _curva(op.forma, false) : () => (op.forma ?? 2.6);
    const xs = [...op.lado, ...op.arriba].map((q) => +q[0]);
    const x0 = Math.min(...xs), x1 = Math.max(...xs);
    const N = op.pasos || 64, lados = op.lados || 48;
    const pos = [], idx = [];
    const anillo = (x, y, a, hh, n) => {
      for (let i = 0; i < lados; i++) {
        const t = (i / lados) * Math.PI * 2, c = Math.cos(t), sn = Math.sin(t);
        pos.push(x, y + Math.sign(sn) * Math.pow(Math.abs(sn), 2 / n) * hh, Math.sign(c) * Math.pow(Math.abs(c), 2 / n) * a);
      }
    };
    const secs = [];
    for (let k = 0; k <= N; k++) {
      const x = x0 + (x1 - x0) * (1 - Math.cos(Math.PI * k / N)) / 2;   // mas secciones cerca de la nariz y la cola
      let top = fTop(x), bot = fBot(x); if (top < bot) [top, bot] = [bot, top];
      const sec = { x, y: (top + bot) / 2, hh: Math.max(0.003, (top - bot) / 2), a: Math.max(0.003, fAn(x)), n: Math.max(2, fForma(x)) };
      secs.push(sec); anillo(sec.x, sec.y, sec.a, sec.hh, sec.n);
    }
    for (let k = 0; k < N; k++) for (let j = 0; j < lados; j++) {   // vertices compartidos: superficie continua y lisa
      const a = k * lados + j, b = k * lados + (j + 1) % lados, c = a + lados, d = b + lados;
      idx.push(a, c, b, b, c, d);
    }
    for (const [sec, flip] of [[secs[0], true], [secs[N], false]]) {   // tapas
      const base = pos.length / 3; anillo(sec.x, sec.y, sec.a, sec.hh, sec.n); pos.push(sec.x, sec.y, 0);
      const cen = base + lados;
      for (let j = 0; j < lados; j++) { const a = base + j, b = base + (j + 1) % lados; if (flip) idx.push(cen, a, b); else idx.push(cen, b, a); }
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    geo.setIndex(idx);
    geo.computeVertexNormals();
    return _malla(geo, op.material || material(op.tipo || 'pintura', op.color || '#9aa3ad'));
  }

  function loft(secciones, op = {}) {
    const S = secciones.map((q) => ({ x: q.x, y: q.y ?? 0, a: Math.max(0.01, q.ancho ?? 1), h: Math.max(0.01, q.alto ?? 1), n: Math.max(2, q.forma ?? 4) }));
    if (S.length < 2) throw new Error('loft: hacen falta al menos 2 secciones');
    S.sort((p, q) => p.x - q.x);
    const lados = op.lados || 56, pasos = op.pasos || 4;
    const pos = [], idx = [];
    const anillo = (x, y, a, h, n, out) => {
      for (let i = 0; i < lados; i++) {
        const t = (i / lados) * Math.PI * 2, c = Math.cos(t), sn = Math.sin(t);
        out.push(x, y + Math.sign(sn) * Math.pow(Math.abs(sn), 2 / n) * h / 2, Math.sign(c) * Math.pow(Math.abs(c), 2 / n) * a / 2);
      }
    };
    const mix = (u, v, t) => u + (v - u) * t;
    const interp = (i, t) => {   // linea recta, o suavizada con Catmull-Rom si op.suave
      const A = S[i], B = S[i + 1];
      if (!op.suave) return { x: mix(A.x, B.x, t), y: mix(A.y, B.y, t), a: mix(A.a, B.a, t), h: mix(A.h, B.h, t), n: mix(A.n, B.n, t) };
      const P = S[Math.max(0, i - 1)], Q = S[Math.min(S.length - 1, i + 2)], cr = (k) => { const p0 = P[k], p1 = A[k], p2 = B[k], p3 = Q[k];
        return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t * t * t); };
      return { x: mix(A.x, B.x, t), y: cr('y'), a: Math.max(0.01, cr('a')), h: Math.max(0.01, cr('h')), n: Math.max(2, mix(A.n, B.n, t)) };
    };
    for (let i = 0; i < S.length - 1; i++) {   // cada tramo con sus propios vertices: las aristas entre tramos quedan vivas
      const base = pos.length / 3;
      for (let k = 0; k <= pasos; k++) { const r = interp(i, k / pasos); anillo(r.x, r.y, r.a, r.h, r.n, pos); }
      for (let k = 0; k < pasos; k++) for (let j = 0; j < lados; j++) {
        const a = base + k * lados + j, b = base + k * lados + (j + 1) % lados, c = a + lados, d = b + lados;
        idx.push(a, c, b, b, c, d);   // sentido de giro hacia AFUERA (con el otro orden el casco se veia hueco)
      }
    }
    for (const [sec, flip] of [[S[0], true], [S[S.length - 1], false]]) {   // tapas
      const base = pos.length / 3; anillo(sec.x, sec.y, sec.a, sec.h, sec.n, pos); pos.push(sec.x, sec.y, 0);
      const cen = base + lados;
      for (let j = 0; j < lados; j++) { const a = base + j, b = base + (j + 1) % lados; if (flip) idx.push(cen, a, b); else idx.push(cen, b, a); }
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    geo.setIndex(idx);
    geo.computeVertexNormals();
    return _malla(geo, _mat(op, '#6b7a4a'));
  }


  // ---------- DETALLES listos (la estructura fina que hace reconocible un objeto duro) ----------
  const _met = (c) => new THREE.MeshStandardMaterial({ color: c, roughness: 0.45, metalness: 0.7 });
  const _grupo = (...ms) => { const g = new THREE.Group(); ms.forEach((m) => { m.traverse && m.traverse((o) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } }); g.add(m); }); return g; };
  // escotilla(radio): anillo, tapa levemente abombada y manija; apunta hacia +Y
  function escotilla(r = 0.12, op = {}) {
    const mt = op.material || _met('#3a3f36');
    const aro = new THREE.Mesh(new THREE.TorusGeometry(r, r * 0.16, 10, 36), mt); aro.rotation.x = Math.PI / 2; aro.position.y = r * 0.1;
    const tapa = new THREE.Mesh(new THREE.SphereGeometry(r * 0.96, 32, 10, 0, Math.PI * 2, 0, Math.PI / 5), mt); tapa.scale.y = 1.4; tapa.position.y = r * 0.05;
    const man = new THREE.Mesh(new THREE.TorusGeometry(r * 0.3, r * 0.06, 8, 16, Math.PI), _met('#1f221c')); man.position.y = r * 0.3;
    return _grupo(aro, tapa, man);
  }
  // rejilla(ancho X, fondo Z, {barras}): rejilla de ventilacion plana (cubierta de motor), mira hacia +Y
  function rejilla(w = 0.4, d = 0.3, op = {}) {
    const n = op.barras ?? Math.max(3, Math.round(w / 0.06)), g = new THREE.Group();
    const fondo = new THREE.Mesh(new THREE.BoxGeometry(w, 0.012, d), new THREE.MeshStandardMaterial({ color: '#0e0f0c', roughness: 0.9 })); g.add(fondo);
    for (let i = 0; i < n; i++) { const b = new THREE.Mesh(new THREE.BoxGeometry(w * 0.7 / n, 0.026, d * 0.92), _met('#2d3029')); b.position.x = -w * 0.35 + (i + 0.5) * (w * 0.7 / n) * 1 + (w * 0.0); b.position.x = -w / 2 + w * 0.08 + i * (w * 0.84 / Math.max(1, n - 1)); b.position.y = 0.01; g.add(b); }
    return _grupo(g);
  }
  // faro(radio): carcasa cilindrica y lente brillante; mira hacia +X
  function faro(r = 0.05, op = {}) {
    const car = cilindro(r, r * 1.1, { eje: 'x', material: _met('#2a2d27') });
    const len = new THREE.Mesh(new THREE.SphereGeometry(r * 0.85, 16, 12), new THREE.MeshStandardMaterial({ color: op.color || '#fff2c4', emissive: op.color || '#ffe9a0', emissiveIntensity: 0.9, roughness: 0.2 }));
    len.position.x = r * 0.5; len.scale.x = 0.5;
    return _grupo(car, len);
  }
  // antena(alto): mastil delgado con base, apunta hacia +Y
  function antena(alto = 0.8, op = {}) {
    const base = cilindro(0.035, 0.05, { eje: 'y', material: _met('#2a2d27') }); base.position.y = 0.025;
    const mastil = cilindro(0.008, alto, { eje: 'y', radioFin: 0.004, material: _met('#15160f') }); mastil.position.y = alto / 2 + 0.05;
    return _grupo(base, mastil);
  }
  // manija(largo): asa de puerta o caja (dos soportes y una barra), mira hacia +Z
  function manija(largo = 0.14, op = {}) {
    const mt = _met('#8a8d86'), barra = cilindro(0.008, largo, { eje: 'x', material: mt }); barra.position.z = 0.03;
    const a = cilindro(0.008, 0.03, { eje: 'z', material: mt }); a.position.set(-largo / 2, 0, 0.015);
    const b = cilindro(0.008, 0.03, { eje: 'z', material: mt }); b.position.set(largo / 2, 0, 0.015);
    return _grupo(barra, a, b);
  }


  // ---------- ALA / ALETA: superficie delgada con perfil, ya en pareja simetrica (la parte que a los modelos les sale mal a mano) ----------
  // S3D.ala({x, y, envergadura, raiz, punta, barrido, grosor, diedro, vertical, material}) -> grupo. El eje X es el largo (la nariz va hacia +X).
  //  x,y = donde nace (borde de ataque en la raiz = x + raiz/2); envergadura = punta a punta (las dos alas); raiz/punta = cuerda en el fuselaje / en la punta;
  //  barrido = cuanto se retrasa la punta hacia atras (-X); grosor = grosor maximo en la raiz; diedro = subida de la punta (0.05 = suave).
  //  vertical:true -> UNA sola aleta de cola que sube desde y (envergadura = altura).
  function ala(op = {}) {
    const E = op.envergadura ?? 2, raiz = op.raiz ?? 0.8, punta = op.punta ?? 0.25, barrido = op.barrido ?? 0.6;
    const gr = op.grosor ?? Math.max(0.03, raiz * 0.09), dh = op.diedro ?? 0.04, vert = !!op.vertical;
    const mat = op.material || new THREE.MeshStandardMaterial({ color: '#c8ccd2', roughness: 0.5, metalness: 0.4 });
    const NS = 8, NC = 10, semi = vert ? E : E / 2;
    const lado = (sg) => {
      const pos = [], idx = [];
      const punto = (s, c, cara) => {          // s: 0 raiz -> 1 punta ; c: 0 borde de ataque -> 1 salida ; cara: +1 arriba, -1 abajo
        const cuerda = raiz + (punta - raiz) * s, le = raiz / 2 - barrido * s;   // borde de ataque (x relativo)
        const x = le - cuerda * c, u = c;
        const perfil = Math.sqrt(Math.max(0, 4 * u * (1 - u))) * (1 - 0.65 * s);     // lente: fino en los bordes, mas grueso al centro y menos hacia la punta
        const z = semi * s, y = (vert ? 0 : Math.tan(dh) * z) + cara * 0.5 * gr * perfil;
        return vert ? [x, z, sg * y] : [x, y, sg * z];
      };
      const id = (s, c, cara) => (cara > 0 ? 0 : (NS + 1) * (NC + 1)) + s * (NC + 1) + c;
      for (const cara of [1, -1]) for (let i = 0; i <= NS; i++) for (let j = 0; j <= NC; j++) pos.push(...punto(i / NS, j / NC, cara));
      for (let i = 0; i < NS; i++) for (let j = 0; j < NC; j++) {
        const a = id(i, j, 1), b = id(i + 1, j, 1), c = id(i, j + 1, 1), d = id(i + 1, j + 1, 1);
        const a2 = id(i, j, -1), b2 = id(i + 1, j, -1), c2 = id(i, j + 1, -1), d2 = id(i + 1, j + 1, -1);
        if ((sg > 0) !== vert) { idx.push(a, c, b, b, c, d, a2, b2, c2, b2, d2, c2); }
        else { idx.push(a, b, c, b, d, c, a2, c2, b2, b2, c2, d2); }
      }
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
      g.setIndex(idx); g.computeVertexNormals();
      const m = new THREE.Mesh(g, mat); m.castShadow = true; m.receiveShadow = true; return m;
    };
    const grupo = new THREE.Group();
    grupo.add(lado(1)); if (!vert) grupo.add(lado(-1));
    grupo.position.set(op.x ?? 0, op.y ?? 0, op.z ?? 0);
    return grupo;
  }


  // ---------- VISTAS FIJAS (las usa "Ojos" para mirar el modelo desde varios angulos; tambien sirven para botones de vista) ----------
  // vista('3/4' | 'lado' | 'arriba' | 'frente'): congela el giro, endereza el modelo y pone la camara. Devuelve true si pudo.
  function vista(nombre) {
    const obj = REG.root, cam = REG.camera;
    if (!obj || !cam) return false;
    REG.congelado = true;
    obj.updateMatrixWorld(true);
    const c0 = new THREE.Box3().setFromObject(obj).getCenter(new THREE.Vector3());
    if (obj.rotation.y) {            // volver al giro de fabrica sin mover el centro
      obj.rotation.y = 0; obj.updateMatrixWorld(true);
      const c1 = new THREE.Box3().setFromObject(obj).getCenter(new THREE.Vector3());
      obj.position.x += c0.x - c1.x; obj.position.z += c0.z - c1.z; obj.updateMatrixWorld(true);
    }
    const b = new THREE.Box3().setFromObject(obj), t = b.getCenter(new THREE.Vector3()), tam = b.getSize(new THREE.Vector3());
    const grande = Math.max(tam.x, tam.y, tam.z);
    const fov = (cam.fov || 45) * Math.PI / 180;
    const r = Math.max(1, (grande / 2) / Math.tan(fov / 2) * 1.35);
    const V = { '3/4': [35, 24], 'lado': [0, 6], 'arriba': [0, 84], 'frente': [90, 6] }[nombre] || [35, 24];
    const az = V[0] * Math.PI / 180, el = V[1] * Math.PI / 180;
    cam.position.set(t.x + r * Math.cos(el) * Math.sin(az), t.y + r * Math.sin(el), t.z + r * Math.cos(el) * Math.cos(az));
    cam.userData.objetivo = t.clone();
    cam.up.set(0, 1, 0); cam.lookAt(t); cam.updateProjectionMatrix();
    return true;
  }

  // sobre(hijo, base, x, z, {hundir}): apoya `hijo` (cabina, antena, caja...) sobre la superficie REAL de `base`; el CENTRO de `hijo` queda en (x, z) y su parte baja toca la superficie.
  // Llamalo con los dos ya agregados al mismo grupo. Devuelve la altura (y) de la superficie.
  function sobre(hijo, base, x, z, op = {}) {
    base.updateMatrixWorld(true);
    const rc = new THREE.Raycaster(new THREE.Vector3(x, 1e3, z), new THREE.Vector3(0, -1, 0));
    const hits = rc.intersectObject(base, true);
    if (!hits.length) return null;
    const yTope = hits[0].point.y;
    // el CENTRO real de la pieza (su caja) queda en (x, z) aunque la pieza se haya construido con coordenadas absolutas (ej. un loft con x de 0.2 a 0.7)
    hijo.updateMatrixWorld(true);
    let bx = new THREE.Box3().setFromObject(hijo), c = bx.getCenter(new THREE.Vector3());
    hijo.position.x += x - c.x; hijo.position.z += z - c.z;
    hijo.updateMatrixWorld(true);
    bx = new THREE.Box3().setFromObject(hijo);
    hijo.position.y += (yTope - (op.hundir ?? 0.015)) - bx.min.y;
    hijo.updateMatrixWorld(true);
    return yTope;
  }


  // ---------- SOMBRA DE CONTACTO: una mancha suave y oscura bajo el modelo (como oclusion ambiental) para que "pese" y se asiente en la mesa ----------
  // Se pone sola en E.encuadrar(). Sigue el giro del modelo. Se apaga con window.__S3D_SIN_SOMBRA = true o root.userData.sinSombra = true.
  function sombraContacto(obj, mesa) {
    if (!obj || !REG.scene || (obj.userData && obj.userData.sinSombra)) return null;
    const q0 = obj.quaternion.clone(); obj.quaternion.identity(); obj.updateMatrixWorld(true);
    const bt = new THREE.Box3().setFromObject(obj), tt = bt.getSize(new THREE.Vector3());
    // la mancha solo cubre la HUELLA: las piezas de la parte baja (30% de la altura). Un rotor o un ala alta no hacen sombra de contacto.
    const b = new THREE.Box3();
    obj.traverse((m) => { if (m.isMesh && m.visible && m.geometry) { const mb = new THREE.Box3().setFromObject(m); if (isFinite(mb.min.y) && mb.min.y < bt.min.y + 0.3 * tt.y) b.union(mb); } });
    if (!isFinite(b.min.x)) b.copy(bt);
    const c = b.getCenter(new THREE.Vector3()), t = b.getSize(new THREE.Vector3());
    obj.quaternion.copy(q0); obj.updateMatrixWorld(true);
    if (!isFinite(t.x) || t.x <= 0 || t.z <= 0) return null;
    if (REG.sombra) { REG.scene.remove(REG.sombra); REG.sombra.geometry.dispose(); }
    const cv = document.createElement('canvas'); cv.width = cv.height = 128;
    const g = cv.getContext('2d'), gr = g.createRadialGradient(64, 64, 8, 64, 64, 62);
    gr.addColorStop(0, 'rgba(0,0,0,0.85)'); gr.addColorStop(0.45, 'rgba(0,0,0,0.45)'); gr.addColorStop(1, 'rgba(0,0,0,0)');
    g.fillStyle = gr; g.fillRect(0, 0, 128, 128);
    const tx = new THREE.CanvasTexture(cv);
    const m = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: tx, transparent: true, depthWrite: false, opacity: 0.5 }));
    m.rotation.x = -Math.PI / 2; m.scale.set(t.x * 1.15, t.z * 1.2, 1);
    const pivote = new THREE.Group(); pivote.position.set(c.x, bt.min.y + 0.006, c.z); pivote.add(m); pivote.userData.sombra = true;
    m.renderOrder = -1; m.castShadow = false; m.receiveShadow = false;
    REG.scene.add(pivote); REG.sombra = pivote;
    if (!REG._sombraLoop) { REG._sombraLoop = true; (REG.extra = REG.extra || []).push(() => { if (REG.sombra && REG.root) REG.sombra.rotation.y = REG.root.rotation.y; }); }
    pivote.rotation.y = obj.rotation.y;
    return pivote;
  }

  // ---------- UNIR SUELTOS: un grupo de piezas que no toca al cuerpo (ej. aleta + rotor de cola a metros del boom) se mueve hasta tocarlo ----------
  // Piezas = hijos del grupo del modelo; dos piezas se "tocan" si sus cajas estan a menos de 1% del tamano. El grupo principal es el de mayor volumen.
  // Solo se mueve si el hueco es menor al 50% del tamano del modelo. Se apaga con pieza.userData.flotar = true. seco = true: solo informa.
  function unirSueltos(root = REG.root, seco = false) {
    if (!root || (root.userData && root.userData.flotar)) return [];
    root.updateMatrixWorld(true);
    let nodo = root;
    while (nodo.children.length === 1 && !nodo.children[0].isMesh) nodo = nodo.children[0];
    const pz = [];
    for (const h of nodo.children) {
      if (!h.visible || (h.userData && h.userData.flotar)) continue;
      const bb = new THREE.Box3().setFromObject(h);
      if (isFinite(bb.min.x) && !bb.isEmpty()) pz.push({ h, bb });
    }
    if (pz.length < 2) return [];
    const tot = new THREE.Box3(); pz.forEach((p) => tot.union(p.bb));
    const T = tot.getSize(new THREE.Vector3()), G = Math.max(T.x, T.y, T.z) || 1, tol = G * 0.01;
    const eje = (x, y, k) => Math.max(0, x.min[k] - y.max[k], y.min[k] - x.max[k]);
    const gap = (x, y) => Math.hypot(eje(x, y, 'x'), eje(x, y, 'y'), eje(x, y, 'z'));
    const vol = (bb) => { const t = bb.getSize(new THREE.Vector3()); return Math.max(t.x, 1e-6) * Math.max(t.y, 1e-6) * Math.max(t.z, 1e-6); };
    const padre = pz.map((_, k) => k), raiz = (k) => (padre[k] === k ? k : (padre[k] = raiz(padre[k])));
    for (let a = 0; a < pz.length; a++) for (let c = a + 1; c < pz.length; c++) if (gap(pz[a].bb, pz[c].bb) <= tol) padre[raiz(a)] = raiz(c);
    const gr = new Map(); pz.forEach((p, k) => { const r = raiz(k); if (!gr.has(r)) gr.set(r, []); gr.get(r).push(k); });
    if (gr.size < 2) return [];
    const volG = (ks) => ks.reduce((t, k) => t + vol(pz[k].bb), 0);
    const lista = [...gr.values()].sort((a, b) => volG(b) - volG(a)), principal = lista[0], hechos = [];
    for (const ks of lista.slice(1)) {
      let mejor = null;
      ks.forEach((k) => principal.forEach((q) => { const g = gap(pz[k].bb, pz[q].bb); if (!mejor || g < mejor.g) mejor = { g, k, q }; }));
      if (!mejor || mejor.g > G * 0.5) continue;
      const A = pz[mejor.k].bb, B = pz[mejor.q].bb, d = new THREE.Vector3(), solape = tol * 0.5;
      for (const k of ['x', 'y', 'z']) {
        const sep = eje(A, B, k);
        if (sep > 0) d[k] = (A.min[k] > B.max[k] ? -1 : 1) * (sep + solape);   // se acerca solo en los ejes donde estan separadas
      }
      const bbG = new THREE.Box3(); ks.forEach((k) => bbG.union(pz[k].bb));
      hechos.push({ piezas: ks.length, mover: [d.x, d.y, d.z].map((q) => +q.toFixed(3)), hueco: +mejor.g.toFixed(3), centro: bbG.getCenter(new THREE.Vector3()).toArray().map((q) => +q.toFixed(2)), tam: bbG.getSize(new THREE.Vector3()).toArray().map((q) => +q.toFixed(2)) });
      if (seco) continue;
      for (const k of ks) {
        const h = pz[k].h, w = new THREE.Vector3(); h.getWorldPosition(w); w.add(d);
        if (h.parent) { h.parent.updateMatrixWorld(true); h.parent.worldToLocal(w); }
        h.position.copy(w); h.updateMatrixWorld(true);
        pz[k].bb = new THREE.Box3().setFromObject(h);
      }
    }
    if (!seco && hechos.length) { const r = (REG.reparoAplicado = REG.reparoAplicado || { movidos: [], tamano: +G.toFixed(3) }); r.unidos = (r.unidos || []).concat(hechos); }
    return hechos;
  }

  // reparar = gravedad (lo que flota baja) + unir sueltos (lo que esta desconectado se acerca) + gravedad otra vez si se movio algo
  function reparar(root = REG.root, seco = false) {
    if (seco) return _gravedad(root, true);
    let n = _gravedad(root, false);
    const u = unirSueltos(root, false);
    if (u.length) n += u.length + _gravedad(root, false);
    return n;
  }

  // ---------- MONTAR: pegar una pieza a otra POR NOMBRE DE LUGAR (sin inventar coordenadas): 'tope' | 'frente' | 'atras' | 'izq' | 'der' ----------
  // montar(pieza, cuerpo, 'tope', {dx, dz, hundir})   -> sobre la superficie de arriba (rayo hacia abajo) en (centro del cuerpo + dx, + dz)
  // montar(pieza, cuerpo, 'frente', {dy, dz, hundir}) -> sale del frente (+x) del cuerpo, a media altura (+dy), centrada en z (+dz); 'atras' = -x
  // montar(pieza, cuerpo, 'abajo', {dx, dz, hundir}) -> cuelga bajo el vientre del cuerpo (patines, tren de aterrizaje); lo de abajo queda a ras del fondo
  // montar(pieza, cuerpo, 'izq'|'der', {dx, dy, hundir}) -> sale del costado (izq = -z, der = +z), a media altura (+dy)
  // La pieza queda ENTERRADA 'hundir' dentro del cuerpo (defecto: 3% del tamano del cuerpo): asi nunca queda flotando. Devuelve la pieza.
  function montar(pieza, cuerpo, lugar = 'tope', op = {}) {
    if (!pieza || !cuerpo) return pieza;
    if (!pieza.parent) (cuerpo.parent || REG.root || cuerpo).add(pieza);
    cuerpo.updateMatrixWorld(true); pieza.updateMatrixWorld(true);
    const cb = new THREE.Box3().setFromObject(cuerpo), cs = cb.getSize(new THREE.Vector3()), cc = cb.getCenter(new THREE.Vector3());
    const hund = op.hundir ?? Math.max(cs.x, cs.y, cs.z) * 0.03, dx = op.dx ?? 0, dy = op.dy ?? 0, dz = op.dz ?? 0;
    if (lugar === 'tope') { sobre(pieza, cuerpo, cc.x + dx, cc.z + dz, { hundir: hund }); return pieza; }
    let pb = new THREE.Box3().setFromObject(pieza), pc = pb.getCenter(new THREE.Vector3());
    const mover = (vx, vy, vz) => { pieza.position.x += vx; pieza.position.y += vy; pieza.position.z += vz; pieza.updateMatrixWorld(true); };
    if (lugar === 'frente') mover(cb.max.x - hund - pb.min.x, cc.y + dy - pc.y, cc.z + dz - pc.z);
    else if (lugar === 'atras') mover(cb.min.x + hund - pb.max.x, cc.y + dy - pc.y, cc.z + dz - pc.z);
    else if (lugar === 'abajo') mover(cc.x + dx - pc.x, cb.min.y + hund - pb.max.y, cc.z + dz - pc.z);
    else if (lugar === 'der') mover(cc.x + dx - pc.x, cc.y + dy - pc.y, cb.max.z - hund - pb.min.z);
    else if (lugar === 'izq') mover(cc.x + dx - pc.x, cc.y + dy - pc.y, cb.min.z + hund - pb.max.z);
    return pieza;
  }


  // ---------- CARENADO: pieza de transicion que une dos partes (base de la cabina, raiz del ala, aro de la torreta) ----------
  // carenado(base, x, z, {largo, ancho, alto, material, hundir}) -> ovoide liso que nace de la superficie de 'base' en (x, z) y sube suavemente.
  // Se pone ANTES o debajo de la pieza que remata (cabina, torreta, ala): esconde la costura y quita el aspecto de "pieza clavada".
  function carenado(base, x, z, op = {}) {
    const L = op.largo ?? 0.8, A = op.ancho ?? 0.5, H = op.alto ?? 0.2;
    const geo = new THREE.SphereGeometry(0.5, 48, 24);
    const m = _malla(geo, op.material || _mat(op, '#6b7a4a'));
    m.scale.set(L, H * 2, A);
    if (op.giro) m.rotation.y = op.giro;
    m.updateMatrixWorld(true);
    const y = sobre(m, base, x, z, { hundir: op.hundir ?? H });   // la mitad de abajo queda dentro de la superficie
    if (y === null) return null;
    (base.parent || REG.root || base).add(m);
    return m;
  }


  // ---------- GRAVEDAD REPARADORA: lo que quedo flotando encima de otra pieza cae hasta apoyarse (gratis, sin llamada al modelo) ----------
  // Se aplica sola al hacer E.encuadrar(). Cada PIEZA (cada cosa que se agrego al grupo del modelo) se prueba por separado: si sus puntos mas bajos
  // no tocan ninguna otra pieza pero hay una justo debajo, baja hasta apoyarse. Solo mueve HACIA ABAJO y solo si hay algo debajo.
  // Para dejar algo flotando a proposito: pieza.userData.flotar = true (o E.root.userData.flotar = true para todo).
  function _gravedad(root = REG.root, seco = false) {
    if (!root || (root.userData && root.userData.flotar)) return 0;
    root.updateMatrixWorld(true);
    let nodo = root;
    while (nodo.children.length === 1 && !nodo.children[0].isMesh) nodo = nodo.children[0];   // entra al grupo que contiene las piezas
    const piezas = [];
    for (const h of nodo.children) {
      if (!h.visible || (h.userData && h.userData.flotar)) continue;
      if (h.isMesh && h.children.some((c) => c.isMesh || c.isGroup)) {   // una malla con hijos (ej. canon agregado dentro de la torreta): cada hijo es una pieza aparte
        piezas.push({ obj: h, solo: true });
        for (const c of h.children) if (c.visible) piezas.push({ obj: c });
      } else piezas.push({ obj: h });
    }
    if (piezas.length < 2) return 0;
    const mallasDe = (p) => { const a = []; if (p.solo) { if (p.obj.geometry) a.push(p.obj); } else p.obj.traverse((m) => { if (m.isMesh && m.visible) a.push(m); }); return a; };
    piezas.forEach((p) => { p.mallas = mallasDe(p); p.caja = new THREE.Box3(); p.mallas.forEach((m) => p.caja.union(new THREE.Box3().setFromObject(m))); });
    const validas = piezas.filter((p) => p.mallas.length && isFinite(p.caja.min.y));
    const total = new THREE.Box3(); validas.forEach((p) => total.union(p.caja));
    const tam = total.getSize(new THREE.Vector3()), grande = Math.max(tam.x, tam.y, tam.z), tol = grande * 0.006;
    validas.sort((a, b) => a.caja.min.y - b.caja.min.y);   // los de abajo primero: asi lo de arriba cae sobre lo ya asentado
    const rc = new THREE.Raycaster(), v = new THREE.Vector3(), abajo = new THREE.Vector3(0, -1, 0);
    const info = { piezas: validas.length, movidos: [] };
    REG.ultimoRepar = info;
    let movidos = 0;
    for (const p of validas) {
      const otras = [];
      for (const q of validas) if (q !== p) otras.push(...q.mallas);
      const pts = [];
      for (const m of p.mallas) {
        const pos = m.geometry && m.geometry.attributes && m.geometry.attributes.position; if (!pos) continue;
        const paso = Math.max(1, Math.floor(pos.count / 400));
        for (let k = 0; k < pos.count; k += paso) pts.push(v.fromBufferAttribute(pos, k).applyMatrix4(m.matrixWorld).clone());
      }
      pts.sort((a, b) => a.y - b.y);
      let mejor = Infinity;
      for (const pt of pts.slice(0, 40)) {
        rc.set(pt.clone().add(new THREE.Vector3(0, tol, 0)), abajo);
        const h = rc.intersectObjects(otras, false);
        if (h.length) mejor = Math.min(mejor, pt.y - h[0].point.y);
      }
      if (isFinite(mejor) && mejor > tol * 1.5 && mejor < grande * 0.9) {
        const dy = mejor - tol * 0.5;
        if (seco) { const c = p.caja.getCenter(new THREE.Vector3()), t = p.caja.getSize(new THREE.Vector3()); info.movidos.push({ pieza: p.obj.type + (p.obj.name ? ':' + p.obj.name : ''), bajo: +dy.toFixed(3), centro: [c.x, c.y, c.z].map((q) => +q.toFixed(2)), tam: [t.x, t.y, t.z].map((q) => +q.toFixed(2)) }); movidos++; continue; }
        const w = new THREE.Vector3(); p.obj.getWorldPosition(w); w.y -= dy;
        if (p.obj.parent) { p.obj.parent.updateMatrixWorld(true); p.obj.parent.worldToLocal(w); }
        p.obj.position.copy(w);
        p.obj.updateMatrixWorld(true);
        p.mallas.forEach((m) => m.updateMatrixWorld(true));
        const c2 = p.caja.getCenter(new THREE.Vector3()), t2 = p.caja.getSize(new THREE.Vector3());
        const det = { pieza: p.obj.type + (p.obj.name ? ':' + p.obj.name : ''), bajo: +dy.toFixed(3), centro: [c2.x, c2.y, c2.z].map((q) => +q.toFixed(2)), tam: [t2.x, t2.y, t2.z].map((q) => +q.toFixed(2)) };
        info.movidos.push(det);
        (REG.reparoAplicado = REG.reparoAplicado || { movidos: [], tamano: +grande.toFixed(3) }).movidos.push(det);
        movidos++;
      }
    }
    if (!seco) REG.reparadas = (REG.reparadas || 0) + movidos;
    return movidos;
  }

  // ---------- CALIDAD: numeros para el benchmark (no cambia nada del modelo). Mide ANTES de reparar: cuantas piezas flotaban, duplicados, simetria ----------
  function calidad(root = REG.root) {
    if (!root) return { flotantes: 0, flotantesDetalle: [], duplicados: 0, duplicadosDetalle: [], asimetria: null, piezas: 0 };
    const q0 = root.quaternion.clone(), r0 = root.rotation.y;   // el modelo gira solo: se mide con la rotacion en cero para que el resultado no dependa del instante
    root.quaternion.identity(); root.updateMatrixWorld(true);
    try { return calidad0(root); } finally { root.quaternion.copy(q0); root.updateMatrixWorld(true); }
  }
  function calidad0(root) {
    const out = { flotantes: 0, flotantesDetalle: [], duplicados: 0, duplicadosDetalle: [], asimetria: null, piezas: 0 };
    if (!root) return out;
    root.updateMatrixWorld(true);
    const info0 = REG.ultimoRepar;
    const antes = REG.reparadas;
    try { reparar(root, true); } catch (e) {}
    const r = REG.ultimoRepar || { movidos: [], piezas: 0 };
    REG.ultimoRepar = info0; REG.reparadas = antes;
    out.flotantes = r.movidos.length; out.flotantesDetalle = r.movidos.slice(0, 8);
    if (!window.__S3D_SIN_REPARAR && REG.reparoAplicado && REG.reparoAplicado.unidos) { out.unidosAlCargar = REG.reparoAplicado.unidos.length; out.unidosDetalle = REG.reparoAplicado.unidos.slice(0, 6); }
    if (!window.__S3D_SIN_REPARAR && REG.reparoAplicado) {   // la gravedad ya bajo estas piezas al cargar: eran defectos del CODIGO aunque ya no se vean
      out.reparadasAlCargar = REG.reparoAplicado.movidos.length; out.reparadasDetalle = REG.reparoAplicado.movidos.slice(0, 8);
      out.flotantes += out.reparadasAlCargar; out.flotantesDetalle = out.flotantesDetalle.concat(out.reparadasDetalle).slice(0, 8);
    }
    const hojas = [];
    root.traverse((m) => { if (m.isMesh && m.visible && m.geometry) { const b = new THREE.Box3().setFromObject(m); if (isFinite(b.min.x)) hojas.push({ m, b, c: b.getCenter(new THREE.Vector3()), t: b.getSize(new THREE.Vector3()) }); } });
    out.piezas = hojas.length;
    const tot = new THREE.Box3(); hojas.forEach((h) => tot.union(h.b));
    const T = tot.getSize(new THREE.Vector3()), G = Math.max(T.x, T.y, T.z) || 1;
    out.tamano = +G.toFixed(3);
    const vol = (t) => Math.max(t.x, 1e-6) * Math.max(t.y, 1e-6) * Math.max(t.z, 1e-6);
    // --- piezas SUELTAS: ninguna otra pieza las toca (ni de lado ni por abajo). Cuenta por PIEZA (cada hijo del grupo del modelo), con 1% del tamano de tolerancia ---
    try {
      let nodo = root;
      while (nodo.children.length === 1 && !nodo.children[0].isMesh) nodo = nodo.children[0];
      const pz = [];
      for (const h of nodo.children) {
        if (!h.visible || (h.userData && h.userData.flotar)) continue;
        const bb = new THREE.Box3().setFromObject(h);
        if (isFinite(bb.min.x) && !bb.isEmpty()) pz.push({ h, bb });
      }
      const gap = (x, y) => { const dx = Math.max(0, x.min.x - y.max.x, y.min.x - x.max.x), dy = Math.max(0, x.min.y - y.max.y, y.min.y - x.max.y), dz = Math.max(0, x.min.z - y.max.z, y.min.z - x.max.z); return Math.hypot(dx, dy, dz); };
      const sueltas = [], padre = pz.map((_, k) => k), raiz = (k) => (padre[k] === k ? k : (padre[k] = raiz(padre[k])));
      for (let a = 0; a < pz.length; a++) for (let c2 = a + 1; c2 < pz.length; c2++) if (gap(pz[a].bb, pz[c2].bb) <= G * 0.01) padre[raiz(a)] = raiz(c2);
      const grupos = new Map(); pz.forEach((p, k) => { const r = raiz(k); if (!grupos.has(r)) grupos.set(r, []); grupos.get(r).push(k); });
      if (grupos.size > 1) {   // el grupo principal = el de mayor volumen; los demas son GRUPOS SUELTOS (aunque sean varias piezas pegadas entre si, ej. aleta + rotor de cola)
        const volG = (ks) => ks.reduce((t, k) => t + vol(pz[k].bb.getSize(new THREE.Vector3())), 0);
        const lista = [...grupos.values()].sort((a, b) => volG(b) - volG(a)), principal = lista[0];
        lista.slice(1).forEach((ks) => {
          let mn = Infinity; ks.forEach((k) => principal.forEach((q) => { mn = Math.min(mn, gap(pz[k].bb, pz[q].bb)); }));
          const bb = new THREE.Box3(); ks.forEach((k) => bb.union(pz[k].bb));
          const c = bb.getCenter(new THREE.Vector3()), t = bb.getSize(new THREE.Vector3());
          sueltas.push({ pieza: ks.length + ' pieza(s) juntas', hueco: +mn.toFixed(3), centro: [c.x, c.y, c.z].map((q) => +q.toFixed(2)), tam: [t.x, t.y, t.z].map((q) => +q.toFixed(2)) });
        });
      }
      out.sueltas = sueltas.length; out.sueltasDetalle = sueltas.slice(0, 8);
    } catch (e) { out.sueltas = 0; out.sueltasDetalle = []; }
    // --- forma del CUERPO PRINCIPAL: la malla opaca de mayor volumen (casco, fuselaje, carroceria), medida con el modelo sin girar ---
    let cuerpo = null, cv = 0;
    hojas.forEach((h) => { const mt = h.m.material; if (mt && (mt.transparent || mt.transmission > 0)) return; const v = vol(h.t); if (v > cv) { cv = v; cuerpo = h; } });
    if (cuerpo) out.cuerpo = { largo: +cuerpo.t.x.toFixed(3), ancho: +cuerpo.t.z.toFixed(3), alto: +cuerpo.t.y.toFixed(3) };
    const dup = [];
    for (let i = 0; i < hojas.length; i++) for (let j = i + 1; j < hojas.length; j++) {
      const a = hojas[i], b = hojas[j];
      if (a.t.length() < G * 0.15 || b.t.length() < G * 0.15) continue;   // detalles diminutos no cuentan
      const parecido = ['x', 'y', 'z'].every((k) => Math.abs(a.t[k] - b.t[k]) <= 0.06 * Math.max(a.t[k], b.t[k]) + G * 0.004);
      if (!parecido) continue;
      const ox = Math.max(0, Math.min(a.b.max.x, b.b.max.x) - Math.max(a.b.min.x, b.b.min.x)), oy = Math.max(0, Math.min(a.b.max.y, b.b.max.y) - Math.max(a.b.min.y, b.b.min.y)), oz = Math.max(0, Math.min(a.b.max.z, b.b.max.z) - Math.max(a.b.min.z, b.b.min.z));
      const dx = Math.abs(a.c.x - b.c.x), dyy = Math.abs(a.c.y - b.c.y), dz = Math.abs(a.c.z - b.c.z);
      const apilado = dx < 0.25 * Math.max(a.t.x, b.t.x) + G * 0.005 && dz < 0.1 * Math.max(a.t.z, b.t.z) + G * 0.02 && dyy < G * 0.15;   // misma pieza repetida casi en el mismo lugar (ej. dos canones)
      if (apilado || ox * oy * oz > 0.4 * Math.min(vol(a.t), vol(b.t))) dup.push([a.m.name || a.m.geometry.type, b.m.name || b.m.geometry.type]);
    }
    out.duplicados = dup.length; out.duplicadosDetalle = dup.slice(0, 5);
    let izq = 0, der = 0;   // simetria izquierda-derecha: volumen de cajas a cada lado del plano central (las piezas que cruzan el centro se reparten por mitades)
    const zc = (tot.min.z + tot.max.z) / 2;
    hojas.forEach((h) => { const v = vol(h.t), lo = Math.max(h.b.min.z, tot.min.z), hi = h.b.max.z, d = h.t.z || 1e-6; const parteDer = Math.max(0, Math.min(1, (hi - Math.max(zc, lo)) / d)); der += v * parteDer; izq += v * (1 - parteDer); });
    out.asimetria = (izq + der) > 0 ? +(Math.abs(izq - der) / (izq + der)).toFixed(3) : null;
    return out;
  }

  // canon(torreta, {largo, radio, freno, material}): pone el canon en el FRENTE de la torreta, a media altura, centrado, ya apoyado (no flota ni queda corrido).
  // Agregalo despues de que la torreta ya este en su grupo; el canon se agrega al mismo grupo.
  function canon(torreta, op = {}) {
    torreta.updateMatrixWorld(true);
    const b = new THREE.Box3().setFromObject(torreta), r = op.radio ?? 0.05, L = op.largo ?? (b.max.x - b.min.x) * 1.8;
    const mat = op.material || material('metal', '#2a2d2f');
    const g = new THREE.Group();
    const tubo = cilindro(r, L, { eje: 'x', radioFin: op.radioFin ?? r * 0.9, material: mat }); tubo.position.x = L / 2; g.add(tubo);
    if (op.freno !== false) { const f = cilindro(r * 1.6, L * 0.07, { eje: 'x', material: mat }); f.position.x = L * 0.96; g.add(f); }
    const base = cilindro(r * 2.2, r * 2.6, { eje: 'x', material: mat }); base.position.x = r * 0.4; g.add(base);   // mantelete
    g.position.set(b.max.x - r * 1.2, b.min.y + (b.max.y - b.min.y) * (op.altura ?? 0.5), (b.min.z + b.max.z) / 2);
    const padre = torreta.parent || REG.root; padre.updateMatrixWorld(true);
    padre.add(g); g.position.copy(padre.worldToLocal(g.position.clone()));
    return g;
  }

  // ---------- OBJETOS DUROS: cajas biseladas, cilindros, ruedas, orugas, giro con el mouse ----------
  function _rr(w, h, r) {   // rectangulo redondeado centrado como THREE.Shape
    const x = -w / 2, y = -h / 2; r = Math.max(0.0001, Math.min(r, w / 2 - 1e-4, h / 2 - 1e-4));
    const sh = new THREE.Shape();
    sh.moveTo(x + r, y); sh.lineTo(x + w - r, y); sh.quadraticCurveTo(x + w, y, x + w, y + r); sh.lineTo(x + w, y + h - r);
    sh.quadraticCurveTo(x + w, y + h, x + w - r, y + h); sh.lineTo(x + r, y + h); sh.quadraticCurveTo(x, y + h, x, y + h - r);
    sh.lineTo(x, y + r); sh.quadraticCurveTo(x, y, x + r, y); return sh;
  }
  // caja(ancho X, alto Y, fondo Z, {radio, bisel}) -> caja con bordes redondeados, centrada en el origen
  function caja(w, h, d, op = {}) {
    const bis = Math.min(op.bisel ?? 0.04, Math.min(w, h, d) * 0.3), rad = Math.min(op.radio ?? 0.05, Math.min(w, h) / 2 - bis - 1e-3);
    const geo = new THREE.ExtrudeGeometry(_rr(w - 2 * bis, h - 2 * bis, Math.max(0.001, rad - bis)), { depth: Math.max(0.001, d - 2 * bis), bevelEnabled: bis > 0.0005,
      bevelThickness: bis, bevelSize: bis, bevelSegments: 3, curveSegments: 6 });
    geo.translate(0, 0, -(d - 2 * bis) / 2);
    const m = _malla(geo, _mat(op, '#6b7a4a'));
    // DETALLE AUTOMATICO en piezas grandes: juntas entre paneles y remaches (detalle:false lo apaga)
    if (op.detalle ?? (Math.max(w, d) >= 0.8 && Math.min(w, d) >= 0.35 && h >= 0.2)) {
      const mat = new THREE.MeshStandardMaterial({ color: '#15170f', roughness: 0.7 }), rem = new THREE.MeshStandardMaterial({ color: '#2b2e26', roughness: 0.5, metalness: 0.6 });
      const ins = Math.max(rad, bis) + 0.05, lin = (lx, ly, lz, px, py, pz) => { const q = new THREE.Mesh(new THREE.BoxGeometry(lx, ly, lz), mat); q.position.set(px, py, pz); m.add(q); };
      const nx = w > 1.4 ? 2 : 1;
      for (let i = 1; i <= nx; i++) {
        const x = -w / 2 + (w * i) / (nx + 1);
        lin(0.008, 0.006, Math.max(0.05, d - 2 * ins), x, h / 2 + 0.001, 0);                  // junta de panel en la tapa
        for (const sg of [1, -1]) lin(0.008, Math.max(0.05, h - 2 * ins), 0.006, x, 0, sg * (d / 2 + 0.001)); // juntas en los costados
      }
      const rr = 0.014, pts = [], paso = 0.15, lx = Math.max(0.05, w - 2 * ins), lz = Math.max(0.05, d - 2 * ins);
      for (let x = -lx / 2; x <= lx / 2 + 1e-6; x += paso) { pts.push([x, lz / 2], [x, -lz / 2]); }
      for (let z = -lz / 2 + paso; z < lz / 2 - 1e-6; z += paso) { pts.push([lx / 2, z], [-lx / 2, z]); }
      const im = new THREE.InstancedMesh(new THREE.SphereGeometry(rr, 8, 6), rem, pts.length), mt = new THREE.Matrix4();
      pts.forEach((q, i) => { mt.makeTranslation(q[0], h / 2, q[1]); im.setMatrixAt(i, mt); });
      im.castShadow = false; m.add(im);
    }
    return m;
  }
  // cilindro(radio, largo, {eje:'x'|'y'|'z', radioFin}) -> cilindro centrado; eje 'x' = tumbado hacia adelante (canon)
  function cilindro(r, largo, op = {}) {
    const geo = new THREE.CylinderGeometry(op.radioFin ?? r, r, largo, op.lados || 40, 1);
    const m = _malla(geo, _mat(op, '#6b7a4a'));
    if (op.eje === 'x') m.rotation.z = -Math.PI / 2; else if (op.eje === 'z') m.rotation.x = Math.PI / 2;
    return m;
  }
  // rueda(radio, ancho, {material, llanta}) -> rueda con neumatico, llanta y centro; gira sobre el eje Z
  function rueda(r, ancho, op = {}) {
    const g = new THREE.Group(), neu = new THREE.MeshStandardMaterial({ color: '#1d1d1f', roughness: 0.85 });
    const t = new THREE.Mesh(new THREE.TorusGeometry(r * 0.82, r * 0.18, 14, 40), neu); t.scale.z = Math.max(0.3, ancho / (r * 0.36)); t.castShadow = true; g.add(t);
    const l = cilindro(r * 0.72, ancho * 0.8, { eje: 'z', material: op.material || material('metal', op.llanta || '#9aa0a6') }); g.add(l);
    const c = cilindro(r * 0.28, ancho * 1.05, { eje: 'z', material: material('metal', '#555a60') }); g.add(c);
    return g;
  }
  // oruga(largo, alto, ancho, {ruedas:5, material}) -> banda de oruga (estadio) con dientes y ruedas; mira a +X
  function oruga(largo, alto, ancho, op = {}) {
    const g = new THREE.Group(), r = alto / 2;
    const shape = new THREE.Shape(), L = largo / 2 - r;
    shape.absarc(L, 0, r, -Math.PI / 2, Math.PI / 2, false); shape.absarc(-L, 0, r, Math.PI / 2, Math.PI * 1.5, false);
    const hole = new THREE.Path(), r2 = r * 0.78; hole.absarc(-L, 0, r2, Math.PI / 2, Math.PI * 1.5, false); hole.absarc(L, 0, r2, -Math.PI / 2, Math.PI / 2, false);
    shape.holes.push(hole);
    const geo = new THREE.ExtrudeGeometry(shape, { depth: ancho, bevelEnabled: true, bevelThickness: ancho * 0.06, bevelSize: r * 0.03, bevelSegments: 2, curveSegments: 20 });
    geo.translate(0, 0, -ancho / 2);
    const banda = _malla(geo, op.material || new THREE.MeshStandardMaterial({ color: '#2b2b2d', roughness: 0.8 })); g.add(banda);
    const n = Math.round(largo * 9), dm = new THREE.MeshStandardMaterial({ color: '#202022', roughness: 0.8 });
    for (let i = 0; i < n; i++) {   // dientes de la oruga a lo largo del perimetro del estadio
      const per = 2 * L * 2 + 2 * Math.PI * r, d = (i / n) * per; let x, y, a;
      if (d < 2 * L) { x = -L + d; y = r; a = 0; } else if (d < 2 * L + Math.PI * r) { const u = (d - 2 * L) / r; x = L + Math.sin(u) * r; y = Math.cos(u) * r; a = -u; }
      else if (d < 4 * L + Math.PI * r) { x = L - (d - 2 * L - Math.PI * r); y = -r; a = Math.PI; } else { const u = (d - 4 * L - Math.PI * r) / r; x = -L - Math.sin(u) * r; y = -Math.cos(u) * r; a = Math.PI - u; }
      const dt = new THREE.Mesh(new THREE.BoxGeometry(alto * 0.14, alto * 0.1, ancho * 1.04), dm); dt.position.set(x, y, 0); dt.rotation.z = a; dt.castShadow = true; g.add(dt);
    }
    const k = op.ruedas ?? 5, rr = r * 0.74;
    for (let i = 0; i < k; i++) { const w = rueda(i === 0 || i === k - 1 ? r * 0.86 : rr * 0.88, ancho * 0.7, { llanta: '#6b7078' }); w.position.set(k > 1 ? -L + (2 * L) * i / (k - 1) : 0, 0, 0); g.add(w); }
    return g;
  }
  // girar(obj, {renderer, camera, auto}) -> arrastrar a los lados GIRA el objeto sobre su propio centro (sin inclinarlo ni hundirlo en la mesa);
  // arrastrar arriba/abajo sube o baja la camara (orbita); la rueda acerca/aleja; gira solo despacio si nadie lo toca
  function girar(obj, op = {}) {
    const renderer = op.renderer || REG.renderer, camera = op.camera || REG.camera, el = renderer.domElement;
    obj.updateMatrixWorld(true);
    const c = new THREE.Box3().setFromObject(obj).getCenter(new THREE.Vector3());
    const giro = (d) => {   // gira el objeto alrededor de la vertical que pasa por su centro
      const s = Math.sin(d), co = Math.cos(d), dx = obj.position.x - c.x, dz = obj.position.z - c.z;
      obj.rotation.y += d;
      obj.position.x = c.x + dx * co + dz * s; obj.position.z = c.z - dx * s + dz * co;
    };
    const orbitar = (d) => {   // sube/baja la camara alrededor del objetivo, entre 4 y 65 grados
      const t = camera.userData.objetivo || c, v = camera.position.clone().sub(t), r = v.length();
      let el_ = Math.asin(Math.max(-1, Math.min(1, v.y / r))) + d;
      el_ = Math.max(0.07, Math.min(1.13, el_));
      const az = Math.atan2(v.x, v.z);
      camera.position.set(t.x + r * Math.cos(el_) * Math.sin(az), t.y + r * Math.sin(el_), t.z + r * Math.cos(el_) * Math.cos(az));
      camera.lookAt(t);
    };
    let down = false, px = 0, py = 0;
    el.addEventListener('pointerdown', (e) => { down = true; px = e.clientX; py = e.clientY; try { el.setPointerCapture(e.pointerId); } catch (_) {} });
    el.addEventListener('pointerup', () => { down = false; });
    el.addEventListener('pointercancel', () => { down = false; });
    el.addEventListener('pointermove', (e) => { if (!down) return; giro((e.clientX - px) * 0.01); orbitar((e.clientY - py) * 0.005); px = e.clientX; py = e.clientY; });
    el.addEventListener('wheel', (e) => { e.preventDefault(); camera.position.sub(camera.userData.objetivo || c).multiplyScalar(e.deltaY > 0 ? 1.06 : 0.94).add(camera.userData.objetivo || c); }, { passive: false });
    const paso = (dt) => { if (!down && !REG.congelado) giro((op.auto ?? 0.25) * dt); };
    REG.extra = REG.extra || []; REG.extra.push(paso);
    return { paso };
  }

  return { escena, reparar, unirSueltos, calidad, sombraContacto, carenado, montar, canon, loft, desdeSiluetas, ala, vista, sobre, escotilla, rejilla, faro, antena, manija, caja, cilindro, rueda, oruga, girar, material, suavizar, cuerpoDePerfil, siluetaPorPartes, volumenPorPartes, patas, tubo, esfera, ojo, aleta, espiral, pegar, apoyar, encuadrar, gelatina, medir, REG };
})();
/* /SOVNODE3D */
