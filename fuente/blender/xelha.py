"""Parque natural con caleta, rio y selva (manana). x este, y norte, origen en la caleta.
blender -b --factory-startup -P blender/xelha.py   (antes calcula la planta con xelha_plano.py)"""
import sys,os,subprocess; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from comun import *
from mathutils import noise
import numpy as np
subprocess.run(['py','-X','utf8',os.path.join(RAIZ,'blender','xelha_plano.py')],check=True)
PL=json.load(open(RAIZ+'/_obra/xelha_plano.json')); NZ=np.load(RAIZ+'/_obra/xelha_plano.npz')
R=random.Random(12); PI=math.pi; rad=math.radians
limpia()
OB=[]; col=Malla('col'); I={}
def pon(n,x,y,z,g=0,e=1.0): I.setdefault(n,[]).append([round(x,2),round(y,2),round(z,2),round(g,3),round(e,3)])
def V(*a): return Vector(a)
def T(x,y,z=0,g=0): return Matrix.Translation((x,y,z))@Matrix.Rotation(g,4,'Z')
def nz(x,y,z,f): return noise.noise(Vector((x*f,y*f,z*f)))
def giro_a(dx,dy): return math.atan2(dx,-dy)     # giro para que la cara (-y) mire hacia (dx,dy)

# ================================================================ terreno
XS,YS,S,B=NZ['xs'],NZ['ys'],NZ['S'],NZ['B']; X0,Y0=float(XS[0]),float(YS[0]); NX,NY=len(XS),len(YS); CORE=PL['core']
def suelo_alto(x,y): return 1.05+.2*nz(x,y,0,.045)+.07*nz(x,y,3,.21)
def perfil(d,b,x,y):
    """altura del terreno segun la distancia a la orilla (d>0 tierra) y lo playa que es (b)"""
    G=suelo_alto(x,y)
    if d<=0:
        hondo=1.5+min(3.0,-d*.2)+.6*nz(x,y,7,.09)+.3*nz(x,y,17,.28)
        if d<-5: hondo-=max(0,nz(x,y,9,.11))*1.6*min(1,(-d-5)/4)
        pozo=max(0,1-math.hypot(x-50,y-30)/12); hondo=max(hondo,4.6*min(1,pozo*2))
        roca=-max(1.0,min(4.7,hondo)); playa=max(roca,.05+d*.16)
    else:
        roca=-1.7+(d/2.3)**2*2.35 if d<2.3 else .65+(G-.65)*min(1,(d-2.3)/5)
        playa=min(G,.05+d*.11)
    return roca*(1-b)+playa*b
ZG=np.array([[perfil(float(S[j,i]),float(B[j,i]),float(XS[i]),float(YS[j])) for i in range(NX)] for j in range(NY)])
def malla2(A,x,y,x0,y0,p):
    fx=(x-x0)/p; fy=(y-y0)/p; i=max(0,min(A.shape[1]-2,int(fx))); j=max(0,min(A.shape[0]-2,int(fy))); u=min(1,max(0,fx-i)); v=min(1,max(0,fy-j))
    if u>=v: return float(A[j,i]*(1-u)+A[j,i+1]*(u-v)+A[j+1,i+1]*v)
    return float(A[j,i]*(1-v)+A[j+1,i+1]*u+A[j+1,i]*(v-u))
def H(x,y): return malla2(ZG,x,y,X0,Y0,2.0)
def D(x,y):
    """distancia a la orilla: + en tierra"""
    if X0<=x<=XS[-1] and Y0<=y<=YS[-1]: return malla2(S,x,y,X0,Y0,2.0)
    return malla2(NZ['So'],x,y,float(NZ['xo'][0]),float(NZ['yo'][0]),16.0)
def Bp(x,y): return malla2(B,x,y,X0,Y0,2.0) if X0<=x<=XS[-1] and Y0<=y<=YS[-1] else 0
def orilla_en(x,y,dx,dy,d_obj):
    """avanza desde (x,y) en (dx,dy) hasta que la distancia a la orilla sea d_obj (tierra)"""
    for i in range(400):
        if D(x,y)>=d_obj: return x,y
        x+=dx*.25; y+=dy*.25
    return x,y
def cruce(a,b):
    a=Vector((*a,0)); b=Vector((*b,0)); c=(a+b)/2; d=(b-a).normalized()
    return orilla_en(c.x,c.y,-d.x,-d.y,2.6),orilla_en(c.x,c.y,d.x,d.y,2.6)
p1,p2=cruce((-159,38),(-181,60))
CAMINOS=[
 ([(-16,160),(-16,141),(-15,122)],3.6),
 ([(-15,122),(2,116),(20,113),(40,109),(58,103),(70,91),(74,72),(71,50),(73,30),(74,14),(88,7),(103,-4),(105,-24),(98,-37),(95,-45)],2.8),
 ([(42,-73),(30,-85),(8,-88),(-16,-82),(-34,-64),(-36,-40),(-36,-16),(-50,-28),(-62,-38),(-80,-30),(-92,-8),(-92,18),(-108,30),(-134,26),(-156,36),p1],2.6),
 ([p2,(-182,72),(-166,80),(-138,90),(-112,100),(-96,120),(-70,128),(-46,132),(-30,126),(-15,122)],2.6),
 ([p2,(-188,48),(-192,32),(-197,8),(-207,-2),(-224,-2),(-240,8),(-254,16),(-262,17)],2.2),
 ([(105,-18),(100,-18)],2.4),
 ([(-15,122),(-22,114),(-27,108)],2.2),([(2,116),(9,111)],3.0),
]
SEG=[(V(*a,0),V(*b,0),w) for l,w in CAMINOS for a,b in zip(l,l[1:])]
def dcam(x,y):
    mn=1e9; p=V(x,y,0)
    for a,b,w in SEG:
        d=b-a; t=max(0,min(1,(p-a).dot(d)/max(1e-6,d.length_squared))); q=(p-a-d*t).length-w/2
        if q<mn: mn=q
    return mn
def mz(a,b,t): t=max(0,min(1,t)); return tuple(a[i]+(b[i]-a[i])*t for i in range(3))
def color_suelo(x,y,z):
    d=D(x,y); b=Bp(x,y)
    if z<-.05:
        arena=mz((.6,.6,.5),(.86,.84,.72),.5+nz(x,y,1,.21)+.6*nz(x,y,13,.5))
        pasto=max(0,min(1,(nz(x,y,2,.085)+.45*nz(x,y,5,.27)+.16)*3.5))*max(0,min(1,(-z-1.5)*1.5))
        c=mz(arena,(.09,.2,.07),pasto*(.8+.2*nz(x,y,6,1.1)))
        if d>-2.5: c=mz(c,(.42,.4,.27),(d+2.5)/2.0*(1-b))
        return c
    tierra=mz((.06,.065,.028),(.2,.15,.075),.45+1.3*nz(x,y,4,.075)+.8*nz(x,y,8,.26))
    tierra=mz(tierra,(.055,.11,.022),max(0,nz(x,y,12,.11)+.12)*2.2)
    tierra=mz(tierra,(.42,.34,.2),(1.8-dcam(x,y))/1.6 if d>2 else 0)
    k=max(0,min(1,b*1.6-.35+.5*nz(x,y,9,.35)))*max(0,min(1,(10-d)/4+.6*nz(x,y,11,.4)))
    return mz(tierra,(1,.95,.84),k)
# --- losetas del centro
TILE=32   # celdas de 2 m -> 64 m
for tj in range(0,NY-1,TILE):
    for ti in range(0,NX-1,TILE):
        m=Malla(f'suelo_{ti//TILE}_{tj//TILE}'); VV=[]; idx={}; F={}
        def vi(i,j):
            if (i,j) not in idx: idx[i,j]=len(VV); VV.append((float(XS[i]),float(YS[j]),float(ZG[j,i])))
            return idx[i,j]
        for j in range(tj,min(tj+TILE,NY-1)):
            for i in range(ti,min(ti+TILE,NX-1)):
                for tri in(((i,j),(i+1,j),(i+1,j+1)),((i,j),(i+1,j+1),(i,j+1))):
                    cz=sum(ZG[b_,a] for a,b_ in tri)/3
                    cx=float(sum(XS[a] for a,_ in tri)/3); cy=float(sum(YS[b_] for _,b_ in tri)/3); mt='azulejo_xh_fondo' if cz<-.12 else 'xh_arena' if Bp(cx,cy)>.5 and D(cx,cy)<8 else 'xh_suelo'; F.setdefault(mt,[]).append([vi(a,b_) for a,b_ in tri])
        for mt,fs in F.items():
            us=sorted({v for f in fs for v in f}); rm={v:k for k,v in enumerate(us)}
            m.malla([VV[v] for v in us],[[rm[v] for v in f] for f in fs],mt,[(VV[v][0],VV[v][1]) for v in us],True,[color_suelo(*VV[v]) for v in us])
            for f in fs:
                col.cara([VV[v] for v in f],'blanco')
        OB.append(m.objeto())
# faldon en el borde del centro (tapa la junta con lo lejano) y pared para no salirse
m=Malla('suelo_borde')
borde=[(i,0) for i in range(NX)]+[(NX-1,j) for j in range(NY)]+[(i,NY-1) for i in range(NX-1,-1,-1)]+[(0,j) for j in range(NY-1,-1,-1)]
for (i,j),(k,l) in zip(borde,borde[1:]):
    if (i,j)==(k,l): continue
    a=V(float(XS[i]),float(YS[j]),float(ZG[j,i])); b=V(float(XS[k]),float(YS[l]),float(ZG[l,k]))
    if a.z<-.3 and b.z<-.3:
        col.cara([V(a.x,a.y,-8),V(b.x,b.y,-8),V(b.x,b.y,3),V(a.x,a.y,3)],'blanco'); continue
    m.cara([a-V(0,0,1.6),b-V(0,0,1.6),b,a],'xh_suelo',col=[(.2,.16,.08)]*4); col.cara([a,b,b+V(0,0,3),a+V(0,0,3)],'blanco')
OB.append(m.objeto())
# --- lo lejano (16 m)
XO,YO,SO=NZ['xo'],NZ['yo'],NZ['So']
m=Malla('suelo_lejos')
for j in range(len(YO)-1):
    for i in range(len(XO)-1):
        x,y=float(XO[i]),float(YO[j])
        if CORE[0]<=x<CORE[2] and CORE[1]<=y<CORE[3]: continue
        cs=((i,j),(i+1,j),(i+1,j+1),(i,j+1))
        if max(SO[b_,a] for a,b_ in cs)<-6: continue
        pts=[(float(XO[a]),float(YO[b_]),perfil(float(SO[b_,a]),0,float(XO[a]),float(YO[b_]))) for a,b_ in cs]
        m.cara(pts,'xh_suelo' if min(p[2] for p in pts)>0 else 'azulejo_xh_fondo',suave=True,col=[(.05,.09,.02) if p[2]>0 else (.8,.8,.7) for p in pts])
OB.append(m.objeto())
print('terreno hecho')

# ================================================================ orilla de roca comida por el agua
def color_roca(p):
    k=.8+.38*nz(p.x,p.y,p.z,.9)+.3*nz(p.x,p.y,p.z,2.6)-.35*max(0,nz(p.x,p.y+5,p.z,.45)-.05); manch=max(0,nz(p.x+9,p.y,p.z,.35))
    if p.z<-.12: c=(.34,.44,.3)
    elif p.z<.16: c=(.40,.34,.24)
    elif p.z<.38: c=(.5,.45,.34)
    else: c=(.86,.86,.8)
    return tuple(max(0,min(1,v*k*(1-.45*manch if p.z>.38 else 1))) for v in c)
ESCALAS=(('escala_a',40,-64,-.15,-1),('escala_b',52,45,1,0),('escala_c',0,75,0,1),('escala_d',-92,44,0,-1),('escala_e',-261,6,.1,1),('escala_f',68,6,1,.4))
ABRE=[]
for n_,x,y,dx,dy in ESCALAS:
    px,py=orilla_en(x,y,dx,dy,2.6); d_=V(dx,dy,0).normalized(); ABRE.append((V(px,py,0)-d_*5.6,V(px,py,0)+d_*.8))
def hueco_roca(p):
    m_=1.0
    for a,b in ABRE:
        ab=b-a; t=max(0,min(1,(p-a).dot(ab)/ab.length_squared)); m_=min(m_,max(0,min(1,((p-a-ab*t).length-1.2)/1.4)))
    return m_
PERF=[(-1.0,-2.5),(-.55,-1.5),(-.05,-.75),(.38,-.22),(.42,.05),(-.12,.24),(-.34,.46),(-.18,.66),(.22,.84),(.8,.93),(1.9,.9),(3.2,None)]
nroca=0
for tr in PL['orillas']:
    if len(tr)<4: continue
    N=len(tr); P=[V(t[0],t[1],0) for t in tr]
    Nn=[]
    for k in range(N):
        a=V(0,0,0)
        for q in range(max(0,k-3),min(N,k+4)): a+=V(tr[q][2],tr[q][3],0)
        Nn.append(a.normalized() if a.length>1e-3 else V(tr[k][2],tr[k][3],0))
    anillos=[]; colis=[]
    for k in range(N):
        p=P[k]; n=Nn[k]; fin=min(1,min(k,N-1-k)/7,hueco_roca(p))
        alto=.8+.3*nz(p.x,p.y,1,.12)+.2*nz(p.x,p.y,5,.5)
        entra=1+.9*max(0,nz(p.x,p.y,3,.23))
        ring=[]
        for r,(o,z) in enumerate(PERF):
            if z is None:
                q=p+n*o; ring.append(V(q.x,q.y,min(H(q.x,q.y)-.05,.95))); continue
            o2=o*(entra if o>0 and z<.2 else 1); z2=z*alto/.93 if z>0 else z
            q=p+n*o2+V(0,0,z2)
            d1=nz(q.x,q.y,q.z*1.6,.85)*.26+nz(q.x+4,q.y,q.z,.34)*.45+nz(q.x,q.y+7,q.z,2.3)*.09
            d1-=.3*max(0,noise.noise(q*1.9)-.05)+.16*abs(noise.noise(q*3.7))-.05
            q+=n*d1+V(nz(q.x,q.y,q.z+9,1.3)*.1,nz(q.x+2,q.y,q.z,1.3)*.1,nz(q.x,q.y,q.z,1.1)*.14+nz(q.x,q.y,0,2.4)*.13+nz(q.x+3,q.y,0,.55)*.16 if r>0 else 0)
            gz=min(H(q.x,q.y),z2)
            q.z=q.z*fin+min(q.z,gz-.05)*(1-fin)
            ring.append(q)
        anillos.append(ring)
        top=max(.55,min(.93,alto*.9))
        if fin<1: top=top*fin+min(top,H(p.x,p.y))*(1-fin)
        q=p+n*3.2
        colis.append([p+n*(-.22)+V(0,0,-2.6),p+n*(-.22)+V(0,0,top-.08),p+n*(.25)+V(0,0,top),V(q.x,q.y,min(H(q.x,q.y)+.02,top))])
    nr=len(PERF)
    for c0 in range(0,N-1,70):
        sub=anillos[c0:c0+71]
        if len(sub)<2: continue
        VV=[q for ring in sub for q in ring]; F=[]; U=[]
        for k in range(len(sub)):
            L=0
            for r in range(nr):
                if r: L+=(sub[k][r]-sub[k][r-1]).length
                U.append(((c0+k)*.75,L))
        for k in range(len(sub)-1):
            for r in range(nr-1):
                a=k*nr+r; F.append((a,a+1,a+nr+1,a+nr))
        m=Malla(f'roca_{nroca}'); nroca+=1
        m.malla(VV,F,'azulejo_xh_roca',U,True,[color_roca(q) for q in VV]); OB.append(m.objeto())
    cl=colis[::2]+[colis[-1]]
    for a,b in zip(cl,cl[1:]):
        for r in range(3): col.cara([a[r],b[r],b[r+1],a[r+1]],'blanco')
print('orilla hecha',nroca)

# ================================================================ caminos de sascab
for k,(l,w) in enumerate(CAMINOS):
    pts=[]
    for a,b in zip(l,l[1:]):
        a=V(*a,0); b=V(*b,0); n=max(1,int((b-a).length/1.1))
        pts+=[a.lerp(b,i/n) for i in range(n)]
    pts.append(V(*l[-1],0))
    for _ in range(3): pts=[pts[0]]+[(pts[i-1]+pts[i]*2+pts[i+1])/4 for i in range(1,len(pts)-1)]+[pts[-1]]
    m=Malla(f'suelo_camino_{k}'); rows=[]
    for i,p in enumerate(pts):
        t=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized(); s=V(-t.y,t.x,0); row=[]
        for j,u in enumerate((-.72,-.5,-.2,.2,.5,.72)):
            o=u*w*(1+(.16*nz(p.x,p.y,j,.6) if abs(u)>.4 else 0)); q=p+s*o
            lift=(-.03,.035,.06,.06,.035,-.03)[j]+k*.002
            row.append(V(q.x,q.y,H(q.x,q.y)+lift))
        rows.append(row)
    for i in range(len(rows)-1):
        if D(pts[i].x,pts[i].y)<1.0 or D(pts[i+1].x,pts[i+1].y)<1.0: continue
        for j in range(5):
            mt='camino_borde' if j in(0,4) else 'camino_blanco'
            m.cara([rows[i][j],rows[i+1][j],rows[i+1][j+1],rows[i][j+1]],mt,suave=True)
    OB.append(m.objeto())
    mal=[(round(p.x),round(p.y),round(D(p.x,p.y),1)) for p in pts if D(p.x,p.y)<2.2]
    if mal: print('camino',k,'cerca del agua',mal[:6])

# ================================================================ carpinteria
def tabla(m,M,a,b,mt='tarima',bis=.008):
    m.caja(a,b,mt,M,bis if bis else 0)
def barandilla(m,pts,alto=1.05,paso=1.6,choca=True,cuerda=False,mt='madera_puesto'):
    pts=[V(*p) for p in pts]
    for a,b in zip(pts,pts[1:]):
        L=(b-a).length; n=max(1,round(L/paso))
        for i in range(n+1):
            p=a.lerp(b,i/n); m.tubo([p+V(0,0,-.1),p+V(R.uniform(-.02,.02),R.uniform(-.02,.02),alto+.06)],[.065,.055],mt,7)
        if cuerda:
            for h,f in((alto,.09),(alto*.55,.07)):
                for i in range(n):
                    p=a.lerp(b,i/n); q=a.lerp(b,(i+1)/n)
                    m.tubo([p.lerp(q,t)+V(0,0,h-f*math.sin(PI*t)) for t in(0,.25,.5,.75,1)],.022,'cuerda',5,False)
        else:
            m.tubo([a+V(0,0,alto),b+V(0,0,alto)],.05,mt,7); m.tubo([a+V(0,0,alto*.55),b+V(0,0,alto*.55)],.032,mt,6)
        if choca: col.cara([a+V(0,0,-.1),b+V(0,0,-.1),b+V(0,0,alto+.1),a+V(0,0,alto+.1)],'blanco')
def pasarela(m,p0,p1,ancho,mt='tarima',tabl=.22,grosor=.05,choca=True,zf=None,largueros=True):
    """tablas sueltas de p0 a p1 (con altura); zf(t) suma altura"""
    p0=V(*p0); p1=V(*p1); d=p1-p0; Lh=math.hypot(d.x,d.y); g=math.atan2(d.y,d.x); n=max(2,int(Lh/tabl))
    at=lambda t: p0.lerp(p1,t)+V(0,0,zf(t) if zf else 0)
    s=V(-math.sin(g),math.cos(g),0)*ancho/2
    for i in range(n):
        a=at(i/n); b=at((i+1)/n); c=(a+b)/2; pend=math.atan2(b.z-a.z,Lh/n)
        M=Matrix.Translation(c)@Matrix.Rotation(g+R.uniform(-.012,.012),4,'Z')@Matrix.Rotation(-pend,4,'Y')
        w=ancho/2+R.uniform(-.04,.05); l=Lh/n/math.cos(pend)/2-.008
        m.caja((-l,-w,-grosor+R.uniform(-.004,.004)),(l,w,R.uniform(-.004,.004)),mt,M,.006 if Lh<22 else 0,'')
    nc=max(2,int(Lh/1.5))
    for i in range(nc):
        a=at(i/nc); b=at((i+1)/nc)
        if largueros:
            for q in(-.82,.82): m.tubo([a+s*q+V(0,0,-grosor-.07),b+s*q+V(0,0,-grosor-.07)],.07,'madera_oscura',6,False)
        if choca: col.cara([a-s,b-s,b+s,a+s],'blanco')
    return at,s,nc
def pie_suave(p0,m_,u,s,L=1.0):
    P=[p0+u*t+V(0,0,m_*(t+L)**2/(4*L)-.02) for t in[-L+2*L*i/6 for i in range(7)]]
    for a,b in zip(P,P[1:]): col.cara([a-s,b-s,b+s,a+s],'blanco')
def rampa_tierra(m,q,dx,dy,ancho):
    """rampa de tablas desde el suelo (hacia (dx,dy)) hasta el punto q de una tarima"""
    d=V(dx,dy,0).normalized(); dz=q.z-H(q.x,q.y)
    if dz<.18: return
    b=q+d*max(.9,dz*2.6); b.z=H(b.x,b.y)+.02
    if q.z-b.z>.12: escalera(m,b,q,ancho,False)
def escalera(m,p0,p1,ancho,rail=True,mt='tarima'):
    """de p0 (abajo) a p1 (arriba): peldanos visibles y rampa de choque"""
    p0=V(*p0); p1=V(*p1); d=p1-p0; Lh=math.hypot(d.x,d.y); g=math.atan2(d.y,d.x); n=max(1,int(d.z/.19)); s=V(-math.sin(g),math.cos(g),0)*ancho/2
    for i in range(n):
        c=p0.lerp(p1,(i+.6)/n); M=Matrix.Translation(c)@Matrix.Rotation(g,4,'Z')
        m.caja((-Lh/n/2-.04,-ancho/2,-.06),(Lh/n/2,ancho/2,0),mt,M,.008)
    col.cara([p0-s,p1-s,p1+s,p0+s],'blanco'); pie_suave(p0,d.z/Lh,V(d.x,d.y,0)/Lh,s)
    for q in(-1,1):
        m.tubo([p0+s*q+V(0,0,-.12),p1+s*q+V(0,0,-.12)],.09,'madera_oscura',6)
        if rail: barandilla(m,[p0+s*q*1.04,p1+s*q*1.04],1.0,1.8)
def pilotes(m,pts,z_top,r=.14):
    for x,y in pts:
        m.tubo([(x,y,min(H(x,y),0)-.4),(x+R.uniform(-.04,.04),y+R.uniform(-.04,.04),z_top)],[r*1.15,r*.9],'madera_oscura',9)
        col.tubo([(x,y,min(H(x,y),0)-.4),(x,y,z_top-.1)],r,'blanco',6,False)
def rotulo(m,texto,x,y,z,g,tam=.28,postes=True,fondo='madera_oscura',tinta='pint_crema'):
    lin=texto.split('\n'); w=max(len(t) for t in lin)*tam*.56+tam*1.2; h=len(lin)*tam*1.18+tam*.7; M=T(x,y,z,g)
    m.caja((-w/2,-.02,-h/2),(w/2,.05,h/2),fondo,M,.015)
    for q in(-h/2,h/2): m.caja((-w/2-.04,-.035,q-.035),(w/2+.04,.065,q+.035),'madera_puesto',M,.01)
    if postes:
        for q in(-w/2+.1,w/2-.1):
            p=M@V(q,.09,0); m.tubo([(p.x,p.y,min(H(p.x,p.y),z)-.2),(p.x,p.y,z+h/2+.12)],.055,'madera_puesto',8)
            col.tubo([(p.x,p.y,z-2.5),(p.x,p.y,z+.3)],.07,'blanco',5,False)
    for lado,rz in((-.028,0),(.058,PI)):
        cu=bpy.data.curves.new('t','FONT'); cu.body=texto; cu.size=tam; cu.align_x='CENTER'; cu.align_y='CENTER'; cu.space_line=1.05; cu.resolution_u=2; cu.offset=tam*.012
        o=bpy.data.objects.new('t',cu); bpy.context.scene.collection.objects.link(o); me=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        Mt=M@Matrix.Translation((0,lado,0))@Matrix.Rotation(rz,4,'Z')@Matrix.Rotation(PI/2,4,'X')
        m.malla([v.co[:] for v in me.vertices],[list(p.vertices) for p in me.polygons],tinta,None,False,None,Mt)
        bpy.data.objects.remove(o); bpy.data.curves.remove(cu); bpy.data.meshes.remove(me)

# --- puentes de madera sobre el rio (arqueados)
def puente(nombre,a,b,arco=.9):
    m=Malla(nombre); za=H(*a)+.06; zb=H(*b)+.06
    at,s,nc=pasarela(m,(*a,za),(*b,zb),2.3,zf=lambda t:arco*math.sin(PI*t),choca=False)
    pts=[at(i/10) for i in range(11)]
    for p,q in zip(pts,pts[1:]): col.cara([p-s,q-s,q+s,p+s],'blanco')
    for q in(-.95,.95): barandilla(m,[p+s*q for p in pts[::2]],1.0,1.5,True,True)
    for t in(.3,.7):
        p=at(t); pilotes(m,[((p+s*.8).x,(p+s*.8).y),((p-s*.8).x,(p-s*.8).y)],p.z-.1,.12)
    OB.append(m.objeto())
puente('puente_rio',p1,p2,.8)
def pie(p,q,n):
    m=Malla(n)
    pts=[V(*p,0).lerp(V(*q,0),i/8) for i in range(9)]
    for a,b in zip(pts,pts[1:]):
        t=(b-a).normalized(); s=V(-t.y,t.x,0)*1.05
        m.cara([V(c.x,c.y,H(c.x,c.y)+.05) for c in(a-s,b-s,b+s,a+s)],'camino_blanco',suave=True)
    OB.append(m.objeto())
q1,q2=cruce((-219,-2),(-219,-42)); puente('puente_rio2',q1,q2,.7); pie(q1,(-216,-2),'suelo_acc_c')
# --- puente flotante sobre la boca de la caleta
f0=V(45,-69,0); f1=V(91,-47,0); fd=(f1-f0).normalized()
c=(f0+f1)/2
a0=orilla_en(c.x,c.y,-fd.x,-fd.y,1.9); a1=orilla_en(c.x,c.y,fd.x,fd.y,1.9)
m=Malla('puente_flotante'); A=V(*a0,0); Bf=V(*a1,0); U=(Bf-A).normalized(); L=(Bf-A).length
ra=A+U*4.6; rb=Bf-U*4.6; ZF=.34
for p,q in((A,ra),(Bf,rb)):
    za=max(.98,H(p.x,p.y)+.04); at,s,_=pasarela(m,(p.x,p.y,za),(q.x,q.y,ZF),2.4,largueros=True)
    for k in(-.95,.95): barandilla(m,[at(0)+s*k,at(1)+s*k],1.0,1.5,True,True)
    rampa_tierra(m,V(p.x,p.y,za),p.x-q.x,p.y-q.y,2.2)
at,s,_=pasarela(m,(ra.x,ra.y,ZF),(rb.x,rb.y,ZF),2.4,zf=lambda t:.025*math.sin(t*47)+.012*math.sin(t*113),tabl=.25)
for k in(-.95,.95): barandilla(m,[at(0)+s*k,at(1)+s*k],.92,2.2,True,True)
n=int((rb-ra).length/2.3)
for i in range(n+1):
    p=ra.lerp(rb,i/n)
    for k in(-.62,.62):
        c=p+s*k; m.tubo([c-U*.55+V(0,0,.06),c-U*.42+V(0,0,.06),c+U*.42+V(0,0,.06),c+U*.55+V(0,0,.06)],[.14,.23,.23,.14],'cen_flota' if i%2==0 else 'pint_azul',12)
OB.append(m.objeto()); PUENTE=(A,Bf)
# --- plataforma de salto de 5 m
m=Malla('salto'); SX,SY=54.0,30.0
pasarela(m,(SX-2.2,SY,5.0),(SX+2.4,SY,5.0),3.6)
m.caja((SX-3.5,SY-.45,4.9),(SX-2.1,SY+.45,4.99),'pint_crema',None,.02); col.caja((SX-3.5,SY-.45,4.9),(SX-2.1,SY+.45,4.99),'blanco')
barandilla(m,[(SX-2.2,SY+1.75,5),(SX+2.4,SY+1.75,5)]); barandilla(m,[(SX-2.2,SY-1.75,5),(SX+2.4,SY-1.75,5)])
for q in(-1.75,1.75): barandilla(m,[(SX-2.2,SY+q,5),(SX-2.2,SY+q*.34,5)])
pilotes(m,[(SX-1.9,SY-1.6),(SX-1.9,SY+1.6),(SX+2.1,SY-1.6),(SX+2.1,SY+1.6)],4.95,.18)
for y in(SY-1.6,SY+1.6):
    m.tubo([(SX-1.9,y,.4),(SX+2.1,y,4.6)],.07,'madera_oscura',7); m.tubo([(SX+2.1,y,.4),(SX-1.9,y,4.6)],.07,'madera_oscura',7)
ex=SX+2.4+11.6
escalera(m,(ex,SY,H(ex,SY)+.05),(SX+2.4,SY,5.0),1.6)
pilotes(m,[(SX+6.4,SY-.7),(SX+6.4,SY+.7)],2.9,.11)
rotulo(m,'PLATAFORMA 5 m\nSalta solo si cubre libre',ex+.3,SY+2.6,H(ex,SY)+1.5,-PI/2,.19)
OB.append(m.objeto())
# --- escaleras para salir del agua
def escala_agua(n,x,y,dx,dy):
    """(dx,dy): hacia tierra"""
    px,py=orilla_en(x,y,dx,dy,2.6); d=V(dx,dy,0).normalized(); m=Malla(n); top=V(px,py,max(.98,H(px,py)+.03)); bajo=top-d*5.6; bajo.z=-1.25
    escalera(m,bajo,top,1.5,True); rampa_tierra(m,top,dx,dy,1.5)
    OB.append(m.objeto())
for e_ in ESCALAS: escala_agua(*e_)
# --- miradores
def mirador(n,x,y,g,z=2.3):
    m=Malla(n); M=T(x,y,0,g); w=lambda a,b,c: M@V(a,b,c)
    pasarela(m,w(-2.6,0,z),w(2.6,0,z),4.0)
    for a,b in(((-2.5,-1.9),(2.5,-1.9)),((-2.5,-1.9),(-2.5,1.9)),((2.5,-1.9),(2.5,1.9))): barandilla(m,[w(*a,z),w(*b,z)],1.05,1.4)
    pilotes(m,[(w(a,b,0).x,w(a,b,0).y) for a in(-2.3,2.3) for b in(-1.7,1.7)],z-.06,.15)
    p=w(0,6.8,0); escalera(m,(p.x,p.y,H(p.x,p.y)+.03),w(0,2.0,z),1.6)
    for k in(-1,1): barandilla(m,[w(k*2.5,1.9,z),w(k*.85,1.9,z)],1.05,1.4)
    OB.append(m.objeto())
MIRA={}
def mirador_en(n,x,y,dx,dy):
    """se asienta en la orilla mirando al agua; (dx,dy) hacia tierra"""
    px,py=orilla_en(x,y,dx,dy,.8); MIRA[n]=(px,py); mirador(n,px,py,giro_a(dx,dy)+PI-PI, 2.3) if False else mirador(n,px,py,math.atan2(-dx,dy))
mirador_en('mirador_boca',36,-55,0,-1); mirador_en('mirador_oeste',-105,62,.1,-1)
# --- tirolesa
def torre_tiro(n,x,y,z,dyesc):
    m=Malla(n)
    pasarela(m,(x-1.8,y,z),(x+1.8,y,z),3.6)
    for q in(-1,1): barandilla(m,[(x+q*1.75,y-1.75,z),(x+q*1.75,y+1.75,z)],1.05,1.2)
    barandilla(m,[(x-1.75,y-dyesc*1.75,z),(x+1.75,y-dyesc*1.75,z)],1.05,1.2,True,True)
    for q in(-1,1): barandilla(m,[(x+q*1.75,y+dyesc*1.75,z),(x+q*.85,y+dyesc*1.75,z)])
    pts=[(x+a,y+b) for a in(-1.55,1.55) for b in(-1.55,1.55)]
    for px,py in pts: m.tubo([(px,py,H(px,py)-.3),(px,py,z+2.5)],[.17,.13],'madera_oscura',9); col.tubo([(px,py,H(px,py)),(px,py,z+2.4)],.16,'blanco',6,False)
    k=H(x,y)
    while k<z-2.5:
        for a,b in((0,1),(2,3),(0,2),(1,3)):
            m.tubo([(*pts[a],k+.3),(*pts[b],k+2.4)],.05,'madera_oscura',6,False)
        k+=2.6
    # tejadillo de palma
    for q,(a,b) in enumerate((((-1,-1),(1,-1)),((1,-1),(1,1)),((1,1),(-1,1)),((-1,1),(-1,-1)))):
        m.cara([(x+a[0]*2.2,y+a[1]*2.2,z+2.35),(x+b[0]*2.2,y+b[1]*2.2,z+2.35),(x,y,z+3.5)],'paja')
    Lh=(z-H(x,y+dyesc*(1.8+(z-1)/.42)))/.42; yb=y+dyesc*(1.8+Lh)
    escalera(m,(x,yb,H(x,yb)+.03),(x,y+dyesc*1.8,z),1.5)
    for t in(.3,.55,.8):
        q=y+dyesc*(1.8+Lh*(1-t)); zz=H(x,yb)+(z-H(x,yb))*t
        if zz-H(x,q)>1.2: pilotes(m,[(x-.65,q),(x+.65,q)],zz-.15,.1)
    OB.append(m.objeto())
TA=(-66,-16,9.5); TB=(-48,121,4.2)
torre_tiro('tiro_a',*TA,-1); torre_tiro('tiro_b',*TB,1)
m=Malla('cable')
a=V(TA[0],TA[1]+1.4,TA[2]+2.25); b=V(TB[0],TB[1]-1.4,TB[2]+2.25)
SAG=6.0; cab=lambda t: a.lerp(b,t)+V(0,0,-SAG*math.sin(PI*t))
m.tubo([cab(i/60) for i in range(61)],.028,'metal_negro',5,False)
p=cab(.04)+V(0,0,-.35)
def cada(pts,paso=1.25):
    """reparte puntos a distancia constante por una linea"""
    L=[0]
    for u_,v_ in zip(pts,pts[1:]): L.append(L[-1]+(v_-u_).length)
    n=max(1,math.ceil(L[-1]/paso)); out=[]; k=0
    for i in range(n+1):
        d_=L[-1]*i/n
        while k<len(pts)-2 and L[k+1]<d_: k+=1
        out.append(pts[k].lerp(pts[k+1],min(1,max(0,(d_-L[k])/max(1e-6,L[k+1]-L[k])))))
    return out
t_fin=min((i/200 for i in range(60,180) if D(cab(i/200).x,cab(i/200).y)<-3),key=lambda t:cab(t).z)
tir=[V(TA[0],TA[1]+1.4,TA[2])]+[cab(t_fin*i/100)-V(0,0,2.0) for i in range(1,101)]
print('tirolesa acaba en',[round(v,1) for v in tir[-1]],'D',round(D(tir[-1].x,tir[-1].y),1))
RIELES=[dict(n='Tirarte por la tirolesa',pose='colgado',pts=[[round(v,2) for v in q] for q in cada(tir)],v=9,fin='agua')]; m.caja((p.x-.09,p.y-.16,p.z-.06),(p.x+.09,p.y+.16,p.z+.06),'pint_rojo',None,.02)
for q in(-.14,.14): m.tubo([(p.x,p.y+q,p.z),(p.x+q*.6,p.y,p.z-.95)],.012,'cuerda',4,False)
m.tubo([(p.x-.2,p.y,p.z-.95),(p.x+.2,p.y,p.z-.95)],.03,'goma',6)
OB.append(m.objeto())
print('pasarelas hechas')

# ================================================================ torre mirador con tobogan
m=Malla('torre'); mt=Malla('torre_tobogan'); TX,TY=93.0,-18.0; Z0=H(TX,TY); ZD=17.0
def pol(r,a,z): return V(TX+r*math.cos(a),TY+r*math.sin(a),z)
def cil(mm,r0,r1,z0,z1,mat_,n=36,tapa=False):
    V_=[];F=[];U=[]
    for k in range(n+1):
        a=2*PI*k/n; V_+=[pol(r0,a,z0),pol(r1,a,z1)]; U+=[(a*r0,z0),(a*r0,z1)]
    for k in range(n): F.append((2*k,2*k+2,2*k+3,2*k+1))
    mm.malla(V_,F,mat_,U,True)
    if tapa: mm.cara([pol(r1,2*PI*k/n,z1) for k in range(n)],mat_)
cil(m,2.5,2.3,Z0-.4,Z0+.9,'va_piedra'); cil(m,2.18,1.9,Z0+.9,ZD,'va_blanco'); cil(m,1.9,1.75,ZD,ZD+3.6,'va_blanco')
for z in(5.2,10.2,15.2): cil(m,2.3,2.3,z,z+.45,'pint_rojo')
for z in(3.4,7.6,12.4):
    for k in range(4):
        a=k*PI/2+.5; rr=2.18-(2.18-1.9)*(z-Z0)/(ZD-Z0); M=Matrix.Translation(pol(rr,a,z))@Matrix.Rotation(a,4,'Z')
        m.caja((-.1,-.28,-.45),(.03,.28,.45),'vidrio_ventana',M);
        for dy in(-.33,.28): m.caja((-.08,dy,-.5),(.09,dy+.05,.5),'madera_oscura',M)
        for dz in(-.52,.46): m.caja((-.08,-.33,dz),(.11,.33,dz+.06),'madera_oscura',M)
col.tubo([(TX,TY,Z0-.4),(TX,TY,ZD+3.6)],[2.2,1.8],'blanco',16)
# escalera de caracol
RI,RE=2.15,3.95; subida=0.9; th=(ZD-Z0)/subida; n=int((ZD-Z0)/.2)
for i in range(n):
    a0_,a1_=th*i/n,th*(i+1)/n; z=Z0+(ZD-Z0)*(i+1)/n
    q=[pol(RI,a0_,z),pol(RE,a0_,z),pol(RE,a1_+.012,z),pol(RI,a1_+.012,z)]
    m.cara(q,'tarima'); m.cara([p-V(0,0,.09) for p in q][::-1],'madera_oscura'); m.cara([pol(RI,a0_,z-.09),pol(RE,a0_,z-.09),pol(RE,a0_,z),pol(RI,a0_,z)],'madera_oscura')
    col.cara([pol(RI,a0_,z-(ZD-Z0)/n),pol(RE,a0_,z-(ZD-Z0)/n),pol(RE,a1_,z),pol(RI,a1_,z)],'blanco')
for k in range(6):
    t0,t1=-1+2*k/6,-1+2*(k+1)/6; L_=.33; m_=(ZD-Z0)/th
    z0_=Z0-.02+m_*L_*(t0+1)**2/4; z1_=Z0-.02+m_*L_*(t1+1)**2/4
    col.cara([pol(RI,t0*L_,z0_),pol(RE,t0*L_,z0_),pol(RE,t1*L_,z1_),pol(RI,t1*L_,z1_)],'blanco')
ez=[pol(RE,th*i/48,Z0+(ZD-Z0)*i/48) for i in range(49)]
m.tubo([p+V(0,0,1.05) for p in ez],.055,'madera_puesto',8); m.tubo([p+V(0,0,-.16) for p in ez],.1,'madera_oscura',8); m.tubo([p+V(0,0,.55) for p in ez],.025,'cuerda',5)
for i,p in enumerate(ez):
    m.tubo([p+V(0,0,-.1),p+V(0,0,1.05)],.035,'madera_puesto',6,False)
    if i and i>2: q=ez[i-1]; col.cara([q+V(0,0,-.1),p+V(0,0,-.1),p+V(0,0,1.15),q+V(0,0,1.15)],'blanco')
# mirador de arriba
RD=5.2; hueco=(th-2.7,th+.02)
def en_hueco(a):
    d=(a-hueco[0])%(2*PI); return d<(hueco[1]-hueco[0])
nseg=48
for k in range(nseg):
    a0_,a1_=2*PI*k/nseg,2*PI*(k+1)/nseg; am=(a0_+a1_)/2
    tramos=[(1.8,2.15),(RE+.1,RD)] if en_hueco(am) else [(1.8,RD)]
    for r0,r1 in tramos:
        q=[pol(r0,a0_,ZD),pol(r1,a0_,ZD),pol(r1,a1_,ZD),pol(r0,a1_,ZD)]
        m.cara(q,'tarima'); m.cara([p-V(0,0,.25) for p in q][::-1],'madera_oscura'); col.cara(q,'blanco')
    m.cara([pol(RD,a0_,ZD-.25),pol(RD,a1_,ZD-.25),pol(RD,a1_,ZD),pol(RD,a0_,ZD)],'pint_rojo')
    if k%4==0: m.tubo([pol(2.0,am,ZD-2.4),pol(4.8,am,ZD-.25)],.09,'madera_oscura',6,False)
# barandilla del hueco y del borde (abierta donde sale el tobogan)
def arco_r(r,a0_,a1_,z,n): return [pol(r,a0_+(a1_-a0_)*i/n,z) for i in range(n+1)]
barandilla(m,arco_r(RE+.14,hueco[0]+.02,hueco[1]-.55,ZD,3),1.05,1.2)
barandilla(m,[pol(2.2,hueco[0],ZD),pol(RE+.1,hueco[0],ZD)])
RT=6.6; AN=.78; baja_h=2.24; thl=5.7; f0_=PI/2-thl
barandilla(m,arco_r(RD-.08,f0_+.17,f0_+2*PI-.17,ZD,24),1.1,1.3)
# pasillo a la boca del tobogan
q=[pol(RD-.2,f0_-.13,ZD),pol(RT+AN,f0_-.1,ZD),pol(RT+AN,f0_+.1,ZD),pol(RD-.2,f0_+.13,ZD)]
m.cara(q,'tarima'); col.cara(q,'blanco'); barandilla(m,[q[1],q[2]],1.0)
barandilla(m,[pol(RD,f0_-.14,ZD),pol(RT+AN,f0_-.11,ZD)])
# tejado
cil(m,3.4,.15,ZD+3.5,ZD+6.0,'va_teja',24); cil(m,3.4,3.4,ZD+3.32,ZD+3.5,'madera_oscura',24)
cil(m,.14,.1,ZD+6.0,ZD+7.2,'laton',10,True)
for k in range(8): m.tubo([pol(2.9,k*PI/4+.2,ZD),pol(3.1,k*PI/4+.2,ZD+3.4)],.07,'madera_puesto',8) if not en_hueco(k*PI/4+.2) else None
# canal del tobogan
camino_t=[pol(RT,f0_+thl*i/60,ZD-(ZD-4.4)*i/60) for i in range(61)]
ini=camino_t[-1]; fin=V(72.5,TY+RT,.55)
camino_t+=[ini.lerp(fin,i/16) for i in range(1,17)]
def seccion_t(p,t,abre=False):
    s=V(-t.y,t.x,0).normalized()
    return [p+s*u+V(0,0,w if not(abre and u>.3 and w>0) else .03) for u,w in((-.92,.62),(-.82,.66),(-.72,.6),(-.62,.14),(-.34,0),(.34,0),(.62,.14),(.72,.6),(.82,.66),(.92,.62),(.74,-.12),(-.74,-.12))]
secs=[]
for i,p in enumerate(camino_t):
    t=camino_t[min(i+1,len(camino_t)-1)]-camino_t[max(i-1,0)]; secs.append(seccion_t(p,t,i<5))
NS_=len(secs[0]); Ld=0
for i in range(len(secs)-1):
    a,b=secs[i],secs[i+1]; l=(camino_t[i+1]-camino_t[i]).length
    for j in range(NS_):
        k=(j+1)%NS_; mat_='pint_turquesa' if 2<=j<=6 else 'pint_crema'
        mt.cara([a[j],b[j],b[k],a[k]],mat_,uv=[(j*.2,Ld),(j*.2,Ld+l),(k*.2,Ld+l),(k*.2,Ld)],suave=True)
    if i%5==0: mt.tubo([a[10]+V(0,0,-.03),a[11]+V(0,0,-.03)],.07,'madera_oscura',6)
    for u,v in((4,5),): col.cara([a[2]+V(0,0,-.6),b[2]+V(0,0,-.6),V(b[7].x,b[7].y,b[2].z-.6),V(a[7].x,a[7].y,a[2].z-.6)],'blanco')
    col.cara([a[2],b[2],b[2]+V(0,0,.55),a[2]+V(0,0,.55)],'blanco'); (col.cara([a[7],b[7],b[7]+V(0,0,.55),a[7]+V(0,0,.55)],'blanco') if i>4 else None)
    Ld+=l
mt.cara(secs[-1][::-1],'pint_crema')
RIELES.insert(0,dict(n='Bajar por el tobogán',pose='sentado',pts=[[round(v,2) for v in q] for q in cada(camino_t)],v=7,fin='agua'))
for i in list(range(6,len(camino_t)-4,7)):
    p=camino_t[i]; g=min(H(p.x,p.y),0)
    if p.z>1.6 and not (abs(p.x-TX)<4 and abs(p.y-TY)<4):
        mt.tubo([(p.x,p.y,g-.3),(p.x,p.y,p.z-.12)],[.17,.12],'va_blanco',10); col.tubo([(p.x,p.y,g-.3),(p.x,p.y,p.z-.8)],.16,'blanco',6,False)
rotulo(m,'TORRE MIRADOR\nTobogán a la caleta',TX+4.6,TY+3.6,Z0+1.5,PI/2,.22)
OB+=[m.objeto(),mt.objeto()]
print('torre hecha')

# ================================================================ palapas y servicios
def paja_faldon(m,a,b,c,d,flecos=True):
    """un agua del tejado: a-b alero, c-d cumbrera; hiladas solapadas con flecos"""
    a,b,c,d=V(*a),V(*b),V(*c),V(*d); nh=max(3,int(((d-a).length)/.75))
    n=(b-a).cross(d-a).normalized()
    if n.z<0: n=-n
    for k in range(nh):
        t0=k/nh; t1=min(1,(k+1.35)/nh); p0=a.lerp(d,t0); p1=b.lerp(c,t0); q0=a.lerp(d,t1); q1=b.lerp(c,t1)
        L=(p1-p0).length; ns=max(1,int(L/.55)); el=n*.09
        abajo=[p0.lerp(p1,i/ns)+el*(1.2+R.uniform(-.3,.6))+V(0,0,R.uniform(-.06,.02)) for i in range(ns+1)]
        arriba=[q0.lerp(q1,i/ns)+el*.2 for i in range(ns+1)]
        for i in range(ns):
            m.cara([abajo[i],abajo[i+1],arriba[i+1],arriba[i]],'paja',suave=True)
            for j in range(3):
                t=(j+R.random())/3; p=abajo[i].lerp(abajo[i+1],t); down=(a-d).normalized(); s=(b-a).normalized()*R.uniform(.02,.045); e=p+down*R.uniform(.12,.34)+V(0,0,R.uniform(-.07,0))
                cc=(R.uniform(.19,.3),R.uniform(.13,.19),R.uniform(.05,.09))
                m.cara([p-s,p+s,e],'hoja_seca',col=[cc]*3)
    m.cara([a-n*.05,d-n*.05,c-n*.05,b-n*.05],'paja')
def palapa(n,cx,cy,w,d,alero=3.0,cumbre=None,suelo=True,paso=4.2,postes_medio=False,z=None):
    m=Malla(n); z=H(cx,cy) if z is None else z; zs=z+.14; cumbre=cumbre or alero+d*.36
    x0,x1,y0,y1=cx-w/2,cx+w/2,cy-d/2,cy+d/2
    if suelo:
        k=y0
        while k<y1-.01:
            k2=min(y1,k+.3); xx=x0
            while xx<x1-.01:
                l=min(x1-xx,R.uniform(2.2,4.5)); m.caja((xx+.006,k+.006,z-.3),(xx+l,k2,zs+R.uniform(-.004,.004)),'tarima'); xx+=l
            k=k2
        col.caja((x0,y0,z-.4),(x1,y1,zs),'blanco')
    nx=max(1,round((w-.6)/paso))
    xs=[x0+.3+(w-.6)*i/nx for i in range(nx+1)]
    ys=[y0+.3,y1-.3]+([cy] if postes_medio else [])
    for x in xs:
        for y in ys:
            m.tubo([(x,y,z-.1),(x+R.uniform(-.05,.05),y+R.uniform(-.05,.05),z+alero*.5),(x,y,zs+alero+(.0 if y!=cy else cumbre-alero-.3))],[.19,.15,.13],'madera_puesto',10); col.tubo([(x,y,z),(x,y,z+alero)],.17,'blanco',6,False)
            if y!=cy: m.tubo([(x,y,zs+alero-.8),(x,y+(.75 if y<cy else -.75),zs+alero-.02)],.07,'madera_puesto',7,False)
    for y in(y0+.3,y1-.3): m.tubo([(x0,y,zs+alero),(x1,y,zs+alero)],.12,'madera_puesto',9)
    for x in xs:
        m.tubo([(x,y0+.3,zs+alero+.05),(x,y1-.3,zs+alero+.05)],.1,'madera_puesto',8)
        m.tubo([(x,cy,zs+alero),(x,cy,zs+cumbre-.15)],.09,'madera_puesto',8,False)
    ov=.8; h=(w-d)/2 if w>d else 0
    za=zs+alero-.05; zc=zs+cumbre
    A=(x0-ov,y0-ov,za); Bb=(x1+ov,y0-ov,za); C=(x1+ov,y1+ov,za); Dd=(x0-ov,y1+ov,za)
    r0=(cx-max(h,.4),cy,zc); r1=(cx+max(h,.4),cy,zc)
    paja_faldon(m,A,Bb,r1,r0); paja_faldon(m,C,Dd,r0,r1); paja_faldon(m,Bb,C,r1,r1); paja_faldon(m,Dd,A,r0,r0)
    m.tubo([(r0[0]-.3,cy,zc+.08),(cx,cy,zc+.12),(r1[0]+.3,cy,zc+.08)],.2,'paja',9)
    for p,q in((A,r0),(Bb,r1),(C,r1),(Dd,r0)): m.tubo([V(*p)+V(0,0,.1),V(*q)+V(0,0,.1)],.09,'paja',7)
    OB.append(m.objeto()); return zs
ASI=[]; GEN=[]
# restaurante
RX,RY,RW,RD_=15,101.5,26,13
zr=palapa('palapa_rest',RX,RY,RW,RD_,3.3,6.9,True,5.0)
for i,x in enumerate((5.5,10.5,15.5,20.5,25)):
    for j,y in enumerate((98.0,102.2)):
        xx=x+R.uniform(-.2,.2); yy=y+R.uniform(-.15,.15); pon('mesa_puesta',xx,yy,zr,R.uniform(-.06,.06))
        for k in range(4):
            a=k*PI/2+R.uniform(-.12,.12); d=.78+R.uniform(-.03,.1); sx,sy=xx+d*math.cos(a),yy+d*math.sin(a); g=a-PI/2
            pon('silla_mimbre',sx,sy,zr,g); ASI.append([sx,sy,zr,g,'sentado'])
            if R.random()<.3: GEN.append([sx,sy,zr,g,'sentado'])
for x in(7,11.5,16): pon('bufe_isla',x,105.8,zr,0);
m=Malla('rest_cosas')
m.caja((19.2,105.2,zr),(26.8,106.2,zr+.95),'madera_puesto',None,.02); m.caja((19.1,105.1,zr+.95),(26.9,106.3,zr+1.01),'marmol_claro',None,.01); col.caja((19.2,105.2,zr),(26.8,106.2,zr+1.0),'blanco')
for k in range(24):
    x=19.5+k*.3; m.tubo([(x,105.17,zr+.08),(x,105.17,zr+.9)],.05,'madera_oscura',6,False)
rotulo(m,'LA PALAPA GRANDE\nBufé todo el día',15,94.75,zr+2.95,0,.34,False)
rotulo(m,'Cocina',23,107.9,zr+2.3,0,.26,False)
OB.append(m.objeto())
for x in(6,12,18,24): pon('lampara_campana',x,100,zr+2.75,0)
# bar
zb=palapa('palapa_bar',52,96,8,6.5,2.9,5.1)
for k in range(3): pon('barra_bar_botellas',49.6+k*2.42,96.8,zb,0)
for k in range(8):
    x=49.0+k*.82; pon('taburete_bar',x,95.75,zb,R.uniform(0,6))
    if k in(1,2,6): GEN.append([x,95.75,zb,PI,'sentado'])
GEN.append([52,98,zb,0,'quieto'])
m=Malla('bar_rotulo'); rotulo(m,'BAR EL MANGLAR',52,92.6,zb+2.62,0,.3,False); OB.append(m.objeto())
# alquiler de aletas y chalecos
za_=palapa('palapa_aletas',-9,104,8,6,2.8,4.9)
m=Malla('aletas')
m.caja((-12.4,102.0,za_),(-7.6,102.7,za_+.95),'madera_puesto',None,.02); m.caja((-12.5,101.9,za_+.95),(-7.5,102.8,za_+1.0),'madera_clara',None,.008); col.caja((-12.4,102.0,za_),(-7.6,102.7,za_+1),'blanco')
def aleta(m,M,mat_):
    pts=[(-.055,0,0),(.055,0,0),(.07,0,.22),(.13,0,.62),(.05,0,.58),(0,0,.64),(-.05,0,.58),(-.13,0,.62),(-.07,0,.22)]
    for dy in(0,.025): m.cara([M@V(x,dy,z) for x,_,z in pts][::(1 if dy==0 else -1)],mat_)
    for k in range(len(pts)):
        a,b=pts[k],pts[(k+1)%len(pts)]; m.cara([M@V(a[0],.025,a[2]),M@V(b[0],.025,b[2]),M@V(b[0],0,b[2]),M@V(a[0],0,a[2])],mat_)
    m.tubo([M@V(-.05,.02,.04),M@V(-.06,.07,-.04),M@V(.06,.07,-.04),M@V(.05,.02,.04)],.028,'goma',6)
for f,z in enumerate((za_+.35,za_+1.45)):
    m.tubo([(-12.6,106.3,z+.66),(-5.6,106.3,z+.66)],.035,'madera_oscura',7)
    for i in range(20):
        x=-12.3+i*.34; aleta(m,T(x,106.22,z+.03,R.uniform(-.1,.1))@Matrix.Rotation(R.uniform(-.06,.06),4,'Y'),['pint_azul','cen_flota','pint_turquesa','pint_negro','pint_rojo'][(i//2+f*2)%5])
for q in(-12.7,-5.5): m.tubo([(q,106.3,za_),(q,106.3,za_+2.2)],.06,'madera_oscura',8)
m.tubo([(-5.5,101.9,za_+1.75),(-5.5,105.6,za_+1.75)],.03,'acero',7)
for i in range(9):
    y=102.2+i*.38; M=T(-5.5,y,za_+1.12,R.uniform(-.15,.15))
    for q in(-.14,.02): m.caja((q,-.06,0),(q+.12,.07,.55),'cen_chaleco',M,.045)
    m.caja((-.14,-.05,.0),(.14,.06,.16),'cen_chaleco',M,.03)
rotulo(m,'ALETAS Y CHALECOS',-9,100.1,za_+2.55,0,.27,False)
OB.append(m.objeto()); GEN.append([-10,104,za_,0,'quieto']); GEN.append([-9,100.8,za_,PI,'quieto'])
# taquillas
zt=palapa('palapa_taquillas',-30,108,9,5,2.7,4.6)
m=Malla('taquillas')
for fila,yy in((0,109.6),):
    for i in range(18):
        for k in range(3):
            x=-33.9+i*.43; z=zt+.12+k*.6
            m.caja((x+.008,yy-.02,z+.008),(x+.422,yy,z+.592),'pint_turquesa' if (i//3+k)%2==0 else 'pint_ocre',None,.006)
            for q in range(3): m.caja((x+.1,yy-.026,z+.46+q*.035),(x+.32,yy-.02,z+.472+q*.035),'metal_negro')
            m.caja((x+.34,yy-.045,z+.27),(x+.365,yy-.02,z+.34),'cromo',None,.006)
    m.caja((-33.95,yy,zt),(-26.1,yy+.55,zt+1.97),'madera_oscura',None,.02); col.caja((-33.95,yy-.03,zt),(-26.1,yy+.55,zt+2),'blanco')
m.caja((-32.5,106.8,zt+.38),(-28,107.25,zt+.45),'madera',None,.012)
for x in(-32.3,-30.2,-28.3): m.caja((x,106.85,zt),(x+.08,107.2,zt+.38),'metal_negro')
rotulo(m,'TAQUILLAS',-30,105.25,zt+2.45,0,.3,False); OB.append(m.objeto())
# duchas y toallas
m=Malla('servicios_rotulos')
for k in range(4):
    x=33+k*1.6; z=H(x,99); pon('ducha_playa',x,99.3,z,0);
rotulo(m,'DUCHAS',35.4,100.6,H(35,100)+2.4,0,.24)
zt2=palapa('palapa_toallas',40,103.5,5,4,2.6,4.2)
for k in range(3): pon('toallero',38.6+k*1.35,104.4,zt2,0)
m.caja((38,101.8,zt2),(42,102.4,zt2+.95),'madera_puesto',None,.02); col.caja((38,101.8,zt2),(42,102.4,zt2+.95),'blanco')
rotulo(m,'TOALLAS',40,101.0,zt2+2.35,0,.26,False); GEN.append([40,103.2,zt2,0,'quieto'])
# entrada
ze=H(-16,141)
for x in(-20.2,-11.8):
    m.tubo([(x,141,ze-.4),(x,141,ze+4.6)],[.36,.28],'madera_puesto',12); col.tubo([(x,141,ze),(x,141,ze+4)],.33,'blanco',8,False)
    for k in range(9): a=k*.7; m.tubo([(x+.4*math.cos(a),141+.4*math.sin(a),ze-.05),(x+.45*math.cos(a+1),141+.45*math.sin(a+1),ze+.3)],.12,'va_piedra',7)
m.tubo([(-20.9,141,ze+4.35),(-11.1,141,ze+4.35)],.17,'madera_puesto',10)
paja_faldon(m,(-21.4,139.9,ze+4.5),(-10.6,139.9,ze+4.5),(-11.2,141,ze+5.5),(-20.8,141,ze+5.5))
paja_faldon(m,(-10.6,142.1,ze+4.5),(-21.4,142.1,ze+4.5),(-20.8,141,ze+5.5),(-11.2,141,ze+5.5))
rotulo(m,'CALETA SERENA\nparque natural',-16,140.85,ze+3.55,0,.46,False)
rotulo(m,'Caleta  250 m\nRío  →\nTorre mirador  ←',-11.5,118.5,H(-11.5,118.5)+1.5,0,.2)
rotulo(m,'Puente flotante\n↓',96,-37,H(96,-37)+1.5,giro_a(-.3,1),.22)
rotulo(m,'Nacimiento del río\nBaja nadando hasta la caleta',-262,21,H(-262,21)+1.5,0,.21)
rotulo(m,'Mirador de la boca',34,-82,H(34,-82)+1.4,PI,.22)
rotulo(m,'Tirolesa',-60,-40,H(-60,-40)+1.4,PI,.25)
OB.append(m.objeto())
# aparcabicis
VEH=[]
m=Malla('aparcabicis')
for k in range(9):
    x=-30+k*1.15; z=H(x,147)
    VEH.append(['bici',x,147.0,round(z,2),round(PI/2+PI/2+R.uniform(-.08,.08),3) if False else round(R.uniform(-.08,.08),3)])
    m.tubo([(x+.3,147.45,z-.1),(x+.3,147.45,z+.55),(x+.3,147.95,z+.55),(x+.3,147.95,z-.1)],.028,'acero',7,False)
OB.append(m.objeto())
# hamaca (pieza repetida)
def pieza_hamaca():
    m=Malla('hamaca'); n=14
    def P(u,v):
        x=-1.15+2.3*u; w=.55*(.18+.82*math.sin(PI*min(.96,max(.04,u)))**.6)
        return V(x,(v-.5)*2*w,1.18-.62*math.sin(PI*u)**.8+.18*(abs(v-.5)*2)**2*math.sin(PI*u))
    for i in range(n):
        for j in range(8):
            u0,u1,v0,v1=i/n,(i+1)/n,j/8,(j+1)/8
            q=[P(u0,v0),P(u1,v0),P(u1,v1),P(u0,v1)]; mat_='toldo_blanco' if j not in(1,6) else 'toldo_azul'
            m.cara(q,mat_,suave=True); m.cara([p-V(0,0,.012) for p in q][::-1],mat_,suave=True)
    for s,u in((-1,0),(1,1)):
        post=V(s*1.75,0,1.55)
        for v in(0,.25,.5,.75,1): m.tubo([P(u,v),post],.009,'cuerda',4,False)
        m.tubo([(s*1.86,0,-.25),(s*1.74,0,1.66)],[.11,.08],'madera_puesto',9)
    return m.objeto()
OB.append(pieza_hamaca())
# playas: tumbonas, sombrillas y hamacas mirando al agua
def grad(x,y):
    g=V(D(x+1.5,y)-D(x-1.5,y),D(x,y+1.5)-D(x,y-1.5),0); return g.normalized() if g.length>1e-3 else V(0,1,0)
OCU=[]
def libre(x,y,r): return all((x-a)**2+(y-b)**2>(r+c)**2 for a,b,c in OCU)
EDIF=[(RX,RY,14.5),(8,101,9),(22,101,9),(52,96,5.8),(-9,104,5.8),(-30,108,5.8),(40,103,3.6),(35.4,99.5,3.6),(-16,141,6),(-25,147,7),(TX,TY,9),(84,-12,5),(76,-12,5),(58,30,5),(66,30,4),(TA[0],TA[1],3.5),(TB[0],TB[1],3.5),(-66,-26,3),(-66,-31,3),(-48,127,3),(-262,21,2),(96,-37,1.5),(-11.5,118.5,2)]
OCU+=EDIF
for x,y in((40,-64),(52,45),(0,75),(-92,44),(-261,6),(68,6),(36,-55),(-105,62)):
    for dx,dy in((0,0),):
        OCU.append((x,y,4.5))
for px,py,pr in PL['playas']:
    n_=0; hs=0
    cand=[(px+i*2.5+R.uniform(-.3,.3),py+j*1.2) for i in range(-6,7) for j in range(-12,13)]
    R.shuffle(cand)
    for x,y in cand:
        d=D(x,y)
        if not(2.6<d<4.8) or Bp(x,y)<.6 or math.hypot(x-px,y-py)>pr or not libre(x,y,1.15) or dcam(x,y)<1.2: continue
        g_=grad(x,y); g=giro_a(-g_.x,-g_.y); z=H(x,y)-.02
        pon('tumbona_toalla' if R.random()<.35 else 'tumbona',x,y,z,g); OCU.append((x,y,1.15)); n_+=1
        if n_%2==0:
            t=V(-g_.y,g_.x,0); s=V(x,y,0)+t*.9+g_*.7; pon('sombrilla',s.x,s.y,H(s.x,s.y)-.03,g); pon('mesita',s.x-g_.x*.6,s.y-g_.y*.6,H(s.x,s.y)-.02,g)
        if n_>=12: break
    for x,y in cand:
        if hs>=3: break
        d=D(x,y)
        if not(4.5<d<9) or math.hypot(x-px,y-py)>pr+5 or not libre(x,y,2.2) or dcam(x,y)<2.2: continue
        g_=grad(x,y); t=V(-g_.y,g_.x,0); g=math.atan2(t.y,t.x)
        if D(x+t.x*2,y+t.y*2)<3.5 or D(x-t.x*2,y-t.y*2)<3.5 or dcam(x+t.x*2.4,y+t.y*2.4)<.6 or dcam(x-t.x*2.4,y-t.y*2.4)<.6: continue
        z=H(x,y); pon('hamaca',x,y,z,g); OCU.append((x,y,2.3)); hs+=1; ASI.append([x,y,round(z+.0,2),round(g,3),'tumbado'])
        for s in(-1,1):
            q=V(x,y,0)+t*s*2.45; pon(R.choice(['coco_a','coco_b','coco_c']),q.x,q.y,H(q.x,q.y)-.05,R.uniform(0,6.28),R.uniform(.75,1.0)); OCU.append((q.x,q.y,.8))
# palmeras sueltas en las calas
for px,py,pr in PL['playas']:
    k=t=0
    while k<7 and t<300:
        t+=1; x,y=px+R.uniform(-pr-6,pr+6),py+R.uniform(-pr-6,pr+6)
        if not(3.5<D(x,y)<11) or not libre(x,y,2) or dcam(x,y)<1.5: continue
        pon(R.choice(['coco_a','coco_b','coco_c','coco_c']),x,y,H(x,y)-.08,R.uniform(0,6.28),R.uniform(.8,1.15)); OCU.append((x,y,1.5)); k+=1
print('servicios hechos')

# ================================================================ boca: boyas y rocas
BOY=[(47,-99),(62,-93),(77,-86),(92,-79),(106,-69),(117,-62)]
m=Malla('boyas')
pts=[]
for (ax,ay),(bx,by) in zip(BOY,BOY[1:]):
    a=V(ax,ay,0); b=V(bx,by,0); n=int((b-a).length/1.7)
    pts+=[a.lerp(b,i/n) for i in range(n)]
    col.cara([V(ax,ay,-8),V(bx,by,-8),V(bx,by,1.4),V(ax,ay,1.4)],'blanco')
m.tubo([p+V(0,0,.03) for p in pts],.035,'cuerda',5,False)
def esfera(m,c,r,mat_,n=12,k=8,zs=1.0):
    VV=[V(c[0]+r*math.sin(PI*j/k)*math.cos(2*PI*i/n),c[1]+r*math.sin(PI*j/k)*math.sin(2*PI*i/n),c[2]-r*zs*math.cos(PI*j/k)) for j in range(k+1) for i in range(n)]
    F=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(k) for i in range(n)]
    m.malla(VV,F,mat_,None,True)
for i,p in enumerate(pts):
    if i%9==0: esfera(m,(p.x,p.y,.12),.55,'pint_rojo',14,9,.85); esfera(m,(p.x,p.y,.62),.14,'pint_crema',8,6)
    else: esfera(m,(p.x,p.y,.05),.19,'cen_flota' if i%2 else 'pint_crema',8,5,.8)
OB.append(m.objeto())
def pieza_roca(n,sem,sub,rx,ry,rz,l1=False):
    R2=random.Random(sem); bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=sub-(2 if l1 else 0),radius=1); bm.verts.index_update()
    VV=[]
    for v in bm.verts:
        p=v.co.normalized(); k=1+.42*noise.noise(p*1.4+Vector((sem,0,0)))+.2*noise.noise(p*3.3+Vector((0,sem,0)))+.08*noise.noise(p*8)
        VV.append(V(p.x*rx*k,p.y*ry*k,p.z*rz*k*(1 if p.z>0 else .6)))
    F=[[v.index for v in f.verts] for f in bm.faces]; bm.free(); m=Malla(n+('_l1' if l1 else ''))
    cs=[]
    for p in VV:
        k=.9+.2*noise.noise(p*2.1)+.1*noise.noise(p*6); base=(.7,.68,.6) if p.z>rz*.15 else (.36,.34,.24) if p.z>-rz*.2 else (.2,.26,.16)
        cs.append(tuple(min(1,c*k) for c in base))
    m.malla(VV,F,'azulejo_xh_roca',None,True,cs); return m.objeto()
for n,sem,dim in(('verde_roca_a',3,(1.0,.8,.7)),('verde_roca_b',8,(.8,1.0,.45))):
    OB.append(pieza_roca(n,sem,4,*dim)); OB.append(pieza_roca(n,sem,4,*dim,True))
RN=['verde_roca_a','verde_roca_b']
# rocas de la boca, a los dos lados
for cx,cy,n_,r in((47,-101,16,6),(43,-92,10,4),(118,-60,18,7),(108,-63,8,4),(128,-64,8,5)):
    for k in range(n_):
        x=cx+R.uniform(-r,r)*.8; y=cy+R.uniform(-r,r)*.8; e=R.uniform(.8,2.3); z=R.uniform(-.5,.35)
        pon(R.choice(RN),x,y,z,R.uniform(0,6.28),e)
        if e>1.2: col.tubo([(x,y,-3),(x,y,z+.4*e)],.7*e,'blanco',8)
# rocas sueltas en la orilla y en el fondo
for tr in PL['orillas']:
    for k in range(3,len(tr),5):
        x,y,nx,ny=tr[k]; o=R.uniform(.3,1.9); xx,yy=x+nx*o,y+ny*o
        if R.random()<.7 and libre(xx,yy,.9) and dcam(xx,yy)>1.0 and min((PUENTE[0].xy-Vector((xx,yy))).length,(PUENTE[1].xy-Vector((xx,yy))).length)>5:
            pon(R.choice(RN),xx,yy,R.uniform(.55,.85),R.uniform(0,6.28),R.uniform(.25,.75))
i=0
for tr in PL['orillas']:
    for k in range(0,len(tr),7):
        x,y,nx,ny=tr[k]; o=R.uniform(-1.3,.2)
        if R.random()<.55 and not(PUENTE[0].xy-Vector((x,y))).length<5 and not(PUENTE[1].xy-Vector((x,y))).length<5 and libre(x,y,1) :
            pon(R.choice(RN),x+nx*o,y+ny*o,-.35+R.uniform(-.5,.25),R.uniform(0,6.28),R.uniform(.35,.9))
def al_azar(n,cond,x0=-275,x1=150,y0=-130,y1=120,intentos=60):
    k=t=0
    while k<n and t<n*intentos:
        t+=1; x,y=R.uniform(x0,x1),R.uniform(y0,y1)
        if cond(x,y): k+=1; yield x,y
for x,y in al_azar(420,lambda x,y:D(x,y)<-3 and x<125 and y>-112):
    e=R.uniform(.35,1.5) if R.random()<.85 else R.uniform(1.6,2.6); pon(R.choice(RN),x,y,H(x,y)+.05*e,R.uniform(0,6.28),e)
# pasto marino y corales (piezas)
def pieza_pasto(l1=False):
    R2=random.Random(21); m=Malla('gram_mar'+('_l1' if l1 else '')); VV=[];F=[];C=[]
    for i in range(20 if l1 else 90):
        a=R2.uniform(0,6.28); r=R2.random()**.5*1.25; p=V(math.cos(a)*r,math.sin(a)*r,0); d=V(math.cos(a*1.7),math.sin(a*1.7),0); s=V(-d.y,d.x,0)*(.035 if l1 else .018); h=R2.uniform(.25,.75); j=len(VV); c=(R2.uniform(.04,.1),R2.uniform(.12,.2),R2.uniform(.02,.05))
        m1=p+d*h*.12+V(0,0,h*.6); tp=p+d*h*.42+V(0,0,h)
        VV+=[p-s,p+s,m1+s,m1-s,tp]; C+=[tuple(x*.5 for x in c)]*2+[c]*2+[(c[0]*2,c[1]*1.5,c[2])]; F+=[(j,j+1,j+2,j+3),(j+3,j+2,j+4)]
    m.malla(VV,F,'hoja',None,True,C); return m.objeto()
OB+=[pieza_pasto(),pieza_pasto(True)]
def pieza_coral(n,sem,l1=False):
    R2=random.Random(sem); m=Malla(n+('_l1' if l1 else '')); base=(.45,.19,.07) if sem%2 else (.36,.3,.1)
    def rama(p,d,l,r,niv):
        q=p+d*l; m.tubo([p,p.lerp(q,.5)+V(R2.uniform(-.03,.03),R2.uniform(-.03,.03),0),q],[r,r*.85,r*.6],'color_mate',4 if l1 else 6,True,col=tuple(min(1,c*R2.uniform(.8,1.3)) for c in base))
        if niv<(0 if l1 else 2):
            for k in range(3):
                nd=(d+V(R2.uniform(-.9,.9),R2.uniform(-.9,.9),R2.uniform(0,.7))).normalized(); rama(q,nd,l*.75,r*.6,niv+1)
    for k in range(5): rama(V(R2.uniform(-.15,.15),R2.uniform(-.15,.15),-.05),V(R2.uniform(-.8,.8),R2.uniform(-.8,.8),1).normalized(),.22,.055,0)
    return m.objeto()
for n,sem in(('verde_coral_a',5),('verde_coral_b',6)): OB+=[pieza_coral(n,sem),pieza_coral(n,sem,True)]
manchas=list(al_azar(150,lambda x,y:-30<D(x,y)<-2 and x<120 and y>-105))
for cx,cy in manchas:
    for k in range(R.randint(7,14)):
        x,y=cx+R.gauss(0,2.2),cy+R.gauss(0,2.2)
        if D(x,y)<-1.5: pon('gram_mar',x,y,H(x,y)-.04,R.uniform(0,6.28),R.uniform(.7,1.35))
for x,y in al_azar(150,lambda x,y:-28<D(x,y)<-2.5 and x<115 and y>-105):
    for k in range(R.randint(1,3)):
        xx,yy=x+R.gauss(0,.9),y+R.gauss(0,.9); pon(R.choice(['verde_coral_a','verde_coral_b']),xx,yy,H(xx,yy),R.uniform(0,6.28),R.uniform(1.0,2.4))

# ================================================================ manglar y selva
from plantas import tarjeta
from plantas import R as R_
def ramillete(m,p,q,R2,L,c,cas,l1):
    if l1: L*=1.7
    d=(q+V(R2.gauss(0,.55),R2.gauss(0,.55),R2.gauss(0,.45))).normalized(); s_=d.cross(V(R2.gauss(0,1),R2.gauss(0,1),R2.gauss(0,1))).normalized()
    tarjeta(m,p-d*L*.4,d,s_,L,L*.92,c,cas,l1)
def redondea(o,centro):
    me=o.data; c=V(*centro); N=[]; hoj=[i for i,mt in enumerate(me.materials) if mt.name.startswith('hoja')]
    for pl in me.polygons:
        for li in pl.loop_indices:
            N.append(tuple(((me.vertices[me.loops[li].vertex_index].co-c).normalized()*.8+pl.normal*.3+V(0,0,.2)).normalized()) if pl.material_index in hoj else (0,0,0))
    me.normals_split_custom_set(N); return o
def pieza_mangle(l1=False):
    R2=random.Random(17); m=Malla('arbol_mangle'+('_l1' if l1 else '')); lad=4 if l1 else 7
    for k in range(6 if l1 else 13):
        a=k*2.4+R2.uniform(-.3,.3); r=R2.uniform(.7,1.9); h=R2.uniform(.55,1.7)
        p0=V(math.cos(a)*.1,math.sin(a)*.1,h); p1=V(math.cos(a)*r*.6,math.sin(a)*r*.6,h*.92); p2=V(math.cos(a)*r*.93,math.sin(a)*r*.93,h*.35); p3=V(math.cos(a)*r,math.sin(a)*r,-1.3)
        m.tubo([p0,p1,p2,p3],[.075,.06,.05,.035],'cen_raiz',lad,False)
    tr=[V(0,0,.5),V(.1,-.05,1.6),V(-.05,.12,2.6)]
    m.tubo(tr,[.17,.13,.1],'corteza',lad+1,False); bul=[]
    for i in range(6):
        a=i*1.9+R2.random(); e=V(math.cos(a)*R2.uniform(.9,2.1),math.sin(a)*R2.uniform(.9,2.1),R2.uniform(2.5,3.9)); m.tubo([tr[1].lerp(tr[2],R2.random()),e],[.08,.03],'corteza',4 if l1 else 5,False); bul.append((e,R2.uniform(.7,1.15)))
    bul.append((V(0,0,3.9),1.2))
    R_.seed(18); nh=135 if l1 else 400
    for i in range(nh):
        b,r=R2.choice(bul); a=R2.uniform(0,6.283); z=R2.uniform(-.7,1); h=math.sqrt(1-z*z); q=V(math.cos(a)*h,math.sin(a)*h,z); p=b+V(q.x*r,q.y*r,q.z*r*.65)*R2.uniform(.7,1.05)
        f=min(1,max(0,(p.z-2)/2.4)); t=R2.random()**1.4*f; c=(.025+t*.09,.075+t*.11,.014+t*.02); c=tuple(x*(.55+.45*f)*1.55 for x in c)
        ramillete(m,p,q,R2,R2.uniform(.6,1.05),c,(0,1,4,5),l1)
    for b,r in bul: esfera_c(m,b,r*.55,(.008,.022,.005))
    return redondea(m.objeto(),(0,0,2.6))
def esfera_c(m,c,r,color):
    bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=1,radius=1); W=[c+V(v.co.x*r,v.co.y*r,v.co.z*r*.65) for v in bm.verts]; bm.verts.index_update(); m.malla(W,[[v.index for v in f.verts] for f in bm.faces],'hoja',None,True,[color]*len(W)); bm.free()
OB+=[pieza_mangle(),pieza_mangle(True)]
CILINDROS['arbol_mangle']=.2
def copa(n,sem,bul,nh,hl,c1,c2,alto,l1,troncos=0,nucleo=True,cas=(2,3)):
    """copa de ramilletes; hl=(min,max) del largo"""
    R2=random.Random(sem); R_.seed(sem); m=Malla(n+('_l1' if l1 else ''))
    for i in range(nh):
        b,r=R2.choice(bul); a=R2.uniform(0,6.283); z=R2.uniform(-.65,1); h=math.sqrt(1-z*z); q=V(math.cos(a)*h,math.sin(a)*h,z); p=b+q*r*(R2.uniform(.45,.85) if l1 else R2.uniform(.72,1.05)); p.z=max(.05,p.z)
        f=min(1,max(0,p.z/alto)); t=R2.random()**1.3*f; c=tuple(c1[k]+(c2[k]-c1[k])*t for k in range(3)); k_=(.45+.55*f)*(.8+.2*z)*R2.uniform(.8,1.2)*1.55; c=tuple(x*k_ for x in c)
        ramillete(m,p,q,R2,R2.uniform(*hl),c,cas,l1)
    for b,r in (bul[:6] if l1 else bul[::2]) if nucleo else []: esfera_c(m,b,r*.36,(.012,.03,.008))
    for k in range(troncos):
        b,r=bul[k]; m.tubo([V(b.x*.7,b.y*.7,-.3),V(b.x*.9,b.y*.9,b.z*.6),b],[.14,.09,.05],'corteza',4,False)
    o=m.objeto(); return redondea(o,(0,0,alto*.3))
def pieza_selva(n,sem,l1):
    R2=random.Random(sem); bul=[(V(R2.uniform(-5.2,5.2),R2.uniform(-5.2,5.2),R2.uniform(1.0,4.2)),R2.uniform(1.3,2.3)) for _ in range(9 if l1 else 17)]
    bul+=[(V(R2.uniform(-3,3),R2.uniform(-3,3),R2.uniform(3.2,4.2) if l1 else R2.uniform(3.9,5.0)),R2.uniform(1.3,1.9)) for _ in range(1 if l1 else 4)]
    return copa(n,sem,bul,120 if l1 else 560,(.75,1.15),(.022,.058,.012),(.11,.17,.036),6.5,l1,0 if l1 else 7)
def pieza_mata(n,sem,l1):
    R2=random.Random(sem); bul=[(V(R2.uniform(-.55,.55),R2.uniform(-.55,.55),R2.uniform(.2,.75)),R2.uniform(.35,.6)) for _ in range(4 if l1 else 7)]
    return copa(n,sem,bul,26 if l1 else 75,(.3,.5),(.035,.09,.018),(.15,.24,.05),1.2,l1,0,False,(7,7,0,1))
for n,sem in(('selva_x',61),('selva_y',67)): OB+=[pieza_selva(n,sem,False),pieza_selva(n,sem,True)]
OB+=[pieza_mata('verde_mata',71,False),pieza_mata('verde_mata',71,True)]
def lejos_de_obra(x,y,m_=0):
    if not libre(x,y,m_): return False
    for a,b,r in((PUENTE[0].x,PUENTE[0].y,5),(PUENTE[1].x,PUENTE[1].y,5),(p1[0],p1[1],4),(p2[0],p2[1],4),(q1[0],q1[1],4),(q2[0],q2[1],4)):
        if (x-a)**2+(y-b)**2<(r+m_)**2: return False
    return True
MANG=[]
for tr in PL['orillas']:
    for k in range(0,len(tr),4):
        x,y,nx,ny=tr[k]
        if not(x<-92 and y<95): continue
        if R.random()<.12: continue
        o=R.uniform(-.1,1.0) if x<-125 else R.uniform(.6,1.8); xx,yy=x+nx*o,y+ny*o
        if not lejos_de_obra(xx,yy,1.0) or dcam(xx,yy)<1.3 or any((xx-a)**2+(yy-b)**2<9 for a,b in MANG): continue
        MANG.append((xx,yy)); pon('arbol_mangle',xx,yy,R.uniform(-.1,.25),R.uniform(0,6.28),R.uniform(.8,1.3))
print('mangles',len(MANG))
# arboles grandes, selva densa y sotobosque
ARB=[]
def hueco_libre(x,y,r):
    return all((x-a)**2+(y-b)**2>r*r for a,b in ARB)
def jitter(x0,y0,x1,y1,p):
    y=y0
    while y<y1:
        x=x0
        while x<x1:
            yield x+R.uniform(-p,p)*.42,y+R.uniform(-p,p)*.42
            x+=p
        y+=p
for x,y in jitter(-282,-138,170,170,9.4):
    d=D(x,y)
    if d<3.4 or dcam(x,y)<3.6 or not lejos_de_obra(x,y,2.0) or Bp(x,y)>.3 and d<11: continue
    n=R.choice(['arbol_b','coco_a','coco_b','real_a','selva','selva','selva','selva'])
    if n=='selva':
        if d>13 and dcam(x,y)>13 and lejos_de_obra(x,y,7): pon(R.choice(['selva_x','selva_y']),x,y,H(x,y)-.25,R.uniform(0,6.28),R.uniform(.75,1.05)); continue
        if R.random()<.7: pon('verde_mata',x,y,H(x,y)-.12,R.uniform(0,6.28),R.uniform(.5,.7) if dcam(x,y)<9 else R.uniform(1.0,1.5)); continue
        n='arbol_b'
    pon(n,x,y,H(x,y)-.1,R.uniform(0,6.28),R.uniform(.75,1.25)); ARB.append((x,y))
for x,y in((-58,128),(-120,110),(-60,-70),(20,-110),(100,60),(-200,60),(-140,0),(60,130)):
    if D(x,y)>5 and dcam(x,y)>5 and lejos_de_obra(x,y,6): pon('ceiba',x,y,H(x,y)-.2,R.uniform(0,6.28),R.uniform(.85,1.1))
for x,y in jitter(-282,-138,170,170,12.0):
    d=D(x,y)
    if d<13 or dcam(x,y)<14 or not lejos_de_obra(x,y,7): continue
    pon(R.choice(['selva_x','selva_y']),x,y,H(x,y)-.3,R.uniform(0,6.28),R.uniform(.85,1.3))
# junto a los caminos y la orilla
def soto(n,cuantos,cond,e=(.7,1.25),dz=-.06):
    for x,y in al_azar(cuantos,cond,-275,160,-135,165,90): pon(n,x,y,H(x,y)+dz,R.uniform(0,6.28),R.uniform(*e))
for tr in PL['orillas']:
    for k in range(1,len(tr),3):
        x,y,nx,ny=tr[k]; o=R.uniform(1.6,3.4); xx,yy=x+nx*o,y+ny*o
        if R.random()<.5 and dcam(xx,yy)>.5 and libre(xx,yy,.8) and lejos_de_obra(xx,yy,.6) and Bp(xx,yy)<.3: pon(R.choice(['graminea','graminea','verde_mata','lirio']),xx,yy,max(.7,H(xx,yy))-.08,R.uniform(0,6.28),R.uniform(.5,1.0))
orla=lambda a,b: (lambda x,y: a<dcam(x,y)<b and D(x,y)>2.0 and lejos_de_obra(x,y,.6) and Bp(x,y)<.4)
soto('verde_mata',220,orla(.6,4.5)); soto('lirio',300,orla(.15,1.6),(.6,1.1)); soto('graminea',200,orla(.2,2.2),(.6,1.0)); soto('verde_mata',90,orla(1.8,6),(.6,1.0)); soto('croton',40,orla(.6,2.5),(.7,1.0))
soto('cesped',280,orla(.2,9),(1.2,2.6),-.02); soto('lirio',300,orla(1.5,8),(.8,1.4))
borde_agua=lambda x,y: 2.0<D(x,y)<4.5 and dcam(x,y)>1.0 and lejos_de_obra(x,y,.8) and Bp(x,y)<.35
soto('verde_mata',150,borde_agua,(.6,1.3),-.15); soto('verde_mata',50,borde_agua,(.5,.95),-.2); soto('graminea',160,borde_agua,(.6,1.1),-.1)
for x,y in jitter(-282,-138,170,170,8.0):
    if D(x,y)>4 and 3<dcam(x,y)<22 and lejos_de_obra(x,y,1.2) and hueco_libre(x,y,2.5) and Bp(x,y)<.3: pon(R.choice(['verde_mata']),x,y,H(x,y)-.15,R.uniform(0,6.28),R.uniform(.9,1.6))
# selva lejana
def anillo_selva(x0,y0,x1,y1,p,e,hueco):
    for x,y in jitter(x0,y0,x1,y1,p):
        if hueco[0]<x<hueco[2] and hueco[1]<y<hueco[3]: continue
        if D(x,y)<9: continue
        pon(R.choice(['selva_x','selva_y']),x,y,perfil(D(x,y),0,x,y)-.5,R.uniform(0,6.28),R.uniform(*e))
anillo_selva(-368,-224,256,256,13.5,(1.2,1.75),(-282,-138,170,170))
anillo_selva(-640,-512,528,544,27.0,(2.6,3.6),(-368,-224,256,256))
print('selva hecha')

# junto a los caminos, arbustos pequenos (las hojas grandes cantaban)
for q in I.get('verde_mata',[]):
    if dcam(q[0],q[1])<8: q[4]=round(R.uniform(.5,.7),3)
# ================================================================ animales, gente, datos
ANI=dict(iguana=[],coati=[],tortuga=[],mariposa=[],pelicano=6,gaviota=9,peces=[])
for x,y in((-6,118),(60,100),(75,40),(100,-30),(-36,-55),(-92,10),(12,-90),(-150,85),(-200,20),(-40,127)):
    ANI['iguana'].append([x+1.2,y+.6,round(H(x+1.2,y+.6),2),round(R.uniform(0,6.28),2)])
for x,y in((-14,130),(24,112),(72,62),(-20,-84),(-100,105),(-170,85),(68,96)):
    ANI['coati'].append([x,y,round(H(x,y),2),round(R.uniform(0,6.28),2)])
for x,y in((20,40),(-35,70),(40,0),(10,-40),(-5,60),(60,-60),(-60,80),(30,55)):
    ANI['tortuga'].append([x,y,-1.7,0])
for x,y in((-16,132),(5,115),(66,96),(72,50),(-36,-30),(-92,0),(-150,35),(-200,10),(-112,100),(34,109),(100,0),(-50,130),(30,-86),(-240,10)):
    ANI['mariposa'].append([x,y,round(H(x,y)+.3,2)])
def banco(t,n,cx,cy,rx,ry,z0,z1): ANI['peces'].append(dict(t=t,n=n,caja=[cx-rx,cy-ry,z0,cx+rx,cy+ry,z1]))
banco('pez_a',50,42,30,9,11,-3.4,-.5); banco('pez_b',45,14,64,10,7,-2.6,-.4); banco('pez_c',60,18,-30,15,13,-3.6,-.7); banco('pez_loro',24,56,-45,11,9,-3.2,-.8)
banco('pez_b',26,-70,78,10,9,-2.8,-.5); banco('pez_a',20,-177,18,3,10,-1.8,-.4); banco('pez_loro',12,40,-70,9,4,-3,-.6); banco('pez_c',36,-40,45,10,10,-3.2,-.6)
banco('raya',4,20,5,22,18,-3.9,-3.0); banco('raya',3,-40,85,14,9,-3.6,-2.8)
def ruta(pts,paso=3.0):
    out=[]
    for a,b in zip(pts,pts[1:]):
        a=V(*a,0); b=V(*b,0); n=max(1,int((b-a).length/paso))
        for i in range(n):
            q=a.lerp(b,i/n); out.append([round(q.x,2),round(q.y,2),round(H(q.x,q.y)+.06,2)])
    q=pts[-1]; out.append([q[0],q[1],round(H(*q)+.06,2)]); return out
RUTAS=[ruta(CAMINOS[0][0]),ruta(CAMINOS[1][0]),ruta(CAMINOS[2][0]),ruta(CAMINOS[3][0]),ruta(CAMINOS[4][0])]
A_,B_=PUENTE; U_=(B_-A_).normalized(); ra_=A_+U_*4.8; rb_=B_-U_*4.8
RUTAS.append([[round(p.x,2),round(p.y,2),.36] for p in[ra_.lerp(rb_,i/10) for i in range(11)]])
for x,y,g,e in((-15,134,0,'saludar'),(-13,120,1.2,'quieto'),(10,85,.3,'quieto'),(56,31,-PI/2,'quieto'),(2,79,0,'saludar'),(-5,-73,PI,'quieto'),(-100,84,.6,'quieto'),(74,16,-1.2,'quieto'),(92,-40,-.4,'quieto'),(50,92,.2,'quieto')):
    GEN.append([x,y,round(5.0 if (x,y)==(56,31) else H(x,y),2),g,e])
GEN=[[round(a,2),round(b,2),round(c,2),round(g,3),e] for a,b,c,g,e in GEN]
ASI=[[round(a,2),round(b,2),round(c,2),round(g,3),e] for a,b,c,g,e in ASI]
SITIOS=[[-16,141,H(-16,141),'Entrada',8],[15,100,zr,'Restaurante La Palapa Grande',12],[-9,101,H(-9,101),'Alquiler de aletas',6],[-30,108,H(-30,108),'Taquillas',6],[52,95,H(52,95),'Bar El Manglar',6],
  [56,30,5.0,'Plataforma de salto',5],[95.9,-20.6,H(95.9,-20.6),'Torre mirador y tobogán',10],[(A_.x+B_.x)/2,(A_.y+B_.y)/2,.34,'Puente flotante',14],[-264,12,H(-264,12),'Nacimiento del río',10],
  [-66,-16,TA[2],'Tirolesa',6],[MIRA['mirador_boca'][0],MIRA['mirador_boca'][1],2.34,'Mirador de la boca',5],[-3,-76,H(-3,-76),'Cala del sur',10],[-102,82,H(-102,82),'Cala del manglar',10]]
SITIOS=[[round(a,1),round(b,1),round(float(c),2),n,r] for a,b,c,n,r in SITIOS]
choques_inst(col,{k:[q for q in v if -290<q[0]<178 and -146<q[1]<178 and (not k.startswith('selva'))] for k,v in I.items()},dict(mesa_puesta=(.45,.45,.75),silla_mimbre=(.24,.22,.8),taburete_bar=(.18,.18,.72),bufe_isla=(1.5,.5,1.3),barra_bar_botellas=(1.2,.2,1.0),toallero=(.5,.2,1.0),mesita=(.23,.23,.45)))
ds=dict(nombre='Caleta Serena',inicio=[-16,135,round(H(-16,135)+.05,2),3.14],
  amb=dict(hora=10,norte=0,niebla=.00042,luz=dict(caja=[-282,-138,-5,166,166,24],paso=[5,5,2.4]),sol=[40,128]),
  inst=I,agua=[dict(id='caleta',t='caleta',h=0,f=-4.7,p=PL['agua'])],
  interiores=[dict(n='restaurante',caja=[2.6,95.6,round(zr,2),27.4,107.4,round(zr+3.2,2)],paso=1.4)],
  luces=[[x,y,round(zr+2.6,2),1,.86,.68,150,.15] for x in(5,11,17,24) for y in(98.5,104)]+[[52,97,round(zb+2.4,2),1,.8,.55,50,.12]],
  asientos=ASI,gente=dict(puestos=GEN,rutas=RUTAS),veh=VEH,sitios=SITIOS,mapa=dict(caja=[-285,-140,170,170]),animales=ANI,
  saltos=[[51.2,30,5.0,round(-PI/2,3)]],rieles=RIELES,suelo_agua=True)
json.dump(ds,open(RAIZ+'/web/datos/xelha.json','w',encoding='utf8'),ensure_ascii=False,separators=(',',':'))
json.dump(dict(caminos=[c[0] for c in CAMINOS],cosas=[[s[0],s[1],s[3]] for s in SITIOS]),open(RAIZ+'/_obra/xelha_dibujo.json','w'))
exporta(OB,RAIZ+'/web/glb/xelha.glb')
exporta([col.objeto()],RAIZ+'/web/glb/xelha_col.glb',export_normals=False,export_texcoords=False,export_materials='NONE')
tri={o.name:sum(len(p.vertices)-2 for p in o.data.polygons) for o in OB}
print('copias',sum(len(v) for v in I.values()),{k:len(v) for k,v in I.items()})
print('piezas tri',{k:v for k,v in tri.items() if k in I or k.endswith('_l1')})
g={}
for k,v in tri.items(): g[k.split('_')[0]]=g.get(k.split('_')[0],0)+v
print('grupos',g,'objetos',len(OB))
