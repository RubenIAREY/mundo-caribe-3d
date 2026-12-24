"""Zona valladolid: plaza con jardin, iglesia con nave, calles de casas de colores y cafeteria. Tarde.
blender -b --factory-startup -P blender\\valladolid.py  ->  web/glb/valladolid(.glb|_col.glb) y web/datos/valladolid.json
Centro = centro de la plaza; x este, y norte. Planta a partir de OpenStreetMap (parque 92x92, iglesia al sur, calles en reticula)."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from comun import *
from plantas import arbol
from mathutils.geometry import tessellate_polygon
PI=math.pi; R=random.Random(11)

# ---------------------------------------------------------------- materiales propios (solo se anaden los que falten)
def _p(c,n=.7,t="painted_plaster_wall",m=3.2,**k): return dict(t=t,m=m,c=c,r=.95,n=n,w=1,**k)
NUEVOS={
 'va_ocre':_p([.84,.62,.27]),'va_amarillo':_p([.90,.77,.40]),'va_rosa':_p([.83,.52,.50]),'va_celeste':_p([.52,.70,.78]),
 'va_terracota':_p([.70,.37,.25]),'va_verde':_p([.55,.72,.60]),'va_hueso':_p([.89,.85,.75]),'va_salmon':_p([.89,.63,.45]),'va_cafe':_p([.84,.66,.50]),'va_patio':_p([.82,.62,.34],1),
 'va_vino':_p([.46,.14,.13]),'va_anil':_p([.19,.29,.46]),'va_oliva':_p([.33,.41,.24]),'va_blanco':_p([.90,.88,.83],.4),
 'va_mugre':_p([.47,.40,.31],1),'va_teja':_p([.72,.40,.27],1,"clay_roof_tiles_02",2.2),
 'va_cantera':_p([.76,.65,.48],1,"sandstone_blocks_08",2.6),'va_piedra':_p([.72,.63,.48],1,"plaster_stone_wall_02",4.6),
 'va_talla':_p([.82,.74,.59],.7,"white_sandstone_blocks_02",2.2),
 'va_adoquin':dict(t="concrete_floor_02",m=2.2,c=[.36,.31,.28],r=.9,n=1,w=1,j=[.26,.14]),
 'va_acera':dict(t="concrete_floor_02",m=2.6,c=[.56,.52,.46],r=.92,n=.8,w=1,j=[1.2,.6]),
 'va_paseo':dict(t="floor_tiles_02",m=2.4,c=[.62,.52,.41],r=.85,n=.7,w=1),
 'va_paseo2':dict(t="floor_tiles_02",m=2.4,c=[.60,.36,.28],r=.85,n=.7,w=1),
 'va_bordillo':dict(t="granite_tile",m=1.6,c=[.55,.52,.47],r=.8,n=.6,w=1),
 'va_tierra':dict(t="sandy_gravel",m=3.5,c=[.46,.39,.29],r=1,n=.7,w=1),
 'va_farol':dict(t="",c=[.92,.80,.55],r=.5,e=[.42,.28,.12]),
 'va_ventluz':dict(t="",c=[.24,.20,.15],r=.1,e=[.13,.08,.03]),
 'va_azotea':_p([.62,.37,.29],.8),
 'va_bronce':dict(t="",c=[.20,.16,.09],r=.38,me=.85),
 'va_hierro':dict(t="",c=[.09,.19,.15],r=.45,me=.3),
 'va_cal':_p([.82,.76,.64],.45),
 'va_banca':dict(t="old_wood_floor",m=1.6,c=[.47,.32,.21],r=.7,n=.6,w=1),
 'va_baldosa':dict(t="floor_tiles_02",m=2,c=[.70,.55,.40],r=.45,n=.3,w=1),
 'va_baldosa2':dict(t="floor_tiles_02",m=2,c=[.52,.36,.27],r=.45,n=.3,w=1),
 'va_hidra_crema':dict(t="",c=[.66,.59,.47],r=.32),'va_hidra_vino':dict(t="",c=[.44,.20,.16],r=.32),'va_hidra_verde':dict(t="",c=[.24,.33,.29],r=.32),
}
def pon_materiales():
    ruta=os.path.join(RAIZ,'web','datos','mats.json'); txt=open(ruta,encoding='utf8').read(); ya=json.loads(txt)
    L=txt.split('\n'); cambia=False
    for i,l in enumerate(L):
        k=l.strip().split('"')[1] if l.strip().startswith('"va_') else None
        if k in NUEVOS and ya[k]!=NUEVOS[k]: L[i]=' "%s":%s'%(k,json.dumps(NUEVOS[k],separators=(',',':')))+(',' if l.rstrip().endswith(',') else ''); cambia=True
    if cambia: txt='\n'.join(L); ya=json.loads(txt); open(ruta,'w',encoding='utf8',newline='').write(txt)
    falta=[' "%s":%s'%(k,json.dumps(v,separators=(',',':'))) for k,v in NUEVOS.items() if k not in ya]
    if falta:
        i=txt.rstrip().rfind('}'); n=txt[:i].rstrip()+',\n'+',\n'.join(falta)+'\n}\n'; json.loads(n); open(ruta,'w',encoding='utf8',newline='').write(n)
    MATS.clear(); MATS.update(json.load(open(ruta,encoding='utf8')))
limpia(); pon_materiales()

# ---------------------------------------------------------------- utiles
T_=330
class Celdas:
    def __init__(s,n,t=T_): s.n=n;s.t=t;s.d={}
    def __call__(s,x,y):
        k=(math.floor((x+s.t/2)/s.t),math.floor((y+s.t/2)/s.t))
        if k not in s.d: s.d[k]=Malla(f'{s.n}_{k[0]}_{k[1]}')
        return s.d[k]
    def objetos(s): return [m.objeto() for m in s.d.values() if m.f]
casas=Celdas('casas'); suelo=Celdas('suelo'); calle=Celdas('mob')
igl=Malla('iglesia'); caf=Malla('cafe'); col=Malla('col')
I={}; LUCES=[]; VEH=[]; ASI=[]; PUESTOS=[]; SITIOS=[]
def pon(n,x,y,z=0,g=0,e=1.0): I.setdefault(n,[]).append([round(x,3),round(y,3),round(z,3),round(g,4),round(e,3)])
def V(*a): return Vector(a)
def MT(x,y,z,g=0): return Matrix.Translation((x,y,z))@Matrix.Rotation(g,4,'Z')
def q(m,M,pts,mt): m.cara([M@Vector(p) for p in pts] if M else [Vector(p) for p in pts],mt)
def cj(m,M,a,b,mt,quita='',bisel=0): m.caja(a,b,mt,M,bisel,quita)
def ccol(M,a,b): col.caja(a,b,'blanco',M)
def suelo_q(m,x0,y0,x1,y1,z,mt): m.cara([(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)],mt)
def poli(m,pts,z,mt,M=None):
    """Poligono plano horizontal (puede ser concavo), mirando arriba."""
    P=[Vector((x,y,z)) for x,y in pts]
    for t in tessellate_polygon([P]):
        a,b,c=[P[i] for i in t]
        if (b-a).cross(c-a).z<0: b,c=c,b
        m.cara([M@a,M@b,M@c] if M else [a,b,c],mt)
def torno(m,perfil,mt,n=16,c=(0,0,0),M=None,suave=True,sx=1,sy=1):
    vs=[];F=[];U=[]; L=0
    for i,(r,z) in enumerate(perfil):
        if i: L+=math.hypot(r-perfil[i-1][0],z-perfil[i-1][1])
        for k in range(n+1):
            a=2*PI*k/n; vs.append((c[0]+r*math.cos(a)*sx,c[1]+r*math.sin(a)*sy,c[2]+z)); U.append((k/n*2*PI*max(r,.1),L))
    for i in range(len(perfil)-1):
        for k in range(n): F.append((i*(n+1)+k,i*(n+1)+k+1,(i+1)*(n+1)+k+1,(i+1)*(n+1)+k))
    m.malla(vs,F,mt,U,suave,M=M)
def barra(m,M,a,b,r,mt,l=4): m.tubo([M@Vector(a),M@Vector(b)] if M else [a,b],r,mt,l,False)
_txt={}
def texto(m,M,s,alto,mt,centro,maxw=None):
    """Rotulo de geometria en el plano de fachada (mira a -y local)."""
    k=(s,alto)
    if k not in _txt:
        c=bpy.data.curves.new('t','FONT'); c.body=s; c.size=alto; c.align_x='CENTER'; c.align_y='CENTER'; c.resolution_u=2
        o=bpy.data.objects.new('t',c); bpy.context.scene.collection.objects.link(o); dg=bpy.context.evaluated_depsgraph_get(); me=bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        _txt[k]=([v.co.copy() for v in me.vertices],[list(p.vertices) for p in me.polygons]); bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
    vs,fs=_txt[k]
    if not vs: return
    w=max(v.x for v in vs)-min(v.x for v in vs); f=min(1,maxw/w) if maxw else 1
    P=[M@Vector((centro[0]+v.x*f,centro[1],centro[2]+v.y*f)) for v in vs]
    for p in fs: m.cara([P[i] for i in p],mt)

# ---------------------------------------------------------------- muro con huecos (fachada: u=+x local, fuera=-y)
def muro(m,M,u0,u1,z0,z1,huecos,bandas,y=0,dentro=False):
    """huecos=[(a,b,c,d)], bandas=[(z_hasta,material),...] de abajo arriba. dentro: cara mirando a +y."""
    us=sorted({u0,u1,*[h[0] for h in huecos if u0<h[0]<u1],*[h[1] for h in huecos if u0<h[1]<u1]})
    for p,r in zip(us,us[1:]):
        cortes=sorted((max(z0,c),min(z1,d)) for a,b,c,d in huecos if a<=p+1e-6 and b>=r-1e-6 and d>z0 and c<z1)
        z=z0
        for c,d in cortes+[(z1,z1)]:
            if c>z+1e-4:
                zz=z
                for zh,mt in bandas:
                    if zh<=zz: continue
                    t=min(zh,c); P=[(p,y,zz),(r,y,zz),(r,y,t),(p,y,t)]; q(m,M,P[::-1] if dentro else P,mt); zz=t
                    if zz>=c: break
            z=max(z,d)
def mocheta(m,M,a,b,c,d,t,mt,y=0,suelo_=True):
    q(m,M,[(a,y,c),(a,y+t,c),(a,y+t,d),(a,y,d)],mt); q(m,M,[(b,y+t,c),(b,y,c),(b,y,d),(b,y+t,d)],mt)
    q(m,M,[(a,y,d),(a,y+t,d),(b,y+t,d),(b,y,d)],mt)
    if suelo_: q(m,M,[(a,y,c),(b,y,c),(b,y+t,c),(a,y+t,c)],mt)
def arco(m,M,a,b,d,t,mt,mr=None,y=0,n=10,rz=None,dentro=False,soffit=True):
    """Enjutas que convierten un hueco rectangular en arco, con su intrados."""
    cx=(a+b)/2; rx=(b-a)/2; rz=rz or rx; P=[(cx+rx*math.cos(PI-PI*i/n),y,d-rz+rz*math.sin(PI-PI*i/n)) for i in range(n+1)]
    for i in range(n):
        c=(a,y,d) if i<n//2 else (b,y,d); tri=[c,P[i],P[i+1]]; q(m,M,tri[::-1] if dentro else tri,mt)
        if soffit: q(m,M,[P[i],(P[i][0],y+t,P[i][2]),(P[i+1][0],y+t,P[i+1][2]),P[i+1]],mr or mt)
    c=(cx,y,d)
def arquivolta(m,M,a,b,d,an,sale,mt,n=14,rz=None):
    """Moldura en arco que sobresale."""
    cx=(a+b)/2; rx=(b-a)/2; rz=rz or rx
    for i in range(n):
        t0,t1=PI-PI*i/n,PI-PI*(i+1)/n
        def P(t,o,yy): return (cx+(rx+o)*math.cos(t),yy,d-rz+(rz+o)*math.sin(t))
        q(m,M,[P(t0,0,-sale),P(t1,0,-sale),P(t1,an,-sale),P(t0,an,-sale)][::-1],mt)
        q(m,M,[P(t0,an,-sale),P(t1,an,-sale),P(t1,an,0),P(t0,an,0)][::-1],mt)
        q(m,M,[P(t0,0,-sale),P(t0,0,0),P(t1,0,0),P(t1,0,-sale)][::-1],mt)
def reja(m,M,a,b,c,d,y=-.09,paso=.13,mt='metal_negro',adorno=False):
    n=max(2,int((b-a)/paso))
    for i in range(n+1):
        u=a+(b-a)*i/n; cj(m,M,(u-.008,y-.008,c),(u+.008,y+.008,d),mt,'-z+z')
    for z in (c,c+(d-c)*.3,d): cj(m,M,(a-.03,y-.014,z-.014),(b+.03,y+.014,z+.014),mt)
    for u in (a-.015,b+.015): cj(m,M,(u-.01,y,c-.01),(u+.01,0,c+.01),mt); cj(m,M,(u-.01,y,d-.01),(u+.01,0,d+.01),mt)
    if adorno:
        cx=(a+b)/2
        for i in range(9): u=a+(b-a)*i/8; barra(m,M,(u,y,d),(cx+(u-cx)*.5,y,d+.22-.12*abs(u-cx)/(b-a)*2),.008,mt,3)
def hoja_puerta(m,M,a,b,c,d,y,mt,marco,l1):
    """Puerta de dos hojas cerrada, con cuarterones."""
    q(m,M,[(a,y,c),(b,y,c),(b,y,d),(a,y,d)],mt); cx=(a+b)/2
    cj(m,M,(cx-.012,y-.02,c),(cx+.012,y,d),'metal_negro','-z+y')
    if l1: return
    for u0,u1 in ((a+.09,cx-.08),(cx+.08,b-.09)):
        for z0,z1 in ((c+.14,c+.85),(c+1.0,c+(d-c)*.66),(c+(d-c)*.66+.14,d-.12)):
            if z1-z0>.15: cj(m,M,(u0,y-.035,z0),(u1,y,z1),mt,'+y',.012)
    for u in (cx-.09,cx+.09): cj(m,M,(u-.02,y-.06,c+1.02),(u+.02,y-.02,c+1.08),'laton')
def ventana(m,M,a,b,c,d,y,mt_c,l1,cerrada=False):
    if cerrada:
        q(m,M,[(a,y,c),(b,y,c),(b,y,d),(a,y,d)],mt_c)
        if not l1:
            n=int((d-c)/.11)
            for i in range(n): z=c+(d-c)*(i+.5)/n; cj(m,M,(a+.07,y-.025,z-.035),((a+b)/2-.05,y,z+.02),mt_c,'+y'); cj(m,M,((a+b)/2+.05,y-.025,z-.035),(b-.07,y,z+.02),mt_c,'+y')
        return
    if R.random()<.28: q(m,M,[(a,y,c),(b,y,c),(b,y,d),(a,y,d)],'va_ventluz')
    else: q(m,M,[(a,y,c),(b,y,c),(b,y,d),(a,y,d)],'vidrio_ventana'); q(m,M,[(a,y+.05,c),(b,y+.05,c),(b,y+.05,d),(a,y+.05,d)],'metal_negro')
    w=.06
    for u0,u1 in ((a,a+w),(b-w,b),((a+b)/2-w/2,(a+b)/2+w/2)): cj(m,M,(u0,y-.04,c),(u1,y,d),mt_c,'+y-z+z')
    for z0,z1 in ((c,c+w),(d-w,d),(c+(d-c)*.64,c+(d-c)*.64+w*.8)): cj(m,M,(a,y-.035,z0),(b,y,z1),mt_c,'+y-x+x')

# ---------------------------------------------------------------- generador de casas
PINT=['va_ocre','va_amarillo','va_rosa','va_celeste','va_terracota','va_verde','va_hueso','va_salmon']
ZOC=['va_vino','va_terracota','va_anil','va_oliva','va_mugre','va_ocre','va_piedra']
PUERTAS=['madera_oscura','madera','va_anil','va_oliva','va_vino','madera_oscura','madera']
ROTULOS=['ABARROTES EL FAROLITO','PANADERÍA LA ESPIGA','HAMACAS Y SOMBREROS','NEVERÍA LA PALMERA','DULCES DEL PARQUE','FARMACIA LA CRUZ VERDE','TORTILLERÍA EL COMAL','ARTESANÍAS DEL MAYAB','FRUTERÍA LA CEIBITA','BORDADOS LA FLOR','COCINA DOÑA LUNA','MIELES DE LA SELVA','RELOJERÍA EL SOL','PAPELERÍA TRAZO','LONCHERÍA LOS PORTALES','ZAPATERÍA EL PASO']
rot_i=[0]; ult=[None]
def casa(M,w,plantas=1,lod=0,d=9.0,color=None,tienda=None):
    """Una casa: u 0..w, frente en y=0 mirando a -y."""
    p=M@V(w/2,0,0); m=casas(p.x,p.y)
    color=color or R.choice([c for c in PINT if c!=ult[0]]); ult[0]=color
    zoc=R.choice([z for z in ZOC if z!=color]); marco=R.choice(['va_blanco','va_blanco','va_hueso','va_talla',zoc])
    if marco==color: marco='va_blanco'
    pm=R.choice(PUERTAS); h1=R.uniform(3.7,4.5); h2=R.uniform(3.0,3.5) if plantas==2 else 0; H=h1+h2; par=R.uniform(.35,.9); Ht=H+par
    zh=R.uniform(.65,1.15); l1=lod>0
    nb=max(1,int(round((w-.5)/R.uniform(2.2,3.0)))); bw=(w-.3)/nb
    tienda=(R.random()<.32) if tienda is None else tienda
    puertas={R.randrange(nb)}
    if nb>2 and (tienda or R.random()<.4): puertas.add(R.randrange(nb))
    ht=min(h1-.65,R.uniform(2.65,3.15)); arc=R.random()<.22; cerr=R.random()<.35; rj=R.random()<.82; ad=R.random()<.4
    ab=[];
    for i in range(nb):
        cx=.15+bw*(i+.5)
        if i in puertas:
            pw=min(bw-.45,R.uniform(1.7,2.2) if tienda else R.uniform(1.2,1.6)); ab.append(('p',cx-pw/2,cx+pw/2,.18,ht))
        else:
            vw=min(bw-.6,R.uniform(.95,1.35)); ab.append(('v',cx-vw/2,cx+vw/2,R.uniform(.75,1.0),ht))
    arriba=[]
    if plantas==2:
        balc=R.choice(['corrido','sueltos','ventanas'])
        for i in range(nb):
            cx=.15+bw*(i+.5); vw=min(bw-.7,R.uniform(.95,1.25)); c=h1+(.15 if balc!='ventanas' else .9); arriba.append((cx-vw/2,cx+vw/2,c,h1+h2-R.uniform(.55,.7)))
    huecos=[(a,b,c,dd) for _,a,b,c,dd in ab]+arriba
    muro(m,M,0,w,0,Ht,huecos,[(zh,zoc),(Ht,color)])
    t=.24
    for tipo,a,b,c,dd in ab:
        mocheta(m,M,a,b,c,dd,t,color if tipo=='v' else marco,suelo_=tipo=='v')
        if arc: arco(m,M,a,b,dd,t,color,marco,n=8 if not l1 else 5,rz=min((b-a)/2,.5))
        if tipo=='p':
            hoja_puerta(m,M,a,b,c,dd,t,pm,marco,l1)
            cj(m,M,(a-.06,-.2,.18),(b+.06,.02,.27),'va_bordillo','',0 if l1 else .015)
        else:
            ventana(m,M,a,b,c,dd,t,pm,l1,cerr)
            if rj and lod==0: reja(m,M,a-.04,b+.04,c-.02,dd+.02 if not arc else dd-.1,adorno=ad)
            elif rj and lod==1: reja(m,M,a,b,c,dd,paso=.28)
            cj(m,M,(a-.1,-.13,c-.1),(b+.1,.0,c-.02),marco,'+y')
        if lod<2:   # marco pintado
            e=.11
            cj(m,M,(a-e,-.03,c),(a,0,dd),marco,'+y-z'); cj(m,M,(b,-.03,c),(b+e,0,dd),marco,'+y-z')
            if not arc: cj(m,M,(a-e,-.04,dd),(b+e,0,dd+e+.03),marco,'+y')
            else: arquivolta(m,M,a,b,dd,e,.03,marco,8 if l1 else 10,rz=min((b-a)/2,.5))
    for a,b,c,dd in arriba:
        mocheta(m,M,a,b,c,dd,t,color); ventana(m,M,a,b,c,dd,t,pm,l1,R.random()<.3)
        if lod<2:
            cj(m,M,(a-.1,-.035,c),(a,0,dd),marco,'+y'); cj(m,M,(b,-.035,c),(b+.1,0,dd),marco,'+y'); cj(m,M,(a-.16,-.09,dd),(b+.16,0,dd+.13),marco,'+y')
    if plantas==2:
        cj(m,M,(0,-.09,h1-.12),(w,0,h1+.06),marco,'+y')
        if balc=='corrido' or balc=='sueltos':
            for a,b in ([(.3,w-.3)] if balc=='corrido' else [(a-.25,b+.25) for a,b,_,_ in arriba]):
                cj(m,M,(a,-.62,h1-.02),(b,0,h1+.13),'va_talla','+y');
                n=int((b-a)/(.14 if lod==0 else .4))
                for i in range(n+1):
                    u=a+.03+(b-a-.06)*i/max(1,n); cj(m,M,(u-.008,-.58,h1+.13),(u+.008,-.564,h1+1.05),'metal_negro','-z+z')
                cj(m,M,(a,-.6,h1+1.05),(b,-.545,h1+1.09),'metal_negro')
                for u in (a,b-.03): cj(m,M,(u,-.6,h1+1.05),(u+.03,0,h1+1.09),'metal_negro')
                if lod==0:
                    for u in (a+.15,b-.19): q(m,M,[(u,0,h1-.45),(u,-.45,h1-.02),(u,0,h1-.02)],'va_talla'); q(m,M,[(u+.05,0,h1-.02),(u+.05,-.45,h1-.02),(u+.05,0,h1-.45)],'va_talla')
    # cornisa y pretil
    s=R.choice(['doble','simple','teja','ondas','doble'])
    cj(m,M,(-.0,-.1,H-.05),(w,0,H+.08),marco,'+y')
    if s in('doble','teja'): cj(m,M,(0,-.06,H-.2),(w,0,H-.05),marco,'+y+z'); cj(m,M,(0,-.17,H+.08),(w,0,H+.15),marco,'+y')
    if s=='teja':
        cj(m,M,(0,-.42,H+.15),(w,0,H+.19),'va_mugre','+y')
        q(m,M,[(0,-.45,H+.2),(w,-.45,H+.2),(w,.9,Ht+.45),(0,.9,Ht+.45)],'va_teja')
        for i in range(int(w/.3)) if lod==0 else []:
            u=.15+i*.3; m.tubo([M@V(u,-.47,H+.21),M@V(u,.9,Ht+.46)],.06,'va_teja',5,False)
        q(m,M,[(0,0,H+.19),(0,.9,H+.19),(0,.9,Ht+.45)],'va_mugre'); q(m,M,[(w,0,H+.19),(w,.9,Ht+.45),(w,.9,H+.19)],'va_mugre')
    else: cj(m,M,(0,-.05,Ht),(w,.28,Ht+.08),marco)
    if s=='ondas':
        for i in range(max(1,int(w/2.4))):
            cx=(i+.5)*w/max(1,int(w/2.4)); torno(m,[(.42,0),(.34,.22),(.16,.36),(.05,.4),(.09,.5),(0,.56)],marco,8 if not l1 else 5,(cx,.12,Ht+.08),M,sy=.3)
    # tapas: laterales, trasera y azotea
    q(m,M,[(0,d,0),(0,0,0),(0,0,Ht),(0,d,Ht)],color); q(m,M,[(w,0,0),(w,d,0),(w,d,Ht),(w,0,Ht)],color); q(m,M,[(w,d,0),(0,d,0),(0,d,Ht),(w,d,Ht)],'va_hueso')
    q(m,M,[(0,.28,H+.06),(w,.28,H+.06),(w,d,H+.06),(0,d,H+.06)],R.choice(['va_azotea','va_azotea','va_hueso','va_mugre'])); q(m,M,[(0,.28,H),(0,.28,Ht),(w,.28,Ht),(w,.28,H)][::-1],color)
    if R.random()<.35:  # tinaco en la azotea
        c=M@V(R.uniform(1,w-1),R.uniform(3,d-1.5),H+.06); torno(m,[(.5,0),(.55,.1),(.55,1.0),(.42,1.2),(.12,1.3),(0,1.32)],'goma' if R.random()<.6 else 'va_hueso',8 if l1 else 12,c)
    # desconchones y humedad
    if lod<2:
        def libre(u,z,r): return all(not(a-r-.15<u<b+r+.15 and c-r-.15<z<dd+r+.25) for a,b,c,dd in huecos) and r<u<w-r
        def mancha(u,z,r,mt,yy,sy=.6):
            n=11; P=[]
            for k in range(n):
                a=2*PI*k/n; rr=r*R.uniform(.45,1.15); P.append((u+rr*math.cos(a),yy,max(.19,z+rr*sy*math.sin(a))))
            for k in range(n): q(m,M,[(u,yy,max(.19,z)),P[k],P[(k+1)%n]],mt)
        for i in range(R.randrange(0,5 if lod==0 else 3)):
            r=R.uniform(.12,.5); u=R.uniform(0,w); z=R.choice([R.uniform(.3,1.6),R.uniform(.3,H)])
            if libre(u,z,r):
                mancha(u,z,r,'va_mugre',-.002-i*.0004);
                if R.random()<.7: mancha(u,z,r*.66,R.choice(['roca','va_cantera','va_hueso']),-.004-i*.0004)
        for i in range(int(w/1.4)):
            u=R.uniform(.3,w-.3)
            if libre(u,.3,.25): mancha(u,.2,R.uniform(.2,.45),'va_mugre',-.0015-i*.0001,R.uniform(.3,.9))
    if tienda:
        s=ROTULOS[rot_i[0]%len(ROTULOS)]; rot_i[0]+=1
        a=min(x[1] for x in ab if x[0]=='p'); b=max(x[2] for x in ab if x[0]=='p'); cx=(a+b)/2; sw=min(w-.4,3.6); cx=max(sw/2+.2,min(w-sw/2-.2,cx))
        zr=ht+.52 if ht+.8<h1 else h1-.3
        fondo=R.choice([('va_blanco','va_vino'),('va_anil','va_blanco'),('va_oliva','va_hueso'),('va_vino','va_amarillo'),('va_hueso','va_anil')])
        cj(m,M,(cx-sw/2,-.07,zr-.24),(cx+sw/2,0,zr+.24),fondo[0],'+y',0 if l1 else .012)
        if lod<2: texto(m,M,s,.24,fondo[1],(cx,-.075,zr),sw-.3)
        if R.random()<.6:
            tm=R.choice(['lona','tela_coral','tela_petroleo','toalla_granate','tela_mostaza','tela_azul'])
            x0,x1=a-.3,b+.3; z=ht+.22; n=max(3,int((x1-x0)/.35))
            for i in range(n):
                u0=x0+(x1-x0)*i/n; u1=x0+(x1-x0)*(i+1)/n; mt=tm if i%2==0 else 'lona'
                P=[(u0,-1.05,z-.5),(u1,-1.05,z-.5),(u1,-.08,z),(u0,-.08,z)]; q(m,M,P,mt); q(m,M,P[::-1],mt)
                P=[(u0,-1.05,z-.68),(u1,-1.05,z-.68),(u1,-1.05,z-.5),(u0,-1.05,z-.5)]; q(m,M,P,mt); q(m,M,P[::-1],mt)
            for u in (x0+.02,x1-.02): barra(m,M,(u,-1.04,z-.5),(u,0,z-.75),.012,'metal_negro')
    if lod==0 and R.random()<.7:   # farol de pared y contador
        u=ab[0][2]+.3 if ab[0][2]+.45<w else .2
        cj(m,M,(u-.02,-.3,ht-.05),(u+.02,0,ht-.01),'metal_negro'); torno(m,[(.02,0),(.09,.04),(.11,.24),(.02,.26)],'luz_calida',6,(u,-.3,ht-.34),M); torno(m,[(.14,.26),(.02,.36),(0,.37)],'metal_negro',6,(u,-.3,ht-.34),M)
    if lod==0 and R.random()<.5:
        u=R.uniform(.1,w-.5); cj(m,M,(u,-.09,1.5),(u+.26,0,1.86),'tela_gris','+y',.01); barra(m,M,(u+.13,-.03,1.86),(u+.13,-.03,H),.018,'metal_negro')
    ccol(M,(0,-.02,-.3),(w,d,Ht))
    return Ht

def fila(x0,y0,x1,y1,plantas_p=.3,dmax=9.0,fijas=None):
    """Fila de casas entre dos puntos; el frente mira a la derecha del sentido x0->x1 (-y local)."""
    a=math.atan2(y1-y0,x1-x0); L=math.hypot(x1-x0,y1-y0); u=0
    while u<L-.5:
        w=R.uniform(5.0,9.5)
        if L-u-w<4.5: w=L-u
        M=MT(x0,y0,0,a)@Matrix.Translation((u,R.uniform(0,.04),0)); p=M@V(w/2,0,0); r=max(abs(p.x),abs(p.y))
        casa(M,w,2 if R.random()<plantas_p else 1,0 if r<75 else 1 if r<125 else 2,dmax*R.uniform(.85,1.1))
        u+=w

# ---------------------------------------------------------------- suelos y calles
P0,C1,F=46.0,57.0,60.0; FIN=206.0; IN=43.0
def rampa(x0,y0,x1,y1,z,base=0.0,e=None):
    """Choque de un suelo elevado con los bordes en rampa, para subirlo andando."""
    e=e if e is not None else (z-base)*2.4
    A=[(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)]; B=[(x0-e,y0-e,base),(x1+e,y0-e,base),(x1+e,y1+e,base),(x0-e,y1+e,base)]
    col.cara(A,'blanco')
    for i in range(4): j=(i+1)%4; col.cara([B[i],B[j],A[j],A[i]],'blanco')
def acera(x0,y0,x1,y1,z=.18,mt='va_acera',bordes=''):
    for i in range(max(1,int(math.ceil((x1-x0)/T_*2)))):
        nx=max(1,int(math.ceil((x1-x0)/T_*2))); a=x0+(x1-x0)*i/nx; b=x0+(x1-x0)*(i+1)/nx
        for j in range(max(1,int(math.ceil((y1-y0)/T_*2)))):
            ny=max(1,int(math.ceil((y1-y0)/T_*2))); c=y0+(y1-y0)*j/ny; d=y0+(y1-y0)*(j+1)/ny
            m=suelo((a+b)/2,(c+d)/2); suelo_q(m,a,c,b,d,z,mt)
            if '-x' in bordes and i==0: m.caja((a-.16,c,0),(a,d,z+.004),'va_bordillo',quita='-z+x')
            if '+x' in bordes and i==nx-1: m.caja((b,c,0),(b+.16,d,z+.004),'va_bordillo',quita='-z-x')
            if '-y' in bordes and j==0: m.caja((a,c-.16,0),(b,c,z+.004),'va_bordillo',quita='-z+y')
            if '+y' in bordes and j==ny-1: m.caja((a,d,0),(b,d+.16,z+.004),'va_bordillo',quita='-z-y')
    rampa(x0,y0,x1,y1,z)
def calzada(x0,y0,x1,y1,mt):
    nx=max(1,int(math.ceil((x1-x0)/70))); ny=max(1,int(math.ceil((y1-y0)/70)))
    for i in range(nx):
        for j in range(ny):
            a=x0+(x1-x0)*i/nx; b=x0+(x1-x0)*(i+1)/nx; c=y0+(y1-y0)*j/ny; d=y0+(y1-y0)*(j+1)/ny; suelo_q(suelo((a+b)/2,(c+d)/2),a,c,b,d,0,mt)
# terreno de fondo (bajo las casas y patios)
for i in range(-4,4):
    for j in range(-4,4): suelo_q(suelo(i*58+29,j*58+29),i*58,j*58,i*58+58,j*58+58,-.03,'va_tierra')
col.caja((-232,-232,-.6),(232,232,0),'blanco',quita='-z')
# anillo alrededor de la plaza, en adoquin
calzada(-C1,P0,C1,C1,'va_adoquin'); calzada(-C1,-C1,C1,-P0,'va_adoquin'); calzada(-C1,-P0,-P0,P0,'va_adoquin'); calzada(P0,-P0,C1,P0,'va_adoquin')
for sx in(-1,1):
    for s in(-1,1):
        xa,xb=sorted((sx*P0,sx*C1)); ya,yb=sorted((s*C1,s*FIN)); calzada(xa,ya,xb,yb,'asfalto')   # norte y sur
        xa,xb=sorted((sx*C1,sx*FIN)); ya,yb=sorted((s*P0,s*C1)); calzada(xa,ya,xb,yb,'asfalto')   # este y oeste
        # aceras de las prolongaciones
        xa,xb=sorted((sx*C1,sx*F)); ya,yb=sorted((s*F,s*FIN)); acera(xa,ya,xb,yb,bordes='-x' if sx>0 else '+x')
        xa,xb=sorted((sx*IN,sx*P0)); ya,yb=sorted((s*F,s*FIN)); acera(xa,ya,xb,yb,bordes='+x' if sx>0 else '-x')
        xa,xb=sorted((sx*F,sx*FIN)); ya,yb=sorted((s*C1,s*F)); acera(xa,ya,xb,yb,bordes='-y' if s>0 else '+y')
        xa,xb=sorted((sx*F,sx*FIN)); ya,yb=sorted((s*IN,s*P0)); acera(xa,ya,xb,yb,bordes='+y' if s>0 else '-y')
        # esquinas exteriores
        xa,xb=sorted((sx*C1,sx*F)); ya,yb=sorted((s*C1,s*F)); acera(xa,ya,xb,yb)
# aceras de los cuatro frentes de la plaza
acera(-P0,C1,P0,F,bordes='-y'); acera(-P0,-F,P0,-C1,bordes='+y'); acera(-F,-P0,-C1,P0,bordes='+x'); acera(C1,-P0,F,P0,bordes='-x')
# pasos de peatones
for s in(-1,1):
    for k in range(6):
        suelo_q(suelo(0,s*51),-1.8+0,s*51.5-4.6+k*1.6,1.8,s*51.5-4.6+k*1.6+.7,.006,'va_hueso')
        suelo_q(suelo(s*51,0),s*51.5-4.6+k*1.6,-1.8,s*51.5-4.6+k*1.6+.7,1.8,.006,'va_hueso')

# ---------------------------------------------------------------- plaza
Z=.17
acera(-P0,-P0,P0,P0,Z,'va_paseo',bordes='-x+x-y+y')
def anillo(r0,r1,mt,z,n=48,m=None):
    for k in range(n):
        a,b=2*PI*k/n,2*PI*(k+1)/n; m_=suelo(0,0)
        m_.cara([(r0*math.cos(a),r0*math.sin(a),z),(r1*math.cos(a),r1*math.sin(a),z),(r1*math.cos(b),r1*math.sin(b),z),(r0*math.cos(b),r0*math.sin(b),z)],mt)
anillo(7.6,9.0,'va_paseo2',Z+.004); anillo(13.2,14.2,'va_paseo2',Z+.004)
for s in(-1,1):
    suelo_q(suelo(0,0),-41.2,s*41.2-.3,41.2,s*41.2+.3,Z+.004,'va_paseo2'); suelo_q(suelo(0,0),s*41.2-.3,-40.9,s*41.2+.3,40.9,Z+.005,'va_paseo2')
# parterres: 8 triangulos con bordillo entre los paseos rectos y diagonales
H_,RC,L_=2.0,15.0,36.5
def octante():
    x0=math.sqrt(RC*RC-H_*H_); r2=H_*math.sqrt(2); xd=(r2+math.sqrt(max(0,2*RC*RC-r2*r2)))/2
    pts=[(x0,H_),(L_,H_),(L_,L_-r2),(xd,xd-r2)]
    a0=math.atan2(xd-r2,xd); a1=math.atan2(H_,x0)
    pts+=[(RC*math.cos(a0+(a1-a0)*i/5),RC*math.sin(a0+(a1-a0)*i/5)) for i in range(1,5)]
    return pts
OCT=octante(); BEDS=[]
for k in range(4):
    c,s=math.cos(k*PI/2),math.sin(k*PI/2)
    for esp in(False,True):
        P=[((y,x) if esp else (x,y)) for x,y in OCT]; P=[(c*x-s*y,s*x+c*y) for x,y in P]
        ar=sum(P[i][0]*P[(i+1)%len(P)][1]-P[(i+1)%len(P)][0]*P[i][1] for i in range(len(P)))
        if ar<0: P=P[::-1]
        BEDS.append(P)
for P in BEDS:
    m=suelo(0,0); poli(m,P,Z+.16,'jardin'); n=len(P)
    for i in range(n):
        a,b=V(*P[i],0),V(*P[(i+1)%n],0); L=(b-a).length
        if L<.05: continue
        M=MT(a.x,a.y,Z,math.atan2(b.y-a.y,b.x-a.x))
        m.caja((-.02,-.09,0),(L+.02,.13,.24),'va_talla',M,.035,'-z'); col.caja((0,-.09,-.2),(L,.13,.26),'blanco',M)
        if L>6:   # seto bajo por dentro
            k=int((L-1.6)/.82)
            for j in range(k):
                p=M@V(.8+(j+.5)*.82,.55,0); pon('seto_borde',p.x,p.y,Z+.12,math.atan2(b.y-a.y,b.x-a.x)+R.choice([0,PI]),R.uniform(.82,.94))
    poli(col,P,Z+.16,'blanco')
    cx=sum(p[0] for p in P)/n; cy=sum(p[1] for p in P)/n
    def dentro(x,y):
        d=False
        for i in range(n):
            (x1,y1),(x2,y2)=P[i],P[(i+1)%n]
            if (y1>y)!=(y2>y) and x<(x2-x1)*(y-y1)/(y2-y1)+x1: d=not d
        return d
    def borde(x,y):
        def ds(p,a,b):
            a,b,p=V(*a,0),V(*b,0),V(*p,0); t=max(0,min(1,(p-a).dot(b-a)/max(1e-6,(b-a).length_squared))); return (p-a-(b-a)*t).length
        return min(ds((x,y),P[i],P[(i+1)%n]) for i in range(n))
    hechos=0; X=[p[0] for p in P]; Y=[p[1] for p in P]; arboles=[]
    for it in range(2500):
        x,y=R.uniform(min(X),max(X)),R.uniform(min(Y),max(Y))
        if not dentro(x,y): continue
        b=borde(x,y)
        if b>3.2 and len(arboles)<2 and all(math.hypot(x-a,y-c)>9.5 for a,c in arboles):
            arboles.append((x,y)); pon('arbol_laurel',x,y,Z+.14,R.uniform(0,6.28),R.uniform(.88,1.15))
        elif b>1.1 and hechos<75 and all(math.hypot(x-a,y-c)>1.2 for a,c in arboles):
            hechos+=1; n_=R.choices(['cesped','lirio','graminea','croton','verde_a'],[70,10,4,10,6])[0]; pon(n_,x,y,Z+.15,R.uniform(0,6.28),R.uniform(.55,.9) if n_!='cesped' else R.uniform(1,1.7))
# laureles del borde
for s in(-1,1):
    for t in(-30,-18,-7,7,18,30):
        for x,y in((t,s*39.2),(s*39.2,t)):
            if R.random()<.8:
                pon('arbol_laurel',x,y,Z,R.uniform(0,6.28),R.uniform(.68,.82));
                m=calle(x,y); torno(m,[(.95,0),(.95,.12),(.8,.14),(.8,.02)],'va_talla',10,(x,y,Z)); torno(m,[(.82,.03),(0,.05)],'va_tierra',10,(x,y,Z))
# ---------------------------------------------------------------- fuente
m=Malla('fuente')
torno(m,[(7.55,0),(7.55,.14),(7.2,.18),(7.05,.2),(7.0,.5),(7.12,.56),(7.12,.66),(6.62,.66),(6.55,.58),(6.55,.1)],'va_talla',48,(0,0,Z))
torno(m,[(6.56,.1),(0,.1)],'azulejo_claro',48,(0,0,Z))
for k in range(24):
    a=2*PI*(k+.5)/24; M=MT(7.02*math.cos(a),7.02*math.sin(a),Z,a+PI/2); m.caja((-.45,-.06,.24),(.45,.02,.46),'va_cantera',M,.015)
torno(m,[(2.1,.1),(2.1,.55),(1.85,.68),(1.3,.72),(1.15,1.35),(1.35,1.45),(1.35,1.56),(.5,1.6),(.42,2.2),(.62,2.32),(1.55,2.5),(1.7,2.66),(1.6,2.68),(1.4,2.56),(.45,2.5),(.34,2.9),(.55,3.0),(.55,3.14),(0,3.16)],'va_talla',24,(0,0,Z))
# figura: mujer con cantaro
zf=Z+3.14
torno(m,[(.46,0),(.43,.08),(.34,.45),(.24,.8),(.19,.98),(.17,1.02)],'va_bronce',18,(0,0,zf),sy=.85)
torno(m,[(.17,1.0),(.19,1.18),(.22,1.36),(.20,1.48),(.09,1.54),(.065,1.62)],'va_bronce',14,(0,0,zf),sy=.66)
torno(m,[(.06,1.6),(.11,1.66),(.125,1.75),(.10,1.84),(0,1.88)],'va_bronce',12,(0,0,zf))
torno(m,[(.09,1.72),(.12,1.80),(.10,1.88),(0,1.92)],'va_bronce',12,(0,.05,zf))
m.tubo([(-.2,0,zf+1.44),(-.34,-.02,zf+1.18),(-.22,-.28,zf+1.12)],[.065,.05,.04],'va_bronce',8)
m.tubo([(.2,0,zf+1.44),(.38,-.06,zf+1.62),(.3,-.1,zf+1.82)],[.065,.05,.04],'va_bronce',8)
M=Matrix.Translation((.2,-.22,zf+1.55))@Matrix.Rotation(1.15,4,'X')@Matrix.Rotation(-.5,4,'Y')
torno(m,[(0,-.28),(.12,-.24),(.2,-.1),(.19,.06),(.08,.18),(.075,.27),(.11,.31)],'va_bronce',14,(0,0,0),M)
for i in range(5):   # chorro del cantaro
    pass
m.tubo([(.27,-.5,zf+1.66),(.3,-.72,zf+1.55),(.33,-.95,zf+1.1),(.35,-1.12,zf+.4),(.36,-1.25,zf-.62)],[.025,.03,.035,.045,.06],'vidrio',6,False)
for k in range(10):
    a=2*PI*k/10
    P=[(math.cos(a)*r,math.sin(a)*r,Z+h) for r,h in((5.9,.45),(5.0,1.35),(4.0,1.5),(3.1,1.05),(2.5,.4))]
    torno(m,[(.07,0),(.06,.14),(0,.16)],'acero',6,(P[0][0],P[0][1],Z+.34)); m.tubo(P,[.022,.03,.035,.04,.055],'vidrio',5,False)
col.tubo([(0,0,0),(0,0,4)],2.1,'blanco',12,False)
for k in range(24):
    a=2*PI*(k+.5)/24; col.caja((-.97,-.28,0),(.97,.22,.66+Z),'blanco',MT(6.85*math.cos(a),6.85*math.sin(a),0,a+PI/2))
FUENTE=m
AGUA=[dict(id='fuente',t='oscura',h=round(Z+.5,3),f=round(Z+.1,3),refl=0,p=[dict(e=[[round(6.56*math.cos(2*PI*k/32),3),round(6.56*math.sin(2*PI*k/32),3)] for k in range(32)],i=[])])]

# ---------------------------------------------------------------- piezas repetidas
PIEZAS=[]
def pieza(n,fn):
    m=Malla(n); fn(m); o=m.objeto(); PIEZAS.append(o); return o
def _banco(m):   # respaldo detras (+y), frente -y
    for k in range(5): y=-.24+k*.115; m.caja((-.85,y,.43),(.85,y+.085,.47),'va_hierro',bisel=.01)
    for k in range(3): z=.6+k*.13; m.caja((-.85,.33+k*.035,z),(.85,.37+k*.035,z+.09),'va_hierro',bisel=.01)
    for x in(-.82,0,.82):
        m.tubo([(x,-.24,0),(x,-.2,.22),(x,-.25,.43),(x,.28,.43),(x,.35,.55),(x,.43,.98)],.022,'va_hierro',5,False); m.tubo([(x,.36,0),(x,.26,.22),(x,.3,.43)],.022,'va_hierro',5,False)
    for x in(-.86,.86): m.tubo([(x,.36,.68),(x,0,.68),(x,-.24,.62),(x,-.26,.45)],.022,'va_hierro',6,False)
pieza('banco_plaza',_banco)
def _tuyyo(m):
    def S(t):   # t 0..1: curva en S del respaldo; asientos en (-.36,0) mirando +y y (.36,0) mirando -y
        if t<.5: a=PI+PI*t*2; return (-.36+.36*math.cos(a),.36*math.sin(a))
        a=PI-PI*(t-.5)*2; return (.36+.36*math.cos(a),.36*math.sin(a))
    for z,r in((.86,.026),(.62,.014),(.46,.018)): m.tubo([(*S(i/28),z+(.05*math.sin(i/28*2*PI)**2 if z>.8 else 0)) for i in range(29)],r,'metal_blanco',6,True)
    for i in range(0,29,2): x,y=S(i/28); m.tubo([(x,y,.46),(x,y,.86+.05*math.sin(i/28*2*PI)**2)],.011,'metal_blanco',4,False)
    for cx in(-.36,.36):
        torno(m,[(0,.455),(.345,.455),(.36,.435),(.33,.415),(0,.41)],'metal_blanco',20,(cx,0,0))
        for k in range(4):
            a=PI/4+k*PI/2; c,s=math.cos(a),math.sin(a); m.tubo([(cx+c*.27,s*.27,.42),(cx+c*.22,s*.22,.2),(cx+c*.3,s*.3,0)],.018,'metal_blanco',5,False)
pieza('silla_tuyyo',_tuyyo)
def _farola(m):
    torno(m,[(.24,0),(.24,.1),(.16,.18),(.13,.5),(.16,.56),(.075,.66),(.055,2.4),(.085,2.46),(.05,2.52),(.04,3.45),(.09,3.55),(0,3.56)],'va_hierro',10)
    def farol(x,y,z):
        torno(m,[(.06,0),(.11,.03),(.17,.38),(0,.38)],'va_farol',6,(x,y,z),suave=False); torno(m,[(.23,.37),(.12,.47),(.04,.52),(.055,.58),(0,.61)],'va_hierro',6,(x,y,z),suave=False); torno(m,[(.11,-.03),(.07,.02)],'va_hierro',6,(x,y,z),suave=False)
        for k in range(6): a=2*PI*k/6; m.tubo([(x+.11*math.cos(a),y+.11*math.sin(a),z+.03),(x+.17*math.cos(a),y+.17*math.sin(a),z+.38)],.01,'va_hierro',3,False)
    farol(0,0,3.56)
    for s in(-1,1): m.tubo([(0,0,3.0),(s*.3,0,2.95),(s*.5,0,3.1),(s*.52,0,3.28)],.025,'va_hierro',5,False); farol(s*.52,0,3.3)
pieza('farola_plaza',_farola)
def _papelera(m):
    torno(m,[(.17,.28),(.24,.92),(.26,.95),(.22,.95)],'va_hierro',12); torno(m,[(.22,.9),(0,.9)],'goma',12); torno(m,[(.2,0),(.05,.05),(.04,.3),(.17,.28)],'va_hierro',8)
    for k in range(12): a=2*PI*k/12; m.tubo([(.18*math.cos(a),.18*math.sin(a),.3),(.25*math.cos(a),.25*math.sin(a),.92)],.012,'va_hierro',3,False)
pieza('papelera',_papelera)
def rueda(m,x,y,r):
    n=18; P=[(x,y+r*math.cos(2*PI*k/n),r+r*math.sin(2*PI*k/n)) for k in range(n+1)]; m.tubo(P,.028,'goma',6,False)
    for k in range(0,18,2): m.tubo([(x,y,r),P[k]],.006,'acero',3,False)
def _carrito(rot,cuerpo,toldo,sub):
    def fn(m):
        m.caja((-.75,-.4,.42),(.75,.4,.98),cuerpo,bisel=.03); m.caja((-.82,-.47,.98),(.82,.47,1.04),'acero',bisel=.012)
        for x in(-.79,.79): rueda(m,x,.12,.3)
        m.tubo([(-.6,-.32,0),(-.6,-.32,.44)],.025,'metal_negro',6); m.tubo([(.6,-.32,0),(.6,-.32,.44)],.025,'metal_negro',6)
        for x in(-.74,.74):
            for y in(-.4,.4): m.tubo([(x,y,1.04),(x,y,2.05)],.016,'acero',6,False)
        for s in(-1,1):
            for k in range(8):
                a,b=-.92+1.84*k/8,-.92+1.84*(k+1)/8; mt=toldo if k%2==0 else 'lona'
                P=[(a,0,2.36),(b,0,2.36),(b,s*.62,2.05),(a,s*.62,2.05)]; m.cara(P if s<0 else P[::-1],mt); m.cara(P[::-1] if s<0 else P,mt)
                P=[(a,s*.62,1.9),(b,s*.62,1.9),(b,s*.62,2.05),(a,s*.62,2.05)]; m.cara(P if s<0 else P[::-1],mt); m.cara(P[::-1] if s<0 else P,mt)
        m.caja((-.7,-.435,.55),(.7,-.4,.86),'va_blanco',bisel=.008)
        m.caja((-.7,.4,.55),(.7,.435,.86),'va_blanco',bisel=.008); Mb=Matrix.Rotation(PI,4,'Z'); texto(m,Mb,rot,.15,'va_vino',(0,-.437,.75),1.28); texto(m,Mb,sub,.085,'va_anil',(0,-.437,.62),1.2)
        texto(m,Matrix.Identity(4),rot,.15,'va_vino',(0,-.437,.75),1.28); texto(m,Matrix.Identity(4),sub,.085,'va_anil',(0,-.437,.62),1.2)
        for k in range(5):
            x=-.55+k*.26; torno(m,[(.07,0),(.085,.2),(.075,.23),(0,.25)],'acero' if k<2 else 'vidrio',10,(x,.1,1.04))
            if k>=2: torno(m,[(.06,.01),(.07,.14),(0,.16)],['tela_mostaza','tela_coral','va_oliva'][k-2],8,(x,.1,1.04))
    return fn
pieza('carrito_a',_carrito('MARQUESITAS','va_vino','tela_coral','queso · cajeta · cacao'))
pieza('carrito_b',_carrito('NIEVES DEL SUR','va_celeste','tela_petroleo','coco · mamey · limón'))
pieza('carrito_c',_carrito('ELOTES Y ESQUITES','va_oliva','tela_mostaza','chile y limón'))
def _banca(m):   # banco de iglesia: mira a -y
    w=1.95
    m.caja((-w,-.2,.42),(w,.2,.47),'va_banca',bisel=.01); m.caja((-w,.2,.5),(w,.245,.95),'va_banca',bisel=.01); m.caja((-w,.19,.93),(w,.27,.99),'va_banca',bisel=.012)
    m.caja((-w,.245,.62),(w,.37,.645),'va_banca')
    for x in(-w,-.02,w-.05):
        m.caja((x,-.22,0),(x+.05,.22,.6),'va_banca',bisel=.014); m.caja((x,.18,.6),(x+.05,.27,.96),'va_banca')
    m.caja((-w,.12,.1),(w,.16,.16),'va_banca')
pieza('banca_iglesia',_banca)
def _mesac(m):
    torno(m,[(0,.72),(.34,.72),(.36,.735),(.34,.755),(0,.758)],'marmol_gris',20); torno(m,[(.03,.04),(.028,.66),(.14,.72)],'va_hierro',8)
    for k in range(3): a=2*PI*k/3; m.tubo([(0,0,.12),(.16*math.cos(a),.16*math.sin(a),.06),(.27*math.cos(a),.27*math.sin(a),.0)],.02,'va_hierro',5,False)
    torno(m,[(.03,.76),(.045,.84),(.042,.84),(0,.775)],'ceramica',10,(.12,.06,0)); torno(m,[(0,.758),(.075,.766)],'ceramica',10,(.12,.06,0))
    torno(m,[(.035,.76),(.045,.88),(.02,.9)],'vidrio',8,(-.14,-.08,0))
pieza('mesa_cafe',_mesac)
def _sillac(m):   # mira a -y
    torno(m,[(0,.45),(.2,.45),(.215,.465),(.2,.48),(0,.482)],'madera',16)
    for x in(-.15,.15):
        m.tubo([(x*1.15,-.18,0),(x,-.14,.45)],.017,'madera_oscura',6,False); m.tubo([(x*1.15,.2,0),(x,.15,.45),(x,.17,.7),(x*.9,.19,.86)],.017,'madera_oscura',6,False)
    m.tubo([(-.135,.19,.86),(-.08,.2,.91),(0,.205,.93),(.08,.2,.91),(.135,.19,.86)],.017,'madera_oscura',6,False)
    m.tubo([(-.07,.155,.47),(-.09,.18,.7),(0,.19,.79),(.09,.18,.7),(.07,.155,.47)],.012,'madera_oscura',5,False)
    m.tubo([(.17*math.cos(a*PI/8),.17*math.sin(a*PI/8),.16) for a in range(17)],.01,'madera_oscura',4,False)
pieza('silla_cafe',_sillac)
def _ambulante(m):   # ramo de globos
    m.tubo([(0,0,0),(0,0,1.9)],.018,'madera',6)
    for k in range(22):
        a=k*2.4; r=.12+.3*((k*7)%11)/11; z=2.1+.55*((k*5)%13)/13; c=['tela_coral','tela_mostaza','tela_petroleo','tela_azul','toalla_granate','toalla'][k%6]
        torno(m,[(0,-.15),(.07,-.11),(.12,0),(.1,.09),(0,.14)],c,9,(r*math.cos(a),r*math.sin(a),z)); m.tubo([(0,0,1.7),(r*math.cos(a),r*math.sin(a),z-.14)],.003,'blanco',3,False)
pieza('globos',_ambulante)
def laurel(n,l1=False):
    R2=random.Random(53); m=Malla(n); lad=9 if not l1 else 5
    torno(m,[(.34,-.05),(.28,.25),(.26,1.1)],'va_blanco',lad)
    m.tubo([(0,0,1.05),(.04,.02,1.7),(.02,.05,2.4)],[.25,.22,.2],'corteza',lad,False)
    bul=[(V(0,0,4.3),1.7)]
    for i in range(9):
        a=i*2*PI/9+R2.uniform(-.2,.2); rr=R2.uniform(1.8,2.6); e=V(math.cos(a)*rr,math.sin(a)*rr,R2.uniform(3.4,4.2))
        m.tubo([(0,0,2.25),(e.x*.45,e.y*.45,e.z*.82),(e.x,e.y,e.z)],[.14,.08,.04],'corteza',5 if not l1 else 3,False); bul.append((e,R2.uniform(1.05,1.45)))
    for i in range(5):
        a=i*2*PI/5+.5; bul.append((V(math.cos(a)*1.3,math.sin(a)*1.3,R2.uniform(4.8,5.3)),R2.uniform(1.0,1.3)))
    hojas=2900 if not l1 else 800; hl=.25 if not l1 else .52
    for i in range(hojas):
        b,r=bul[i%len(bul)]; a=R2.uniform(0,6.283); z=R2.uniform(-.8,1); h=math.sqrt(1-z*z); q_=V(math.cos(a)*h,math.sin(a)*h,z)
        p=b+V(q_.x*r,q_.y*r,q_.z*r*.72)*R2.uniform(.55,1.08); p.z=max(2.75,p.z)
        f=min(1,max(0,(p.z-2.8)/3)); t=R2.random(); c=(.03+.07*t*f,.085+.12*t*f,.016+.02*t*f)
        for k in range(1 if l1 else 2):
            d=(q_+V(R2.gauss(0,.8),R2.gauss(0,.8),R2.gauss(0,.7))).normalized(); sd=d.cross(V(R2.gauss(0,1),R2.gauss(0,1),R2.gauss(0,1))).normalized()*hl*(.22 if l1 else .19); L=hl*R2.uniform(.8,1.2)
            m.cara([p,p+d*L*.42+sd,p+d*L,p+d*L*.42-sd],'hoja',col=[c]*4)
    o=m.objeto(); me=o.data; N=[]; hoj=[i for i,mt in enumerate(me.materials) if mt.name=='hoja']
    for pl in me.polygons:
        for li in pl.loop_indices:
            N.append(tuple(((me.vertices[me.loops[li].vertex_index].co-V(0,0,3.3)).normalized()*.85+V(0,0,.3)).normalized()) if pl.material_index in hoj else (0,0,0))
    me.normals_split_custom_set(N); return o
PIEZAS+=[laurel('arbol_laurel'),laurel('arbol_laurel_l1',True)]
def _seto(m,n=380,k_=1.3):
    R2=random.Random(5)
    for i in range(n):
        p=V(R2.uniform(-.5,.5),R2.uniform(-.26,.26),R2.uniform(.03,.5)); e=R2.randrange(5)
        if e==0: p.z=.5+R2.gauss(0,.025)
        elif e in(1,2): p.y=(.28 if e==1 else -.28)+R2.gauss(0,.02)
        elif e==3: p.x=R2.choice([-.5,.5])+R2.gauss(0,.02)
        a=V(R2.gauss(0,1),R2.gauss(0,1),R2.gauss(.5,1)).normalized()*.048*k_; b=a.orthogonal().normalized()*.019*k_; t=R2.random()*(.4+p.z); c=(.035+.09*t,.10+.17*t,.012+.02*t)
        m.cara([p-a,p-b,p+a,p+b],'hoja',col=[c]*4)
    m.caja((-.46,-.22,0),(.46,.22,.42),'hoja',quita='-z')
    for i,c in enumerate(m.col):
        if c is None: m.col[i]=[(.025,.065,.012)]*4
pieza('seto_borde',_seto); pieza('seto_borde_l1',lambda m:_seto(m,55,3.0))

# ---------------------------------------------------------------- muebles de la plaza
def pt(r,a): return (r*math.cos(a),r*math.sin(a))
def sienta(x,y,g,dx,dz=0):
    c,s=math.cos(g),math.sin(g); return [round(x+c*dx-s*dz,3),round(y+s*dx+c*dz,3),Z,round(g,3),'sentado']
# bancos alrededor de la fuente, mirando a ella
for k in range(8):
    for d in(-.2,.2):
        a=k*PI/4+PI/8+d*.9; x,y=pt(11.3,a); g=a-PI/2   # frente (-y) hacia el centro
        g=math.atan2(y,x)-PI/2
        pon('banco_plaza',x,y,Z,g); ccol(MT(x,y,Z,g),(-.9,-.28,0),(.9,.42,.9)); ASI.append(sienta(x,y,g,.4)); ASI.append(sienta(x,y,g,-.4))
# sillas tu y yo por los paseos
for k in range(4):
    a=k*PI/2
    for dist in(19,26,32):
        for lado in(-1,1):
            x,y=pt(dist,a); x+=-math.sin(a)*lado*2.75; y+=math.cos(a)*lado*2.75
            if dist==26 and lado>0: pon('banco_plaza',x,y,Z,math.atan2(math.cos(a)*lado,-math.sin(a)*lado)-(-PI/2)+PI);
            g=a+(.0 if lado>0 else PI)
            if not(dist==26 and lado>0): pon('silla_tuyyo',x,y,Z,g); ASI.append(sienta(x,y,g+PI,.36)); ASI.append(sienta(x,y,g,.36))
            ccol(MT(x,y,Z,g),(-.75,-.4,0),(.75,.4,.85))
# bancos del anillo exterior
for s in(-1,1):
    for t in(-24,-13,13,24):
        for x,y,g in((t,s*37.6,0 if s>0 else PI),(s*37.6,t,-PI/2 if s>0 else PI/2)):
            pon('banco_plaza',x,y,Z,g); ccol(MT(x,y,Z,g),(-.9,-.28,0),(.9,.42,.9)); ASI.append(sienta(x,y,g,0))
for x,y in [(8,38),(-28,44.3),(28,-44.3),(-44.3,-20),(44.3,16)]:
    pon('silla_tuyyo',x,y,Z,R.uniform(0,3)); ccol(MT(x,y,Z,0),(-.6,-.6,0),(.6,.6,.85))
# farolas y papeleras
FAR=[pt(10.6,k*PI/4) for k in range(8)]
FAR=[pt(14.6,k*PI/4+.17) for k in range(8)]+[pt(14.6,k*PI/4-.17) for k in range(8) if k%2==0]
FAR+=[(x,y) for s in(-1,1) for t in(-24,-2.9,2.9,24) for x,y in((t,s*44.6),(s*44.6,t)) ]
FAR+=[(s*27.5,t*3.1) for s in(-1,1) for t in(-1,1)]+[(t*3.1,s*27.5) for s in(-1,1) for t in(-1,1)]
FAR+=[(s*38,t*38) for s in(-1,1) for t in(-1,1)]
for x,y in FAR:
    g=math.atan2(y,x)+PI/2; pon('farola_plaza',x,y,Z,g); col.tubo([(x,y,0),(x,y,3)],.14,'blanco',6,False); LUCES.append([round(x,2),round(y,2),Z+3.7,1,.68,.36,130,.2])
for x,y in [(12.6,2.6),(-12.6,-2.6),(2.6,-12.8),(-2.6,12.8),(30,40),(-30,-40),(40,-30),(-40,30),(2.6,34),(-2.6,-34),(34,-2.6),(-34,2.6)]:
    pon('papelera',x,y,Z); col.tubo([(x,y,0),(x,y,1)],.27,'blanco',6,False)
# carritos y vendedores
for n,x,y,g in [('carrito_a',-9,-43.6,0),('carrito_b',24,43.4,PI),('carrito_c',-43.3,9,-PI/2),('carrito_a',43.4,-11,PI/2),('carrito_b',-14,12.5,-.8)]:
    pon(n,x,y,Z,g); ccol(MT(x,y,Z,g),(-.85,-.5,0),(.85,.5,1.1)); c,s=math.cos(g),math.sin(g)
    PUESTOS.append([round(x-s*.85,2),round(y+c*.85,2),Z,round(g,3),'quieto'])
    LUCES.append([x,y,Z+1.95,1,.75,.45,45,.1])
pon('globos',6.5,-41,Z); PUESTOS.append([6.5,-40.4,Z,0,'quieto'])

# ---------------------------------------------------------------- iglesia
CX=-19.0; YF=-84.0; NW=6.2; GR=1.35; YB=-134.0; ZI=.34; HM=10.2
def iglesia():
    m=igl; yi=YF-GR
    Mf=MT(CX,YF,0,PI)   # fachada: u = -x del mundo, fuera = +y
    def bloque(M,a,b,mt,quita='-z',bisel=0): m.caja(a,b,mt,M,bisel,quita)
    # ---- portada (cuerpo central, u -6.8..6.8)
    W=6.6; puerta=(-1.6,1.6,ZI,5.4); ventc=(-1.0,1.0,8.3,10.9)
    muro(m,Mf,-W,W,0,13.6,[puerta,ventc],[(1.0,'va_piedra'),(13.6,'va_cantera')])
    mocheta(m,Mf,*puerta,GR,'va_talla'); arco(m,Mf,puerta[0],puerta[1],puerta[3],GR,'va_cantera','va_talla',n=14)
    mocheta(m,Mf,*ventc,.6,'va_talla'); arco(m,Mf,ventc[0],ventc[1],ventc[3],.6,'va_cantera','va_talla',n=12)
    q(m,Mf,[(ventc[0],.6,ventc[2]),(ventc[1],.6,ventc[2]),(ventc[1],.6,ventc[3]),(ventc[0],.6,ventc[3])],'vidrio_ventana')
    for u in(-.34,.34): cj(m,Mf,(u-.03,.52,8.3),(u+.03,.6,10.7),'madera_oscura')
    for z in(9.1,9.9): cj(m,Mf,(-1,.52,z-.03),(1,.6,z+.03),'madera_oscura')
    for k,(an,s) in enumerate([(.28,.16),(.3,.3)]): arquivolta(m,Mf,puerta[0]-k*.3,puerta[1]+k*.3,puerta[3]+k*.3,an,s,'va_talla',18)
    arquivolta(m,Mf,ventc[0],ventc[1],ventc[3],.28,.14,'va_talla',14)
    for u in(-1,1):
        for x0,an,s in((1.6,.3,.16),(1.9,.3,.3)): bloque(Mf,(u*x0 if u>0 else -x0-an,-s,ZI),(x0+an if u>0 else -x0,0,puerta[3]-1.6),'va_talla')
        bloque(Mf,(min(u*1.55,u*2.28),-.36,puerta[3]-1.72),(max(u*1.55,u*2.28),0,puerta[3]-1.48),'va_talla','',.03)
        bloque(Mf,(min(u*.98,u*1.3),-.14,8.3),(max(u*.98,u*1.3),0,10.9-1.0),'va_talla')
        # columnas con pedestal y capitel a los lados de la portada
        cu=u*2.95
        bloque(Mf,(cu-.42,-.62,0),(cu+.42,0,1.35),'va_talla','-z',.04)
        torno(m,[(.3,1.35),(.34,1.45),(.25,1.55),(.27,3.0),(.21,5.6),(.3,5.7),(.24,5.76),(.34,5.96)],'va_talla',14,(cu,-.33,0),Mf)
        bloque(Mf,(cu-.4,-.66,5.96),(cu+.4,0,6.14),'va_talla','',.02)
        bloque(Mf,(cu-.34,-.5,6.5),(cu+.34,0,7.0),'va_talla','',.03)
        torno(m,[(.19,7.0),(.14,7.2),(.17,8.8),(.25,9.0),(.27,9.1),(.12,9.2),(.16,9.5),(0,9.8)],'va_talla',10,(cu,-.24,0),Mf)
        # hornacina con santo de piedra
        nu=u*4.6; hu=(nu-.5,nu+.5,3.0,5.0)
        q(m,Mf,[(hu[0],-.02,hu[2]),(hu[1],-.02,hu[2]),(hu[1],-.02,hu[3]),(hu[0],-.02,hu[3])],'va_mugre'); arco(m,Mf,hu[0],hu[1],hu[3],.02,'va_piedra',y=-.024,soffit=False)
        for e in(hu[0]-.14,hu[1]): bloque(Mf,(e,-.22,hu[2]),(e+.14,0,hu[3]-.5),'va_talla')
        arquivolta(m,Mf,hu[0],hu[1],hu[3],.14,.2,'va_talla',10)
        bloque(Mf,(hu[0]-.24,-.42,hu[2]-.2),(hu[1]+.24,0,hu[2]),'va_talla','',.03)
        torno(m,[(.24,0),(.2,.3),(.15,.75),(.19,1.05),(.14,1.18),(.07,1.22),(.11,1.32),(.11,1.45),(0,1.52)],'va_talla',10,(nu,-.16,hu[2]),Mf,sy=.6)
    bloque(Mf,(-3.5,-.72,6.14),(3.5,0,6.36),'va_talla','',.03); bloque(Mf,(-3.3,-.5,6.36),(3.3,0,6.52),'va_talla')
    for z,s in((7.55,.32),(11.6,.34),(13.45,.5)): bloque(Mf,(-W,-s,z),(W,0,z+.2),'va_talla','',.035); bloque(Mf,(-W,-s*.6,z-.14),(W,0,z),'va_talla')
    # reloj redondo
    for r,mt,y in((.78,'va_talla',-.14),(.62,'va_blanco',-.16)):
        P=[(r*math.cos(2*PI*k/24),y,12.55+r*math.sin(2*PI*k/24)) for k in range(24)]
        for k in range(24): q(m,Mf,[(0,y,12.55),P[k],P[(k+1)%24]],mt); q(m,Mf,[P[(k+1)%24],P[k],(P[k][0],0,P[k][2]),(P[(k+1)%24][0],0,P[(k+1)%24][2])][::-1],mt)
    for k in range(12): a=k*PI/6; barra(m,Mf,(.46*math.cos(a),-.17,12.55+.46*math.sin(a)),(.57*math.cos(a),-.17,12.55+.57*math.sin(a)),.012,'metal_negro')
    barra(m,Mf,(0,-.18,12.55),(.05,-.18,12.98),.018,'metal_negro'); barra(m,Mf,(0,-.18,12.55),(-.3,-.18,12.42),.022,'metal_negro')
    # remate: fronton curvo con espadana
    per=[(-6.6,13.65),(-5.2,13.9),(-4.2,14.7),(-2.7,15.0),(-2.0,16.2),(-1.0,16.9),(0,17.15),(1.0,16.9),(2.0,16.2),(2.7,15.0),(4.2,14.7),(5.2,13.9),(6.6,13.65)]
    for y,inv in((0,False),(.7,True)):
        for (a,za),(b,zb) in zip(per,per[1:]):
            P=[(a,y,13.65),(b,y,13.65),(b,y,zb),(a,y,za)]; q(m,Mf,P[::-1] if inv else P,'va_piedra')
    for (a,za),(b,zb) in zip(per,per[1:]):
        q(m,Mf,[(a,-.2,za),(b,-.2,zb),(b,.8,zb),(a,.8,za)],'va_talla'); q(m,Mf,[(a,-.2,za-.22),(b,-.2,zb-.22),(b,-.2,zb),(a,-.2,za)],'va_talla'); q(m,Mf,[(a,0,za-.22),(b,0,zb-.22),(b,-.2,zb-.22),(a,-.2,za-.22)],'va_talla')
    bloque(Mf,(-.09,.2,17.1),(.09,.35,18.5),'va_hierro'); bloque(Mf,(-.45,.22,17.9),(.45,.33,18.06),'va_hierro')
    for u in(-6.0,-3.2,3.2,6.0): torno(m,[(.22,0),(.1,.15),(.2,.45),(.05,.75),(0,.85)],'va_talla',8,(u,.3,14.0 if abs(u)>5 else 15.1),Mf)
    # ---- torres gemelas
    for sg in(-1,1):
        tc=sg*9.55; a,b=tc-2.95,tc+2.95; D=5.9
        for k,(Mt,L) in enumerate([(Mf@MT(a,-.35,0),D),(Mf@MT(b,-.35,0,PI/2),D),(Mf@MT(b,D-.35,0,PI),D),(Mf@MT(a,D-.35,0,-PI/2),D)]):
            vent=[(L/2-.35,L/2+.35,9.4,11.0),(L/2-.3,L/2+.3,4.2,5.2)] if k==0 else []
            muro(m,Mt,0,L,0,13.6,vent,[(1.0,'va_cantera'),(13.6,'va_piedra')])
            for h in vent:
                mocheta(m,Mt,*h,.45,'va_talla'); arco(m,Mt,h[0],h[1],h[3],.45,'va_piedra','va_talla',n=8); q(m,Mt,[(h[0],.45,h[2]),(h[1],.45,h[2]),(h[1],.45,h[3]),(h[0],.45,h[3])],'metal_negro')
                arquivolta(m,Mt,h[0],h[1],h[3],.14,.1,'va_talla',10); cj(m,Mt,(h[0]-.16,-.18,h[2]-.14),(h[1]+.16,0,h[2]),'va_talla')
            for z,s in((7.55,.2),(13.45,.45)): cj(m,Mt,(-s,-s,z),(L+s,0,z+.22),'va_talla','',.03)
            for e in(0,L-.5): cj(m,Mt,(e,-.1,1.0),(e+.5,0,13.45),'va_talla','+y')
        # campanario: dos cuerpos con arcos
        for z0,z1,l,an in((13.67,18.5,5.0,1.7),(18.7,21.9,3.7,1.1)):
            x0=tc-l/2; y0=D/2-.35-l/2
            for Mt in[Mf@MT(x0,y0,0),Mf@MT(x0+l,y0,0,PI/2),Mf@MT(x0+l,y0+l,0,PI),Mf@MT(x0,y0+l,0,-PI/2)]:
                h=((l-an)/2,(l+an)/2,z0+.7,z1-.7)
                muro(m,Mt,0,l,z0,z1,[h],[(z1,'va_piedra')]); muro(m,Mt,.5,l-.5,z0,z1,[h],[(z1,'va_piedra')],y=.5,dentro=True)
                mocheta(m,Mt,*h,.5,'va_talla'); arco(m,Mt,h[0],h[1],h[3],.5,'va_piedra','va_talla',n=10); arco(m,Mt,h[0],h[1],h[3],0,'va_piedra',y=.5,n=10,dentro=True,soffit=False)
                arquivolta(m,Mt,h[0],h[1],h[3],.18,.12,'va_talla',10)
                for e in(.0,l-.34): cj(m,Mt,(e,-.14,z0),(e+.34,0,z1-.1),'va_talla','+y')
                cj(m,Mt,(-.22,-.28,z1-.1),(l+.22,0,z1+.2),'va_talla','',.03); cj(m,Mt,(h[0]-.1,-.16,h[2]-.16),(h[1]+.1,0,h[2]),'va_talla')
                cx=l/2; torno(m,[(.42,0),(.36,.16),(.28,.4),(.2,.62),(.06,.72),(0,.73)],'va_bronce',10,(cx,.28,z1-1.75),Mt); barra(m,Mt,(cx-an/2,.28,z1-.92),(cx+an/2,.28,z1-.92),.05,'madera_oscura')
            c=Mf@V(tc,D/2-.35,0); suelo_q(m,c.x-l/2,c.y-l/2,c.x+l/2,c.y+l/2,z0+.02,'va_mugre'); suelo_q(m,c.x-l/2-.2,c.y-l/2-.2,c.x+l/2+.2,c.y+l/2+.2,z1+.2,'va_talla')
            for sx in(-1,1):
                for sy in(-1,1): torno(m,[(.2,0),(.09,.14),(.19,.42),(.04,.72),(0,.8)],'va_talla',8,(c.x+sx*(l/2+.05),c.y+sy*(l/2+.05),z1+.2))
        c=Mf@V(tc,D/2-.35,0)
        torno(m,[(1.75,0),(1.75,.5),(1.62,.62),(1.5,1.2),(1.12,1.75),(.6,2.08),(.3,2.16),(.3,2.55),(.42,2.62),(.12,2.95),(0,3.0)],'va_cantera',16,(c.x,c.y,22.1))
        m.caja((c.x-.05,c.y-.05,25.0),(c.x+.05,c.y+.05,26.2),'va_hierro'); m.caja((c.x-.36,c.y-.04,25.65),(c.x+.36,c.y+.04,25.76),'va_hierro')
        col.caja((a,-.35,-.3),(b,D-.35,13.6),'blanco',Mf)
    # ---- nave: muros
    largo=yi-YB
    ventanas=[(8.0,6.2,8.7),(18.0,6.2,8.7),(28.0,6.2,8.7),(38.0,6.2,8.7)]
    for sg in(-1,1):
        x=CX+sg*NW; xo=CX+sg*(NW+1.3)
        # interior (mira al eje) y exterior
        Mi=MT(x,yi,0,-PI/2) if sg>0 else MT(x,YB,0,PI/2)
        Me=MT(xo,YB,0,PI/2) if sg>0 else MT(xo,yi,0,-PI/2)
        def uu(s): return s if sg>0 else largo-s     # s: metros desde la puerta
        def ue(s): return largo-s if sg>0 else s
        hi=[(uu(s)-.75,uu(s)+.75,a,b) for s,a,b in ventanas]; he=[(ue(s)-.75,ue(s)+.75,a,b) for s,a,b in ventanas]
        muro(m,Mi,0,largo,0,HM,hi,[(1.5,'va_terracota'),(HM,'va_cal')])
        muro(m,Me,-.0,largo,0,13.2,he,[(1.0,'va_cantera'),(13.2,'va_piedra')])
        for h in hi: mocheta(m,Mi,*h,.65,'va_blanco'); arco(m,Mi,h[0],h[1],h[3],.65,'va_cal','va_blanco',n=10); arquivolta(m,Mi,h[0],h[1],h[3],.16,.06,'va_talla',10); cj(m,Mi,(h[0]-.16,-.12,h[2]-.14),(h[1]+.16,0,h[2]),'va_talla')
        for h in he:
            mocheta(m,Me,*h,.65,'va_talla'); arco(m,Me,h[0],h[1],h[3],.65,'va_piedra','va_talla',n=10); arquivolta(m,Me,h[0],h[1],h[3],.22,.12,'va_talla',10); cj(m,Me,(h[0]-.25,-.2,h[2]-.18),(h[1]+.25,0,h[2]),'va_talla')
            q(m,Me,[(h[0],.66,h[2]),(h[1],.66,h[2]),(h[1],.66,h[3]),(h[0],.66,h[3])],'vidrio_ventana')
            cj(m,Me,((h[0]+h[1])/2-.04,.62,h[2]),((h[0]+h[1])/2+.04,.68,h[3]-.2),'madera_oscura');
            for z in(7.0,7.8): cj(m,Me,(h[0],.62,z-.03),(h[1],.68,z+.03),'madera_oscura')
        cj(m,Me,(0,-.3,13.0),(largo,0,13.35),'va_talla');
        for k in range(int(largo/1.4)): cj(m,Me,(k*1.4+.2,-.05,13.35),(k*1.4+.9,.4,14.0),'va_piedra','-z',.06)
        # contrafuertes
        for s in(3.0,13.0,23.0,33.0,43.0):
            u=ue(s)
            if s<largo-1:
                cj(m,Me,(u-.7,-1.1,0),(u+.7,0,8.0),'va_piedra','-z+y'); q(m,Me,[(u-.7,-1.1,8),(u+.7,-1.1,8),(u+.7,0,10.2),(u-.7,0,10.2)],'va_talla')
                q(m,Me,[(u-.7,0,8),(u-.7,-1.1,8),(u-.7,0,10.2)],'va_piedra'); q(m,Me,[(u+.7,-1.1,8),(u+.7,0,8),(u+.7,0,10.2)],'va_piedra'); ccol(Me,(u-.7,-1.1,0),(u+.7,0,8))
        # pilastras interiores y arcos fajones
        for s in(.4,13.0,23.0,33.0,41.0):
            u=uu(s); cj(m,Mi,(u-.45,-.28,ZI),(u+.45,0,HM-2.4),'va_blanco','+y'); cj(m,Mi,(u-.55,-.38,ZI),(u+.55,0,ZI+1.1),'va_talla','+y',.03)
            cj(m,Mi,(u-.6,-.42,HM-2.4),(u+.6,0,HM-2.05),'va_talla','+y',.03); cj(m,Mi,(u-.45,-.28,HM-2.05),(u+.45,0,HM),'va_blanco','+y')
            ccol(Mi,(u-.55,-.38,0),(u+.55,0,2))
        cj(m,Mi,(0,-.32,HM-.2),(largo,0,HM+.12),'va_talla','+y')
        # banda decorativa a media altura
        cj(m,Mi,(0,-.06,1.5),(largo,0,1.62),'va_talla','+y')
        col.caja((min(x,xo),YB,-.3),(max(x,xo),yi,13),'blanco')
    # boveda de canon
    n=20
    def arc_pt(t,r): return (CX-r*math.cos(t),HM+r*.62*math.sin(t))
    for k in range(n):
        a0,a1=PI*k/n,PI*(k+1)/n; x0,z0=arc_pt(a0,NW); x1,z1=arc_pt(a1,NW)
        m.cara([(x1,YB,z1),(x0,YB,z0),(x0,yi,z0),(x1,yi,z1)],'va_cal',suave=True)
        # tímpanos en la entrada y la cabecera
        m.cara([(x0,yi,HM),(x0,yi,z0),(x1,yi,z1),(x1,yi,HM)][::-1],'va_cal'); m.cara([(x0,YB,HM),(x0,YB,z0),(x1,YB,z1),(x1,YB,HM)],'va_cal')
        for s in(.4,13.0,23.0,33.0,41.0):
            y=yi-s; xa,za=arc_pt(a0,NW-.32); xb,zb=arc_pt(a1,NW-.32)
            m.cara([(xb,y-.45,zb),(xa,y-.45,za),(xa,y+.45,za),(xb,y+.45,zb)],'va_talla')
            for yy,inv in((y+.45,False),(y-.45,True)):
                P=[(xa,yy,za),(xb,yy,zb),(x1,yy,z1),(x0,yy,z0)]; m.cara(P if inv else P[::-1],'va_talla')
    # cubierta exterior
    for sg in(-1,1):
        P=[(CX+sg*(NW+1.3),YB-1,13.2),(CX+sg*(NW+1.3),yi+.6,13.2),(CX+sg*3,yi+.6,15.0),(CX+sg*3,YB-1,15.0)]; m.cara(P if sg>0 else P[::-1],'va_piedra')
    suelo_q(m,CX-3,YB-1,CX+3,yi+.6,15.0,'va_piedra')
    # fachada interior (lado de la puerta) y testero exterior
    Mp=MT(CX-NW,yi,0,0)    # mira a -y (hacia dentro)
    muro(m,Mp,0,2*NW,0,HM,[(NW+puerta[0],NW+puerta[1],ZI,puerta[3]),(NW-1,NW+1,8.3,9.9)],[(1.5,'va_terracota'),(HM,'va_cal')])
    arco(m,Mp,NW+puerta[0],NW+puerta[1],puerta[3],.02,'va_cal',y=0,n=14,soffit=False)
    q(m,MT(CX,YB-1.3,0),[(NW+1.3,0,0),(-NW-1.3,0,0),(-NW-1.3,0,13.2),(NW+1.3,0,13.2)],'va_piedra')
    for sg in(-1,1): m.caja((CX+sg*(NW+.65)-.65,YB-1.3,0),(CX+sg*(NW+.65)+.65,YB,13.2),'va_piedra',quita='-z+y')
    m.cara([(CX-7.5,YB-1.3,13.2),(CX+7.5,YB-1.3,13.2),(CX+3,YB-1.3,15),(CX-3,YB-1.3,15)],'va_piedra')
    m.cara([(CX-7.5,yi+.6,13.2),(CX-3,yi+.6,15),(CX+3,yi+.6,15),(CX+7.5,yi+.6,13.2)],'va_piedra')
    col.caja((CX-NW-1.3,YB-1.3,-.3),(CX+NW+1.3,YB,13),'blanco')
    for sg in(-1,1): col.caja((CX+sg*1.62 if sg>0 else CX-6.6,yi,-.3),(CX+6.6 if sg>0 else CX-1.62,YF,13),'blanco')
    # capillas laterales (volumen exterior con cupulita)
    for sg in(-1,1):
        x0,x1=sorted((CX+sg*(NW+1.3),CX+sg*(NW+5.6)))
        m.caja((x0,-124,0),(x1,-112,9.0),'va_piedra',quita='-z'); m.caja((x0-.2,-124.2,9.0),(x1+.2,-111.8,9.35),'va_talla',bisel=.03); col.caja((x0,-124,-.3),(x1,-112,9),'blanco')
        cx=(x0+x1)/2; torno(m,[(1.9,0),(1.9,.8),(2.0,1.0),(1.8,1.0),(1.55,1.9),(.9,2.55),(.25,2.75),(.3,3.3),(0,3.55)],'va_cantera',14,(cx,-118,9.3))
    # ---- suelo de baldosa en damero
    ny=int(round((yi-YB)/.62)); nx=int(round(2*NW/.62))
    for i in range(nx):
        for j in range(ny):
            x=CX-NW+i*2*NW/nx; y=YB+j*(yi-YB)/ny; eje=abs(x+NW/nx-CX)<1.25
            suelo_q(m,x+.006,y+.006,x+2*NW/nx-.006,y+(yi-YB)/ny-.006,ZI,'va_baldosa2' if (eje and (i+j)%2==0) or (not eje and (i%5==0 or j%5==0)) else 'va_baldosa')
    suelo_q(m,CX-NW,YB,CX+NW,yi,ZI-.008,'va_mugre')
    suelo_q(m,CX-1.6,yi,CX+1.6,YF+.02,ZI,'va_talla')
    col.caja((CX-NW,YB,-.3),(CX+NW,YF,ZI),'blanco',quita='-z'); rampa(CX-4.4,YF-.2,CX+4.4,YF+.5,ZI,.19,.9)
    # escalones de entrada por fuera
    for k,(z,s) in enumerate(((.26,.55),(.18,.95))):
        m.caja((CX-3.6-s*.6,YF,0),(CX+3.6+s*.6,YF+.45+s,z),'va_bordillo',bisel=.02,quita='-z')
    muro(m,MT(CX+NW,YB+.02,0,PI),0,2*NW,0,HM,[],[(1.5,'va_terracota'),(HM,'va_cal')])
    Mt_=MT(CX,YB+.04,0,PI)
    for u in(-5.3,5.3): cj(m,Mt_,(u-.35,-.3,ZI),(u+.35,0,HM-.2),'va_talla','+y',.03)
    arquivolta(m,Mt_,-5.0,5.0,10.6,.4,.25,'va_talla',24,rz=2.4); cj(m,Mt_,(-NW,-.3,HM-.2),(-5.0,0,HM+.12),'va_talla','+y'); cj(m,Mt_,(5.0,-.3,HM-.2),(NW,0,HM+.12),'va_talla','+y')
    # ---- coro sobre la entrada
    m.caja((CX-NW,yi-3.6,6.0),(CX+NW,yi,6.35),'va_blanco');
    for k in range(int(2*NW/.45)): x=CX-NW+.22+k*.45; torno(m,[(.07,0),(.04,.15),(.1,.4),(.035,.75),(.06,.85)],'madera',6,(x,yi-3.5,6.35))
    m.caja((CX-NW,yi-3.62,7.2),(CX+NW,yi-3.38,7.32),'madera_oscura',bisel=.02)
    for x in(CX-3.4,CX+3.4): torno(m,[(.34,0),(.34,.3),(.2,.45),(.17,5.3),(.3,5.5),(.34,5.66)],'va_talla',12,(x,yi-3.3,ZI)); col.tubo([(x,yi-3.3,0),(x,yi-3.3,6)],.3,'blanco',8,False)
    # ---- presbiterio, altar y retablo
    ya=YB+9.0
    for k,(z,d) in enumerate(((ZI+.17,0),(ZI+.34,.45))):
        m.caja((CX-NW,YB,ZI),(CX+NW,ya-d,z),'va_talla',quita='-z',bisel=.015); rampa(CX-NW+.45,YB,CX+NW-.45,ya-d,z,z-.17,.4)
    zp=ZI+.34
    suelo_q(m,CX-1.0,YB+2,CX+1.0,ya-.5,zp+.008,'toalla_granate')
    yt=YB+4.6
    m.caja((CX-1.5,yt-.5,zp),(CX+1.5,yt+.5,zp+.95),'va_talla',bisel=.03); m.caja((CX-1.65,yt-.62,zp+.95),(CX+1.65,yt+.62,zp+1.03),'sabana',bisel=.015)
    m.cara([(CX-.55,yt+.625,zp+.45),(CX+.55,yt+.625,zp+.45),(CX+.55,yt+.625,zp+1.03),(CX-.55,yt+.625,zp+1.03)][::-1],'sabana')
    col.caja((CX-1.65,yt-.62,0),(CX+1.65,yt+.62,zp+1),'blanco')
    for x in(-1.25,-.95,.95,1.25):
        torno(m,[(.08,0),(.03,.04),(.025,.32),(.05,.35)],'laton',8,(CX+x,yt,zp+1.03)); torno(m,[(.018,.35),(.018,.62)],'ceramica',6,(CX+x,yt,zp+1.03)); torno(m,[(.015,.62),(.02,.66),(0,.72)],'llama',5,(CX+x,yt,zp+1.03))
    for x in(-2.6,2.6):
        torno(m,[(.18,0),(.13,.1),(.24,.55),(.2,.6)],'ceramica',12,(CX+x,yt+.9,zp))
        for k in range(26):
            a=k*2.4; r=.27*((k*7)%9)/9; z=zp+.72+.28*((k*5)%7)/7; torno(m,[(0,-.05),(.07,0),(0,.05)],['blanco','tela_coral','tela_mostaza'][k%3],6,(CX+x+r*math.cos(a),yt+.9+r*math.sin(a),z)); m.tubo([(CX+x,yt+.9,zp+.5),(CX+x+r*math.cos(a),yt+.9+r*math.sin(a),z)],.008,'va_oliva',3,False)
    # retablo de madera y dorado
    yr=YB+.05
    m.caja((CX-4.6,yr,zp),(CX+4.6,yr+.55,zp+1.3),'madera_oscura',bisel=.03)
    for z0,z1,an in((zp+1.3,zp+4.6,4.4),(zp+4.9,zp+7.4,3.0)):
        m.caja((CX-an,yr,z0),(CX+an,yr+.25,z1),'madera',quita='-z')
        m.caja((CX-an-.2,yr,z1),(CX+an+.2,yr+.6,z1+.3),'laton',bisel=.04)
        cols=[-an+.25,-an/2.6,an/2.6,an-.25]
        for x in cols:
            torno(m,[(.17,0),(.17,.25),(.11,.35),(.13,z1-z0-.3),(.19,z1-z0-.18),(.19,z1-z0)],'laton',10,(CX+x,yr+.45,z0))
        for x in((cols[0]+cols[1])/2,(cols[2]+cols[3])/2,0):
            w=.55 if x==0 else .42; h0=z0+.5; h1_=z1-.5; M=MT(CX+x,yr+.26,0,PI)
            q(m,M,[(-w,0,h0),(w,0,h0),(w,0,h1_),(-w,0,h1_)],'va_vino'); arquivolta(m,M,-w,w,h1_,.1,.08,'laton',10)
            if x==0 and z0<zp+2:
                m.caja((CX-.07,yr+.3,h0+.2),(CX+.07,yr+.38,h1_-.1),'madera_oscura'); m.caja((CX-.6,yr+.3,h1_-.75),(CX+.6,yr+.38,h1_-.61),'madera_oscura')
            else: torno(m,[(.24,0),(.18,.5),(.12,.95),(.16,1.15),(.06,1.25),(.1,1.36),(.09,1.46),(0,1.5)],'va_celeste' if x>0 else 'va_hueso' if x==0 else 'va_terracota',10,(CX+x,yr+.4,h0),sy=.6)
    m.caja((CX-.08,yr+.1,zp+7.7),(CX+.08,yr+.24,zp+9.0),'laton'); m.caja((CX-.45,yr+.1,zp+8.4),(CX+.45,yr+.24,zp+8.56),'laton')
    col.caja((CX-4.6,YB,0),(CX+4.6,yr+.6,5),'blanco')
    # ambon y sillas
    m.caja((CX+3.0,ya-1.6,zp),(CX+3.7,ya-1.1,zp+1.15),'madera_oscura',bisel=.04); col.caja((CX+3.0,ya-1.6,0),(CX+3.7,ya-1.1,zp+1.15),'blanco')
    # ---- bancos de la nave
    y=ya+2.0
    while y<yi-6.0:
        for sg in(-1,1):
            x=CX+sg*3.35; pon('banca_iglesia',x,y,ZI,0); col.caja((x-1.98,y-.22,0),(x+1.98,y+.3,ZI+.95),'blanco')
            ASI.append([x-.8,y-.02,ZI,0,'sentado'])
        y+=1.15
    # cuadros de via crucis y pila
    for sg in(-1,1):
        for s in(5.6,15.6,20.4,30.4,35.5):
            y=yi-s; x=CX+sg*(NW-.05); M=MT(x,y,0,-sg*PI/2)
            cj(m,M,(-.42,-.05,2.5),(.42,.03,3.55),'madera_oscura','+y',.015); q(m,M,[(-.34,-.055,2.58),(.34,-.055,2.58),(.34,-.055,3.47),(-.34,-.055,3.47)],['va_mugre','va_anil','va_oliva'][int(s)%3])
            u_=(int(s)%5-2)*.06; q(m,M,[(u_-.2,-.06,2.6),(u_+.14,-.06,2.6),(u_,-.06,3.17)],'va_vino' if int(s)%2 else 'va_hueso'); torno(m,[(0,-.07),(.07,0),(0,.07)],'va_salmon',8,(u_,-.06,3.2),M,sy=.2)
            cj(m,M,(.15,-.07,2.62),(.185,-.055,3.4),'madera'); cj(m,M,(.04,-.07,3.2),(.3,-.055,3.235),'madera')
            for z_ in(2.56,3.47): cj(m,M,(-.36,-.075,z_),(.36,-.05,z_+.035),'laton')
    torno(m,[(.3,0),(.14,.12),(.11,.8),(.36,.98),(.38,1.08),(.3,1.08),(0,.99)],'va_talla',14,(CX-4.8,yi-1.6,ZI)); col.tubo([(CX-4.8,yi-1.6,0),(CX-4.8,yi-1.6,1.3)],.38,'blanco',8,False)
    # ---- lamparas colgantes
    for s in(9,19,29,39):
        y=yi-s; z=6.7
        m.tubo([(CX,y,z+.5),(CX,y,HM+NW*.62-.05)],.012,'metal_negro',4,False)
        torno(m,[(.0,-.25),(.12,-.1),(.05,.1),(.09,.3),(.03,.55),(0,.58)],'laton',10,(CX,y,z))
        for k in range(8):
            a=2*PI*k/8; c,sn=math.cos(a),math.sin(a)
            m.tubo([(CX+c*.08,y+sn*.08,z+.02),(CX+c*.45,y+sn*.45,z-.18),(CX+c*.72,y+sn*.72,z+.04)],.016,'laton',5,False)
            torno(m,[(.05,0),(.02,.02),(.018,.16)],'ceramica',5,(CX+c*.72,y+sn*.72,z+.04)); torno(m,[(.028,.16),(.035,.23),(0,.3)],'luz_calida',6,(CX+c*.72,y+sn*.72,z+.04))
        LUCES.append([CX,y,z-.45,1,.72,.42,75,.3])
    LUCES.append([CX-2.5,yt+1.5,3.6,1,.78,.5,45,.2]); LUCES.append([CX+2.5,yt+1.5,3.6,1,.78,.5,45,.2])
iglesia()
PUERTAS_D=[dict(p=[CX,YF-.9,ZI],g=0,w=3.2,h=5.0,m='madera_oscura')]

# ---- atrio
def atrio():
    m=calle(CX,-72)
    acera(-IN,-86,3.0,-F,.19,'va_paseo'); acera(-IN,-138,CX-NW-1.3,-86,.19,'va_tierra'); acera(CX+NW+1.3,-138,3.0,-86,.19,'va_tierra')
    for x0,x1 in((-IN+.2,CX-9),(CX+9,2.6)): suelo_q(suelo(CX,-72),x0,-81,x1,-64,.196,'jardin')
    suelo_q(suelo(CX,-72),CX-2.2,-84,CX+2.2,-60,.197,'va_paseo2')
    # tapia con arquillos y verja
    def tapia(x0,y0,x1,y1,hueco=None):
        a=math.atan2(y1-y0,x1-x0); L=math.hypot(x1-x0,y1-y0); M=MT(x0,y0,0,a); mm=calle((x0+x1)/2,(y0+y1)/2)
        n=int(L/3.2)
        tr=[(0,L)] if not hueco else [(0,hueco[0]),(hueco[1],L)]
        for p,r in tr:
            mm.caja((p,-.22,0),(r,.22,.95),'va_hueso',M,quita='-z'); mm.caja((p,-.28,.95),(r,.28,1.07),'va_talla',M,.02); col.caja((p,-.25,-.2),(r,.25,2.4),'blanco',M)
            k=max(1,int((r-p)/2.9))
            for i in range(k+1):
                u=p+(r-p)*i/k
                mm.caja((u-.3,-.32,0),(u+.3,.32,2.35),'va_amarillo',M,.02,'-z'); mm.caja((u-.38,-.4,2.35),(u+.38,.4,2.5),'va_talla',M,.02); torno(mm,[(.22,0),(.1,.12),(.17,.3),(0,.5)],'va_talla',8,(u,0,2.5),M)
                if i<k:
                    w=(r-p)/k
                    for j in range(1,int((w-.6)/.16)):
                        uu=u+.3+j*.16; mm.caja((uu-.01,-.01,1.07),(uu+.01,.01,2.05+.12*math.sin(PI*j/((w-.6)/.16))),'va_hierro',M,quita='-z')
                    mm.caja((u+.3,-.02,1.9),(u+w-.3,.02,1.94),'va_hierro',M)
    tapia(3.0,-F-.3,-IN+.3,-F-.3,(3.0-(CX+3.0),3.0-(CX-3.0)))
    tapia(-IN+.3,-F-.3,-IN+.3,-138); tapia(3.0,-138,3.0,-F-.3)
    # portada de entrada al atrio
    for x in(CX-3.4,CX+3.4):
        m.caja((x-.45,-F-.75,0),(x+.45,-F+.15,3.6),'va_amarillo',quita='-z',bisel=.03); m.caja((x-.58,-F-.88,3.6),(x+.58,-F+.28,3.85),'va_talla',bisel=.03)
        torno(m,[(.34,0),(.3,.2),(.12,.55),(.18,.75),(0,.95)],'va_talla',10,(x,-F-.3,3.85)); col.caja((x-.45,-F-.75,0),(x+.45,-F+.15,3.6),'blanco')
    # canones antiguos junto a las torres y cruz atrial
    for x in(CX-10.6,CX+10.6):
        y=-81.6; m.tubo([(x,y-.9,.72),(x,y-.2,.78),(x,y+.9,.9),(x,y+1.0,.91)],[.24,.2,.13,.16],'metal_negro',12)
        for s in(-.28,.28):
            P=[(x+s,y-.3+.4*math.cos(2*PI*k/14),.19+.4+.4*math.sin(2*PI*k/14)) for k in range(15)]; m.tubo(P,.05,'madera_oscura',5,False)
            for k in range(0,14,2): m.tubo([(x+s,y-.3,.59),P[k]],.028,'madera_oscura',4,False)
        m.caja((x-.16,y-1.0,.3),(x+.16,y+.1,.55),'madera_oscura',bisel=.03); col.caja((x-.45,y-1.1,0),(x+.45,y+1.0,1),'blanco')
    for k,(s,z) in enumerate(((1.3,.45),(.95,.75),(.6,1.05))): m.caja((3-9.5-s,-70-s,0),(3-9.5+s,-70+s,z),'va_talla',bisel=.03,quita='-z')
    m.caja((-6.64,-70.14,1.05),(-6.36,-69.86,4.2),'va_talla',bisel=.04); m.caja((-7.35,-70.12,3.2),(-5.65,-69.88,3.48),'va_talla',bisel=.04); col.caja((-7.8,-71.3,0),(-5.2,-68.7,1.05),'blanco')
    for x,y in((-37,-66),(-37,-76),(-31,-70),(-4,-78),(-2,-64),(-39,-94),(-39,-112),(-1,-96),(-1,-116),(-37,-130)):
        pon('arbol_laurel',x,y,.18,R.uniform(0,6.28),R.uniform(.62,.85)); col.tubo([(x,y,0),(x,y,3)],.26,'blanco',6,False)
    for x,y in((-40,-84),(1,-88),(-33,-63),(-5,-63)): pon('coco_c',x,y,.19,R.uniform(0,6.28),R.uniform(.9,1.1))
    for x in range(-40,1,3):
        if abs(x-CX)>5: pon('verde_a',x,-63.2,.19,R.uniform(0,6.28),R.uniform(.6,.9))
    for x,y,g in((CX-6,-66,PI/2),(CX+6,-66,-PI/2),(CX-6,-75,PI/2),(CX+6,-75,-PI/2)): pon('banco_plaza',x,y,.19,g); ccol(MT(x,y,.19,g),(-.9,-.28,0),(.9,.42,.9)); ASI.append([x,y,.19,g,'sentado'])
    for x,y in((CX-3.0,-62),(CX+3.0,-62),(CX-12,-72),(CX+12,-72)): pon('farola_plaza',x,y,.19); col.tubo([(x,y,0),(x,y,3)],.14,'blanco',6,False); LUCES.append([x,y,3.8,1,.68,.36,150,.2])
    for x in(CX-4.6,CX+4.6): LUCES.append([x,-83.2,.6,1,.72,.42,110,.15])
atrio()

# ---------------------------------------------------------------- cafeteria
KX0,KX1=4.0,18.4; KY=60.0; KFONDO=69.6; KPAT=80.6; KZ=.2; KH=4.7
def cafe():
    m=caf; w=KX1-KX0; M=MT(KX0,KY,0)
    puertas=[(2.3,4.3),(10.1,12.1)]; vents=[(.6,1.7),(5.2,6.8),(7.6,9.2),(12.8,13.9)]
    huecos=[(a,b,KZ,3.15) for a,b in puertas]+[(a,b,1.0,3.15) for a,b in vents]
    muro(m,M,0,w,0,6.0,huecos,[(1.0,'va_oliva'),(6.0,'va_hueso')])
    for a,b in puertas:
        mocheta(m,M,a,b,KZ,3.15,.35,'va_talla',suelo_=False); arco(m,M,a,b,3.15,.35,'va_hueso','va_talla',n=12,rz=.55); arquivolta(m,M,a,b,3.15,.16,.06,'va_talla',12,rz=.55)
        for e in(a-.16,b): cj(m,M,(e,-.06,KZ),(e+.16,0,2.6),'va_talla','+y',.015)
    for a,b in vents:
        mocheta(m,M,a,b,1.0,3.15,.35,'va_hueso'); arco(m,M,a,b,3.15,.35,'va_hueso','va_talla',n=10,rz=.4); arquivolta(m,M,a,b,3.15,.14,.05,'va_talla',10,rz=.4)
        q(m,M,[(a,.25,1.0),(b,.25,1.0),(b,.25,3.15),(a,.25,3.15)],'vidrio')
        for u in(a+.03,(a+b)/2,b-.03): cj(m,M,(u-.03,.22,1.0),(u+.03,.28,3.1),'madera_oscura')
        for z in(1.03,2.45): cj(m,M,(a,.22,z-.03),(b,.28,z+.03),'madera_oscura')
        reja(m,M,a-.03,b+.03,1.0,2.55,paso=.16,adorno=True); cj(m,M,(a-.12,-.14,.9),(b+.12,0,1.0),'va_talla','+y')
        # maceta en el alfeizar
        for k in range(2):
            u=a+.25+k*(b-a-.5); torno(m,[(.07,0),(.11,.18),(.09,.19)],'va_terracota',10,(u,.12,1.0),M); pon('cesped',KX0+u,KY+.12,1.16,k*2,1.4)
    for z,s in((4.5,.12),(5.7,.2)): cj(m,M,(0,-s,z),(w,0,z+.16),'va_talla','+y',.02)
    cj(m,M,(0,-.05,6.0),(w,.3,6.1),'va_talla')
    cj(m,M,(4.6,-.07,3.7),(9.8,0,4.4),'va_anil','+y',.02); texto(m,M,'CAFÉ LA CEIBA',.46,'va_hueso',(7.2,-.075,4.06),4.9)
    cj(m,M,(12.55,-.09,1.3),(12.62,0,2.6),'metal_negro')  # pizarra junto a la puerta
    Mp=MT(KX0+9.55,KY-.5,.18)
    cj(m,Mp,(-.3,-.03,.1),(.3,.03,1.05),'madera','',.012); q(m,Mp,[(-.25,-.035,.18),(.25,-.035,.18),(.25,-.035,.98),(-.25,-.035,.98)],'pantalla')
    for i,s in enumerate(['HOY','Café de olla','Horchata','Marquesitas']): texto(m,Mp,s,.085 if i else .13,'blanco',(0,-.04,.86-i*.17),.46)
    col.caja((KX0+9.25,KY-.55,0),(KX0+9.85,KY-.45,1.2),'blanco')
    # farolillos de fachada
    for u in(1.95,4.65,9.75,12.45):
        cj(m,M,(u-.02,-.3,3.02),(u+.02,0,3.06),'metal_negro'); torno(m,[(.03,0),(.1,.04),(.13,.3),(.02,.32)],'luz_calida',6,(u,-.3,2.68),M); torno(m,[(.17,.32),(.03,.43),(0,.45)],'metal_negro',6,(u,-.3,2.68),M)
        LUCES.append([KX0+u,KY-.5,2.8,1,.7,.4,40,.1])
    # ---- paredes del salon
    t=.35
    def pared(x0,y0,x1,y1,h,huecos=[],bandas=None):
        a=math.atan2(y1-y0,x1-x0); L=math.hypot(x1-x0,y1-y0); muro(m,MT(x0,y0,0,a),0,L,0,h,huecos,bandas or [(1.15,'va_terracota'),(h,'va_cafe')])
    xa,xb=KX0+t,KX1-t; ya,yb=KY+t,KFONDO
    pared(xa,ya,xa,yb,KH)   # mira a +x
    pared(xb,yb,xb,ya,KH)
    pared(xb,ya,xa,ya,KH,[(xb-(KX0+b),xb-(KX0+a),(KZ if (a,b) in puertas else 1.0),3.15) for a,b in puertas+vents])
    for a,b in puertas: arco(m,MT(xb,ya,0,PI),xb-(KX0+b),xb-(KX0+a),3.15,0,'va_cafe',n=12,rz=.55,soffit=False)
    # arqueria hacia el patio
    arcos=[(.7,4.1),(4.9,8.8),(9.6,13.0)]
    Ms=MT(xa,yb,0); ha=[(a,b,KZ,3.7) for a,b in arcos]
    muro(m,Ms,0,xb-xa,0,KH,ha,[(1.15,'va_terracota'),(KH,'va_cafe')])
    muro(m,Ms,0,xb-xa,0,6.0,ha,[(1.15,'va_terracota'),(6.0,'va_patio')],y=.45,dentro=True)
    for a,b in arcos:
        mocheta(m,Ms,a,b,KZ,3.7,.45,'va_talla',suelo_=False); arco(m,Ms,a,b,3.7,.45,'va_cafe','va_talla',n=14,rz=1.0)
        arco(m,Ms,a,b,3.7,0,'va_patio',y=.45,n=14,rz=1.0,dentro=True,soffit=False); arquivolta(m,Ms,a,b,3.7,.14,.05,'va_talla',14,rz=1.0)
        for e in(a,b): cj(m,Ms,(e-.14,-.06,2.6),(e+.14,.51,2.74),'va_talla','',.02)
    for p,r in((0,.7),(4.1,4.9),(8.8,9.6),(13.0,xb-xa)): col.caja((xa+p,yb,0),(xa+r,yb+.45,KH),'blanco')
    # fachada: choques entre puertas
    prev=0
    for a,b in puertas+[(w,w)]:
        col.caja((KX0+prev,KY,0),(KX0+a,KY+t,6),'blanco'); prev=b
    col.caja((KX0,KY,0),(xa,yb,6),'blanco'); col.caja((xb,KY,0),(KX1,yb,6),'blanco')
    # techo con vigas
    suelo_q(m,KX0,KY+.01,KX1,yb+.45,KH+.35,'va_mugre')
    m.cara([(xa,ya,KH),(xa,yb,KH),(xb,yb,KH),(xb,ya,KH)],'va_hueso')
    k=xa+.5
    while k<xb-.3: m.caja((k-.08,ya,KH-.22),(k+.08,yb,KH),'madera_oscura',quita='+z',bisel=.015); k+=.95
    m.caja((xa,ya,KH-.3),(xb,ya+.14,KH-.22),'madera_oscura'); m.caja((xa,yb-.14,KH-.3),(xb,yb,KH-.22),'madera_oscura')
    # fuera: laterales y trasera altas
    for x,inv in((KX0,True),(KX1,False)):
        P=[(x,KY,0),(x,KPAT+.35,0),(x,KPAT+.35,6.0),(x,KY,6.0)]; m.cara(P[::-1] if inv else P,'va_hueso')
    m.cara([(KX1,KPAT+.35,0),(KX0,KPAT+.35,0),(KX0,KPAT+.35,6),(KX1,KPAT+.35,6)],'va_hueso')
    # patio: muros ocre con desconchones y hornacinas
    pared(xa,yb+.45,xa,KPAT,5.6,[],[(1.15,'va_terracota'),(5.6,'va_patio')]); pared(xb,KPAT,xb,yb+.45,5.6,[],[(1.15,'va_terracota'),(5.6,'va_patio')]); pared(xa,KPAT,xb,KPAT,5.6,[],[(1.15,'va_terracota'),(5.6,'va_patio')])
    for x0,x1,y0,y1 in((KX0,xa,yb+.45,KPAT+.35),(xb,KX1,yb+.45,KPAT+.35),(xa,xb,KPAT,KPAT+.35)):
        m.caja((x0-.05,y0,5.6),(x1+.05,y1,5.75),'va_talla',bisel=.02); col.caja((x0,y0,0),(x1,y1,6),'blanco')
    for x in(KX0+3.6,KX0+7.2,KX0+10.8):
        Mn=MT(x,KPAT-.004,0); arquivolta(m,Mn,-.55,.55,2.9,.14,.1,'va_talla',10);
        q(m,Mn,[(-.55,0,1.8),(.55,0,1.8),(.55,0,2.35),(-.55,0,2.35)],'va_anil'); P=[(.55*math.cos(PI*k/10),0,2.35+.55*math.sin(PI*k/10)) for k in range(11)]
        for k in range(10): q(m,Mn,[(0,0,2.35),P[k],P[k+1]],'va_anil')
        cj(m,Mn,(-.7,-.22,1.66),(.7,0,1.8),'va_talla','',.02); torno(m,[(.1,0),(.19,.2),(.12,.45),(.15,.5)],'va_terracota',12,(0,-.12,1.8),Mn); pon('lirio',x,KPAT-.13,2.2,x,.55)
    # enredadera (buganvilla) en matas que cuelgan
    def mata_pared(p,n_,rad,flor):
        for i in range(n_):
            d=V(R.gauss(0,rad),R.gauss(0,rad),R.gauss(0,rad*1.1)); 
            d=d-n_*0 if False else d
            c=p+V(d.x*abs(n_dir.y),d.y*abs(n_dir.x),d.z)+n_dir*R.uniform(.02,.2)
            a=V(R.gauss(0,1),R.gauss(0,1),R.gauss(0,1)).normalized()*R.uniform(.06,.1); b=a.orthogonal().normalized()*.045
            cc=(.45,.02,.12) if (flor and R.random()<.6) else (R.uniform(.02,.06),R.uniform(.09,.17),.02)
            m.cara([c-a,c-b,c+a,c+b],'hoja',col=[cc]*4); m.cara([c-a,c+b,c+a,c-b],'hoja',col=[cc]*4)
    for n_dir,base_,eje,largo in ((V(0,-1,0),V(xa,KPAT-.02,0),V(1,0,0),xb-xa),(V(1,0,0),V(xa+.02,yb+.6,0),V(0,1,0),KPAT-yb-.7),(V(-1,0,0),V(xb-.02,yb+.6,0),V(0,1,0),KPAT-yb-.7)):
        for k in range(int(largo/2.6)+1):
            u=min(largo-.3,.3+k*2.6+R.uniform(-.4,.4)); flor=R.random()<.45
            for j in range(R.randrange(5,11)):
                p=base_+eje*(u+R.gauss(0,.45))+V(0,0,5.5-j*R.uniform(.12,.3))
                p.x=min(max(p.x,xa+.02),xb-.02); p.y=min(p.y,KPAT-.02)
                mata_pared(p,34,.17,flor)
    # ---- suelo hidraulico
    paso=.4
    nx=int(math.ceil((xb-xa)/paso)); ny=int(math.ceil((KPAT-ya)/paso)); ex=(xb-xa)/nx; ey=(KPAT-ya)/ny
    z=KZ
    for i in range(nx):
        for j in range(ny):
            x0,y0=xa+i*ex,ya+j*ey; x1,y1=x0+ex,y0+ey; cx,cy=(x0+x1)/2,(y0+y1)/2; a,b=ex*.3,ey*.3
            m.cara([(x0+a,y0,z),(x1-a,y0,z),(x1,y0+b,z),(x1,y1-b,z),(x1-a,y1,z),(x0+a,y1,z),(x0,y1-b,z),(x0,y0+b,z)],'va_hidra_crema')
            for P in([(x0,y0),(x0+a,y0),(x0,y0+b)],[(x1,y0),(x1,y0+b),(x1-a,y0)],[(x1,y1),(x1-a,y1),(x1,y1-b)],[(x0,y1),(x0,y1-b),(x0+a,y1)]): m.cara([(px,py,z) for px,py in P],'va_hidra_verde')
            r=.3 if (i+j)%2==0 else .17
            m.cara([(cx,cy-ey*r,z+.004),(cx+ex*r,cy,z+.004),(cx,cy+ey*r,z+.004),(cx-ex*r,cy,z+.004)],'va_hidra_vino')
            if (i+j)%2==0: m.cara([(cx,cy-ey*.11,z+.008),(cx+ex*.11,cy,z+.008),(cx,cy+ey*.11,z+.008),(cx-ex*.11,cy,z+.008)],'va_hidra_crema')
    for a,b in puertas: suelo_q(m,KX0+a,KY-.02,KX0+b,ya,KZ,'va_talla')
    col.caja((KX0,KY,-.3),(KX1,KPAT+.3,KZ),'blanco',quita='-z')
    for a,b in puertas: rampa(KX0+a+.1,KY-.05,KX0+b-.1,KY+.4,KZ,.18,.2)
    # ---- barra (pared izquierda)
    bx=xa+1.55; y0,y1=ya+1.6,yb-1.4
    m.caja((bx,y0,KZ),(bx+.55,y1,KZ+1.04),'madera',quita='-z',bisel=.02); m.caja((bx-.08,y0-.08,KZ+1.04),(bx+.7,y1+.08,KZ+1.11),'marmol_gris',bisel=.015)
    k=y0+.1
    while k<y1-.3: m.caja((bx+.55,k,KZ+.14),(bx+.575,k+.42,KZ+.92),'madera_oscura',bisel=.01); k+=.52
    m.caja((bx+.55,y0,KZ+.02),(bx+.6,y1,KZ+.12),'laton')
    col.caja((bx-.08,y0-.08,0),(bx+.72,y1+.08,KZ+1.15),'blanco')
    for z in(1.45,1.95,2.45,2.95):
        m.caja((xa,y0,KZ+z-.04),(xa+.3,y1,KZ+z),'madera_oscura')
        k=y0+.12
        while k<y1-.1:
            if R.random()<.5: torno(m,[(.045,0),(.05,.2),(.018,.26),(.016,.34),(0,.345)],R.choice(['vidrio','va_vino','va_oliva','laton','vidrio_ventana']),8,(xa+.16,k,KZ+z))
            else: torno(m,[(.03,0),(.055,.09),(.05,.095),(0,.02)],R.choice(['ceramica','ceramica','va_anil','va_terracota']),10,(xa+.16,k,KZ+z))
            k+=R.uniform(.14,.24)
    # maquina de cafe, molinillo, vitrina de pan
    mx=bx+.2; z=KZ+1.11
    m.caja((mx-.22,y0+.4,z),(mx+.25,y0+1.15,z+.42),'acero',bisel=.05); m.caja((mx-.24,y0+.38,z+.42),(mx+.27,y0+1.17,z+.46),'metal_negro',bisel=.01)
    for k in(y0+.6,y0+.95): m.tubo([(mx+.25,k,z+.22),(mx+.36,k,z+.2),(mx+.38,k,z+.1)],.022,'metal_negro',6); torno(m,[(.028,0),(.035,.06),(0,.005)],'ceramica',8,(mx+.38,k,z))
    torno(m,[(.11,0),(.09,.24),(.05,.28),(.13,.46),(.13,.5),(0,.52)],'metal_negro',10,(mx,y0+1.5,z))
    for k in range(4): torno(m,[(.03,0),(.042,.07),(.038,.072),(0,.012)],'ceramica',10,(mx-.05+.1*(k%2),y0+1.95+k*.11,z))
    vy=y1-1.6
    m.caja((bx,vy,z),(bx+.55,vy+1.2,z+.04),'madera_oscura')
    for k in range(16): torno(m,[(.085,0),(.08,.045),(.05,.07),(0,.08)],'va_ocre' if k%3 else 'va_terracota',10,(bx+.15+.24*(k%2),vy+.12+(k//2)*.14,z+.04),sy=.8)
    for P in([(bx+.56,vy,z),(bx+.56,vy+1.2,z),(bx+.45,vy+1.2,z+.34),(bx+.45,vy,z+.34)],[(bx+.45,vy,z+.34),(bx+.45,vy+1.2,z+.34),(bx-.02,vy+1.2,z+.34),(bx-.02,vy,z+.34)]): m.cara(P,'vidrio')
    PUESTOS.append([xa+.95,y0+1.3,KZ,PI/2,'quieto']); PUESTOS.append([xa+.95,y1-1.2,KZ,PI/2,'quieto'])
    for k in range(4):
        y=y0+.55+k*1.15
        if y<y1: pon('taburete_bar',bx+1.15,y,KZ,PI/2); col.tubo([(bx+1.15,y,0),(bx+1.15,y,KZ+.8)],.2,'blanco',6,False); ASI.append([bx+1.15,y,KZ,-PI/2,'sentado'])
    texto(m,MT(xa+.01,(y0+y1)/2,0,PI/2),'café de grano · chocolate · pan dulce',.19,'va_hueso',(0,0,3.85),5.5)
    # ---- mesas
    def mesa(x,y,z,g=0,n=2):
        pon('mesa_cafe',x,y,z,g); col.tubo([(x,y,0),(x,y,z+.75)],.3,'blanco',8,False)
        for k in range(n):
            a=g+k*2*PI/n+R.uniform(-.15,.15); px,py=x+math.sin(a)*.62,y-math.cos(a)*.62; gg=a+PI  # la silla mira a la mesa
            gg=math.atan2(px-x,-(py-y))
            pon('silla_cafe',px,py,z,gg+R.uniform(-.12,.12)); ASI.append([round(px,2),round(py,2),z,round(gg,3),'sentado'])
    for x,y in((KX0+6.0,ya+1.7),(KX0+9.2,ya+2.2),(KX0+12.3,ya+1.6),(KX0+6.3,ya+5.2),(KX0+9.6,ya+6.0),(KX0+12.4,ya+4.7),(KX0+12.3,ya+7.4)):
        mesa(x,y,KZ,R.uniform(0,3),R.choice([2,2,3]))
        pon('lampara_campana',x,y,3.0,0,.85); m.tubo([(x,y,3.35),(x,y,KH-.05)],.008,'metal_negro',4,False); LUCES.append([x,y,2.9,1,.72,.42,28,.1])
    for x,y in((KX0+3.0,73.0),(KX0+3.2,77.3),(KX0+11.2,72.8),(KX0+11.4,77.5),(KX0+7.2,78.3)): mesa(x,y,KZ,R.uniform(0,3),R.choice([2,3,4]))
    # fuente pequena del patio
    px,py=KX0+7.2,74.4
    torno(m,[(1.15,0),(1.15,.34),(1.22,.4),(1.2,.48),(.98,.48),(.95,.14),(0,.14)],'va_talla',8,(px,py,KZ),suave=False)
    for k in range(8): a=2*PI*(k+.5)/8; m.cara([(px+1.16*math.cos(a+d),py+1.16*math.sin(a+d),KZ+h) for d,h in((-.25,.06),(.25,.06),(.25,.3),(-.25,.3))],'va_anil')
    torno(m,[(.18,.14),(.09,.3),(.07,.9),(.36,1.04),(.38,1.1),(.3,1.1),(.04,1.03),(.04,1.3),(.09,1.4),(0,1.45)],'va_talla',14,(px,py,KZ))
    AGUA.append(dict(id='patio',t='clara',h=KZ+.38,f=KZ+.14,refl=0,p=[dict(e=[[round(px+.95*math.cos(2*PI*(k)/8),3),round(py+.95*math.sin(2*PI*k/8),3)] for k in range(8)],i=[])]))
    col.tubo([(px,py,0),(px,py,1.2)],1.18,'blanco',10,True)
    # plantas
    for x,y,e in((xa+.5,KPAT-.6,1.0),(xb-.5,KPAT-.6,1.1),(xa+.5,yb+1.0,.8),(xb-.5,yb+1.0,.85),(xb-.5,75.0,.7),(xa+.5,75.4,.75),(KX0+9.4,KPAT-.5,.7),(KX0+4.9,KPAT-.5,.7),(xb-.5,ya+.6,.7),(xa+.5,ya+.55,.7)):
        pon('maceta_grande',x,y,KZ,R.uniform(0,6),e); col.tubo([(x,y,0),(x,y,1)],.3*e,'blanco',8,False)
        pon(R.choice(['verde_a','lirio','croton','verde_a']),x,y,KZ+.5*e,R.uniform(0,6),.62*e)
    for x,y in((xa+.6,78.6),(xb-.7,73.0)): pon('coco_c',x,y,KZ,R.uniform(0,6),.72)
    for i in range(26): pon(R.choice(['lirio','graminea','verde_a']),R.choice([xa+.22,xb-.22]),R.uniform(yb+1.6,KPAT-1.2),KZ,R.uniform(0,6),.5)
    # guirnaldas de bombillas en el patio
    for k,y in enumerate((71.3,73.8,76.3,78.8)):
        P=[(xa+(xb-xa)*i/14,y+(xb-xa)*0+(.9 if k%2 else -.9)*(i/14-.5),4.3-.55*math.sin(PI*i/14)) for i in range(15)]
        m.tubo(P,.008,'metal_negro',3,False)
        for p in P[1:-1]: torno(m,[(0,-.13),(.04,-.09),(.045,-.04),(.018,0)],'luz_calida',6,p)
        LUCES.append([KX0+4,y,3.6,1,.72,.42,35,.2]); LUCES.append([KX0+10.5,y,3.6,1,.72,.42,35,.2])
    LUCES.append([xa+1.0,y0+1,3.6,1,.75,.45,30,.1]); LUCES.append([xa+1.0,y1-1,3.6,1,.75,.45,30,.1]); LUCES.append([KX0+9,ya+3.5,4.0,1,.78,.5,45,.3])
cafe()
for x,y in((11.0,79.0),):pass

# ---------------------------------------------------------------- palacio con portales (este)
def palacio():
    X=F; y0,y1=-22.0,26.0; L=y1-y0; M=MT(X,y1,0,-PI/2)   # u: hacia -y ; fuera: -x
    m=casas(X+4,0); D=4.2; n=11; s=L/n; h1=4.6; H=9.0
    arcs=[(i*s+.42,(i+1)*s-.42) for i in range(n)]
    muro(m,M,0,L,0,h1,[(a,b,.18,h1-.45) for a,b in arcs],[(1.0,'va_piedra'),(h1,'va_amarillo')])
    muro(m,M,0,L,0,h1,[(a,b,.18,h1-.45) for a,b in arcs],[(h1,'va_amarillo')],y=.55,dentro=True)
    for i,(a,b) in enumerate(arcs):
        mocheta(m,M,a,b,.18,h1-.45,.55,'va_hueso',suelo_=False); arco(m,M,a,b,h1-.45,.55,'va_amarillo','va_hueso',n=12,rz=1.4); arco(m,M,a,b,h1-.45,0,'va_amarillo',y=.55,n=12,rz=1.4,dentro=True,soffit=False)
        arquivolta(m,M,a,b,h1-.45,.18,.07,'va_blanco',12,rz=1.4)
    for i in range(n+1):
        u=i*s; cj(m,M,(u-.5,-.08,.18),(u+.5,.63,.55),'va_talla','',.02); cj(m,M,(u-.48,-.1,h1-1.9),(u+.48,.64,h1-1.72),'va_talla','',.02)
        ccol(M,(max(0,u-.45),0,0),(min(L,u+.45),.55,h1))
    # fondo del portal con puertas
    pts=[]
    for i in range(n):
        cx=(i+.5)*s; pts.append((cx-.75,cx+.75,.18,3.2))
    muro(m,M,0,L,0,h1,pts,[(1.3,'va_vino'),(h1,'va_hueso')],y=D)
    for i,(a,b,c,d) in enumerate(pts):
        mocheta(m,M,a,b,c,d,.2,'va_talla',y=D,suelo_=False); hoja_puerta(m,M,a,b,c,d,D+.2,'madera_oscura','va_talla',False)
        for e in(a-.14,b): cj(m,M,(e,D-.05,.18),(e+.14,D,d),'va_talla','+y')
        cj(m,M,(a-.2,D-.08,d),(b+.2,D,d+.18),'va_talla','+y')
        if i%2==0:
            cj(m,M,((a+b)/2-.01,D/2-.01,h1-1.0),((a+b)/2+.01,D/2+.01,h1),'metal_negro'); torno(m,[(.04,0),(.13,.06),(.16,.34),(.03,.4)],'luz_calida',6,((a+b)/2,D/2,h1-1.35),M)
            p=M@V((a+b)/2,D/2,h1-1.5); LUCES.append([round(p.x,2),round(p.y,2),round(p.z,2),1,.7,.4,60,.15])
    q(m,M,[(0,.0,h1),(0,D,h1),(L,D,h1),(L,0,h1)],'va_hueso')
    for k in range(int(L/1.1)): cj(m,M,(.5+k*1.1,.55,h1-.16),(.66+k*1.1,D,h1),'madera_oscura','+z')
    col.caja((0,D,0),(L,D+6,H),'blanco',M)
    # planta alta
    vs=[((i+.5)*s-.7,(i+.5)*s+.7,h1+.45,H-1.3) for i in range(n)]
    muro(m,M,0,L,h1,H+.7,vs,[(H+.7,'va_amarillo')])
    for i,(a,b,c,d) in enumerate(vs):
        mocheta(m,M,a,b,c,d,.3,'va_blanco'); arco(m,M,a,b,d,.3,'va_amarillo','va_blanco',n=10); ventana(m,M,a,b,c,d,.3,'va_oliva',False); arquivolta(m,M,a,b,d,.16,.08,'va_blanco',10)
        for e in(a-.14,b): cj(m,M,(e,-.07,c),(e+.14,0,d-.7),'va_blanco','+y')
        cj(m,M,(a-.35,-.7,h1+.3),(b+.35,0,h1+.45),'va_talla','+y',.02); reja(m,M,a-.3,b+.3,h1+.45,h1+1.45,y=-.64,paso=.13)
    for z,sal in((h1,.3),(H,.35),(H+.55,.15)): cj(m,M,(-.1,-sal,z-.1),(L+.1,0,z+.12),'va_blanco','+y',.02)
    cj(m,M,(-.1,-.1,H+.7),(L+.1,.35,H+.82),'va_blanco')
    for i in range(n+1): torno(m,[(.18,0),(.09,.15),(.17,.36),(0,.62)],'va_blanco',8,(i*s,.1,H+.82),M)
    # remate central con reloj y rotulo
    per=[(L/2-4,H+.82),(L/2-2.4,H+1.5),(L/2-1.2,H+2.4),(L/2,H+2.7),(L/2+1.2,H+2.4),(L/2+2.4,H+1.5),(L/2+4,H+.82)]
    for (a,za),(b,zb) in zip(per,per[1:]):
        q(m,M,[(a,-.05,H+.7),(b,-.05,H+.7),(b,-.05,zb),(a,-.05,za)],'va_amarillo'); q(m,M,[(a,-.05,H+.7),(a,.3,H+.7),(b,.3,H+.7),(b,-.05,H+.7)],'va_amarillo'); q(m,M,[(b,.3,zb),(a,.3,za),(a,.3,H+.7),(b,.3,H+.7)],'va_amarillo'); barra(m,M,(a,-.08,za),(b,-.08,zb),.1,'va_blanco',6)
    P=[(L/2+.6*math.cos(2*PI*k/20),-.08,H+1.55+.6*math.sin(2*PI*k/20)) for k in range(20)]
    for k in range(20): q(m,M,[(L/2,-.08,H+1.55),P[k],P[(k+1)%20]],'va_blanco')
    barra(m,M,(L/2,-.09,H+1.55),(L/2+.04,-.09,H+1.95),.018,'metal_negro'); barra(m,M,(L/2,-.09,H+1.55),(L/2+.28,-.09,H+1.45),.022,'metal_negro')
    cj(m,M,(L/2-3.4,-.09,h1-.36),(L/2+3.4,0,h1+.18),'va_blanco','+y',.012); texto(m,M,'PALACIO MUNICIPAL',.4,'va_vino',(L/2,-.095,h1-.09),6.4)
    # laterales, trasera, azotea
    for u,inv in((0,True),(L,False)):
        P=[(u,0,h1),(u,D+6,h1),(u,D+6,H+.7),(u,0,H+.7)]; q(m,M,P if not inv else P[::-1],'va_amarillo')
        P=[(u,D,0),(u,D+6,0),(u,D+6,h1),(u,D,h1)]; q(m,M,P if not inv else P[::-1],'va_amarillo')
        P=[(u,0,0),(u,D,0),(u,D,h1),(u,0,h1)]
        muro(m,M@MT(u,0,0,PI/2) if u else M@MT(0,D,0,-PI/2),0,D,0,h1,[(.55,D-.55,.18,h1-.45)],[(1.0,'va_piedra'),(h1,'va_amarillo')])
    q(m,M,[(0,.3,H),(L,.3,H),(L,D+6,H),(0,D+6,H)],'va_mugre'); q(m,M,[(L,D+6,0),(0,D+6,0),(0,D+6,H),(L,D+6,H)],'va_hueso')
    col.caja((0,0,h1),(L,D,H),'blanco',M)
    for u in(9.0,20.0,31.0,40.0): p=M@V(u,D-.5,.18); pon('banco_plaza',p.x,p.y,.18,-PI/2); ASI.append([p.x,p.y,.18,-PI/2,'sentado']); ccol(M@MT(u,D-.5,.18),(-.9,-.28,0),(.9,.42,.9))
palacio()

# ---------------------------------------------------------------- manzanas
# frentes de la plaza (el frente mira a la derecha del sentido de avance)
fila(-IN,F,KX0,F,.3); fila(KX1,F,IN,F,.35)
fila(-F,-IN,-F,IN,.55,11)
fila(F,IN,F,26.0,.2); fila(F,-22.0,F,-IN,.4)
fila(IN,-F,3.4,-F,.3)
# casas de detras de la cafeteria y de la iglesia
# prolongaciones: dos caras por calle
for sx in(-1,1):
    for s in(-1,1):
        X=sx*F; Xi=sx*IN; Y=s*F; Yi=s*IN
        # calles norte-sur: cara exterior (x=+-60) y cara interior (x=+-43)
        def nsl(x,ya,yb,mira):   # mira=+1: fachada hacia +x
            a,b=sorted((ya,yb));
            if mira>0: fila(x,a,x,b,.25)
            else: fila(x,b,x,a,.25)
        def ewl(y,xa,xb,mira):   # mira=+1: hacia +y
            a,b=sorted((xa,xb))
            if mira<0: fila(a,y,b,y,.25)
            else: fila(b,y,a,y,.25)
        nsl(X,Y,s*FIN,-sx)
        if not(s<0 and sx<0): nsl(Xi,Y if s>0 else -F,s*FIN,sx)
        else: nsl(Xi,-139,-FIN,sx)
        ewl(Y,X,sx*FIN,-s); ewl(Yi,X,sx*FIN,s)
# cierres de calle al fondo
for s in(-1,1):
    for t in(-51.5,51.5):
        a=s*(FIN+.2)
        # calle N-S en x=t
        if s>0: fila(t-9,a,t+9,a,.5)
        else: fila(t+9,a,t-9,a,.5)
        if s>0: fila(a,t+9,a,t-9,.5)
        else: fila(a,t-9,a,t+9,.5)
# ---------------------------------------------------------------- verde en los patios y al fondo
def patios():
    bloques=[]
    for x0,x1,y0,y1 in [(-IN+10,IN-10,F+22,FIN),(-IN+10,IN-10,-FIN,-140),(F+13,FIN,-IN+11,IN-11),(-FIN,-F-13,-IN+11,IN-11),(6,IN-10,-FIN,-F-12)]+[(min(sx*(F+11),sx*FIN),max(sx*(F+11),sx*FIN),min(s*(F+11),s*FIN),max(s*(F+11),s*FIN)) for sx in(-1,1) for s in(-1,1)]:
        area=(x1-x0)*(y1-y0); n=int(area/420)
        for i in range(n):
            x,y=R.uniform(x0,x1),R.uniform(y0,y1); e=R.uniform(.85,1.4)
            nm=R.choices(['arbol_b','arbol_a','coco_a','coco_b'],[55,20,13,12])[0]; pon(nm,x,y,-.05,R.uniform(0,6.28),e)
patios()
def traseras():
    m_=casas
    for x0,x1,y0,y1 in [(-IN+11,IN-11,F+29,150),(F+13,150,-IN+12,IN-12),(-150,-F-13,-IN+12,IN-12),(8,IN-11,-150,-F-16),(F+12,150,F+12,150),(-150,-F-12,F+12,150),(F+12,150,-150,-F-12),(-150,-F-12,-150,-F-12)]:
        for i in range(int((x1-x0)*(y1-y0)/330)):
            x,y=R.uniform(x0,x1),R.uniform(y0,y1); a,b,h=R.uniform(3,7),R.uniform(3,6),R.choice([3.6,4.2,4.6,6.8]); c=R.choice(PINT+['va_blanco','va_hueso','va_blanco']); m=m_(x,y)
            m.caja((x-a,y-b,0),(x+a,y+b,h),c,quita='-z+z'); suelo_q(m,x-a,y-b,x+a,y+b,h-.3,R.choice(['va_azotea','va_azotea','va_hueso','va_mugre']))
            for s in(-1,1): m.caja((x-a-.06,y+s*b-.08,h),(x+a+.06,y+s*b+.08,h+.14),'va_blanco',quita='-z')
            if R.random()<.5: torno(m,[(.5,0),(.55,.1),(.55,1.0),(.12,1.3),(0,1.32)],'goma' if R.random()<.6 else 'va_hueso',8,(x+R.uniform(-a+1,a-1),y,h-.3))
            for s in(-1,1):
                for u in(-a*.5,a*.5): suelo_=None; m.cara([(x+u-.5,y+s*(b+.01),1.0),(x+u+.5,y+s*(b+.01),1.0),(x+u+.5,y+s*(b+.01),2.3),(x+u-.5,y+s*(b+.01),2.3)][::(1 if s<0 else -1)],'vidrio_ventana')
traseras()
for s in(-1,1):
    for t in(-51.5,51.5):
        for k in range(3):
            pon(R.choice(['selva_a','selva_b']),t+(k-1)*11,s*(FIN+20),-.3,R.uniform(0,6),1.1); pon(R.choice(['selva_a','selva_b']),s*(FIN+20),t+(k-1)*11,-.3,R.uniform(0,6),1.1)
# ---------------------------------------------------------------- postes, cables y senales
def cables():
    def linea(P0_,P1_,z,caida,r=.011):
        a,b=V(*P0_,z),V(*P1_,z); m=calle((a.x+b.x)/2,(a.y+b.y)/2); n=6
        m.tubo([a.lerp(b,i/n)-V(0,0,caida*math.sin(PI*i/n)) for i in range(n+1)],r,'metal_negro',3,False)
    def poste(x,y,luz):
        m=calle(x,y); m.tubo([(x,y,0),(x,y,4),(x,y,7.6)],[.16,.13,.1],'va_mugre',8)
        m.caja((x-.55,y-.05,7.1),(x+.55,y+.05,7.2),'madera_oscura'); m.caja((x-.05,y-.55,6.7),(x+.05,y+.55,6.8),'madera_oscura')
        col.tubo([(x,y,0),(x,y,4)],.18,'blanco',6,False)
        if luz: torno(m,[(.2,0),(.34,-.02),(.14,.2),(0,.22)],'va_hierro',8,(x,y,5.6))
    for sx in(-1,1):
        for s in(-1,1):
            for eje in(0,1):
                pts=[]; t=F+2.0; i=0
                while t<FIN-3:
                    if eje==0: x,y=sx*(C1+.45),s*t
                    else: x,y=sx*t,s*(C1+.45)
                    luz=t<160; poste(x,y,False); pts.append((x,y))
                    if luz:
                        # farol de brazo sobre la calzada
                        dx,dy=(-sx*1.2,0) if eje==0 else (0,-s*1.2); m=calle(x,y)
                        m.tubo([(x,y,5.4),(x+dx*.5,y+dy*.5,5.9),(x+dx,y+dy,5.75)],.03,'va_hierro',5,False); torno(m,[(.05,.02),(.16,-.1),(.1,-.2),(0,-.21)],'va_farol',8,(x+dx,y+dy,5.75)); torno(m,[(.22,-.06),(.1,.09),(0,.1)],'va_hierro',8,(x+dx,y+dy,5.75))
                        LUCES.append([round(x+dx,2),round(y+dy,2),5.3,1,.68,.36,170,.2])
                    t+=29; i+=1
                for a,b in zip(pts,pts[1:]):
                    for z,c,o in((7.2,.45,-.45),(7.2,.55,.45),(6.75,.7,0),(5.2,.6,0)):
                        d=(o,0) if eje==0 else (0,o); linea((a[0]+d[0],a[1]+d[1]),(b[0]+d[0],b[1]+d[1]),z,c,.011 if z>6 else .02)
                for k,(x,y) in enumerate(pts[:4]):
                    tx,ty=(x+sx*2.55,y+R.uniform(-6,6)) if eje==0 else (x+R.uniform(-6,6),y+s*2.55); linea((x,y),(tx,ty),4.4,.2,.007)
    # postes y cables en los frentes de la plaza (sur no: despeja la iglesia)
    for p,dirx in((([(x,C1+.45) for x in(-44,-15,14,44)]),True),(([(-C1-.45,y) for y in(-44,-15,14,44)]),False)):
        for x,y in p: poste(x,y,False)
        for a,b in zip(p,p[1:]):
            for z,c,o in((7.2,.4,-.4),(7.2,.55,.4),(5.3,.6,0)):
                d=(0,o) if dirx else (o,0); linea((a[0]+d[0],a[1]+d[1]),(b[0]+d[0],b[1]+d[1]),z,c)
cables()
# letreros de calle
for x,y,g,s in((-58.4,60.2,0,'CALLE 39'),(46.6,-44.9,PI/2,'CALLE 40'),(-46.6,-58.4,0,'CALLE 41'),(58.4,46.8,-PI/2,'CALLE 42')):
    m=calle(x,y); M=MT(x,y,0,g); m.tubo([(x,y,0),(x,y,2.6)],.035,'va_hierro',6); cj(m,M,(-.45,-.02,2.6),(.45,.02,2.86),'va_anil'); texto(m,M,s,.15,'blanco',(0,-.025,2.73),.8); texto(m,M@MT(0,0,0,PI),s,.15,'blanco',(0,-.025,2.73),.8)

# ---------------------------------------------------------------- vehiculos, trafico, gente, sitios
def aparca(t,x,y,g): VEH.append([t,round(x,2),round(y,2),0,round(g,3)])
for x in(-34,-27.5,-9,11,31): aparca('coche',x,55.9,PI/2)
for x in(-36,9,17,34): aparca('coche',x,-55.9,-PI/2)
for y in(-30,-10,8,33): aparca('coche',-55.9,y,0)
for y in(-34,-24,12,31): aparca('coche',55.9,y,PI)
for x in(-22,4,26): aparca('coche',x,47.2,PI/2)
for y in(-28,22): aparca('coche',-47.2,y,0)
for x,y,g in((-51.5+4.4,86,0),(-51.5-4.4,112,PI),(51.5+4.4,94,0),(51.5-4.4,-90,PI),(96,51.5+4.4,PI/2),(-104,-51.5-4.4,-PI/2),(78,-51.5+4.4,-PI/2),(-80,51.5-4.4,PI/2),(-51.5+4.4,-150,0)): aparca('coche' if R.random()<.7 else 'furgoneta',x,y,g)
for x,y,g in((3.1,59.1,PI/2+.2),(19.4,59.0,PI/2),(-59,2,.1),(-44.6,-33,0),(40,58.9,PI/2),(-3,-59,-PI/2),(59,-30,.1),(20,44.6,PI/2)): VEH.append(['bici',x,y,.18 if max(abs(x),abs(y))>57 else (Z if max(abs(x),abs(y))<46 else 0),round(g,3)])
def vuelta(ini):
    r=52.6; c=5.0; P=[]
    esq=[((r,-r),-PI/2,0),((r,r),0,PI/2),((-r,r),PI/2,PI),((-r,-r),PI,1.5*PI)]
    for (x,y),a0,a1 in esq:
        cx,cy=x-math.copysign(c,x),y-math.copysign(c,y)
        for i in range(6): a=a0+(a1-a0)*i/5; P.append([round(cx+c*math.cos(a),2),round(cy+c*math.sin(a),2),0])
    # puntos intermedios
    Q=[]
    for i,a in enumerate(P):
        b=P[(i+1)%len(P)]; Q.append(a); d=math.dist(a,b)
        for k in range(1,int(d/12)): t=k/int(d/12); Q.append([round(a[0]+(b[0]-a[0])*t,2),round(a[1]+(b[1]-a[1])*t,2),0])
    n=int(len(Q)*ini); return Q[n:]+Q[:n]
TRAF=[dict(t='coche',ruta=vuelta(0)),dict(t='coche',ruta=vuelta(.33)),dict(t='coche',ruta=vuelta(.66))]
RUTAS=[[[x,y,Z] for x,y in [(43.6,43.6),(-43.6,43.6),(-43.6,-43.6),(43.6,-43.6)]],
       [[x,y,Z] for x,y in [(*pt(9.8,a),) for a in [k*PI/8 for k in range(16)]]],
       [[x,y,Z] for x,y in [(1,-44),(1,-14),(10,-10),(13,0),(44,1),(44,-44)]],
       [[x,y,Z] for x,y in [(-44,0),(-14,0),(0,13),(0,44),(-44,44)]],
       [[x,y,.18] for x,y in [(-42,58.6),(2,58.6),(20,58.6),(42,58.6),(20,58.6),(2,58.6)]],
       [[x,y,.18] for x,y in [(-58.6,-40),(-58.6,40),(-58.6,0)]],
       [[CX,-44,Z],[CX,-51,0],[CX,-59,.18],[CX,-66,.2],[CX,-82,.2],[CX,-66,.2],[CX,-59,.18],[CX,-51,0]],
       [[x,y,.18] for x,y in [(61.8,24),(61.8,-20),(61.8,4)]]]
# gente sentada y de pie
for i in (1,6,12,19,26,33):
    if i<len(ASI): PUESTOS.append([ASI[i][0],ASI[i][1],ASI[i][2],ASI[i][3],'sentado'])
for x,y,z in((KX0+6.0,61.9,KZ),(KX0+11.4,73.4,KZ),(CX+3.0,-100.9,ZI)):
    c=min((a for a in ASI),key=lambda a:(a[0]-x)**2+(a[1]-y)**2); PUESTOS.append([c[0],c[1],c[2],c[3],'sentado'])
PUESTOS+=[[KX0+10.6,66.5,KZ,.6,'quieto'],[10.5,-3.5,Z,-1.9,'quieto'],[11.2,-4.6,Z,1.2,'saludar'],[CX+1.6,-80,.2,.5,'quieto']]
SITIOS=[[0,0,Z,'Plaza principal',24],[CX,-78,.2,'Iglesia',14],[CX,-105,ZI,'Nave de la iglesia',8],[11.2,62,KZ,'Café La Ceiba',6],[11.2,74,KZ,'Patio del café',5],[63,2,.18,'Los portales',16],[0,7,Z,'La fuente',9]]

# ---------------------------------------------------------------- salida
obs=casas.objetos()+suelo.objetos()+calle.objetos()+[igl.objeto(),caf.objeto(),FUENTE.objeto()]+PIEZAS
os.makedirs(RAIZ+'/web/glb',exist_ok=True)
exporta(obs,RAIZ+'/web/glb/valladolid.glb'); exporta([col.objeto()],RAIZ+'/web/glb/valladolid_col.glb',export_normals=False,export_texcoords=False,export_materials='NONE')
r3=lambda L:[[round(v,3) if isinstance(v,float) else v for v in a] for a in L]
D=dict(nombre='Valladolid',inicio=[-9.5,-39.3,Z+.02,2.75],
  amb=dict(hora=16.2,norte=0,bosque=dict(poli=[[-232,-232],[232,-232],[232,232],[-232,232]],z=-.25,n=1500,esc=1.2,m='jardin'),
    luz=dict(caja=[-150,-175,.4,150,150,16],paso=[3,3,2.25]),sol=[23,246]),
  inst=I,agua=AGUA,
  interiores=[dict(n='iglesia',caja=[CX-NW+.05,YB+.05,ZI+.05,CX+NW-.05,YF-GR-.05,13.6],paso=.85),dict(n='cafe',caja=[KX0+.4,KY+.4,KZ+.05,KX1-.4,KPAT-.05,4.6],paso=.65)],
  luces=r3(LUCES),puertas=PUERTAS_D,asientos=r3(ASI),gente=dict(puestos=r3(PUESTOS),rutas=RUTAS),veh=VEH,trafico=TRAF,sitios=SITIOS,
  mapa=dict(caja=[-130,-145,130,120]))
json.dump(D,open(RAIZ+'/web/datos/valladolid.json','w',encoding='utf8'),ensure_ascii=False,separators=(',',':'))
tri={o.name:sum(len(p.vertices)-2 for p in o.data.polygons) for o in obs}
print('fijos',sum(tri[o.name] for o in obs if o not in PIEZAS),'mallas',sum(len(o.data.materials) for o in obs if o not in PIEZAS))
print('inst',{k:(len(v),tri.get(k,'-')) for k,v in I.items()}); print('luces',len(LUCES),'asientos',len(ASI))
