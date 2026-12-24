"""Animales por codigo, con color por vertice. Cabeza hacia -Y, +X es su izquierda, unidades reales.
   blender -b --factory-startup -P blender/animales.py [-- --fotos] [--solo=coati,raya]
   iguana y coati: origen en el suelo. Voladores y nadadores: origen en el centro del cuerpo.
   Las alas y aletas son HIJOS con el origen en el hombro: baten girando sobre su Y local de Blender (Z en el juego)."""
import sys,os,math,random
AQUI=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,AQUI)
import comun
from comun import *
from muebles import curva,normales,tris
from mathutils import noise
PI=math.pi; CAPT=os.path.join(comun.RAIZ,'_capturas')
def V3(*a): return Vector(a)
def lin(c): return tuple((x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for x in c)
def mz(a,b,t):
    t=max(0,min(1,t)); return tuple(a[i]+(b[i]-a[i])*t for i in range(3))
def ss(a,b,x):
    t=max(0,min(1,(x-a)/(b-a))); return t*t*(3-2*t)
def rui(p,f,s=0): return noise.noise(V3(p[0]*f+s,p[1]*f,p[2]*f))
M_='color_mate'; B_='color_brillo'

def cuerpo(s,pts,radios,n,fc,m=M_,sub=1,plano=1.0,rugoso=0,semilla=0):
    """Tubo de seccion eliptica por un camino. radios: (ancho/2, alto/2) por punto. fc(p,arriba,t)->rgb."""
    if sub>1:
        P=curva(pts,sub)
        R=curva([(a,b,0) for a,b in radios],sub); radios=[(max(0,r.x),max(0,r.y)) for r in R]
    else: P=[Vector(p) for p in pts]
    V=[];C=[];N=len(P); ref=None
    for i,p in enumerate(P):
        t=(P[min(i+1,N-1)]-P[max(i-1,0)]).normalized()
        if ref is None: ref=V3(0,0,1) if abs(t.z)<.7 else V3(0,1,0)   # marco que se arrastra: sin giros bruscos
        up=(ref-t*ref.dot(t)).normalized(); ref=up; lado=up.cross(t)
        a,b=radios[i]
        for k in range(n):
            an=2*PI*k/n+PI/2; c,sn=math.cos(an),math.sin(an)
            sn_=sn if sn>0 else sn*plano
            q=p+lado*(c*a)+up*(sn_*b)
            if rugoso: q+=(lado*c+up*sn)*(rui(q,28,semilla)*rugoso)
            V.append(q); C.append(lin(fc(q,sn,i/(N-1))))
    F=[]
    for i in range(N-1):
        for k in range(n): F.append((i*n+k,i*n+(k+1)%n,(i+1)*n+(k+1)%n,(i+1)*n+k))
    # caras hacia fuera
    a,b,c,d=F[0]; nor=(V[b]-V[a]).cross(V[d]-V[a]); inv=nor.dot(V[a]-P[0])<0
    if inv: F=[f[::-1] for f in F]
    base=list(range(n)); fin=[(N-1)*n+k for k in range(n)]
    F.append(tuple(base[::-1] if not inv else base)); F.append(tuple(fin if not inv else fin[::-1]))
    s.malla(V,F,m,cols=C)

def lamina(s,borde_a,borde_b,nv,grosor,fc,m=M_,M=None,onda=0):
    """Superficie cerrada entre dos bordes (listas de puntos con igual numero): aletas, alas, orejas.
       grosor(u,v)->espesor. fc(u,v,cara)->rgb. u: a lo largo, v: de a hacia b."""
    A=[Vector(p) for p in borde_a]; B=[Vector(p) for p in borde_b]; nu=len(A)-1
    def rejilla(sg):
        V=[];C=[]
        for i in range(nu+1):
            for j in range(nv+1):
                u,v=i/nu,j/nv; p=A[i].lerp(B[i],v)
                t=A[min(i+1,nu)].lerp(B[min(i+1,nu)],v)-A[max(i-1,0)].lerp(B[max(i-1,0)],v); c=B[i]-A[i]
                if c.length<1e-4: c=B[max(0,i-1)]-A[max(0,i-1)]
                nn=t.cross(c); nn=nn.normalized() if nn.length>1e-9 else V3(0,0,1)
                if nn.z<0 or (abs(nn.z)<1e-3 and nn.x<0): nn=-nn
                V.append(p+nn*sg*grosor(u,v)*.5); C.append(lin(fc(u,v,sg)))
        return V,C
    W=nv+1
    for sg in(1,-1):
        V,C=rejilla(sg)
        F=[(i*W+j,(i+1)*W+j,(i+1)*W+j+1,i*W+j+1) for i in range(nu) for j in range(nv)]
        k=next((f for f in F if (V[f[1]]-V[f[0]]).cross(V[f[3]]-V[f[0]]).length>1e-8),F[0])
        nn=(V[k[1]]-V[k[0]]).cross(V[k[3]]-V[k[0]])
        if nn.z<0 or (abs(nn.z)<1e-3*nn.length and nn.x<0): F=[f[::-1] for f in F]
        if sg<0: F=[f[::-1] for f in F]
        s.malla(V,F,m,cols=C,M=M)
def esfera(s,c,r,col,m=B_,n=8,k=5,esc=(1,1,1)):
    V=[];F=[]
    for i in range(k+1):
        th=PI*i/k
        for j in range(n):
            a=2*PI*j/n; V.append(V3(c[0]+r*esc[0]*math.sin(th)*math.cos(a),c[1]+r*esc[1]*math.sin(th)*math.sin(a),c[2]-r*esc[2]*math.cos(th)))
    for i in range(k):
        for j in range(n): F.append((i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j))
    s.malla(V,F,m,cols=[lin(col)]*len(V))
def ojo(s,p,r,sg,iris=(.02,.02,.02),aro=None):
    if aro: esfera(s,p,r,aro,B_,8,5)
    esfera(s,(p[0]+sg*r*(.45 if aro else 0),p[1]-r*.1,p[2]),r*(.7 if aro else 1),iris,B_,8,5)
def plano_(c): return lambda *a:c

class Bicho:
    def __init__(s,nombre): s.n=nombre; s.m=Malla(nombre); s.h=[]
    def hijo(s,nombre,pivote):
        x=Malla(nombre); s.h.append((x,Vector(pivote))); return x
BICHOS={}
def bicho(f): BICHOS[f.__name__]=f; return f

@bicho
def iguana():
    b=Bicho('iguana'); s=b.m
    base=(.36,.35,.30); osc=(.10,.10,.09); claro=(.55,.52,.42); naranja=(.55,.40,.24)
    def fc(p,up,t):
        c=mz(base,claro,ss(.1,-.7,up)); c=mz(c,osc,ss(.0,.35,rui(p,11,3))*.75); c=mz(c,naranja,ss(.25,.6,rui(p,6,9))*.5)
        return mz(c,(.2,.2,.18),abs(rui(p,70))*.7)
    def cola_c(p,up,t):
        banda=ss(.1,.5,math.sin(p.y*42)); return mz(fc(p,up,t),osc,banda*.85)
    cuerpo(s,[(0,-.20,.115),(0,-.12,.11),(0,0,.105),(0,.13,.095),(0,.22,.08)],[(.045,.04),(.075,.062),(.092,.07),(.072,.055),(.04,.038)],12,fc,sub=3,plano=.75,rugoso=.004)
    cuerpo(s,[(0,.21,.08),(0,.36,.052),(.04,.52,.028),(.14,.66,.017),(.28,.73,.012),(.42,.73,.008)],[(.042,.038),(.028,.028),(.019,.019),(.013,.012),(.008,.008),(.001,.001)],9,cola_c,sub=5,rugoso=.002)
    cuerpo(s,[(0,-.19,.115),(0,-.245,.145),(0,-.29,.163),(0,-.335,.162),(0,-.385,.145),(0,-.405,.138)],[(.05,.045),(.045,.047),(.05,.043),(.04,.033),(.022,.019),(.008,.008)],12,fc,sub=2,rugoso=.002)
    # boca, papada, ojos, timpano
    for sg in(-1,1):
        s.tubo([(sg*.008,-.405,.136),(sg*.028,-.375,.133),(sg*.045,-.33,.138),(sg*.047,-.30,.142)],.0022,'color_mate',4,False,col=lin(osc))
        ojo(s,(sg*.043,-.318,.175),.011,sg,aro=(.62,.45,.12))
        esfera(s,(sg*.046,-.265,.150),.014,(.45,.43,.36),M_,8,4,esc=(.3,1,1))
    lamina(s,[(0,-.37,.128),(0,-.31,.12),(0,-.25,.11),(0,-.19,.085)],[(0,-.35,.118),(0,-.29,.075),(0,-.23,.062),(0,-.17,.07)],3,lambda u,v:.006*(1-v)+.001,lambda u,v,c:mz(claro,naranja,v))
    # cresta de puas
    for i in range(30):
        y=-.29+i*.0188
        z=.205 if y<-.27 else .19 if y<-.21 else .112+.066*max(0,1-((y-.0)/.21)**2)+(.01 if y<-.15 else 0)
        h=.028*(1-ss(.0,.28,y))+.007
        s.tubo([(0,y,z-.008),(0,y+h*.45,z+h)],[.0055,.0006],'color_mate',4,False,col=lin(mz(base,osc,.4)))
    # patas
    for sg in(-1,1):
        for y0,codo,pie,r in((-.10,(.14,-.075,.085),(.165,-.14,.012),.022),(.15,(.155,.10,.09),(.18,.17,.012),.028)):
            cuerpo(s,[(sg*.055,y0,.095),(sg*codo[0],codo[1],codo[2]),(sg*(pie[0]-.005),pie[1]+.012,.028),(sg*pie[0],pie[1],pie[2])],[(r*1.15,r*1.15),(r*.75,r*.75),(r*.48,r*.48),(r*.5,r*.4)],7,fc,sub=2,rugoso=.0015)
            for k,(an,L) in enumerate(((-55,.04),(-22,.058),(8,.064),(38,.052),(80,.035))):
                a=math.radians(an); d=V3(sg*math.sin(a),-math.cos(a),0); p=V3(sg*pie[0],pie[1],.012)
                s.tubo([p,p+d*L*.6+V3(0,0,-.002),p+d*L+V3(0,0,-.009)],[.008,.005,.0008],'color_mate',4,False,col=lin(mz(base,osc,.55)))
    return b

@bicho
def coati():
    b=Bicho('coati'); s=b.m
    pardo=(.40,.24,.13); osc=(.12,.08,.06); crema=(.78,.68,.52)
    def fc(p,up,t):
        c=mz(pardo,crema,ss(-.3,-.85,up)*.7); c=mz(c,osc,ss(.55,1,up)*.45)
        return mz(c,(.25,.15,.08),max(0,rui(p,45))*1.2)
    cuerpo(s,[(0,-.20,.245),(0,-.10,.235),(0,.04,.235),(0,.18,.24),(0,.25,.22)],[(.065,.075),(.092,.098),(.095,.092),(.088,.092),(.045,.05)],12,fc,sub=3,rugoso=.006)
    cuerpo(s,[(0,-.18,.25),(0,-.245,.30),(0,-.29,.325)],[(.063,.068),(.052,.055),(.055,.052)],12,fc,sub=2,rugoso=.003)
    def cabeza(p,up,t):
        c=mz(pardo,osc,ss(.2,.8,up)); c=mz(c,crema,ss(.05,-.6,up))
        c=mz(c,crema,ss(-.385,-.42,p.y)*.8)
        if p.y<-.30 and p.z>.318 and .016<abs(p.x)<.042: c=mz(c,osc,.8)
        return c
    cuerpo(s,[(0,-.265,.32),(0,-.31,.335),(0,-.35,.322),(0,-.40,.300),(0,-.445,.296),(0,-.47,.300)],[(.04,.04),(.062,.055),(.048,.042),(.026,.025),(.017,.017),(.013,.013)],13,cabeza,sub=3)
    esfera(s,(0,-.475,.302),.016,(.05,.04,.04),B_,10,6,esc=(1,.8,.85))
    for sg in(-1,1):
        ojo(s,(sg*.04,-.352,.342),.0095,sg)
        esfera(s,(sg*.037,-.349,.357),.011,crema,M_,6,4,esc=(1,1,.45)); esfera(s,(sg*.04,-.356,.325),.011,crema,M_,6,4,esc=(.7,1,.4))
        lamina(s,[(sg*.03,-.285,.372),(sg*.045,-.285,.396),(sg*.062,-.283,.392),(sg*.064,-.28,.365)],[(sg*.035,-.262,.365),(sg*.046,-.264,.378),(sg*.058,-.264,.376),(sg*.06,-.262,.36)],2,lambda u,v:.008,lambda u,v,c:mz(osc,crema,(1-v)*(1 if .2<u<.8 else 0)*.6))
        for y0,rod,pie,r in((-.13,(.07,-.15,.11),(.072,-.175,.022),.036),(.17,(.078,.125,.12),(.074,.185,.022),.048)):
            def pata(p,up,t): return mz(mz(pardo,osc,ss(.2,.7,t)),(.06,.04,.03),ss(.8,1,t))
            cuerpo(s,[(sg*.055,y0,.22),(sg*rod[0],rod[1],rod[2]),(sg*(pie[0]),pie[1]+.012,.05),(sg*pie[0],pie[1],pie[2])],[(r,r*1.3),(r*.6,r*.65),(r*.42,r*.42),(r*.5,r*.45)],7,pata,sub=2,rugoso=.002)
            cuerpo(s,[(sg*pie[0],pie[1]+.01,.02),(sg*pie[0],pie[1]-.03,.016),(sg*pie[0],pie[1]-.052,.01)],[(.024,.02),(.022,.015),(.006,.005)],8,plano_(osc))
    def cola(p,up,t):
        anillo=ss(-.15,.15,math.sin(t*PI*15)); return mz(mz(pardo,crema,.3),osc,anillo if t>.12 else 0)
    cuerpo(s,[(0,.22,.27),(0,.33,.34),(0,.39,.45),(0,.40,.57),(0,.37,.66),(0,.31,.71)],[(.042,.042),(.04,.04),(.037,.037),(.032,.032),(.026,.026),(.012,.012)],9,cola,sub=5,rugoso=.005)
    return b

def alas(b,nombre,hombro,envergadura,cuerda,cubre,primarias,puntas=True,nu=12):
    for sg,suf in((1,'i'),(-1,'d')):
        a=b.hijo(nombre+'_ala_'+suf,(sg*hombro[0],hombro[1],hombro[2]))
        L=envergadura
        le=[];te=[]
        for i in range(nu+1):
            u=i/nu; x=sg*u*L
            zz=L*(.10*math.sin(u*PI*.75)-.05*u*u)
            yl=-cuerda*(.42+.22*math.sin(u*PI*.8)-.75*ss(.55,1,u)*u)
            yt=cuerda*(.62-.12*u)-cuerda*(.30*ss(.6,1,u))
            if u>.97: yt=yl+cuerda*.05
            yt+=(cuerda*.035 if i%2 else 0)*(1 if u<.95 else 0)
            le.append((x,yl,zz)); te.append((x,max(yt,yl+.012),zz-.012*(1-u)))
        def fc(u,v,cara):
            c=cubre if cara>0 else mz(cubre,(.75,.73,.70),.25)
            c=mz(c,primarias,max(ss(.66,.78,u),ss(.62,.8,v)*.75))
            if int(u*nu*1.0)%2 and v>.55: c=mz(c,(0,0,0),.12)
            return c
        lamina(a,le,te,4,lambda u,v,L=L:max(.003,L*.045*(1-u*.85)*math.sin(PI*min(.98,.12+v*.88)))+.0015,fc)
        cuerpo(a,[le[0],le[int(nu*.3)],le[int(nu*.6)],le[int(nu*.85)]],[(L*.032,L*.026),(L*.028,L*.02),(L*.018,L*.013),(L*.008,L*.006)],7,plano_(cubre),sub=2)

@bicho
def pelicano():
    b=Bicho('pelicano'); s=b.m
    pardo=(.34,.29,.25); gris=(.56,.53,.49); blanco=(.90,.87,.78); amar=(.86,.72,.36); pico=(.55,.45,.32); castano=(.30,.14,.08)
    def fc(p,up,t):
        c=mz(pardo,gris,ss(.0,.6,up)); return mz(c,(.2,.17,.15),max(0,rui(p,22))*1.1)
    cuerpo(s,[(0,-.24,.0),(0,-.12,-.015),(0,.04,-.01),(0,.22,.0),(0,.36,.015)],[(.07,.085),(.13,.13),(.14,.125),(.08,.075),(.02,.02)],13,fc,sub=3,rugoso=.005)
    def cuello(p,up,t):
        c=mz(castano,blanco,ss(.55,.75,t)); return mz(c,pardo,ss(.2,0,t))
    cuerpo(s,[(0,-.17,.01),(0,-.24,.065),(0,-.27,.14),(0,-.29,.198),(0,-.34,.218)],[(.075,.08),(.05,.054),(.038,.042),(.044,.047),(.043,.045)],10,cuello,sub=4,rugoso=.002)
    cuerpo(s,[(0,-.32,.22),(0,-.36,.222),(0,-.40,.208)],[(.042,.045),(.04,.04),(.024,.024)],12,lambda p,up,t:mz(blanco,amar,ss(.1,.9,up)),sub=3)
    cuerpo(s,[(0,-.385,.212),(0,-.50,.175),(0,-.63,.125),(0,-.715,.092),(0,-.73,.07)],[(.021,.016),(.016,.012),(.012,.01),(.011,.009),(.003,.003)],10,lambda p,up,t:mz(mz(pico,(.75,.65,.45),up),(.75,.35,.12),ss(.85,1,t)),B_,sub=4)
    cuerpo(s,[(0,-.37,.182),(0,-.45,.135),(0,-.55,.11),(0,-.65,.092),(0,-.71,.083)],[(.022,.025),(.02,.045),(.015,.032),(.009,.014),(.003,.003)],10,plano_((.36,.31,.26)),sub=4)
    for sg in(-1,1):
        ojo(s,(sg*.037,-.362,.232),.0085,sg,aro=(.80,.70,.45))
        cuerpo(s,[(sg*.04,.20,-.075),(sg*.042,.33,-.055),(sg*.045,.40,-.045)],[(.016,.016),(.012,.012),(.028,.006)],7,plano_((.22,.2,.19)))
    lamina(s,[(-.05,.30,.02),(-.085,.40,.015),(-.095,.47,.01),(-.06,.50,.01)],[(.05,.30,.02),(.085,.40,.015),(.095,.47,.01),(.06,.50,.01)],4,lambda u,v:.016*(1-u)+.003,lambda u,v,c:mz(pardo,(.2,.17,.15),u+(.3 if int(v*8)%2 else 0)))
    alas(b,'pelicano',(.11,-.05,.045),.98,.30,(.42,.38,.34),(.11,.095,.085))
    return b

@bicho
def gaviota():
    b=Bicho('gaviota'); s=b.m
    blanco=(.92,.92,.90); gris=(.42,.45,.48); negro=(.06,.06,.07); amar=(.90,.68,.12)
    cuerpo(s,[(0,-.12,.005),(0,-.05,-.005),(0,.05,0),(0,.14,.005),(0,.20,.01)],[(.035,.04),(.062,.065),(.058,.056),(.028,.028),(.012,.01)],14,lambda p,up,t:mz(blanco,gris,ss(.45,.75,up)*ss(.1,.25,t)),sub=3,rugoso=.002)
    cuerpo(s,[(0,-.10,.015),(0,-.15,.038),(0,-.19,.048),(0,-.225,.04)],[(.038,.04),(.033,.034),(.031,.031),(.014,.015)],12,plano_(blanco),sub=3)
    cuerpo(s,[(0,-.215,.041),(0,-.255,.035),(0,-.285,.028),(0,-.295,.018)],[(.012,.011),(.008,.008),(.006,.006),(.001,.001)],8,lambda p,up,t:mz(amar,(.75,.12,.05),ss(.55,.8,t)*ss(.2,-.4,up)),B_,sub=3)
    for sg in(-1,1):
        ojo(s,(sg*.028,-.19,.056),.0062,sg,aro=(.75,.55,.15))
        s.tubo([(sg*.02,.07,-.05),(sg*.022,.14,-.038),(sg*.024,.19,-.03)],[.006,.005,.004],'color_brillo',6,col=lin(amar))
    lamina(s,[(-.022,.17,.012),(-.05,.24,.012),(-.075,.29,.01),(-.05,.30,.01)],[(.022,.17,.012),(.05,.24,.012),(.075,.29,.01),(.05,.30,.01)],4,lambda u,v:.008*(1-u)+.002,lambda u,v,c:blanco)
    alas(b,'gaviota',(.05,-.03,.025),.60,.14,gris,negro)
    return b

# ---------------------------------------------------------------- peces
def pez(nombre,L,alto,ancho,color,aleta,cola_hendida=.55,frente=0.0,nu=22,n=16,pico=None):
    """color(u,h)->rgb con u de morro (0) a cola (1) y h de vientre (-1) a lomo (1)."""
    b=Bicho(nombre); s=b.m; y0=-L/2; Lc=L*.82
    us=[0,.02,.055,.10,.16,.23,.32,.42,.53,.64,.74,.83,.90,.95,1.0]
    def perfil(u):
        u=max(0,min(1,u))
        h=(max(0,math.sin(PI*min(.999,u**(.80-frente*.25)*.93+.012)))**(.85))
        h=max(h,.17 if u>.8 else .08)
        if u>.6: h*=1-.35*ss(.6,.95,u)
        return max(.02,h)
    pts=[(0,y0+u*Lc,0) for u in us]; rad=[(ancho/2*perfil(u)*(1-.5*ss(.7,1,u)),alto/2*perfil(u)) for u in us]
    rad[0]=(ancho*.03,alto*.025*(1+frente*3)); rad[1]=(ancho*.14,alto*.095*(1+frente*2))
    cuerpo(s,pts,rad,n,lambda p,up,t:color((p.y-y0)/Lc,max(-1,min(1,p.z/(alto/2*perfil((p.y-y0)/Lc)+1e-5)))),B_)
    def aleta_(a,bb,col,g=.004,nv=3): lamina(s,a,bb,nv,lambda u,v:g*(1-v*.8),lambda u,v,c:mz(col,(0,0,0),.22 if int(u*14+v*3)%2 else 0) if v>.15 else mz(col,color(.6,0),.5),B_)
    # cola
    yc=y0+Lc*.955; yf=y0+L; hb=alto*.10
    zs=[-1,-.75,-.4,0,.4,.75,1]
    aleta_([(0,yc,z*hb) for z in zs],[(0,yf-L*.10*cola_hendida*2*(1-abs(z)**1.4),z*alto*.40) for z in zs],aleta)
    # dorsal, anal
    def lomo(u,sg): return sg*alto/2*perfil(u)*.93
    for sg,u0,u1,h in((1,.24,.82,.22),(-1,.56,.82,.15)):
        U=[u0+(u1-u0)*i/7 for i in range(8)]
        aleta_([(0,y0+u*Lc,lomo(u,sg)) for u in U],[(0,y0+(u+.09)*Lc,lomo(u,sg)+sg*alto*h*math.sin(PI*(i+.7)/8.6)) for i,u in enumerate(U)],aleta)
    for sg in(-1,1):
        x=sg*ancho/2*perfil(.33)*.92
        aleta_([(x,y0+.29*Lc,-alto*.04),(x,y0+.31*Lc,-alto*.10),(x,y0+.33*Lc,-alto*.16)],[(x+sg*ancho*.45,y0+.47*Lc,0),(x+sg*ancho*.5,y0+.47*Lc,-alto*.14),(x+sg*ancho*.3,y0+.43*Lc,-alto*.22)],mz(aleta,color(.3,0),.3),.002)
        u=.115; xo=sg*ancho/2*perfil(u)*.86
        ojo(s,(xo,y0+u*Lc,alto*.09*perfil(u)*1.6),L*.028,sg,aro=(.90,.80,.35))
        s.tubo([(sg*ancho/2*perfil(.25)*math.cos(a)*1.015,y0+Lc*(.205+.085*math.cos(a)),alto/2*perfil(.25)*math.sin(a)) for a in[-1.0+i*.33 for i in range(7)]],L*.0025,'color_brillo',4,False,col=lin(mz(color(.3,0),(0,0,0),.25)))
        s.tubo([(sg*ancho*.04,y0+.004*Lc,-alto*.02),(sg*ancho/2*perfil(.09)*.99,y0+.09*Lc,-alto*.09)],L*.0045,'color_brillo',4,False,col=lin((.12,.08,.08)))
    return b
@bicho
def pez_a():    # sargento: plata con cinco barras negras y lomo amarillo
    def c(u,h):
        k=mz((.78,.82,.80),(.93,.80,.15),ss(.25,.7,h)); k=mz(k,(.92,.93,.90),ss(-.2,-.8,h))
        for uu in(.26,.40,.54,.67,.80): k=mz(k,(.05,.06,.08),ss(.047,.025,abs(u-uu))*ss(-.9,-.55,h))
        return k
    return pez('pez_a',.26,.125,.05,c,(.45,.48,.46),.6)
@bicho
def pez_b():    # cirujano azul
    def c(u,h):
        k=mz((.08,.22,.66),(.10,.42,.82),ss(-.2,.7,h))
        k=mz(k,(.02,.03,.12),ss(.16,.08,abs(h-.25-.25*math.sin(u*7)))*ss(.2,.3,u)*ss(.82,.7,u))
        return mz(k,(.95,.80,.08),ss(.84,.9,u))
    return pez('pez_b',.30,.165,.055,c,(.14,.24,.62),.45,.6)
@bicho
def pez_c():    # angel amarillo y azul
    def c(u,h):
        k=mz((.96,.78,.10),(.10,.55,.62),ss(.0,.8,h)*ss(.2,.4,u))
        k=mz(k,(.14,.20,.55),ss(.55,.75,abs(math.sin(u*26+h*3)))*ss(.3,.5,u)*ss(.9,.8,u)*.55)
        k=mz(k,(.12,.30,.80),ss(.05,.02,abs(u-.22))); return mz(k,(.98,.86,.20),ss(.88,.95,u))
    return pez('pez_c',.34,.21,.055,c,(.95,.72,.08),.25,.5)
@bicho
def pez_loro():
    def c(u,h):
        k=mz((.08,.58,.55),(.20,.45,.72),ss(.2,.9,h)); k=mz(k,(.88,.45,.55),ss(-.1,-.7,h)*.85)
        esc=math.sin(u*75)*math.sin(h*11+u*30)
        k=mz(k,(.85,.40,.55),ss(.25,.8,esc)*.6)
        k=mz(k,(.55,.90,.60),ss(.08,.03,abs(h-.1-(u-.1)*.8))*ss(.3,.18,u))
        return mz(k,(.92,.88,.70),ss(.055,.03,u))
    return pez('pez_loro',.50,.19,.095,c,(.12,.48,.68),.35,1.0)

@bicho
def raya():
    b=Bicho('raya'); s=b.m
    lomo=(.20,.19,.17); vientre=(.88,.86,.80)
    def fc(u,v,cara,x=None):
        if cara<0: return vientre
        k=lomo; return k
    # disco: del morro a la cola, con las alas hasta la punta
    nu=24
    ys=[-.34+.66*i/nu for i in range(nu+1)]
    ancho=curva([(.0,0,0),(.12,0,0),(.29,0,0),(.46,0,0),(.33,0,0),(.17,0,0),(.06,0,0),(.03,0,0)],1)
    def w(u):
        T=[(0,0),(.08,.13),(.22,.28),(.40,.45),(.50,.48),(.62,.38),(.76,.22),(.90,.09),(1,.03)]
        for (a,x),(c,d) in zip(T,T[1:]):
            if a<=u<=c: return x+(d-x)*(u-a)/(c-a)
        return .03
    for sg in(-1,1):
        a=[(0,y,0) for y in ys]; bb=[(sg*max(.004,w(i/nu)),ys[i]+.05*ss(.02,.45,w(i/nu)),.035*(w(i/nu)/.48)**2) for i in range(nu+1)]
        def grosor(u,v): return .10*math.sin(PI*min(.97,.04+u*.93))**.8*math.exp(-(v*2.6)**2)+.012*(1-v)+.002
        def col(u,v,cara):
            if cara<0: return mz(vientre,lomo,ss(.85,.97,v))
            p=(sg*v*w(u),-.34+.66*u,0)
            k=mz(lomo,(.34,.31,.26),ss(.2,.6,rui(p,9,2))*.8); k=mz(k,(.70,.68,.58),ss(.35,.55,rui(p,28,7))*.7)
            return mz(k,(.08,.08,.08),ss(.8,1,v)*.5)
        lamina(s,a,bb,8,grosor,col,B_)
    for sg in(-1,1):
        esfera(s,(sg*.05,-.21,.045),.022,lomo,B_,10,6,esc=(1,1.3,.9)); ojo(s,(sg*.066,-.215,.052),.010,sg,aro=(.55,.50,.25))
        esfera(s,(sg*.045,-.17,.050),.011,(.03,.03,.03),B_,7,4,esc=(.8,1.4,.3))
    cuerpo(s,[(0,.29,.008),(0,.45,.012),(0,.65,.01),(0,.85,.006),(0,1.0,.004)],[(.028,.022),(.017,.015),(.010,.010),(.006,.006),(.001,.001)],9,plano_(lomo),B_,sub=3)
    s.tubo([(0,.44,.018),(0,.57,.022)],[.006,.0007],'color_brillo',5,False,col=lin((.55,.52,.45)))
    return b

@bicho
def tortuga():
    b=Bicho('tortuga'); s=b.m
    pardo=(.30,.22,.11); claro=(.62,.48,.22); osc=(.13,.10,.06); piel_=(.30,.33,.25); crema=(.82,.74,.50)
    n=32
    def forma(a):
        c,sn=math.cos(a),math.sin(a)
        return c*.32*(1-.28*ss(0,1,sn)),sn*.40
    # caparazon en rejilla, con las juntas de los escudos en filas y columnas propias
    g=.022
    us=[-1,-.90,-.80-g,-.80,-.60,-.37-g,-.37,-.19,0,.19,.37,.37+g,.60,.80,.80+g,.90,1]
    cv=[-.56,-.19,.19,.56]; cc=[-.40,.0,.40]          # cortes de escudos centrales y costales (a lo largo, -1..1)
    vs=sorted(set([-.99,-.96,-.90,-.80,-.68,-.28,.29,.68,.80,.90,.96,.99]+[c+d for c in cv+cc for d in(-g*.6,g*.6)]))
    def pto(u,v):
        e=math.sqrt(max(0,1-v*v)); hw=.32*e*(1-.28*ss(0,1,v)); r=min(1,math.hypot(u*e,v))
        return V3(u*hw,v*.40,.015+.155*max(0,1-r**2.4)**.6+.004*math.cos(u*PI*.5)*(abs(u)<.3))
    W=len(us); V=[pto(u,v) for v in vs for u in us]; F=[]; C=[]
    for j in range(len(vs)-1):
        for i in range(W-1):
            F.append((j*W+i,j*W+i+1,(j+1)*W+i+1,(j+1)*W+i))
            um=(us[i]+us[i+1])/2; vm=(vs[j]+vs[j+1])/2; au=abs(um)
            junta=abs(us[i+1]-us[i]-g)<1e-3
            if au<.37: junta|=any(abs(vm-c)<g*.6 for c in cv); cen=(0,(cv+[0])and[-.76,-.37,0,.37,.76][sum(vm>c for c in cv)])
            elif au<.80: junta|=any(abs(vm-c)<g*.6 for c in cc); cen=(.58*(1 if um>0 else -1),[-.62,-.2,.2,.62][sum(vm>c for c in cc)])
            else: cen=(um,math.floor(vm*6)/6+.08); junta|=int((vm+1)*6)!=int((vs[min(j+2,len(vs)-1)]+vs[j+1])/2*6+6) and False
            cols=[]
            for k in F[-1]:
                q=V[k]; dx,dy=q.x/.32-cen[0]*.8,q.y/.40-cen[1]; d=math.hypot(dx,dy)
                col=mz(pardo,claro,ss(.0,.6,math.sin(math.atan2(dy,dx)*7+cen[1]*9)+rui(q,18))*ss(.03,.2,d))
                col=mz(col,osc,ss(.22,.02,d)*.5)
                if au>=.80: col=mz(mz(pardo,claro,.3),osc,.55 if int((vm+1)*7)%2 else .05)
                cols.append(lin(osc if junta else col))
            C.append(cols)
    base=len(s.v); s.v+=[tuple(q) for q in V]
    for f,cols in zip(F,C):
        s.f.append(tuple(base+k for k in f)); s.m.append(s._mi(B_)); s.uv.append(None); s.suave.append(True); s.col.append(cols)
    s.usa_col=True
    # plastron
    V=[];C=[];F=[]
    R2=[(1.0,.015),(.9,-.035),(.65,-.06),(.3,-.068),(.05,-.07)]
    for r,z in R2:
        for k in range(n):
            x,y=forma(2*PI*k/n); V.append((x*r,y*r,z)); C.append(lin(mz(crema,osc,ss(.6,1,abs(math.sin(k*PI/3)))*.2 if r>.5 else 0)))
    for i in range(len(R2)-1):
        for k in range(n): F.append((i*n+k,i*n+(k+1)%n,(i+1)*n+(k+1)%n,(i+1)*n+k))
    a,bb,c,_=[Vector(V[i]) for i in F[n]]
    if (bb-a).cross(c-a).z>0: F=[f[::-1] for f in F]
    F.append(tuple((len(R2)-1)*n+k for k in range(n))[::-1])
    s.malla(V,F,M_,cols=C)
    def escamas(p,up,t):
        k=mz(crema,osc,ss(.0,.7,up)); return mz(k,piel_,ss(.1,.5,rui(p,45))*.8)
    cuerpo(s,[(0,-.33,0),(0,-.43,.02),(0,-.49,.03),(0,-.555,.025),(0,-.585,.012)],[(.075,.06),(.058,.052),(.068,.06),(.045,.04),(.015,.012)],14,escamas,B_,sub=3)
    for sg in(-1,1): ojo(s,(sg*.058,-.52,.047),.015,sg,aro=(.45,.38,.2))
    s.tubo([(-.038,-.548,.008),(0,-.58,.004),(.038,-.548,.008)],.004,'color_mate',5,False,col=lin(osc))
    cuerpo(s,[(0,.37,.0),(0,.43,-.005),(0,.48,-.01)],[(.03,.022),(.016,.013),(.002,.002)],8,escamas,B_)
    def aleta(nombre,piv,puntos_a,puntos_b,sg):
        a=b.hijo(nombre,(sg*piv[0],piv[1],piv[2]))
        A=curva([(sg*x,y,z) for x,y,z in puntos_a],3); B=curva([(sg*x,y,z) for x,y,z in puntos_b],3)
        def col(u,v,cara):
            if cara<0: return mz(crema,piel_,ss(.6,1,u))
            k=mz(osc,piel_,ss(.2,.6,rui((u*.5,v*.15,0),38))); return mz(k,crema,ss(.82,1,v)*.8+ss(.45,.7,rui((u*.4,v*.12,1),55))*.35)
        lamina(a,A,B,4,lambda u,v:.045*(1-u*.8)*math.sin(PI*min(.97,.1+v*.86))+.003,col,B_)
    for sg,suf in((1,'i'),(-1,'d')):
        aleta('tortuga_aleta_d'+suf,(.19,-.25,-.015),[(0,-.04,0),(.13,-.10,.01),(.28,-.08,.01),(.42,.03,0),(.50,.16,-.01)],[(0,.07,0),(.11,.06,0),(.23,.07,0),(.36,.12,-.005),(.50,.17,-.01)],sg)
        aleta('tortuga_aleta_t'+suf,(.17,.29,-.025),[(0,-.045,0),(.08,-.01,0),(.16,.07,0),(.18,.17,-.005)],[(0,.05,0),(.01,.10,0),(.06,.18,0),(.15,.19,-.005)],sg)
    return b

@bicho
def mariposa():
    b=Bicho('mariposa'); s=b.m
    negro=(.05,.04,.035)
    cuerpo(s,[(0,-.016,0),(0,-.006,.001),(0,.006,0),(0,.022,-.002),(0,.036,-.004)],[(.0035,.0035),(.006,.0065),(.0045,.0045),(.0048,.0048),(.001,.001)],8,plano_(negro),sub=2)
    esfera(s,(0,-.021,.001),.0055,negro,M_,8,5)
    for sg in(-1,1):
        s.tubo([(sg*.002,-.023,.004),(sg*.012,-.04,.016),(sg*.022,-.052,.022)],.0007,'color_mate',4,False,col=lin(negro))
        esfera(s,(sg*.022,-.052,.022),.0018,negro,M_,5,3)
    for sg,suf in((1,'i'),(-1,'d')):
        a=b.hijo('mariposa_ala_'+suf,(sg*.004,-.004,.003))
        def col(u,v,cara):
            k=mz((.95,.48,.05),(.98,.74,.10),ss(.6,0,v))
            k=mz(k,negro,ss(.74,.86,u))
            if .8<u<.9 and round(v*14)%4==1: k=mz(k,(.95,.93,.85),.8)
            return k if cara>0 else mz(k,(.80,.66,.42),.35)
        for r0,r1,a0,a1 in((.062,.062,-68,-6),(.048,.048,-4,62)):
            vs=[i/14 for i in range(15)]; raiz=[]; ext=[]
            for v in vs:
                an=math.radians(a0+(a1-a0)*v); R=r0*(.62+.38*math.sin(PI*(.15+.7*v)))*(1+.025*math.sin(v*PI*7))
                if a0<0: R*=1.15-.4*v
                raiz.append((0,-.008+(.016*v if a0<0 else .010+.010*v),0)); ext.append((sg*math.cos(an)*R,math.sin(an)*R,.0))
            A=[tuple(Vector(raiz[i]).lerp(Vector(ext[i]),u)) for i in range(15) for u in[0]]
            lamina(a,raiz,ext,7,lambda u,v:.0014,lambda u,v,c,f=col:f(v,u,c),B_)
            for i in(2,5,8,11):
                p0=Vector(raiz[i]); p1=p0.lerp(Vector(ext[i]),.82)
                a.tubo([p0+V3(0,0,.0011),p0.lerp(p1,.55)+V3(0,0,.0011),p1+V3(0,0,.0009)],[.0008,.0005,.0002],'color_mate',3,False,col=lin(negro))
    return b

# ---------------------------------------------------------------- montaje y fotos
def objeto(s):
    o=s.objeto(); normales(o); return o
def construye():
    objs=[]; grupos={}
    for n,f in BICHOS.items():
        b=f(); c=objeto(b.m); G=[c]
        for m,piv in b.h:
            o=objeto(m); o.parent=c; o.location=piv; G.append(o)
        objs+=G; grupos[n]=G
        print('TRIS %-10s %5d'%(n,sum(tris(o) for o in G)))
    return objs,grupos

def main():
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    solo=next((a[7:].split(',') for a in args if a.startswith('--solo=')),None)
    limpia(); objs,grupos=construye()
    exporta(objs,os.path.join(comun.RAIZ,'web','glb','animales.glb'))
    if '--fotos' not in args: return
    import vehiculos as V
    tmp=os.path.join(CAPT,'animales'); os.makedirs(tmp,exist_ok=True); S=bpy.context.scene
    bpy.context.view_layer.update()
    for n,G in grupos.items():
        if solo and n not in solo: continue
        pts=[o.matrix_world@v.co for o in G for v in o.data.vertices]
        lo=Vector(min(p[i] for p in pts) for i in range(3)); hi=Vector(max(p[i] for p in pts) for i in range(3)); c=(lo+hi)/2
        R=(hi-lo).length/2; suelo_z=0 if n in('iguana','coati') else lo.z-R*.6
        su=Malla('_suelo'); su.cara([(-30,-30,suelo_z-.001),(30,-30,suelo_z-.001),(30,30,suelo_z-.001),(-30,30,suelo_z-.001)],'arena_fondo'); suelo=su.objeto()
        for o in S.objects: o.hide_render=True
        suelo.hide_render=False
        for o in G: o.hide_render=False
        nuevos,raices=V.maniqui()
        for o in raices: o.location=(-max(.45,(hi.x-lo.x)/2+.35),hi.y+.35,suelo_z)
        rutas=[]
        for i,d in enumerate((Vector((.8,-1,.55)),Vector((1,0,.18)),Vector((.15,-.35,1)))):
            d=d.normalized(); der=d.cross(Vector((0,0,1))).normalized(); arr=der.cross(d)
            if arr.z<0: arr=-arr
            fx,fy=36/70/2,36/70/2*560/800
            dist=max(max(abs((p-c).dot(der))/fx+(p-c).dot(d),abs((p-c).dot(arr))/fy+(p-c).dot(d)) for p in pts)*1.12
            ruta=os.path.join(tmp,'%s_%d.png'%(n,i)); foto(ruta,c+d*dist,c,lente=70,w=800,h=560,muestras=24); rutas.append(ruta)
            for o in nuevos: o.hide_render=True
            if i==0:
                for o in nuevos: o.hide_render=False
                foto(ruta,c+d*dist*1.9,c,lente=70,w=800,h=560,muestras=24)
                for o in nuevos: o.hide_render=True
        V.hoja_fotos(rutas,os.path.join(CAPT,'animales-%s.jpg'%n))
        for o in nuevos+[suelo]: bpy.data.objects.remove(o)
if __name__=='__main__': main()
