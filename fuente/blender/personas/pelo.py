"""Pelo por mechones: fondo fino, mechones por capas que se solapan, raya, nacimiento difuminado, patillas y coleta."""
import math,numpy as np
from base import *
from util import uni,mechon,cinta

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
    def fondo_sdf(P):
        x,y,z=P[:,0],P[:,1],P[:,2]
        if estilo=='largo':
            d=craneo(P)-.0035-.004*ss(1.68,1.74,z)
            d=smin(d,elip(P,(0,.034,1.646),(.084,.082,.090)),.024)
            d=smin(d,loft_sdf(P,[(1.478,.086,.022,.064),(1.52,.099,.044,.056),(1.58,.095,.062,.044),(1.66,.078,.070,.028),(1.70,.06,.06,.02)]),.028)
        else:
            lado=ss(.045,.070,np.abs(x))*ss(1.71,1.66,z)
            g=.0028-.0012*lado
            if corto: g=g+.008*ss(1.69,1.745,z)*ss(.06,-.02,y)
            if medio: g=g+.006*ss(1.68,1.73,z)
            if estilo=='coleta': g=g+.004*ss(1.66,1.72,z)
            d=craneo(P)-g
            arr=ss(1.695,1.72,z); ang=np.arctan2(x,y+.02)
            d=d+(.0019*np.sin(y*430+np.abs(x-.030)*300+np.sin(z*120))*arr+.0015*np.sin(ang*44+z*55)*(1-arr))*(estilo!='coleta')
            d=d+.0010*np.sin(np.arctan2(x,z-1.60)*75)*(estilo=='coleta')
        return d
    Vp,Tp=redes(fondo_sdf,(-.12,-.125,1.44 if estilo=='largo' else 1.545),(.12,.150,1.79),.0036 if hd else .008)
    Vp,Tp=reduce(Vp,Tp,(1300 if estilo!='largo' else 1300) if hd else (520 if estilo=='largo' else 340),1)
    def borde(V):
        g=linea(V)+.0055+.0025*np.sin(V[:,0]*900)*np.sin(V[:,1]*700+1)
        if estilo=='largo': g=np.maximum(g,np.where((V[:,1]<-.038)&(np.abs(V[:,0])<.060),1.694-V[:,2],-1))
        if gorra: g=np.maximum(g,fuera_gorra(V)-.006)
        return g
    Vp,Tp=recorta(Vp,Tp,borde)
    pon(Vp,Tp,grad(fondo_sdf,Vp),col=np.tile((.6,.6,.6),(len(Vp),1)))
    # ---------- hacia donde cae cada mechon
    TIE=np.array((0,.100,1.678))
    def flujo(Q):
        x,y,z=Q[:,0],Q[:,1],Q[:,2]; F=np.zeros_like(Q)
        if estilo=='corto':
            lado=np.where(x>.030,1.,-1.); arr=ss(1.695,1.722,z); fr=ss(-.035,-.065,y)*ss(1.69,1.71,z)
            F[:,0]=arr*lado*np.where(x>.030,.55,.95)
            F[:,1]=arr*(.42-.45*fr)+(1-arr)*.55; F[:,2]=arr*(-.20+.55*fr)+(1-arr)*(-.80)
            det=y>.055; F[det]=(0,.1,-1)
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
        for i in range(1,nseg+1):
            t=i/nseg
            d=flujo(q)+J; 
            N_=nor[-1]; d-=N_*np.sum(d*N_,1)[:,None]; d/=np.maximum(nrm(d),1e-6)[:,None]
            F=d if F is None else (F*.35+d*.65)
            paso=(L/nseg)[:,None]
            if estilo=='coleta':
                dist=nrm(TIE-q)[:,None]; paso=np.minimum(paso,dist*.55)
            p=q+F*paso
            alto=(alto0+(alto1-alto0)*math.sin(min(1,t*1.15)*math.pi*.62))*(np.minimum(vol,1.15) if estilo=='largo' else vol)
            p2,N2=pega(f,p,alto)
            if estilo=='largo':
                cae=(p[:,2]<1.482)
                p2[cae]=p[cae]*np.array((.985,.975,1.0))+np.array((0,.001,0)); N2[cae]=nor[-1][cae]
            if rizo:
                lat=np.cross(N2,F); p2=p2+lat*(np.sin(t*7+fase)*rizo*t)[:,None]
            q=p2; cam.append(q); nor.append(N2)
        cam=np.stack(cam,1); nor=np.stack(nor,1)
        perfil=[1.0,1.05,.92,.70,.45,.3][:nseg] if nseg<6 else [1,1,.9,.75,.55,.35]
        if estilo=='largo': perfil=[1.0,1.05,1.0,.95,.82,.65][:nseg]
        W=rg.uniform(.75,1.25,n)*ancho
        for i in range(n):
            P=cam[i]; tip=P[-1]
            if gorra and fuera_gorra(P[:1])[0]>.004: continue
            if estilo=='largo':
                mal=(P[:,1]<-.045)&(P[:,2]<1.685)&(np.abs(P[:,0])<.060)
                if mal[:2].any(): continue
                if mal.any(): P=P.copy(); P[mal,0]=np.sign(P[mal,0]+1e-5)*.062
            V,T,NN=mechon(P,nor[i],[W[i]*perfil[k] for k in range(nseg)],[grueso*(1-.55*k/nseg) for k in range(nseg)])
            cl=rg.uniform(.7,1.0); col=np.ones((len(V),3))*cl
            for k in range(nseg): col[k*3:k*3+3]*=.8+.3*k/nseg
            pon(V,T,NN,col=np.clip(col,0,1))
    base_f=lambda V: linea(V)+.004 if estilo!='largo' else np.maximum(linea(V)+.004,np.where((V[:,1]<-.036)&(np.abs(V[:,0])<.062),1.695-V[:,2],-1))
    def zona(extra): return lambda V: np.maximum(base_f(V),extra(V))
    todo=lambda V:-np.ones(len(V))
    if estilo=='corto':
        k=1. if hd else .24; a=1 if hd else 1.9; s=4 if hd else 3
        capa(int(106*k),.0082*a,lambda R:np.where(R[:,2]<1.69,.022,.034),.0094*a,.0005,.0024,.0017,s,zona(todo),jit=.09,rizo=.0006)
        capa(int(80*k),.0085*a,lambda R:np.full(len(R),.050),.0108*a,.0022,.0062,.0022,s+1,zona(lambda V:1.695-V[:,2]+.6*np.maximum(V[:,1]-.02,0)),jit=.08,rizo=.0008)
        capa(int(30*k),.0075*a,lambda R:np.full(len(R),.044),.0072*a,.0040,.0100,.0022,s+1,zona(lambda V:np.maximum(1.712-V[:,2],V[:,1]+.028)),jit=.08,rizo=.0010)
    elif estilo=='medio':
        k=1. if hd else .185; a=1 if hd else 2.15; s=4 if hd else 3
        capa(int(130*k),.010*a,lambda R:np.full(len(R),.048),.009*a,.001,.005,.0022,s,zona(todo),rizo=.0022)
        capa(int(110*k),.010*a,lambda R:np.full(len(R),.075),.0085*a,.004,.012,.0026,s+1,zona(lambda V:1.66-V[:,2]),jit=.24,rizo=.004)
    elif estilo=='largo':
        k=1. if hd else .18; a=1 if hd else 2.3; s=6 if hd else 4
        hasta=lambda z:(lambda R:np.clip(R[:,2]-z+.035,.06,.30)*1.06)
        capa(int(130*k),.010*a,hasta(1.485),.0185*a,.0008,.0030,.0022,s,zona(todo),jit=.07,rizo=.003)
        capa(int(110*k),.010*a,hasta(1.515),.0165*a,.0030,.0070,.0026,s,zona(lambda V:1.64-V[:,2]),jit=.10,rizo=.004)
        capa(int(70*k),.009*a,lambda R:np.full(len(R),.12),.008*a,.0055,.0120,.0022,s,zona(lambda V:1.705-V[:,2]),jit=.12,rizo=.003)
    else:
        k=1. if hd else .22; a=1 if hd else 2.2; s=3
        capa(int(200*k),.010*a,lambda R:np.full(len(R),.115),.0115*a,.0006,.0042,.0020,s+1,zona(todo),jit=.05)
        capa(int(60*k),.012*a,lambda R:np.full(len(R),.075),.0085*a,.0030,.0085,.0022,s,zona(lambda V:np.maximum(1.66-V[:,2],nrm(V-TIE)*0-1)),jit=.08)
    # ---------- primera fila: mechones que nacen en el borde de delante y tapan el canto del fondo
    if not gorra and estilo!='largo':
        n=(20 if hd else 8)
        ang=np.radians(np.linspace(-62,62,n)+rg.uniform(-3,3,n)); zs=np.linspace(1.75,1.60,200); Q=[]
        for t_ in ang:
            P=np.stack([np.full_like(zs,.074*math.sin(t_)),np.full_like(zs,.01-.074*math.cos(t_)),zs],1)
            P,_=pega(craneo,P,.0008); i=int(np.argmax(linea(P)>-.0028)); Q.append(P[i])
        a=1 if hd else 2.0
        capa(n,0,lambda R:np.full(len(R),.040 if estilo!='coleta' else .07),.0085*a,.0016,.0050 if estilo!='largo' else .006,.0017,4,None,jit=.06,en=np.array(Q))
    # ---------- nacimiento: pelillos finos que rompen el borde
    if not gorra or True:
        n=(150 if hd else 26)
        ang=np.radians(rg.uniform(-112,112,n)); zs=np.linspace(1.74,1.54,240)
        Q=[]
        for t in ang:
            r=.074; x=np.full_like(zs,r*math.sin(t)); y=.01-r*math.cos(t)*np.ones_like(zs); P=np.stack([x,y,zs],1)
            P,_=pega(craneo,P,.0006); g=linea(P); i=int(np.argmax(g>0)); Q.append(P[i]+np.array((0,0,rg.uniform(-.001,.0065))))
        Q,N=pega(craneo,np.array(Q),.0009)
        F=flujo(Q)+rg.uniform(-.45,.45,(n,3))
        F-=N*np.sum(F*N,1)[:,None]; F/=np.maximum(nrm(F),1e-6)[:,None]
        V=[];T=[];NN=[]
        for i in range(n):
            if gorra and fuera_gorra(Q[i:i+1])[0]>0: continue
            w=np.cross(N[i],F[i])*(.00045 if hd else .001); l=rg.uniform(.007,.017); m=len(V)
            tip,_=pega(craneo,(Q[i]+F[i]*l)[None],.0014)
            V+=[Q[i]-w,Q[i]+w,tip[0]]; NN+=[N[i]]*3
            tri=(m,m+1,m+2)
            if np.cross(V[m+1]-V[m],V[m+2]-V[m])@N[i]<0: tri=(m,m+2,m+1)
            T.append(tri)
        if T: pon(np.array(V),np.array(T),np.array(NN),col=np.ones((len(V),3))*.85)
    # ---------- patillas (hombre)
    if estilo in('corto','medio'):
        for s_ in(1,-1):
            n=60 if hd else 14
            y=rg.uniform(-.022,-.002,n); z=rg.uniform(1.618,1.668,n)
            Q,N=pega(craneo,np.stack([np.full(n,s_*.075),y,z],1),.0010)
            for i in range(n):
                F=uni((0,rg.uniform(.05,.35),-1)); F=uni(F-N[i]*(F@N[i])); l=rg.uniform(.007,.012)*(.6+.4*(z[i]-1.618)/.05); w=1 if hd else 2.0
                P=[Q[i],Q[i]+F*l*.55+N[i]*.0004,Q[i]+F*l-N[i]*.0001]
                V,T,NN=mechon(P,[N[i]]*3,[.0017*w,.0012*w],[.0005,.0004]); pon(V,T,NN,col=np.ones((len(V),3))*.9)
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
            V,T,NN=mechon(pts,nn,[W*.55,W,W,W*.85,W*.6,W*.35],[.009,.012,.011,.009,.007,.004])
            pon(V,T,NN,col=np.ones((len(V),3))*rg.uniform(.7,1))
        dirc=uni(bez(P0,P1,P2,P3,.1)-P0); u=uni(np.cross(dirc,(1,0,0))); w_=np.cross(dirc,u); n=14 if hd else 10
        aro=[P0+dirc*.012+(u*math.cos(t)+w_*math.sin(t))*.017 for t in np.linspace(0,2*math.pi,n,endpoint=False)]
        nrmls=[uni(q-(P0+dirc*.012)) for q in aro]
        V,T=cinta(aro,nrmls,[(-.004,0),(0,-.006),(.0045,0),(0,.006)],cerrada=True)
        c.pon(V,T,'tela_granate',peso)
