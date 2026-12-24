"""Fondo del mar Caribe: corales, algas, rocas, arco, pecio, cofre y ancla, con color por vertice.
   blender -b --factory-startup -P blender/arrecife.py [-- --fotos[=hoja1,hoja2]] [--sin-glb]
   Cada pieza es un objeto en la raiz con el origen en el suelo (z=0). Las versiones de lejos acaban en _l1."""
import sys,os,math,random
AQUI=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,AQUI)
import comun
from comun import *
from muebles import normales,tris
from mathutils import noise
import numpy as np
PI=math.pi; TAU=2*math.pi; rad=math.radians
CAPT=os.path.join(comun.RAIZ,'_capturas'); GLB=os.path.join(comun.RAIZ,'web','glb')
CO='coral'; AL='alga'; RO='azulejo_arrecife'
limpia()

# ------------------------------------------------------------ color
def V(*a): return Vector(a)
def lin(c): return tuple((x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for x in c)
def mz(a,b,t):
    t=max(0,min(1,t)); return tuple(a[i]+(b[i]-a[i])*t for i in range(3))
def ss(a,b,x):
    t=max(0,min(1,(x-a)/(b-a))); return t*t*(3-2*t)
def rui(p,f,s=0): return noise.noise(V(p[0]*f+s,p[1]*f+s*.7,p[2]*f))
def esc(c,k): return tuple(max(0,min(1,x*k)) for x in c)
BASE_RO=lin(MATS[RO]['c'])
def K(m,c):
    """color sRGB que se quiere ver -> valor del vertice (la web lo multiplica por el c del material)."""
    l=lin(c)
    if m==RO: return tuple(min(1,l[i]/BASE_RO[i]) for i in range(3))
    return l
def vivo(c,p,f=9,a=.16,s=0):
    """variacion de claridad y tono con ruido"""
    n=rui(p,f,s); n2=rui(p,f*3.7,s+5); k=1+n*a*1.6+n2*a
    return tuple(max(0,min(1,c[i]*k*(1+rui(p,f*.6,s+11+i*3)*a*.5))) for i in range(3))

# ------------------------------------------------------------ formas basicas
def tubo(M,pts,radios,lados,colf,m=CO,punta=True,boca=False,plano=None,giro=0):
    """Tubo que se estrecha; colf(p,arriba,t)->sRGB. punta: cierra en pico. plano=(k_ancho,k_grueso) por tramo."""
    P=[V(*p) for p in pts]; n=len(P); R=radios if isinstance(radios,(list,tuple)) else [radios]*n
    Vs=[];C=[];F=[]; ref=None; anillos=n-1 if punta else n
    for i in range(anillos):
        t=(P[min(i+1,n-1)]-P[max(i-1,0)]).normalized()
        if plano: ref=V(-t.y,t.x,0) if abs(t.z)<.98 else V(1,0,0)
        elif ref is None: ref=V(1,0,0) if abs(t.x)<.9 else V(0,1,0)
        u=(ref-t*ref.dot(t)).normalized(); w=t.cross(u); ref=u
        for k in range(lados):
            a=TAU*k/lados+giro; ku,kw=plano[i] if plano else (1,1)
            d=u*math.cos(a)*ku+w*math.sin(a)*kw; p=P[i]+d*R[i]; Vs.append(p)
            C.append(K(m,colf(p,d.normalized().z,i/(n-1))))
    for i in range(anillos-1):
        for k in range(lados): F.append((i*lados+k,i*lados+(k+1)%lados,(i+1)*lados+(k+1)%lados,(i+1)*lados+k))
    if punta:
        a=len(Vs); Vs.append(P[-1]); C.append(K(m,colf(P[-1],.6,1))); b=(anillos-1)*lados
        for k in range(lados): F.append((b+k,b+(k+1)%lados,a))
    if boca: F.append(tuple(range(lados))[::-1])
    M.malla(Vs,F,m,cols=C,suave=True)

def cinta(M,pts,anchos,lado,colf,m=AL):
    """Tira plana de dos caras (hoja, brizna). lado: direccion del ancho (o una por punto)."""
    P=[V(*p) for p in pts]; n=len(P); Vs=[];C=[]
    for i,p in enumerate(P):
        d=(lado[i] if isinstance(lado,list) else lado).normalized()*anchos[i]*.5
        for s in(-1,1):
            q=p+d*s; Vs.append(q); C.append(K(m,colf(q,i/(n-1),s)))
    M.malla(Vs,[(2*i,2*i+1,2*i+3,2*i+2) for i in range(n-1)],m,cols=C,suave=True)

def icos(nivel):
    bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=nivel,radius=1)
    bm.verts.index_update(); Vs=[v.co.copy().normalized() for v in bm.verts]; F=[[v.index for v in f.verts] for f in bm.faces]; bm.free(); return Vs,F
ICO={i:icos(i) for i in (1,2,3,4,5,6)}

def bola(M,c,r,nivel,colf,m=CO,escala=(1,1,1),rug=0,freq=3,semilla=0,media=False):
    Vs,F=ICO[nivel]; c=V(*c); P=[];C=[]
    for d in Vs:
        k=1+rug*(noise.noise(d*freq+V(semilla,0,0))+.5*noise.noise(d*freq*2.3+V(0,semilla,0)))
        q=V(d.x*escala[0],d.y*escala[1],d.z*escala[2])*r*k
        if media and q.z<0: q.z*=.15
        p=c+q; P.append(p); C.append(K(m,colf(p,d.z,k)))
    M.malla(P,F,m,cols=C,suave=True)

def suaviza(o):
    """sombreado suave de verdad: una normal por vertice, sin aristas vivas"""
    me=o.data
    for p in me.polygons: p.use_smooth=True
    for a in list(me.attributes):
        if a.name in('sharp_edge','sharp_face'): me.attributes.remove(a)

def ondas3(sem,lam,n=34):
    """campo isotropo de una sola longitud de onda: da meandros sobre cualquier superficie"""
    g=np.random.default_rng(sem); k=g.standard_normal((n,3)); k*=TAU/lam/np.linalg.norm(k,axis=1)[:,None]; fase=g.uniform(0,TAU,n)
    return lambda P: np.cos(P@k.T+fase).sum(1)/math.sqrt(n/2)

def campo(sem,n=256,lam=.25,lado=1.9):
    """ruido de una sola frecuencia: sus lineas de nivel hacen de meandros"""
    g=np.random.default_rng(sem); F=np.fft.fft2(g.standard_normal((n,n)))
    fx=np.fft.fftfreq(n,lado/n); kk=np.hypot(*np.meshgrid(fx,fx)); F*=np.exp(-((kk-1/lam)/(.16/lam))**2)
    A=np.real(np.fft.ifft2(F)); return A/A.std()
def isolineas(A,paso):
    n=A.shape[0]; B=A[::paso,::paso]; m=B.shape[0]; seg={}; P={}
    def cruz(a,b):
        k=(a,b) if a<b else (b,a)
        if k not in P:
            va,vb=B[k[0]],B[k[1]]; t=va/(va-vb); P[k]=((k[0][0]+(k[1][0]-k[0][0])*t)/(m-1),(k[0][1]+(k[1][1]-k[0][1])*t)/(m-1))
        return k
    for i in range(m-1):
        for j in range(m-1):
            c=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]
            x=[cruz(c[k],c[(k+1)%4]) for k in range(4) if (B[c[k]]>0)!=(B[c[(k+1)%4]]>0)]
            for a,b in zip(x[::2],x[1::2]): seg.setdefault(a,[]).append(b); seg.setdefault(b,[]).append(a)
    visto=set(); L=[]
    for ini in sorted(seg,key=lambda k:len(seg[k])):
        if ini in visto: continue
        l=[ini]; visto.add(ini)
        while True:
            s=[q for q in seg[l[-1]] if q not in visto]
            if not s: break
            l.append(s[0]); visto.add(s[0])
        if len(l)>2 and l[0] in seg[l[-1]]: l.append(l[0])
        L.append([P[k] for k in l])
    return L

def meandros(M,sup,thmax,arco,lam,medio,alto,seg,col_c,col_v,sem,cinco,m=CO):
    """sup(th,a,fuera)->(punto,normal,local); arco: metros de arriba al borde"""
    lado=2*arco*1.02
    for l in isolineas(campo(sem,lam=lam,lado=lado),2):
        q=[((u-.5)*lado,(v-.5)*lado) for u,v in l]
        for _ in range(2):                                  # suaviza la linea
            q=[q[0]]+[((a[0]*.75+b[0]*.25,a[1]*.75+b[1]*.25) if k==0 else (a[0]*.25+b[0]*.75,a[1]*.25+b[1]*.75)) for a,b in zip(q,q[1:]) for k in(0,1)]+[q[-1]]
        tramos=[]; t=[]
        for x,y in q:
            th=math.hypot(x,y)/arco*thmax
            if th<thmax*.96: t.append((x,y,th))
            else:
                if len(t)>1: tramos.append(t)
                t=[]
        if len(t)>1: tramos.append(t)
        for t in tramos:
            S=[t[0]]; d=0
            for a,b in zip(t,t[1:]):
                d+=math.hypot(b[0]-a[0],b[1]-a[1])
                if d>=seg: S.append(b); d=0
            if d>seg*.4: S.append(t[-1])
            if len(S)<2: continue
            S=[sup(th,math.atan2(y,x),0) for x,y,th in S]
            Vr=[];Cr=[]; secc=((-1,0),(-.66,.78),(0,1),(.66,.78),(1,0)) if cinco else ((-1,0),(0,1),(1,0))
            for i,(p,nn,loc) in enumerate(S):
                tg=(S[min(i+1,len(S)-1)][0]-S[max(i-1,0)][0]).normalized(); l_=nn.cross(tg).normalized()
                pun=.35 if i in(0,len(S)-1) else 1
                for x,h in secc:
                    Vr.append(p+l_*(x*medio*(.6+.4*pun))+nn*(h*alto*pun-(.006 if h==0 else 0)))
                    c=mz(col_v(loc,nn),col_c(loc,nn),ss(0,.85,h)); Cr.append(K(m,vivo(c,loc,23,.1)))
            k=len(secc); Fr=[]
            for i in range(len(S)-1):
                a,b=k*i,k*(i+1); Fr+=[(a+j,a+j+1,b+j+1,b+j) for j in range(k-1)]
            M.malla(Vr,Fr,m,cols=Cr,suave=True)

def domo(M,sup,thmax,na,nt,col_v,m=CO):
    Vs=[];C=[];F=[]
    for i in range(1,nt+1):
        for j in range(na):
            p,nn,loc=sup(thmax*i/nt,TAU*j/na,0); Vs.append(p); C.append(K(m,vivo(col_v(loc,nn),loc,7,.12)))
    top=len(Vs); p,nn,loc=sup(0,0,0); Vs.append(p); C.append(K(m,col_v(loc,nn)))
    F+=[(j,(j+1)%na,top) for j in range(na)]
    for i in range(nt-1):
        for j in range(na): F.append((i*na+j,(i+1)*na+j,(i+1)*na+(j+1)%na,i*na+(j+1)%na))
    M.malla(Vs,F,m,cols=C,suave=True)

def marco(n):
    n=n.normalized(); u=n.orthogonal().normalized(); return u,n.cross(u),n

def cerebrito(M,p,n,r,base,sem,tris_=420):
    u,w,n=marco(n); TH=rad(96); H=r*.72
    def sup(th,a,f=0):
        d=V(math.sin(th)*math.cos(a),math.sin(th)*math.sin(a),math.cos(th)); k=1+.14*noise.noise(d*2.3+V(sem,0,0))
        q=u*d.x*r*k+w*d.y*r*k+n*(d.z*H*k)
        return p+q,(u*d.x+w*d.y+n*d.z*r/H).normalized(),(q.x+sem,q.y,q.z)
    cv=lambda loc,nn:esc(base,.40)
    cc=lambda loc,nn:mz(base,(.95,.90,.66),.4)
    chico=tris_<250
    domo(M,sup,TH,8 if chico else 13,3 if chico else 6,cv)
    meandros(M,sup,TH,r*TH*.93,r*(1.05 if chico else .68),r*(.15 if chico else .10),r*.12,r*(.5 if chico else .27),cc,cv,sem%97,False)

def tubo_hueco(M,pts,radios,lados,cf,sem=0,irr=.14,dentro=(.07,.035,.05)):
    """esponja: pared irregular, labio grueso y hueco por arriba. cf(p,t)->color"""
    P=[V(*p) for p in pts]; n=len(P)
    def eje(i): return (P[min(i+1,n-1)]-P[max(i-1,0)]).normalized()
    t0=eje(n-1); ref=V(1,0,0) if abs(t0.x)<.9 else V(0,1,0)
    def anillo(c,t,r,k_,alto=0,col=None,tt=0):
        u=(ref-t*ref.dot(t)).normalized(); w=t.cross(u); R_=[];C_=[]
        for k in range(lados):
            a=TAU*k/lados; d=u*math.cos(a)+w*math.sin(a)
            rr=r*(1+irr*noise.noise(V(a*1.3+sem,k_*.9,sem*.3))*1.6+irr*.5*noise.noise(V(a*3,k_*2,sem)))
            q=c+d*rr+t*(alto*r*noise.noise(V(math.cos(a)*1.9+sem,math.sin(a)*1.9,0))); R_.append(q); C_.append(K(CO,col or cf(q,tt)))
        return R_,C_
    A=[anillo(P[i],eje(i),radios[i],i,.7 if i==n-1 else 0,tt=i/(n-1)) for i in range(n)]
    top=P[-1]; r=radios[-1]; largo=(P[-1]-P[0]).length; hondo=min(largo*.55,r*3.2)
    claro=(.95,.82,.50)
    A.append(anillo(top+t0*r*.14,t0,r*.92,n-1,.7,mz(cf(top,1),claro,.7)))
    A.append(anillo(top+t0*r*.04,t0,r*.66,n-1,.7,mz(cf(top,1),claro,.35)))
    A.append(anillo(top-t0*r*.6,t0,r*.55,n,0,esc(cf(top,.6),.4)))
    A.append(anillo(top-t0*hondo,t0,r*.40,n+1,0,dentro))
    Vs=[q for R_,_ in A for q in R_]; C=[c for _,C_ in A for c in C_]
    F=[(i*lados+k,i*lados+(k+1)%lados,(i+1)*lados+(k+1)%lados,(i+1)*lados+k) for i in range(len(A)-1) for k in range(lados)]
    F.append(tuple(range((len(A)-1)*lados,len(A)*lados)))
    M.malla(Vs,F,CO,cols=C,suave=True)

# ------------------------------------------------------------ corales
def pala(M,base,d,largo,ancho,grueso,sube,nu,nv,sem,col):
    """pala ancha de coral con lobulos de punta redondeada"""
    d=V(d.x,d.y,0).normalized(); l=V(-d.y,d.x,0)
    R=random.Random(sem); lob=R.choice((1.5,2.0,2.0)); fase=R.uniform(0,PI)
    def pt(u,v,cara):
        punta=(.84+.16*(.5-.5*math.cos((v+1)*PI*lob+fase))**.7)*math.sqrt(1-.30*v*v)
        a=u*largo*(punta if u>.45 else 1-(1-punta)*ss(0,.45,u)*u/.45)
        a=u*largo*(1-(1-punta)*ss(.35,1,u))
        w=ancho*(.20+.80*ss(0,.75,u)**.8)*(1+.10*noise.noise(V(u*3+sem,v*2,0)))*(1-.45*ss(.72,1,u)**2)
        z=sube*u**1.6+.05*largo*v*v*u+.03*noise.noise(V(u*4,v*3+sem,1))
        t=grueso*(1-.30*u)*max(0,1-abs(v)**6)**.5*max(0,1-u**10)**.5
        return base+d*a+l*(v*w)+V(0,0,z+cara*t)
    Vs=[];C=[];idx={}
    for cara in(1,-1):
        for i in range(nu+1):
            u=1-(1-i/nu)**1.6
            for j in range(nv+1):
                v=math.sin((-1+2*j/nv)*PI/2)
                borde=j in(0,nv) or i==nu
                k=(i,j,0 if borde else cara)
                if k not in idx:
                    q=pt(u,v,0 if borde else cara); idx[k]=len(Vs); Vs.append(q)
                    C.append(K(CO,col(q,.6 if cara>0 else -.6,max(ss(.62,1,u),ss(.8,1,abs(v))*.55*u))))
    F=[]
    for cara in(1,-1):
        for i in range(nu):
            for j in range(nv):
                g=lambda a,b: idx[(a,b,0 if (b in(0,nv) or a==nu) else cara)]
                q=(g(i,j),g(i,j+1),g(i+1,j+1),g(i+1,j)); F.append(q if cara>0 else q[::-1])
    M.malla(Vs,F,CO,cols=C,suave=True)

def cuerno(M,lod=False,sem=3,o=V(0,0,0),e=1.0,m=CO):
    R=random.Random(sem)
    def col(p,z,t):
        q=(p-o)/e; k=mz((.54,.37,.13),(.80,.60,.23),ss(.15,.9,q.z)); k=mz(k,(.95,.84,.52),ss(.45,1,t))
        k=mz(k,esc(k,.60),ss(.1,-.8,z)); return vivo(k,q,9,.16)
    W=lambda p:o+p*e
    tubo(M,[W(V(0,0,-.05)),W(V(.02,0,.22)),W(V(-.02,.02,.48)),W(V(0,0,.74))],[.17*e,.11*e,.085*e,.045*e],5 if lod else 9,col,m,True)
    # capas: (altura, azimut, largo, ancho, subida)
    capas=[(.22,.3,.66,.30,.14),(.30,2.5,.60,.27,.18),(.26,4.4,.62,.28,.10),
           (.52,1.4,.58,.27,.24),(.56,3.6,.52,.24,.28),(.60,5.5,.55,.25,.20),
           (.78,.6,.36,.19,.26),(.76,3.0,.34,.17,.30)]
    if lod: capas=[capas[i] for i in(0,1,2,3,5,6)]
    for i,(z,a,L,an,sube) in enumerate(capas):
        d=V(math.cos(a),math.sin(a),0); ini=V(0,0,z-.10); b=d*.15+V(0,0,z)
        if not lod: tubo(M,[W(ini),W(ini.lerp(b,.5)+V(0,0,.02)),W(b+d*.08)],[.075*e,.062*e,.05*e],6,col,m,False)
        pala(M,W(b-d*.05),d,L*e,an*e*(1.1 if lod else 1),.055*e,sube*e,3 if lod else 8,4 if lod else 8,sem*10+i,col)

def ciervo(M,lod=False,sem=8,o=V(0,0,0),e=1.0,m=CO):
    R=random.Random(sem)
    def col(p,z,t):
        q=(p-o)/e; k=mz((.60,.40,.16),(.88,.66,.28),ss(.05,.75,q.z)); k=mz(k,(.95,.90,.70),ss(.7,.95,q.z)*.7+ss(.75,1,t)*.35)
        k=mz(k,esc(k,.65),ss(0,-.9,z)); return vivo(k,q,14,.15)
    W=lambda p:o+p*e
    def rama(p,d,largo,r,nivel):
        d=d.normalized(); m1=p+d*largo*.5+V(R.uniform(-1,1),R.uniform(-1,1),R.uniform(-.3,.8))*largo*.12; f=p+d*largo+V(0,0,largo*.12)
        hoja_=nivel==0
        tubo(M,[W(p),W(m1),W(f)],[r*e,r*.85*e,(.006 if hoja_ else r*.7)*e],3 if lod else (4 if nivel==0 else 6),col,m,True if hoja_ else False)
        if hoja_: return
        n=2 if lod or nivel==1 else 3
        for i in range(n):
            a=R.uniform(0,TAU); s=(d*.75+V(math.cos(a),math.sin(a),R.uniform(.25,.9))*.75).normalized()
            rama(f if i<2 else m1,s,largo*R.uniform(.62,.82),r*.68,nivel-1)
    nt=7 if lod else 7
    for i in range(nt):
        a=TAU*i/nt+R.uniform(-.3,.3); inc=R.uniform(.25,1.0) if i else .05
        d=V(math.cos(a)*inc,math.sin(a)*inc,1-inc*.35)
        rama(V(math.cos(a)*.07,math.sin(a)*.07,-.03),d,R.uniform(.30,.40)*(1.18 if lod else 1),.047 if not lod else .058,1 if lod else 2)

def cerebro(M,lod=False,sem=4,o=V(0,0,0),e=1.0,m=CO):
    A,B_,H=.55,.52,.60; TH=rad(104)
    def sup(th,a):
        d=V(math.sin(th)*math.cos(a),math.sin(th)*math.sin(a),math.cos(th))
        k=1+.09*noise.noise(d*2.1+V(sem,0,0))+.04*noise.noise(d*5+V(0,sem,0))
        p=V(d.x*A,d.y*B_,d.z*H+.10)*k
        return o+p*e,V(d.x/A,d.y/B_,d.z/H).normalized(),(p.x,p.y,p.z)
    def col(loc,nn,v):
        base=mz((.56,.44,.19),(.80,.69,.33),ss(-.1,.9,nn.z)); base=mz(base,(.55,.62,.28),ss(.0,.5,rui(loc,2.4,9))*.55)
        valle=mz(esc(base,.34),(.16,.19,.08),.4); k=mz(valle,mz(base,(.97,.92,.66),.25*ss(.4,1,v)),ss(-.6,.55,v)); return vivo(k,loc,7,.10)
    if lod:
        na,nt=14,5; Vs=[];C=[];F=[]
        def cl(i,j,p,nn): return col((p-o)/e,nn,.75 if (j+i*(i%3))%2 else -.35)
        for i in range(1,nt+1):
            for j in range(na):
                p,nn,_=sup(TH*i/nt,TAU*j/na); Vs.append(p); C.append(K(m,cl(i,j,p,nn)))
        top=len(Vs); p,nn,_=sup(0,0); Vs.append(p); C.append(K(m,col((p-o)/e,nn,.3)))
        F+=[(j,(j+1)%na,top) for j in range(na)]
        for i in range(nt-1):
            for j in range(na): F.append((i*na+j,(i+1)*na+j,(i+1)*na+(j+1)%na,i*na+(j+1)%na))
        M.malla(Vs,F,m,cols=C,suave=True); return
    nor=lambda th,a,f=0:sup(th,a)
    cv=lambda loc,nn:mz((.20,.21,.09),(.33,.30,.11),ss(-.2,.9,nn.z))
    cc=lambda loc,nn:mz(mz((.62,.48,.20),(.86,.75,.36),ss(-.1,.9,nn.z)),(.58,.66,.30),ss(.0,.5,rui(loc,2.4,9))*.55)
    domo(M,nor,TH,36,13,cv,m)
    meandros(M,nor,TH,.55*TH,.235*1.0,.036*e,.042*e,.052,cc,cv,sem,True,m)

def crece(R,g,n_atr,paso,tope,ang,largo,sem):
    """arbol plano por colonizacion: nodos (x,z) y padre de cada uno"""
    atr=[]
    while len(atr)<n_atr:
        a=R.uniform(-ang,ang); r=math.sqrt(R.uniform(.012,1))
        lim=largo*(1+.20*noise.noise(V(a*2.6,sem,0))+.12*noise.noise(V(a*7,sem,3)))*(1-.14*(a/ang)**4)
        atr.append((math.sin(a)*r*lim*.66, math.cos(a)*r*lim))
    A=np.array(atr); N=np.array([[0.0,0.0],[0.0,paso]]); pad=[-1,0]; vivos=np.ones(len(A),bool)
    while len(N)<tope and vivos.any():
        a=A[vivos]; D2=((a[:,None,:]-N[None,:,:])**2).sum(2); cerca=D2.argmin(1); tira={}
        for i,c in enumerate(cerca):
            v=a[i]-N[c]; tira[c]=tira.get(c,0)+v/(np.linalg.norm(v)+1e-9)
        nuevos=[]
        for c,v in tira.items():
            v=v/(np.linalg.norm(v)+1e-9)+g.normal(0,.22,2); v/=np.linalg.norm(v)+1e-9
            q=N[c]+v*paso
            if ((N-q)**2).sum(1).min()>(paso*.45)**2: nuevos.append((q,c))
        if not nuevos: break
        for q,c in nuevos[:tope-len(N)]: N=np.vstack([N,q]); pad.append(c)
        idx=np.where(vivos)[0]; dm=((a[:,None,:]-N[None,:,:])**2).sum(2).min(1); vivos[idx[dm<(paso*1.25)**2]]=False
    return N,pad

def abanico(M,lod=False,sem=5,o=V(0,0,0),e=1.0,giro=0):
    R=random.Random(sem); g=np.random.default_rng(sem); G=Matrix.Rotation(giro,3,'Z'); z0=.13
    def col(q,tip):
        k=mz((.30,.09,.33),(.55,.22,.60),ss(.1,.8,q.z)); k=mz(k,(.82,.56,.80),tip*.6); return vivo(k,q,6,.2)
    tubo(M,[o+V(0,0,-.03)*e,o+G@V(0,0,.08)*e,o+G@V(0,0,z0+.03)*e],[.048*e,.030*e,.018*e],3 if lod else 6,lambda p,z,t:(.24,.09,.22),CO,False)
    capas=[(0,0,0,1.0,620,70,.14)] if lod else [(0,0,0,1.0,1500,860,.034),(-.17,.040,.30,.72,620,420,.031),(.19,-.036,-.26,.66,560,380,.031)]
    for c,(dx,dy,rz,k,na,tope,paso) in enumerate(capas):
        if lod: na,tope=260,94; paso=.085
        N,pad=crece(R,g,na,paso,tope,rad(78),1.04*k,sem+c*11)
        hijos=[0]*len(N)
        for i in range(1,len(N)): hijos[pad[i]]+=1
        peso=[1 if h==0 else 0 for h in hijos]
        for i in range(len(N)-1,0,-1): peso[pad[i]]+=peso[i]
        Rz=Matrix.Rotation(rz,3,'Z')
        def W(x,z): return o+G@(Rz@V(x,.045*math.sin(x*4+z*3+c)+.11*x*x,0)+V(dx,dy,z0*(.6 if c else 1)+z))*e
        ancho=[min(.040,.0075*peso[i]**.5)*e*(3.6 if lod else 1) for i in range(len(N))]
        lados=[]
        for i in range(len(N)):
            t=N[i]-N[pad[i]] if i else np.array([0,1.]); t=t/(np.linalg.norm(t)+1e-9); lados.append((-t[1],t[0]))
        def par(i,w):
            x,z=N[i]; lx,lz=lados[i]; return W(x-lx*w/2,z-lz*w/2),W(x+lx*w/2,z+lz*w/2)
        for i in range(1,len(N)):
            p=pad[i]; a,b=par(p,ancho[p] if hijos[p]==1 else ancho[i]); d_,c_=par(i,ancho[i])
            t0=ss(.55,1.05,math.hypot(*N[p])); t1=ss(.55,1.05,math.hypot(*N[i]))
            ca=K(AL,col((a-o)/e,t0)); cb=K(AL,col((c_-o)/e,t1))
            M.cara([a,b,c_,d_],AL,suave=True,col=[ca,ca,cb,cb])
        for i in range(1,len(N)):                        # borde deshilachado: ramitas en punta
            if hijos[i] or lod: continue
            for s in((-1,1) if R.random()<.5 else (R.choice((-1,1)),)):
                x,z=N[i]; lx,lz=lados[i]; tx,tz=lz,-lx
                an=R.uniform(.35,1.0)*s; l=R.uniform(.03,.085)
                fx=x+(tx*math.cos(an)+lx*math.sin(an))*l; fz=z+(tz*math.cos(an)+lz*math.sin(an))*l
                a,b=par(i,.008*e); f=W(fx,fz)
                M.cara([a,b,f],AL,suave=True,col=[K(AL,col((a-o)/e,.6)),K(AL,col((b-o)/e,.6)),K(AL,col((f-o)/e,1))])

def esponjas(M,lod=False,sem=6,o=V(0,0,0),e=1.0):
    R=random.Random(sem)
    bola(M,o+V(0,0,.01)*e,.22*e,1 if lod else 2,lambda p,z,k:vivo((.38,.25,.30),p,19,.3),CO,(1,1,.42),.32,3.4,sem,True)
    T=[(0,0,.80,.088),(.15,.04,.62,.072),(-.14,.08,.55,.068),(.03,-.16,.44,.064),(-.10,-.11,.30,.052),(.17,-.11,.27,.047),(-.02,.19,.36,.055)]
    if lod: T=T[:4]+T[-1:]
    for i,(x,y,h,r) in enumerate(T):
        tono=[(.82,.50,.14),(.80,.46,.16),(.84,.56,.16),(.62,.34,.52),(.86,.58,.18),(.66,.36,.54),(.80,.44,.14)][i]
        def cf(p,t,tono=tono,h=h):
            q=(p-o)/e; k=mz(esc(tono,.55),tono,ss(.05,h*.6,q.z)); k=mz(k,(.95,.82,.48),ss(h*.86,h*1.02,q.z)*.5); return vivo(k,q,21,.24)
        d=V(x,y,0)*.9; fs=(0,.5,1) if lod else (0,.2,.42,.64,.84,1); ks=(.75,1.0,1.1) if lod else (.66,.95,.90,1.06,.96,1.18)
        pts=[o+(V(x*.55,y*.55,0)+d*f*f*.7+V(0,0,h*f))*e for f in fs]
        if lod:
            tubo(M,pts,[r*k*e for k in ks],5,lambda p,z,u:cf(p,u),CO,False)
            tubo(M,[pts[-1],pts[-1]-(pts[-1]-pts[-2]).normalized()*.08*e],[r*ks[-1]*e*.9,r*.3*e],5,lambda p,z,u:mz((.45,.24,.10),(.08,.04,.05),u),CO,False); continue
        tubo_hueco(M,pts,[r*k*e for k in ks],9,cf,sem+i*7,.15)

def mesa(M,lod=False,sem=7,o=V(0,0,0),e=1.0):
    R=random.Random(sem); na=14 if lod else 30; nr=3 if lod else 6
    def borde(a): return .63*(1+.24*noise.noise(V(math.cos(a)*1.7,math.sin(a)*1.7,sem))+.14*noise.noise(V(math.cos(a)*4.5,math.sin(a)*4.5,sem+3)))
    def pt(i,a,abajo=False):
        f=i/nr; r=borde(a)*f
        z=.50+.10*f*f+.04*noise.noise(V(math.cos(a)*r*5,math.sin(a)*r*5,2))+.05*math.cos(a-1)*f
        if abajo: z-=.085+.13*(1-f)**2+.025*noise.noise(V(math.cos(a)*r*7,math.sin(a)*r*7,9))
        return V(math.cos(a)*r,math.sin(a)*r*.93,z)
    def col_a(p,f):
        k=mz((.30,.36,.20),(.50,.50,.24),ss(.0,.8,f)); k=mz(k,(.86,.74,.42),ss(.82,1,f)); return vivo(k,p,9,.2)
    for ab in(False,True):
        Vs=[];C=[];F=[]
        for i in range(1,nr+1):
            for j in range(na):
                p=pt(i,TAU*j/na,ab); Vs.append(o+p*e)
                c=col_a(p,i/nr) if not ab else mz(mz((.24,.17,.10),(.46,.36,.18),i/nr),(.82,.70,.40),ss(.9,1,i/nr))
                C.append(K(CO,c))
        t=len(Vs); p=pt(0,0,ab); Vs.append(o+p*e); C.append(C[0])
        for j in range(na):
            F.append((j,(j+1)%na,t) if not ab else ((j+1)%na,j,t))
        for i in range(nr-1):
            for j in range(na):
                q=(i*na+j,(i+1)*na+j,(i+1)*na+(j+1)%na,i*na+(j+1)%na); F.append(q if not ab else q[::-1])
        M.malla(Vs,F,CO,cols=C,suave=True)
    for j in range(na):                                    # canto
        a,b=TAU*j/na,TAU*(j+1)/na
        def canto(a):
            u,d=pt(nr,a),pt(nr,a,True); m_=u.lerp(d,.5); m_+=V(math.cos(a),math.sin(a),0)*(.040+.02*noise.noise(V(a*5,sem,1))); return u,m_,d
        u1,m1,d1=canto(a); u2,m2,d2=canto(b)
        M.cara([o+q*e for q in(u1,m1,m2,u2)],CO,suave=True,col=[K(CO,(.88,.77,.46)),K(CO,(.80,.68,.38)),K(CO,(.80,.68,.38)),K(CO,(.88,.77,.46))])
        M.cara([o+q*e for q in(m1,d1,d2,m2)],CO,suave=True,col=[K(CO,(.80,.68,.38)),K(CO,(.52,.42,.22)),K(CO,(.52,.42,.22)),K(CO,(.80,.68,.38))])
    tubo(M,[o+V(0,0,-.06)*e,o+V(.02,0,.16)*e,o+V(.01,.02,.32)*e,o+V(0,0,.42)*e],[.22*e,.11*e,.12*e,.24*e],6 if lod else 12,
         lambda p,z,t:vivo(mz((.26,.19,.12),(.40,.30,.17),t),p,8,.2),CO,False)
    if lod: return
    n=190
    for k in range(n):
        f=math.sqrt((k+.5)/n)*.96; a=k*2.39996
        i=f*nr; p=pt(i,a); s=R.uniform(.022,.034); h=R.uniform(.035,.075)*(1.15-.4*f)
        base=[o+(p+V(math.cos(a+TAU*q/3)*s,math.sin(a+TAU*q/3)*s,-.008))*e for q in range(3)]
        tip=o+(p+V(R.uniform(-.015,.015),R.uniform(-.015,.015),h))*e
        c=col_a(p,f); M.malla(base+[tip],[(0,1,3),(1,2,3),(2,0,3)],CO,cols=[K(CO,c)]*3+[K(CO,mz(c,(.95,.90,.62),.6))],suave=False)

def anemona(M,lod=False,sem=9,o=V(0,0,0),e=1.0):
    R=random.Random(sem)
    tubo(M,[o+V(0,0,-.02)*e,o+V(0,0,.05)*e,o+V(0,0,.10)*e],[.115*e,.085*e,.105*e],6 if lod else 12,lambda p,z,t:vivo(mz((.46,.16,.20),(.70,.30,.34),t),p,20,.2),CO,False)
    bola(M,o+V(0,0,.095)*e,.104*e,1 if lod else 2,lambda p,z,k:(.62,.46,.30),CO,(1,1,.28),0,3,0,True)
    n=20 if lod else 48
    for k in range(n):
        f=math.sqrt((k+.5)/n); a=k*2.39996; d=V(math.cos(a),math.sin(a),0)
        p=V(d.x*f*.095,d.y*f*.095,.11); l=R.uniform(.12,.19)
        m1=p+d*l*(.25+.45*f)+V(0,0,l*(.75-.3*f)); fin=p+d*l*(.45+.8*f)+V(R.uniform(-.03,.03),R.uniform(-.03,.03),l*(1.15-.75*f))
        col=lambda q,z,t:mz((.45,.55,.30),mz((.80,.84,.55),(.72,.36,.66),ss(.65,.95,t)),ss(0,.55,t))
        pts=[o+p*e,o+m1*e,o+fin*e]
        if lod: tubo(M,pts,[.015*e,.011*e,.002],3,col,CO,True)
        else: tubo(M,[pts[0],pts[0].lerp(pts[1],.6)+V(0,0,.012)*e,pts[1],pts[2]],[.015*e,.012*e,.0115*e,.004],4,col,CO,True)

# ------------------------------------------------------------ algas
def hierba(M,lod=False,sem=10,o=V(0,0,0),e=1.0):
    R=random.Random(sem); n=14 if lod else 49; seg=3 if lod else 4
    for k in range(n):
        a=k*2.39996; f=math.sqrt((k+.5)/n); b=V(math.cos(a)*f*.21,math.sin(a)*f*.21,-.01)
        h=R.uniform(.34,.68); dirx=a+R.uniform(-.7,.7); vuelo=R.uniform(.08,.34)
        inc=V(math.cos(dirx)*vuelo+.11,math.sin(dirx)*vuelo,0); caida=R.uniform(.08,.38)
        pts=[o+(b+inc*(i/seg)**1.8+V(0,0,h*((i/seg)*(1+caida)-caida*(i/seg)**2.4)))*e for i in range(seg+1)]
        g=R.random()
        col=lambda p,t,s,g=g:vivo(mz(mz((.15,.24,.10),(.36,.53,.18),ss(0,.6,t)),(.64,.58,.25),ss(.6,1,t)*g),p,11,.18)
        w=(.040 if lod else .017)*e; ang=dirx+PI/2+R.uniform(-.5,.5)
        cinta(M,pts,[w*(.75 if i==0 else 1-.85*(i/seg)**2.2) for i in range(seg+1)],V(math.cos(ang),math.sin(ang),0),col)

def sargazo(M,lod=False,sem=11,o=V(0,0,0),e=1.0,alto=3.0):
    R=random.Random(sem); tallos=3; seg=5 if lod else 9; hojas=10 if lod else 27
    for k in range(tallos):
        a=TAU*k/tallos+.4; h=alto*[1,.82,.66][k]; f=R.uniform(0,6)
        def pt(t,a=a,h=h,f=f): return o+V(math.cos(a)*(.06+.14*t)+.16*math.sin(t*5+f)*t+.20*t*t,math.sin(a)*(.06+.14*t)+.12*math.sin(t*4+f*2)*t,h*t)*e
        col=lambda p,t,s:vivo(mz((.22,.22,.07),(.48,.40,.10),t),p,3,.15)
        cinta(M,[pt(i/seg) for i in range(seg+1)],[.022*e*(1-.5*i/seg) for i in range(seg+1)],V(math.cos(a+PI/2),math.sin(a+PI/2),0),col)
        for i in range(hojas):
            t=.05+.95*(i+.5)/hojas; p=pt(t); b=i*2.39996+k; d=V(math.cos(b),math.sin(b),R.uniform(.2,.9)).normalized()
            l=R.uniform(.17,.32)*(1-.25*t)*e; w=d.cross(V(0,0,1)).normalized()*l*(.085 if not lod else .24)
            g=R.random(); c0=mz((.30,.30,.08),(.55,.42,.10),g); c1=mz((.54,.47,.12),(.76,.57,.17),g)
            m_=p+d*l*.55+V(0,0,l*.05); f_=p+d*l+V(0,0,-l*R.uniform(.05,.32))
            if lod: M.cara([p,m_+w,f_,m_-w],AL,col=[K(AL,c0),K(AL,c1),K(AL,c1),K(AL,c1)]); continue
            M.cara([p,m_-w,m_+w],AL,suave=True,col=[K(AL,c0),K(AL,c1),K(AL,c1)])
            M.cara([m_-w,f_,m_+w],AL,suave=True,col=[K(AL,c1),K(AL,mz(c1,(.82,.70,.26),.5)),K(AL,c1)])
            if i%9==4:                                    # vejigas de flotacion
                c=p+d*.035; r=.022*e
                Vs=[c+V(r,0,0),c-V(r,0,0),c+V(0,r,0),c-V(0,r,0),c+V(0,0,r),c-V(0,0,r)]
                F=[(0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5)]
                M.malla(Vs,F,AL,cols=[K(AL,(.74,.56,.14))]*6,suave=True)

def estrella(M,sem=12):
    n=5; A=60; anillos=[(0,.040),(.25,.040),(.50,.030),(.75,.020),(.93,.012),(1,.004)]
    def contorno(a):
        c=math.cos(a*n/2); return .052+.108*abs(c)**5+.016*abs(c)**1.5
    def col(p,f,a):
        k=mz((.86,.34,.10),(.93,.55,.16),ss(.1,.55,rui(p,28,3))); k=mz(k,(.60,.18,.10),ss(.72,1,abs(math.cos(a*n/2)))*ss(.3,.05,f)*.5+ss(.2,.5,rui(p,60,8))*.6)
        return mz(k,(.97,.84,.55),ss(.82,1,f)*.5)
    Vs=[V(0,0,.052)];C=[K(CO,(.90,.45,.14))]
    for f,h in anillos[1:]:
        for i in range(A):
            a=TAU*i/A; r=contorno(a)*f; x,y=math.cos(a)*r,math.sin(a)*r
            giro=.10*r*5*math.sin(3*a); x,y=x*math.cos(giro)-y*math.sin(giro),x*math.sin(giro)+y*math.cos(giro)
            z=h*(.55+.45*abs(math.cos(a*n/2))**3)+.006
            if i%2==0 and abs(math.cos(a*n/2))>.98 and f<.9: z+=.008
            p=V(x,y,z); Vs.append(p); C.append(K(CO,col(p,f,a)))
    F=[(0,1+i,1+(i+1)%A) for i in range(A)]
    for k in range(len(anillos)-2):
        b=1+k*A
        for i in range(A): F.append((b+i,b+A+i,b+A+(i+1)%A,b+(i+1)%A))
    M.malla(Vs,F,CO,cols=C,suave=True)
    for i in range(34):                                   # granos claros por los brazos
        a=TAU*(i%5)/5; f=.12+.11*(i//5); r=.175*f; c=V(math.cos(a)*r,math.sin(a)*r,.046-.026*f)
        s=.0065*(1-f*.5); Vs=[c+V(s,0,0),c+V(-s*.5,s*.86,0),c+V(-s*.5,-s*.86,0),c+V(0,0,s*1.3)]
        M.malla(Vs,[(0,1,3),(1,2,3),(2,0,3)],CO,cols=[K(CO,(.96,.82,.52))]*4,suave=False)

def erizo(M,sem=13):
    R=random.Random(sem)
    bola(M,(0,0,.055),.062,2,lambda p,z,k:vivo((.12,.07,.14),p,40,.3),CO,(1,1,.8),.06,5,sem)
    n=150
    for i in range(n):
        z=1-1.55*(i+.5)/n; a=i*2.39996; r=math.sqrt(max(0,1-z*z)); d=V(r*math.cos(a)+R.uniform(-.12,.12),r*math.sin(a)+R.uniform(-.12,.12),z).normalized()
        b=V(0,0,.055)+V(d.x*.058,d.y*.058,d.z*.046); l=R.uniform(.05,.12) if i%3 else R.uniform(.10,.16)
        f=b+d*l
        if f.z<.004: f.z=.004
        tubo(M,[b,f],[.0038,.0004],3,lambda p,z_,t:mz((.10,.05,.13),(.34,.20,.40),t),CO,True)

# ------------------------------------------------------------ rocas
def color_roca(p,nz,cav,sem):
    k=mz((.50,.46,.38),(.66,.60,.47),.5+rui(p,.9,sem)*1.6)
    k=mz(k,(.34,.42,.22),ss(.02,.36,rui(p,1.5,sem+3))*ss(-.2,.7,nz))        # cesped de algas
    k=mz(k,(.58,.37,.54),ss(.13,.36,rui(p,1.9,sem+9)))                        # algas calcareas violetas
    k=mz(k,(.76,.45,.20),ss(.24,.44,rui(p,2.6,sem+17)))                       # incrustaciones naranjas
    k=mz(k,(.70,.58,.26),ss(.20,.42,rui(p,2.2,sem+23))*.8)
    k=mz(k,(.82,.78,.66),ss(.22,.48,rui(p,5,sem+31))*.65*ss(.1,.8,nz))
    k=esc(k,1+rui(p,7,sem+41)*.35+rui(p,17,sem+43)*.22)
    k=mz(k,(.11,.09,.10),cav)
    return mz(k,esc(k,.48),ss(.1,-.8,nz))

def incrusta(M,R,sitios,tam,n_dom,n_rama,n_tubo,n_aban=0,ct=420):
    """colonias pequenas pegadas en puntos (p, normal) de una superficie"""
    S=R.sample(sitios,min(len(sitios),n_dom+n_rama+n_tubo+n_aban)); i=0
    for _ in range(n_dom):
        if i>=len(S): return
        p,n=S[i]; i+=1; r=R.uniform(.14,.21)*tam
        base=R.choice([(.80,.66,.28),(.82,.46,.20),(.48,.60,.30),(.64,.36,.62),(.72,.62,.34)])
        cerebrito(M,p-n*r*.12,n,r,base,i*13+int(r*900),ct)
    for _ in range(n_rama):
        if i>=len(S): return
        p,n=S[i]; i+=1; base=R.choice([(.84,.64,.26),(.80,.38,.22),(.62,.32,.66),(.50,.62,.28)])
        d=(n+V(0,0,.8)).normalized()
        cf=lambda q,z,t,base=base:vivo(mz(esc(base,.6),mz(base,(.96,.90,.68),.65),ss(.55,1,t)),q,12,.18)
        for k in range(5 if ct>200 else 4):
            s=(d+V(R.uniform(-1,1),R.uniform(-1,1),R.uniform(-.5,.7))*.65).normalized(); l=R.uniform(.14,.27)*tam
            m1=p+s*l*.55+V(0,0,l*.1); f=p+s*l+V(0,0,l*.3)
            tubo(M,[p-n*.04,m1,f],[.024*tam,.017*tam,.006],5 if ct>200 else 4,cf,CO,True)
            for q in range(2 if ct>200 else 1):
                a_=m1.lerp(f,q*.35); b=a_+(s+V(R.uniform(-1,1),R.uniform(-1,1),R.uniform(0,1))).normalized()*l*.38
                tubo(M,[a_,a_.lerp(b,.6)+V(0,0,.008),b],[.013*tam,.010*tam,.004],4 if ct>200 else 3,cf,CO,True)
    for _ in range(n_tubo):
        if i>=len(S): return
        p,n=S[i]; i+=1; base=R.choice([(.86,.56,.14),(.66,.32,.58),(.82,.36,.22)])
        for k in range(4 if ct>200 else 3):
            b=p+V(R.uniform(-.09,.09),R.uniform(-.09,.09),-.05)*tam; h=R.uniform(.13,.32)*tam; r=R.uniform(.028,.048)*tam
            d=(n*.5+V(R.uniform(-.25,.25),R.uniform(-.25,.25),1)).normalized(); f=b+d*h
            tubo_hueco(M,[b,b.lerp(f,.55),f],[r*.75,r,r*1.12],8 if ct>200 else 6,lambda q,t,base=base:vivo(mz(esc(base,.6),base,t*1.5),q,19,.2),i*5+k,.16)
    for _ in range(n_aban):
        if i>=len(S): return
        p,n=S[i]; i+=1; abanico(M,True,i+3,p-V(0,0,.05),R.uniform(.45,.75)*min(1,tam),R.uniform(0,TAU))

_CUBO={}
def cubo(n):
    """esfera de caras cuadradas y parejas; uv (en radianes) por esquina"""
    if n in _CUBO: return _CUBO[n]
    idx={}; D=[]; F=[]; U=[]
    for c,(eje,sg) in enumerate(((0,1),(0,-1),(1,1),(1,-1),(2,1),(2,-1))):
        def v(i,j):
            a=math.tan(PI/4*(2*i/n-1)); b=math.tan(PI/4*(2*j/n-1)); q=[0,0,0]
            q[eje]=sg; q[(eje+1)%3]=a*sg; q[(eje+2)%3]=b
            k=tuple(round(x,5) for x in q)
            if k not in idx: idx[k]=len(D); D.append(V(*q).normalized())
            return idx[k]
        for i in range(n):
            for j in range(n):
                F.append((v(i,j),v(i+1,j),v(i+1,j+1),v(i,j+1)))
                U.append([(PI/2*(x/n)+c*1.7,PI/2*(y/n)+c*.9) for x,y in((i,j),(i+1,j),(i+1,j+1),(i,j+1))])
    _CUBO[n]=(D,F,U); return D,F,U

def pon_roca(M,P,F,cols,n,radio,suave=True):
    ini=len(M.f); M.malla(P,F,RO,cols=cols,suave=suave)
    for k,uv in enumerate(cubo(n)[2]): M.uv[ini+k]=[(a*radio,b*radio) for a,b in uv]

def forma_roca(ancho,hondo,alto,sem,n,bolsas,fr=1.0):
    """devuelve vertices, caras y cavidad (0-1) por vertice. Todo suave: sin pliegues vivos."""
    R=random.Random(sem); Vs,F,_=cubo(n); P=[];C=[]
    H=[]
    while len(H)<bolsas:
        d=V(R.gauss(0,1),R.gauss(0,1),R.gauss(0,.6)).normalized()
        if -.15<d.z<.75 and all(d.angle(h[0])>.7 for h in H): H.append((d,R.uniform(.34,.55),R.uniform(.22,.36)))
    o=V(sem*3.1,sem,0)
    for d in Vs:
        k=1+.32*noise.noise(d*1.4*fr+o)+.19*noise.noise(d*2.8*fr+o*1.7)+(.085*noise.noise(d*5.4*fr+o) if n>=8 else 0)
        if n>=14: k+=.028*noise.noise(d*10*fr+o)
        cav=0
        for h,a,pr in H:
            ang=d.angle(h)+.10*noise.noise(d*3+o)
            if ang<a*1.25:
                x=ang/a
                k-=pr*(1-ss(.20,1.05,x)); k+=.05*math.exp(-((x-1.02)/.2)**2)      # hueco redondo con labio
                cav=max(cav,ss(.9,.3,x)*.8)
        p=V(d.x*ancho/2*k,d.y*hondo/2*k,d.z*alto*.62*k+alto*.34)
        lim=.07*alto
        if p.z<lim: p.z=lim-(lim+.02*alto)*math.tanh((lim-p.z)/(lim+.02*alto))      # se asienta sin arista
        P.append(p); C.append(cav)
    return P,F,C

def normales_vert(P,F):
    N=[Vector() for _ in P]
    for f in F:
        n=(P[f[1]]-P[f[0]]).cross(P[f[2]]-P[f[0]])
        for i in f: N[i]+=n
    return [n.normalized() for n in N]

def decima(o,obj_tris):
    t=tris(o)
    if t<=obj_tris: return o
    m=o.modifiers.new('d','DECIMATE'); m.ratio=obj_tris/t
    dg=bpy.context.evaluated_depsgraph_get(); me=bpy.data.meshes.new_from_object(o.evaluated_get(dg),preserve_all_data_layers=True,depsgraph=dg)
    o.modifiers.clear(); o.data=me; return o

def sitios_de(P,N,cav,zmin):
    return [(P[i],N[i]) for i in range(len(P)) if N[i].z>.2 and cav[i]<.1 and P[i].z>zmin]

def reparte_sitios(R,S,n,sep):
    R.shuffle(S); L=[]
    for p,nn in S:
        if all((p-q).length>sep for q,_ in L):
            L.append((p,nn))
            if len(L)>=n: break
    return L

def roca(nombre,ancho,hondo,alto,sem,obj,bolsas,inc):
    P,F,cav=forma_roca(ancho,hondo,alto,sem,obj,bolsas); N=normales_vert(P,F)
    s=Malla(nombre+'_nucleo'); pon_roca(s,P,F,[K(RO,color_roca(p,n.z,c,sem)) for p,n,c in zip(P,N,cav)],obj,ancho/2)
    nucleo=s.objeto()
    R=random.Random(sem+1); tam=inc[0]; n=sum(inc[1:])
    sitios=reparte_sitios(R,sitios_de(P,N,cav,alto*.2),n,ancho*.17)
    e=Malla(nombre+'_inc'); incrusta(e,R,sitios,*inc)
    col=Malla(nombre+'_c'); PP,FF,_=forma_roca(ancho,hondo,alto,sem,4,bolsas); col.malla(PP,FF,RO,suave=False)
    co=col.objeto(); decima(co,110)
    lod=Malla(nombre+'_l1'); PL,FL,cl=forma_roca(ancho,hondo,alto,sem,4,bolsas); NL=normales_vert(PL,FL)
    pon_roca(lod,PL,FL,[K(RO,color_roca(p,n_.z,c,sem)) for p,n_,c in zip(PL,NL,cl)],4,ancho/2)
    ol=decima(lod.objeto(),130)
    for k in range({1:2,2:2}.get(round(ancho),3)):    # unos bultos de color tambien de lejos
        p,n_=sitios[k%len(sitios)]; x=Malla('_b'); bola(x,p+n_*.03,.12*tam,1,lambda q,z,k_,k=k:[(.70,.55,.24),(.52,.29,.52),(.74,.40,.19)][k%3],CO,(1,1,.7)); ol=une(ol,[x.objeto()])
    return une(nucleo,[e.objeto()],nombre),ol,co

def une(base,otros,nombre=None):
    n=nombre or base.name
    bpy.ops.object.select_all(action='DESELECT'); base.select_set(True)
    for o in otros: o.select_set(True)
    bpy.context.view_layer.objects.active=base; bpy.ops.object.join(); base.name=n; base.data.name=n; return base


# ------------------------------------------------------------ arco
def eje_arco(t):
    a=PI*(1-t); x=2.85*math.copysign(abs(math.cos(a))**.8,math.cos(a)); z=-.35+4.75*math.sin(a)**.62
    return V(x,.35*math.sin(t*5.1),z)
def forma_arco(na,nt,sem=21,liso=False):
    P=[];F=[];cav=[]
    for i in range(nt+1):
        t=i/nt; c=eje_arco(t); tg=(eje_arco(min(1,t+.01))-eje_arco(max(0,t-.01))).normalized()
        u=V(0,1,0); u=(u-tg*u.dot(tg)).normalized(); w=tg.cross(u)
        base=1.02+.75*abs(t-.5)**2*3.2+.14*math.sin(t*11+1)
        for j in range(na):
            a=TAU*j/na; d=u*math.cos(a)*1.12+w*math.sin(a); q=c+d*base
            k=1+.34*noise.noise(q*.75+V(sem,0,0))+.20*noise.noise(q*1.7+V(0,sem,0))+(0 if liso else .11*noise.noise(q*3.6)+.045*noise.noise(q*8))
            hueco=ss(.12,.55,noise.noise(q*.95+V(7,3,sem)))
            k-=.34*hueco
            p=c+d*base*k
            if p.z<-.15: p.z=-.15+(p.z+.15)*.05
            P.append(p); cav.append(hueco*.8)
    for i in range(nt):
        for j in range(na): F.append((i*na+j,i*na+(j+1)%na,(i+1)*na+(j+1)%na,(i+1)*na+j))
    F.append(tuple(range(na))[::-1]); F.append(tuple(range(nt*na,(nt+1)*na)))
    # caras hacia fuera
    f=F[len(F)//2-1]; c=eje_arco((f[0]//na)/nt)
    if (P[f[1]]-P[f[0]]).cross(P[f[2]]-P[f[0]]).dot(P[f[0]]-c)<0: F=[x[::-1] for x in F]
    return P,F,cav
def arco():
    P,F,cav=forma_arco(40,90); N=normales_vert(P,F)
    s=Malla('arco'); s.malla(P,F,RO,cols=[K(RO,color_roca(p,n.z,c,21)) for p,n,c in zip(P,N,cav)])
    for k in range(40*90):
        i,j=divmod(k,40); vv=s.v
        s.uv[k]=[((j+dj)*.175,(i+di)*.135) for di,dj in(((0,0),(0,1),(1,1),(1,0)))]
    o=s.objeto()
    # bultos de roca al pie
    for k,(x,y,a,al,sm) in enumerate([(-3.05,.55,1.7,1.15,31),(3.0,-.45,1.8,1.3,32),(-2.6,-.8,1.0,.7,33),(2.7,.9,1.1,.8,34)]):
        Pp,Ff,cc=forma_roca(a,a*.85,al,sm,8,2); Nn=normales_vert(Pp,Ff); d=V(x,y,0)
        m=Malla('_p'); pon_roca(m,[p+d for p in Pp],Ff,[K(RO,color_roca(p+d,n.z,c,21)) for p,n,c in zip(Pp,Nn,cc)],8,a/2); o=une(o,[m.objeto()])
    R=random.Random(22)
    sitios=[(P[i],N[i]) for i in range(len(P)) if N[i].z>.45 and cav[i]<.2 and P[i].z>.5]
    sitios=reparte_sitios(R,sitios,21,.55)
    e=Malla('_i'); incrusta(e,R,sitios,1.45,6,4,3,3,ct=200)
    bajo=[(P[i],N[i]) for i in range(len(P)) if N[i].z<-.6 and P[i].z>3]
    for p,n in R.sample(bajo,min(14,len(bajo))):            # esponjas colgando bajo el arco
        base=R.choice([(.80,.34,.20),(.82,.55,.15),(.60,.28,.55)])
        bola(e,p+n*.01,R.uniform(.11,.23),2,lambda q,z,k,base=base:mz(vivo(base,q,11,.25),(.20,.08,.10),ss(.0,-.35,rui(q,17,5))),CO,(1,1,.42),.55,3.2,int(p.x*9)%11)
    o=une(o,[e.objeto()],'arco')
    Pc,Fc,_=forma_arco(10,20,liso=True); c=Malla('arco_c'); c.malla(Pc,Fc,RO,suave=False)
    for x,y,a,al,sm in [(-3.05,.55,1.7,1.15,31),(3.0,-.45,1.8,1.3,32)]:
        Pp,Ff,_=forma_roca(a,a*.85,al,sm,3,2); c.malla([p+V(x,y,0) for p in Pp],Ff,RO,suave=False)
    return o,c.objeto()

# ------------------------------------------------------------ pecio
MAD='madera_oscura'; CUB='jy_deck'
def semimanga(y):
    u=(y+11)/22                     # 0 proa, 1 popa
    return 3.0*(math.sin(PI*min(1,u*.93+.0)**.72*.5*1.35)**.9 if u<.55 else 1-.34*ss(.55,1,u))
def W_(y):
    u=(y+11)/22
    return max(.08,3.0*(ss(-.02,.42,u)**.55)*(1-.30*ss(.62,1,u)))
def quilla(y): u=(y+11)/22; return 1.5*ss(.16,0,u)**1.6+.9*ss(.80,1,u)**1.5
def borda(y): u=(y+11)/22; return 3.25+1.05*ss(.35,0,u)+1.5*ss(.72,.80,u)+.35*ss(.8,1,u)
def cubierta(y): return 2.75+.5*ss(.25,0,(y+11)/22)+(1.45 if y>5.4 else 0)
def casco(y,s,f,fuera=0.0):
    """punto del casco: s=-1/1 banda, f 0 quilla .. 1 borda"""
    w=W_(y)+fuera; k=quilla(y); h=borda(y)
    a=min(1,f/.62); x=w*math.sin(a*PI/2)**.62; z=k+(h-k)*(f**1.55*.9+f*.1)
    if f>.62: x=w*(1-.09*ss(.62,1,f))
    return V(s*x,y,z)

def viga(M,pts,an,gr,m,col=None,arriba=None):
    """barra de seccion rectangular por una lista de puntos; UV en metros a lo largo"""
    P=[V(*p) for p in pts]; n=len(P); R=[]; L=0
    ref=V(*arriba) if arriba else None
    for i,p in enumerate(P):
        t=(P[min(i+1,n-1)]-P[max(i-1,0)]).normalized()
        u=ref if ref else (V(0,0,1) if abs(t.z)<.9 else V(1,0,0))
        a=t.cross(u).normalized(); b=a.cross(t).normalized()
        if i: L+=(p-P[i-1]).length
        R.append(([p-a*an/2-b*gr/2,p+a*an/2-b*gr/2,p+a*an/2+b*gr/2,p-a*an/2+b*gr/2],L))
    o=random.random()*7
    def cara(q,uv): M.cara(q,m,uv=uv,col=[col]*4 if col else None)
    for (A,la),(B,lb) in zip(R,R[1:]):
        for k in range(4):
            k2=(k+1)%4; w=an if k%2==0 else gr
            cara([A[k],A[k2],B[k2],B[k]],[(la+o,o),(la+o,o+w),(lb+o,o+w),(lb+o,o)])
    cara(R[0][0][::-1],[(o,o),(o+gr,o),(o+gr,o+an),(o,o+an)]); cara(R[-1][0],[(o,o),(o+an,o),(o+an,o+gr),(o,o+gr)])

def cyl(M,a,b,r0,r1,lados,m,col=None,tapas=True):
    M.tubo([a,V(*a).lerp(V(*b),.5),b],[r0,(r0+r1)/2,r1],m,lados,tapas,col)

def hueco(y,s,f):
    """sitios del costado donde faltan tablas (para entrar buceando)"""
    for cy,cs,cf,ry,rf in((-5.2,1,.45,1.7,.27),(4.0,-1,.42,1.9,.30),(7.8,1,.55,1.1,.20),(-3.0,-1,.72,.9,.14),(2.2,1,.40,1.2,.24)):
        if s==cs and ((y-cy)/ry)**2+((f-cf)/rf)**2<1+.5*noise.noise(V(y*2.1,f*9,cs)): return True
    return False
CORTE=(-.9,.7)          # proa: y<CORTE[0], popa: y>CORTE[1]

def mitad(M,col,y0,y1,proa,R):
    random.seed(77 if proa else 78)
    madera=lambda:R.random()
    nf=13; dy=.85
    def diente_(y,k):                                   # borde roto: cada tabla acaba en un sitio
        return y+(noise.noise(V(k*1.7,y0,3))*1.3+R.uniform(-.25,.25))
    for s in(-1,1):
        for j in range(nf):
            f0,f1=j/nf,(j+.90)/nf; fm=(f0+f1)/2
            a=y0 if proa else diente_(y0,j+s*13); b=diente_(y1,j+s*31) if proa else y1
            n=max(2,int((b-a)/dy)); ys=[a+(b-a)*i/n for i in range(n+1)]
            tramo=[]
            tinte=R.choice([None]*11+[(.52,.46,.30)])
            madera_=R.choice([MAD,'jy_costilla','jy_deck','jy_deck','tarima','tarima'])
            def vierte(t):
                if len(t)<2: return
                mm=madera_ if tinte is None else CO
                pts=[casco(y,s,fm,.02*noise.noise(V(y,j,s))) for y in t]
                for i in range(len(pts)-1):             # tabla: dos caras y el canto de arriba
                    y_a,y_b=t[i],t[i+1]
                    A,B,C_,D=casco(y_a,s,f0,.035),casco(y_b,s,f0,.035),casco(y_b,s,f1,.035),casco(y_a,s,f1,.035)
                    a2,b2,c2,d2=casco(y_a,s,f0,-.055),casco(y_b,s,f0,-.055),casco(y_b,s,f1,-.055),casco(y_a,s,f1,-.055)
                    ancho=(D-A).length
                    for q,v0,v1 in(([A,B,C_,D],0,ancho),([b2,a2,d2,c2],.3,.3+ancho),([D,C_,c2,d2],0,.09),([a2,b2,B,A],0,.09)):
                        if s<0: q=q[::-1]
                        uv=[(y_a+j*.7,v0),(y_b+j*.7,v0),(y_b+j*.7,v1),(y_a+j*.7,v1)]
                        if s<0: uv=uv[::-1]
                        cc=None
                        if tinte: cc=[K(CO,mz(mz(vivo(tinte,p,2.2,.5),(.62,.44,.54),ss(.1,.4,rui(p,1.1,7))),(.78,.74,.60),ss(.15,.45,rui(p,2.3,19)))) for p in q]
                        M.cara(q,mm,uv=uv,col=cc)
                for y in(t[0],t[-1]):
                    q=[casco(y,s,f0,.035),casco(y,s,f1,.035),casco(y,s,f1,-.055),casco(y,s,f0,-.055)]
                    M.cara(q,mm,col=[K(CO,tinte)]*4 if tinte else None)
            for y in ys:
                if hueco(y,s,fm) or (R.random()<.025 and j>3): vierte(tramo); tramo=[]
                else: tramo.append(y)
            vierte(tramo)
        # regala y cintones
        n=int((y1-y0)/1.0)
        for f,an,gr,fu in((1.0,.24,.16,.02),(.70,.10,.16,.09),(.50,.10,.14,.09)):
            pts=[casco(y0+(y1-y0)*i/n,s,f,fu) for i in range(n+1)]
            if f==.50: pts=pts[:int(n*.6)] if proa else pts[int(n*.35):]
            viga(M,pts,an,gr,'jy_costilla' if f<1 else 'jy_deck')
    # cuadernas (costillas)
    y=y0+.45
    while y<y1-.2:
        roto=(y1-y if proa else y-y0)<2.0
        for s in(-1,1):
            top=R.uniform(.55,.95) if roto else (R.choice([1.12,1.0,1.04,1.18]) if R.random()<.75 else 1.0)
            pts=[casco(y,s,min(1,top)*i/9,-.15) for i in range(10)]
            if top>1: pts.append(pts[-1]+V(-s*.02,0,(top-1)*3))
            viga(M,pts,.17,.19,'jy_costilla',arriba=(0,1,0))
        y+=.95
    # quilla y sobrequilla
    n=14; ys=[y0+(y1-y0)*i/n for i in range(n+1)]
    viga(M,[V(0,y,quilla(y)-.14) for y in ys],.32,.36,MAD)
    viga(M,[V(0,y,quilla(y)+.22) for y in ys],.30,.20,MAD)
    # baos y cubierta rota
    y=y0+1.2
    while y<y1-.3:
        zc=cubierta(y); f=ss(quilla(y),borda(y),zc)**.75; w=abs(casco(y,1,.82 if y<5.4 else .80).x)-.05
        if not (-6.6<y<-4.2) and not (2.6<y<4.6): viga(M,[V(-w,y,zc-.14),V(0,y,zc-.06),V(w,y,zc-.14)],.20,.16,MAD)
        else:
            viga(M,[V(-w,y,zc-.14),V(-w*.45,y+.05,zc-.20)],.20,.16,MAD)
            viga(M,[V(w,y,zc-.14),V(w*.6,y-.05,zc-.45)],.20,.16,MAD)
        y+=1.45
    x=-2.8
    while x<2.8:
        y=y0+.3+R.random()*.5
        while y<y1-.4:
            largo=R.uniform(1.1,2.4); b=min(y1-.2,y+largo)
            if y<5.4<b: b=5.38
            ym=(y+b)/2; w=abs(casco(ym,1,.84).x)-.18
            roto=noise.noise(V(x*.55,ym*.38,4))>.02 or (abs(x)<1.1 and (-6.6<ym<-4.2 or 2.4<ym<4.8))
            if abs(x+.17)<w and b-y>.3 and not roto:
                zc=cubierta(ym)+R.uniform(-.015,.02)
                viga(M,[V(x+.17,y,zc),V(x+.17,b,zc+R.uniform(-.02,.02))],.31,.07,CUB)
                col.cara([(x,y,zc),(x+.34,y,zc),(x+.34,b,zc),(x,b,zc)],RO)
            y=max(b+.03,y+.05)
        x+=.345
    # choques de los costados
    n=int((y1-y0)/1.1); fs=[0,.2,.4,.6,.8,1.0]
    for s in(-1,1):
        for i in range(n):
            a,b=y0+(y1-y0)*i/n,y0+(y1-y0)*(i+1)/n
            for f0,f1 in zip(fs,fs[1:]):
                if not hueco((a+b)/2,s,(f0+f1)/2): col.cara([casco(a,s,f0),casco(b,s,f0),casco(b,s,f1),casco(a,s,f1)],RO)

def transforma(M,T,desde_v,desde_f):
    for i in range(desde_v,len(M.v)): M.v[i]=tuple(T@Vector(M.v[i]))

def adornos_casco(M,y0,y1,R,n):
    """corales, esponjas, gorgonias y algas pegados al pecio"""
    for k in range(n):
        y=R.uniform(y0+.4,y1-.6); s=R.choice((-1,1)); t=k%8
        if t in(0,1):
            f=R.uniform(.12,.6)
            if hueco(y,s,f): f=.12
            p=casco(y,s,f,.04); nn=V(s,0,.1)
            incrusta(M,R,[(p,nn)],1.3,1,0,0,ct=110)
        elif t==2: incrusta(M,R,[(casco(y,s,1.0,.0)+V(0,0,.05),V(0,0,1))],1.3,0,1,0,ct=130)
        elif t==3: incrusta(M,R,[(casco(y,s,R.uniform(.5,.95),.02),V(s,0,0))],1.3,0,0,1,ct=130)
        elif t==4: abanico(M,True,k,casco(y,s,1.0)+V(0,0,.02),R.uniform(.55,.95),PI/2+R.uniform(-.4,.4))
        elif t==5: sargazo(M,True,k,casco(y,s,R.uniform(.0,.12),.25),1.0,R.uniform(1.0,2.0))
        elif t==6: hierba(M,True,k,V(s*(W_(y)*.9+.3),y,0),1.4)
        else:
            f=R.uniform(.55,.9)
            if not hueco(y,s,f): bola(M,casco(y,s,f,.03),R.uniform(.14,.32),2,lambda q,z,k_:color_roca(q,z,0,51),CO,(.45,1.3,.8),.35,3,k)

def manchas(M,y0,y1,R,n):
    """costras claras y planas pegadas al casco, la cubierta y la regala"""
    tonos=[(.86,.80,.64),(.82,.58,.66),(.66,.74,.46),(.90,.68,.30),(.70,.56,.78),(.92,.88,.76)]
    def una(p,nn,r,c):
        u,w,nn=marco(nn); L=7; ani=[]; r*=1.15
        for k in range(L):
            a=TAU*k/L+R.uniform(-.3,.3); rr=r*R.uniform(.45,1.25); ani.append(p+u*math.cos(a)*rr+w*math.sin(a)*rr*.7+nn*.004)
        cen=p+nn*R.uniform(.008,.016)
        for k in range(L):
            M.cara([cen,ani[k],ani[(k+1)%L]],CO,suave=True,col=[K(CO,mz(c,(.96,.94,.82),.3)),K(CO,esc(c,.7)),K(CO,esc(c,.7))])
    for k in range(n):
        y=R.uniform(y0+.4,y1-.8); s=R.choice((-1,1)); c=R.choice(tonos); r=R.uniform(.07,.24)
        if k%5==0:
            zc=cubierta(y); x=R.uniform(-.8,.8)*abs(casco(y,1,.8).x)
            if noise.noise(V(x*.55,y*.38,4))<=.02: una(V(x,y,zc+.05),V(0,0,1),r,c)
        elif k%7==0: una(casco(y,s,1.0)+V(0,0,.085),V(0,0,1),r*.5,c)
        else:
            f=R.uniform(.08,.92)
            if hueco(y,s,f): continue
            p=casco(y,s,f,.05); ty=casco(y+.2,s,f)-casco(y-.2,s,f); tf=casco(y,s,min(1,f+.05))-casco(y,s,f-.05)
            nn=ty.cross(tf).normalized()
            if nn.x*s<0: nn=-nn
            una(p+nn*.012,nn,r,c)

def pecio():
    M=Malla('pecio'); col=Malla('pecio_c')
    TP=(Matrix.Translation((-.55,-1.0,-.35))@Matrix.Rotation(rad(9),4,'Z')@Matrix.Translation((0,CORTE[0],0))
        @Matrix.Rotation(rad(3),4,'X')@Matrix.Rotation(rad(-23),4,'Y')@Matrix.Translation((0,-CORTE[0],0)))
    TS=(Matrix.Translation((.35,.45,-.55))@Matrix.Rotation(rad(-6),4,'Z')@Matrix.Translation((0,CORTE[1],0))
        @Matrix.Rotation(rad(-2),4,'X')@Matrix.Rotation(rad(13),4,'Y')@Matrix.Translation((0,-CORTE[1],0)))
    for proa,T,y0,y1 in((True,TP,-11,CORTE[0]),(False,TS,CORTE[1],11)):
        R=random.Random(41 if proa else 42); v0,c0=len(M.v),len(col.v)
        mitad(M,col,y0,y1,proa,R)
        adornos_casco(M,y0,y1,R,44 if proa else 40)
        manchas(M,y0,y1,R,120 if proa else 110)
        for k in range(9):                                 # costras sobre la regala
            y=R.uniform(y0+.5,y1-.8); sd=R.choice((-1,1)); incrusta(M,R,[(casco(y,sd,1.0,.0)+V(0,0,.08),V(0,0,1))],1.25,int(k%3==0),int(k%3==1),int(k%3==2),ct=130)
        if proa:
            roda=[casco(-11,1,i/8) for i in range(9)]
            viga(M,[V(0,p.y-.12*math.sin(i/8*PI),p.z) for i,p in enumerate(roda)]+[V(0,-11.55,borda(-11)+.6)],.28,.34,MAD,arriba=(1,0,0))
            cyl(M,(0,-10.4,borda(-11)-.2),(0,-13.0,borda(-11)+1.0),.20,.07,8,MAD)          # bauprés roto
            cyl(M,(0,-4.6,cubierta(-4.6)-2.2),(.02,-4.55,cubierta(-4.6)+1.15),.30,.27,12,MAD)   # tocón del mástil
            for k in range(7):
                a=TAU*k/7; b=V(.27*math.cos(a),-4.55+.27*math.sin(a),cubierta(-4.6)+1.1)
                M.tubo([b,b+V(R.uniform(-.05,.05),R.uniform(-.05,.05),R.uniform(.15,.55))],[.06,.004],MAD,3,False)
            col.tubo([(0,-4.6,.6),(0,-4.55,cubierta(-4.6)+1.3)],.3,RO,6,False)
        else:
            # espejo de popa con ventanas
            fs=[i/8 for i in range(9)]
            for f0,f1 in zip(fs,fs[1:]):
                a,b,c,d=casco(11,-1,f0),casco(11,1,f0),casco(11,1,f1),casco(11,-1,f1)
                n=8
                for i in range(n):
                    if 5<=(f0*8)<=6 and i in(1,3,4,6): continue
                    q=[a.lerp(b,i/n),a.lerp(b,(i+.94)/n),d.lerp(c,(i+.94)/n),d.lerp(c,i/n)]
                    M.cara(q,MAD); M.cara([p+V(0,-.10,0) for p in q][::-1],MAD)
                    M.cara([q[3],q[2],q[2]+V(0,-.10,0),q[3]+V(0,-.10,0)],MAD)
                col.cara([a,b,c,d],RO)
            viga(M,[V(0,11.12,quilla(11)-.2),V(0,11.2,borda(11)+.25)],.28,.32,MAD,arriba=(1,0,0))
            # mamparo del castillo de popa, con puerta
            w=abs(casco(5.4,1,.8).x)-.12; z0=2.75; z1=4.2; x=-w
            while x<w-.05:
                b=min(w,x+.30)
                if not(-.75<x+.15<.75) and R.random()>.06:
                    viga(M,[V((x+b)/2,5.4,z0),V((x+b)/2,5.4,z1-R.uniform(0,.12))],b-x-.02,.09,MAD,arriba=(0,1,0))
                    col.cara([(x,5.4,z0),(b,5.4,z0),(b,5.4,z1),(x,5.4,z1)],RO)
                x+=.31
            viga(M,[V(-w,5.4,z1),V(w,5.4,z1)],.18,.2,MAD)
            for s in(-1,1):                                        # barandilla de popa
                pts=[]
                y=5.8
                while y<11:
                    p=casco(y,s,1.0); q=p+V(0,0,.75); viga(M,[p,q],.11,.11,MAD,arriba=(0,1,0))
                    if R.random()<.72: pts.append(q)
                    elif len(pts)>1: viga(M,pts,.13,.11,MAD); pts=[]
                    else: pts=[]
                    y+=.75
                if len(pts)>1: viga(M,pts,.13,.11,MAD)
        transforma(M,T,v0,0); transforma(col,T,c0,0)
    # mastil caido: del suelo, por babor, apoyado en la borda de la popa
    R=random.Random(43)
    a=V(-7.6,-1.3,.22); b=TS@V(-2.55,3.0,borda(3.0)+.2); c=a+(b-a)*1.38
    cyl(M,a,c,.29,.17,12,MAD); col.tubo([a,c],.28,RO,6,False)
    d=(c-a).normalized(); l=d.cross(V(0,0,1)).normalized()
    m1=a+(c-a)*.24
    cyl(M,m1-l*2.6+V(0,0,-.05),m1+l*2.4+V(0,0,.1),.10,.07,8,MAD)
    for t in(.20,.56,.60):
        p=a.lerp(c,t); M.tubo([p-d*.07,p+d*.07],[.33-t*.11]*2,'va_hierro',12,False)
    for k in range(9):
        p=a.lerp(c,R.uniform(.05,.95))+V(0,0,.2)
        if k%3==0: bola(M,p,R.uniform(.1,.2),2,lambda q,z,k_:color_roca(q,z,0,53),CO,(1,1,.6),.35,3,k)
        else: incrusta(M,R,[(p,V(0,0,1))],1.1,int(k%3==1),int(k%3==2),0,ct=130)
    for k,(t,l_) in enumerate(((-1.9,1.2),(1.4,1.6),(.3,.9))):      # restos de cabo y algas en la verga
        p=m1+l*t
        M.tubo([p,p+V(.08,.05,-.25),p+V(.20,.02,-.45),V(p.x+.6,p.y+.2,.04)],[.025]*4,'cuerda',4,False)
    # tablas y cuadernas sueltas en el hueco de la rotura y alrededor
    for k in range(26):
        x,y=R.uniform(-4.5,4.5),R.uniform(-2.0,2.0) if k<16 else R.uniform(-9,9)
        if k>=16: x=R.choice((-1,1))*R.uniform(3.6,5.6)
        a_=R.uniform(0,TAU); le=R.uniform(.8,2.4); d=V(math.cos(a_),math.sin(a_),0)*le/2
        p=V(x,y,R.uniform(.02,.14))
        viga(M,[p-d,p+d+V(0,0,R.uniform(-.03,.3))],R.uniform(.18,.3),.07,CUB if k%2 else MAD)
    for x,y,r in((-3.6,-7.5,.55),(3.9,-3.0,.7),(-4.2,5.5,.6),(3.8,8.0,.8),(1.2,.3,.4),(-1.6,-11.2,.6),(.8,11.6,.5)):
        P,F,cv=forma_roca(r*2,r*1.6,r*.8,int(r*100+y)%40,4,1); N=normales_vert(P,F)
        pon_roca(M,[p+V(x,y,0) for p in P],F,[K(RO,color_roca(p+V(x,y,0),n.z,c,61)) for p,n,c in zip(P,N,cv)],4,r)
        hierba(M,True,int(x*7+y)%50,V(x+r,y+.3,0),1.2)
    return M.objeto(),col.objeto()

# ------------------------------------------------------------ cofre
def cofre():
    R=random.Random(15); a,b,h=.45,.27,.34; g=.035
    b_=Malla('cofre'); t=Malla('cofre_tapa')
    random.seed(15)
    hierro=lambda p:K(CO,vivo(mz((.20,.17,.15),(.46,.22,.10),ss(-.1,.3,rui(p,14,2))),p,30,.2))
    def herraje(M,pts,an,gr,arriba):
        P=[V(*p) for p in pts]
        v0=len(M.col); viga(M,P,an,gr,CO,col=(0,0,0),arriba=arriba)
        for i in range(v0,len(M.col)): M.col[i]=[hierro(V(*M.v[k])) for k in M.f[i]]
        M.usa_col=True
    # caja hueca: tablas con su junta
    z=0.03
    for k in range(3):
        zc=z+.05+k*.102
        for s in(-1,1):
            viga(b_,[V(-a,s*(b-g/2),zc),V(a,s*(b-g/2),zc)],g,.098,MAD)
            viga(b_,[V(s*(a-g/2),-b+g,zc),V(s*(a-g/2),b-g,zc)],g,.098,MAD)
    for k in range(5):
        viga(b_,[V(-a+g,-b+g+.046+k*.092,.05),V(a-g,-b+g+.046+k*.092,.05)],.09,.03,MAD)
    for s in(-1,1):
        for x in(-.30,.30):
            herraje(b_,[V(x,s*(b+.006),.025),V(x,s*(b+.006),h)],.06,.012,(0,1,0))
            for zz in(.08,.19,.30): bola(b_,(x,s*(b+.014),zz),.012,1,lambda q,z_,k_:(.50,.34,.18),CO)
        for s2 in(-1,1):
            herraje(b_,[V(s*(a-.012),s2*(b+.004),.02),V(s*(a-.012),s2*(b+.004),h)],.035,.012,(0,1,0))
            herraje(b_,[V(s*(a+.004),s2*(b-.012),.02),V(s*(a+.004),s2*(b-.012),h)],.012,.035,(0,1,0))
            b_.caja((s*a-.05-(0 if s<0 else .0),s2*b-.05,-.005),(s*a+.05 if s<0 else s*a+.0,s2*b+.0 if s2>0 else s2*b+.05,.04),'va_hierro',bisel=.008) if False else None
            bola(b_,(s*(a-.045),s2*(b-.045),.018),.035,1,lambda q,z_,k_:(.24,.17,.12),CO)
        herraje(b_,[V(s*(a+.02),-.09,.22),V(s*(a+.055),-.05,.17),V(s*(a+.055),.05,.17),V(s*(a+.02),.09,.22)],.018,.018,(1,0,0))
    for s in(-1,1):
        herraje(b_,[V(-a,s*(b+.002),h-.012),V(a,s*(b+.002),h-.012)],.012,.03,(0,0,1))
        herraje(b_,[V(s*(a+.002),-b,h-.012),V(s*(a+.002),b,h-.012)],.012,.03,(0,0,1))
    herraje(b_,[V(0,-b-.014,.23),V(0,-b-.014,.335)],.10,.016,(0,1,0))
    bola(b_,(0,-b-.026,.27),.016,1,lambda q,z_,k_:(.05,.04,.03),CO)
    # monton de monedas
    def alto(x,y): return .215+.075*math.exp(-((x-.06)**2/.05+y**2/.015))+.018*noise.noise(V(x*9,y*9,1))
    nx,ny=12,8; P=[];F=[]
    for j in range(ny+1):
        for i in range(nx+1):
            x=(-1+2*i/nx)*(a-g); y=(-1+2*j/ny)*(b-g); P.append(V(x,y,alto(x,y)-.014))
    for j in range(ny):
        for i in range(nx):
            q=j*(nx+1)+i; F.append((q,q+1,q+nx+2,q+nx+1))
    b_.malla(P,F,'laton',suave=False)
    def moneda(p,n,r=.030):
        n=n.normalized(); u=n.orthogonal().normalized(); w=n.cross(u); L=8
        sup=[p+(u*math.cos(TAU*k/L)+w*math.sin(TAU*k/L))*r+n*.004 for k in range(L)]; inf=[q-n*.008 for q in sup]
        b_.cara(sup,'laton')
        for k in range(L): b_.cara([inf[k],inf[(k+1)%L],sup[(k+1)%L],sup[k]],'laton')
    for k in range(125):
        x=R.uniform(-a+g+.03,a-g-.03); y=R.uniform(-b+g+.03,b-g-.03)
        moneda(V(x,y,alto(x,y)+R.uniform(-.008,.008)),V(R.gauss(0,.35),R.gauss(0,.35),1))
    for x,y,z_ in((.60,-.30,.006),(.53,-.40,.006),(-.52,-.36,.006),(.50,.10,.006),(.66,-.22,.012)):
        moneda(V(x,y,z_),V(R.gauss(0,.15),R.gauss(0,.15),1))
    # tapa abombada (la bisagra queda en y=+b, z=h)
    na=7
    def arc(i,r=0): an=PI*i/na; return (-math.cos(an)*(b+r), h+math.sin(an)*(.17+r))
    for i in range(na):
        (y0,z0),(y1,z1)=arc(i+.04),arc(i+.96); (p0,q0),(p1,q1)=arc(i+.04,-g),arc(i+.96,-g)
        for quad,uv in((([(-a,y0,z0),(a,y0,z0),(a,y1,z1),(-a,y1,z1)]),0),(([(-a,p1,q1),(a,p1,q1),(a,p0,q0),(-a,p0,q0)]),1),
                       (([(-a,y1,z1),(a,y1,z1),(a,p1,q1),(-a,p1,q1)]),2),(([(-a,p0,q0),(a,p0,q0),(a,y0,z0),(-a,y0,z0)]),3)):
            t.cara(quad,MAD,uv=[(0,i*.13+uv*.3),(2*a,i*.13+uv*.3),(2*a,i*.13+uv*.3+.11),(0,i*.13+uv*.3+.11)])
    for s in(-1,1):                                        # testeros
        pts=[(s*a,)+arc(i) for i in range(na+1)]
        t.cara(pts if s<0 else pts[::-1],MAD); t.cara([(x-s*g,y,z) for x,y,z in (pts if s>0 else pts[::-1])],MAD)
        herraje(t,[V(s*(a-.012),*arc(i,.012)) for i in range(na+1)],.035,.012,(1,0,0))
    for x in(-.30,.30):
        herraje(t,[V(x,*arc(i,.012)) for i in range(na+1)],.06,.012,(1,0,0))
    for s in(-1,1): herraje(t,[V(-a,s*(b+.004),h+.012),V(a,s*(b+.004),h+.012)],.012,.026,(0,0,1))
    herraje(t,[V(0,-b-.016,h-.035),V(0,-b-.016,h+.055)],.075,.012,(0,1,0))
    ob=b_.objeto(); ot=t.objeto()
    piv=V(0,b,h); ot.data.transform(Matrix.Translation(-piv)); ot.location=piv; ot.parent=ob
    return ob,ot

# ------------------------------------------------------------ ancla
def ancla():
    R=random.Random(16); M=Malla('ancla')
    def ox(p,z=0,t=0):
        k=mz((.20,.15,.13),(.56,.26,.10),ss(-.1,.2,rui(p,6,3))); k=mz(k,(.66,.40,.16),ss(.15,.45,rui(p,11,5))*.8)
        k=mz(k,(.30,.38,.30),ss(.2,.45,rui(p,3,9))*.7); k=mz(k,(.56,.36,.50),ss(.3,.5,rui(p,6,12))*.7)
        return vivo(mz(k,esc(k,.55),ss(.1,-.8,z)),p,26,.22)
    def barra(pts,r,l=10,punta=False):
        tubo(M,pts,r,l,ox,CO,punta,True)
    barra([(0,0,.12+1.66*i/11) for i in range(12)],[.085-.027*i/11 for i in range(12)])
    for p,r in(((0,0,.14),.12),((0,0,1.52),.09),((0,0,1.76),.085)):
        bola(M,p,r,2,lambda q,z,k:ox(q,z),CO,(1,1,.7))
    ring=[(.17*math.sin(TAU*i/16),0,1.93+.17*math.cos(TAU*i/16)) for i in range(17)]
    barra(ring,.033,8)
    barra([(0,-.72,1.50),(0,-.35,1.52),(0,0,1.52),(0,.35,1.52),(0,.72,1.50)],[.04,.055,.064,.055,.04],8)
    for s in(-1,1): bola(M,(0,s*.73,1.50),.065,2,lambda q,z,k:ox(q,z),CO)
    for s in(-1,1):
        brazo=[(0,0,.13),(s*.26,0,.11),(s*.49,0,.19),(s*.66,0,.36),(s*.73,0,.55)]
        barra(brazo,[.10,.085,.07,.058,.035],10)
        c=V(s*.715,0,.52); d=V(s*.24,0,1).normalized(); l=V(d.z,0,-d.x)*s
        for g in(-1,1):                                      # uña en punta
            q=[c-d*.11,c+V(0,.14,0),c+d*.24,c+V(0,-.14,0)]
            q=[p+l*g*.035 for p in q]
            M.cara(q if g*s<0 else q[::-1],CO,col=[K(CO,ox(p)) for p in q])
        borde=[c-d*.11,c+V(0,.14,0),c+d*.24,c+V(0,-.14,0)]
        for i in range(4):
            p0,p1=borde[i],borde[(i+1)%4]; q=[p0+l*.035,p1+l*.035,p1-l*.035,p0-l*.035]
            M.cara(q,CO,col=[K(CO,ox(p))for p in q])
    for i in range(36):                                      # percebes y costras
        z=R.uniform(.25,1.7); a=R.uniform(0,TAU)
        bola(M,(.065*math.cos(a),.065*math.sin(a),z),R.uniform(.015,.035),1,lambda q,zz,k:vivo(R.choice([(.70,.64,.52),(.56,.36,.50),(.42,.46,.28)]),q,30,.15),CO,(1,1,1.3),.3,6,i)
    # tumbada sobre un brazo y el cepo, hundida un poco
    T=Matrix.Rotation(rad(58),4,'Y')@Matrix.Rotation(rad(16),4,'Z')
    pts=[T@V(*p) for p in M.v]
    zs=sorted(p.z for p in pts); z0=zs[int(len(zs)*.012)]; cx=(max(p.x for p in pts)+min(p.x for p in pts))/2
    M.v=[(p.x-cx,p.y,p.z-z0-.02) for p in pts]
    incrusta(M,R,[(V(*M.v[i]),V(0,0,1)) for i in range(0,len(M.v),41) if M.v[i][2]>.25],.7,2,2,0,ct=130)
    return M.objeto()

# ============================================================ montaje
def hecho(nombre,f,*a):
    random.seed(len(nombre)*7); m=Malla(nombre); f(m,*a); return m.objeto()
OBJ={}; COL={}
CORALES=[('coral_cuerno',cuerno),('coral_ciervo',ciervo),('coral_cerebro',cerebro),('coral_abanico',abanico),('coral_tubo',esponjas),
         ('coral_mesa',mesa),('anemona',anemona),('algas',hierba),('alga_larga',sargazo)]
for n,f in CORALES:
    kw={'anemona':{'e':.90}}.get(n,{})
    OBJ[n]=hecho(n,lambda m:f(m,False,**kw)); OBJ[n+'_l1']=hecho(n+'_l1',lambda m:f(m,True,**kw))
    if tris(OBJ[n+'_l1'])>200: decima(OBJ[n+'_l1'],190)
for n,anc,hon,al,sem,obj,bol,inc in(('roca_a',1.0,.85,.68,5,10,3,(.75,2,1,1)),('roca_b',2.2,1.8,1.45,9,13,4,(1.15,3,2,2)),('roca_c',3.6,3.0,2.6,14,17,6,(1.45,4,3,2,1))):
    OBJ[n],OBJ[n+'_l1'],c=roca(n,anc,hon,al,sem,obj,bol,inc)
    if n!='roca_a': COL[n]=c
    else: bpy.data.objects.remove(c)
OBJ['arco'],COL['arco']=arco()
OBJ['estrella']=hecho('estrella',estrella); OBJ['erizo']=hecho('erizo',erizo)
OBJ['pecio'],COL['pecio']=pecio()
OBJ['cofre'],TAPA=cofre(); OBJ['ancla']=ancla()

LISOS=('roca_a','roca_b','roca_c','arco','coral_cerebro','coral_cuerno','coral_mesa','coral_tubo')
for n,o in list(OBJ.items())+[('cofre_tapa',TAPA)]:
    if n.replace('_l1','') in LISOS: suaviza(o)
    else: normales(o)
LIM={'pecio':(0,30000),'arco':(0,14000),'algas':(0,400),'alga_larga':(0,400),'roca_a':(800,3000),'roca_b':(800,5000),'roca_c':(800,7000),'coral_cerebro':(1500,5000),'coral_abanico':(600,2500),'coral_cuerno':(600,2500)}
for n,o in OBJ.items():
    t=tris(o)+(tris(TAPA) if n=='cofre' else 0)
    lo,hi=(80,200) if n.endswith('_l1') else LIM.get(n,(600,1500) if n.startswith(('coral','anemona')) else (0,6000))
    xs=[v.co.x for v in o.data.vertices];ys=[v.co.y for v in o.data.vertices];zs=[v.co.z for v in o.data.vertices]
    print('PIEZA %-18s %6d %s  x %.2f  y %.2f  z %.2f..%.2f'%(n,t,'ok' if lo<=t<=hi else 'FUERA',max(xs)-min(xs),max(ys)-min(ys),min(zs),max(zs)))

ARGS=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
if '--sin-glb' not in ARGS:
    def saca(objs,nombre,**k):
        tmp=os.path.join(GLB,nombre+'.nuevo.glb'); exporta(objs,tmp,**k); os.replace(tmp,os.path.join(GLB,nombre+'.glb'))
    saca(list(OBJ.values())+[TAPA],'arrecife')
    for n,o in OBJ.items(): o.name='_v_'+n
    for n,c in COL.items(): c.name=n; c.data.name=n+'_col'
    saca(list(COL.values()),'arrecife_col',export_normals=False,export_texcoords=False,export_materials='NONE',export_vertex_color='NONE')
    print('COL',{n:tris(c) for n,c in COL.items()})
    for n,c in COL.items(): c.name='_c_'+n
    for n,o in OBJ.items(): o.name=n
for c in COL.values(): c.hide_render=True

# ============================================================ fotos con luz azulada
FOTOS=next((a for a in ARGS if a.startswith('--fotos')),None)
if FOTOS:
    pedidas=FOTOS.split('=')[1].split(',') if '=' in FOTOS else None
    AGUA=(.012,.11,.17)
    def niebla(nt,sh,dens):
        N,L=nt.nodes,nt.links; out=next(x for x in N if x.type=='OUTPUT_MATERIAL')
        cd=N.new('ShaderNodeCameraData'); mr=N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value=2; mr.inputs['From Max'].default_value=dens; mr.inputs['To Max'].default_value=.8
        L.new(cd.outputs['View Distance'],mr.inputs['Value'])
        em=N.new('ShaderNodeEmission'); em.inputs[0].default_value=(*AGUA,1); mx=N.new('ShaderNodeMixShader'); L.new(mr.outputs[0],mx.inputs[0]); L.new(sh,mx.inputs[1]); L.new(em.outputs[0],mx.inputs[2]); L.new(mx.outputs[0],out.inputs[0])
    def prepara(dens):
        for m in bpy.data.materials:
            d=MATS.get(m.name)
            if not d: continue
            nt=m.node_tree; N,L=nt.nodes,nt.links; b=next(x for x in N if x.type=='BSDF_PRINCIPLED')
            if d.get('v'):
                for l in list(b.inputs['Base Color'].links): L.remove(l)
                a=N.new('ShaderNodeVertexColor'); a.layer_name='Color'; x=N.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type='MULTIPLY'; x.inputs[0].default_value=1
                L.new(a.outputs[0],x.inputs[6]); x.inputs[7].default_value=(*lin(d['c']),1); sal=x.outputs[2]
                if d.get('t'):
                    uv=N.new('ShaderNodeUVMap'); mp=N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=[1/d['m']]*3; L.new(uv.outputs[0],mp.inputs[0])
                    i=N.new('ShaderNodeTexImage'); i.image=bpy.data.images.load(os.path.join(RAIZ,'web','tex',d['t']+'.webp'),check_existing=True); L.new(mp.outputs[0],i.inputs[0])
                    g=N.new('ShaderNodeVectorMath'); g.operation='MULTIPLY'; L.new(i.outputs[0],g.inputs[0]); g.inputs[1].default_value=[1/max(.02,e) for e in MEDIAS[d['t']]]
                    y=N.new('ShaderNodeMix'); y.data_type='RGBA'; y.blend_type='MULTIPLY'; y.inputs[0].default_value=1; L.new(sal,y.inputs[6]); L.new(g.outputs[0],y.inputs[7]); sal=y.outputs[2]
                L.new(sal,b.inputs['Base Color'])
            niebla(nt,b.outputs[0],dens)
    S=bpy.context.scene; S.render.engine='CYCLES'; P=bpy.context.preferences.addons['cycles'].preferences; P.compute_device_type='OPTIX'; P.get_devices(); [setattr(d,'use',d.type=='OPTIX') for d in P.devices]
    S.cycles.device='GPU'; S.cycles.samples=24; S.cycles.use_denoising=True
    w=bpy.data.worlds.new('w'); w.use_nodes=True; S.world=w; bg=next(x for x in w.node_tree.nodes if x.type=='BACKGROUND'); bg.inputs[0].default_value=(.10,.40,.55,1); bg.inputs[1].default_value=.9
    lp=w.node_tree.nodes.new('ShaderNodeLightPath'); bg2=w.node_tree.nodes.new('ShaderNodeBackground'); bg2.inputs[0].default_value=(*AGUA,1); mx=w.node_tree.nodes.new('ShaderNodeMixShader'); out=next(x for x in w.node_tree.nodes if x.type=='OUTPUT_WORLD')
    w.node_tree.links.new(lp.outputs['Is Camera Ray'],mx.inputs[0]); w.node_tree.links.new(bg.outputs[0],mx.inputs[1]); w.node_tree.links.new(bg2.outputs[0],mx.inputs[2]); w.node_tree.links.new(mx.outputs[0],out.inputs[0])
    sol=bpy.data.lights.new('sol','SUN'); sol.energy=4.2; sol.color=(.72,.92,1.0); sol.angle=rad(6); so=bpy.data.objects.new('sol',sol); S.collection.objects.link(so); so.rotation_euler=(rad(38),rad(-22),0)
    suelo=Malla('_suelo'); suelo.cara([(-80,-80,-.004),(80,-80,-.004),(80,80,-.004),(-80,80,-.004)],'xh_arena',col=[lin((.95,.90,.74))]*4); su=suelo.objeto()
    prepara(34)
    cam=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cam); S.collection.objects.link(co); S.camera=co
    S.render.image_settings.file_format='JPEG'; S.render.image_settings.quality=90; S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'
    todos=list(OBJ.values())+[TAPA]
    def toma(nombre,ponen,desde,hacia,lente=45,wh=(1600,900),abre=False):
        if pedidas and nombre not in pedidas: return
        for o in todos: o.hide_render=True
        copias=[]
        for n,x,y,g in ponen:
            o=OBJ[n]; q=o.copy(); S.collection.objects.link(q); q.hide_render=False; q.location=(x,y,0); q.rotation_euler=(0,0,g); copias.append(q)
            if n=='cofre':
                t=TAPA.copy(); S.collection.objects.link(t); t.parent=q; t.hide_render=False; copias.append(t)
                if abre: t.rotation_euler=(rad(-105),0,0)
        cam.lens=lente; co.location=desde; co.rotation_euler=(Vector(hacia)-Vector(desde)).to_track_quat('-Z','Y').to_euler()
        S.render.resolution_x,S.render.resolution_y=wh; S.render.filepath=os.path.join(CAPT,'arrecife'+('' if nombre=='hoja' else '-'+nombre)+'.jpg'); bpy.ops.render.render(write_still=True)
        for q in copias: bpy.data.objects.remove(q)
    toma('buzo1',[('coral_cuerno',-1.45,.3,0),('coral_cerebro',.05,0,0),('coral_abanico',1.3,.1,0),('algas',-.7,-.7,0),('anemona',.75,-.75,0)],(0,-3.0,1.5),(0,0,.5),38,(1500,850))
    toma('buzo2',[('coral_ciervo',-1.5,0,0),('coral_mesa',.1,.3,0),('coral_tubo',1.25,-.3,0),('algas',-.6,-.9,0),('alga_larga',2.0,.7,0)],(0,-3.1,1.5),(.1,0,.5),38,(1500,850))
    toma('buzo3',[('roca_a',-2.1,-1.2,0),('roca_b',-.2,0,0),('roca_c',3.2,1.6,.4)],(0,-4.8,1.5),(.5,0,.8),34,(1500,850))
    toma('buzo4',[('arco',0,0,0),('coral_cuerno',-.3,2.6,0),('algas',-1.2,-1.6,0)],(1.3,-7.2,1.5),(-.3,0,2.4),28,(1500,900))
    toma('buzo5',[('pecio',0,0,0)],(10.5,-6.5,1.5),(0,-1.5,1.6),30,(1500,850))
    toma('hoja',[('coral_cuerno',-2.3,.9,0),('coral_ciervo',-.6,1.1,0),('coral_cerebro',1.0,1.0,0),('coral_mesa',2.7,.9,0),
                 ('coral_abanico',-2.2,-.8,0),('coral_tubo',-.9,-.8,0),('anemona',.1,-1.0,0),('algas',.9,-.9,0),('alga_larga',3.9,1.6,0),('estrella',1.7,-1.1,.3),('erizo',2.3,-1.1,0)],(.5,-6.6,3.0),(.5,0,.55),40)
    toma('lejos',[(n+'_l1',x,y,0) for n,x,y in (('coral_cuerno',-2.3,.9),('coral_ciervo',-.6,1.1),('coral_cerebro',1.0,1.0),('coral_mesa',2.7,.9),('coral_abanico',-2.2,-.8),('coral_tubo',-.9,-.8),('anemona',.1,-1.0),('algas',.9,-.9),('alga_larga',3.9,1.6))],(.5,-6.6,3.0),(.5,0,.55),40,(1200,675))
    toma('rocas',[('roca_a',-3.6,-1.2,0),('roca_b',-1.4,0,0),('roca_c',2.6,1.0,0),('roca_a_l1',-3.4,2.2,0),('roca_b_l1',-6.2,2.5,0),('estrella',-2.5,-1.7,0),('erizo',-.2,-1.6,0)],(-.4,-8.4,3.3),(-.2,0,.9),40)
    toma('arco',[('arco',0,0,0),('roca_b',-6.0,.5,1),('coral_abanico',1.2,.2,.2),('coral_cuerno',-1.0,2.8,0),('coral_tubo',3.0,-2.3,0),('algas',-2.6,-2.2,0),('algas',.8,1.2,2)],(2.6,-12.5,2.4),(0,0,2.7),36,(1400,900))
    toma('pecio',[('pecio',0,0,0)],(-23,-17,11),(0,.3,1.6),38)
    toma('pecio2',[('pecio',0,0,0)],(19,-9,6.5),(0,0,1.6),34)
    toma('pecio3',[('pecio',0,0,0)],(.8,-.2,2.2),(-.4,7,2.0),22,(1400,900))
    toma('cofre',[('cofre',-.7,0,-.25),('ancla',.9,.3,0),('estrella',-.1,-.6,0),('erizo',.25,-.55,0),('anemona',-1.45,.1,0)],(0,-3.1,1.55),(.05,0,.38),45,(1400,800),True)
    toma('detalle',[('coral_cerebro',-.75,0,0),('coral_abanico',.65,0,0),('anemona',0,-.65,0)],(0,-2.9,1.4),(0,0,.5),50,(1400,800))
