// Movimientos del personaje, todos por codigo (sin clips). Las rotaciones se calculan en el espacio del
// modelo respecto a la postura de reposo, asi que no dependen de los ejes de cada hueso.
// Espacio del modelo: +Z delante, +Y arriba, +X la izquierda del personaje. El origen de `raiz` son los pies.
// Agua: la superficie queda en origen + 1,30 m (flotar y nadar); en 'bucear' el cuerpo va a la altura de la cadera.
// Vehiculos y asientos: origen en el suelo; asiento a 0,47 m (sentado), 0,42 (conducir) y sillin a 0,86 (bici).
import { Vector3 as V3, Quaternion as Q, Matrix4 } from 'three/webgpu';

export const ESTADOS = ['quieto','andar','correr','saltar','caer','nadar','flotar','bucear','sentado','tumbado','bailar','conducir','bici','saludar','remar','colgado'];
const DEDOS = ['Thumb','Index','Middle','Ring','Pinky'];
const NOMBRES = ['Hips','Spine','Spine1','Spine2','Neck','Head'];
for (const L of ['Left','Right']) NOMBRES.push(...['Shoulder','Arm','ForeArm','Hand', ...DEDOS.map(d => 'Hand'+d), 'UpLeg','Leg','Foot','ToeBase'].map(n => L+n));

const X = new V3(1,0,0), Y = new V3(0,1,0), Z = new V3(0,0,1);
const TAU = Math.PI*2;
const lim = (x,a=0,b=1) => Math.min(b, Math.max(a,x));
const suav = x => { x = lim(x); return x*x*(3-2*x); };
const mez = (a,b,t) => a+(b-a)*t;
const frac = x => x - Math.floor(x);
const rx = a => new Q().setFromAxisAngle(X,a), ry = a => new Q().setFromAxisAngle(Y,a), rz = a => new Q().setFromAxisAngle(Z,a);
const eje = (v,a) => new Q().setFromAxisAngle(v,a);
const por = (...q) => q.reduce((a,b) => a.multiply(b), new Q());
const smin = (a,b,k) => { const h = lim(.5+.5*(b-a)/k); return mez(b,a,h) - k*h*(1-h); };
function base(dir, polo) {  // base ortonormal (dir, polo) como cuaternion
  const a = dir.clone().normalize(), b = polo.clone().addScaledVector(a, -polo.dot(a)).normalize(), c = a.clone().cross(b);
  return new Q().setFromRotationMatrix(new Matrix4().makeBasis(a,b,c));
}

export class Anima {
  constructor(raiz) {
    this.raiz = raiz; this.suelo = null; this.datos = { vel:0, giro:0, pendiente:0 };
    const mapa = {}; raiz.traverse(o => { if (o.isBone && !mapa[o.name]) mapa[o.name] = o; if (o.isSkinnedMesh) o.frustumCulled = false; });
    this.huesos = NOMBRES.map(n => mapa[n]).filter(Boolean);
    if (this.huesos.length < 20) throw new Error('Anima: no encuentro el esqueleto');
    raiz.updateWorldMatrix(true, true);
    const inv = raiz.matrixWorld.clone().invert(), m = new Matrix4(), s = new V3();
    const rel = o => { m.multiplyMatrices(inv, o.matrixWorld); const p = new V3(), q = new Q(); m.decompose(p,q,s); return { p, q, m:m.clone() }; };
    this.i = {}; this.huesos.forEach((h,k) => this.i[h.name] = k);
    this.r = this.huesos.map(h => {
      const a = rel(h), p = rel(h.parent);
      return { pos:a.p, q:a.q, qp:p.q.clone().invert(), mp:p.m.clone().invert(), padre: h.parent.isBone ? this.i[h.parent.name] : -1 };
    });
    // orden padre -> hijo
    this.orden = []; const visto = new Set();
    const mete = k => { if (visto.has(k)) return; if (this.r[k].padre >= 0) mete(this.r[k].padre); visto.add(k); this.orden.push(k); };
    this.huesos.forEach((_,k) => mete(k));
    this.esc = this.pos('Hips').y / .945;           // talla respecto al modelo de 1,75 m
    this.lado = {};
    for (const [L,s] of [['Left',1],['Right',-1]]) {
      const S = this.pos(L+'Arm'), E = this.pos(L+'ForeArm'), W = this.pos(L+'Hand'), d = W.clone().sub(S).normalize();
      const palma = new V3(-s*Math.cos(.66), -Math.sin(.66), 0);
      this.lado[L] = { s, d, palma, codo: d.clone().cross(Z).normalize(), curl: d.clone().cross(palma).normalize(),
        tobillo: this.pos(L+'Foot'), bola: this.pos(L+'ToeBase') };
    }
    this.estado = 'quieto'; this.peso = { quieto:1 }; this.entra = {}; this.t = 0; this.fase = .3; this.pedal = 0; this.ciclo = 0; this.brazada = 0;
    this.vel = 0; this.giro = 0; this.dur = .22; this.semilla = (raiz.id*.6180339)%1*10;
    this.paso(0);
  }
  pos(n) { return this.r[this.i[n]].pos.clone(); }
  pon(estado, datos) {
    if (datos) Object.assign(this.datos, datos);
    if (estado && estado !== this.estado && ESTADOS.includes(estado)) {
      this.estado = estado; if (!(this.peso[estado] > .5)) this.entra[estado] = this.t;
      this.dur = (estado==='saltar') ? .12 : ['nadar','flotar','bucear','tumbado','sentado','conducir','bici'].includes(estado) ? .3 : .2;
    }
  }

  // ---------- postura: un giro por hueso (ejes del modelo) + desplazamiento de la cadera
  nueva() { return { q: this.huesos.map(() => new Q()), h: new V3(), suelo:0 }; }
  g(P, n, q) { const k = this.i[n]; if (k !== undefined) P.q[k].copy(q); }
  fk(P) {
    const A = [], p = [];
    for (const k of this.orden) {
      const r = this.r[k];
      if (r.padre < 0) { A[k] = P.q[k].clone(); p[k] = r.pos.clone().add(P.h); }
      else { A[k] = A[r.padre].clone().multiply(P.q[k]); p[k] = r.pos.clone().sub(this.r[r.padre].pos).applyQuaternion(A[r.padre]).add(p[r.padre]); }
    }
    return { A, p };
  }
  // cinematica inversa de dos huesos; `polo` es hacia donde apunta la rodilla o el codo
  ik(P, a, b, c, destino, polo, poloRep, giroFin) {
    const ia = this.i[a], ib = this.i[b], ic = this.i[c], F = this.fk(P);
    const Ra = this.r[ia].pos, Rb = this.r[ib].pos, Rc = this.r[ic].pos;
    const l1 = Ra.distanceTo(Rb), l2 = Rb.distanceTo(Rc), o = F.p[ia];
    const v = destino.clone().sub(o); const d = lim(v.length(), Math.abs(l1-l2)+.02, (l1+l2)*.9995); v.normalize();
    const x = (l1*l1 - l2*l2 + d*d)/(2*d), h = Math.sqrt(Math.max(0, l1*l1 - x*x));
    const lat = polo.clone().addScaledVector(v, -polo.dot(v)).normalize();
    const rod = o.clone().addScaledVector(v,x).addScaledVector(lat,h), fin = o.clone().addScaledVector(v,d);
    const Aa = base(rod.clone().sub(o), polo).multiply(base(Rb.clone().sub(Ra), poloRep).invert());
    const Ab = base(fin.clone().sub(rod), polo).multiply(base(Rc.clone().sub(Rb), poloRep).invert());
    P.q[ia].copy(F.A[this.r[ia].padre].clone().invert().multiply(Aa));
    P.q[ib].copy(Aa.clone().invert().multiply(Ab));
    if (giroFin) P.q[ic].copy(Ab.clone().invert().multiply(giroFin));
  }
  // pie: destino del tobillo, cabeceo (+ talon arriba) y apertura de la punta
  pie(P, L, destino, cab=0, abre=0, punta=0, polo) {
    const s = this.lado[L].s, q = ry(s*abre).multiply(rx(cab));
    this.ik(P, L+'UpLeg', L+'Leg', L+'Foot', destino, polo || new V3(s*.12,0,1), Z, q);
    this.g(P, L+'ToeBase', rx(-punta));
  }
  mano(P, L, destino, polo, q) {
    this.ik(P, L+'Arm', L+'ForeArm', L+'Hand', destino, polo, Z.clone().negate(), q);
    if (!q) this.g(P, L+'Hand', new Q());
  }
  // brazo directo: baja (hacia el cuerpo), adel (hacia delante/arriba), codo, muneca, puno
  brazo(P, L, baja, adel, codo, puno=.3, muneca=0, rot=0) {
    const l = this.lado[L];
    this.g(P, L+'Arm', por(rx(-adel), rz(-l.s*baja), eje(l.d, l.s*rot)));
    this.g(P, L+'ForeArm', eje(l.codo, codo));
    this.g(P, L+'Hand', eje(l.curl, muneca));
    this.dedos(P, L, puno);
  }
  dedos(P, L, puno) {
    const l = this.lado[L];
    DEDOS.forEach((d,k) => this.g(P, L+'Hand'+d, eje(l.curl, d==='Thumb' ? puno*.45 : puno*(.62+.16*k))));
  }
  // pierna directa (en el aire y en el agua): cadera + hacia delante, rodilla doblada, tobillo
  pierna(P, L, cadera, rodilla, tob=0, abre=0) {
    const s = this.lado[L].s;
    this.g(P, L+'UpLeg', por(rz(s*abre), rx(-cadera))); this.g(P, L+'Leg', rx(rodilla)); this.g(P, L+'Foot', rx(tob)); this.g(P, L+'ToeBase', new Q());
  }
  torso(P, lean, giro=0, lado=0) {
    for (const [n,f] of [['Spine',.3],['Spine1',.35],['Spine2',.35]]) this.g(P, n, por(ry(giro*f), rx(lean*f), rz(lado*f)));
  }
  cabeza(P, cab, giro=0, lado=0) { this.g(P,'Neck', por(ry(giro*.45), rx(cab*.45), rz(lado*.5))); this.g(P,'Head', por(ry(giro*.55), rx(cab*.55), rz(lado*.5))); }
  // limita la cadera para que las piernas lleguen a los tobillos
  cadera(P, obj, k=.012) {
    const hips = this.r[this.i.Hips], qh = P.q[this.i.Hips];
    for (const [L,T] of obj) {
      const rel = this.pos(L+'UpLeg').sub(hips.pos).applyQuaternion(qh);
      const o = hips.pos.clone().add(P.h).add(rel);
      const l = (this.pos(L+'UpLeg').distanceTo(this.pos(L+'Leg')) + this.pos(L+'Leg').distanceTo(this.pos(L+'Foot')))*.997;
      const dx = o.x-T.x, dz = o.z-T.z, alto = T.y + Math.sqrt(Math.max(.01, l*l-dx*dx-dz*dz));
      P.h.y += smin(o.y, alto, k) - o.y;
    }
  }

  // ---------- marcha
  marcha(r) {
    const P = this.nueva(), v = this.vel, e = this.esc, f = this.fase;
    const L = this.zancada(r), beta = mez(.62,.25,r), viaje = beta*L, z0 = viaje*.5 + mez(.015,-.005,r)*e;
    const golpe = mez(-.34,-.10,r), despega = mez(.62,.80,r), sube = mez(.075,.30,r)*e;
    const giro = mez(.085,.14,r);
    const pies = [];
    for (const [Lado,des] of [['Left',0],['Right',.5]]) {
      const l = this.lado[Lado], u = frac(f+des), x = l.s*mez(.082,.062,r)*e;
      const ty = l.tobillo.y, talon = -.065*e, bola = l.bola.z - l.tobillo.z;
      const ancla = (zPlano, cab) => {   // tobillo si el pie gira sobre talon (punta arriba) o sobre la bola (talon arriba)
        const piv = cab < 0 ? talon : bola, c = Math.cos(cab), sn = Math.sin(cab);
        const dy = ty, dz = -piv;
        return new V3(x, dy*c - dz*sn, zPlano + piv + dy*sn + dz*c);
      };
      let T, cab, punta = 0;
      if (u < beta) {
        const s = u/beta, zp = z0 - viaje*s;
        const a = mez(.20,.14,r), b = mez(.62,.40,r);
        cab = s < a ? golpe*(1-suav(s/a)) : s > b ? despega*Math.pow(suav((s-b)/(1-b)),1.2) : 0;
        punta = Math.max(0, cab); T = ancla(zp, cab);
      } else {
        const s = (u-beta)/(1-beta), ini = ancla(z0-viaje, despega), fin = ancla(z0, golpe);
        const m = -L*(1-beta), s2 = s*s, s3 = s2*s;
        const z = (2*s3-3*s2+1)*ini.z + (s3-2*s2+s)*m*mez(.45,.25,r) + (-2*s3+3*s2)*fin.z + (s3-s2)*m*mez(.8,.5,r);
        const patada = Math.sin(Math.PI*Math.pow(s,.62));
        const y = mez(ini.y, fin.y, suav(s)) + sube*patada*mez(Math.sin(Math.PI*s)*.35+.65, 1, r);
        T = new V3(x, y, z - r*.10*e*patada*(1-s));
        cab = mez(despega, golpe, suav(s*mez(1.25,1.05,r))); punta = despega*(1-suav(s*3));
      }
      pies.push([Lado, T, cab, punta, u]);
    }
    const c = Math.cos(TAU*f), s = Math.sin(TAU*f), medio = beta*.5;
    const bote = Math.cos(2*TAU*(f-medio));
    P.h.set(Math.cos(TAU*(f-medio))*mez(.022,.008,r)*e, (mez(-.028,-.062,r) + bote*mez(.017,-.038,r))*e, mez(0,.01,r)*e);
    const lat = lim(-this.giro*v*.035, -.22, .22);
    this.g(P,'Hips', por(ry(-giro*c), rz(lat*.6 + Math.cos(TAU*(f-medio))*mez(.035,.02,r)), rx(mez(.02,.09,r))));
    this.cadera(P, pies.map(p => [p[0], p[1]]), .01);
    for (const [Lado,T,cab,punta] of pies) this.pie(P, Lado, T, cab, mez(.07,.02,r), punta);
    const pend = lim(this.datos.pendiente||0, -.5, .5);
    const lean = mez(.035,.17,r) + pend*.35;
    this.torso(P, lean + .015*Math.cos(2*TAU*f), giro*2.2*c, lat*.4 - Math.cos(TAU*(f-medio))*.025);
    this.cabeza(P, -lean*.75 - mez(.02,.09,r), -giro*1.2*c, -lat*.3);
    for (const [Lado,des] of [['Left',0],['Right',.5]]) {
      const l = this.lado[Lado], w = -Math.cos(TAU*(f+des-.04)), w2 = -Math.cos(TAU*(f+des-.11));   // brazo en contrafase, antebrazo con retraso
      this.g(P, Lado+'Shoulder', ry(-l.s*w*.04));
      this.brazo(P, Lado, mez(.53,.44,r), mez(w*.34+.02, w*.85-.08, r), mez(.26+.24*Math.max(0,w2), 1.45+.28*w2, r), mez(.32,.75,r), .05, mez(0,.15,r));
    }
    P.suelo = 1;
    const parado = 1 - suav(v/.45);
    if (parado > 0) this.mezcla(P, this.pose.quieto(), parado);
    return P;
  }
  zancada(r) { const v = this.vel; return mez(.62 + .56*v, 1.15 + .41*v, r)*Math.sqrt(this.esc) * (r<1 ? mez(lim(.55+v*.45,0,1),1,r) : 1); }

  // ---------- estados
  get pose() {
    return this._pose || (this._pose = {
      quieto: () => {
        const P = this.nueva(), t = this.t + this.semilla, e = this.esc;
        const resp = Math.sin(t*1.55), peso = Math.sin(t*.42) + .25*Math.sin(t*.97);
        P.h.set(peso*.018*e, -.012*e - Math.abs(peso)*.004, 0);
        this.g(P,'Hips', por(ry(peso*.025), rz(peso*.028)));
        const pies = [['Left', this.lado.Left.tobillo.clone().add(new V3(.008,0,.02)), .17], ['Right', this.lado.Right.tobillo.clone().add(new V3(-.008,0,-.025)), .12]];
        this.cadera(P, pies, .008);
        for (const [L,T,a] of pies) this.pie(P, L, T, 0, a);
        this.torso(P, .012 - resp*.014, Math.sin(t*.23)*.03, -peso*.034);
        this.cabeza(P, .02 + resp*.008 + Math.sin(t*.31)*.03, Math.sin(t*.19)*.16*suav(Math.sin(t*.11)*2+.5), -peso*.012);
        for (const L of ['Left','Right']) {
          const s = this.lado[L].s;
          this.g(P, L+'Shoulder', rz(s*(resp*.018 - .015)));
          this.brazo(P, L, .52 - resp*.008 - s*peso*.012, .015 + Math.sin(t*.42-s)*.015, .2, .34, .06);
        }
        P.suelo = 1; return P;
      },
      saludar: () => {
        const P = this.pose.quieto(), e = this.esc, a = Math.sin(this.t*7.5);
        this.g(P,'RightShoulder', rz(-.18));
        this.mano(P, 'Right', new V3(-.40 - a*.11, 1.66 + .02*Math.abs(a), .12).multiplyScalar(e), new V3(-1,-.8,-.1), por(rz(a*.25), rz(-2.5), ry(-1.35)));
        this.dedos(P,'Right',.06);
        this.cabeza(P, -.03, -.08, .09); return P;
      },
      saltar: () => {
        const P = this.nueva(), t = this.t - (this.entra.saltar||0), e = this.esc;
        const agacha = t < .16 ? Math.sin(Math.PI*t/.16) : 0, aire = suav((t-.1)/.25);
        P.h.y = (-.17*agacha + .02*aire)*e;
        this.g(P,'Hips', rx(.12*agacha + .08*aire));
        for (const [L,d] of [['Left',1],['Right',0]]) {
          const T = this.lado[L].tobillo.clone().add(new V3(0, aire*(d ? .30 : .17)*e, aire*(d ? .10 : -.14)*e));
          this.pie(P, L, T, aire*.45, .08);
          const s = this.lado[L].s;
          this.brazo(P, L, mez(.5,.2,aire), mez(-.5*agacha, d ? .5 : 1.0, aire), mez(.35,.9,aire), .4);
        }
        this.torso(P, .3*agacha + .08*aire); this.cabeza(P, -.2*agacha - .05); return P;
      },
      caer: () => {
        const P = this.nueva(), t = this.t;
        this.g(P,'Hips', rx(-.05)); this.torso(P, -.04 + .03*Math.sin(t*7)); this.cabeza(P, .18);
        this.pierna(P,'Left', .45 + .14*Math.sin(t*8), .85 + .2*Math.sin(t*8+1), .25, .07);
        this.pierna(P,'Right', .05 - .14*Math.sin(t*8), .5 - .2*Math.sin(t*8+1), .3, .07);
        for (const L of ['Left','Right']) { const s = this.lado[L].s; this.brazo(P, L, -1.1 + .35*Math.sin(t*9+s*1.7), .45 + .3*Math.cos(t*9+s), .7, .08); }
        return P;
      },
      nadar: () => {
        const P = this.nueva(), f = this.brazada, e = this.esc, rol = .38*Math.sin(TAU*f);
        P.h.set(0, (1.21-.945)*e + .02*Math.sin(TAU*f*2), 0);
        this.g(P,'Hips', por(rx(1.47), ry(rol)));
        this.torso(P, -.05, rol*.35);
        this.cabeza(P, -.95, -rol*1.25);
        for (const [L,d] of [['Left',0],['Right',.5]]) {
          const u = frac(f+d), tira = u < .55, a = tira ? u/.55 : (u-.55)/.45;
          const ang = tira ? Math.PI*(1-suav(a)*.95-a*.05) : -Math.PI*(a*.5+suav(a)*.5);
          this.brazo(P, L, tira ? .5 - .34*Math.sin(Math.PI*a) : .58 - .5*Math.sin(Math.PI*a), ang, tira ? .25 + 1.05*Math.sin(Math.PI*a) : 1.5*Math.sin(Math.PI*a), .08);
          const k = Math.sin(TAU*(f*3+d));
          this.pierna(P, L, .03 + .28*k, .28 + .26*Math.sin(TAU*(f*3+d)-1.2), .75);
        }
        return P;
      },
      flotar: () => {
        const P = this.nueva(), t = this.t, e = this.esc;
        P.h.set(Math.sin(t*1.1)*.02, (.045*Math.sin(t*2.6) - .02)*e, 0);
        this.g(P,'Hips', rx(.14)); this.torso(P, .06 + .02*Math.sin(t*2.6)); this.cabeza(P, -.22, Math.sin(t*.4)*.12);
        for (const L of ['Left','Right']) {
          const s = this.lado[L].s, a = t*3.4;
          this.brazo(P, L, .05 + .22*Math.sin(a), .75 + .22*Math.cos(a), .75 + .2*Math.sin(a+1), .1, -.2*Math.cos(a), .5);
          this.pierna(P, L, .55 + .35*Math.sin(a+s*1.6), .95 + .35*Math.cos(a+s*1.6), .35, .2);
        }
        return P;
      },
      bucear: () => {
        const P = this.nueva(), f = frac(this.brazada*.75), e = this.esc;
        P.h.set(0, .02*Math.sin(TAU*f)*e, 0);
        const incl = 1.55 - lim(this.datos.pendiente||0,-1,1)*.9;
        this.g(P,'Hips', rx(incl)); this.torso(P, -.06 + .05*Math.sin(TAU*f)); this.cabeza(P, -.8);
        // braza submarina: brazos al frente -> abren -> al costado -> se recogen
        const tira = f < .45, a = suav(tira ? f/.45 : (f-.45)/.55);
        for (const L of ['Left','Right']) {
          const baja = tira ? mez(.6,.5,a) - .95*Math.sin(Math.PI*a) : mez(.5,.6,a);
          const ang = tira ? mez(3.05,.15,a) : mez(.15,3.05,a);
          const codo = tira ? .1 + .5*Math.sin(Math.PI*a) : 2.1*Math.sin(Math.PI*a);
          this.brazo(P, L, baja, ang, codo, .06);
          const g = frac(f-.45), enc = g < .45 ? suav(g/.45) : g < .65 ? 1-suav((g-.45)/.2) : 0;
          const abre = g > .3 && g < .75 ? Math.sin(Math.PI*(g-.3)/.45) : 0;
          this.pierna(P, L, .9*enc, 1.7*enc + .08, .8 - .9*enc, .35*abre + .04);
        }
        return P;
      },
      colgado: () => { // tirolesa: manos en la barra, cuerpo suelto y piernas algo recogidas
        const P = this.nueva(), e = this.esc, m = Math.sin(this.t*2.3), n = Math.sin(this.t*1.7+1);
        this.g(P,'Hips', rx(.10 + m*.05)); this.torso(P, -.06); this.cabeza(P, -.12, n*.12);
        for (const L of ['Left','Right']) { const s = this.lado[L].s; this.mano(P, L, new V3(s*.19*e, 2.02*e, .16*e), new V3(s*.9,-.2,.35)); this.dedos(P, L, 1); }
        this.pierna(P,'Left', .42 + m*.10, .62 + n*.12, .35, .06); this.pierna(P,'Right', .26 - m*.10, .48 - n*.1, .35, .06); return P;
      },
      sentado: () => {
        const P = this.nueva(), e = this.esc, resp = Math.sin((this.t+this.semilla)*1.5), h = .47 + .095*e;
        P.h.set(0, h - .945*e, -.02);
        this.g(P,'Hips', rx(-.06));
        for (const L of ['Left','Right']) { const s = this.lado[L].s; this.pie(P, L, new V3(s*.125*e, this.lado[L].tobillo.y, .38*e), 0, .14, 0, new V3(s*.15,.2,1)); }
        this.torso(P, .05 - resp*.012); this.cabeza(P, .02, Math.sin(this.t*.27+this.semilla)*.25);
        for (const L of ['Left','Right']) {
          const s = this.lado[L].s;
          this.mano(P, L, new V3(s*.15*e, h + .085*e, .17*e), new V3(s*.8,-.3,-1), por(ry(-s*.25), rx(-.55), rz(-s*.6)));
          this.dedos(P, L, .22);
        }
        return P;
      },
      tumbado: () => {
        const P = this.nueva(), e = this.esc, resp = Math.sin((this.t+this.semilla)*1.3);
        P.h.set(0, .125*e - .945*e, 0);
        this.g(P,'Hips', rx(-Math.PI/2)); this.torso(P, -.015*resp); this.cabeza(P, .10, .12*Math.sin(this.t*.13));
        this.pierna(P,'Left', .02, .03, .5, .07); this.pierna(P,'Right', .22, .42, .35, .09);
        for (const L of ['Left','Right']) { this.brazo(P, L, .36, -.02, .12 + .02*resp, .35, 0, 0); }
        return P;
      },
      bailar: () => {
        const P = this.nueva(), e = this.esc, b = (this.t*1.95 + this.semilla), s1 = Math.sin(Math.PI*b), bote = Math.abs(Math.sin(Math.PI*b));
        const fr = Math.sin(TAU*b/8);
        P.h.set(s1*.07*e, (-.085 + .045*bote)*e, .02*Math.sin(TAU*b/4));
        this.g(P,'Hips', por(ry(s1*.22 + fr*.3), rz(-s1*.09)));
        const pies = ['Left','Right'].map(L => { const s = this.lado[L].s, alza = Math.max(0, -s*s1)*(.6+.4*Math.abs(fr)); return [L, this.lado[L].tobillo.clone().add(new V3(s*.055*e, .045*alza*e, 0)), alza]; });
        this.cadera(P, pies.map(p => [p[0],p[1]]), .02);
        for (const [L,T,alza] of pies) this.pie(P, L, T, alza*.45, .22, alza*.45);
        this.torso(P, .06 + .05*bote, -s1*.3, s1*.13); this.cabeza(P, .05 - .12*bote, s1*.14 - fr*.2, -s1*.07);
        for (const L of ['Left','Right']) {
          const s = this.lado[L].s, a = Math.sin(Math.PI*b + (s>0?0:Math.PI)), alto = suav(Math.sin(TAU*b/16)*1.6);
          this.g(P, L+'Shoulder', rz(s*.1*bote));
          this.brazo(P, L, mez(.32, -.35, alto) + .1*a, mez(.25 + .45*a, .9 + .3*a, alto), mez(1.5 - .35*a, 1.1 + .5*a, alto), .35, .1, .2);
        }
        P.suelo = 1; return P;
      },
      conducir: () => {
        const P = this.nueva(), e = this.esc, h = .42 + .095*e, giro = lim(this.giro*.9, -1.6, 1.6);
        P.h.set(0, h - .945*e, -.02);
        this.g(P,'Hips', rx(-.22));
        for (const L of ['Left','Right']) { const s = this.lado[L].s; this.pie(P, L, new V3(s*.13*e, .17, .66*e), -.55, .1, 0, new V3(s*.2,1,.2)); }
        this.torso(P, .04, giro*.05); this.cabeza(P, .17, giro*.14);
        const c = new V3(0, h + .34*e, .37*e), R = .18*e;
        for (const L of ['Left','Right']) {
          const s = this.lado[L].s, a = (s > 0 ? .25 : Math.PI-.25) + giro*.55;
          const agarre = c.clone().add(new V3(Math.cos(a)*R, Math.sin(a)*R*.9, Math.sin(a)*R*.35));
          this.mano(P, L, agarre.add(new V3(s*.012, -.012, -.07*e)), new V3(s*.7,-1,-.2), por(ry(-s*.15), rx(-1.0), rz(-s*.75)));
          this.dedos(P, L, 1.25);
        }
        return P;
      },
      bici: () => {
        const P = this.nueva(), e = this.esc, a = this.pedal*TAU, h = .86 + .075*e;
        P.h.set(Math.sin(a)*.012, h - .945*e, -.17*e);
        this.g(P,'Hips', por(rz(Math.sin(a)*.04), rx(.36)));
        for (const L of ['Left','Right']) {
          const s = this.lado[L].s, b = a + (s > 0 ? 0 : Math.PI);
          this.pie(P, L, new V3(s*.11*e, .34 + .16*Math.cos(b), .06*e + .16*Math.sin(b)), .22 + .2*Math.sin(b+.6), .06, 0, new V3(s*.08,.3,1));
        }
        this.torso(P, .34 + .015*Math.sin(a*2), Math.sin(a)*.03); this.cabeza(P, -.55, lim(this.giro*.2,-.4,.4));
        const g = lim(this.giro*.25, -.4, .4);
        for (const L of ['Left','Right']) {
          const s = this.lado[L].s;
          this.mano(P, L, new V3(s*.23*e, 1.03*e, .40*e - s*g*.2), new V3(s,-.5,-.4), por(rx(-.95), rz(-s*.65)));
          this.dedos(P, L, 1.3);
        }
        return P;
      },
      remar: () => {
        const P = this.nueva(), e = this.esc, a = this.ciclo*TAU, h = .30 + .095*e, tira = -Math.cos(a);   // -1 al frente, +1 recogido
        P.h.set(0, h - .945*e, -.05 - .04*tira);
        this.g(P,'Hips', rx(-.05 - .12*tira));
        for (const L of ['Left','Right']) { const s = this.lado[L].s; this.pie(P, L, new V3(s*.14*e, .15, (.66 - .02*tira)*e), -.4, .12, 0, new V3(s*.2,1,.3)); }
        this.torso(P, .12 - .30*tira); this.cabeza(P, -.05 + .2*tira);
        for (const L of ['Left','Right']) {
          const s = this.lado[L].s;
          const y = h + (.30 + .09*Math.max(0,tira) - .08*Math.max(0,Math.sin(a)*-1))*e;
          this.mano(P, L, new V3(s*(.15+.05*Math.max(0,tira))*e, y, (.30 - .18*tira)*e), new V3(s,-.7,-.5), por(rx(-.9), rz(-s*.7)));
          this.dedos(P, L, 1.3);
        }
        return P;
      },
      andar: () => this.marcha(0),
      correr: () => this.marcha(1),
    });
  }
  mezcla(A, B, t) {
    A.q.forEach((q,k) => q.slerp(B.q[k], t)); A.h.lerp(B.h, t); A.suelo = mez(A.suelo, B.suelo, t); return A;
  }

  paso(dt) {
    dt = Math.min(dt, .1); this.t += dt;
    const k = 1 - Math.exp(-dt*9);
    const vObj = Math.abs(this.datos.vel||0); this.vel += lim(vObj - this.vel, -12*dt, 12*dt); if (!dt) this.vel = vObj;
    this.giro += ((this.datos.giro||0) - this.giro)*k;
    // pesos de cada estado (transicion lineal de 0,12 a 0,3 s)
    const w = this.peso, e = this.estado, av = dt/this.dur;
    const antes = w[e] || 0, ahora = dt ? Math.min(1, antes+av) : 1, resto = 1-antes;
    for (const n in w) if (n !== e) { w[n] *= resto > 1e-6 ? (1-ahora)/resto : 0; if (w[n] < 1e-4) delete w[n]; }
    w[e] = ahora;
    const wa = w.andar||0, wc = w.correr||0, r = wa+wc > 0 ? wc/(wa+wc) : 0;
    if (wa+wc > 0) this.fase = frac(this.fase + this.vel*dt/this.zancada(r));
    this.pedal = frac(this.pedal + this.vel*dt/4.6);
    this.ciclo = frac(this.ciclo + dt*(this.vel > .05 ? lim(.35+this.vel*.2,0,1.1) : 0));
    this.brazada = frac(this.brazada + dt*lim(.35+this.vel*.42, .35, 1.3));
    const lista = [];
    if (wa+wc > 0) lista.push([wa+wc, this.marcha(r)]);
    for (const n in w) if (n !== 'andar' && n !== 'correr') lista.push([w[n], this.pose[n]()]);
    let P = null, suma = 0;
    for (const [peso, Pn] of lista) { suma += peso; if (!P) P = Pn; else this.mezcla(P, Pn, peso/suma); }
    P = this.sobre(P);
    if (this.suelo && P.suelo > .01) this.ajusta(P, P.suelo);
    this.aplica(P);
  }
  // ---------- combate: una capa encima de la postura de base.  this.capa = { n, k: 0..1 del gesto, w: peso, mira: inclinacion }
  sobre(P) {
    const c = this.capa; if (!c || !(c.w > .001)) return P;
    const e = this.esc, k = lim(c.k||0), Q2 = this.nueva(); P.q.forEach((q,i) => Q2.q[i].copy(q)); Q2.h.copy(P.h); Q2.suelo = P.suelo; const M = Q2;
    const ida = (a,b,f) => k < a ? suav(k/a) : k < b ? 1 : 1 - suav((k-b)/(f-b)), pon = (L,x,y,z,puno=1.45) => { const s = this.lado[L].s; this.mano(M, L, new V3(s*x*e, y*e, z*e), new V3(s*.7,-.7,-.4)); this.dedos(M, L, puno); };
    const alto = P.h.y/e, my = y => y + alto;   // las manos van con la altura de la cadera
    const guardia = () => { pon('Left', .10, my(1.40), .40); pon('Right', .13, my(1.36), .27); };
    const n = c.n, mira = c.mira||0;
    if (n === 'guardia') { this.torso(M, .13, -.30 + .03*Math.sin(this.t*3)); this.cabeza(M, .02, .28); guardia(); }
    else if (n === 'puno_d' || n === 'puno_i') { const r = n === 'puno_d', x = ida(.38,.5,1); this.torso(M, .13+.10*x, r ? -.30+.95*x : -.30-.35*x); this.cabeza(M, 0, r ? .28-.7*x : .28); guardia(); if (r) pon('Right', mez(.13,-.02,x), my(mez(1.36,1.47,x)), mez(.27,.74,x)); else pon('Left', mez(.10,-.01,x), my(mez(1.40,1.48,x)), mez(.40,.76,x)); }
    else if (n === 'patada') { const x = ida(.42,.55,1), y = ida(.25,.62,1); this.torso(M, -.32*x, .25*x); this.cabeza(M, .2*x); guardia(); this.pierna(M, 'Right', 1.45*y, 1.6*y*(1-x)+.12, -.3*x, .05); M.suelo = P.suelo*(1-y); }
    else if (n === 'golpe') { const a = k < .36 ? suav(k/.36) : 1, b = k < .36 ? 0 : k < .6 ? suav((k-.36)/.24) : 1, f = k > .7 ? suav((k-.7)/.3) : 0; this.torso(M, -.12*a+.40*b-.28*f, -.55*a+1.15*b-.6*f); this.cabeza(M, .05, .3*a-.6*b+.3*f); const i = [.30,1.16,.18], arr = [.36,1.80,-.12], fin = [-.20,.98,.52], p = i.map((v,j) => mez(mez(mez(v,arr[j],a), fin[j], b), v, f)); pon('Right', p[0], my(p[1]), p[2], 1.55); pon('Left', mez(.2,.02,b*(1-f)), my(mez(1.2,1.15,b)), .3, .9); }
    else if (n === 'arma') { this.torso(M, .04, -.05); pon('Right', .25, my(1.02), .20, 1.4); }
    else if (n === 'larga') { this.torso(M, .05, .12); pon('Right', .19, my(1.04), .16, 1.3); pon('Left', -.02, my(1.16), .42, 1.1); }
    else if (n === 'apunta1') { const s = Math.sin(mira), q = Math.cos(mira), rt = c.ret||0; this.torso(M, .06-mira*.35-rt*.06, .0); this.cabeza(M, -mira*.5); pon('Right', .035, my(1.44+s*.58+rt*.07), .60*q-rt*.05, 1.4); pon('Left', -.005, my(1.41+s*.55+rt*.05), .56*q-rt*.05, 1.25); }
    else if (n === 'apunta2') { const s = Math.sin(mira), q = Math.cos(mira), rt = c.ret||0; this.torso(M, .10-mira*.35-rt*.05, .30); this.cabeza(M, -mira*.45+.06, -.22, -.12); pon('Right', .13, my(1.36+s*.26), .33*q-rt*.06, 1.3); pon('Left', -.03, my(1.38+s*.62+rt*.04), .62*q-rt*.05, 1.1); }
    else if (n === 'recarga') { const x = Math.sin(k*Math.PI*3)*.5+.5; this.torso(M, .12, .1); this.cabeza(M, .35); pon('Right', .12, my(1.22), .30, 1.35); pon('Left', .02, my(mez(1.02,1.18,x)), .32, 1.2); }
    else if (n === 'golpeado') { const x = ida(.22,.35,1); this.torso(M, -.42*x, .45*x, .12*x); this.cabeza(M, -.35*x, .4*x); pon('Left', .22, my(1.3+.1*x), .22, .6); pon('Right', .26, my(1.2+.15*x), .15, .6); M.h.z -= .06*x; }
    else if (n === 'esquiva') { const x = ida(.25,.6,1); M.h.y -= .24*x*e; this.torso(M, .55*x, .5*x, -.35*x); this.cabeza(M, -.35*x); for (const L of ['Left','Right']) { const s = this.lado[L].s; this.pierna(M, L, .85*x, 1.25*x, -.4*x, .18*x); } guardia(); }
    else if (n === 'empuja') { const x = ida(.35,.5,1); this.torso(M, .05+.32*x); this.cabeza(M, -.2*x); for (const L of ['Left','Right']) pon(L, .16, my(mez(1.25,1.38,x)), mez(.25,.68,x), .1); }
    else if (n === 'manos') { this.torso(M, -.06); for (const L of ['Left','Right']) pon(L, .34, my(1.86+.02*Math.sin(this.t*7)), .08, .05); }
    else if (n === 'forcejeo') { const x = Math.sin(this.t*15), y = Math.cos(this.t*13); this.torso(M, -.25+.2*y, .45*x, .2*y); this.cabeza(M, -.2, -.3*x); pon('Left', .16, my(1.20+.16*x), .48+.10*y, .5); pon('Right', .16, my(1.20-.16*x), .48-.10*y, .5); for (const L of ['Left','Right']) { const s = this.lado[L].s; this.pierna(M, L, .55+.55*s*x, .9-.4*s*y, .4, .12); } M.suelo = 0; }
    else if (n === 'cae') { const x = lim(k*1.25), q = x*x*(1.6-.6*x), g = suav(k*1.1); M.suelo = P.suelo*(1-g); M.h.set(P.h.x, mez(P.h.y, -.945*e+.13, q), P.h.z-.35*g*e); this.g(M, 'Hips', rx(-1.5*q)); this.torso(M, .22*Math.sin(Math.min(1,k*1.4)*Math.PI), .15*g); this.cabeza(M, .30*(1-g)+.05, .35*g); for (const L of ['Left','Right']) { const s = this.lado[L].s; this.pierna(M, L, .30*Math.sin(k*Math.PI)+(s>0?.22:.03)*g, (s>0?.55:.10)*g, .35*g, .16*g); this.brazo(M, L, mez(1.2,.55,g), .25*(1-g), .35*g, .35); } }
    return this.mezcla(P, Q2, lim(c.w));
  }
  // los pies siguen el terreno
  ajusta(P, g) {
    this.raiz.updateWorldMatrix(true, false);
    const M = this.raiz.matrixWorld, o = new V3().setFromMatrixPosition(M), esc = new V3().setFromMatrixScale(M).y;
    const F = this.fk(P);
    const pies = ['Left','Right'].map(L => {
      const k = this.i[L+'Foot'], w = F.p[k].clone().applyMatrix4(M);
      const dy = lim((this.suelo(w.x, w.z) - o.y)/esc, -.45, .45)*g;
      return { L, T: F.p[k].clone().add(new V3(0,dy,0)), dy, q: F.A[k].clone(), polo: Z.clone().applyQuaternion(F.A[this.i[L+'UpLeg']]) };
    });
    P.h.y += Math.min(pies[0].dy, pies[1].dy, 0);
    this.cadera(P, pies.map(p => [p.L, p.T]), .004);
    for (const p of pies) this.ik(P, p.L+'UpLeg', p.L+'Leg', p.L+'Foot', p.T, p.polo.add(new V3(0,0,.6)), Z, p.q);
  }
  aplica(P) {
    this.huesos.forEach((h,k) => {
      const r = this.r[k];
      h.quaternion.copy(r.qp).multiply(P.q[k]).multiply(r.q);
      if (h.name === 'Hips') h.position.copy(r.pos).add(P.h).applyMatrix4(r.mp);
    });
  }
}

export function creaAnima(gltf) { return new Anima(gltf.scene || gltf); }
