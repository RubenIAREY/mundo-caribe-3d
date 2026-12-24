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
    cx,rb=medidas(c); J=c.J; SX=c.SX
    def f(P):
        x,y,z=P[:,0],P[:,1],P[:,2]; ax=np.abs(x)
        d=loft_sdf(P,cx)-holgura
        for s in(1,-1):
            j=J[s]
            d=smin(d,cono(P,(s*.055,.014,1.425),(s*(SX-.012),.008,1.392),.046*rb+holgura,.049*rb+holgura),.045)
            d=smin(d,cono(P,j['S'],j['S']+j['d']*(manga+.045),.051*rb,.0465*rb),.036)
        ang=np.arctan2(x,-y); A=fuerza
        rug=np.zeros(len(P))
        # pocos pliegues, anchos y redondeados: que la malla los pueda seguir sin romperse
        onda_=lambda f: .5*np.sin(f)+.14*np.sin(2*f+.6)
        th=np.arctan2(z-1.318,ax-.140); ro=np.sqrt((ax-.140)**2+(z-1.318)**2)                  # axila, en abanico hacia el pecho
        rug+=.0080*onda_(th*6+ro*30)*np.exp(-((ro-.062)/.036)**2)*ss(1.0,.0,(ax-.140)/.03)
        onda=z*150+1.5*np.sin(ang*2+1)+.5*np.sin(ang*3-z*20)                                     # cintura
        rug+=.0088*onda_(onda)*np.exp(-((z-1.040)/.055)**2)*(.7+.3*np.sin(ang*3+2))
        rug+=.0056*onda_((z-ax*.80)*92+ang*.6)*np.exp(-((z-1.16)/.072)**2)*ss(.02,.09,ax)        # diagonales
        rug+=.0042*onda_((z+ax*.9)*120)*np.exp(-(((ax-.115)/.045)**2+((z-1.385)/.035)**2))       # hombro
        d+=rug*A
        for s in(1,-1):
            j=J[s]; q=P-j['S']; t=q@j['d']; rr=nrm(q-t[:,None]*j['d']); m_=(rr<.09)&(x*s>.12)
            d-=np.where(m_,.0024*ss(manga-.022,manga-.016,t),0)                                    # dobladillo de la manga
            d+=np.where(m_,.0014*np.exp(-((t-.105*manga/.158)/.0042)**2),0)                       # costura del hombro
            d+=np.where(m_&(manga>.1),.0022*A*np.sin(t*190+np.arctan2(q[:,1],q[:,2])*2)*ss(.045,.085,t)*ss(manga-.015,manga-.045,t),0)
        return d
    return f
def corta_torso(c,abajo,manga,escote=0.):
    J=c.J; mu=c.mu
    def g(V):
        x,y,z=V[:,0],V[:,1],V[:,2]
        g_=abajo+.006*np.sin(np.arctan2(x,y)*3)-z
        r=np.sqrt(x*x+((y-.006)*1.05)**2); cuello=(.061 if not mu else .058)*(1 if c.K<1.1 else 1.06)+escote
        g_=np.maximum(g_,np.minimum(cuello-r,(z-(1.452+.55*np.minimum(y,.03)-escote))*1.0))
        for s in(1,-1):
            j=J[s]; q=V-j['S']; t=q@j['d']; rr=nrm(q-t[:,None]*j['d'])
            g_=np.maximum(g_,np.where((rr<.10)&(x*s>.11),t-manga,-1))
        return g_
    return g
def torso(c,m,abajo=.938,manga=.158,tris=(2700,430),cuello='canale',fuerza=1.0,dobles=None,escote=0.):
    hd=c.hd; f=campo_torso(c,manga,fuerza)
    V,T=redes(f,(-.38,-.19,abajo-.03),(.38,.19,1.52),.0046 if hd else .0086)
    V,T=reduce(V,T,tris[0] if hd else tris[1],1)
    V,T=recorta(V,T,corta_torso(c,abajo,manga,escote))
    sup=Sup(V,T)
    for l in lazos(V,T):
        L=V[l]; cen=L.mean(0); L=L
        if cen[2]>1.38 and abs(cen[0])<.04: pass
        else:
            n=(24 if hd else 12) if abs(cen[0])>.1 else (40 if hd else 16)
            C=remuestra(L,n,2); N=grad(f,C)
            c.pon(*cinta(C,N,[(-.0045,-.009),(.0026,-.008),(.0034,.004),(-.001,.0075)] if hd else [(-.0045,-.009),(.0034,-.001),(-.001,.0075)],cerrada=True),m,c.cuerpo,suave=False)
    if cuello=='canale':
        n=56 if hd else 24; C=[]; r0=(.061 if not c.mu else .058)+escote+.0035
        for a_ in np.linspace(0,2*math.pi,n,endpoint=False):
            x=r0*math.sin(a_); y=.006-r0*math.cos(a_)/1.05
            h,_=sup.rayo((x*1.04,y+(y-.006)*.04,1.62),(0,0,-1))
            zt=1.452+.55*min(y,.03)-escote
            C.append(np.array((x,y,h[2]+.001 if h is not None and h[2]>zt-.02 else zt)))
        C=np.array(C)
        for _ in range(3): C[:,2]=(C[:,2]*2+np.roll(C[:,2],1)+np.roll(C[:,2],-1))/4
        an=[1.0+.13*(i%2) for i in range(n)]
        c.pon(*cinta(C,radial(C),perfil_tubo(.0052,.0075,6 if hd else 4),cerrada=True,anchos=an),m,c.cuerpo)
    if dobles is None: dobles=False
    if dobles: V,T=dobladillo(V,T,.005,.012)
    c.pon(V,T,m,c.cuerpo)
    return sup,f

def camisa_uniforme(c,m):
    sup,f=torso(c,m,abajo=.965,manga=.165,tris=(3000,560),cuello=None,fuerza=.55)
    w=c.cuerpo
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
    cx,rb=medidas(c); J=c.J; SX=c.SX
    f=campo_torso(c,.02,.35,.013)
    V,T=redes(f,(-.30,-.20,.96),(.30,.20,1.52),.0082 if not c.hd else .005)
    V,T=reduce(V,T,230 if not c.hd else 2400,1)
    def g(V):
        x,y,z=V[:,0],V[:,1],V[:,2]
        g_=1.005-z
        r=np.sqrt(x*x+(y-.008)**2); g_=np.maximum(g_,np.where(z>1.42,.075-r,-1))
        g_=np.maximum(g_,np.where(y<0,(.030+np.maximum(0,z-1.22)*.22+np.maximum(0,1.09-z)*.20)-np.abs(x),-1))
        sisa=np.sqrt((np.abs(x)-(SX+.030))**2+(np.maximum(0,np.abs(z-1.355)-.035)*1.0)**2)
        g_=np.maximum(g_,np.where(z>1.24,.052-sisa,-1))
        g_=np.maximum(g_,np.abs(x)-(SX+.012)-np.where(z<1.29,.06,0))
        return g_
    V,T=recorta(V,T,g); sup=Sup(V,T); w=c.cuerpo
    for l in lazos(V,T):
        L=V[l]; n=int(min(70,max(14,np.sum(nrm(np.diff(L,axis=0)))/(.030 if c.hd else .055))))
        C=remuestra(L,n,2); c.pon(*cinta(C,grad(f,C),[(-.004,-.006),(.003,0),(-.004,.006)],cerrada=True),m,w,suave=False)
    nc=grad(f,V); c.pon(V,T,m,w,normales=nc)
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
            leg=float(ss(1.015,.775,z)); L=float(ss(-.13,.13,x))
            d={'Hips':1-leg,'LeftUpLeg':leg*L,'RightUpLeg':leg*(1-L)}
            out.append({a:b for a,b in d.items() if b>.004} or {'Hips':1.0})
        return out
    return f
def vestido(c,m):
    hd=c.hd; corp=campo_torso(c,.070,.45); K=c.K
    falda=[(.50,.192,.138,.004),(.70,.180,.126,.006),(.86,.180,.122,.010),(.93,.175,.122,.012),(1.00,.132,.098,.008),(1.06,.118,.090,.006)]
    falda=[(z,x*K,y*K,cy) for z,x,y,cy in falda]
    def f(P):
        x,y,z=P[:,0],P[:,1],P[:,2]; ang=np.arctan2(x,-y)
        a=np.maximum(corp(P),1.035-z)
        b=loft_sdf(P,falda)
        hondo=ss(.99,.62,z)
        b+=.0075*np.sin(ang*9+1.3*np.sin(ang*3))*hondo
        b+=.0035*cresta(z*160+np.sin(ang*5)*2)*np.exp(-((z-1.01)/.03)**2)
        return smin(a,b,.018)
    V,T=redes(f,(-.33,-.23,.47),(.33,.23,1.52),.0080 if not hd else .005)
    V,T=reduce(V,T,1550 if not hd else 6000,1)
    V,T=recorta(V,T,corta_torso(c,.515,.078,.004))
    sup=Sup(V,T); w=peso_falda(c)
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
