"""Ropa: camiseta, camisa de uniforme, chaleco, panuelo, bermudas, pantalon largo, vestido, cinturon, gorra y gafas."""
import math,numpy as np
from base import *
from util import uni,cinta,Sup,lazos,remuestra,caja,orienta

def grad(f,V,e=.0015):
    g=np.stack([f(V+np.eye(3)[i]*e)-f(V-np.eye(3)[i]*e) for i in range(3)],1)
    return g/np.maximum(nrm(g),1e-12)[:,None]
EJE=np.array((0,.008,0.))
def radial(P): N=np.array(P)-EJE; N[:,2]=0; return N/np.maximum(nrm(N),1e-9)[:,None]
def perfil_tubo(ro,ru,n=6): return [(math.cos(2*math.pi*k/n)*ro,math.sin(2*math.pi*k/n)*ru) for k in range(n)]
PLANO=lambda ancho,g: [(-.001,-ancho/2),(g,-ancho*.36),(g,ancho*.36),(-.001,ancho/2)]

def costura(c,sup,origenes,d,m,peso,ancho=.006,g=.0022,alza=.0004):
    origenes=list(origenes)
    if not c.hd and len(origenes)>8: origenes=origenes[::2]+origenes[-1:]
    P,N=sup.linea(origenes,d,alza)
    if len(P)>2: c.pon(*cinta(P,N,PLANO(ancho,g),tapas=False),m,peso,suave=False)
def parche(c,sup,filas,d,m,peso,alza=.004,borde=True):
    """filas: lista de filas de puntos (mismo numero) que se proyectan sobre la tela con direccion d."""
    P=[];N=[]
    if not c.hd:
        def menos(l): return [l[i] for i in sorted({0,len(l)//2,len(l)-1})]
        filas=[menos(f) for f in (menos(filas) if len(filas)>3 else filas)]
    for fila in filas:
        for o in fila:
            h,n=sup.rayo(o,d)
            if h is None: h,n=sup.cerca(o)
            P.append(h+n*alza); N.append(n)
    nu=len(filas[0]); nv=len(filas); P=np.array(P); N=np.array(N); T=[]
    for j in range(nv-1):
        for i in range(nu-1):
            a=j*nu+i; T+=[(a,a+1,a+nu+1),(a,a+nu+1,a+nu)]
    T=np.array(T); V,T=orienta(P,T,P[T].mean(1)-N[T].mean(1)*.01); c.pon(V,T,m,peso,normales=N)
    if borde:
        idx=list(range(nu))+[j*nu+nu-1 for j in range(1,nv)]+[(nv-1)*nu+i for i in range(nu-2,-1,-1)]+[j*nu for j in range(nv-2,0,-1)]
        c.pon(*cinta(P[idx],N[idx],[(-alza-.001,0),(.0006,.0022),(.0014,0),(.0006,-.0022)] if c.hd else [(-alza-.001,0),(.001,.002),(.001,-.002)],cerrada=True),m,peso,suave=False)
def rect(x0,x1,z0,z1,y,nu=4,nv=4,pico=0):
    return [[(x0+(x1-x0)*i/(nu-1),y,z0+(z1-z0)*j/(nv-1)-(pico*(1-abs(2*i/(nu-1)-1)) if j==0 else 0)) for i in range(nu)] for j in range(nv)]
def disco(c,sup,o,d,r,m,peso,alza=.003,lados=7):
    h,n=sup.rayo(o,d)
    if h is None: return
    u=uni(np.cross(n,(0,0,1))); w=np.cross(n,u); h=h+n*alza
    V=[h+n*.0022]+[h+(u*math.cos(t)+w*math.sin(t))*r for t in np.linspace(0,2*math.pi,lados,endpoint=False)]
    T=np.array([(0,1+k,1+(k+1)%lados) for k in range(lados)]); V,T=orienta(V,T,np.array([h-n*.01]*lados)); c.pon(V,T,m,peso,suave=False)
def bultos(c,m,cen,medio,u,v,peso,bisel=.005):
    c.pon(*caja(cen,medio,u,v,bisel if c.hd or max(medio)>.05 else 0),m,peso,suave=False)

# ---------------------------------------------------------------- torso
def medidas(c):
    mu=c.mu; K=c.K
    cx=[(.925,.167,.128,.004),(.99,.156,.118,.004),(1.07,.142,.104,.004),(1.18,.156,.112,0),(1.28,.172,.117,-.004),(1.35,.178,.116,.002),(1.40,.162,.098,.008),(1.44,.122,.078,.012),(1.475,.078,.063,.012),(1.50,.060,.054,.012)]
    if mu: cx=[(.925,.170,.125,.006),(.99,.146,.108,.006),(1.07,.122,.090,.004),(1.18,.136,.100,-.002),(1.27,.148,.122,-.012),(1.34,.152,.106,0),(1.40,.142,.090,.008),(1.44,.108,.070,.012),(1.475,.068,.056,.012),(1.50,.052,.048,.012)]
    return [(z,x*K,y*K**(1.6 if z<1.2 else 1),cy-(K-1)*.08*(1 if z<1.2 else 0)) for z,x,y,cy in cx],(K**.8)*(.86 if mu else 1)
def campo_torso(c,manga=.158,fuerza=1.0,holgura=0.):
    """Cuerpo cenido (vestido)."""
    cx,rb=medidas(c); J=c.J; SX=c.SX
    def partes(P):
        d=loft_sdf(P,cx)-holgura; b=np.full(len(P),9.)
        for s in(1,-1):
            j=J[s]
            d=smin(d,cono(P,(s*.055,.014,1.425),(s*(SX-.012),.008,1.392),.046*rb+holgura,.049*rb+holgura),.045)
            b=np.minimum(b,cono(P,j['S'],j['S']+j['d']*(manga+.045),.051*rb,.0465*rb))
        return d,b
    def f(P):
        d,b=partes(P); return smin(d,b,.036)
    f.partes=partes
    return f
def campo_camisa(c,manga,fuerza=1.0,holgura=0.,metido=False):
    """Camiseta de algodon: cae recta desde el pecho, hombro caido, mangas anchas y pliegues de verdad."""
    mu=c.mu; K=c.K; J=c.J; SX=c.SX
    cx=[(.890,.176,.134,.006),(.99,.170,.128,.005),(1.07,.167,.126,.002),(1.18,.172,.129,-.001),(1.28,.183,.131,-.003),(1.35,.190,.126,.002),(1.40,.185,.108,.008),(1.44,.140,.083,.012),(1.475,.082,.066,.012),(1.505,.064,.058,.012)]
    if mu: cx=[(.890,.182,.130,.008),(.99,.160,.119,.005),(1.07,.148,.114,-.003),(1.18,.151,.118,-.008),(1.27,.158,.129,-.014),(1.34,.160,.118,-.003),(1.40,.148,.097,.008),(1.44,.111,.075,.012),(1.475,.074,.060,.012),(1.505,.058,.052,.012)]
    if metido:   # por dentro del pantalon: se ajusta en la cintura y ablusa encima
        bajo=[(.950,.126,.090,.005),(1.015,.130,.093,.005),(1.055,.158,.119,.003)] if not mu else [(.950,.140,.098,.008),(1.015,.116,.085,.006),(1.055,.138,.107,.0)]
        cx=bajo+[q for q in cx if q[0]>1.06]
    cx=[(z,x*K,y*K**(1.6 if z<1.2 else 1),cy-(K-1)*.08*(1 if z<1.2 else 0)) for z,x,y,cy in cx]
    rb=(K**.8)*(.87 if mu else 1)
    def partes(P):
        d=loft_sdf(P,cx)-holgura; b=np.full(len(P),9.)
        for s in(1,-1):
            j=J[s]
            d=smin(d,cono(P,(s*.055,.014,1.425),(s*(SX+(.002 if mu else .016)),.008,1.392 if mu else 1.404),.052*rb+holgura,.056*rb+holgura),.040)
            b=np.minimum(b,cono(P,j['S']+j['d']*.012-np.array((0,0,.007 if mu else .001))+np.array((0 if mu else s*.006,0,0)),j['S']+j['d']*(manga+.06),.050*rb+holgura,.0625*rb+holgura))
        return d,b
    def f(P):
        x,y,z=P[:,0],P[:,1],P[:,2]; ax=np.abs(x)
        d0,b=partes(P); d=smin(d0,b,.026)
        ang=np.arctan2(x,-y); A=fuerza; rug=np.zeros(len(P))
        ola=lambda q: np.sin(q)+.25*np.sin(2*q+.6)
        th=np.arctan2(z-1.300,ax-.150); ro=np.sqrt((ax-.150)**2+(z-1.300)**2)                          # axila, en abanico
        rug+=.0045*ola(th*5+ro*22)*np.exp(-((ro-.070)/.038)**2)*ss(1.33,1.26,z)
        if not metido:
            rug+=.0052*np.sin(ang*7+1.6*np.sin(ang*3+1))*ss(1.21,1.02,z)                               # caida vertical hasta el bajo
            rug+=.0048*ola(z*92+1.6*np.sin(ang*2+1)+np.sin(ang*3-z*20))*np.exp(-((z-1.045)/.060)**2)*(.35+.65*np.abs(np.sin(ang)))
            rug+=.0036*ola((z-ax*.95)*78+ang*.6)*np.exp(-((z-1.165)/.085)**2)*ss(.05,.12,ax)           # tiran de la axila al costado
        else:
            rug+=.0070*ola(z*120+2*np.sin(ang*4)+ang*3)*np.exp(-((z-1.060)/.038)**2)
            rug+=.0040*ola((z-ax*.80)*85)*np.exp(-((z-1.17)/.075)**2)*ss(.03,.10,ax)
        d=d+rug*A
        for s in(1,-1):
            j=J[s]; q=P-j['S']; t=q@j['d']; rr=nrm(q-t[:,None]*j['d']); m_=(rr<.10)&(x*s>.13)&(b<d0+.008)
            d=d-np.where(m_,.0022*ss(manga-.026,manga-.018,t),0)                                        # dobladillo de la manga
            d=d+np.where(m_&(manga>.1),.0032*A*np.sin(t*125+np.arctan2(q[:,1],q[:,2])*2)*ss(.06,.10,t)*ss(manga-.02,manga-.05,t),0)
        return d
    f.partes=partes
    return f
def miembro_manga(f,V):
    d,b=f.partes(V); return ss(-.035,.045,d-b)
def peso_prenda(c,f,V,T,vueltas=14):
    """El brazo arrastra la manga; la transicion se reparte por la malla para que no se rompa al levantar los brazos."""
    from mathutils.kdtree import KDTree
    J=c.J; m=miembro_manga(f,V); br={}
    for s in(1,-1):
        t=(V-J[s]['S'])@J[s]['d']; br[s]=m*ss(-.055,.125,t)*(V[:,0]*s>0)
    a=np.concatenate([T[:,0],T[:,1],T[:,2],T[:,1],T[:,2],T[:,0]]); b=np.concatenate([T[:,1],T[:,2],T[:,0],T[:,0],T[:,1],T[:,2]])
    g=np.maximum(np.bincount(a,minlength=len(V)),1)
    for s in(1,-1):
        v=br[s]
        for _ in range(vueltas):
            v=v*.4+.6*np.bincount(a,weights=v[b],minlength=len(V))/g
            t=(V-J[s]['S'])@J[s]['d']; v=np.where((t>.10)&(m>.6)&(V[:,0]*s>0),br[s],v)
        br[s]=v
    kd=KDTree(len(V))
    for i,p in enumerate(V): kd.insert(p,i)
    kd.balance()
    def w(Q):
        i=np.array([kd.find(q)[1] for q in Q],int)
        return c.cuerpo(Q,brazo={s:br[s][i] for s in(1,-1)})
    return w
def corta_torso(c,f,abajo,manga,escote=0.):
    J=c.J; mu=c.mu
    def g(V):
        x,y,z=V[:,0],V[:,1],V[:,2]; th=np.arctan2(x,y)
        g_=abajo+.0085*np.sin(th*3+1)+.0050*np.sin(th*7)-z
        r=np.sqrt(x*x+((y-.008)*1.04)**2); cuello=(.066 if not mu else .061)*(1 if c.K<1.1 else 1.09)+escote
        g_=np.maximum(g_,np.minimum(cuello-r,(z-(1.447+.55*np.clip(y,-.06,.03)-escote))*1.0))
        d,b=f.partes(V); manga_=b<d+.006
        for s in(1,-1):
            j=J[s]; q=V-j['S']; t=q@j['d']; rr=nrm(q-t[:,None]*j['d'])
            g_=np.maximum(g_,np.where(manga_&(rr<.10)&(x*s>.11),t-manga,-1))
        return g_
    return g
def cuello_punto(c,f,V,T,m,peso):
    """Tira de canale que une el borde del escote con la piel del cuello: sin aro suelto ni hueco."""
    ls=[V[l] for l in lazos(V,T) if V[l][:,2].mean()>1.40 and abs(V[l][:,0].mean())<.04]
    if not ls: return
    n=44 if c.hd else 20
    L=max(ls,key=len); C=remuestra(L,n,3); eje=np.array((0,.010,0))
    d=C-eje; d[:,2]=0; ro=nrm(d); d/=ro[:,None]
    rs=np.arange(.095,.020,-.0006)
    def piel(z):
        P=eje+d[:,None,:]*rs[None,:,None]; P[:,:,2]=z[:,None]
        F_=c.cabeza(P.reshape(-1,3)).reshape(n,len(rs)); return rs[np.argmax(F_<0,1)]
    z0=C[:,2]; z1=z0+.008; ri=piel(z1); ri=np.minimum(ri,ro-.004)
    def aro(r,z): P=eje+d*r[:,None]; P[:,2]=z; return P
    f0=C+grad(f,C)*.0012; f0[:,2]-=.003
    filas=[aro(ro+.0030,z0-.004),aro(ro*.62+ri*.38+.001,z0+.0085),aro(ri+.0048,z1+.0050),aro(ri-.0015,z1-.001)]
    P=np.concatenate(filas); Tt=[]
    for i in range(3):
        for k in range(n):
            a=i*n+k; b=i*n+(k+1)%n; Tt+=[(a,b,b+n),(a,b+n,a+n)]
    Tt=np.array(Tt); ref=np.tile(eje,(len(Tt),1)); cen=P[Tt].mean(1); ref=cen-np.concatenate([np.stack([d[k]*.01+np.array((0,0,.02)) for k in range(n) for _ in(0,1)])]*3)
    P,Tt=orienta(P,Tt,ref)
    c.pon(P,Tt,m,peso)
def torso(c,m,abajo=.915,manga=.19,tris=(3000,900),cuello='canale',fuerza=1.0,escote=0.,metido=False):
    hd=c.hd; f=campo_camisa(c,manga,fuerza,metido=metido)
    V,T=redes(f,(-.40,-.20,abajo-.04),(.40,.20,1.53),.0046 if hd else .0080)
    V,T=reduce(V,T,tris[0] if hd else tris[1],3 if hd else 2)
    V,T=recorta(V,T,corta_torso(c,f,abajo,manga,escote))
    V=suaviza_borde(V,T,5)
    sup=Sup(V,T); w=peso_prenda(c,f,V,T,14 if hd else 6)
    if cuello=='canale': cuello_punto(c,f,V,T,m,w)
    nc=grad(f,V,.004)
    Vd,Td=dobladillo(V,T,.0045,.016,salta=lambda p:cuello=="canale" and p[2]>1.40 and abs(p[0])<.10); c.pon(Vd,Td,m,w,normales=nc)
    return sup,f,w

def camisa_uniforme(c,m):
    sup,f,w=torso(c,m,abajo=.965,manga=.175,tris=(3000,850),cuello=None,fuerza=.6,metido=True)
    # cuello de pico
    ang=np.linspace(math.radians(16),math.radians(344),17)
    filas=[[],[],[]]
    for a in ang:
        fr=math.cos(a); pico=max(0,fr)**6
        dx,dy=math.sin(a),-math.cos(a); zc=1.466-.022*max(0,fr)
        filas[0].append(np.array((.056*dx,.012+.057*dy,zc+.008)))
        filas[1].append(np.array((.066*dx,.012+.067*dy,zc+.010)))
        o=np.array(((.090+.008*pico)*dx,.012+(.084+.010*pico)*dy,zc-.014-.040*pico))
        h,n=sup.cerca(o); filas[2].append(h+n*.008 if abs(h[2]-o[2])<.05 else o)
    n_=len(ang); P=np.array(filas[0]+filas[1]+filas[2]); T=[]
    for j in range(2):
        for i in range(n_-1):
            a=j*n_+i; T+=[(a,a+1,a+n_+1),(a,a+n_+1,a+n_)]
    T=np.array(T); ref=np.array([(0,.012,q[2]-.03) for q in P[T].mean(1)])
    V,T=orienta(P,T,ref); c.pon(V,T,m,w,suave=False)
    c.pon(V,T[:,::-1],m,w,suave=False)
    # tapeta y botones
    costura(c,sup,[(0,-.5,z) for z in np.linspace(1.405,.975,14)],(0,1,0),m,w,.030,.0032,.001)
    for z in np.linspace(1.385,1.02,6 if c.hd else 4): disco(c,sup,(0,-.5,z),(0,1,0),.0062,'plastico_negro',w,.0036)
    for s in(1,-1):
        parche(c,sup,rect(s*.035,s*.112,1.235,1.305,-.5,4,4),(0,1,0),m,w,.0045)
        parche(c,sup,rect(s*.033,s*.114,1.306,1.332,-.5,5,2,pico=.010),(0,1,0),m,w,.0075)
        disco(c,sup,(s*.0735,-.5,1.309),(0,1,0),.0055,'plastico_negro',w,.009)
        # hombreras
        fil=[[(s*x,y,1.7) for x in np.linspace(.078,.160,4)] for y in(-.008,.030)]
        parche(c,sup,fil,(0,0,-1),'policia_cincha',w,.006)
        disco(c,sup,(s*.094,.011,1.7),(0,0,-1),.0055,'plastico_negro',w,.009)

def chaleco(c,m):
    J=c.J; SX=c.SX; f=campo_camisa(c,.02,.30,.015,metido=True)
    V,T=redes(f,(-.30,-.20,.96),(.30,.20,1.53),.0080 if not c.hd else .005)
    V,T=reduce(V,T,1500 if not c.hd else 3000,1)
    def g(V):
        x,y,z=V[:,0],V[:,1],V[:,2]
        g_=1.012-z
        r=np.sqrt(x*x+(y-.008)**2); g_=np.maximum(g_,np.where(z>1.40,.082-r,-1))
        g_=np.maximum(g_,np.where(y<0,(.032+np.maximum(0,z-1.22)*.22+np.maximum(0,1.09-z)*.16)-np.abs(x),-1))
        sisa=np.sqrt(((np.abs(x)-(SX+.028))*1.0)**2+(np.maximum(0,np.abs(z-1.335)-.030))**2)
        g_=np.maximum(g_,np.where(z>1.22,.064-sisa,-1))
        g_=np.maximum(g_,np.abs(x)-(SX+.010)-np.where(z<1.27,.08,0))
        return g_
    V,T=recorta(V,T,g); V=suaviza_borde(V,T,6); V,T=reduce(V,T,340 if not c.hd else 2400,0); V=suaviza_borde(V,T,2); sup=Sup(V,T); w=peso_prenda(c,f,V,T,6)
    Vd,Td=dobladillo(V,T,.006,.014); c.pon(Vd,Td,m,w,normales=grad(f,V,.004))
    for s in(1,-1):
        parche(c,sup,rect(s*.052,s*.122,1.045,1.115,-.5,4,3),(0,1,0),m,w,.006)
        parche(c,sup,rect(s*.050,s*.124,1.114,1.138,-.5,3,2),(0,1,0),m,w,.010)

def panuelo(c,m,sup_torso):
    n=22 if c.hd else 14
    C=np.array([(.064*math.sin(a),.010-.064*math.cos(a),1.462-.022*max(0,math.cos(a))+.006*(max(0,-math.cos(a)))) for a in np.linspace(0,2*math.pi,n,endpoint=False)])
    N=radial(C); an=[1+.16*math.sin(i*2.3) for i in range(n)]
    c.pon(*cinta(C,N,perfil_tubo(.010,.013,4),cerrada=True,anchos=an),m,c.cuerpo)
    filas=[]
    for j,(z,w) in enumerate(((1.325,.003),(1.355,.022),(1.390,.040),(1.420,.056),(1.445,.060))):
        filas.append([(w*(2*i/4-1),-.5,z+.008*abs(2*i/4-1)) for i in range(5)])
    parche(c,sup_torso,filas,(0,1,0),m,c.cuerpo,.011,borde=True)
    bultos(c,m,(.0,-.070,1.438),(.015,.009,.012),(1,0,0),(0,1,0),c.cuerpo,.006)

# ---------------------------------------------------------------- piernas
def peso_pierna(c):
    """Como el cuerpo, con la rodilla repartida en mas anillos y sin pasar peso al pie por encima del tobillo."""
    def f(V):
        base=c.cuerpo(V); out=[]
        for p,w in zip(V,base):
            x,y,z=p
            if z>.70: out.append(w); continue
            L=float(ss(-.045,.045,x)); k=float(ss(.585,.420,z)); d={}
            for lado,q in(('Left',L),('Right',1-L)):
                if q<.004: continue
                h=float(ss(.14,.07,z))
                for nm,v in((lado+'UpLeg',q*(1-k)),(lado+'Leg',q*k*(1-h)),(lado+'Foot',q*k*h)):
                    if v>.004: d[nm]=v
            t=sum(d.values()); out.append({a:b/t for a,b in d.items()})
        return out
    return f

def px_de(c):
    mu=c.mu; K=c.K
    px=[(.815,.070,.070,.012),(.86,.138,.100,.012),(.90,.160,.114,.012),(.95,.146,.104,.006),(1.00,.130,.094,.005),(1.03,.130,.094,.005)]
    if mu: px=[(.815,.072,.072,.012),(.86,.152,.106,.012),(.90,.174,.118,.012),(.95,.152,.104,.008),(1.00,.118,.086,.006),(1.03,.118,.086,.006)]
    return [(z,x*K,y*K**1.3,cy) for z,x,y,cy in px]

def cintura(c,sup,z,m,w,alto=.030,g=.007,trabillas=True,boton=True,hebilla=False):
    n=36 if c.hd else 14
    P=[];N=[]
    for a in np.linspace(0,2*math.pi,n,endpoint=False):
        d=np.array((math.sin(a),-math.cos(a),0)); h,nn=sup.rayo(EJE+d*.5+np.array((0,0,z)),-d)
        if h is None: h,nn=sup.cerca(EJE+d*.15+np.array((0,0,z))); 
        P.append(h); N.append(d)
    P=np.array(P); r=nrm(P[:,:2]-EJE[:2])
    for _ in range(2): r=np.maximum(r,(np.roll(r,1)+r*2+np.roll(r,-1))/4)
    D=np.array(N); P=EJE+D*r[:,None]; P[:,2]=z
    c.pon(*cinta(P,D,[(-.004,-alto/2),(g*.7,-alto/2),(g,0),(g*.7,alto/2),(-.004,alto/2)] if c.hd else [(-.004,-alto/2),(g,-alto*.3),(g,alto*.3),(-.004,alto/2)],cerrada=True),m,w,suave=False)
    def en(a):
        d=np.array((math.sin(a),-math.cos(a),0)); i=int(round(a/(2*math.pi)*n))%n; return EJE+d*(r[i]+g)+np.array((0,0,z)),d
    if trabillas:
        for a in (.45,-.45,1.7,-1.7,math.pi):
            p,d=en(a); bultos(c,m,p+d*.0015,(.006,.0025,alto*.62),np.cross(d,(0,0,1)),d,w,.0015)
    if boton:
        p,d=en(0); bultos(c,'arma_acero',p+d*.002,(.007,.003,.007),np.cross(d,(0,0,1)),d,w,.0028)
    if hebilla:
        p,d=en(0); u=np.cross(d,(0,0,1))
        bultos(c,'arma_acero',p+d*.003,(.030,.004,.021),u,d,w,.003); bultos(c,m,p+d*.0062,(.017,.002,.012),u,d,w,.001)
    return en

def bermudas(c,m):
    hd=c.hd; mu=c.mu; K=c.K; px=px_de(c); zf=.555 if not mu else .60
    def f(P):
        x,y,z=P[:,0],P[:,1],P[:,2]; ax=np.abs(x)
        d=loft_sdf(P,px)
        piernas=np.minimum(*[cono(P,(s*.084,.010,.905),(s*.097,.000,zf-.04),.079*K*(1.02 if mu else 1),.0625*K) for s in(1,-1)])
        d=smin(d,piernas,.022)
        d=np.maximum(d,np.where(z<.80,.0045-ax,-1))
        ang=np.arctan2(ax-.09,-y)
        d+=.0050*cresta((z-ax*.75)*135)*np.exp(-((z-.845)/.045)**2)*ss(.02,-.06,y)                # ingle
        d+=.0060*cresta(z*128+np.sin(ax*70)*2+ang*1.6)*np.exp(-((z-.67)/.065)**2)*(.6+.4*np.sin(ang*2+x*40))   # sobre la rodilla
        th=np.arctan2(z-.835,ax)
        d+=.0060*cresta(th*9+np.sin(ax*60))*np.exp(-((np.sqrt(x*x+(z-.835)**2)-.085)/.050)**2)*ss(.01,-.05,y)
        d+=.0050*cresta(z*175+x*40)*np.exp(-((z-.855)/.030)**2)*ss(.02,.07,y)                     # bajo el culo
        d+=.0030*np.exp(-(ax/.007)**2)*ss(.02,.07,y)*ss(.80,.86,z)
        return d
    V,T=redes(f,(-.23,-.17,zf-.03),(.23,.18,1.035),.0046 if hd else .0090)
    V,T=reduce(V,T,1150 if hd else 370,1)
    V,T=recorta(V,T,lambda V:np.maximum(zf-V[:,2],V[:,2]-1.012))
    sup=Sup(V,T); w=c.cuerpo
    for l in lazos(V,T):
        L=V[l]
        if L[:,2].mean()<.75:
            C=remuestra(L,26 if hd else 12,1); c.pon(*cinta(C,grad(f,C),[(-.004,-.012),(.0028,-.011),(.0032,.008),(-.001,.011)],cerrada=True),m,w,suave=False)
    nc=grad(f,V); Vd,Td=(V,T); c.pon(Vd,Td,m,w,normales=nc)
    cintura(c,sup,.998,m,w,.034,.006,trabillas=True,boton=True)
    costura(c,sup,[(.013,-.5,z) for z in np.linspace(.980,.862,7)],(0,1,0),m,w,.007,.0030)
    for s in(1,-1):
        costura(c,sup,[(s*.5,.008,z) for z in np.linspace(.975,zf+.008,12 if hd else 6)],(-s,0,0),m,w,.0065,.0026)
        costura(c,sup,[(s*(.062+.095*t**1.6),-.5,.978-.098*t) for t in np.linspace(0,1,9 if hd else 5)],(0,1,0),m,w,.011,.0050)  # bolsillo delantero
        parche(c,sup,rect(s*.035,s*.115,.855,.935,.5,4 if hd else 3,4 if hd else 3,pico=.014),(0,-1,0),m,w,.0042)
    return sup

def pantalon_largo(c,m,zf=.125,ancho=1.0,bolsillos=False):
    hd=c.hd; mu=c.mu; K=c.K; px=px_de(c)
    def f(P):
        x,y,z=P[:,0],P[:,1],P[:,2]; ax=np.abs(x)
        d=loft_sdf(P,px)
        piernas=None
        for s in(1,-1):
            a=cono(P,(s*.084,.010,.905),(s*.095,.000,.50),.080*K,.0585*K*ancho)
            b=cono(P,(s*.095,.000,.50),(s*.098,.016,zf-.05),.0585*K*ancho,.0480*K*ancho)
            q=np.minimum(a,b); piernas=q if piernas is None else np.minimum(piernas,q)
        d=smin(d,piernas,.022)
        d=np.maximum(d,np.where(z<.80,.0045-ax,-1))
        ang=np.arctan2(ax-.095,-y)
        d+=.0050*cresta((z-ax*.75)*135)*np.exp(-((z-.845)/.045)**2)*ss(.02,-.06,y)
        d+=.0048*cresta(z*150+np.sin(ang*2)*1.8)*np.exp(-((z-.505)/.050)**2)*(.55+.45*np.cos(ang-math.pi))   # corva
        d+=.0025*cresta(z*95+ang*2)*np.exp(-((z-.66)/.09)**2)
        d+=.0062*cresta(z*170+2.2*np.sin(ang+x*30))*np.exp(-((z-(zf+.055))/.045)**2)                         # amontonado en el tobillo
        d+=.0046*cresta(z*175+x*40)*np.exp(-((z-.855)/.030)**2)*ss(.02,.07,y)
        d-=.0022*np.exp(-(ang/.09)**2)*ss(.56,.45,z)*ss(zf+.05,zf+.12,z)*(1-ancho>-.01)                     # raya
        return d
    V,T=redes(f,(-.23,-.17,zf-.03),(.23,.18,1.035),.0046 if hd else .0090)
    V,T=reduce(V,T,3000 if hd else 560,1)
    V,T=recorta(V,T,lambda V:np.maximum(zf-V[:,2],V[:,2]-1.012))
    sup=Sup(V,T); w=peso_pierna(c)
    for l in lazos(V,T):
        L=V[l]
        if L[:,2].mean()<.5:
            C=remuestra(L,12 if hd else 9,1); c.pon(*cinta(C,grad(f,C),[(-.004,-.012),(.004,0),(-.001,.011)],cerrada=True),m,w,suave=False)
    nc=grad(f,V); c.pon(V,T,m,w,normales=nc)
    costura(c,sup,[(.012,-.5,z) for z in np.linspace(.975,.862,6)],(0,1,0),m,w,.007,.0030)
    for s in(1,-1):
        costura(c,sup,[(s*.5,.008,z) for z in np.linspace(.970,zf+.02,14 if hd else 9)],(-s,0,0),m,w,.0065,.0024)
        costura(c,sup,[(s*(.062+.095*t**1.6),-.5,.975-.098*t) for t in np.linspace(0,1,5)],(0,1,0),m,w,.010,.0045)
        parche(c,sup,rect(s*.035,s*.112,.858,.932,.5,3,3,pico=.012),(0,-1,0),m,w,.004)
        if bolsillos:
            def lat(y0,y1,z0,z1,nu,nv): return [[(s*.5,y0+(y1-y0)*i/(nu-1),z0+(z1-z0)*j/(nv-1)) for i in range(nu)] for j in range(nv)]
            parche(c,sup,lat(-.036,.052,.565,.685,4,4),(-s,0,0),m,w,.013)
            parche(c,sup,lat(-.040,.056,.680,.712,3,2),(-s,0,0),m,w,.018)
    return sup

# ---------------------------------------------------------------- vestido
def peso_falda(c):
    def f(V):
        base=c.cuerpo(V); out=[]
        for p,w in zip(V,base):
            x,y,z=p
            if z>=1.015: out.append(w); continue
            k_=float(ss(-.04,.06,y)); leg=float(ss(1.015+.01*k_,.86-.10*k_,z)); L=float(ss(-.16,.16,x))
            d={'Hips':1-leg,'LeftUpLeg':leg*L,'RightUpLeg':leg*(1-L)}
            out.append({a:b for a,b in d.items() if b>.004} or {'Hips':1.0})
        return out
    return f
def vestido(c,m):
    hd=c.hd; corp=campo_torso(c,.070,.45,.003); K=c.K
    falda=[(.50,.168,.122,.004),(.70,.170,.120,.006),(.86,.178,.122,.010),(.93,.175,.122,.012),(1.00,.132,.098,.008),(1.06,.118,.090,.006)]
    falda=[(z,x*K,y*K,cy) for z,x,y,cy in falda]
    def f(P):
        x,y,z=P[:,0],P[:,1],P[:,2]; ang=np.arctan2(x,-y)
        a=np.maximum(corp(P),1.035-z)
        b=loft_sdf(P,falda)
        hondo=ss(.99,.62,z)
        b+=.0040*np.sin(ang*7+1.3*np.sin(ang*3))*hondo
        b+=.0035*cresta(z*160+np.sin(ang*5)*2)*np.exp(-((z-1.01)/.03)**2)
        return smin(a,b,.018)
    V,T=redes(f,(-.33,-.23,.47),(.33,.23,1.52),.0080 if not hd else .005)
    V,T=reduce(V,T,1330 if not hd else 6000,1)
    V,T=recorta(V,T,corta_torso(c,corp,.515,.078,.004))
    V=suaviza_borde(V,T,4); sup=Sup(V,T); wf=peso_falda(c); wp=peso_prenda(c,corp,V,T,6)
    w=lambda Q:[b if q[2]>1.015 else a_ for q,a_,b in zip(Q,wf(Q),wp(Q))]
    ls=lazos(V,T)
    bajo=np.array(sorted({i for l in ls for i in l if V[i][2]<.60}))                       # el bajo, en un solo aro
    bajo=bajo[np.argsort(np.arctan2(V[bajo][:,0],-V[bajo][:,1]))]
    C=remuestra(V[bajo],44,1); c.pon(*cinta(C,grad(f,C),[(-.003,-.011),(.0032,-.001),(-.001,.009)],cerrada=True),m,w,suave=False)
    for l in ls:
        L=V[l]; cen=L.mean(0)
        if cen[2]<1.0: continue
        if cen[2]>1.38 and abs(cen[0])<.04:
            C=remuestra(L,30,3); c.pon(*cinta(C,radial(C),[(-.004,-.006),(.003,-.005),(.003,.004),(-.001,.006)],cerrada=True),m,w,suave=False)
        else:
            C=remuestra(L,14,0); c.pon(*cinta(C,grad(f,C),[(-.003,-.011),(.0026,-.010),(.0028,.006),(-.001,.009)],cerrada=True),m,w,suave=False)
    nc=grad(f,V); c.pon(V,T,m,w,normales=nc)
    # forro: la cara de dentro de la falda, para que no se vea hueca al andar o sentarse
    Vf,Tf=recorta(V,T,lambda V:V[:,2]-.86)
    Vf,Tf=reduce(Vf,Tf,240,1); n=grad(f,Vf); c.pon(Vf-n*.0045,Tf[:,::-1],m,w,normales=-n)
    cintura(c,sup,1.035,'tela_crema',w,.026,.004,trabillas=False,boton=False)
    disco(c,sup,(.05,-.5,1.035),(0,1,0),.016,'tela_crema',w,.010)
    return sup

# ---------------------------------------------------------------- uniforme: cinturon, gorra y gafas
def cinturon_policia(c,sup):
    w=c.cuerpo
    en=cintura(c,sup,.992,'policia_cincha',w,.052,.011,trabillas=False,boton=False,hebilla=True)
    def funda(a,z,medio,m='arma_cinta',tapa=True,alza=0):
        p,d=en(a); u=np.cross(d,(0,0,1)); q=p+d*(medio[1]+alza); q[2]=z
        bultos(c,m,q,medio,u,d,w,.007)
        if tapa:
            bultos(c,m,q+np.array((0,0,medio[2]*.68))+d*.0035,(medio[0]*1.08,medio[1]*1.02,medio[2]*.36),u,d,w,.004)
            bultos(c,'arma_acero',q+np.array((0,0,medio[2]*.48))+d*(medio[1]+.006),(.006,.002,.006),u,d,w,.0015)
        return q,u,d
    funda(.72,.985,(.030,.018,.040)); funda(2.25,.985,(.034,.020,.038)); funda(-2.35,.985,(.030,.018,.040))
    q,u,d=funda(-1.45,.920,(.034,.022,.075),tapa=False)          # funda de la pistola, a la derecha
    bultos(c,'arma_metal',q+np.array((0,.006,.094)),(.014,.018,.030),u,d,w,.006)
    bultos(c,'arma_cinta',q+np.array((0,0,.098))+d*.016,(.038,.005,.009),u,d,w,.002)
    q,u,d=funda(1.45,.975,(.028,.022,.052),'plastico_negro',tapa=False)      # emisora
    bultos(c,'plastico_negro',q+np.array((0,0,.082))+u*.012,(.0055,.0055,.032),u,d,w,.002)

def gorra(c,m):
    w=c.fijo('Head'); n=28 if c.hd else 20
    def anillo(z,rx,ry,cy,caida=0.):
        out=[]
        for a in np.linspace(0,2*math.pi,n,endpoint=False):
            x=rx*math.sin(a); y=cy-ry*math.cos(a); out.append(np.array((x,y,z+caida*math.cos(a))))
        return out
    cen=(0,.012)
    A=[anillo(1.686,.0855,.1045,.012,.016),anillo(1.712,.0870,.1062,.012,.014),anillo(1.729,.0900,.1090,.010,.013),anillo(1.750,.0930,.1115,.008,.012),anillo(1.764,.0800,.0960,.010,.008),anillo(1.771,.042,.052,.012,.004)]
    mats=['policia_cincha',m,m,m,m]
    for i,mt in enumerate(mats):
        V=np.array(A[i]+A[i+1]); T=np.array([t for k in range(n) for t in ((k,(k+1)%n,n+(k+1)%n),(k,n+(k+1)%n,n+k))])
        V,T=orienta(V,T,np.array([(0,.012,V[t,2].mean()-(.0 if i<2 else .04)) for t in T])); c.pon(V,T,mt,w,suave=i>0)
    V=np.array(A[-1]+[np.array((0,.012,1.7725))]); T=np.array([(k,(k+1)%n,n) for k in range(n)]); V,T=orienta(V,T,np.array([(0,.012,1.6)]*n)); c.pon(V,T,m,w)
    # visera
    na=13; ang=np.linspace(-1.15,1.15,na); filas=[]
    for t,baja,sale in ((0,0,0),(.55,.009,.028),(1.0,.019,.048)):
        fila=[]
        for a in ang:
            s=sale*math.cos(a/1.15*math.pi/2)**.55
            fila.append(np.array(((.0865+s*.30)*math.sin(a),.012-(.1056+s)*math.cos(a),1.686+.016*math.cos(a)+.006-baja*math.cos(a/1.15*math.pi/2))))
        filas.append(fila)
    P=np.array(sum(filas,[])); T=np.array([t for j in range(2) for i in range(na-1) for t in ((j*na+i,j*na+i+1,j*na+i+na+1),(j*na+i,j*na+i+na+1,j*na+i+na))])
    V,T=orienta(P,T,P[T].mean(1)-np.array((0,0,.01))); c.pon(V,T,'negro_brillo',w)
    c.pon(V-np.array((0,0,.0045)),T[:,::-1],m,w)
    borde=list(filas[2]); c.pon(*cinta(borde,[(0,-1,0)]*na,[(.0025,0),(0,.0035),(-.0012,0),(0,-.006)]),'negro_brillo',w)

def gafas(c):
    w=c.fijo('Head')
    for s in(1,-1):
        cx=s*.0335; z=1.6345; n=10
        def cont(t,k=1.):
            u=math.cos(t); v=math.sin(t)
            x=cx+k*.0245*math.copysign(abs(u)**.75,u); dz=k*(.0165 if v>0 else .0185)*math.copysign(abs(v)**.75,v)
            return np.array((x,-.1005+.008*((x/.06)**2)-.001,z+dz))
        aro=[cont(t) for t in np.linspace(0,2*math.pi,n,endpoint=False)]
        V=np.array(aro+[cont(0,0)+np.array((0,-.0025,0))]); T=np.array([(k,(k+1)%n,n) for k in range(n)]); V,T=orienta(V,T,np.array([(cx,0,z)]*n)); c.pon2(V,T,'negro_brillo',w)
        c.pon2(*cinta(aro,[(0,-1,0)]*n,perfil_tubo(.0016,.0016,3),cerrada=True),'arma_metal',w)
        pts=[aro[0] if s>0 else aro[n//2],np.array((s*.068,-.080,1.641)),np.array((s*.0815,-.035,1.644)),np.array((s*.0855,.012,1.643)),np.array((s*.082,.032,1.620))]
        c.pon2(*cinta(pts,[(s,0,0)]*5,perfil_tubo(.0017,.0022,3)),'arma_metal',w)
    c.pon2(*cinta([np.array((-.0095,-.101,1.640)),np.array((0,-.1035,1.646)),np.array((.0095,-.101,1.640))],[(0,-1,0)]*3,perfil_tubo(.0016,.0016,4)),'arma_metal',w)
