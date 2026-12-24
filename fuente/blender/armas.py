"""Armas y equipo de policia del videojuego, por codigo. Accesorios genericos, solo aspecto exterior, sin marcas ni letras.
   blender -b --factory-startup -P blender/armas.py [-- --fotos] [--solo=pistola,bate] [--tmp=carpeta]
   Armas: origen en el puno de la mano derecha; canon o punta hacia -Y (bate, machete y remo: punta hacia +Z).
   Vacios <arma>_boca (punta del canon) y <arma>_mano (apoyo de la mano izquierda).
   Cajas y botiquin: origen en el suelo, frente hacia -Y."""
import sys,os,math,random,json
AQUI=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,AQUI)
import comun
from comun import *
from muebles import torno,piel,curva,seccion,barrido,normales,tris,T
from mathutils import noise
PI=math.pi; CAPT=os.path.join(comun.RAIZ,'_capturas')
def V3(*a): return Vector(a)
def lin(c): return tuple((x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for x in c)

NUEVOS={'arma_metal':{"t":"","c":[0.17,0.18,0.195],"r":0.34,"me":0.85},
 'arma_canto':{"t":"","c":[0.34,0.345,0.36],"r":0.30,"me":1},
 'arma_acero':{"t":"","c":[0.46,0.47,0.48],"r":0.38,"me":1},
 'arma_nogal':{"t":"wood_floor","m":2,"c":[0.40,0.22,0.11],"r":0.55,"n":0.5,"w":1},
 'arma_fresno':{"t":"wood_floor","m":2,"c":[0.72,0.53,0.32],"r":0.6,"n":0.5,"w":1},
 'arma_cinta':{"t":"rough_linen","m":0.12,"c":[0.07,0.07,0.075],"r":0.9,"n":0.8,"w":1},
 'arma_naranja':{"t":"","c":[0.90,0.36,0.05],"r":0.36},
 'arma_verde':{"t":"","c":[0.22,0.28,0.17],"r":0.55,"me":0.15},
 'arma_verde_canto':{"t":"","c":[0.36,0.39,0.30],"r":0.4,"me":0.5},
 'policia_tela':{"t":"rough_linen","m":0.25,"c":[0.055,0.085,0.175],"r":0.9,"n":0.6,"w":1},
 'policia_cincha':{"t":"rough_linen","m":0.12,"c":[0.03,0.045,0.095],"r":0.85,"n":1,"w":1},
 'luz_roja':{"t":"","c":[0.75,0.04,0.03],"r":0.12,"e":[0.55,0.015,0.01]},
 'luz_azul':{"t":"","c":[0.04,0.14,0.8],"r":0.12,"e":[0.01,0.07,0.6]}}
def pon_materiales():
    """Anade al final de mats.json los que falten, sin tocar lo demas."""
    ruta=os.path.join(comun.RAIZ,'web','datos','mats.json'); txt=open(ruta,encoding='utf8').read(); ya=json.loads(txt)
    falta=[' "%s":%s'%(k,json.dumps(v,separators=(',',':'))) for k,v in NUEVOS.items() if k not in ya]
    if falta:
        i=txt.rstrip().rfind('}'); nuevo=txt[:i].rstrip()+',\n'+',\n'.join(falta)+'\n}\n'; json.loads(nuevo); open(ruta,'w',encoding='utf8',newline='').write(nuevo)
        print('MATERIALES anadidos',len(falta))
    MATS.clear(); MATS.update(json.load(open(ruta,encoding='utf8')))

# ---------------------------------------------------------------- primitivas
def loft(s,anillos,m,tapa0=True,tapa1=True,mats=None,suave=True,col=None,M=None):
    """Une anillos cerrados (mismo numero de puntos) y orienta las caras hacia fuera. mats(banda,lado)->material."""
    An=[[(M@Vector(p)) if M else Vector(p) for p in R] for R in anillos]; n=len(An[0])
    vol=0
    tapas=[An[0][::-1],An[-1]]
    caras=[[An[i][k],An[i][(k+1)%n],An[i+1][(k+1)%n],An[i+1][k]] for i in range(len(An)-1) for k in range(n)]+tapas
    o=sum((Vector(p) for R in An for p in R),Vector())/(n*len(An))
    for f in caras:
        for j in range(1,len(f)-1): vol+=(f[0]-o).dot((f[j]-o).cross(f[j+1]-o))
    if vol<0: An=[R[::-1] for R in An]
    b=len(s.v); U=[]; L=0
    for i,R in enumerate(An):
        if i: L+=sum((a-c).length for a,c in zip(R,An[i-1]))/n
        per=0; fila=[]
        for k in range(n+1):
            fila.append((per,L)); per+=(R[(k+1)%n]-R[k%n]).length
        U.append(fila); s.v+=[tuple(p) for p in R]
    for i in range(len(An)-1):
        for k in range(n):
            s.f.append((b+i*n+k,b+i*n+(k+1)%n,b+(i+1)*n+(k+1)%n,b+(i+1)*n+k)); s.m.append(s._mi(mats(i,k) if mats else m)); s.suave.append(suave)
            s.uv.append([U[i][k],U[i][k+1],U[i+1][k+1],U[i+1][k]]); s.col.append([col]*4 if col else None)
    for hacer,i,inv in((tapa0,0,True),(tapa1,len(An)-1,False)):
        if not hacer: continue
        ids=[b+i*n+k for k in range(n)]
        s.f.append(tuple(ids[::-1] if inv else ids)); s.m.append(s._mi(mats(0 if inv else len(An)-2,0) if mats else m)); s.suave.append(False); s.uv.append(None); s.col.append([col]*n if col else None)
    if col: s.usa_col=True
def prisma(s,pts,ancho,m,bisel=.0025,seg=2,canto=None,x0=0,M=None,desgaste=.45,semilla=1):
    """Perfil lateral [(y,z),...] extruido en X (ancho total) con los cantos redondeados. canto: material del canto gastado."""
    bm=bmesh.new(); h=ancho/2
    A=[bm.verts.new((x0-h,y,z)) for y,z in pts]; B=[bm.verts.new((x0+h,y,z)) for y,z in pts]; n=len(pts)
    bm.faces.new(A); bm.faces.new(B[::-1])
    for i in range(n): bm.faces.new((A[(i+1)%n],A[i],B[i],B[(i+1)%n]))
    bm.normal_update(); bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    nuevas=set()
    if bisel:
        bm.normal_update()
        ed=[e for e in bm.edges if len(e.link_faces)==2 and e.calc_face_angle(0)>math.radians(38)]
        nuevas=set(bmesh.ops.bevel(bm,geom=ed,offset=bisel,segments=seg,profile=.6,affect='EDGES',clamp_overlap=True)['faces'])
    bm.normal_update(); bm.verts.index_update(); base=len(s.v)
    s.v+=[tuple((M@v.co) if M else v.co) for v in bm.verts]
    for f in bm.faces:
        mm=m
        if canto and f in nuevas:
            c=f.calc_center_median()
            if noise.noise(c*30+V3(semilla,0,0))>desgaste-.55: mm=canto
        s.f.append(tuple(base+v.index for v in f.verts)); s.m.append(s._mi(mm)); s.suave.append(True); s.uv.append(None); s.col.append(None)
    bm.free()
def bloque(s,a,b,m,bisel=.003,seg=2,canto=None,M=None):
    prisma(s,[(a[1],a[2]),(b[1],a[2]),(b[1],b[2]),(a[1],b[2])],b[0]-a[0],m,min(bisel,.45*min(b[i]-a[i] for i in range(3))),seg,canto,(a[0]+b[0])/2,M)
def eje_y(y,z,x=0):
    """El eje Z local mira hacia -Y (adelante) desde (x,y,z)."""
    return Matrix.Translation((x,y,z))@Matrix.Rotation(PI/2,4,'X')
def cil(s,y0,y1,z,r,m,n=16,x=0,bisel=.0015,t0=True,t1=True):
    """Cilindro a lo largo de Y con los dos cantos matados. y0 detras, y1 delante (y1<y0)."""
    L=y0-y1
    torno(s,[(r-bisel,0),(r,bisel),(r,L-bisel),(r-bisel,L)],m,n,eje_y(y0,z,x),tapa0=t0,tapa1=t1)
def disco_x(s,x,y,z,r,h,m,n=10,sg=1):
    M=Matrix.Translation((x,y,z))@Matrix.Rotation(sg*PI/2,4,'Y')
    torno(s,[(r,0),(r,h*.6),(r*.7,h)],m,n,M,tapa0=False)
def tornillo(s,x,y,z,r=.0042,sg=1,giro=0,m='arma_acero'):
    disco_x(s,x,y,z,r,.0016,m,8,sg)
    bloque(s,(-r*.75,-r*.14,-.0006),(r*.75,r*.14,.0006),'goma',0,1,M=Matrix.Translation((x+sg*.0016,y,z))@Matrix.Rotation(giro,4,'X')@Matrix.Rotation(PI/2,4,'Y'))
def tornillos(s,x,y,z,r=.0042,giro=.5):
    for sg in(-1,1): tornillo(s,sg*x,y,z,r,sg,giro*sg)
def elipse(cx,cy,cz,a,b,n,plano='xy',e=1.0):
    R=[]
    for k in range(n):
        t=2*PI*k/n; c,sn=math.cos(t),math.sin(t); u=a*math.copysign(abs(c)**e,c); v=b*math.copysign(abs(sn)**e,sn)
        R.append((cx+u,cy+v,cz) if plano=='xy' else (cx+u,cy,cz+v) if plano=='xz' else (cx,cy+u,cz+v))
    return R
def veta(s,desde,largo='y',u0=.91,v0=.70):
    """UV de madera dentro de una sola tabla de la textura: la veta corre a lo largo de 'largo'."""
    L='xyz'.index(largo); ids=range(desde,len(s.f))
    vs=[s.v[i] for k in ids for i in s.f[k]]
    if not vs: return
    lo=min(v[L] for v in vs); o=[sum(v[i] for v in vs)/len(vs) for i in range(3)]
    for k in ids:
        P=[Vector(s.v[i]) for i in s.f[k]]; n=(P[1]-P[0]).cross(P[2]-P[0])
        t=[i for i in range(3) if i!=L]
        a=t[0] if abs(n[t[0]])<abs(n[t[1]]) else t[1]
        s.uv[k]=[(u0+.09+(p[a]-o[a])*.9+(p[t[1] if a==t[0] else t[0]]-o[t[1] if a==t[0] else t[0]])*.25,v0+p[L]-lo) for p in P]
def marca(s,c,dx,dy,dz,m='arma_nogal',M=None): bloque(s,(c[0]-dx,c[1]-dy,c[2]-dz),(c[0]+dx,c[1]+dy,c[2]+dz),m,0,1,M=M)

class Pieza:
    def __init__(p,nombre): p.n=nombre; p.s=Malla(nombre); p.hijos=[]; p.vacios={}
    def hijo(p,sufijo,pivote):
        h=Malla(p.n+'_'+sufijo); p.hijos.append((h,Vector(pivote))); return h

# ---------------------------------------------------------------- cuerpo a cuerpo
def bate():
    p=Pieza('bate'); s=p.s
    perf=[(-.120,.006),(-.118,.019),(-.111,.0245),(-.102,.0240),(-.094,.0165),(-.075,.0138),(-.03,.0134),(.04,.0136),(.10,.0142),(.16,.0152),(.23,.0172),(.30,.0205),(.37,.0248),(.44,.0292),(.51,.0322),(.58,.0333),(.66,.0334),(.712,.0322),(.730,.0285),(.739,.019),(.741,.004)]
    N=24; i0=len(s.f)
    Z=[]
    for (z0,r0),(z1,r1) in zip(perf,perf[1:]):
        k=max(1,int((z1-z0)/.035))
        Z+=[(z0+(z1-z0)*i/k,r0+(r1-r0)*i/k) for i in range(k)]
    Z.append(perf[-1])
    def golpe(a,z,r):
        d=noise.noise(V3(math.cos(a)*3,math.sin(a)*3,z*26))
        return r-max(0,d-.35)*.0032*(1 if z>.42 else 0)
    loft(s,[[(golpe(2*PI*k/N,z,r)*math.cos(2*PI*k/N),golpe(2*PI*k/N,z,r)*math.sin(2*PI*k/N),z) for k in range(N)] for z,r in Z],'arma_fresno')
    veta(s,i0,'z')
    # aros tostados y rozaduras
    for z,r,h in((.452,.0297,.004),(.466,.0304,.0015)):
        torno(s,[(r-.0006,z),(r+.0004,z+h/2),(r-.0002,z+h)],'arma_nogal',N,tapa0=False,tapa1=False)
    random.seed(4)
    for i in range(9):
        a=random.uniform(0,2*PI); z=random.uniform(.52,.69)
        M=Matrix.Rotation(a,4,'Z')@Matrix.Translation((.0329,0,z))@Matrix.Rotation(random.uniform(-.9,.9),4,'X')
        prisma(s,[(-random.uniform(.006,.014),0),(0,-.0011),(random.uniform(.006,.014),.0004),(0,.0012)],.0012,'madera_oscura',0,1,M=M)
    # cinta en espiral
    def radio(z):
        for (z0,r0),(z1,r1) in zip(perf,perf[1:]):
            if z0<=z<=z1: return r0+(r1-r0)*(z-z0)/(z1-z0)
        return perf[-1][1]
    K=44; R=[]
    for i in range(K+1):
        z=-.090+.215*i/K; R.append([])
        for k in range(16):
            a=2*PI*k/16; f=((z/.0215)-a/(2*PI))%1
            r=radio(z)+.0007+.0016*f
            R[-1].append((r*math.cos(a),r*math.sin(a),z))
    loft(s,R,'arma_cinta')
    s.tubo([(radio(.125)*1.09*math.cos(a),radio(.125)*1.09*math.sin(a),.125+a*.0012) for a in[i*.5 for i in range(14)]],.0016,'arma_cinta',4)
    prisma(s,[(.015,.116),(.0158,.134),(.0185,.150),(.0172,.133),(.017,.120)],.008,'arma_cinta',.0005,1)
    return p

def machete():
    p=Pieza('machete'); s=p.s
    # mango
    i0=len(s.f)
    mango=[(-.078,.0135,.0215,-.006),(-.068,.0145,.0245,-.006),(-.05,.0128,.0195,0),(-.02,.0138,.0185,0),(.015,.014,.019,0),(.045,.0128,.0182,0),(.068,.0125,.020,0)]
    loft(s,[elipse(0,c,z,a,b,16,e=.85) for z,a,b,c in mango],'arma_nogal'); veta(s,i0,'z')
    # espiga a la vista y remaches
    for z in(-.042,.0,.042):
        for sg in(-1,1):
            disco_x(s,sg*.0132,0,z,.0052,.0022,'laton',10,sg); disco_x(s,sg*.0148,0,z,.0018,.001,'arma_metal',6,sg)
    bloque(s,(-.0085,-.0235,.066),(.0085,.0225,.083),'arma_metal',.002,1,'arma_canto')
    # hoja: secciones (z, filo y<0, lomo y>0)
    H=[(.082,-.020,.017),(.095,-.019,.017),(.12,-.019,.017),(.16,-.022,.017),(.20,-.0255,.0168),(.24,-.030,.0166),(.28,-.0345,.0164),(.32,-.040,.016),(.36,-.046,.0158),(.40,-.052,.0155),(.44,-.057,.015),(.475,-.060,.0145),(.505,-.060,.012),(.53,-.055,.006),(.552,-.045,-.002),(.568,-.032,-.009),(.578,-.020,-.012)]
    R=[]
    for z,f,l in H:
        g=.0022*(1 if z<.52 else max(.25,(.585-z)/.065)); b=f+min(.015,(l-f)*.4)
        R.append([(0,f,z),(g*.9,b,z),(g,(b+l)/2,z),(g,l-.0012,z),(g*.6,l,z),(-g*.6,l,z),(-g,l-.0012,z),(-g,(b+l)/2,z),(-g*.9,b,z)])
    loft(s,R,'arma_acero',mats=lambda i,k:'acero' if k in(0,8) else 'arma_metal' if k in(3,4,5) else 'arma_acero',suave=False)
    for i in range(8):   # manchas y aranazos
        random.seed(20+i); z=random.uniform(.14,.46); y=random.uniform(-.014,.004)
        for sg in(-1,1):
            M=Matrix.Translation((sg*.00222,y+sg*.003,z))@Matrix.Rotation(random.uniform(-.8,.8),4,'X')
            prisma(s,[(-.0012,-.012),(0,-.001),(.0008,.011),(-.0004,.001)],.00025,'arma_canto' if i%2 else 'arma_metal',0,1,M=M)
    for sg in(-1,1):   # acanaladura junto al lomo y marcas de afilado
        prisma(s,[(.0075,.095),(.0095,.095),(.0088,.40),(.0078,.40)],.0006,'arma_metal',0,1,x0=sg*.0023)
    for z in(-.058,.056):
        loft(s,[elipse(0,0,z+d,.0147,.0205 if z<0 else .0203,16,e=.85) for d in(0,.0022,.0044)],'cuerda',False,False)
    # cordon
    s.tubo(curva([(0,-.012,-.072),(.004,-.028,-.095),(.002,-.012,-.122),(-.004,.004,-.098),(0,-.004,-.072)],4),.0021,'cuerda',5,False)
    return p

def remo():
    p=Pieza('remo'); s=p.s; i0=len(s.f)
    # puno en T
    loft(s,[elipse(x,0,-.128+.004*math.cos(x*40),a,b,14,'yz') for x,a,b in((-.068,.012,.012),(-.058,.0215,.019),(-.03,.0175,.0165),(0,.022,.020),(.03,.0175,.0165),(.058,.0215,.019),(.068,.012,.012))],'madera')
    veta(s,i0,'x',.90,1.0); i0=len(s.f)
    # cana y pala en una pieza
    S=[(-.122,.0175,.0170,1),(-.09,.015,.015,1),(.0,.0158,.0158,1),(.15,.0158,.0158,1),(.33,.016,.016,1),(.43,.0175,.0165,1),(.49,.024,.0155,.9),(.55,.043,.0125,.75),(.62,.064,.0105,.7),(.72,.076,.0095,.7),(.84,.079,.0085,.7),(.91,.077,.0075,.7),(.945,.068,.0062,.8),(.958,.05,.004,.9)]
    N=20
    def ani(z,a,b,e):
        R=[]
        for k in range(N):
            t=2*PI*k/N; c,sn=math.cos(t),math.sin(t); x=a*math.copysign(abs(c)**e,c); y=b*math.copysign(abs(sn)**(1.0 if a<.03 else 1.5),sn)
            if a>.03: y*=max(.28,1-(abs(x)/a)**2*.75); y+=math.copysign(.006*max(0,1-abs(x)/(a*.3)),sn)*(1 if z<.86 else max(0,(.93-z)/.07))
            R.append((x,y,z))
        return R
    loft(s,[ani(*v) for v in S],'madera'); veta(s,i0,'z')
    # franja pintada, gastada, y puntera
    for z,h,m in((.795,.045,'pint_azul'),(.848,.012,'pint_crema')):
        loft(s,[ani(z,.0795,.0089,.7),ani(z+h,.0794,.0087,.7)],m,False,False)
    loft(s,[ani(.93,.0745,.0072,.75),ani(.946,.069,.0068,.8),ani(.960,.049,.0047,.9)],'arma_nogal')
    for i in range(24):   # cordel arrollado en la cana
        z=.02+i*.0048
        torno(s,[(.0157,z),(.0181,z+.0024),(.0157,z+.0048)],'cuerda',12,tapa0=False,tapa1=False)
    random.seed(7)
    for i in range(14):
        x=random.uniform(-.05,.05); z=random.uniform(.64,.9); sg=random.choice((-1,1))
        M=Matrix.Translation((x,sg*(.0082*max(.3,1-(x/.078)**2*.75)+.0003),z))@Matrix.Rotation(random.uniform(-.5,.5),4,'Y')@Matrix.Rotation(PI/2,4,'Z')
        prisma(s,[(-.001,-.014),(.0007,0),(0,.015),(-.0005,0)],.0004,'madera_oscura',0,1,M=M)
    return p

# ---------------------------------------------------------------- armas de juguete de aventura (solo exterior)
def guardamonte(s,pts,m='arma_metal',a=.0095,g=.0032):
    P=curva([(0,y,z) for y,z in pts],3)
    barrido(s,P,[seccion(a,g,6,.5,.5)]*len(P),m,arriba=(1,0,0) if False else (0,-.5,1))
def puno(s,pts,ancho,m,cacha,y0,z0,y1,z1,a,n_t=2):
    """Empunadura con cachas picadas. Las cachas van del punto (y0,z0) al (y1,z1) con medio ancho a."""
    prisma(s,pts,ancho,m,.004,2,'arma_canto')
    d=V3(0,y1-y0,z1-z0); L=d.length; d.normalize(); n=V3(0,-d.z,d.y)
    def pt(u,v): q=V3(0,y0,z0)+d*(u*L)+n*v; return (q.y,q.z)
    for sg in(-1,1):
        x=sg*(ancho/2+.0012)
        prisma(s,[pt(0,-a*.85),pt(.12,-a),pt(.92,-a),pt(1,-a*.75),pt(1,a*.75),pt(.9,a),pt(.1,a),pt(0,a*.8)],.0036,cacha,.0015,1,x0=x)
        for i in range(10):   # picado en rombos
            for k in range(3 if i%2 else 4):
                u=.22+i*.062; v=a*(-.57+k*.38+(.19 if i%2 else 0))
                c=pt(u,v); P=[pt(u-.034,v),pt(u,v+a*.19),pt(u+.034,v),pt(u,v-a*.19)]
                x0=sg*(ancho/2+.0029); b=len(s.v)
                s.v+=[(x0,y,z) for y,z in P]+[(x0+sg*.0013,c[0],c[1])]
                for q in range(4):
                    f=(b+q,b+(q+1)%4,b+4); A,B,C=[V3(*s.v[n_]) for n_ in f]
                    if (B-A).cross(C-A).x*sg<0: f=f[::-1]
                    s.f.append(f); s.m.append(s._mi(cacha)); s.suave.append(False); s.uv.append(None); s.col.append(None)
        for u in(.09,.91):
            y,z=pt(u,0); tornillo(s,sg*(ancho/2+.003),y,z,.0038,sg,.6+u)

def pistola():
    p=Pieza('pistola'); s=p.s
    puno(s,[(-.021,.030),(-.019,.006),(-.012,-.030),(-.004,-.064),(.001,-.069),(.040,-.069),(.043,-.063),(.032,-.026),(.028,-.002),(.031,.014),(.048,.027),(.047,.034),(.032,.038),(-.021,.040)],.026,'plastico_negro','arma_cinta',-.002,.018,.020,-.060,.0165)
    prisma(s,[(-.008,-.069),(.044,-.069),(.046,-.077),(.040,-.079),(-.010,-.078)],.030,'arma_metal',.002,1,'arma_canto')   # zapata del cargador
    prisma(s,[(-.135,.030),(-.130,.024),(-.070,.022),(.030,.026),(.030,.042),(-.135,.042)],.026,'arma_metal',.0022,2,'arma_canto')   # armazon
    for i in range(3): bloque(s,(-.0145,-.125+i*.014,.0262),(.0145,-.118+i*.014,.0308),'arma_metal',.001,1,'arma_canto')   # railes
    guardamonte(s,[(-.076,.027),(-.078,.006),(-.068,-.006),(-.040,-.008),(-.016,-.004)])
    prisma(s,[(-.047,.025),(-.042,.025),(-.041,.012),(-.0445,.002),(-.050,-.002),(-.0485,.004),(-.047,.012)],.0065,'arma_canto',.0012,1)   # gatillo
    tornillos(s,.0132,-.030,.034,.0036); tornillos(s,.0132,.014,.033,.0028,1.4); tornillos(s,.0132,-.088,.033,.0028,.2)
    for sg in(-1,1):
        prisma(s,[(-.030,.0372),(.006,.0375),(.012,.040),(-.030,.0402)],.003,'arma_metal',.0008,1,'arma_canto',sg*.0140)
        disco_x(s,sg*.0130,-.010,.020,.0042,.0028,'arma_metal',8,sg)
    cil(s,.000,-.1415,.0555,.0072,'arma_acero',14,t1=False)   # canon
    torno(s,[(.0072,0),(.0048,.0002),(.0046,-.012)],'goma',14,eje_y(-.1415,.0555),tapa0=False,tapa1=True)
    prisma(s,[(.040,.040),(.052,.044),(.064,.060),(.060,.064),(.050,.055),(.040,.052)],.007,'arma_metal',.0012,1,'arma_canto')   # martillo
    # corredera
    c=p.hijo('corredera',(0,0,.055))
    for sg in(-1,1): prisma(c,[(-.140,.0425),(.050,.0425),(.053,.047),(.053,.064),(-.140,.064)],.006,'arma_metal',.0016,1,'arma_canto',sg*.0115)
    prisma(c,[(-.140,.0615),(-.046,.0615),(-.046,.0695),(-.136,.0695),(-.140,.0665)],.029,'arma_metal',.003,2,'arma_canto')
    prisma(c,[(-.012,.0615),(.053,.0615),(.053,.066),(.049,.0695),(-.012,.0695)],.029,'arma_metal',.003,2,'arma_canto')
    bloque(c,(-.0145,-.046,.0615),(-.002,-.012,.0695),'arma_metal',.0025,1,'arma_canto')   # ventana de expulsion (abierta a un lado)
    bloque(c,(-.001,-.0455,.0585),(.0085,-.0125,.0650),'arma_acero',.0015,1)
    prisma(c,[(-.140,.0425),(-.132,.0425),(-.132,.064),(-.140,.064)],.029,'arma_metal',.0014,1,'arma_canto')
    bloque(c,(-.0140,.040,.044),(.0140,.053,.063),'arma_metal',.002,1,'arma_canto')
    for i in range(7):
        y=.010+i*.0058
        for sg in(-1,1): prisma(c,[(y,.047),(y+.0024,.047),(y+.0064,.064),(y+.004,.064)],.0016,'arma_metal',.0005,1,'arma_canto',sg*.0149,desgaste=.2)
    prisma(c,[(-.135,.069),(-.124,.069),(-.127,.077),(-.133,.077)],.0042,'arma_metal',.0008,1,'arma_canto')   # punto de mira
    marca(c,(0,-.1268,.0748),.0012,.0006,.0012,'pintura_blanca')
    for sg in(-1,1):
        prisma(c,[(.030,.069),(.049,.069),(.047,.0775),(.037,.0775)],.0075,'arma_metal',.0008,1,'arma_canto',sg*.0075)
        marca(c,(sg*.0075,.0475,.0742),.0012,.0006,.0012,'pintura_blanca')
    p.vacios=dict(boca=(0,-.143,.0555),mano=(.006,-.004,-.028))
    return p

def escopeta():
    p=Pieza('escopeta'); s=p.s; i0=len(s.f)
    # culata: (y, z centro, medio ancho, medio alto)
    C=[(-.040,.030,.0185,.030),(-.012,.018,.0165,.024),(.018,.004,.0150,.0215),(.052,-.006,.0165,.024),(.095,-.015,.019,.031),(.16,-.028,.021,.043),(.24,-.040,.022,.053),(.315,-.052,.022,.062),(.335,-.055,.021,.063)]
    loft(s,[elipse(0,y,z,a,b,18,'xz',.85) for y,z,a,b in C],'arma_nogal'); veta(s,i0,'y')
    for y,z,a,b,m in((.335,-.055,.0212,.0632,'arma_metal'),):
        loft(s,[elipse(0,yy,zz,aa,bb,18,'xz',.8) for yy,zz,aa,bb in((.335,z,a,b),(.339,z,a+.0004,b+.0006))],'arma_canto',False,False)
        loft(s,[elipse(0,yy,zz,aa,bb,18,'xz',.8) for yy,zz,aa,bb in((.339,z,a,b),(.356,z-.001,a,b+.001),(.363,z-.001,a-.005,b-.008))],'goma')
    for i in range(5):
        for sg in(-1,1): prisma(s,[(.006+i*.008,-.012),(.0085+i*.008,-.013),(.024+i*.008,.018),(.0215+i*.008,.019)],.0012,'madera_oscura',0,1,x0=sg*.0158)
    tornillos(s,.0208,.20,-.035,.0055)
    # cajon
    prisma(s,[(-.240,.016),(-.232,.008),(-.060,.006),(-.030,.012),(-.022,.040),(-.040,.060),(-.072,.078),(-.240,.078)],.042,'arma_metal',.006,2,'arma_canto')
    bloque(s,(.0196,-.190,.042),(.0216,-.110,.066),'goma',.0008,1)
    bloque(s,(.0188,-.186,.046),(.0222,-.122,.062),'arma_acero',.0012,1)
    bloque(s,(-.013,-.190,.0035),(.013,-.120,.008),'goma',.0008,1)
    for y,z in((-.052,.020),(-.085,.024),(-.215,.028),(-.215,.066)): tornillos(s,.021,y,z,.0042,y*30)
    prisma(s,[(-.108,.009),(-.028,.012),(-.024,.004),(-.108,.001)],.022,'arma_metal',.0016,1,'arma_canto')
    guardamonte(s,[(-.100,.006),(-.101,-.020),(-.088,-.033),(-.056,-.034),(-.034,-.024),(-.026,.006)],a=.012,g=.0042)
    prisma(s,[(-.070,.003),(-.064,.003),(-.062,-.010),(-.066,-.022),(-.073,-.024),(-.070,-.016),(-.069,-.008)],.0075,'arma_canto',.0012,1)
    # canon y deposito
    cil(s,-.235,-.745,.062,.0122,'arma_metal',18,t1=False)
    torno(s,[(.0122,0),(.0092,.0003),(.009,-.03)],'goma',18,eje_y(-.745,.062),tapa0=False,tapa1=True)
    torno(s,[(.0128,0),(.0134,.004),(.0128,.008)],'arma_canto',18,eje_y(-.737,.062),tapa0=False,tapa1=False)
    cil(s,-.235,-.665,.029,.0135,'arma_metal',16)
    cil(s,-.665,-.692,.029,.0150,'arma_acero',16,bisel=.003)
    for i in range(3): torno(s,[(.015,0),(.0158,.002),(.015,.004)],'arma_metal',16,eje_y(-.670-i*.006,.029),tapa0=False,tapa1=False)
    prisma(s,[(-.652,.016),(-.628,.016),(-.628,.075),(-.652,.075)],.032,'arma_metal',.012,2,'arma_canto')
    tornillos(s,.016,-.640,.046,.0038)
    for i in range(14): bloque(s,(-.0035,-.68+i*.031,.0735),(.0035,-.662+i*.031,.0768),'arma_metal',.001,1,'arma_canto')
    bloque(s,(-.0025,-.72,.0735),(.0025,-.705,.080),'arma_metal',.001,1); disco_x(s,-.0022,-.7125,.0815,.0032,.0044,'laton',8,1)
    s.tubo([(0,.25,-.092),(0,.252,-.104),(0,.272,-.104),(0,.274,-.094)],.0028,'arma_metal',6,False)
    # guardamanos
    g=p.hijo('guardamanos',(0,-.42,.029)); i0=len(g.f)
    R=[]
    ys=[-.335,-.340,-.350]; a=-.366
    while a>-.490: ys+=[a,a-.004,a-.009,a-.013]; a-=.022
    ys+=[-.505,-.515,-.520]
    for i,y in enumerate(ys):
        hond=.0024 if (-.490-.014<y<-.360 and ((-.366-y)%.022)>.003 and ((-.366-y)%.022)<.010) else 0
        k=1 if -.515<=y<=-.340 else .88
        R.append(elipse(0,y,.0245,(.0238-hond)*k,(.0238-hond)*k,18,'xz',.85))
    loft(g,R,'arma_nogal'); veta(g,i0,'y',.91,1.3)
    for sg in(-1,1): bloque(g,(sg*.0165-.0025,-.338,.034),(sg*.0165+.0025,-.236,.042),'arma_metal',.001,1,'arma_canto')
    p.vacios=dict(boca=(0,-.747,.062),mano=(0,-.425,.012))
    return p

def fusil():
    p=Pieza('fusil'); s=p.s
    puno(s,[(-.022,.028),(-.014,-.004),(.000,-.062),(.006,-.068),(.038,-.066),(.040,-.058),(.026,-.008),(.028,.014),(.046,.028),(.036,.036),(-.022,.036)],.026,'plastico_negro','arma_cinta',.002,.010,.020,-.058,.0145)
    prisma(s,[(-.180,.028),(-.170,.022),(-.112,.020),(-.108,.012),(-.054,.012),(-.048,.026),(.066,.028),(.078,.040),(.078,.058),(-.180,.058)],.036,'arma_metal',.0035,2,'arma_canto')   # inferior
    prisma(s,[(-.180,.059),(.078,.059),(.082,.066),(.070,.092),(-.180,.092)],.038,'arma_metal',.006,2,'arma_canto')   # superior
    bloque(s,(.0182,-.125,.064),(.0196,-.050,.084),'goma',.0006,1); bloque(s,(.017,-.120,.068),(.0202,-.062,.080),'arma_acero',.001,1)
    for y,z in((-.160,.042),(.052,.044),(-.030,.046),(-.140,.070),(.050,.076)): tornillos(s,.018,y,z,.0042,y*20)
    for sg in(-1,1):
        disco_x(s,sg*.018,-.004,.044,.006,.003,'arma_acero',10,sg)
        prisma(s,[(-.006,.0435),(.022,.0405),(.024,.045),(-.006,.047)],.003,'arma_metal',.001,1,'arma_canto',sg*.0208)
    bloque(s,(-.007,.066,.093),(.007,.090,.100),'arma_metal',.002,1,'arma_canto')   # palanca
    guardamonte(s,[(-.050,.016),(-.050,-.004),(-.040,-.014),(-.016,-.013),(-.010,.006)])
    prisma(s,[(-.031,.016),(-.026,.016),(-.025,.004),(-.029,-.005),(-.034,-.006),(-.031,.004)],.006,'arma_canto',.001,1)
    # cargador curvo
    Y=[(-.081,.022),(-.083,-.02),(-.091,-.065),(-.103,-.108),(-.116,-.142)]
    def anc(y,z,dy,w,a,b): return [(x,y+u*dy,z+u*w) for x,u in((-a,-b),(-a*.7,-1),(a*.7,-1),(a,-b),(a,b),(a*.7,1),(-a*.7,1),(-a,b))]
    dirs=[(1,0),(1,.02),(1,.14),(1,.26),(.99,.33)]
    loft(s,[anc(y,z,.0265*d[0],.0265*d[1],.0125,.75) for (y,z),d in zip(Y,dirs)],'arma_metal')
    loft(s,[anc(y,z,.027*.99,.027*.33,.015,.8) for y,z in((-.115,-.141),(-.119,-.152))],'plastico_negro')
    for dy in(-.012,.004):
        for sg in(-1,1): s.tubo([(sg*.0127,y+dy,z) for y,z in Y[:-1]],.0022,'arma_metal',4,False)
    # guardamanos con ranuras
    loft(s,[elipse(0,y,.060,a,b,14,'xz',.6) for y,a,b in((-.180,.022,.031),(-.186,.0245,.033),(-.370,.0225,.031),(-.385,.020,.027))],'plastico_negro')
    for i in range(5):
        y=-.215-i*.033
        for sg in(-1,1):
            for z in(.050,.073): prisma(s,[(y-.009,z-.003),(y-.006,z-.0055),(y+.009,z-.0055),(y+.012,z-.003),(y+.009,z+.001),(y-.006,z+.001)],.002,'goma',0,1,x0=sg*.0237)
    bloque(s,(-.011,-.372,.090),(.011,.060,.097),'arma_metal',.0012,1,'arma_canto')   # rail
    for i in range(22): bloque(s,(-.012,-.366+i*.0198,.096),(.012,-.355+i*.0198,.102),'arma_canto' if i%7==3 else 'arma_metal',0,1)
    # canon
    cil(s,-.375,-.505,.060,.0095,'arma_metal',14)
    cil(s,-.430,-.450,.060,.0130,'arma_acero',12,bisel=.002)
    cil(s,-.495,-.545,.060,.0138,'arma_metal',14,bisel=.0025,t1=False)
    torno(s,[(.0138-.0025,0),(.0052,.0002),(.005,-.02)],'goma',14,eje_y(-.545,.060),tapa0=False)
    for i in range(3):
        for sg in(-1,1): bloque(s,(sg*.0128-.0016,-.533+i*.011,.053),(sg*.0128+.0016,-.527+i*.011,.067),'goma',.0005,1)
    # miras
    prisma(s,[(-.360,.101),(-.335,.101),(-.343,.128),(-.352,.128)],.012,'arma_metal',.002,1,'arma_canto')
    bloque(s,(-.0015,-.350,.126),(.0015,-.346,.138),'arma_metal',.0005,1)
    for sg in(-1,1): prisma(s,[(-.357,.126),(-.340,.126),(-.345,.141),(-.352,.141)],.0028,'arma_metal',.0008,1,'arma_canto',sg*.0062)
    prisma(s,[(.030,.101),(.058,.101),(.054,.116),(.036,.116)],.018,'arma_metal',.002,1,'arma_canto')
    for sg in(-1,1): bloque(s,(sg*.0055-.0028,.040,.114),(sg*.0055+.0028,.050,.130),'arma_metal',.001,1,'arma_canto')
    # culata
    cil(s,.150,.076,.066,.0150,'arma_metal',14)
    for i in range(4): torno(s,[(.015,0),(.0172,.002),(.015,.004)],'arma_metal',10,eje_y(.096+i*.013,.066),tapa0=False,tapa1=False)
    prisma(s,[(.125,.082),(.285,.084),(.300,.070),(.300,-.040),(.280,-.046),(.250,-.040),(.185,.026),(.125,.046)],.034,'plastico_negro',.008,2,'arma_canto',desgaste=.75)
    prisma(s,[(.299,.074),(.314,.070),(.314,-.042),(.299,-.046)],.037,'goma',.005,2)
    for sg in(-1,1):
        prisma(s,[(.205,.052),(.275,.052),(.275,-.002),(.250,.002)],.002,'goma',0,1,x0=sg*.0172)
        tornillo(s,sg*.017,.150,.060,.0042,sg)
    s.tubo([(-.020,.285,-.010),(-.028,.288,-.012),(-.028,.288,-.030),(-.020,.285,-.032)],.0022,'arma_acero',6,False)
    p.vacios=dict(boca=(0,-.547,.060),mano=(0,-.275,.028))
    return p

def bengala():
    p=Pieza('bengala'); s=p.s
    puno(s,[(-.022,.032),(-.014,-.010),(-.002,-.064),(.006,-.072),(.042,-.070),(.045,-.062),(.030,-.008),(.030,.016),(.046,.032),(.038,.044),(-.022,.040)],.028,'arma_naranja','plastico_negro',.003,.014,.022,-.062,.0160)
    prisma(s,[(-.062,.028),(-.050,.022),(.020,.026),(.042,.040),(.046,.066),(.032,.082),(-.040,.084),(-.062,.070)],.042,'arma_naranja',.009,2)
    for sg in(-1,1): prisma(s,[(-.040,.046),(.024,.046),(.030,.052),(.024,.058),(-.040,.058)],.0016,'arma_metal',.0005,1,'arma_canto',sg*.0212)
    # canon grueso
    cil(s,-.052,-.170,.062,.0245,'arma_naranja',24,bisel=.003,t1=False)
    for y,h in((-.056,.014),(-.154,.016)):
        torno(s,[(.0245,0),(.0272,.002),(.0272,h-.002),(.0245,h)],'arma_naranja',24,eje_y(y,.062),tapa0=False,tapa1=False)
    torno(s,[(.0242,0),(.0180,.0004),(.0172,-.008),(.0165,-.07)],'goma',24,eje_y(-.170,.062),tapa0=False)
    torno(s,[(.0243,0),(.0252,.0015),(.0225,.0022)],'arma_metal',24,eje_y(-.1695,.062),tapa0=False,tapa1=False)
    prisma(s,[(-.150,.085),(-.062,.085),(-.062,.091),(-.138,.091)],.007,'arma_naranja',.0015,1)
    prisma(s,[(-.158,.085),(-.149,.085),(-.152,.098),(-.156,.098)],.005,'arma_metal',.001,1,'arma_canto')
    for sg in(-1,1): prisma(s,[(-.012,.082),(.002,.082),(.000,.093),(-.008,.093)],.005,'arma_metal',.001,1,'arma_canto',sg*.006)
    prisma(s,[(.030,.070),(.046,.072),(.062,.090),(.056,.096),(.042,.086),(.030,.080)],.010,'arma_metal',.0015,1,'arma_canto')   # percutor
    for i in range(4): bloque(s,(-.0055,.0555+i*.0022,.0905-i*.0003+i*.0012),(.0055,.0568+i*.0022,.0940+i*.0012),'arma_metal',0,1)
    for sg in(-1,1):
        disco_x(s,sg*.0205,-.046,.036,.0085,.004,'arma_metal',12,sg); tornillo(s,sg*.0243,-.046,.036,.004,sg,.3)
        tornillo(s,sg*.0208,.024,.058,.0045,sg,1.1); tornillo(s,sg*.0208,-.030,.070,.0035,sg,2)
    guardamonte(s,[(-.058,.028),(-.060,.000),(-.050,-.012),(-.028,-.012),(-.012,-.004)],'arma_naranja',.012,.0045)
    prisma(s,[(-.032,.026),(-.027,.026),(-.026,.014),(-.030,.003),(-.036,.001),(-.033,.013)],.007,'arma_metal',.001,1,'arma_canto')
    s.tubo([(0,.026,-.072),(0,.024,-.083),(0,.036,-.083),(0,.034,-.072)],.0028,'arma_metal',6,False)
    p.vacios=dict(boca=(0,-.172,.062),mano=(.004,-.002,-.045))
    return p

def arpon():
    p=Pieza('arpon'); s=p.s; Z=.056
    puno(s,[(-.022,.036),(-.016,-.004),(-.002,-.070),(.006,-.076),(.038,-.074),(.041,-.066),(.027,-.010),(.028,.014),(.046,.030),(.042,.042),(-.022,.044)],.027,'plastico_negro','arma_cinta',.002,.012,.020,-.064,.0150)
    prisma(s,[(-.110,.036),(-.090,.030),(.070,.032),(.088,.048),(.088,.070),(.070,.078),(-.110,.076)],.038,'plastico_negro',.009,2,'arma_canto',desgaste=.8)
    cil(s,-.100,-.740,Z,.0150,'arma_metal',18)
    cil(s,.150,.085,Z,.0140,'arma_metal',14)
    loft(s,[elipse(0,y,Z-.004,a,b,16,'xz',.8) for y,a,b in((.145,.018,.022),(.160,.027,.034),(.185,.026,.032),(.194,.018,.024))],'goma')
    bloque(s,(-.0045,-.730,.069),(.0045,-.110,.075),'arma_acero',.0012,1)   # guia del virote
    # cabeza
    prisma(s,[(-.800,.046),(-.740,.038),(-.722,.042),(-.722,.078),(-.790,.084),(-.800,.078)],.030,'plastico_negro',.006,2,'arma_canto',desgaste=.8)
    torno(s,[(.0065,0),(.0042,.001),(.004,-.02)],'goma',10,eje_y(-.8005,.075),tapa0=False)
    for y in(-.735,-.112,-.45): torno(s,[(.0152,0),(.0172,.003),(.0172,.017),(.0152,.020)],'arma_acero',18,eje_y(y,Z),tapa0=False,tapa1=False)
    tornillos(s,.0150,-.765,.058,.0042); tornillos(s,.019,.050,.056,.0042,1); tornillos(s,.019,-.085,.050,.0035,2)
    # gomas tensadas, con sus ojivas y alambre
    for sg in(-1,1):
        cam=curva([(sg*.016,-.775,.064),(sg*.027,-.70,.064),(sg*.029,-.48,.066),(sg*.026,-.24,.070),(sg*.017,-.135,.078)],5)
        s.tubo(cam,.0078,'goma',8)
        for q,d in((cam[0],cam[2]),(cam[-1],cam[-3])):
            s.tubo([q,q.lerp(d,.8)],.0092,'arma_naranja',8)
    s.tubo(curva([(-.017,-.135,.078),(-.006,-.112,.079),(.006,-.112,.079),(.017,-.135,.078)],4),.0022,'arma_acero',6,False)
    # gatillo y guardamonte
    guardamonte(s,[(-.072,.034),(-.076,.004),(-.064,-.012),(-.034,-.014),(-.012,-.006)],'plastico_negro',.012,.005)
    prisma(s,[(-.042,.031),(-.036,.031),(-.035,.016),(-.039,.004),(-.045,.001),(-.042,.015)],.007,'arma_canto',.0012,1)
    # tambor de hilo
    xx=.0
    for x in(-.016,.016): disco_x(s,x-.002,-.150,-.002,.037,.004,'plastico_negro',18,1)
    torno(s,[(.027,0),(.0285,.006),(.027,.010),(.0288,.016),(.027,.022),(.0285,.027),(.027,.032)],'pintura_blanca',18,Matrix.Translation((-.016,-.150,-.002))@Matrix.Rotation(PI/2,4,'Y'),tapa0=False,tapa1=False)
    for sg in(-1,1):
        disco_x(s,sg*.018,-.150,-.002,.008,.004,'arma_acero',10,sg)
        for k in range(5):
            a=k*PI*2/5; disco_x(s,sg*.0182,-.150+.022*math.cos(a),-.002+.022*math.sin(a),.0062,.0008,'goma',8,sg)
    prisma(s,[(-.166,.000),(-.134,.000),(-.138,.044),(-.162,.044)],.006,'arma_metal',.0015,1,'arma_canto',-.0215)
    s.tubo([(-.022,-.150,-.002),(-.040,-.146,-.012),(-.052,-.146,-.012)],.004,'arma_acero',8)
    s.tubo(curva([(.002,-.165,.022),(.006,-.45,.033),(.008,-.74,.040),(.004,-.795,.050)],4),.0009,'pintura_blanca',4,False)
    p.vacios=dict(boca=(0,-.802,.075),mano=(0,-.260,.042))
    return p

def virote():
    p=Pieza('virote'); s=p.s
    cil(s,.442,-.405,0,.0042,'acero',10,bisel=.001)
    torno(s,[(.0042,0),(.0058,.004),(.0052,.014),(.0001,.045)],'arma_acero',8,eje_y(-.405,0),tapa0=False,tapa1=False)
    prisma(s,[(-.404,.0035),(-.398,.0036),(-.350,.0145),(-.338,.019),(-.352,.0185),(-.396,.0085)],.0024,'arma_acero',.0006,1,'arma_canto')   # aleta abatible
    disco_x(s,-.003,-.397,.005,.0028,.006,'arma_metal',8,1)
    for y in(.30,.345,.39): prisma(s,[(y,-.0035),(y+.016,-.0035),(y+.016,-.0085),(y+.011,-.0085)],.003,'arma_metal',.0005,1)
    for y in(.443,.405): cil(s,y+.007,y-.003,0,.0054,'arma_acero',10)
    for y in(.20,.21,.22): cil(s,y+.004,y,0,.0046,'arma_naranja',10,bisel=.0006)
    return p

def casquillo():
    p=Pieza('casquillo'); s=p.s
    torno(s,[(.0058,0),(.0058,.0028),(.0050,.022)],'laton',7,eje_y(.011,0))
    return p

# ---------------------------------------------------------------- cajas
def asa(s,pts,r,m,n=8): s.tubo(curva(pts,4),r,m,n)
def caja_armas():
    p=Pieza('caja_armas'); s=p.s; V,C='arma_verde','arma_verde_canto'
    W,D=.55,.275
    bloque(s,(-W+.008,-D+.008,.028),(W-.008,D-.008,.055),V,.006,1,C)
    for y in(-D+.008,D-.030): bloque(s,(-W+.008,y,.05),(W-.008,y+.022,.455),V,.006,2,C)
    for x in(-W+.008,W-.030): bloque(s,(x,-D+.026,.05),(x+.022,D-.026,.455),V,.006,2,C)
    bloque(s,(-W+.035,-D+.035,.055),(W-.035,D-.035,.20),'goma',.01,1)
    for x in(-.34,-.11,.12,.35): bloque(s,(x,-.19,.20),(x+.04,.19,.235),'arma_cinta',0,1)
    for x in(-W+.07,W-.13):
        for y in(-D+.02,D-.07): bloque(s,(x,y,0),(x+.06,y+.05,.03),'goma',.008,1)
    # cantoneras, nervios y remaches
    for sx in(-1,1):
        for sy in(-1,1):
            bloque(s,(sx*(W-.040)-.040,sy*(D-.040)-.040,.028),(sx*(W-.040)+.040,sy*(D-.040)+.040,.085),'arma_metal',.012,2,'arma_canto')
            bloque(s,(sx*(W-.012)-.012,sy*(D-.012)-.012,.08),(sx*(W-.012)+.012,sy*(D-.012)+.012,.455),'arma_metal',.006,1,'arma_canto')
    for z in(.135,.335):
        bloque(s,(-W+.035,-D,z),(W-.035,-D+.01,z+.028),V,.005,1,C)
    for z in(.428,):
        for y in(-D,D-.012): bloque(s,(-W+.02,y,z),(W-.02,y+.012,.458),'arma_metal',.004,1,'arma_canto')
        for x in(-W,W-.012): bloque(s,(x,-D+.02,z),(x+.012,D-.02,.458),'arma_metal',.004,1,'arma_canto')
    for i in range(6):
        x=-.46+i*.184; s.malla([(x-.006,-D-.0005,.443),(x,-D-.004,.449),(x+.006,-D-.0005,.443),(x,-D-.0005,.437)],[(0,1,2,3)],'arma_acero')
    for x in(-.36,.36):   # cierres
        bloque(s,(x-.035,-D-.008,.372),(x+.035,-D+.004,.428),'arma_metal',.004,1,'arma_canto')
        bloque(s,(x-.018,-D-.017,.392),(x+.018,-D-.006,.468),'arma_acero',.005,1)
        for dx in(-.025,.025):
            torno(s,[(.0055,0),(.004,.004),(.001,.005)],'arma_acero',8,eje_y(-D-.008,.385,x+dx),tapa0=False)
    bloque(s,(-.045,-D-.010,.385),(.045,-D+.004,.450),'arma_metal',.006,1,'arma_canto')
    asa(s,[(-.018,-D-.012,.412),(-.018,-D-.030,.398),(0,-D-.032,.382),(.018,-D-.030,.398),(.018,-D-.012,.412)],.006,'arma_acero')
    for sx in(-1,1):   # asas laterales
        for y in(-.10,.10): bloque(s,(sx*W-.008,y-.022,.285),(sx*W+.014,y+.022,.335),'arma_metal',.005,1,'arma_canto')
        asa(s,[(sx*(W+.008),-.10,.31),(sx*(W+.035),-.095,.275),(sx*(W+.042),0,.262),(sx*(W+.035),.095,.275),(sx*(W+.008),.10,.31)],.0085,'arma_acero')
    for x in(-.33,0,.33): cil_x(s,x-.07,x+.01,D+.006,.460,.011,'arma_metal')
    # tapa (hueca), bisagra detras
    t=p.hijo('tapa',(0,D+.006,.460))
    bloque(t,(-W+.006,-D+.006,.565),(W-.006,D-.006,.600),V,.020,2,C)
    for y in(-D+.006,D-.028): bloque(t,(-W+.006,y,.462),(W-.006,y+.022,.575),V,.007,2,C)
    for x in(-W+.006,W-.028): bloque(t,(x,-D+.02,.462),(x+.022,D-.02,.575),V,.007,2,C)
    bloque(t,(-W+.032,-D+.032,.535),(W-.032,D-.032,.568),'goma',.008,1)
    for x in(-.34,-.02,.30): bloque(t,(x,-D-.001,.462),(x+.05,-D+.014,.598),'arma_metal',.004,1,'arma_canto')
    for x in(-.34,-.02,.30): bloque(t,(x,-D+.01,.590),(x+.05,D-.01,.604),'arma_metal',.004,1,'arma_canto')
    for x in(-.36,.36):
        bloque(t,(x-.028,-D-.008,.468),(x+.028,-D+.008,.508),'arma_metal',.004,1,'arma_canto')
        for dx in(-.018,.018): torno(t,[(.005,0),(.0035,.004),(.001,.005)],'arma_acero',8,eje_y(-D-.008,.492,x+dx),tapa0=False)
    for sx in(-1,1):
        for sy in(-1,1): bloque(t,(sx*(W-.038)-.038,sy*(D-.038)-.038,.548),(sx*(W-.038)+.038,sy*(D-.038)+.038,.603),'arma_metal',.016,2,'arma_canto')
    for x in(-.33,0,.33): cil_x(t,x+.012,x+.07,D+.006,.460,.011,'arma_metal')
    return p
def cil_x(s,x0,x1,y,z,r,m,n=10):
    torno(s,[(r-.002,0),(r,.002),(r,x1-x0-.002),(r-.002,x1-x0)],m,n,Matrix.Translation((x0,y,z))@Matrix.Rotation(PI/2,4,'Y'))

def caja_municion():
    p=Pieza('caja_municion'); s=p.s; V,C='arma_verde','arma_verde_canto'
    W,D=.15,.078
    bloque(s,(-W+.004,-D+.004,.004),(W-.004,D-.004,.152),V,.008,2,C)
    bloque(s,(-W+.008,-D+.008,0),(W-.008,D-.008,.012),V,.003,1,C)
    bloque(s,(-W,-D,.146),(W,D,.158),V,.003,1,C)
    bloque(s,(-W+.001,-D+.001,.160),(W-.001,D-.001,.192),V,.009,2,C)
    bloque(s,(-W+.022,-D+.020,.188),(W-.022,D-.020,.1975),V,.004,1,C)
    for y in(-D+.002,D-.008):
        for z in(.038,.108): bloque(s,(-W+.035,y,z),(W-.035,y+.006,z+.014),V,.0025,1,C)
        bloque(s,(-.10,y+.0005,.070),(.10,y+.0055,.090),'pint_ocre',.001,1)
    for x in(-W+.020,W-.026):
        for y in(-D+.001,D-.007): bloque(s,(x,y,.015),(x+.006,y+.006,.140),V,.002,1,C)
    cil_x(s,-.11,.11,D+.001,.159,.0065,'arma_metal')
    # cierre en el lateral
    bloque(s,(W-.004,-.028,.092),(W+.008,.028,.135),'arma_metal',.003,1,'arma_canto')
    bloque(s,(W+.003,-.018,.112),(W+.016,.018,.194),'arma_acero',.004,1)
    bloque(s,(W-.012,-.022,.188),(W+.010,.022,.197),'arma_metal',.003,1,'arma_canto')
    for y in(-.018,.018): tornillo(s,W+.008,y,.102,.004,1,.4)
    cil_x(s,W+.006,W+.018,0,.118,.006,'arma_metal')
    # asa abatible
    for x in(-.066,.066):
        bloque(s,(x-.014,-.016,.196),(x+.014,.016,.206),'arma_metal',.003,1,'arma_canto')
        for y in(-.009,.009): torno(s,[(.0038,0),(.0028,.002),(.0005,.003)],'arma_acero',8,Matrix.Translation((x+(.008 if x<0 else -.008),y,.206)),tapa0=False)
    asa(s,[(-.064,0,.203),(-.056,0,.226),(-.035,0,.233),(.035,0,.233),(.056,0,.226),(.064,0,.203)],.0048,'arma_acero')
    s.tubo([(-.036,0,.233),(.036,0,.233)],.0085,'goma',10)
    return p

def botiquin():
    p=Pieza('botiquin'); s=p.s; B,G='pintura_blanca','pint_verde'
    W,D=.16,.062
    bloque(s,(-W,-D,.008),(W,-.004,.228),B,.022,3,'metal_blanco')
    bloque(s,(-W,.004,.008),(W,D,.228),B,.022,3,'metal_blanco')
    bloque(s,(-W+.006,-.008,.014),(W-.006,.008,.222),'goma',.014,1)
    for x in(-W+.035,W-.055):
        for y in(-.045,.025): bloque(s,(x,y,0),(x+.02,y+.02,.012),'goma',.004,1)
    # cruz delante y detras
    a,b,cz=.050,.0175,.108
    cruz=[(-b,-a),(b,-a),(b,-b),(a,-b),(a,b),(b,b),(b,a),(-b,a),(-b,b),(-a,b),(-a,-b),(-b,-b)]
    for sg in(-1,1):
        prisma(s,[(u,cz+v) for u,v in cruz],.0036,G,.0009,1,M=Matrix.Translation((0,sg*(D+.0006),0))@Matrix.Rotation(PI/2,4,'Z'))
    # cierres, bisagras y asa
    for x in(-.085,.085):
        bloque(s,(x-.020,-D-.004,.185),(x+.020,-D+.012,.222),'arma_acero',.004,1)
        bloque(s,(x-.012,-D-.011,.196),(x+.012,-D-.002,.232),'metal_blanco',.0035,1)
        bloque(s,(x-.016,-.030,.224),(x+.016,.030,.232),'arma_acero',.002,1)
        cil_x(s,x-.025,x+.025,0,.012,.006,'arma_acero')
    for x in(-.052,.052):
        bloque(s,(x-.010,-.013,.226),(x+.010,.013,.240),'arma_acero',.003,1)
    asa(s,[(-.052,0,.236),(-.050,0,.262),(-.034,0,.272),(.034,0,.272),(.050,0,.262),(.052,0,.236)],.0075,G)
    for x in(-W+.001,W-.007):
        for z in(.06,.17): bloque(s,(x,-.028,z),(x+.006,.028,z+.006),'arma_acero',.0015,1)
    for x in(-W+.018,W-.018):
        for z in(.030,.205): torno(s,[(.0045,0),(.003,.0025),(.0005,.0032)],'arma_acero',8,eje_y(-D+.0004,z,x),tapa0=False)
    return p

# ---------------------------------------------------------------- policia
def gorra_policia():
    p=Pieza('gorra_policia'); s=p.s; N=32
    def an(z,a,b,dy=0,alza=0): return [(x,y,zz+alza*max(0,-y/b)) for x,y,zz in elipse(0,dy,z,a,b,N)]
    # banda y plato
    loft(s,[an(.000,.094,.112),an(.004,.0965,.1145),an(.034,.096,.114)],'policia_cincha',False,False)
    loft(s,[an(.034,.096,.114),an(.050,.108,.125,0,.006),an(.066,.119,.135,0,.014),an(.073,.119,.135,0,.016),an(.079,.108,.124,0,.015),an(.087,.075,.088,0,.010),an(.092,.03,.035,0,.008)],'policia_tela',False,True)
    loft(s,[an(.000,.094,.112),an(.012,.091,.109),an(.038,.089,.107)],'goma',False,True)
    s.tubo([Vector(q) for q in an(.0725,.1198,.1358,0,.016)]+[Vector(an(.0725,.1198,.1358,0,.016)[0])],.0018,'policia_cincha',5,False)
    # visera
    R=[]
    for i in range(15):
        t=-1+2*i/14; a=t*math.radians(68)-PI/2
        ix,iy=.0955*math.cos(a),.1135*math.sin(a); k=max(0,1-t*t)**.6
        ex,ey=ix*(1+.16*k),iy-.052*k
        zi=.008; ze=.008-.024*k
        R.append([(ix,iy,zi),((ix+ex)/2,(iy+ey)/2,(zi+ze)/2+.002),(ex,ey,ze),(ex,ey-.0008,ze-.0035),((ix+ex)/2,(iy+ey)/2,(zi+ze)/2-.0035),(ix,iy,zi-.006)])
    loft(s,R,'negro_brillo')
    # cordon y botones
    cord=[(.0985*math.cos(-PI/2+t*1.15),.117*math.sin(-PI/2+t*1.15)-.0015,.015) for t in[i/6 for i in range(-6,7)]]
    s.tubo(cord,.0028,'laton',6)
    for q in(cord[0],cord[-1]): torno(s,[(.0062,-.005),(.0062,.003),(.003,.006)],'laton',8,Matrix.Translation(q))
    # insignia lisa (escudo) sin letras
    esc=[(-.014,.012),(0,.017),(.014,.012),(.012,-.006),(0,-.017),(-.012,-.006)]
    M=Matrix.Translation((0,-.1235,.048))@Matrix.Rotation(math.radians(20),4,'X')@Matrix.Rotation(PI/2,4,'Z')
    prisma(s,esc,.005,'laton',.0015,1,M=M)
    prisma(s,[(u*.55,v*.55) for u,v in esc],.009,'arma_acero',.0012,1,M=M)
    return p

def chaleco_policia():
    p=Pieza('chaleco_policia'); s=p.s; N=32; CY=.006
    T_,K_='policia_tela','policia_cincha'
    perfil=[(.00,.166,.130),(.06,.162,.126),(.14,.170,.130),(.20,.180,.135),(.26,.180,.137),(.30,.176,.132)]
    def an(z,a,b): return elipse(0,CY,z,a,b,N,e=.72)
    loft(s,[an(z,a,b) for z,a,b in perfil],T_,False,False)
    loft(s,[an(z,a-.012,b-.012) for z,a,b in perfil],'goma',False,False)
    for z,a,b,g in((*perfil[0],.0085),(*perfil[-1],.0045)):
        s.tubo([Vector(q) for q in an(z,a-.005,b-.005)]+[Vector(an(z,a-.005,b-.005)[0])],.001*g*1000,K_,6,False)
    # peto y espaldar por encima de las axilas, pegados al torso
    def panel(sg,alto):
        S=[(.29,.138,.134 if sg<0 else .128),(.34,.130,.128),(.39,.122,.106 if sg<0 else .114),(.43,.116,.084 if sg<0 else .102)]
        R=[]
        for z,w,d in S[:alto]:
            fila=[]
            for i in range(9):
                t=-1+i/4; fila.append((t*w,CY+sg*d*(1-.20*t*t),z-(.035*max(0,1-abs(t)*1.8) if z>.40 else 0)))
            fila+= [(x,y-sg*.014,z_) for x,y,z_ in fila[::-1]]
            R.append(fila)
        loft(s,R,T_)
        borde=R[-1][:9]; s.tubo([Vector(q)+V3(0,-sg*.007,0) for q in borde],.0075,K_,6)
    panel(-1,4); panel(1,4)
    for x in(-.085,.085):   # hombreras
        cam=curva([(x,CY-.082,.425),(x*1.03,CY-.056,.468),(x*1.05,CY,.492),(x*1.03,CY+.052,.478),(x,CY+.090,.425)],4)
        barrido(s,cam,[seccion(.056,.016,8,.45,.6)]*len(cam),K_,arriba=(0,0,1))
        bloque(s,(x-.033,CY-.099,.392),(x+.033,CY-.087,.420),'plastico_negro',.004,1)
    def bolsillo(x0,x1,z0,z1,y,h=.026):
        bloque(s,(x0,y-h,z0),(x1,y+.01,z1),T_,.012,2)
        bloque(s,(x0-.002,y-h-.005,z1-.026),(x1+.002,y+.008,z1+.004),K_,.004,1)
        torno(s,[(.0055,0),(.004,.003),(.001,.004)],'plastico_negro',8,eje_y(y-h-.005,z1-.014,(x0+x1)/2),tapa0=False)
    f=CY-.135
    for x in(-.108,-.030,.048): bolsillo(x,x+.060,.045,.150,f)
    bolsillo(-.110,-.020,.185,.265,f+.004,.022)
    # radio en el pecho
    bloque(s,(.045,f-.030,.185),(.100,f+.006,.290),'plastico_negro',.008,2,'arma_canto')
    bloque(s,(.050,f-.036,.195),(.095,f-.026,.232),K_,.003,1)
    for i in range(4): bloque(s,(.054,f-.032,.248+i*.008),(.091,f-.029,.252+i*.008),'goma',0,1)
    s.tubo([(.087,f-.014,.29),(.089,f-.012,.345)],.0045,'goma',8)
    s.tubo(curva([(.058,f-.016,.29),(.048,f-.006,.335),(.062,CY-.124,.37),(.085,CY-.098,.405)],4),.0032,'goma',5)
    # placa lisa
    esc=[(-.020,.018),(0,.025),(.020,.018),(.017,-.008),(0,-.025),(-.017,-.008)]
    M=Matrix.Translation((-.062,CY-.130,.325))@Matrix.Rotation(PI/2,4,'Z')
    prisma(s,esc,.006,'laton',.0018,1,M=M); prisma(s,[(u*.55,v*.55) for u,v in esc],.010,'arma_acero',.0014,1,M=M)
    # bandas, cinturon y cierres laterales
    for y in(CY-.136,CY+.133): bloque(s,(-.118,y-.004,.158),(.118,y+.004,.176),K_,.002,1)
    for z in(.075,.145):
        for x in(-.171,.171):
            bloque(s,(x-.009,CY-.060,z),(x+.009,CY+.060,z+.040),K_,.005,1)
            bloque(s,(x*1.05-.006,CY-.016,z+.007),(x*1.05+.006,CY+.016,z+.033),'plastico_negro',.004,1)
    bloque(s,(-.085,CY+.129,.21),(.085,CY+.143,.265),'pintura_blanca',.003,1)   # franja reflectante lisa
    return p

def luces_policia():
    p=Pieza('luces_policia'); s=p.s
    bloque(s,(-.60,-.135,.018),(.60,.135,.052),'plastico_negro',.012,2,'arma_canto')
    for x in(-.47,.40):
        bloque(s,(x,-.11,0),(x+.07,-.05,.022),'goma',.006,1); bloque(s,(x,.05,0),(x+.07,.11,.022),'goma',.006,1)
        for y in(-.11,.085): bloque(s,(x+.012,y,.012),(x+.058,y+.025,.03),'arma_acero',.004,1)
    bloque(s,(-.085,-.128,.05),(.085,.128,.132),'arma_metal',.022,2,'arma_canto')
    for i in range(5):   # rejilla del altavoz
        for y in(-.131,.131): bloque(s,(-.062,y-.003,.062+i*.012),(.062,y+.003,.068+i*.012),'goma',.001,1)
    for x in(-.598,.578): bloque(s,(x,-.122,.048),(x+.02,.122,.128),'arma_metal',.008,2,'arma_canto')
    def perfil(x,k=1):
        h=.085*k
        return [(x,-.120*k,.052),(x,-.118*k,.052+h*.55),(x,-.095*k,.052+h*.88),(x,-.05*k,.052+h),(x,0,.052+h*1.03),(x,.05*k,.052+h),(x,.095*k,.052+h*.88),(x,.118*k,.052+h*.55),(x,.120*k,.052)]
    for nombre,m,x0,x1 in(('roja','luz_roja',-.578,-.088),('azul','luz_azul',.088,.578)):
        h=p.hijo(nombre,((x0+x1)/2,0,.052))
        W=x1-x0
        loft(h,[perfil(x0,.97)]+[perfil(x0+W*i/4) for i in range(1,4)]+[perfil(x1,.97)],m)
        for i in range(1,8):   # estrias del difusor
            x=x0+W*i/8
            loft(h,[perfil(x-.0025,1.012),perfil(x+.0025,1.012)],m)
        for i in(2,6):
            x=x0+W*i/8
            loft(h,[perfil(x-.006,1.03),perfil(x+.006,1.03)],'arma_metal')
    for x in(-.58,-.09,.085,.575): tornillos_z(s,x,-.128,.052)
    return p
def tornillos_z(s,x,y,z):
    for yy in(y,-y): torno(s,[(.006,0),(.0045,.003),(.001,.004)],'arma_acero',8,Matrix.Translation((x,yy,z)),tapa0=False)

FAB=[bate,machete,remo,pistola,escopeta,fusil,bengala,arpon,virote,casquillo,caja_armas,caja_municion,botiquin,gorra_policia,chaleco_policia,luces_policia]

# ---------------------------------------------------------------- montaje y fotos
def construye():
    objs=[]; grupos={}
    for f in FAB:
        p=f(); o=p.s.objeto(); normales(o); G=[o]
        for h,piv in p.hijos:
            h.v=[tuple(Vector(v)-piv) for v in h.v]; q=h.objeto(); normales(q); q.parent=o; q.location=piv; G.append(q)
        for suf,pos in p.vacios.items():
            e=bpy.data.objects.new(p.n+'_'+suf,None); e.empty_display_size=.03; bpy.context.scene.collection.objects.link(e); e.parent=o; e.location=pos; G.append(e)
        objs+=G; grupos[p.n]=G
    bpy.context.view_layer.update()
    for n,G in grupos.items():
        M=[o for o in G if o.type=='MESH']; pts=[o.matrix_world@v.co for o in M for v in o.data.vertices]
        lo=[min(q[i] for q in pts) for i in range(3)]; hi=[max(q[i] for q in pts) for i in range(3)]
        print('TRIS %-16s %5d  x %.3f..%.3f  y %.3f..%.3f  z %.3f..%.3f'%(n,sum(tris(o) for o in M),lo[0],hi[0],lo[1],hi[1],lo[2],hi[2]))
    return objs,grupos

VISTAS=dict(bate=((1,-.3,.4),0),machete=((1,-.2,.2),0),remo=((.1,-.45,1),0),virote=((1,-.25,.35),0),
    caja_armas=((-.55,-1,.6),0),caja_municion=((.75,-1,.6),0),botiquin=((-.45,-1,.4),0),gorra_policia=((.7,-1,.42),0),chaleco_policia=((.45,-1,.18),0),luces_policia=((-.35,-1,.45),0),casquillo=((1,-.4,.4),0))
def fotos(grupos,solo,tmp):
    import numpy as np
    os.makedirs(tmp,exist_ok=True); S=bpy.context.scene; S.render.film_transparent=True
    hechas=[]
    for o in S.objects: o.hide_render=True
    for n,G in grupos.items():
        if solo and n not in solo: continue
        for o in G: o.hide_render=False
        if n in('bate','machete','remo'): G[0].rotation_euler=(PI/2,0,PI/2 if n=='remo' else 0); bpy.context.view_layer.update()
        pts=[o.matrix_world@v.co for o in G if o.type=='MESH' for v in o.data.vertices]
        lo=Vector(min(p[i] for p in pts) for i in range(3)); hi=Vector(max(p[i] for p in pts) for i in range(3)); c=(lo+hi)/2
        d=Vector(VISTAS.get(n,((1,-.38,.22),0))[0]).normalized(); der=d.cross(Vector((0,0,1))).normalized(); arr=der.cross(d)
        if arr.z<0: arr=-arr
        lente=70; fx,fy=36/lente/2,36/lente/2*600/900
        dist=max(max(abs((p-c).dot(der))/fx+(p-c).dot(d),abs((p-c).dot(arr))/fy+(p-c).dot(d)) for p in pts)*1.07
        luz=bpy.data.lights.new('sol','SUN'); luz.energy=2.2; luz.angle=.4; L=bpy.data.objects.new('sol',luz); S.collection.objects.link(L); L.rotation_euler=(d+der*.7+arr*.9).to_track_quat('Z','Y').to_euler()
        ruta=os.path.join(tmp,n+'.png'); foto(ruta,c+d*dist,c,lente=lente,w=900,h=600,muestras=24,cielo='kloofendal_overcast_puresky')
        bpy.data.objects.remove(L)
        for o in G: o.hide_render=True
        hechas.append((n,ruta))
    def carga(r):
        i=bpy.data.images.load(r,check_existing=False); w,h=i.size; a=np.empty(w*h*4,dtype=np.float32); i.pixels.foreach_get(a); bpy.data.images.remove(i); a=a.reshape(h,w,4)
        k=a[...,3:4]; out=np.ones((h,w,4),dtype=np.float32); out[...,:3]=a[...,:3]*k+np.array([.52,.53,.55],dtype=np.float32)*(1-k); out[:3,:,:3]=.2; out[:,:3,:3]=.2; return out
    def guarda(filas,destino):
        t=np.concatenate(filas[::-1],axis=0); h,w=t.shape[:2]
        o=bpy.data.images.new('hoja',w,h,alpha=True); o.pixels.foreach_set(t.astype(np.float32).ravel()); o.filepath_raw=destino; o.file_format='JPEG'; o.save(); bpy.data.images.remove(o)
    ims=[carga(r) for _,r in hechas]
    if solo: nombre=['armas-detalle']; grupos_=[ims]
    else: nombre=['armas','armas-equipo']; grupos_=[ims[:10],ims[10:]]
    for nom,g in zip(nombre,grupos_):
        g=list(g)
        while len(g)%2: g.append(np.full((600,900,4),(.52,.53,.55,1),dtype=np.float32))
        guarda([np.concatenate(g[i:i+2],axis=1) for i in range(0,len(g),2)],os.path.join(CAPT,nom+'.jpg'))
        print('HOJA',nom,[n for n,_ in hechas])

def main():
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    solo=next((a[7:].split(',') for a in args if a.startswith('--solo=')),None)
    tmp=next((a[6:] for a in args if a.startswith('--tmp=')),None)
    limpia(); pon_materiales(); objs,grupos=construye()
    exporta(objs,os.path.join(comun.RAIZ,'web','glb','armas.glb'))
    if '--fotos' in args:
        import tempfile
        fotos(grupos,solo,tmp or os.path.join(tempfile.gettempdir(),'armas_fotos'))
if __name__=='__main__': main()
