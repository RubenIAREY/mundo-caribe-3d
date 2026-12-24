"""Vehiculos por codigo. Frente hacia -Y, +X es la izquierda del conductor, unidades reales, sin marcas.
   blender -b --factory-startup -P blender/vehiculos.py [-- --fotos] [--solo=coche,bici]
   Salidas: web/glb/vehiculos.glb y web/datos/vehiculos.json.
   - En tierra: z=0 es el suelo. En agua (lancha, moto_agua): z=0 es la LINEA DE FLOTACION.
   - El cuerpo va sin ruedas; <v>_rueda es una pieza con origen en su eje (gira en X).
   - <v>_volante / <v>_manillar / bici_pedales son HIJOS del cuerpo, con el origen en su eje de giro:
     volante y manillar giran sobre su Z local de Blender (Y en el juego); pedales, sobre X."""
import sys,os,math,json,random
AQUI=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,AQUI)
import comun
from comun import *
from muebles import cb,piel,anillo,torno,bola,seccion,barrido,curva,tela,cojin,T,normales,tris
from mathutils.bvhtree import BVHTree
PI=math.pi
_cb=cb
def cb(s,a,b,m,bisel=.01,seg=1,M=None,col=None): _cb(s,a,b,m,bisel,1,M,col)
CAPT=os.path.join(comun.RAIZ,'_capturas')

NUEVOS={'pintura':{"t":"","c":[0.80,0.82,0.84],"r":0.2,"me":0.15},
 'pintura_blanca':{"t":"","c":[0.90,0.90,0.89],"r":0.22},
 'goma':{"t":"","c":[0.03,0.03,0.03],"r":0.85},
 'cromo':{"t":"","c":[0.80,0.81,0.83],"r":0.12,"me":1},
 'faro':{"t":"","c":[0.92,0.94,0.95],"r":0.06,"me":0.6,"e":[0.10,0.10,0.09]},
 'piloto':{"t":"","c":[0.55,0.02,0.02],"r":0.1,"e":[0.08,0.0,0.0]},
 'plastico_negro':{"t":"","c":[0.045,0.047,0.05],"r":0.55},
 'vidrio_coche':{"t":"","c":[0.16,0.23,0.26],"r":0.03,"op":0.34}}
def pon_materiales():
    ruta=os.path.join(comun.RAIZ,'web','datos','mats.json'); txt=open(ruta,encoding='utf8').read(); ya=json.loads(txt)
    falta=[' "%s":%s'%(k,json.dumps(v,separators=(',',':'))) for k,v in NUEVOS.items() if k not in ya]
    if falta:
        i=txt.rstrip().rfind('}'); nuevo=txt[:i].rstrip()+',\n'+',\n'.join(falta)+'\n}\n'; json.loads(nuevo); open(ruta,'w',encoding='utf8',newline='').write(nuevo)
    MATS.clear(); MATS.update(json.load(open(ruta,encoding='utf8')))

# ---------------------------------------------------------------- utiles
def V3(*a): return Vector(a)
def suave01(a,b,x):
    t=max(0,min(1,(x-a)/(b-a))); return t*t*(3-2*t)
def curvaY(tabla):
    """Interpolacion cubica monotona por tramos de [(y,valor),...] (no se pasa de largo)."""
    X=[a for a,_ in tabla]; Y=[b for _,b in tabla]; n=len(X); d=[(Y[i+1]-Y[i])/(X[i+1]-X[i]) for i in range(n-1)]
    m=[d[0]]+[0 if d[i-1]*d[i]<=0 else 2/(1/d[i-1]+1/d[i]) for i in range(1,n-1)]+[d[-1]]
    def f(y):
        y=max(X[0],min(X[-1],y)); i=0
        while i<n-2 and y>X[i+1]: i+=1
        h=X[i+1]-X[i]; t=(y-X[i])/h; t2=t*t; t3=t2*t
        return Y[i]*(2*t3-3*t2+1)+m[i]*h*(t3-2*t2+t)+Y[i+1]*(-2*t3+3*t2)+m[i+1]*h*(t3-t2)
    return f
def malla_loc(s,verts,caras,m,M=None,suave=True): s.malla(verts,caras,m,M=M,suave=suave)
def aro(s,R,r,m,n=24,lados=6,M=None,a0=0,a1=2*PI):
    """Toro en el plano XY local (eje Z)."""
    cierra=abs(a1-a0-2*PI)<1e-4; k=n if cierra else n+1
    An=[]
    for i in range(n+1):
        a=a0+(a1-a0)*i/n; c,sn=math.cos(a),math.sin(a)
        An.append([((R+r*math.cos(b))*c,(R+r*math.cos(b))*sn,r*math.sin(b)) for b in[2*PI*j/lados for j in range(lados)]])
    piel(s,An,m,M,not cierra,not cierra)
EJE_X=Matrix.Rotation(PI/2,4,'Y')     # lleva el eje Z local al eje X
def caja_r(s,a,b,m,r=.03,seg=2,M=None): cb(s,a,b,m,r,seg,M)

def rueda(nombre,R,ancho,llanta,radios=5,n=20,simple=False):
    """Rueda con origen en el eje (X). Simetrica."""
    s=Malla(nombre); M=EJE_X; h=ancho/2; ri=llanta
    perf=[(ri,-h*.78),(ri+.02,-h*.96),(R-.045,-h),(R-.013,-h*.86),(R,-h*.62),(R,-h*.36),(R-.011,-h*.29),(R,-h*.22),
          (R,h*.22),(R-.011,h*.29),(R,h*.36),(R,h*.62),(R-.013,h*.86),(R-.045,h),(ri+.02,h*.96),(ri,h*.78)]
    if simple: perf=[(ri,-h*.78),(ri+.02,-h*.96),(R-.04,-h),(R,-h*.68),(R,h*.68),(R-.04,h),(ri+.02,h*.96),(ri,h*.78)]
    torno(s,perf,'goma',n,M,tapa0=False,tapa1=False)
    torno(s,[(ri,h*.78),(ri-.026,h*.55),(ri-.026,-h*.55),(ri,-h*.78)],'cromo',n,M,tapa0=False,tapa1=False)
    for sg in(-1,1):
        z=sg*h*.74; aro(s,ri-.006,.011,'cromo',n,4,M@Matrix.Translation((0,0,z)))
        for k in range(radios):
            a=2*PI*k/radios+(0 if sg>0 else PI/radios)
            p0=V3(math.cos(a)*.05,math.sin(a)*.05,z*.98); p1=V3(math.cos(a)*(ri-.012),math.sin(a)*(ri-.012),z*.84)
            barrido(s,[p0,p1],[seccion(.042,.02,6,.6,.6),seccion(.062,.016,6,.6,.6)],'cromo',arriba=(0,0,1),M=M,tapa0=False,tapa1=False)
        torno(s,[(.072,z-sg*.018),(.06,z+sg*.008),(.002,z+sg*.018)][::(1 if sg>0 else -1)],'cromo',10,M,tapa0=False,tapa1=False)
    torno(s,[(ri-.035,-.012),(ri-.035,.012)],'metal_negro',n,M)
    torno(s,[(.05,-h*.7),(.05,h*.7)],'metal_negro',8,M,tapa0=False,tapa1=False)
    return s

def volante(nombre,R=.18):
    s=Malla(nombre)
    aro(s,R,.017,'plastico_negro',22,6)
    for a in(0,PI,1.5*PI):
        barrido(s,[(math.cos(a)*.035,math.sin(a)*.035,-.022),(math.cos(a)*R*.6,math.sin(a)*R*.6,-.008),(math.cos(a)*(R-.012),math.sin(a)*(R-.012),0)],[seccion(.045,.016,6,.6,.6)]*3,'plastico_negro')
    torno(s,[(.055,-.05),(.066,-.022),(.055,-.006),(.002,0)],'plastico_negro',14,sy=.8,tapa1=False)
    torno(s,[(.016,.001),(.012,.004),(.001,.005)],'cromo',10,tapa0=False,tapa1=False)
    s.tubo([(0,0,-.2),(0,0,-.04)],.022,'metal_negro',8,False)
    return s

def rot_volante(incl): return -(PI/2-incl)

# ---------------------------------------------------------------- carroceria por secciones
class Carroceria:
    """p: dict con curvas zbot, zbelt, ztop, ancho (medio), techo (medio ancho del techo)."""
    def __init__(s,p): s.p=p
    def perfil(s,y,recorte=True):
        p=s.p; zb=p['zbot'](y); zl=p['zbelt'](y); zt=max(p['ztop'](y),zl+.02); w=p['ancho'](y); ws=w-.045; wr=min(p['techo'](y),w-.11)
        q=[(ws-.13,zb),(ws-.02,zb+.008),(ws,zb+.075),(ws+.012,zb+.14),(w-.014,zb+(zl-zb)*.5),(w,zb+(zl-zb)*.7),(w-.01,zl-.085),(w-.026,zl-.03),(w-.05,zl),(w-.066,zl+.014)]
        x9,z9=q[-1]; h=zt-zl; a=suave01(.04,.16,h); f=min(1,h/.45)
        # capo / maletero
        capo=[(x9+(0-x9)*t,z9+(zt-z9)*math.sin(t*PI/2)) for t in(.04,.09,.14,.2,.42,.68,1.0)]
        # habitaculo
        xr=x9-.02+(wr-(x9-.02))*f; zr=zt-.02-.065*f
        cab=[(x9+(xr-x9)*.35+.012*f,z9+(zr-z9)*.35),(x9+(xr-x9)*.68+.012*f,z9+(zr-z9)*.68),(x9+(xr-x9)*.95+.004*f,z9+(zr-z9)*.95),
             (xr-.022*f,zr+.028*f+.004),(xr-.075,zt-.022),(xr*.55,zt-.005),(0,zt)]
        q+=[(c[0]+(k[0]-c[0])*a,c[1]+(k[1]-c[1])*a) for c,k in zip(capo,cab)]
        if recorte:
            for yw,R,zw in p['pasos']:
                d=abs(y-yw)
                if d<R:
                    za=zw+math.sqrt(R*R-d*d)
                    q=[(x,max(z,za+i*.004) if i<8 else z) for i,(x,z) in enumerate(q)]
        return q
    def anillo(s,y,idx=None,recorte=True):
        q=s.perfil(y,recorte); idx=idx or list(range(len(q)))
        der=[(q[i][0],y,q[i][1]) for i in idx]
        return der+[(-x,yy,z) for x,yy,z in der[-2::-1]]   # de abajo-izquierda (+X) por arriba a abajo (-X)
    def construye(s,M_,ys,mat_f,idx=None,recorte=True):
        """mat_f(banda,y,lado)->material. banda = indice del perfil completo."""
        idx=idx or list(range(17)); An=[s.anillo(y,idx,recorte) for y in ys]; n=len(An[0]); base=len(M_.v); K=len(idx)-1
        for R in An: M_.v+=R
        for i in range(len(ys)-1):
            ym=(ys[i]+ys[i+1])/2
            for k in range(n-1):
                b=k if k<K else n-2-k; lado=1 if k<K else -1
                ids=(i*n+k,(i+1)*n+k,(i+1)*n+k+1,i*n+k+1)   # normal hacia fuera
                m=mat_f(idx[b],ym,lado,ys[i+1]-ys[i])
                M_.f.append(tuple(base+j for j in ids)); M_.m.append(M_._mi(m)); M_.uv.append(None); M_.suave.append(True); M_.col.append(None)
        return An
    def testero(s,M_,anillo_,sentido,mat_f,sub=8,bombeo=.045):
        """Cierra un extremo con una rejilla entre cada punto del perfil y su simetrico. sentido: -1 delante, 1 detras."""
        n=len(anillo_); K=n//2; base=len(M_.v); zs=[p[2] for p in anillo_[:K+1]]
        for i in range(K+1):
            x,y,z=anillo_[i]; fz=math.sin(PI*(i+.6)/(K+1.2))
            for j in range(sub+1):
                u=1-2*j/sub; M_.v.append((x*u,y+sentido*bombeo*(1-u*u)*(.35+.65*fz),z+(0 if i<K else 0)))
        W=sub+1
        for i in range(K):
            for j in range(sub):
                ids=(i*W+j,i*W+j+1,(i+1)*W+j+1,(i+1)*W+j)
                if sentido<0: ids=ids[::-1]
                M_.f.append(tuple(base+k for k in ids)); M_.m.append(M_._mi(mat_f(i,(zs[i]+zs[i+1])/2,(j+.5)/sub*2-1))); M_.uv.append(None); M_.suave.append(True); M_.col.append(None)
    def forro(s,M_,An,ys,mat_f,desde,hasta,grosor=.035):
        """Cara interior de la chapa (para que desde dentro o por la ventanilla no se vea el vacio)."""
        n=len(An[0]); K=n//2
        def dentro(p):
            x,y,z=p; return (x-math.copysign(min(abs(x),grosor),x),y,z-grosor*suave01(.3,0,abs(x)) if z>1.0 else z)
        for i in range(len(ys)-1):
            ym=(ys[i]+ys[i+1])/2
            if not desde<ym<hasta or ys[i+1]-ys[i]<.012: continue
            for k in range(n-1):
                b=k if k<K else n-2-k
                m=mat_f(b,ym,1 if k<K else -1,ys[i+1]-ys[i])
                if m.startswith('vidrio'): continue
                q=[An[i][k],An[i][k+1],An[i+1][k+1],An[i+1][k]]
                M_.cara([dentro(p) for p in q],'tela_gris' if b>=12 else 'plastico_negro',suave=True)

def estaciones(y0,y1,paso,cortes=(),pasos=(),juntas=(),fino=.035):
    ys={y0,y1}
    y=y0
    while y<y1: ys.add(round(y,4)); y+=paso
    for c in cortes: ys.add(c)
    for yw,R,_ in pasos:
        y=yw-R
        while y<=yw+R: ys.add(round(y,4)); y+=fino if abs(y-yw)<R*.7 else fino*.5
        ys|={yw-R,yw+R}
    for j in juntas: ys|={round(j-.0045,4),round(j+.0045,4)}
    L=sorted(ys); R=[L[0]]
    esp=set()
    for j in juntas: esp|={round(j-.0045,4),round(j+.0045,4)}
    for y in L[1:]:
        if y-R[-1]>.012 or y in esp: R.append(y)
        elif y in cortes: R[-1]=y
    return R

def parche(bvh,s,m,esquinas,dirY,off,nu=8,nv=4,redondo=.25,borde=None,rb=.009):
    """Pieza pegada a la carroceria: cuadrilatero (x,z) proyectado desde delante (dirY=1) o detras (-1).
       esquinas: abajo-int, abajo-ext, arriba-ext, arriba-int."""
    def xz(u,v):
        a,b,c,d=[Vector(e) for e in esquinas]; return a.lerp(b,u).lerp(d.lerp(c,u),v)
    def pt(q):
        h=bvh.ray_cast(Vector((q[0],-6*dirY,q[1])),Vector((0,dirY,0)))
        if h[0] is None:
            h=bvh.find_nearest(Vector((q[0],-2.6*dirY,q[1])))
        return Vector((q[0],h[0].y-dirY*off,q[1]))
    def uv(i,j):
        a,b=2*i/nu-1,2*j/nv-1
        if redondo:
            n=2/redondo if redondo>.4 else 4; m_=max(abs(a),abs(b))
            if m_: k=m_/(abs(a)**n+abs(b)**n)**(1/n); a*=k; b*=k
        return xz((a+1)/2,(b+1)/2)
    P_=[pt(uv(i,j)) for j in range(nv+1) for i in range(nu+1)]; W=nu+1
    F=[(j*W+i,j*W+i+1,(j+1)*W+i+1,(j+1)*W+i) for j in range(nv) for i in range(nu)]
    a,b,c=P_[F[0][0]],P_[F[0][1]],P_[F[0][2]]
    if (b-a).cross(c-a).y*dirY>0: F=[f[::-1] for f in F]
    s.malla(P_,F,m,suave=True)
    cont=[P_[i] for i in range(W)]+[P_[j*W+nu] for j in range(1,nv+1)]+[P_[nv*W+i] for i in range(nu-1,-1,-1)]+[P_[j*W] for j in range(nv-1,-1,-1)]
    if borde: s.tubo(cont,rb,borde,5,False)
    return P_

def faro_delantero(bvh,s,esq):
    parche(bvh,s,'plastico_negro',esq,1,.004,8,4,redondo=.6,borde='plastico_negro',rb=.008)
    a,b,c,d=[Vector(e) for e in esq]
    def q(u,v): return a.lerp(b,u).lerp(d.lerp(c,u),v)
    def y_(p):
        h=bvh.ray_cast(Vector((p.x,-6,p.y)),Vector((0,1,0))); return h[0].y if h[0] else -2
    P0=q(.68,.45); M=Matrix.Translation((P0.x,y_(P0)-.006,P0.y))@Matrix.Rotation(PI/2,4,'X')
    aro(s,.026,.005,'cromo',10,4,M); torno(s,[(.026,0),(.016,.005),(.002,.007)],'faro',10,M,tapa0=False,tapa1=False)
    tira=[q(.08,.72),q(.36,.79),q(.64,.83),q(.90,.82)]
    s.tubo([(p.x,y_(p)-.012,p.y) for p in tira],.007,'faro',5)
    parche(bvh,s,'cromo',[q(.10,.16),q(.50,.14),q(.50,.36),q(.12,.34)],1,.009,4,2,redondo=.6)
    parche(bvh,s,'vidrio_coche',esq,1,.02,8,4,redondo=.6)

def matricula(bvh,s,z,dirY,w=.52,h=.115):
    pts=[]
    for i in range(7):
        x=-w/2+w*i/6
        for dz in(-h/2,0,h/2):
            hh=bvh.ray_cast(Vector((x,-6*dirY,z+dz)),Vector((0,dirY,0)))
            if hh[0]: pts.append(hh[0].y)
    y=(min(pts) if dirY>0 else max(pts))-dirY*.008
    a,b=sorted((y,y+dirY*.022))
    cb(s,(-w/2,a,z-h/2),(w/2,b,z+h/2),'plastico_negro',.008)
    a,b=sorted((y-dirY*.004,y+dirY*.004))
    cb(s,(-w/2+.012,a,z-h/2+.012),(w/2-.012,b,z+h/2-.012),'pintura_blanca',.003)

def asiento(s,x,y,zs,ancho=.46,respaldo=.64,cabeza=True,m='tela_gris',base=None):
    """zs: punto de referencia del asiento (la cara de arriba del cojin queda en zs+0,42)."""
    top=zs+.42
    cb(s,(x-ancho/2,y-.27,top-.11),(x+ancho/2,y+.19,top),m,.045,2)
    for sg in(-1,1): cb(s,(x+sg*ancho/2-.045,y-.25,top-.09),(x+sg*ancho/2+.045,y+.17,top+.035),m,.035,2)
    M=T(x,y+.19,top-.06,rx=-14)
    cb(s,(-ancho/2+.01,-.02,0),(ancho/2-.01,.11,respaldo),m,.05,2,M=M)
    for sg in(-1,1): cb(s,(sg*ancho/2-.05,-.05,.05),(sg*ancho/2+.04,.09,respaldo*.82),m,.035,2,M=M)
    if cabeza:
        for sg in(-1,1): s.tubo([M@Vector((sg*.06,.06,respaldo-.02)),M@Vector((sg*.06,.06,respaldo+.06))],.009,'cromo',5,False)
        cb(s,(-.11,.02,respaldo+.04),(.11,.11,respaldo+.19),m,.035,2,M=M)
    if base is not None: cb(s,(x-ancho*.35,y-.18,base),(x+ancho*.35,y+.12,top-.09),'plastico_negro',.02)

def retrovisor(s,x,y,z,sg):
    M=Matrix.Translation((x,y,z))
    barrido(s,[(-sg*.14,0,-.06),(-sg*.07,-.005,-.035),(0,0,-.02)],[seccion(.05,.025,8)]*3,'plastico_negro',M=M)
    An=[]
    for yy,k,zz in((-.07,.35,0),(-.055,.75,0),(-.02,.98,0),(.02,1,0),(.042,.96,0)):
        An.append(anillo(.1*k,.066*k,0,14,e=.65))
        An[-1]=[(a,yy,b+zz) for a,b,_ in An[-1]][::-1]
    piel(s,An,'pintura',M,True,False)
    s.malla([(a*.98,.043,b*.97) for a,b,_ in anillo(.096,.063,0,14,e=.65)],[tuple(range(14))],'espejo',M=M,suave=False)
    aro_=[(a*.99,.043,b*.99) for a,b,_ in anillo(.099,.066,0,14,e=.65)]
    s.tubo([M@Vector(p) for p in aro_+aro_[:1]],.006,'plastico_negro',5,False)

def paso_rueda(s,C,yw,R,zw):
    """Aleta de plastico por el canto del paso de rueda y hueco oscuro por dentro."""
    for sg in(-1,1):
        pts=[]
        for i in range(15):
            a=PI*(i/14); y=yw-math.cos(a)*R; z=zw+math.sin(a)*R
            q=C.perfil(y,False); x=q[2][0]
            for (x0,z0),(x1,z1) in zip(q[1:8],q[2:9]):
                if z0<=z<=z1: x=x0+(x1-x0)*(z-z0)/max(1e-4,z1-z0)
            if z<q[1][1]: continue
            pts.append(V3(sg*(x-.004),y,z))
        s.tubo(pts,.024,'plastico_negro',5)
        xo=C.p['ancho'](yw)-.07; xi=xo-.27
        V=[];F=[]
        for i in range(13):
            a=PI*i/12; y=yw-math.cos(a)*(R-.008); z=zw+math.sin(a)*(R-.008); V+=[(sg*xi,y,z),(sg*xo,y,z)]
        for i in range(12):
            f=(2*i,2*i+1,2*i+3,2*i+2); F.append(f if sg>0 else f[::-1])
        s.malla(V,F,'plastico_negro',suave=True)
        s.cara([(sg*xi,y,z) for _,y,z in V[0::2]][::(sg)],'plastico_negro')

def bvh_de(s,hasta=None):
    return BVHTree.FromPolygons([Vector(v) for v in s.v],s.f[:hasta] if hasta else s.f)

def limpiaparabrisas(bvh,s,x0,y0,x1,y1):
    pts=[]
    for i in range(7):
        t=i/6; x=x0+(x1-x0)*t; y=y0+(y1-y0)*t
        h=bvh.ray_cast(Vector((x,y,4)),Vector((0,0,-1)))
        if h[0]: pts.append(h[0]+V3(0,-.004,.008))
    s.tubo(pts,.008,'plastico_negro',5)

# ---------------------------------------------------------------- coche
R_C=.315
def datos_coche():
    pasos=[(-1.30,.385,R_C),(1.27,.385,R_C)]
    return dict(pasos=pasos,
        zbot=curvaY([(-2.0,.30),(-1.82,.23),(-1.0,.21),(1.0,.215),(1.75,.27),(2.0,.36)]),
        zbelt=curvaY([(-2.0,.66),(-1.88,.735),(-1.45,.82),(-.93,.905),(-.2,.935),(.8,.975),(1.55,1.035),(1.88,1.02),(2.0,.95)]),
        ztop=curvaY([(-2.0,.69),(-1.88,.775),(-1.45,.875),(-.95,.945),(-.62,1.17),(-.3,1.39),(-.05,1.485),(.35,1.525),(.95,1.505),(1.45,1.43),(1.62,1.36),(1.9,1.085),(2.0,.97)]),
        ancho=curvaY([(-2.0,.66),(-1.9,.765),(-1.65,.845),(-1.2,.885),(-.5,.875),(.3,.875),(1.3,.888),(1.75,.855),(1.93,.79),(2.0,.71)]),
        techo=curvaY([(-2.0,.66),(-.9,.7),(-.2,.63),(.6,.63),(1.45,.6),(1.9,.64),(2.0,.64)]))
def mat_coche(b,y,lado,dy):
    junta=dy<.011
    if b<=1: return 'plastico_negro'
    if b<=2 and (y<-1.7 or y>1.66): return 'plastico_negro'
    if junta and 2<=b<=7 and (abs(y+.80)<.01 or abs(y-.26)<.01 or abs(y-1.20)<.01): return 'plastico_negro'
    if b==8: return 'plastico_negro' if -.80<y<1.40 else 'pintura'
    if 9<=b<=11:
        if .215<y<.315: return 'plastico_negro'
        if -.76<y<1.34: return 'vidrio_coche'
        return 'pintura'
    if b==12 and -.76<y<1.36: return 'plastico_negro'
    if b>=13:
        if -.90<y<-.25 or 1.56<y<1.89: return 'vidrio_coche'
        if (-.93<y<=-.90 or -.25<=y<-.215 or 1.53<y<=1.56 or 1.89<=y<1.92) : return 'plastico_negro'
    return 'pintura'
CORTES_C=(-1.96,-1.92,1.92,1.96,-.93,-.90,-.80,-.76,-.25,-.215,.215,.315,1.34,1.36,1.40,1.53,1.56,1.89,1.92,-1.7,1.66)

def coche():
    p=datos_coche(); C=Carroceria(p); s=Malla('coche')
    ys=estaciones(-2.0,2.0,.115,CORTES_C,p['pasos'],(-.80,.26,1.20),fino=.07)
    An=C.construye(s,ys,mat_coche)
    C.testero(s,An[0],-1,lambda i,z,u:'plastico_negro' if i<3 else 'pintura',10,.06)
    C.testero(s,An[-1],1,lambda i,z,u:'plastico_negro' if i<4 else 'pintura',10,.05)
    bvh=bvh_de(s)
    C.forro(s,An,ys,mat_coche,-.95,1.93)
    for yw,R,zw in p['pasos']: paso_rueda(s,C,yw,R,zw)
    # bajos y suelo
    cb(s,(-.62,-1.86,.22),(.62,1.86,.25),'plastico_negro',0)
    cb(s,(-.80,-.92,.23),(.80,.90,.255),'plastico_negro',0)
    for sg in(-1,1):
        faro_delantero(bvh,s,[(sg*.39,.635),(sg*.68,.66),(sg*.725,.745),(sg*.40,.70)])
        parche(bvh,s,'piloto',[(sg*.54,.80),(sg*.76,.78),(sg*.73,1.01),(sg*.56,1.0)],-1,.006,5,6,borde='plastico_negro')
        parche(bvh,s,'faro',[(sg*.56,.855),(sg*.735,.845),(sg*.73,.875),(sg*.565,.885)],-1,.010,4,1,redondo=0)
        parche(bvh,s,'plastico_negro',[(sg*.48,.33),(sg*.66,.34),(sg*.69,.44),(sg*.5,.45)],1,.004,4,3)
        parche(bvh,s,'faro',[(sg*.53,.37),(sg*.63,.375),(sg*.635,.405),(sg*.535,.405)],1,.014,4,2,borde='cromo',rb=.005)
        retrovisor(s,sg*.955,-.70,1.015,sg)
        for y in(.07,1.02):
            x=p['ancho'](y)-.008; z=p['zbelt'](y)-.095
            cb(s,(min(sg*x,sg*(x+.02)),y,z-.018),(max(sg*x,sg*(x+.02)),y+.14,z+.018),'cromo',.012,2)
        limpiaparabrisas(bvh,s,sg*.52,-.86,-sg*.02+.02,-.80)
    parche(bvh,s,'plastico_negro',[(-.34,.55),(.34,.55),(.38,.69),(-.38,.69)],1,.004,10,3,borde='cromo',rb=.008)
    for z in(.585,.62,.655): parche(bvh,s,'cromo',[(-.33,z-.006),(.33,z-.006),(.34,z+.006),(-.34,z+.006)],1,.010,10,1,redondo=0)
    parche(bvh,s,'plastico_negro',[(-.40,.31),(.40,.31),(.36,.43),(-.36,.43)],1,.004,10,2)
    matricula(bvh,s,.485,1); matricula(bvh,s,.80,-1)
    parche(bvh,s,'piloto',[(-.2,.40),(.2,.40),(.2,.43),(-.2,.43)],-1,.008,6,1)
    s.tubo([(-.45,1.80,.27),(-.45,2.02,.27)],.035,'cromo',10,False)
    s.tubo([(0,1.30,1.50),(0,1.46,1.64)],[.01,.004],'plastico_negro',5)
    # interior
    for x in(.37,-.37): asiento(s,x,.12,.15,.46,.62,True,base=.25)
    cb(s,(-.70,.80,.42),(.70,1.33,.57),'tela_gris',.05,2)
    cb(s,(-.70,-.02,0),(.70,.13,.55),'tela_gris',.055,2,M=T(0,1.29,.50,rx=-17))
    for x in(.38,-.38): cb(s,(x-.11,1.46,1.04),(x+.11,1.54,1.17),'tela_gris',.03,2)
    cb(s,(-.74,1.45,.93),(.74,1.80,.955),'plastico_negro',.008)
    cb(s,(-.62,.84,.25),(.62,1.3,.43),'plastico_negro',.02)
    cb(s,(-.76,-.93,.62),(.76,-.55,.90),'plastico_negro',.09,2)
    cb(s,(-.78,-.93,.25),(.78,-.86,.66),'plastico_negro',.02)
    cb(s,(.19,-.62,.86),(.55,-.50,.955),'plastico_negro',.04,2)
    for x in(.29,.45): aro(s,.04,.005,'cromo',14,4,T(x,-.497,.91,rx=90))
    cb(s,(-.14,-.565,.70),(.14,-.535,.87),'negro_brillo',.012)
    for x in(-.58,-.24,.66): aro(s,.038,.009,'cromo',12,5,T(x,-.545,.80,rx=90))
    cb(s,(-.13,-.58,.25),(.13,.36,.46),'plastico_negro',.04,2)
    s.tubo([(0,-.3,.44),(0,-.34,.58)],.012,'cromo',6); bola(s,(0,-.34,.60),.03,'plastico_negro',8,5)
    cb(s,(-.09,.62,1.335),(.09,.66,1.39),'plastico_negro',.015) if False else None
    cb(s,(-.085,-.21,1.345),(.085,-.175,1.395),'plastico_negro',.012)
    # volante como hijo
    v=volante('coche_volante'); v.pos=(.37,-.25,.91); v.rx=rot_volante(.37)
    info=dict(largo=4.08,ancho=2.12,alto=1.55,tipo='rueda',puertas_lado='izquierda',vmax=38,acel=4.2,giro_max=.6,
        ruedas=[[x,y,R_C,R_C,d] for y,d in((-1.30,1),(1.27,0)) for x in(.765,-.765)],
        asientos=[[.37,.12,.15],[-.37,.12,.15],[.37,1.0,.15],[-.37,1.0,.15]],volante=[.37,-.25,.91,.37])
    return dict(cuerpo=s,hijos=[v],rueda=rueda('coche_rueda',R_C,.205,.215,5,20),info=info,l1=l1_carroceria('coche',C,p,-2.0,2.0,mat_coche,info,.205,CORTES_L1=(-.90,-.76,-.25,.215,.315,1.34,1.53,1.56,1.89)))

def l1_carroceria(nombre,C,p,y0,y1,mat_f,info,ancho_rueda,CORTES_L1=()):
    s=Malla(nombre+'_l1'); ys=set(CORTES_L1)|{y0,y1,y0+.14,y1-.14}
    for yw,R,_ in p['pasos']: ys|={yw-R,yw-R*.7,yw,yw+R*.7,yw+R}
    y=y0+.45
    while y<y1-.3:
        if all(abs(y-a)>.2 for a in ys): ys.add(y)
        y+=.35
    ys=sorted(ys); L=[ys[0]]
    for y in ys[1:]:
        if y-L[-1]>.045: L.append(y)
    idx=[0,2,5,8,12,14,16]
    def mf(b,y,lado,dy):
        m=mat_f({8:9}.get(b,b),y,lado,.1)
        return 'negro_brillo' if m.startswith('vidrio') else m
    An=C.construye(s,L,mf,idx)
    C.testero(s,An[0],-1,lambda i,z,u:'plastico_negro' if i<1 else 'pintura',2,.05)
    C.testero(s,An[-1],1,lambda i,z,u:'plastico_negro' if i<1 else 'pintura',2,.04)
    for x,y,z,r,_ in info['ruedas']:
        M=Matrix.Translation((x,y,z))@EJE_X
        torno(s,[(r*.9,-ancho_rueda/2),(r,-ancho_rueda*.25),(r,ancho_rueda*.25),(r*.9,ancho_rueda/2)],'goma',10,M,tapa0=False,tapa1=False)
        for sg in(-1,1):
            R=anillo(r*.9,r*.9,sg*ancho_rueda/2,10)
            s.malla(R if sg>0 else R[::-1],[tuple(range(10))],'goma',M=M,suave=False)
            R=anillo(r*.62,r*.62,sg*(ancho_rueda/2+.004),8)
            s.malla(R if sg>0 else R[::-1],[tuple(range(8))],'cromo',M=M,suave=False)
    yf=y0-.052; yt=y1+.042
    zl=p['zbelt'](y0)
    for sg in(-1,1):
        x=sg*p['ancho'](y0)*.72
        s.cara([(x-.12,yf,zl-.09),(x+.12,yf,zl-.09),(x+.12,yf,zl-.01),(x-.12,yf,zl-.01)],'faro')
        x=sg*p['ancho'](y1)*.82; z=p['zbelt'](y1)
        s.cara([(x+.08,yt,z-.2),(x-.08,yt,z-.2),(x-.08,yt,z-.01),(x+.08,yt,z-.01)],'piloto')
    return s

# ---------------------------------------------------------------- furgoneta (minibus de 8 plazas)
R_F=.345
def datos_furgo():
    pasos=[(-1.66,.425,R_F),(1.52,.425,R_F)]
    return dict(pasos=pasos,
        zbot=curvaY([(-2.5,.36),(-2.3,.29),(-1.0,.28),(1.6,.29),(2.5,.42)]),
        zbelt=curvaY([(-2.5,.84),(-2.34,.99),(-1.95,1.15),(-1.5,1.22),(-.5,1.25),(2.3,1.27),(2.5,1.25)]),
        ztop=curvaY([(-2.5,.87),(-2.34,1.05),(-1.98,1.24),(-1.72,1.56),(-1.35,2.02),(-1.1,2.17),(-.6,2.25),(1.9,2.25),(2.35,2.20),(2.5,2.10)]),
        ancho=curvaY([(-2.5,.80),(-2.38,.90),(-2.05,.965),(-1.5,.985),(2.1,.985),(2.4,.955),(2.5,.91)]),
        techo=curvaY([(-2.5,.8),(-1.9,.86),(-1.2,.82),(2.2,.83),(2.5,.80)]))
PILARES_F=((-.66,-.56),(.42,.52),(1.45,1.55))
def mat_furgo(b,y,lado,dy):
    junta=dy<.011
    if b<=2: return 'plastico_negro' if b<=1 or y<-2.2 or y>2.25 else 'pintura'
    if junta and 3<=b<=8:
        if abs(y+1.55)<.01 or abs(y+.61)<.01: return 'plastico_negro'
        if lado<0 and abs(y-.47)<.01: return 'plastico_negro'
    if b==8: return 'plastico_negro' if -1.52<y<2.30 else 'pintura'
    if 9<=b<=11:
        for a,c in PILARES_F:
            if a<y<c: return 'plastico_negro'
        if -1.50<y<2.26: return 'vidrio_coche'
        return 'pintura'
    if b==12 and -1.50<y<2.28: return 'plastico_negro'
    if b>=13:
        if -1.93<y<-1.20: return 'vidrio_coche'
        if -1.97<y<=-1.93 or -1.20<=y<-1.16: return 'plastico_negro'
    return 'pintura'
def furgoneta():
    p=datos_furgo(); C=Carroceria(p); s=Malla('furgoneta')
    cortes=[-1.97,-1.93,-1.55,-1.52,-1.50,-1.20,-1.16,2.26,2.28,2.30,-2.2,2.25]+[v for a in PILARES_F for v in a]
    ys=estaciones(-2.5,2.5,.18,cortes,p['pasos'],(-1.55,-.61,.47),fino=.08)
    An=C.construye(s,ys,mat_furgo)
    C.testero(s,An[0],-1,lambda i,z,u:'plastico_negro' if i<3 else 'pintura',10,.07)
    def tras(i,z,u):
        if i<3: return 'plastico_negro'
        if 9<=i<=11 and abs(u)<.9: return 'plastico_negro' if abs(u)<.03 else 'vidrio_coche'
        if i==8 and abs(u)<.92: return 'plastico_negro'
        return 'pintura'
    C.testero(s,An[-1],1,tras,16,.03)
    bvh=bvh_de(s)
    C.forro(s,An,ys,mat_furgo,-1.97,2.47)
    for yw,R,zw in p['pasos']: paso_rueda(s,C,yw,R,zw)
    cb(s,(-.68,-2.34,.30),(.68,2.34,.36),'plastico_negro',0)
    cb(s,(-.90,-1.20,.55),(.90,2.40,.585),'plastico_negro',0)
    cb(s,(-.62,-1.99,.55),(.62,-1.20,.585),'plastico_negro',0)
    cb(s,(-.90,-1.22,.36),(.90,-1.19,.57),'plastico_negro',0)
    for sg in(-1,1):
        faro_delantero(bvh,s,[(sg*.50,.75),(sg*.79,.79),(sg*.85,.93),(sg*.50,.87)])
        parche(bvh,s,'piloto',[(sg*.73,.84),(sg*.87,.84),(sg*.87,1.22),(sg*.74,1.22)],-1,.008,3,8,borde='plastico_negro')
        parche(bvh,s,'faro',[(sg*.745,.97),(sg*.865,.97),(sg*.865,1.0),(sg*.745,1.0)],-1,.012,3,1,redondo=0)
        parche(bvh,s,'faro',[(sg*.62,.45),(sg*.75,.455),(sg*.75,.50),(sg*.62,.50)],1,.012,4,2,borde='cromo',rb=.006)
        # retrovisores verticales
        s.tubo([(sg*.93,-1.78,1.22),(sg*1.12,-1.82,1.33)],.022,'plastico_negro',8)
        cb(s,(min(sg*1.07,sg*1.19),-1.86,1.27),(max(sg*1.07,sg*1.19),-1.775,1.60),'plastico_negro',.035,2)
        cb(s,(min(sg*1.08,sg*1.18),-1.779,1.30),(max(sg*1.08,sg*1.18),-1.771,1.57),'espejo',.003)
        for y in(-.79,-.50 if sg<0 else -.79):
            cb(s,(min(sg*.965,sg*.99),y,1.10),(max(sg*.965,sg*.99),y+.17,1.14),'cromo',.012,2)
        limpiaparabrisas(bvh,s,sg*.55,-1.89,-sg*.03,-1.84)
        for y in(-.9,1.0): s.tubo([(sg*.62,y,2.23),(sg*.62,y,2.33)],.018,'metal_negro',6)
        s.tubo([(sg*.62,-1.0,2.33),(sg*.62,2.0,2.33)],.018,'cromo',8)
        s.tubo([(sg*.99,-.55,.47),(sg*.99,.75,.47)],.028,'plastico_negro',8) if sg<0 else None
    for sg in(-1,1): cb(s,(min(sg*.975,sg*.993),-1.42,.90),(max(sg*.975,sg*.993),2.20,.955),'pintura_blanca',.004)
    s.tubo([(-1.0,.55,1.17),(-1.0,2.2,1.17)],.014,'plastico_negro',6)
    for y in(-.9,0,1.0,2.0): s.tubo([(-.62,y,2.33),(.62,y,2.33)],.012,'cromo',6,False)
    cb(s,(-.45,.2,2.24),(.45,1.2,2.37),'pintura_blanca',.06,2)
    parche(bvh,s,'plastico_negro',[(-.45,.76),(.45,.76),(.50,.93),(-.50,.93)],1,.004,10,3,borde='cromo',rb=.009)
    for z in(.805,.845,.885): parche(bvh,s,'cromo',[(-.43,z-.007),(.43,z-.007),(.44,z+.007),(-.44,z+.007)],1,.012,10,1,redondo=0)
    parche(bvh,s,'plastico_negro',[(-.55,.40),(.55,.40),(.50,.56),(-.50,.56)],1,.004,10,2)
    matricula(bvh,s,.66,1); matricula(bvh,s,.90,-1)
    s.tubo([(.035,2.54,1.0),(.035,2.55,1.19)],.012,'cromo',6)
    cb(s,(-.75,2.46,.36),(.75,2.60,.46),'plastico_negro',.025,2)
    s.tubo([(-.5,2.2,.33),(-.5,2.52,.33)],.04,'cromo',10,False)
    Z=.50
    A=[[.48,-1.13,Z],[-.48,-1.13,Z],[.55,-.05,Z],[0,-.05,Z],[-.55,-.05,Z],[.55,.95,Z],[0,.95,Z],[-.55,.95,Z]]
    for x,y,z in A[:2]: asiento(s,x,y,z,.50,.64,True,base=.58)
    for x,y,z in A[2:]: asiento(s,x,y,z,.48,.60,True,'tela_azul',base=.58)
    cb(s,(-.90,-1.98,.92),(.90,-1.56,1.17),'plastico_negro',.10,2)
    cb(s,(-.90,-2.0,.57),(.90,-1.93,.95),'plastico_negro',.02)
    cb(s,(.3,-1.66,1.13),(.66,-1.54,1.23),'plastico_negro',.04,2)
    cb(s,(-.18,-1.57,.92),(.16,-1.545,1.12),'negro_brillo',.01)
    s.tubo([(.05,-1.5,.95),(.07,-1.42,1.12)],.012,'cromo',6); bola(s,(.07,-1.42,1.135),.032,'plastico_negro',8,5)
    cb(s,(-.09,-1.17,2.03),(.09,-1.135,2.08),'plastico_negro',.012)
    v=volante('furgoneta_volante',.19); v.pos=(.48,-1.50,1.26); v.rx=rot_volante(.37)
    info=dict(largo=5.14,ancho=2.38,alto=2.39,tipo='rueda',puertas_lado='izquierda',vmax=32,acel=3.0,giro_max=.55,
        ruedas=[[x,y,R_F,R_F,d] for y,d in((-1.66,1),(1.52,0)) for x in(.855,-.855)],asientos=A,volante=[.48,-1.50,1.26,.37])
    return dict(cuerpo=s,hijos=[v],rueda=rueda('furgoneta_rueda',R_F,.225,.23,5,20),info=info,l1=l1_carroceria('furgoneta',C,p,-2.5,2.5,mat_furgo,info,.225,CORTES_L1=(-1.93,-1.5,-1.2,-.66,-.56,.42,.52,1.45,1.55,2.26)))

# ---------------------------------------------------------------- buggy
R_B=.225
def loft(s,secciones,m,n=24,e=.45,tapa0=True,tapa1=True):
    """Barrido a lo largo de Y con secciones superelipticas: [(y, medio_ancho, z0, z1)]."""
    An=[]
    for y,w,z0,z1 in secciones:
        R=anillo(w,(z1-z0)/2,0,n,e=e); An.append([(a,y,(z0+z1)/2+b) for a,b,_ in R][::-1])
    piel(s,An,m,None,tapa0,tapa1)
def suaviza(tabla,n=4):
    """Intercala secciones suaves (Catmull-Rom) entre las dadas."""
    q=[tabla[0]]+list(tabla)+[tabla[-1]]; R=[]
    for i in range(1,len(q)-2):
        a,b,c,d=q[i-1],q[i],q[i+1],q[i+2]
        for k in range(n):
            t=k/n; R.append(tuple(.5*((2*b[j])+(c[j]-a[j])*t+(2*a[j]-5*b[j]+4*c[j]-d[j])*t*t+(3*b[j]-a[j]-3*c[j]+d[j])*t**3) for j in range(len(b))))
    R.append(tabla[-1]); return R
def aleta(s,yw,zw,R,x0,x1,m,a0=12,a1=168,n=12):
    """Guardabarros: banda curva sobre la rueda, de x0 a x1."""
    for sg in(-1,1):
        An=[]
        for i in range(n+1):
            a=math.radians(a0+(a1-a0)*i/n); c,sn=math.cos(a),math.sin(a)
            sec=[(x0,R),(x1-.02,R),(x1,R+.012),(x1-.012,R+.04),(x1-.06,R+.055),(x0,R+.05)]
            An.append([(sg*x,yw-c*r,zw+sn*r) for x,r in sec])
        if sg<0: An=[a[::-1] for a in An]
        piel(s,An,m)

def buggy():
    s=Malla('buggy')
    YF,YR=-.98,.90
    # plataforma, estribos y zocalo
    cb(s,(-.60,-1.0,.245),(.60,.98,.31),'plastico_negro',.02,2)
    cb(s,(-.55,-.55,.308),(.55,.55,.322),'goma',.004)
    for i in range(9): cb(s,(-.5,-.5+i*.115,.32),(.5,-.47+i*.115,.33),'plastico_negro',.003)
    for sg in(-1,1): s.tubo([(sg*.605,-.62,.275),(sg*.605,.5,.275)],.028,'cromo',8)
    # morro
    loft(s,suaviza([(-1.45,.45,.36,.60),(-1.42,.52,.30,.68),(-1.30,.54,.31,.73),(-1.0,.53,.50,.80),(-.82,.54,.52,.87),(-.70,.56,.30,1.0),(-.62,.56,.30,.99)],3),'pintura',20,.3)
    cb(s,(-.50,-.66,.90),(.50,-.52,1.0),'plastico_negro',.045,2)
    cb(s,(-.46,-1.485,.33),(.46,-1.40,.42),'plastico_negro',.03,2)
    for sg in(-1,1):
        M=T(sg*.31,-1.452,.56,rx=90)
        aro(s,.062,.011,'cromo',18,6,M); torno(s,[(.062,-.012),(.052,.004),(.03,.012),(.002,.015)],'faro',18,M,tapa0=False,tapa1=False)
        cb(s,(sg*.40-.035,-1.40,.60),(sg*.40+.035,-1.37,.645),'faro',.008)
    cb(s,(-.15,-1.465,.46),(.15,-1.445,.53),'pintura_blanca',.004)
    # cuerpo trasero
    loft(s,suaviza([(.42,.54,.30,.62),(.50,.57,.30,.66),(.9,.55,.50,.66),(1.25,.54,.36,.68),(1.34,.50,.40,.62)],4),'pintura',20,.4)
    aleta(s,YF,R_B,.275,.42,.66,'pintura',5,175); aleta(s,YR,R_B,.275,.42,.66,'pintura',5,175)
    for y in(YF,YR):
        s.tubo([(-.52,y,R_B),(.52,y,R_B)],.03,'metal_negro',8)
        for sg in(-1,1): s.tubo([(sg*.45,y,R_B),(sg*.45,y,.45)],.022,'metal_negro',6)
    # asientos
    A=[[.27,-.03,.28],[-.27,-.03,.28],[.27,.80,.28],[-.27,.80,.28]]
    for y,z in((-.03,.28),(.80,.28)):
        top=z+.42
        cb(s,(-.52,y-.25,top-.11),(.52,y+.19,top),'tela_crema',.045,2)
        M=T(0,y+.22,top+.02,rx=-10)
        cb(s,(-.52,-.02,.02),(.52,.075,.36),'tela_crema',.035,2,M=M)
        s.tubo([M@Vector((0,-.022,.04)),M@Vector((0,-.022,.34))],.007,'tela_crema',4,False)
        cb(s,(-.50,y-.20,top-.20),(.50,y+.16,top-.10),'plastico_negro',.02)
        for sg in(-1,1):
            s.tubo([(sg*.40,y+.24,.55),(sg*.40,y+.27,top+.06)],.018,'cromo',6,False)
            s.tubo(curva([(sg*.55,y+.16,top+.02),(sg*.56,y+.10,top+.21),(sg*.56,y-.12,top+.21),(sg*.55,y-.19,top+.02)],4),.017,'cromo',8)
    cb(s,(-.50,.66,.31),(.50,.92,.51),'pintura',.05,2)
    # plataforma de atras y bandeja de bolsas
    cb(s,(-.50,1.20,.66),(.50,1.45,.70),'plastico_negro',.015,2)
    s.tubo([(-.48,1.22,.70),(-.48,1.47,.84),(.48,1.47,.84),(.48,1.22,.70)],.018,'cromo',8)
    for sg in(-1,1):
        cb(s,(sg*.40-.09,1.325,.52),(sg*.40+.09,1.352,.60),'piloto',.01)
    cb(s,(-.16,1.338,.44),(.16,1.352,.52),'pintura_blanca',.003)
    # montantes, parabrisas y techo
    for sg in(-1,1):
        s.tubo(curva([(sg*.53,-.72,.92),(sg*.55,-.66,1.25),(sg*.56,-.50,1.72),(sg*.56,-.44,1.83)],4),.022,'metal_blanco',8)
        s.tubo(curva([(sg*.54,1.20,.62),(sg*.56,1.16,1.3),(sg*.56,1.08,1.83)],4),.022,'metal_blanco',8)
        s.tubo([(sg*.56,-.44,1.83),(sg*.56,1.08,1.83)],.018,'metal_blanco',8)
    for z,y in((1.06,-.69),(1.66,-.52)): s.tubo([(-.54,y,z),(.54,y,z)],.014,'metal_blanco',6)
    tela(s,lambda u,v:(-.53+1.06*u,-.69+.17*v-.02*math.sin(PI*u),1.06+.60*v),8,4,'vidrio_coche',doble=False)
    def cubierta(u,v):
        x=-.66+1.32*u; y=-.68+2.02*v; return (x,y,1.86+.07*math.sin(PI*u)**.6*(.6+.4*math.sin(PI*v)) if 0<u<1 else 1.86)
    tela(s,lambda u,v:cubierta(u,v),14,12,'pintura_blanca',doble=False)
    tela(s,lambda u,v:(-.66+1.32*u,-.68+2.02*(1-v),1.835),2,2,'metal_blanco',doble=False)
    borde=[(-.66,-.68,1.848),(.66,-.68,1.848),(.66,1.34,1.848),(-.66,1.34,1.848),(-.66,-.68,1.848)]
    s.tubo(borde,.028,'pintura_blanca',8,False)
    # salpicadero y columna
    cb(s,(-.44,-.64,.72),(.44,-.58,.90),'plastico_negro',.02)
    s.tubo([(.27,-.66,.62),(.27,-.43,1.02)],.025,'metal_negro',8,False)
    for x in(.05,.17): cb(s,(x-.04,-.62,.325),(x+.04,-.52,.40),'goma',.01,M=None)
    for sg in(-1,1):
        s.tubo([(sg*.62,-.60,1.03),(sg*.72,-.62,1.12)],.012,'plastico_negro',6)
        cb(s,(sg*.72-.045,-.65,1.09),(sg*.72+.045,-.61,1.17),'plastico_negro',.015)
        cb(s,(sg*.72-.038,-.612,1.097),(sg*.72+.038,-.607,1.163),'espejo',.002)
    v=volante('buggy_volante',.16); v.pos=(.27,-.40,1.04); v.rx=rot_volante(.37)
    info=dict(largo=2.95,ancho=1.53,alto=1.93,tipo='rueda',puertas_lado='izquierda',vmax=8,acel=2.5,giro_max=.7,
        ruedas=[[x,y,R_B,R_B,d] for y,d in((YF,1),(YR,0)) for x in(.57,-.57)],asientos=A,volante=[.27,-.40,1.04,.37])
    l=Malla('buggy_l1')
    loft(l,[(-1.45,.40,.34,.60),(-1.15,.52,.31,.80),(-.62,.55,.30,1.0)],'pintura',10,.42)
    loft(l,[(.45,.56,.30,.66),(1.34,.52,.38,.66)],'pintura',10,.4)
    cb(l,(-.60,-.70,.25),(.60,.6,.31),'plastico_negro',0)
    for y in(-.03,.80):
        cb(l,(-.52,y-.25,.59),(.52,y+.19,.70),'tela_crema',0); cb(l,(-.52,y+.2,.70),(.52,y+.3,1.07),'tela_crema',0)
    for sg in(-1,1):
        l.tubo([(sg*.53,-.72,.92),(sg*.56,-.46,1.84)],.025,'metal_blanco',3,False); l.tubo([(sg*.54,1.20,.62),(sg*.56,1.08,1.84)],.025,'metal_blanco',3,False)
    cb(l,(-.66,-.68,1.84),(.66,1.34,1.91),'pintura_blanca',.03,1)
    for x,y,z,r,_ in info['ruedas']:
        M=Matrix.Translation((x,y,z))@EJE_X; torno(l,[(r*.85,-.09),(r,-.05),(r,.05),(r*.85,.09)],'goma',10,M)
    return dict(cuerpo=s,hijos=[v],rueda=rueda('buggy_rueda',R_B,.20,.12,4,16,True),info=info,l1=l)

# ---------------------------------------------------------------- bicicleta
R_BI=.33
def rueda_bici(nombre):
    s=Malla(nombre); M=EJE_X
    aro(s,R_BI-.022,.022,'goma',30,7,M); aro(s,R_BI-.05,.011,'cromo',30,6,M)
    s.tubo([(-.055,0,0),(.055,0,0)],.012,'cromo',8); s.tubo([(-.035,0,0),(.035,0,0)],.028,'cromo',10)
    for k in range(20):
        a=2*PI*k/20; sg=1 if k%2 else -1
        s.tubo([(sg*.03,math.cos(a+sg*.5)*.025,math.sin(a+sg*.5)*.025),(0,math.cos(a)*(R_BI-.055),math.sin(a)*(R_BI-.055))],.0022,'cromo',3,False)
    return s
def bici():
    s=Malla('bici'); P='pintura'
    BB=V3(0,.08,.27); EJE_T=V3(0,.56,R_BI); DEL=V3(0,-.56,R_BI)
    dirst=V3(0,.30,1).normalized()               # eje de direccion (arriba y atras)
    tb=DEL+dirst*.40; ta=DEL+dirst*.58; SI=V3(0,.34,.73)
    s.tubo([tb-dirst*.01,ta+dirst*.01],.027,P,10)
    s.tubo(curva([tb+V3(0,.01,0),(0,-.22,.38),(0,-.06,.27),BB],6),.022,P,8)        # barra baja (de paseo)
    s.tubo(curva([ta+V3(0,.015,-.05),(0,-.17,.52),(0,.04,.41),(0,.19,.42)],6),.016,P,8)
    s.tubo([BB,SI],.021,P,8); s.tubo([SI,(0,.385,.83)],.014,'cromo',8)
    for sg in(-1,1):
        s.tubo([BB+V3(sg*.035,0,0),EJE_T+V3(sg*.062,0,0)],.012,P,6); s.tubo([SI+V3(sg*.02,0,-.02),EJE_T+V3(sg*.062,0,0)],.010,P,6)
    s.tubo([(-.05,.08,.27),(.05,.08,.27)],.03,P,10)
    # sillin
    loft(s,suaviza([(.28,.022,.835,.862),(.34,.035,.83,.865),(.42,.085,.825,.868),(.50,.11,.825,.875),(.54,.085,.835,.87)],3),'mimbre_oscuro',16,.6)
    for sg in(-1,1): aro(s,.022,.005,'cromo',10,4,T(sg*.05,.50,.805,ry=90))
    # guardabarros trasero y portabultos
    def guarda(s_,c,a0,a1,n=18,M=None):
        An=[]
        for i in range(n+1):
            a=math.radians(a0+(a1-a0)*i/n); ca,sa=math.cos(a),math.sin(a)
            sec=[(-.038,R_BI+.012),(-.02,R_BI+.03),(0,R_BI+.035),(.02,R_BI+.03),(.038,R_BI+.012),(0,R_BI+.027)]
            An.append([tuple(c+V3(x,ca*r,sa*r)) for x,r in sec])
        piel(s_,An,P,M)
    guarda(s,EJE_T,20,185)
    for sg in(-1,1):
        s.tubo([(sg*.055,.42,.70),(sg*.07,.80,.70)],.008,'cromo',6); s.tubo([EJE_T+V3(sg*.065,0,0),(sg*.07,.74,.70)],.007,'cromo',5)
    for y in(.5,.6,.7,.8): s.tubo([(-.07,y,.70),(.07,y,.70)],.007,'cromo',5)
    cb(s,(-.03,.89,.56),(.03,.915,.61),'piloto',.008)
    # cesta: fija al cuadro
    cz0,cz1=.74,.97; cy=-.60
    def aro_cesta(z,w,d):
        L=[(w*math.copysign(abs(math.cos(a))**.5,math.cos(a)),cy+d*math.copysign(abs(math.sin(a))**.5,math.sin(a)),z) for a in[2*PI*i/24 for i in range(25)]]
        return L
    for k in range(6):
        t=k/5; s.tubo(aro_cesta(cz0+(cz1-cz0)*t,.13+.045*t,.095+.035*t),.007 if k<5 else .013,'mimbre' if k<5 else 'mimbre_oscuro',5,False)
    for a,b in zip(aro_cesta(cz0,.13,.095)[:-1],aro_cesta(cz1,.175,.13)[:-1]): s.tubo([a,b],.0055,'mimbre',4,False)
    cb(s,(-.12,cy-.085,cz0-.008),(.12,cy+.085,cz0+.004),'mimbre',0)
    s.tubo([ta+V3(0,-.02,-.08),(0,cy+.08,cz0-.01),(0,cy,cz0-.015)],.009,'cromo',6)
    # cadena, cubrecadena y pata de cabra
    s.tubo([BB+V3(-.055,0,.085),EJE_T+V3(-.055,0,.035)],.006,'metal_negro',4); s.tubo([BB+V3(-.055,0,-.085),EJE_T+V3(-.055,0,-.035)],.006,'metal_negro',4)
    barrido(s,[BB+V3(-.075,-.07,.085),BB+V3(-.072,.1,.092),EJE_T+V3(-.07,0,.05)],[seccion(.012,.05,8),seccion(.012,.045,8),seccion(.01,.025,8)],P)
    aro(s,.035,.006,'metal_negro',14,4,T(-.055,.56,R_BI,ry=90))
    s.tubo([(.05,.22,.24),(.19,.30,.012)],.011,'metal_negro',6)
    # pedales (hijo)
    pe=Malla('bici_pedales'); pe.pos=tuple(BB); pe.rx=0
    pe.tubo([(-.10,0,0),(.10,0,0)],.011,'cromo',8)
    M=T(-.062,0,0,ry=90); aro(pe,.092,.007,'cromo',24,5,M)
    for k in range(5): pe.tubo([(-.062,0,0),(-.062,math.cos(k*1.2566)*.09,math.sin(k*1.2566)*.09)],.006,'cromo',5,False)
    for sg,dz in((1,.16),(-1,-.16)):
        barrido(pe,[(sg*.078,0,0),(sg*.082,0,dz)],[seccion(.028,.014,8)]*2,'cromo',arriba=(sg,0,0))
        pe.tubo([(sg*.08,0,dz),(sg*.15,0,dz)],.006,'cromo',6)
        cb(pe,(sg*.11-.045,-.035,dz-.012),(sg*.11+.045,.035,dz+.012),'goma',.008)
    # manillar con horquilla (hijo), ejes locales: Z = direccion
    piv=(tb+ta)/2; incl=math.atan2(dirst.y,dirst.z); rx=-incl
    Mi=(Matrix.Translation(piv)@Matrix.Rotation(rx,4,'X')).inverted()
    mn=Malla('bici_manillar'); mn.pos=tuple(piv); mn.rx=rx
    def L(p): return Mi@Vector(p)
    corona=DEL+dirst*.375
    for sg in(-1,1):
        mn.tubo([L(q) for q in curva([corona+V3(sg*.058,0,0),DEL+dirst*.18+V3(sg*.062,0,0),DEL+V3(sg*.062,0,0)],5)],.012,P,8)
    mn.tubo([L(corona+V3(-.065,0,0)),L(corona+V3(.065,0,0))],.017,P,8)
    top=ta+dirst*.20
    mn.tubo([L(corona),L(ta),L(top)],.015,'cromo',8)
    for sg in(-1,1):
        pts=curva([top,top+V3(sg*.09,-.02,.04),V3(sg*.22,-.38,1.03),V3(sg*.24,-.28,1.03),V3(sg*.25,-.17,1.025)],6)
        mn.tubo([L(q) for q in pts],.012,'cromo',8)
        mn.tubo([L((sg*.243,-.29,1.03)),L((sg*.252,-.15,1.022))],.018,'mimbre_oscuro',10)
        mn.tubo([L((sg*.20,-.39,1.025)),L((sg*.235,-.27,.99))],.005,'metal_negro',5)
    bola(mn,L((.11,-.37,1.07)),.028,'cromo',10,5,esc=(1,1,.7))
    bola(mn,L(corona+V3(0,-.075,.02)),.04,'cromo',10,6,esc=(.9,1,.9)); bola(mn,L(corona+V3(0,-.112,.02)),.028,'faro',10,5,esc=(1,.4,1))
    An=[]
    for i in range(15):
        a=math.radians(35+120*i/14); ca,sa=math.cos(a),math.sin(a)
        sec=[(-.038,R_BI+.012),(-.02,R_BI+.03),(0,R_BI+.035),(.02,R_BI+.03),(.038,R_BI+.012),(0,R_BI+.027)]
        An.append([tuple(L(DEL+V3(x,ca*r,sa*r))) for x,r in sec])
    piel(mn,An,P)
    info=dict(largo=1.78,ancho=.54,alto=1.10,tipo='bici',puertas_lado='izquierda',vmax=7,acel=1.8,giro_max=.6,
        ruedas=[[0,-.56,R_BI,R_BI,1],[0,.56,R_BI,R_BI,0]],asientos=[[0,.24,0]],volante=[0,round(piv.y,3),round(piv.z,3),round(incl,3)],pedales=[0,.08,.27])
    return dict(cuerpo=s,hijos=[mn,pe],rueda=rueda_bici('bici_rueda'),info=info)

# ---------------------------------------------------------------- lancha de canal
def lancha():
    s=Malla('lancha')
    ancho=curvaY([(-2.6,.02),(-2.45,.25),(-2.1,.55),(-1.5,.86),(-.6,1.02),(.6,1.05),(1.7,1.0),(2.4,.90)])
    borda=curvaY([(-2.6,.66),(-1.8,.56),(-.5,.48),(1.0,.47),(2.4,.50)])
    quilla=curvaY([(-2.6,.20),(-2.3,-.08),(-1.6,-.24),(0,-.28),(2.4,-.24)])
    def seccion_casco(y):
        w=ancho(y); b=borda(y); q=quilla(y)
        return [(0,q),(w*.34,q+.035),(w*.66,q+.10),(w*.83,min(.02,q+.22)),(w*.90,.055),(w*.93,.11),(w*.985,b-.17),(w,b-.11),(w,b-.05),(w*.985,b)]
    ys=[-2.6,-2.55,-2.45,-2.3,-2.1,-1.85,-1.55,-1.2,-.85,-.45,-.05,.35,.75,1.15,1.55,1.95,2.25,2.4]
    def cascara(ys_,sec,mats,fuera=True,esc=1.0,sube=0.0,desde=0):
        An=[]
        for y in ys_:
            h=sec(y)[desde:]; An.append([(x*esc,y,z+sube) for x,z in h])
        for sg in(-1,1):
            A=[[(sg*x,y,z) for x,y,z in R] for R in An]; base=len(s.v); n=len(A[0])
            for R in A: s.v+=R
            for i in range(len(ys_)-1):
                for k in range(n-1):
                    ids=(i*n+k,(i+1)*n+k,(i+1)*n+k+1,i*n+k+1)
                    if (sg<0)==fuera: ids=ids[::-1]
                    s.f.append(tuple(base+j for j in ids)); s.m.append(s._mi(mats(k+desde))); s.uv.append(None); s.suave.append(True); s.col.append(None)
    cascara(ys,seccion_casco,lambda k:'plastico_negro' if k<4 else 'pintura_blanca' if k==4 else 'goma' if k==7 else 'pintura')
    SUELO=.09
    def interior(y):
        w=ancho(y); b=borda(y)
        return [(max(0,w*.985-.075),SUELO-.01),(max(0,w*.985-.06),b-.1),(max(0,w*.985-.075),b)]
    cascara(ys,interior,lambda k:'pintura_blanca',fuera=False)
    # regala de madera
    for sg in(-1,1):
        pts=[(sg*max(.01,ancho(y)*.985-.035),y,borda(y)+.012) for y in ys]
        barrido(s,pts,[seccion(.11,.045,10,.5,.6)]*len(pts),'madera')
        s.tubo([(sg*(ancho(y)+.008),y,borda(y)-.085) for y in ys],.03,'goma',8)
    # espejo de popa
    h=seccion_casco(2.4); cont=[(x,2.4,z) for x,z in h]+[(-x,2.4,z) for x,z in h[:0:-1]]
    s.cara(cont[::-1],'pintura')
    cont_i=[(x,2.32,z) for x,z in interior(2.32)]; s.cara([(-x,y,z) for x,y,z in cont_i[::-1]]+cont_i,'pintura_blanca')
    cb(s,(-.88,2.28,.47),(.88,2.43,.525),'madera',.015,2)
    # suelo de lamas
    n=13
    for i in range(n):
        x0=-.92+1.84*i/n+.004; x1=-.92+1.84*(i+1)/n-.004; xm=max(abs(x0),abs(x1))
        yi=-2.3
        while yi<0 and ancho(yi)*.985-.08<xm: yi+=.05
        if yi<2.3: cb(s,(x0,yi,SUELO-.025),(x1,2.32,SUELO+(i%3)*.0015),'madera' if i%4 else 'madera_clara',.004)
    cb(s,(-.5,-1.9,SUELO-.05),(.5,2.3,SUELO-.03),'plastico_negro',0)
    # cubierta de proa
    pr=[y for y in ys if y<=-1.55]
    izq=[(ancho(y)*.985-.05,y,borda(y)+.004) for y in pr]
    V=[];F=[]
    for x,y,z in izq: V+=[(-x,y,z),(0,y,z+.045),(x,y,z)]
    for i in range(len(izq)-1):
        for k in(0,1): F.append((i*3+k,i*3+k+1,(i+1)*3+k+1,(i+1)*3+k))
    s.malla(V,[f for f in F],'madera',suave=True)
    cb(s,(-ancho(-1.55)*.985+.06,-1.57,SUELO),(ancho(-1.55)*.985-.06,-1.53,borda(-1.55)+.005),'madera_oscura',.006)
    for y in(-2.35,):
        s.tubo([(-.06,y,borda(y)+.04),(-.06,y,borda(y)+.09),(.06,y,borda(y)+.09),(.06,y,borda(y)+.04)],.012,'cromo',6)
    # bancos corridos con colchonetas. asientos: cara de arriba en SUELO+0,42
    top=SUELO+.42
    def banco(x0,x1,y0,y1,respaldo=None):
        cb(s,(x0,y0,SUELO),(x1,y1,top-.075),'madera_oscura',.012,2)
        cb(s,(x0-.015,y0-.01,top-.075),(x1+.015,y1+.01,top),'tela_crema',.03,2)
    for sg in(-1,1):
        banco(min(sg*.50,sg*.86),max(sg*.50,sg*.86),-.95,.95)
        for y0 in(-.92,-.29,.34):
            cb(s,(min(sg*.885,sg*.945),y0,top+.03),(max(sg*.885,sg*.945),y0+.58,top+.30),'tela_petroleo',.025,2)
    A=[[.32,1.62,SUELO],[.66,.55,SUELO],[-.66,.55,SUELO],[.66,-.35,SUELO],[-.66,-.35,SUELO],[-.45,1.62,SUELO]]
    for x,y,z in(A[0],A[5]): asiento(s,x,y,z,.44,.42,False,'tela_crema',base=SUELO)
    banco(-.72,.72,-1.52,-1.12)
    # consola del timon
    cb(s,(.12,.88,SUELO),(.56,1.14,.78),'pintura',.05,2)
    cb(s,(.10,.86,.775),(.58,1.17,.805),'madera',.012,2)
    for x in(.22,.34): aro(s,.038,.006,'cromo',14,4,T(x,1.15,.71,rx=90))
    s.tubo([(.50,1.12,.80),(.52,1.16,.92)],.011,'cromo',6); bola(s,(.52,1.16,.93),.028,'plastico_negro',8,5)
    s.tubo([(.32,1.14,.74),(.32,1.22,.83)],.022,'cromo',8,False)
    # toldo de lona con cuatro postes
    for sx in(-1,1):
        for y in(-1.12,1.95):
            s.tubo([(sx*(ancho(y)-.09),y,borda(y)),(sx*.86,y,2.02)],.019,'cromo',8)
        s.tubo([(sx*.90,-1.3,2.02),(sx*.90,2.12,2.02)],.018,'cromo',8)
    for y in(-1.12,.4,1.95):
        s.tubo([(-.90+1.8*i/8,y,2.02+.17*math.sin(PI*i/8)) for i in range(9)],.015,'cromo',6,False)
    def lona(u,v):
        return (-.92+1.84*u,-1.32+3.46*v,2.035+.175*math.sin(PI*u)-.012*math.sin(v*PI*7)**2*math.sin(PI*u))
    tela(s,lona,12,20,'lona',esp=.008)
    for sx,u in((-1,0),(1,1)):
        f=lambda a,b,u=u,sx=sx:(sx*.92+sx*.004*math.sin(a*40),-1.32+3.46*(a if sx<0 else 1-a),2.035-.11*(1-b)-.018*abs(math.sin(a*PI*16))*(1-b))
        tela(s,f,40,1,'tela_petroleo',esp=.003)
    # motor fueraborda
    loft(s,suaviza([(2.45,.08,.42,.62),(2.52,.15,.38,.72),(2.72,.15,.40,.73),(2.82,.08,.45,.66)],3),'plastico_negro',18,.55)
    s.tubo([(0,2.58,.42),(0,2.60,-.30)],.045,'plastico_negro',8)
    cb(s,(-.09,2.38,.30),(.09,2.52,.50),'metal_negro',.02)
    # salvavidas y bichero
    M=T(-.93,1.35,.37,ry=90)
    for k in range(8): aro(s,.15,.045,'tela_coral' if k%2 else 'pintura_blanca',4,8,M,k*PI/4,(k+1)*PI/4)
    for sg in(-1,1):
        for y in(-.4,1.0): bola(s,(sg*(ancho(y)+.06),y,.17),.085,'pintura_blanca',10,6,esc=(1,1,1.9)); s.tubo([(sg*(ancho(y)+.06),y,.33),(sg*(ancho(y)-.03),y,borda(y))],.006,'lona',4,False)
    v=volante('lancha_volante',.17); v.pos=(.32,1.24,.86); v.rx=rot_volante(.37)
    info=dict(largo=5.45,ancho=2.22,alto=2.5,calado=.28,tipo='agua',puertas_lado='izquierda',vmax=8,acel=1.2,giro_max=.5,
        ruedas=[],asientos=A,volante=[.32,1.24,.86,.37])
    # el conductor queda justo detras del timon
    info['asientos'][0]=[.32,1.61,SUELO]
    l=Malla('lancha_l1')
    L=[-2.6,-2.2,-1.5,-.4,.8,2.4]
    old=s; s=l
    cascara(L,lambda y:[seccion_casco(y)[i] for i in(0,3,5,9)],lambda k:'pintura')
    cascara(L,lambda y:[(max(0,ancho(y)*.9),SUELO),(max(0,ancho(y)*.985-.04),borda(y))],lambda k:'pintura_blanca',fuera=False)
    h=[seccion_casco(2.4)[i] for i in(0,3,5,9)]; s.cara([(x,2.4,z) for x,z in h]+[(-x,2.4,z) for x,z in h[:0:-1]],'pintura')
    s.f[-1]=s.f[-1][::-1]
    V=[];F=[]
    for y in L: V+=[(-ancho(y)*.9,y,SUELO+.001),(ancho(y)*.9,y,SUELO+.001)]
    for i in range(len(L)-1): F.append((2*i,2*i+1,2*i+3,2*i+2))
    s.malla(V,F,'madera',suave=False)
    for sg in(-1,1):
        cb(s,(min(sg*.5,sg*.86),-.95,SUELO),(max(sg*.5,sg*.86),.95,top),'tela_crema',0)
        for y in(-1.12,1.95): s.tubo([(sg*(ancho(y)-.09),y,borda(y)),(sg*.86,y,2.02)],.025,'cromo',3,False)
    cb(s,(.12,.88,SUELO),(.56,1.14,.80),'pintura',0)
    for u in range(4):
        a,b=lona(u/4,0),lona((u+1)/4,0)
        s.cara([(a[0],-1.32,a[2]),(b[0],-1.32,b[2]),(b[0],2.14,b[2]),(a[0],2.14,a[2])],'lona')
        s.cara([(a[0],2.14,a[2]-.005),(b[0],2.14,b[2]-.005),(b[0],-1.32,b[2]-.005),(a[0],-1.32,a[2]-.005)],'lona')
    cb(s,(-.14,2.45,.3),(.14,2.8,.72),'plastico_negro',.04)
    s=old
    return dict(cuerpo=s,hijos=[v],info=info,l1=l)

# ---------------------------------------------------------------- moto de agua
def moto_agua():
    s=Malla('moto_agua')
    loft(s,suaviza([(-1.55,.03,.16,.22),(-1.40,.22,.02,.30),(-1.05,.44,-.12,.34),(-.45,.56,-.18,.34),(.45,.58,-.18,.30),(1.20,.56,-.16,.27),(1.45,.50,-.10,.25)],5),'pintura_blanca',30,.55)
    loft(s,suaviza([(-1.44,.20,.25,.285),(-1.05,.455,.245,.30),(-.45,.578,.235,.29),(.45,.598,.20,.255),(1.20,.578,.175,.23),(1.46,.51,.17,.22)],5),'goma',30,.4)
    # franja lateral en cuna y toma de aire
    bvh=bvh_de(s)
    for sg in(-1,1):
        pts=[];secs=[]
        for i in range(13):
            y=-1.05+2.1*i/12; z=.075+.045*(i/12)
            h=bvh.ray_cast(Vector((sg*3,y,z)),Vector((-sg,0,0)))
            if h[0]: pts.append(h[0]+V3(sg*.004,0,0)); secs.append(seccion(.014,.012+.085*math.sin(PI*(i+.7)/14)*(i/12)**.5,6,.6,.6))
        barrido(s,pts,secs,'pintura')
        for k in range(4):
            q=[bvh.ray_cast(Vector((sg*3,y,z)),Vector((-sg,0,0)))[0] for y,z in((.62+k*.09,.02),(.70+k*.09,.10))]
            if all(q): s.tubo([a+V3(sg*.005,0,0) for a in q],.009,'plastico_negro',5)
    # capo delantero
    loft(s,suaviza([(-1.32,.06,.28,.33),(-1.10,.24,.28,.47),(-.80,.30,.28,.60),(-.52,.27,.28,.69),(-.36,.20,.28,.66),(-.28,.14,.28,.50)],5),'pintura',26,.65)
    loft(s,suaviza([(-1.0,.05,.50,.545),(-.78,.13,.56,.625),(-.56,.14,.62,.705),(-.46,.10,.64,.70)],4),'plastico_negro',18,.6)
    # deflector
    tela(s,lambda u,v:((-.17+.34*u)*(1-.35*v),-.60+.10*v-.05*(1-(2*u-1)**2),.68+.14*v+.02*math.sin(PI*u)*(1-v)),8,3,'vidrio_coche',doble=False)
    # tunel central y sillin (cara de arriba en 0,22+0,42)
    loft(s,suaviza([(-.42,.17,.26,.56),(-.20,.19,.26,.56),(.3,.20,.26,.55),(.9,.20,.26,.52),(1.12,.14,.26,.44)],4),'pintura',24,.5)
    loft(s,suaviza([(-.24,.10,.50,.58),(-.08,.17,.52,.63),(.30,.18,.52,.635),(.55,.17,.52,.67),(.95,.165,.50,.685),(1.08,.11,.48,.62)],5),'plastico_negro',24,.6)
    for y in(.44,.50): s.tubo([(-.17,y,.63+(y-.44)*.5),(0,y,.665+(y-.44)*.5),(.17,y,.63+(y-.44)*.5)],.006,'goma',5)
    # plataformas para los pies y bordas
    for sg in(-1,1):
        cb(s,(min(sg*.21,sg*.43),-.55,.29),(max(sg*.21,sg*.43),1.25,.322),'goma',.008)
        for i in range(12): cb(s,(min(sg*.23,sg*.41),-.45+i*.13,.32),(max(sg*.23,sg*.41),-.41+i*.13,.33),'plastico_negro',.003)
        loft_x=suaviza([(-.75,.01,.28,.34),(-.45,.065,.27,.45),(.3,.075,.25,.42),(.95,.07,.22,.36),(1.3,.04,.20,.29)],4)
        An=[]
        for y,w,z0,z1 in loft_x:
            R=anillo(w,(z1-z0)/2,0,14,e=.6); An.append([(sg*.49+a,y,(z0+z1)/2+b) for a,b,_ in R][::-1])
        piel(s,An,'pintura')
        bola(s,(sg*.17,-1.20,.385),.045,'faro',10,6,esc=(1.2,1.7,.28))
        s.tubo([(sg*.24,-.55,.55),(sg*.40,-.60,.67)],.015,'plastico_negro',6)
        cb(s,(sg*.41-.06,-.64,.65),(sg*.41+.06,-.60,.73),'pintura',.02,2); cb(s,(sg*.41-.048,-.602,.662),(sg*.41+.048,-.597,.718),'espejo',.003)
    s.tubo([(-.16,1.12,.42),(-.16,1.28,.56),(.16,1.28,.56),(.16,1.12,.42)],.018,'cromo',8)
    cb(s,(-.07,1.43,.12),(.07,1.47,.19),'piloto',.012)
    cb(s,(-.24,1.40,.02),(.24,1.60,.07),'goma',.015)
    s.tubo([(0,1.38,-.08),(0,1.56,-.08)],.07,'metal_negro',10,False)
    # columna de direccion
    loft(s,suaviza([(-.46,.10,.55,.72),(-.30,.11,.58,.86),(-.20,.07,.66,.90)],4),'plastico_negro',18,.6)
    # manillar (hijo)
    Z=.22; piv=V3(0,-.25,.90); incl=.40; rx=-incl
    Mi=(Matrix.Translation(piv)@Matrix.Rotation(rx,4,'X')).inverted()
    mn=Malla('moto_agua_manillar'); mn.pos=tuple(piv); mn.rx=rx
    def L(p): return Mi@Vector(p)
    for sg in(-1,1):
        pts=curva([(0,-.24,.93),(sg*.10,-.23,.96),(sg*.20,-.20,.98),(sg*.34,-.17,.98)],5)
        mn.tubo([L(q) for q in pts],.015,'cromo',8)
        mn.tubo([L((sg*.22,-.194,.98)),L((sg*.355,-.166,.98))],.023,'goma',10)
        mn.tubo([L((sg*.21,-.25,.975)),L((sg*.31,-.23,.95))],.006,'metal_negro',5)
    cb(mn,(-.10,-.29,.89),(.10,-.20,.975),'plastico_negro',.035,2,M=Mi)
    cb(mn,(-.05,-.245,.975),(.05,-.205,.99),'pintura',.008,M=Mi)
    info=dict(largo=3.15,ancho=1.20,alto=1.0,calado=.18,tipo='agua',puertas_lado='izquierda',vmax=20,acel=4.5,giro_max=.7,
        ruedas=[],asientos=[[0,.14,Z],[0,.72,Z+.03]],volante=[0,-.25,.90,incl])
    return dict(cuerpo=s,hijos=[mn],info=info)

# ---------------------------------------------------------------- montaje
FAB=dict(coche=coche,furgoneta=furgoneta,buggy=buggy,bici=bici,lancha=lancha,moto_agua=moto_agua)
def objeto(s):
    o=s.objeto(); normales(o); return o
def construye():
    objs=[]; datos={}; grupos={}
    for n,f in FAB.items():
        d=f(); c=objeto(d['cuerpo']); G=[c]
        for h in d.get('hijos',[]):
            o=objeto(h); o.parent=c; o.location=h.pos; o.rotation_euler=(h.rx,0,0); G.append(o)
        r=objeto(d['rueda']) if d.get('rueda') else None
        l=objeto(d['l1']) if d.get('l1') else None
        objs+=G+([r] if r else [])+([l] if l else [])
        datos[n]=d['info']; grupos[n]=(G,r,l)
        tc=sum(tris(o) for o in G); tr=tris(r) if r else 0
        print('TRIS %-10s cuerpo %5d  rueda %4d  total_cerca %5d  l1 %4d'%(n,tc,tr,tc+tr*len(d['info']['ruedas']),tris(l) if l else 0))
    bpy.context.view_layer.update()
    for n,(G,r,l) in grupos.items():
        pts=[o.matrix_world@v.co for o in G for v in o.data.vertices]
        if r: pts+=[Vector((x,y,z-rd)) for x,y,z,rd,_ in datos[n]['ruedas']]
        lo=[min(p[i] for p in pts) for i in range(3)]; hi=[max(p[i] for p in pts) for i in range(3)]
        datos[n].update(ancho=round(hi[0]-lo[0],2),largo=round(hi[1]-lo[1],2),alto=round(hi[2]-min(0,lo[2]) if datos[n]['tipo']!='agua' else hi[2]-lo[2],2))
        print('CAJA',n,[round(a,3) for a in lo],[round(a,3) for a in hi])
    return objs,datos,grupos

# ---------------------------------------------------------------- fotos
def maniqui():
    antes=set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(comun.RAIZ,'web','glb','personaje.glb'))
    nuevos=[o for o in bpy.context.scene.objects if o not in antes]
    return nuevos,[o for o in nuevos if o.parent is None]
def hoja_fotos(rutas,destino):
    """Junta las tres vistas en un jpg (con la imagen de Blender, sin PIL)."""
    import numpy as np
    ims=[]
    for r in rutas:
        i=bpy.data.images.load(r); w,h=i.size; a=np.empty(w*h*4,dtype=np.float32); i.pixels.foreach_get(a); ims.append(a.reshape(h,w,4)); bpy.data.images.remove(i)
    t=np.concatenate(ims,axis=1); h,w=t.shape[:2]
    o=bpy.data.images.new('hoja',w,h,alpha=True); o.pixels.foreach_set(t.ravel()); o.filepath_raw=destino; o.file_format='JPEG'; o.save(); bpy.data.images.remove(o)
def fotografia(nombre,grupo,info,tmp,solo_vista=None,muestras=24):
    G,r,l=grupo; S=bpy.context.scene
    todos=[o for o in S.objects if o.type in('MESH','ARMATURE')]
    extra=[]
    if r:
        for x,y,z,rd,_ in info['ruedas']:
            c=bpy.data.objects.new('copia',r.data); S.collection.objects.link(c); c.location=(x,y,z); extra.append(c)
    agua=info['tipo']=='agua'
    zs=-info.get('calado',0) if agua else 0
    su=Malla('_suelo'); su.cara([(-40,-40,zs-.003),(40,-40,zs-.003),(40,40,zs-.003),(-40,40,zs-.003)],'arena_fondo' if agua else 'losa'); suelo=su.objeto(); extra.append(suelo)
    nuevos,raices=maniqui(); ancho=info['ancho']
    for o in raices: o.location=(-ancho/2-.35,-info['largo']/2-.45,zs)
    for o in S.objects: o.hide_render=True
    for o in G+extra+nuevos: o.hide_render=False
    L=info['largo']; H=max(info['alto'],1.75); c=Vector((.25,0,H*.42+zs/2))
    esc=max(L,H*1.3)
    vistas=[Vector((.75,-1,.33)),Vector((1,.02,.1)),Vector((-.6,.85,.5))]
    rutas=[]
    for i,d in enumerate(vistas):
        if solo_vista is not None and i!=solo_vista: continue
        p=c+d.normalized()*(esc*1.9+.7)
        ruta=os.path.join(tmp,'%s_%d.png'%(nombre,i)); foto(ruta,p,c,lente=60,w=800,h=560,muestras=muestras,sol=(40,140)); rutas.append(ruta)
    for o in extra+nuevos: bpy.data.objects.remove(o)
    return rutas

def main():
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    solo=next((a[7:].split(',') for a in args if a.startswith('--solo=')),None)
    tmp=next((a[6:] for a in args if a.startswith('--tmp=')),os.path.join(CAPT,'vehiculos'))
    limpia(); pon_materiales(); objs,datos,grupos=construye()
    exporta(objs,os.path.join(comun.RAIZ,'web','glb','vehiculos.glb'))
    with open(os.path.join(comun.RAIZ,'web','datos','vehiculos.json'),'w',encoding='utf8') as f:
        f.write('{\n'+',\n'.join(' "%s":%s'%(k,json.dumps({a:([[round(x,3) for x in q] if isinstance(q,list) else round(q,3) for q in b] if isinstance(b,list) else b) for a,b in v.items()},separators=(',',':'))) for k,v in datos.items())+'\n}\n')
    if '--fotos' in args:
        os.makedirs(tmp,exist_ok=True)
        for n,g in grupos.items():
            if solo and n not in solo: continue
            R=fotografia(n,g,datos[n],tmp); hoja_fotos(R,os.path.join(CAPT,'vehiculos-%s.jpg'%n))
        if not solo or 'lejos' in solo:
            S=bpy.context.scene
            for o in S.objects: o.hide_render=True
            x=-9; vis=[]
            for n,(G,r,l) in grupos.items():
                if l: l.location.x=x; l.hide_render=False; x+=4.2
            su=Malla('_suelo'); su.cara([(-40,-40,-.3),(40,-40,-.3),(40,40,-.3),(-40,40,-.3)],'losa'); su.objeto()
            S.render.image_settings.file_format='JPEG'; foto(os.path.join(CAPT,'vehiculos-l1.jpg'),(9,-17,7),(-2.5,0,.6),lente=50,w=1400,h=600,muestras=16)
if __name__=='__main__': main()
