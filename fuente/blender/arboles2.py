"""Arboles sueltos (arbol_a, arbol_b, ceiba y sus _l1) sin bloques negros dentro de la copa.
blender -b --factory-startup -P blender\\arboles2.py   -> web/glb/nuevo_selva/plantas.glb (copia de web/glb/plantas.glb con solo esos objetos cambiados)
Lleva tambien injerta(), que cambia objetos dentro de un .glb sin tocar el resto, y la usa xelha_selva.py."""
import sys,os,json,struct,tempfile; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from comun import *
from selva2 import Selva,ramillete,mez,por,vari,azar,UP,TAU,R
# ---------------------------------------------------------------- injerto en un glb
def lee(f):
    d=open(f,'rb').read(); n=struct.unpack('<I',d[12:16])[0]; j=json.loads(d[20:20+n]); r=d[20+n:]; return j,(r[8:8+struct.unpack('<I',r[:4])[0]] if r else b'')
def trozo(j,b,i):
    """bytes guardados de un bufferView (comprimidos si lo estan)"""
    v=j['bufferViews'][i]; e=next((x for k,x in v.get('extensions',{}).items() if k.endswith('meshopt_compression')),v); return b[e.get('byteOffset',0):e.get('byteOffset',0)+e['byteLength']],v
def firma(j,b,nombre):
    """todo lo que define un nodo: transformacion, materiales y bytes de sus datos"""
    nd=next(n for n in j['nodes'] if n.get('name')==nombre); s=[json.dumps(nd,sort_keys=True)]
    if 'mesh' in nd:
        for p in j['meshes'][nd['mesh']]['primitives']:
            s.append(json.dumps(j['materials'][p['material']],sort_keys=True) if 'material' in p else '')
            for k,a in sorted(list(p['attributes'].items())+[('indices',p['indices'])]):
                ac=dict(j['accessors'][a]); t,v=trozo(j,b,ac.pop('bufferView')); w=json.loads(json.dumps(v)); w.pop('byteOffset',None)
                for x in w.get('extensions',{}).values(): x.pop('byteOffset',None)
                s+=[k,json.dumps(ac,sort_keys=True),json.dumps(w,sort_keys=True),t]
    return s
def injerta(orig,nuevo,salida,nombres):
    j,b=lee(orig); k,c=lee(nuevo); antes,bantes=lee(orig)
    V=[(trozo(j,b,i)) for i in range(len(j['bufferViews']))]; V=[(t,json.loads(json.dumps(v))) for t,v in V]; A=list(j['accessors']); mats={m['name']:i for i,m in enumerate(j['materials'])}
    for n in nombres:
        nd=next(x for x in j['nodes'] if x.get('name')==n); ne=next(x for x in k['nodes'] if x.get('name')==n)
        assert all(nd.get(q)==ne.get(q) for q in('translation','rotation','scale','matrix')),('transformacion distinta',n)
        P=[]
        for p in k['meshes'][ne['mesh']]['primitives']:
            def pasa(a):
                ac=dict(k['accessors'][a]); t,v=trozo(k,c,ac['bufferView']); V.append((t,json.loads(json.dumps(v)))); ac['bufferView']=len(V)-1; A.append(ac); return len(A)-1
            q=dict(p); q['attributes']={x:pasa(a) for x,a in p['attributes'].items()}; q['indices']=pasa(p['indices']); q['material']=mats[k['materials'][p['material']]['name']]; P.append(q)
        j['meshes'][nd['mesh']]['primitives']=P
        if 'tri' in nd.get('extras',{}): nd['extras']['tri']=sum(A[p['indices']]['count']//3 for p in P)
    # quitar lo que ya no usa nadie y rehacer el bloque binario
    acc={};vis={};NA=[];NV=[];bin_=bytearray();alt=0
    for me in j['meshes']:
        for p in me['primitives']:
            def nuevo_i(a):
                if a not in acc:
                    ac=dict(A[a]); o=ac['bufferView']
                    if o not in vis:
                        nonlocal alt
                        t,v=V[o]; v=json.loads(json.dumps(v)); e=next((x for q,x in v.get('extensions',{}).items() if q.endswith('meshopt_compression')),None)
                        while len(bin_)%4: bin_.append(0)
                        if e is None: v['byteOffset']=len(bin_); v['buffer']=0
                        else: e['byteOffset']=len(bin_); e['buffer']=0; v['byteOffset']=alt; alt+=(v['byteLength']+3)//4*4
                        bin_.extend(t); vis[o]=len(NV); NV.append(v)
                    ac['bufferView']=vis[o]; acc[a]=len(NA); NA.append(ac)
                return acc[a]
            p['attributes']={x:nuevo_i(a) for x,a in p['attributes'].items()}; p['indices']=nuevo_i(p['indices'])
    assert not j.get('images') and not j.get('animations') and not j.get('skins')
    j['accessors']=NA; j['bufferViews']=NV
    while len(bin_)%4: bin_.append(0)
    j['buffers'][0]['byteLength']=len(bin_)
    if len(j['buffers'])>1: j['buffers'][1]['byteLength']=alt
    t=json.dumps(j,separators=(',',':')).encode(); t+=b' '*(-len(t)%4)
    os.makedirs(os.path.dirname(salida),exist_ok=True)
    with open(salida,'wb') as f: f.write(struct.pack('<4sII',b'glTF',2,28+len(t)+len(bin_))+struct.pack('<I4s',len(t),b'JSON')+t+struct.pack('<I4s',len(bin_),b'BIN\0')+bin_)
    # comprobacion contra el original
    s,sb=lee(salida); malos=[n['name'] for n in antes['nodes'] if n['name'] not in nombres and firma(antes,bantes,n['name'])!=firma(s,sb,n['name'])]
    igual=all(antes.get(q)==s.get(q) for q in('asset','scene','scenes','materials','extensionsUsed','extensionsRequired','textures','samplers')) and [n['name'] for n in antes['nodes']]==[n['name'] for n in s['nodes']] and len(antes['meshes'])==len(s['meshes'])
    a,z=os.path.getsize(orig),os.path.getsize(salida)
    print('INJERTO',os.path.basename(salida),'cambiados',len(nombres),'intactos',len(antes['nodes'])-len(nombres),'distintos',malos,'cabecera igual',igual,'tamano %d -> %d (%+.1f%%)'%(a,z,100*(z/a-1)))
    assert not malos and igual and z<=a*1.15
def triangulos(ruta,n):
    j,_=lee(ruta); nd=next(x for x in j['nodes'] if x.get('name')==n); return sum(j['accessors'][p['indices']]['count']//3 for p in j['meshes'][nd['mesh']]['primitives'])
# ---------------------------------------------------------------- arboles
def tronco(m,pts,radios,lados,mt,surcos=0,nudo=0,col=(1,1,1)):
    """tubo con relieve: surcos a lo largo, nudos y radio irregular (las normales salen de la forma)"""
    V=[];U=[];F=[];L=0;ref=Vector((1,0,0)); fa=R.uniform(0,TAU); nk=R.choice((3,4,5))
    for i,p in enumerate(pts):
        t=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized(); u=(ref-t*ref.dot(t)).normalized(); w=t.cross(u); ref=u
        if i: L+=(p-pts[i-1]).length
        rr=[]
        for k in range(lados):
            a=TAU*k/lados; f=1+surcos*math.sin(nk*a+fa+i*.35)+R.uniform(-1,1)*nudo
            if R.random()<nudo*.6: f+=nudo*2.2
            rr.append(radios[i]*f)
        for k in range(lados+1):
            a=TAU*k/lados; V.append(p+(u*math.cos(a)+w*math.sin(a))*rr[k%lados]); U.append((a*max(radios),L))
    n=lados+1
    for i in range(len(pts)-1):
        for k in range(lados): F.append((i*n+k,i*n+k+1,(i+1)*n+k+1,(i+1)*n+k))
    m.malla(V,F,mt,U,True,[col]*len(V))
def bez(a,b,c,n): return [a.lerp(b,i/n).lerp(b.lerp(c,i/n),i/n) for i in range(n+1)]
def aleta(m,a,h,largo,gr,mt):
    """contrafuerte: cuna delgada que sale del tronco y muere en el suelo"""
    d=Vector((math.cos(a),math.sin(a),0)); s=Vector((-d.y,d.x,0)); A=[];B=[]; n=4; giro=R.uniform(-.25,.25)
    for i in range(n+1):
        t=i/n; q=d*(gr*1.6+largo*t)+s*giro*t*t*largo; A.append(q+UP*(h*(1-t)**2.2+.12*(1-t))); B.append(q-UP*.25)
    for i in range(n):
        w0=s*gr*.45*(1-i/n*.8); w1=s*gr*.45*(1-(i+1)/n*.8)
        for l in(1,-1):
            P=[B[i]+w0*l*1.6,B[i+1]+w1*l*1.6,A[i+1]+w1*l*.25,A[i]+w0*l*.25]
            if l>0: P=P[::-1]
            m.cara(P,mt,[((x-d*0).xy.length,x.z) for x in P],True,[(1,1,1)]*4)
        m.cara([A[i]-w0*.25,A[i+1]-w1*.25,A[i+1]+w1*.25,A[i]+w0*.25],mt,[(0,i*.3),(0,(i+1)*.3),(.2,(i+1)*.3),(.2,i*.3)],True,[(1,1,1)]*4)
def tris(m): return sum(len(f)-2 for f in m.f)
def arbol(n,sem,H,copa,alto,c1,c2,r0,ramas,K,meta,l1=False,liso=False):
    R.seed(sem); m=Selva(n); mt='tronco_coco' if liso else 'corteza'
    la=Vector((R.uniform(-1,1),R.uniform(-1,1),0))*.085*H; so=Vector((R.uniform(-1,1),R.uniform(-1,1),0))*.035*H
    def eje(t): return Vector((0,0,H*t))+la*t*t+so*math.sin(math.pi*2*t)*.6   # tronco con curva suave, sin quiebros
    T=[Vector((0,0,-.2))]+[eje(i/4) for i in range(1,5)]; top=T[-1]
    cc=top+Vector((0,0,alto*.55))
    # racimos repartidos por la copa (igual de cerca que de lejos), con huecos entre ellos
    rac=[]
    for i in range(K):
        z=1-1.45*(i+.5)/K; a=i*2.39996+R.uniform(-.3,.3); h=math.sqrt(max(0,1-z*z)); f=R.uniform(.76,1.02) if i%5 else R.uniform(.25,.55)
        rac.append((cc+Vector((math.cos(a)*h*copa*.86*f,math.sin(a)*h*copa*.86*f,z*alto*.58*f)),copa*R.uniform(.19,.27)*(1.1 if liso else 1)))
    # tronco
    tp=[Vector((0,0,-.2)),eje(.03),eje(.11),eje(.24),eje(.4),eje(.58),eje(.78),eje(1)]
    tr=[r0*1.75,r0*1.45,r0*1.17,r0*1.0,r0*.9,r0*.85,r0*.77,r0*.66]
    if l1: tronco(m,[T[0],T[1],T[3],T[4]],[r0*1.5,r0,r0*.8,r0*.66],6,mt)
    else: tronco(m,tp,tr,14 if liso else 10,mt,.15 if liso else .14,.08)
    if liso:
        for i in range(3 if l1 else 7): aleta(m,i*TAU/(3 if l1 else 7)+R.uniform(-.3,.3),H*R.uniform(.22,.38),R.uniform(1.3,2.3),r0*.8,mt)
    elif not l1:
        for i in range(5):
            a=i*TAU/5+R.uniform(-.4,.4); d=Vector((math.cos(a),math.sin(a),0))
            tronco(m,bez(d*r0*.55+UP*R.uniform(.35,.55),d*r0*1.7+UP*.12,d*(r0*R.uniform(3.2,4.4))-UP*.14,3),[r0*.55,r0*.4,r0*.22,r0*.06],5,mt,0,.12)
        for i in range(3):   # nudos y muñones de ramas viejas
            z=R.uniform(.25,.85)*H; a=R.uniform(0,TAU); d=Vector((math.cos(a),math.sin(a),.35)); j=min(3,int(z/H*4)); q=T[j].lerp(T[j+1],z/H*4-j)
            tronco(m,[q+d*r0*.45,q+d*r0*1.05,q+d*r0*1.35],[r0*.36,r0*.24,r0*.08],5,mt,0,.1)
    # ramas: cada una lleva a unos cuantos racimos vecinos
    orden=sorted(range(K),key=lambda i:math.atan2(rac[i][0].y-cc.y,rac[i][0].x-cc.x)); G=[orden[i*K//ramas:(i+1)*K//ramas] for i in range(ramas)]
    for g,ids in enumerate(G):
        med=sum((rac[i][0] for i in ids),Vector())/len(ids); q=T[3].lerp(T[4],R.uniform(.1,1)); fin=q.lerp(med,.62)
        codo=q.lerp(fin,.45)+UP*(fin-q).length*.16+azar(.12*copa/3)
        B=bez(q,codo,fin,2 if l1 else 4); g0=r0*R.uniform(.42,.56)
        if l1: tronco(m,B,[g0,g0*.7,g0*.45],3,mt); continue
        tronco(m,B,[g0*(1-.55*i/4) for i in range(5)],7 if liso else 5,mt,0,.06)
        for i in ids:
            c,rr=rac[i]; o=B[R.choice((2,3,4))]; C=bez(o,o.lerp(c,.5)+UP*(c-o).length*.14+azar(.08),c,3)
            tronco(m,C,[g0*.36,g0*.27,g0*.18,g0*.07],4,mt,0,.05)
    if not l1:
        for c,rr in rac:   # ramillas finas que asoman en cada racimo
            d=(c-cc).normalized()
            for k in range(2):
                e=c+(d+azar(.7)).normalized()*rr*.8; tronco(m,[c-d*rr*.25,c.lerp(e,.5)+azar(.06),e],[r0*.07,r0*.045,r0*.015],3,mt)
    # hojas: rellenan lo que queda de presupuesto
    cada=2 if l1 else 4; total=(meta-tris(m))//cada; pesos=[rr*rr for _,rr in rac]; sp=sum(pesos); cont=[int(total*p/sp) for p in pesos]
    for i in range(total-sum(cont)): cont[i%K]+=1
    z0=cc.z-alto*.6; z1=cc.z+alto*.7
    L0=(copa*.255 if l1 else copa*.163) if not liso else (copa*.215 if l1 else copa*.115)
    for (c,rr),num in zip(rac,cont):
        tono=R.uniform(.82,1.15)
        for i in range(num):
            z=1-1.7*(i+R.random())/num; a=i*2.39996+R.uniform(-.5,.5); h=math.sqrt(max(0,1-z*z)); q=Vector((math.cos(a)*h,math.sin(a)*h,z))
            p=c+Vector((q.x,q.y,q.z*.74))*rr*R.uniform(.55,1.08)
            d=(Vector((q.x,q.y,0))*.75+q*.4-UP*R.uniform(.05,.45)+azar(.35)).normalized(); s=d.cross(UP); s=s.normalized() if s.length>.05 else Vector((1,0,0)); s=Matrix.Rotation(R.uniform(-1.2,1.2),3,d)@s
            f=max(0,min(1,(p.z-z0)/(z1-z0))); col=vari(mez(c1,c2,R.random()**1.3*f),.18); col=por(col,(.62+.38*f)*(.82+.18*q.z)*1.5*tono)
            L=L0*R.uniform(.8,1.25)
            ramillete(m,p-d*L*.55,d,s,L,L*R.uniform(.85,1),col,(2,3,7,2,3),cc.lerp(c,.35),l1)
    o=m.objeto(); me=o.data; N=[]
    for pl in me.polygons:
        ck=m.cen.get(pl.index)
        for li in pl.loop_indices:
            if ck is None: N.append((0,0,0)); continue
            v=me.vertices[me.loops[li].vertex_index].co; ce,k=ck
            N.append(tuple(((v-ce).normalized()*k+pl.normal*(1-k)+UP*.3).normalized()))
    me.normals_split_custom_set(N); return o
ARBOLES=dict(arbol_a=(31,3.4,3.6,3.4,(.03,.08,.015),(.10,.18,.035),.22,6,18,False),
             arbol_b=(37,2.3,2.6,2.2,(.035,.085,.02),(.13,.21,.05),.15,5,14,False),
             ceiba=(41,9,6.5,5,(.03,.075,.015),(.09,.17,.03),.5,8,30,True))
# triangulos fijos (lejos, los de la version anterior; cerca, +15 %), para poder repetir el guion sin que crezcan
META=dict(arbol_a=5401,arbol_a_l1=1116,arbol_b=3855,arbol_b_l1=856,ceiba=7756,ceiba_l1=1536)
if __name__=='__main__':
    orig=RAIZ+'/web/glb/plantas.glb'; sal=RAIZ+'/web/glb/nuevo_selva/plantas.glb'; limpia(); O=[]; nombres=[]
    for n,(sem,H,copa,alto,c1,c2,r0,ramas,K,liso) in ARBOLES.items():
        for l1 in(False,True):
            x=n+('_l1' if l1 else ''); meta=META[x]
            o=arbol(x,sem,H,copa,alto,c1,c2,r0,ramas,K,meta,l1,liso); O.append(o); nombres.append(x)
            v=[p.co for p in o.data.vertices]; print('TRI',x,triangulos(orig,x),'->',sum(len(p.vertices)-2 for p in o.data.polygons),[round(min(q[i] for q in v),1) for i in range(3)],[round(max(q[i] for q in v),1) for i in range(3)])
    tmp=os.path.join(tempfile.gettempdir(),'arboles2_nuevos.glb'); exporta(O,tmp); injerta(orig,tmp,sal,nombres)
