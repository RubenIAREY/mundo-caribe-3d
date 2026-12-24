// Playa, duna y fondo del mar: la misma formula que blender/plano.py
import * as THREE from 'three/webgpu';
import { texture, vec2, vec3, float, mix, smoothstep, positionWorld, normalWorld, time, sin, min, max, clamp, abs, fract, exp } from 'three/tsl';
import { tex, normalRG, causticas, luz, U } from './mats.js';
const P = n => [[196, 3], [212, 3.15 + .35 * n], [222, 3.55 + .5 * n], [236, 2.55 + .35 * n], [252, 1.55 + .12 * n], [268, .75 + .05 * n], [280, 0], [292, -.55], [310, -1.05 - .15 * n], [335, -.95 - .25 * n], [370, -1.8], [440, -4 - .5 * n], [520, -8 - .9 * n], [600, -13 - 1.3 * n], [720, -19 - 1.6 * n], [900, -24], [1200, -27]];
// la orilla no es recta: entrantes y salientes suaves
const mea = z => 2.6 * Math.sin(z * .043) + 1.3 * Math.sin(z * .117 + 1) + .5 * Math.sin(z * .31); export const meandroT = z => sin(z.mul(.043)).mul(2.6).add(sin(z.mul(.117).add(1)).mul(1.3)).add(sin(z.mul(.31)).mul(.5));
export function alt(x0, z) { const f = Math.min(1, Math.max(0, (x0 - 252) / 20)), x = x0 + mea(z) * f * f * (3 - 2 * f) * Math.min(1, Math.max(0, (700 - x0) / 300)), y = -z, n = Math.sin(y * .071 + 1.3) * .5 + Math.sin(y * .163 + x * .09) * .3 + Math.sin(x * .21 - y * .043) * .2; if (x <= 196) return 3; const L = P(n); for (let i = 0; i < L.length - 1; i++) { const [a, b] = L[i], [c, d] = L[i + 1]; if (x <= c) { let t = (x - a) / (c - a); if (x < 268) t = t * t * (3 - 2 * t); return b + (d - b) * t; } } return -27; }
export function malla(xs, zs) { const V = [], F = [], w = xs.length; for (const z of zs) for (const x of xs) V.push(x, alt(x, z), z); for (let j = 0; j < zs.length - 1; j++) for (let i = 0; i < w - 1; i++) { const a = j * w + i; F.push(a, a + w, a + 1, a + 1, a + w, a + w + 1); } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(V, 3)); g.setIndex(F); g.computeVertexNormals(); g.setAttribute('uv', new THREE.Float32BufferAttribute(V.filter((_, i) => i % 3 !== 1), 2)); return g; }
const serie = (a, b, p) => { const r = []; for (let x = a; x < b; x += p) r.push(x); r.push(b); return r; };
export function creaPlaya() {
  const xs = [...serie(196, 300, 1), ...serie(302, 380, 3), ...serie(388, 900, 8), 1000, 1200].filter((v, i, a) => !i || v > a[i - 1]), zs = [-2500, -1800, -1200, -900, -700, -550, ...serie(-460, 200, 2.5), 280, 380, 520, 700, 950, 1300, 1800, 2500];
  const m = new THREE.MeshStandardNodeMaterial(); const p = positionWorld, q = p.xz;
  // como mucho 16 imagenes por material (con cielo, sombras y luz, la arena esta justo en el limite)
  const a = texture(tex('sandy_gravel', true), q.div(2.3)).rgb, b = texture(tex('sandy_gravel_r'), q.div(2.3)), h = texture(tex('aerial_beach_01_r'), q.div(7)), h2 = texture(tex('aerial_beach_01_r'), q.yx.div(1.9)), n = texture(tex('ruido.png'), q.div(41)), n2 = texture(tex('ruido.png'), q.div(9));
  const ola = sin(time.mul(.62).add(sin(p.z.mul(.05)).mul(1.3)).add(p.z.mul(.021))).mul(.5).add(.5), hum = smoothstep(.62, .16, p.y.sub(n2.g.sub(.5).mul(.16))), moj = smoothstep(.02, -.05, p.y.sub(ola.mul(.12).add(.05)));
  const seca = mix(a, vec3(.31, .27, .22), .45).mul(vec3(1.75, 1.74, 1.72)).mul(n.r.mul(.22).add(.90)).mul(n2.b.mul(.16).add(.92)); const mojada = a.mul(vec3(1.05, .98, .90)); const fondo = a.mul(vec3(1.7, 1.85, 1.75)).mul(mix(float(1), float(.55), smoothstep(.56, .70, n.g).mul(smoothstep(-1.2, -2.2, p.y))));
  const duna = smoothstep(236, 214, p.x).mul(smoothstep(.40, .62, n.g.add(n2.b.sub(.5).mul(.5)))); let c = mix(seca, texture(tex('sparse_grass', true), q.div(2.4)).rgb.mul(vec3(1.15, 1.1, .85)), duna.mul(.65)); c = mix(c, mojada, hum); c = mix(c, fondo, smoothstep(.0, -.35, p.y)); 
  m.colorNode = c.mul(mix(float(1), causticas(p.add(vec3(0, 2.94, 0))), smoothstep(-.1, -.5, p.y).mul(smoothstep(-5, -1, p.y)))); m.roughnessNode = mix(float(.95), mix(float(.42), float(.16), moj), hum);
  const huella = smoothstep(.35, .6, n2.r.add(.1)).mul(hum.oneMinus()).mul(smoothstep(214, 226, p.x)); const g = b.rg.sub(.5).mul(mix(float(1.1), float(.25), hum)).add(h.rg.sub(.5).mul(huella.mul(.6).add(.5)).mul(1.8)).add(h2.rg.sub(.5).mul(huella).mul(1.1)); m.normalNode = normalRG(vec3(g.add(.5), 1), 1.0);
  if (luz.ao) m.aoNode = luz.ao(); if (luz.rebote) m.emissiveNode = luz.rebote().mul(c);
  const me = new THREE.Mesh(malla(xs, zs), m); me.receiveShadow = true; me.name = 'playa'; return me;
}
