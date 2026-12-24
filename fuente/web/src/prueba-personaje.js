import * as THREE from 'three/webgpu';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { clone } from 'three/examples/jsm/utils/SkeletonUtils.js';
import { Anima } from './anima.js';

const W = 480, H = 640;
const r = new THREE.WebGPURenderer({ antialias:true }); await r.init();
r.setSize(W,H,false); document.body.style.margin = 0; document.body.appendChild(r.domElement);
r.toneMapping = THREE.AgXToneMapping; r.toneMappingExposure = 1.15; r.shadowMap.enabled = true;
const esc = new THREE.Scene(); esc.background = new THREE.Color(0x9fb4c4);
esc.add(new THREE.HemisphereLight(0xcfe4ff, 0x8a7560, 1.7));
const sol = new THREE.DirectionalLight(0xfff0dc, 3.0); sol.position.set(2.5,4,3); sol.castShadow = true;
sol.shadow.mapSize.set(2048,2048); Object.assign(sol.shadow.camera, { left:-1.6, right:1.6, top:2.2, bottom:-1.6 }); sol.shadow.normalBias = .03; sol.shadow.bias = -.0005; esc.add(sol, sol.target);
const contra = new THREE.DirectionalLight(0xbcd4ff, 1.0); contra.position.set(-3,2,-2); esc.add(contra);
const suelo = new THREE.Mesh(new THREE.PlaneGeometry(60,60).rotateX(-Math.PI/2), new THREE.MeshStandardNodeMaterial({ color:0xb8a98f, roughness:1 }));
suelo.receiveShadow = true; esc.add(suelo);
const rejilla = new THREE.GridHelper(60, 120, 0x776a58, 0x9a8c76); rejilla.position.y = .001; esc.add(rejilla);
const cam = new THREE.PerspectiveCamera(30, W/H, .05, 80);

const mats = await (await fetch('datos/mats.json')).json();
const tl = new THREE.TextureLoader(), cache = {};
function material(n, col) {
  if (cache[n+col]) return cache[n+col];
  const d = mats[n], c = col || d.c;
  const m = new THREE.MeshStandardNodeMaterial({ roughness:Math.min(1,d.r??1), metalness:d.me||0 });
  m.color.setRGB(c[0],c[1],c[2], THREE.SRGBColorSpace);
  if (d.v) m.vertexColors = true;
  if (d.t) { const t = tl.load(`tex/${d.t}.webp`); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(1/d.m,1/d.m); m.map = t; }
  return cache[n+col] = m;
}
const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
const modelos = {};
for (const n of ['personaje','gente1','gente2']) {
  const g = await loader.loadAsync(`glb/${n}.glb`);
  let col = {}; g.scene.traverse(o => { if (o.userData.colores) col = o.userData.colores; });
  g.scene.traverse(o => { if (o.isMesh) { o.material = material(o.material.name, col[o.material.name]); o.castShadow = o.receiveShadow = true; o.geometry.computeBoundingSphere(); } });
  modelos[n] = g.scene;
}
let actor, anima, t = 0;
// el renderer solo actualiza el esqueleto una vez por fotograma: hay que esperar al siguiente
const cuadro = () => new Promise(ok => requestAnimationFrame(() => requestAnimationFrame(ok)));
window.pon = (nombre='personaje') => { if (actor) esc.remove(actor); actor = clone(modelos[nombre]); esc.add(actor); anima = new Anima(actor); t = 0; return true; };
window.anda = (estado, datos, seg, mueve=true, dt=1/60) => {
  anima.pon(estado, datos);
  const n = Math.round(seg/dt);
  for (let i=0;i<n;i++) { if (mueve) actor.position.z += (datos.vel||0)*dt; anima.paso(dt); t += dt; }
};
// az: 0 de frente, 90 perfil (desde su izquierda)
window.foto = async (az, {dist=4.6, alto=1.15, mira=.9, fov=30}={}) => {
  const a = az*Math.PI/180, p = actor.position;
  cam.fov = fov; cam.updateProjectionMatrix();
  cam.position.set(p.x + Math.sin(a)*dist, alto, p.z + Math.cos(a)*dist); cam.lookAt(p.x, mira, p.z);
  sol.position.set(p.x+2.5,4,p.z+3); sol.target.position.copy(p);
  await cuadro(); r.render(esc, cam); return r.domElement.toDataURL('image/png');
};
// deslizamiento del pie apoyado: se sigue el talon y la bola mientras tocan el suelo
window.desliza = (estado, vel, seg=6, dt=1/120) => {
  window.pon('personaje'); window.anda(estado, {vel}, 2, true, dt);
  const puntos = [];
  for (const L of ['Left','Right']) {
    const pie = actor.getObjectByName(L+'Foot'), dedo = actor.getObjectByName(L+'ToeBase');
    const z = new THREE.Vector3(); actor.position.set(0,0,actor.position.z);
    const reposo = modelos.personaje; reposo.updateMatrixWorld(true);
    const rf = reposo.getObjectByName(L+'Foot'), rd = reposo.getObjectByName(L+'ToeBase');
    const pf = rf.getWorldPosition(new THREE.Vector3()), pd = rd.getWorldPosition(new THREE.Vector3());
    puntos.push({ n:L+' talon', h:pie, local: rf.worldToLocal(new THREE.Vector3(pf.x, 0, pf.z-.065)) });
    puntos.push({ n:L+' bola', h:pie, local: rf.worldToLocal(new THREE.Vector3(pd.x, 0, pd.z)) });
  }
  const tramos = [], act = puntos.map(() => null); let minY = 9;
  for (let i=0;i<seg/dt;i++) {
    actor.position.z += vel*dt; anima.paso(dt); actor.updateMatrixWorld(true);
    puntos.forEach((c,k) => {
      const w = c.h.localToWorld(c.local.clone()); minY = Math.min(minY, w.y);
      if (w.y < .006) { const a = act[k] || (act[k] = { x:w.x, z:w.z, max:0, n:0 }); a.max = Math.max(a.max, Math.hypot(w.x-a.x, w.z-a.z)); a.n++; }
      else if (act[k]) { if (act[k].n > 3) tramos.push(act[k].max); act[k] = null; }
    });
  }
  return { apoyos:tramos.length, medio: tramos.reduce((a,b)=>a+b,0)/Math.max(1,tramos.length), max: Math.max(0,...tramos), minY };
};
window.mano = L => actor.getObjectByName(L+'HandMiddle').getWorldPosition(new THREE.Vector3()).toArray();
window.mirar = async (p, az, d) => { const a = az*Math.PI/180; cam.fov = 24; cam.updateProjectionMatrix(); cam.position.set(p[0]+Math.sin(a)*d, p[1]+.12, p[2]+Math.cos(a)*d); cam.lookAt(...p); await cuadro(); r.render(esc, cam); return r.domElement.toDataURL('image/png'); };
// suelo inclinado (15 %): error de altura del tobillo respecto al reposo y cuaterniones validos tras pasar por todos los estados
window.pruebaSuelo = estados => {
  window.pon('personaje'); const f = (x,z) => .15*x; anima.suelo = f; window.anda('quieto', {}, 1.5);
  const err = ['Left','Right'].map(L => { const w = actor.getObjectByName(L+'Foot').getWorldPosition(new THREE.Vector3()); return w.y - f(w.x,w.z) - anima.pos(L+'Foot').y; });
  let malos = 0; for (const e of estados) { window.anda(e, {vel:1.2, giro:.5}, .4); actor.traverse(o => { if (o.isBone && ![...o.quaternion.toArray(), ...o.position.toArray()].every(Number.isFinite)) malos++; }); }
  anima.suelo = null; return { errorTobillo_cm: err.map(v => +(v*100).toFixed(2)), huesosNoValidos: malos };
};
window.info = () => ({ backend: r.backend.isWebGPUBackend ? 'webgpu' : 'webgl2', huesos: anima.huesos.length });
window.pon('personaje'); window.listo = true;
