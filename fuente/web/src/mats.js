// Materiales: se montan por nombre a partir de datos/mats.json
import * as THREE from 'three/webgpu';
import { texture, uv, vec2, vec3, vec4, float, uniform, mix, smoothstep, fract, floor, fwidth, step, normalMap, vertexColor, positionWorld, positionLocal, positionGeometry, time, sin, hash, clamp, max, min, length, dot, normalWorld, normalWorldGeometry, cameraPosition, normalize, pow, abs, saturate, normalLocal, attribute, frontFacing, If, Fn, dFdx, dFdy, positionView, normalView, normalGeometry, cross, sign } from 'three/tsl';
const cache = {}, tl = new THREE.TextureLoader(); export const Q = { aniso: 8, mitad: false };
const mitad = t => { if (!Q.mitad) return; const i = t.image, c = document.createElement('canvas'); c.width = Math.max(256, i.width >> 1); c.height = Math.max(256, i.height >> 1); c.getContext('2d').drawImage(i, 0, 0, c.width, c.height); t.image = c; };
export const U = { sol: uniform(new THREE.Vector3(0, 1, 0)), solE: uniform(new THREE.Color(1, 1, 1)), viento: uniform(1), mojado: uniform(0), noche: uniform(0), bajo: uniform(0), jug: uniform(new THREE.Vector3()), reb: uniform(1), lamp: uniform(1) };
export const cargas = [];
export function tex(n, srgb = false) {
  if (cache[n]) return cache[n]; const e = /\.\w+$/.test(n) ? n : n + '.webp';
  const t = tl.load('tex/' + e, mitad, undefined, () => console.error('falta textura ' + e)); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = Q.aniso; if (srgb) t.colorSpace = THREE.SRGBColorSpace; return cache[n] = t;
}
let D = null, medias = {}; export const M = {}; export const setMats = (d, e) => { D = d; medias = e; };
const lin = c => { const k = new THREE.Color().setRGB(c[0], c[1], c[2], THREE.SRGBColorSpace); return vec3(k.r, k.g, k.b); };
const TELA = /^(camiseta|pantalon|tela_caqui|policia_celeste|policia_tela)$/; const FACH = /^(blanco|crema|caliza|piedra_marron)$/; const ruido = p => texture(tex('ruido.png'), p);
export const luz = { ao: null, rebote: null, fuera: vec4(.12, .11, .09, 1), nada: vec4(0, 0, 0, 0) };   // volumen de luz calculado en Blender (se pone al cargar)
// relieve por codigo: inclina la normal segun la altura h (en metros)
const relieve = h => { const px = dFdx(positionView), py = dFdy(positionView), N = normalView, r1 = cross(py, N), r2 = cross(N, px), det = dot(px, r1), g = r1.mul(dFdx(h)).add(r2.mul(dFdy(h))).mul(sign(det)); return normalize(N.mul(abs(det)).sub(g)); };
export function normalRG(t, s) { const g = t.rg.mul(2).sub(1); const z = float(1).sub(min(dot(g, g), .98)).sqrt(); return normalMap(vec3(g, z).mul(.5).add(.5), vec2(s, -s)); }
// viento: mueve en el mundo segun lo lejos que esta el vertice del tronco (medido en la pieza sin colocar)
export function viento(tipo) {
  const g = positionGeometry, w = positionLocal; const fase = w.x.mul(.13).add(w.z.mul(.17)); const raf = sin(time.mul(.55).add(fase)).mul(.5).add(.6).mul(U.viento);
  if (tipo === 'palma') { const r = length(g.xz), h = g.y; const f = smoothstep(.4, 4, r); const a = sin(time.mul(1.7).add(fase).add(r.mul(.8))), b = sin(time.mul(4.3).add(g.x.mul(2.1)).add(g.z.mul(1.7)));
    const tr = h.mul(h).mul(.0011); return w.add(vec3(tr.mul(raf).negate().add(f.mul(raf).mul(a.mul(.16).sub(.10))), f.mul(a.mul(.10).add(b.mul(.035))).mul(raf), f.mul(raf).mul(b.mul(.07).add(a.mul(.05))))); }
  const h = clamp(g.y, 0, 3); const a = sin(time.mul(2.3).add(fase.mul(5)).add(g.x.mul(3))), b = sin(time.mul(5.1).add(g.z.mul(7)).add(g.x.mul(5)));
  return w.add(vec3(h.mul(a.mul(.05).sub(.02)), h.mul(b).mul(.012), h.mul(b.mul(.03))).mul(raf));
}
export function mat(n, tipo = '') {
  const k = n + tipo; if (M[k]) return M[k]; const d = D[n] || { c: [1, 0, 1], r: 1 }; if (!D[n]) console.warn('material sin definir', n);
  const m = d.tr ? new THREE.MeshSSSNodeMaterial() : d.op || n === 'pelo' ? new THREE.MeshPhysicalNodeMaterial() : new THREE.MeshStandardNodeMaterial(); m.name = n;
  let c = lin(d.c), r = float(d.r ?? .8);
  if (d.v) c = c.mul(n === 'piel' ? mix(vec3(1), vertexColor().rgb, .5) : vertexColor().rgb);
  if (d.al) { const q = texture(tex('ramos.webp', true), vec2(uv().x, uv().y.oneMinus())); c = c.mul(q.rgb.mul(2.1)); m.opacityNode = q.a.sub(.42).div(max(fwidth(q.a), .02)).add(.5).clamp(0, 1); m.alphaTestNode = float(.5); }
  if (d.t) {
    const m0 = vec2(uv().x, uv().y.oneMinus()), p = m0.div(d.m), a = texture(tex(d.t, true), p), b = texture(tex(d.t + '_r'), p);
    const mac = ruido(m0.div(d.m * 6.3)).r.mul(.34).add(.83); let col = a.rgb.mul(mac); if (d.w) { const e = medias[d.t], g = e.map(v => 1 - d.w + d.w / v); col = col.mul(vec3(...g)); if (d.k !== undefined) col = mix(vec3(...e.map((v, i) => v * g[i])), col, float(d.k)); }
    if (n === 'jardin') { const q = texture(tex('forrest_ground_01', true), m0.div(3.1)).rgb.mul(vec3(2.2, 1.9, 2.2)); const z = smoothstep(.46, .60, ruido(m0.div(31)).g.add(ruido(m0.div(7)).b.sub(.5).mul(.35))); const sg = ruido(m0.div(3.7)).b; col = mix(col.mul(mix(vec3(.94, .99, .66), vec3(1.22, 1.13, .80), ruido(m0.div(19)).r)).mul(sg.mul(.34).add(.86)), q, z.mul(.16)); }
    if (d.j) { const f = floor(m0.y.div(d.j[1])), x = m0.x.div(d.j[0]).add(f.mul(.5)), y = m0.y.div(d.j[1]); const fx = fract(x), fy = fract(y), ax = min(fx, fx.oneMinus()).mul(d.j[0]), ay = min(fy, fy.oneMinus()).mul(d.j[1]); const an = max(fwidth(m0.x), fwidth(m0.y)).clamp(.0005, .2);
      const ll = smoothstep(float(.0035), float(.0035).add(an), min(ax, ay)); const h = hash(floor(x).add(f.mul(57.3)).add(3000)); const cer = smoothstep(.25, .02, an); const osc = n.startsWith('azulejo'); col = col.mul(h.sub(.5).mul(osc ? .42 : .16).add(1)).mul(mix(float(1), mix(float(osc ? .72 : .5), float(1), ll), cer)); r = r.mul(h.sub(.5).mul(.25).add(1)); }
    c = c.mul(col); r = r.mul(b.b).clamp(.04, 1);
    if (d.n) m.normalNode = normalRG(b, d.n);
  }
  if (n === 'piel') { const g = positionGeometry, pp = vec2(g.x.add(g.z.mul(.7)), g.y.add(g.z.mul(.4))), f = ruido(g.xy.add(g.z).mul(13)), f2 = ruido(g.xy.sub(g.z).mul(4.3)), po = ruido(pp.mul(74)).g, fi = ruido(pp.mul(31)).b;
    const lej = smoothstep(4, 1.2, length(cameraPosition.sub(positionWorld))); c = c.mul(mix(vec3(1.17, 1.33, 1.46), vec3(1.14, 1.36, 1.54), smoothstep(.35, .65, f.r))).mul(po.mul(.12).add(.94)).mul(mix(vec3(1.03, .98, .97), vec3(.98, 1.01, 1.02), smoothstep(.3, .7, f2.g)));
    c = c.mul(mix(vec3(1), vec3(.86, .79, .73), smoothstep(.72, .84, ruido(pp.mul(23)).r).mul(.4))); r = float(.43).add(po.mul(.24)).add(f.b.sub(.5).mul(.14)); m.normalNode = relieve(po.mul(.6).add(fi.mul(.8)).mul(.00015).mul(lej));
    const v = normalize(cameraPosition.sub(positionWorld)), bor = pow(float(1).sub(saturate(dot(normalWorld, v))), 3); c = c.mul(mix(vec3(1), vec3(1.08, 1.0, .97), bor)); }
  // ropa: arrugas suaves que tiran en diagonal, tejido desigual y costuras algo mas oscuras
  if (TELA.test(n)) { const g = positionGeometry, y = g.y, a = g.x.add(g.z.mul(.55)), b = g.z.sub(g.x.mul(.45)), w1 = sin(a.mul(13).add(y.mul(7))), w2 = sin(b.mul(17).sub(y.mul(11)).add(1.3));
    const p1 = sin(y.mul(46).add(a.mul(17)).add(w1.mul(1.7))).mul(.5).add(.5), p2 = sin(y.mul(27).sub(a.mul(24)).add(w2.mul(1.4))).mul(.5).add(.5), z1 = smoothstep(-.35, .8, w2), z2 = smoothstep(-.2, .9, w1); const cint = n === 'camiseta' || n === 'policia_celeste' ? smoothstep(1.32, 1.02, y).mul(.75).add(.25) : float(.7);
    const rh = p1.mul(p1).mul(z1).mul(.6).add(p2.mul(p2).mul(z2).mul(.6)).mul(cint), lz = smoothstep(14, 5, length(cameraPosition.sub(positionWorld))); const R0 = relieve(rh.mul(.0052).mul(lz)); m.normalNode = m.normalNode ? normalize(m.normalNode.add(R0.sub(normalView))) : R0; c = c.mul(mix(float(.86), float(1.05), rh)); r = max(r, float(.72)); }
  // pelo en tarjetas: RGB = claro y oscuro de cada hebra, alfa = hebras (web/tex/nuevo_pelo, columnas; la 0 es opaca)
  if (n === 'pelo') { const st = vec2(uv().x, uv().y.oneMinus()), q = texture(tex('nuevo_pelo/mechones'), st).bias(float(-1)), px = st.mul(1024), dx = dFdx(px), dy = dFdy(px);
    const al = q.a.mul(min(dot(dx, dx), dot(dy, dy)).max(1).log2().mul(.5 * .25).clamp(0, .6).add(1));   // de lejos las hebras finas no se evaporan
    c = c.add(vec3(.012, .010, .008)).mul(q.r.mul(2.0).add(.45)).mul(vertexColor().rgb.mul(.7).add(.3)); r = float(.60).sub(q.r.mul(.22)); m.side = THREE.DoubleSide;
    m.opacityNode = al.sub(.36).div(max(fwidth(al), .02)).add(.5).clamp(0, 1); m.alphaTestNode = float(.5); m.maskShadowNode = q.a.greaterThan(.3);
    m.anisotropyNode = vec2(.85, 0); m.specularIntensityNode = smoothstep(.15, .75, dot(normalWorldGeometry, normalize(cameraPosition.sub(positionWorld)))).mul(.62); }   // brillo alargado a lo largo de la cabellera
  if (n === 'blanco') { const q = positionWorld.xz, g = ruido(q.div(7)).r, h = ruido(q.div(1.1)).g; c = mix(c, vec3(.36, .335, .295).mul(g.mul(.5).add(.72)).mul(h.mul(.35).add(.82)), smoothstep(.95, .99, normalWorldGeometry.y).mul(smoothstep(5.6, 6.0, positionWorld.y))); }
  // fachadas: chorretones de lluvia, base manchada y tono desigual, para que no parezcan recien pintadas
  if (FACH.test(n)) { const w = positionWorld, u = w.x.add(w.z.mul(.83)), ver = smoothstep(.55, .2, abs(normalWorldGeometry.y)), ch = ruido(vec2(u.div(1.9), w.y.div(17))).r, cg = ruido(vec2(u.div(.43), w.y.div(6))).g, gr = ruido(vec2(u.div(11), w.y.div(9))).b, pie = smoothstep(1.3, 0, w.y.sub(3)).mul(smoothstep(-.6, 0, w.y.sub(3))); const su = smoothstep(.52, .74, ch.mul(.65).add(cg.mul(.35))).mul(n === 'blanco' ? .30 : .20).add(pie.mul(cg.mul(.5).add(.2)).mul(.34)).mul(ver); c = c.mul(mix(vec3(1), vec3(.62, .57, .48), su)).mul(mix(float(1), gr.mul(.26).add(.87), ver)); r = r.add(su.mul(.1)); }
  // piedra maya: chorretones negros de lluvia, liquen claro y tono cremoso donde lava el agua
  if (n === 'piedra_maya' || n === 'piedra_talla') { const w = positionWorld, u = w.x.add(w.z.mul(.83)), ver = smoothstep(.75, .3, abs(normalWorldGeometry.y)), a = ruido(vec2(u.div(3.1), w.y.div(26))).r, b = ruido(vec2(u.div(.7), w.y.div(9))).g, g = ruido(vec2(u.div(17), w.y.div(13))).b, l = ruido(vec2(u.div(1.3), w.y.div(1.3).add(w.z.div(2.1)))).r;
    const ch = smoothstep(.50, .74, a.mul(.6).add(b.mul(.4))).mul(ver).mul(.55), li = smoothstep(.60, .80, l).mul(.30); c = c.mul(mix(vec3(1.09, 1.07, 1.01), vec3(.40, .39, .38), ch)).mul(g.mul(.30).add(.86)); c = mix(c, c.mul(vec3(1.35, 1.34, 1.24)).add(vec3(.02)), li); }
  if (n.startsWith('azulejo')) c = c.mul(causticas(positionWorld));
  if (d.tr) { const t = d.tr; m.thicknessColorNode = c.mul(d.v ? vec3(1.25, 1.35, .55) : vec3(1)).mul(t); m.thicknessDistortionNode = float(.25); m.thicknessAmbientNode = float(0); m.thicknessAttenuationNode = float(1); m.thicknessPowerNode = float(2.2); m.thicknessScaleNode = float(1.6); m.side = THREE.DoubleSide; }
  if (n === 'llama') { const w = positionWorld, f = time.mul(7), q = ruido(vec2(w.x.add(w.z).mul(1.9), w.y.mul(1.1).sub(time.mul(.9)))).r, z = abs(dot(normalWorld, normalize(cameraPosition.sub(w)))); m.positionNode = positionLocal.add(vec3(sin(f.add(w.y.mul(9)).add(w.x)), 0, sin(f.mul(.83).add(w.y.mul(11)).add(w.z))).mul(.018)); m.transparent = true; m.depthWrite = false; m.blending = THREE.AdditiveBlending; m.side = THREE.FrontSide; m.colorNode = vec3(0); m.emissiveNode = mix(vec3(1.5, .28, .03), vec3(2.6, 1.35, .38), smoothstep(.35, .95, z)).mul(pow(z, 1.7)).mul(smoothstep(.18, .75, q.add(z.mul(.35)))).mul(1.5); return M[k] = m; }
  if (tipo) { m.positionNode = viento(tipo); const v = hash(floor(positionWorld.x.mul(.23)).add(floor(positionWorld.z.mul(.23)).mul(91))); }
  m.colorNode = min(c, vec3(.92)); m.roughnessNode = r; m.metalnessNode = float(d.me || 0);
  if (d.e) m.emissiveNode = vec3(...d.e).mul(mix(float(.6), float(5), U.noche));
  if (d.op) { m.transparent = true; m.forceSinglePass = true; const f = pow(float(1).sub(abs(dot(normalWorld, normalize(cameraPosition.sub(positionWorld))))), 4); m.opacityNode = mix(float(d.op), float(.95), f); m.depthWrite = false; m.side = n === 'vidrio' ? THREE.DoubleSide : THREE.FrontSide; }
  const hondo = n === 'hoja' ? smoothstep(.012, .045, vertexColor().g) : null; if (hondo) m.roughnessNode = mix(float(1), m.roughnessNode, hondo);
  if (luz.ao) m.aoNode = hondo ? luz.ao().mul(hondo) : d.al ? max(luz.ao(), .55) : luz.ao(); if (luz.rebote && !d.op) m.emissiveNode = (m.emissiveNode ? m.emissiveNode : vec3(0)).add(luz.rebote().mul(c));
  return M[k] = m;
}
// dibujo de luz en el fondo del agua
mat.def = n => D[n] || { c: [.5, .5, .5] };
export const nivelAgua = uniform(2.94);
export const causticas = Fn(([p]) => {
  const q = p.xz.mul(.42).add(p.y.mul(.3)); const t = time.mul(.05);
  const a = texture(tex('agua_n.png'), q.mul(.55).add(vec2(t, t.mul(.7)))).rg, b = texture(tex('agua_n.png'), q.mul(.71).add(vec2(t.negate(), t.mul(.4)))).rg;
  const v = texture(tex('espuma.png'), q.mul(.62).add(a.add(b).sub(1).mul(.16))).g; const s = pow(v, 1.5).mul(2.0).add(.68);
  return mix(float(1), s, smoothstep(.0, .25, nivelAgua.sub(p.y)).mul(U.solE.r.div(5).clamp(0, 1)));
});
