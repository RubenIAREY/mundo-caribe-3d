"""arbol_mangle de Xel-Ha (mangle rojo) con la tecnica de arboles2.py: copa de ramilletes sin bloques negros y raices en zancos.
blender -b --factory-startup -P blender\\mangle.py   -> web/glb/nuevo_mangle/xelha.glb (copia de web/glb/xelha.glb con solo arbol_mangle y arbol_mangle_l1 cambiados)"""
import sys,os,tempfile; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from comun import *
from selva2 import Selva,ramillete,mez,por,vari,azar,UP,TAU,R
from arboles2 import injerta,triangulos,tris,tronco,bez
META=dict(arbol_mangle=4600,arbol_mangle_l1=640)
def raiz(m,a,h,r,g,l1,base=.1):
    """zanco: sale del tronco a la altura h, se arquea y se clava en el agua a r metros; devuelve sus puntos"""
    d=Vector((math.cos(a),math.sin(a),0)); s=Vector((-d.y,d.x,0)); t=s*R.uniform(-.3,.3)
    p0=d*base+UP*h; p1=d*r*.62+t+UP*(h*R.uniform(.92,1.2)); p2=d*r*R.uniform(.98,1.08)+t*1.3+UP*(-.25); P=bez(p0,p1,p2,3 if l1 else 7)
    P=[p+azar(.025) if 0<i<len(P)-1 else p for i,p in enumerate(P)]; P.append(p2+d*.08-UP*.95); n=len(P)
    tronco(m,P,[g*(1-.45*i/(n-1)) for i in range(n)],3 if l1 else 5,'cen_raiz',0,0 if l1 else .1,(.95,.9,.85)); return P
def mangle(n,sem,meta,l1):
    R.seed(sem); m=Selva(n)
    # tronco corto y torcido, que arranca por encima del agua
    T=[Vector((0,0,.45)),Vector((.09,-.06,1.1)),Vector((.03,.02,1.75)),Vector((-.08,.12,2.6))]
    tronco(m,T if not l1 else [T[0],T[2],T[3]],[.15,.13,.11,.085] if not l1 else [.16,.12,.085],5 if l1 else 8,'corteza',0,0 if l1 else .1)
    # raices en zancos (las mismas de cerca y de lejos, en el mismo orden), con hijas que bajan de ellas
    nz=6 if l1 else 13
    for k in range(nz):
        a=k*2.39996+R.uniform(-.25,.25); h=R.uniform(.5,1.65); r=R.uniform(.75,1.95); g=R.uniform(.05,.08)*(1.45 if l1 else 1)
        P=raiz(m,a,h,r,g,l1)
        if not l1:
            for j in range(1 if k%3 else 2):
                o=P[R.randint(2,4)]; b=a+R.choice((-1,1))*R.uniform(.35,.85); d=Vector((math.cos(b),math.sin(b),0)); f=o+d*R.uniform(.25,.7); f.z=-.3
                tronco(m,bez(o,o.lerp(f,.6)+UP*(o.z-f.z)*.3,f,4),[g*.55,g*.45,g*.36,g*.3,g*.24],4,'cen_raiz',0,.1,(.9,.86,.8))
    # copa: ramas hasta racimos repartidos en una cupula baja y ancha
    rac=[]; K=11
    for i in range(K):
        a=i*2.39996+R.uniform(-.3,.3); f=(i+.5)/K; z=R.uniform(2.0,2.7) if i%3==0 else R.uniform(2.6,3.5); rr=R.uniform(1.15,1.85) if i%3==0 else R.uniform(.5,1.35)
        rac.append((Vector((math.cos(a)*rr,math.sin(a)*rr,z)),R.uniform(.58,.8)))
    rac.append((Vector((0,0,3.65)),.85))
    for i,(c,rr) in enumerate(rac):
        q=T[1].lerp(T[3],R.uniform(.25,1)); B=bez(q,q.lerp(c,.45)+UP*(c-q).length*.18+azar(.08),c,2 if l1 else 4); g=R.uniform(.045,.065)
        if l1:
            if i%2==0: tronco(m,B,[g,g*.7,g*.4],3,'corteza')
            continue
        tronco(m,B,[g*(1-.6*j/4) for j in range(5)],5,'corteza',0,.06)
        for k in range(2):   # ramillas que asoman
            e=c+((c-Vector((0,0,2.4))).normalized()+azar(.6)).normalized()*rr*.8; tronco(m,[B[3],B[3].lerp(e,.5)+azar(.06),e],[.018,.012,.005],3,'corteza')
    if not l1:
        for i in range(4):   # raices que cuelgan de las ramas hasta el agua
            c=rac[(i*3)%K][0]; p=Vector((c.x*.8,c.y*.8,c.z*.78)); f=Vector((c.x*R.uniform(.85,1.1),c.y*R.uniform(.85,1.1),-.4))
            tronco(m,[p,p.lerp(f,.3)+azar(.16),p.lerp(f,.55)+azar(.16),p.lerp(f,.8)+azar(.1),f],[.018,.014,.012,.012,.016],3,'cen_raiz',0,.1,(.85,.8,.72))
    # hojas: relleno en penumbra dentro y hojas brillantes fuera, hasta agotar el presupuesto
    cada=2 if l1 else 4; centro=Vector((0,0,2.3))
    for c,rr in rac:
        for i in range(1 if l1 else 4):
            q=azar().normalized(); p=c+Vector((q.x,q.y,q.z*.6))*rr*R.uniform(.05,.4); d=(q+azar(.7)).normalized(); L=rr*(R.uniform(.85,1.15) if not l1 else 1.3)
            ramillete(m,p-d*L*.5,d,d.cross(azar()),L,L*.95,vari((.035,.085,.02),.2),(0,1,4,5),c-UP*rr,True,.6)
    total=(meta-tris(m))//cada; pesos=[rr*rr for _,rr in rac]; sp=sum(pesos); cont=[int(total*p/sp) for p in pesos]
    for i in range(total-sum(cont)): cont[i%len(rac)]+=1
    for (c,rr),num in zip(rac,cont):
        tono=R.uniform(.82,1.16)
        for i in range(num):
            z=1-1.7*(i+R.random())/num; a=i*2.39996+R.uniform(-.5,.5); h=math.sqrt(max(0,1-z*z)); q=Vector((math.cos(a)*h,math.sin(a)*h,z))
            p=c+Vector((q.x,q.y,q.z*.68))*rr*R.uniform(.6,1.1); out=Vector((q.x,q.y,0)); out=out.normalized() if out.length>.05 else Vector((1,0,0))
            d=(q*.45+out*.7+azar(.4)-UP*R.uniform(.02,.35)).normalized(); s=d.cross(UP); s=s.normalized() if s.length>.05 else out.cross(UP); s=Matrix.Rotation(R.uniform(-1.2,1.2),3,d)@s
            f=max(0,min(1,(p.z-1.6)/2.4)); col=por(vari(mez((.04,.11,.022),(.15,.22,.045),R.random()**1.3*f),.18),(.66+.34*f)*(.85+.15*q.z)*1.45*tono)
            L=(R.uniform(.34,.52) if not l1 else R.uniform(.95,1.3))*(1 if rr>.6 else .9)
            ramillete(m,p-d*L*.55,d,s,L,L*R.uniform(.82,1),col,(0,1,4,5),centro.lerp(c,.6),l1)
    o=m.objeto(); me=o.data; N=[]
    for pl in me.polygons:
        ck=m.cen.get(pl.index)
        for li in pl.loop_indices:
            if ck is None: N.append((0,0,0)); continue
            v=me.vertices[me.loops[li].vertex_index].co; ce,k=ck
            N.append(tuple(((v-ce).normalized()*k+pl.normal*(1-k)+UP*.3).normalized()))
    me.normals_split_custom_set(N); return o
if __name__=='__main__':
    orig=RAIZ+'/web/glb/xelha.glb'; sal=RAIZ+'/web/glb/nuevo_mangle/xelha.glb'; limpia(); O=[]; nombres=['arbol_mangle','arbol_mangle_l1']
    for l1 in(False,True):
        x=nombres[l1]; o=mangle(x,17,META[x],l1); O.append(o)
        v=[p.co for p in o.data.vertices]; print('TRI',x,triangulos(orig,x),'->',sum(len(p.vertices)-2 for p in o.data.polygons),[round(min(q[i] for q in v),1) for i in range(3)],[round(max(q[i] for q in v),1) for i in range(3)])
    tmp=os.path.join(tempfile.gettempdir(),'xelha_mangle_nuevos.glb'); exporta(O,tmp); injerta(orig,tmp,sal,nombres)
