"""Del plano real (OSM) a zonas de suelo y colocacion de cosas.  py plano.py -> _obra/plano.json (poligonos) y web/datos/hotel.json (que lee el juego)"""
import json,math,random,os
from shapely.geometry import Polygon,LineString,Point,MultiPolygon,box
from shapely.ops import unary_union
from shapely import affinity
from shapely.prepared import prep
AQ=os.path.dirname(os.path.abspath(__file__)); RZ=os.path.join(AQ,'..'); O=json.load(open(RZ+'/osm/hotel_local.json',encoding='utf8')); R=random.Random(7); os.makedirs(RZ+'/_obra',exist_ok=True)
pol=lambda i:Polygon(O[i]['p']).buffer(0); SUELO=3.0
def rect(cx,cy,L,D,a): return affinity.rotate(box(cx-L/2,cy-D/2,cx+L/2,cy+D/2),a,origin=(cx,cy))
# --- edificios de habitaciones: centro, largo, fondo, giro, plantas
HAB=[dict(id='h1',c=(115.5,214),L=86.45,D=31,a=4.5,n=4),dict(id='h2',c=(112,137.5),L=81.9,D=31,a=-.5,n=4),dict(id='h3',c=(122,55),L=81.9,D=31,a=1.2,n=4),dict(id='h4',c=(33,24),L=91,D=31,a=31,n=4),
     dict(id='h5',c=(24,-70),L=86.45,D=31,a=9.5,n=4),dict(id='h6',c=(122,-53.6),L=91,D=31,a=9.5,n=4),dict(id='h7',c=(-83,28),L=77.35,D=27,a=16,n=5),dict(id='h8',c=(-158,156),L=72.8,D=27,a=-15,n=5)]
for h in HAB: h['p']=rect(*h['c'],h['L']+3,h['D'],h['a'])
HP=unary_union([h['p'] for h in HAB])
OTR=[13,16,17,14]  # del hotel vecino: solo fondo
PUB={i:pol(i) for i in(115,93,162,187,107,122,101,102,117,138,143,116,146,188,131,161,160,163,164,165,159,158,129,132)}
PUB={k:p.difference(HP.buffer(2)) for k,p in PUB.items()}; PU=unary_union(list(PUB.values()))
# --- agua
canal=max([pol(84)],key=lambda g:g.area); canal=canal.simplify(.6).buffer(1.5).buffer(-1.5)
PIS=[dict(id='larga',p=box(77,167.4,146,177.6),h=2.94,f=1.62,t='oscura'),dict(id='principal',p=pol(85).buffer(2.5).buffer(-1.5),h=2.94,f=1.65,t='clara'),dict(id='sur',p=pol(86).buffer(1.5).buffer(-.7),h=2.94,f=1.6,t='clara'),
     dict(id='media',p=pol(105).union(box(100,89,113,99)),h=2.94,f=1.6,t='oscura'),dict(id='infinita',p=pol(106).buffer(1.5).buffer(-1),h=2.94,f=1.6,t='clara'),dict(id='ninos',p=pol(141).buffer(1),h=2.94,f=2.45,t='clara')]
AG=unary_union([q['p'] for q in PIS]+[canal]); POOL=unary_union([q['p'] for q in PIS]); ED=unary_union([HP,PU])
# --- caminos
pea,rod=[],[]
for o in O:
    if o['k']=='highway' and len(o['p'])>1: (rod if o['v'] in('service','residential','tertiary','secondary') else pea).append(LineString(o['p']))
ambito=Polygon([(-420,60),(-395,-60),(-350,-140),(-210,-140),(-20,-108),(216,-95),(214,300),(-140,330),(-330,330),(-420,230)])
bordes=unary_union([q['p'].buffer(7.5,join_style=2) for q in PIS if q['id'] not in('ninos',)]+[PIS[-1]['p'].buffer(4)]+[box(66,163.5,154,181.5)])
cam=unary_union([l.buffer(1.5) for l in pea]); carr=unary_union([l.buffer(3.2) for l in rod]).intersection(ambito)
ent=unary_union([p.buffer(2.2,join_style=2) for p in PUB.values()])
playa_cam=unary_union([LineString(c).buffer(1.3) for c in([(153,173),(176,173),(198,176),(214,176)],[(176,173),(182,205),(190,238)],[(178,95),(196,100),(214,104)],[(196,20),(214,20)],[(182,205),(182,60),(182,-40)])])
losa=unary_union([bordes,cam,ent,playa_cam]).intersection(ambito).difference(unary_union([ED,AG,carr,POOL.buffer(.42,join_style=2)])).buffer(-.05).buffer(.05)
canal_borde=canal.buffer(.55).difference(canal)
jardin=ambito.difference(unary_union([losa,ED,AG,carr,canal_borde]))
polis=lambda g:[p for p in(g.geoms if hasattr(g,'geoms') else [g]) if p.geom_type=='Polygon' and p.area>.4]
S=lambda g,s=.08:[dict(e=[(round(x,2),round(y,2)) for x,y in p.simplify(s).exterior.coords[:-1]],i=[[(round(x,2),round(y,2)) for x,y in r.coords[:-1]] for r in p.simplify(s).interiors if Polygon(r).area>.3]) for p in polis(g)]
import shapely
def T(g,s=.08):
    V=[];F=[];D={}
    for p in polis(g):
        q=p.simplify(s)
        for t in shapely.constrained_delaunay_triangles(q).geoms:
            f=[]
            for a in list(shapely.geometry.polygon.orient(t).exterior.coords)[:3]:
                k=(round(a[0],2),round(a[1],2)); 
                if k not in D: D[k]=len(V); V.append(k)
                f.append(D[k])
            if len(set(f))==3: F.append(f)
    return dict(v=V,f=F)
# --- colocacion de cosas
I={}; OC=[]                                   # OC: circulos ocupados
def pon(n,x,y,g=0,e=1.0,z=SUELO): I.setdefault(n,[]).append([round(x,2),round(y,2),round(z,2),round(g,3),round(e,3)])
def libre(x,y,r): return all((x-a)**2+(y-b)**2>(r+c)**2 for a,b,c in OC)
def ocupa(x,y,r): OC.append((x,y,r))
G=math.radians
# piscina larga: igual que en las fotos: dos filas de tumbonas y sombrillas por lado, washingtonias en linea y seto detras
for lado in(-1,1):
    y0=172.5+lado*5.1; x=80
    for k in range(11):
        cx=80+k*6.0
        for f,dy in((0,3.2),):
            for dx in(-.85,.85): pon('tumbona_toalla' if R.random()<.35 else 'tumbona',cx+dx,y0+lado*dy,(0 if lado>0 else math.pi)+R.uniform(-.05,.05)); ocupa(cx+dx,y0+lado*dy,1)
            pon('sombrilla',cx,y0+lado*(dy+.55),R.uniform(-.08,.08),1,SUELO+.03); pon('mesita',cx,y0+lado*(dy-.35),0,1,SUELO+.03)
    for k in range(12):
        cx=77+k*6.0; cy=y0+lado*6.0; pon(R.choice(['washi_a','washi_b','washi_c','washi_a']),cx+R.uniform(-.3,.3),cy,R.uniform(0,6.28),R.uniform(.88,1.12)); ocupa(cx,cy,.9)
    for k in range(76): pon('seto',74.5+k,y0+lado*7.6,R.choice([0,math.pi]),1,SUELO)
    for k in range(60): pon(R.choice(['graminea','graminea','lirio','verde_a']),74+R.uniform(0,78),y0+lado*R.uniform(8.6,9.9),R.uniform(0,6.28),R.uniform(.7,1.15))
pon('pasamanos_piscina',84,176.6,0,1,SUELO-.35)
# resto de piscinas: tumbonas mirando al agua siguiendo el borde
for q in PIS[1:5]:
    b=q['p'].buffer(3.1,join_style=1).exterior; n=int(b.length/4.6)
    for k in range(n):
        s=k*b.length/n; p=b.interpolate(s); p2=b.interpolate(s+.3); a=math.atan2(p2.y-p.y,p2.x-p.x); 
        if ED.buffer(1.6).contains(p) or canal.buffer(2).contains(p) or not ambito.contains(p) or (AG.distance(p)<2.2): continue
        c=q['p'].exterior.interpolate(q['p'].exterior.project(p)); g=math.atan2(c.y-p.y,c.x-p.x)+math.pi/2
        if R.random()<.1: continue
        for dx in(-.8,.8): pon('tumbona_toalla' if R.random()<.3 else 'tumbona',p.x+dx*math.cos(g),p.y+dx*math.sin(g),g)
        bx,by=p.x-(c.x-p.x)/3.1*.75,p.y-(c.y-p.y)/3.1*.75; pon('sombrilla',bx,by,g,1); pon('mesita',p.x,p.y,g); ocupa(p.x,p.y,1.9)
# camas balinesas y nidos en la principal y la sur
for x,y,g in((-150,58,.2),(-146,62,.3),(-136,58,0),(-171,96,1.2),(-176,72,1.5)): pon('cama_balinesa',x,y,g,1,2.9); ocupa(x,y,2)
for x,y,g in((118,-1,.4),(126,1,.4),(140,1,0)): pon('nido',x,y,g,1,2.9)
# palmeras y jardin al azar, sin pisar caminos ni edificios
J=prep(jardin.buffer(-.9)); edz=prep(ED.buffer(3.2)); minx,miny,maxx,maxy=jardin.bounds
def siembra(n,nombres,r,e=(.85,1.2),cerca=None,zona=None):
    k=t=0
    while k<n and t<n*40:
        t+=1; x,y=R.uniform(minx,maxx),R.uniform(miny,maxy); p=Point(x,y)
        if not J.contains(p) or edz.contains(p) or not libre(x,y,r): continue
        if cerca is not None and cerca.distance(p)>R.expovariate(1/9): continue
        pon(R.choice(nombres),x,y,R.uniform(0,6.28),R.uniform(*e)); ocupa(x,y,r); k+=1
    return k
siembra(170,['coco_a','coco_b','coco_c','real_a','real_a'],2.1,(.85,1.2),unary_union([POOL,canal]))
siembra(190,['washi_a','washi_b','real_a','coco_b','washi_c'],2.3)
jc=unary_union([losa,HP])
siembra(700,['verde_a','croton','duna_b','lirio','graminea'],.75,(.8,1.35),jc); siembra(420,['verde_a','croton','uva_playa','duna_a'],1.5,(.7,1.2))
# seto pegado a los edificios de habitaciones
for h in HAB:
    a=G(h['a']); ux,uy=math.cos(a),math.sin(a)
    for lado in(-1,1):
        for k in range(int(h['L'])):
            t=k-h['L']/2+.5; d=lado*(h['D']/2+3.4); x,y=h['c'][0]+ux*t-uy*d,h['c'][1]+uy*t+ux*d
            if jardin.buffer(-.25).contains(Point(x,y)): pon('seto',x,y,a,1)
# duna y playa
def alt(x,y):
    """Altura del terreno al este del hotel (playa, orilla y fondo). La misma formula esta en web/src/terreno.js"""
    n=math.sin(y*.071+1.3)*.5+math.sin(y*.163+x*.09)*.3+math.sin(x*.21-y*.043)*.2; L=[(196,3.0),(212,3.15+.35*n),(222,3.55+.5*n),(236,2.55+.35*n),(252,1.55+.12*n),(268,.75+.05*n),(280,.0),(292,-.55),(310,-1.05-.15*n),(335,-.95-.25*n),(370,-1.7),(450,-3.0),(650,-5.5),(1200,-9)]
    if x<=L[0][0]: return 3.0
    for (a,b),(c,d) in zip(L,L[1:]):
        if x<=c: t=(x-a)/(c-a); t=t*t*(3-2*t) if x<268 else t; return b+(d-b)*t
    return -9
pc=prep(playa_cam.buffer(1.4))
for n,nom,x0,x1,r,e in((230,['duna_a','duna_b','uva_playa','duna_a'],207,234,1.0,(.7,1.35)),(330,['graminea','duna_b'],205,240,.5,(.6,1.0)),(26,['coco_a','coco_c','coco_b'],206,232,2.2,(.85,1.15))):
    k=t=0
    while k<n and t<9000:
        t+=1; x,y=R.triangular(x0,x1,x0+7),R.uniform(-125,320)
        if pc.contains(Point(x,y)) or not libre(x,y,r*.6) or math.sin(y*.09)+math.sin(y*.037+2)<R.uniform(-2.2,.6)-1*(x<214): continue
        pon(R.choice(nom),x,y,R.uniform(0,6.28),R.uniform(*e),alt(x,y)-.05); ocupa(x,y,r); k+=1
for fila,x in enumerate((243.5,250.5)):
    for k in range(38):
        y=-75+k*8.2+fila*4
        if R.random()<.15 or abs(y-176)<3: continue
        z=alt(x,y)
        for d in(-.85,.85): pon('tumbona_toalla' if R.random()<.3 else 'tumbona',x+R.uniform(-.15,.15),y+d,math.pi/2+R.uniform(-.08,.08),1,alt(x,y+d)-.02)
        pon('sombrilla',x-.7,y,R.uniform(-.1,.1),1,z-.03); pon('mesita',x+.3,y,0,1,z-.02)
for n in list(I):
    if n in('washi_a','washi_b','washi_c','coco_a','coco_b','coco_c','real_a'): print(n,len(I[n]))
json.dump(dict(tri=dict(losa=T(losa),jardin=T(jardin),carr=T(carr),canal=T(canal,.2),canal_borde=T(canal_borde,.1),pis=[T(q['p']) for q in PIS],bordes=[T(q['p'].buffer(.42,join_style=2).difference(q['p'])) for q in PIS],pub={str(k):T(p.simplify(.5)) for k,p in PUB.items()},techo={str(k):T(p.simplify(.6).buffer(1.5,join_style=2)) for k,p in PUB.items()}),techo={str(k):S(p.simplify(.6).buffer(1.5,join_style=2)) for k,p in PUB.items()},borde=[S(q['p'].buffer(.42,join_style=2)) for q in PIS],losa=S(losa),jardin=S(jardin),carr=S(carr),canal=S(canal,.2),canal_borde=S(canal_borde,.1),pis=[dict(id=q['id'],h=q['h'],f=q['f'],t=q['t'],p=S(q['p'])) for q in PIS],hab=[{k:v for k,v in h.items() if k!='p'} for h in HAB],pub={str(k):S(p) for k,p in PUB.items()},vecino=[S(pol(i)) for i in OTR]),open(RZ+'/_obra/plano.json','w'))
json.dump(dict(inst=I,agua=[dict(id=q['id'],h=q['h'],f=q['f'],t=q['t'],p=S(q['p'],.15)) for q in PIS]+[dict(id='canal',h=2.35,f=.6,t='canal',p=S(canal,.3))]),open(RZ+'/_obra/hotel_base.json','w'))
print({k:len(v) for k,v in I.items()}); print('losa',len(polis(losa)),round(losa.area),'jardin',len(polis(jardin)),round(jardin.area))
from PIL import Image,ImageDraw
k=1.75; im=Image.new('RGB',(1300,860),(214,196,150)); d=ImageDraw.Draw(im); Q=lambda p:((p[0]+425)*k,(335-p[1])*k)
for g,c in((jardin,(120,165,90)),(losa,(232,214,184)),(carr,(120,120,120)),(canal,(60,130,110)),(POOL,(50,190,225)),(HP,(245,245,240)),(PU,(215,160,130))):
    for p in polis(g):
        d.polygon([Q(q) for q in p.exterior.coords],fill=c)
        for r in p.interiors: d.polygon([Q(q) for q in r.coords],fill=(120,165,90) if g is not jardin else (232,214,184))
for n,L in I.items():
    c=(20,80,20) if n[:4] in('wash','coco','real') else (240,240,255) if n=='sombrilla' else None
    if c:
        for x,y,*_ in L: a,b=Q((x,y)); d.ellipse((a-3,b-3,a+3,b+3),fill=c)
im.save(RZ+'/_capturas/plano-hecho.png')
