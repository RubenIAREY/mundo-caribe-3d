// Luz calculada en Blender: dos rejillas a la vez, la de fuera (A) y la del interior donde esta la persona (B)
import * as THREE from 'three/webgpu';
import { texture3D, uniform, vec3, float, positionWorld, normalWorld, Fn, If, select, step, clamp, min, max, mix, smoothstep } from 'three/tsl';
import { luz, U } from './mats.js';
const t3 = (d, k) => { const t = new THREE.Data3DTexture(d, k[0], k[2], k[1] * 12); t.format = THREE.RGBAFormat; t.type = THREE.UnsignedByteType; t.minFilter = t.magFilter = THREE.LinearFilter; t.unpackAlignment = 1; t.needsUpdate = true; return t; };
const nulo = t3(new Uint8Array(4 * 12 * 8).fill(0), [2, 2, 2]);
const caja = () => ({ o: uniform(new THREE.Vector3(1e6, 1e6, 1e6)), d: uniform(new THREE.Vector3(1, 1, 1)), k: uniform(new THREE.Vector3(2, 2, 2)), t: texture3D(nulo) });
const A = caja(), B = caja(), esc = uniform(new THREE.Vector2(1, 1)), hay = uniform(0);
// devuelve [rebote rgb, cielo] y [lampara rgb] segun la normal
const lee = (C, lam, p, n) => { const g = clamp(p.sub(C.o).div(C.d), vec3(0), C.k.sub(1)), u = g.x.add(.5).div(C.k.x), v = g.z.add(.5).div(C.k.z), y = g.y.add(.5), D = C.k.y.mul(12), q = n.mul(n), s = i => { const w = C.t.sample(vec3(u, v, y.add(C.k.y.mul(i.add(lam))).div(D))).level(0); return w.mul(w); };
  return s(select(n.x.greaterThan(0), float(0), float(1))).mul(q.x).add(s(select(n.y.greaterThan(0), float(2), float(3))).mul(q.y)).add(s(select(n.z.greaterThan(0), float(4), float(5))).mul(q.z)); };
const dentro = (C, p, m) => { const a = p.sub(C.o), b = C.k.sub(1).mul(C.d).sub(a), e = min(min(min(a.x, a.y), a.z), min(min(b.x, b.y), b.z)); return smoothstep(float(-m), float(m), e); };
const mezcla = (lam, fuera) => Fn(() => { const p = positionWorld, n = normalWorld, wb = dentro(B, p, .05); const v = fuera.toVar(); If(wb.greaterThan(.5), () => { v.assign(lee(B, lam, p.add(n.mul(B.d.mul(.55))), n)); }).Else(() => { v.assign(mix(fuera, lee(A, lam, p.add(n.mul(A.d.mul(.55))), n), dentro(A, p, 1.5))); }); return v; })();
export function activaLuz() { const base = () => mezcla(0, luz.fuera), lam = () => mezcla(6, luz.nada); let c0, l0; luz.ao = () => (c0 = base()).a; luz.rebote = () => (c0 || base()).rgb.mul(esc.x).mul(U.solE).mul(U.reb).add(lam().rgb.mul(esc.y).mul(U.lamp)); }
const V = { vol: [], act: null };
export async function cargaLuz(z) {
  const [j, b] = await Promise.all([fetch(`luz/${z}.json`).then(r => r.json()), fetch(`luz/${z}.bin.gz`).then(async r => { const d = new Uint8Array(await r.arrayBuffer()); if (d[0] !== 0x1f) return d; return new Uint8Array(await new Response(new Blob([d]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()); })]);
  let i = 0; esc.value.set(...j.esc); V.esc = j.esc; for (const v of j.vol) { const n = v.k[0] * v.k[1] * v.k[2] * 24; v.a = b.subarray(i, i + n); v.b = b.subarray(i + n, i + 2 * n); i += 2 * n; v.t = t3(b.subarray(i - 2 * n, i), v.k); V.vol.push(v); } if (V.vol[0].n === 'fuera') pon(A, V.vol[0]); return V;
}
const pon = (C, v) => { C.o.value.set(...v.o); C.d.value.set(...v.d); C.k.value.set(...v.k); C.t.value = v.t; };
const cabe = (v, p, m = 0) => [0, 1, 2].every(i => { const q = p.getComponent(i) - v.o[i]; return q > -m && q < v.d[i] * (v.k[i] - 1) + m; });
// luz que hay en un punto, para ajustar la exposicion como el ojo
export function luzEn(p) { let v = V.vol.find(v => v.n !== 'fuera' && cabe(v, p)) || (V.vol[0] && cabe(V.vol[0], p) ? V.vol[0] : null); if (!v) return { c: 1, r: 0, l: 0 }; const g = [0, 1, 2].map(i => Math.min(v.k[i] - 1, Math.max(0, Math.round((p.getComponent(i) - v.o[i]) / v.d[i])))); let c = 0, r = 0, l = 0; for (let d = 0; d < 6; d++) { const i = 4 * (((d * v.k[1] + g[1]) * v.k[2] + g[2]) * v.k[0] + g[0]), q = j => (v.a[i + j] / 255) ** 2, w = j => (v.b[i + j] / 255) ** 2; c += q(3); r += q(0) * .2 + q(1) * .7 + q(2) * .1; l += w(0) * .2 + w(1) * .7 + w(2) * .1; } return { c: c / 6, r: r / 6 * V.esc[0], l: l / 6 * V.esc[1], n: v.n }; }
export function interior(p) { let m = null, md = 14; for (const v of V.vol) { if (v.n === 'fuera') continue; let d = 0; for (let i = 0; i < 3; i++) { const q = p.getComponent(i), a = v.o[i], b = a + v.d[i] * (v.k[i] - 1); d += Math.max(a - q, 0, q - b) ** 2; } d = Math.sqrt(d); if (d < md) { md = d; m = v; } } if (m && m !== V.act) { V.act = m; pon(B, m); } return md === 0 || md < .01 ? m.n : null; }
