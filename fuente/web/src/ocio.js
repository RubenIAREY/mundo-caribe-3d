// Ocio en las seis zonas: balon y porterias, pesca, monedas, puestos y bares, ropa y dos misiones cortas
import * as THREE from 'three/webgpu'; import { uniform, attribute } from 'three/tsl'; import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js'; import { mat, luz } from './mats.js';
const V3 = THREE.Vector3, UP = new V3(0, 1, 0), R = .15, lim = (x, m, n) => Math.min(n, Math.max(m, x));
const lee = (k, d) => { try { return JSON.parse(localStorage[k]) ?? d; } catch (e) { return d; } };
const el = (h, p) => { const t = document.createElement('template'); t.innerHTML = h.trim(); return p.appendChild(t.content.firstChild); };

// pieza de un color, ya colocada, para juntar varias en una sola malla
const pieza = (g, col, x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0) => { g.rotateX(rx); g.rotateY(ry); g.rotateZ(rz); g.translate(x, y, z); const n = g.index ? g.toNonIndexed() : g; const c = new THREE.Color(col), a = new Float32Array(n.attributes.position.count * 3); for (let i = 0; i < a.length; i += 3) { a[i] = c.r; a[i + 1] = c.g; a[i + 2] = c.b; } n.setAttribute('color', new THREE.BufferAttribute(a, 3)); n.deleteAttribute('uv'); return n; };
const pintado = (r = .7, me = 0) => { const m = new THREE.MeshStandardNodeMaterial({ vertexColors: true, roughness: r, metalness: me }); if (luz.ao) m.aoNode = luz.ao(); return m; };

const PECES = [ // nombre inventado, kg minimo, kg maximo, monedas por kg, color
  ['Mojarrita de luna', .2, .9, 22, 0xb9c8cc], ['Pargo pecas', .6, 3.5, 12, 0xd2603f], ['Jurel cometa', 1, 6, 9, 0x5f86a8], ['Loro turquesa', .8, 4, 13, 0x1fb3a2], ['Sábalo bigotudo', 4, 18, 4, 0x9aa79a], ['Pez linterna dorado', .3, 1.2, 60, 0xe2b23a], ['Robalo dormilón', 1.5, 8, 8, 0x6d7a55], ['Chancleta vieja', .2, .5, 6, 0x6a4a35]];
const CARTA = { bar: [['Agua de coco', 12, 'vida', 20], ['Limonada con hielo', 8, 'vida', 14], ['Batido de mango', 15, 'vida', 25], ['Tacos de pescado', 30, 'vida', 55]],
  comer: [['Agua fresca', 8, 'vida', 14], ['Panucho de la casa', 18, 'vida', 30], ['Plato del día', 40, 'vida', 100], ['Helado de coco', 12, 'vida', 18]],
  cafe: [['Café de olla', 10, 'vida', 15], ['Marquesita de queso', 18, 'vida', 30], ['Horchata fría', 12, 'vida', 20], ['Desayuno completo', 35, 'vida', 80]],
  tienda: [['Botella de agua', 6, 'vida', 10]] };
// la ropa se vende en todos los puestos y bares (hay zonas sin tienda)
const ROPA = [['Gafas de sol', 60, 'gafas', 1], ['Sombrero de paja', 80, 'gorro', 'paja'], ['Gorra', 45, 'gorro', 'gorra'], ['Camiseta coral', 50, 'cami', 0xe0553a], ['Camiseta turquesa', 50, 'cami', 0x1aa6a0], ['Camiseta amarilla', 50, 'cami', 0xf0bc2e], ['Camiseta azul', 50, 'cami', 0x2c5fc4], ['Camiseta verde', 50, 'cami', 0x4a9a44]];

export async function creaOcio(J) {
  const { D, jug, cam, ch, esc, veh, son, par, anima } = J, G = J.juego, Z = J.zona, TAC = matchMedia('(pointer:coarse)').matches;
  const p0 = new V3(), a = new V3(), b = new V3(), c = new V3(), d = new V3(), Q = new THREE.Quaternion(), S1 = new V3(), M4 = new THREE.Matrix4(), cerca = { point: new V3(), distance: 0, faceIndex: 0 };
  const agua = (x, z) => jug.agua(p0.set(x, 0, z)), suelo = (x, y, z, l = 6) => ch.suelo(x, y, z, l);
  const SIT = (D.sitios || []).map(([x, y, z, n, r]) => ({ x, y: z, z: -y, n, r: r || 8 }));
  const estorbo = []; for (const k in D.inst || {}) { const g = /palm|arbol|ceib|ficus|selva/.test(k) ? 1.3 : .8; if (!/hierba|flor|hoja/.test(k)) for (const v of D.inst[k]) estorbo.push(v[0], -v[1], g); }
  const limpio = (x, z, m) => { for (let i = 0; i < estorbo.length; i += 3) if (Math.abs(estorbo[i] - x) < m + estorbo[i + 2] && Math.abs(estorbo[i + 1] - z) < m + estorbo[i + 2]) return false; return true; };
  // suelo libre y seco en (x,z), cerca de la altura y0; devuelve la altura o null
  const seco = (x, y0, z, dy = .7) => { const y = suelo(x, y0 + 2.2, z, 4.5); if (y === null || Math.abs(y - y0) > dy) return null; const w = agua(x, z); if (w !== null && w > y - .05) return null; return ch.capsula(a.set(x, y + .04, z), .3, 1.6).lengthSq() < 1e-4 ? y : null; };

  // ---------------------------------------------------------------- dinero y marcador
  let dinero = Math.max(0, Math.round(lee('mc_dinero', 200))), goles = lee('mc_goles', 0);
  el(`<style>#oro{position:absolute;left:calc(max(18px,env(safe-area-inset-left)) + 66px);bottom:194px;display:flex;gap:6px;align-items:center;font-size:17px;font-weight:600;font-variant-numeric:tabular-nums;text-shadow:0 1px 4px #000a}#oro i{width:13px;height:13px;border-radius:50%;background:#ffc93c;box-shadow:inset 0 0 0 2px #b8860b}#oro em{font-style:normal;font-size:13px;opacity:.85;margin-left:6px}.tac #oro{top:122px;bottom:auto;left:calc(max(18px,env(safe-area-inset-left)) + 52px);font-size:15px}
#tienda .caja{width:min(440px,94vw);background:#0b2a33f2;border-radius:14px;padding:14px}#tienda .lista{max-height:min(62vh,440px);overflow:auto;touch-action:pan-y}#tienda .fila[disabled]{opacity:.45;cursor:default}.tac #acc{bottom:178px}</style>`, document.head);
  const oro = el('<div id="oro"><i></i><b></b><em></em></div>', document.querySelector('#hud'));
  const pinta = () => { oro.children[1].textContent = dinero; oro.children[2].textContent = goles ? 'Goles ' + goles : ''; };
  const gana = n => { dinero += n; localStorage.mc_dinero = dinero; pinta(); }; pinta();

  // ---------------------------------------------------------------- monedas escondidas (10 por zona)
  const MON = [], cogidas = new Set(lee('mc_monedas_' + Z, [])); { let s = 4177 + Z.length * 131; const az = () => (s = (s * 16807) % 2147483647) / 2147483647;
    for (let k = 0; k < 900 && MON.length < 10 && SIT.length; k++) { const t = SIT[k % SIT.length], q = az() * 6.283, r = 1.5 + az() * Math.min(26, t.r * 1.6 + 5), x = t.x + Math.cos(q) * r, z = t.z + Math.sin(q) * r, y = seco(x, t.y, z, 1.4); if (y === null || !limpio(x, z, .2) || MON.some(m => Math.hypot(m.x - x, m.z - z) < 7)) continue; MON.push({ x, y: y + .55, z, i: MON.length }); } }
  const monedas = new THREE.InstancedMesh(pieza(new THREE.CylinderGeometry(.17, .17, .035, 20), 0xffc22e, 0, 0, 0, Math.PI / 2), pintado(.28, .85), 10); monedas.frustumCulled = false; monedas.instanceMatrix.setUsage(THREE.DynamicDrawUsage); monedas.count = MON.length; esc.add(monedas);

  // ---------------------------------------------------------------- campo y balones
  const sitio = n => SIT.find(s => s.n === n) || SIT[0];
  const DONDE = { hotel: 'Playa', joya: 'Glorieta', chichen: 'Entrada', cenote: 'Entrada del cenote', valladolid: 'Plaza principal', xelha: 'Cala del sur' };
  const llano = (cx, y0, cz, r) => { const h = seco(cx, y0, cz, 1.2); if (h === null || !limpio(cx, cz, r * .6)) return null; for (let i = 0; i < 8; i++) { const q = i * .785, y = seco(cx + Math.cos(q) * r, h, cz + Math.sin(q) * r, .3); if (y === null) return null; } return h; };
  const busca_llano = (s, r, r0 = 0) => { for (let k = 0; k < 420; k++) { const q = k * 2.4, d0 = r0 + k * .09, x = s.x + Math.cos(q) * d0, z = s.z + Math.sin(q) * d0, y = llano(x, s.y, z, r); if (y !== null) return [x, y, z]; } return null; };
  // porterias en la playa del hotel: un campo estrecho a lo largo de la orilla
  let campo = null;
  if (Z === 'hotel') { const s = sitio('Playa'); const vale = (cx, cz, ux, uz, L) => { const h = seco(cx, s.y, cz, 1.6); if (h === null) return null; for (let i = -L - 1; i <= L + 1; i += 1.5) for (const j of [-2.4, 0, 2.4]) { const x = cx + ux * i - uz * j, z = cz + uz * i + ux * j; if (!limpio(x, z, .4) || seco(x, h, z, .8) === null) return null; } return h; };
    for (const L of [9, 7, 5]) { for (let k = 0; k < 900 && !campo; k++) { const q = k * 2.4, r = k * .06, x = s.x + Math.cos(q) * r, z = s.z + Math.sin(q) * r; for (const [ux, uz] of [[0, 1], [1, 0]]) { const h = vale(x, z, ux, uz, L); if (h !== null) { campo = { x, y: h, z, ux, uz, L, P: [] }; break; } } } if (campo) break; } }
  const AN = 1.7, AL = 1.7; // media anchura y altura de la porteria
  if (campo) { const P = [], { ux, uz, L } = campo, giro = Math.atan2(ux, uz); for (const e of [-1, 1]) { const x = campo.x + ux * L * e, z = campo.z + uz * L * e, y = suelo(x, campo.y + 2, z) ?? campo.y; campo.P.push({ x, y, z, e });
      const q = []; const tubo = (px, py, pz, l, rz, col = 0xf2f4f4, g = .055) => q.push(pieza(new THREE.CylinderGeometry(g, g, l, 8), col, px, py, pz, 0, 0, rz));
      // en local: la linea de gol en z=0, el fondo de la red hacia +z
      for (const sx of [-AN, AN]) { tubo(sx, AL / 2, 0, AL + .1, 0); tubo(sx, AL / 2, .85, AL, 0, 0xbfc6c8, .03); q.push(pieza(new THREE.BoxGeometry(.04, .04, .85), 0xbfc6c8, sx, AL, .425)); }
      tubo(0, AL, 0, AN * 2 + .1, Math.PI / 2);
      for (let i = 0; i <= 14; i++) { const px = -AN + i * AN / 7; q.push(pieza(new THREE.BoxGeometry(.012, AL, .012), 0xd8dede, px, AL / 2, .85)); q.push(pieza(new THREE.BoxGeometry(.012, .012, .85), 0xd8dede, px, AL, .425)); }
      for (let j = 0; j <= 7; j++) { const py = j * AL / 7; q.push(pieza(new THREE.BoxGeometry(AN * 2, .012, .012), 0xd8dede, 0, py, .85)); for (const sx of [-AN, AN]) q.push(pieza(new THREE.BoxGeometry(.012, .012, .85), 0xd8dede, sx, py, .425)); }
      for (const g of q) { g.rotateY(e > 0 ? giro : giro + Math.PI); g.translate(x, y, z); P.push(g); } }
    const m = new THREE.Mesh(mergeGeometries(P), pintado(.5)); m.castShadow = true; m.receiveShadow = true; esc.add(m); G.sitios.push({ x: campo.x, y: campo.y, z: campo.z, r: 7, n: 'Campo de fútbol' }); }
  const BAL = []; const nuevoBalon = (x, y, z) => BAL.push({ p: new V3(x, y + R, z), v: new V3(), ini: new V3(x, y + R, z), q: new THREE.Quaternion(), quieto: true, t: 0, gol: 0, libre: 0 });
  if (campo) { nuevoBalon(campo.x, suelo(campo.x, campo.y + 2, campo.z) ?? campo.y, campo.z); const x = campo.x + campo.uz * 1.8 + campo.ux * 2.5, z = campo.z - campo.ux * 1.8 + campo.uz * 2.5, y = seco(x, campo.y, z, 1); if (y !== null) nuevoBalon(x, y, z); }
  else { const s = sitio(DONDE[Z]); const h = busca_llano(s, 2.5, 3) || busca_llano(s, 1.2, 2); if (h) { nuevoBalon(...h); const o = busca_llano({ x: h[0] + 2.5, y: h[1], z: h[2] + 1.5 }, 1); if (o) nuevoBalon(...o); } }
  let balon = null; if (BAL.length) { const g = new THREE.IcosahedronGeometry(R, 3), P = g.attributes.position, col = new Float32Array(P.count * 3), V = new THREE.IcosahedronGeometry(1, 0).attributes.position, cen = [], v = new V3(); for (let i = 0; i < V.count; i++) { v.fromBufferAttribute(V, i).normalize(); if (!cen.some(o => o.distanceTo(v) < .1)) cen.push(v.clone()); } for (let i = 0; i < P.count; i += 3) { d.set(0, 0, 0); for (let j = 0; j < 3; j++) d.add(v.fromBufferAttribute(P, i + j)); d.normalize(); const k = cen.some(o => o.distanceTo(d) < .33) ? .02 : .8; col.fill(k, i * 3, i * 3 + 9); } g.setAttribute('color', new THREE.BufferAttribute(col, 3)); g.computeVertexNormals(); balon = new THREE.InstancedMesh(g, pintado(.45), BAL.length); balon.castShadow = true; balon.frustumCulled = false; balon.instanceMatrix.setUsage(THREE.DynamicDrawUsage); esc.add(balon); }
  const ponBalon = i => { const B = BAL[i]; balon.setMatrixAt(i, M4.compose(B.p, B.q, S1.setScalar(1))); balon.instanceMatrix.needsUpdate = true; }; BAL.forEach((_, i) => ponBalon(i));
  const vuelve = B => { B.p.copy(B.ini); B.v.set(0, 0, 0); B.quieto = true; B.gol = B.t = 0; };
  const marcaGol = B => { B.gol = 2.2; B.v.multiplyScalar(.12); goles++; localStorage.mc_goles = goles; gana(15); J.aviso('¡GOOOL! +15 monedas', 2.5); son.bien(); son.soplo(900, 1.6, .25, 'bandpass', .8, 1400); for (let i = 0; i < 60; i++) { const q = Math.random() * 6.28; par.mete(B.p.x, B.p.y + .5, B.p.z, Math.cos(q) * 2.5 * Math.random(), 2 + Math.random() * 3, Math.sin(q) * 2.5 * Math.random(), 1.2 + Math.random(), .05, i & 1 ? [2, 1.5, .3] : [.3, 1.4, 1.6], -5, 1); } J.evento?.('gol'); };
  // distancia a un poste o larguero y rebote
  const palo = (B, x0, y0, z0, x1, y1, z1) => { const ex = x1 - x0, ey = y1 - y0, ez = z1 - z0, t = lim(((B.p.x - x0) * ex + (B.p.y - y0) * ey + (B.p.z - z0) * ez) / (ex * ex + ey * ey + ez * ez), 0, 1); c.set(B.p.x - x0 - ex * t, B.p.y - y0 - ey * t, B.p.z - z0 - ez * t); const l = c.length(), m = R + .055; if (l >= m || l < 1e-4) return; c.divideScalar(l); B.p.addScaledVector(c, m - l); const vn = B.v.dot(c); if (vn < 0) { B.v.addScaledVector(c, -1.6 * vn); son.nota(520, 0, .25, .12, 'triangle'); } };
  const pasoBalon = (B, i, dt) => {
    if (B.libre > 0) B.libre -= dt;
    const jx = B.p.x - jug.p.x, jz = B.p.z - jug.p.z, dj = Math.hypot(jx, jz);
    if (!jug.monta && !jug.asiento && B.libre <= 0 && dj < .27 + R && Math.abs(B.p.y - jug.p.y - .4) < .9) { const nx = dj > .01 ? jx / dj : Math.sin(jug.rumbo), nz = dj > .01 ? jz / dj : Math.cos(jug.rumbo), k = Math.max(.6, (jug.vh || 0) * 1.25); B.p.x = jug.p.x + nx * (.28 + R); B.p.z = jug.p.z + nz * (.28 + R); B.v.x = nx * k; B.v.z = nz * k; if (k > 3) B.v.y = Math.max(B.v.y, k * .12); B.quieto = false; }
    if (B.gol > 0 && (B.gol -= dt) <= 0) { vuelve(B); ponBalon(i); return; }
    if (B.quieto) { if (dj > 30 && B.p.distanceToSquared(B.ini) > 900) { vuelve(B); ponBalon(i); } return; }
    const n = Math.min(10, Math.max(1, Math.ceil(B.v.length() * dt / .1))), h = dt / n; let apoyado = false, mojado = false;
    for (let s = 0; s < n; s++) {
      const x0 = B.p.x, z0 = B.p.z; B.v.y -= 9.8 * h; const w = agua(B.p.x, B.p.z);
      if (w !== null && B.p.y - R < w) { const k = lim((w - B.p.y + R) / (2 * R), 0, 1); mojado = true; B.v.y += 26 * k * h; B.v.multiplyScalar(Math.exp(-h * 2.4 * k)); }
      B.p.addScaledVector(B.v, h);
      if (ch.bvh.closestPointToPoint(B.p, cerca, 0, R)) { c.copy(B.p).sub(cerca.point); const l = c.length(); if (l < R && l > 1e-5) { c.divideScalar(l); B.p.addScaledVector(c, R - l); const vn = B.v.dot(c); if (vn < 0) { if (vn < -2.5) son.soplo(c.y > .7 ? 260 : 420, .09, Math.min(.2, -vn * .025), 'lowpass', 1); B.v.addScaledVector(c, -(vn < -1.2 ? 1.62 : 1) * vn); } if (c.y > .75) apoyado = true; } }
      if (campo) for (const P of campo.P) { if (Math.abs(B.p.x - P.x) > 4 || Math.abs(B.p.z - P.z) > 4) continue; const rx = campo.uz * AN, rz = -campo.ux * AN; palo(B, P.x + rx, P.y, P.z + rz, P.x + rx, P.y + AL, P.z + rz); palo(B, P.x - rx, P.y, P.z - rz, P.x - rx, P.y + AL, P.z - rz); palo(B, P.x + rx, P.y + AL, P.z + rz, P.x - rx, P.y + AL, P.z - rz);
        const s0 = ((x0 - P.x) * campo.ux + (z0 - P.z) * campo.uz) * P.e, s1 = ((B.p.x - P.x) * campo.ux + (B.p.z - P.z) * campo.uz) * P.e; if (!B.gol && s0 <= 0 && s1 > 0 && Math.abs((B.p.x - P.x) * campo.uz - (B.p.z - P.z) * campo.ux) < AN - .06 && B.p.y - P.y < AL) marcaGol(B); }
    }
    if (apoyado) { const k = Math.exp(-dt * (B.p.y < 2.6 && D.amb.playa ? 1.1 : .75)); B.v.x *= k; B.v.z *= k; }
    const vh = Math.hypot(B.v.x, B.v.z); if (vh > .05) { c.set(B.v.z, 0, -B.v.x).normalize(); B.q.premultiply(Q.setFromAxisAngle(c, vh * dt / R * (apoyado ? 1 : .5))); }
    B.t = mojado ? B.t + dt : 0; if (B.p.y < (jug.fondo ?? -30) + 2 || B.t > 45 && dj > 8) vuelve(B); else if (apoyado && !mojado && B.v.lengthSq() < .06) { B.quieto = true; B.v.set(0, 0, 0); }
    ponBalon(i);
  };
  const chuta = () => { if (!balon_) return; const B = balon_, fx = -Math.sin(jug.yaw), fz = -Math.cos(jug.yaw), fuerte = (jug.vh || 0) > 2.4 || jug.corre || jug.t.ShiftLeft || jug.t.ShiftRight, k = fuerte ? 17 : 10.5; B.v.set(fx * k, k * lim(.17 + (jug.pitch + .12) * .55, .03, .6), fz * k); B.quieto = false; B.libre = .4; jug.rumbo = Math.atan2(fx, fz); jug.cuerpo.rotation.y = jug.rumbo; son.golpe(fuerte ? 9 : 5); J.evento?.('chuta'); };

  // ---------------------------------------------------------------- pesca
  const H = {}; for (const h of anima.huesos) H[h.name] = h;
  const palos = new THREE.InstancedMesh(new THREE.CylinderGeometry(1, 1, 1, 6).translate(0, .5, 0), new THREE.MeshStandardNodeMaterial({ roughness: .6 }), 2); palos.setColorAt(0, new THREE.Color(0x4a2c18)); palos.setColorAt(1, new THREE.Color(0xdfe8ea)); palos.frustumCulled = false; palos.visible = false; palos.instanceMatrix.setUsage(THREE.DynamicDrawUsage); esc.add(palos);
  const corcho = new THREE.Mesh(mergeGeometries([pieza(new THREE.SphereGeometry(.11, 14, 7, 0, 6.29, 0, 1.571), 0xd8311f), pieza(new THREE.SphereGeometry(.11, 14, 7, 0, 6.29, 1.571, 1.571), 0xf4f1e8), pieza(new THREE.CylinderGeometry(.012, .012, .12, 6), 0xf4f1e8, 0, .15, 0)]), pintado(.35)); corcho.visible = false; esc.add(corcho);
  const colPez = uniform(new THREE.Color(1, 1, 1)); const pez = new THREE.Mesh(mergeGeometries([pieza(new THREE.SphereGeometry(.2, 16, 10).scale(.34, .55, 1), 0xffffff), pieza(new THREE.ConeGeometry(.1, .14, 4).scale(.15, 1, 1), 0xbbbbbb, 0, 0, -.25, Math.PI / 2), pieza(new THREE.ConeGeometry(.06, .1, 4).scale(.15, 1, 1), 0xbbbbbb, 0, .13, -.01, -.5), pieza(new THREE.SphereGeometry(.014, 8, 6), 0x050505, .058, .025, .13), pieza(new THREE.SphereGeometry(.014, 8, 6), 0x050505, -.058, .025, .13)]), (() => { const m = pintado(.3, .25); m.colorNode = colPez.mul(attribute('color', 'vec3')); return m; })()); pez.visible = false; esc.add(pez);
  let pe = null; const P0 = new V3(), P1 = new V3(), mano = new V3(), punta = new V3(); let tPez = 0;
  // hay agua delante, a menos de 8 m, sin pared en medio? Deja el punto en `lejos`
  const lejos = new V3(); const hayAgua = () => mira(jug.yaw - .45) || mira(jug.yaw); const mira = g => { const fx = -Math.sin(g), fz = -Math.cos(g); let ok = false; for (let k = 1.4; k < 8; k += .6) { const x = jug.p.x + fx * k, z = jug.p.z + fz * k, i = jug.aguas.findIndex(q => q.en(x, z) !== null); if (i < 0) continue; if (Z === 'hotel' && D.agua?.[i] && D.agua[i].t !== 'canal') return false; /* en las piscinas del hotel no se pesca */ const w = jug.aguas[i].en(x, z); if (w > jug.p.y + .9 || jug.p.y - w > 7) continue; const f = suelo(x, w + .3, z, 25); if (f !== null && f > w - .12) { if (ok) break; continue; } lejos.set(x, w, z); ok = true; if (k > 4.5) break; }
    if (!ok) return false; a.set(jug.p.x, jug.p.y + 1.5, jug.p.z); b.set(lejos.x, lejos.y + .25, lejos.z).sub(a); const l = b.length(); return !ch.rayo(a, b.divideScalar(l), l - .15); };
  const lanza = () => { if (pe || !hayAgua()) return; const fx = lejos.x - jug.p.x, fz = lejos.z - jug.p.z; jug.rumbo = Math.atan2(fx, fz); jug.cuerpo.rotation.y = jug.rumbo; jug.vel.set(0, 0, 0); pe = { e: 'lanza', t: 0, o: jug.p.clone(), x: lejos.x, w: lejos.y, z: lejos.z }; palos.visible = corcho.visible = true; pez.visible = false; son.soplo(1400, .45, .12, 'bandpass', 2, 3200); };
  const recoge = () => { pe = null; palos.visible = corcho.visible = false; };
  const captura = () => { const f = PECES[Math.random() ** 1.5 * PECES.length | 0], k = Math.random() ** 2, kg = Math.round((f[1] + (f[2] - f[1]) * k) * 10) / 10, val = Math.max(2, Math.round(kg * f[3])), rec = lee('mc_record', null), mejor = !rec || kg > rec.kg; if (mejor) localStorage.mc_record = JSON.stringify({ n: f[0], kg }); gana(val); const t = kg.toFixed(1).replace('.', ','); J.aviso(`${f[0]} de ${t} kg: +${val} monedas. ${mejor ? '¡Récord!' : 'Récord: ' + rec.n + ', ' + rec.kg.toFixed(1).replace('.', ',') + ' kg'}`, 5); son.chapuzon(.7); son.bien(); par.salpica(a.set(pe.x, pe.w, pe.z), .9); colPez.value.set(f[4]); pez.scale.setScalar(.6 + Math.min(1.2, Math.cbrt(kg) * .32)); pez.visible = true; tPez = 3; recoge(); J.evento?.('pez'); };
  const tira = () => { if (!pe) return; if (pe.e === 'pica') captura(); else if (pe.e === 'espera' || pe.t > .5) { recoge(); son.soplo(1800, .25, .08); } };
  const entre = (i, p, q, g) => { b.copy(q).sub(p); const l = b.length(); Q.setFromUnitVectors(UP, b.divideScalar(l || 1)); palos.setMatrixAt(i, M4.compose(p, Q, S1.set(g, l, g))); };
  const pasoPesca = (dt, t) => {
    if (tPez > 0) { tPez -= dt; pez.position.set(jug.p.x + Math.sin(jug.rumbo) * .45 - Math.cos(jug.rumbo) * .55, jug.p.y + 1.6, jug.p.z + Math.cos(jug.rumbo) * .45 + Math.sin(jug.rumbo) * .55); pez.rotation.set(Math.sin(t * .02) * .12, jug.rumbo + 1.571, 0); if (tPez <= 0) pez.visible = false; }
    if (!pe) return; const mv = jug.monta; if (Math.hypot(jug.p.x - pe.o.x, jug.p.z - pe.o.z) > 1.2 || jug.hondo > 1 && !mv || J.accion?.caido || jug.asiento) { recoge(); return; }
    pe.t += dt; H.RightHand.getWorldPosition(mano); const s = Math.sin(jug.rumbo), k = Math.cos(jug.rumbo); const alza = pe.e === 'pica' ? 1.25 : 1.05; punta.set(mano.x + s * 1.3 - k * .4, mano.y + alza, mano.z + k * 1.3 + s * .4);
    let y = pe.w + .08 + Math.sin(t * .003) * .012; P1.set(pe.x, y, pe.z);
    if (pe.e === 'lanza') { const u = Math.min(1, pe.t / .7); P1.lerpVectors(punta, P1, u); P1.y += Math.sin(u * 3.14) * 1.3; if (u >= 1) { pe.e = 'espera'; pe.t = 0; pe.T = 3 + Math.random() * 9; son.soplo(1600, .2, .12, 'bandpass', 1, 700); par.salpica(P0.set(pe.x, pe.w, pe.z), .25); } }
    else if (pe.e === 'espera') { if (pe.t > pe.T) { pe.e = 'pica'; pe.t = 0; son.soplo(500, .3, .5, 'lowpass', 1, 200); son.nota(660, 0, .12, .14, 'triangle'); son.nota(880, .14, .18, .14, 'triangle'); par.salpica(P0.set(pe.x, pe.w, pe.z), .45); J.aviso('¡Pica! Tira ya', 1.4); } }
    else { P1.y = pe.w - .03 - Math.abs(Math.sin(pe.t * 14)) * .05; if (pe.t > 1.5) { pe.e = 'espera'; pe.t = 0; pe.T = 3 + Math.random() * 9; J.aviso('Se ha escapado', 1.6); } }
    corcho.position.copy(P1); entre(0, mano, punta, .016); entre(1, punta, P1, .004); palos.instanceMatrix.needsUpdate = true;
  };

  // ---------------------------------------------------------------- ropa: camiseta teñida y accesorios en la cabeza
  const ropa = { gorro: null, gafas: 0, cami: 0, ...lee('mc_ropa', {}) }, tengo = new Set(lee('mc_tengo', []));
  const camis = []; jug.cuerpo.traverse(m => { if (m.isMesh && /^(camiseta|tela_coral|tela_petroleo)$/.test(m.material.name)) camis.push([m, m.material]); });
  const tinte = uniform(new THREE.Color(1, 1, 1)), base = mat('camiseta'), teñida = base.clone(); teñida.name = 'camiseta_ocio'; teñida.colorNode = base.colorNode.mul(tinte); if (base.emissiveNode) teñida.emissiveNode = base.emissiveNode.mul(tinte); if (base.normalNode) teñida.normalNode = base.normalNode; if (base.aoNode) teñida.aoNode = base.aoNode;
  const cabeza = H.Head, enCuerpo = new THREE.Matrix4(), acc = new THREE.Mesh(new THREE.BufferGeometry(), pintado(.75)); acc.frustumCulled = false; acc.castShadow = true;
  if (cabeza) { jug.cuerpo.updateMatrixWorld(true); enCuerpo.copy(cabeza.matrixWorld).invert().multiply(jug.cuerpo.matrixWorld); acc.applyMatrix4(enCuerpo); cabeza.add(acc); }
  const hz = cabeza ? cabeza.getWorldPosition(new V3()).applyMatrix4(M4.copy(jug.cuerpo.matrixWorld).invert()).z : 0;
  const viste = () => {
    for (const [m, o] of camis) m.material = ropa.cami ? teñida : o; if (ropa.cami) tinte.value.set(ropa.cami);
    const q = [], z = hz + .015;
    if (ropa.gorro === 'paja') q.push(pieza(new THREE.CylinderGeometry(.215, .225, .012, 24), 0xd9b56a, 0, 1.69, z, -.1), pieza(new THREE.CylinderGeometry(.09, .114, .09, 20), 0xd9b56a, 0, 1.737, z - .005, -.1), pieza(new THREE.CylinderGeometry(.109, .117, .028, 20, 1, true), 0x7a3326, 0, 1.708, z - .002, -.1));
    if (ropa.gorro === 'gorra') q.push(pieza(new THREE.SphereGeometry(.12, 20, 8, 0, 6.29, 0, 1.571).scale(1, .82, 1.1), 0x1d4f9e, 0, 1.662, z), pieza(new THREE.CylinderGeometry(.085, .085, .012, 20, 1, false, -1.571, 3.14).scale(1, 1, 1.2), 0x163c78, 0, 1.668, z + .105, .1));
    if (ropa.gafas) { for (const x of [-.035, .035]) q.push(pieza(new THREE.CylinderGeometry(.027, .027, .006, 18).scale(1.12, 1, .85), 0x07090b, x, 1.615, z + .105, Math.PI / 2), pieza(new THREE.BoxGeometry(.006, .006, .12), 0x2a2a2a, x * 2.05, 1.62, z + .045)); q.push(pieza(new THREE.BoxGeometry(.02, .005, .005), 0x2a2a2a, 0, 1.623, z + .108)); }
    acc.geometry.dispose(); acc.visible = q.length > 0; acc.geometry = q.length ? mergeGeometries(q) : new THREE.BufferGeometry(); localStorage.mc_ropa = JSON.stringify(ropa);
  }; viste();

  // ---------------------------------------------------------------- puestos y bares
  const TIPO = n => /(^|\s)(tienda|puestos|taquillas?)(\s|$)/i.test(n) ? 'tienda' : /(^|\s)café(\s|$)/i.test(n) ? 'cafe' : /(^|\s)restaurante(\s|$)/i.test(n) ? 'comer' : /(^|\s)bar(\s|$)/i.test(n) ? 'bar' : null;
  const TI = SIT.filter(s => TIPO(s.n)).map(s => ({ ...s, tipo: TIPO(s.n) })); if (!TI.length && SIT.length) { const s = SIT.find(q => /^Entrada/.test(q.n)) || SIT[0]; TI.push({ ...s, tipo: 'bar' }); }
  const panel = el('<div id="tienda" class="capa"><div class="caja"><header><b></b><button data-x>Cerrar</button></header><div class="lista"></div><p></p></div></div>', document.body), lista = panel.querySelector('.lista'), titulo = panel.querySelector('b'), pie = panel.querySelector('p'); let abierta = null;
  const cierra = () => { abierta = null; panel.classList.remove('si'); }; panel.querySelector('[data-x]').onclick = cierra; panel.onclick = e => { if (e.target === panel) cierra(); };
  const balas = () => { const A = J.accion; return A && !A.tranquilo ? ['pistola', 'escopeta', 'fusil', 'bengala', 'arpon'].filter(k => A.bolsa[k]) : null; };
  const compra = (n, precio, que, v) => {
    const clave = que + ':' + v, ya = tengo.has(clave);
    if (que === 'vida' || que === 'balas' || !ya) { if (dinero < precio) { J.aviso('No te llegan las monedas', 2); son.clic(); return; } gana(-precio); }
    if (que === 'vida') { if (J.accion) J.accion.vida = Math.min(100, J.accion.vida + v); J.aviso(n + ': qué bien sienta', 2); }
    else if (que === 'balas') { const A = J.accion, t = { pistola: 24, escopeta: 12, fusil: 60, bengala: 4, arpon: 8 }; for (const k of balas() || []) A.bolsa[k][1] += t[k]; localStorage.mc_armas = JSON.stringify(A.bolsa); const e = document.querySelector('#arma span'); if (e?.textContent && A.bolsa[A.arma]?.[1] !== undefined) e.textContent = A.bolsa[A.arma][0] + ' / ' + A.bolsa[A.arma][1]; J.aviso('Munición repuesta', 2); }
    else { tengo.add(clave); localStorage.mc_tengo = JSON.stringify([...tengo]); ropa[que] = ya && ropa[que] === v ? (que === 'gorro' ? null : 0) : v; viste(); J.aviso(n + (ropa[que] ? ': ya lo llevas' : ': guardado'), 2); }
    son.coge(); J.evento?.('compra'); menu();
  };
  const menu = () => {
    const s = abierta; if (!s) return; titulo.textContent = s.n; const L = CARTA[s.tipo].concat(ROPA); if (balas()?.length) L.push(['Caja de munición', 40, 'balas', 1]); lista.textContent = '';
    for (const [n, precio, que, v] of L) { const esRopa = que !== 'vida' && que !== 'balas', ya = esRopa && tengo.has(que + ':' + v), q = el(`<button class="fila"><span><b>${n}</b>${que === 'vida' ? 'Salud +' + v : esRopa ? (ya ? (ropa[que] === v ? 'Puesto. Toca para quitar' : 'Ya es tuyo') : 'Para vestir') : 'Para las armas que llevas'}</span><em>${ya ? (ropa[que] === v ? 'Quitar' : 'Poner') : precio + ' monedas'}</em></button>`, lista); q.disabled = !ya && dinero < precio; q.onclick = () => compra(n, precio, que, v); }
    pie.textContent = `Tienes ${dinero} monedas. Se ganan pescando, marcando goles, con misiones y con las monedas escondidas.`;
  };
  const abre = s => { abierta = s; document.exitPointerLock?.(); menu(); panel.classList.add('si'); son.clic(); };
  addEventListener('keydown', e => { if (e.code === 'Escape' || e.code === 'KeyT' || e.code === 'KeyM') cierra(); });

  // ---------------------------------------------------------------- lo que da el boton de accion (objetos ya hechos, no se crean al preguntar)
  const A_chuta = { x: 'Chutar', f: chuta }, A_recoge = { x: TAC ? 'Recoger' : 'Recoger el sedal', f: tira }, A_tira = { x: '¡Tira!', f: tira }, A_pesca = { x: 'Pescar', f: lanza }, A_cierra = { x: 'Cerrar', f: cierra }, A_tienda = TI.map(s => ({ x: TAC ? 'Comprar' : 'Comprar · ' + s.n, f: () => abre(s) }));
  let balon_ = null, parado = 0, dicho = 0;
  const hayBalon = () => { if (jug.monta || jug.asiento) return null; let m = null, md = 1.25; for (const B of BAL) { const q = Math.hypot(B.p.x - jug.p.x, B.p.z - jug.p.z); if (q < md && Math.abs(B.p.y - jug.p.y - .3) < .9 && !B.gol) { md = q; m = B; } } return m; };
  const tiendaCerca = k => { for (let i = 0; i < TI.length; i++) { const s = TI[i]; if (Math.hypot(s.x - jug.p.x, s.z - jug.p.z) < (k || Math.min(s.r, 8)) && Math.abs(s.y - jug.p.y) < 2) return A_tienda[i]; } return null; };
  const sillaCerca = () => { for (const s of G.as) if (Math.abs(s.p.x - jug.p.x) < 1.35 && Math.abs(s.p.z - jug.p.z) < 1.35) return true; return false; };
  const O = J.ocio = {
    // manda sobre todo lo demas: sedal echado, tienda abierta o pescar desde una barca parada mirando a un lado
    fijo: () => { if (abierta) return A_cierra; if (pe) return pe.e === 'pica' ? A_tira : A_recoge; const v = jug.monta; if (v && v.agua && parado > 1) { const q = jug.yaw + Math.PI - v.r; if (Math.abs(Math.sin(q)) > .8 && hayAgua()) return A_pesca; } return null; },
    // antes que vehiculos y gente: balon a los pies o mostrador al lado
    busca: () => { if (jug.monta || jug.asiento) return null; balon_ = hayBalon(); if (balon_) return A_chuta; return tiendaCerca(1.6) || (sillaCerca() ? null : tiendaCerca(3)); },
    // si no hay otra cosa que hacer
    fin: () => { if (jug.monta || jug.asiento || jug.hondo > .9) return null; const t = tiendaCerca(); if (t) return t; return jug.suelo && hayAgua() ? A_pesca : null; },
    BAL, MON, TI, campo, chuta, lanza, tira, abre, cierra, compra, get pesca() { return pe; }, get dinero() { return dinero; }, gana
  };

  // ---------------------------------------------------------------- misiones
  const conPesca = !!(D.agua?.length || D.amb.playa);
  if (campo) G.MS.push({ n: 'Gol en la arena', d: 'Un balón, dos porterías y un capricho después.', p: [{ t: 'ir', s: 'Campo de fútbol', x: 'Ve al campo de la playa' }, { t: 'gol', x: 'Marca un gol (E para chutar)' }, { t: 'compra', x: 'Cómprate algo en un bar' }] });
  if (conPesca) G.MS.push({ n: 'Pescador con suerte', d: 'Lanza el sedal y tira cuando pique.', p: [{ t: 'pez', x: 'Pesca un pez desde la orilla o un muelle' }, { t: 'compra', x: 'Gasta las monedas en un bar o puesto' }] });
  if (cogidas.size < MON.length) G.MS.push({ n: 'Monedas perdidas', d: 'Hay diez escondidas y giran al sol.', p: [{ t: 'moneda', x: 'Encuentra una moneda escondida' }, { t: 'compra', x: 'Date un capricho en un bar o puesto' }] });

  // ---------------------------------------------------------------- cada cuadro
  const gira = new THREE.Quaternion(); let miAnt = null, tM = 0;
  const ponMoneda = (m, i) => monedas.setMatrixAt(i, M4.compose(a.set(m.x, cogidas.has(m.i) ? -999 : m.y, m.z), gira, S1.setScalar(1)));
  MON.forEach(ponMoneda);
  J.cada.push((dt, t) => {
    if (J.para) return;
    gira.setFromAxisAngle(UP, t * .0025);
    for (let i = 0; i < MON.length; i++) { const m = MON[i]; if (cogidas.has(m.i)) continue; const x = m.x - jug.p.x, z = m.z - jug.p.z, q = x * x + z * z; if (q < .8 && Math.abs(m.y - jug.p.y - .7) < 1.2) { cogidas.add(m.i); localStorage['mc_monedas_' + Z] = JSON.stringify([...cogidas]); gana(10); son.coge(); J.aviso(`Moneda ${cogidas.size} de ${MON.length}: +10`, 2); J.evento?.('moneda'); ponMoneda(m, i); monedas.instanceMatrix.needsUpdate = true; } else if (q < 3600) { ponMoneda(m, i); monedas.instanceMatrix.needsUpdate = true; } }
    for (let i = 0; i < BAL.length; i++) pasoBalon(BAL[i], i, dt);
    pasoPesca(dt, t);
    const v = jug.monta; if (v && v.agua && Math.abs(v.v) < .7) { parado += dt; if (parado > 2 && !dicho) { dicho = 1; J.aviso('Con la barca parada, mira a un lado para pescar', 4); } } else parado = 0;
    const mi = G.mi; if (miAnt && mi !== miAnt && G.ip >= miAnt.p.length) { gana(50); setTimeout(J.aviso, 2600, 'Misión cumplida: +50 monedas', 2.5); } miAnt = mi;
    if (abierta && (tM += dt) > .5) { tM = 0; if (Math.hypot(abierta.x - jug.p.x, abierta.z - jug.p.z) > 11) cierra(); }
  });
  return O;
}
