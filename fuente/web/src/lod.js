// Versiones lejanas hechas al cargar: menos triangulos con los mismos vertices, y rameados clareados
import * as THREE from 'three/webgpu';
import { MeshoptSimplifier as MS } from 'three/addons/libs/meshopt_simplifier.module.js';
export const listo = MS.ready;
export const tris = L => L.reduce((s, [g]) => s + (g.index ? g.index.count : g.attributes.position.count) / 3, 0);
const otro = (g, idx) => { const n = new THREE.BufferGeometry(); for (const k in g.attributes) n.setAttribute(k, g.attributes[k]); n.setIndex(new THREE.BufferAttribute(idx, 1)); return n; };
export function reduce(g, parte, error) {
  if (!g.index || g.index.count < 120) return g; const p = g.attributes.position, V = new Float32Array(p.count * 3); for (let i = 0; i < p.count; i++) { V[i * 3] = p.getX(i); V[i * 3 + 1] = p.getY(i); V[i * 3 + 2] = p.getZ(i); }
  const I = new Uint32Array(g.index.array), [r] = MS.simplify(I, V, 3, Math.floor(I.length * parte / 3) * 3, error); return r.length >= 3 ? otro(g, r) : g;
}
// hojas: se queda una de cada dos ramillas, mas grande, para que la copa tape lo mismo
export function ralea(g, crece = 1.38) {
  if (!g.index) return g; const p = g.attributes.position, I = g.index.array, raiz = new Int32Array(p.count).map((_, i) => i), busca = i => { while (raiz[i] !== i) i = raiz[i] = raiz[raiz[i]]; return i; }, une = (a, b) => { raiz[busca(a)] = busca(b); };
  const sitio = new Map(); for (let i = 0; i < p.count; i++) { const k = `${Math.round(p.getX(i) * 1e3)},${Math.round(p.getY(i) * 1e3)},${Math.round(p.getZ(i) * 1e3)}`; const j = sitio.get(k); j === undefined ? sitio.set(k, i) : une(i, j); }
  for (let t = 0; t < I.length; t += 3) { une(I[t], I[t + 1]); une(I[t], I[t + 2]); }
  const trozos = new Map(); for (let t = 0; t < I.length; t += 3) { const r = busca(I[t]); (trozos.get(r) || trozos.set(r, []).get(r)).push(I[t], I[t + 1], I[t + 2]); }
  if (trozos.size < 24) return g; const n = g.clone(), P = n.attributes.position, fin = []; let k = 0;
  for (const T of trozos.values()) { if (k++ % 2) continue; const v = [...new Set(T)]; let x = 0, y = 0, z = 0; for (const i of v) { x += p.getX(i); y += p.getY(i); z += p.getZ(i); } x /= v.length; y /= v.length; z /= v.length; for (const i of v) P.setXYZ(i, x + (p.getX(i) - x) * crece, y + (p.getY(i) - y) * crece, z + (p.getZ(i) - z) * crece); fin.push(...T); }
  n.setIndex(new THREE.BufferAttribute(new Uint32Array(fin), 1)); return n;
}
// parte una malla en rejilla en trozos, para no dibujar los que quedan fuera de la vista
export function trocea(me, cortesX = [], cortesZ = []) {
  const g = me.geometry, p = g.attributes.position, I = g.index.array, cubos = new Map(), lado = (L, v) => { let i = 0; while (i < L.length && v > L[i]) i++; return i; };
  for (let t = 0; t < I.length; t += 3) { const k = lado(cortesX, p.getX(I[t])) * 100 + lado(cortesZ, p.getZ(I[t])); (cubos.get(k) || cubos.set(k, []).get(k)).push(I[t], I[t + 1], I[t + 2]); }
  const grupo = new THREE.Group(); grupo.name = me.name; grupo.position.copy(me.position);
  for (const T of cubos.values()) { const n = otro(g, new Uint32Array(T)), caja = new THREE.Box3(), a = new THREE.Vector3(); for (const i of T) caja.expandByPoint(a.fromBufferAttribute(p, i)); caja.expandByScalar(2.5); n.boundingBox = caja; n.boundingSphere = caja.getBoundingSphere(new THREE.Sphere()); const m = new THREE.Mesh(n, me.material); m.name = me.name; m.renderOrder = me.renderOrder; m.receiveShadow = me.receiveShadow; m.castShadow = me.castShadow; m.layers.mask = me.layers.mask; grupo.add(m); }
  return grupo;
}
// que ve cada camara: 0 todo, 1 pequeno (sin reflejo ni sombra lejana), 2 lejanas, 3 gente en pantalla, 4 gente simple (sombra y reflejo), 5 cercanas
const de = (...c) => c.reduce((m, i) => m | 1 << i, 0);
export const CAPAS = { principal: de(0, 1, 2, 3, 5), reflejo: de(0, 2, 4, 5), sombra: (i, n) => !i ? de(0, 1, 4, 5) : i === n - 1 && n > 2 ? de(0, 2) : de(0, 2, 4, 5) };
