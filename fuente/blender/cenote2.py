"""Cenote abierto, version 2 (mas parecido a uno real). blender -b --factory-startup -P blender/cenote2.py
Sale a web/glb/nuevo_cenote/ (cenote.glb, cenote_col.glb y cenote.json); no escribe nada de lo que esta en uso.
Boca en el origen; suelo de la selva a z=18, agua a z=0, fondo a unos -10. x = este, y = norte. Todo en polares (th) alrededor de la boca."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from comun import *
from mathutils import noise
R=random.Random(11); rad=math.radians; G=18.0
def nz(x,y,z,s=1.0,o=0.0): return noise.noise(Vector((x/s+o,y/s+o*1.7,z/s-o*.9)))
def ss(a,b,x):
    t=max(0,min(1,(x-a)/(b-a))); return t*t*(3-2*t)
def pol(r,th,z): return Vector((r*math.cos(th),r*math.sin(th),z))
def interp(T,z):
    if z>=T[0][0]: return T[0][1]
    for (a,ra),(b,rb) in zip(T,T[1:]):
        if z>=b: return rb+(ra-rb)*(z-b)/(a-b)
    return T[-1][1]
# ---------------------------------------------------------------- la roca
PERF=[(18,13.6),(17.45,13.05),(16.7,13.7),(15,14.4),(13,15.6),(11,17.2),(9,19.2),(6,21.5),(3,23.0),(0,23.8),(-3,23.0),(-6,20.0),(-8.4,15.5),(-9.8,9.5),(-10.5,4),(-10.7,0.05)]
def fang(th): return 1+.085*nz(math.cos(th)*2.1,math.sin(th)*2.1,0,1,3.3)+.045*nz(math.cos(th)*5,math.sin(th)*5,0,1,8.1)
def pared(th,r0,z0,nr,nzv):
    """Punto de la pared: perfil (r0,z0) con normal hacia dentro (nr,nzv) deformado con ruido a varias escalas."""
    fa=fang(th); fa=1+(fa-1)*ss(.5,6,r0); r=r0*fa; x,y=r*math.cos(th),r*math.sin(th)
    arriba=ss(17.9,16.6,z0)
    d=(2.1*nz(x,y,z0,6.8,1)+1.15*nz(x,y,z0,2.6,2)+.5*nz(x,y,z0,1.05,4)+.17*nz(x,y,z0,.45,6))
    # nervios verticales de disolucion
    d+=.55*abs(nz(math.cos(th)*14,math.sin(th)*14,z0*.09,1,23))-.18
    # estratos: repisas horizontales con el canto marcado
    zz=z0+.9*nz(x,y,z0,7,9); f=(zz/1.55)%1; d+=(.85*ss(0,.14,f)*(1-ss(.45,1,f))-.3)*(.55+.9*nz(x,y,z0,3,12))
    f2=(zz/.47)%1; d+=.07*(ss(0,.2,f2)-.5)
    d-=2.2*max(0,nz(x,y,z0,1.9,15)-.25)+.7*max(0,nz(x,y,z0,.7,19)-.28)   # huecos
    d*=arriba*ss(.3,3,r0)
    gg=math.degrees(th)%360
    zc=10 if gg>165 else 8 if gg>130 else 6   # altura del recorrido en ese angulo: por debajo no se excava
    libre_=(1-ss(58,70,gg)*ss(214,202,gg)*ss(zc+5,zc+3.2,z0))*ss(3,9,r0)
    d-=3.6*ss(.10,.46,nz(x,y,z0*1.25,4.6,201))*libre_*ss(.8,2.6,z0)*ss(16.2,14.6,z0)
    vol=max(ss(262,282,gg)*ss(346,326,gg),ss(14,30,gg)*ss(60,44,gg))*libre_
    d+=2.5*vol*ss(11.8,14.2,z0)*ss(17.75,16.5,z0)*(1+.35*nz(x,y,z0,1.7,203))   # visera
    d-=2.0*vol*ss(7.0,9.5,z0)*ss(13.6,11.4,z0)                                 # hueco bajo la visera
    r2=r-d*abs(nr); z=z0+d*nzv*.7+.45*nz(x,y,0,3,21)*ss(-7,-9.5,z0)
    # junto al tunel la pared no puede llegar hasta el
    g=math.degrees(th)%360
    if 9.3<z0<17.5:
        k=ss(176,184,g)*ss(260,252,g); lim=17.9
        if r2>lim: r2=r2+(lim-r2)*k
    return pol(r2,th,z)
def perfil(paso):
    P=[]
    for (za,ra),(zb,rb) in zip(PERF,PERF[1:]):
        L=math.hypot(rb-ra,zb-za); n=max(1,round(L/paso))
        for i in range(n): t=i/n; P.append((ra+(rb-ra)*t,za+(zb-za)*t))
    P.append((PERF[-1][1],PERF[-1][0])); N=[]
    for i in range(len(P)):
        a,b=P[max(0,i-2)],P[min(len(P)-1,i+2)]; dr,dz=b[0]-a[0],b[1]-a[1]; L=math.hypot(dr,dz) or 1
        nr,nn=dz/L,-dr/L   # hacia dentro de la cueva
        N.append((nr,nn))
    return P,N
def radio_pared(th,z):
    r0=interp(PERF,z); return math.hypot(*pared(th,r0,z,-1,0).xy)
K_=Vector((.88,.93,1.0))   # los materiales cen_roca_* son calidos; el color por vertice los lleva a gris crema
def mezcla(c,d,t): return c.lerp(Vector(d),max(0,min(1,t)))
def color(p,n):
    x,y,z=p; th=math.atan2(y,x); cx,cy=math.cos(th),math.sin(th)
    zz=z+.9*nz(x,y,z,7,9)+.15*nz(x,y,z,1.1,31)
    c=Vector((.93,.92,.87))*(1+.20*noise.noise(Vector((zz*1.35,.3,.7)))+.10*noise.noise(Vector((zz*3.3,2.1,.4))))
    b2=noise.noise(Vector((zz*.62,5.3,2.7)))
    if b2>.05: c=mezcla(c,(.94,.84,.64),(b2-.05)*3)                        # estrato beige
    big=nz(x,y,z,6.5,35)+.4*nz(x,y,z,2.2,36)
    if big>.10: c=mezcla(c,(.60,.61,.58),(big-.10)*3)                      # pano gris humedo
    elif big<-.10: c=mezcla(c,(1.20,1.18,1.12),(-.04-big)*3.5)             # caliza casi blanca
    o=nz(x,y,z,1.7,37)+.3*nz(x,y,z,.6,38)
    if o>.50: c=mezcla(c,(.98,.56,.24),(o-.50)*4)                          # naranja, solo manchas pequenas
    s3=nz(cx*13,cy*13,z*.14,1.0,66)
    if s3>.18: c=mezcla(c,(1.05,1.06,1.0),(s3-.18)*3.5)                    # colada blanquecina
    # verdin: abajo y a media altura
    v=nz(x,y,z,3.1,44)+.45*nz(x,y,z,.9,45)+.40*ss(11,3,z)-.22*ss(9,14,z)-.38
    if v>0 and z>.5: c=mezcla(c,(.44,.62,.24) if nz(x,y,z,1.3,46)<0 else (.60,.70,.32),v*1.9)
    # chorretones verticales oscuros, largos y con anchos distintos
    s1=nz(cx*24,cy*24,z*.085,1.0,40)+.40*nz(cx*66,cy*66,z*.22,1,41)
    if s1>.07: c*=1-.66*min(1,(s1-.07)*3.2)*(.55+.45*ss(1,9,z))
    s5=nz(cx*9,cy*9,z*.06,1.0,47)
    if s5>.22: c=mezcla(c,(.22,.23,.21),(s5-.22)*3)
    m=nz(x,y,z,2.2,71)+.5*nz(x,y,z,.6,73)+.55*ss(9,16.5,z)+.42*max(0,n.z)-.62   # musgo: arriba y en repisas
    if m>0 and z>1.0: c=mezcla(c,(.46,.70,.24),m*1.7)
    if -.25<z<.9+.3*nz(x,y,z,1.4,80): c=mezcla(c*.62,(.22,.30,.16),.35)     # linea de agua
    elif z<=-.25: c=c.lerp(Vector((.9,1.02,.98)),.8)*(1-.25*max(0,nz(x,y,z,1.5,84)))
    elif z<2.5: c*=.86
    return tuple(max(.07,min(1.0,v*k)) for v,k in zip(c,K_))
def mat_roca(p):
    a=nz(*p,4.2,90)+.25*nz(*p,1.1,91); b=nz(*p,6.0,95)+.2*nz(*p,.9,96)
    return 'cen_roca_b' if a>.22 and p[2]<6 else 'cen_roca_c' if b>-.04 else 'cen_roca_a'
def rejilla(nombre,V,nu,nv,cierra=True,quita=None,voltea=False,trozos=1,cols=None,matf=None,uvn=True):
    """V[j][i] puntos (j filas, i columnas). Normales comunes a todos los trozos."""
    N=[[Vector() for _ in range(nu)] for _ in range(nv)]; F=[]
    for j in range(nv-1):
        for i in range(nu if cierra else nu-1):
            q=[(j,i),(j,(i+1)%nu),(j+1,(i+1)%nu),(j+1,i)]
            if voltea: q=q[::-1]
            p=[V[a][b] for a,b in q]; n=(p[2]-p[0]).cross(p[3]-p[1]); cen=(p[0]+p[1]+p[2]+p[3])/4
            for a,b in q: N[a][b]+=n
            if quita and quita(cen): continue
            F.append((i,q,cen))
    for f in N:
        for n in f:
            if n.length>1e-9: n.normalize()
    C=[[color(V[j][i],N[j][i]) for i in range(nu)] for j in range(nv)] if cols is None else cols
    O=[]; ancho=math.ceil(nu/trozos)
    for t in range(trozos):
        idx={}; vs=[]; ns=[]; cs=[]; caras={}
        def v(a,b):
            if (a,b) not in idx: idx[(a,b)]=len(vs); vs.append(V[a][b]); ns.append(N[a][b]); cs.append(C[a][b])
            return idx[(a,b)]
        for i,q,cen in F:
            if i//ancho!=t: continue
            f=[v(a,b) for a,b in q]; caras.setdefault((matf or mat_roca)(cen),[]).append(f)
        if not vs: continue
        m=Malla(f'{nombre}_{t}')
        for mt,ff in caras.items():
            usa=sorted({k for f in ff for k in f}); re={k:a for a,k in enumerate(usa)}
            m.malla([vs[k] for k in usa],[[re[k] for k in f] for f in ff],mt,None,True,[cs[k] for k in usa])
        # normales continuas entre trozos y materiales
        o=m.objeto(); me=o.data
        LN={}
        for k in range(len(vs)): LN[tuple(round(a,3) for a in vs[k])]=ns[k]
        nl=[tuple(LN.get(tuple(round(a,3) for a in me.vertices[l.vertex_index].co),(0,0,1))) for l in me.loops]
        me.normals_split_custom_set(nl); O.append(o)
    return O
OB=[]; col=Malla('col')
def col_rejilla(V,nu,nv,cierra=True,quita=None,voltea=False):
    for j in range(nv-1):
        for i in range(nu if cierra else nu-1):
            q=[V[j][i],V[j][(i+1)%nu],V[j+1][(i+1)%nu],V[j+1][i]]
            if voltea: q=q[::-1]
            if quita and quita((q[0]+q[1]+q[2]+q[3])/4): continue
            col.cara(q,'blanco')
def nudo(pts,lados,r,m,cols=None,ruido=0,sem=0):
    """Tubo con radio variable y ruido; pts lista de Vector."""
    V=[];F=[];C=[]; ref=Vector((1,0,0)); n=len(pts)
    for i,p in enumerate(pts):
        t=(pts[min(i+1,n-1)]-pts[max(i-1,0)]).normalized(); u=ref-t*ref.dot(t)
        if u.length<.05: u=Vector((0,1,0))-t*t.y
        u.normalize(); w=t.cross(u); ref=u; rr=r[i] if isinstance(r,list) else r
        for k in range(lados):
            a=2*math.pi*k/lados; q=p+(u*math.cos(a)+w*math.sin(a))*rr
            if ruido: q=p+(q-p)*(1+ruido*noise.noise(q*2.3+Vector((sem,0,0)))+ruido*.5*noise.noise(q*7+Vector((0,sem,0))))
            V.append(q);
            if cols: C.append(cols[i])
    for i in range(n-1):
        for k in range(lados): F.append((i*lados+k,i*lados+(k+1)%lados,(i+1)*lados+(k+1)%lados,(i+1)*lados+k))
    F.append(tuple(range(lados))[::-1]); F.append(tuple((n-1)*lados+k for k in range(lados)))
    m.malla(V,F,m_ if False else mt_[0] if mt_[0] else 'blanco',None,True,C or None) if False else None
    return V,F,C
mt_=[None]
def tubo_r(m,pts,r,mt,lados=6,cols=None,ruido=0,sem=0):
    V,F,C=nudo(pts,lados,r,m,cols,ruido,sem); m.malla(V,F,mt,None,True,C or None)
def bulto(m,c,rx,ry,rz,sem,mt=None,sub=3,amp=.35,giro=0,colf=None):
    """Roca suelta: icosfera deformada."""
    bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=sub,radius=1); bm.verts.index_update(); W=[]; c=Vector(c); M=Matrix.Rotation(giro,3,'Z')
    for v in bm.verts:
        d=v.co.normalized(); k=1+amp*noise.noise(d*1.3+Vector((sem,0,0)))+amp*.55*noise.noise(d*3+Vector((0,sem,0)))+amp*.25*noise.noise(d*7+Vector((0,0,sem)))
        q=Vector((d.x*rx,d.y*ry,d.z*rz))*k
        # caras planas, como de roca partida
        q.z=min(q.z,rz*.72); q.x=max(q.x,-rx*.82)
        W.append(c+M@q)
    F=[[v.index for v in f.verts] for f in bm.faces]; N=[(M@v.co).normalized() for v in bm.verts]; bm.free()
    m.malla(W,F,mt or mat_roca(c),None,sub>2,[(colf or color)(w,n) for w,n in zip(W,N)])
# ---------------------------------------------------------------- campana principal
NU=400; TH=[2*math.pi*i/NU for i in range(NU)]
TU_TH=rad(352); TU_Z=-3.2; TU_D=Vector((math.cos(TU_TH),math.sin(TU_TH),0)); C2=Vector((math.cos(TU_TH)*34,math.sin(TU_TH)*34,0))
def en_sumergido(p):
    d=Vector((p.x,p.y,p.z-TU_Z)); a=d.dot(TU_D)
    return 17<a<29.5 and (d-TU_D*a).length<1.75
# --- el tunel seco: recorrido y suelo
TR=19.6; TH0=rad(248); TREAD=.46; SUBE=.205
def suelo_t(u):
    if u<.8: return G
    u-=.8
    if u<20*TREAD: return G-SUBE*(int(u/TREAD)+1)
    u-=20*TREAD
    if u<1.2: return G-SUBE*20
    u-=1.2
    if u<20*TREAD: return G-SUBE*(20+int(u/TREAD)+1)
    return G-SUBE*40
U_ARCO=.8+40*TREAD+1.2+.6; Z_BAL=G-SUBE*40
CAM=[]   # (punto en planta, u)
n=int(U_ARCO/.34)
for i in range(n+1): u=U_ARCO*i/n; CAM.append((pol(TR,TH0-u/TR,0),u))
thf=TH0-U_ARCO/TR
for r_,g_ in ((19.45,math.degrees(thf)-2.2),(19.0,183.8),(18.0,182.6),(17.1,182.2),(16.4,182)):
    p=pol(r_,rad(g_),0); a,u=CAM[-1]; L=(p-a).length; k=max(1,int(L/.4))
    for i in range(1,k+1): CAM.append((a.lerp(p,i/k),u+L*i/k))
U_BOCA=CAM[-1][1]
def en_paso(p):
    """Para abrir la pared donde sale el tunel."""
    if not (Z_BAL-.35<p.z<Z_BAL+2.75) or math.hypot(p.x,p.y)>21: return False
    g=math.degrees(math.atan2(p.y,p.x))%360
    if not 172<g<196: return False
    return min(math.hypot(p.x-a.x,p.y-a.y) for a,u in CAM[-16:])<1.25
quita_pared=lambda c: en_sumergido(c) or en_paso(c)
P,N=perfil(.30); V=[[pared(t,r,z,*N[j]) for t in TH] for j,(r,z) in enumerate(P)]
BORDE=V[0]
OB+=rejilla('roca',V,NU,len(P),True,quita_pared,False,trozos=8)
Pc,Nc=perfil(.85); Vc=[[pared(2*math.pi*i/130,r,z,*Nc[j]) for i in range(130)] for j,(r,z) in enumerate(Pc)]
col_rejilla(Vc,130,len(Pc),True,quita_pared,True)
# ---------------------------------------------------------------- suelo de la selva
BOS=[(-46,-56),(48,-56),(50,44),(-46,44)]
def al_borde(th):
    d=(math.cos(th),math.sin(th)); best=1e9
    for i in range(4):
        (ax,ay),(bx,by)=BOS[i],BOS[(i+1)%4]; ex,ey=bx-ax,by-ay; den=d[0]*ey-d[1]*ex
        if abs(den)<1e-9: continue
        t=(ax*ey-ay*ex)/den; s=(ax*d[1]-ay*d[0])/den
        if t>0 and -1e-6<=s<=1+1e-6: best=min(best,t)
    return best
TH_S=sorted(set(TH+[math.atan2(y,x)%(2*math.pi) for x,y in BOS]+[rad(248),rad(225)])); NS=len(TH_S)
def rb(th): return radio_pared(th,G) if False else math.hypot(*pared(th,13.6,G,-1,0).xy)
def zsuelo(r,th,rim):
    x,y=r*math.cos(th),r*math.sin(th); k=ss(.3,3,r-rim)
    z=G+.02+(.16*nz(x,y,0,3.5,100)+.05*nz(x,y,0,.8,101))*k*(1-ss(36,44,r))*(0 if (18<r<21.5 and rad(220)<th<rad(252)) or (y<-17 and -30<x<15) else 1)
    z+=max(0,nz(x,y,0,1.3,103)+.2)*.34*ss(.05,.8,r-rim)*ss(3,1.4,r-rim)    # roca que asoma en el labio
    return z
RADIOS=[0,.25,.6,1.1,1.8,2.6,'17',18.7,19.6,20.5,21.5,22.6,23.8,25,26.2,27.4,28.6,29.8,31,32.2,33.4,34.6,36,38,40,44,'fin']
VS=[];
for a in RADIOS:
    f=[]
    for th in TH_S:
        rim=rb(th); fin=al_borde(th)
        r=rim+a if isinstance(a,float) or a==0 else 17.2 if a=='17' else fin if a=='fin' else min(a,fin)
        if isinstance(a,(float,int)) and a>15 and a!='17': r=min(a,fin)
        z=G+.02 if a=='fin' else zsuelo(r,th,rim)
        if a==0: q=BORDE[round(th/(2*math.pi)*NU)%NU] if abs(th/(2*math.pi)*NU-round(th/(2*math.pi)*NU))<1e-6 else pared(th,13.6,G,-1,0); f.append(Vector(q))
        else: f.append(pol(r,th,z))
    VS.append(f)
def en_zanja(c):
    r=math.hypot(c.x,c.y); th=math.atan2(c.y,c.x)%(2*math.pi)
    return 18.7<r<20.5 and rad(225)<th<rad(248)
def quita_suelo(c): return en_zanja(c) or (c-Vector((C2.x,C2.y,c.z))).length<1.25
def mat_suelo(c):
    r=math.hypot(c.x,c.y); th=math.atan2(c.y,c.x); rim=rb(th%(2*math.pi)); x,y=c.x,c.y
    if r-rim<1.5+1.2*nz(x,y,0,2.2,110): return 'cen_roca_a'
    claro = (-30<x<16 and -53<y<-17) or (abs(x+9)<2.2 and -30<y<-14) or r-rim<3.4+2*nz(x,y,0,5,112)
    return 'cen_tierra' if claro else 'cen_suelo'
cs=[[ (lambda c: tuple(v*(1.05 if math.hypot(p.x,p.y)<17 else 1) for v in c))(color(p,Vector((0,0,1))) if math.hypot(p.x,p.y)-rb(math.atan2(p.y,p.x)%(2*math.pi))<3 else (1,1,1)) for p in f] for f in VS]
OB+=[o for o in rejilla('suelo_selva',VS,NS,len(RADIOS),True,quita_suelo,True,trozos=4,cols=cs,matf=mat_suelo)]
col_rejilla(VS,NS,len(RADIOS),True,quita_suelo,True)
# ---------------------------------------------------------------- tunel seco (escalera de piedra)
tun=Malla('roca_tunel'); esc=Malla('escaleras'); W=.95
def lat(i):
    a,b=CAM[max(0,i-1)][0],CAM[min(len(CAM)-1,i+1)][0]; t=(b-a).normalized(); return Vector((t.y,-t.x,0))
def seccion(i,esc_=1.0,ruido=.16,techo=True):
    p,u=CAM[i]; s=lat(i); z=suelo_t(u); zs=Z_BAL if u>U_ARCO-.5 else G-SUBE*40 if False else z
    abierto=TH0-u/TR>rad(225) and u<U_ARCO
    pts=[(-W,-.35),(-W-.05,.5),(-W-.08,1.3),(-W+.02,2.0),(-.62,2.5),(0,2.68),(.62,2.5),(W-.02,2.0),(W+.08,1.3),(W+.05,.5),(W,-.35)]
    if abierto:
        h=G+.04-z; pts=[(-W,-.35),(-W-.05,h*.25),(-W-.08,h*.5),(-W,h*.75),(-W,h),(None,None),(W,h),(W,h*.75),(W+.08,h*.5),(W+.05,h*.25),(W,-.35)]
    out=[]
    for k,(o,h) in enumerate(pts):
        if o is None: out.append(None); continue
        q=p+s*o*esc_+Vector((0,0,z+h*esc_))
        a=ruido*(1.2*noise.noise(q*1.3)+.7*noise.noise(q*3.4));
        if abierto and h>G+.04-z-.01: a=0
        q+=s*(a if o>=0 else -a);
        if 1<k<9: q.z+=a*.6
        out.append(q)
    return out
SEC=[seccion(i) for i in range(len(CAM))]
for i in range(len(CAM)-1):
    A,B=SEC[i],SEC[i+1]
    for k in range(10):
        if None in (A[k],A[k+1],B[k],B[k+1]): continue
        q=[A[k],B[k],B[k+1],A[k+1]]; cc=(q[0]+q[2])/2
        cu=[tuple(x*.95 for x in color(v,Vector((0,0,0)))) for v in q]
        tun.cara(q,mat_roca(cc),col=cu,suave=True)
    # suelo y peldanos
    s0,s1=lat(i),lat(i+1); a,ua=CAM[i]; b,ub=CAM[i+1]
    col.cara([a-s0*W+Vector((0,0,suelo_rampa(ua) if False else 0)),a+s0*W,b+s1*W,b-s1*W],'blanco') if False else None
def rampa(u):
    if u<.8: return G
    if u<.8+20*TREAD: return G-SUBE*(u-.8)/TREAD
    if u<.8+20*TREAD+1.2: return G-SUBE*20
    return max(Z_BAL,G-SUBE*20-SUBE*(u-.8-20*TREAD-1.2)/TREAD)
for i in range(len(CAM)-1):
    s0,s1=lat(i),lat(i+1); a,ua=CAM[i]; b,ub=CAM[i+1]; za,zb=rampa(ua),rampa(ub)
    col.cara([a+s0*-W+Vector((0,0,za)),b+s1*-W+Vector((0,0,zb)),b+s1*W+Vector((0,0,zb)),a+s0*W+Vector((0,0,za))],'blanco')
    for lado in(-1,1):
        h=2.6 if (TH0-ua/TR<=rad(225) or ua>=U_ARCO) else G-za+.02
        q=[a+s0*W*lado+Vector((0,0,za-.2)),b+s1*W*lado+Vector((0,0,zb-.2)),b+s1*W*lado+Vector((0,0,zb+h)),a+s0*W*lado+Vector((0,0,za+h))]
        col.cara(q,'blanco')
    if TH0-ua/TR<=rad(225) and ua<U_ARCO:
        col.cara([a-s0*W+Vector((0,0,za+2.7)),a+s0*W+Vector((0,0,za+2.7)),b+s1*W+Vector((0,0,zb+2.7)),b-s1*W+Vector((0,0,zb+2.7))],'blanco')
def camino_en(u):
    for i in range(len(CAM)-1):
        if CAM[i][1]<=u<=CAM[i+1][1]:
            t=(u-CAM[i][1])/max(1e-6,CAM[i+1][1]-CAM[i][1]); return CAM[i][0].lerp(CAM[i+1][0],t),lat(i)
    return CAM[-1][0],lat(len(CAM)-1)
def losa(m,esquinas,z,alto,mt,sem,tono=1.0):
    """Peldano o losa irregular con canto redondeado."""
    bm=bmesh.new(); pts=[]
    for i in range(len(esquinas)):
        a,b=esquinas[i],esquinas[(i+1)%len(esquinas)]
        for k in range(3):
            q=a.lerp(b,k/3); q=q+Vector((R.uniform(-.02,.02),R.uniform(-.02,.02),0)); pts.append(q)
    vb=[bm.verts.new((q.x,q.y,z-alto)) for q in pts]; vt=[bm.verts.new((q.x,q.y,z+R.uniform(-.012,.012))) for q in pts]; n=len(pts)
    arista=[]
    top=bm.faces.new(vt)
    for i in range(n): bm.faces.new((vb[i],vb[(i+1)%n],vt[(i+1)%n],vt[i]))
    bmesh.ops.bevel(bm,geom=list(top.edges),offset=.028,segments=2,affect='EDGES'); bm.normal_update(); bm.verts.index_update()
    if top.is_valid and top.normal.z<0: bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
    V=[v.co.copy() for v in bm.verts]; F=[[v.index for v in f.verts] for f in bm.faces]; bm.free()
    m.malla(V,F,mt,None,False,[(tono,tono,tono)]*len(V))
# peldanos del tunel
u=.8
for bloque in range(2):
    for k in range(20):
        a,sa=camino_en(u); b,sb=camino_en(u+TREAD+.05); z=G-SUBE*(bloque*20+k+1)
        losa(esc,[a-sa*(W+.1),b-sb*(W+.1),b+sb*(W+.1),a+sa*(W+.1)],z,.3,'cen_roca_c',k,R.uniform(.85,1.05)); u+=TREAD
    if bloque==0:
        a,sa=camino_en(u); b,sb=camino_en(u+1.2); losa(esc,[a-sa*(W+.1),b-sb*(W+.1),b+sb*(W+.1),a+sa*(W+.1)],G-SUBE*20-.005,.3,'cen_roca_c',99); u+=1.2
while u<U_BOCA-.1:
    a,sa=camino_en(u); b,sb=camino_en(min(U_BOCA,u+.62)); losa(esc,[a-sa*(W+.1),b-sb*(W+.1),b+sb*(W+.1),a+sa*(W+.1)],Z_BAL-.004,.35,'cen_roca_c',int(u*9),R.uniform(.82,1.02)); u+=.6
a,sa=camino_en(0); b,sb=camino_en(.8); losa(esc,[a-sa*W,b-sb*W,b+sb*W,a+sa*W],G+.02,.35,'cen_losa',3)
# dintel de la boca del tunel
i219=min(range(len(CAM)),key=lambda i:abs((TH0-CAM[i][1]/TR)-rad(225)) if CAM[i][1]<U_ARCO else 9)
p,u_=CAM[i219]; s=lat(i219); z=suelo_t(u_)
tubo_r(tun,[p-s*1.25+Vector((0,0,z+2.75)),p-s*.4+Vector((0,0,z+2.95)),p+s*.5+Vector((0,0,z+2.9)),p+s*1.25+Vector((0,0,z+2.7))],[.32,.42,.36,.3],'cen_roca_a',12,[(.8,.8,.75)]*4,.45,3)
# carcasa de roca donde el tunel asoma en la campana, y marco de la boca
ini=len(CAM)-10
EXT=[seccion(i,1.55,.42) if i>=ini else None for i in range(len(CAM))]
for i in range(ini,len(CAM)-1):
    A,B=EXT[i],EXT[i+1]
    for k in range(10):
        if None in (A[k],A[k+1],B[k],B[k+1]): continue
        q=[A[k],A[k+1],B[k+1],B[k]]; tun.cara(q,mat_roca(q[0]),col=[color(v,Vector((0,0,0))) for v in q],suave=True)
for k in range(10):
    A,B=SEC[-1],EXT[-1]; q=[A[k],B[k],B[k+1],A[k+1]]; tun.cara(q,mat_roca(q[0]),col=[color(v,Vector((0,0,0))) for v in q])
    if k not in(0,9):
        m_=(q[1]+q[2])/2; bulto(tun,m_.lerp((q[0]+q[3])/2,.45),.34,.4,.36,k*3.7,None,2,.45,R.uniform(0,6))
# ---------------------------------------------------------------- repisas de roca (balcon, escalera tallada, playa)
def ancho_libre(th,z,alto=2.4):
    return min(radio_pared(th+d,z+h) for d in(-.05,0,.05) for h in(.15,.8,1.5,alto))
TG=[(182,Z_BAL),(179.8,Z_BAL),(171,8.95),(146,6.0),(144,6.0),(118,3.0),(114.5,3.0),(95,.36),(90,.36)]
def zg(g):
    if g>=TG[0][0]: return TG[0][1]
    for (a,za),(b,zb) in zip(TG,TG[1:]):
        if g>=b: return zb+(za-zb)*(g-b)/(a-b)
    return TG[-1][1]
_rp={}
def rp(g):
    """Radio del eje del recorrido en el angulo g (grados)."""
    k=round(g*2)
    if k not in _rp:
        L=[ancho_libre(rad(k/2+d),zg(k/2+d))-1.2 for d in(-6,-4,-2,0,2,4,6)]; _rp[k]=min(sum(L)/len(L),L[3]-.0)
    return _rp[k]
def pp(g,dr=0,z=None): return pol(rp(g)+dr,rad(g),zg(g) if z is None else z)
def repisa(nombre,g0,g1,ztop,rin,base,colc,paso=.7,irre=.18,tapa=True):
    """Masa de roca pegada a la pared: tapa a ztop(g), cara que baja hasta meterse en la pared."""
    m=Malla(nombre); n=max(2,int(abs(g1-g0)/paso)); F=[]
    for i in range(n+1):
        g=g0+(g1-g0)*i/n; th=rad(g); zt=ztop(g); ri=rin(g); pf=[]
        fuera=radio_pared(th,zt)+.9
        for k in range(5): pf.append((fuera+(ri-fuera)*k/4,zt-.02*(k==4),k==4))
        zb=max(-9.5,base(g)); m_=9
        for k in range(1,m_+1):
            t=k/m_; z=zt-(zt-zb)*t; rw=radio_pared(th,z)+.7; r=ri+(rw-ri)*t**1.7; pf.append((r,z,False))
        fila=[]
        for j,(r,z,filo) in enumerate(pf):
            p=pol(r,th,z)
            if j>=4:
                d=irre*(1.3*nz(p.x,p.y,z,1.1,120)+.8*nz(p.x,p.y,z,.45,121)); p=pol(r+d*(1 if j>4 else .35),th,z+(d*.3 if j>5 else 0))
            fila.append(p)
        F.append(fila)
    nv=len(F[0]); C=[[color(p,Vector((0,0,1 if j<5 else 0))) for j,p in enumerate(f)] for f in F]
    mats=lambda j,c: 'cen_roca_c' if j<4 else mat_roca(c)
    for i in range(n):
        for j in range(nv-1):
            if not tapa and j<4: continue
            q=[F[i][j],F[i+1][j],F[i+1][j+1],F[i][j+1]]; cc=[C[i][j],C[i+1][j],C[i+1][j+1],C[i][j+1]]
            if g1<g0: q=q[::-1]; cc=cc[::-1]
            n_=(q[1]-q[0]).cross(q[3]-q[0])
            if j<4 and n_.z<0: q=q[::-1]; cc=cc[::-1]
            m.cara(q,mats(j,(q[0]+q[2])/2),col=[tuple(v*(1.0 if j>=4 else .95) for v in c) for c in cc],suave=j>=4)
    for i,sg in ((0,1),(n,-1)):   # tapas laterales
        m.cara(F[i][::1] if sg<0 else F[i][::-1],mat_roca(F[i][6]),col=C[i][::1] if sg<0 else C[i][::-1])
    if colc:
        for i in range(n):
            for j in range(nv-1):
                if not tapa and j<4: continue
                col.cara([F[i][j],F[i+1][j],F[i+1][j+1],F[i][j+1]],'blanco')
    OB.append(m.objeto())
# balcon de salida del tunel y escalera tallada
repisa('roca_balcon',197,180.3,lambda g:Z_BAL-.02,lambda g:min(rp(g)-.85,16.9) if g>181 else rp(g)-.8,lambda g:4.6,True)
repisa('roca_tallada',181,146,lambda g:zg(g)-.26,lambda g:rp(g)-.8,lambda g:zg(g)-5.2,False,tapa=True)
def paso_tramo(ga,gb,za,zb,mt,tipo):
    """Peldanos entre dos angulos."""
    L=abs(rad(ga-gb))*(rp(ga)+rp(gb))/2; n=max(1,round(abs(za-zb)/.19))
    for k in range(n):
        a=ga+(gb-ga)*k/n; b=ga+(gb-ga)*(k+1)/n; z=za+(zb-za)*(k+1)/n
        if tipo=='piedra':
            losa(esc,[pp(a,-.82,z),pp(b,-.82,z),pp(b,.85,z),pp(a,.85,z)],z,.36,mt,k,R.uniform(.82,1.04))
paso_tramo(179.8,171,Z_BAL,8.95,'cen_roca_c','piedra'); paso_tramo(171,146,8.95,6.0,'cen_roca_c','piedra')
def rellano(ga,gb,z,mt='cen_roca_c',dr=(-.82,.85)):
    n=max(1,int(abs(rad(ga-gb))*rp(ga)/.6))
    for k in range(n):
        a=ga+(gb-ga)*k/n; b=ga+(gb-ga)*(k+1)/n; losa(esc,[pp(a,dr[0],z),pp(b,dr[0],z),pp(b,dr[1],z),pp(a,dr[1],z)],z-R.uniform(0,.008),.3,mt,k,R.uniform(.85,1.03))
rellano(183,181,Z_BAL)
repisa('roca_rellano',146,143.5,lambda g:5.73,lambda g:rp(g)-.8,lambda g:1.5,False)
# ---------------------------------------------------------------- pasarelas y plataformas de madera
mad=Malla('pasarelas'); cue=Malla('cuerdas')
def tabla(c,dirx,diry,largo,ancho,z,m=mad,grosor=.055,mt='tarima'):
    M=Matrix(((dirx.x,diry.x,0,c.x),(dirx.y,diry.y,0,c.y),(0,0,1,z+R.uniform(-.008,.008)),(0,0,0,1)))@Matrix.Rotation(R.uniform(-.018,.018),4,'Z')
    m.caja((-largo/2,-ancho/2,-grosor),(largo/2,ancho/2,0),mt,M,.009)
def viga(a,b,r=.075,mt='madera_oscura'): mad.tubo([a,b],r,mt,7)
def cuerda_entre(a,b,comba=.06,r=.022):
    pts=[a.lerp(b,i/8)-Vector((0,0,comba*4*(i/8)*(1-i/8))) for i in range(9)]; cue.tubo(pts,r,'cuerda',5,False)
def baranda(pts,choca=True,alto=1.02):
    """Postes de madera y dos cuerdas a lo largo de pts (puntos a ras de suelo)."""
    L=[0]
    for a,b in zip(pts,pts[1:]): L.append(L[-1]+(b-a).length)
    n=max(1,round(L[-1]/1.5)); P_=[]
    for k in range(n+1):
        d=L[-1]*k/n; i=max(0,min(len(pts)-2,next((i for i in range(len(L)-1) if L[i+1]>=d),len(pts)-2))); t=(d-L[i])/max(1e-6,L[i+1]-L[i]); P_.append(pts[i].lerp(pts[i+1],t))
    for p in P_:
        g=Vector((R.uniform(-.02,.02),R.uniform(-.02,.02),0)); mad.tubo([p-Vector((0,0,.25)),p+g+Vector((0,0,alto+.08))],[.062,.05],'madera_oscura',8)
        cue.tubo([p+g*.9+Vector((0,0,alto-.05)),p+g+Vector((0,0,alto+.03))],.062,'cuerda',8,False)
    for a,b in zip(P_,P_[1:]):
        cuerda_entre(a+Vector((0,0,alto-.01)),b+Vector((0,0,alto-.01))); cuerda_entre(a+Vector((0,0,.55)),b+Vector((0,0,.55)),.09,.017)
    if choca:
        for a,b in zip(pts,pts[1:]): col.cara([a-Vector((0,0,.3)),b-Vector((0,0,.3)),b+Vector((0,0,1.15)),a+Vector((0,0,1.15))],'blanco')
def serie(a,b,p=2.0):
    n=max(1,int(abs(b-a)/p)); return [a+(b-a)*i/n for i in range(n+1)]
# suelo de choque del recorrido (rampas lisas)
sg=serie(182,90,1.0)
for a,b in zip(sg,sg[1:]):
    w0,w1=-.85,.9
    col.cara([pp(a,w0),pp(b,w0),pp(b,w1),pp(a,w1)],'blanco')
    for i in(0,):
        pass
# barandillas: por dentro, con huecos en los trampolines y al llegar al muelle
for a,b in ((181,146),(144,118),(114.5,97)):
    baranda([pp(g,-.72) for g in serie(a,b)])
baranda([pp(g,.75) for g in serie(180.4,88)])
_r0=rp(180.4)+.75; _r1=radio_pared(rad(180.4),Z_BAL)+.2   # canto lateral del balcon: que no se caiga por el lado
if _r1>_r0: baranda([pol(_r0+(_r1-_r0)*k/3,rad(180.4),Z_BAL) for k in range(4)])
baranda([pol(min(rp(g)-.75,16.95),rad(g),Z_BAL) for g in serie(196,182)]+[pp(181,-.72)])
baranda([pol(min(rp(196)-.75,16.95),rad(196),Z_BAL),pol(19.0,rad(196),Z_BAL)])
# pasarela de madera
def pasarela(ga,gb):
    n=max(1,int(abs(rad(ga-gb))*rp(ga)/.27))
    for k in range(n):
        g=ga+(gb-ga)*(k+.5)/n; th=rad(g); rd=Vector((math.cos(th),math.sin(th),0)); tg=Vector((-rd.y,rd.x,0))
        z=zg(g);
        if abs(zg(ga)-zg(gb))>.1:   # peldanos
            paso_=abs(zg(ga)-zg(gb))/max(1,round(abs(zg(ga)-zg(gb))/.19)); z=zg(gb)+math.ceil((z-zg(gb))/paso_-.25)*paso_ if z>zg(gb) else z
        tabla(pp(g,.03,0),rd,tg,1.62,abs(rad(ga-gb))*rp(g)/n-.022,z+.012)
    S=serie(ga,gb,3)
    for dr in(-.62,.68):
        for a,b in zip(S,S[1:]): viga(pp(a,dr,zg(a)-.17),pp(b,dr,zg(b)-.17),.085)
    for g in serie(ga,gb,6.5):
        th=rad(g); z=zg(g)-.25
        viga(pp(g,-.75,z),pol(radio_pared(th,z)+.3,th,z),.09)
        zb=max(-1.5,z-2.4); viga(pp(g,-.55,z-.04),pol(radio_pared(th,zb)+.3,th,zb),.08)
pasarela(144,118); pasarela(114.5,96); rellano(146,144,6.0,'tarima',(-.82,.85));
for g in(145.8,145,144.3):
    z=5.7; th=rad(g); viga(pp(g,-.75,z),pol(radio_pared(th,z)+.3,th,z),.09); viga(pp(g,-.6,z),pol(radio_pared(th,3.2)+.3,th,3.2),.09)
# rellano de 3 m
for k in range(5):
    g=118-3.5*(k+.5)/5; th=rad(g); rd=Vector((math.cos(th),math.sin(th),0)); tabla(pp(g,.03,0),rd,Vector((-rd.y,rd.x,0)),1.66,.22,3.012)
for g in(117.6,116,114.8):
    th=rad(g); viga(pp(g,-.7,2.82),pol(radio_pared(th,2.8)+.3,th,2.8),.1); viga(pp(g,-.55,2.8),pol(radio_pared(th,.6)+.3,th,.6),.09)
SALTOS=[]
def trampolin(g,z,largo):
    th=rad(g); rd=Vector((math.cos(th),math.sin(th),0)); tg=Vector((-rd.y,rd.x,0)); c=pp(g,-.75,z); W_=1.15
    n=int(largo/.21)
    for k in range(n): tabla(c-rd*(largo*(k+.5)/n),tg,rd,W_*2 if False else 1.5,largo/n-.018,z+.01)
    fin=c-rd*largo
    for s_ in(-.62,.62):
        viga(c+tg*s_+rd*1.2+Vector((0,0,-.14)),fin+tg*s_+rd*.12+Vector((0,0,-.14)),.09)
        a=fin+tg*s_+rd*.9+Vector((0,0,-.2)); zb=max(.1,z-3.4); viga(a,pol(radio_pared(th,zb)+.35,th,zb)+tg*s_*.7,.085)
        baranda([c+tg*s_*1.12,c+tg*s_*1.12-rd*(largo-.9)],True,.95)
    col.caja((-.72,0,-.12),(.72,largo,0),'blanco',Matrix(((tg.x,-rd.x,0,c.x),(tg.y,-rd.y,0,c.y),(0,0,1,z),(0,0,0,1))))
    p=fin+rd*.35; SALTOS.append([round(p.x,2),round(p.y,2),z,round((math.atan2(-rd.y,-rd.x)+math.pi/2+math.pi)%(2*math.pi)-math.pi,3)])
trampolin(146,6.0,3.0); trampolin(116.25,3.0,2.8)
# muelle sobre el agua
ZM=.36
def muelle():
    for k in range(int((96-72)*math.pi/180*21/.3)):
        n=int((96-72)*math.pi/180*21/.3); g=96-24*(k+.5)/n; th=rad(g); rd=Vector((math.cos(th),math.sin(th),0)); tg=Vector((-rd.y,rd.x,0))
        ra=rp(96)-4.2; rz=rp(96)+.85
        tabla(pol((ra+rz)/2,th,0),rd,tg,rz-ra+R.uniform(-.08,.08),rad(24)*(ra+rz)/2/n-.02,ZM+.01)
    ra=rp(96)-4.2; rz=rp(96)+.85
    S=serie(96,72,3)
    for a,b in zip(S,S[1:]):
        col.cara([pol(ra,rad(a),ZM),pol(rz,rad(a),ZM),pol(rz,rad(b),ZM),pol(ra,rad(b),ZM)],'blanco')
        if round((a+b)/2,1) not in(85.5,76.5): col.cara([pol(ra+.02,rad(a),-1.9),pol(ra+.02,rad(b),-1.9),pol(ra+.02,rad(b),ZM-.3),pol(ra+.02,rad(a),ZM-.3)],'blanco')
        for r in(ra+.18,(ra+rz)/2,rz-.3): viga(pol(r,rad(a),ZM-.14),pol(r,rad(b),ZM-.14),.085)
        viga(pol(ra+.02,rad(a),ZM-.06),pol(ra+.02,rad(b),ZM-.06),.07)
    for g in serie(95.5,72.5,5.5):
        for r in(ra+.2,(ra+rz)/2): mad.tubo([pol(r,rad(g),-6),pol(r,rad(g),ZM-.05)],.11,'madera_oscura',9)
    for g in(85.5,76.5):   # escaleras anchas que entran en el agua: por aqui se sale nadando
        th=rad(g); rd=Vector((math.cos(th),math.sin(th),0)); tg=Vector((-rd.y,rd.x,0)); L_=5.0; bajo=-1.66; n=18
        for k in range(n):
            t=(k+1)/n; tabla(pol(ra-L_*t+.12,th,0),tg,rd,1.5,L_/n+.02,ZM-(ZM-bajo)*t+.08,mad,.06)
        for s_ in(-.78,.78):
            viga(pol(ra+.1,th,ZM-.12)+tg*s_,pol(ra-L_,th,bajo-.05)+tg*s_,.075)
        col.cara([pol(ra-.05,th,ZM+.035)-tg*.8,pol(ra-L_,th,bajo)-tg*.8,pol(ra-L_,th,bajo)+tg*.8,pol(ra-.05,th,ZM+.035)+tg*.8],'blanco')
        col.cara([pol(ra+.45,th,ZM+.012)-tg*.8,pol(ra-.05,th,ZM+.035)-tg*.8,pol(ra-.05,th,ZM+.035)+tg*.8,pol(ra+.45,th,ZM+.012)+tg*.8],'blanco')
    for g in(92,80):      # escalerillas al agua
        th=rad(g); rd=Vector((math.cos(th),math.sin(th),0)); tg=Vector((-rd.y,rd.x,0)); o=pol(ra-.1,th,0)
        for s_ in(-.28,.28):
            mad.tubo([o+tg*s_+Vector((0,0,-1.1)),o+tg*s_+Vector((0,0,ZM+.75)),o+tg*s_+rd*.35+Vector((0,0,ZM+.9)),o+tg*s_+rd*.45+Vector((0,0,ZM))],.028,'madera_oscura',8)
        for z in(-.85,-.55,-.25,.05): mad.tubo([o-tg*.3+Vector((0,0,z)),o+tg*.3+Vector((0,0,z))],.03,'madera_oscura',8)
    baranda([pol(rz-.12,rad(g),ZM) for g in serie(88,72.5,3)])
    return ra,rz
MRA,MRZ=muelle()
# playa de roca a los dos lados del muelle
repisa('roca_playa',72.3,42,lambda g:.34+.08*math.sin(g*.7),lambda g:max(radio_pared(rad(g),.3)-4.6,rp(96)-3.0)+1.2*nz(g/9,0,0,1,130)+(0 if g<66 else .2),lambda g:-3.5,True,.9,.34)
repisa('roca_playa2',199,184,lambda g:.3,lambda g:radio_pared(rad(g),.3)-3.2,lambda g:-3,True,.9,.3)
# ---------------------------------------------------------------- rocas sueltas, fondo, troncos
fon=Malla('roca_fondo'); det=Malla('roca_detalle')
def zfondo(r):
    P_=[(0,-10.7),(4,-10.5),(9.5,-9.8),(15.5,-8.4),(20,-6),(23,-3)]
    for (a,za),(b,zb) in zip(P_,P_[1:]):
        if r<=b: return za+(zb-za)*(r-a)/(b-a)
    return -3
for i in range(150):
    g=R.uniform(0,6.28); r=R.random()**.8*20
    if i<14: g=R.uniform(3.6,5.4); r=R.uniform(1,7)
    s=R.uniform(1.4,3.1) if i<14 else R.uniform(.25,1.2) if R.random()<.85 else R.uniform(1.2,2.2)
    z=zfondo(r)+s*.25+(R.uniform(0,2.2) if i<14 else 0)
    bulto(fon,pol(r,g,z),s,s*R.uniform(.6,1.1),s*R.uniform(.45,.8),i*1.9,None,3 if s>.9 else 2,.45,R.uniform(0,6))
    if s>1: bulto(col,pol(r,g,z),s*.92,s*.8,s*.6,i*1.9,'blanco',1,.3,0,lambda a,b:(1,1,1))
tron=Malla('troncos')
def tronco(a,b,r,sem):
    k=12; pts=[a.lerp(b,i/k)+Vector((noise.noise(Vector((sem,i*.3,0))),noise.noise(Vector((sem,0,i*.3))),.5*noise.noise(Vector((0,sem,i*.3)))))*.5 for i in range(k+1)]
    tubo_r(tron,pts,[r*(1-.5*i/k) for i in range(k+1)],'cen_raiz',9,None,.3,sem)
    for j in(3,5,8,9):
        d=Vector((R.uniform(-1,1),R.uniform(-1,1),R.uniform(.1,.9))).normalized(); L=R.uniform(.7,2); q=pts[j]
        tubo_r(tron,[q,q+d*L*.5,q+d*L+Vector((0,0,.2))],[r*.4,r*.24,.03],'cen_raiz',6,None,.2,sem+j)
    col.tubo([pts[0],pts[6],pts[-1]],r*.9,'blanco',6,False)
tronco(Vector((-9,3,-9.4)),Vector((4,10,-6.8)),.42,1); tronco(Vector((6,-9,-9.2)),Vector((12,4,-8.2)),.34,2); tronco(Vector((-4,-12,-8.8)),Vector((-13,-1,-6.5)),.26,3)
tronco(Vector((2,13,-8.6)),Vector((-3,18.5,-3.2)),.22,4)
# bloques desprendidos asomando junto a las paredes
for g,r,s in ((32,20.5,2.6),(27,22,1.5),(215,20.5,2.2),(228,21.8,1.6),(262,21.6,2.4),(300,22.2,1.3),(318,21,1.9),(20,22.5,1.2),(206,21.6,1.1)):
    p=pol(r,rad(g),-.4); bulto(det,p,s,s*.8,s*.62,g*.37,None,4,.42,R.uniform(0,6)); bulto(col,p,s*.9,s*.72,s*.55,g*.37,'blanco',2,.35,0,lambda a,b:(1,1,1))
    for k in range(4): bulto(det,p+Vector((R.uniform(-1,1)*s,R.uniform(-1,1)*s,.0)),s*.3,s*.34,s*.25,k+g,None,3,.45,R.uniform(0,6))
# ---------------------------------------------------------------- estalactitas, coladas y columnas
def lejos_camino(p,d=1.6):
    g=math.degrees(math.atan2(p.y,p.x))%360; r=math.hypot(p.x,p.y)
    if 80<g<196 and abs(r-rp(min(182,max(90,g))))<d and p.z<zg(g)+3.6: return False
    return True
est=[Malla(f'roca_estalactitas_{i}') for i in range(4)]
def gota(m,o,L,r,sem,abajo=True):
    k=10; s=-1 if abajo else 1
    pts=[o+Vector((.09*noise.noise(Vector((sem,i*.4,0))),.09*noise.noise(Vector((0,sem,i*.4))),s*L*i/k)) for i in range(k+1)]
    rr=[r*((1-i/k)**.75+.05)*(1+.3*noise.noise(Vector((sem*3,i*.9,0)))) for i in range(k+1)]
    cs=[tuple(v*(1.05-.2*i/k) for v in color(p,Vector((0,0,0)))) for i,p in enumerate(pts)]
    tubo_r(m,pts,rr,'cen_roca_b' if sem%3<1 else 'cen_roca_a',9,cs,.35,sem)
def cortina(m,a,b,L,sem):
    """Colada en pliegues pegada al techo."""
    n=16; V_=[];
    for i in range(n+1):
        t=i/n; p=a.lerp(b,t); rd=Vector((-p.x,-p.y,0)).normalized(); h=L*(.35+.65*abs(noise.noise(Vector((sem,t*6,0))))*1.6)*math.sin(math.pi*(t*.9+.05))
        for k in range(5):
            u=k/4; q=p+rd*(.16*math.sin(t*34+sem)*(.4+u)+.5*(1-u))+Vector((0,0,-h*u+.4*(1-u))); V_.append(q)
    F=[]
    for i in range(n):
        for k in range(4): a_=i*5+k; F+=[(a_,a_+5,a_+6,a_+1)]
    cs=[color(p,Vector((0,0,0))) for p in V_]
    m.malla(V_,F,'cen_roca_a',None,True,cs); m.malla([v+Vector((-v.x,-v.y,0)).normalized()*.09 for v in V_],[f[::-1] for f in F],'cen_roca_a',None,True,cs)
for c in range(120):
    th=R.uniform(0,6.283); z=R.uniform(5.5,15.8); base_r=radio_pared(th,z)
    for k in range(R.randint(3,11)):
        t2=th+R.gauss(0,.045); z2=z+R.uniform(-.7,.7); r=radio_pared(t2,z2)-R.uniform(.05,.5); o=pol(r,t2,z2+.45)
        L=R.uniform(.4,1.6) if k else R.uniform(1.6,5.0); rr=L*R.uniform(.09,.16)+.04
        if not lejos_camino(o) or not lejos_camino(o+Vector((0,0,-L)),2.0) or (abs(math.degrees(t2)%360-185)<12 and z2<14): continue
        gota(est[int(t2%(2*math.pi)/1.571)%4],o,L,rr,c*13+k)
for c in range(26):
    th=R.uniform(0,6.283); z=R.uniform(7,15); a=pol(radio_pared(th,z)-.2,th,z); t2=th+R.uniform(.07,.16); z2=z+R.uniform(-.6,.6); b=pol(radio_pared(t2,z2)-.2,t2,z2)
    if lejos_camino((a+b)/2,3.0) and lejos_camino((a+b)/2-Vector((0,0,2)),3.0): cortina(est[int(th/1.571)%4],a,b,R.uniform(.8,2.6),c*7.3)
for g,L,rr in ((246,9,1.0),(252,6,.6),(334,11,1.15),(36,7,.7),(214,5,.55),(290,8,.8)):   # columnas y coladas hasta el agua
    th=rad(g); pts=[pol(radio_pared(th,z)-rr*.35,th,z) for z in [L-i*(L+1.2)/14 for i in range(15)]]
    cs=[tuple(v*1.05 for v in color(p,Vector((0,0,0)))) for p in pts]
    tubo_r(est[int(th/1.571)%4],pts,[rr*(.25+.75*i/14)*(1+.3*noise.noise(Vector((g,i*.7,0)))) for i in range(15)],'cen_roca_a',16,cs,.42,g)
# piedras y cantos sobre repisas y junto al borde
for i in range(110):
    th=R.uniform(0,6.283); rim=rb(th); r=rim+R.uniform(.05,1.9); s=R.uniform(.09,.42)
    if en_zanja(pol(r,th,G)) or (rad(221)<th<rad(252) and r>17.8): continue
    bulto(det,pol(r,th,zsuelo(r,th,rim)-s*.2),s,s*.8,s*.5,i*3.1,'cen_roca_a',2,.45,R.uniform(0,6))
for i in range(70):
    g=R.uniform(43,71) if i<50 else R.uniform(184,198); rr=radio_pared(rad(g),.4); s=R.uniform(.08,.45)
    bulto(det,pol(rr-R.uniform(.2,2.8),rad(g),.34),s,s*.8,s*.55,i*2.3,None,2,.45,R.uniform(0,6))
# ---------------------------------------------------------------- cueva sumergida y poza pequena
PC=[(5.6,1.15),(4.2,2.8),(2.4,4.5),(.3,5.6),(-2,5.4),(-4,4.6),(-5.6,3.0),(-6.3,.05)]
def anillo2(z,r,th,n_):
    x,y=C2.x+r*math.cos(th),C2.y+r*math.sin(th); d=(.7*nz(x,y,z,2.6,140)+.3*nz(x,y,z,1,141)+.12*nz(x,y,z,.4,142))*ss(.3,2,r)
    f=(z/1.1+.4*nz(x,y,z,3,143))%1; d+=.25*(ss(0,.2,f)-.5)*ss(.3,2,r)
    return Vector((C2.x+(r+d)*math.cos(th),C2.y+(r+d)*math.sin(th),z+.3*d*(z<-4)))
def perf2(paso):
    out=[]
    for (za,ra),(zb,rb_) in zip(PC,PC[1:]):
        n=max(1,round(math.hypot(rb_-ra,zb-za)/paso))
        for i in range(n): t=i/n; out.append((za+(zb-za)*t,ra+(rb_-ra)*t))
    out.append(PC[-1]); return out
P2=perf2(.3); V2=[[anillo2(z,r,2*math.pi*i/90,0) for i in range(90)] for z,r in P2]
OB+=rejilla('roca_poza',V2,90,len(P2),True,en_sumergido,False)
P2c=perf2(.9); V2c=[[anillo2(z,r,2*math.pi*i/36,0) for i in range(36)] for z,r in P2c]; col_rejilla(V2c,36,len(P2c),True,en_sumergido,True)
# chimenea hasta el claro
zz_=[5.6+i*(G+.1-5.6)/28 for i in range(29)]
CH=[[anillo2(z,1.15+.15*math.sin(z*1.7),2*math.pi*i/28,0) for i in range(28)] for z in zz_[::-1]]
OB+=rejilla('roca_chimenea',CH,28,29,True,None,False); col_rejilla(CH,28,29,True,None,True)
def tubo_sum(n_,m_,ruido):
    a0,a1=20.0,29.6; side=Vector((-TU_D.y,TU_D.x,0)); F=[]
    for j in range(m_+1):
        a=a0+(a1-a0)*j/m_; f=[]
        for i in range(n_):
            t=2*math.pi*i/n_; q=TU_D*a+side*math.cos(t)*1.72+Vector((0,0,TU_Z+math.sin(t)*1.72))
            d=ruido*(nz(*q,1.2,150)+.5*nz(*q,.45,151)); q+=(side*math.cos(t)+Vector((0,0,math.sin(t))))*d; f.append(q)
        F.append(f)
    return F
TS=tubo_sum(32,30,.4)
OB+=rejilla('roca_sifon',TS,32,31,True,None,True)
TSc=tubo_sum(12,6,0); col_rejilla(TSc,12,7,True,None,False)
for th_,a in ((0,21.6),(2,28.8)):    # marco de rocas en las dos bocas
    side=Vector((-TU_D.y,TU_D.x,0))
    for k in range(13):
        t=2*math.pi*k/13; q=TU_D*(a+(1.0 if a<25 else -.2))+side*math.cos(t)*2.15+Vector((0,0,TU_Z+math.sin(t)*2.15)); bulto(det,q,.62,.62,.55,k+a,None,3,.45,R.uniform(0,6))
# ---------------------------------------------------------------- raices de alamo, lianas, helechos
veg=[Malla(f'veg_{i}') for i in range(4)]; rai=[Malla(f'raices_{i}') for i in range(4)]
def cuarto(th): return int((th%(2*math.pi))/1.5708)%4
def raiz(o,th,hasta,r0,sem,sway=1.0,pre=None):
    """Raiz que sale por el labio y cuelga."""
    m=rai[cuarto(th)]; tg=Vector((-math.sin(th),math.cos(th),0)); rd=Vector((math.cos(th),math.sin(th),0))
    pts=list(pre or []); a=o; k=int((a.z-hasta)/.45)+1
    for i in range(k+1):
        t=i/k; z=a.z+(hasta-a.z)*t
        q=Vector((a.x,a.y,z))+tg*(sway*(.45*noise.noise(Vector((sem,z*.22,0)))+.10*noise.noise(Vector((sem,z*1.1,3))))*min(1,i/4))+rd*(sway*(.3*noise.noise(Vector((sem,z*.25,7)))+.08*noise.noise(Vector((sem,z*1.3,9))))*min(1,i/4))
        r=math.hypot(q.x,q.y); zq=max(.3,min(17.4,z)); lim=radio_pared(th,zq)-.25
        if r>lim: q*=lim/r; q.z=z
        pts.append(q)
    n=len(pts); tubo_r(m,pts,[r0*(1-.6*(i/n)**1.5)*(1+.3*noise.noise(Vector((sem,i*.5,1)))) for i in range(n)],'cen_raiz',7 if r0>.05 else 5,None,.2,sem) if r0>.045 else tubo_r(m,pts,[r0*.8*(1-.5*(i/n)**1.5) for i in range(n)],'color_mate',3,[(.36,.31,.23)]*n,0,sem)
    return pts
ALAMOS=[(64,1.0),(318,.85),(205,.55),(128,.45)]
ARB=[]
for ia,(g,esc_) in enumerate(ALAMOS):
    th=rad(g); rim=rb(th); base_t=pol(rim+1.9,th,G); ARB.append((base_t,esc_))
    tg=Vector((-math.sin(th),math.cos(th),0)); rd=Vector((math.cos(th),math.sin(th),0))
    for k in range(7):   # tronco trenzado
        a=k*.9; o=Vector((math.cos(a),math.sin(a),0))*.3*esc_
        tubo_r(rai[cuarto(th)],[base_t+o*1.9+Vector((0,0,-.3)),base_t+o*.9+Vector((0,0,1.1*esc_)),base_t+Vector((-o.y,o.x,0))*.8+Vector((0,0,2.4*esc_)),base_t+Vector((-o.x,-o.y,0))*.5+Vector((0,0,3.6*esc_))],[.3*esc_,.2*esc_,.17*esc_,.14*esc_],'cen_raiz',9,None,.25,k+g)
    nb=int(30*esc_)
    for k in range(nb):
        dt=R.gauss(0,.085*esc_+.02); t2=th+dt; rim2=rb(t2)
        labio=pol(rim2-.12,t2,G-.05)
        r0=R.uniform(.015,.045) if k%4 else R.uniform(.04,.075)*esc_
        pre=[base_t+Vector((0,0,.55*esc_)),base_t.lerp(labio,.4)+tg*R.uniform(-.4,.4)+Vector((0,0,.22)),labio-rd*(-.35)+Vector((0,0,.12+r0)),labio+Vector((0,0,.0))]
        hasta=R.uniform(-.5,.3) if R.random()<.55 else R.uniform(3,13)
        pts=raiz(labio-rd*.18+Vector((0,0,-.5)),t2,hasta,r0,g+k*1.37,1.0,pre)
        if k%5==0:
            j=len(pts)//2
            raiz(pts[j],t2+R.uniform(-.02,.02),pts[j].z-R.uniform(3,7),r0*.45,g+k*9.1,1.4)
# raices sueltas por todo el borde
for k in range(90):
    th=R.uniform(0,6.283); rim=rb(th); lab=pol(rim-.1,th,G-R.uniform(0,.8))
    raiz(lab,th,G-R.uniform(2,11),R.uniform(.008,.03),500+k*.77,1.2,[pol(rim+R.uniform(.5,1.5),th,G+.03)])
# lianas con hojas
def hoja_q(m,p,d,L,a,c):
    s=d.cross(Vector((R.gauss(0,1),R.gauss(0,1),R.gauss(0,1)))).normalized()*a
    m.cara([p,p+d*L*.45+s,p+d*L,p+d*L*.45-s],'hoja',col=[tuple(x*.7 for x in c),c,tuple(x*1.2 for x in c),c])
def verde():
    t=R.random(); j=R.uniform(.8,1.2); return ((.035+.10*t)*j,(.09+.15*t)*j,(.015+.02*t)*j)
for k in range(230):
    th=R.uniform(0,6.283)
    if R.random()<.5: th=rad(R.choice([64,318,205,20,280]))+R.gauss(0,.12)
    rim=rb(th%(6.283)); o=pol(rim-R.uniform(.05,.35),th,G-R.uniform(-.1,.7)); L=R.uniform(1.2,5) if R.random()<.7 else R.uniform(5,14); m=veg[cuarto(th)]
    tg=Vector((-math.sin(th),math.cos(th),0)); n=int(L/.3)+2
    pts=[o+tg*.25*noise.noise(Vector((k,i*.17,0)))*min(1,i/3)+Vector((0,0,-L*i/(n-1))) for i in range(n)]
    pts=[pol(min(math.hypot(p.x,p.y),radio_pared(th,max(.4,p.z))-.15),math.atan2(p.y,p.x),p.z) for p in pts]
    m.tubo([pts[i] for i in range(0,n,2)]+[pts[-1]],.009,'hoja',4,False,col=(.08,.09,.03))
    dens=R.uniform(.5,2.6) if L<6 else R.uniform(.2,1.1)
    for p in pts:
        for _ in range(int(dens*3*R.random()+dens)):
            d=Vector((R.gauss(0,1),R.gauss(0,1),R.gauss(-.6,.7))).normalized(); hoja_q(m,p+d*.03,d,R.uniform(.08,.15),R.uniform(.022,.042),verde())
# matojos colgantes en el labio y en repisas
def tarjeta(m,p,d,s_,L,W,c,cas):
    """Ramillete (como plantas.tarjeta): lamina algo curvada con el dibujo de una rama (material hoja_ramo)."""
    k=R.choice(cas); u0,v0=(k%4)*.25,(.5 if k<4 else 0); n=s_.cross(d).normalized()*L*R.uniform(-.10,.16); e=.004; a,b=(u0+e,u0+.25-e) if R.random()<.5 else (u0+.25-e,u0+e); s_=s_.normalized()*W*.5; o=tuple(x*.62 for x in c); h=tuple(x*1.12 for x in c)
    q=p+d*L*.5+n; vm=v0+.25
    m.malla([p-s_,p+s_,q+s_,q-s_,p+d*L+s_,p+d*L-s_],[(0,1,2,3),(3,2,4,5)],'hoja_ramo',[(a,v0+e),(b,v0+e),(b,vm),(a,vm),(b,v0+.5-e),(a,v0+.5-e)],False,[o,o,c,c,h,h])
def matojo(m,o,r,n_,caida):
    for i in range(max(10,n_//5)):
        d=Vector((R.gauss(0,1),R.gauss(0,1),R.gauss(.1,.7))).normalized(); p=o+Vector((d.x*r,d.y*r,d.z*r*.6))*R.random()**.4; p.z-=caida*R.random()**2
        d=(d+Vector((R.gauss(0,.4),R.gauss(0,.4),R.gauss(-.35,.4)))).normalized(); s_=d.cross(Vector((R.gauss(0,1),R.gauss(0,1),R.gauss(0,1)))).normalized(); L=R.uniform(.22,.4)
        tarjeta(m,p-d*L*.35,d,s_,L,L*.92,tuple(x*1.55 for x in verde()),(0,1,2,3))
for k in range(200):
    th=R.uniform(0,6.283); rim=rb(th)
    z=G+.1 if k<110 else R.uniform(10,17);
    r=(rim+R.uniform(-.25,.5)) if k<110 else radio_pared(th,z)-.15; o=pol(r,th,z)
    if en_zanja(o) or not lejos_camino(o,2.0): continue
    matojo(veg[cuarto(th)],o,R.uniform(.25,.8),int(R.uniform(70,170)),R.uniform(.1,1.4) if k<140 else .3)
# helecho (pieza repetida)
def helecho(n,sem):
    Rr=random.Random(sem); m=Malla(n)
    for f in range(9):
        a=f*2.4+Rr.uniform(-.3,.3); d=Vector((math.cos(a),math.sin(a),0)); s=Vector((-d.y,d.x,0)); L=Rr.uniform(.5,.95); h=Rr.uniform(.25,.6); cae=Rr.uniform(.25,.75); c=(.05,.13+.04*Rr.random(),.02)
        P_=[d*L*t+Vector((0,0,h*math.sin(t*2.2)-cae*t*t*L)) for t in [i/9 for i in range(10)]]
        for i in range(2,18):
            j_=i//2; pf_=P_[j_].lerp(P_[j_+1],(i%2)*.5); w=L*.17*math.sin(math.pi*(i/20+.08));
            for lado in(-1,1):
                p=pf_; q=p+s*lado*w+d*w*.45+Vector((0,0,-w*.25)); m.cara([p-d*.014,p+d*.014,q+d*.006,q-d*.003],'hoja',col=[c,c,tuple(x*1.5 for x in c),tuple(x*1.2 for x in c)])
        m.tubo([P_[0],P_[3],P_[6],P_[9]],.006,'hoja',3,False,col=(.06,.09,.02))
    return m.objeto()
PIEZAS=[helecho('helecho_cen_a',1),helecho('helecho_cen_b',2)]
# ---------------------------------------------------------------- arriba: camino, palapa, vestuarios...
I={}
def pon(n,p,g=None,e=1.0): I.setdefault(n,[]).append([round(p[0],2),round(p[1],2),round(p[2],2),round(R.uniform(0,6.28) if g is None else g,3),round(e,3)])
for k in range(330):   # helechos en borde, paredes altas y repisas
    th=R.uniform(0,6.283); rim=rb(th)
    if k<130: r=rim+R.uniform(0,1.6); z=zsuelo(r,th,rim)
    else: z=R.uniform(7,17); r=radio_pared(th,z)-.12
    p=pol(r,th,z)
    if en_zanja(p) or not lejos_camino(p,1.7) or (rad(221)<th<rad(252) and 17.5<r<22): continue
    pon(R.choice(['helecho_cen_a','helecho_cen_b']),p,e=R.uniform(.5,1.3))
arr=Malla('arriba'); mue=Malla('arriba_muebles'); ASI=[]; PUE=[]; LUCES=[]
def camino(pts,ancho=1.7):
    for a,b in zip(pts,pts[1:]):
        a,b=Vector((*a,0)),Vector((*b,0)); L=(b-a).length; t=(b-a)/L; s=Vector((-t.y,t.x,0)); n=int(L/.62)
        for k in range(n):
            c=a+t*(k+.5)*L/n; div=[-ancho/2,R.uniform(-.3,.3),ancho/2]
            for u,v_ in zip(div,div[1:]):
                e=[c+t*-.27+s*(u+.03),c+t*.27+s*(u+.03+R.uniform(-.05,.05)),c+t*.27+s*(v_-.03),c+t*-.27+s*(v_-.03+R.uniform(-.05,.05))]
                e=[q+Vector((R.uniform(-.05,.05),R.uniform(-.05,.05),0)) for q in e]; losa(arr,e,G+.075,.16,'cen_losa',k,R.uniform(.82,1.08))
camino([(-6,-37.5),(-7,-31)]); camino([(-8,-25),(-6.3,-22),(-5.9,-19.4),(-7.3,-18.2)]); camino([(-10,-27.5),(-19.5,-28)],1.3); camino([(-6,-21),(-2,-18.4),(3,-17.6)],1.3)
def palo(x,y,z0,z1,r=.11,m=arr,mt='madera_puesto',ch=True):
    m.tubo([(x,y,z0),(x+R.uniform(-.02,.02),y+R.uniform(-.02,.02),(z0+z1)/2),(x,y,z1)],[r*1.1,r,r*.92],mt,9)
    if ch: col.tubo([(x,y,z0),(x,y,z1)],r,'blanco',6,False)
def palapa(cx,cy,ax,ay,h,alto):
    for sx in(-1,0,1):
        for sy in(-1,1): palo(cx+sx*(ax-.5),cy+sy*(ay-.5),G-.2,G+h+.15,.13)
    E=[(-ax,-ay),(ax,-ay),(ax,ay),(-ax,ay)]; cum=[(-ax+ay*.8,0),(ax-ay*.8,0)]
    def pt(p,t,q): return Vector((cx+p[0]+(q[0]-p[0])*t,cy+p[1]+(q[1]-p[1])*t,G+h-.15+(alto+.15)*t))
    caras=[(E[0],E[1],cum[0],cum[1]),(E[1],E[2],cum[1],cum[1]),(E[2],E[3],cum[1],cum[0]),(E[3],E[0],cum[0],cum[0])]
    for a,b,ca,cb in caras:
        capas=9; n=int(math.dist(a,b)/.16)
        for k in range(capas):
            t0=k/capas; t1=min(1,(k+1.5)/capas)
            for j in range(n):
                u0,u1=j/n,(j+1)/n
                q=lambda u,t: pt(a,t,ca).lerp(pt(b,t,cb),u)
                j1,j2=R.uniform(-.06,.035),R.uniform(-.06,.035)
                arr.cara([q(u0,t0)+Vector((0,0,j1+.07)),q(u1,t0)+Vector((0,0,j2+.07)),q(u1,t1)+Vector((0,0,0)),q(u0,t1)],'paja')
            arr.cara([pt(a,t1,ca)+Vector((0,0,-.1)),pt(b,t1,cb)+Vector((0,0,-.1)),pt(b,t0,cb)+Vector((0,0,-.08)),pt(a,t0,ca)+Vector((0,0,-.08))],'paja')
        va=pt(a,0,ca); vb=pt(b,0,cb); viga_=[va+Vector((0,0,.0)),vb]
        arr.tubo(viga_,.08,'madera_oscura',7)
        for j in range(0,n,2): u=(j+.5)/n; arr.tubo([va.lerp(vb,u),pt(a,.98,ca).lerp(pt(b,.98,cb),u)-Vector((0,0,.12))],.028,'madera_puesto',5,False) if j%6==0 else None
    for c in cum: pass
    arr.tubo([Vector((cx+cum[0][0],cy,G+h+alto+.08)),Vector((cx+cum[1][0],cy,G+h+alto+.08))],.17,'paja',8)
    col.caja((cx-ax,cy-ay,G+h),(cx+ax,cy+ay,G+h+alto),'blanco')
palapa(-9.8,-31.5,3.9,2.9,2.7,1.9)
# mostrador (mira al camino, al este)
def mostrador(x,y,largo):
    for k in range(int(largo/.16)): mue.caja((x-.28,y-largo/2+k*.16+.004,G),(x+.28,y-largo/2+k*.16+.152,G+1.02+R.uniform(-.008,0)),'madera_puesto',bisel=.008)
    mue.caja((x-.4,y-largo/2-.1,G+1.02),(x+.45,y+largo/2+.1,G+1.09),'madera',bisel=.012); col.caja((x-.35,y-largo/2,G),(x+.4,y+largo/2,G+1.1),'blanco')
    mue.caja((x-.12,y-.6,G+1.09),(x+.2,y-.25,G+1.13),'plastico_negro',bisel=.008); mue.caja((x-.05,y+.3,G+1.09),(x+.18,y+.65,G+1.28),'pint_turquesa',bisel=.02)
    for i in range(5): mue.tubo([(x+.1,y+.85+i*.12,G+1.09),(x+.1,y+.85+i*.12,G+1.3)],.034,['pint_rojo','pint_ocre','pint_verde','pint_crema','pint_azul'][i],10)
mostrador(-9.6,-31.6,2.6)
for i in range(3):   # estante con toallas detras
    z=G+.45+i*.5; mue.caja((-12.55,-33.2,z),(-12.1,-30.0,z+.05),'madera_oscura',bisel=.008)
    for k in range(9):
        for j in range(R.randint(1,3)): mue.caja((-12.5,-33.1+k*.34,z+.05+j*.09),(-12.15,-33.1+k*.34+.28,z+.05+j*.09+.085),['toalla','sabana','toalla_granate'][(k+i)%3],bisel=.03)
for y in(-33.25,-29.95): palo(-12.32,y,G,G+1.6,.045,mue,'madera_oscura',False)
col.caja((-12.6,-33.3,G),(-12.05,-29.9,G+1.6),'blanco'); PUE.append([-10.7,-31.6,G,-1.57,'quieto'])
def banco(x,y,g,z=G):
    M=Matrix.Translation((x,y,z))@Matrix.Rotation(g,4,'Z')
    for k in range(3): mue.caja((-.95,-.22+k*.16,.42+R.uniform(-.006,.006)),(.95,-.08+k*.16,.47),'madera_puesto',M,.012)
    for sx in(-.78,.78):
        mue.caja((sx-.05,-.2,0),(sx+.05,.22,.42),'madera_oscura',M,.008);
        mue.caja((sx-.04,.2,.42),(sx+.04,.26,.92),'madera_oscura',M,.008)
    for k in range(2): mue.caja((-.95,.215,.6+k*.18),(.95,.245,.73+k*.18),'madera_puesto',M,.008)
    col.caja((-.95,-.22,0),(.95,.26,.45),'blanco',M); p=M@Vector((-.4,0,.47)); ASI.append([round(p.x,2),round(p.y,2),round(p.z,2),round(g+math.pi,3),'sentado'])
banco(-4.2,-27,-1.57); banco(-4.2,-23.5,-1.57); banco(-13.5,-22.5,0); banco(4.5,-19.6,3.14); banco(-20.5,-25.2,0)
PUE+=[[-4.25,-27.4,G+.47,-1.57,'sentado'],[-13.9,-22.55,G+.47,3.14,'sentado']]
def cartel(x,y,z,g,texto,tam=.26,ancho=None,postes=True):
    cu=bpy.data.curves.new('t','FONT'); cu.body=texto; cu.size=tam; cu.align_x='CENTER'; cu.align_y='CENTER'; o=bpy.data.objects.new('t',cu); bpy.context.scene.collection.objects.link(o)
    me=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
    xs=[v.co.x for v in me.vertices]; ys=[v.co.y for v in me.vertices]; w=ancho or (max(xs)-min(xs))+.3; h=(max(ys)-min(ys))+.24
    M=Matrix.Translation((x,y,z))@Matrix.Rotation(g,4,'Z'); mue.caja((-w/2,-.02,-h/2),(w/2,.04,h/2),'madera_oscura',M,.012)
    mue.malla([(v.co.x,-.026,v.co.y) for v in me.vertices],[list(p.vertices) for p in me.polygons],'pint_crema',suave=False,M=M)
    if postes:
        for sx in(-w/2+.1,w/2-.1): p=M@Vector((sx,.05,0)); palo(p.x,p.y,G-.1,z+h/2,.045,mue,'madera_oscura',False)
    bpy.data.meshes.remove(me)
cartel(-1.5,-38.5,G+2.1,0,'CENOTE',.62); cartel(-6.7,-28.45,G+2.42,0,'ENTRADA',.34,postes=False); cartel(-4.4,-19.6,G+1.35,.5,'Bajada al agua',.2); cartel(-14.2,-22.0,G+1.9,0,'Chalecos',.22); cartel(-20.2,-19.2,G+2.1,0,'Dúchate antes de bajar',.17); cartel(3.2,-16.4,G+1.2,0,'No saltes desde arriba',.17)
# chalecos colgados
def chaleco(x,y,z,g,mt='cen_chaleco'):
    M=Matrix.Translation((x,y,z))@Matrix.Rotation(g+R.uniform(-.12,.12),4,'Z')
    mue.caja((-.22,.02,-.55),(.22,.09,0),mt,M,.028)
    for s_ in(-1,1):
        mue.caja((s_*.04,-.08,-.54),(s_*.21,-.02,-.2),mt,M,.026); mue.caja((s_*.09,-.07,-.2),(s_*.2,.05,.04),mt,M,.025)
    for k in(-.42,-.28): mue.caja((-.225,-.092,k),(.225,-.078,k+.035),'plastico_negro',M)
    mue.tubo([M@Vector((0,.03,.02)),M@Vector((0,.03,.16))],.008,'metal_negro',5,False)
for fila,(y,z) in enumerate(((-21.6,G+1.55),(-22.0,G+.9))):
    mue.tubo([(-16.3,y,z+.16),(-12.1,y,z+.16)],.035,'madera_oscura',8)
    for k in range(9): chaleco(-16+k*.47,y,z,0,'cen_chaleco' if (k+fila)%7 else 'pint_azul')
for x in(-16.35,-12.05):
    for y in(-21.6,-22.0): palo(x,y,G-.1,G+1.8,.06,mue,'madera_oscura',False)
col.caja((-16.4,-22.1,G),(-12,-21.5,G+1.8),'blanco')
# taquillas de madera
def taquillas(x,y,g,n,h=3):
    M=Matrix.Translation((x,y,G))@Matrix.Rotation(g,4,'Z'); an=.42
    mue.caja((0,0,.05),(n*an+.04,.45,.1+h*.5),'madera_oscura',M,.01); mue.caja((-.06,-.06,.1+h*.5),(n*an+.1,.52,.16+h*.5),'madera',M,.015)
    for i in range(n):
        for j in range(h):
            x0=i*an+.035; z0=.12+j*.5; mue.caja((x0,-.022,z0),(x0+an-.028,.004,z0+.47),'madera_puesto',M,.007)
            mue.caja((x0+an-.11,-.045,z0+.22),(x0+an-.07,-.022,z0+.28),'laton',M,.004)
            for k in range(3): mue.caja((x0+.08,-.026,z0+.36+k*.028),(x0+an-.14,-.02,z0+.372+k*.028),'plastico_negro',M)
    col.caja((0,0,0),(n*an+.04,.45,.16+h*.5),'blanco',M)
taquillas(-16.5,-33.9,0,9)
# vestuarios: dos cabinas de mamposteria pintada con tejado de palma
INTER=[]; PUERTAS=[]
def muro_c(a,b,z0,z1,mt='va_hueso',g=.18,M=None):
    mue.caja((a[0],a[1],z0),(b[0],b[1],z1),mt,bisel=.015); col.caja((a[0],a[1],z0),(b[0],b[1],z1),'blanco')
VX,VY=-25.0,-28.5
x0,x1,y0,y1=VX-2.4,VX+2.4,VY-3.6,VY+3.6
mue.caja((x0,y0,G-.05),(x1,y1,G+.09),'cen_losa',bisel=.02); col.caja((x0,y0,G-.2),(x1,y1,G+.08),'blanco')
muro_c((x0,y0),(x0+.18,y1),G,G+2.7); muro_c((x0,y0),(x1,y0+.18),G,G+2.7); muro_c((x0,y1-.18),(x1,y1),G,G+2.7); muro_c((x0,VY-.09),(x1,VY+.09),G,G+2.5)
for yc in(VY-1.8,VY+1.8):
    ya,yb=(y0,VY) if yc<VY else (VY,y1)
    muro_c((x1-.18,ya),(x1,yc-.62),G,G+2.7); muro_c((x1-.18,yc+.62),(x1,yb),G,G+2.7); muro_c((x1-.18,yc-.62),(x1,yc+.62),G+2.4,G+2.7)
    for s_ in(-1,1): mue.caja((x1-.2,yc+s_*.62-.05,G),(x1+.03,yc+s_*.62+.05,G+2.45),'madera_oscura',bisel=.008)
    mue.caja((x1-.2,yc-.67,G+2.4),(x1+.03,yc+.67,G+2.5),'madera_oscura',bisel=.008)
    PUERTAS.append(dict(p=[x1-.09,yc,G+.08],g=1.571,w=1.14,h=2.3,m='madera_oscura'))
    for k in range(3): mue.caja((x0+.22,yc-1.1+k*.0,G+.45),(x0+.7,yc+1.1,G+.5),'madera_puesto',bisel=.012) if k==0 else None
    for s_ in(-1,1): mue.caja((x0+.25,yc+s_*.9-.04,G+.08),(x0+.65,yc+s_*.9+.04,G+.45),'madera_oscura')
    for k in range(5): mue.tubo([(x0+.18,yc-.8+k*.4,G+1.65),(x0+.28,yc-.8+k*.4,G+1.68)],.014,'metal_negro',6)
    INTER.append(dict(n='vestuario'+('1' if yc<VY else '2'),caja=[x0+.25,ya+.25,G+.15,x1-.25,yb-.25,G+2.6],paso=.6))
    LUCES.append([VX,yc,G+2.5,1,.85,.62,45,.1]); mue.tubo([(VX,yc,G+2.56),(VX,yc,G+2.68)],.09,'luz_calida',10)
mue.caja((x0-.02,y0-.02,G+2.7),(x1+.02,y1+.02,G+2.84),'madera_oscura',bisel=.02); col.caja((x0,y0,G+2.7),(x1,y1,G+2.9),'blanco')
for s_ in(-1,1):
    for k in range(5):
        t0,t1=k/5,(k+1.4)/5; n=50
        for j in range(n):
            u0,u1=y0-.5+(y1-y0+1)*j/n,y0-.5+(y1-y0+1)*(j+1)/n
            f=lambda u,t: Vector((VX+s_*3.2*(1-min(1,t)),u,G+2.75+1.3*min(1,t)))
            q=[f(u0,t0)+Vector((0,0,.07+R.uniform(-.04,.02))),f(u1,t0)+Vector((0,0,.07+R.uniform(-.04,.02))),f(u1,t1),f(u0,t1)]; arr.cara(q if s_>0 else q[::-1],'paja')
for y in(y0-.45,y1+.45): arr.cara([(VX-3.0,y,G+2.82),(VX+3.0,y,G+2.82),(VX,y,G+4.0)],'paja') if y<VY else arr.cara([(VX+3.0,y,G+2.82),(VX-3.0,y,G+2.82),(VX,y,G+4.0)],'paja')
arr.tubo([(VX,y0-.5,G+4.1),(VX,y1+.5,G+4.1)],.14,'paja',8)
cartel(x1+.07,VY,G+2.0,1.571,'Vestuarios',.2,postes=False)
# duchas al aire libre
mue.caja((-23,-21.6,G-.05),(-18,-19.6,G+.07),'cen_losa',bisel=.02); col.caja((-23,-21.6,G-.2),(-18,-19.6,G+.06),'blanco')
for k in range(int(5/.13)):
    x=-23+k*.13; mue.tubo([(x,-19.5,G),(x+R.uniform(-.01,.01),-19.5,G+1.9+R.uniform(-.05,.05))],.05,'madera_puesto',6)
col.caja((-23,-19.58,G),(-18,-19.42,G+1.9),'blanco')
for z in(.5,1.5): mue.caja((-23.02,-19.57,G+z),(-18,-19.52,G+z+.08),'madera_oscura')
for x in(-22,-20.5,-19):
    mue.tubo([(x,-19.62,G+.1),(x,-19.62,G+2.15),(x,-19.75,G+2.28),(x,-20.0,G+2.25)],.022,'acero',8); mue.tubo([(x,-20,G+2.26),(x,-20,G+2.19)],[.03,.085],'acero',14); mue.tubo([(x,-19.66,G+1.1),(x,-19.72,G+1.1)],.045,'acero',10)
PUE.append([-20.5,-20.4,G+.07,3.14,'quieto'])
# barandilla de troncos alrededor de la boca y de la zanja
pts=[]
for k in range(97):
    th=2*math.pi*k/96; pts.append(pol(rb(th%6.283)+2.3+.35*nz(math.cos(th)*4,math.sin(th)*4,0,1,160),th,G+.02))
def valla(P_,choca=True):
    for a,b in zip(P_,P_[1:]):
        m_=(a+b)/2; th=math.atan2(m_.y,m_.x)%6.283
        if any(abs((math.degrees(th)-g+180)%360-180)<3.0 for g,_ in ALAMOS):
            if choca: col.cara([a,b,b+Vector((0,0,1.25)),a+Vector((0,0,1.25))],'blanco')
            continue
        palo(a.x,a.y,G-.2,G+1.02,.062,arr,'madera_puesto',False)
        for z in(.55,.95): arr.tubo([a+Vector((0,0,z+R.uniform(-.04,.04))),(a+b)/2+Vector((0,0,z-.03)),b+Vector((0,0,z+R.uniform(-.04,.04)))],.04,'madera_puesto',7,False)
        if choca: col.cara([a,b,b+Vector((0,0,1.25)),a+Vector((0,0,1.25))],'blanco')
valla(pts)
for r in(18.62,20.62):
    valla([pol(r,rad(g),G+.03) for g in serie(247,224.5,2.4)])
valla([pol(18.62,rad(224.5),G+.03),pol(19.6,rad(224.2),G+.03),pol(20.62,rad(224.5),G+.03)])
# farolillos
def farol(p,w=28,cuelga=.3):
    mue.tubo([p+Vector((0,0,cuelga)),p+Vector((0,0,.16))],.008,'metal_negro',5,False)
    mue.tubo([p+Vector((0,0,.17)),p+Vector((0,0,.12))],[.03,.11],'metal_negro',8); mue.tubo([p+Vector((0,0,-.13)),p+Vector((0,0,-.17))],[.085,.05],'metal_negro',8)
    mue.tubo([p+Vector((0,0,-.13)),p+Vector((0,0,0)),p+Vector((0,0,.12))],[.06,.085,.06],'luz_calida',10,False)
    for k in range(6): a=k*math.pi/3; d=Vector((math.cos(a)*.095,math.sin(a)*.095,0)); mue.tubo([p+d*.85+Vector((0,0,-.14)),p+d*1.02,p+d*.85+Vector((0,0,.13))],.006,'metal_negro',4,False)
    LUCES.append([round(p.x,2),round(p.y,2),round(p.z,2),1.0,.62,.28,w,.09])
u=6.4; k=0
while u<U_BOCA-.3:
    p,s=camino_en(u); farol(Vector((p.x,p.y,rampa(min(u,U_ARCO))+1.95))+s*(.7 if k%2 else -.7),34,.45); u+=2.3; k+=1
for g in(178,163,134,104):
    th=rad(g); z=zg(g)+1.9; r=radio_pared(th,z)-.22; farol(pol(r,th,z),22)
for g in(185,193):     # dos faroles en la pared del balcon
    th=rad(g); farol(pol(radio_pared(th,11.7)-.4,th,11.7),170,.4)
LUCES.append([round(pol(15.6,rad(188),12.8).x,2),round(pol(15.6,rad(188),12.8).y,2),12.8,1.0,.86,.66,420,.8])
# aparcamiento: troncos tumbados de tope, rocas y un puesto de bebidas
for k in range(7):
    x=-19+k*5.0
    if -10<x<-2: continue
    arr.tubo([(x-1.6,-41.6+R.uniform(-.2,.2),G+.18),(x+1.6,-41.6+R.uniform(-.2,.2),G+.18)],.17,'cen_raiz',10); col.caja((x-1.6,-41.8,G),(x+1.6,-41.4,G+.33),'blanco')
for i in range(45):
    x,y=R.uniform(-32,16),R.uniform(-55,-17)
    bulto(det,(x,y,G),R.uniform(.05,.16),R.uniform(.05,.16),.07,i*5.5,'cen_roca_a',1,.4,R.uniform(0,6))
palapa(3.5,-27.5,2.2,1.9,2.5,1.3); mostrador(4.4,-27.5,2.0); cartel(5.3,-26.0,G+1.5,1.571,'Aguas frescas',.2); PUE.append([3.4,-27.5,G,1.57,'quieto'])
def silla_mesa(x,y):
    mue.tubo([(x,y,G),(x,y,G+.72)],.05,'madera_oscura',10); mue.tubo([(x,y,G+.72),(x,y,G+.77)],.45,'madera_puesto',24); col.tubo([(x,y,G),(x,y,G+.77)],.3,'blanco',8)
    for a in(0,2.1,4.2):
        sx,sy=x+math.cos(a)*.72,y+math.sin(a)*.72; mue.tubo([(sx,sy,G+.44),(sx,sy,G+.49)],.2,'madera',18)
        for d in((-.12,-.12),(.12,-.12),(.12,.12),(-.12,.12)): mue.tubo([(sx+d[0]*1.2,sy+d[1]*1.2,G),(sx+d[0]*.8,sy+d[1]*.8,G+.44)],.022,'madera_oscura',6)
for x,y in((9,-25),(9.5,-29.5),(8,-21.5)): silla_mesa(x,y)
# flotadores, cuerda para agarrarse y boyas
agua_=Malla('cosas_agua')
def aro(c,R_,r,mt):
    n=26; pts=[c+Vector((math.cos(2*math.pi*i/n)*R_,math.sin(2*math.pi*i/n)*R_,0)) for i in range(n+1)]; agua_.tubo(pts,r,mt,12,False)
for g,d_,mt in ((84,6.5,'cen_flota'),(66,7.5,'pint_turquesa'),(101,5.8,'pint_rojo'),(55,10,'cen_flota')):
    aro(pol(24-d_,rad(g),.05),.42,.14,mt)
for k,(g,mt) in enumerate(((73,'plastico_negro'),)):
    for j in range(4): aro(pol(MRA+1.2,rad(g),ZM+.12+j*.22),.4,.11,['cen_flota','pint_turquesa','pint_rojo','cen_flota'][j]) if False else None
A_=pol(MRA,rad(86),.04); B_=pol(rb(rad(262))*0+19.8,rad(262),.04)
pts=[A_+Vector((0,0,ZM-.04))]+[A_.lerp(B_,i/40)+Vector((math.sin(i*.35)*.35,0,-.03+.03*math.sin(i*1.3))) for i in range(1,40)]+[B_+Vector((0,0,.3))]
agua_.tubo(pts,.025,'cuerda',6,False)
for i in range(3,39,3):
    p=pts[i]; agua_.tubo([p+Vector((0,-.14,0)),p+Vector((0,-.07,0)),p+Vector((0,.07,0)),p+Vector((0,.14,0))],[.04,.11,.11,.04],'cen_flota' if i%2 else 'pint_crema',10)
for k in range(14): chaleco(*pol(MRZ-.22,rad(87-k*1.05),ZM+.95),rad(87-k*1.05)-math.pi/2) if k<9 else None
mue.tubo([pol(MRZ-.22,rad(g),ZM+1.12) for g in(88,85,82,78)],.03,'madera_oscura',8,False)
PUE+=[[*[round(v,2) for v in pol(MRA+.35,rad(84),ZM)],round(rad(84)+1.57,3),'sentado'],[*[round(v,2) for v in pol(MRA+1.6,rad(76),ZM)],3.1,'saludar']]
p=pp(146,-2.2,6.0); PUE.append([round(p.x,2),round(p.y,2),6.0,round(rad(147)+1.57,3),'quieto'])
for g in(53,60): p=pol(radio_pared(rad(g),.4)-2.6,rad(g),.36); ASI.append([round(p.x,2),round(p.y,2),round(p.z,2),round(rad(g)+1.57,3),'sentado'])
# rebote del agua iluminada: luz suave que sube hacia la boveda
for g,d_,z,w,c in ((90,10,2.0,620,(1,.93,.78)),(40,11,2.5,420,(.85,.95,.9)),(140,12,2.5,330,(.85,.95,.9)),(0,13,3,260,(.6,.85,.9)),(200,13,3,260,(.6,.85,.9)),(270,12,3,380,(.7,.88,.9)),(320,13,4,240,(.75,.9,.88))):
    p=pol(d_,rad(g),z); LUCES.append([round(p.x,2),round(p.y,2),z,*c,w,2.5])
for g in range(15,360,40):      # paredes: luz calida rasante, arriba y abajo
    for z,w in((3.0,150),(10.0,190)):
        g_=g+(20 if z>5 else 0); p=pol(radio_pared(rad(g_),z)-3.2,rad(g_),z); LUCES.append([round(p.x,2),round(p.y,2),z,1.0,.94,.85,w*2.7,1.2])
for d_,g_,z,w in((15.0,86,3.6,520),(19.5,68,2.6,220),(19.0,108,3.2,220)):   # sobre el muelle, que no quede negro
    p=pol(d_,rad(g_),z); LUCES.append([round(p.x,2),round(p.y,2),z,1.0,.92,.80,w,.8])
LUCES.append([0,3,13,1.0,.95,.85,1400,5.0])   # rebote de la boca
LUCES.append([0,6,4,.62,.9,.88,700,4.0])      # reflejo del agua al sol
p=pol(0,0,-3); LUCES.append([0,0,-2.5,.35,.8,.85,160,2.0])
# ---------------------------------------------------------------- suelo de arriba: piedrecillas, hojarasca y matas sueltas
suel=Malla('suelo_menudo')
for k in range(2600):
    x,y=R.uniform(-31,15),R.uniform(-54,-16.5)
    if -13<x<-6 and -35<y<-28: continue
    a=R.uniform(0,6.28); L=R.uniform(.05,.11); w=L*.42; c_=Vector((x,y,G+.04+R.random()*.012)); d=Vector((math.cos(a),math.sin(a),0)); t_=Vector((-d.y,d.x,0))
    if k%4==0: bulto(suel,c_,L*.55,L*.45,L*.3,k*.7,'cen_roca_a',1,.4,a,lambda p_,n_:(.8,.78,.72))
    else: suel.cara([c_-d*L,c_-t_*w,c_+d*L,c_+t_*w],'hoja_seca',col=[R.choice([(.30,.17,.06),(.22,.11,.04),(.33,.25,.09),(.14,.15,.05)])]*4)
for k in range(90):
    x,y=R.uniform(-31,15),R.uniform(-54,-17)
    if (-17<x<-2 and -36<y<-15) or (-23<x<-17 and -23<y<-19) or (1<x<11 and -31<y<-20): continue
    pon('cesped' if k%3 else 'graminea',(x,y,G-.03),e=R.uniform(.45,.9))
# ---------------------------------------------------------------- vegetacion de arriba
for b,e in ARB:
    pon('arbol_a',(b.x,b.y,G+2.6*e),e=1.35*e)
def libre(x,y):
    r=math.hypot(x,y); g=math.degrees(math.atan2(y,x))%360
    if r<18.5 or (218<g<254 and r<23): return False
    if -30<x<15 and -54<y<-15.5: return False
    if math.hypot(x-C2.x,y-C2.y)<3: return False
    return True
def siembra(n,sep,nombres,emin,emax,cond=libre,puestos=[]):
    k=0; t=0
    while k<n and t<n*30:
        t+=1; x,y=R.uniform(-45,49),R.uniform(-55,43)
        if not cond(x,y) or any(math.hypot(x-a,y-b)<sep for a,b in puestos): continue
        puestos.append((x,y)); pon(R.choice(nombres),(x,y,G-.05),e=R.uniform(emin,emax)); k+=1
T_=[]
siembra(70,5.0,['arbol_a','arbol_b'],.9,1.5,lambda x,y:libre(x,y) and math.hypot(x,y)>21,T_)
for x,y in ((-31,-20),(-32,-38),(16,-22),(17,-36),(-21,-47),(12,-50),(-26,-14),(13,-16)): pon(R.choice(['arbol_a','arbol_b']),(x,y,G-.05),e=R.uniform(1,1.4))
pon('ceiba',(20,-44,G-.1),e=1.1)
siembra(240,1.5,['verde_a','duna_b','verde_a','croton'],.8,1.7,libre,[])
siembra(320,.7,['graminea','lirio','graminea','cesped'],.7,1.4,lambda x,y:libre(x,y) or (math.hypot(x,y)>16.8 and math.hypot(x,y)<18.3),[])
for k in range(380):
    th=R.uniform(0,6.283); rim=rb(th); r=rim+R.uniform(.5,4.5) if k<300 else rim+R.uniform(.6,1.6); p=pol(r,th,G)
    if en_zanja(p) or (218<math.degrees(th)<254 and r>17.6) or (r>rim+2 and r<rim+2.7): continue
    pon(R.choice(['verde_a','graminea','lirio','graminea','duna_b']) if r>rim+2.5 else R.choice(['graminea','lirio','cesped']),(p.x,p.y,zsuelo(r,th,rim)-.05),e=R.uniform(.5,1.1))
for x,y in ((-30,-30),(14,-44),(-10,-55),(-28,-48),(15,-19),(-18,-17)): pon(R.choice(['coco_c','washi_b','coco_a']),(x,y,G-.05),e=1)
# ---------------------------------------------------------------- v2: cortinas de lianas (pieza repetida; el origen es el borde)
def liana(n,sem,hilos,lmin,lmax,ancho,hojas,l1=False):
    Rr=random.Random(sem); m=Malla(n)
    mazos=[(Rr.gauss(0,ancho*.55),Rr.gauss(0,ancho*.2)) for _ in range(max(3,hilos//5))]
    for i in range(hilos):
        mx,my=Rr.choice(mazos); x,y=mx+Rr.gauss(0,.13),my+Rr.gauss(0,.09); L=lmax-(lmax-lmin)*Rr.random()**1.25
        if i%5==0: L*=Rr.uniform(.35,.7)
        r=Rr.uniform(.0055,.0095)*(2.3 if i%9==0 else 1); k=Rr.uniform(.7,1.2); c=(.40*k,.35*k,.26*k) if i%3 else (.25*k,.215*k,.155*k)
        ns=max(3,int(L/(2.4 if l1 else 1.6))); dx,dy=Rr.gauss(0,.14),Rr.gauss(0,.09); junta=Rr.uniform(-.2,.75)
        pts=[]
        for j in range(ns+1):
            t=j/ns; w=min(1,t*3); q=max(0,junta)*math.sin(math.pi*min(1,t*1.15))
            pts.append(Vector((x+(mx-x)*q+dx*t+.15*w*noise.noise(Vector((i*.7,j*.45,sem))),y+(my-y)*q+dy*t+.15*w*noise.noise(Vector((sem,j*.45,i*.7))),.2-(L+.2)*t)))
        m.tubo(pts,[r*(1.15-.4*j/ns) for j in range(ns+1)],'color_mate',3,False,col=c)
        if Rr.random()<hojas:
            for j in range(int(L*(1.1 if l1 else 3))):
                t=Rr.random()**1.3; q=min(ns-1,int(t*ns)); p=pts[q].lerp(pts[q+1],t*ns-q)
                d=Vector((Rr.gauss(0,1),Rr.gauss(0,1),Rr.gauss(-.7,.6))).normalized(); s_=d.cross(Vector((Rr.gauss(0,1),Rr.gauss(0,1),.3))).normalized()*Rr.uniform(.022,.036); Lh=Rr.uniform(.10,.17); g_=(.06*k,.15*k,.028)
                m.cara([p,p+d*Lh*.45+s_,p+d*Lh,p+d*Lh*.45-s_],'hoja',col=[g_]*4)
    return m.objeto()
PIEZAS+=[liana('liana_cen_a',31,30,9.0,17.0,1.4,.34),liana('liana_cen_b',32,22,5.5,16.4,1.0,.55),liana('liana_cen_c',33,13,1.6,5.5,.9,.4)]
def colgante(n,sem,ramos,colas,l1=False):
    R.seed(sem); m=Malla(n)
    def rama(p,d,L,k):
        s_=d.cross(Vector((R.gauss(0,1),R.gauss(0,1),R.gauss(0,1)))).normalized(); tarjeta(m,p,d,s_,L,L*.95,tuple(min(1,x*k*1.6) for x in verde()),(0,1,2,3))
    for i in range(ramos):
        d=Vector((R.gauss(0,1),R.gauss(0,1),R.gauss(.15,.6))).normalized(); rama(Vector((R.gauss(0,.28),R.gauss(0,.2),R.gauss(0,.16))),d,R.uniform(.42,.72),1.7)
    for i in range(colas):
        p=Vector((R.gauss(0,.4),R.gauss(0,.2),0)); L=R.uniform(.7,2.6)
        for j in range(int(L/.32)):
            d=Vector((R.gauss(0,.45),R.gauss(0,.45),-1)).normalized(); rama(p+Vector((R.gauss(0,.07),R.gauss(0,.07),-.3*j)),d,R.uniform(.34,.54)*(1-.3*j*.32/L),1.55)
    return m.objeto()
_est=R.getstate()
PIEZAS+=[colgante('verde_colg_a',41,26,5),colgante('verde_colg_b',42,20,3),colgante('verde_colg_a_l1',41,12,2),colgante('verde_colg_b_l1',42,10,1)]
R.setstate(_est); R.seed(202)
def tang(th): return (th+math.pi/2)%6.283
# cortinas densas por tramos del borde, con claros entre ellas
for gc_,n_,an in ((18,7,7),(52,5,5),(96,9,9),(146,6,6),(203,7,6),(248,4,5),(287,9,9),(333,6,6)):
    for k in range(n_):
        th=rad(gc_+R.uniform(-an,an)); r=rb(th)-R.uniform(.1,1.1)
        pon(R.choice(['liana_cen_a','liana_cen_a','liana_cen_b']),pol(r,th,G-R.uniform(.05,.5)),tang(th),R.uniform(.82,1.0))
    for k in range(4):   # verde en el arranque de cada cortina
        th=rad(gc_+R.uniform(-an,an)); pon(R.choice(['verde_colg_a','verde_colg_b']),pol(rb(th)-R.uniform(-.1,.5),th,G-R.uniform(.1,.6)),tang(th),R.uniform(.9,1.4))
def suelto_ok(o,caida=2.6):
    return not en_zanja(o) and lejos_camino(o,1.9) and lejos_camino(o-Vector((0,0,caida)),1.9) and not (rad(221)<math.atan2(o.y,o.x)%6.283<rad(256) and math.hypot(o.x,o.y)>17.4)
def repisas(n,zmin,zmax,fn):
    k=t=0
    while k<n and t<n*60:
        t+=1; th=R.uniform(0,6.283); z=R.uniform(zmin,zmax); r=radio_pared(th,z)
        if radio_pared(th,z-.5)>r-.28: continue   # solo donde la roca de abajo sobresale
        fn(th,z,r); k+=1
# todo el borde
for k in range(260):
    th=R.uniform(0,6.283); o=pol(rb(th)-R.uniform(-.25,.35),th,G-R.uniform(0,.9))
    if suelto_ok(o): pon(R.choice(['verde_colg_a','verde_colg_b']),o,tang(th),R.uniform(.6,1.25))
def mata_pared(th,z,r):
    o=pol(r-.18,th,z)
    if not suelto_ok(o): return
    pon(R.choice(['verde_colg_a','verde_colg_b']),o,tang(th),R.uniform(.7,1.55))
    for j in range(R.randint(1,3)):
        t2=th+R.gauss(0,.035); p=pol(radio_pared(t2,z)-.14,t2,z-.05)
        if suelto_ok(p,.5): pon(R.choice(['helecho_cen_a','helecho_cen_b','helecho_cen_a','helecho_cen_b','helecho_cen_a','lirio']),p,e=R.uniform(.55,1.15))
repisas(150,.9,6.5,mata_pared)     # tercio inferior
repisas(75,6.5,12.5,mata_pared)
repisas(100,12.5,17.2,mata_pared)    # arriba
repisas(26,3,11,lambda th,z,r: pon('liana_cen_c',pol(r-.3,th,z),tang(th),R.uniform(.7,1.0)) if suelto_ok(pol(r-.3,th,z),5.5) and z>5.8 else None)
# estalactitas bajo la visera y en las oquedades
for k in range(150):
    th=rad(R.choice([R.uniform(268,340),R.uniform(268,340),R.uniform(20,54)])); z=R.uniform(12.4,14.6); o=pol(radio_pared(th,z)+R.uniform(.05,.9),th,z+.25)
    L=R.uniform(.5,1.5) if k%9 else R.uniform(2.2,3.6)
    if lejos_camino(o+Vector((0,0,-L)),2.0): gota(est[int(th%(2*math.pi)/1.571)%4],o,L,L*R.uniform(.09,.15)+.04,3000+k)
# ---------------------------------------------------------------- exportar
os.makedirs(RAIZ+'/web/glb/nuevo_cenote',exist_ok=True)
OB+=[m.objeto() for m in [tun,esc,mad,cue,fon,det,suel,tron,*est,*veg,*rai,arr,mue,agua_] if m.f]+PIEZAS
for o in OB:
    k=next((v for n,v in(('roca_estalactitas',.48),('roca_detalle',.5),('roca_fondo',.5),('roca_poza',.55),('roca_chimenea',.6),('raices',.55),('arriba_muebles',.6),('suelo_menudo',.55),('cuerdas',.65),('arriba',.8)) if o.name.startswith(n)),None)
    if k and o not in PIEZAS: md=o.modifiers.new('menos','DECIMATE'); md.ratio=k
exporta(OB,RAIZ+'/web/glb/nuevo_cenote/cenote.glb')
for p in [c for c in ()]: pass
choques_inst(col,{k:v for k,v in I.items() if k in('arbol_a','arbol_b','ceiba','coco_a','coco_c','washi_b') },None) if False else None
for n_ in('arbol_a','arbol_b','ceiba'):
    for x,y,z,g,e in I.get(n_,[]):
        if z<G+1: col.tubo([(x,y,G-.3),(x,y,G+3)],CILINDROS.get(n_,.25)*e,'blanco',6,False)
exporta([col.objeto()],RAIZ+'/web/glb/nuevo_cenote/cenote_col.glb',export_normals=False,export_texcoords=False,export_materials='NONE')
# ---------------------------------------------------------------- datos
agua=[]
def rw(g): return radio_pared(rad(g),0)+.75
gm=math.degrees(TU_TH); side=Vector((-TU_D.y,TU_D.x,0))
for i in range(97):
    g=gm+4.4+(360-8.8)*i/96; p=pol(rw(g),rad(g),0); agua.append([round(p.x,2),round(p.y,2)])
q=TU_D*29-side*1.75; agua.append([round(q.x,2),round(q.y,2)])
a0=math.atan2(-side.y,-side.x); ini_=math.atan2(q.y-C2.y,q.x-C2.x); fin_=math.atan2((TU_D*29+side*1.75).y-C2.y,(TU_D*29+side*1.75).x-C2.x)
d_=(fin_-ini_)%(2*math.pi)
for i in range(1,28):
    a=ini_+d_*i/28; agua.append([round(C2.x+6.6*math.cos(a),2),round(C2.y+6.6*math.sin(a),2)])
q=TU_D*29+side*1.75; agua.append([round(q.x,2),round(q.y,2)])
P3=lambda p:[round(v,2) for v in p]
sitios=[[-6,-33,G,'Entrada del cenote',5],[-24,-28,G,'Vestuarios',4],[3,-16,G,'La boca',5],[*P3(pol(TR,TH0-.1,G)),'Bajada de la cueva',3],[*P3(pol(18.6,rad(186),Z_BAL)),'El balcón',3],[*P3(pp(146,-1.5,6)),'Salto de 6 metros',2.5],[*P3(pp(116,-1.5,3)),'Salto de 3 metros',2.5],[*P3(pol(19,rad(84),ZM)),'Muelle del cenote',5],[*P3(C2),'Poza escondida',5]]
D=dict(nombre='El cenote',inicio=[-2.2,-41.5,G+.05,.5],
 amb=dict(hora=12.4,norte=0,sol=[45,180],niebla=.00025,bosque=dict(poli=[list(v) for v in BOS],z=G-.2,n=1000,esc=1.3,m='cen_suelo'),luz=dict(caja=[-44,-54,-11,46,42,G+5],paso=[2.6,2.6,2.0])),
 inst=I,agua=[dict(id='cenote',t='cenote',h=0.0,f=-10.7,p=[dict(e=agua,i=[])])],
 interiores=INTER+[dict(n='tunel',caja=[-20.6,-20.6,Z_BAL+.2,-6,-1,17.3],paso=.8),dict(n='cueva',caja=[-23.5,-23.5,-9.5,23.5,23.5,16.8],paso=1.25),dict(n='poza',caja=[C2.x-5,C2.y-5,-5.5,C2.x+5,C2.y+5,5],paso=1.0)],
 luces=LUCES,puertas=PUERTAS,asientos=ASI,gente=dict(puestos=PUE,rutas=[[[-6,-39,G+.08],[-7,-31,G+.08],[-8,-25,G+.08],[-6,-21,G+.08],[-2,-18.4,G+.08]]]),
 veh=[['furgoneta',-17,-46.5,G,1.62],['coche',-11.8,-46.2,G,1.55],['coche',1.5,-46.8,G,1.5],['buggy',6.8,-45.5,G,1.75],['bici',-1.2,-40.3,G,.4],['bici',-.2,-40.5,G,.5]],
 sitios=sitios,mapa=dict(caja=[-46,-56,48,44]),saltos=SALTOS,suelo_agua=True,
 animales=dict(iguana=[[5.5,-15.6,G+.1,2.2],[-18,8,G+.15,.5]],mariposa=[[3,-18,G+1.2],[-14,-20,G+1.4],[4,14,G-6],[-5,17,4]],
  peces=[dict(t='pez_a',n=45,caja=[-14,4,-4,6,19,-.6]),dict(t='pez_b',n=35,caja=[-6,-12,-7,14,6,-1.5]),dict(t='pez_c',n=30,caja=[-18,-6,-6,-4,10,-1]),dict(t='pez_b',n=14,caja=[C2.x-4,C2.y-4,-4.5,C2.x+4,C2.y+4,-1])]),
 rayos=[[1.5,5,G+1,-1,.28,.9],[-3.5,8,G,0,.14,.5],[5,8.5,G,0,.1,.34],[round(C2.x,2),round(C2.y,2),G,-4,.45,.8]])
json.dump(D,open(RAIZ+'/web/glb/nuevo_cenote/cenote.json','w',encoding='utf8'),separators=(',',':'),ensure_ascii=False)
for o in OB:
    t_=sum(len(p.vertices)-2 for p in o.data.polygons)
    if t_>9000: print('interiores obj',o.name,t_)
print('interiores',len(D['interiores']),'luces',len(LUCES),'copias',{k:len(v) for k,v in I.items()},'saltos',SALTOS)
tri=sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in OB); print('GLB fijos tri',tri,'objetos',len(OB))
# ---------------------------------------------------------------- recorrido de prueba (coordenadas de Blender)
def q3(p): return [round(p.x,2),round(p.y,2),round(p.z,2)]
RUTA=[[-4,-33,G],[-5,-27,G],[-7,-24,G],[-5.9,-21,G],[-5.9,-19.3,G],[-7.3,-18.2,G]]
RUTA+=[q3(Vector((camino_en(u)[0].x,camino_en(u)[0].y,rampa(min(u,U_ARCO))))) for u in [i*.9 for i in range(1,int(U_BOCA/.9))]]
RUTA+=[q3(pol(16.4,rad(182),Z_BAL)),q3(pol(min(rp(181)-.2,16.6),rad(181),Z_BAL))]
RUTA+=[q3(pp(g,0)) for g in serie(177,88,2.5)]+[q3(pol(rp(96)-1.5,rad(84),ZM))]
json.dump(dict(ruta=RUTA,muelle=q3(pol(MRA+.3,rad(86),ZM)),poza=q3(C2),tun=[q3(TU_D*18+Vector((0,0,TU_Z))),q3(TU_D*23+Vector((0,0,TU_Z))),q3(TU_D*29+Vector((0,0,TU_Z))),q3(C2+Vector((0,0,TU_Z)))]),open(RAIZ+'/_obra/cenote_prueba/cenote_ruta.json','w'))
