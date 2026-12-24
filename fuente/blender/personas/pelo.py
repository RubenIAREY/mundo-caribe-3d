"""Pelo en tarjetas: casquete oscuro pegado al craneo, capas de tarjetas curvadas con textura (web/tex/nuevo_pelo),
nacimiento, sienes, patillas y nuca con tarjetas finas, y coleta."""
import math,numpy as np
from base import *
from util import uni,cinta

def craneo(P):
    d=elip(P,(0,.015,1.662),(.0765,.096,.088))
    d=smin(d,elip(P,(0,-.030,1.674),(.064,.056,.050)),.02)
    return smin(d,elip(P,(0,-.012,1.620),(.064,.070,.058)),.025)
def cortina(P):
    """Craneo mas la caida de la melena."""
    d=craneo(P)-.004
    d=smin(d,elip(P,(0,.030,1.648),(.090,.090,.098)),.028)
    return smin(d,loft_sdf(P,[(1.462,.084,.036,.060),(1.50,.102,.050,.056),(1.57,.096,.064,.044),(1.66,.086,.078,.026),(1.70,.070,.07,.02)]),.028)
def grad(f,V,e=.0015):
    g=np.stack([f(V+np.eye(3)[i]*e)-f(V-np.eye(3)[i]*e) for i in range(3)],1)
    return g/np.maximum(nrm(g),1e-12)[:,None]
def pega(f,Q,alto):
    for _ in range(4): Q=Q-grad(f,Q)*(f(Q)-alto)[:,None]
    return Q,grad(f,Q,.004)
def uvcol(k,a,v):
    """a en 0..1 a lo ancho de la columna k; v 1 = raiz."""
    return (k+.03+.94*a)/8, v

def raices(f,n,filtro,rg,z0=1.47):
    V,T=redes(f,(-.12,-.125,z0),(.12,.15,1.79),.006)
    V,T=recorta(V,T,filtro)
    a0,a1,a2=V[T[:,0]],V[T[:,1]],V[T[:,2]]; ac=np.cumsum(nrm(np.cross(a1-a0,a2-a0)))
    k=np.searchsorted(ac,rg.random(n*8)*ac[-1]); r1,r2=rg.random(n*8),rg.random(n*8); m=r1+r2>1; r1[m]=1-r1[m]; r2[m]=1-r2[m]
    cand=a0[k]+(a1[k]-a0[k])*r1[:,None]+(a2[k]-a0[k])*r2[:,None]
    out=[0]; d=np.sum((cand-cand[0])**2,1)          # el punto mas lejano: reparto parejo
    for _ in range(n-1):
        i=int(np.argmax(d)); out.append(i); d=np.minimum(d,np.sum((cand-cand[i])**2,1))
    return cand[out]

def pelo(c):
    estilo=c.p['peinado']; hd=c.hd; rg=np.random.default_rng(c.p['semilla']+5); linea=c.linea; gorra=c.p.get('gorra'); riz=c.p.get('rizado')
    peso=lambda V:[peso1(v) for v in V]
    def peso1(v):
        z=v[2]
        if z>1.56: return {'Head':1.0}
        a=float(ss(1.46,1.56,z)); b=(1-a)*.45
        return {'Head':a+(1-a)*.2,'Neck':(1-a)*.8-b,'Spine2':b} if a<.999 else {'Head':1.0}
    def fuera_gorra(V): return V[:,2]-(1.700-.30*np.clip(V[:,1],-.02,.09))   # >0 queda tapado por la gorra
    largo_=estilo=='largo'; corto=estilo=='corto'; medio=estilo=='medio'; cola=estilo=='coleta'
    f={'corto':craneo,'largo':cortina,'coleta':craneo,'medio':craneo}[estilo]
    def cortinilla(V): return np.interp(np.abs(V[:,0]-.012),[0,.016,.034,.050,.066],[1.712,1.705,1.688,1.662,1.625])
    # ---------- casquete: oscuro, pegado al craneo y retrasado del nacimiento
    def fondo_sdf(P):
        x,y,z=P[:,0],P[:,1],P[:,2]
        if largo_:
            d=craneo(P)-.0035-.004*ss(1.68,1.74,z)
            d=smin(d,elip(P,(0,.034,1.646),(.084,.082,.090)),.024)
            return smin(d,loft_sdf(P,[(1.478,.082,.020,.062),(1.52,.092,.040,.054),(1.58,.090,.058,.043),(1.66,.078,.070,.028),(1.70,.06,.06,.02)]),.028)
        g=np.full(len(P),.0028)
        if corto: g=g+(.008 if not riz else .010)*ss(1.69,1.745,z)*ss(.06,-.03,y)*(1 if not riz else .7+ss(1.66,1.72,z))
        if riz: g=g+.0075*ss(1.66,1.71,z)+.0022*np.sin(x*330)*np.sin(y*300+1)*np.sin(z*310)
        if medio: g=g+.006*ss(1.68,1.73,z)
        if cola: g=g+.003*ss(1.66,1.72,z)
        return craneo(P)-g
    def vol(P): return grad(fondo_sdf,P,.012)
    def sobre(P): return np.minimum(fondo_sdf(P),c.cabeza(P)-.0006)       # las tarjetas no se meten en la piel
    CR=np.array((0,.100,1.678)) if cola else np.array((.008,.050,1.745))
    def uv_cas(V):
        d=V-CR; ang=np.arctan2(d[:,0],d[:,1] if not cola else d[:,2]); r=nrm(d)
        return np.stack(uvcol(0,.5+.47*np.sin(ang*9+.9*np.sin(r*60)),.95-r*1.5),1)
    Vp,Tp=redes(fondo_sdf,(-.12,-.125,1.50 if largo_ else 1.545),(.12,.150,1.79),.0036 if hd else .0058)
    Vp,Tp=reduce(Vp,Tp,1500 if hd else (600 if largo_ else 520),2 if hd else 1)
    def borde(V):
        g=linea(V)+(.011 if not cola else .008)+.0012*np.sin(V[:,0]*500)*np.sin(V[:,1]*400+1)
        if largo_: g=np.maximum(g,np.maximum(1.535-V[:,2],np.where((V[:,1]<-.020)&(np.abs(V[:,0])<.070),cortinilla(V)+.006-V[:,2],-1)))
        if gorra: g=np.maximum(g,fuera_gorra(V)-.006)
        return g
    Vp,Tp=recorta(Vp,Tp,borde); Vp=suaviza_borde(Vp,Tp,4)
    g_=borde(Vp); Vp=Vp-grad(fondo_sdf,Vp)*(.0022*ss(-.008,-.0005,g_))[:,None]   # el canto muere en la piel
    osc=.50+.14*ss(-.03,-.006,g_)*0
    c.pon(Vp,Tp,'pelo',peso,col=np.tile(osc[:,None],(1,3)),normales=vol(Vp),uv=uv_cas(Vp))
    # ---------- tarjetas
    def tarjeta(P,ancho,k,tono,ancho_punta=.75,arco=.16,tres=hd,v1=1.,N=None,alto_n=None):
        n=len(P)-1; propia=N is not None; N=vol(P) if N is None else N; m=3 if tres else 2
        t=np.gradient(P,axis=0); t/=np.maximum(nrm(t),1e-9)[:,None]
        o=N-t*np.sum(N*t,1)[:,None]; o/=np.maximum(nrm(o),1e-9)[:,None]; b=np.cross(o,t)
        s=np.linspace(0,1,n+1); w=ancho*np.interp(s,[0,.2,.6,1],[.8,1,1,ancho_punta])/2
        V=[];U=[];C=[]; esp=rg.random()<.5
        ramp=np.interp(s,[0,.3,1],[.60,.92,1.05])*tono
        for i in range(n+1):
            for j in range(m):
                a=j/(m-1); q=a*2-1; aa=1-a if esp else a
                V.append(P[i]+b[i]*w[i]*q+o[i]*(arco*ancho*(1-q*q) if tres else 0)); U.append(uvcol(k,aa,v1-s[i]*(v1-.004))); C.append(min(1,ramp[i]))
        T=[]
        for i in range(n):
            for j in range(m-1):
                a=i*m+j; T+=[(a,a+1,a+m+1),(a,a+m+1,a+m)]
        V=np.array(V); T=np.array(T); fn=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]])
        dentro=np.einsum('ij,ij->i',fn,o[np.minimum(T.min(1)//m,n)])<0; T[dentro]=T[dentro][:,::-1]
        NN=vol(V) if not propia else np.repeat(N,m,axis=0)
        tv=np.repeat(t,m,axis=0); NN=NN-tv*np.sum(NN*tv,1)[:,None]*.9; NN/=np.maximum(nrm(NN),1e-9)[:,None]   # normal siempre de traves a la hebra
        c.pon(V,T,'pelo',peso,col=np.tile(np.array(C)[:,None],(1,3)),normales=NN,uv=np.array(U))
    TIE=np.array((0,.100,1.678))
    def flujo(Q):
        x,y,z=Q[:,0],Q[:,1],Q[:,2]; F=np.zeros_like(Q)
        if corto:
            v=Q-CR; v/=np.maximum(nrm(v),1e-6)[:,None]
            fr=ss(.01,-.05,y)*ss(1.668,1.71,z)                                     # flequillo levantado y peinado a un lado
            F=v*(1-fr)[:,None]+np.stack([np.where(x>.030,.50,-.85),np.full(len(Q),.35),np.full(len(Q),.25)],1)*fr[:,None]
            det=y>.062; F[det]=(0,.1,-1)
        elif medio:                                                             # peinado hacia atras
            arr=ss(1.68,1.72,z); F[:,0]=np.sign(x-.012)*.16*arr; F[:,1]=1.0; F[:,2]=.15*arr-.55*(1-arr)
            det=y>.05; F[det]=(0,.12,-1)
        elif largo_:
            arr=ss(1.695,1.735,z); lado=np.where(x>.022,1.,-1.)
            F[:,0]=lado*(arr*.95+.04); F[:,1]=np.where(y<-.02,.55,.10); F[:,2]=-1+arr*.75
            cara=(y<-.035)&(z<1.70)&(np.abs(x)<.075); F[cara,0]=np.sign(x[cara]+1e-5)*.9; F[cara,1]=.8
        else:
            F=TIE-Q; F/=np.maximum(nrm(F),1e-6)[:,None]
        return F
    def corta(P):
        """Cuantos puntos del recorrido valen: ni sobre la oreja, ni bajo la gorra, ni colgando por la cara."""
        x,y,z=np.abs(P[:,0]),P[:,1],P[:,2]
        mal=(x>.068)&(y>-.012)&(y<.046)&(z<1.657)&(z>1.57)
        if not largo_: mal|=linea(P)>.007
        else: mal|=(y<-.030)&(z<cortinilla(P)-.004)&(x<.064)
        if gorra: mal|=fuera_gorra(P)>.006
        if cola: mal|=nrm(P-TIE)<.008
        i=np.nonzero(mal)[0]; return len(P) if not len(i) else int(i[0])
    def recorrido(R,largo,nseg,alto0,alto1,jit,rizo):
        n=len(R); R,N=pega(sobre,R,alto0); fase=rg.uniform(0,6.3,n)
        ruido=lambda Q,k:np.sin(Q[:,0]*140+k)*np.sin(Q[:,1]*120+2*k)+np.sin(Q[:,2]*130+3*k)*.6
        J=np.stack([ruido(R,1.7),ruido(R,4.1),ruido(R,2.9)],1)*jit+rg.uniform(-.05,.05,(n,3))
        vo=np.clip(1+.35*ruido(R,5.3)+rg.uniform(-.15,.15,n),.6,1.45)
        L=rg.uniform(.82,1.15,n)*largo(R); cam=[R]; q=R.copy(); Fa=None; Nq=N
        for i in range(1,nseg+1):
            t=i/nseg; d=flujo(q)+J
            d-=Nq*np.sum(d*Nq,1)[:,None]; d/=np.maximum(nrm(d),1e-6)[:,None]
            Fa=d if Fa is None else Fa*.3+d*.7
            p=q+Fa*(L/nseg)[:,None]
            alto=(alto0+(alto1-alto0)*math.sin(min(1,t*1.1)*math.pi*.62))*(np.minimum(vo,1.12) if largo_ else vo)
            p2,Nq=pega(sobre,p,alto)
            if largo_:
                cae=p[:,2]<1.50
                p2[cae]=p[cae]*np.array((.985,.975,1.0))+np.array((0,.001,0))
            if rizo: p2=p2+np.cross(Nq,Fa)*(np.sin(t*7+fase)*rizo*t)[:,None]
            q=p2; cam.append(q)
        return np.stack(cam,1)
    def pone(cam,ancho,cols,tonos=(.78,.98),**kw):
        nseg=cam.shape[1]-1
        for P in cam:
            if largo_:
                mal=(P[:,1]<-.030)&(P[:,2]<cortinilla(P)-.004)&(np.abs(P[:,0])<.064)
                if mal[:2].any(): continue
                if mal.any(): P=P.copy(); P[mal,0]=np.sign(P[mal,0]+1e-5)*.064
            else:
                m=corta(P)
                if m<2: continue
                if m<len(P):
                    ac=np.concatenate([[0],np.cumsum(nrm(np.diff(P[:m],axis=0)))])
                    if ac[-1]<.008: continue
                    P=np.stack([np.interp(np.linspace(0,ac[-1],nseg+1),ac,P[:m,k]) for k in range(3)],1)
            tarjeta(P,ancho*rg.uniform(.8,1.2),int(rg.choice(cols)),rg.uniform(*tonos),**kw)
    base_f=lambda V: linea(V)+.010 if not largo_ else np.maximum(linea(V)+.008,np.where((V[:,1]<-.036)&(np.abs(V[:,0])<.062),1.700-V[:,2],-1))
    def capa(n,largo,ancho,cols,alto0,alto1,nseg,filtro=None,jit=.12,rizo=0,z0=1.47,**kw):
        fil=base_f if filtro is None else (lambda V:np.maximum(base_f(V),filtro(V)))
        if gorra: fil_=fil; fil=lambda V:np.maximum(fil_(V),fuera_gorra(V))
        R=raices(f,n,fil,rg,z0)
        pone(recorrido(R,largo,nseg,alto0,alto1,jit,rizo),ancho,cols,**kw)
    k_=lambda v:(lambda R:np.full(len(R),v))
    if corto and not riz:
        lado=lambda R:np.where(R[:,2]<1.68,.020,.034)
        if hd:
            capa(130,lado,.017,[1,2,6],.0010,.0030,4)
            capa(110,k_(.048),.018,[1,2,6],.0024,.0075,5,lambda V:1.685-V[:,2]+.6*np.maximum(V[:,1]-.02,0),rizo=.001)
            capa(70,k_(.050),.016,[2,3,6],.0045,.0125,5,lambda V:np.maximum(1.708-V[:,2],V[:,1]+.020),jit=.14,rizo=.0018)
        else:
            capa(48,lado,.026,[1,2,6],.0012,.0032,3)
            capa(44,k_(.052),.028,[1,2,6],.0028,.0080,3,lambda V:1.690-V[:,2]+.6*np.maximum(V[:,1]-.02,0))
    elif riz:
        capa(100,k_(.032),.013,[5],.0010,.0035,3,jit=.6,rizo=.003,tonos=(.82,.9),arco=.1)
        capa(65,k_(.034),.012,[5,3],.0028,.0062,3,lambda V:1.680-V[:,2],jit=.8,rizo=.004,tonos=(.85,.95))
    elif medio:
        capa(60,k_(.060),.029,[1,2],.0010,.0055,4)
        capa(50,k_(.088),.030,[2,7,1],.0035,.0115,5,lambda V:1.655-V[:,2],jit=.08,rizo=.0025)
        capa(22,k_(.075),.022,[3,7],.0070,.0165,4,lambda V:1.70-V[:,2],jit=.16,rizo=.004)
    elif largo_:
        hasta=lambda z:(lambda R:np.clip(R[:,2]-z+.035,.06,.30)*1.06)
        capa(52,hasta(1.490),.036,[1,2],.0008,.0035,6,jit=.06,rizo=.004,arco=.10)
        capa(44,hasta(1.480),.032,[7,2,1],.0035,.0085,6,lambda V:1.64-V[:,2],jit=.09,rizo=.0065,ancho_punta=.85)
        capa(24,hasta(1.510),.024,[7,3],.0065,.0125,5,lambda V:1.69-V[:,2],jit=.12,rizo=.007)
        # lados y nuca: cortina por dentro, de oreja a oreja por detras
        for a in np.linspace(-100,100,22):
            a_=math.radians(a); s=np.linspace(0,1,6)
            P=np.stack([np.sin(a_)*(.082+.012*np.sin(s*math.pi)+.004*np.sin(s*11+a)),.026+np.cos(a_)*(.070+.010*np.sin(s*math.pi)),1.650-.170*s-.010*s*s],1)
            tarjeta(P,.038,int(rg.choice([1,2,7])),rg.uniform(.65,.82),tres=False,v1=.9)
    else:
        if hd: n1,n2=170,90
        else: n1,n2=56,34
        capa(n1,k_(.095),.022 if hd else .032,[1,2,6],.0008,.0042,4,jit=.05)
        capa(n2,k_(.060),.018 if hd else .028,[2,3,1],.0030,.0080,4,lambda V:1.66-V[:,2],jit=.09,rizo=.001)
    # ---------- nacimiento, sienes y nuca: tarjetas finas que rompen el borde
    def por_linea(angs,sube):
        zs=np.linspace(1.75,1.54,260); Q=[]
        for t in np.radians(angs):
            P=np.stack([np.full_like(zs,.074*math.sin(t)),.01-.074*math.cos(t)*np.ones_like(zs),zs],1)
            P,_=pega(craneo,P,.0006); i=int(np.argmax(linea(P)>0)); Q.append(P[i]+np.array((0,0,rg.uniform(*sube))))
        return np.array(Q)
    def filo(angs,sube,largo,ancho,dirf=None,cols=(4,),tono=(.8,.95),alto=(.0006,.0022)):
        Q=por_linea(angs,sube)
        if largo_: Q=Q[~((Q[:,1]<-.030)&(Q[:,2]<cortinilla(Q)-.006))]
        if gorra: Q=Q[fuera_gorra(Q)<-.004]
        if not len(Q): return
        Q,N=pega(sobre,Q,alto[0]); F=(flujo(Q) if dirf is None else np.tile(dirf,(len(Q),1)))+rg.uniform(-.18,.18,(len(Q),3))
        F-=N*np.sum(F*N,1)[:,None]; F/=np.maximum(nrm(F),1e-6)[:,None]
        L=rg.uniform(*largo,len(Q)); cam=[Q]
        for i in (1,2,3):
            p,_=pega(sobre,Q+F*(L*i/3)[:,None],alto[0]+(alto[1]-alto[0])*i/3); cam.append(p)
        for P in np.stack(cam,1): tarjeta(P,ancho*rg.uniform(.8,1.2),int(rg.choice(cols)),rg.uniform(*tono),tres=False,ancho_punta=.6)
    frente=np.linspace(-58,58,30 if hd else 15)
    filo(frente+rg.uniform(-2,2,len(frente)),(-.0035,.0005),(.014,.026),.012 if hd else .019)
    filo(frente+rg.uniform(-2,2,len(frente)),(.002,.008),(.022,.040),.013 if hd else .022,cols=(4,3),alto=(.001,.0045))
    lados=np.concatenate([np.linspace(58,150,18 if hd else 9),-np.linspace(58,150,18 if hd else 9)])
    if not largo_:
        filo(lados+rg.uniform(-2,2,len(lados)),(.003,.009),(.012,.022),.009 if hd else .012)
        nuca=np.linspace(128,232,28 if hd else 14)
        filo(nuca,(.005,.016),(.016,.030),.010 if hd else .014,dirf=(0,0,-1) if not cola else None)
    # patillas: pelo corto pegado delante de la oreja
    if not largo_:
        for s in (1,-1):
            n=14 if hd else 6
            z=np.linspace(1.668,1.634 if not cola else 1.650,n)+rg.uniform(-.002,.002,n)
            y=np.where(np.arange(n)%2,-.018,-.008)+rg.uniform(-.002,.002,n)
            Q=np.stack([np.full(n,s*.075),y,z],1); Q,N=pega(sobre,Q,.0006)
            F=np.tile((0,.12,-1.),(n,1)); F-=N*np.sum(F*N,1)[:,None]; F/=nrm(F)[:,None]
            cam=[Q]
            for i in (1,2): cam.append(pega(sobre,Q+F*(.008*i),.0006+.0004*i)[0])
            for P in np.stack(cam,1): tarjeta(P,.008 if hd else .011,4,rg.uniform(.8,.95),tres=False,ancho_punta=.6,N=None)
    # ---------- coleta: goma y manojo que cae
    if cola:
        def bez(a,b,cc,d,t): return (1-t)**3*a+3*(1-t)**2*t*b+3*(1-t)*t*t*cc+t**3*d
        P0=TIE+np.array((0,-.006,0)); P1=TIE+np.array((0,.062,.022)); P2=np.array((0,.158,1.575)); P3=np.array((0,.112,1.445))
        nt=60 if hd else 26
        for i in range(nt):
            a=2*math.pi*i/13*5+rg.uniform(-.2,.2); r=.25+.75*(i%3)/2
            off=np.array((math.cos(a),math.sin(a)*.6,math.sin(a)*.8)); lg=rg.uniform(.80,1.08); pts=[];nn=[]
            for k in range(7):
                t=k/6*lg; ab=.008+.024*math.sin(min(1,t*1.25)*math.pi*.75)
                pts.append(bez(P0,P1,P2,P3,t)+off*ab*r+np.array((math.sin(t*9+a)*.004*t,0,0))); nn.append(uni(off+np.array((0,.35,0))))
            tarjeta(np.array(pts),(.020 if hd else .030)*rg.uniform(.8,1.2),int(rg.choice([1,2,7,6] if i%3<2 else [3,7])),rg.uniform(.7,.95),tres=hd,N=np.array(nn),ancho_punta=.55)
        dirc=uni(bez(P0,P1,P2,P3,.1)-P0); u=uni(np.cross(dirc,(1,0,0))); w_=np.cross(dirc,u); n=14 if hd else 10
        aro=[P0+dirc*.012+(u*math.cos(t)+w_*math.sin(t))*.015 for t in np.linspace(0,2*math.pi,n,endpoint=False)]
        nrmls=[uni(q-(P0+dirc*.012)) for q in aro]
        V,T=cinta(aro,nrmls,[(-.004,0),(0,-.006),(.0045,0),(0,.006)],cerrada=True)
        c.pon(V,T,'tela_granate',peso)
