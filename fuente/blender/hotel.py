"""Construye el hotel: suelos, piscinas, canal, edificios de habitaciones (por modulos) y edificios comunes. blender -b -P hotel.py"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from comun import *
P=json.load(open(RAIZ+'/_obra/plano.json')); H=json.load(open(RAIZ+'/_obra/hotel_base.json')); I=H['inst']; Z=3.0; B=4.55; A=3.3
random.seed(4)
def pon(n,x,y,z,g,e=1): I.setdefault(n,[]).append([round(x,3),round(y,3),round(z,3),round(g,4),e])
class Celdas:
    def __init__(s,n,t=110): s.n=n;s.t=t;s.d={}
    def __call__(s,x,y):
        k=(math.floor(x/s.t),math.floor(y/s.t)); 
        if k not in s.d: s.d[k]=Malla(f'{s.n}_{k[0]}_{k[1]}')
        return s.d[k]
    def objetos(s): return [m.objeto() for m in s.d.values() if m.f]
col=Malla('col'); est=Celdas('hotel')
def tri(m,t,z,mt,arriba=True):
    V=[(x,y,z) for x,y in t['v']]; m.malla(V,[f if arriba else f[::-1] for f in t['f']],mt,[(x,y) for x,y in t['v']],False)
def muro(m,anillo,z0,z1,mt,fuera=True,cierra=True):
    n=len(anillo); a=sum(anillo[i][0]*anillo[(i+1)%n][1]-anillo[(i+1)%n][0]*anillo[i][1] for i in range(n)); u=0
    for i in range(n if cierra else n-1):
        p,q=anillo[i],anillo[(i+1)%n]; L=math.dist(p,q); f=[(p[0],p[1],z0),(q[0],q[1],z0),(q[0],q[1],z1),(p[0],p[1],z1)]; w=[(u,z0),(u+L,z0),(u+L,z1),(u,z1)]; u+=L
        if (a>0)!=fuera: f=f[::-1]; w=w[::-1]
        m.cara(f,mt,w)
# ---------- modulo de habitacion (se repite)
def bahia(n,bajo=False,l1=False,var=0):
    m=Malla(n); b=B/2; w0,w1=-1.35,1.85; hv=2.55; pared='caliza' if bajo else 'crema'
    m.caja((-b,-2,A-.30),(b,.2,A),'blanco',quita='-x+x'); m.caja((-b-.11,-2,0),(-b+.11,.2,A-.30),'blanco' if not bajo else 'caliza',quita='-z+z')
    m.caja((-b+.11,0,0),(w0,.22,A-.3),pared,quita='-x-z+z'); m.caja((w1,0,0),(b-.11,.22,A-.3),pared,quita='+x-z+z'); m.caja((w0,0,hv),(w1,.22,A-.3),pared,quita='-x+x+z')
    if not bajo: m.caja((-b+.11,-2,-.02),(b-.11,0,.015),'losa',quita='-x+x-z+y')
    x=(w0+w1)/2
    for a,c in(((w0,.06,0),(w0+.06,.16,hv)),((w1-.06,.06,0),(w1,.16,hv)),((w0,.06,hv-.06),(w1,.16,hv)),((x-.04,.05,0),(x+.04,.17,hv)),((w0,.05,0),(w1,.17,.05))): m.caja(a,c,'metal_negro')
    m.cara([(w0,.11,0),(w1,.11,0),(w1,.11,hv),(w0,.11,hv)],'vidrio_ventana')
    # interior visible
    y1=4.6; m.cara([(-b,.22,.01),(b,.22,.01),(b,y1,.01),(-b,y1,.01)],'madera_clara'); m.cara([(-b,y1,0),(b,y1,0),(b,y1,A-.3),(-b,y1,A-.3)],'crema'); m.cara([(-b+.11,.22,0),(-b+.11,y1,0),(-b+.11,y1,A),(-b+.11,.22,A)][::-1],'crema'); m.cara([(b-.11,.22,0),(b-.11,y1,0),(b-.11,y1,A),(b-.11,.22,A)],'crema'); m.cara([(-b,.22,A-.31),(b,.22,A-.31),(b,y1,A-.31),(-b,y1,A-.31)][::-1],'blanco')
    if not l1:
        m.caja((-b+.2,1.5,0),(.3,3.6,.55),'colchoneta',bisel=.06); m.caja((-b+.12,1.2,0),(-b+.24,3.9,1.15),'tela_gris'); m.caja((-b+.25,1.0,.0),(-b+.65,1.4,.5),'madera_oscura'); m.tubo([(-b+.45,1.2,.5),(-b+.45,1.2,.72)],.02,'laton',6); m.tubo([(-b+.45,1.2,.72),(-b+.45,1.2,.95)],[.13,.10],'luz_calida',10)
    an=[(.95,.55),(.5,.5),(1.5,.45),(.5,1.45)][var]
    for s,(xa,anc) in enumerate(((w0-.1,an[0]),(w1+.1-an[1],an[1]))):
        k=26 if not l1 else 2; V=[];F=[];U=[]
        for i in range(k+1):
            u=i/k; xx=xa+anc*u; yy=.42+(.055*math.sin(u*anc*42+var) if not l1 else 0)
            V+=[(xx,yy,.03),(xx,yy*.98+.01,A-.33)]; U+=[(u*anc*1.6,0),(u*anc*1.6,3)]
        for i in range(k): F.append((2*i,2*i+2,2*i+3,2*i+1))
        m.malla(V,F,'lona',U,True)
    if not bajo:
        m.cara([(-b+.13,-1.93,.06),(b-.13,-1.93,.06),(b-.13,-1.93,1.08),(-b+.13,-1.93,1.08)],'vidrio'); m.caja((-b+.11,-1.955,1.08),(b-.11,-1.905,1.11),'acero',quita='-x+x')
        if not l1:
            for sx in(-1.1,1.2):
                M=Matrix.Translation((sx+(var-1.5)*.12,-.95,.015))@Matrix.Rotation(sx*.25+var*.3,4,'Z')
                m.caja((-.27,-.27,.36),(.27,.27,.43),'mimbre',M,.02); m.caja((-.27,.20,.40),(.27,.27,.84),'mimbre',M,.02); m.caja((-.29,-.27,.40),(-.24,.25,.62),'mimbre',M); m.caja((.24,-.27,.40),(.29,.25,.62),'mimbre',M)
                for a in(-.23,.21):
                    for c in(-.23,.21): m.caja((a,c,0),(a+.03,c+.03,.38),'metal_negro',M,quita='-z+z')
            m.tubo([(0.05,-.95,.015),(0.05,-.95,.52)],.02,'metal_negro',6,False); m.tubo([(0.05,-.95,.52),(0.05,-.95,.545)],.26,'marmol_gris',16)
    return m.objeto()
OB=[]
for v in range(4):
    for bj in(0,1):
        for l in(0,1): OB.append(bahia(f"bahia{'_b' if bj else ''}_{v}{'_l1' if l else ''}",bj,l,v))
# ---------- edificios de habitaciones
for h in P['hab']:
    a=math.radians(h['a']); M=Matrix.Translation((*h['c'],Z))@Matrix.Rotation(a,4,'Z'); L,D,n=h['L'],h['D'],h['n']; nb=round(L/B); alto=n*A
    for lado in(1,-1):
        for k in range(nb):
            t=(k-(nb-1)/2)*B
            for f in range(n):
                p=M@Vector((t,-lado*(D/2-2),f*A)); pon(f"bahia{'_b' if f==0 else ''}_{random.randrange(4)}",p.x,p.y,p.z,a+(0 if lado>0 else math.pi))
    m=est(*h['c'])
    # testeros de piedra, con franja marron y ventana vertical
    for s in(-1,1):
        x0=s*L/2; x1=s*(L/2+1.5); xa,xb=min(x0,x1),max(x0,x1)
        m.caja((xa,-D/2-.25,-.3),(xb,-D*.16,alto+1.0),'caliza',M); m.caja((xa,D*.16,-.3),(xb,D/2+.25,alto+1.0),'caliza',M)
        m.caja((xa-.12 if s<0 else xa,-D*.16,-.3),(xb if s<0 else xb+.12,-2.2,alto+1.7),'piedra_marron',M); m.caja((xa-.12 if s<0 else xa,2.2,-.3),(xb if s<0 else xb+.12,D*.16,alto+1.7),'piedra_marron',M)
        for f in range(n):
            m.caja((xa+.3,-2.2,f*A+A-.45),(xb-.1,2.2,f*A+A),'blanco',M)
        m.cara([M@Vector(q) for q in((x0+s*.9,-2.2*s,0),(x0+s*.9,2.2*s,0),(x0+s*.9,2.2*s,alto),(x0+s*.9,-2.2*s,alto))],'vidrio_ventana')
        m.caja((min(x0,x0+s*.3),-2.2,0),(max(x0,x0+s*.3),2.2,alto),'crema',M)
    m.caja((-L/2,-D/2+.3,alto),(L/2,D/2-.3,alto+.25),'blanco',M)
    for s in(-1,1): m.caja((-L/2-.02,s*(D/2-.1)-.1,alto-.02),(L/2+.02,s*(D/2-.1)+.1,alto+.75),'blanco',M)
    for k in range(6): x=(k-2.5)*L/6.5; m.caja((x-1.6,-2,alto+.25),(x+1.6,1.6,alto+1.5+.3*(k%2)),'metal_blanco',M,.04)
    if h is P['hab'][0]:
        t0=(6-(nb-1)/2)*B; yf=-D/2+2+10.75
        m.caja((-L/2,-D/2+6.5,0),(t0-B/2,D/2-6.5,alto),'crema',M,quita='-z'); m.caja((t0+B/2,-D/2+6.5,0),(L/2,D/2-6.5,alto),'crema',M,quita='-z'); m.caja((t0-B/2,-D/2+6.5,2.85),(t0+B/2,D/2-6.5,alto),'crema',M); m.caja((t0-B/2,yf,0),(t0+B/2,D/2-6.5,2.85),'crema',M)
        col.caja((-L/2-1.5,-D/2+1.9,-.5),(t0-B/2,D/2-1.9,alto+1),'blanco',M); col.caja((t0+B/2,-D/2+1.9,-.5),(L/2+1.5,D/2-1.9,alto+1),'blanco',M); col.caja((t0-B/2,-D/2+1.9,2.8),(t0+B/2,D/2-1.9,alto+1),'blanco',M); col.caja((t0-B/2,yf,-.5),(t0+B/2,D/2-1.9,2.9),'blanco',M)
    else:
        m.caja((-L/2,-D/2+6.5,0),(L/2,D/2-6.5,alto),'crema',M,quita='-z'); col.caja((-L/2-1.5,-D/2+1.9,-.5),(L/2+1.5,D/2-1.9,alto+1),'blanco',M)
    for s in(-1,1):
        col.caja((s*(L/2+.75)-.75,-D/2-.25,-.5),(s*(L/2+.75)+.75,D/2+.25,alto),'blanco',M)
        for k in range(nb+1): t=(k-nb/2)*B; col.caja((t-.11,s*(D/2-1)-1,-.3),(t+.11,s*(D/2-1)+1,A),'blanco',M)
    m2=est(*h['c']); m2.caja((-L/2,-D/2,-.25),(L/2,D/2,.02),'losa',M,quita='-z')
# ---------- suelos y agua
T=P['tri']; su=Malla('suelo_jardin'); tri(su,T['jardin'],Z-.02,'jardin' if 'jardin' in MATS else 'hoja'); 
lo=Malla('suelo_losa'); tri(lo,T['losa'],Z+.03,'losa'); 
for p in P['losa']:
    for r in [p['e']]+p['i']: muro(lo,r,Z-.25,Z+.03,'losa',r is p['e'])
ca=Malla('suelo_carr'); tri(ca,T['carr'],Z,'asfalto'); tri(lo,T['canal_borde'],Z+.05,'caliza')
cn=Malla('canal'); tri(cn,T['canal'],.6,'arena_fondo')
for p in P['canal']:
    for r in [p['e']]+p['i']: muro(cn,r,.5,Z+.05,'roca',r is not p['e'])
for q,t,bt,bp in zip(P['pis'],T['pis'],T['bordes'],P['borde']):
    m=Malla('piscina_'+q['id']); mt='azulejo_piscina' if q['t']=='oscura' else 'azulejo_claro'; tri(m,t,q['f'],mt); bo='losa_oscura' if q['t']=='oscura' else 'losa'
    for p in q['p']:
        for r in [p['e']]+p['i']: muro(m,r,q['f'],Z-.02,mt,r is not p['e']); muro(m,r,Z-.02,Z+.035,bo,r is not p['e'])
    tri(m,bt,Z+.035,bo); 
    for p in bp: muro(m,p['e'],Z-.2,Z+.035,bo)
    OB.append(m.objeto())
# ---------- edificios comunes (caja y cubierta; los interiores van aparte)
ALT={'115':7,'93':8.5,'162':6.5,'187':7,'188':6.5,'165':9,'160':6,'161':6,'107':4.6,'122':3.9,'101':3.9,'102':3.6,'117':4,'138':3.6}
def comun(k,polis,techo=True):
    h=ALT.get(k,5.0); bar=k in('122','101','102','117','138')
    for p in polis:
        r=p['e']; n=len(r); ar=sum(r[i][0]*r[(i+1)%n][1]-r[(i+1)%n][0]*r[i][1] for i in range(n)); r=r if ar>0 else r[::-1]
        cx=sum(q[0] for q in r)/n; cy=sum(q[1] for q in r)/n; m=est(cx,cy); 
        for i in range(n):
            a,b=Vector((*r[i],Z)),Vector((*r[(i+1)%n],Z)); L=(b-a).length
            if L<.3: continue
            M=Matrix.Translation(a)@Matrix.Rotation(math.atan2(b.y-a.y,b.x-a.x),4,'Z')
            if bar: 
                if L>8 and i%2==0: m.caja((0,0,0),(L,.35,1.1),'marmol_negro',M); m.caja((-.05,-.35,1.1),(L+.05,.45,1.16),'marmol_gris',M,.01); col.caja((0,-.35,0),(L,.4,1.16),'blanco',M)
                elif L>3: m.caja((0,0,0),(L,.35,h-.3),'marmol_negro',M); col.caja((0,0,0),(L,.35,h),'blanco',M)
                continue
            nv=max(1,round(L/5)); s=L/nv
            for j in range(nv):
                x=j*s; vid=(i+j)%3!=0 and L>5
                if vid:
                    m.caja((x,0,0),(x+.35,.4,h-.4),'caliza',M); m.cara([M@Vector(q) for q in((x+.35,.2,.1),(x+s,.2,.1),(x+s,.2,h-.4),(x+.35,.2,h-.4))],'vidrio_ventana'); m.caja((x+.35,.1,0),(x+s,.32,.1),'metal_negro',M)
                    for z in(2.7,): m.caja((x+.35,.13,z),(x+s,.28,z+.07),'metal_negro',M)
                    m.caja((x+.35+(s-.35)/2-.03,.13,.1),(x+.35+(s-.35)/2+.03,.28,h-.4),'metal_negro',M)
                else: m.caja((x,0,-.2),(x+s,.4,h-.4),'caliza',M)
            col.caja((0,0,-.3),(L,.4,h),'blanco',M)
    if not techo: return
    t=T['techo'][k]; cx,cy=t['v'][0]; m=est(cx,cy); tri(m,t,Z+h+.12,'blanco'); tri(m,t,Z+h-.38,'madera',False)
    for p in P['techo'][k]: muro(m,p['e'],Z+h-.38,Z+h+.12,'marmol_negro' if bar else 'blanco')
    tri(m,T['pub'][k],Z+.035,'losa')
exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'hotel_dentro.py'),encoding='utf8').read(),'hotel_dentro.py','exec'))
for k,p in P['pub'].items():
    if k in('187','115','122'):
        h=ALT[k]; t=T['techo'][k]; m=est(*t['v'][0]); tri(m,t,Z+h+.12,'blanco'); tri(m,t,Z+h-.38,'blanco',False); tri(m,T['pub'][k],Z+.035,'losa')
        for q in P['techo'][k]: muro(m,q['e'],Z+h-.38,Z+h+.12,'blanco')
        if k=='115': SOLO_MURO=True; comun(k,[dict(e=ALA)],False)
    else: comun(k,p)
for v in P['vecino']:
    for p in v: 
        r=p['e']; x=r[0]; m=est(*x); muro(m,r,0,Z+12,'crema'); 
        for f in range(1,5): muro(m,[(a+(a-x[0])*0,b) for a,b in r],Z+f*3-.4,Z+f*3,'blanco')
for m in(su,lo,ca,cn): OB.append(m.objeto())
OB+=est.objetos()
# ---------- choques: suelos y muebles grandes
tri(col,T['losa'],Z+.03,'blanco'); tri(col,T['jardin'],Z-.02,'blanco'); tri(col,T['carr'],Z,'blanco'); tri(col,T['canal_borde'],Z+.05,'blanco'); tri(col,T['canal'],.6,'blanco')
for k in T['pub']: tri(col,T['pub'][k],Z+.035,'blanco')
for p in P['canal']:
    for r in [p['e']]+p['i']: muro(col,r,.5,Z,'blanco',r is not p['e'])
for q,t,bt in zip(P['pis'],T['pis'],T['bordes']):
    tri(col,t,q['f'],'blanco'); tri(col,bt,Z+.035,'blanco')
    for p in q['p']:
        for r in [p['e']]+p['i']: muro(col,r,q['f'],Z,'blanco',r is not p['e'])
choques_inst(col,I,dict(sofa_recto=(1.2,.46,.8),sofa_curvo=(1.55,.6,.8),butaca_azul=(.4,.36,.8),sillon_coral=(.4,.34,.8),mesa_centro=(.5,.33,.4),maceta_grande=(.4,.4,.8),bufe_isla=(1.5,.5,1.3),mesa_puesta=(.45,.45,.75),silla_mimbre=(.28,.26,.85),taburete_bar=(.18,.18,.75),cama_doble=(1.6,1.07,.6),escritorio=(.75,.3,.8),banera=(.95,.42,.6),lavabo=(.85,.28,.9),inodoro=(.2,.36,.8),farolillo=(.09,.09,.6)))
exporta(OB,RAIZ+'/web/glb/hotel.glb'); exporta([col.objeto()],RAIZ+'/web/glb/hotel_col.glb',export_normals=False,export_texcoords=False,export_materials='NONE')
_R=json.load(open(RAIZ+'/_obra/hotel_rutas.json')); H.update(veh=_R['veh'],trafico=_R['trafico'],animales=_R['animales'],nombre='Hotel',interiores=INTER,luces=LUCES,asientos=ASI,gente=dict(puestos=PUESTOS,rutas=_R['rutas']),sitios=SITIOS,embarcaderos=EMB,mapa=dict(caja=[-425,-150,345,335]),amb=dict(hora=11,norte=15.2,playa=1,bosque=dict(poli=[[-420,60],[-395,-60],[-350,-140],[-210,-140],[-20,-108],[197,-96],[197,298],[-140,330],[-330,330],[-420,230]],z=2.8,xmax=188),luz=dict(caja=[-410,-130,2.0,214,300,20],paso=[3,3,2.25])),inicio=[80,178,3.05,-1.57])
json.dump(H,open(RAIZ+'/web/datos/hotel.json','w'),separators=(',',':')); print({k:len(v) for k,v in I.items() if 'bahia' in k})
