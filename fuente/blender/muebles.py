"""Mobiliario del hotel, todo por codigo. Un objeto por mueble, origen en el centro de su base, frente hacia -Y.
   blender -b -P blender/muebles.py                  genera web/glb/muebles.glb y comprueba que se reimporta
   blender -b -P blender/muebles.py -- --fotos       ademas, renders en _capturas/muebles/ (luego: py blender/muebles.py hoja)
   blender -b -P blender/muebles.py -- --caras       renders de control: en rojo, las caras vistas por detras
   --solo=tumbona,sofa_curvo                          limita los renders
   Las lamparas colgantes (lampara_campana, racimo_bombillas) tienen z=0 en su punto mas bajo."""
import sys,os,math,random,json
AQUI=os.path.dirname(os.path.abspath(__file__)); CAPT=os.path.join(os.path.dirname(AQUI),'_capturas'); TMP=os.path.join(CAPT,'muebles')

def hoja():
    """Junta los renders sueltos en hojas de contactos (con Python normal y PIL)."""
    from PIL import Image,ImageDraw
    for pref in('','caras_'):
        fs=sorted(f for f in os.listdir(TMP) if f.endswith('.png') and f.startswith(pref) and (pref or not f.startswith('caras_')))
        for h in range(0,len(fs),9):
            L=Image.new('RGB',(1440,960),(40,40,40))
            for i,f in enumerate(fs[h:h+9]):
                im=Image.open(os.path.join(TMP,f)).convert('RGB').resize((480,320)); ImageDraw.Draw(im).text((6,6),f[len(pref):-4],fill=(255,0,255)); L.paste(im,(i%3*480,i//3*320))
            L.save(os.path.join(CAPT,'muebles-%s%d.png'%('caras-' if pref else '',h//9+1)))
    print('hojas hechas')
if __name__=='__main__' and 'hoja' in sys.argv[1:]:
    hoja(); sys.exit()

sys.path.insert(0,AQUI)
import comun
from comun import *
from mathutils import noise

PI=math.pi; OBJ={}; TOPE={}
def V3(*a): return Vector(a)
def lin(c): return tuple((x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for x in c)
def T(x=0,y=0,z=0,rz=0,rx=0,ry=0):
    return Matrix.Translation((x,y,z))@Matrix.Rotation(math.radians(rz),4,'Z')@Matrix.Rotation(math.radians(ry),4,'Y')@Matrix.Rotation(math.radians(rx),4,'X')
def P(M,p): return M@Vector(p) if M else Vector(p)

# ---------------------------------------------------------------- primitivas
def cb(s,a,b,m,bisel=.01,seg=1,M=None,col=None):
    """Caja con cantos redondeados (seg=1: 44 triangulos)."""
    x0,y0,z0=a;x1,y1,z1=b; bm=bmesh.new(); V=[bm.verts.new(p) for p in[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]]
    for f in((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)): bm.faces.new([V[i] for i in f])
    bisel=min(bisel,.45*min(x1-x0,y1-y0,z1-z0))
    if bisel>0: bmesh.ops.bevel(bm,geom=list(bm.edges),offset=bisel,segments=seg,profile=.5 if seg==1 else .6,affect='EDGES',clamp_overlap=True)
    bm.verts.index_update(); vs=[v.co[:] for v in bm.verts]
    s.malla(vs,[[v.index for v in f.verts] for f in bm.faces],m,M=M,suave=True,cols=[col]*len(vs) if col else None); bm.free()
def piel(s,anillos,m,M=None,tapa0=True,tapa1=True,cols=None,mats=None,cierra=True,suave=True):
    """Une anillos consecutivos. Anillos antihorarios vistos desde donde avanza el barrido = caras hacia fuera.
       cols: color por banda; mats: material por banda."""
    n=len(anillos[0]); base=len(s.v); U=[]; L=0
    for i,R in enumerate(anillos):
        if i: L+=sum((Vector(a)-Vector(b)).length for a,b in zip(R,anillos[i-1]))/n
        per=0
        for k in range(n):
            s.v.append(tuple(P(M,R[k]))); U.append((per,L)); per+=(Vector(R[(k+1)%n])-Vector(R[k])).length
    K=n if cierra else n-1
    for i in range(len(anillos)-1):
        mm=mats[i] if mats else m; c=cols[i] if cols else None
        for k in range(K):
            ids=(i*n+k,i*n+(k+1)%n,(i+1)*n+(k+1)%n,(i+1)*n+k); s.f.append(tuple(base+j for j in ids)); s.m.append(s._mi(mm)); s.suave.append(suave)
            u=[U[j] for j in ids]
            if k==n-1: per=U[i*n+k][0]+(Vector(anillos[i][0])-Vector(anillos[i][k])).length; u[1]=(per,u[1][1]); u[2]=(per,u[2][1])
            s.uv.append(u); s.col.append([c]*4 if c else None)
            if c: s.usa_col=True
    for hacer,R,i,inv in((tapa0,anillos[0],0,True),(tapa1,anillos[-1],len(anillos)-1,False)):
        if not hacer: continue
        ids=[base+i*n+k for k in range(n)]; ids=ids[::-1] if inv else ids
        mm=(mats[0 if inv else -1] if mats else m); c=(cols[0 if inv else -1] if cols else None)
        s.f.append(tuple(ids)); s.m.append(s._mi(mm)); s.suave.append(False); s.uv.append(None); s.col.append([c]*n if c else None)
def anillo(rx,ry,z,n,cx=0,cy=0,e=1.0,a0=0):
    """Superelipse horizontal (e<1: mas cuadrada)."""
    R=[]
    for k in range(n):
        a=2*PI*k/n+a0; c,sn=math.cos(a),math.sin(a)
        R.append((cx+rx*math.copysign(abs(c)**e,c),cy+ry*math.copysign(abs(sn)**e,sn),z))
    return R
def torno(s,perfil,m,n=12,M=None,cx=0,cy=0,sx=1,sy=1,e=1.0,tapa0=True,tapa1=True,cols=None,mats=None,a0=0,suave=True):
    """Revoluciona un perfil [(r,z),...] de abajo arriba (fuera). Si se recorre de arriba abajo, mira hacia dentro."""
    piel(s,[anillo(r*sx,r*sy,z,n,cx,cy,e,a0) for r,z in perfil],m,M,tapa0,tapa1,cols,mats,suave=suave)
def bola(s,c,r,m,n=8,k=5,col=None,esc=(1,1,1),M=None):
    perf=[(r*math.sin(PI*(i+.0)/k) if 0<i<k else r*.18,-r*math.cos(PI*i/k)) for i in range(k+1)]
    MM=(M if M else Matrix())@Matrix.Translation(c)@Matrix.Diagonal((*esc,1))
    torno(s,perf,m,n,MM,cols=[col]*k if col else None)
def seccion(w,h,n=12,ea=.35,eb=.55):
    R=[]
    for k in range(n):
        a=2*PI*(k+.5)/n; c,sn=math.cos(a),math.sin(a)
        R.append((w/2*math.copysign(abs(c)**ea,c),h/2*math.copysign(abs(sn)**eb,sn)))
    return R
def barrido(s,camino,secs,m,arriba=(0,0,1),M=None,col=None,tapa0=True,tapa1=True):
    """secs: una seccion [(lado,alto)] por punto del camino. 'alto' va hacia 'arriba'."""
    pts=[Vector(p) for p in camino]; An=[]; up=Vector(arriba)
    for i,p in enumerate(pts):
        t=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized(); v=(up-t*up.dot(t)).normalized(); u=v.cross(t)   # u x v = t
        An.append([tuple(p+u*a+v*b) for a,b in secs[i]])
    piel(s,An,m,M,tapa0,tapa1,cols=[col]*(len(pts)-1) if col else None)
def cojin(s,sx,sy,h,m,M=None,nx=8,ny=6,arruga=.008,semilla=1,pellizco=.035,borde=.008,col=None,mat_u=None,bajo=.75):
    """Almohadon blando cerrado: canto fino, panza y arrugas. Centrado en su plano medio."""
    def g(n): return [math.sin(PI/2*(2*i/n-1)) for i in range(n+1)]
    us,vs=g(nx),g(ny); top=[];bot=[]
    for j,v in enumerate(vs):
        for i,u in enumerate(us):
            pr=max(0,(1-abs(u)**4)*(1-abs(v)**4))**.42
            x=u*sx/2*(1-pellizco*(1-v*v)); y=v*sy/2*(1-pellizco*(1-u*u))
            r=noise.noise(V3(x*7+semilla*3.7,y*7,semilla))+.5*noise.noise(V3(x*17,y*17+semilla,0))
            top.append((x,y,borde+(h/2-borde)*pr+r*arruga*min(1,pr*1.6))); bot.append((x,y,-borde-(h/2-borde)*pr*bajo+r*arruga*.3*pr))
    n=nx+1; N=len(top); V=top+bot; F=[]; Fm=[]
    for j in range(ny):
        for i in range(nx):
            a=j*n+i; F.append((a,a+1,a+n+1,a+n)); Fm.append(i); F.append((N+a,N+a+n,N+a+n+1,N+a+1)); Fm.append(i)
    per=[i for i in range(nx+1)]+[j*n+nx for j in range(1,ny+1)]+[ny*n+i for i in range(nx-1,-1,-1)]+[j*n for j in range(ny-1,0,-1)]
    for k in range(len(per)):
        a,b=per[k],per[(k+1)%len(per)]; F.append((N+a,N+b,b,a)); Fm.append(0)
    if mat_u:
        for f,i in zip(F,Fm): s.malla([V[k] for k in f],[(0,1,2,3)],mat_u(i),M=M)
    else: s.malla(V,F,m,M=M,cols=[col]*len(V) if col else None)
def tela(s,fila,nu,nv,m,M=None,doble=True,esp=.004,col=None):
    """Lamina de tela: fila(u,v)->punto, u y v en 0..1. La cara buena mira a du x dv."""
    Vt=[Vector(fila(i/nu,j/nv)) for j in range(nv+1) for i in range(nu+1)]; n=nu+1
    F=[(j*n+i,j*n+i+1,(j+1)*n+i+1,(j+1)*n+i) for j in range(nv) for i in range(nu)]
    U=[];
    for j in range(nv+1):
        x=0
        for i in range(nu+1):
            if i: x+=(Vt[j*n+i]-Vt[j*n+i-1]).length
            U.append((x,(Vt[j*n+i]-Vt[i]).length))
    s.malla(Vt,F,m,U,M=M,cols=[col]*len(Vt) if col else None)
    if doble:
        nor=[Vector() for _ in Vt]
        for a,b,c,d in F:
            q=(Vt[c]-Vt[a]).cross(Vt[d]-Vt[b])
            for k in(a,b,c,d): nor[k]+=q
        s.malla([v-nn.normalized()*esp for v,nn in zip(Vt,nor)],[(f[0],f[3],f[2],f[1]) for f in F],m,U,M=M,cols=[col]*len(Vt) if col else None)
def arco(cx,cy,z,rx,ry,a0,a1,n): return [(cx+rx*math.cos(math.radians(a0+(a1-a0)*i/n)),cy+ry*math.sin(math.radians(a0+(a1-a0)*i/n)),z) for i in range(n+1)]
def curva(ps,n):
    """Catmull-Rom por los puntos dados, n tramos entre cada dos."""
    ps=[Vector(p) for p in ps]; q=[ps[0]*2-ps[1]]+ps+[ps[-1]*2-ps[-2]]; R=[]
    for i in range(1,len(q)-2):
        a,b,c,d=q[i-1],q[i],q[i+1],q[i+2]
        for k in range(n):
            t=k/n; R.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    R.append(ps[-1]); return R
def mueble(nombre,tope):
    def d(f):
        TOPE[nombre]=tope; OBJ[nombre]=f; return f
    return d

# ---------------------------------------------------------------- playa y piscina
def _tumbona(s):
    ang=math.radians(29); bis=.3; z=.285
    def camino(d):   # d: metros desde los pies
        L=1.28
        if d<L-.07: return V3(0,-.98+d,z)
        if d>L+.07: e=d-L; return V3(0,-.98+L+e*math.cos(ang),z+e*math.sin(ang))
        t=(d-L+.07)/.14; a=V3(0,-.98+L-.07,z); c=V3(0,-.98+L,z); b=V3(0,-.98+L+.07*math.cos(ang),z+.07*math.sin(ang))
        return a.lerp(c,t).lerp(c.lerp(b,t),t)
    total=2.08; costuras=[.43,.86,1.29,1.72]
    ds=[0,.03,.2]
    for c in costuras: ds+=[c-.055,c,c+.055,c+.215]
    ds=sorted(d for d in ds if d<total-.05)+[total-.03,total]
    pts=[];secs=[]
    for i,d in enumerate(ds):
        k=1-.55*max([math.exp(-((d-c)/.033)**2) for c in costuras]); w=.655; h=.105*k
        if i in(0,len(ds)-1): w-=.035; h*=.55
        pts.append(camino(d)+V3(0,0,.004*noise.noise(V3(d*9,0,0))))
        secs.append([(a*(1-.015*(1-k)),b+(.007*noise.noise(V3(a*8,d*8,3)) if b>0 else 0)) for a,b in seccion(w,h,12,.4,.6)])
    barrido(s,pts,secs,'colchoneta')
    # bastidor
    for x in(-.305,.305):
        barrido(s,[camino(d)+V3(x,0,-.072) for d in(.04,.9,1.21,1.28,1.35,2.04)],[seccion(.035,.05,6,.5,.5)]*6,'metal_blanco')
        for d,dy in((.16,-.02),(1.42,.05)):
            p=camino(d)+V3(x,0,-.08); s.tubo([(x,p.y+dy,0),(x,p.y,p.z)],.022,'metal_blanco',6)
    for d in(.06,1.25,2.02):
        p=camino(d)+V3(0,0,-.074); s.tubo([p+V3(-.3,0,0),p+V3(.3,0,0)],.017,'metal_blanco',5,False)
@mueble('tumbona',900)
def f(s): _tumbona(s)
@mueble('tumbona_toalla',1100)
def f(s):
    _tumbona(s); n=14; cy=-.12; cz=.415
    for x0,x1 in((-.25,.25),):
        An=[]
        for x,k in((x0,.82),(x0+.015,1),(0,1.03),(x1-.015,1),(x1,.82)):
            An.append([(x,cy+.088*k*math.cos(2*PI*i/n)*(1+.05*math.sin(3*2*PI*i/n+x*9)),cz+.078*k*math.sin(2*PI*i/n)) for i in range(n)])
        piel(s,An,'toalla_granate')
    for x,sg in((x0-.002,-1),(x1+.002,1)):   # espiral del rollo
        sp=[(x,cy+(.01+.066*t)*math.cos(t*4.2*PI),cz+(.01+.058*t)*math.sin(t*4.2*PI)) for t in[i/13 for i in range(14)]]
        s.tubo(sp,.0065,'toalla_granate',3,False)
    tela(s,lambda u,v:(x0+.02+u*.46,cy-.07-.02*math.sin(u*7)-v*.035,cz-.035-.05*math.sin(v*1.5)+.004*math.sin(u*23)),6,2,'toalla_granate')
@mueble('mesita',200)
def f(s):
    torno(s,[(.212,.428),(.225,.436),(.225,.448),(.214,.455)],'metal_blanco',12)
    torno(s,[(.028,.02),(.022,.43)],'metal_blanco',8,tapa0=False,tapa1=False)
    torno(s,[(.165,0),(.165,.012),(.04,.035)],'metal_blanco',12)

def _lona_cuadrada(s,c,lado,z0,alto,m='lona',nt=6,ns=6,caida=1.0):
    cx,cy=c; h=lado/2; esq=[(-h,-h),(h,-h),(h,h),(-h,h)]
    def panel(k):
        a=Vector((*esq[k],0)); b=Vector((*esq[(k+1)%4],0))
        def f(u,v):   # u: a lo largo del alero, v: del alero (0) a la punta (1)
            t=1-v*.965; e=a.lerp(b,u); en=1-(2*u-1)**2
            p=e*t*(1-.035*en*t*t)
            z=z0+alto*(1-t)**1.15-caida*(.045*math.sin(PI*t)+.085*en*math.sin(PI*min(1,t*.86))+.02*en*t**4)
            z+=.006*noise.noise(V3(u*6+k*5,v*6,1))
            return (cx+p.x,cy+p.y,z)
        return f
    for k in range(4):
        f=panel(k); tela(s,f,ns,nt,m,doble=True,esp=.006)
        def fal(u,v,f=f,k=k):
            p=Vector(f(u,0)); o=Vector((p.x-cx,p.y-cy,0)).normalized()
            w=.012*math.sin(u*PI*9+k)*(1-v)
            return (p.x+o.x*w,p.y+o.y*w,p.z-.115*(1-v)+.006*math.sin(u*31)*(1-v))
        tela(s,fal,ns+2,1,m,esp=.003)
        s.tubo([Vector(f(0,i/5))+V3(0,0,.006) for i in range(6)],.008,'colchoneta',3,False)   # costura
    torno(s,[(.05,z0+alto-.02),(.03,z0+alto+.015),(.012,z0+alto+.05),(.022,z0+alto+.075),(.006,z0+alto+.095)],'madera_clara',6,cx=cx,cy=cy)
    return [panel(k) for k in range(4)]
@mueble('sombrilla',900)
def f(s):
    pn=_lona_cuadrada(s,(0,0),2.8,2.17,.38,nt=4,ns=4)
    s.tubo([(0,0,.09),(0,0,1.2),(0,0,2.56)],[.028,.027,.024],'madera_clara',8)
    for k in range(4):   # varillas bajo la lona, con su tornapunta
        p=[Vector(pn[k](0,i/4))-V3(0,0,.022) for i in range(5)]
        s.tubo([p[0]*.98+V3(0,0,.04)]+p[1:4]+[V3(0,0,2.52)],.011,'madera_clara',4)
        s.tubo([(0,0,2.14),(p[2].x,p[2].y,p[2].z-.005)],.009,'madera_clara',4,False)
    torno(s,[(.045,2.09),(.045,2.17)],'metal_blanco',8)
    torno(s,[(.245,0),(.255,.02),(.245,.075),(.215,.09)],'losa_oscura',12)
    torno(s,[(.05,.09),(.038,.17)],'metal_blanco',8,tapa0=False)
@mueble('sombrilla_voladiza',1000)
def f(s):
    pn=_lona_cuadrada(s,(0,0),3.0,2.28,.34,nt=4,ns=4)
    m='metal_blanco'
    cam=curva([(1.72,0,.06),(1.7,0,1.4),(1.62,0,2.45),(1.15,0,2.98),(.45,0,2.95),(0,0,2.72)],2)
    s.tubo(cam,[.042]*5+[.036]*3+[.026]*3,m,6)
    for k in range(4):
        p=[Vector(pn[k](0,i/4))-V3(0,0,.022) for i in range(5)]
        s.tubo([p[0]*.98+V3(0,0,.04),p[1],p[2],p[3],V3(0,0,2.57)],.011,m,4)
        s.tubo([(0,0,2.27),p[2]],.009,m,3,False)
    s.tubo([(0,0,2.25),(0,0,2.73)],.022,m,6)
    s.tubo([(1.69,0,1.25),(.55,0,2.93)],.016,m,5,False)
    cb(s,(1.62,-.06,1.1),(1.78,.06,1.36),m,.02)
    for dx,dy in((1,0),(0,1)): cb(s,(1.72-.08-dx*.42,-.08-dy*.42,0),(1.72+.08+dx*.42,.08+dy*.42,.05),m,0)
    for x,y in((1.32,0),(2.12,0),(1.72,.4),(1.72,-.4)): cb(s,(x-.17,y-.17,.05),(x+.17,y+.17,.1),'losa_oscura',0)

def _cortina(s,x,y,dx,dy,ancho,semilla,nu=14,nv=8):
    """Recogida en la esquina (x,y), abierta hacia (dx,dy)."""
    def f(u,v):
        z=.07+v*2.06; atado=math.exp(-((z-1.02)/.3)**2)
        w=ancho*(1-.72*atado)*(1-.25*max(0,(1.0-z)))
        n=Vector((-dy,dx,0))
        onda=math.sin(u*PI*9+semilla+.6*math.sin(v*5))*(.035+.02*atado)*(.4+.6*u)*(1-.5*max(0,v-.85)/.15)
        d=.02+u*w+.012*noise.noise(V3(u*4,v*5,semilla))
        return (x+dx*d+n.x*onda,y+dy*d+n.y*onda,z-.03*math.sin(u*PI)*atado+(.015*noise.noise(V3(u*9,semilla,0)) if v==0 else 0))
    tela(s,f,nu,nv,'lona',esp=.003)
    c=Vector(f(0,(1.02-.07)/2.06)); w=ancho*.28
    s.tubo([(x+dx*(.02+w/2)+(-dy)*math.sin(a)*.055+dx*math.cos(a)*(w/2+.015),y+dy*(.02+w/2)+dx*math.sin(a)*.055+dy*math.cos(a)*(w/2+.015),1.02) for a in[i*PI/4 for i in range(9)]],.011,'colchoneta',4,False)
@mueble('cama_balinesa',3500)
def f(s):
    h=1.0
    for x in(-h,h):
        for y in(-h,h): cb(s,(x-.05,y-.05,0),(x+.05,y+.05,2.22),'madera',.012)
    for y in(-h,h):
        cb(s,(-1.05,y-.045,2.17),(1.05,y+.045,2.28),'madera',.01); cb(s,(-.95,y-.05,.17),(.95,y+.05,.34),'madera',.014)
    for x in(-h,h):
        cb(s,(x-.045,-.955,2.17),(x+.045,.955,2.265),'madera',.01); cb(s,(x-.05,-.95,.17),(x+.05,.95,.34),'madera',.014)
    cb(s,(-.96,-.96,.26),(.96,.96,.31),'madera_oscura',.005)
    cojin(s,1.93,1.93,.26,'colchoneta',T(0,0,.41),9,9,.012,3,.004,.085,bajo=1)
    for i,x in enumerate((-.6,0,.6)): cojin(s,.58,.46,.19,'colchoneta',T(x,.76,.72,rx=68,rz=(-4,2,5)[i]),6,5,.012,i+4,.06)
    cojin(s,.42,.42,.14,'tela_petroleo',T(-.3,.57,.64,rx=58,rz=14),5,5,.008,9,.07)
    cojin(s,.42,.42,.14,'tela_mostaza',T(.35,.55,.64,rx=55,rz=-18),5,5,.008,10,.07)
    for i,(x,y,dx) in enumerate(((-h,-h,1),(h,-h,-1),(-h,h,1),(h,h,-1))):
        _cortina(s,x+dx*.045,y+(.02 if y>0 else -.02),dx,0,.52,i*2.3,11,6)
    def techo(u,v):
        x=-1.02+2.04*u; y=-1.02+2.04*v
        return (x,y,2.295-.085*math.sin(PI*u)*math.sin(PI*v)+.012*math.sin(u*14)*math.sin(PI*v))
    tela(s,techo,7,6,'lona',esp=.005)

@mueble('nido',2500)
def f(s):
    # cesto de mimbre envolvente, abierto hacia -Y, alto por detras
    def pared(r_off,z_fac):
        def f(u,v):
            a=math.radians(-35+250*u); at=max(0,math.sin(a))
            alto=.66+.8*at**1.6
            z=.1+(alto-.1)*v*z_fac; panza=.055*math.sin(PI*min(1,v*.9))
            return ((.74+r_off+panza)*math.cos(a),(.6+r_off+panza)*math.sin(a),z)
        return f
    fo=pared(0,1); fi=pared(-.075,1)
    tela(s,fo,18,6,'mimbre',doble=False)
    tela(s,lambda u,v:fi(1-u,v),18,6,'mimbre',doble=False)
    borde=[(Vector(fo(i/24,1))+Vector(fi(i/24,1)))/2 for i in range(19)]
    s.tubo(borde,.047,'mimbre_oscuro',5)
    for u in(0,1): s.tubo([(Vector(fo(u,j/6))+Vector(fi(u,j/6)))/2 for j in range(5)],.047,'mimbre_oscuro',5)
    for j in(.45,): s.tubo([Vector(fo(i/18,j))*1.004 for i in range(19)],.011,'mimbre_oscuro',3,False)
    torno(s,[(.6,.06),(.7,.1),(.72,.2),(.7,.34)],'mimbre',18,sy=.82,tapa0=True,tapa1=True)
    torno(s,[(.62,0),(.64,.02),(.62,.07)],'madera_oscura',14,sy=.82)
    torno(s,[(.62,.33),(.665,.37),(.67,.43),(.63,.485),(.5,.5),(.001,.515)],'colchoneta',18,sy=.8,cy=-.02,tapa0=False,tapa1=False)
    for i,(x,y,rz) in enumerate(((-.33,.31,24),(0,.41,0),(.33,.31,-24))): cojin(s,.42,.44,.17,'colchoneta',T(x,y,.71,rx=76,rz=rz),6,5,.014,i,.05)
    cojin(s,.38,.34,.13,'tela_coral',T(-.3,.12,.62,rx=62,rz=38),6,5,.01,7,.07)
    cojin(s,.36,.34,.13,'tela_azul',T(.32,.1,.61,rx=60,rz=-34),6,5,.01,8,.07)
    # toldo de lona en tres varillas, desde el canto de atras
    def toldo(u,v):
        x=(2*u-1)*(.66-.02*v); t=v
        y=.6-.74*t; z=1.43+.33*math.sin(t*2.2)-.19*(2*u-1)**2*(1-.2*t)-.028*abs(math.sin(t*PI*3))*(1-(2*u-1)**2)
        return (x,y,z)
    tela(s,toldo,7,7,'lona',esp=.008)
    for v in(1/3,2/3,1): s.tubo([Vector(toldo(i/8,v))+V3(0,0,-.024) for i in range(7)],.012,'madera',3,False)
    def falda(u,v):
        p=Vector(toldo(u,1)); return (p.x,p.y-.004,p.z-.09*(1-v)-.02*abs(math.sin(u*PI*6))*(1-v))
    tela(s,falda,8,1,'lona')
    for sg in(-1,1):   # brazos del toldo
        u=0 if sg<0 else 1
        s.tubo([(sg*.66,.3,.95),Vector(toldo(u,2/3))],.013,'madera',5,False)

# ---------------------------------------------------------------- sillas y mesas
@mueble('taburete_bar',700)
def f(s):
    m='metal_blanco'
    for sx in(-1,1):
        for sy in(-1,1): s.tubo([(sx*.205,sy*.205,0),(sx*.135,sy*.135,.715)],[.017,.02],m,6)
    s.tubo([(.176*c,.176*d,.27) for c,d in((-1,-1),(1,-1),(1,1),(-1,1),(-1,-1))],.012,m,5,False)
    piel(s,[anillo(r,r*.94,z,20,e=.7) for r,z in((.17,.705),(.195,.72),(.198,.745),(.18,.758))],m)
    piel(s,[anillo(r,r*.94,z,20,e=.7) for r,z in((.172,.757),(.182,.775),(.165,.79),(.06,.797))],'colchoneta',tapa0=False)
    pts=arco(0,.005,0,.18,.175,20,160,10)
    barrido(s,[(x,y,.95-.015*abs(x)) for x,y,_ in pts],[seccion(.024,.1 if 0<i<10 else .07,8,.6,.5) for i in range(11)],m)
    for i in(2,8): s.tubo([(pts[i][0]*.82,pts[i][1]*.82,.74),(pts[i][0],pts[i][1],.93)],.013,m,6,False)
@mueble('silla_mimbre',1200)
def f(s):
    m='mimbre_oscuro'
    cb(s,(-.27,-.26,.38),(.27,.24,.45),m,.025,2)
    cojin(s,.47,.45,.075,'colchoneta',T(0,-.03,.475),8,7,.004,2,.02,.014,bajo=.4)
    U=[(-.29,-.22,.6),(-.305,0,.63),(-.285,.17,.73),(-.2,.27,.82),(0,.3,.86),(.2,.27,.82),(.285,.17,.73),(.305,0,.63),(.29,-.22,.6)]
    top=curva(U,2); s.tubo(top,.037,m,7)
    bajo=[Vector((p.x*.9,min(p.y*.86,.235),.43)) for p in top]
    tela(s,lambda u,v:bajo[round(u*(len(top)-1))].lerp(top[round(u*(len(top)-1))],v)+Vector((top[round(u*(len(top)-1))].x*.04*math.sin(PI*v),0,0)),len(top)-1,3,m,esp=.02)
    for sx in(-1,1):
        s.tubo([(sx*.285,-.245,0),(sx*.265,-.23,.4),(sx*.29,-.22,.61)],.024,m,7)
        s.tubo([(sx*.265,.26,0),(sx*.245,.21,.42)],.022,m,7)
@mueble('mesa_comedor',300)
def f(s): _mesa(s)
def _mesa(s):
    cb(s,(-.45,-.45,.715),(.45,.45,.75),'madera_clara',.009,2)
    torno(s,[(.06,.04),(.042,.12),(.042,.66),(.075,.715)],'metal_negro',8,tapa0=False,tapa1=False)
    torno(s,[(.25,0),(.255,.012),(.23,.022),(.06,.05)],'metal_negro',13)
    cb(s,(-.14,-.14,.7),(.14,.14,.716),'metal_negro',.004)
def _copa_vino(s,x,y,z):
    torno(s,[(.032,z),(.005,z+.006),(.004,z+.085),(.026,z+.1),(.038,z+.13),(.033,z+.18)],'vidrio',8,cx=x,cy=y,tapa1=False)
@mueble('mesa_puesta',2000)
def f(s):
    _mesa(s)
    for k in range(4):
        M=T(rz=90*k)
        torno(s,[(.085,.751),(.09,.754),(.135,.766),(.137,.77),(.128,.77),(.088,.759),(.002,.759)],'ceramica',14,M,cy=-.27,tapa1=False)
        torno(s,[(.012,.751),(.004,.757),(.0035,.835),(.026,.85),(.037,.88),(.032,.93)],'vidrio',7,M,cx=.17,cy=-.14,tapa1=False)
        # servilleta doblada en triangulo blando y cubiertos
        cb(s,(-.042,-.045,.761),(.042,.045,.779),'toalla_granate' if k%2==0 else 'colchoneta',.007,1,M@T(0,-.27,0,rz=45))
        for x in(-.165,-.19,.165): cb(s,(x-.006,-.36,.75),(x+.006,-.19,.755),'acero',0,1,M)
    torno(s,[(.035,.75),(.045,.775),(.04,.8),(.028,.815),(.032,.83)],'ceramica',10,tapa1=False)
    for i in range(3):
        a=i*2.1; p=(math.cos(a)*.03,math.sin(a)*.03,.9+.012*(i%2))
        s.tubo([(0,0,.8),p],.0022,'color_mate',3,False,lin((.2,.4,.12))); bola(s,p,.02,'color_mate',5,3,lin((.92,.35,.45) if i%2 else (.97,.93,.85)),(1,1,.6))

@mueble('sofa_curvo',1800)
def f(s):
    n=26; R=2.0; A=math.radians(43.5)
    def p(a,r,z): return Vector((r*math.sin(a),-R+r*math.cos(a)+.1,z))
    fases=[0,.012,.05,.17,.283,.333,.383,.5,.617,.667,.717,.83,.95,.988,1]
    for r,z,w,h,surco,m in((R-.12,.29,.72,.27,.09,'tela_mostaza'),(R+.26,.58,.24,.49,.08,'tela_mostaza'),(R-.09,.145,.64,.05,0,'madera_oscura')):
        us=fases if surco else [i/12 for i in range(13)]; pts=[];secs=[]
        for u in us:
            a=-A+2*A*u; k=1
            if surco: k=1-surco*max(math.exp(-((u-c)/.022)**2) for c in(1/3,2/3))
            if surco and u in(0,1): k=.7
            pts.append(p(a,r,z)); secs.append([(x*k,y*k) for x,y in seccion(w,h,12 if surco else 6,.35,.45)])
        barrido(s,pts,secs,m)
    for a in(-A+.05,-A/3,A/3,A-.05):
        for r in(R-.34,R+.28): s.tubo([p(a,r,0),p(a,r,.14)],[.018,.027],'laton',7)
    for i,(a,m) in enumerate(((-A+.13,'tela_azul'),(A-.14,'colchoneta'))):
        q=p(a,R+.04,.6); cojin(s,.44,.4,.15,m,T(q.x,q.y,q.z,rz=-math.degrees(a),rx=70),6,5,.01,i+2,.07)
@mueble('sofa_recto',1500)
def f(s):
    m='colchoneta'
    cb(s,(-1.2,-.44,.11),(1.2,.46,.3),m,.035)
    for sx in(-1,1): cb(s,(sx*1.2-(.18 if sx>0 else 0),-.45,.13),(sx*1.2+(.18 if sx<0 else 0),.47,.62),m,.055)
    cb(s,(-1.04,.28,.25),(1.04,.47,.74),m,.05)
    for i,x in enumerate((-.68,0,.68)):
        cojin(s,.69,.74,.19,m,T(x,-.09,.375),6,5,.007,i,.006,.05,bajo=.55)
        cojin(s,.67,.46,.22,m,T(x,.19,.66,rx=78,rz=(-2,1,2)[i]),5,5,.012,i+5,.035,.02)
    cojin(s,.45,.43,.15,'tela_mostaza',T(-.82,.02,.65,rx=70,rz=22),5,4,.01,11,.07)
    cojin(s,.45,.43,.15,'tela_gris',T(.84,.03,.65,rx=68,rz=-20),5,4,.01,12,.07)
    for x in(-1.1,1.1):
        for y in(-.36,.38): s.tubo([(x,y,0),(x,y,.12)],[.017,.028],'madera_oscura',7)
@mueble('sillon_coral',1200)
def f(s):
    m='metal_blanco'; c='tela_coral'
    aro=[Vector((.39*math.cos(a),.31*math.sin(a)+.03,.56+.3*max(0,math.sin(a))**1.5)) for a in[math.radians(-25+230*i/18) for i in range(19)]]
    s.tubo(aro,.02,m,6)
    asiento=[Vector((.31*math.cos(a),.29*math.sin(a),.34)) for a in[2*PI*i/20 for i in range(21)]]
    s.tubo(asiento,.019,m,5,False)
    for i in range(23):   # cuerdas tensas entre los dos aros, cruzadas
        u=i/22; a=math.radians(-25+230*u)
        top=Vector((.39*math.cos(a),.31*math.sin(a)+.03,.56+.3*max(0,math.sin(a))**1.5))
        b=math.radians(-25+230*u+(16 if i%2 else -16))
        bot=Vector((.31*math.cos(b),.29*math.sin(b),.34))
        med=top.lerp(bot,.5); med.x*=1.03; med.y*=1.03
        s.tubo([top,med,bot],.0075,c,3,False)
    for u in(0,18): p=aro[u]; s.tubo([p,(p.x*.8,p.y-.02,.34)],.018,m,5,False)
    for sx in(-1,1):
        s.tubo([(sx*.34,-.25,0),(sx*.22,-.18,.34)],.018,m,6); s.tubo([(sx*.32,.29,0),(sx*.22,.19,.34)],.018,m,6)
    torno(s,[(.28,.335),(.3,.35),(.29,.365)],c,16,sy=.93)
    cojin(s,.55,.52,.11,'colchoneta',T(0,-.015,.415),6,5,.005,4,.14,.012,bajo=.5)
    cojin(s,.36,.26,.12,'colchoneta',T(0,.2,.56,rx=72),6,4,.008,6,.06)
@mueble('butaca_azul',900)
def f(s):
    m='tela_azul'
    pts=[];secs=[]
    for i in range(17):
        t=i/16; a=math.radians(-28+236*t); alt=.38+.3*math.sin(PI*t)**2.2
        pts.append((.34*math.cos(a),.31*math.sin(a)+.01,.24+alt/2))
        g=.13 if 0<i<16 else .085
        secs.append(seccion(g,alt if 0<i<16 else alt*.9,10,.6,.4))
    barrido(s,pts,secs,m)
    torno(s,[(.32,.2),(.355,.23),(.355,.3),(.33,.33)],m,18,sy=.95)
    cojin(s,.52,.47,.15,m,T(0,-.005,.39),6,6,.005,2,.17,.04,bajo=.4)
    cojin(s,.34,.24,.11,'tela_mostaza',T(0,.17,.55,rx=74,rz=5),6,4,.009,5,.07)
    for sx in(-1,1):
        for sy in(-1,1): s.tubo([(sx*.26,sy*.24,0),(sx*.215,sy*.2,.22)],[.014,.028],'madera_oscura',7)
@mueble('mesa_centro',300)
def f(s):
    piel(s,[anillo(r*.55,r*.36,z,26,e=.8) for r,z in((.95,.355),(1,.368),(1,.388),(.975,.4))],'madera')
    for k in range(3):
        a=math.radians(90+120*k)
        s.tubo([(.38*math.cos(a),.25*math.sin(a),0),(.25*math.cos(a),.16*math.sin(a),.36)],[.02,.036],'madera_oscura',8)

# ---------------------------------------------------------------- luces
def _bombilla(s,x,y,z,r=.045):
    torno(s,[(r*.25,z),(r*.82,z+r*.45),(r,z+r),(r*.8,z+r*1.6),(r*.42,z+r*2.1)],'luz_calida',6,cx=x,cy=y)
    torno(s,[(r*.45,z+r*2.08),(r*.45,z+r*2.9),(r*.2,z+r*3.05)],'laton',6,cx=x,cy=y)
@mueble('lampara_campana',400)
def f(s):
    fuera=[(.262,.035),(.222,.062),(.195,.14),(.14,.222),(.055,.262),(.03,.31)]
    torno(s,fuera,'metal_negro',11,tapa0=False)
    torno(s,[(r*.95,z-.004) for r,z in fuera[:5]][::-1],'laton',11,tapa0=False,tapa1=True)
    torno(s,[(.249,.035),(.262,.035)][::-1],'laton',11,tapa0=False,tapa1=False)
    _bombilla(s,0,0,.0,.048)
    s.tubo([(0,0,.14),(0,0,.25)],.012,'laton',5,False)
    s.tubo([(0,0,.3),(0,0,1.0)],.005,'goma',4,False)
    torno(s,[(.06,.99),(.06,1.02),(.02,1.03)],'metal_negro',8)
@mueble('racimo_bombillas',900)
def f(s):
    rnd=random.Random(5); alt=[0,.42,.18,.63,.09,.51,.3,.72]; top=1.35
    for i,z in enumerate(alt):
        a=i*2.4; r=.06+.19*(i/7)**.5; x,y=r*math.cos(a),r*math.sin(a)
        _bombilla(s,x,y,z,.05)
        s.tubo([(x,y,z+.148),(x*.96,y*.96,(z+top)/2),(x*.6,y*.6,top)],.0035,'goma',3,False)
    torno(s,[(.19,top-.005),(.2,top+.02),(.18,top+.035)],'metal_negro',14)

# ---------------------------------------------------------------- habitacion
def _lampara_mesa(s,x,y,z):
    torno(s,[(.075,z),(.078,z+.012),(.02,z+.025),(.012,z+.05),(.042,z+.1),(.048,z+.15),(.014,z+.21),(.008,z+.27)],'laton',8,cx=x,cy=y)
    torno(s,[(.15,z+.24),(.11,z+.43)],'pantalla_tela',14,cx=x,cy=y,tapa0=False,tapa1=False)
    torno(s,[(.107,z+.43),(.146,z+.24)],'pantalla_tela',14,cx=x,cy=y,tapa0=False,tapa1=False)
    bola(s,(x,y,z+.31),.035,'luz_calida',8,5)
@mueble('cama_doble',5000)
def f(s):
    # cabecero de 3,2 m con canto iluminado (atras, +Y)
    cb(s,(-1.6,1.03,0),(1.6,1.11,1.25),'tela_crema',.02,2)
    cb(s,(-1.57,1.07,1.245),(1.57,1.1,1.28),'luz_calida',.006); cb(s,(-1.62,1.085,1.27),(1.62,1.12,1.3),'madera_clara',.006)
    for sx in(-1,1): cb(s,(sx*1.6-.012,1.07,.02),(sx*1.6+.012,1.1,1.245),'luz_calida',.004)
    for x in(-.8,0,.8): cb(s,(x-.004,1.024,.05),(x+.004,1.032,1.22),'colchoneta',.002)
    cb(s,(-.98,-.96,.08),(.98,1.02,.3),'madera_oscura',.015,2)
    cb(s,(-.9,-.88,0),(.9,.95,.09),'metal_negro',.01)
    cb(s,(-.99,-.98,.29),(.99,1.02,.55),'colchoneta',.07,3)
    # edredon con caida por tres lados y arrugas
    def ed(u,v):
        a=(u-.5)*2.62; yy=-1.3+v*1.82          # a: a lo ancho desarrollado; yy: a lo largo
        def cae(d,h):   # d: distancia desde el eje; h: media anchura plana
            r=.085; e=abs(d)-h
            if e<=0: return d,0
            if e<r*PI/2: return math.copysign(h+r*math.sin(e/r),d), r*(1-math.cos(e/r))
            return math.copysign(h+r+.02*(e-r*PI/2),d), r+e-r*PI/2
        x,za=cae(a,.93); y,zb=cae(min(0,yy+.0),.93) if yy<0 else (yy,0)
        z=.615-za-zb
        n=noise.noise(V3(a*2.6,yy*3.1,.3))*.022+noise.noise(V3(a*7+3,yy*5,2))*.009+.012*math.sin(a*5+yy*7)*math.exp(-((yy+.3)/.5)**2)
        pl=min(1,(za+zb)*4)
        x+=math.copysign(1,a)*pl*.018*math.sin(yy*7+a)*min(1,za*3); y-=pl*.012*math.sin(a*8)*min(1,zb*3)
        return (x,y,max(.14,z+n*(1-pl*.5)))
    tela(s,ed,29,25,'sabana',doble=False)
    def vuelta(u,v):   # embozo doblado
        a=(u-.5)*2.2; p=Vector(ed(.5+a/2.62,(.5+1.3)/1.82))
        y=.34+.24*v+.012*math.sin(a*8)
        return (p.x*1.004,y,p.z+.022+.018*math.sin(PI*min(1,v*1.4))+(.0 if v>0 else -.03))
    tela(s,vuelta,26,4,'colchoneta',doble=False)
    def camino(u,v):   # pie de cama mostaza
        p=Vector(ed(.01+.98*u,(1.3-.78+.34*v)/1.82)); p.z+=.012; p.x*=1.01; return tuple(p)
    tela(s,camino,30,4,'tela_mostaza',doble=False)
    for i,x in enumerate((-.47,.47)):
        cojin(s,.86,.5,.24,'sabana',T(x,.89,.83,rx=74,rz=(2,-2)[i]),9,7,.016,i+1,.05,.014)
        cojin(s,.8,.46,.2,'sabana',T(x*1.02,.7,.79,rx=62,rz=(-3,3)[i]),9,7,.018,i+3,.05,.012)
        cojin(s,.46,.44,.16,'tela_mostaza',T(x*.93,.5,.77,rx=58,rz=(9,-7)[i]),7,7,.01,i+7,.08)
    # cojin zigzag gris: bandas quebradas de dos tonos
    nu,nv=10,14; M=T(0,.33,.72,rx=55)
    def zz(sg):
        def f(u,v):
            x=(u-.5)*.62; pr=max(0,(1-abs(2*u-1)**4)*(1-abs(2*v-1)**4))**.42
            y=(v-.5)*.3+(.022 if round(u*nu)%2 else -.022)*math.sin(PI*v)
            return M@Vector((x,y,sg*(.006+.06*pr)))
        return f
    for sg in(1,-1):
        Vt=[zz(sg)(i/nu,j/nv) for j in range(nv+1) for i in range(nu+1)]
        for j in range(nv):
            for i in range(nu):
                a=j*(nu+1)+i; ids=(a,a+1,a+nu+2,a+nu+1)
                if sg<0: ids=ids[::-1]
                s.malla([Vt[k] for k in ids],[(0,1,2,3)],'tela_gris' if (j//2)%2 else 'sabana')
@mueble('mesilla',700)
def f(s):
    torno(s,[(.215,.14),(.232,.155),(.232,.475),(.22,.49)],'laca_petroleo',14)
    torno(s,[(.235,.49),(.245,.5),(.245,.515),(.232,.525)],'marmol_gris',14)
    s.tubo([(.233*math.cos(a),.233*math.sin(a),.32) for a in[math.radians(200+i*17.5) for i in range(9)]],.0035,'laton',3,False)
    bola(s,(0,-.245,.4),.018,'laton',8,4)
    for k in range(3):
        a=math.radians(90+120*k); s.tubo([(.185*math.cos(a),.185*math.sin(a),0),(.15*math.cos(a),.15*math.sin(a),.16)],[.01,.018],'laton',6)
    _lampara_mesa(s,0,.02,.524)
@mueble('escritorio',700)
def f(s):
    cb(s,(-.75,-.3,.72),(.75,.3,.765),'madera',.008,2)
    for x in(-.73,.69): cb(s,(x,-.28,0),(x+.04,.28,.725),'madera',.006)
    cb(s,(-.69,.22,.3),(.69,.245,.68),'madera_oscura',.004)
    cb(s,(.16,-.27,.56),(.688,.22,.718),'madera',.006); cb(s,(.3,-.287,.66),(.54,-.272,.675),'laton',.005)
    cb(s,(-.57,.08,1.0),(.57,.12,1.665),'metal_negro',.008,2)
    s.cara([(-.555,.0785,1.018),(.555,.0785,1.018),(.555,.0785,1.65),(-.555,.0785,1.65)],'pantalla')
    cb(s,(-.05,.105,.77),(.05,.135,1.05),'metal_negro',.008); cb(s,(-.22,0,.765),(.22,.22,.778),'metal_negro',.004)
    cb(s,(-.55,-.18,.765),(-.33,.06,.779),'tela_azul',.005); cb(s,(-.545,-.175,.779),(-.335,.055,.786),'colchoneta',.002)
    torno(s,[(.035,.765),(.05,.8),(.045,.87),(.025,.9),(.03,.92)],'ceramica',8,cx=.55,cy=-.02,tapa1=False)

def _grifo_col(s,x,y,z0,z1,dy):
    s.tubo([(x,y,z0),(x,y,z1-.07),(x,y+dy*.12,z1-.02),(x,y+dy*.35,z1),(x,y+dy*.7,z1),(x,y+dy*.92,z1-.02),(x,y+dy,z1-.07)],.016,'acero',5)
    torno(s,[(.03,z0),(.028,z0+.02),(.017,z0+.03)],'acero',8,cx=x,cy=y,tapa1=False)
@mueble('banera',1500)
def f(s):
    per=[(.62,.27,.0),(.69,.315,.035),(.79,.375,.17),(.855,.405,.38),(.875,.415,.56),(.872,.412,.585),(.848,.39,.598),(.822,.366,.59),(.805,.352,.55),(.75,.32,.32),(.66,.27,.17),(.52,.2,.135),(.05,.03,.13)]
    piel(s,[anillo(a,b,z,32,e=.82) for a,b,z in per],'negro_brillo',tapa1=False,mats=['negro_brillo']*5+['ceramica']*7)
    s.tubo([(.95,0,0),(.95,0,.78)],.026,'acero',10)
    s.tubo(curva([(.95,0,.76),(.93,0,.86),(.86,0,.9),(.76,0,.87),(.72,0,.8)],3),.019,'acero',10)
    for z,l in((.64,.09),(.64,-.09)):
        s.tubo([(.95,0,z),(.95,l,z)],.009,'acero',7); bola(s,(.95,l,z),.018,'acero',8,4)
    torno(s,[(.075,0),(.072,.012),(.028,.03)],'acero',14,cx=.95)
    torno(s,[(.03,.131),(.022,.138)],'acero',10,cx=.45)
    tela(s,lambda u,v:(-.62+u*.24+.01*math.sin(v*9),(.44 if v<.01 else .428 if v<.34 else .36 if v<.67 else .33)*-1+0,(.36 if v<.01 else .6 if v<.34 else .615 if v<.67 else .5)+.006*math.sin(u*14+v*3)),6,3,'sabana')
@mueble('lavabo',900)
def f(s):
    cb(s,(-.8,-.22,.3),(.8,.26,.76),'madera',.01)
    for x in(-.4,.0,.4): cb(s,(x-.002,-.224,.32),(x+.002,-.218,.74),'metal_negro',0)
    for x in(-.6,-.2,.2,.6): cb(s,(x-.08,-.238,.66),(x+.08,-.222,.675),'laton',0)
    for x in(-.76,.72): cb(s,(x,.1,0),(x+.04,.24,.31),'metal_negro',.006)
    cb(s,(-.85,-.27,.76),(.85,.28,.84),'marmol_gris',.012)
    cb(s,(-.85,.25,.83),(.85,.29,1.08),'marmol_gris',0)
    cb(s,(-.78,.262,1.07),(.78,.29,1.92),'madera_oscura',.008)
    s.cara([(-.75,.26,1.1),(.75,.26,1.1),(.75,.26,1.89),(-.75,.26,1.89)],'espejo')
    cb(s,(-.75,.245,1.9),(.75,.262,1.915),'luz_calida',.003)
    for x in(-.42,.42):
        piel(s,[anillo(a,b,z,13,x,-.03,e=.85) for a,b,z in((.13,.095,.84),(.215,.155,.875),(.245,.175,.965),(.235,.166,.975),(.19,.13,.885),(.03,.025,.865))],'negro_brillo',tapa1=False)
        torno(s,[(.022,.866),(.018,.872)],'acero',6,cx=x,cy=-.03)
        _grifo_col(s,x,.205,.84,1.13,-.17)
@mueble('inodoro',900)
def f(s):
    piel(s,[anillo(a,b,z,20,0,cy,e=.85) for a,b,cy,z in((.12,.2,.03,0),(.125,.21,.02,.03),(.11,.19,.03,.15),(.14,.23,-.02,.27),(.183,.27,-.06,.36),(.188,.275,-.06,.395),(.17,.255,-.06,.405))],'ceramica')
    piel(s,[anillo(a,b,z,22,0,-.075,e=.88) for a,b,z in((.182,.255,.404),(.19,.263,.415),(.19,.263,.43),(.183,.256,.44),(.14,.215,.448))],'ceramica')
    cb(s,(-.195,.19,.36),(.195,.37,.8),'ceramica',.035,3)
    cb(s,(-.205,.18,.795),(.205,.38,.835),'ceramica',.014,2)
    torno(s,[(.025,.834),(.023,.845)],'acero',10,cy=.28)
    cb(s,(-.09,.18,.415),(.09,.205,.445),'acero',.006)

@mueble('silla_colgante',1800)
def f(s):
    m='metal_blanco'
    s.tubo([(.53*math.cos(a),.53*math.sin(a)+.1,.028) for a in[2*PI*i/16 for i in range(17)]],.027,m,5,False)
    s.tubo([(-.52,.2,.028),(0,.62,.028),(.52,.2,.028)],.024,m,6,False)
    s.tubo(curva([(0,.62,.03),(0,.66,.8),(0,.63,1.55),(0,.45,1.95),(0,.15,2.05),(0,-.02,1.96)],2),.03,m,6)
    s.tubo([(0,-.02,1.965),(0,-.02,1.7)],.007,'acero',5,False)
    C=V3(0,-.02,1.08); a,b,c=.47,.42,.62
    def huevo(th,ph):   # th: alrededor (0 = atras), ph: de abajo (-) a arriba (+)
        return C+V3(a*math.cos(ph)*math.sin(th),b*math.cos(ph)*math.cos(th),c*math.sin(ph))
    A=math.radians(118)
    for i in range(13):   # costillas
        th=-A+2*A*i/12
        s.tubo([huevo(th,math.radians(p)) for p in(-78,-50,-20,10,40,68,90)],.011,'mimbre',3,False)
    for p in(-58,-36,-14,10,34,58):
        s.tubo([huevo(-A+2*A*i/10,math.radians(p)) for i in range(11)],.0065,'mimbre',3,False)
    marco=[huevo(A,math.radians(p)) for p in(-90,-60,-30,0,30,60,88)]+[huevo(-A,math.radians(p)) for p in(88,60,30,0,-30,-60,-90)]
    s.tubo(marco,.028,'mimbre',5,False)
    cojin(s,.66,.58,.17,'colchoneta',T(0,.02,.66),5,5,.01,3,.18,.02,bajo=.6)
    cojin(s,.58,.54,.17,'colchoneta',T(0,.27,.94,rx=75),5,4,.014,5,.08)
    cojin(s,.36,.34,.13,'tela_mostaza',T(-.13,.12,.87,rx=68,rz=18,ry=12),4,4,.01,8,.08)

@mueble('maceta_grande',200)
def f(s):
    k=math.sqrt(2); e=.25
    per=[(.34,0),(.35,.02),(.395,.77),(.4,.8),(.355,.8),(.35,.7)]
    piel(s,[anillo(r,r,z,14,e=e) for r,z in per],'crema',tapa1=False)
    piel(s,[anillo(r,r,z,14,e=e) for r,z in((.355,.72),(.2,.75))],'color_mate',tapa0=False,tapa1=True,cols=[lin((.22,.15,.1))])

# ---------------------------------------------------------------- comida y bar
FRUTA=[(.75,.08,.05),(.95,.55,.05),(.45,.65,.12),(.95,.82,.15),(.35,.05,.2),(.98,.66,.28)]
@mueble('bufe_isla',5000)
def f(s):
    rnd=random.Random(3)
    cb(s,(-1.42,-.42,.08),(1.42,.42,.86),'madera_oscura',.015,2)
    cb(s,(-1.38,-.38,0),(1.38,.38,.09),'metal_negro',.006)
    for i in range(21):   # lamas del frente y la trasera
        x=-1.35+i*.135
        for y in(-.428,): cb(s,(x-.035,y-.012,.11),(x+.035,y+.012,.83),'madera',0)
    cb(s,(-1.5,-.5,.86),(1.5,.5,.91),'marmol_gris',.012,2)
    def bandeja(x,y,w,d,m='acero'):
        piel(s,[anillo(w/2*k,d/2*k,z,16,x,y,e=.3) for k,z in((.9,.91),(1,.945),(.96,.945),(.88,.922))],m,tapa1=True)
    # fruta
    bandeja(-1.02,0,.66,.66,'madera_clara')
    for i in range(27):
        nivel=0 if i<16 else 1 if i<24 else 2; r=(.24,.15,.06)[nivel]*math.sqrt(rnd.random()); a=rnd.random()*7
        c=rnd.choice(FRUTA); rr=rnd.uniform(.036,.052)
        bola(s,(-1.02+r*math.cos(a),r*math.sin(a),.955+nivel*.058),rr,'color_brillo',5,3,lin(c),(1,1,rnd.uniform(.85,1.15)))
    for i in range(3):   # platanos
        a=i*.5-.5
        s.tubo([(-1.2+.02*i,-.24+.03*i,.945),(-1.1,-.28+a*.04,.96),(-1.0,-.27+a*.06,.95),(-.93,-.23+a*.07,.94)],[.008,.022,.022,.007],'color_brillo',5,True,lin((.93,.78,.12)))
    # pan
    bandeja(-.36,0,.52,.7,'mimbre')
    for i,(x,y,rz) in enumerate(((-.47,-.2,20),(-.27,-.17,-30),(-.4,.02,75),(-.26,.2,15),(-.48,.2,-60))):
        M=T(x,y,.955,rz=rz); n=8
        piel(s,[[(px,l*math.cos(2*PI*k/n),.042*l/.06*math.sin(2*PI*k/n)+.0) for k in range(n)] for px,l in((-.11,.02),(-.085,.05),(-.03,.062),(.04,.064),(.09,.048),(.115,.018))],'color_mate',M,cols=[lin((.62,.36,.13)),lin((.78,.52,.22)),lin((.72,.45,.18)),lin((.8,.55,.25)),lin((.6,.34,.12))])
    for i in range(4): torno(s,[(.028,.93),(.045,.95),(.038,.975),(.012,.988)],'color_mate',6,cx=-.4+(i%2)*.09+rnd.uniform(-.015,.015),cy=.04+(i//2)*.09-.13,cols=[lin((.75,.5,.2))]*3)
    # ensaladas
    for bx,by in((.24,-.19),(.24,.21)):
        torno(s,[(.09,.91),(.15,.95),(.178,1.0),(.17,1.002),(.145,.962),(.02,.945)],'ceramica',16,cx=bx,cy=by,tapa1=False)
        for i in range(30):
            r=.135*math.sqrt(rnd.random()); a=rnd.random()*7; q=V3(bx+r*math.cos(a),by+r*math.sin(a),.975+.05*(1-(r/.14)**2)+rnd.uniform(-.008,.008))
            c=lin(rnd.choice([(.3,.55,.1),(.45,.68,.15),(.62,.76,.3),(.3,.5,.12),(.8,.12,.06),(.95,.6,.1),(.45,.1,.35)]))
            u=V3(math.cos(a*3),math.sin(a*3),rnd.uniform(-.4,.4))*.037; v=V3(-math.sin(a*3),math.cos(a*3),rnd.uniform(-.4,.4))*.031
            tela(s,lambda s_,t,q=q,u=u,v=v:q+u*(2*s_-1)*(1-.5*abs(2*t-1))+v*(2*t-1)+V3(0,0,.012*abs(2*s_-1)),2,1,'color_mate',col=c,doble=False)
    # postres
    bandeja(.72,0,.46,.74)
    for i in range(3):
        for j in range(4):
            x=.6+i*.12; y=-.24+j*.16; c=[(.32,.16,.07),(.93,.85,.62),(.85,.3,.38)][(i+j)%3]
            torno(s,[(.038,.923),(.04,.962),(.036,.968)],'color_mate',6,cx=x,cy=y,cols=[lin(c)]*2,tapa0=False)
            bola(s,(x,y,.978),.015,'color_brillo',5,2,lin((.75,.05,.08) if j%2 else (.2,.1,.05)))
    # tarta
    torno(s,[(.02,.91),(.09,.92),(.016,.93),(.014,.985),(.17,.99),(.175,1.0)],'ceramica',14,cx=1.2)
    torno(s,[(.14,1.0),(.14,1.075),(.132,1.083)],'color_mate',16,cx=1.2,cols=[lin((.96,.9,.74)),lin((.98,.95,.85))])
    for i in range(6):
        a=i*PI/3; bola(s,(1.2+.1*math.cos(a),.1*math.sin(a),1.095),.018,'color_brillo',5,3,lin((.8,.05,.07)))
    # protector de vidrio
    for x in(-1.38,0,1.38):
        cb(s,(x-.012,-.012,.91),(x+.012,.012,1.33),'acero',.004); cb(s,(x-.015,-.3,1.3),(x+.015,.3,1.318),'acero',.004)
    cb(s,(-1.44,-.31,1.318),(1.44,.31,1.328),'vidrio',.003)
    for y,sg in((-.34,-1),(.34,1)):
        q=[(-1.42,y+sg*.09,1.16),(1.42,y+sg*.09,1.16),(1.42,y-sg*.03,1.318),(-1.42,y-sg*.03,1.318)]
        s.cara(q if sg<0 else q[::-1],'vidrio')

@mueble('barra_bar_botellas',4000)
def f(s):
    rnd=random.Random(11)
    cb(s,(-1.2,-.17,0),(1.2,.19,.92),'marmol_negro',.012)
    cb(s,(-1.22,-.19,.92),(1.22,.2,.96),'madera',.008)
    cb(s,(-1.2,.15,.96),(1.2,.19,2.05),'madera_oscura',.006)
    for x in(-1.2,-.4,.4,1.16): cb(s,(x,-.14,.96),(x+.04,.16,2.05),'metal_negro',.006)
    for z in(1.34,1.72):
        cb(s,(-1.18,-.13,z),(1.18,.15,z+.03),'madera',.005)
        cb(s,(-1.16,.135,z+.035),(1.16,.15,z+.055),'luz_calida',.003)
    cb(s,(-1.22,-.16,2.05),(1.22,.2,2.11),'madera',.008)
    vid=[(.04,.16,.07),(.3,.13,.02),(.62,.72,.72),(.5,.27,.05),(.05,.05,.06),(.08,.2,.35),(.75,.55,.2),(.35,.04,.06)]
    eti=[(.93,.9,.8),(.1,.1,.12),(.65,.05,.05),(.9,.72,.3),(.95,.95,.95),(.1,.25,.45)]
    k=0
    for z,cuantas in((.96,13),(1.37,14),(1.75,13)):
        for i in range(cuantas):
            x=-1.08+i*(2.16/(cuantas-1))+rnd.uniform(-.02,.02)
            if min(abs(x-a) for a in(-.38,.42))<.06: x+=.075
            y=rnd.uniform(-.06,.04); tipo=rnd.randrange(4); r=(.038,.044,.034,.048)[tipo]; h=(.31,.27,.33,.23)[tipo]
            c=lin(vid[rnd.randrange(8)]); e=lin(eti[rnd.randrange(6)]); t=lin(rnd.choice([(.05,.05,.05),(.8,.65,.3),(.6,.05,.05),(.85,.85,.85)]))
            hb=h*(.62 if tipo!=3 else .55)
            torno(s,[(r*.95,z),(r,z+h*.13),(r,z+hb*.78),(r*.93,z+hb),(r*.33,z+hb+h*.13),(r*.32,z+h*.9),(r*.37,z+h)],'color_brillo',6,cx=x,cy=y,cols=[c,e,c,c,c,t],a0=rnd.random(),tapa0=False)
    for x in(-.75,-.6,.7):
        torno(s,[(.028,.96),(.038,1.02),(.05,1.16)],'vidrio',6,cx=x,cy=-.1,tapa1=False)
    torno(s,[(.042,.96),(.045,1.13),(.04,1.15),(.015,1.19),(.02,1.22)],'acero',10,cx=.92,cy=-.09)

# ---------------------------------------------------------------- jardin y varios
@mueble('farolillo',200)
def f(s):
    torno(s,[(.09,0),(.09,.015),(.045,.03),(.042,.34),(.062,.355)],'metal_negro',9)
    torno(s,[(.048,.355),(.048,.46)],'luz_calida',10,tapa0=False,tapa1=False)
    for k in range(4):
        a=PI/4+k*PI/2; s.tubo([(.058*math.cos(a),.058*math.sin(a),.35),(.058*math.cos(a),.058*math.sin(a),.465)],.006,'metal_negro',3,False)
    torno(s,[(.072,.46),(.085,.47),(.05,.5),(.008,.515)],'metal_negro',8)
@mueble('antorcha',300)
def f(s):
    for k in range(3):
        a=math.radians(90+120*k); s.tubo([(.27*math.cos(a),.27*math.sin(a),0),(.045*math.cos(a),.045*math.sin(a),.82),(.14*math.cos(a),.14*math.sin(a),1.0)],.014,'metal_negro',4)
    torno(s,[(.04,.88),(.14,.93),(.21,1.03),(.22,1.05),(.2,1.05),(.17,1.01),(.02,.985)],'metal_negro',10,tapa1=False)
    for i,(x,y,h,r) in enumerate(((0,0,.34,.085),(-.07,.02,.22,.055),(.065,-.04,.25,.055))):
        piel(s,[anillo(r*kk,r*kk*.75,.99+h*t,5,x+.035*math.sin(t*5+i)*t,y+.025*math.sin(t*4+2*i)*t,a0=t*2) for t,kk in((0,.65),(.25,1),(.62,.45),(1,.02))],'llama')
@mueble('ducha_playa',400)
def f(s):
    for i in range(7): cb(s,(-.45,-.45+i*.132,.035),(.45,-.45+i*.132+.108,.065),'tarima',0)
    for x in(-.38,.34): cb(s,(x,-.45,0),(x+.04,.45,.036),'madera_oscura',0)
    cb(s,(-.07,.3,.06),(.07,.4,2.22),'madera_oscura',.02)
    s.tubo([(0,.3,1.95),(0,.27,2.12),(0,.14,2.2),(0,.02,2.17)],.017,'acero',6)
    torno(s,[(.085,2.115),(.09,2.13),(.03,2.165),(.018,2.19)],'acero',8,cy=.02)
    s.tubo([(0,.3,1.1),(0,.24,1.1)],.022,'acero',6); cb(s,(-.008,.225,1.04),(.008,.245,1.13),'acero',.005)
    s.tubo([(.0,.3,.42),(0,.2,.42),(0,.18,.38)],.014,'acero',4)
@mueble('tabla_padel',400)
def f(s):
    n=12; secs=[];pts=[]
    for i,(t,w) in enumerate(((0,.1),(.03,.36),(.1,.6),(.22,.76),(.4,.82),(.58,.82),(.73,.73),(.86,.52),(.95,.27),(1,.04))):
        z=.064+.16*max(0,t-.62)**2*1.6+.05*max(0,.1-t)
        pts.append((0,-1.55+3.1*t,z)); secs.append(seccion(w,.11*(1 if .02<t<.93 else .5),10,.8,.7))
    barrido(s,pts,secs,'color_brillo',col=lin((.93,.93,.9)))
    def tira(x0,x1,c,y0,y1):
        def f(u,v):
            y=y0+(y1-y0)*v; t=(y+1.55)/3.1
            return (x0+(x1-x0)*u,y,.064+.16*max(0,t-.62)**2*1.6+.0565)
        tela(s,f,1,5,'color_mate',doble=False,col=lin(c))
    tira(-.2,.2,(.12,.14,.16),-.75,.3); tira(-.05,.05,(.08,.6,.65),.42,1.0); tira(-.22,-.19,(.95,.45,.1),-1.0,.9); tira(.19,.22,(.95,.45,.1),-1.0,.9)
    s.tubo([(.28,-.85,.13),(.3,.75,.13)],.016,'metal_negro',5)
    s.tubo([(.23,-.85,.13),(.33,-.85,.13)],.018,'metal_negro',6)
    piel(s,[anillo(a,.011,0,10) for a in(1,1)][:0] or [[(.3+w*math.cos(2*PI*k/7),y,.127+.012*math.sin(2*PI*k/7)) for k in range(7)][::-1] for y,w in((.72,.018),(.84,.075),(1.02,.098),(1.14,.08),(1.19,.04))],'color_brillo',cols=[lin((.95,.45,.1))]*4)
    for x in(-.12,.12): cb(s,(x-.012,-1.2,0),(x+.012,-1.02,.02),'goma',0)
    cb(s,(-.014,-1.3,0),(.014,-1.08,.03),'goma',0)
@mueble('flotador',500)
def f(s):
    R,r=.4,.14; na,nb=30,8
    col=[lin(c) for c in((.95,.2,.35),(.98,.8,.1),(.1,.65,.85),(.95,.95,.92),(.45,.75,.2))]
    An=[[((R+r*math.cos(b))*math.cos(a),(R+r*math.cos(b))*math.sin(a),r+r*math.sin(b)) for b in[2*PI*k/nb for k in range(nb)]] for a in[2*PI*i/na for i in range(na+1)]]
    An=[A[::-1] for A in An]   # seccion antihoraria segun se avanza
    piel(s,An,'color_brillo',tapa0=False,tapa1=False,cols=[col[(i//3)%5] for i in range(na)])
    s.tubo([(R+.11,0,r+.09),(R+.125,0,r+.13)],.012,'color_brillo',6,True,lin((.95,.95,.92)))
@mueble('copa',500)
def f(s):
    torno(s,[(.038,0),(.04,.004),(.006,.01),(.005,.075),(.02,.09),(.043,.125),(.047,.17),(.041,.215),(.043,.218)],'vidrio',10,tapa1=False)
    torno(s,[(.018,.093),(.04,.126),(.043,.168),(.04,.195)],'color_brillo',9,cols=[lin((.95,.25,.08)),lin((.98,.45,.06)),lin((.99,.72,.12))])
    s.tubo([(-.008,.0,.1),(.022,.012,.23),(.032,.018,.262),(.06,.03,.272)],.0036,'color_brillo',3,True,lin((.1,.55,.6)))
    # rodaja de naranja en el borde
    for rr,esp,c in((.031,.006,(.98,.5,.03)),(.025,.007,(.99,.72,.2))):
        piel(s,[[(-.043+rr*math.cos(2*PI*k/10),y,.214+rr*math.sin(2*PI*k/10)) for k in range(10)] for y in(esp/2,-esp/2)],'color_mate',cols=[lin(c)])
    for k in range(3):
        a=k*PI*2/3+.5; s.tubo([(-.043,0,.214),(-.043+.023*math.cos(a),0,.214+.023*math.sin(a))],.0042,'color_mate',3,False,lin((.98,.55,.05)))
    bola(s,(.0,-.022,.2),.011,'color_brillo',6,4,lin((.7,.03,.05)))
    for x,y,rz in((.012,.012,20),(-.016,-.006,50)): cb(s,(-.012,-.012,-.012),(.012,.012,.012),'vidrio',.004,1,T(x,y,.19,rz=rz,rx=15))
@mueble('toallero',400)
def f(s):
    m='madera'
    for x in(-.5,.46):
        cb(s,(x,-.2,0),(x+.04,-.16,1.02),m,0); cb(s,(x,.16,0),(x+.04,.2,1.02),m,0); cb(s,(x,-.2,.98),(x+.04,.2,1.02),m,0)
    for y,z in((-.18,.97),(.18,.97),(0,1.0)): s.tubo([(-.48,y,z),(.48,y,z)],.016,m,5,False)
    cb(s,(-.47,-.19,.22),(.47,.19,.245),m,0)
    for x0,x1,mm,fase in((-.4,-.07,'sabana',0),(.06,.4,'toalla_granate',2)):
        perf=[(-.085,.62),(-.06,.82),(-.035,.99),(-.012,1.026),(.012,1.026),(.038,.99),(.055,.84),(.07,.72)]
        def fn(u,v,perf=perf,x0=x0,x1=x1,fase=fase):
            i=round(v*(len(perf)-1)); y,z=perf[i]
            return (x0+(x1-x0)*u+.006*math.sin(v*11+fase),y+.009*math.sin(u*11+fase)*(1-math.sin(PI*v)),z+(.008*math.sin(u*8+fase) if i in(0,len(perf)-1) else 0))
        tela(s,fn,3,7,mm,esp=.008)
    for x,y in((-.25,-.06),(.0,.07),(.24,-.05)):
        s.tubo([(x-.11,y,.308),(x+.11,y,.308)],.062,'sabana',7)
@mueble('cartel',150)
def f(s):
    cb(s,(-.04,-.03,0),(.04,.05,1.35),'madera_oscura',.012)
    cb(s,(-.3,-.06,.95),(.3,-.03,1.34),'madera_clara',.01)
    for x in(-.26,.26):
        for z in(.99,1.3): cb(s,(x-.009,-.066,z-.009),(x+.009,-.058,z+.009),'laton',0)
@mueble('pasamanos_piscina',300)
def f(s):
    for x in(-.28,.28):
        s.tubo([(x,-.75,0),(x,-.745,.6),(x,-.69,.79),(x,-.55,.885),(x,-.3,.9),(x,.35,.9),(x,.58,.87),(x,.71,.77),(x,.75,.6),(x,.75,0)],.021,'acero',6)
        for y in(-.75,.75): torno(s,[(.055,0),(.035,.018)],'acero',8,cx=x,cy=y,tapa1=False,tapa0=False)

# ---------------------------------------------------------------- montaje, control y fotos
NUEVOS={'toalla_granate':{"t":"rough_linen","m":0.25,"c":[0.42,0.05,0.12],"r":1,"n":1},
 'sabana':{"t":"rough_linen","m":0.6,"c":[0.97,0.97,0.95],"r":1,"n":0.25},
 'tela_crema':{"t":"rough_linen","m":0.4,"c":[0.90,0.82,0.68],"r":1,"n":0.6},
 'pantalla_tela':{"t":"rough_linen","m":0.3,"c":[0.95,0.86,0.68],"r":1,"n":0.4,"tr":0.5},
 'mimbre_oscuro':{"t":"fabric_pattern_05","m":0.2,"c":[0.20,0.14,0.10],"r":0.8,"n":1},
 'negro_brillo':{"t":"","c":[0.025,0.025,0.028],"r":0.12},
 'laca_petroleo':{"t":"","c":[0.05,0.27,0.32],"r":0.3},
 'espejo':{"t":"","c":[0.86,0.88,0.88],"r":0.02,"me":1},
 'llama':{"t":"","c":[1.0,0.5,0.1],"r":0.6,"e":[0.62,0.2,0.02]},
 'color_mate':{"t":"","c":[1,1,1],"r":0.75,"v":1},
 'color_brillo':{"t":"","c":[1,1,1],"r":0.14,"v":1}}
def pon_materiales():
    """Anade al final de mats.json los que falten, sin tocar lo demas."""
    ruta=os.path.join(comun.RAIZ,'web','datos','mats.json'); txt=open(ruta,encoding='utf8').read(); ya=json.loads(txt)
    falta=[' "%s":%s'%(k,json.dumps(v,separators=(',',':'))) for k,v in NUEVOS.items() if k not in ya]
    if falta:
        i=txt.rstrip().rfind('}'); nuevo=txt[:i].rstrip()+',\n'+',\n'.join(falta)+'\n}\n'; json.loads(nuevo); open(ruta,'w',encoding='utf8',newline='').write(nuevo)
    MATS.clear(); MATS.update(json.load(open(ruta,encoding='utf8')))
def normales(o):
    """Normales ponderadas por area: las caras planas quedan planas y el canto, redondo."""
    me=o.data; acc=[Vector() for _ in me.vertices]
    for p in me.polygons:
        if p.use_smooth:
            for v in p.vertices: acc[v]+=p.normal*p.area
    ns=[]
    for p in me.polygons:
        for v in p.vertices:
            n=acc[v].normalized() if p.use_smooth else p.normal
            if n.dot(p.normal)<.2: n=p.normal
            ns.append(n[:])
    me.normals_split_custom_set(ns)
def tris(o): return sum(len(p.vertices)-2 for p in o.data.polygons)
def construye():
    objs=[]
    for n,f in OBJ.items():
        s=Malla(n); f(s); o=s.objeto(); normales(o)
        zs=[v.co.z for v in o.data.vertices]; xs=[v.co.x for v in o.data.vertices]; ys=[v.co.y for v in o.data.vertices]
        t=tris(o); print('%-20s %5d/%-5d %s  x %.2f..%.2f  y %.2f..%.2f  z %.3f..%.2f'%(n,t,TOPE[n],'PASA' if t>TOPE[n] else 'ok  ',min(xs),max(xs),min(ys),max(ys),min(zs),max(zs)))
        objs.append(o)
    return objs
def fotos(objs,solo,caras):
    os.makedirs(TMP,exist_ok=True); S=bpy.context.scene
    s=Malla('_suelo'); s.cara([(-30,-30,-.002),(30,-30,-.002),(30,30,-.002),(-30,30,-.002)],'losa'); suelo=s.objeto()
    if caras:
        m=bpy.data.materials.new('_caras'); m.use_nodes=True; Tn=m.node_tree; L=Tn.links; Tn.nodes.clear()
        g=Tn.nodes.new('ShaderNodeNewGeometry'); a=Tn.nodes.new('ShaderNodeEmission'); a.inputs[0].default_value=(.3,.3,.32,1); b=Tn.nodes.new('ShaderNodeEmission'); b.inputs[0].default_value=(1,0,0,1)
        fr=Tn.nodes.new('ShaderNodeLayerWeight'); ra=Tn.nodes.new('ShaderNodeMapRange'); ra.inputs[3].default_value=.55; ra.inputs[4].default_value=.08; L.new(fr.outputs['Facing'],ra.inputs[0])
        cc=Tn.nodes.new('ShaderNodeCombineColor'); [L.new(ra.outputs[0],cc.inputs[i]) for i in range(3)]; L.new(cc.outputs[0],a.inputs[0])
        mx=Tn.nodes.new('ShaderNodeMixShader'); o_=Tn.nodes.new('ShaderNodeOutputMaterial'); L.new(g.outputs['Backfacing'],mx.inputs[0]); L.new(a.outputs[0],mx.inputs[1]); L.new(b.outputs[0],mx.inputs[2]); L.new(mx.outputs[0],o_.inputs[0])
        for o in objs:
            for i in range(len(o.data.materials)): o.data.materials[i]=m
    med=json.load(open(os.path.join(comun.RAIZ,'web','datos','medias.json')))['rough_linen']
    for m in bpy.data.materials:
        if MATS.get(m.name,{}).get('t')=='rough_linen' and not caras:
            for n in m.node_tree.nodes:
                if n.type=='MIX': c=n.inputs[7].default_value; n.inputs[7].default_value=[c[i]/med[i]*.9 for i in range(3)]+[1]
    for o in objs: o.hide_render=True
    for o in objs:
        if solo and o.name not in solo: continue
        o.hide_render=False
        pts=[v.co for v in o.data.vertices]; lo=Vector(min(p[i] for p in pts) for i in range(3)); hi=Vector(max(p[i] for p in pts) for i in range(3)); c=(lo+hi)/2
        d=Vector((-.55,-1,.52)).normalized(); der=d.cross(Vector((0,0,1))).normalized(); arr=der.cross(d)
        if arr.z<0: arr=-arr
        fx,fy=36/50/2,36/50/2*320/480
        dist=max(max(abs((p-c).dot(der))/fx+(p-c).dot(d),abs((p-c).dot(arr))/fy+(p-c).dot(d)) for p in pts)*1.08
        foto(os.path.join(TMP,('caras_' if caras else '')+o.name+'.png'),c+d*dist,c,lente=50,w=720 if solo else 480,h=480 if solo else 320,muestras=4 if caras else 32,sol=(40,140))
        o.hide_render=True
def main():
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    solo=next((a[7:].split(',') for a in args if a.startswith('--solo=')),None)
    limpia(); pon_materiales(); objs=construye()
    ruta=os.path.join(comun.RAIZ,'web','glb','muebles.glb'); os.makedirs(os.path.dirname(ruta),exist_ok=True)
    exporta(objs,ruta)
    if '--fotos' in args: fotos(objs,solo,False)
    if '--caras' in args: fotos(objs,solo,True)
    # comprobacion: reimportar
    esperado={o.name:tris(o) for o in objs}
    limpia(); bpy.ops.import_scene.gltf(filepath=ruta)
    hay={o.name:(o,sum(len(p.vertices)-2 for p in o.data.polygons)) for o in bpy.context.scene.objects if o.type=='MESH'}
    mal=[n for n,t in esperado.items() if n not in hay or abs(hay[n][1]-t)>t*.02 or hay[n][0].location.length>1e-4]
    print('REIMPORTADO',len(hay),'objetos,',sum(t for _,t in hay.values()),'triangulos, fallos:',mal or 'ninguno','| con color:',sum(1 for o,_ in hay.values() if o.data.color_attributes))
if __name__=='__main__': main()
