"""Vehiculos 2: helicoptero, quad, kayak (con su pala) y paracaidas. Mismos ejes que vehiculos.py:
   frente hacia -Y, +X es la izquierda del conductor, metros, sin marcas.
   blender -b --factory-startup -P blender/vehiculos2.py [-- --fotos] [--solo=helicoptero,quad,kayak,paracaidas,lejos] [--tmp=carpeta]
   Salidas: web/glb/vehiculos2.glb y web/datos/vehiculos2.json.
   - z=0: suelo (helicoptero, quad), linea de flotacion (kayak), hombros de la persona (paracaidas).
   - helicoptero_rotor gira sobre su Z de Blender (Y en el juego); helicoptero_rotorcola, sobre X.
   - quad_manillar gira sobre su Z local. quad_rueda gira en X. pala: origen en el centro del mango, eje largo X.
   - asientos z = altura de la superficie del asiento - 0,42 (el criterio de coche).
   - volante [x,y,z,ancho entre manos]."""
import sys,os,math,json,tempfile
sys.dont_write_bytecode=True
AQUI=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,AQUI)
import bpy,comun
from comun import *
from muebles import piel,anillo,torno,bola,barrido,seccion,curva,normales,tris,T
import vehiculos as V
from vehiculos import V3,curvaY,suaviza,loft,aro,EJE_X,cb,asiento,rot_volante,hoja_fotos,maniqui,objeto
PI=math.pi

# ---------------------------------------------------------------- utiles
def solido(s,anillos,m,M=None,tapa0=True,tapa1=True,mats=None,suave=True):
    """Une anillos y orienta las caras hacia fuera por el volumen con signo (vale para barridos en cualquier eje)."""
    A=[[Vector(p) for p in R] for R in anillos]; n=len(A[0])
    c=sum((p for R in A for p in R),Vector())/(n*len(A)); vol=0
    def t(a,b,d): return (a-c).dot((b-c).cross(d-c))
    for i in range(len(A)-1):
        for k in range(n):
            a,b,d,e=A[i][k],A[i][(k+1)%n],A[i+1][(k+1)%n],A[i+1][k]; vol+=t(a,b,d)+t(a,d,e)
    for R,inv in((A[0],True),(A[-1],False)):
        for k in range(1,n-1): vol+=t(R[0],R[k+1],R[k]) if inv else t(R[0],R[k],R[k+1])
    if vol<0: A=[R[::-1] for R in A]
    piel(s,A,m,M,tapa0,tapa1,mats=mats,suave=suave)
def rejilla(s,P,ni,nj,matf,dentro=False):
    """Superficie de ni x nj puntos; matf(i,j)->material o None (hueco)."""
    base=len(s.v)
    for i in range(ni):
        for j in range(nj): s.v.append(tuple(P(i,j)))
    for i in range(ni-1):
        for j in range(nj-1):
            m=matf(i,j)
            if m is None: continue
            f=(i*nj+j,(i+1)*nj+j,(i+1)*nj+j+1,i*nj+j+1)
            if dentro: f=f[::-1]
            s.f.append(tuple(base+k for k in f)); s.m.append(s._mi(m)); s.uv.append(None); s.suave.append(True); s.col.append(None)
def perfil_ala(cuerda,grosor,n=5):
    """[(c,t)]: c a lo largo de la cuerda (0 = borde de ataque), t grosor."""
    xs=[.5-.5*math.cos(PI*i/n) for i in range(n+1)]
    f=lambda x:grosor*(1.48*math.sqrt(x)-.63*x-1.76*x*x+1.42*x**3-.5*x**4)
    return [(x*cuerda,f(x)) for x in xs]+[(x*cuerda,-f(x)*.6) for x in xs[-2:0:-1]]
def caja_p(s,c,dim,m,r=.02,M=None,seg=1):
    cb(s,tuple(c[i]-dim[i]/2 for i in range(3)),tuple(c[i]+dim[i]/2 for i in range(3)),m,r,seg,M)
def muelle(s,a,b,R,r,m,vueltas=7,por=8,lados=4):
    a,b=Vector(a),Vector(b); d=(b-a).normalized(); u=d.orthogonal().normalized(); w=d.cross(u)
    n=vueltas*por; pts=[a.lerp(b,i/n)+(u*math.cos(2*PI*i/por)+w*math.sin(2*PI*i/por))*R for i in range(n+1)]
    s.tubo(pts,r,m,lados,False)

# ================================================================ HELICOPTERO
# secciones del fuselaje: y, medio ancho, z de abajo, z de arriba
F_T=[(-5.40,.06,1.20,1.32),(-5.34,.27,1.04,1.50),(-5.18,.47,.90,1.69),(-4.90,.66,.76,1.90),(-4.45,.82,.66,2.10),(-3.90,.91,.60,2.23),
     (-3.20,.94,.58,2.30),(-2.40,.94,.58,2.31),(-1.85,.90,.60,2.29),(-1.30,.74,.72,2.24),(-.70,.52,1.02,2.18),(-.10,.33,1.36,2.10),
     (.60,.25,1.54,2.05),(1.80,.20,1.64,2.04),(3.40,.15,1.76,2.04),(4.90,.10,1.87,2.05),(5.20,.04,1.93,2.01)]
_fw=curvaY([(a,b) for a,b,_,_ in F_T]); _fz0=curvaY([(a,c) for a,_,c,_ in F_T]); _fz1=curvaY([(a,d) for a,_,_,d in F_T])
def FP(y,a,fuera=0.0):
    """Punto del fuselaje: a en grados, -90 abajo, 0 costado +X, 90 arriba."""
    w=_fw(y); z0=_fz0(y); z1=_fz1(y); zc=(z0+z1)/2; h=(z1-z0)/2
    r=math.radians(a); c,sn=math.cos(r),math.sin(r); e=.78
    x=w*math.copysign(abs(c)**e,c); z=zc+h*math.copysign(abs(sn)**e,sn)
    if fuera:
        nx=x/max(w*w,1e-4); nz=(z-zc)/max(h*h,1e-4); k=math.hypot(nx,nz) or 1; x+=nx/k*fuera; z+=nz/k*fuera
    return Vector((x,y,z))
def F_x(y,z):
    """Medio ancho del fuselaje a la altura z."""
    z0=_fz0(y); z1=_fz1(y); zc=(z0+z1)/2; h=(z1-z0)/2; k=max(-1,min(1,(z-zc)/h))
    sn=math.copysign(abs(k)**(1/.78),k); return _fw(y)*max(0,1-sn*sn)**(.78/2)
def vidrio_h(y,a):
    """a ya reflejado a [-90,90]."""
    if y<-4.62: return -30<a<90
    if y<-4.38: return -12<a<90
    if y<-4.18: return 2<a<90
    if y<-1.92:
        if -3.12<y<-2.98: return False
        if 2<a<56: return True
        if y<-3.55 and 56<=a<68: return True
    if -4.95<y<-4.25 and -64<a<-34: return True      # ventanillas de los pies
    return False
def fuselaje(s):
    ys=sorted({a for a,*_ in F_T}|{-5.28,-5.05,-4.75,-4.62,-4.38,-4.25,-4.18,-4.95,-4.0,-3.70,-3.55,-3.35,-3.12,-2.98,-2.75,-2.55,-2.2,-1.92,-1.6,-1.0,-.4,.25,1.2,2.6,4.2})
    base=[-90,-78,-64,-49,-34,-30,-20,-12,-5,2,11,20,29,38,47,56,62,68,74,80,85,90]
    As=base+[180-a for a in base[-2::-1]]
    def refl(a): return a if a<=90 else 180-a
    def mt(i,j):
        y=(ys[i]+ys[i+1])/2; a=refl((As[j]+As[j+1])/2)
        if vidrio_h(y,a): return 'vidrio_coche'
        if a<-52 and y<.2: return 'metal_negro' if y>-4.3 and a<-70 else 'pintura'
        return 'pintura'
    rejilla(s,lambda i,j:FP(ys[i],As[j]),len(ys),len(As),mt)
    for y,sg in((ys[0],-1),(ys[-1],1)):
        R=[FP(y,a) for a in As[:-1]]; s.cara(R[::-1] if sg>0 else R,'pintura',suave=True)
    # forro interior
    yi=[y for y in ys if -5.29<=y<=-1.6]
    rejilla(s,lambda i,j:FP(yi[i],As[j],-.028),len(yi),len(As),
        lambda i,j:None if vidrio_h((yi[i]+yi[i+1])/2,refl((As[j]+As[j+1])/2)) else ('tela_gris' if refl((As[j]+As[j+1])/2)>-20 else 'tela_petroleo'),dentro=True)
    # marcos de los cristales y juntas de las puertas
    def linea(pts,r,m='plastico_negro',lados=4,fuera=.004):
        s.tubo([FP(y,a,fuera) for y,a in pts],r,m,lados,False)
    def alo(a,y0,y1,n=10): return [(y0+(y1-y0)*i/n,a) for i in range(n+1)]
    def ala(y,a0,a1,n=8): return [(y,a0+(a1-a0)*i/n) for i in range(n+1)]
    for esp in(False,True):
        def L(p,r=.014,**k): linea([(y,180-a if esp else a) for y,a in p],r,**k)
        L(alo(2,-4.18,-1.92,14)); L(alo(56,-3.55,-1.92)); L(alo(68,-4.62,-3.55)); L(ala(-3.55,56,68,2))
        for y in(-1.92,-2.98,-3.12): L(ala(y,2,56))
        L(ala(-4.18,2,68,10),.022)
        L([(-4.18,2),(-4.38,-12),(-4.62,-30),(-5.05,-30),(-5.28,-18),(-5.40,0)],.016)
        L([(-4.25,-34),(-4.95,-34),(-4.95,-64),(-4.25,-64),(-4.25,-34)],.012)
        # juntas de puerta por debajo del cristal
        for y in(-4.13,-3.11,-2.99,-1.90): L(ala(y,-46,2,7),.006,lados=3,fuera=.002)
        L(alo(-46,-4.13,-3.11,6),.006,lados=3,fuera=.002); L(alo(-46,-2.99,-1.90,6),.006,lados=3,fuera=.002)
        for y in(-3.34,-2.14):
            a=180-(-6) if esp else -6
            a_,b_=FP(y,a,.028),FP(y+.17,a,.028)
            s.tubo([FP(y,a,.0),a_,b_,FP(y+.17,a,.0)],.011,'cromo',6,False)
        for y in(-4.13,-2.99):
            for a in(-32,44):
                p=FP(y,180-a if esp else a,.008); bola(s,p,.022,'metal_negro',6,3,esc=(1,2,1))
    for esp in(1,-1):
        linea([(y,90) for y in(-5.40,-5.2,-4.9,-4.45,-4.18)],.016)
    linea(ala(-4.18,68,112,6),.022)
    # franja turquesa (y un filete fino encima) a lo largo de todo el fuselaje
    st=curvaY([(-5.33,-4),(-4.6,-36),(-3.0,-34),(-1.9,-28),(-1.0,-20),(.2,-18),(5.15,-18)])
    gr=curvaY([(-5.33,6),(-4.6,16),(-1.9,18),(-.6,30),(.4,46),(5.15,50)])
    yf=[-5.33+10.48*i/60 for i in range(61)]
    for esp in(False,True):
        for d0,d1 in((0,1),(1.18,1.34)):
            def P(i,j):
                y=yf[i]; a=st(y)+gr(y)*(d0+(d1-d0)*j/4); return FP(y,180-a if esp else a,.013 if y>-1.6 else .007)
            rejilla(s,P,len(yf),5,lambda i,j:'pint_turquesa',dentro=esp)

def cofre_motor(s):
    """Carenado del motor y la transmision sobre el techo."""
    T_=suaviza([(-3.55,.10,2.27,2.34),(-3.15,.34,2.29,2.60),(-2.65,.46,2.29,2.80),(-2.0,.50,2.27,2.86),(-1.35,.46,2.12,2.78),(-.65,.34,1.98,2.56),(0,.22,1.90,2.30),(.55,.10,1.86,2.10)],3)
    loft(s,T_,'pintura',28,.55)
    for sg in(-1,1):
        # toma de aire y rejillas
        caja_p(s,(sg*.455,-2.45,2.52),(.07,.62,.26),'plastico_negro',.03,seg=2)
        for k in range(6): caja_p(s,(sg*.495,-2.70+k*.10,2.52),(.012,.022,.22),'acero',.004)
        for k in range(5): caja_p(s,(sg*(.46-.028*k),-1.55+k*.14,2.42),(.012,.045,.20-.02*k),'plastico_negro',.004,M=None)
        s.tubo([(sg*.485,-1.9,2.20),(sg*.485,-1.9,2.66),(sg*.455,-1.0,2.56),(sg*.42,-1.0,2.14),(sg*.485,-1.9,2.20)],.006,'plastico_negro',3,False)
    # escape
    torno(s,[(.13,0),(.15,.5),(.17,.55),(.135,.55),(.12,.2)],'acero',16,T(0,-.55,2.52,rx=-78),tapa0=False,tapa1=False)
    torno(s,[(.12,.2),(.001,.22)],'metal_negro',16,T(0,-.55,2.52,rx=-78),tapa0=False,tapa1=False)
    # fuste fijo del rotor y bieletas
    torno(s,[(.30,2.78),(.22,2.90),(.12,2.98),(.085,3.02)],'pintura',20,cy=-2.15,tapa0=False)
    torno(s,[(.075,2.98),(.075,3.14),(.15,3.15),(.15,3.19),(.07,3.20)],'acero',18,cy=-2.15,tapa0=False)
    for k in range(3):
        a=2*PI*k/3+.5; s.tubo([(.21*math.cos(a),-2.15+.21*math.sin(a),2.86),(.13*math.cos(a),-2.15+.13*math.sin(a),3.16)],.016,'metal_negro',6)

def patines(s):
    for sg in(-1,1):
        x=sg*1.12
        pts=curva([(x,-4.95,.33),(x,-4.78,.17),(x,-4.55,.07),(x,-4.2,.055)],6)+curva([(x,-4.2,.055),(x,-3.0,.055),(x,-1.3,.055),(x,-.95,.065)],3)[1:]
        s.tubo(pts,.055,'metal_negro',12)
        bola(s,pts[0],.062,'goma',8,4)
        for y in(-3.75,-1.95):
            z=_fz0(y)
            s.tubo(curva([(x,y,.07),(sg*1.04,y,.30),(sg*.86,y,z-.02),(sg*.55,y,z+.05),(0,y,z+.03)],6),.042,'metal_negro',10,False)
            torno(s,[(.075,-.07),(.075,.07)],'acero',10,T(x,y,.058,rx=90),tapa0=False,tapa1=False)
            caja_p(s,(sg*.60,y,z+.01),(.16,.14,.07),'metal_negro',.02)
        # estribo
        for y in(-3.85,-2.35):
            s.tubo([(x,y+.35,.09),(sg*1.16,y+.33,.40)],.016,'metal_negro',6); s.tubo([(x,y-.35,.09),(sg*1.16,y-.33,.40)],.016,'metal_negro',6)
            cb(s,(min(sg*1.04,sg*1.26),y-.42,.40),(max(sg*1.04,sg*1.26),y+.42,.428),'metal_negro',.012)
            for k in range(7): cb(s,(min(sg*1.07,sg*1.23),y-.34+k*.11,.428),(max(sg*1.07,sg*1.23),y-.31+k*.11,.436),'acero',.003)

def ala_plana(s,estaciones_,m,eje='x',mats=None):
    """estaciones: [(envergadura, y_borde_ataque, cuerda, grosor, otra)] ; eje 'x' = horizontal, 'z' = vertical."""
    R=[]
    for e,yle,cu,gr,o in estaciones_:
        if eje=='x': R.append([(e,yle+c,o+t) for c,t in perfil_ala(cu,gr,6)])
        else: R.append([(o+t*1.0,yle+c,e) for c,t in perfil_ala(cu,gr,6)])
    solido(s,R,m,mats=mats)

def cola(s):
    for sg in(-1,1):
        ala_plana(s,[(sg*.12,2.98,.55,.07,1.88),(sg*.85,3.06,.46,.05,1.89),(sg*1.12,3.14,.36,.035,1.89)],'pintura')
        ala_plana(s,[(1.62,3.05,.36,.022,sg*1.13),(1.89,2.98,.52,.03,sg*1.13),(2.28,3.22,.30,.018,sg*1.13)],'pint_turquesa','z')
    # deriva y aleta de abajo
    ala_plana(s,[(1.90,4.55,.78,.10,0),(2.30,4.85,.62,.08,0),(2.80,5.20,.46,.055,0),(3.05,5.40,.30,.035,0)],'pintura','z')
    ala_plana(s,[(1.20,5.12,.26,.03,0),(1.55,4.90,.48,.05,0),(1.95,4.62,.68,.08,0)],'pint_turquesa','z')
    s.tubo(curva([(0,4.75,1.55),(0,5.15,1.08),(0,5.50,1.12)],5),.022,'metal_negro',8)
    # caja de reenvio y eje del rotor de cola
    torno(s,[(.10,-.02),(.10,.16),(.06,.22),(.035,.30)],'pintura',14,T(-.04,5.0,1.96,ry=-90),tapa0=True)
    s.tubo([(-.30,5.0,1.96),(-.42,5.0,1.96)],.028,'acero',10)
    # juntas y antenas del larguero
    for y in(.55,1.75,2.95,4.15):
        ring=[FP(y,a,.003) for a in range(-90,271,15)]; s.tubo(ring,.007,'acero',3,False)
    s.tubo([FP(y,90,.03) for y in(.4,1.6,2.8,4.0,4.8)],.022,'pintura',6)
    s.tubo([(0,1.5,1.66),(0,1.68,1.40)],[.012,.005],'plastico_negro',6)
    s.tubo([(0,3.7,2.03),(0,3.9,2.30)],[.012,.004],'plastico_negro',6)
    torno(s,[(.045,3.04),(.04,3.09),(.001,3.12)],'piloto',10,cy=5.55,tapa1=False)
    for sg,m in((1,'piloto'),(-1,'pint_verde')): bola(s,(sg*1.14,3.30,1.90),.035,m,8,4,esc=(1,1.8,1))

def morro(s):
    # faro de aterrizaje, pitot, baliza y antena
    M=T(0,-5.02,.83,rx=125)
    aro(s,.085,.014,'cromo',18,6,M); torno(s,[(.085,-.02),(.07,.008),(.002,.02)],'faro',18,M,tapa0=False,tapa1=False)
    s.tubo([(-.3,-5.10,.93),(-.3,-5.30,.91),(-.3,-5.55,.91)],.012,'acero',6)
    torno(s,[(.055,.76),(.045,.70),(.001,.66)],'piloto',10,cy=-1.2,tapa1=False)

def interior(s):
    # suelo
    ys=[-4.95,-4.6,-4.2,-3.6,-3.0,-2.4,-1.9]
    rejilla(s,lambda i,j:(F_x(ys[i],.68)*.985*(-1+j/3),ys[i],.68 if j not in(0,6) else .69),len(ys),7,lambda i,j:'plastico_negro',dentro=True)
    for i in range(14): caja_p(s,(0,-3.95+i*.14,.685),(1.2,.035,.008),'goma',.002)
    # mampara trasera
    As=list(range(-90,271,12))
    R=[FP(-1.90,a,-.03) for a in As[:-1]]; R=[Vector((p.x,p.y,max(.68,p.z))) for p in R]
    s.cara(R,'tela_gris')
    s.cara([Vector((x,-1.905,z)) for x,z in((-.55,.95),(.55,.95),(.55,1.75),(-.55,1.75))],'plastico_negro')
    # asientos: dos delante y tres detras
    for x in(-.43,.43):
        asiento(s,x,-3.50,.58,.46,.62,True,'plastico_negro',base=.68)
        for sg in(-1,1): s.tubo([(x+sg*.13,-3.30,1.55),(x+sg*.07,-3.54,1.04),(x,-3.66,1.02)],.011,'tela_petroleo',4,False)
        caja_p(s,(x,-3.60,1.03),(.09,.05,.035),'acero',.008)
    for x in(-.54,0,.54): asiento(s,x,-2.32,.58,.50,.60,True,'tela_petroleo',base=.68)
    # salpicadero con visera, consola y pantallas
    loft(s,[(-4.74,.30,1.06,1.34),(-4.55,.56,1.00,1.47),(-4.38,.60,1.04,1.50),(-4.30,.58,1.08,1.46)],'plastico_negro',24,.55)
    for x in(-.40,-.13,.14):
        caja_p(s,(x,-4.292,1.30),(.23,.016,.18),'negro_brillo',.008)
        for sg in(-1,1):
            caja_p(s,(x+sg*.098,-4.284,1.30),(.012,.008,.15),'acero',.002)
        for k in range(3): caja_p(s,(x-.05+k*.05,-4.283,1.27+.025*k),(.035,.004,.012),'pint_turquesa',.001)
    for i in range(3):
        for k in range(2):
            M=T(.34+i*.085,-4.29,1.34-k*.10,rx=90); aro(s,.032,.006,'cromo',12,4,M); torno(s,[(.032,0),(.001,.002)],'negro_brillo',12,M,tapa0=False,tapa1=False)
    caja_p(s,(0,-4.45,.86),(.34,.30,.36),'plastico_negro',.04,seg=2)
    caja_p(s,(0,-4.12,.78),(.26,.50,.20),'plastico_negro',.03)
    for i in range(4):
        for k in range(5): caja_p(s,(-.09+i*.06,-4.30+k*.08,.89),(.03,.035,.022),'acero' if (i+k)%3 else 'pint_rojo',.006)
    # panel del techo
    caja_p(s,(0,-3.55,2.19),(.34,.46,.06),'plastico_negro',.025)
    for i in range(5):
        for k in range(3): caja_p(s,(-.11+i*.055,-3.68+k*.11,2.152),(.016,.03,.02),'acero',.004)
    # mandos: ciclico, colectivo y pedales
    for x in(-.43,.43):
        s.tubo(curva([(x,-4.02,.68),(x,-4.05,.92),(x,-3.98,1.12),(x,-3.91,1.20)],6),.018,'metal_negro',8)
        s.tubo([(x,-3.91,1.18),(x,-3.88,1.30)],[.028,.032],'goma',10)
        bola(s,(x,-3.877,1.31),.03,'plastico_negro',8,4)
        caja_p(s,(x+.012,-3.855,1.315),(.012,.01,.012),'pint_rojo',.002)
        torno(s,[(.06,.68),(.03,.74),(.02,.80)],'goma',12,cx=x,cy=-4.02,tapa0=False)
        cx=x+.29 if x<0 else x-.29
        s.tubo([(cx,-3.30,.72),(cx,-3.62,.94),(cx,-3.74,1.00)],.018,'metal_negro',8)
        s.tubo([(cx,-3.70,.975),(cx,-3.83,1.06)],.028,'goma',10)
        for sg in(-1,1):
            s.tubo([(x+sg*.12,-4.52,.69),(x+sg*.12,-4.42,.82)],.012,'metal_negro',6)
            caja_p(s,(x+sg*.12,-4.42,.83),(.10,.03,.07),'acero',.008)
    # extintor y botiquin
    s.tubo([(.0,-3.05,.70),(.0,-3.05,.96)],.05,'pint_rojo',12); s.tubo([(0,-3.05,.96),(0,-3.05,1.01)],.018,'metal_negro',8)

R_PALA=5.2
def rotor_principal():
    s=Malla('helicoptero_rotor')
    torno(s,[(.07,-.14),(.19,-.10),(.21,.02),(.13,.08),(.11,.14),(.05,.20),(.001,.22)],'metal_negro',24,tapa1=False)
    torno(s,[(.13,.085),(.14,.10),(.11,.135)],'acero',24,tapa0=False,tapa1=False)
    for k in range(3):
        M=Matrix.Rotation(math.radians(90+120*k),4,'Z')   # la pala sale por +X local
        solido(s,[[(x,y,z) for y,z in seccion(w,h,10,.6,.7)] for x,w,h in((.12,.17,.09),(.30,.14,.07),(.44,.12,.08))],'acero',M)
        solido(s,[[(x,y,z) for y,z in seccion(w,h,8,.7,.8)] for x,w,h in((.42,.10,.075),(.72,.17,.045),(.92,.30,.034))],'metal_negro',M)
        for x in(.34,.56):
            for y in(-.045,.045): bola(s,(x,y,.045),.018,'cromo',6,3,M=M)
        s.tubo([M@Vector((.10,-.17,-.13)),M@Vector((.40,-.09,-.01))],.014,'acero',6)
        bola(s,(.40,-.09,-.01),.025,'metal_negro',6,3,M=M)
        R=[];mats=[]
        xs=[.90,1.3,1.9,2.6,3.3,4.0,4.55,4.75,4.95,5.10,5.17,R_PALA]
        for x in xs:
            t=(x-.9)/(R_PALA-.9); cu=.32 if x<5.0 else .32*(1-.55*((x-5.0)/.2)**2)
            tor=math.radians(8-8*t); z=-.13*t*t
            R.append([(x,(c-.25*cu)*math.cos(tor)-h*math.sin(tor),z-(c-.25*cu)*math.sin(tor)+h*math.cos(tor)) for c,h in perfil_ala(cu,.034 if x<5.1 else .02,7)])
        for x in xs[:-1]: mats.append('pintura_blanca' if 4.55<=x<4.75 else 'pint_turquesa' if x>=4.95 else 'metal_negro')
        solido(s,R,'metal_negro',M,mats=mats)
    return s
def rotor_cola():
    s=Malla('helicoptero_rotorcola')
    torno(s,[(.075,-.05),(.085,.02),(.05,.07),(.001,.095)],'acero',16,T(0,0,0,ry=-90),tapa1=False)
    for k in range(2):
        M=Matrix.Rotation(PI*k+math.radians(35),4,'X')   # pala hacia +Z local, plano YZ
        solido(s,[[(x,y,z) for x,y in seccion(.05,.07,8,.8,.8)] for z in(.05,.20)],'metal_negro',M)
        zs=[.19,.34,.60,.70,.78,.84]; R=[]
        for z in zs: R.append([(h,c-.07,z) for c,h in perfil_ala(.15 if z<.8 else .11,.02,5)])
        solido(s,R,'metal_negro',M,mats=['metal_negro','metal_negro','pintura_blanca','pint_rojo','pint_rojo'])
    return s

def helicoptero():
    s=Malla('helicoptero')
    fuselaje(s); cofre_motor(s); patines(s); cola(s); morro(s); interior(s)
    r=rotor_principal(); r.pos=(0,-2.15,3.28); r.rx=0
    rc=rotor_cola(); rc.pos=(-.38,5.0,1.96); rc.rx=0
    info=dict(largo=11.0,ancho=2.52,alto=3.5,tipo='aire',puertas_lado='izquierda',vmax=45,acel=4.0,giro_max=.8,
        ruedas=[],asientos=[[-.43,-3.50,.58],[.43,-3.50,.58],[-.54,-2.32,.58],[0,-2.32,.58],[.54,-2.32,.58]],
        volante=[-.43,-3.88,1.27,.40],rotor=list(r.pos),rotorcola=list(rc.pos))
    # de lejos
    l=Malla('helicoptero_l1')
    ys=[-5.4,-5.3,-5.05,-4.7,-4.45,-4.0,-3.5,-3.0,-2.4,-1.85,-1.3,-.7,-.1,.6,1.8,3.4,4.4,4.9,5.2]; As=[-90,-72,-55,-37,-20,2,16,30,43,56,73,90,107,124,137,150,164,178,200,217,235,252,270]
    def mt(i,j):
        y=(ys[i]+ys[i+1])/2; a=(As[j]+As[j+1])/2; a=a if a<=90 else 180-a
        if y<-4.45 and a>-20 or -4.45<y<-1.85 and 2<a<56: return 'negro_brillo'
        if -55<a<-20: return 'pint_turquesa'
        return 'pintura'
    rejilla(l,lambda i,j:FP(ys[i],As[j]),len(ys),len(As),mt)
    l.cara([FP(ys[0],a) for a in As[:-1]],'negro_brillo'); l.cara([FP(ys[-1],a) for a in As[:-1]][::-1],'pintura')
    loft(l,[(-3.5,.1,2.27,2.34),(-3.15,.34,2.29,2.60),(-2.65,.46,2.29,2.80),(-2.0,.5,2.27,2.86),(-1.35,.46,2.08,2.78),(-.65,.34,1.98,2.56),(.5,.1,1.86,2.10)],'pintura',18,.55)
    for sg in(-1,1):
        x=sg*1.12
        l.tubo([(x,-4.95,.33),(x,-4.4,.055),(x,-.95,.06)],.055,'metal_negro',8)
        for y in(-3.75,-1.95): l.tubo([(x,y,.06),(sg*.8,y,_fz0(y)),(0,y,_fz0(y)+.03)],.045,'metal_negro',6,False)
        ala_plana_l(l,[(sg*.12,2.98,.55,1.88),(sg*1.12,3.14,.36,1.89)],'pintura')
    for q in([(0,4.55,1.9),(0,5.40,3.05),(0,5.70,3.05),(0,5.33,1.9)],[(0,4.62,1.95),(0,5.33,1.9),(0,5.36,1.2),(0,5.12,1.2)]):
        l.cara(q,'pintura'); l.cara(q[::-1],'pintura')
    torno(l,[(.2,2.8),(.08,3.3)],'metal_negro',8,cy=-2.15)
    for k in range(3):
        M=Matrix.Translation(r.pos)@Matrix.Rotation(math.radians(90+120*k),4,'Z')
        solido(l,[[(x,y,z-.13*(x/R_PALA)**2) for y,z in((-.08,0),(.02,.015),(.24,0),(.02,-.01))] for x in(.15,2.8,R_PALA)],'metal_negro',M)
    for k in range(2):
        M=Matrix.Translation(rc.pos)@Matrix.Rotation(PI*k+math.radians(35),4,'X')
        solido(l,[[(0,-.07,z),(.012,0,z),(0,.08,z),(-.012,0,z)] for z in(.03,.84)],'metal_negro',M)
    return dict(cuerpo=s,hijos=[r,rc],info=info,l1=l)
def ala_plana_l(s,est,m):
    solido(s,[[(e,yle,z),(e,yle+c*.4,z+.025),(e,yle+c,z),(e,yle+c*.4,z-.015)] for e,yle,c,z in est],m)

class Ligero:
    """Baja los lados de tubos, lofts y muelles mientras dura el bloque."""
    def __init__(s,k): s.k=k
    def __enter__(s):
        global loft,muelle
        s.a=(Malla.tubo,loft,muelle); k=s.k; tu,lo,mu=s.a
        Malla.tubo=lambda o,pts,r,m,lados=10,tapas=True,col=None:tu(o,pts,r,m,max(3,round(lados*k)),tapas,col)
        loft=lambda o,sec,m,n=24,*a:lo(o,sec[::2]+([sec[-1]] if len(sec)%2==0 else []) if len(sec)>8 else sec,m,int(n*k/2)*2,*a)
        muelle=lambda o,a,b,R,r,m,v=7,p=8,l=4:mu(o,a,b,R,r,m,5,6,3)
    def __exit__(s,*e):
        global loft,muelle
        Malla.tubo,loft,muelle=s.a
# ================================================================ QUAD
R_Q=.31; A_Q=.27
def rueda_quad():
    """Rueda de tacos con el origen en el eje (X). Simetrica."""
    s=Malla('quad_rueda'); M=EJE_X; h=A_Q/2; ri=.165; R=R_Q-.022
    torno(s,[(ri,-h*.72),(R-.055,-h),(R,-h*.66),(R,h*.66),(R-.055,h),(ri,h*.72)],'goma',18,M,tapa0=False,tapa1=False)
    # tacos en espiga
    for k in range(11):
        a=2*PI*k/11
        for sg in(-1,1):
            da=0 if sg>0 else PI/11
            def P(z,d,r): b=a+da+d; return (r*math.cos(b),r*math.sin(b),sg*z)
            sec=lambda z,d,r0,r1:[P(z,d-.075,r0),P(z,d+.075,r0),P(z,d+.050,r1),P(z,d-.050,r1)]
            solido(s,[sec(.008,.19,R-.008,R_Q),sec(h*.9,-.02,R-.035,R-.002)],'goma',M,suave=False)
    # llanta
    torno(s,[(ri,h*.72),(ri-.022,h*.5),(ri-.022,-h*.5),(ri,-h*.72)],'acero',16,M,tapa0=False,tapa1=False)
    for sg in(-1,1):
        z=sg*h*.60
        torno(s,[(ri-.022,sg*h*.5),(ri-.045,z),(.075,z-sg*.012),(.06,z+sg*.012)][::sg],'metal_negro',14,M,tapa0=False,tapa1=False)
        torno(s,[(.06,z+sg*.012),(.04,z+sg*.03),(.001,z+sg*.036)][::sg],'acero',8,M,tapa0=False,tapa1=False)
        for k in range(5):
            a=2*PI*k/5
            bola(s,(.095*math.cos(a),.095*math.sin(a),z+sg*.002),.013,'cromo',5,2,M=M)
            An=anillo(.022,.022,z+sg*.004,6,.135*math.cos(a+.63),.135*math.sin(a+.63))
            s.malla(An if sg>0 else An[::-1],[tuple(range(6))],'goma',M=M,suave=False)
    return s

def guardabarros(s,yw,sg,a0,a1,m='pintura',n=10):
    """Aleta de plastico ancha sobre la rueda: arco en y-z con seccion hacia x."""
    An=[]
    for i in range(n+1):
        t=i/n; a=math.radians(a0+(a1-a0)*t); c,sn=math.cos(a),math.sin(a); k=math.sin(PI*(.08+.84*t))
        sec=[(.20,R_Q+.085),(.36,R_Q+.10),(.50,R_Q+.11),(.585,R_Q+.09),(.625,R_Q+.045),(.625,R_Q+.02),(.60,R_Q+.05),(.50,R_Q+.075),(.34,R_Q+.06),(.20,R_Q+.05)]
        An.append([(sg*(x if x<.36 else .36+(x-.36)*(.55+.45*k)),yw-c*(r+.01),R_Q+sn*r) for x,r in sec])
    solido(s,An,m)
def rejilla_tubos(s,y0,y1,z,w,m='metal_negro'):
    s.tubo([(-w,y0,z),(w,y0,z),(w,y1,z),(-w,y1,z),(-w,y0,z),(w,y0,z)],.018,m,8,False)
    for i in range(1,4): y=y0+(y1-y0)*i/4; s.tubo([(-w,y,z),(w,y,z)],.011,m,6,False)
    for sg in(-1,1): s.tubo([(sg*w*.45,y0,z-.012),(sg*w*.45,y1,z-.012)],.011,m,6,False)

def quad():
    with Ligero(.68): return _quad()
def _quad():
    s=Malla('quad'); YF,YR=-.66,.62
    for sg in(-1,1):
        guardabarros(s,YF,sg,30,150); guardabarros(s,YR,sg,32,158)
        # faldon entre aletas y estribos
        cb(s,(min(sg*.21,sg*.47),-.36,.285),(max(sg*.21,sg*.47),.32,.315),'plastico_negro',.012,2)
        for i in range(7): cb(s,(min(sg*.25,sg*.45),-.30+i*.09,.314),(max(sg*.25,sg*.45),-.27+i*.09,.326),'metal_negro',.003)
        s.tubo([(sg*.23,-.38,.34),(sg*.49,-.33,.30),(sg*.49,.29,.30),(sg*.23,.34,.34)],.017,'metal_negro',8,False)
        # chasis
        s.tubo([(sg*.16,-.80,.36),(sg*.17,-.45,.24),(sg*.17,.40,.24),(sg*.16,.75,.38)],.024,'metal_negro',8)
        s.tubo([(sg*.16,-.70,.34),(sg*.13,-.48,.66),(sg*.11,.05,.70),(sg*.14,.62,.64),(sg*.16,.82,.48)],.022,'metal_negro',8)
        # trapecios, amortiguadores y bujes
        for yw in(YF,YR):
            for z in(.25,.36):
                s.tubo([(sg*.14,yw-.13,z),(sg*.36,yw,z-.01),(sg*.14,yw+.13,z)],.016,'metal_negro',6,False)
            torno(s,[(.075,-.03),(.085,.0),(.05,.05)],'acero',12,T(sg*.335,yw,R_Q,ry=sg*90))
            s.tubo([(sg*.30,yw,R_Q),(sg*.42,yw,R_Q)],.03,'metal_negro',8)
            a,b=Vector((sg*.31,yw,.28)),Vector((sg*.19,yw,.62))
            s.tubo([a,b],.016,'cromo',8); muelle(s,a.lerp(b,.16),a.lerp(b,.86),.036,.0085,'pint_turquesa',6,8,4)
    # carroceria central
    loft(s,suaviza([(-1.00,.10,.52,.62),(-.93,.24,.46,.70),(-.72,.28,.52,.80),(-.50,.24,.56,.90),(-.34,.17,.60,.93)],4),'pintura',24,.55)
    loft(s,suaviza([(-.46,.12,.58,.90),(-.30,.20,.54,.95),(-.12,.21,.52,.92),(.02,.16,.55,.84),(.10,.12,.58,.78)],4),'pintura',24,.6)
    loft(s,suaviza([(-.10,.10,.74,.82),(.00,.15,.73,.875),(.20,.16,.73,.87),(.45,.17,.73,.885),(.72,.165,.74,.905),(.82,.11,.77,.88)],4),'plastico_negro',24,.6)
    for y in(.12,.24,.36,.48,.60):
        s.tubo([(-.13,y,.858+y*.03),(-.07,y,.874+y*.035),(.07,y,.874+y*.035),(.13,y,.858+y*.03)],.005,'goma',3,False)
    loft(s,suaviza([(-.05,.19,.60,.75),(.35,.23,.60,.75),(.80,.22,.60,.74),(.95,.16,.62,.70)],3),'pintura',20,.45)
    for sg in(-1,1):
        caja_p(s,(sg*.212,-.22,.73),(.022,.22,.10),'plastico_negro',.008)
        for k in range(4): caja_p(s,(sg*.224,-.29+k*.05,.73),(.008,.018,.085),'acero',.002)
        s.tubo([(sg*.205,-.40,.82),(sg*.225,-.24,.85),(sg*.21,-.04,.80)],.011,'pint_turquesa',6)
    # morro: faros, rejilla, parachoques
    for sg in(-1,1):
        M=T(sg*.145,-.985,.60,rx=90)
        aro(s,.058,.012,'plastico_negro',18,6,M); torno(s,[(.058,-.02),(.048,.006),(.026,.015),(.001,.017)],'faro',18,M,tapa0=False,tapa1=False)
        caja_p(s,(sg*.255,-.92,.64),(.05,.05,.035),'faro',.012)
    for z in(.50,.535): caja_p(s,(0,-.985,z),(.24,.05,.016),'plastico_negro',.005)
    s.tubo([(-.24,-.90,.40),(-.24,-1.06,.47),(-.19,-1.08,.63),(.19,-1.08,.63),(.24,-1.06,.47),(.24,-.90,.40)],.024,'metal_negro',10)
    s.tubo([(-.24,-1.065,.48),(.24,-1.065,.48)],.02,'metal_negro',8,False)
    cb(s,(-.20,-1.0,.34),(.20,-.62,.37),'acero',.012)
    # parrillas y cola
    rejilla_tubos(s,-.98,-.60,.84,.30)
    for sg in(-1,1):
        s.tubo([(sg*.27,-.93,.835),(sg*.22,-.90,.68)],.014,'metal_negro',6); s.tubo([(sg*.27,-.62,.835),(sg*.20,-.58,.76)],.014,'metal_negro',6)
    rejilla_tubos(s,.72,1.10,.87,.34)
    for sg in(-1,1):
        s.tubo([(sg*.16,.76,.865),(sg*.15,.78,.66)],.016,'metal_negro',6); s.tubo([(sg*.16,1.02,.865),(sg*.16,.90,.62)],.016,'metal_negro',6)
        caja_p(s,(sg*.13,.975,.67),(.10,.05,.06),'piloto',.015)
    caja_p(s,(0,.95,.68),(.14,.05,.09),'plastico_negro',.015)
    s.tubo([(0,.86,.33),(0,1.04,.33)],.022,'metal_negro',8); bola(s,(0,1.05,.35),.035,'cromo',8,5)
    # motor con aletas, escape, eje
    cb(s,(-.17,-.20,.27),(.17,.26,.47),'arma_metal',.05,2)
    for sg in(-1,1):
        torno(s,[(.11,0),(.10,.03),(.05,.045)],'acero',16,T(sg*.17,.06,.37,ry=sg*90),tapa0=False)
    for k in range(7):
        caja_p(s,(0,-.07,.49+k*.03),(.27-.008*k,.22,.012),'acero',.004,M=None)
    caja_p(s,(0,-.07,.59),(.12,.12,.22),'metal_negro',.02)
    s.tubo(curva([(.09,-.18,.55),(.20,-.28,.47),(.23,-.10,.42),(.20,.35,.46),(.17,.62,.58)],6),.028,'acero',10)
    s.tubo([(.17,.60,.575),(.17,.70,.625),(.17,1.00,.625),(.17,1.04,.625)],[.035,.065,.065,.04],'metal_negro',14)
    s.tubo([(.17,1.03,.625),(.17,1.09,.625)],.03,'cromo',10,False)
    for y in(YF,YR):
        s.tubo([(-.32,y,R_Q),(.32,y,R_Q)],.022,'metal_negro',8); bola(s,(0,y,R_Q),.085,'arma_metal',10,6,esc=(1.1,1,1))
    s.tubo([(0,YF,R_Q),(0,-.05,.34),(0,YR,R_Q)],.022,'acero',8,False)
    # columna de direccion y tapon
    s.tubo([(0,-.50,.48),(0,-.37,1.0)],.024,'metal_negro',10,False)
    torno(s,[(.05,.93),(.052,.95),(.03,.962),(.001,.965)],'cromo',14,cy=-.20,tapa0=False,tapa1=False)
    # manillar (hijo)
    piv=V3(0,-.36,1.02); incl=.35; rx=rot_volante(PI/2-incl) if False else -incl
    Mi=(Matrix.Translation(piv)@Matrix.Rotation(rx,4,'X')).inverted()
    mn=Malla('quad_manillar'); mn.pos=tuple(piv); mn.rx=rx
    L=lambda p:Mi@Vector(p)
    for sg in(-1,1):
        mn.tubo([L(q) for q in curva([(0,-.37,1.05),(sg*.10,-.37,1.06),(sg*.17,-.34,1.12),(sg*.25,-.31,1.13),(sg*.40,-.26,1.125)],5)],.015,'cromo',10,False)
        mn.tubo([L((sg*.28,-.30,1.129)),L((sg*.41,-.257,1.125))],.023,'goma',12)
        mn.tubo([L((sg*.41,-.257,1.125)),L((sg*.428,-.251,1.124))],.027,'plastico_negro',10)
        caja_p(mn,(sg*.25,-.315,1.13),(.06,.05,.05),'plastico_negro',.012,M=Mi)
        mn.tubo([L((sg*.25,-.35,1.135)),L((sg*.29,-.375,1.125)),L((sg*.39,-.33,1.12))],.007,'metal_negro',6)
    caja_p(mn,(0,-.375,1.065),(.20,.10,.075),'plastico_negro',.028,M=Mi,seg=2)
    caja_p(mn,(0,-.37,1.108),(.09,.05,.012),'negro_brillo',.005,M=Mi)
    mn.tubo([L((0,-.37,.98)),L((0,-.37,1.05))],.02,'metal_negro',10,False)
    info=dict(largo=2.15,ancho=1.25,alto=1.16,tipo='rueda',puertas_lado='izquierda',vmax=16,acel=3.5,giro_max=.65,
        ruedas=[[x,y,R_Q,R_Q,d] for y,d in((YF,1),(YR,0)) for x in(.49,-.49)],asientos=[[0,.30,.46],[0,.62,.48]],volante=[0,-.29,1.125,.68])
    l=Malla('quad_l1')
    for sg in(-1,1):
        for yw in(YF,YR):
            An=[]
            for a in(32,90,150):
                c,sn=math.cos(math.radians(a)),math.sin(math.radians(a))
                An.append([(sg*x,yw-c*r,R_Q+sn*r) for x,r in((.20,R_Q+.10),(.62,R_Q+.07),(.20,R_Q+.05))])
            solido(l,An,'pintura')
        cb(l,(min(sg*.21,sg*.47),-.36,.28),(max(sg*.21,sg*.47),.32,.32),'plastico_negro',0)
    loft(l,[(-1.0,.12,.50,.64),(-.70,.28,.52,.80),(-.30,.20,.54,.95),(.08,.12,.58,.80)],'pintura',8,.55)
    loft(l,[(-.08,.14,.72,.85),(.45,.17,.73,.89),(.82,.11,.77,.88)],'plastico_negro',8,.6)
    cb(l,(-.18,-.22,.25),(.18,.80,.68),'metal_negro',0)
    l.tubo([(0,-.48,.55),(0,-.36,1.06)],.03,'metal_negro',3,False); l.tubo([(-.41,-.27,1.12),(0,-.37,1.06),(.41,-.27,1.12)],.022,'plastico_negro',3,False)
    for y0,y1,z,w in((-.98,-.60,.84,.30),(.72,1.10,.87,.34)): l.cara([(-w,y0,z),(w,y0,z),(w,y1,z),(-w,y1,z)],'metal_negro')
    for sg in(-1,1): l.cara([(sg*.145-.05,-1.02,.55),(sg*.145+.05,-1.02,.55),(sg*.145+.05,-1.02,.65),(sg*.145-.05,-1.02,.65)],'faro')
    for x,y,z,r,_ in info['ruedas']:
        M=Matrix.Translation((x,y,z))@EJE_X
        torno(l,[(r*.82,-A_Q/2),(r,-A_Q*.3),(r,A_Q*.3),(r*.82,A_Q/2)],'goma',10,M,tapa0=False,tapa1=False)
        for sg in(-1,1):
            for rr,dz,mm,n in((r*.82,0,'goma',10),(r*.52,.004,'acero',8)):
                R=anillo(rr,rr,sg*(A_Q/2+dz),n); l.malla(R if sg>0 else R[::-1],[tuple(range(n))],mm,M=M,suave=False)
    return dict(cuerpo=s,hijos=[mn],rueda=rueda_quad(),info=info,l1=l)

# ================================================================ KAYAK
L_K=1.85
_kw=curvaY([(-1.85,.012),(-1.70,.13),(-1.40,.27),(-.9,.385),(-.2,.425),(.6,.415),(1.2,.36),(1.60,.23),(1.85,.05)])
_kz0=curvaY([(-1.85,.13),(-1.66,-.02),(-1.30,-.11),(-.6,-.14),(.6,-.14),(1.35,-.10),(1.70,-.01),(1.85,.10)])
_kz1=curvaY([(-1.85,.27),(-1.5,.225),(-.8,.175),(.2,.165),(1.2,.17),(1.85,.21)])
POZOS=((-.60,.47),(.78,.47))     # centro y medio largo de cada puesto
def hondo(x,y):
    """Cuanto baja la cubierta en (x,y): puestos, talones y bandeja de popa."""
    d=0
    def caja_suave(cx,cy,ax,ay,prof):
        u=(abs(x-cx)/ax)**4+(abs(y-cy)/ay)**4
        return prof*max(0,min(1,(1.45-u)/.9))
    for yc,a in POZOS:
        d=max(d,caja_suave(0,yc+.10,.27,a*.62,.135),caja_suave(.14,yc-.33,.10,.17,.11),caja_suave(-.14,yc-.33,.10,.17,.11))
    return max(d,caja_suave(0,1.45,.19,.17,.07))
def kayak():
    s=Malla('kayak'); ys=[-1.85,-1.80,-1.72,-1.60,-1.45,-1.30]+[-1.20+.13*i for i in range(20)]+[1.40,1.52,1.62,1.72,1.80,1.85]
    ys=sorted({round(y,3) for y in ys})
    # cubierta
    us=[-1,-.82,-.64,-.48,-.33,-.14,0,.14,.33,.48,.64,.82,1]
    def cub(i,j):
        y=ys[i]; w=_kw(y); u=us[j]; x=u*(w-.012); z=_kz1(y)
        lomo=.035*(1-u*u)+(.022 if abs(u)==.82 else 0)-(.012 if abs(u)==1 else 0)
        return (x,y,z+lomo-hondo(x,y)*min(1,w/.3))
    rejilla(s,cub,len(ys),len(us),lambda i,j:'arma_naranja',dentro=False)
    # casco: de la borda de +X a la de -X por debajo, con carena y quilla
    cas=[(1,1),(1.01,.78),(.985,.50),(.88,.25),(.55,.08),(0,0)]
    cas=cas+[(-a,b) for a,b in cas[-2::-1]]
    def casc(i,j):
        y=ys[i]; w=_kw(y); z0=_kz0(y); z1=_kz1(y)-.012; a,b=cas[j]
        return (a*w if abs(a)!=1 or j not in(0,len(cas)-1) else a*(w-.012),y,z0+(z1-z0)*b)
    rejilla(s,casc,len(ys),len(cas),lambda i,j:'arma_naranja',dentro=False)
    for i,sg in((0,-1),(len(ys)-1,1)):
        R=[Vector(cub(i,j)) for j in range(len(us))]+[Vector(casc(i,j)) for j in range(1,len(cas)-1)]
        s.cara(R if sg<0 else R[::-1],'arma_naranja',suave=True)
    def zc(x,y): return _kz1(y)+.035*(1-(x/_kw(y))**2)-hondo(x,y)
    # cintas laterales
    for sg in(-1,1):
        s.tubo([(sg*(_kw(y)+.008),y,_kz1(y)-.035) for y in ys[2:-2:3]],.014,'plastico_negro',4)
    # respaldos y cojines
    for yc,_ in POZOS:
        zf=zc(0,yc+.08)
        loft(s,[(yc-.10,.15,zf-.004,zf+.022),(yc-.04,.19,zf-.004,zf+.040),(yc+.20,.19,zf-.004,zf+.040),(yc+.27,.16,zf-.004,zf+.02)],'tela_gris',8,.5)
        M=T(0,yc+.30,zf+.02,rx=-14)
        cb(s,(-.20,-.02,0),(.20,.055,.30),'plastico_negro',.028,1,M=M)
        cb(s,(-.14,-.036,.06),(.14,-.016,.24),'tela_gris',.009,1,M=M)
        for sg in(-1,1):
            s.tubo([M@Vector((sg*.18,0,.25)),(sg*.30,yc-.05,zc(sg*.30,yc-.05)+.01)],.007,'plastico_negro',4,False)
        for sg in(-1,1):
            y=yc-.46
            caja_p(s,(sg*.14,y,zc(sg*.14,y)+.02),(.12,.035,.05),'plastico_negro',.012)
    # tapas estancas
    for y,r in((-1.38,.11),(.10,.09)):
        z=zc(0,y)
        torno(s,[(r,z-.02),(r,z+.014),(r*.86,z+.024),(r*.3,z+.028),(.001,z+.028)],'plastico_negro',10,cy=y,tapa0=False,tapa1=False)
        aro(s,r*.93,.008,'goma',10,3,T(0,y,z+.02))
    # gomas, asas y portacanas
    for y0,y1 in((-1.16,-1.0),(1.34,1.56)):
        def q(x,y): return (x,y,zc(x,y)+.05 if y>1.2 else zc(x,y)+.014)
        for a,b in(((-.16,y0),(.16,y1)),((.16,y0),(-.16,y1)),((-.16,y0),(.16,y0)),((-.16,y1),(.16,y1))):
            s.tubo([(a[0],a[1],zc(*a)),q(*a),q((a[0]+b[0])/2,(a[1]+b[1])/2),q(*b),(b[0],b[1],zc(*b))],.006,'goma',4,False)
    for y in(-1.70,1.70):
        z=_kz1(y)+.02
        s.tubo([(-.08,y,z),(-.06,y,z+.055),(.06,y,z+.055),(.08,y,z)],.014,'plastico_negro',4)
    for sg in(-1,1):
        x,y=sg*.29,.22
        aro(s,.032,.009,'plastico_negro',8,3,T(x,y,zc(x,y)+.018))
    # la pala, aparte
    p=Malla('pala')
    p.tubo([(-.66,0,0),(.66,0,0)],.017,'metal_negro',6,False)
    for sg in(-1,1):
        p.tubo([(sg*.62,0,0),(sg*.72,0,0)],[.02,.022],'plastico_negro',8,False)
        p.tubo([(sg*.24,0,0),(sg*.40,0,0)],.021,'goma',8)
        torno(p,[(.018,-.012),(.04,0),(.018,.012)],'goma',8,T(sg*.58,0,0,ry=90),tapa0=False,tapa1=False)
        R=[]
        for x,h,t in((.68,.022,.02),(.74,.055,.012),(.83,.09,.008),(.95,.102,.007),(1.05,.088,.006),(1.095,.055,.004),(1.10,.02,.002)):
            cur=.05*((x-.68)/.42)**2
            R.append([(sg*x,cur-t*math.sin(a)-(.012*(1-abs(math.cos(a))) if h>.05 else 0),h*math.cos(a)-.012*(x-.68)/.42) for a in[2*PI*k/8 for k in range(8)]])
        solido(p,R,'pint_turquesa')
        p.tubo([(sg*(.70+.07*i),.05*((.07*i+.02)/.42)**2-.016-.006,-.004) for i in range(5)],.006,'pintura_blanca',4)
    zs=zc(0,POZOS[1][0])+.040
    A=[[0,round(yc+.10,2),round(zs-.42,3)] for yc,_ in(POZOS[1],POZOS[0])]
    info=dict(largo=3.7,ancho=.87,alto=.43,calado=.14,tipo='agua',puertas_lado='izquierda',vmax=4,acel=1.2,giro_max=.8,
        ruedas=[],asientos=A,volante=[0,round(A[0][1]-.42,2),round(zs+.30,3),.66])
    return dict(cuerpo=s,aparte=[p],info=info)

# ================================================================ PARACAIDAS
def paracaidas():
    s=Malla('paracaidas'); CEL=9; NS=4
    AMAX=math.radians(41); RA=3.5/math.sin(AMAX)
    CH=[0,.015,.05,.14,.28,.45,.63,.82,1.0]
    def punto(u,c,alto):
        """u en 0..1 de punta a punta, c en la cuerda, alto = separacion de la linea media (radial)."""
        a=-AMAX+2*AMAX*u; cu=2.75*(1-.10*abs(2*u-1)**3)
        r=RA+alto+.16*math.sin(PI*min(1,c*1.1))-.32*c*c
        return Vector((r*math.sin(a),-1.15+c*cu,r*math.cos(a)-.02-.10*(1-c)*0))
    def grosor(c): return .34*(1.48*math.sqrt(c)-.63*c-1.76*c*c+1.42*c**3-.5*c**4)*1.6
    for k in range(CEL):
        color='toalla' if k%2==0 else 'sabana'
        def U(i): return (k+i/NS)/CEL
        def bulto(i): return math.sin(PI*i/NS)**.6
        for sup in(True,False):
            def P(i,j):
                c=CH[j]; b=bulto(i)*math.sin(PI*min(1,.08+c*.9))
                g=grosor(c)+(.022 if c<.05 else 0)
                if sup: return punto(U(i),c,g*.66+.085*b)
                return punto(U(i),c,-g*.30-.035*b)
            # ataque abierto: la cara de abajo no llega al borde de ataque
            rejilla(s,P,NS+1,len(CH),lambda i,j:None if (not sup and j<2) else color,dentro=not sup)
        boca=[punto(U(i),.015,grosor(.015)*.66+.022*.66+.085*bulto(i)*math.sin(PI*(.094))) for i in range(NS+1)]
        abajo=[punto(U(i),.05,-grosor(.05)*.30-.035*bulto(i)*math.sin(PI*.125)) for i in range(NS+1)]
        # fondo oscuro de la boca, algo metido
        for i in range(NS):
            s.cara([punto(U(i),.09,.04),punto(U(i+1),.09,.04),boca[i+1],boca[i]],'tela_gris')
            s.cara([abajo[i],abajo[i+1],punto(U(i+1),.09,.04),punto(U(i),.09,.04)],'tela_gris')
        s.tubo(boca,.012,color,4,False)
    # costillas: cintas en cada division y tapas de las puntas
    for k in range(CEL+1):
        u=k/CEL
        sup=[punto(u,c,grosor(c)*.66+(.022*.66 if c<.05 else 0)) for c in CH]; inf=[punto(u,c,-grosor(c)*.30-(.022*.3 if c<.05 else 0)) for c in CH]
        if k in(0,CEL):
            for j in range(len(CH)-1):
                q=[sup[j],sup[j+1],inf[j+1],inf[j]]
                s.cara(q,'toalla'); s.cara(q[::-1],'toalla')
            # estabilizador colgante
            a=[punto(u,c,-grosor(c)*.3) for c in(.25,.55,.85)]; d=(a[1]*-1).normalized(); d.y=0
            q=[a[0],a[1],a[2],a[1]+d*.34]; s.cara(q,'sabana'); s.cara(q[::-1],'sabana')
        s.tubo(sup,.008,'cuerda',3,False)
    # borde de salida
    for c,h in((1.0,0),):
        s.tubo([punto(i/54,c,0) for i in range(37)],.008,'cuerda',3,False)
    # suspentes en cascada hasta las dos bandas
    for sg in(-1,1):
        hombro=Vector((sg*.22,0,0));
        atras=Vector((sg*.24,.07,.52)); delante=Vector((sg*.24,-.07,.52))
        for p in(delante,atras):
            s.tubo([hombro,hombro.lerp(p,.5)+Vector((sg*.008,0,0)),p],.022,'plastico_negro',5)
            aro(s,.030,.007,'acero',10,4,T(p.x,p.y,p.z,rx=90))
        aro(s,.036,.009,'acero',10,4,T(hombro.x,0,0,ry=90))
        ks=range(0,5) if sg<0 else range(5,10)
        for c,anc in((.06,delante),(.30,delante),(.56,atras),(.80,atras)):
            for par in((0,1),(2,3),(4,)):
                L=[list(ks)[i] if sg<0 else list(ks)[::-1][i] for i in par]
                pts=[punto(k/CEL,c,-grosor(c)*.30) for k in L]
                medio=sum(pts,Vector())/len(pts); n=anc.lerp(medio,.62)
                for p in pts: s.tubo([n,p],.0055,'cuerda',3,False)
                s.tubo([anc,n],.008,'cuerda',3,False)
        # freno y su asa
        asa=Vector((sg*.36,.10,.42))
        n=Vector((sg*1.1,.55,2.6))
        for k in(0,2,4):
            kk=k if sg<0 else CEL-k
            s.tubo([n,punto(kk/CEL,1.0,0)],.005,'cuerda',3,False)
        s.tubo([asa,n],.007,'cuerda',3,False); aro(s,.055,.013,'toldo_ocre',12,5,T(asa.x,asa.y,asa.z-.055,rx=90))
    # deslizador
    z=.95
    for a,b in(((-.42,-.22),(.42,-.22)),((.42,-.22),(.42,.22)),((.42,.22),(-.42,.22)),((-.42,.22),(-.42,-.22))):
        s.tubo([(a[0],a[1],z),(b[0],b[1],z)],.016,'toalla',5,False)
    q=[(-.42,-.22,z),(.42,-.22,z),(.42,.22,z),(-.42,.22,z)]; s.cara(q,'sabana'); s.cara(q[::-1],'sabana')
    info=dict(largo=2.75,ancho=7.1,alto=5.8,tipo='aire',puertas_lado='izquierda',vmax=12,acel=2.0,giro_max=.6,
        ruedas=[],asientos=[[0,0,-.95]],volante=[0,.10,.40,.72])
    return dict(cuerpo=s,info=info)

# ================================================================ montaje
FAB=dict(helicoptero=helicoptero,quad=quad,kayak=kayak,paracaidas=paracaidas)
def construye():
    objs=[];datos={};grupos={}
    for n,f in FAB.items():
        d=f(); c=objeto(d['cuerpo']); G=[c]
        for h in d.get('hijos',[]):
            o=objeto(h); o.parent=c; o.location=h.pos; o.rotation_euler=(h.rx,0,0); G.append(o)
        A=[objeto(a) for a in d.get('aparte',[])]
        r=objeto(d['rueda']) if d.get('rueda') else None
        l=objeto(d['l1']) if d.get('l1') else None
        objs+=G+A+([r] if r else [])+([l] if l else [])
        datos[n]=d['info']; grupos[n]=(G,r,l,A)
        tc=sum(tris(o) for o in G); tr=tris(r) if r else 0
        print('TRIS %-12s %s  rueda %d  total_cerca %d  l1 %d  aparte %s'%(n,[(o.name,tris(o)) for o in G],tr,tc+tr*len(d['info']['ruedas']),tris(l) if l else 0,[(o.name,tris(o)) for o in A]))
    bpy.context.view_layer.update()
    for n,(G,r,l,A) in grupos.items():
        # sin los rotores: largo y ancho sirven para los choques
        pts=[o.matrix_world@v.co for o in G if 'rotor' not in o.name for v in o.data.vertices]
        if r: pts+=[Vector((x+k*A_Q/2,y,z-rd)) for x,y,z,rd,_ in datos[n]['ruedas'] for k in(-1,1)]
        lo=[min(p[i] for p in pts) for i in range(3)]; hi=[max(p[i] for p in pts) for i in range(3)]
        alto=hi[2]
        if n=='kayak': alto=hi[2]-lo[2]
        if n=='helicoptero': alto=max((o.matrix_world@v.co).z for o in G for v in o.data.vertices)
        datos[n].update(ancho=round(hi[0]-lo[0],2),largo=round(hi[1]-lo[1],2),alto=round(alto,2))
        print('CAJA',n,[round(a,3) for a in lo],[round(a,3) for a in hi])
    return objs,datos,grupos

# ---------------------------------------------------------------- fotos
def fotos(nombre,grupo,info,tmp,muestras=24):
    G,r,l,A=grupo; S=bpy.context.scene; extra=[]
    if r:
        for x,y,z,rd,_ in info['ruedas']:
            c=bpy.data.objects.new('copia',r.data); S.collection.objects.link(c); c.location=(x,y,z); extra.append(c)
    zs={'kayak':-.06,'paracaidas':-1.45}.get(nombre,0)
    su=Malla('_suelo'); su.cara([(-60,-60,zs-.003),(60,-60,zs-.003),(60,60,zs-.003),(-60,60,zs-.003)],'arena_fondo' if nombre=='kayak' else 'losa'); extra.append(su.objeto())
    for a in A:
        a.location=(0,info['asientos'][0][1]-.42,info['volante'][2]-.04); a.rotation_euler=(.2,.12,0)
    nuevos,raices=maniqui()
    pos={'helicoptero':(-2.3,-5.2,0),'quad':(-1.9,.9,0),'kayak':(-1.3,-1.0,zs),'paracaidas':(0,0,zs)}[nombre]
    for o in raices: o.location=pos
    for o in S.objects: o.hide_render=True
    for o in G+extra+nuevos+A: o.hide_render=False
    V_={'helicoptero':[((-10.5,-13.5,5.0),(0,-.6,1.5),55),((19,.0,2.4),(0,.0,1.7),62),((.28,-2.02,1.97),(-.15,-4.3,1.15),17),((2.6,-5.6,2.0),(0,-3.0,1.3),40)],
        'quad':[((-2.7,-3.2,1.7),(-.1,-.05,.55),55),((5.0,0,.9),(0,0,.6),60),((.15,1.05,1.85),(0,-.45,.85),30),((2.4,2.9,1.6),(0,.1,.5),55)],
        'kayak':[((-3.0,-3.8,2.3),(-.1,0,0),55),((6.6,0,1.0),(0,0,.1),60),((.7,1.9,1.7),(0,.1,0),35),((-.1,-.3,5.2),(0,0,0),45)],
        'paracaidas':[((-7.5,-10.5,2.0),(0,0,2.2),50),((15,0,2.0),(0,0,2.1),60),((.3,-3.6,-.9),(0,.3,3.6),24),((1.0,-2.0,.8),(0,0,.35),45)]}[nombre]
    rutas=[]
    for i,(p,c,lente) in enumerate(V_):
        ruta=os.path.join(tmp,'%s_%d.png'%(nombre,i)); foto(ruta,p,c,lente=lente,w=900,h=640,muestras=muestras); rutas.append(ruta)
    for a in A: a.location=(0,0,0); a.rotation_euler=(0,0,0)
    for o in extra+nuevos: bpy.data.objects.remove(o)
    return rutas

def main():
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    solo=next((a[7:].split(',') for a in args if a.startswith('--solo=')),None)
    tmp=next((a[6:] for a in args if a.startswith('--tmp=')),os.path.join(tempfile.gettempdir(),'vehiculos2'))
    limpia(); objs,datos,grupos=construye()
    glb=os.path.join(comun.RAIZ,'web','glb','vehiculos2.glb'); nuevo=glb[:-4]+'_nuevo.glb'
    exporta(objs,nuevo); os.replace(nuevo,glb)
    def red(v): return [red(x) for x in v] if isinstance(v,(list,tuple)) else round(v,3) if isinstance(v,float) else v
    ruta=os.path.join(comun.RAIZ,'web','datos','vehiculos2.json')
    with open(ruta,'w',encoding='utf8') as f:
        f.write('{\n'+',\n'.join(' "%s":%s'%(k,json.dumps({a:red(b) for a,b in v.items()},separators=(',',':'))) for k,v in datos.items())+'\n}\n')
    if '--fotos' in args:
        os.makedirs(tmp,exist_ok=True); S=bpy.context.scene
        S.render.image_settings.file_format='PNG'
        for n,g in grupos.items():
            if solo and n not in solo: continue
            R=fotos(n,g,datos[n],tmp)
            hoja_fotos(R[:2],os.path.join(V.CAPT,'vehiculos2-%s.jpg'%n)); hoja_fotos(R[2:],os.path.join(V.CAPT,'vehiculos2-%s-detalle.jpg'%n))
        if not solo or 'lejos' in solo:
            for o in S.objects: o.hide_render=True
            x=0
            for n,(G,r,l,A) in grupos.items():
                if l: l.location.x=x; l.hide_render=False; x+=6
            su=Malla('_suelo'); su.cara([(-60,-60,-.02),(60,-60,-.02),(60,60,-.02),(-60,60,-.02)],'losa'); su.objeto()
            S.render.image_settings.file_format='JPEG'; foto(os.path.join(V.CAPT,'vehiculos2-lejos.jpg'),(-8,-18,9),(2.5,-.5,1),lente=45,w=1400,h=600,muestras=16)
if __name__=='__main__': main()
