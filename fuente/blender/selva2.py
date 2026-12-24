"""Manchas de selva de 14 m, segunda version: troncos, ramas, lianas, copas por capas, helechos y hojas anchas.
blender -b --factory-startup -P blender\\selva2.py                      -> web/glb/nuevo_selva/selva2.glb
blender -b --factory-startup -P blender\\selva2.py -- --prueba X.glb    -> ademas, un plantas.glb completo con estas manchas, para probar
Mismos nombres, origen, tamano y materiales (hoja y hoja_ramo) que plantas.selva(n,sem,l1)."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from comun import *
import plantas
R=random.Random(); UP=Vector((0,0,1)); TAU=6.2832
MADERA=((.13,.095,.06),(.19,.15,.10),(.085,.065,.04),(.16,.14,.11))
TONOS=(((.045,.11,.02),(.15,.27,.05)),((.03,.085,.026),(.09,.20,.06)),((.06,.125,.018),(.19,.27,.05)),((.025,.07,.016),(.085,.17,.036)))
def mez(a,b,t): return tuple(a[i]+(b[i]-a[i])*t for i in range(3))
def por(c,k): return tuple(x*k for x in c)
def vari(c,k=.18): j=1+R.uniform(-k,k); return (c[0]*j*(1+R.uniform(-.1,.14)),c[1]*j,c[2]*j)
def azar(s=1): return Vector((R.gauss(0,s),R.gauss(0,s),R.gauss(0,s)))
class Selva(Malla):
    """Malla que recuerda desde donde sale la luz de cada cara de hoja."""
    def __init__(s,n): super().__init__(n); s.cen={}
    def centro(s,desde,c,k=.8):
        for i in range(desde,len(s.f)): s.cen[i]=(c,k)
    def hojas(s,V,F,C,c,k=.8,mt='hoja',U=None):
        i=len(s.f); s.malla(V,F,mt,U,True,C); s.centro(i,c,k)
def ramillete(m,p,d,s,L,W,col,cas,centro,l1,k=.7):
    """Rama de hojas curvada (dos tramos) que sale de p hacia d; la cara buena mira hacia fuera de la copa."""
    cs=R.choice(cas); u0,v0=(cs%4)*.25,(.5 if cs<4 else 0); e=.004; a,b=u0+e,u0+.25-e
    s=s.normalized(); n=s.cross(d).normalized(); med=p+d*L*.5
    if n.dot(med-centro+UP*.4)<0: s=-s; n=-n
    if R.random()<.5: a,b=b,a
    s=s*W*.5; o=por(col,.55); h=por(col,1.2)
    if l1:
        V=[p-s,p+s,p+d*L+s,p+d*L-s]; U=[(a,v0+e),(b,v0+e),(b,v0+.5-e),(a,v0+.5-e)]; C=[o,o,h,h]; F=[(0,1,2,3)]
    else:
        q=med+n*L*R.uniform(.08,.2); t=p+d*L-UP*L*R.uniform(.05,.22); vm=v0+.25
        V=[p-s,p+s,q+s,q-s,t+s,t-s]; U=[(a,v0+e),(b,v0+e),(b,vm),(a,vm),(b,v0+.5-e),(a,v0+.5-e)]; C=[o,o,col,col,h,h]; F=[(0,1,2,3),(3,2,4,5)]
    # el orden de los vertices decide la cara delantera
    if (V[F[0][1]]-V[F[0][0]]).cross(V[F[0][2]]-V[F[0][0]]).dot(n)<0: F=[f[::-1] for f in F]
    m.hojas(V,F,C,centro,k,'hoja_ramo',U)
def palo(m,pts,r0,r1,lados,col):
    n=len(pts); i=len(m.f); c=vari(col,.14); m.tubo(pts,[(r0+(r1-r0)*(k/(n-1))**.8)*R.uniform(.86,1.14) for k in range(n)],'hoja',lados,False,col=c)
    nudo={}
    for f in range(i,len(m.f)):   # corteza moteada, con musgo a ratos
        C=[]
        for v in m.f[f]:
            if v not in nudo: nudo[v]=mez(por(c,R.uniform(.55,1.4)),(.06,.11,.02),max(0,R.uniform(-.9,.8)))
            C.append(nudo[v])
        m.col[f]=C
def liana(a,b,n,panza):
    d=b-a; s=d.cross(UP); s=s.normalized() if s.length>.1 else Vector((1,0,0)); f=R.uniform(0,TAU); am=R.uniform(.06,.16); t=s.cross(d).normalized()
    return [a+d*(i/n)-UP*panza*math.sin(math.pi*i/n)+(s*math.sin(f+i*.65)+t*math.cos(f+i*.65))*am*math.sin(math.pi*i/n) for i in range(n+1)]
def curva(a,b,n,comba=0,ruido=0):
    dv=azar(ruido*1.3); dv.z*=.3
    d=b-a; return [a+d*(i/n)+(UP*comba+dv)*math.sin(math.pi*i/n) for i in range(n+1)]
def helecho(m,p,tam,l1=False):
    """Frondes arqueados con el dibujo de una rama de foliolos (casillas 0 y 1): 6 triangulos por fronde."""
    col=vari(R.choice(((.10,.23,.035),(.14,.29,.045),(.07,.18,.035))),.15); nf=R.randint(7,9); a0=R.uniform(0,TAU)
    for f in range(nf):
        a=a0+f*TAU/nf+R.uniform(-.25,.25); d=Vector((math.cos(a),math.sin(a),0)); s=Vector((-d.y,d.x,0)); L=tam*R.uniform(.75,1.2); h=L*R.uniform(.45,.9); W=L*R.uniform(.5,.62)
        cs=R.choice((0,1)); u0=cs*.25; e=.004; V=[];U=[];C=[];F=[]; c=vari(col,.12)
        for i,t in enumerate((0,.34,.67,1)):
            q=p+d*L*t+UP*h*(2.2*t-1.75*t*t); V+=[q-s*W*.5,q+s*W*.5]; U+=[(u0+e,.5+e+(.5-2*e)*t),(u0+.25-e,.5+e+(.5-2*e)*t)]; C+=[por(c,.6+.65*t)]*2
            if i: j=2*i-2; F.append((j,j+1,j+3,j+2))
        if (V[1]-V[0]).cross(V[2]-V[0]).z<0: F=[x[::-1] for x in F]
        m.hojas(V,F,C,p-UP*tam,.45,'hoja_ramo',U)
def ancha(m,p,d,L,col,centro):
    """Hoja ancha: dibujo de hojas grandes (casillas 4-6) curvado; la silueta es de hoja, no de poligono."""
    d=d.normalized(); ramillete(m,p-d*L*.25,d,d.cross(UP)+azar(.35),L*1.25,L*1.1,por(col,1.3),(4,5,6),centro,False,.5)
def selva(n,sem,l1=False):
    R.seed(sem); m=Selva(n)
    # --- reparto (igual para cerca y lejos: mismas copas, misma silueta)
    copas=[]; a0=R.uniform(0,TAU)
    def copa(a,r,z,rad,capa): copas.append((Vector((math.cos(a)*r,math.sin(a)*r,z)),rad,capa,R.randrange(len(TONOS))))
    for i in range(5): copa(a0+i*2.4,R.uniform(.6,3.9),R.uniform(5.0,6.3),R.uniform(1.6,2.15),2)
    for i in range(8): copa(a0+i*TAU/8+R.uniform(-.3,.3),R.uniform(3.2,6.0),R.uniform(2.9,4.2),R.uniform(1.25,1.85),1)
    for i in range(3): copa(a0+1+i*TAU/3,R.uniform(.3,2.2),R.uniform(2.6,3.6),R.uniform(1.6,2.0),1)
    for i in range(9): copa(a0+.4+i*TAU/9+R.uniform(-.3,.3),R.uniform(4.3,6.9),R.uniform(.55,1.25),R.uniform(.7,1.3),0)
    # --- troncos con sus ramas
    alta=[c for c in copas if c[2]]; troncos=[]
    for i,(c,rad,capa,_) in enumerate([x for x in copas if x[2]==2]+[x for x in copas if x[2]==1][:5]):
        pie=Vector((c.x*R.uniform(.7,1.05)+R.uniform(-.8,.8),c.y*R.uniform(.7,1.05)+R.uniform(-.8,.8),-.6)); gordo=R.uniform(.2,.34) if capa==2 else R.uniform(.09,.17)
        T=curva(pie,c+Vector((0,0,-rad*.1)),4 if not l1 else 2,0,.38 if not l1 else .2); troncos.append(T); col=R.choice(MADERA)
        if l1: palo(m,T,gordo*1.25,gordo*.6,3,por(col,.8)); continue
        palo(m,T,gordo,gordo*.35,6 if capa==2 else 5,col)
        for k in range(3):
            j=R.randrange(1,4); q=T[j].lerp(T[j+1],R.random()); cerca=sorted(alta,key=lambda x:(x[0]-q).length)[1:6]; e=R.choice(cerca)[0]+azar(.45); e=q+(e-q)*min(1,3.2/max(.1,(e-q).length))
            palo(m,curva(q,e,3,R.uniform(.15,.55),.14),gordo*R.uniform(.28,.45),.018,4,col)
        if capa==2:   # contrafuertes
            for k in range(2):
                a=R.uniform(0,TAU); d=Vector((math.cos(a),math.sin(a),0)); base=Vector((pie.x,pie.y,0)); palo(m,[base+UP*R.uniform(.5,.9)+d*gordo*.5,base+d*(gordo+.18)+UP*.16,base+d*(gordo+R.uniform(.5,.8))-UP*.25],gordo*.42,.03,3,por(col,.85))
    if not l1:
        for i in range(8):   # varas finas del sotobosque
            a=R.uniform(0,TAU); r=R.uniform(2.5,6.8); p=Vector((math.cos(a)*r,math.sin(a)*r,-.4)); e=p+Vector((R.uniform(-.9,.9),R.uniform(-.9,.9),R.uniform(2.2,3.9)))
            T=curva(p,e,4,0,.2); palo(m,T,R.uniform(.035,.07),.012,3,R.choice(MADERA))
            for k in range(2):
                q=T[3].lerp(T[4],R.random()); d=Vector((R.uniform(-1,1),R.uniform(-1,1),R.uniform(0,.6))).normalized()
                ramillete(m,q,d,d.cross(UP)+azar(.3),R.uniform(.55,.8),R.uniform(.5,.7),vari((.085,.17,.035),.2),(0,1,6),q-UP,False)
        for i in range(9):   # lianas
            c,rad,_,_=R.choice(alta); p=c+Vector((R.uniform(-1,1)*rad*.8,R.uniform(-1,1)*rad*.8,-rad*.35)); col=vari(R.choice(((.14,.11,.055),(.09,.10,.035),(.19,.16,.09))),.15); gr=R.uniform(.014,.03)
            if i%3==0:   # cuelga de una copa a otra
                o=R.choice(sorted(alta,key=lambda x:(x[0]-p).length)[1:5]); e=o[0]+Vector((R.uniform(-.6,.6),R.uniform(-.6,.6),-o[1]*.4)); palo(m,liana(p,e,10,R.uniform(.9,1.9)),gr,gr,3,col)
            else:
                e=Vector((p.x+R.uniform(-.9,.9),p.y+R.uniform(-.9,.9),R.uniform(-.2,1.4))); palo(m,liana(p,e,10,R.uniform(-.2,.2)),gr,gr*.8,3,col)
        for T in troncos[:5]:   # trepadoras pegadas al tronco
            for k in range(4):
                t=R.uniform(.12,.7)*(len(T)-1); j=int(t); q=T[j].lerp(T[j+1],t-j); a=R.uniform(0,TAU); d=Vector((math.cos(a),math.sin(a),R.uniform(-.2,.5))).normalized()
                ancha(m,q+d*.16,d+azar(.2),R.uniform(.24,.4),vari((.07,.17,.028),.2),q-UP*.3)
    # --- copas
    for c,rad,capa,tono in copas:
        c1,c2=TONOS[tono]
        dentro=(4,5,5)[capa] if l1 else (7,9,11)[capa]
        for i in range(dentro):   # masa oscura de dentro: hojas grandes en penumbra, en todas direcciones
            q=azar().normalized(); p=c+Vector((q.x,q.y,q.z*.65))*rad*R.uniform(.05,.42); d=(q+azar(.7)).normalized(); L=rad*R.uniform(.7,1.0); s=d.cross(azar())
            ramillete(m,p-d*L*.5,d,s,L,L*.95,vari(por(c1,.58 if not l1 else .8),.2),(2,3,7,2),c-UP*rad,True if (l1 or i%2) else False,.6)
        fuera=(9,13,16)[capa] if l1 else (29,40,51)[capa]
        for i in range(fuera):
            z=1-1.75*(i+R.random())/fuera; a=i*2.39996+R.uniform(-.4,.4); h=math.sqrt(max(0,1-z*z)); q=Vector((math.cos(a)*h,math.sin(a)*h,z))
            bulto=R.uniform(.68,1.08) if R.random()<.88 else R.uniform(1.08,1.24)
            p=c+Vector((q.x,q.y,q.z*.72))*rad*bulto; p.z=max(.12,p.z)
            out=Vector((q.x,q.y,0)); out=out.normalized() if out.length>.05 else Vector((1,0,0))
            d=(q*.45+out*.8+azar(.38)-UP*R.uniform(.1,.55)).normalized(); s=d.cross(UP); s=s.normalized() if s.length>.05 else out.cross(UP); s=Matrix.Rotation(R.uniform(-1.15,1.15),3,d)@s
            f=max(0,min(1,.5+.55*q.z+.06*(c.z-3.5))); col=vari(mez(c1,c2,f*R.uniform(.55,1)),.2); col=por(col,(1.08 if l1 else 1.25)*(.72+.28*f))
            L=R.uniform(.6,.98) if not l1 else R.uniform(1.65,2.15)
            ramillete(m,p-d*L*.55,d,s,L,L*R.uniform(.82,1),col,(2,3,7,2,0) if not l1 else (2,3,2,3,7),c,l1)
    # --- sotobosque
    if l1:
        for i in range(20):   # matas bajas que cierran el pie
            a=i*TAU/20+R.uniform(-.15,.15); r=R.uniform(2.5,6.6); p=Vector((math.cos(a)*r,math.sin(a)*r,-.15)); d=(Vector((math.cos(a),math.sin(a),0))*.5+UP+azar(.25)).normalized()
            ramillete(m,p,d,d.cross(Vector((math.cos(a),math.sin(a),0))),R.uniform(1.2,1.9),R.uniform(1.3,1.9),vari((.055,.12,.025),.25),(2,3,6,4),Vector((0,0,-2)),True)
    else:
        for i in range(17):
            a=i*TAU/17+R.uniform(-.2,.2); r=R.uniform(4.0,7.6) if i%4 else R.uniform(1.5,3.5); helecho(m,Vector((math.cos(a)*r,math.sin(a)*r,R.uniform(-.05,.2))),R.uniform(1.0,1.75))
        for i in range(10):
            a=i*TAU/10+.3+R.uniform(-.2,.2); r=R.uniform(3.4,7.2); base=Vector((math.cos(a)*r,math.sin(a)*r,0)); tam=R.uniform(.7,1.15); col=vari(R.choice(((.08,.19,.03),(.12,.26,.04),(.05,.14,.035))),.15)
            for k in range(6):
                b=R.uniform(0,TAU); alto=R.uniform(.12,1.0)*tam; d=Vector((math.cos(b),math.sin(b),R.uniform(-.05,.75)))
                p=base+Vector((math.cos(b)*.1,math.sin(b)*.1,alto));
                palo(m,[base-UP*.2,base.lerp(p,.35)+UP*(p.z-base.z)*.35,p],.018,.01,3,(.10,.17,.04)); ancha(m,p,d,tam*R.uniform(.6,.95),vari(col,.14),base-UP)
        for i in range(9):   # hojarasca y brotes a ras de suelo
            a=R.uniform(0,TAU); r=R.uniform(1,7.4); p=Vector((math.cos(a)*r,math.sin(a)*r,-.08)); d=(Vector((R.uniform(-1,1),R.uniform(-1,1),R.uniform(.5,1.3)))).normalized(); L=R.uniform(.45,.85)
            ramillete(m,p,d,d.cross(azar()),L,L,vari((.07,.14,.028),.3),(0,1,6,3),p-UP*1.5,True)
    o=m.objeto(); me=o.data; N=[]
    for pl in me.polygons:
        ck=m.cen.get(pl.index)
        for li in pl.loop_indices:
            if ck is None: N.append((0,0,0)); continue
            v=me.vertices[me.loops[li].vertex_index].co; c,k=ck
            N.append(tuple(((v-c).normalized()*k+pl.normal*(1-k)+UP*.3).normalized()))
    me.normals_split_custom_set(N); return o
def manchas():
    return [selva('selva_a'+x,43,bool(x)) for x in('','_l1')]+[selva('selva_b'+x,47,bool(x)) for x in('','_l1')]
if __name__=='__main__':
    limpia(); O=manchas()
    for o in O: o['tri']=sum(len(p.vertices)-2 for p in o.data.polygons)
    print('TRI',{o.name:o['tri'] for o in O}); os.makedirs(RAIZ+'/web/glb/nuevo_selva',exist_ok=True); exporta(O,RAIZ+'/web/glb/nuevo_selva/selva2.glb')
    if '--prueba' in sys.argv:
        ruta=sys.argv[sys.argv.index('--prueba')+1]; limpia(); plantas.selva=selva; P=plantas.todo()
        for o in P: o['tri']=sum(len(p.vertices)-2 for p in o.data.polygons)
        exporta(P,ruta)
    if '--foto' in sys.argv:
        limpia(); O=manchas()
        O[0].location=(0,0,0); O[2].location=(17,3,0); O[1].location=(-19,22,0); O[3].location=(17,30,0)
        g=Malla('suelo'); g.caja((-80,-60,-.5),(80,90,-.05),'losa'); g.objeto(); tmp=os.path.join(os.environ.get('TEMP','.'),'selva2_foto.png'); foto(tmp,(2,-21,4.0),(5,0,3.4),30,1600,800,32)
        im=bpy.data.images.load(tmp); im.file_format='JPEG'; im.save(filepath=RAIZ+'/_capturas/selva2_blender.jpg',quality=90)
