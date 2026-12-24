"""Zona joya: teatro circular en la selva, de noche. Glorieta, paseo de madera sobre laguna, vestibulo curvo y sala en redondo.
blender -b --factory-startup -P blender\\joya.py  ->  web/glb/joya(.glb|_col.glb) y web/datos/joya.json
Centro de la sala en (0,0); x este, y norte; la llegada esta al sur."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from comun import *
from mathutils.geometry import tessellate_polygon
PI=math.pi; TAU=2*PI; R=random.Random(23)

# ---------------------------------------------------------------- materiales propios
def _m(c,r=.9,t='',m=1,n=.6,**k):
    d=dict(t=t,c=c,r=r)
    if t: d.update(m=m,n=n,w=1)
    d.update(k); return d
NUEVOS={
 'jy_memb_a':_m([.84,.79,.68],.75,'rough_linen',1.2,.3,e=[.006,.0036,.0016]),
 'jy_memb_b':_m([.84,.79,.69],.75,'rough_linen',1.2,.3,e=[.003,.002,.0012]),
 'jy_memb_c':_m([.82,.79,.72],.75,'rough_linen',1.2,.3,e=[.002,.002,.003]),
 'jy_costilla':_m([.52,.36,.22],.6,'old_wood_floor',1.5),
 'jy_deck':_m([.56,.43,.30],.8,'weathered_planks',2.2,1),
 'jy_suelo':_m([.50,.33,.21],.45,'wood_floor',2,.4,k=.7),
 'jy_pared':_m([.25,.17,.14],.7,'old_wood_floor',2,.7),
 'jy_piedra':_m([.52,.46,.38],.95,'rustic_stone_wall_02',2.6,1),
 'jy_yeso':_m([.80,.70,.56],.95,'painted_plaster_wall',3,.4),
 'jy_negro':_m([.07,.062,.06],.9),
 'jy_hierro':_m([.11,.10,.095],.45,me=.6),
 'jy_moqueta':_m([.24,.07,.06],1,'rough_linen',.5,.8),
 'jy_terciopelo':_m([.36,.06,.09],.95,'rough_linen',.4,.6),
 'jy_mantel':_m([.16,.09,.12],.9,'rough_linen',.4,.5),
 'jy_fondo_agua':_m([.07,.10,.11],.6,'sandy_gravel',3,.3),
 'jy_roca':_m([.46,.42,.35],1,'plaster_stone_wall_02',3,1.4),
 'jy_farol':_m([.95,.78,.45],.5,e=[.22,.12,.04]),
 'jy_vela':_m([1,.82,.55],.5,e=[.30,.16,.05]),
 'jy_medusa':_m([.90,.62,.40],.6,e=[.070,.030,.012]),
 'jy_medusa_az':_m([.45,.62,.90],.6,e=[.012,.035,.090]),
 'jy_luz_azul':_m([.30,.50,.95],.5,e=[.03,.10,.32]),
 'jy_luz_ambar':_m([1,.65,.28],.5,e=[.26,.12,.03]),
 'jy_letra':_m([.95,.78,.45],.35,e=[.16,.09,.03],me=.5),
 'jy_cascada':_m([.75,.86,.90],.08,op=.34,e=[.008,.014,.020]),
 'jy_lib_rojo':_m([.30,.09,.08],.55,'brown_leather',.6,.6),
 'jy_lib_azul':_m([.08,.13,.23],.55,'brown_leather',.6,.6),
 'jy_lib_verde':_m([.10,.19,.14],.55,'brown_leather',.6,.6),
 'jy_lib_ocre':_m([.40,.27,.12],.55,'brown_leather',.6,.6),
 'jy_papel':_m([.86,.79,.62],.9),
 'jy_luna':_m([.55,.68,.95],.8,e=[.020,.040,.095]),
 'jy_luna_b':_m([.45,.55,.90],.8,e=[.008,.016,.050]),
 'jy_tronco':_m([.36,.27,.19],1,'palm_bark',1.6,1.4),
}
def pon_materiales():
    ruta=os.path.join(RAIZ,'web','datos','mats.json'); txt=open(ruta,encoding='utf8').read(); ya=json.loads(txt)
    L=txt.split('\n'); cambia=False
    for i,l in enumerate(L):
        k=l.strip().split('"')[1] if l.strip().startswith('"jy_') else None
        if k in NUEVOS and ya[k]!=NUEVOS[k]: L[i]='"%s":%s'%(k,json.dumps(NUEVOS[k],separators=(',',':')))+(',' if l.rstrip().endswith(',') else ''); cambia=True
    if cambia: txt='\n'.join(L); ya=json.loads(txt)
    falta=['"%s":%s'%(k,json.dumps(v,separators=(',',':'))) for k,v in NUEVOS.items() if k not in ya]
    if falta: i=txt.rstrip().rfind('}'); txt=txt[:i].rstrip()+',\n'+',\n'.join(falta)+'\n}\n'
    if cambia or falta: json.loads(txt); open(ruta,'w',encoding='utf8',newline='').write(txt)
    MATS.clear(); MATS.update(json.loads(txt))
limpia(); pon_materiales()

# ---------------------------------------------------------------- utiles
I={}; LUCES=[]; ASI=[]; PUESTOS=[]; PUERTAS=[]; SITIOS=[]; VEH=[]
def pon(n,x,y,z=0,g=0,e=1.0): I.setdefault(n,[]).append([round(x,3),round(y,3),round(z,3),round(g,4),round(e,3)])
AMBAR=(1,.62,.28); CALIDA=(1,.76,.50); AZUL=(.30,.48,1); AGUAL=(.25,.72,.85)
def luz(x,y,z,w,c=CALIDA,r=.1): LUCES.append([round(x,2),round(y,2),round(z,2),*c,w,r])
def pol(r,a,z=0): return Vector((r*math.cos(a),r*math.sin(a),z))
rad=math.radians
col=Malla('col')
def arco(m,r0,r1,a0,a1,z0,z1,mt,mi=None,me=None,paso=1.1,tapas=True,abajo=False,choca=False,plano=False):
    """Sector de corona: cara superior mt, cara interior mi (radio r0), exterior me."""
    n=max(1,int(math.ceil(abs(a1-a0)*r1/paso)))
    for i in range(n):
        a,b=a0+(a1-a0)*i/n,a0+(a1-a0)*(i+1)/n
        m.cara([pol(r0,a,z1),pol(r1,a,z1),pol(r1,b,z1),pol(r0,b,z1)],mt)
        if mi: m.cara([pol(r0,a,z0),pol(r0,a,z1),pol(r0,b,z1),pol(r0,b,z0)],mi,[(a*r0,z0),(a*r0,z1),(b*r0,z1),(b*r0,z0)])
        if me: m.cara([pol(r1,a,z0),pol(r1,b,z0),pol(r1,b,z1),pol(r1,a,z1)],me,[(a*r1,z0),(b*r1,z0),(b*r1,z1),(a*r1,z1)])
        if abajo: m.cara([pol(r0,a,z0),pol(r0,b,z0),pol(r1,b,z0),pol(r1,a,z0)],abajo)
        if choca:
            col.cara([pol(r0,a,z1),pol(r1,a,z1),pol(r1,b,z1),pol(r0,b,z1)],'blanco')
            col.cara([pol(r0,a,z0),pol(r0,a,z1),pol(r0,b,z1),pol(r0,b,z0)],'blanco'); col.cara([pol(r1,a,z0),pol(r1,b,z0),pol(r1,b,z1),pol(r1,a,z1)],'blanco')
    if tapas and (mi or me):
        mm=mi or me
        m.cara([pol(r0,a0,z0),pol(r1,a0,z0),pol(r1,a0,z1),pol(r0,a0,z1)],mm); m.cara([pol(r0,a1,z0),pol(r0,a1,z1),pol(r1,a1,z1),pol(r1,a1,z0)],mm)
        if choca: col.cara([pol(r0,a0,z0),pol(r1,a0,z0),pol(r1,a0,z1),pol(r0,a0,z1)],'blanco'); col.cara([pol(r0,a1,z0),pol(r0,a1,z1),pol(r1,a1,z1),pol(r1,a1,z0)],'blanco')
def muro_col(pts,z0,z1,g=.12):
    for a,b in zip(pts,pts[1:]):
        d=Vector((b[0]-a[0],b[1]-a[1],0)); L=d.length
        if L<.01: continue
        M=Matrix.Translation((a[0],a[1],0))@Matrix.Rotation(math.atan2(d.y,d.x),4,'Z'); col.caja((-.02,-g/2,z0),(L+.02,g/2,z1),'blanco',M)
def poli_cara(m,loops,z,mt,choca=False):
    """Poligono con huecos, mirando hacia arriba."""
    V=[Vector((x,y,z)) for l in loops for x,y in l]
    for t in tessellate_polygon([[Vector((x,y,0)) for x,y in l] for l in loops]):
        p=[V[i] for i in t]
        if (p[1]-p[0]).cross(p[2]-p[0]).z<0: p=p[::-1]
        m.cara(p,mt)
        if choca: col.cara(p,'blanco')
def texto(m,txt,alto,M,mt,fondo=.015):
    """Rotulo en volumen: se lee mirando hacia +y local (frente hacia -y)."""
    c=bpy.data.curves.new('t','FONT'); c.body=txt; c.size=alto; c.align_x='CENTER'; c.extrude=fondo; c.resolution_u=3; c.space_character=1.08
    o=bpy.data.objects.new('t',c); bpy.context.scene.collection.objects.link(o); dg=bpy.context.evaluated_depsgraph_get(); me=bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    Q=M@Matrix.Rotation(PI/2,4,'X')
    for p in me.polygons:
        pts=[Q@me.vertices[i].co for i in p.vertices]; m.cara(pts,mt)
    bpy.data.objects.remove(o)
def hojas(m,c,rx,ry,rz,n,l,tono=(.035,.095,.022),claro=(.10,.21,.05),caida=0):
    """Nube de hojas anchas con color por vertice."""
    c=Vector(c)
    for i in range(n):
        while True:
            q=Vector((R.uniform(-1,1),R.uniform(-1,1),R.uniform(-1,1)))
            if .2<q.length<=1: break
        p=c+Vector((q.x*rx,q.y*ry,q.z*rz)); d=Vector((R.gauss(0,1),R.gauss(0,1),R.gauss(-caida,.45))).normalized(); s=d.cross(Vector((0,0,1)))
        s=(s if s.length>.1 else Vector((1,0,0))).normalized()*l*.27; L=l*R.uniform(.7,1.25); t=R.random()**1.5
        v=tuple((tono[k]+(claro[k]-tono[k])*t)*R.uniform(.8,1.2) for k in range(3))
        m.cara([p,p+d*L*.45+s,p+d*L,p+d*L*.45-s],'hoja',col=[tuple(x*.7 for x in v),v,tuple(x*1.2 for x in v),v])
def hoja_grande(m,o,d,L,ancho,tono=(.030,.085,.028)):
    """Una hoja decorativa grande, nervada y curvada."""
    o=Vector(o); d=Vector(d).normalized(); s=d.cross(Vector((0,0,1))); s=(s if s.length>.1 else Vector((1,0,0))).normalized(); u=s.cross(d).normalized(); P=[]
    for i in range(7):
        t=i/6; w=ancho*math.sin(PI*min(.98,t*.9+.06))**.8*(1-t*.35); p=o+d*L*t+u*(L*.16*math.sin(PI*t*.8))-Vector((0,0,L*.28*t*t))
        P.append((p-s*w/2+u*w*.14,p,p+s*w/2+u*w*.14))
    v=tuple(x*R.uniform(.75,1.3) for x in tono); v2=tuple(x*1.7 for x in v)
    for i in range(6):
        for k in(0,1): m.cara([P[i][k],P[i][k+1],P[i+1][k+1],P[i+1][k]],'hoja',suave=True,col=[v2 if k else v,v if k else v2,v if k else v2,v2 if k else v])
def anillos(m,c,perf,mt,n=12,a0=0,a1=TAU,M=None,sx=1,sy=1,suave=True,dos=False):
    """Revoluciona un perfil [(r,z)] alrededor de c."""
    V=[];F=[];U=[]; c=Vector(c); k=len(perf); L=0
    for j,(r,z) in enumerate(perf):
        if j: L+=math.dist(perf[j-1],perf[j])
        for i in range(n+1):
            a=a0+(a1-a0)*i/n; p=c+Vector((r*math.cos(a)*sx,r*math.sin(a)*sy,z)); V.append(M@p if M else p); U.append((a*max(.05,perf[0][0]),L))
    for j in range(k-1):
        for i in range(n): q=(j*(n+1)+i,j*(n+1)+i+1,(j+1)*(n+1)+i+1,(j+1)*(n+1)+i); F.append(q)
    m.malla(V,F,mt,U,suave)
    if dos: m.malla(V,[f[::-1] for f in F],mt,U,suave)
def roca(m,c,sx,sy,sz,mt='jy_roca',sub=2,sem=0):
    bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=sub,radius=1); rr=random.Random(sem or int(abs(c[0]*71+c[1]*13+c[2]*5)*10)); a=rr.uniform(0,6)
    for v in bm.verts:
        k=1+rr.uniform(-.28,.24); v.co=Vector((v.co.x*sx*k,v.co.y*sy*k,v.co.z*sz*k))
    M=Matrix.Translation(c)@Matrix.Rotation(a,4,'Z'); bm.verts.index_update(); m.malla([v.co[:] for v in bm.verts],[[v.index for v in f.verts] for f in bm.faces],mt,suave=False,M=M); bm.free()

# ---------------------------------------------------------------- piezas propias (copias)
PIEZAS=[]
def pieza(n,f):
    m=Malla(n); f(m); o=m.objeto(); PIEZAS.append(o); return o
def p_silla(m,l1=False):
    """Silla de sala: asiento a 0,47 m, frente hacia -y."""
    b=0 if l1 else .018
    m.caja((-.23,-.22,.40),(.23,.22,.47),'jy_terciopelo',bisel=b)
    n=2 if l1 else 6; V=[];F=[]
    for i in range(n+1):
        a=rad(30+120*i/n); x=.27*math.cos(a); y=.03+.22*math.sin(a)
        V+=[(x,y,.55),(x*1.04,y+.03,.90),(x*1.04,y+.065,.90),(x,y+.035,.55)]
    for i in range(n):
        for k in range(4): F.append((i*4+k,(i+1)*4+k,(i+1)*4+(k+1)%4,i*4+(k+1)%4))
    F+=[(0,1,2,3),(n*4+3,n*4+2,n*4+1,n*4)]
    m.malla(V,[f[::-1] for f in F],'jy_terciopelo',suave=False)
    for x in(-.2,.17):
        for y,h in((-.19,.40),(.16,.62)): m.caja((x,y,0),(x+.03,y+.03,h),'jy_hierro',quita='-z+z' if l1 else '-z')
pieza('jy_silla',p_silla)
def p_mesa(m):
    anillos(m,(0,0,0),[(.20,0),(.21,.02),(.05,.05),(.045,.55),(.30,.56),(.39,.70)],'jy_mantel',14,suave=False)
    anillos(m,(0,0,0),[(.39,.70),(.40,.74),(.39,.75),(.001,.752)],'jy_mantel',14)
    anillos(m,(0,0,.75),[(.05,0),(.045,.012),(.012,.03),(.01,.10)],'laton',8)
    anillos(m,(0,0,.75),[(.035,.10),(.055,.11),(.05,.17),(.02,.185),(.001,.19)],'jy_vela',8)
    for a in(.3,2.0,3.9,5.3):
        c=(.24*math.cos(a),.24*math.sin(a),.752); anillos(m,c,[(.03,0),(.004,.006),(.004,.08),(.028,.11),(.033,.16)],'vidrio',6,dos=False); anillos(m,(.27*math.cos(a+.5),.27*math.sin(a+.5),.752),[(.07,.004),(.001,.008)],'ceramica',8)
pieza('jy_mesa',p_mesa)
def p_medusa(m,mt='jy_medusa'):
    """Lampara colgante tipo medusa: z=0 en el borde de la campana."""
    anillos(m,(0,0,0),[(.55,0),(.52,.14),(.42,.30),(.24,.41),(.001,.45)],mt,14,dos=True)
    anillos(m,(0,0,-.03),[(.61,-.03),(.55,.03)],mt,14,dos=True)
    for i in range(10):
        a=i*TAU/10; r=.40+.08*(i%2); L=.7+.5*((i*7)%5)/4
        m.tubo([(r*math.cos(a)*(1-.25*k/4)+.06*math.sin(k*1.9+i),r*math.sin(a)*(1-.25*k/4)+.06*math.cos(k*1.7+i),.03-L*k/4) for k in range(5)],.006,mt,3,False)
    for i in range(8):
        a=i*TAU/8; m.tubo([(rr*math.cos(a),rr*math.sin(a),zz+.004) for rr,zz in((.555,0),(.525,.14),(.424,.30),(.243,.41),(.01,.455))],.008,'laton',3,False)
    anillos(m,(0,0,.02),[(.001,-.12),(.10,-.06),(.12,.02),(.001,.10)],'jy_luz_ambar' if mt=='jy_medusa' else 'jy_luz_azul',8)
    m.tubo([(0,0,.45),(0,0,1.5)],.008,'jy_hierro',3,False)
pieza('jy_medusa',p_medusa); pieza('jy_medusa_az',lambda m:p_medusa(m,'jy_medusa_az'))
def p_foco(m):
    m.tubo([(0,0,0),(0,0,-.14)],.012,'jy_hierro',5,False); m.tubo([(0,.06,-.12),(0,-.13,-.30)],[.085,.12],'jy_hierro',9,False)
    anillos(m,(0,0,0),[(.001,-.30),(.10,-.30)],'foco',9,M=Matrix.Translation((0,-.135,-.305))@Matrix.Rotation(rad(-48),4,'X')@Matrix.Translation((0,0,.30)))
pieza('jy_foco',p_foco)
def p_farol(m):
    """Farol de suelo de 0,75 m."""
    m.caja((-.11,-.11,0),(.11,.11,.05),'jy_hierro')
    for x in(-.095,.075):
        for y in(-.095,.075): m.caja((x,y,.05),(x+.02,y+.02,.62),'jy_hierro',quita='-z+z')
    anillos(m,(0,0,.08),[(.06,0),(.085,.12),(.085,.38),(.06,.50)],'jy_farol',8)
    anillos(m,(0,0,.62),[(.155,0),(.10,.06),(.001,.13)],'jy_hierro',4,a0=PI/4,a1=TAU+PI/4,suave=False); m.caja((-.11,-.11,.60),(.11,.11,.625),'jy_hierro')
pieza('jy_farol_suelo',p_farol)
def p_fruto(m):
    anillos(m,(0,0,0),[(.001,-.13),(.10,-.07),(.12,.02),(.07,.11),(.001,.14)],'jy_luz_ambar',8); m.tubo([(0,0,.13),(0,0,1.0)],.006,'jy_hierro',3,False)
pieza('jy_fruto',p_fruto)

# ---------------------------------------------------------------- piezas de espectaculo (objetos aparte, no se dibujan solos)
def s_aro(m):     # origen = centro del aro (1 m de diametro, en el plano xz); cinta de 2 m hacia arriba
    m.tubo([(.5*math.cos(i*TAU/36),0,.5*math.sin(i*TAU/36)) for i in range(37)],.019,'laton',8,False)
    m.tubo([(0,0,.5),(0,0,.66)],.03,'jy_terciopelo',8); m.tubo([(0,0,.66),(0,0,2.5)],.012,'jy_hierro',5)
def s_tela(m):    # origen = enganche; cuelga 9 m
    for lado,des in((-1,0),(1,1.7)):
        V=[];F=[]; n=40; k=6
        for j in range(n+1):
            t=j/n; z=-9*t; w=.07+.38*min(1,t*2.2)+.05*math.sin(t*11+des)
            for i in range(k+1):
                u=i/k-.5; V.append((lado*(.04+.16*t+.05*math.sin(t*7+des))+u*w,.05*math.sin(u*14+t*5+des)*min(1,t*3),z))
        for j in range(n):
            for i in range(k): a=j*(k+1)+i; F.append((a,a+1,a+k+2,a+k+1))
        U=[(v[0],v[2]) for v in V]; m.malla(V,F,'jy_terciopelo',U,True); m.malla(V,[f[::-1] for f in F],'jy_terciopelo',U,True)
    anillos(m,(0,0,0),[(.001,-.05),(.09,-.02),(.07,.08),(.001,.1)],'laton',10)
def s_columpio(m):  # origen = enganche; asiento a -3 m
    for s in(-.34,.34):
        m.tubo([(s*.25,0,0),(s,0,-3.0)],.016,'cuerda',6)
        for k in range(9): t=.15+k*.09; hojas(m,(s*(.25+.75*t),0,-3*t),.10,.10,.14,9,.11)
    m.caja((-.45,-.13,-3.06),(.45,.13,-3.0),'jy_costilla',bisel=.02)
def s_mesa(m):      # plataforma que sube: origen = centro de la base, tablero a 0,5 m
    anillos(m,(0,0,0),[(1.15,0),(1.2,.08),(1.05,.14),(1.0,.40),(1.3,.46),(1.3,.50),(.001,.50)],'jy_costilla',28,suave=False)
    anillos(m,(0,0,0),[(1.31,.455),(1.31,.485)],'jy_luz_ambar',28); anillos(m,(0,0,0),[(1.06,.50),(.001,.506)],'jy_terciopelo',28)
def petalo(m,M,L,W,c1=(.55,.06,.10),c2=(.95,.55,.45)):
    n=10; k=6; P=[]
    for j in range(n+1):
        t=j/n; w=W*math.sin(PI*(t*.86+.07))**.75*(1-.2*t)
        P.append([(M@Vector(((i/k-.5)*w,-L*t,.20*L*math.sin(PI*t*.75)+.22*w*((i/k-.5)*2)**2))) for i in range(k+1)])
    for j in range(n):
        for i in range(k):
            f=[P[j][i],P[j+1][i],P[j+1][i+1],P[j][i+1]]; cc=[tuple(c1[q]+(c2[q]-c1[q])*t for q in range(3)) for t in(j/n,(j+1)/n,(j+1)/n,j/n)]
            m.cara(f,'color_mate',suave=True,col=cc); m.cara(f[::-1],'color_mate',suave=True,col=cc[::-1])
def s_petalo(m): petalo(m,Matrix(),1.5,.95)          # base en el origen; crece hacia -y
def s_flor(m):      # origen = centro de la base; flor abierta de 3 m de diametro
    anillos(m,(0,0,0),[(.55,0),(.40,.10),(.18,.22),(.28,.34)],'color_mate',14) if False else None
    anillos(m,(0,0,0),[(.55,0),(.40,.10),(.18,.22),(.30,.36),(.001,.40)],'jy_costilla',14)
    for i in range(9): petalo(m,Matrix.Translation((0,0,.28))@Matrix.Rotation(i*TAU/9,4,'Z')@Matrix.Translation((0,-.2,0))@Matrix.Rotation(rad(-8),4,'X'),1.32,.85)
    for i in range(6): petalo(m,Matrix.Translation((0,0,.34))@Matrix.Rotation(i*TAU/6+.3,4,'Z')@Matrix.Translation((0,-.12,0))@Matrix.Rotation(rad(-34),4,'X'),.85,.55,(.85,.30,.12),(1,.80,.40))
    for i in range(14):
        a=i*TAU/14; m.tubo([(0,0,.36),(.14*math.cos(a),.14*math.sin(a),.62),(.24*math.cos(a),.24*math.sin(a),.78)],.008,'laton',4,False); anillos(m,(.24*math.cos(a),.24*math.sin(a),.78),[(.001,-.025),(.028,0),(.001,.03)],'jy_luz_ambar',6)
def s_ala(m):       # origen = raiz del ala; se abre hacia +x, 2 m
    def borde(cont,c1,c2):
        C=Vector((.55,0,0)) if cont[0][1]>=0 else Vector((.45,0,-.2))
        for i in range(len(cont)-1):
            a=Vector((cont[i][0],0,cont[i][1])); b=Vector((cont[i+1][0],0,cont[i+1][1]))
            for y,inv in((0,False),(.004,True)):
                f=[C+Vector((0,y,0)),a+Vector((0,y,0)),b+Vector((0,y,0))]
                m.cara(f[::-1] if inv else f,'color_mate',col=[c2,c1,c1] if not inv else [c1,c1,c2])
            m.tubo([a,b],.014,'jy_hierro',4,False)
        for i in range(1,len(cont)-1,2): m.tubo([Vector((0,0,0)),C,Vector((cont[i][0],0,cont[i][1]))],.007,'jy_hierro',3,False)
    borde([(0,.02),(.35,.55),(.9,.98),(1.5,1.18),(1.95,1.05),(2.0,.72),(1.72,.42),(1.45,.22),(1.0,.05),(.3,0),(0,.02)],(.04,.20,.75),(.20,.70,.90))
    borde([(0,-.02),(.45,-.06),(1.05,-.18),(1.35,-.48),(1.25,-.82),(.92,-1.0),(.55,-.86),(.25,-.50),(0,-.02)],(.35,.08,.60),(.90,.35,.60))
for n,f in(('show_aro',s_aro),('show_tela',s_tela),('show_columpio',s_columpio),('show_mesa',s_mesa),('show_flor',s_flor),('show_petalo',s_petalo),('show_mariposa_ala',s_ala)): pieza(n,f)

# ================================================================ SALA
ZV=1.2                       # suelo del vestibulo y de la ultima grada
HA=-.25                      # nivel del agua (laguna y foso del escenario, el mismo reflejo)
m=Malla('sala_gradas'); muros=Malla('sala_muros'); deco=Malla('sala_deco'); esc_=Malla('sala_escenario')
RE,RF=5.4,7.0                # escenario y foso
# escenario central
arco(esc_,.001,RE-.25,0,TAU,-.6,.50,'jy_suelo',paso=.8,tapas=False,choca=True)
arco(esc_,RE-.25,RE,0,TAU,-.6,.50,'jy_costilla',me='jy_piedra',paso=.8,tapas=False,choca=True)
arco(esc_,RE-.02,RE+.03,0,TAU,.38,.45,'jy_luz_ambar',me='jy_luz_ambar',paso=.8,tapas=False)
for r in(1.6,3.4,4.6): arco(esc_,r,r+.05,0,TAU,.5,.505,'laton',paso=.6,tapas=False)
# foso
arco(esc_,RE,RF,0,TAU,-.62,-.56,'jy_fondo_agua',paso=.8,tapas=False,choca=True)
arco(esc_,RF,RF+.22,0,TAU,-.6,.18,'losa_oscura',mi='jy_piedra',me='jy_piedra',paso=.8,tapas=False)
for i in range(96): col.caja((-.03,-.25,-.6),(.03,.25,.75),'blanco',Matrix.Translation(pol(RF+.05,i*TAU/96))@Matrix.Rotation(i*TAU/96,4,'Z'))
for i in range(16):
    a=i*TAU/16+.1; p=pol(RE+.12,a); anillos(esc_,(p.x,p.y,-.33),[(.08,0),(.07,.05),(.001,.06)],'jy_luz_azul',8)
    if i%2==0: luz(*pol(RE+.55,a,-.40),10,AGUAL,.08)
    if i%2==1: luz(*pol(RE+.15,a,.62),5,AMBAR,.05)
# nenufares y velas flotantes
for i in range(46):
    a=R.uniform(0,TAU); r=R.uniform(RE+.35,RF-.3); p=pol(r,a,HA+.008); s=R.uniform(.12,.24)
    esc_.cara([p+pol(s,a+k*TAU/9) for k in range(8)],'hoja',col=[(.03,.10,.03)]*8)
    if i%5==0: anillos(esc_,(p.x,p.y,HA+.02),[(.05,0),(.05,.05),(.02,.06),(.001,.11)],'jy_vela',6)
# gradas
ESC0,ESC1=rad(118),rad(422)          # publico; al norte queda el arbol
ANG_P=[rad(a) for a in(180,225,270,315,360)]; ANCHO={rad(270):2.3}
GRADAS=[(RF+.22,9.9,0.0),(9.9,12.8,.40),(12.8,15.7,.80),(15.7,19.0,ZV)]
def semi(a,r): return ANCHO.get(a,1.5)/2/r
def tramos(r,a0,a1):
    """Trozos de arco entre pasillos a radio r."""
    L=[];x=a0
    for a in ANG_P: L.append((x,a-semi(a,r))); x=a+semi(a,r)
    L.append((x,a1)); return [(p,q) for p,q in L if q-p>.02]
for k,(r0,r1,z) in enumerate(GRADAS):
    if k==0:
        arco(m,r0,r1,0,TAU,-.6,0,'jy_suelo',mi='jy_piedra',paso=.9,tapas=False,choca=True)
    else:
        arco(m,r0,r1,ESC0,ESC1,-.6,z,'jy_moqueta' if k%2 else 'jy_suelo',mi='jy_pared',paso=.9,choca=True)
        for p,q in tramos(r0,ESC0,ESC1):
            arco(m,r0-.012,r0+.03,p,q,z-.06,z+.012,'laton',mi='laton',paso=.9,tapas=False)
            arco(m,r0-.022,r0,p,q,z-.13,z-.09,'jy_luz_azul' if k==2 else 'jy_luz_ambar',mi='jy_luz_azul' if k==2 else 'jy_luz_ambar',paso=.9,tapas=False)
# escalones de los pasillos (dos peldanos por grada) y barandillas
for a in ANG_P:
    w=ANCHO.get(a,1.5); M=Matrix.Rotation(a,4,'Z')
    for k in(1,2,3):
        r0,z=GRADAS[k][0],GRADAS[k][2]; zb=GRADAS[k-1][2]; med=(z+zb)/2
        m.caja((r0-.42,-w/2,zb),(r0+.01,w/2,med),'jy_suelo',M,.012)
        col.cara([M@Vector((r0-.95,-w/2,zb)),M@Vector((r0+.02,-w/2,z+.005)),M@Vector((r0+.02,w/2,z+.005)),M@Vector((r0-.95,w/2,zb))][::-1],'blanco')
        m.caja((r0-.43,-w/2,med-.035),(r0-.40,w/2,med+.004),'laton',M); m.caja((r0-.405,-w/2+.1,med-.09),(r0-.40,w/2-.1,med-.06),'jy_luz_ambar',M)
    for p in(-1,1):
        for r in(7.5,10.2,13.1,16.0,18.7):
            z=next(g[2] for g in GRADAS if g[0]-.01<=r<g[1]); q=M@Vector((r,p*(w/2+.02),z)); m.tubo([q,(q.x,q.y,z+.16)],.02,'jy_hierro',5); anillos(m,(q.x,q.y,z+.16),[(.035,0),(.03,.03),(.001,.045)],'jy_luz_ambar',6)
for k in(1,2,3):
    r0,z=GRADAS[k][0],GRADAS[k][2]; rr=r0+.12
    for p,q in tramos(rr,ESC0,ESC1):
        n=max(2,int((q-p)*rr/1.3)+1); A=[p+(q-p)*i/(n-1) for i in range(n)]
        for a in A: m.tubo([pol(rr,a,z),pol(rr,a,z+.78)],.022,'jy_hierro',6,False)
        for h,g in((.80,.032),(.42,.012)): m.tubo([pol(rr,p+(q-p)*i/(n*3),z+h) for i in range(n*3+1)],g,'laton',6)
        muro_col([pol(rr,p+(q-p)*i/n) for i in range(n+1)],z,z+.8,.06)
# mesas y sillas
FILAS=[(8.25,0,1.95,3),(11.15,.40,1.95,4),(14.05,.80,1.9,4),(17.0,ZV,1.9,4)]
SILLAS=[]; mesas=0
for fi,(r,z,sep,ns) in enumerate(FILAS):
    for p,q in tramos(r,ESC0,ESC1):
        if fi==0: pass
        L=(q-p)*r; n=int((L+.25)/sep)
        for i in range(n):
            a=p+(q-p)*(i+.5)/n; c=pol(r,a,z); pon('jy_mesa',c.x,c.y,z,R.uniform(0,6)); mesas+=1
            for t in([-55,0,55] if ns==3 else [-72,-24,24,72]):
                b=a+rad(t)+R.uniform(-.06,.06); s=c+pol(.66+R.uniform(-.02,.05),b); v=-s
                g=math.atan2(v.x,-v.y)*1.0; g=g*.6+math.atan2((c-s).x,-(c-s).y)*.4 if abs(g-math.atan2((c-s).x,-(c-s).y))<PI else math.atan2((c-s).x,-(c-s).y)
                pon('jy_silla',s.x,s.y,z,g+R.uniform(-.08,.08)); SILLAS.append([round(s.x,2),round(s.y,2),z,round(g,3),fi])
            col.tubo([(c.x,c.y,z),(c.x,c.y,z+.76)],.38,'blanco',8)
# banqueta corrida al fondo
for p,q in tramos(18.6,rad(150),rad(390)):
    if abs((p+q)/2-rad(270))<.02: continue
    arco(m,18.45,19.0,p,q,ZV,ZV+.45,'jy_terciopelo',mi='jy_pared',paso=.8,choca=True); arco(m,18.82,19.0,p,q,ZV+.45,ZV+1.05,'jy_terciopelo',mi='jy_terciopelo',paso=.8)
    for i in range(int((q-p)*18.7/.75)):
        a=p+(i+.5)*.75/18.7; s=pol(18.62,a); SILLAS.append([round(s.x,2),round(s.y,2),ZV,round(math.atan2(-s.x,s.y),3),4])
print('mesas',mesas,'butacas',len(SILLAS))

# muro circular de la sala
def pared_curva(m,r,g,a0,a1,z0,z1,fuera,dentro,huecos=(),paso=1.0,choca=True):
    cortes=sorted({a0,a1,*[h[0] for h in huecos],*[h[1] for h in huecos]})
    for p,q in zip(cortes,cortes[1:]):
        n=max(1,int(math.ceil((q-p)*r/paso))); hs=sorted([(h[2],h[3]) for h in huecos if h[0]<=p+1e-6 and h[1]>=q-1e-6])
        tr=[];z=z0
        for za,zb in hs:
            if za>z: tr.append((z,za))
            z=max(z,zb)
        if z<z1: tr.append((z,z1))
        for i in range(n):
            a,b=p+(q-p)*i/n,p+(q-p)*(i+1)/n
            for za,zb in tr:
                if dentro: m.cara([pol(r,a,za),pol(r,a,zb),pol(r,b,zb),pol(r,b,za)],dentro,[(a*r,za),(a*r,zb),(b*r,zb),(b*r,za)])
                if fuera: m.cara([pol(r+g,a,za),pol(r+g,b,za),pol(r+g,b,zb),pol(r+g,a,zb)],fuera,[(a*r,za),(b*r,za),(b*r,zb),(a*r,zb)])
                if choca: muro_col([pol(r+g/2,a),pol(r+g/2,b)],za,zb,g)
        for za,zb in hs:
            for i in range(n):
                a,b=p+(q-p)*i/n,p+(q-p)*(i+1)/n
                m.cara([pol(r,a,zb),pol(r+g,a,zb),pol(r+g,b,zb),pol(r,b,zb)][::-1],'jy_costilla')
    for h in huecos:
        for a in(h[0],h[1]):
            f=[pol(r,a,h[2]),pol(r+g,a,h[2]),pol(r+g,a,h[3]),pol(r,a,h[3])]; m.cara(f,'jy_costilla'); m.cara(f[::-1],'jy_costilla')
RS,GS=19.0,.45; ZT=10.4
PTAS=[(rad(270),2.4),(rad(225),1.5),(rad(315),1.5)]
HUE=[(a-w/2/RS,a+w/2/RS,ZV,ZV+2.6) for a,w in PTAS]
pared_curva(muros,RS,GS,0,TAU,-.7,ZT,None,'jy_pared',HUE)
pared_curva(muros,RS,GS,rad(-10),rad(190),-.7,ZT,'jy_piedra',None,(),choca=False)
pared_curva(muros,RS,GS,rad(190),rad(350),5.7,ZT,'jy_yeso',None,(),choca=False)
pared_curva(muros,RS,GS,rad(190),rad(350),-.7,5.7,None,None,HUE,choca=False)
for a,w in PTAS:
    for s in(-1,1):
        t=a+s*(w/2+.07)/RS
        M=Matrix.Translation(pol(RS-.06,t))@Matrix.Rotation(t,4,'Z'); muros.caja((-.04,-.07,ZV),(GS+.10,.07,ZV+2.68),'jy_costilla',M,.012)
    arco(muros,RS-.08,RS+GS+.05,a-(w/2+.12)/RS,a+(w/2+.12)/RS,ZV+2.6,ZV+2.74,'jy_costilla',mi='jy_costilla',me='jy_costilla',abajo='jy_costilla')
    p=pol(RS+GS/2,a,ZV); PUERTAS.append(dict(p=[round(p.x,2),round(p.y,2),ZV],g=round(a+PI/2,4),w=w,h=2.55,m='madera_oscura'))
    M=Matrix.Translation(pol(RS-.03,a,ZV+2.9))@Matrix.Rotation(a-PI/2,4,'Z'); muros.caja((-.45,-.02,-.02),(.45,.01,.24),'jy_negro',M); texto(muros,'SALA',.19,M@Matrix.Translation((0,-.035,.04)),'jy_letra')
# listones, nervios y apliques de la pared interior
def hueco_en(a,m_=.25): return any(abs((a-t+PI)%TAU-PI)<(w/2+m_)/RS for t,w in PTAS)
for i in range(260):
    a=i*TAU/260; h=ZT-.1 if i%5 else ZT-.02
    if hueco_en(a,.15) or rad(62)<a<rad(118): continue
    M=Matrix.Translation(pol(RS-.04,a))@Matrix.Rotation(a,4,'Z'); muros.caja((-.03,-.045,ZV+1.15+.5*(i%3==0)),(.04,.045,h-R.uniform(0,1.6)),'jy_costilla',M,quita='+x')
for i in range(20):
    a=rad(118)+i*rad(304)/19
    if hueco_en(a,.5): continue
    M=Matrix.Translation(pol(RS-.10,a))@Matrix.Rotation(a,4,'Z')
    muros.caja((-.03,-.09,ZV+1.55),(.10,.09,ZV+2.35),'jy_luz_ambar',M,.03); muros.caja((-.05,-.12,ZV+2.35),(.11,.12,ZV+2.42),'laton',M); muros.caja((-.05,-.12,ZV+1.48),(.11,.12,ZV+1.55),'laton',M)
    q=pol(RS-.55,a); luz(q.x,q.y,ZV+1.95,14,AMBAR,.15)
    if i%2==0: q=pol(RS-.6,a+.08); luz(q.x,q.y,8.6,85,AZUL,.3)
# grandes hojas y ramas en la pared
for k,a0 in enumerate((138,168,202,248,292,338,372,402)):
    a=rad(a0); base=pol(RS-.15,a,ZV+1.2); ram=[base,pol(RS-.35,a+.03,ZV+3.4),pol(RS-.55,a-.01,ZV+5.6),pol(RS-1.5,a+.02,ZV+7.0),pol(RS-2.8,a,ZV+7.4)]
    deco.tubo(ram,[.16,.13,.10,.06,.03],'jy_tronco',7,False)
    for i in range(20):
        t=R.uniform(.25,1)*3.999; j=int(t); p=ram[j].lerp(ram[j+1],t-j); hoja_grande(deco,p,(-math.cos(a)*R.uniform(.1,.8)+R.uniform(-.8,.8),-math.sin(a)*R.uniform(.1,.8)+R.uniform(-.8,.8),R.uniform(-.2,.9)),R.uniform(.6,1.25),R.uniform(.28,.5))

# ---------------- el gran arbol y la biblioteca gigante (al norte)
arb=Malla('sala_arbol')
T0=Vector((0,14.6,0))
tronco=[(0,14.8,-.3),(0,14.6,.8),(.25,14.4,2.4),(-.15,14.5,4.2),(.1,14.3,5.8),(0,14.0,7.2)]
arb.tubo(tronco,[2.1,1.45,1.15,1.0,.92,.8],'jy_tronco',18,False)
for i in range(9):
    a=i*TAU/9+.2; pts=[Vector((.9*math.cos(a),.9*math.sin(a),2.6)),Vector((1.35*math.cos(a+.2),1.35*math.sin(a+.2),.9)),Vector((2.4*math.cos(a+.25),2.4*math.sin(a+.25),.18)),Vector((3.6*math.cos(a+.1),3.6*math.sin(a+.1),-.05))]
    arb.tubo([T0+p for p in pts],[.38,.34,.22,.06],'jy_tronco',7,False)
for i in range(5): arb.tubo([(Vector(p)+Vector((1.0*math.cos(i*1.26+j*.5),1.0*math.sin(i*1.26+j*.5),0))*(1-.1*j)) for j,p in enumerate(tronco[1:])],.13,'jy_tronco',6,False)
RAMAS=[[(0,14.3,5.6),(-2.6,13.6,7.4),(-5.4,12.2,8.3),(-7.8,10.0,8.6)],[(.1,14.3,5.4),(2.8,13.4,7.0),(5.6,12.0,8.4),(8.2,9.6,8.4)],
 [(0,14.2,6.6),(-1.6,11.8,8.4),(-3.2,9.0,9.0),(-4.6,6.4,8.8)],[(0,14.2,6.8),(1.4,11.4,8.6),(2.8,8.6,9.2),(3.6,5.8,8.9)],[(0,14.0,7.0),(.2,12.0,8.9),(-.3,9.4,9.9),(.2,7.0,10.0)],
 [(0,14.4,4.2),(-3.2,15.2,5.2),(-6.4,14.8,6.0),(-8.6,13.4,6.8)],[(0,14.4,4.0),(3.4,15.0,5.0),(6.6,14.6,6.2),(9.0,13.0,6.6)],[(0,14.3,7.0),(-1.0,15.0,8.8),(-2.4,15.6,9.6),(-4.0,15.0,10.0)],[(0,14.3,7.0),(1.4,15.0,8.8),(3.0,15.2,9.6),(4.6,14.6,9.9)]]
for k,ra in enumerate(RAMAS):
    arb.tubo(ra,[.55,.34,.20,.07],'jy_tronco',8,False)
    for i in range(1,4):
        p=Vector(ra[i]); hojas(arb,p+Vector((0,0,.15)),1.55,1.55,.75,300,.36,(.02,.075,.035),(.09,.22,.07))
        for j in range(3):
            q=p+Vector((R.uniform(-1.2,1.2),R.uniform(-1.2,1.2),R.uniform(-1.9,-.5))); arb.tubo([p,(q.x,q.y,(p.z+q.z)/2),q],[.035,.02,.008],'jy_tronco',4,False); hojas(arb,q,.45,.45,.35,45,.24,(.03,.10,.04),(.12,.28,.08),.6)
        for j in range(2): pon('jy_fruto',p.x+R.uniform(-1.3,1.3),p.y+R.uniform(-1.3,1.3),p.z-R.uniform(1.1,2.3),0,R.uniform(.8,1.3))
    luz(ra[3][0],ra[3][1],ra[3][2]-1.6,30,AMBAR if k%2 else (.35,.85,.75),.3)
for x,y,z,w,c in((-4,9.5,.6,120,AZUL),(4,9.5,.6,120,AZUL),(0,10.8,.5,90,AMBAR),(-7,15.5,.8,80,(.45,.35,1)),(7,15.5,.8,80,(.45,.35,1)),(0,17.6,7,150,AZUL),(-9,14,6,90,AZUL),(9,14,6,90,AZUL)): luz(x,y,z,w,c,.35)
for x,y,c in((-4,9.5,'jy_luz_azul'),(4,9.5,'jy_luz_azul'),(0,10.6,'jy_luz_ambar'),(-7,15.5,'jy_luz_azul'),(7,15.5,'jy_luz_azul')): anillos(arb,(x,y,0),[(.22,0),(.18,.14),(.001,.14)],'jy_hierro',10); anillos(arb,(x,y,.141),[(.15,0),(.001,.01)],c,10)
# libros enormes
LIB=['jy_lib_rojo','jy_lib_azul','jy_lib_verde','jy_lib_ocre']
def libro(M,a,b,h,mt):
    """Libro tumbado o en pie: a ancho (x), b fondo (y), h alto. Lomo hacia -y."""
    arb.caja((-a/2,-b/2,0),(a/2,b/2,h*.14),mt,M,.02); arb.caja((-a/2,-b/2,h*.86),(a/2,b/2,h),mt,M,.02); arb.caja((-a/2,-b/2,h*.14),(a/2,-b/2+b*.1,h*.86),mt,M,.02)
    arb.caja((-a/2+.04,-b/2+b*.1,h*.14),(a/2-.05,b/2-.05,h*.86),'jy_papel',M,quita='-z+z')
    for x in(-a*.36,-a*.28,a*.28,a*.36): arb.caja((x-.018,-b/2-.012,h*.05),(x+.018,-b/2+.01,h*.95),'laton',M)
def pila(x,y,n,a,g,z=0):
    for i in range(n):
        h=R.uniform(.34,.6); aa=a*R.uniform(.82,1.12); libro(Matrix.Translation((x+R.uniform(-.12,.12),y+R.uniform(-.1,.1),z))@Matrix.Rotation(g+R.uniform(-.22,.22),4,'Z'),aa,aa*.68,h,LIB[(i+int(abs(x)*3))%4]); z+=h
    col.caja((-a/2,-a*.36,0),(a/2,a*.36,z),'blanco',Matrix.Translation((x,y,0))@Matrix.Rotation(g,4,'Z'))
def a_centro(x,y): return math.atan2(-x,y)
for x,y,n,a in((-3.6,13.2,5,2.3),(3.7,13.0,4,2.5),(-6.2,11.6,3,2.0),(6.4,11.4,6,1.9),(-2.2,10.6,2,1.4),(2.6,10.2,1,1.6),(-7.4,14.4,7,2.2),(7.6,14.0,5,2.4)): pila(x,y,n,a,a_centro(x,y))
for s in(-1,1):   # lomos de pie, altos, al fondo
    a=rad(90)+s*rad(9)
    while abs(a-rad(90))<rad(30):
        an=R.uniform(.55,1.1); al=R.uniform(3.6,6.8); c=pol(17.9,a); lean=R.uniform(-.05,.05) if R.random()<.8 else s*.16
        libro_M=Matrix.Translation((c.x,c.y,0))@Matrix.Rotation(a_centro(c.x,c.y),4,'Z')@Matrix.Rotation(lean,4,'Y')
        arb.caja((-an/2,-.45,0),(an/2,.45,al),LIB[R.randrange(4)],libro_M,.05)
        for z in(.5,.72,al-.75,al-.5): arb.caja((-an/2-.01,-.47,z),(an/2+.01,-.43,z+.07),'laton',libro_M)
        arb.caja((-an*.34,-.465,al*.56),(an*.34,-.45,al*.70),'jy_negro',libro_M); arb.caja((-an*.24,-.475,al*.615),(an*.24,-.465,al*.645),'laton',libro_M)
        for z in(al*.14,al*.24,al*.34,al*.44): arb.caja((-an/2+.02,-.48,z),(an/2-.02,-.45,z+.06),'jy_costilla',libro_M,.02)
        muro_col([pol(17.5,a-.04),pol(17.5,a+.04)],0,3,.2); a+=s*(an+.07)/17.9
# rocas y helechos al pie del arbol
for i in range(34):
    a=R.uniform(rad(62),rad(118)); r=R.uniform(8.0,17.5); p=pol(r,a)
    if (p-T0).length<2.4: continue
    if i%2: roca(arb,(p.x,p.y,.05),R.uniform(.2,.6),R.uniform(.2,.55),R.uniform(.15,.42),sem=100+i)
    else: pon(R.choice(['verde_a','lirio','graminea','lirio']),p.x,p.y,0,R.uniform(0,6),R.uniform(.6,1.0))
muro_col([pol(7.3,rad(118)),pol(9.9,rad(118)),pol(19,rad(118))],-.1,1.6); muro_col([pol(7.3,rad(62)),pol(9.9,rad(62)),pol(19,rad(62))],-.1,1.6)
for a in(rad(118),rad(62)):   # seto de rocas entre publico y escenografia
    for i in range(14):
        p=pol(7.7+i*.8,a); roca(arb,(p.x,p.y,[0,0,0,.2,.3,.3,.4,.5,.6,.7,.8,.9,1.0,1.0][i]),.5,.42,.45,sem=300+i+int(a*10))
        if i%2: hojas(arb,(p.x,p.y,[.5,.5,.5,.7,.8,.8,.9,1,1.1,1.2,1.3,1.4,1.5,1.5][i]),.55,.55,.35,110,.28)

def disco_pared(r0,r1,z0,mt,rr,n=48):
    a0=rad(90)
    for i in range(n):
        t,u=i*TAU/n,(i+1)*TAU/n
        def q(ro,t_): a=a0+ro*math.cos(t_)/rr; return pol(rr,a,z0+ro*math.sin(t_))
        arb.cara(([q(r0,t),q(r1,t),q(r1,u),q(r0,u)] if r0>0 else [q(0,t),q(r1,t),q(r1,u)])[::-1],mt)
disco_pared(0,3.4,6.6,'jy_luna',18.86); disco_pared(3.4,4.5,6.6,'jy_luna_b',18.88); disco_pared(4.5,4.62,6.6,'laton',18.84)
for x,z,w in((-3,9,70),(3,9,70),(0,3.5,60),(-4,5,50),(4,5,50)): luz(x,17.2,z,w,AZUL,.4)
for i in range(12):
    a=i*TAU/12; esc_.cara([pol(1.55,a-.16,.502),pol(4.55,a,.502),pol(1.55,a+.16,.502)],'jy_costilla')
    esc_.cara([pol(1.55,a+TAU/24-.05,.502),pol(3.35,a+TAU/24,.502),pol(1.55,a+TAU/24+.05,.502)],'laton')
arco(esc_,.001,.75,0,TAU,.5,.503,'laton',paso=.3,tapas=False)

# ---------------- techo, cerchas, pasarelas y focos
tec=Malla('sala_techo')
# cielo raso oscuro, conico
PERF=[(RS+.02,ZT),(13,11.0),(7,11.5),(2.4,11.7)]
for (ra,za),(rb,zb) in zip(PERF,PERF[1:]):
    for i in range(64):
        a,b=i*TAU/64,(i+1)*TAU/64; tec.cara([pol(ra,a,za),pol(rb,a,zb),pol(rb,b,zb),pol(ra,b,za)],'jy_negro')
tec.cara([pol(2.4,i*TAU/32,11.7) for i in range(32)][::-1],'jy_negro')
anillos(tec,(0,0,0),[(2.4,11.68),(2.2,11.55),(2.0,11.68)],'jy_luz_ambar',32)
for i in range(16):
    a=i*TAU/16; A=[pol(18.9,a,9.55),pol(13,a,9.95),pol(9,a,10.25),pol(2.4,a,10.9)]; B=[pol(18.9,a,10.35),pol(13,a,10.95),pol(9,a,11.3),pol(2.4,a,11.65)]
    tec.tubo(A,.07,'jy_hierro',6,False); tec.tubo(B,.07,'jy_hierro',6,False)
    for j in range(3):
        for k in range(3):
            t0,t1=k/3,(k+1)/3; tec.tubo([A[j].lerp(A[j+1],t0),B[j].lerp(B[j+1],(t0+t1)/2),A[j].lerp(A[j+1],t1)],.028,'jy_hierro',4,False)
for r,z in((13,9.95),(5.5,10.55)): tec.tubo([pol(r,i*TAU/64,z) for i in range(65)],.06,'jy_hierro',6,False)
# pasarela circular
ZP=9.3; FOCOS=[]
arco(tec,8.6,9.6,0,TAU,ZP-.06,ZP,'jy_hierro',mi='jy_hierro',me='jy_hierro',abajo='jy_hierro',tapas=False)
for r in(8.6,9.6):
    for h in(.55,1.05): tec.tubo([pol(r,i*TAU/72,ZP+h) for i in range(73)],.022,'jy_hierro',5,False)
    for i in range(48): tec.tubo([pol(r,i*TAU/48,ZP),pol(r,i*TAU/48,ZP+1.05)],.018,'jy_hierro',4,False)
for i in range(16): a=i*TAU/16; tec.tubo([pol(9.1,a,ZP),pol(9.0,a,10.25)],.03,'jy_hierro',5,False)
for i in range(32):
    a=(i+.5)*TAU/32; p=pol(8.62,a,ZP-.06); pon('jy_foco',p.x,p.y,p.z,a_centro(p.x,p.y))
    q=pol(8.3,a,ZP-.45); FOCOS.append([round(q.x,2),round(q.y,2),round(q.z,2)])
    if i%4==0: luz(*pol(7.2,a,8.2),45,(1,.80,.56),.3)
    elif i%4==2: luz(*pol(7.6,a,8.0),85,AZUL,.3)
for i in range(24):
    a=(i+.5)*TAU/24; p=pol(16.4,a,9.5); pon('jy_foco',p.x,p.y,p.z,a_centro(p.x,p.y))
    if i%2==0: luz(*pol(15.2,a,8.4),50,AZUL,.3)
# luz principal sobre el escenario
for a in range(5): p=pol(2.6,a*TAU/5,6.8); luz(p.x,p.y,p.z,70,(1,.82,.60),.25)
luz(0,0,9.0,120,(1,.84,.64),.4)
# medusas sobre el publico
for i,(r,a,z) in enumerate(((12.0,135,7.0),(15.0,160,6.3),(11.6,196,7.4),(15.4,214,6.4),(12.4,248,6.9),(15.2,268,7.3),(11.4,292,7.2),(15.0,322,6.3),(12.2,345,7.0),(15.4,20,6.4),(12.0,45,7.3),(5.2,215,8.0),(5.4,325,7.6))):
    p=pol(r,rad(a),z); e=1.25 if i%3==0 else .9; az=i%3==1; pon('jy_medusa_az' if az else 'jy_medusa',p.x,p.y,p.z,i*.7,e); tec.tubo([(p.x,p.y,p.z+1.5*e),(p.x,p.y,10.4)],.006,'jy_hierro',3,False); luz(p.x,p.y,p.z-.5,28,AZUL if az else AMBAR,.3)
# luz de mesa (una de cada tres)
for i,(x,y,z,g,e) in enumerate(I['jy_mesa']):
    if i%3==0: luz(x,y,z+1.15,4,AMBAR,.05)

# ================================================================ VESTIBULO (corona al sur)
v=Malla('vest_suelo'); vm=Malla('vest_muros'); vd=Malla('vest_deco'); vb=Malla('vest_muebles')
R0,R1=RS+GS,28.0; A0,A1=rad(190),rad(350); HV=4.5; ZC=ZV+HV
arco(v,R0,R1,A0,A1,-.6,ZV,'jy_suelo',paso=.9,tapas=False,choca=True)
for r in(20.6,23.8,26.9): arco(v,r,r+.07,A0,A1,ZV,ZV+.004,'laton',paso=.9,tapas=False)
# entre la sala y el vestibulo, umbrales
for a,w in PTAS: arco(v,RS-.05,R0+.05,a-w/2/RS,a+w/2/RS,ZV-.1,ZV+.002,'jy_costilla',paso=.5,tapas=False,choca=True)
# techo: tablero y lamas radiales
arco(v,R0,R1+.5,A0,A1,ZC,ZC+.3,'jy_pared',me='jy_costilla',abajo='jy_pared',paso=1.0)
for i in range(150):
    a=A0+(i+.5)*(A1-A0)/150; M=Matrix.Rotation(a,4,'Z'); v.caja((R0+.05,-.035,ZC-.14),(R1-.1,.035,ZC),'jy_costilla',M,quita='+z')
# muro exterior curvo: cristaleras entre costillas de madera
ENT=(rad(270)-2.2/R1,rad(270)+2.2/R1)
HUE_V=[(ENT[0],ENT[1],ZV,ZV+3.0)]
n=26
for i in range(n):
    a,b=A0+i*(A1-A0)/n,A0+(i+1)*(A1-A0)/n; p,q=a+.35/R1,b-.35/R1
    if q<ENT[0] or p>ENT[1]: HUE_V.append((p,q,ZV+.35,ZV+3.7))
    elif p<ENT[0]<q and ENT[0]-p>.6/R1: HUE_V.append((p,ENT[0]-.25/R1,ZV+.35,ZV+3.7))
    elif p<ENT[1]<q and q-ENT[1]>.6/R1: HUE_V.append((ENT[1]+.25/R1,q,ZV+.35,ZV+3.7))
pared_curva(vm,R1,.35,A0,A1,-.7,ZC,'jy_yeso','jy_yeso',HUE_V,choca=False)
pared_curva(col,R1,.35,A0,A1,-.7,ZC,'blanco',None,[(ENT[0],ENT[1],ZV,ZV+3.0)],choca=True) if False else None
muro_col([pol(R1+.18,A0+(ENT[0]-A0)*i/40) for i in range(41)],-.6,ZC,.35); muro_col([pol(R1+.18,ENT[1]+(A1-ENT[1])*i/40) for i in range(41)],-.6,ZC,.35)
for p,q,za,zb in HUE_V[1:]:
    k=max(1,int((q-p)*R1/.8))
    for i in range(k):
        a,b=p+(q-p)*i/k,p+(q-p)*(i+1)/k; vm.cara([pol(R1+.18,a,za),pol(R1+.18,b,za),pol(R1+.18,b,zb),pol(R1+.18,a,zb)],'vidrio')
        M=Matrix.Translation(pol(R1+.18,a))@Matrix.Rotation(a,4,'Z'); vm.caja((-.05,-.025,za),(.05,.025,zb),'jy_hierro',M)
    arco(vm,R1+.14,R1+.22,p,q,ZV+2.6,ZV+2.66,'jy_hierro',mi='jy_hierro',me='jy_hierro',paso=.8,tapas=False)
for i in range(n+1):
    a=A0+i*(A1-A0)/n
    if ENT[0]-.3/R1<a<ENT[1]+.3/R1: continue
    for r,l in((R1-.22,.22),(R1+.45,.3)):
        M=Matrix.Translation(pol(r,a))@Matrix.Rotation(a,4,'Z'); vm.caja((-l/2,-.11,ZV if r<R1 else -.3),(l/2,.11,ZC),'jy_costilla',M,.03)
for a in ENT:
    M=Matrix.Translation(pol(R1+.18,a))@Matrix.Rotation(a,4,'Z'); vm.caja((-.3,-.14,ZV),(.3,.14,ZV+3.15),'jy_costilla',M,.03)
arco(vm,R1-.05,R1+.5,ENT[0]-.2/R1,ENT[1]+.2/R1,ZV+3.0,ZV+3.2,'jy_costilla',mi='jy_costilla',me='jy_costilla',abajo='jy_costilla',paso=.6)
for s in(-1,1):
    a=rad(270)+s*1.1/R1; p=pol(R1+.18,a,ZV); PUERTAS.append(dict(p=[round(p.x,2),round(p.y,2),ZV],g=round(a+PI/2,4),w=2.15,h=2.9,m='madera_oscura'))
# testeros del vestibulo
for a,s in((A0,-1),(A1,1)):
    M=Matrix.Rotation(a,4,'Z'); y0,y1=(-.35,0) if s<0 else (0,.35)
    vm.caja((R0-.05,y0,-.7),(R1+.35,y1,ZC+.3),'jy_yeso',M); col.caja((R0-.05,y0,-.6),(R1+.35,y1,ZC),'blanco',M)
for a,s in((A0,1),(A1,-1)):     # gran abanico de hojas y aro de laton en cada testero
    u=Vector((math.cos(a),math.sin(a),0)); n_=Vector((-math.sin(a),math.cos(a),0))*s; c=u*24.0+n_*.06+Vector((0,0,ZV+2.3))
    vm.tubo([c+u*1.55*math.cos(i*TAU/40)+Vector((0,0,1.55*math.sin(i*TAU/40))) for i in range(41)],.045,'laton',6,False)
    for i in range(34):
        t=R.uniform(0,TAU); d=u*math.cos(t)+Vector((0,0,math.sin(t))); hoja_grande(vd,c+d*R.uniform(0,.5)+n_*R.uniform(.02,.25),d+n_*R.uniform(0,.25),R.uniform(.7,1.25),R.uniform(.25,.42))
    anillos(vd,(0,0,0),[(.34,0),(.28,.07),(.001,.12)],'jy_luz_ambar',16,M=Matrix.Translation(c+n_*.3)@n_.to_track_quat('Z','Y').to_matrix().to_4x4())
    q=c+n_*1.0; luz(q.x,q.y,q.z,20,AMBAR,.2)
# pared de la sala vista desde el vestibulo: piedra y madera
pared_curva(vm,R0+.01,0,A0,A1,ZV,ZC,'jy_piedra',None,HUE,choca=False)
for i in range(120):
    a=A0+(i+.5)*(A1-A0)/120
    if hueco_en(a,.45): continue
    if int(i/6)%2==0: M=Matrix.Translation(pol(R0+.04,a))@Matrix.Rotation(a,4,'Z'); vm.caja((-.02,-.05,ZV+.05),(.06,.05,ZC-.15),'jy_costilla',M,quita='-x')
    if i%12==9: p=pol(R0+.5,a); luz(p.x,p.y,ZV+.35,8,AMBAR,.06); M=Matrix.Translation(pol(R0+.09,a))@Matrix.Rotation(a,4,'Z'); vm.caja((-.04,-.09,ZV+.12),(.05,.09,ZV+.2),'jy_luz_ambar',M)
# ramas y hojas: columnas-arbol
def columna_arbol(r,a,abre=1.0):
    c=pol(r,a,ZV); tr=[c,c+Vector((.06,.04,1.5)),c+Vector((-.05,-.02,3.0)),c+Vector((0,0,4.5))]
    vd.tubo(tr,[.34,.22,.20,.26],'jy_tronco',12,False); col.tubo([c,c+Vector((0,0,3))],.3,'blanco',8)
    for i in range(5):
        b=i*TAU/5+a; d=Vector((math.cos(b),math.sin(b),0)); ra=[c+Vector((0,0,2.9)),c+d*.8*abre+Vector((0,0,3.8)),c+d*1.9*abre+Vector((0,0,4.2))]
        vd.tubo(ra,[.12,.07,.025],'jy_tronco',6,False)
        for j in range(11):
            p=ra[1].lerp(ra[2],R.uniform(0,1)); e=d+Vector((R.uniform(-.9,.9),R.uniform(-.9,.9),R.uniform(-.6,.2))); hoja_grande(vd,p,e,R.uniform(.45,.8),R.uniform(.2,.34))
    for i in range(3): vd.tubo([c+Vector((.3*math.cos(i*2.1+k*.9),.3*math.sin(i*2.1+k*.9),k*.75)) for k in range(6)],.025,'jy_tronco',4,False)
    anillos(vd,(c.x,c.y,ZV),[(.55,0),(.52,.08),(.36,.12)],'jy_piedra',14); p=c+Vector((0,0,.5)); luz(*(pol(r-.7,a,ZV+.25)),9,AMBAR,.1)
for a in(212,236,258,282,304,328): columna_arbol(23.9 if a not in(258,282) else 25.2,rad(a))
def Mv(r,a,z=ZV): p=pol(r,a,z); return Matrix.Translation(p)@Matrix.Rotation(a-PI/2,4,'Z')   # local -y mira al centro
def en(M,x,y,z=0): return M@Vector((x,y,z))
# bar (lado oeste): barra curva
BA0,BA1=rad(197),rad(225)
arco(vb,25.2,25.85,BA0,BA1,ZV,ZV+1.05,'jy_costilla',mi='jy_pared',me='jy_pared',paso=.6,choca=True)
arco(vb,25.05,25.95,BA0-.004,BA1+.004,ZV+1.05,ZV+1.11,'marmol_negro',mi='marmol_negro',me='marmol_negro',abajo='marmol_negro',paso=.6)
arco(vb,25.16,25.2,BA0,BA1,ZV+.92,ZV+.97,'jy_luz_ambar',mi='jy_luz_ambar',paso=.6,tapas=False)
arco(vb,25.14,25.2,BA0,BA1,ZV+.18,ZV+.21,'laton',mi='laton',paso=.6,tapas=False)
for i in range(10):
    a=BA0+(i+.5)*(BA1-BA0)/10; p=pol(24.6,a); g=a_centro(p.x,p.y)+PI; pon('taburete_bar',p.x,p.y,ZV,g+R.uniform(-.3,.3))
    if i%3==1: ASI.append([round(p.x,2),round(p.y,2),ZV+.25,round(g,3),'sentado'])
for i in range(6):
    a=BA0+(i+.5)*(BA1-BA0)/6; p=pol(27.62,a); pon('barra_bar_botellas',p.x,p.y,ZV,a_centro(p.x,p.y)); q=pol(25.5,a); pon('lampara_campana',q.x,q.y,ZV+2.35,0); luz(q.x,q.y,ZV+2.2,28,CALIDA)
    q=pol(27.1,a); luz(q.x,q.y,ZV+2.6,12,AMBAR)
for a in(203,212,220): p=pol(26.6,rad(a)); PUESTOS.append([round(p.x,2),round(p.y,2),ZV,round(a_centro(p.x,p.y),3),'quieto'])
def rotulo(txt,r,a,z,alto,ancho):
    """Cartel colgado, legible desde el lado del centro."""
    M=Mv(r,a,z); vb.caja((-ancho/2,.0,-.08),(ancho/2,.06,alto*1.25),'jy_negro',M,.02); texto(vb,txt,alto,M@Matrix.Translation((0,-.02,.04)),'jy_letra'); texto(vb,txt,alto,M@Matrix.Translation((0,.08,.04))@Matrix.Rotation(PI,4,'Z'),'jy_letra')
    for x in(-ancho/2+.15,ancho/2-.15): vb.tubo([en(M,x,.03,alto*1.25),en(M,x,.03,ZC-z)],.006,'jy_hierro',3,False)
rotulo('BAR LA LIANA',24.9,rad(211),ZV+3.0,.34,2.9)
# tienda (lado este)
TA0,TA1=rad(318),rad(343)
for i in range(5):
    a=TA0+(i+.5)*(TA1-TA0)/5; M=Mv(27.55,a)
    vb.caja((-1.0,.1,0),(1.0,.16,2.6),'jy_pared',M)
    for x in(-1.0,.96): vb.caja((x,-.3,0),(x+.04,.12,2.6),'jy_costilla',M)
    for z in(.45,1.0,1.55,2.1,2.6): vb.caja((-1.0,-.3,z-.035),(1.0,.12,z),'jy_costilla',M); vb.caja((-.96,-.28,z-.05),(.96,-.24,z-.035),'jy_luz_ambar',M)
    for z in(.45,1.0,1.55,2.1):
        x=-.8
        while x<.8:
            t=R.randrange(3); col_=[(.75,.2,.1),(.1,.45,.5),(.85,.6,.15),(.3,.12,.45),(.85,.8,.7)][R.randrange(5)]; p=en(M,x,-.08,z)
            if t==0: anillos(vb,p,[(.05,0),(.09,.06),(.08,.16),(.03,.22),(.045,.27)],'color_brillo',8); vb.col[-8:]=[[col_]*len(f) for f in vb.f[-8:]]; vb.col[-32:]=[[col_]*4 for _ in range(32)]; vb.usa_col=True
            elif t==1:   # mascara
                anillos(vb,(0,0,0),[(.001,-.03),(.07,-.02),(.10,0)],'color_mate',10,M=Matrix.Translation(p+Vector((0,0,.17)))@Matrix.Rotation(a-PI/2,4,'Z')@Matrix.Rotation(PI/2,4,'X'),sy=1.4); vb.col[-20:]=[[col_]*4 for _ in range(20)]; vb.usa_col=True
            else:
                for k in range(3): vb.cara([en(M,x-.09+k*.004,-.2,z+k*.035+.03),en(M,x+.09,-.2,z+k*.035+.03),en(M,x+.09,.0,z+k*.035+.03),en(M,x-.09,.0,z+k*.035+.03)],'color_mate',col=[col_]*4); vb.cara([en(M,x-.09,-.2,z),en(M,x+.09,-.2,z),en(M,x+.09,-.2,z+.1),en(M,x-.09,-.2,z+.1)],'color_mate',col=[col_]*4)
            x+=R.uniform(.26,.36)
    col.caja((-1.0,-.3,0),(1.0,.2,2.6),'blanco',M); p=en(M,0,-1.0,2.9); luz(p.x,p.y,p.z,24,CALIDA)
M=Mv(25.4,rad(331)); vb.caja((-1.2,-.3,0),(1.2,.3,1.0),'jy_pared',M,.02); vb.caja((-1.28,-.36,1.0),(1.28,.36,1.06),'marmol_claro',M,.012); vb.caja((-1.2,-.32,.9),(1.2,-.305,.95),'jy_luz_ambar',M); col.caja((-1.25,-.34,0),(1.25,.34,1.06),'blanco',M)
p=en(M,0,.75); PUESTOS.append([round(p.x,2),round(p.y,2),ZV,round(a_centro(p.x,p.y),3),'quieto'])
rotulo('TIENDA',24.9,rad(331),ZV+3.0,.34,2.0)
# estares
def estar(r,a):
    M=Mv(r,a)
    arco(v,r-1.6,r+1.6,a-2.1/r,a+2.1/r,ZV,ZV+.015,'jy_moqueta',paso=.6,tapas=False)
    g=a-PI/2
    def p_(n,x,y,gi,asi=False):
        q=en(M,x,y); pon(n,q.x,q.y,ZV,g+gi)
        col.caja((-.36,-.36,0),(.36,.36,.75),'blanco',Matrix.Translation(q)) if n!='sofa_curvo' and n!='mesa_centro' else None
    p_('sofa_curvo',0,1.0,0); col.caja((-1.5,.6,0),(1.5,1.45,.8),'blanco',M); p_('butaca_azul',-1.35,-.85,PI*.78); p_('sillon_coral',1.35,-.85,-PI*.78); p_('mesa_centro',0,-.1,0); col.caja((-.55,-.46,0),(.55,.26,.42),'blanco',M)
    for x in(-.8,0,.8): q=en(M,x,.92); ASI.append([round(q.x,2),round(q.y,2),ZV,round(g,3),'sentado'])
    for x in(-.8,.8): q=en(M,x,.92); PUESTOS.append([round(q.x,2),round(q.y,2),ZV,round(g,3),'sentado'])
    q=en(M,0,-.1,2.7); pon('jy_medusa',q.x,q.y,q.z,a,.8); vb.tubo([q+Vector((0,0,1.2)),(q.x,q.y,ZC)],.006,'jy_hierro',3,False); luz(q.x,q.y,q.z-.4,32,AMBAR,.3)
for r,a in((25.6,237),(25.6,304),(21.8,197),(21.8,343)): estar(r,rad(a))
for i,a in enumerate((196,208,220,231,243,256,270,284,297,309,320,332,344)):
    p=pol(22.0 if i%2 else 26.4,rad(a)); luz(p.x,p.y,ZC-.55,30,CALIDA,.12); anillos(vb,(p.x,p.y,ZC-.16),[(.001,0),(.09,0),(.11,.03)],'foco',12); anillos(vb,(p.x,p.y,ZC-.17),[(.14,.02),(.17,.04)],'jy_hierro',12)
for i,a in enumerate((218,249,291,322)):
    p=pol(21.7,rad(a),ZV+3.1); pon('jy_medusa',p.x,p.y,p.z,i,.65); luz(p.x,p.y,p.z-.3,22,AMBAR,.25)
for a in(193,229,247,266,274,293,311,347):
    p=pol(27.2,rad(a)); pon('maceta_grande',p.x,p.y,ZV,R.uniform(0,6)); pon(R.choice(['verde_a','uva_playa']) if a not in(266,274) else 'verde_a',p.x,p.y,ZV+.62,R.uniform(0,6),.62)
    col.tubo([(p.x,p.y,ZV),(p.x,p.y,ZV+1)],.42,'blanco',8)
# gente en el vestibulo
for r,a,k in((22.5,255,'quieto'),(23.0,256.6,'saludar'),(21.6,285,'quieto'),(22.3,286.8,'quieto'),(24.0,271,'quieto'),(22.0,226,'quieto'),(24.6,316,'quieto'),(21.5,305,'quieto'),(26.0,262,'quieto')):
    p=pol(r,rad(a)); PUESTOS.append([round(p.x,2),round(p.y,2),ZV,round(R.uniform(0,6),2),k])
rotulo('PASEN A LA SALA',21.0,rad(270),ZV+3.05,.24,2.9)

# ================================================================ EXTERIOR: membranas sobre arcos, laguna, paseo, glorieta
cub=Malla('ext_cubierta'); ext=Malla('ext_muros')
def superficie(a0,a1,r0,r1,fz,na=14,nr=14,mats=('jy_memb_a','jy_memb_b','jy_memb_c'),dos=False):
    V=[[None]*(na+1) for _ in range(nr+1)]
    for j in range(nr+1):
        t=j/nr
        for i in range(na+1):
            u=i/na; a=a0+(a1-a0)*u; r=r0(u)+(r1(u)-r0(u))*t; V[j][i]=(pol(r,a,fz(u,t)),(a*14,t*12))
    for j in range(nr):
        t=(j+.5)/nr; mt=mats[2] if t<.45 else mats[1] if t<.75 else mats[0]
        P=[V[j][i][0] for i in range(na+1)]+[V[j+1][i][0] for i in range(na+1)]; U=[V[j][i][1] for i in range(na+1)]+[V[j+1][i][1] for i in range(na+1)]; k=na+1
        F=[(i,i+k,i+k+1,i+1) for i in range(na)]
        cub.malla(P,F,mt,U,True)
        if dos: cub.malla([p-Vector((0,0,.03)) for p in P],[f[::-1] for f in F],mt,U,True)
    for i in(na//4,na//2,3*na//4): cub.tubo([V[j][i][0]+Vector((0,0,.015)) for j in range(nr+1)],.022,'jy_yeso',4,False)
    for j in(nr//2,): cub.tubo([V[j][i][0]+Vector((0,0,.015)) for i in range(na+1)],.018,'jy_yeso',4,False)
    return V
# flor principal sobre la sala: 9 petalos
NP=9
for k in range(NP):
    a0=rad(90)+k*TAU/NP-TAU/NP/2; a1=a0+TAU/NP
    def fz(u,t,a0=a0):
        borde=abs(2*u-1)**1.8                         # 0 en el centro del petalo, 1 en los arcos
        z=15.6-5.6*t**1.7                             # perfil de cupula
        z+=borde*(1.7*math.sin(PI*min(1,t*.92)))      # los arcos sobresalen
        z+=(1-borde)*(-.7*math.sin(PI*t)) + (1-borde)*2.3*t**5   # la punta del petalo se levanta
        return max(10.55,z)
    r1=lambda u:19.9+3.6*math.sin(PI*u)**1.3
    V=superficie(a0,a1,lambda u:2.6,r1,fz)
    for i in(0,14): cub.tubo([V[j][i][0]+Vector((0,0,.08)) for j in range(15)],[.20-.006*j for j in range(15)],'jy_costilla',8)
    cub.tubo([V[14][i][0] for i in range(15)],.11,'jy_costilla',8)
    # mastiles inclinados en cada arco
    p=V[14][0][0]; b=pol(27.2 if -rad(170)<math.atan2(p.y,p.x)<-rad(10) else 23.5,a0,-.3)
    if not (rad(188)<a0%TAU<rad(352)):
        cub.tubo([b,p+Vector((0,0,.1))],[.26,.14],'jy_costilla',8); col.tubo([b,b+(p-b)*.25],.3,'blanco',6)
        cub.tubo([p,pol(27,a0+.06,.0)],.022,'jy_hierro',4,False)
    q=pol(22.6,(a0+a1)/2); luz(q.x,q.y,8.6,40,AMBAR,.4)
    q=pol(12,(a0+a1)/2); luz(q.x,q.y,16.3,10,(.65,.75,1),.5)
anillos(cub,(0,0,0),[(2.7,15.5),(2.6,16.1),(1.8,17.0),(.9,17.5),(.001,17.8)],'jy_memb_a',27)
anillos(cub,(0,0,0),[(2.75,15.45),(2.75,15.62)],'jy_luz_ambar',27); cub.tubo([(0,0,17.7),(0,0,19.3)],.06,'laton',8); anillos(cub,(0,0,19.3),[(.001,-.2),(.18,0),(.001,.3)],'jy_luz_ambar',8); luz(0,0,20,60,AMBAR,.4)
# cierre entre muro y petalos
pared_curva(cub,RS+GS-.04,.02,0,TAU,ZT,10.9,'jy_memb_a',None,(),choca=False)
# alas sobre el vestibulo: 7 petalos bajos
NV=7
for k in range(NV):
    a0=A0-rad(4)+k*(A1-A0+rad(8))/NV; a1=a0+(A1-A0+rad(8))/NV
    def fz(u,t,k=k):
        borde=abs(2*u-1)**1.8
        z=8.9-2.5*t**1.3+borde*1.0*math.sin(PI*t*.9)+(1-borde)*(-.35*math.sin(PI*t)+1.5*t**4)
        return z+(.9*t*t if k==3 else 0)
    r1=lambda u,k=k:30.2+2.6*math.sin(PI*u)**1.3+(1.0*math.sin(PI*u) if k==3 else 0)
    V=superficie(a0,a1,lambda u:R0-.02,r1,fz,12,10,('jy_memb_b','jy_memb_a','jy_memb_a'),dos=True)
    for i in(0,12): cub.tubo([V[j][i][0]+Vector((0,0,.05)) for j in range(11)],.11,'jy_costilla',7)
    cub.tubo([V[10][i][0] for i in range(13)],.09,'jy_costilla',7)
    cub.tubo([V[10][6][0]+Vector((0,0,0))]+[pol(R1+.5,(a0+a1)/2,ZC+.2)],.05,'jy_costilla',6)
    p=V[10][0][0]; b=pol(29.6,a0,-.6 if k else -.4)
    if not (rad(262)<a0%TAU<rad(278)): cub.tubo([b,p],[.18,.11],'jy_costilla',8); col.tubo([b,b+(p-b)*.45],.2,'blanco',6)
    q=pol(29.3,(a0+a1)/2); luz(q.x,q.y,5.0,45,AMBAR,.2)
    q=pol(25,(a0+a1)/2); luz(q.x,q.y,7.2,35,AMBAR,.3)
M=Matrix.Translation((0,-30.55,ZV+3.55)); ext.caja((-3.4,.0,-.12),(3.4,.10,.72),'jy_negro',M,.03); texto(ext,'TEATRO LUZ DE SELVA',.46,M@Matrix.Translation((0,-.03,.06)),'jy_letra')
for x in(-3.1,3.1): ext.tubo([(x,-30.5,ZV+4.25),(x*.9,-28.3,ZC+.4)],.025,'jy_hierro',5)
luz(0,-31.6,ZV+4.0,18,CALIDA,.1)

# ---------------- terreno y laguna
def ang(a0,a1,r,n): return [(round(r(rad(a0+(a1-a0)*i/n)) * math.cos(rad(a0+(a1-a0)*i/n)),2),round(r(rad(a0+(a1-a0)*i/n))*math.sin(rad(a0+(a1-a0)*i/n)),2)) for i in range(n+1)]
def rext(a): return 42+14*max(0,-math.sin(a))**4+1.8*math.sin(a*7)+1.2*math.sin(a*13+1)
LAGO=ang(148,392,lambda a:31.6+.6*math.sin(a*9),60)+ang(392,148,rext,70)
# hueco del edificio: corona norte + sector del vestibulo
EDIF=ang(-10,190,lambda a:RS+GS,60)+[(pol(R1+.35,A0).x,pol(R1+.35,A0).y)]+ang(190,350,lambda a:R1+.35,60)[1:-1]+[(pol(R1+.35,A1).x,pol(R1+.35,A1).y)]
BX=[(-56,-102),(56,-102),(56,56),(-56,56)]
def Y_PASEO(x,y):
    Y0,Y1=-59.6,-31.6; t=max(0,min(1,(y-Y0)/(Y1-Y0))); return abs(x-3.2*math.sin(PI*t)**2*math.sin(TAU*t))<2.05
g=Malla('suelo_jardin'); poli_cara(g,[BX,LAGO,EDIF],0,'jardin',True)
poli_cara(g,[LAGO],-.95,'jy_fondo_agua',True)
def orla(loop,z0,z1,mt,grosor=.45,m=g):
    n=len(loop)
    for i in range(n):
        a,b=Vector((*loop[i],0)),Vector((*loop[(i+1)%n],0)); d=b-a
        if d.length<.05: continue
        for f in((( a.x,a.y,z0),(b.x,b.y,z0),(b.x,b.y,z1),(a.x,a.y,z1)),):
            m.cara(f,mt); m.cara(f[::-1],mt)
        M=Matrix.Translation(a)@Matrix.Rotation(math.atan2(d.y,d.x),4,'Z'); m.caja((-.05,-grosor/2,z1),(d.length+.05,grosor/2,z1+.09),'losa_oscura',M,.02)
orla(LAGO,-.95,0,'jy_piedra')
for a_,b_ in zip(LAGO,LAGO[1:]+LAGO[:1]):
    n_=max(1,int(math.dist(a_,b_)/.6))
    for k in range(n_):
        p_=[a_[0]+(b_[0]-a_[0])*k/n_,a_[1]+(b_[1]-a_[1])*k/n_]; q_=[a_[0]+(b_[0]-a_[0])*(k+1)/n_,a_[1]+(b_[1]-a_[1])*(k+1)/n_]
        mx,my=(p_[0]+q_[0])/2,(p_[1]+q_[1])/2
        if my<-24 and Y_PASEO(mx,my): continue
        muro_col([p_,q_],-1,.6,.14)
for i,(x,y) in enumerate(LAGO):
    for k in range(2):
        px,py=x+R.uniform(-.9,.9),y+R.uniform(-.9,.9)
        if abs(px)<4.2 and py<-24: continue
        if R.random()<.55: roca(g,(px,py,-.12),R.uniform(.3,.8),R.uniform(.25,.7),R.uniform(.18,.45),sem=500+i*2+k)
        else: pon(R.choice(['lirio','graminea','lirio','verde_a']),px,py,-.15,R.uniform(0,6),R.uniform(.7,1.2))
# borde de piedra alrededor del edificio
arco(ext,RS+GS,RS+GS+.5,rad(-10),rad(190),-.2,.55,'losa_oscura',me='jy_piedra',tapas=False,choca=True)
# nenufares en la laguna
def dentro(p,P):
    d=False; x,y=p; j=len(P)-1
    for i in range(len(P)):
        if (P[i][1]>y)!=(P[j][1]>y) and x<(P[j][0]-P[i][0])*(y-P[i][1])/(P[j][1]-P[i][1])+P[i][0]: d=not d
        j=i
    return d
n=0
while n<260:
    p=(R.uniform(-45,45),R.uniform(-55,30))
    if not dentro(p,LAGO) or abs(p[0])<5 and p[1]<-24: continue
    n+=1; s=R.uniform(.15,.34); a=R.uniform(0,6)
    g.cara([(p[0]+s*math.cos(a+k*TAU/9),p[1]+s*math.sin(a+k*TAU/9),HA+.01) for k in range(8)],'hoja',col=[(.025,.085,.025)]*8)
    if n%23==0: anillos(g,(p[0],p[1],HA+.02),[(.11,0),(.10,.07),(.05,.08),(.001,.16)],'jy_vela',7); luz(p[0],p[1],HA+.35,6,AMBAR,.1)
# luces sumergidas
for a in range(152,392,13):
    for r in(34.5,39.5):
        p=pol(r,rad(a+(r>37)*6))
        if abs(p.x)<5 and p.y<-24: continue
        luz(p.x,p.y,-.55,26,AGUAL,.15); anillos(g,(p.x,p.y,-.62),[(.16,0),(.001,.05)],'jy_luz_azul',8)
# cascada sobre rocas, al noreste y al noroeste
def cascada(a,r,alto,ancho,sem):
    rr=random.Random(sem); c=pol(r,a); t=Vector((-math.sin(a),math.cos(a),0)); o=Vector((math.cos(a),math.sin(a),0))
    for i in range(46):
        u=rr.uniform(-1,1); h=rr.uniform(0,1); p=c+t*u*ancho*(1.25-.45*h)+o*(h*2.2+rr.uniform(.2,1.2))
        roca(ext,(p.x,p.y,max(-.2,h*alto*(1-u*u*.5)-.5)),rr.uniform(.8,1.7),rr.uniform(.8,1.5),rr.uniform(.6,1.3),sem=sem+i)
    for k,(z1,z0,off,w) in enumerate(((alto,alto*.55,.7,ancho*.34),(alto*.56,HA,-.35,ancho*.55),(alto*.8,HA,.1,ancho*.15))):
        V=[];F=[]; nn=10
        for j in range(nn+1):
            s=j/nn; z=z1+(z0-z1)*s*s; q=c+o*(off-.7*s)+t*(k==2)*ancho*.55
            for i in range(7): u=i/6-.5; V.append(q+t*u*w*(1+.4*s)+o*rr.uniform(-.05,.05)+Vector((0,0,z)))
        for j in range(nn):
            for i in range(6): x=j*7+i; F.append((x,x+1,x+8,x+7))
        ext.malla(V,F,'jy_cascada',None,True)
    for i in range(70):
        p=c+t*rr.uniform(-1,1)*ancho*.7+o*rr.uniform(-1.3,.2)
        roca(ext,(p.x,p.y,HA),rr.uniform(.08,.2),rr.uniform(.08,.2),.04,'jy_cascada',1,sem=sem+100+i)
    for u in(-.8,0,.8):
        p=c+t*u*ancho*.6+o*(-1.4); luz(p.x,p.y,.25,45,AGUAL,.2)
    for i in range(16):
        p=c+t*rr.uniform(-1.4,1.4)*ancho+o*rr.uniform(1.8,3.8); pon(rr.choice(['verde_a','uva_playa','coco_c','arbol_b','lirio']),p.x,p.y,rr.uniform(0,alto*.4),rr.uniform(0,6),rr.uniform(.8,1.2))
    muro_col([c+t*-ancho*1.2-o*.3,c-o*1.0,c+t*ancho*1.2-o*.3],-1,3,.3)
cascada(rad(18),40.0,6.0,4.2,900); cascada(rad(163),40.5,4.2,3.0,1900)

# ---------------- paseo de madera y terraza de entrada
pa=Malla('ext_paseo'); Y0,Y1=-59.6,-31.6
def xc(y): t=(y-Y0)/(Y1-Y0); return 3.2*math.sin(PI*t)*math.sin(PI*t*1.0)*(1 if t<.5 else 1)*math.sin(TAU*t)
def zc(y): t=max(0,min(1,(y-Y0-1.5)/(Y1-Y0-3))); return .10+(ZV-.10)*t
AW=1.9; n=110
for i in range(n):
    a=Y0+(Y1-Y0)*i/n; b=Y0+(Y1-Y0)*(i+1)/n; g_=.018
    P=[(xc(a)-AW,a,zc(a)),(xc(a)+AW,a,zc(a)),(xc(b-g_)+AW,b-g_,zc(b)),(xc(b-g_)-AW,b-g_,zc(b))]
    pa.cara(P,'jy_deck',[(P[0][0],0),(P[1][0],0),(P[2][0],.24),(P[3][0],.24)])
    za=0 if i==0 else zc(a); col.cara([(xc(a)-AW,a,za),(xc(a)+AW,a,za),(xc(b)+AW,b,zc(b)),(xc(b)-AW,b,zc(b))],'blanco')
    for s in(-1,1):
        x0,x1=xc(a)+s*AW,xc(b)+s*AW
        f=[(x0,a,zc(a)-.28),(x1,b,zc(b)-.28),(x1,b,zc(b)),(x0,a,zc(a))]; pa.cara(f if s>0 else f[::-1],'jy_costilla'); pa.cara(f[::-1] if s>0 else f,'jy_costilla')
        pa.cara([(x0,a,zc(a)-.035),(x1,b,zc(b)-.035),(x1-s*.03,b,zc(b)-.035),(x0-s*.03,a,zc(a)-.035)],'jy_luz_ambar')
for s in(-1,1):
    ys=[Y0+1.0+i*2.3 for i in range(int((Y1-Y0-1.5)/2.3)+1)]
    for i,y in enumerate(ys):
        x=xc(y)+s*(AW-.08); pa.tubo([(x,y,-1.0),(x+R.uniform(-.02,.02),y,zc(y)+1.02)],.075,'jy_tronco',8); anillos(pa,(x,y,zc(y)+1.02),[(.09,0),(.06,.05),(.001,.07)],'laton',8)
        if i+1<len(ys):
            y2=ys[i+1]
            for h,sag,gr in((.95,.12,.028),(.55,.07,.018)): pa.tubo([(xc(y+(y2-y)*k/6)+s*(AW-.08),y+(y2-y)*k/6,zc(y+(y2-y)*k/6)+h-sag*math.sin(PI*k/6)) for k in range(7)],gr,'cuerda',5,False)
        if i%2==(0 if s<0 else 1):
            pon('jy_farol_suelo',xc(y+1.1)+s*(AW-.3),y+1.1,zc(y+1.1),R.uniform(-.3,.3)); luz(xc(y+1.1)+s*(AW-.5),y+1.1,zc(y+1.1)+.55,12,AMBAR,.08)
    muro_col([(xc(y)+s*(AW-.02),y) for y in [Y0+(Y1-Y0)*k/30 for k in range(31)]],-.5,2.3,.1)
# antorchas en el agua, a los lados
for i,y in enumerate((-57,-51,-45,-39,-34)):
    for s in(-1,1):
        x=xc(y)+s*(AW+1.0); pa.tubo([(x,y,-1.0),(x,y,zc(y)-.35)],.16,'jy_tronco',9); anillos(pa,(x,y,zc(y)-.35),[(.3,0),(.33,.07),(.001,.08)],'jy_piedra',10); pon('antorcha',x,y,zc(y)-.29,R.uniform(0,6),1.15); luz(x,y,zc(y)+1.1,55,(1,.48,.16),.14)
# arco de entrada al paseo
for s in(-1,1):
    pa.tubo([(s*2.3,-59.2,0),(s*2.45,-59.2,2.2),(s*1.8,-59.2,3.6),(s*.0,-59.2,4.15)],[.22,.18,.14,.11],'jy_tronco',9,False); col.tubo([(s*2.35,-59.2,0),(s*2.35,-59.2,2)],.25,'blanco',8)
    for i in range(40): t=R.random(); p=Vector((s*(2.45-2.4*t*t),-59.2,2.0+2.2*math.sin(t*PI/2))); hoja_grande(pa,p,(R.uniform(-1,1),R.uniform(-1,1),R.uniform(-.4,.8)),R.uniform(.3,.6),R.uniform(.14,.26))
    pon('antorcha',s*3.2,-59.6,0,0,1.3); luz(s*3.2,-59.6,1.7,60,(1,.48,.16),.14)
M=Matrix.Translation((0,-59.35,3.5)); pa.caja((-1.35,-.04,-.1),(1.35,.04,.36),'jy_negro',M,.02); texto(pa,'BIENVENIDOS',.27,M@Matrix.Translation((0,-.07,.0)),'jy_letra'); luz(0,-60.6,3.6,14,CALIDA,.1)
# terraza ante la puerta
def terraza():
    r0,r1=R1+.34,32.2; a0,a1=rad(256),rad(284)
    arco(pa,r0,r1,a0,a1,-.9,ZV,'jy_deck',me='jy_costilla',paso=.8,choca=True)
    xs=xc(Y1)
    for i in range(30):
        a=a0+(a1-a0)*i/29; p=pol(r1-.08,a)
        if abs(p.x-xs)<2.1: continue
        pa.tubo([(p.x,p.y,ZV),(p.x,p.y,ZV+1.0)],.05,'jy_tronco',7)
    for p,q in((a0,rad(266)),(rad(274),a1)):
        pa.tubo([pol(r1-.08,p+(q-p)*k/10,ZV+1.0) for k in range(11)],.04,'jy_costilla',7); muro_col([pol(r1-.08,p+(q-p)*k/8) for k in range(9)],ZV,ZV+1.1,.1)
    for a in(a0,a1): muro_col([pol(r0,a),pol(r1,a)],ZV,ZV+1.1,.1); pa.tubo([pol(r0+.2,a,ZV+1.0),pol(r1-.08,a,ZV+1.0)],.04,'jy_costilla',7); pa.tubo([pol(r1-.08,a,-.9),pol(r1-.08,a,ZV+1.0)],.07,'jy_tronco',8)
terraza()
# el paseo llega a la terraza
pa.cara([(xc(Y1)-AW,Y1,ZV),(xc(Y1)+AW,Y1,ZV),(AW,-31.4,ZV),(-AW,-31.4,ZV)],'jy_deck'); col.cara([(-AW,Y1-.1,ZV),(AW,Y1-.1,ZV),(AW,-31.0,ZV),(-AW,-31.0,ZV)],'blanco')
for s in(-1,1):
    for k,(dx,dy) in enumerate(((3.0,-30.0),(4.6,-29.7))):
        pon('jy_farol_suelo',s*dx,dy,ZV,0,1.25); luz(s*dx,dy-.3,ZV+.7,16,AMBAR,.08)
    pon('antorcha',s*5.9,-30.0,ZV,0,1.2); luz(s*5.9,-30.3,ZV+1.55,45,(1,.48,.16),.14)
# taquilla (junto a la puerta, en la terraza este)
tq=Malla('ext_taquilla'); M=Mv(29.95,rad(280.5))
# el frente de la taquilla mira hacia fuera (local +y)
for x in(-1.35,1.25): tq.caja((x,-1.0,0),(x+.1,.55,2.6),'jy_costilla',M,.02)
tq.caja((-1.35,-1.0,0),(1.35,-.88,2.6),'jy_pared',M); tq.caja((-1.25,.35,0),(1.25,.55,1.05),'jy_pared',M,.015); tq.caja((-1.35,.25,1.05),(1.35,.68,1.11),'marmol_claro',M,.012); tq.caja((-1.25,.56,.9),(1.25,.57,.96),'jy_luz_ambar',M)
for x in(-.42,.38): tq.caja((x,.42,1.11),(x+.04,.48,2.25),'laton',M)
tq.caja((-1.25,.44,2.25),(1.25,.5,2.6),'jy_negro',M); texto(tq,'TAQUILLA',.24,M@Matrix.Translation((0,.53,2.32))@Matrix.Rotation(PI,4,'Z'),'jy_letra')
anillos(tq,(0,-.22,2.6),[(1.9,0),(1.5,.25),(.001,.75)],'jy_memb_b',8,M=M,sy=.7,dos=True)
col.caja((-1.4,-1.05,0),(1.4,.7,2.6),'blanco',M)
p=en(M,0,-.3); PUESTOS.append([round(p.x,2),round(p.y,2),ZV,round(a_centro(p.x,p.y)+PI,3),'quieto']); p=en(M,0,.0,2.2); luz(p.x,p.y,p.z,30,CALIDA)
for r,a,k in((31.0,279,'quieto'),(30.6,262,'quieto'),(31.2,263.5,'saludar'),(29.6,274.5,'quieto')):
    p=pol(r,rad(a)); PUESTOS.append([round(p.x,2),round(p.y,2),ZV,round(R.uniform(2.5,3.8),2),k])

# ---------------- glorieta y acceso
gl=Malla('suelo_glorieta'); C=Vector((0,-72,0))
def disco(m,r0,r1,z,mt,n=72,a0=0,a1=TAU,c=C):
    for i in range(n):
        a,b=a0+(a1-a0)*i/n,a0+(a1-a0)*(i+1)/n
        if r0<.01: m.cara([c+Vector((0,0,z)),c+pol(r1,a,z),c+pol(r1,b,z)],mt)
        else: m.cara([c+pol(r0,a,z),c+pol(r1,a,z),c+pol(r1,b,z),c+pol(r0,b,z)],mt)
disco(gl,6.0,11.2,.012,'asfalto'); disco(gl,11.2,11.5,.09,'losa'); disco(gl,11.5,13.6,.05,'va_paseo'); disco(gl,5.7,6.0,.09,'losa')
disco(gl,0,5.7,.02,'jardin')
gl.cara([(-3.2,-102,.014),(3.2,-102,.014),(3.2,-82.8,.014),(-3.2,-82.8,.014)],'asfalto')
for s in(-1,1): gl.caja((s*3.2-.15,-102,0),(s*3.2+.15,-82.9,.09),'losa')
for i in range(14): gl.caja((-.07,-101+i*1.3,.015),(.07,-100.3+i*1.3,.017),'blanco')
for i in range(40):
    a=i*TAU/40; p=C+pol(8.6,a); gl.cara([p+pol(.1,a+PI/2,.016)-pol(.6,a+PI/2),p+pol(.1,a,.016)+pol(.6,a+PI/2),p-pol(.1,a,-.016)+pol(.6,a+PI/2),p-pol(.1,a,-.016)-pol(.6,a+PI/2)][::-1],'blanco') if False else None
gl.caja((-2.3,-61.0,0),(2.3,-59.3,.10),'losa',bisel=.015); col.cara([(-2.3,-61.6,0),(2.3,-61.6,0),(2.3,-60.7,.10),(-2.3,-60.7,.10)],'blanco'); col.cara([(-2.3,-60.7,.10),(2.3,-60.7,.10),(2.3,-59.5,.10),(-2.3,-59.5,.10)],'blanco')
# isla: roca, ceiba joven y agua de luz
for i in range(18): a=i*TAU/18; p=C+pol(3.6+R.uniform(-.3,.3),a); roca(gl,(p.x,p.y,.2),.8,.6,.5,sem=2500+i); col.tubo([(p.x,p.y,0),(p.x,p.y,.9)],.6,'blanco',6)
pon('arbol_a',0,-72,0,1.0,1.25); col.tubo([(0,-72,0),(0,-72,3)],.6,'blanco',8)
for i in range(46): a=R.uniform(0,TAU); r=R.uniform(.7,3.2); p=C+pol(r,a); pon(R.choice(['lirio','verde_a','croton','graminea','lirio']),p.x,p.y,0,R.uniform(0,6),R.uniform(.8,1.2))
for i in range(6): a=i*TAU/6+.4; p=C+pol(4.9,a); pon('antorcha',p.x,p.y,0,a,1.1); luz(p.x,p.y,1.6,45,(1,.48,.16),.14); q=C+pol(3.0,a+.5); luz(q.x,q.y,.5,35,(.5,.9,.6),.2)
for i in range(16):
    a=i*TAU/16+.2; p=C+pol(12.9,a)
    if abs(p.x)<4 : continue
    pon('jy_farol_suelo',p.x,p.y,.05,a,1.2); luz(p.x,p.y,.9,22,AMBAR,.09)
for y in(-90,-99):
    for s in(-1,1): pon('jy_farol_suelo',s*3.7,y,0,0,1.3); luz(s*3.6,y,.9,28,AMBAR,.09)
VEH=[['coche',round((C+pol(8.6,rad(a))).x,2),round((C+pol(8.6,rad(a))).y,2),0,round(g_,3)] for a,g_ in((20,0),(338,.35))]+[['furgoneta',round((C+pol(8.6,rad(188))).x,2),round((C+pol(8.6,rad(188))).y,2),0,3.14]]+[['coche',-6.5,-62.9,0,round(PI/2+.25,3)]]
for r,a,k in((12.4,96,'quieto'),(12.5,62,'saludar'),(12.3,128,'quieto')):
    p=C+pol(r,rad(a)); PUESTOS.append([round(p.x,2),round(p.y,2),.05,round(R.uniform(2.6,3.6),2),k])

# ---------------- selva
def libre(x,y,m_):
    r=math.hypot(x,y); a=math.atan2(y,x)%TAU
    if dentro((x,y),LAGO): return False
    if r<RS+GS+1.0+m_: return False
    if rad(186)<a<rad(354) and r<R1+1.4+m_: return False
    if abs(x)<4.6+m_ and -64<y<-28: return False
    if math.hypot(x,y+72)<14.2+m_: return False
    if abs(x)<4.6+m_ and y<-82: return False
    for aa,rr,an in((rad(18),40,4.2),(rad(163),40.5,3.0)):
        c=pol(rr,aa)
        if math.hypot(x-c.x,y-c.y)<an*1.5+m_: return False
    return True
def siembra(n,nombres,sep,esc,caja=(-55,-101,55,55),z=0,choca=0):
    puestos=[]; k=0; it=0
    while k<n and it<n*60:
        it+=1; x=R.uniform(caja[0],caja[2]); y=R.uniform(caja[1],caja[3])
        if not libre(x,y,sep*.5) or any((x-a)**2+(y-b)**2<sep*sep for a,b in puestos): continue
        puestos.append((x,y)); k+=1; nn=R.choice(nombres); e=R.uniform(*esc); pon(nn,x,y,z,R.uniform(0,6.28),e)
        if choca: col.tubo([(x,y,0),(x,y,2.5)],choca*e,'blanco',5,False)
siembra(70,['arbol_a','arbol_b','arbol_a','ceiba'],6.0,(.75,1.15),choca=.3)
siembra(50,['coco_a','coco_b','coco_c','washi_b','real_a'],4.0,(.8,1.15),choca=.2)
siembra(130,['verde_a','uva_playa','graminea','croton','lirio'],2.2,(.9,1.5))
siembra(360,['lirio','graminea','lirio'],.9,(.8,1.4))
# mas espeso junto a los caminos
siembra(70,['lirio','graminea','croton','graminea','verde_a'],1.0,(.8,1.3),(-22,-70,22,-44))
for i in range(48):
    a=R.uniform(0,TAU); p=C+pol(R.uniform(14.6,16.5),a)
    if libre(p.x,p.y,0): pon(R.choice(['verde_a','uva_playa','croton','lirio']),p.x,p.y,0,R.uniform(0,6),R.uniform(1,1.4))
# luces verdes y ambar al pie de algunos arboles
for i,(x,y,z,gi,e) in enumerate(I.get('arbol_a',[])+I.get('arbol_b',[])+I.get('coco_a',[])+I.get('coco_b',[])):
    if i%3==0 and math.hypot(x,y+30)<52: luz(x+.8,y-.8,.35,40,(.45,.95,.55) if i%2 else AMBAR,.15); anillos(g,(x+.8,y-.8,0),[(.12,0),(.10,.12),(.001,.13)],'jy_luz_ambar' if not i%2 else 'jy_hierro',7)
for x,y in((-30,-62),(30,-62),(-44,-20),(44,-20),(-34,28),(34,28),(0,44),(-15,-84),(15,-84),(-18,-48),(18,-48),(0,-46)):
    luz(x,y,17,2200,(.36,.52,1),1.5)
for x,y in((-7,-60),(7,-60),(-13,-56),(13,-56),(-22,-52),(22,-52),(-33,-43),(33,-43),(-46,-8),(46,-8),(-45,6),(45,4),(-24,32),(24,32),(-10,40),(10,40),(-17,-70),(17,-70)):
    luz(x,y,1.1,110,(.35,.95,.6) if int(x+y)%2 else (1,.62,.3),.3); pon(R.choice(['uva_playa','verde_a','coco_c']),x+.9*(1 if x>0 else -1),y,0,R.uniform(0,6),R.uniform(.9,1.2))
for i,l in enumerate(LUCES):
    x,y,z=l[:3]
    if z<3.2 and l[6]<=60 and l[5]<.5 and (math.hypot(x,y)>R1+.4 or y<-28.5): l[6]=round(l[6]*1.7,1)
for i,(a,rr) in enumerate(((155,50),(172,47),(195,46),(214,49),(232,55),(248,60),(292,60),(308,55),(326,49),(345,46),(8,48),(33,49),(55,47),(78,45),(102,45),(125,47))):
    p=pol(rr,rad(a)); luz(p.x,p.y,1.4,150,(.35,.95,.6) if i%3 else (.45,.6,1),.4); pon('arbol_b' if i%2 else 'coco_b',p.x*1.04,p.y*1.04,0,i,1.0)
# farolillos en la orilla de la laguna
acum=0.
for a_,b_ in zip(LAGO,LAGO[1:]+LAGO[:1]):
    L_=math.dist(a_,b_); n_=max(1,int(L_/.5))
    for k in range(n_):
        acum+=L_/n_
        if acum<4.2: continue
        acum=0.; x=a_[0]+(b_[0]-a_[0])*k/n_; y=a_[1]+(b_[1]-a_[1])*k/n_
        if y<-24 and abs(x)<6: continue
        pon('jy_farol_suelo',x,y,.02,R.uniform(0,6),1.15); luz(x,y,.95,26,AMBAR,.1)
# limites de la zona
muro_col([(-55,-101),(55,-101),(55,55),(-55,55),(-55,-101)],-1,4,.3)

# ================================================================ salida
for o in PIEZAS: o.name=o.name
obs=[q.objeto() for q in(m,muros,deco,esc_,arb,tec,v,vm,vd,vb,cub,ext,g,pa,tq,gl)]+PIEZAS
exporta(obs,RAIZ+'/web/glb/joya.glb'); exporta([col.objeto()],RAIZ+'/web/glb/joya_col.glb',export_normals=False,export_texcoords=False,export_materials='NONE')
# publico: hasta 160 sentados, mas junto al escenario
orden=sorted(range(len(SILLAS)),key=lambda i:R.random()*[1,1.5,2.2,3.0,4.0][SILLAS[i][4]])
MIA=min(range(len(SILLAS)),key=lambda i:(SILLAS[i][0]-1.9)**2+(SILLAS[i][1]+8.6)**2)
libres={i for i in range(len(SILLAS)) if (SILLAS[i][0]-SILLAS[MIA][0])**2+(SILLAS[i][1]-SILLAS[MIA][1])**2<1.7}
sent=[i for i in orden if i not in libres][:134]
for i in sent: x,y,z,gi,fi=SILLAS[i]; PUESTOS.append([x,y,z,gi,'sentado'])
for i in [MIA]+[i for i in orden if i not in set(sent)][:199]: x,y,z,gi,fi=SILLAS[i]; ASI.append([x,y,z,gi,'sentado'])
for r,a,z in((9.6,150,0),(9.6,252,0),(12.5,228.8,.4),(15.3,183,.8),(18.0,296,ZV),(9.6,296,0),(17.9,240,ZV),(12.4,31,.4)):
    p=pol(r,rad(a)); PUESTOS.append([round(p.x,2),round(p.y,2),z,round(a_centro(p.x,p.y)+R.uniform(-1,1),2),'quieto'])
rutas=[[[round(pol(21.4,rad(a)).x,2),round(pol(21.4,rad(a)).y,2),ZV] for a in(200,225,250,270,290,315,340,315,290,270,250,225)],
 [[round(pol(12.6,rad(270)).x,2),round(-72+12.6*math.sin(rad(a)),2),.05] if False else [round((C+pol(12.4,rad(a))).x,2),round((C+pol(12.4,rad(a))).y,2),.05] for a in range(0,360,30)],
 [[round(xc(y),2),round(y,2),round(zc(y),2)] for y in(-59,-52,-45,-38,-32,-38,-45,-52)],
 [[0,round(-y,2),z] for y,z in((18.2,ZV),(15.4,ZV),(12.5,.8),(9.6,.4),(8.0,0),(9.6,.4),(12.5,.8),(15.4,ZV))]]
SITIOS=[[0,-62,.1,'Glorieta',9],[round(xc(-45),2),-45,round(zc(-45),2),'Paseo de la selva',10],[5.5,-30.5,ZV,'Taquilla',4],[0,-23.5,ZV,'Vestíbulo',7],[round(pol(25,rad(211)).x,1),round(pol(25,rad(211)).y,1),ZV,'Bar La Liana',5],[round(pol(25,rad(331)).x,1),round(pol(25,rad(331)).y,1),ZV,'Tienda',5],[0,-13,.6,'Sala',8],[SILLAS[MIA][0],SILLAS[MIA][1],0,'Tu mesa',1.6],[0,0,.5,'Escenario',5.4]]
agua=[dict(id='laguna',t='oscura',h=HA,f=-.95,p=[dict(e=[list(p) for p in LAGO],i=[])]),
      dict(id='foso',t='oscura',h=HA,f=-.56,p=[dict(e=[[round(pol(RF,i*TAU/64).x,2),round(pol(RF,i*TAU/64).y,2)] for i in range(64)],i=[[[round(pol(RE,i*TAU/64).x,2),round(pol(RE,i*TAU/64).y,2)] for i in range(64)]])])]
D=dict(nombre='Teatro de la selva',inicio=[0,-62.6,.02,0],
  amb=dict(hora=20.5,norte=0,niebla=.0012,claro=4,bosque=dict(poli=[list(p) for p in BX],z=-.2,n=420,esc=1.25,m='jardin'),
    luz=dict(caja=[-50,-92,.25,50,46,18.5],paso=[1.7,1.7,1.5]),sol=[35,150]),
  inst=I,piezas=[o.name for o in PIEZAS if o.name.startswith('show_')],agua=agua,
  interiores=[dict(n='sala',caja=[-18.9,-18.9,-.2,18.9,18.9,10.2],paso=.85),dict(n='vestibulo_teatro',caja=[-27.7,-27.8,ZV+.08,27.7,-3.6,ZC-.12],paso=.75)],
  luces=LUCES,puertas=PUERTAS,asientos=ASI,gente=dict(puestos=PUESTOS,rutas=rutas),veh=VEH,sitios=SITIOS,
  show=dict(centro=[0,0,.5],radio=RE,techo=ZP,focos=FOCOS),
  rayos=[[round(pol(7.6,a*TAU/6+.2).x,2),round(pol(7.6,a*TAU/6+.2).y,2),9.0,.5,.12,1.3] for a in range(6)],
  mapa=dict(caja=[-50,-102,50,48]))
os.makedirs(RAIZ+'/web/datos',exist_ok=True); json.dump(D,open(RAIZ+'/web/datos/joya.json','w',encoding='utf8'),ensure_ascii=False,separators=(',',':'))
tri={o.name:sum(len(p.vertices)-2 for p in o.data.polygons) for o in obs}
print('fijos',sum(tri[o.name] for o in obs if o not in PIEZAS),'mallas',sum(len(o.data.materials) for o in obs if o not in PIEZAS))
print('inst',{k:(len(v),tri.get(k,'-')) for k,v in I.items()}); print('piezas',{o.name:tri[o.name] for o in PIEZAS})
print('interiores luces',len(LUCES),'asientos',len(ASI),'gente',len(PUESTOS),'sentados',sum(p[4]=='sentado' for p in PUESTOS),'silla mia',SILLAS[MIA])
