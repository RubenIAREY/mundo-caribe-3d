// Miles de copias con pocas llamadas: cada poco se eligen las visibles, cerca con detalle y lejos simplificadas
import * as THREE from 'three/webgpu';
import { Q as QM, mat } from './mats.js'; import { reduce, ralea, tris } from './lod.js';
export function geoLimpia(me) { me.updateWorldMatrix(true, false); const g = new THREE.BufferGeometry(), s = me.geometry; for (const k of ['position', 'normal', 'uv', 'color']) { const a = s.attributes[k]; if (!a) continue; const n = k === 'color' ? 3 : a.itemSize, v = new Float32Array(a.count * n); for (let i = 0; i < a.count; i++) for (let j = 0; j < n; j++) v[i * n + j] = a.getComponent(i, j); g.setAttribute(k, new THREE.BufferAttribute(v, n)); } if (s.index) g.setIndex(new THREE.BufferAttribute(new Uint32Array(s.index.array), 1)); g.applyMatrix4(me.matrixWorld); return g; }
export function protos(gltf, P = {}) { gltf.scene.updateMatrixWorld(true); for (const o of [...gltf.scene.children]) { const L = []; o.traverse(q => { if (q.isMesh) L.push([geoLimpia(q), q.material.name]); }); P[o.name] = L; } return P; }
const TIPO = n => /^(washi|coco|real)/.test(n) ? 'palma' : /^(arbol|ceiba|selva|seto|duna|croton|verde|uva|gram|lirio|cesped)/.test(n) ? 'mata' : '';
const LEJOS = { selva_a: 2600, selva_b: 2600,  mesita: 90, lirio: 60, graminea: 75, croton: 130, verde_a: 150, duna_b: 170, tumbona: 260, tumbona_toalla: 260, pasamanos_piscina: 60, seto: 220 };
const CERCA = { palma: 48, mata: 22, bahia: 60, '': 1e9 };
// a partir de estos metros, los rameados de las matas van con la mitad de ramillas
const MUY = [[/^selva/, 105], [/^seto/, 75], [/^(croton|verde|uva|duna)/, 85], [/^(arbol|ceiba)/, 160]];
export class Instancias {
  constructor(esc, P, I) {
    this.g = []; this.f = new THREE.Frustum(); this.m = new THREE.Matrix4(); this.k = 1;
    for (const [n, L] of Object.entries(I)) {
      if (!P[n]) { console.warn('sin pieza', n); continue; } const t = TIPO(n), tm = n.startsWith('bahia') ? 'bahia' : t; const N = L.length, MT = L.map(([x, y, z, g, e]) => new THREE.Matrix4().compose(new THREE.Vector3(x, z, -y), new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), g), new THREE.Vector3(e, e, e)));
      const haz = (p, l1, lod, hecha) => p.map(([g, m]) => { const o = new THREE.InstancedMesh(g, mat(m, m.startsWith('hoja') || t === 'palma' ? t : ''), N); o.frustumCulled = false; const v = m.startsWith('vidrio'); o.castShadow = !v && !(l1 && QM.mitad && !hecha) && !/^(lirio|cesped|graminea|selva|farolillo|mesa_puesta|lampara|copa|plato)/.test(n) && !(l1 && tm === 'mata' && !/^(arbol|ceiba)/.test(n)) && !(tm === 'bahia' && !/^(blanco|crema|caliza|losa)/.test(m)); o.receiveShadow = !v; if (v) o.renderOrder = 3; o.count = 0; o.name = n + (l1 ? '_l1' : ''); if (lod) o.layers.set(l1 ? 2 : 5); esc.add(o); return o; });
      const r = Math.max(...P[n].map(([g]) => { g.computeBoundingSphere(); return g.boundingSphere.center.length() + g.boundingSphere.radius; })); let hecha = 0, l1 = P[n + '_l1'], cerca = /^(arbol|ceiba)/.test(n) ? 40 : CERCA[tm]; if (!l1 && !t && tris(P[n]) > 300) { l1 = P[n].map(([g, m]) => [reduce(g, .3, .025), m]); if (tris(l1) < tris(P[n]) * .8) { cerca = Math.max(22, r * 17); hecha = 1; } else l1 = null; }
      const muy = l1 && MUY.find(q => q[0].test(n)), l2 = muy && l1.map(([g, m]) => [m.startsWith('hoja') ? ralea(g) : reduce(g, .5, .04), m]);
      this.g.push({ n, L: L.map(v => [v[0], v[2], -v[1], v[4]]), MT, a: haz(P[n], 0, l1), b: l1 ? haz(l1, 1, 1, hecha) : null, c: l2 ? haz(l2, 1, 1) : null, muy: muy ? muy[1] : 1e9, cerca, lejos: LEJOS[n] || (t || /^bahia/.test(n) ? 900 : r < .8 ? 70 : r < 1.6 ? 110 : r < 2.6 ? 190 : 900), r }); if (r < 1.1) { const q = this.g[this.g.length - 1]; for (const o of [...q.a, ...(q.b || []), ...(q.c || [])]) o.layers.set(1); }
    }
  }
  actualiza(cam, calidad = this.k) {
    this.m.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse); this.f.setFromProjectionMatrix(this.m, this.sis || THREE.WebGPUCoordinateSystem); const s = new THREE.Sphere(), c = cam.position; let vis = 0;
    for (const g of this.g) { let a = 0, b = 0, q = 0; for (let i = 0; i < g.L.length; i++) { const [x, y, z, e] = g.L[i], d = Math.hypot(x - c.x, z - c.z); if (d > g.lejos * calidad) continue; s.center.set(x, y, z); s.radius = g.r * e; if (d > 45 && !this.f.intersectsSphere(s)) continue; if (g.c && d > g.muy * calidad) { for (const o of g.c) g.MT[i].toArray(o.instanceMatrix.array, q * 16); q++; } else if (g.b && d > g.cerca * calidad) { for (const o of g.b) g.MT[i].toArray(o.instanceMatrix.array, b * 16); b++; } else { for (const o of g.a) g.MT[i].toArray(o.instanceMatrix.array, a * 16); a++; } }
      const fin = (L, n) => { for (const o of L) { o.count = n; o.visible = n > 0; o.instanceMatrix.clearUpdateRanges(); o.instanceMatrix.addUpdateRange(0, n * 16); o.instanceMatrix.needsUpdate = true; } }; fin(g.a, a); if (g.b) fin(g.b, b); if (g.c) fin(g.c, q); vis += a + b + q; } return vis;
  }
}
