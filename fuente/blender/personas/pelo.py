"""Pelo por mechones: fondo fino, mechones por capas que se solapan, raya, nacimiento difuminado, patillas y coleta."""
import math,numpy as np
from base import *
from util import uni,mechon,cinta,mechon_fino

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
    return Q,grad(f,Q,.003)

def raices(c,f,n,dmin,filtro,rg,z0=1.47):
    V,T=redes(f,(-.12,-.125,z0),(.12,.15,1.79),.006)
    V,T=recorta(V,T,filtro)
    a0,a1,a2=V[T[:,0]],V[T[:,1]],V[T[:,2]]; ac=np.cumsum(nrm(np.cross(a1-a0,a2-a0)))
    k=np.searchsorted(ac,rg.random(n*8)*ac[-1]); r1,r2=rg.random(n*8),rg.random(n*8); m=r1+r2>1; r1[m]=1-r1[m]; r2[m]=1-r2[m]
    cand=a0[k]+(a1[k]-a0[k])*r1[:,None]+(a2[k]-a0[k])*r2[:,None]; out=np.zeros((n,3)); m=0; cerca=np.full(len(cand),1e9)
    for d in (dmin,dmin*.75,dmin*.5,0):
        i=0
        while m<n:
            libres=np.nonzero(cerca[i:]>d*d)[0]
            if not len(libres): break
            i+=libres[0]; out[m]=cand[i]; m+=1; cerca=np.minimum(cerca,np.sum((cand-cand[i])**2,1))
    return out[:m]

def pelo(c):
    estilo=c.p['peinado']; hd=c.hd; rg=np.random.default_rng(c.p['semilla']+5); linea=c.linea; gorra=c.p.get('gorra')
    peso=lambda V:[peso1(v) for v in V]
    def peso1(v):
        z=v[2]
        if z>1.56: return {'Head':1.0}
        a=float(ss(1.46,1.56,z)); b=(1-a)*.45
        return {'Head':a+(1-a)*.2,'Neck':(1-a)*.8-b,'Spine2':b} if a<.999 else {'Head':1.0}
    def fuera_gorra(V): return V[:,2]-(1.700-.30*np.clip(V[:,1],-.02,.09))   # >0 queda tapado por la gorra
    def pon(V,T,NN=None,col=None,m='pelo'):
        c.pon(V,T,m,peso,col=col,normales=NN)
    f={'corto':craneo,'largo':cortina,'coleta':craneo,'medio':craneo}[estilo]
    corto=estilo=='corto'; medio=estilo=='medio'
    # ---------- fondo: casco fino por dentro de los mechones, con el borde retrasado
    def cortinilla(V): return np.interp(np.abs(V[:,0]-.012),[0,.016,.034,.050,.066],[1.712,1.705,1.688,1.662,1.625])
    def suave_n(V): return grad(fondo_sdf,V,.006)
    def fondo_sdf(P):
        x,y,z=P[:,0],P[:,1],P[:,2]
        if estilo=='largo':
            d=craneo(P)-.0035-.004*ss(1.68,1.74,z)
            d=smin(d,elip(P,(0,.034,1.646),(.084,.082,.090)),.024)
            d=smin(d,loft_sdf(P,[(1.478,.086,.022,.064),(1.52,.099,.044,.056),(1.58,.095,.062,.044),(1.66,.078,.070,.028),(1.70,.06,.06,.02)]),.028)
        else:
            lado=ss(.045,.070,np.abs(x))*ss(1.71,1.66,z)
            g=.0032-.0009*lado
            if corto: g=g+.0075*ss(1.69,1.745,z)*ss(.06,-.03,y)*(1+.25*np.sin(x*70+1.3))
            if medio: g=g+.006*ss(1.68,1.73,z)
            if estilo=='coleta': g=g+.004*ss(1.66,1.72,z)
            d=craneo(P)-g
            # guedejas anchas en remolino desde la coronilla; las hebras las pone el material
            ang=np.arctan2(x-.008,y-.050); r=np.sqrt((x-.008)**2+(y-.050)**2+(z-1.740)**2)
            d=d+(.0020*np.sin(ang*(11 if estilo!='coleta' else 15)+r*75)+.0009*np.sin(ang*23-r*140+1.7))*ss(.012,.040,r)*(1-lado)
        return d
    Vp,Tp=redes(fondo_sdf,(-.12,-.125,1.44 if estilo=='largo' else 1.545),(.12,.150,1.79),.0036 if hd else .0058)
    Vp,Tp=reduce(Vp,Tp,1500 if hd else (640 if estilo=='largo' else 540),2 if hd else 1)
    def borde(V):
        a_=np.arctan2(V[:,0],-(V[:,1]-.01)); g=linea(V)+.0062+.0042*(np.abs(np.sin(a_*23+np.sin(a_*7)*2))-.5)+.0014*np.sin(V[:,0]*900)*np.sin(V[:,1]*700+1)
        if estilo=='largo': g=np.maximum(g,np.where((V[:,1]<-.030)&(np.abs(V[:,0])<.066),cortinilla(V)-V[:,2],-1))
        if gorra: g=np.maximum(g,fuera_gorra(V)-.006)
        return g
    Vp,Tp=recorta(Vp,Tp,borde); Vp=suaviza_borde(Vp,Tp,3)
    g_=borde(Vp); Vp=Vp-grad(fondo_sdf,Vp)*(.0022*ss(-.010,-.001,g_))[:,None]   # el canto muere en la piel
    pon(Vp,Tp,suave_n(Vp),col=np.tile((.86,.86,.86),(len(Vp),1)))
    # ---------- hacia donde cae cada mechon
    TIE=np.array((0,.100,1.678))
    def flujo(Q):
        x,y,z=Q[:,0],Q[:,1],Q[:,2]; F=np.zeros_like(Q)
        if estilo=='corto':
            CR=np.array((.008,.050,1.745)); v=Q-CR; v/=np.maximum(nrm(v),1e-6)[:,None]
            fr=ss(-.005,-.055,y)*ss(1.68,1.715,z)                                     # flequillo peinado hacia un lado
            F=v*(1-fr)[:,None]+np.stack([np.where(x>.030,.55,-.90),np.full(len(Q),.10),np.full(len(Q),.30)],1)*fr[:,None]
            det=y>.062; F[det]=(0,.1,-1)
        elif estilo=='medio':
            arr=ss(1.69,1.73,z); F[:,0]=arr*np.where(x>.018,.6,-.7); F[:,1]=arr*.35+(1-arr)*.35; F[:,2]=-.3-.7*(1-arr)
            det=y>.05; F[det]=(0,.05,-1)
        elif estilo=='largo':
            arr=ss(1.695,1.735,z); lado=np.where(x>.022,1.,-1.)
            F[:,0]=lado*(arr*.95+.04); F[:,1]=np.where(y<-.02,.55,.10); F[:,2]=-1+arr*.75
            cara=(y<-.035)&(z<1.70)&(np.abs(x)<.075); F[cara,0]=np.sign(x[cara]+1e-5)*.9; F[cara,1]=.8
        else:
            F=TIE-Q; F/=np.maximum(nrm(F),1e-6)[:,None]
        return F
    # ---------- mechones por capas
    def capa(n,dmin,largo,ancho,alto0,alto1,grueso,nseg,filtro,jit=.14,z0=1.47,rizo=0,en=None):
        R=raices(c,f,n,dmin,filtro,rg,z0) if en is None else en; n=len(R)
        if not n: return
        R,N=pega(f,R,.0012)
        L=rg.uniform(.75,1.2,n)*largo(R); fase=rg.uniform(0,6.3,n)
        # guedejas: los mechones vecinos comparten direccion y volumen
        ruido=lambda Q,k:np.sin(Q[:,0]*140+k)*np.sin(Q[:,1]*120+2*k)+np.sin(Q[:,2]*130+3*k)*.6
        J=np.stack([ruido(R,1.7),ruido(R,4.1),ruido(R,2.9)],1)*jit+rg.uniform(-.05,.05,(n,3))
        vol=np.clip(1+.40*ruido(R,5.3)+rg.uniform(-.15,.15,n),.5,1.6)
        cam=[R]; nor=[N]; q=R.copy(); F=None
        giro=.45*np.sin(R[:,0]*75+R[:,1]*55+R[:,2]*40)+rg.uniform(-.22,.22,n); suelta=rg.uniform(0,1,n)**3
        for i in range(1,nseg+1):
            t=i/nseg
            d=flujo(q)+J
            N_=nor[-1]; d-=N_*np.sum(d*N_,1)[:,None]; d/=np.maximum(nrm(d),1e-6)[:,None]
            d=d*np.cos(giro*t)[:,None]+np.cross(N_,d)*np.sin(giro*t)[:,None]
            F=d if F is None else (F*.30+d*.70)
            paso=(L/nseg)[:,None]
            if estilo=='coleta':
                dist=nrm(TIE-q)[:,None]; paso=np.minimum(paso,dist*.55)
            p=q+F*paso
            alto=(alto0+(alto1-alto0)*math.sin(min(1,t*1.1)*math.pi*.62))*(np.minimum(vol,1.15) if estilo=='largo' else vol)
            if i==nseg: alto=alto+suelta*(.0035 if estilo!='largo' else .002)
            p2,N2=pega(f,p,alto)
            if estilo=='largo':
                cae=(p[:,2]<1.482)
                p2[cae]=p[cae]*np.array((.985,.975,1.0))+np.array((0,.001,0)); N2[cae]=nor[-1][cae]
            if rizo:
                lat=np.cross(N2,F); p2=p2+lat*(np.sin(t*6+fase)*rizo*t)[:,None]
            q=p2; cam.append(q); nor.append(N2)
        cam=np.stack(cam,1); nor=np.stack(nor,1)
        perfil=[.45,1.0,.85,.6,.4,.3][:nseg] if nseg<6 else [.5,1,.95,.8,.55,.35]
        if estilo=='largo': perfil=[.5,1.0,1.0,.9,.75,.55][:nseg]
        W=rg.uniform(.6,1.35,n)*ancho
        for i in range(n):
            P=cam[i]
            if gorra and fuera_gorra(P[:1])[0]>.004: continue
            if not hd and estilo in('corto','medio') and P[0,2]<1.672 and abs(P[0,0])>.058 and P[0,1]<.02: continue
            if estilo=='largo':
                mal=(P[:,1]<-.030)&(P[:,2]<cortinilla(P)-.004)&(np.abs(P[:,0])<.064)
                if mal[:2].any(): continue
                if mal.any(): P=P.copy(); P[mal,0]=np.sign(P[mal,0]+1e-5)*.064
            V,T=mechon_fino(P,nor[i],[W[i]*perfil[k] for k in range(nseg)],[grueso*(1-.5*k/nseg) for k in range(nseg)])
            cl=rg.uniform(.80,1.0); col=np.ones((len(V),3))*cl
            for k in range(nseg): col[k*3:k*3+3]*=.9+.1*k/nseg
            pon(V,T,suave_n(V),col=np.clip(col,0,1))
    base_f=lambda V: linea(V)+.006 if estilo!='largo' else np.maximum(linea(V)+.004,np.where((V[:,1]<-.036)&(np.abs(V[:,0])<.062),1.695-V[:,2],-1))
    def zona(extra): return lambda V: np.maximum(base_f(V),extra(V))
    todo=lambda V:-np.ones(len(V))
    if estilo=='corto':
        if hd:
            capa(150,.0068,lambda R:np.where(R[:,2]<1.69,.018,.030),.0052,.0004,.0022,.0010,4,zona(todo),jit=.10,rizo=.0007)
            capa(140,.0064,lambda R:np.full(len(R),.046),.0055,.0020,.0056,.0012,4,zona(lambda V:1.690-V[:,2]+.6*np.maximum(V[:,1]-.02,0)),jit=.10,rizo=.0012)
            capa(75,.0060,lambda R:np.full(len(R),.042),.0042,.0036,.0092,.0011,4,zona(lambda V:np.maximum(1.708-V[:,2],V[:,1]+.030)),jit=.12,rizo=.0016)
        else:
            capa(38,.015,lambda R:np.where(R[:,2]<1.69,.024,.036),.0125,.0006,.0024,.0014,3,zona(todo),jit=.09,rizo=.0007)
            capa(42,.012,lambda R:np.full(len(R),.050),.0120,.0022,.0064,.0018,4,zona(lambda V:1.695-V[:,2]+.6*np.maximum(V[:,1]-.02,0)),jit=.10,rizo=.0012)
    elif estilo=='medio':
        k=1. if hd else .19; a=1 if hd else 1.6; s=4 if hd else 3
        capa(int(150*k),.009*a,lambda R:np.full(len(R),.048),.0060*a,.001,.005,.0014,s,zona(todo),rizo=.0022)
        capa(int(130*k),.009*a,lambda R:np.full(len(R),.075),.0055*a,.004,.012,.0016,s+1 if hd else 4,zona(lambda V:1.66-V[:,2]),jit=.24,rizo=.004)
    elif estilo=='largo':
        k=1. if hd else .23; a=1 if hd else 1.6; s=6 if hd else 5
        hasta=lambda z:(lambda R:np.clip(R[:,2]-z+.035,.06,.30)*1.06)
        capa(int(130*k),.010*a,hasta(1.485),.0125*a,.0008,.0030,.0016,s,zona(todo),jit=.08,rizo=.004)
        capa(int(110*k),.010*a,hasta(1.515),.0100*a,.0030,.0068,.0018,s,zona(lambda V:1.64-V[:,2]),jit=.12,rizo=.005)
        capa(int(70*k),.009*a,lambda R:np.full(len(R),.12),.0055*a,.0052,.0105,.0014,4,zona(lambda V:1.705-V[:,2]),jit=.14,rizo=.004)
    else:
        k=1. if hd else .24; a=1 if hd else 1.6; s=3
        capa(int(200*k),.010*a,lambda R:np.full(len(R),.115),.0080*a,.0006,.0040,.0014,s+1,zona(todo),jit=.07,rizo=.0012)
        capa(int(90*k),.010*a,lambda R:np.full(len(R),.070),.0055*a,.0028,.0078,.0014,s+1,zona(lambda V:1.66-V[:,2]),jit=.12,rizo=.0018)
    # ---------- primera fila: mechones que nacen en el borde de delante y tapan el canto del fondo
    if not gorra and estilo!='largo':
        n=(40 if hd else 14)
        ang=np.radians(np.linspace(-60,60,n)+rg.uniform(-3,3,n)); zs=np.linspace(1.75,1.60,200); Q=[]
        for t_ in ang:
            P=np.stack([np.full_like(zs,.074*math.sin(t_)),np.full_like(zs,.01-.074*math.cos(t_)),zs],1)
            P,_=pega(craneo,P,.0008); i=int(np.argmax(linea(P)>-rg.uniform(.002,.007))); Q.append(P[i])
        a=1 if hd else 1.7
        capa(n,0,lambda R:np.full(len(R),.034 if estilo!='coleta' else .065),.0046*a,.0010,.0048,.0010,4,None,jit=.12,en=np.array(Q))
    # ---------- nacimiento: pelillos sueltos que rompen el borde (tambien en las patillas)
    n=(520 if hd else 100)
    ang=np.radians(rg.uniform(-118,118,n) if estilo!='largo' else rg.uniform(-70,70,n)); zs=np.linspace(1.74,1.54,240)
    Q=[]
    for t in ang:
        r=.074; x=np.full_like(zs,r*math.sin(t)); y=.01-r*math.cos(t)*np.ones_like(zs); P=np.stack([x,y,zs],1)
        P,_=pega(craneo,P,.0006); g=linea(P); i=int(np.argmax(g>0)); Q.append(P[i]+np.array((0,0,rg.uniform(-.0035,.0075))))
    Q,N=pega(craneo,np.array(Q),.0008)
    F=flujo(Q)+rg.uniform(-.5,.5,(n,3))
    lado=np.abs(Q[:,0])>.055; F[lado&(Q[:,2]<1.672)]=np.array((0,.25,-1))
    F-=N*np.sum(F*N,1)[:,None]; F/=np.maximum(nrm(F),1e-6)[:,None]
    V=[];T=[]
    for i in range(n):
        if gorra and fuera_gorra(Q[i:i+1])[0]>0: continue
        if estilo=='largo' and Q[i,1]<-.030 and Q[i,2]<cortinilla(Q[i:i+1])[0]-.006: continue
        w=np.cross(N[i],F[i])*(.00030 if hd else .00055); l=rg.uniform(.005,.013); m=len(V)
        tip,_=pega(craneo,(Q[i]+F[i]*l)[None],.0012)
        V+=[Q[i]-w,Q[i]+w,tip[0]]
        tri=(m,m+1,m+2)
        if np.cross(V[m+1]-V[m],V[m+2]-V[m])@N[i]<0: tri=(m,m+2,m+1)
        T.append(tri)
    if T: V=np.array(V); pon(V,np.array(T),grad(craneo,V,.006),col=np.ones((len(V),3))*.9)
    # ---------- coleta: goma y manojo que cae
    if estilo=='coleta':
        def bez(a,b,cc,d,t): return (1-t)**3*a+3*(1-t)**2*t*b+3*(1-t)*t*t*cc+t**3*d
        P0=TIE+np.array((0,-.006,0)); P1=TIE+np.array((0,.062,.022)); P2=np.array((0,.158,1.575)); P3=np.array((0,.112,1.445))
        nt=34 if hd else 14
        for i in range(nt):
            a=2*math.pi*i/nt*(3 if i%2 else 1)+rg.uniform(-.2,.2); r=rg.uniform(.25,1.0)
            off=np.array((math.cos(a),math.sin(a)*.6,math.sin(a)*.8))
            largo=rg.uniform(.82,1.06); pts=[];nn=[]
            for k in range(7):
                t=k/6*largo; ab=.009+.026*math.sin(min(1,t*1.25)*math.pi*.75)
                pts.append(bez(P0,P1,P2,P3,t)+off*ab*r+np.array((math.sin(t*9+a)*.004*t,0,0))); nn.append(uni(off+np.array((0,.35,0))))
            W=.016 if hd else .034
            V,T,NN=mechon(pts,nn,[W*.45,W*.8,W*.8,W*.68,W*.48,W*.28],[.007,.010,.009,.007,.005,.003])
            pon(V,T,NN,col=np.ones((len(V),3))*rg.uniform(.7,1))
        dirc=uni(bez(P0,P1,P2,P3,.1)-P0); u=uni(np.cross(dirc,(1,0,0))); w_=np.cross(dirc,u); n=14 if hd else 10
        aro=[P0+dirc*.012+(u*math.cos(t)+w_*math.sin(t))*.017 for t in np.linspace(0,2*math.pi,n,endpoint=False)]
        nrmls=[uni(q-(P0+dirc*.012)) for q in aro]
        V,T=cinta(aro,nrmls,[(-.004,0),(0,-.006),(.0045,0),(0,.006)],cerrada=True)
        c.pon(V,T,'tela_granate',peso)
