"""Criaturas de la parte de accion, por codigo y con color por vertice. Cabeza hacia -Y, +X es su izquierda.
   blender -b --factory-startup -P blender/criaturas.py [-- --fotos[=carpeta_temporal]] [--solo=tiburon,medusa]
   Cuerpo = una malla recta (la dobla el juego). Mandibulas y aletas moviles: HIJOS con el origen en la bisagra."""
import sys,os,math,random
AQUI=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,AQUI)
import comun
from comun import *
from muebles import curva,normales,tris
from animales import lamina,esfera,ss,mz,rui,lin,V3
from mathutils import noise
PI=math.pi; CAPT=os.path.join(comun.RAIZ,'_capturas')
PIEL='piel_mojada'; PLATA='escama_plata'; LUZ='luz_abisal'; MED='medusa'; MATE='color_mate'; BRI='color_brillo'
BOCA=(.22,.13,.13); ENCIA=(.42,.33,.33); MARFIL=(.88,.85,.74); NEGRO=(.015,.015,.018)

# ------------------------------------------------------------ herramientas
class Perfil:
    """Tabla (u, medio_ancho, z_arriba, z_abajo) en fracciones del largo; curva suave sin rebotes."""
    def __init__(s,t):
        s.u=[f[0] for f in t]; s.c=[[f[i] for f in t] for i in (1,2,3)]; s.d=[]
        for y in s.c:
            d=[(y[i+1]-y[i])/(s.u[i+1]-s.u[i]) for i in range(len(y)-1)]
            m=[d[0]]+[0 if d[i-1]*d[i]<=0 else 2*d[i-1]*d[i]/(d[i-1]+d[i]) for i in range(1,len(d))]+[d[-1]]
            s.d.append(m)
    def __call__(s,u):
        u=max(s.u[0],min(s.u[-1],u)); i=0
        while i<len(s.u)-2 and u>s.u[i+1]: i+=1
        h=s.u[i+1]-s.u[i]; t=(u-s.u[i])/h; t2=t*t; t3=t2*t
        return [(2*t3-3*t2+1)*y[i]+(t3-2*t2+t)*h*m[i]+(-2*t3+3*t2)*y[i+1]+(t3-t2)*h*m[i+1] for y,m in zip(s.c,s.d)]

def pw(c,p): return math.copysign(abs(c)**p,c)
def sup(P,L,u,an,exp=None,fuera=0.0):
    """Punto de la piel en (u, angulo): 0 = costado izquierdo, 90 = lomo, -90 = vientre."""
    w,t,b=P(u); c,s=math.cos(an),math.sin(an); pt,pb=exp(u) if exp else (1,1); p=pt if s>0 else pb
    return V3(pw(c,p)*(w*L+fuera),(u-.5)*L,(t+b)/2*L+pw(s,p)*((t-b)/2*L+fuera))
def reparte(u0,u1,n,cab=1.25): return [u0+(u1-u0)*((i/(n-1))**cab) for i in range(n)]

def anillos(M,R,col,m,centro=None,tapa0=True,tapa1=True,liso=True):
    """R = lista de anillos con igual numero de puntos, girando x->z, avanzando en +y."""
    n=len(R[0]); V=[p for r in R for p in r]; C=[lin(c) for c in col]
    F=[(i*n+k,(i+1)*n+k,(i+1)*n+(k+1)%n,i*n+(k+1)%n) for i in range(len(R)-1) for k in range(n)]
    if tapa0: F.append(tuple(range(n)))
    if tapa1: F.append(tuple(range((len(R)-1)*n,len(R)*n))[::-1])
    M.malla(V,F,m,cols=C,suave=liso)

def loft(M,P,L,us,n,col,m=PIEL,exp=None,plano_sup=None,rug=0,semilla=0):
    """col(p,s,c,u) con s=seno (1 lomo), c=coseno. plano_sup: mandibula en D (techo casi plano, hundido esa fraccion)."""
    R=[];C=[]
    for u in us:
        r=[]
        for k in range(n):
            an=2*PI*k/n-PI/2; c,s=math.cos(an),math.sin(an)
            if plano_sup is None: q=sup(P,L,u,an,exp)
            else:
                w,t,b=P(u); h=(t-b)*L
                q=V3(c*w*L,(u-.5)*L,t*L+(s*h if s<0 else -s*h*plano_sup))
            if rug: q+=V3(c,0,s)*(rui(q,7/L,semilla)*rug*L)
            r.append(q); C.append(col(q,s,c,u))
        R.append(r)
    anillos(M,R,C,m)

def aleta(M,borde,salida,T,col,m=PIEL,nv=4,sub=3):
    """borde de ataque y borde de salida, de la raiz a la punta."""
    A=curva(borde,sub); B=curva(salida,sub)
    lamina(M,A,B,nv,lambda u,v:T*(1-.82*u)*(math.sin(PI*min(1,v**.6*.93+.02)))+.0012,col,m)

def cono(M,base,punta,r,col,m=PIEL,lados=3,curva_=None):
    pts=[Vector(base)]+([Vector(curva_)] if curva_ else [])+[Vector(punta)]
    R=[r,r*.6,r*.03] if curva_ else [r,r*.03]
    M.tubo(pts,R,m,lados,False,col=lin(col))
def diente(M,base,punta,ancho,lado,dentro):
    base=Vector(base); l=Vector(lado).normalized()*ancho*.5; d=Vector(dentro).normalized()*ancho*.3
    V=[base-l,base+l,base+d,Vector(punta)]; F=[(0,1,3),(1,2,3),(2,0,3),(0,2,1)]
    c=(V[0]+V[1]+V[2]+V[3])/4
    F=[f if (V[f[1]]-V[f[0]]).cross(V[f[2]]-V[f[0]]).dot(V[f[0]]-c)>0 else f[::-1] for f in F]
    M.malla(V,F,PIEL,cols=[lin(MARFIL)]*4,suave=False)

def ojo(M,p,r,sg,iris=NEGRO,aro=(.45,.42,.30),parpado=(.2,.22,.23),res=(8,5)):
    p=Vector(p)
    esfera(M,p,r,aro,BRI,res[0],res[1],esc=(.7,1,1))
    esfera(M,p+V3(sg*r*.42,0,0),r*.68,iris,BRI,res[0]-1,res[1],esc=(.75,1,1))
    pts=[p+V3(sg*r*.45,math.cos(a)*r*1.05,math.sin(a)*r*1.02) for a in [2*PI*i/9 for i in range(10)]]
    M.tubo(pts,r*.22,PIEL,3,False,col=lin(parpado))

class Bicho:
    def __init__(s,n): s.n=n; s.m=Malla(n); s.h=[]
    def hijo(s,nombre,piv): x=Malla(nombre); s.h.append((x,Vector(piv))); return x

def mandibula(b,P,L,u0,uh,u1,n,nr,col_fuera,m=PIEL,piv_z=None,boca=BOCA,rug=0):
    piv=(0,(uh-.5)*L,(P(uh)[1] if piv_z is None else piv_z)*L)
    j=b.hijo(b.n+'_mandibula',piv)
    def col(p,s,c,u):
        if s>0.02: return mz(mz(boca,ENCIA,ss(.50,.76,abs(c))),col_fuera(p,-.6,c,u),ss(.86,.99,abs(c)))
        return col_fuera(p,s,c,u)
    loft(j,P,L,reparte(u0,u1,nr,1.1),n,col,m,plano_sup=.18,rug=rug)
    return j

def fila_dientes(M,L,xz,u0,u1,num,alto,ancho,abajo,frente=True,semilla=1):
    """xz(u)->(x_medio, z) del borde de la boca. abajo=True: cuelgan (arriba)."""
    rnd=random.Random(semilla); sz=-1 if abajo else 1
    pts=[]
    for i in range(num):
        u=u0+(u1-u0)*(i+.5 if abajo else i+.9)/num
        for sg in(-1,1): pts.append((u,sg))
    for u,sg in pts:
        x,z=xz(u); k=1-.45*(u-u0)/(u1-u0); h=alto*k*rnd.uniform(.8,1.12)
        x2,_=xz(min(u1,u+.01)); lado=V3(sg*(x2-x),.01*L,0)
        p=V3(sg*x,(u-.5)*L,z-sz*h*.18)
        diente(M,p,p+V3(-sg*h*.12+sg*.0, h*.18, sz*h),ancho*k,lado,(-sg,0,0))
    if frente:
        x,z=xz(u0); n=max(3,int(2*x/(ancho*1.1)))
        for i in range(n):
            a=-1+2*(i+.5 if abajo else i+.8)/n
            if abs(a)>1: continue
            p=V3(a*x,(u0-.5)*L-ancho*.6*(1-a*a),z-sz*alto*.18)
            diente(M,p,p+V3(0,alto*.2,sz*alto*rnd.uniform(.85,1.1)),ancho,(1,0,0),(0,1,0))

# ------------------------------------------------------------ tiburones
TORO=dict(L=2.6,
 cuerpo=[(0,.006,.000,-.008),(.012,.030,.016,-.019),(.035,.050,.033,-.027),(.07,.064,.050,-.029),(.12,.073,.069,-.028),(.165,.079,.081,-.038),(.20,.081,.088,-.072),(.27,.085,.101,-.095),(.36,.082,.106,-.096),(.46,.070,.094,-.082),(.56,.053,.072,-.062),(.66,.036,.049,-.041),(.74,.022,.031,-.026),(.80,.013,.022,-.018),(.84,.008,.015,-.013)],
 mand=[(.043,.006,-.042,-.047),(.055,.026,-.043,-.055),(.085,.043,-.040,-.064),(.125,.057,-.036,-.072),(.165,.068,-.033,-.074),(.20,.064,-.040,-.072),(.24,.038,-.055,-.072)],
 boca=(.05,.17),uh=.19,ojo=(.078,14),anillos=(44,26),grueso=1.1,
 lomo=(.33,.37,.39),vientre=(.86,.86,.83),
 d1=(.31,.47,.135),d2=(.66,.73,.042),pec=(.245,.34,.225,.46),cola=1.0)
TIGRE=dict(L=4.0,
 cuerpo=[(0,.022,.004,-.010),(.010,.050,.020,-.022),(.028,.066,.035,-.028),(.065,.076,.052,-.030),(.12,.082,.068,-.028),(.165,.085,.079,-.038),(.20,.086,.086,-.072),(.28,.088,.099,-.095),(.37,.080,.101,-.092),(.47,.064,.087,-.076),(.57,.047,.065,-.055),(.67,.031,.043,-.035),(.75,.018,.028,-.022),(.80,.011,.020,-.016),(.84,.007,.014,-.012)],
 mand=[(.027,.022,-.042,-.047),(.042,.048,-.043,-.055),(.075,.060,-.040,-.064),(.12,.069,-.036,-.072),(.165,.074,-.033,-.074),(.20,.068,-.040,-.072),(.24,.040,-.055,-.072)],
 boca=(.034,.17),uh=.19,ojo=(.07,13),
 lomo=(.31,.35,.34),vientre=(.83,.82,.76),
 d1=(.33,.47,.115),d2=(.66,.73,.038),pec=(.245,.34,.205,.45),cola=1.1,rayas=True)
MARTILLO=dict(L=3.4,
 cuerpo=[(0,.010,-.004,-.014),(.03,.028,.012,-.022),(.06,.038,.026,-.027),(.09,.047,.042,-.028),(.13,.055,.058,-.028),(.17,.062,.070,-.038),(.21,.068,.080,-.066),(.28,.074,.094,-.084),(.37,.070,.097,-.082),(.47,.056,.083,-.068),(.57,.042,.062,-.050),(.67,.028,.042,-.033),(.75,.017,.028,-.021),(.80,.011,.020,-.016),(.84,.007,.014,-.012)],
 mand=[(.078,.006,-.040,-.045),(.092,.024,-.040,-.052),(.12,.036,-.037,-.060),(.15,.046,-.034,-.064),(.18,.049,-.033,-.066),(.21,.042,-.042,-.064),(.235,.028,-.052,-.064)],
 boca=(.085,.175),uh=.19,ojo=None,
 lomo=(.36,.37,.35),vientre=(.85,.85,.82),
 d1=(.28,.43,.19),d2=(.66,.73,.035),pec=(.25,.33,.17,.42),cola=1.15,martillo=True)

def color_tib(D,L,P):
    lomo=D['lomo']; vien=D['vientre']; rayas=D.get('rayas')
    def col(p,s,c,u):
        lim=-.22+.20*rui(p,3.2/L*1.6,4)+.10*rui(p,11/L,8)+(.28*ss(.6,.8,u))-(.25*ss(.12,.05,u))
        k=mz(vien,lomo,ss(lim-.13,lim+.13,s))
        k=mz(k,(lomo[0]*.55,lomo[1]*.57,lomo[2]*.6),ss(.35,1,s)*.75)
        k=mz(k,(.55,.57,.56),ss(.05,.5,rui(p,9/L*2,11))*.22*ss(lim,lim+.3,s))
        if rayas and s>lim:
            f=u*19+.55*rui(p,7/L,21)+.25*math.sin(s*5)*(1 if s>0 else .3)
            r=ss(.50,.82,math.sin(f*2*PI))*ss(.12,.24,u)*ss(-.3,.3,s)
            r=max(r,ss(.2,.42,rui(p,26/L,33))*ss(.3,.7,s)*ss(.7,.4,u))
            k=mz(k,(.09,.11,.11),r*(.88-.4*ss(.62,.8,u)))
        k=mz(k,(k[0]*.80,k[1]*.80,k[2]*.82),max(0,rui(p,60/L,2))*1.1)
        k=mz(k,(min(1,k[0]*1.18),min(1,k[1]*1.18),min(1,k[2]*1.16)),max(0,rui(p,45/L,15))*.8)
        k=mz(k,(.30,.33,.34),ss(.10,.0,abs(s-lim-.42-.12*rui(p,8/L,6)))*ss(.35,.55,u)*ss(.85,.7,u)*.25)
        return tuple(max(0,min(1,x)) for x in k)
    return col

def tiburon(nombre,D,lod=False):
    L=D['L']; e=D.get('grueso',1.07); P=Perfil([(u,w*e,t*e,b*e) if .12<u<.7 else (u,w,t,b) for u,w,t,b in D['cuerpo']]); b=Bicho(nombre+('_l1' if lod else '')); M=b.m
    b0,b1=D['boca']; piel=color_tib(D,L,P)
    exp=lambda u:(1,1-.55*ss(b0-.02,b0+.01,u)*ss(D['uh']+.015,D['uh']-.02,u))
    def col(p,s,c,u):
        k=piel(p,s,c,u)
        if s<-.6 and b0+.002<u<D['uh']-.012 and abs(c)<.62: k=mz(k,BOCA,ss(-.6,-.85,s))
        return k
    Pm=Perfil(D['mand'])
    nu_,nn_=D.get('anillos',(46,26))
    loft(M,P,L,reparte(0,.84,28 if lod else nu_,1.2),7 if lod else nn_,col,PIEL,exp)
    lomo=D['lomo']; osc=(lomo[0]*.45,lomo[1]*.47,lomo[2]*.5); vien=D['vientre']
    sub=1 if lod else 2; nv=1 if lod else 4
    def ca(u,v,cara):
        k=mz(mz(lomo,osc,.35),osc,max(ss(.72,1,u)*.9,ss(.86,1,v)*.55))
        return mz(k,(.6,.62,.62),ss(.05,0,v)*.3)
    def cpar(u,v,cara):
        if cara<0: return mz(mz(vien,lomo,.12),osc,ss(.72,.95,u))
        return ca(u,v,cara)
    T=.022*L
    def vert(u0,u1,h,arriba=True):
        sg=1 if arriba else -1; z0=(P(u0)[1] if arriba else P(u0)[2]); z1=(P(u1)[1] if arriba else P(u1)[2]); d=u1-u0
        pt=lambda u,z:(0,(u-.5)*L,z*L)
        A=[pt(u0,z0-sg*.012),pt(u0+d*.30,z0+sg*h*.42),pt(u0+d*.62,z0+sg*h*.80),pt(u0+d*.98,z0+sg*h)]
        B=[pt(u1,z1-sg*.010),pt(u1-d*.12,z0+sg*h*.33),pt(u1-d*.07,z0+sg*h*.66),pt(u0+d*1.07,z0+sg*h*.975)]
        aleta(M,A,B,T*min(1,h*9+.25),ca,PIEL,nv,sub)
    u0,u1,h=D['d1']; vert(u0,u1,h)
    u0,u1,h=D['d2']; vert(u0,u1,h); vert(u0+.015,u1+.01,h*.85,False)
    ua,ub,env,ut=D['pec']
    for sg in(-1,1):
        w=P(ua+.04)[0]; z=(P(ua+.04)[2])*.55
        pt=lambda x,u,zz:(sg*x*L,(u-.5)*L,zz*L)
        A=[pt(w*.78,ua,z),pt(w+(env-w)*.34,ua+.045,z-.022),pt(w+(env-w)*.70,ua+.10,z-.045),pt(env,ut,z-.065)]
        B=[pt(w*.78,ub,z-.004),pt(w+(env-w)*.28,ub+.012,z-.022),pt(w+(env-w)*.62,ub+.052,z-.044),pt(env*1.005,ut+.008,z-.066)]
        aleta(M,A,B,T*1.05,cpar,PIEL,nv,sub)
        # pelvicas
        w=P(.60)[0]; z=P(.60)[2]*.8
        aleta(M,[pt(w*.5,.565,z),pt(w+.018,.60,z-.015),pt(w+.042,.635,z-.028)],[pt(w*.5,.62,z),pt(w+.012,.625,z-.012),pt(w+.044,.642,z-.029)],T*.45,cpar,PIEL,max(1,nv-2),1 if lod else 2)
    k=D['cola']; pt=lambda u,z:(0,(u-.5)*L,z*L)
    aleta(M,[pt(.79,.018),pt(.85,.050*k),pt(.91,.105*k),pt(1.0,.170*k)],[pt(.848,-.002),pt(.885,.030*k),pt(.93,.080*k),pt(.988,.158*k)],T*.75,ca,PIEL,max(1,nv-1),sub)
    aleta(M,[pt(.79,-.016),pt(.825,-.040),pt(.855,-.068),pt(.89,-.096*k)],[pt(.848,.004),pt(.868,-.022),pt(.878,-.052),pt(.893,-.092*k)],T*.7,ca,PIEL,max(1,nv-2),sub)
    # cabeza en martillo
    if D.get('martillo'):
        W=.145; ns=12 if lod else 28; na=8 if lod else 14; R=[];C=[]
        for i in range(ns+1):
            s_=-1+2*i/ns; a_=abs(s_)
            uf=.010+.034*a_**2.2-.0045*math.cos(a_*PI*3)*(1-a_*.3)
            ub_=.135-.048*ss(.08,.55,a_)+.016*ss(.6,1,a_)
            th=.052-.030*ss(.05,.6,a_)+.003*ss(.8,1,a_)
            if i in(0,ns): uf+=.012; ub_-=.008; th*=.6
            zc=-.008-.004*a_
            r=[]
            for j in range(na):
                an=2*PI*j/na-PI/2; cy,sz=math.cos(an),math.sin(an)
                u=(uf+ub_)/2+pw(cy,.85)*(ub_-uf)/2
                q=V3(s_*W*L,(u-.5)*L,zc*L+sz*th/2*L*(1-.35*max(0,cy)))
                r.append(q); C.append(mz(piel(q,sz*.9-.05,0,.06),mz(D['lomo'],(.1,.1,.1),.35),ss(.3,.9,sz)*.35))
            R.append(r)
        # anillos girando en (y,z) y avanzando en +x
        n=na; V=[p for r in R for p in r]
        F=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(ns) for j in range(n)]
        F+=[tuple(range(n))[::-1],tuple(range(ns*n,(ns+1)*n))]
        M.malla(V,F,PIEL,cols=[lin(c) for c in C])
        for sg in(-1,1):
            p=V3(sg*(W*L+.004),(.064-.5)*L,-.012*L)
            if lod: esfera(M,p,.011*L,NEGRO,BRI,6,4,esc=(.6,1,1))
            else: ojo(M,p,.0085*L,sg,aro=(.50,.49,.34),parpado=(.25,.26,.25))
    # ojos, branquias, nariz
    if D['ojo']:
        u,a=D['ojo']
        for sg in(-1,1):
            an=math.radians(a); q=sup(P,L,u,an if sg>0 else PI-an,exp,-.001*L)
            if lod: esfera(M,q,.010*L,NEGRO,BRI,6,4,esc=(.6,1,1))
            else: ojo(M,q,.0092*L,sg,aro=(.36,.37,.30),parpado=mz(D['lomo'],(0,0,0),.25))
    if not lod:
        for sg in(-1,1):
            for i in range(5):
                u=.205+.0165*i; a0,a1=-24+i*1.5,22-i*3.5
                pts=[]
                for j in range(6):
                    an=math.radians(a0+(a1-a0)*j/5)
                    uu=u+.010*(1-math.sin(PI*j/5))*0+.009*(j/5-.5)**2*4*.6
                    pts.append(sup(P,L,uu,an if sg>0 else PI-an,exp,.0006*L))
                M.tubo(pts,[.0004,.0018*L,.0022*L,.0021*L,.0016*L,.0004],PIEL,3,False,col=lin((.10,.07,.08)))
            q=sup(P,L,.026,-PI/2+sg*.95,exp,0)
            if D.get('martillo'): q=V3(sg*.075*L,(.012-.5)*L,-.013*L)
            esfera(M,q,.0045*L,(.06,.05,.05),PIEL,6,4,esc=(1.2,.55,.5))
    # mandibula y dientes
    if lod:
        loft(M,Pm,L,reparte(D['mand'][0][0],D['mand'][-1][0],7,1),8,lambda p,s,c,u:BOCA if s>.3 else piel(p,-.7,c,u),PIEL,plano_sup=.18)
        return b
    j=mandibula(b,Pm,L,D['mand'][0][0],D['uh'],D['mand'][-1][0],18,16,piel)
    def arr(u):
        w=P(u)[0]; x=min(Pm(u)[0]*1.04,w*.93); pb=exp(u)[1]; c=(x/w)**(1/pb); s=-math.sqrt(max(0,1-c*c))
        q=sup(P,L,u,math.atan2(s,c),exp)
        return x*L,q.z
    def aba(u): w,t,bb=Pm(u); return w*L*.90,t*L
    alt=.0115*L if L<3.9 else .0105*L
    fila_dientes(M,L,arr,b0+.004,b1-.012,13,alt,alt*.75,True,semilla=3)
    fila_dientes(j,L,aba,b0+.006,b1-.02,11,alt*.85,alt*.6,False,semilla=5)
    return b

# ------------------------------------------------------------ barracuda
def barracuda():
    L=1.4; b=Bicho('barracuda'); M=b.m
    P=Perfil([(.035,.003,-.002,-.007),(.06,.011,.008,-.012),(.11,.022,.022,-.013),(.17,.032,.040,-.016),(.23,.037,.052,-.046),(.32,.041,.063,-.062),(.46,.042,.066,-.064),(.60,.036,.056,-.054),(.73,.025,.038,-.036),(.83,.014,.022,-.021),(.88,.010,.019,-.018),(.90,.008,.019,-.018)])
    Pm=Perfil([(.0,.002,-.014,-.020),(.03,.008,-.016,-.028),(.08,.017,-.017,-.036),(.13,.025,-.017,-.043),(.18,.030,-.018,-.049),(.23,.027,-.030,-.050),(.26,.018,-.040,-.050)])
    plata=(.76,.80,.80); lomo=(.17,.25,.27); vien=(.93,.93,.90)
    def col(p,s,c,u):
        k=mz(plata,vien,ss(-.3,-.8,s)); k=mz(k,(.45,.55,.55),ss(.15,.5,s)); k=mz(k,lomo,ss(.5,.85,s))
        bar=ss(.45,.85,math.sin((u*19+.9*rui(p,9,3))*2*PI))*ss(.1,.4,s)*ss(.24,.3,u)
        k=mz(k,(.10,.15,.17),bar*.75)
        k=mz(k,(.05,.06,.07),ss(.30,.45,rui(p,24,7))*ss(-.5,-.2,s)*ss(.1,-.15,s)*ss(.5,.6,u)*.9)
        esc=math.sin(p.y*330+s*3)*math.sin(s*46+p.y*120)
        k=tuple(max(0,min(1,x+esc*.045*ss(.2,.28,u))) for x in k)
        if s<-.55 and .055<u<.19 and abs(c)<.7: k=mz(k,BOCA,ss(-.55,-.85,s))
        if u<.22: k=mz(k,(.30,.36,.36),ss(.0,.5,s)*.6)
        return k
    exp=lambda u:(1,1-.5*ss(.05,.08,u)*ss(.205,.17,u))
    loft(M,P,L,reparte(.035,.90,38,1.15),20,col,PLATA,exp)
    j=mandibula(b,Pm,L,0,.20,.26,12,12,lambda p,s,c,u:mz((.84,.86,.83),(.35,.40,.40),ss(-.4,.0,s)+ss(.06,.0,u)),PLATA,piv_z=-.018)
    T=.012*L; pt=lambda x,u,z:(x*L,(u-.5)*L,z*L)
    ca=lambda u,v,c:mz((.34,.40,.40),(.08,.10,.11),max(u*.8,ss(.75,1,v)*.7)+(.2 if int(v*9)%2 else 0))
    def vert(u0,u1,h,sg):
        z=lambda u:P(u)[1] if sg>0 else P(u)[2]; d=u1-u0
        aleta(M,[pt(0,u0,z(u0)-sg*.006),pt(0,u0+d*.35,z(u0)+sg*h*.65),pt(0,u0+d*.55,z(u0)+sg*h)],[pt(0,u1,z(u1)-sg*.006),pt(0,u1-d*.05,z(u1)+sg*h*.25),pt(0,u0+d*.7,z(u0)+sg*h*.94)],T*.7,ca,PLATA,3,2)
    vert(.40,.47,.055,1); vert(.66,.74,.052,1); vert(.68,.76,.045,-1)
    aleta(M,[pt(0,.875,.014),pt(0,.93,.055),pt(0,1.0,.108)],[pt(0,.915,0),pt(0,.945,.034),pt(0,.993,.100)],T,ca,PLATA,3,3)
    aleta(M,[pt(0,.875,-.014),pt(0,.93,-.055),pt(0,.995,-.100)],[pt(0,.915,0),pt(0,.942,-.032),pt(0,.987,-.092)],T,ca,PLATA,3,3)
    for sg in(-1,1):
        w=P(.28)[0]
        aleta(M,[pt(sg*w*.98,.265,-.012),pt(sg*(w+.012),.30,-.018),pt(sg*(w+.022),.35,-.022)],[pt(sg*w*.98,.285,-.032),pt(sg*(w+.010),.32,-.034),pt(sg*(w+.023),.355,-.024)],T*.4,ca,PLATA,2,2)
        w=P(.42)[0]
        aleta(M,[pt(sg*w*.45,.39,-.058),pt(sg*w*.8,.43,-.082),pt(sg*w*1.0,.47,-.092)],[pt(sg*w*.45,.44,-.062),pt(sg*w*.7,.455,-.078),pt(sg*w*1.02,.478,-.093)],T*.4,ca,PLATA,2,2)
        an=math.radians(24); q=sup(P,L,.135,an if sg>0 else PI-an,exp,-.001)
        ojo(M,q,.0105*L,sg,aro=(.72,.70,.48),parpado=(.35,.40,.40))
        # opercuio y preopercuio
        for u0,amp in((.228,.030),(.190,.018)):
            pts=[]
            for i in range(9):
                an=math.radians(-55+105*i/8); uu=u0+amp*math.cos((an-.0)*1.4)-amp*.5
                pts.append(sup(P,L,uu,an if sg>0 else PI-an,exp,.0004))
            M.tubo(pts,[.0005,.002,.0026,.003,.003,.0028,.0024,.0018,.0005],PLATA,3,False,col=lin((.22,.27,.28)))
        lat=[sup(P,L,u,(.10+.14*ss(.55,.25,u)) if sg>0 else PI-(.10+.14*ss(.55,.25,u)),exp,.0003) for u in reparte(.25,.87,10,1)]
        M.tubo(lat,.0016,PLATA,3,False,col=lin((.30,.36,.36)))
    def arr(u): x=min(Pm(u)[0]*1.02,P(u)[0]*.92); c=(x/P(u)[0])**(1/exp(u)[1]); q=sup(P,L,u,math.atan2(-math.sqrt(max(0,1-c*c)),c),exp); return x*L,q.z
    def aba(u): w,t,_=Pm(u); return w*L*.86,t*L
    fila_dientes(M,L,arr,.058,.165,8,.016,.007,True,False,semilla=7)
    fila_dientes(j,L,aba,.035,.165,9,.018,.007,False,False,semilla=9)
    for sg in(-1,1): cono(j,(sg*.006,(.018-.5)*L,-.018*L),(sg*.007,(.024-.5)*L,-.007),.0035,MARFIL)
    return b

# ------------------------------------------------------------ morena
def morena():
    L=1.9; b=Bicho('morena'); M=b.m
    P=Perfil([(0,.004,.000,-.005),(.012,.014,.012,-.008),(.035,.022,.022,-.008),(.065,.027,.036,-.008),(.095,.033,.056,-.018),(.135,.037,.066,-.042),(.19,.035,.061,-.048),(.32,.031,.050,-.046),(.55,.026,.044,-.042),(.75,.018,.032,-.031),(.90,.010,.018,-.017),(.985,.002,.003,-.003)])
    Pm=Perfil([(.010,.004,-.024,-.029),(.025,.013,-.022,-.036),(.055,.020,-.017,-.040),(.085,.025,-.013,-.045),(.11,.028,-.018,-.048),(.135,.022,-.030,-.046)])
    def mot(p,base,s):
        k=mz(base,(.56,.54,.18),ss(.0,-.7,s)*.6)
        k=mz(k,(.20,.27,.08),ss(-.45,.5,rui(p,5,5)))
        k=mz(k,(.05,.08,.03),ss(-.02,.38,rui(p,17,2))*.9)
        k=mz(k,(.70,.68,.30),ss(.12,.50,rui(p,21,9))*.65)
        return mz(k,(.10,.15,.05),ss(.4,1,s)*.4)
    verde=(.34,.42,.13)
    def col(p,s,c,u):
        k=mot(p,verde,s)
        if s<-.55 and .014<u<.11 and abs(c)<.65: k=mz(k,BOCA,ss(-.55,-.85,s))
        return k
    exp=lambda u:(1,1-.5*ss(.012,.03,u)*ss(.12,.09,u))
    loft(M,P,L,reparte(0,.985,45,1.1),22,col,PIEL,exp,rug=.0007)
    j=mandibula(b,Pm,L,.010,.11,.135,14,14,lambda p,s,c,u:mot(p,verde,s),piv_z=-.014,boca=BOCA)
    # aleta continua: lomo, punta de la cola y vientre
    def borde(us,sg,h):
        A=[];B=[]
        for u,hh in zip(us,h):
            z=P(u)[1] if sg>0 else P(u)[2]
            A.append(V3(0,(u-.5)*L,(z-sg*.006)*L)); B.append(V3(0,(u-.5+.012)*L,(z+sg*hh)*L))
        return A,B
    cf=lambda u,v,c:mz(mot(V3(0,u*L,v*.06),verde,.5),(.62,.60,.20),ss(.86,1,v)*.65)
    for sg,u0,n_ in((1,.13,18),(-1,.52,11)):
        us=[u0+(.992-u0)*i/n_ for i in range(n_+1)]
        hs=[.021*ss(0,.14,(u-u0)/(.99-u0))*(1-.45*ss(.8,.99,u))*(1+.06*math.sin(u*120))+.001 for u in us]
        A,B=borde(us,sg,hs)
        if sg<0: A,B=A,B
        lamina(M,A,B,2,lambda u,v:.010*(1-v)*(1-.7*u)+.0016,cf,PIEL)
    for sg in(-1,1):
        an=math.radians(34); q=sup(P,L,.042,an if sg>0 else PI-an,exp,0)
        ojo(M,q,.0072*L,sg,aro=(.88,.72,.20),parpado=(.16,.21,.07))
        q=sup(P,L,.128,-.12 if sg>0 else PI+.12,exp,0)
        esfera(M,q,.008*L,(.04,.04,.02),PIEL,8,5,esc=(.35,1.3,1))
        q=sup(P,L,.008,.9 if sg>0 else PI-.9,exp,0)
        cono(M,q,q+V3(sg*.003,-.012,.006),.006,(.62,.56,.18),PIEL,5)
        q=sup(P,L,.035,.95 if sg>0 else PI-.95,exp,0)
        cono(M,q,q+V3(sg*.001,-.002,.005),.004,(.55,.50,.18),PIEL,4)
        # pliegues de la garganta
        for i in range(3):
            pts=[sup(P,L,.088+.011*i+.004*k,(-.75+.16*k) if sg>0 else PI+.75-.16*k,exp,.0005) for k in range(5)]
            M.tubo(pts,[.0004,.0026,.003,.0024,.0004],PIEL,3,False,col=lin((.12,.15,.05)))
    def arr(u): x=min(Pm(u)[0]*1.03,P(u)[0]*.9); c=(x/P(u)[0])**(1/exp(u)[1]); q=sup(P,L,u,math.atan2(-math.sqrt(max(0,1-c*c)),c),exp); return x*L,q.z
    def aba(u): w,t,_=Pm(u); return w*L*.84,t*L
    fila_dientes(M,L,arr,.016,.085,9,.019,.0065,True,True,semilla=11)
    fila_dientes(j,L,aba,.018,.082,8,.017,.006,False,True,semilla=13)
    return b

# ------------------------------------------------------------ medusa
def medusa():
    b=Bicho('medusa'); M=b.m; R=.225; n=28; rnd=random.Random(5)
    def anillo(r,z,k_,onda=0):
        a=2*PI*k_/n; lob=abs(math.sin(a*7))
        rr=r*(1+onda*(lob-.6)*.09); return V3(math.cos(a)*rr,math.sin(a)*rr,z-onda*lob*.022)
    ext=[(.012,.135,0),(.075,.128,0),(.135,.105,0),(.18,.068,0),(.208,.024,.1),(.222,-.02,.5),(.214,-.055,1)]
    inte=[(.205,-.050,1),(.19,-.01,.3),(.16,.035,0),(.11,.068,0),(.055,.082,0),(.012,.084,0)]
    filas=ext+inte; V=[anillo(r,z,k,o) for r,z,o in filas for k in range(n)]; C=[]
    for i,(r,z,o) in enumerate(filas):
        for k in range(n):
            a=2*PI*k/n; base=(.62,.80,.95) if i<len(ext) else (.55,.62,.92)
            c=mz(base,(.95,.97,1),.6 if k%4==0 and 2<i<len(ext) else 0)      # canales radiales
            c=mz(c,(.80,.42,.75),(ss(.17,.215,r))*.75)
            C.append(lin(c))
    F=[(i*n+k,(i+1)*n+k,(i+1)*n+(k+1)%n,i*n+(k+1)%n) for i in range(len(filas)-1) for k in range(n)]
    F.append(tuple(range(n))); F.append(tuple(range((len(filas)-1)*n,len(filas)*n))[::-1])
    M.malla(V,F,MED,cols=C)
    # gonadas en herradura y estomago
    for q in range(4):
        a0=PI/2*q+PI/4; c=V3(math.cos(a0)*.07,math.sin(a0)*.07,.092)
        pts=[c+V3(math.cos(a0+t)*.038,math.sin(a0+t)*.038,.006*math.sin(i*2.1)) for i,t in enumerate([-2.4+4.8*i/10 for i in range(11)])]
        M.tubo(pts,[.002]+[.0085,.011]*4+[.0085,.002],BRI,5,False,col=lin((.92,.45,.72)))
    M.tubo([(0,0,.082),(0,0,.04),(0,0,-.03)],[.045,.028,.02],MED,8,True,col=lin((.80,.60,.90)))
    # brazos orales con volantes
    for q in range(4):
        a=PI/2*q; d=V3(math.cos(a),math.sin(a),0); l=V3(-d.y,d.x,0); A=[];B=[]
        nu=15
        for i in range(nu+1):
            u=i/nu; z=-.02-.82*u
            c=d*(.018+.075*math.sin(u*PI*.8))+l*(.04*math.sin(u*9+q*2))+V3(0,0,z)
            an=u*5.5+q; wd=l*math.cos(an)+d*math.sin(an); w=.038*(1-u)**.7+.003
            riz=.012*math.sin(i*2.6)*(1-u)
            A.append(c-wd*w+d*riz); B.append(c+wd*w-d*riz)
        lamina(M,A,B,2,lambda u,v:.004*(1-u)+.0012,lambda u,v,c:mz((.93,.72,.90),(.75,.48,.82),abs(v-.5)*2),MED)
    # tentaculos
    for k in range(22):
        a=2*PI*(k+.5)/22; d=V3(math.cos(a),math.sin(a),0); l=V3(-d.y,d.x,0)
        largo=1.55 if k%3==0 else rnd.uniform(.75,1.25); f=rnd.uniform(0,6); g=rnd.uniform(9,13)
        pts=[]
        for i in range(12):
            u=i/11
            pts.append(d*(.213-.03*math.sin(u*PI*.6)+.05*u*u)+d*(.018*math.sin(u*g+f)*u)+l*(.03*math.sin(u*g*.8+f*2)*u**.7)+V3(0,0,-.05-largo*u))
        rad=[.0048*(1-u/13)+.0006 for u in range(12)]
        M.tubo(pts,rad,MED,3,False,col=lin(mz((.85,.55,.88),(.70,.85,1),(k%2))))
        for i in(0,): esfera(M,d*.214+V3(0,0,-.05),.0065,(.98,.80,.95),BRI,6,4)
    return b

# ------------------------------------------------------------ raya latigo
def raya_latigo():
    b=Bicho('raya_latigo'); M=b.m; W=.80; NV=28; C0=.24
    yf=lambda a:-.66+.69*a**1.35-.035*math.sin(PI*a)*a
    yb=lambda a:.60-.56*a**1.7
    def geo(sx,v,cara):
        a=abs(sx); y0,y1=yf(a),yb(a)
        if a>.999: y0=y1-.012
        y=y0+(y1-y0)*v; x=sx*W
        cen=math.exp(-(x/.17)**2)*math.exp(-((y+.10)/.36)**2)
        fil=math.sin(PI*min(.985,.008+v*.985))**.75
        T=(.185*cen+.055*(1-a)**1.1+.006)*fil
        z=(.012+.028*a**2.5*a)
        z=.075*a**3
        return V3(x,y,z+T*(.72 if cara>0 else -.30))
    def col(q,sx,v,cara):
        if cara<0:
            k=mz((.92,.90,.84),(.78,.66,.60),ss(.1,.45,rui(q,6,3))*.6)
            return mz(k,(.45,.38,.30),max(ss(.72,1,abs(sx)),ss(.86,1,v),ss(.10,0,v))*.85)
        k=(.30,.27,.20); k=mz(k,(.18,.17,.13),ss(-.3,.45,rui(q,4,2))); k=mz(k,(.50,.46,.33),ss(.12,.55,rui(q,11,6))*.6)
        k=mz(k,(.10,.09,.08),ss(.2,.55,rui(q,14,12))*.6)
        k=mz(k,(.46,.40,.29),max(ss(.82,1,abs(sx)),ss(.9,1,v),ss(.08,0,v))*.7)
        return mz(k,(.14,.12,.10),math.exp(-(q.x/.035)**2)*.5)
    def parte(obj,s0,s1,ns,piv,tapa0,tapa1):
        # anillo cerrado por cada columna: arriba de morro a cola y abajo de vuelta
        R=[];C=[]
        for i in range(ns+1):
            sx=s0+(s1-s0)*i/ns
            vs=[.5-.5*math.cos(PI*j/NV) for j in range(NV+1)]; vs=[(v+j/NV)/2 for j,v in enumerate(vs)]
            r=[(v,1) for v in vs]+[(v,-1) for v in vs[-2:0:-1]]
            pts=[geo(sx,v,c) for v,c in r]
            C+= [lin(col(q,sx,v,c)) for q,(v,c) in zip(pts,r)]
            R.append([q-piv for q in pts])
        n=len(R[0]); V=[p for r in R for p in r]
        F=[(i*n+k,i*n+(k+1)%n,(i+1)*n+(k+1)%n,(i+1)*n+k) for i in range(ns) for k in range(n)]
        a_,bb,c_=V[F[n//4][0]],V[F[n//4][1]],V[F[n//4][3]]
        if (bb-a_).cross(c_-a_).z<0: F=[f[::-1] for f in F]; inv=True
        else: inv=False
        obj.malla(V,F,PIEL,cols=C)
        for hay,f in((tapa0,tuple(range(n))[::1 if inv else -1]),(tapa1,tuple(range(ns*n,(ns+1)*n))[::-1 if inv else 1])):
            if hay: obj.malla([V[k] for k in f],[tuple(range(n))],PIEL,cols=[C[k] for k in f],suave=False)
    parte(M,-C0,C0,6,V3(0,0,0),True,True)
    for sg,suf in((1,'i'),(-1,'d')):
        piv=V3(sg*C0*W,0,.002)
        a=b.hijo('raya_latigo_aleta_'+suf,piv)
        parte(a,sg*C0,sg*1.0,6,piv,True,True) if sg>0 else parte(a,-1.0,-C0,6,piv,True,True)
    for sg in(-1,1):
        esfera(M,(sg*.082,-.36,.100),.040,(.28,.24,.18),PIEL,8,5,esc=(.85,1.2,.75))
        ojo(M,(sg*.110,-.368,.108),.019,sg,aro=(.72,.62,.28),parpado=(.22,.19,.14),res=(7,4))
        esfera(M,(sg*.098,-.295,.108),.021,(.05,.04,.03),PIEL,8,5,esc=(.8,1.3,.35))
        aleta(M,[(sg*.05,.52,.02),(sg*.14,.60,.012),(sg*.17,.70,.008)],[(sg*.02,.62,.015),(sg*.07,.68,.01),(sg*.165,.715,.008)],.016,lambda u,v,c:(.24,.21,.16) if c>0 else (.8,.77,.7),PIEL,2,2)
        for i in range(5):
            y=-.20+i*.055
            p0=geo(sg*(.10-i*.004),(y-yf(.1))/(yb(.1)-yf(.1)),-1)
            M.tubo([p0+V3(-sg*.025,0,-.001),p0+V3(0,.012,-.002),p0+V3(sg*.03,.018,.0)],[.0008,.004,.0008],PIEL,3,False,col=lin((.35,.20,.18)))
    for sg in(-1,1): M.tubo([(sg*.045,-.52,-.012),(sg*.065,-.50,-.016),(sg*.08,-.49,-.012)],[.003,.009,.003],PIEL,4,False,col=lin((.24,.15,.15)))
    M.tubo([(-.075,-.44,-.022),(0,-.47,-.030),(.075,-.44,-.022)],[.004,.013,.004],PIEL,5,False,col=lin((.22,.13,.13)))
    for i in range(10):
        y=-.16+i*.068
        v=(y-yf(0))/(yb(0)-yf(0)); q=geo(0,v,1)
        cono(M,q+V3(0,0,-.004),q+V3(0,.022,.007),.007,(.42,.36,.25))
    pts=[V3(0,y,z) for y,z in((.34,-.004),(.50,.016),(.68,.030),(.85,.030),(1.05,.022),(1.30,.014),(1.55,.008),(1.82,.004),(2.02,.002))]
    pts=curva(pts,2); n=len(pts)
    M.tubo(pts,[(.046*(1-i/(n-1))**1.7+.0028)*min(1,.35+i*.19) for i in range(n)],PIEL,7,True,col=lin((.20,.18,.14)))
    for y0,l,z in((.86,.30,.055),(.99,.19,.055)):
        M.tubo([(0,y0,.045),(0,y0+l*.5,z+.012),(0,y0+l,z+.022)],[.011,.008,.0006],BRI,5,False,col=lin((.80,.74,.58)))
        for i in range(4):
            u=(i+2)/7
            for sg in(-1,1): cono(M,(sg*.006,y0+l*u,.047+.03*u),(sg*.015,y0+l*u-.016,.049+.03*u),.0028,(.85,.80,.64),BRI)
    return b

# ------------------------------------------------------------ leviatan
def leviatan():
    L=22.0; b=Bicho('leviatan'); M=b.m; rnd=random.Random(9)
    P=Perfil([(0,.001,.004,-.001),(.012,.010,.016,-.002),(.035,.021,.032,-.002),(.065,.031,.048,-.003),(.095,.037,.062,-.012),(.125,.038,.064,-.040),(.17,.029,.047,-.043),(.24,.030,.049,-.047),(.38,.033,.052,-.050),(.55,.027,.043,-.042),(.70,.019,.031,-.031),(.85,.010,.018,-.018),(.95,.004,.008,-.008),(.985,.001,.002,-.002)])
    Pm=Perfil([(.004,.002,-.020,-.025),(.015,.008,-.020,-.033),(.04,.018,-.018,-.044),(.07,.027,-.015,-.056),(.10,.034,-.012,-.064),(.122,.031,-.020,-.062),(.15,.015,-.030,-.046)])
    azul=(.045,.075,.135); vien=(.30,.27,.38)
    def col(p,s,c,u):
        lim=-.35+.25*rui(p,.9,3)
        k=mz(vien,azul,ss(lim-.2,lim+.25,s))
        k=mz(k,(.012,.018,.045),ss(.4,.95,s))
        k=mz(k,(.09,.16,.24),ss(.05,.4,rui(p,1.5,8))*ss(lim,.3,s)*.8)
        k=mz(k,(.02,.03,.06),ss(.2,.45,rui(p,4.2,2))*.7)
        plac=abs(math.sin(u*PI*95))
        if s<lim: k=mz(k,(.10,.08,.15),ss(.35,0,plac)*.8)
        else:
            esc=math.sin(u*520+s*9)*math.sin(s*23+u*170); k=tuple(max(0,x+esc*.028) for x in k)
        if s<-.55 and .01<u<.11 and abs(c)<.65: k=mz(k,BOCA,ss(-.55,-.85,s))
        return k
    exp=lambda u:(1,1-.5*ss(.008,.02,u)*ss(.125,.10,u))
    loft(M,P,L,reparte(0,.985,80,1.2),28,col,PIEL,exp,rug=.0009)
    j=mandibula(b,Pm,L,.004,.115,.15,18,18,col,piv_z=-.014,boca=BOCA,rug=.0006)
    z1=lambda u:P(u)[1]*L; y=lambda u:(u-.5)*L
    # cresta: espinas con membrana
    us=[.085+.0236*i for i in range(34)]
    alt=[]
    for i,u in enumerate(us):
        h=(.95*ss(.06,.16,u)*(1-.75*ss(.45,.95,u))+.18)*(1 if i%2==0 else .72)*rnd.uniform(.85,1.15)
        if i<3: h*=1.25
        alt.append(h)
        base=V3(0,y(u),z1(u)-.06); punta=base+V3(0,h*.75,h)
        M.tubo([base,base+V3(0,h*.22,h*.55),punta],[.055*h+.02,.03*h+.01,.004],PIEL,4,False,col=lin((.13,.17,.28)))
        if i%3==0: esfera(M,punta,.032,(.4,1,.9),LUZ,5,3)
    A=[];B=[]
    for i,u in enumerate(us):
        A.append(V3(0,y(u),z1(u)-.08)); h=alt[i]*.72; B.append(V3(0,y(u)+h*.66,z1(u)+h*.82))
        if i<len(us)-1:
            um=u+.0118; h=(alt[i]+alt[i+1])*.19
            A.append(V3(0,y(um),z1(um)-.08)); B.append(V3(0,y(um)+h*.6,z1(um)+h))
    lamina(M,A,B,2,lambda u,v:.05*(1-v)*(1-.6*u)+.006,lambda u,v,c:mz(mz((.035,.05,.12),(.05,.30,.36),ss(.45,1,v)),(.015,.02,.05),ss(.1,.4,rui((u*9,v,0),2))),PIEL)
    # quilla del vientre hacia la cola
    us=[.55+.44*i/18 for i in range(19)]
    A=[V3(0,y(u),P(u)[2]*L+.06) for u in us]
    B=[V3(0,y(u)+.25,P(u)[2]*L-(.55*math.sin(PI*(i+.5)/19)*(1.25 if i%2==0 else .85))) for i,u in enumerate(us)]
    lamina(M,A,B,2,lambda u,v:.05*(1-v)+.006,lambda u,v,c:mz((.04,.05,.12),(.05,.28,.34),v),PIEL)
    # aletas pectorales desflecadas y traseras
    def abanico(u0,env,nr,sg,caida):
        r0=sup(P,L,u0,-.45 if sg>0 else PI+.45,exp,-.05)
        puntas=[]
        for i in range(nr):
            f=i/(nr-1); d=V3(sg*(1-.55*f),.20+1.05*f,-caida-.12*f).normalized(); l=env*(1-.42*f)*rnd.uniform(.9,1.1)
            raiz=r0+V3(0,f*env*.28,-.04*f); m_=raiz+d*l*.55+V3(0,0,.16*l/env); p=raiz+d*l
            M.tubo([raiz,m_,p],[.085*env/2.6,.045*env/2.6,.005],PIEL,4,False,col=lin((.14,.19,.32)))
            puntas.append((raiz,raiz.lerp(p,.80)))
        for (a0,p0),(a1,p1) in zip(puntas,puntas[1:]):
            medio=p0.lerp(p1,.5).lerp(a0.lerp(a1,.5),.18)
            lamina(M,[a0,a0.lerp(p0,.5),p0],[a1,a0.lerp(a1,.5).lerp(medio,.55),p1],2,lambda u,v:.012,lambda u,v,c:mz((.03,.04,.10),(.05,.26,.33),u),PIEL)
    for sg in(-1,1):
        abanico(.175,3.1,6,sg,.38); abanico(.50,1.7,4,sg,.45)
    # cola
    pt=lambda u,z:(0,y(u),z)
    cc=lambda u,v,c:mz((.04,.06,.13),(.05,.30,.36),max(u,v*.6))
    aleta(M,[pt(.93,.10),pt(.97,.75),pt(1.01,1.35),pt(1.06,1.75)],[pt(.975,0),pt(1.0,.35),pt(1.015,.85),pt(1.052,1.70)],.10,cc,PIEL,3,3)
    aleta(M,[pt(.93,-.10),pt(.97,-.55),pt(1.0,-.90),pt(1.03,-1.15)],[pt(.975,0),pt(.995,-.3),pt(1.005,-.65),pt(1.025,-1.12)],.09,cc,PIEL,3,3)
    # branquias: tajos y volantes
    for sg in(-1,1):
        for i in range(4):
            pts=[sup(P,L,.128+.0085*i+.008*math.sin(PI*k/6)*-1+.006,(-.85+.27*k) if sg>0 else PI+.85-.27*k,exp,.012) for k in range(7)]
            M.tubo(pts,[.008,.04,.055,.055,.045,.03,.008],PIEL,4,False,col=lin((.13,.09,.13)))
        # ojos
        an=.55; q=sup(P,L,.052,an if sg>0 else PI-an,exp,-.02)
        esfera(M,q,.135,(.01,.02,.03),PIEL,12,8,esc=(.55,1.15,1))
        esfera(M,q+V3(sg*.055,0,0),.088,(.6,1,.9),LUZ,12,8,esc=(.45,1,1))
        esfera(M,q+V3(sg*.094,0,0),.05,NEGRO,BRI,8,6,esc=(.3,.28,1.2))
        # cejas y cuernos
        M.tubo([sup(P,L,u,(a_) if sg>0 else PI-a_,exp,f) for u,a_,f in((.032,.8,0),(.048,.92,.07),(.064,.95,.06),(.080,.93,0))],[.03,.085,.09,.02],PIEL,6,False,col=lin((.06,.09,.17)))
        for u,a_,l in((.075,.95,1.1),(.092,.72,.75),(.10,.35,.55),(.112,-.05,.7),(.108,-.45,.5)):
            q=sup(P,L,u,a_ if sg>0 else PI-a_,exp,-.04); d=V3(sg*math.cos(a_)*.5,.85,math.sin(a_)*.5).normalized()
            cono(M,q,q+d*l+V3(0,0,l*.12),.085*l,(.34,.34,.45),PIEL,5,q+d*l*.55)
        # puntos de luz
        for i in range(30):
            u=.16+.025*i; tam=.075*(1-.65*u)*(1.25 if i%4==0 else 1)
            a_=-.22+.10*math.sin(i*.9)
            q=sup(P,L,u,a_ if sg>0 else PI-a_,exp,.005)
            esfera(M,q,tam,(.3,1,.9),LUZ,6,4,esc=(.4,1.3,1))
            if i%2==0 and i<26:
                q=sup(P,L,u+.010,-.62 if sg>0 else PI+.62,exp,.005)
                esfera(M,q,tam*.55,(.3,1,.9),LUZ,6,4,esc=(.4,1,1))
        for i in range(5):
            q=sup(P,L,.028+.016*i,.12 if sg>0 else PI-.12,exp,.004); esfera(M,q,.022,(.3,1,.9),LUZ,6,4)
        # barbillones
        for u,l in((.03,1.1),(.065,1.6)):
            q=V3(sg*Pm(u)[0]*L*.7,y(u),Pm(u)[2]*L*.9)
            j_piv=V3(0,y(.115),-.014*L)
            pts=[q,q+V3(sg*l*.15,l*.2,-l*.45),q+V3(sg*l*.2,l*.6,-l*.65),q+V3(sg*l*.18,l*1.05,-l*.6)]
            j.tubo(curva(pts,2),[.04*(1-i/7)+.004 for i in range(7)],PIEL,3,False,col=lin((.14,.12,.22)))
            esfera(j,pts[-1],.035,(.3,1,.9),LUZ,6,4)
    # senuelo
    base=V3(0,y(.058),z1(.058)-.05)
    pts=curva([base,base+V3(0,-.20,.85),base+V3(0,-.95,1.35),base+V3(0,-1.75,1.15),base+V3(0,-2.05,.62)],5)
    M.tubo(pts,[.075*(1-i/(len(pts)-1))+.018 for i in range(len(pts))],PIEL,6,False,col=lin((.08,.10,.20)))
    q=pts[-1]+V3(0,0,-.12); esfera(M,q,.14,(.55,1,.92),LUZ,14,10,esc=(1,1,1.2))
    for i in range(6):
        a=i*PI/3; d=V3(math.cos(a),math.sin(a),0)
        M.tubo([q+d*.10+V3(0,0,-.08),q+d*.22+V3(0,0,-.30),q+d*.18+V3(0,0,-.55-.1*(i%2))],[.022,.012,.004],PIEL,3,False,col=lin((.10,.16,.28)))
        esfera(M,q+d*.18+V3(0,0,-.55-.1*(i%2)),.022,(.3,1,.9),LUZ,5,3)
    # dientes de aguja
    def arr(u): x=min(Pm(u)[0]*1.04,P(u)[0]*.92); c=(x/P(u)[0])**(1/exp(u)[1]); q=sup(P,L,u,math.atan2(-math.sqrt(max(0,1-c*c)),c),exp); return x*L,q.z
    def aba(u): w,t,_=Pm(u); return w*L*.9,t*L
    for obj,f,sz,num in((M,arr,-1,17),(j,aba,1,16)):
        for i in range(num):
            u=.010+.092*(i+(.5 if sz<0 else 1.0))/num
            h=(.78 if i%3==0 else .38)*(1-.35*i/num)*rnd.uniform(.85,1.15)
            for sg in(-1,1):
                x,z=f(u); p=V3(sg*x,y(u),z-sz*.04)
                obj.tubo([p,p+V3(sg*h*.16,0,sz*h*.55),p+V3(sg*h*.04,h*.22,sz*h)],[.036*(1 if i%3==0 else .75),.019,.002],BRI,4,False,col=lin((.72,.78,.74)))
        x,z=f(.010)
        for i in range(6):
            a=-1+2*(i+.5)/6; h=.42 if i in(1,4) else .22; p=V3(a*x,y(.010)-.05*(1-a*a),z-sz*.04)
            obj.tubo([p,p+V3(a*.03,-.06,sz*h*.55),p+V3(a*.03,.0,sz*h)],[.032,.017,.002],BRI,4,False,col=lin((.72,.78,.74)))
    return b

# ------------------------------------------------------------ guardian del cenote
def roca(M,c,ejes,r,col,semilla,nu=7,nv=4):
    """Placa de caliza: casquete facetado e irregular. ejes: (tangente, lado, normal)."""
    rnd=random.Random(semilla); t,l,nn=ejes; V=[];C=[];F=[]
    filas=[(1.08,-.06),(.98,.10),(.78,.13),(.34,.15)]
    for i,(rr,h) in enumerate(filas):
        for k in range(nu):
            a=2*PI*(k+.5*(i%2))/nu; j=rnd.uniform(.78,1.18) if i else rnd.uniform(.9,1.1)
            p=c+t*(math.cos(a)*r[0]*rr*j)+l*(math.sin(a)*r[1]*rr*j)+nn*(h*r[2]*rnd.uniform(.7,1.35))
            V.append(p); C.append(lin(col(p,i)))
    for i in range(len(filas)-1):
        for k in range(nu): F.append((i*nu+k,i*nu+(k+1)%nu,(i+1)*nu+(k+1)%nu,(i+1)*nu+k))
    F.append(tuple((len(filas)-1)*nu+k for k in range(nu)))
    a_,bb,cc=V[F[-1][0]],V[F[-1][1]],V[F[-1][2]]
    if (bb-a_).cross(cc-a_).dot(nn)<0: F=[f[::-1] for f in F]
    M.malla(V,F,MATE,cols=C,suave=False)

def guardian():
    L=5.5; b=Bicho('guardian'); M=b.m; rnd=random.Random(21)
    P=Perfil([(0,.040,.012,-.020),(.012,.068,.028,-.022),(.04,.090,.044,-.022),(.09,.101,.062,-.022),(.14,.102,.070,-.026),(.18,.096,.070,-.055),(.215,.070,.063,-.060),(.26,.076,.078,-.068),(.36,.092,.095,-.078),(.47,.086,.092,-.074),(.57,.060,.070,-.055),(.66,.040,.052,-.040),(.78,.024,.038,-.030),(.90,.012,.022,-.018),(.98,.003,.006,-.005)])
    Pm=Perfil([(.008,.038,-.027,-.040),(.025,.068,-.027,-.052),(.06,.087,-.026,-.062),(.11,.095,-.025,-.070),(.16,.088,-.027,-.072),(.195,.064,-.040,-.068),(.215,.04,-.05,-.064)])
    piel=(.86,.72,.68); palido=(.93,.89,.82); rosa=(.82,.50,.50)
    def col(p,s,c,u):
        k=mz(palido,piel,ss(-.5,.4,s))
        k=mz(k,(.74,.58,.58),ss(.0,.4,rui(p,2.6,4))*.6); k=mz(k,(.95,.92,.86),ss(.15,.45,rui(p,5.5,9))*.6)
        k=mz(k,(.50,.38,.40),ss(.20,.42,rui(p,8,14))*.7*ss(-.2,.3,s))
        k=mz(k,(.62,.62,.52),ss(.0,.4,rui(p,1.3,40))*.5*ss(0,.5,s))
        pli=ss(.85,1,math.sin(u*PI*76))*ss(.27,.32,u)*ss(.7,.62,u)*ss(.75,.2,abs(s))
        k=mz(k,(.60,.45,.45),pli*.55)
        if s<-.5 and .01<u<.18 and abs(c)<.75: k=mz(k,BOCA,ss(-.5,-.8,s))
        return k
    exp=lambda u:(1-.22*ss(.2,.1,u),1-.62*ss(.0,.02,u)*ss(.19,.16,u))
    loft(M,P,L,reparte(0,.98,36,1.15),22,col,PIEL,exp,rug=.0016)
    j=mandibula(b,Pm,L,.008,.175,.215,16,16,col,piv_z=-.03,boca=BOCA)
    y=lambda u:(u-.5)*L
    # aleta continua de la cola
    for sg,u0,H in((1,.55,.075),(-1,.62,.052)):
        n_=20; us=[u0+(1.0-u0)*i/n_ for i in range(n_+1)]
        A=[V3(0,y(u),((P(u)[1] if sg>0 else P(u)[2])-sg*.008)*L) for u in us]
        B=[V3(0,y(u)+.06,((P(u)[1] if sg>0 else P(u)[2])+sg*H*ss(0,.3,(u-u0)/(1-u0))*(1-ss(.86,1,u)*.75)*(1+.07*math.sin(u*70)))*L) for u in us]
        lamina(M,A,B,3,lambda u,v:.055*(1-v)*(1-.6*u)+.006,lambda u,v,c:mz(mz(piel,rosa,v*.8),(.95,.82,.80),ss(.2,.45,rui((u*7,v*2,0),2))*.5),PIEL)
    # branquias externas: tres pares con filamentos
    for sg in(-1,1):
        for i,(u,a_,l) in enumerate(((.172,.85,1.0),(.186,.42,.95),(.196,-.02,.80))):
            q=sup(P,L,u,a_ if sg>0 else PI-a_,exp,-.05)
            d=V3(sg*(.75+.1*i),.55+.12*i,.62-.34*i).normalized()
            pts=curva([q,q+d*l*.40+V3(0,0,.07),q+d*l*.72+V3(0,.10,.06),q+d*l*.92+V3(0,.26,-.02)],4)
            n=len(pts)
            M.tubo(pts,[.075*(1-k/(n-1))**.8+.012 for k in range(n)],PIEL,6,False,col=lin((.72,.34,.36)))
            for k in range(2,n,2):
                t=(pts[min(k+1,n-1)]-pts[k-1]).normalized(); lat=t.cross(V3(0,0,1)).normalized(); arr=lat.cross(t)
                for f,m_ in enumerate((-arr+lat*.6,-arr-lat*.6,lat*sg*.4+arr)):
                    dd=(m_.normalized()+t*.7).normalized(); ll=(.24 if f<2 else .15)*(1-.45*k/n)*rnd.uniform(.8,1.2)
                    M.tubo([pts[k],pts[k]+dd*ll*.6+V3(0,0,-.02),pts[k]+dd*ll+V3(0,.02,-.07)],[.017,.012,.003],PIEL,3,False,col=lin(mz((.80,.30,.34),(.93,.55,.55),rnd.random())))
    # cara ciega: bultos sin ojo, poros y labio
    for sg in(-1,1):
        q=sup(P,L,.062,.68 if sg>0 else PI-.68,exp,-.035)
        esfera(M,q,.082,(.82,.68,.66),PIEL,9,6,esc=(1,1.15,.62))
        M.tubo([q+V3(sg*.05,-.07,.028),q+V3(sg*.062,0,.038),q+V3(sg*.05,.07,.028)],[.004,.011,.004],PIEL,4,False,col=lin((.48,.30,.32)))
        q=sup(P,L,.008,.55 if sg>0 else PI-.55,exp,0); esfera(M,q,.026,(.35,.20,.22),PIEL,8,5,esc=(1,.6,.7))
        for k in range(6):
            q=sup(P,L,.022+.022*k,(.20+.12*math.sin(k*2.4)) if sg>0 else PI-.20-.12*math.sin(k*2.4),exp,-.004)
            esfera(M,q,.014,(.58,.42,.44),PIEL,5,3)
        lab=[]
        for k in range(12):
            u=.012+.165*k/11; w=P(u)[0]; x=w*.985; c=(x/w)**(1/exp(u)[1]); s=-math.sqrt(max(0,1-c*c))
            lab.append(sup(P,L,u,math.atan2(s,c) if sg>0 else PI-math.atan2(s,c),exp,0))
        M.tubo(lab,.013,PIEL,4,True,col=lin((.62,.52,.52)))
    # dientes pequenos y romos
    for obj,zf,sz in((M,lambda u:-.022*L,-1),(j,lambda u:Pm(u)[1]*L,1)):
        for k in range(16):
            a=-1+2*(k+.5)/16
            u=.012+.09*abs(a)**2; x=a*Pm(max(.03,u))[0]*L*.92
            p=V3(x,y(u+.006),zf(u)-sz*.015)
            obj.tubo([p,p+V3(0,.012,sz*.062)],[.017,.004],PIEL,4,False,col=lin((.90,.86,.74)))
    # patas
    def pata(obj,hombro,codo,pie,r,sg,piv):
        h,c,f=Vector(hombro)-piv,Vector(codo)-piv,Vector(pie)-piv
        pts=curva([h,h.lerp(c,.55)+V3(sg*.03,0,.02),c,c.lerp(f,.55),f],2); n=len(pts)
        rad=[r*(1.25-.75*ss(0,.8,k/(n-1))) for k in range(n)]
        R=[];C=[]
        obj.tubo(pts,rad,PIEL,10,True,col=lin(mz(piel,palido,.3)))
        esfera(obj,f,r*.72,mz(piel,palido,.3),PIEL,8,5,esc=(1.25,1.2,.55))
        for k,(an,l) in enumerate(((-8,.20),(28,.28),(64,.29),(104,.21))):
            a=math.radians(an); d=V3(sg*math.sin(a),-math.cos(a),0)
            p0=f+d*r*.3; p1=f+d*(r*.5+l*.6)+V3(0,0,-.03); p2=f+d*(r*.5+l)+V3(0,0,-.055)
            obj.tubo([p0,p1,p2],[r*.34,r*.21,r*.16],PIEL,5,False,col=lin(mz(piel,rosa,.35)))
            esfera(obj,p2,r*.19,(.84,.55,.55),PIEL,5,3)
    for sg,suf in((1,'i'),(-1,'d')):
        piv=V3(sg*P(.29)[0]*L*.78,y(.29),-.022*L)
        a=b.hijo('guardian_aleta_'+suf,piv)
        pata(a,piv,(sg*.82,y(.30)+.05,-.42),(sg*1.02,y(.265),-.70),.175,sg,piv)
        pata(M,(sg*P(.56)[0]*L*.72,y(.56),-.02*L),(sg*.66,y(.575),-.40),(sg*.80,y(.55),-.66),.15,sg,V3(0,0,0))
    # placas de caliza y musgo
    def cal(p,i):
        k=mz((.52,.47,.36),(.72,.67,.54),ss(-.2,.3,rui(p,3,31))); k=mz(k,(.34,.31,.25),ss(.1,.4,rui(p,7,5))*.75)
        if i==0: k=mz(k,(.24,.21,.16),.7)
        musgo=ss(.06,.30,rui(p,2.4,44)+(.06 if i>=2 else -.12))
        return mz(k,mz((.15,.20,.08),(.31,.35,.15),ss(-.2,.3,rui(p,14,3))),musgo*.9)
    def placa(u,an,rx,ry,rz,sem):
        q=sup(P,L,u,an,exp,0); tu=(sup(P,L,u+.01,an,exp)-sup(P,L,u-.01,an,exp)).normalized()
        al=(sup(P,L,u,an+.05,exp)-sup(P,L,u,an-.05,exp)).normalized(); nn=al.cross(tu).normalized()
        if nn.dot(q-V3(0,q.y,0))<0: nn=-nn
        roca(M,q,(tu,al,nn),(rx,ry,rz),cal,sem)
        return q+nn*rz*.3,nn
    sem=100; tufos=[]
    u=.215
    while u<.70:
        k=1-.6*ss(.45,.70,u)
        tufos.append(placa(u,PI/2+rnd.uniform(-.05,.05),.23*k,.22*k,.27*k,sem))
        for sg in(-1,1): tufos.append(placa(u+.022,PI/2+sg*(.52+rnd.uniform(-.06,.06)),.19*k,.19*k,.19*k,sem+1+(sg>0)))
        if .30<u<.52:
            for sg in(-1,1): placa(u+.004,PI/2+sg*(.92+rnd.uniform(-.08,.08)),.14*k,.13*k,.12*k,sem+3+(sg>0))
        u+=.074*k+.008; sem+=7
    for u,a_,r in((.105,PI/2,.20),(.14,PI/2-.55,.14),(.14,PI/2+.55,.14),(.165,PI/2,.16),(.075,PI/2+.2,.10)):
        tufos.append(placa(u,a_,r*1.1,r,r*.75,sem)); sem+=1
    # matas de musgo colgando
    for i,(q,nn) in enumerate(tufos):
        if i%3: continue
        for k in range(3):
            d=V3(rnd.uniform(-.09,.09),rnd.uniform(-.09,.09),0)
            p=q+d; p2=p+nn*rnd.uniform(.03,.07)+V3(rnd.uniform(-.04,.04),rnd.uniform(0,.07),rnd.uniform(-.04,.01))
            M.tubo([p-nn*.03,p2],[.020,.003],MATE,3,False,col=lin(mz((.16,.27,.06),(.40,.48,.14),rnd.random())))
    return b

# ------------------------------------------------------------ montaje y fotos
CRIATURAS=dict(
    tiburon=lambda:tiburon('tiburon',TORO), tiburon_tigre=lambda:tiburon('tiburon_tigre',TIGRE), martillo=lambda:tiburon('martillo',MARTILLO),
    barracuda=barracuda, morena=morena, medusa=medusa, raya_latigo=raya_latigo, leviatan=leviatan, guardian=guardian,
    tiburon_l1=lambda:tiburon('tiburon',TORO,True), tiburon_tigre_l1=lambda:tiburon('tiburon_tigre',TIGRE,True), martillo_l1=lambda:tiburon('martillo',MARTILLO,True))

def objeto(s): o=s.objeto(); normales(o); return o
def construye():
    objs=[]; grupos={}
    for n,f in CRIATURAS.items():
        b=f(); c=objeto(b.m); G=[c]
        for m,piv in b.h:
            if m.n.endswith('_mandibula') or n=='leviatan': m.v=[tuple(Vector(v)-piv) for v in m.v]   # aletas y patas ya vienen relativas
            o=objeto(m); o.parent=c; o.location=piv; G.append(o)
        assert c.name==n, (c.name,n)
        objs+=G; grupos[n]=G
        print('TRIS %-18s %5d  %s'%(n,sum(tris(o) for o in G),' '.join('%s=%d'%(o.name,tris(o)) for o in G[1:])))
    return objs,grupos

def fotos(grupos,solo,tmp):
    import vehiculos as V
    os.makedirs(tmp,exist_ok=True); S=bpy.context.scene; bpy.context.view_layer.update()
    for n,G in grupos.items():
        if solo and n not in solo: continue
        if not solo and n.endswith('_l1') and n!='tiburon_l1': continue
        pts=[o.matrix_world@v.co for o in G for v in o.data.vertices]
        lo=Vector(min(p[i] for p in pts) for i in range(3)); hi=Vector(max(p[i] for p in pts) for i in range(3)); c=(lo+hi)/2
        for o in S.objects: o.hide_render=True
        for o in G: o.hide_render=False
        vistas=[((1,-.04,.06),'lado'),((.62,-1,.22),'frente34'),((.75,-.65,-.38),'bajo')]
        if n in('raya_latigo','guardian'): vistas[0]=((.35,-.15,1),'alto')
        if n=='medusa': vistas=[((1,-.3,.1),'lado'),((.7,-.7,.55),'alto'),((.5,-.8,-.5),'bajo')]
        rutas=[]
        for i,(d,_) in enumerate(vistas):
            d=Vector(d).normalized(); der=d.cross(Vector((0,0,1))).normalized(); arr=der.cross(d)
            if arr.z<0: arr=-arr
            fx,fy=36/70/2,36/70/2*560/800
            dist=max(max(abs((p-c).dot(der))/fx+(p-c).dot(d),abs((p-c).dot(arr))/fy+(p-c).dot(d)) for p in pts)*1.08
            ruta=os.path.join(tmp,'%s_%d.png'%(n,i)); foto(ruta,c+d*dist,c,lente=70,w=800,h=560,muestras=20); rutas.append(ruta)
        V.hoja_fotos(rutas,os.path.join(CAPT,'criaturas-%s.jpg'%n))

def main():
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    solo=next((a[7:].split(',') for a in args if a.startswith('--solo=')),None)
    limpia(); objs,grupos=construye()
    ruta=os.path.join(comun.RAIZ,'web','glb','criaturas.glb'); nueva=ruta[:-4]+'_nuevo.glb'
    exporta(objs,nueva); os.replace(nueva,ruta)
    f=next((a for a in args if a.startswith('--fotos')),None)
    if f: fotos(grupos,solo,f[8:] if '=' in f else os.path.join(bpy.app.tempdir,'criaturas'))
if __name__=='__main__': main()
