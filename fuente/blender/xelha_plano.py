"""Planta de la zona xelha (contorno simplificado de osm/xelha.json a escala 0,6).  py -X utf8 blender/xelha_plano.py  ->  _obra/xelha_plano.json y .npz
Metros locales: x este, y norte, origen en la caleta."""
import json,math,os,random,sys
import numpy as np, shapely
from shapely.geometry import Polygon,LineString,Point,box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
RZ=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'); os.makedirs(RZ+'/_obra',exist_ok=True)
R=random.Random(5)
# --- agua: orilla real (puntos de OSM) mas el mar abierto del sureste
CALETA=[(-90,102),(-72,108),(-36,102),(-18,87),(6,81),(30,71),(48,83),(60,75),(59,33),(84,-15),(89,-45)]
MAR=[(104,-56),(124,-60),(146,-76),(176,-72),(214,-50),(260,10),(300,90),(420,260),(700,500),(1500,800),(1500,-1500),(-420,-1500),(-130,-420),(-45,-240),(-5,-170),(22,-135),(48,-100)]
SUR=[(45,-66),(12,-78),(-12,-63),(-21,-39),(-9,-21),(-24,-15),(-21,24),(-48,24),(-66,-6),(-75,18),(-72,42),(-102,48),(-126,36),(-129,60),(-96,78)]
caleta=Polygon(CALETA+MAR+SUR).buffer(0)
# --- rio: eje y ancho
RIO=[(-112,54,15),(-124,57,13),(-138,61,12),(-158,56,10),(-175,40,11),(-177,14,8.5),(-188,-8,10),(-210,-22,9),(-234,-20,11),(-250,-5,10),(-264,-1,13)]
def eje_rio(paso=1.0):
    P=[np.array(p,float) for p in RIO]; out=[]
    for i in range(len(P)-1):
        a=P[max(i-1,0)];b=P[i];c=P[i+1];d=P[min(i+2,len(P)-1)]
        n=max(2,int(np.linalg.norm((c-b)[:2])/paso))
        for k in range(n):
            t=k/n; q=.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t**3); out.append(q)
    out.append(P[-1]); return out
E=eje_rio()
rio=unary_union([LineString([E[i][:2],E[i+1][:2]]).buffer((E[i][2]+E[i+1][2])/4,quad_segs=6) for i in range(len(E)-1)]+[Point(-266,0).buffer(9)])
agua=unary_union([caleta,rio]).buffer(2.5).buffer(-2.5).simplify(.3)
# orilla irregular
def onda(x,y): return (math.sin(x*.23+y*.11)*.45+math.sin(y*.31-x*.17+2)*.35+math.sin(x*.71+y*.53+1)*.2+math.sin(y*1.3-x*.9)*.1)
def rugosa(ring,paso=.8):
    L=ring.length
    cerca=L>0
    d=0;pts=[]
    while d<L:
        p=ring.interpolate(d); x,y=p.x,p.y; lejos=max(abs(x+60)-260,abs(y)-200,0)
        a=ring.interpolate((d-.5)%L); b=ring.interpolate((d+.5)%L); tx,ty=b.x-a.x,b.y-a.y; l=math.hypot(tx,ty) or 1
        k=onda(x,y)*(.6 if rio.buffer(1).contains(p) and not caleta.contains(p) else 1.3)
        pts.append((x+ty/l*k,y-tx/l*k)); d+=paso if lejos<20 else 12
    return pts
agua=orient(agua if agua.geom_type=='Polygon' else max(agua.geoms,key=lambda g:g.area),1.0)
ext=rugosa(agua.exterior); islas=[rugosa(r) for r in agua.interiors if Polygon(r).area>15]
W=Polygon(ext,islas).buffer(0)
W=orient(W if W.geom_type=='Polygon' else max(W.geoms,key=lambda g:g.area),1.0)
CORE=(-288,-144,176,176)
# --- playas (centro y radio)
PLAYAS=[(14,79,15),(-3,-76,12),(-102,82,13),(-20,4,11),(-268,9,9),(-120,38,6)]
def playa(x,y):
    b=0
    for px,py,r in PLAYAS:
        d=math.hypot(x-px,y-py); b=max(b,min(1,max(0,(r+4-d)/6)))
    return b
# --- rejillas: distancia con signo (positiva en tierra)
def sdf(P):
    pts=shapely.points(P[:,0],P[:,1]); d=shapely.distance(W.boundary,pts); dentro=shapely.contains(W,pts); return np.where(dentro,-d,d)
def rej(x0,y0,x1,y1,p):
    xs=np.arange(x0,x1+p/2,p); ys=np.arange(y0,y1+p/2,p); X,Y=np.meshgrid(xs,ys); P=np.stack([X.ravel(),Y.ravel()],1); return xs,ys,sdf(P).reshape(len(ys),len(xs))
shapely.prepare(W); shapely.prepare(W.boundary)
xs,ys,S=rej(*CORE,2.0)
B=np.array([[playa(x,y) for x in xs] for y in ys])
xo,yo,So=rej(-800,-800,800,800,16.0)
np.savez_compressed(RZ+'/_obra/xelha_plano.npz',xs=xs,ys=ys,S=S,B=B,xo=xo,yo=yo,So=So)
# --- orilla (con normal hacia tierra) y si es de roca
orillas=[]
for r in [W.exterior]+list(W.interiors):
    L=r.length; d=0; act=[]
    while d<L:
        p=r.interpolate(d); x,y=p.x,p.y
        dentro_core=CORE[0]+4<x<CORE[2]-4 and CORE[1]+4<y<CORE[3]-4
        if dentro_core and playa(x,y)<.45:
            a=r.interpolate((d-.9)%L); b=r.interpolate((d+.9)%L); tx,ty=b.x-a.x,b.y-a.y; l=math.hypot(tx,ty) or 1
            act.append((round(x,3),round(y,3),round(ty/l,3),round(-tx/l,3)))
        else:
            if len(act)>2: orillas.append(act)
            act=[]
        d+=.75
    if len(act)>2: orillas.append(act)
Wg=W.buffer(.45).simplify(.35)
anillo=lambda r:[(round(x,2),round(y,2)) for x,y in r.coords[:-1]]
agua_p=[dict(e=anillo(g.exterior),i=[anillo(r) for r in g.interiors if Polygon(r).area>8]) for g in (Wg.geoms if hasattr(Wg,'geoms') else [Wg])]
json.dump(dict(agua=agua_p,orillas=orillas,rio=[[round(float(v),2) for v in e] for e in E],playas=PLAYAS,core=CORE),open(RZ+'/_obra/xelha_plano.json','w'))
print('orilla',sum(len(o) for o in orillas),'puntos en',len(orillas),'tramos; agua',sum(len(a['e']) for a in agua_p))
if '--png' in sys.argv:
    from PIL import Image,ImageDraw
    k=3; im=Image.new('RGB',(int(470*k),int(320*k)),(90,140,70)); D=ImageDraw.Draw(im); Q=lambda p:((p[0]+290)*k,(175-p[1])*k)
    D.polygon([Q(p) for p in W.exterior.coords],fill=(60,180,200))
    for r in W.interiors: D.polygon([Q(p) for p in r.coords],fill=(90,140,70))
    for px,py,r in PLAYAS: D.ellipse((*Q((px-r,py+r)),*Q((px+r,py-r))),outline=(250,230,160),width=2)
    for g in range(-250,151,50): D.text(Q((g,172)),str(g),fill=(0,0,0))
    for g in range(-100,151,50): D.text(Q((-288,g)),str(g),fill=(0,0,0))
    if os.path.exists(RZ+'/_obra/xelha_dibujo.json'):
        J=json.load(open(RZ+'/_obra/xelha_dibujo.json'))
        for l in J['caminos']: D.line([Q(p) for p in l],fill=(250,250,230),width=4)
        for x,y,n in J['cosas']: D.ellipse((*Q((x-1.5,y+1.5)),*Q((x+1.5,y-1.5))),fill=(200,40,40)); D.text(Q((x+2,y)),n,fill=(0,0,0))
    im.save(RZ+'/_capturas/xelha-plano.png')
