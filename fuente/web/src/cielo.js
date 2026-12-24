// Cielo fotografico, sol con la posicion real de la fecha y hora, y luz de ambiente
import * as THREE from 'three/webgpu';
import { texture, vec2, vec3, float, uniform, mix, atan, asin, clamp, positionWorld, cameraPosition, normalize, Fn, pow, smoothstep, dot, max, normalWorldGeometry, positionLocal } from 'three/tsl';
import { U } from './mats.js';
const tl = new THREE.TextureLoader(); let D = {}; const T = {};
const carga = k => T[k] ??= new Promise(ok => tl.load('tex/cielo_' + k + '.webp', t => { t.wrapS = THREE.RepeatWrapping; t.colorSpace = THREE.NoColorSpace; t.generateMipmaps = false; t.minFilter = THREE.LinearFilter; ok(t); }));
const vacio = new THREE.DataTexture(new Uint8Array([90, 120, 160, 255]), 1, 1); vacio.needsUpdate = true;
const cap = () => ({ t: texture(vacio), g: uniform(0), s: uniform(new THREE.Vector3(1, 1, 1)) }); const A = cap(), B = cap(), mz = uniform(0), suelo = uniform(new THREE.Color(.4, .35, .3)), disco = uniform(0);
const lee = (c, d) => { const u = atan(d.z, d.x).div(Math.PI * 2).add(.5).add(c.g), v = asin(clamp(d.y, 0.002, 1)).div(Math.PI / 2).mul(.998).add(.001); return pow(c.t.sample(vec2(u, v)).level(0).rgb, vec3(2.2)).mul(c.s); };
export const cieloColor = Fn(([d]) => mix(lee(A, d), lee(B, d), mz));
const CLAVES = [[0, 'noche'], [5.9, 'noche'], [6.7, 'anochece'], [7.4, 'ocaso2'], [8.4, 'manana'], [10, 'dia'], [15.6, 'dia'], [16.9, 'tarde'], [17.9, 'ocaso'], [18.6, 'anochece'], [19.5, 'noche'], [24, 'noche']];
const TINTE = { noche: [.34, .52, .95] }; const OBJ = { noche: .02, anochece: .16, ocaso2: .45, manana: 1.0, dia: 1.65, tarde: 1.25, ocaso: .6, tormenta: .75 };
// si los dos cielos fueran la misma imagen, el sombreador los uniria en uno y ya no cambiaria
const VACIA = new THREE.DataTexture(new Uint8Array([0, 0, 0, 255]), 1, 1); VACIA.colorSpace = THREE.SRGBColorSpace; VACIA.needsUpdate = true;
export class Cielo {
  constructor(esc, ren, datos) {
    D = datos; this.esc = esc; this.ren = ren; this.hora = -1; this.tormenta = 0; this.pm = new THREE.PMREMGenerator(ren);
    const m = new THREE.MeshBasicNodeMaterial({ side: THREE.BackSide, depthWrite: false, fog: false }); const d = normalize(positionWorld.sub(cameraPosition));
    m.colorNode = cieloColor(d).add(vec3(1, .93, .8).mul(smoothstep(.99985, .99996, dot(d, U.sol))).mul(disco)); this.dom = new THREE.Mesh(new THREE.SphereGeometry(2400, 48, 24), m); this.dom.renderOrder = -10; this.dom.frustumCulled = false; this.dom.name = 'cielo'; esc.add(this.dom);
    // version para la luz de ambiente: por debajo del horizonte, el color medio del suelo
    const e = new THREE.MeshBasicNodeMaterial({ side: THREE.BackSide }); const n = normalize(positionLocal); e.colorNode = mix(suelo, cieloColor(n), smoothstep(-.02, .02, n.y)); this.escE = new THREE.Scene(); this.escE.add(new THREE.Mesh(new THREE.SphereGeometry(10, 48, 32), e));
    this.sol = new THREE.DirectionalLight(0xffffff, 1); esc.add(this.sol, this.sol.target); this.dir = new THREE.Vector3(); this.expo = .5; this.niebla = new THREE.Color();
  }
  static solEn(h) { const lat = 21.27 * Math.PI / 180, dec = -23.35 * Math.PI / 180, H = (h - 12.77) * 15 * Math.PI / 180; const se = Math.sin(lat) * Math.sin(dec) + Math.cos(lat) * Math.cos(dec) * Math.cos(H), el = Math.asin(se); const az = Math.atan2(-Math.sin(H), Math.tan(dec) * Math.cos(lat) - Math.sin(lat) * Math.cos(H)); // desde el norte hacia el este
    const e = Math.sin(az) * Math.cos(el), n = Math.cos(az) * Math.cos(el), a = -15.2 * Math.PI / 180; const x = e * Math.cos(a) - n * Math.sin(a), y = e * Math.sin(a) + n * Math.cos(a); return [new THREE.Vector3(x, se, -y), el]; }
  async pon(h) {
    this.hora = h; const [d, el] = Cielo.solEn(h); let i = 0; while (i < CLAVES.length - 2 && CLAVES[i + 1][0] <= h) i++; const [h0, k0] = CLAVES[i], [h1, k1] = CLAVES[i + 1]; let t = Math.min(1, Math.max(0, (h - h0) / (h1 - h0))); let a = k0, b = k1; if (this.tormenta > 0) { a = t < .5 ? k0 : k1; b = 'tormenta'; t = this.tormenta; }
    const noche = THREE.MathUtils.smoothstep(-el * 57.3, 1.5, 8); const az = Math.atan2(d.z, d.x); const [ta, tb] = await Promise.all([carga(a), carga(b)]);
    const pon = (c, k, tx) => { c.t.value = tx; const q = D[k], L = q.irr[0] * .2126 + q.irr[1] * .7152 + q.irr[2] * .0722; let o = OBJ[k] * (k === 'noche' ? this.claro || 1 : 1); if (k === 'tormenta') o *= Math.max(.02, 1 - noche); const ti = TINTE[k] || [1, 1, 1], es = q.s * o / L; c.s.value.set(es * ti[0], es * ti[1], es * ti[2]); c.g.value = (q.az / 360 - .5) - az / (Math.PI * 2); const e = o / L; return { irr: q.irr.map((v, j) => v * e * ti[j]), hor: q.hor.map((v, j) => v * e * ti[j]) }; };
    const pa = pon(A, a, ta), pb = pon(B, b, tb); if (ta === tb) { B.t.value = VACIA; t = 0; } mz.value = t; const mx = (x, y) => x.map((v, j) => v * (1 - t) + y[j] * t), irr = mx(pa.irr, pb.irr), hor = mx(pa.hor, pb.hor);
    const e = Math.max(0, Math.sin(el)); let I = 7.6 * Math.pow(.76, Math.pow(1 / (e + .06), .72)) * THREE.MathUtils.smoothstep(el * 57.3, -.8, 2.5) * 1.25 * (1 - .97 * this.tormenta); const cal = Math.exp(-e * 5.2);
    const col = new THREE.Color(1, .955 - .42 * cal, .87 - .72 * cal); const luna = I < .02; this.dir.copy(d); if (luna) { this.dir.set(.35, .75, .55).normalize(); I = .05 * (1 - this.tormenta); col.setRGB(.65, .78, 1); }
    this.sol.color.copy(col); this.sol.intensity = I; U.sol.value.copy(this.dir); U.solE.value.setRGB(col.r * I, col.g * I, col.b * I); U.noche.value = noche; disco.value = luna ? 0 : 60 * Math.min(1, I); this.luna = luna;
    const E = irr.map((v, j) => v + [col.r, col.g, col.b][j] * I * this.dir.y); suelo.value.setRGB(E[0] * .36 / Math.PI, E[1] * .32 / Math.PI, E[2] * .25 / Math.PI);
    const Lu = E[0] * .2126 + E[1] * .7152 + E[2] * .0722; this.expo = 3.05 / Math.pow(Lu + .012, .80) * .82 * (1 - .35 * noche); this.niebla.setRGB(...hor); this.irr = irr; this.Lu = Lu; this.irrL = irr[0] * .2126 + irr[1] * .7152 + irr[2] * .0722;
    this.rt = this.pm.fromScene(this.escE, 0, .1, 100, { renderTarget: this.rt || null }); if (!this.esc.environment) this.esc.environment = this.rt.texture; this.esc.environmentIntensity = .8;
  }
  sigue(cam) { this.dom.position.copy(cam.position); }
}
