/* NATURA3D v1 -- escena de naturaleza low-poly probada. La inserta SovNode; no se edita a mano. Usa THREE del modulo. */
const NATURA = (() => {
  // ---------- paletas ----------
  const PALETAS = {
    bosque: { cieloArriba: '#3f8fd8', cieloAbajo: '#cfeaf5', niebla: '#cfe6ee', nieblaDens: 0.0105, sol: '#fff2cf', solPos: [-0.5, 0.62, -0.6], solInt: 2.2, hemiA: '#dff1ff', hemiB: '#6a8a4a', hemiInt: 1.0,
      suelo: ['#d8c98f', '#7fae4f', '#5d9440', '#8a8d84', '#f2f4f5'], arbol: ['#2f6b3a', '#3d8444', '#27583a'], tronco: '#5b4128', agua: '#3d9fc4', nube: '#ffffff', particulas: 'polen', estrellas: false },
    atardecer: { cieloArriba: '#3b2d6b', cieloAbajo: '#ffb36b', niebla: '#f2b184', nieblaDens: 0.0115, sol: '#ffb25e', solPos: [0.35, 0.16, -1.0], solInt: 2.4, hemiA: '#ffd6a5', hemiB: '#5a4a6e', hemiInt: 0.95,
      suelo: ['#d9a86a', '#9a8a4a', '#6f7b40', '#7a6a6a', '#f0d9c8'], arbol: ['#3a5a3a', '#4a6a3a', '#2f4a3a'], tronco: '#4a3322', agua: '#e0885a', nube: '#ffd2b0', particulas: 'polen', estrellas: false },
    nieve: { cieloArriba: '#7fa7d9', cieloAbajo: '#eef4fb', niebla: '#e6eef7', nieblaDens: 0.0125, sol: '#f4f8ff', solPos: [-0.3, 0.45, -0.8], solInt: 1.9, hemiA: '#eef6ff', hemiB: '#9fb4c8', hemiInt: 1.15,
      suelo: ['#cfd9e3', '#e8eef4', '#f7f9fb', '#9aa7b4', '#ffffff'], arbol: ['#2f5a4a', '#3a6a58', '#244a40'], tronco: '#4a3a2e', agua: '#86b8d8', nube: '#ffffff', particulas: 'nieve', estrellas: false },
    noche: { cieloArriba: '#050b1f', cieloAbajo: '#243a6b', niebla: '#17284f', nieblaDens: 0.0115, sol: '#bcd0ff', solPos: [0.45, 0.4, -0.9], solInt: 0.9, hemiA: '#8aa2e0', hemiB: '#22305a', hemiInt: 1.7,
      suelo: ['#3a4a5e', '#2f5a3c', '#27493a', '#4a5468', '#a8b6d8'], arbol: ['#1f4a3c', '#285a48', '#1a3f36'], tronco: '#2a2018', agua: '#1d3d7a', nube: '#3a4b7a', particulas: 'luciernagas', estrellas: true },
    otono: { cieloArriba: '#5b8fc8', cieloAbajo: '#f6dfb4', niebla: '#f0d9ae', nieblaDens: 0.0115, sol: '#ffe2a8', solPos: [-0.45, 0.4, -0.8], solInt: 2.1, hemiA: '#ffe9c4', hemiB: '#7a5a38', hemiInt: 1.0,
      suelo: ['#d9b87a', '#b98a3a', '#9a6a30', '#8a7a6a', '#f2eadc'], arbol: ['#c8742a', '#d99a2f', '#a8452a'], tronco: '#4a3322', agua: '#5d9aa8', nube: '#fff4de', particulas: 'hojas', estrellas: false },
  };

  // ---------- utilidades ----------
  function rng(seed) { let s = (seed >>> 0) || 1; return () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
  function hash(ix, iz, seed) { let h = (ix * 374761393 + iz * 668265263 + seed * 2147483647) | 0; h = (h ^ (h >>> 13)) * 1274126177 | 0; return ((h ^ (h >>> 16)) >>> 0) / 4294967296; }
  function vnoise(x, z, seed) {
    const ix = Math.floor(x), iz = Math.floor(z), fx = x - ix, fz = z - iz, u = fx * fx * (3 - 2 * fx), v = fz * fz * (3 - 2 * fz);
    const a = hash(ix, iz, seed), b = hash(ix + 1, iz, seed), c = hash(ix, iz + 1, seed), d = hash(ix + 1, iz + 1, seed);
    return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v;
  }
  function fbm(x, z, seed) { let t = 0, a = 0.5, f = 1; for (let i = 0; i < 4; i++) { t += a * vnoise(x * f, z * f, seed + i * 17); a *= 0.5; f *= 2.03; } return t; }
  const C = (hex) => new THREE.Color(hex);

  function texturaBrillo(color) {
    const c = document.createElement('canvas'); c.width = c.height = 128;
    const g = c.getContext('2d'), gr = g.createRadialGradient(64, 64, 0, 64, 64, 64);
    const col = new THREE.Color(color), r = Math.round(col.r * 255), gg = Math.round(col.g * 255), b = Math.round(col.b * 255);
    gr.addColorStop(0, `rgba(${r},${gg},${b},1)`); gr.addColorStop(0.25, `rgba(${r},${gg},${b},0.55)`); gr.addColorStop(1, `rgba(${r},${gg},${b},0)`);
    g.fillStyle = gr; g.fillRect(0, 0, 128, 128);
    return new THREE.CanvasTexture(c);
  }

  // ---------- escena ----------
  function escena(op = {}) {
    const el = typeof op.contenedor === 'string' ? document.querySelector(op.contenedor) : (op.contenedor || document.body);
    const P = PALETAS[op.paleta] || PALETAS.bosque;
    const seed = (op.semilla ?? 7) | 0, dens = Math.max(0.3, Math.min(1.6, op.densidad ?? 1));
    const R = rng(seed * 101 + 3);
    const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false, powerPreference: 'high-performance' });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.75));
    renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05;
    if ('outputColorSpace' in renderer) renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.domElement.style.cssText = 'display:block;width:100%;height:100%;position:absolute;inset:0;';
    if (getComputedStyle(el).position === 'static') el.style.position = 'relative';
    el.appendChild(renderer.domElement);
    const scene = new THREE.Scene();
    scene.background = C(P.niebla);
    scene.fog = new THREE.FogExp2(C(P.niebla), P.nieblaDens);
    const camera = new THREE.PerspectiveCamera(52, 1, 0.5, 900);

    // cielo con degradado
    const cielo = new THREE.Mesh(new THREE.SphereGeometry(500, 24, 16), new THREE.ShaderMaterial({
      side: THREE.BackSide, depthWrite: false, fog: false,
      uniforms: { top: { value: C(P.cieloArriba) }, bot: { value: C(P.cieloAbajo) } },
      vertexShader: 'varying float vY; void main(){ vY = normalize(position).y; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
      fragmentShader: 'uniform vec3 top; uniform vec3 bot; varying float vY; void main(){ float t = smoothstep(-0.05, 0.75, vY); gl_FragColor = vec4(mix(bot, top, t), 1.0); }',
    }));
    scene.add(cielo);

    // luces y sol
    scene.add(new THREE.HemisphereLight(C(P.hemiA), C(P.hemiB), P.hemiInt));
    const sol = new THREE.DirectionalLight(C(P.sol), P.solInt);
    const sp = new THREE.Vector3(...P.solPos).normalize();
    sol.position.copy(sp).multiplyScalar(200); scene.add(sol);
    const disco = new THREE.Mesh(new THREE.SphereGeometry(P.estrellas ? 9 : 12, 20, 12), new THREE.MeshBasicMaterial({ color: C(P.sol), fog: false }));
    disco.position.copy(sp).multiplyScalar(420); scene.add(disco);
    const brillo = new THREE.Sprite(new THREE.SpriteMaterial({ map: texturaBrillo(P.sol), blending: THREE.AdditiveBlending, depthWrite: false, fog: false, transparent: true, opacity: P.estrellas ? 0.55 : 0.6 }));
    brillo.scale.setScalar(P.estrellas ? 120 : 150); brillo.position.copy(disco.position); scene.add(brillo);

    // estrellas
    let estrellas = null;
    if (P.estrellas) {
      const n = 700, pos = new Float32Array(n * 3);
      for (let i = 0; i < n; i++) { const a = R() * Math.PI * 2, e = Math.acos(1 - R() * 0.95), r = 480; pos[i * 3] = r * Math.sin(e) * Math.cos(a); pos[i * 3 + 1] = Math.abs(r * Math.cos(e)) * 0.9 + 20; pos[i * 3 + 2] = r * Math.sin(e) * Math.sin(a); }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
      estrellas = new THREE.Points(g, new THREE.PointsMaterial({ color: 0xffffff, size: 1.8, sizeAttenuation: false, fog: false, transparent: true, opacity: 0.9 }));
      scene.add(estrellas);
    }

    // terreno
    const X0 = -110, X1 = 110, Z0 = -190, Z1 = 40, NX = 96, NZ = 104;
    const altura = (x, z) => {
      const lejos = Math.max(0, (-z - 20) / 170);                       // 0 cerca, 1 al fondo
      let h = fbm(x * 0.028 + 3.1, z * 0.028 - 1.7, seed) * (7 + 46 * lejos * lejos + 10 * lejos);
      h += fbm(x * 0.12, z * 0.12, seed + 9) * 1.6;
      h -= 8.5 * Math.exp(-(((x + 6) ** 2) / 520 + ((z + 34) ** 2) / 380));   // cuenca del lago
      h -= 3.0 * Math.exp(-((x - 4) ** 2) / 90) * (z > -24 ? 1 : 0);          // pasillo central despejado delante
      return h - 1.5;
    };
    const geo = new THREE.PlaneGeometry(X1 - X0, Z1 - Z0, NX, NZ);
    geo.rotateX(-Math.PI / 2);
    const pa = geo.attributes.position;
    for (let i = 0; i < pa.count; i++) { const x = pa.getX(i) + (X0 + X1) / 2, z = pa.getZ(i) + (Z0 + Z1) / 2; pa.setXYZ(i, x, altura(x, z), z); }
    const g2 = geo.toNonIndexed(); g2.computeVertexNormals();
    const pp = g2.attributes.position, col = new Float32Array(pp.count * 3), tmp = new THREE.Color(), cs = P.suelo.map(C);
    for (let i = 0; i < pp.count; i += 3) {
      const hy = (pp.getY(i) + pp.getY(i + 1) + pp.getY(i + 2)) / 3, ny = g2.attributes.normal.getY(i);
      let k;
      if (hy < 0.9) k = cs[0]; else if (hy < 3.5 + (hash(i, 7, seed) - 0.5) * 2) k = cs[1]; else if (hy < 9) k = cs[2]; else if (hy < 24) k = cs[3]; else k = cs[4];
      tmp.copy(k);
      if (ny < 0.78 && hy > 3) tmp.lerp(cs[3], Math.min(1, (0.78 - ny) * 4));      // laderas empinadas: roca
      const j = 0.9 + hash(i, 3, seed) * 0.2; tmp.multiplyScalar(j);
      for (let v = 0; v < 3; v++) { col[(i + v) * 3] = tmp.r; col[(i + v) * 3 + 1] = tmp.g; col[(i + v) * 3 + 2] = tmp.b; }
    }
    g2.setAttribute('color', new THREE.BufferAttribute(col, 3));
    const terreno = new THREE.Mesh(g2, new THREE.MeshStandardMaterial({ vertexColors: true, flatShading: true, roughness: 1, metalness: 0 }));
    scene.add(terreno);

    // agua
    const aguaG = new THREE.PlaneGeometry(240, 240, 40, 40); aguaG.rotateX(-Math.PI / 2);
    const aguaM = new THREE.Mesh(aguaG, new THREE.MeshStandardMaterial({ color: C(P.agua), roughness: 0.25, metalness: 0.1, transparent: true, opacity: 0.88, flatShading: true }));
    aguaM.position.set(0, 0.85, -40); scene.add(aguaM);
    const aguaPos = aguaG.attributes.position, aguaBase = Float32Array.from(aguaPos.array);

    // arboles (pinos) con instancias
    const nArb = Math.round(520 * dens), cono1 = new THREE.ConeGeometry(1.7, 3.6, 6), cono2 = new THREE.ConeGeometry(1.25, 2.8, 6), tronG = new THREE.CylinderGeometry(0.22, 0.3, 1.2, 5);
    cono1.translate(0, 2.8, 0); cono2.translate(0, 4.5, 0); tronG.translate(0, 0.6, 0);
    const matF = new THREE.MeshStandardMaterial({ flatShading: true, roughness: 0.95 }), matT = new THREE.MeshStandardMaterial({ color: C(P.tronco), flatShading: true, roughness: 1 });
    const f1 = new THREE.InstancedMesh(cono1, matF, nArb), f2 = new THREE.InstancedMesh(cono2, matF, nArb), tr = new THREE.InstancedMesh(tronG, matT, nArb);
    const arboles = [];
    const verdes = P.arbol.map(C);
    for (let n = 0, intentos = 0; n < nArb && intentos < nArb * 12; intentos++) {
      const x = X0 + 10 + R() * (X1 - X0 - 20), z = -150 + R() * 138, h = altura(x, z);
      if (h < 1.6 || h > 13) continue;
      const sl = Math.abs(altura(x + 1.2, z) - h) + Math.abs(altura(x, z + 1.2) - h); if (sl > 2.6) continue;
            const s = 0.8 + R() * 1.25; arboles.push({ x, z, y: h - 0.15, s, ph: R() * 6.28, rot: R() * 6.28 });
      const c = verdes[Math.floor(R() * verdes.length)].clone().multiplyScalar(0.85 + R() * 0.3);
      f1.setColorAt(n, c); f2.setColorAt(n, c); n++;
    }
    f1.count = f2.count = tr.count = arboles.length;
    scene.add(tr, f1, f2);
    const mtx = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), sc = new THREE.Vector3(), ps = new THREE.Vector3();
    const actualizarArboles = (t) => {
      for (let i = 0; i < arboles.length; i++) {
        const a = arboles[i]; e.set(Math.sin(t * 0.9 + a.ph) * 0.025, a.rot, Math.cos(t * 0.7 + a.ph) * 0.025); q.setFromEuler(e);
        sc.set(a.s, a.s * (0.95 + 0.05 * Math.sin(t * 0.6 + a.ph)), a.s); ps.set(a.x, a.y, a.z); mtx.compose(ps, q, sc);
        f1.setMatrixAt(i, mtx); f2.setMatrixAt(i, mtx); tr.setMatrixAt(i, mtx);
      }
      f1.instanceMatrix.needsUpdate = f2.instanceMatrix.needsUpdate = tr.instanceMatrix.needsUpdate = true;
    };
    actualizarArboles(0);

    // nubes
    const nubes = [], matN = new THREE.MeshStandardMaterial({ color: C(P.nube), flatShading: true, roughness: 1, emissive: C(P.nube), emissiveIntensity: P.estrellas ? 0.05 : 0.35, transparent: true, opacity: 0.95 });
    for (let i = 0; i < 9; i++) {
      const g = new THREE.Group(), k = 4 + Math.floor(R() * 3);
      for (let j = 0; j < k; j++) { const m = new THREE.Mesh(new THREE.IcosahedronGeometry(3 + R() * 3, 0), matN); m.position.set(j * 4.2 - k * 2, R() * 2, (R() - 0.5) * 3); m.scale.y = 0.62; g.add(m); }
      g.position.set((R() - 0.5) * 300, 46 + R() * 26, -70 - R() * 160); g.userData.v = 0.6 + R() * 1.1; nubes.push(g); scene.add(g);
    }

    // particulas (polen, nieve, luciernagas, hojas)
    let part = null, partBase = null;
    if (P.particulas !== 'ninguna') {
      const n = P.particulas === 'nieve' ? 900 : 260, pos = new Float32Array(n * 3);
      for (let i = 0; i < n; i++) { pos[i * 3] = (R() - 0.5) * 90; pos[i * 3 + 1] = 0.5 + R() * 26; pos[i * 3 + 2] = -R() * 90 + 20; }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
      const colP = { nieve: '#ffffff', luciernagas: '#d8ff7a', polen: '#fff4b8', hojas: '#e8892a' }[P.particulas];
      part = new THREE.Points(g, new THREE.PointsMaterial({ color: C(colP), size: P.particulas === 'nieve' ? 0.28 : 0.42, map: texturaBrillo(colP), transparent: true, depthWrite: false, blending: P.particulas === 'nieve' ? THREE.NormalBlending : THREE.AdditiveBlending }));
      scene.add(part); partBase = Float32Array.from(pos);
    }

    // camara + interaccion
    const mouse = { x: 0, y: 0, sx: 0, sy: 0 };
    const onMove = (ev) => { const r = el.getBoundingClientRect(); mouse.x = ((ev.clientX - r.left) / Math.max(1, r.width) - 0.5) * 2; mouse.y = ((ev.clientY - r.top) / Math.max(1, r.height) - 0.5) * 2; };
    window.addEventListener('pointermove', onMove, { passive: true });
    const usaScroll = op.scroll !== false;
    const quieto = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const resize = () => { const w = Math.max(1, el.clientWidth), h = Math.max(1, el.clientHeight); renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix(); };
    resize();
    let ro = null; if (window.ResizeObserver) { ro = new ResizeObserver(resize); ro.observe(el); } else window.addEventListener('resize', resize);

    const t0 = performance.now(); let vivo = true, visible = true, raf = 0, ultimo = t0;
    const io = window.IntersectionObserver ? new IntersectionObserver((en) => { visible = en[0].isIntersecting; }) : null; if (io) io.observe(el);
    const cuadro = (ahora) => {
      raf = requestAnimationFrame(cuadro); if (!vivo || !visible || document.hidden) return;
      const t = quieto ? 2 : (ahora - t0) / 1000; ultimo = ahora;
      mouse.sx += (mouse.x - mouse.sx) * 0.04; mouse.sy += (mouse.y - mouse.sy) * 0.04;
      const sy = usaScroll ? Math.min(1, (window.scrollY || 0) / Math.max(1, window.innerHeight)) : 0;
      camera.position.set(Math.sin(t * 0.06) * 3.2 + mouse.sx * 4, 9.5 + Math.sin(t * 0.09) * 0.6 - mouse.sy * 1.2 - sy * 1.5, 24 - t * 0.0 - sy * 34);
      camera.lookAt(mouse.sx * 6, 7.5 + sy * 1.5 - mouse.sy * 2, -45);
      actualizarArboles(t);
      for (let i = 0; i < aguaPos.count; i++) { const x = aguaBase[i * 3], z = aguaBase[i * 3 + 2]; aguaPos.setY(i, Math.sin(x * 0.18 + t * 1.1) * 0.12 + Math.cos(z * 0.21 + t * 0.9) * 0.1); }
      aguaPos.needsUpdate = true; aguaG.computeVertexNormals();
      nubes.forEach((n) => { n.position.x += n.userData.v * 0.012; if (n.position.x > 170) n.position.x = -170; });
      if (part) {
        const a = part.geometry.attributes.position;
        for (let i = 0; i < a.count; i++) {
          let x = partBase[i * 3], y = partBase[i * 3 + 1], z = partBase[i * 3 + 2];
          if (P.particulas === 'nieve') { y = ((y - t * 1.6) % 26 + 26) % 26 + 0.5; x += Math.sin(t * 0.6 + i) * 0.8; }
          else if (P.particulas === 'hojas') { y = ((y - t * 0.9) % 26 + 26) % 26 + 0.5; x += Math.sin(t * 0.5 + i) * 2.2; z += Math.cos(t * 0.4 + i) * 1.2; }
          else { x += Math.sin(t * 0.3 + i * 1.7) * 1.8; y += Math.sin(t * 0.5 + i * 0.9) * 1.1; z += Math.cos(t * 0.27 + i) * 1.8; }
          a.setXYZ(i, x, y, z);
        }
        a.needsUpdate = true;
      }
      if (estrellas) estrellas.material.opacity = 0.75 + Math.sin(t * 1.3) * 0.15;
      renderer.render(scene, camera);
    };
    raf = requestAnimationFrame(cuadro);
    const destruir = () => { vivo = false; cancelAnimationFrame(raf); window.removeEventListener('pointermove', onMove); if (ro) ro.disconnect(); if (io) io.disconnect(); renderer.dispose(); if (renderer.domElement.parentNode) renderer.domElement.parentNode.removeChild(renderer.domElement); };
    return { scene, camera, renderer, paleta: P, destruir };
  }
  return { escena, paletas: Object.keys(PALETAS) };
})();
/* /NATURA3D */
