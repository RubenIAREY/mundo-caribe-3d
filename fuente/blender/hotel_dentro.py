# Interiores y remates del hotel. Se ejecuta dentro de hotel.py (usa sus funciones y variables).
R2=random.Random(77); LUCES=[]; INTER=[]; ASI=[]; PUESTOS=[]; PUERTAS=[]; SITIOS=[]
class Marco:
    """Sistema local de una sala: origen en una esquina, x a lo ancho, y a lo largo."""
    def __init__(s,ox,oy,g,z=Z+.05): s.M=Matrix.Translation((ox,oy,z))@Matrix.Rotation(g,4,'Z'); s.g=g; s.z=z
    def w(s,x,y,z=0): return s.M@Vector((x,y,z))
    def pon(s,n,x,y,g=0,z=0,e=1): p=s.w(x,y,z); pon(n,p.x,p.y,p.z,s.g+g,e)
    def luz(s,x,y,z,w,c=(1,.72,.42),r=.1): p=s.w(x,y,z); LUCES.append([round(p.x,2),round(p.y,2),round(p.z,2),*c,w,r])
    def asi(s,x,y,g,t='sentado',z=0): p=s.w(x,y,z); ASI.append([round(p.x,2),round(p.y,2),round(p.z,2),round(s.g+g,3),t])
    def gen(s,x,y,g,t='quieto',z=0): p=s.w(x,y,z); PUESTOS.append([round(p.x,2),round(p.y,2),round(p.z,2),round(s.g+g,3),t])
def pared(m,F,a,b,h,g,fuera,dentro,huecos=(),zoc='marmol_negro'):
    """Pared de a hasta b (en el marco F), grosor g hacia dentro (izquierda). huecos: (x0,x1,z0,z1,'vidrio'|'paso')."""
    a,b=Vector((*a,0)),Vector((*b,0)); L=(b-a).length; M=F.M@Matrix.Translation(a)@Matrix.Rotation(math.atan2(b.y-a.y,b.x-a.x),4,'Z'); H=sorted(huecos); x=0
    def trozo(x0,x1,z0,z1):
        if x1-x0<.01 or z1-z0<.01: return
        m.caja((x0,0,z0),(x1,g*.5,z1),fuera,M,quita='+y'); m.caja((x0,g*.5,z0),(x1,g,z1),dentro,M,quita='-y'); col.caja((x0,0,z0),(x1,g,z1),'blanco',M)
        if z0<=0 and zoc: m.caja((x0,g,0),(x1,g+.015,.12),zoc,M,quita='-y-z')
    for x0,x1,z0,z1,t in H:
        trozo(x,x0,0,h); trozo(x0,x1,0,z0); trozo(x0,x1,z1,h); x=x1
        for c,d in(((x0,-.02,z0),(x0+.09,g+.02,z1)),((x1-.09,-.02,z0),(x1,g+.02,z1)),((x0,-.02,z1-.09),(x1,g+.02,z1))): m.caja(c,d,'metal_negro' if t=='vidrio' else 'madera_oscura',M)
        if t=='vidrio':
            n=max(1,round((x1-x0)/1.9))
            for i in range(1,n): q=x0+(x1-x0)*i/n; m.caja((q-.03,g*.3,z0),(q+.03,g*.7,z1),'metal_negro',M)
            if z1-z0>3.2: m.caja((x0,g*.3,z0+2.5),(x1,g*.7,z0+2.56),'metal_negro',M)
            m.cara([M@Vector(p) for p in((x0,g*.5,z0),(x1,g*.5,z0),(x1,g*.5,z1),(x0,g*.5,z1))],'vidrio'); col.caja((x0,g*.4,z0),(x1,g*.6,z1),'blanco',M)
    trozo(x,L,0,h)
def techo_listones(m,F,x0,y0,x1,y1,z,paso=.34,alto=.16,mt='madera_oscura'):
    n=int((x1-x0)/paso)
    for i in range(n+1): x=x0+i*paso; m.caja((x-.035,y0,z-alto),(x+.035,y1,z),mt,F.M,quita='+z')
def columna(m,F,x,y,h,r=.38,mt='marmol_claro'):
    m.caja((x-r,y-r,0),(x+r,y+r,h),mt,F.M,.03); m.caja((x-r-.03,y-r-.03,0),(x+r+.03,y+r+.03,.14),'marmol_negro',F.M,.01); col.caja((x-r,y-r,0),(x+r,y+r,h),'blanco',F.M)
def alfombra(m,F,x,y,a,b,c1,c2):
    m.caja((x-a/2,y-b/2,0),(x+a/2,y+b/2,.018),c1,F.M); m.caja((x-a/2+.18,y-b/2+.18,.018),(x+a/2-.18,y+b/2-.18,.022),c2,F.M,quita='-z')
def planta(F,x,y,n='verde_a',e=1.25): F.pon('maceta_grande',x,y,R2.uniform(-.1,.1)); F.pon(n,x,y,R2.uniform(0,6),.62,e)
def racimo(F,x,y,z,w=60): F.pon('racimo_bombillas',x,y,R2.uniform(0,6),z); F.luz(x,y,z-.25,w,r=.25)
def estar(m,F,x,y,g=0,tipo=0):
    """Grupo de sofas: alfombra, sofa, dos butacas y mesa."""
    G=Marco(0,0,0); G.M=F.M@Matrix.Translation((x,y,0))@Matrix.Rotation(g,4,'Z'); G.g=F.g+g
    alfombra(m,G,0,0,4.6,3.8,'tela_gris','lona'); G.pon('sofa_curvo' if tipo==1 else 'sofa_recto',0,1.35,0); G.pon('butaca_azul' if tipo!=2 else 'sillon_coral',-1.55,-.55,math.pi*.80+math.pi*1.95); G.pon('butaca_azul' if tipo!=2 else 'sillon_coral',1.55,-.55,-math.pi*.75+math.pi*.0+math.pi*.0); G.pon('mesa_centro',0,.05,R2.uniform(-.1,.1)); G.asi(-.5,1.25,0); G.asi(.6,1.25,0)
# ---------------------------------------------------------------- VESTIBULO (edificio 115, ala oeste)
g=math.atan2(.381,.925); F=Marco(-144.8,-113.7,g); m=Malla('vestibulo'); AN,LA=29.3,54.0; HT=6.55
pared(m,F,(29.3,0),(29.3,54),HT,.4,'caliza','pared_int',[(14,20,.0,3.6,'vidrio'),(22,24.6,0,5.2,'vidrio'),(26,34,0,4.6,'paso'),(35.4,38,0,5.2,'vidrio'),(40,46,0,3.6,'vidrio')])
pared(m,F,(29.3,54),(0,54),HT,.4,'caliza','pared_int',[(4,12,0,3.6,'vidrio'),(16,25,0,3.6,'vidrio')])
pared(m,F,(0,54),(0,0),HT,.4,'caliza','pared_int',[(9,14,0,3.6,'vidrio'),(16,19,0,5.2,'vidrio'),(20.5,28.5,0,4.6,'paso'),(30,33,0,5.2,'vidrio'),(35,39,0,3.6,'vidrio')])
pared(m,F,(0,0),(29.3,0),HT,.4,'caliza','pared_int')
pared(m,F,(.4,12.0),(28.9,12.0),HT,.3,'pared_int','madera_oscura',[(1.2,2.6,0,2.4,'paso'),(25.9,27.3,0,2.4,'paso')])      # tras recepcion
m.caja((.4,.4,0),(28.9,53.6,.012),'marmol_claro',F.M,quita='-z-x+x-y+y'); 
for x in(6.5,22.8):
    m.caja((x-.12,12.4,.012),(x+.12,53.4,.016),'marmol_negro',F.M,quita='-z')
techo_listones(m,F,.6,12.4,28.8,53.5,HT-.12); m.caja((.4,12.3,HT-.05),(28.9,53.6,HT),'pared_int',F.M)
for y in(18.5,25.5,35.0,42.5,49.0):
    for x in(6.5,22.8): columna(m,F,x,y,HT,.36)
    m.caja((.4,y-.18,HT-.55),(28.9,y+.18,HT-.1),'madera',F.M,.02)
for y in(14.6,22,29,38.8,46,51.6):
    for x in(3.4,10,14.65,19.3,26): m.caja((x-.09,y-.09,HT-.31),(x+.09,y+.09,HT-.20),'foco',F.M,.01); F.luz(x,y,HT-.6,70,(1,.80,.56),.12)
# recepcion
m.caja((8,12.32,0),(21.3,12.5,5.0),'piedra_marron',F.M); m.caja((7.7,12.30,5.0),(21.6,12.62,5.12),'laton',F.M,.01)
for i in range(7): m.caja((9.0+i*1.85,12.5,1.5),(9.0+i*1.85+.05,12.56,4.6),'luz_calida',F.M)
for x0 in(8.4,13.1,17.8):
    m.caja((x0,14.6,0),(x0+3.6,15.25,1.08),'madera',F.M,.02); m.caja((x0-.08,14.45,1.08),(x0+3.68,15.4,1.14),'marmol_negro',F.M,.012); m.caja((x0,15.25,.02),(x0+3.6,15.28,.07),'luz_calida',F.M); col.caja((x0-.05,14.45,0),(x0+3.65,15.4,1.14),'blanco',F.M)
    for k in(1.0,2.6): m.caja((x0+k-.28,14.62,1.16),(x0+k+.28,14.66,1.50),'metal_negro',F.M,.01); m.caja((x0+k-.05,14.64,1.14),(x0+k+.05,14.78,1.2),'metal_negro',F.M)
    F.luz(x0+1.8,15.6,2.9,55); F.pon('lampara_campana',x0+.9,15,0,2.5); F.pon('lampara_campana',x0+2.7,15,0,2.5); F.gen(x0+1.8,13.9,math.pi,'quieto')
F.luz(14.6,13.1,3.4,90)
# estares, plantas y lamparas
for x,y,gi,t in((14.65,22.2,0,1),(11.0,30,math.pi/2,0),(18.3,30,-math.pi/2,2),(14.65,38.6,math.pi,0),(3.4,41.5,-math.pi/2,2),(26,42.8,math.pi/2,1)): estar(m,F,x,y,gi,t)
for x,y in((14.65,30),(14.65,22.2),(14.65,38.6)):
    for a in range(5): b=a*1.257; racimo(F,x+math.cos(b)*1.0,y+math.sin(b)*1.0,3.6+.35*(a%3),38)
for x in(3.2,26.0):
    for y in(21.5,38.8,46): racimo(F,x,y,3.7,55)
for x,y,n,e in((1.3,19.8,'real_a',.42),(1.3,33.8,'real_a',.45),(28.1,24.6,'coco_c',.55),(28.1,35.6,'coco_c',.52),(6.5,27.2,'lirio',1.6),(22.8,33.2,'lirio',1.6),(8,20,'verde_a',1.3),(21.4,20,'verde_a',1.3),(1.2,52.6,'verde_a',1.5),(28.2,52.6,'verde_a',1.5),(1.2,14,'verde_a',1.4),(28.1,14,'verde_a',1.4)): planta(F,x,y,n,e)
# bar del vestibulo, al fondo
m.caja((9,51.9,0),(20.4,52.0,4.2),'madera_oscura',F.M)
for i in range(4): F.pon('barra_bar_botellas',10.6+i*2.7,51.55,math.pi*0,0)
m.caja((8.6,48.7,0),(20.8,49.3,1.05),'piedra_marron',F.M,.02); m.caja((8.5,48.5,1.05),(20.9,49.45,1.11),'marmol_negro',F.M,.012); m.caja((8.7,48.62,.98),(20.7,48.66,1.03),'luz_calida',F.M); col.caja((8.5,48.5,0),(20.9,49.45,1.11),'blanco',F.M)
for i in range(9): F.pon('taburete_bar',9.5+i*1.28,48.0,math.pi+R2.uniform(-.3,.3)); F.asi(9.5+i*1.28,48.0,math.pi,'sentado',.25)
for i in range(5): F.pon('lampara_campana',9.9+i*2.4,49,0,2.35); F.luz(9.9+i*2.4,49,2.2,32)
F.gen(13,50.4,0,'quieto'); F.gen(17,50.4,0,'quieto'); F.gen(12.1,47.6,math.pi,'quieto')
OB.append(m.objeto()); p=F.w(14.65,32,0)
xs=[F.w(a,b).x for a in(0,29.3) for b in(0,54)]; 
INTER.append(dict(n='vestibulo',marco=1,caja=[min(xs),min(F.w(a,b).y for a in(0,29.3) for b in(0,54)),Z+.1,max(xs),max(F.w(a,b).y for a in(0,29.3) for b in(0,54)),Z+HT-.2],paso=.9)); SITIOS.append([round(p.x,1),round(p.y,1),Z,'Vestíbulo',22]); VEST=F
# entrada: marquesina en la fachada de la carretera y al jardin
m=Malla('marquesina')
for lado,(x0,x1) in(('o',(-9,-.2)),('e',(29.5,36))):
    m.caja((x0,24,5.0),(x1,35.5,5.4),'blanco',F.M,.03); techo_listones(m,F,x0+.2,24.2,x1-.2,35.3,5.0,.4,.12)
    for y in(25,34.5): 
        xx=x0+.6 if lado=='o' else x1-.6; columna(m,F,xx,y,5.0,.3,'piedra_marron')
    F.luz((x0+x1)/2,30,4.6,120)
OB.append(m.objeto())
# resto del edificio: ala este, caja sencilla
esq=[F.w(29.3,12.4)[:2],F.w(29.3,.4)[:2]]; r=P['pub']['115'][0]['e']; ALA=[r[5]]+r[6:17]+[list(F.w(29.35,.1)[:2])]
# ---------------------------------------------------------------- BUFE (edificio 187)
g=math.atan2(-.1706,.985); F=Marco(-19.6,66.7,g); m=Malla('bufe'); HT=6.55
pared(m,F,(34,0),(34,55),HT,.35,'caliza','pared_int',[(1.5+i*7.6,1.5+i*7.6+6.4,.0,4.4,'vidrio') for i in range(7)])
pared(m,F,(34,55),(0,55),HT,.35,'caliza','pared_int',[(4,11,0,3.6,'vidrio'),(23,30,0,3.6,'vidrio')])
pared(m,F,(0,55),(0,0),HT,.35,'caliza','pared_int',[(3,9,0,3.6,'vidrio'),(12,18,0,3.6,'vidrio'),(24.5,30.5,0,3.4,'paso'),(36,42,0,3.6,'vidrio'),(46,52,0,3.6,'vidrio')])
pared(m,F,(0,0),(34,0),HT,.35,'caliza','pared_int',[(4,10,0,3.6,'vidrio'),(14.5,19.5,0,3.4,'paso'),(24,30,0,3.6,'vidrio')])
m.caja((.35,.35,0),(33.65,54.65,.012),'losa',F.M,quita='-z-x+x-y+y'); m.caja((9.5,8,.012),(24.5,47,.016),'madera',F.M,quita='-z'); techo_listones(m,F,.6,.6,33.4,54.4,HT-.12,.42); m.caja((.35,.35,HT-.05),(33.65,54.65,HT),'techo_int',F.M)
for y in(8,17.5,27.5,37.5,47):
    for x in(8.6,25.4): columna(m,F,x,y,HT,.32,'madera')
for y in(13,20.5,34.5,42):
    F.pon('bufe_isla',14.6,y,math.pi/2); F.pon('bufe_isla',19.4,y,math.pi/2); m.caja((13.2,y-2.2,2.9),(20.8,y+2.2,3.05),'madera_oscura',F.M,.03)
    for x in(14.6,19.4):
        for d in(-1,0,1): F.pon('lampara_campana',x,y+d*1.15,0,2.02); F.luz(x,y+d*1.15,1.9,20)
m.caja((13.2,26.2,0),(20.8,28.8,1.0),'azulejo_claro',F.M,.02); m.caja((13.1,26.1,1.0),(20.9,28.9,1.06),'marmol_negro',F.M,.012); m.caja((15,26.9,1.06),(19,28.1,2.6),'acero',F.M,.02); col.caja((13.1,26.1,0),(20.9,28.9,2.6),'blanco',F.M); F.gen(14.2,27.5,math.pi/2,'quieto'); F.gen(17,29.6,math.pi,'quieto')
for y in(3.5,11,19,27.5,36,44,51.5):
    for x in(4.6,12,17,22,29.6): m.caja((x-.09,y-.09,HT-.31),(x+.09,y+.09,HT-.20),'foco',F.M,.01); F.luz(x,y,HT-.6,60,(1,.82,.60),.12)
k=0
for x in(3.0,6.2,28.0,31.2):
    for i in range(13):
        y=3.2+i*3.95; 
        if x<7 and 23.2<y<31.8 or (abs(x-4.6)<9 and y<0): continue
        k+=1; F.pon('mesa_puesta',x,y,R2.uniform(-.05,.05)); a0=0 if k%2 else math.pi/2
        for a in(a0,a0+math.pi)+(() if k%3 else (a0+math.pi/2,a0-math.pi/2)):
            d=.70+R2.uniform(-.04,.10); F.pon('silla_mimbre',x-math.sin(a)*-d*-1,y+math.cos(a)*d*1,a+R2.uniform(-.12,.12))
        if k%2: F.asi(x-math.sin(a0)*.70,y+math.cos(a0)*.70,a0)
        if i%2==0: F.pon('lampara_campana',x,y,0,2.4); F.luz(x,y,2.25,38)
        if k%5==0: F.gen(x-math.sin(a0+math.pi)*.70,y+math.cos(a0+math.pi)*.70,a0+math.pi,'sentado')
for x,y,n,e in((1.2,1.4,'verde_a',1.5),(32.8,1.4,'verde_a',1.5),(1.2,53.6,'coco_c',.5),(32.8,53.6,'coco_c',.5),(11,24,'lirio',1.7),(23,24,'lirio',1.7),(11,31,'lirio',1.7),(23,31,'lirio',1.7),(1.2,22.5,'verde_a',1.3),(1.2,32.5,'verde_a',1.3)): planta(F,x,y,n,e)
for y in(24,31): 
    for x in(12.4,21.6): racimo(F,x,y,3.4,45)
OB.append(m.objeto()); e=[F.w(a,b) for a in(0,34) for b in(0,55)]; INTER.append(dict(n='bufe',caja=[min(q.x for q in e),min(q.y for q in e),Z+.1,max(q.x for q in e),max(q.y for q in e),Z+HT-.2],paso=.9)); p=F.w(17,27,0); SITIOS.append([round(p.x,1),round(p.y,1),Z,'Bufé',24]); BUFE=F
# ---------------------------------------------------------------- HABITACION (planta baja del edificio norte de la piscina larga)
h=P['hab'][0]; a=math.radians(h['a']); nb=round(h['L']/B); KH=6; tH=(KH-(nb-1)/2)*B; MH=Matrix.Translation((*h['c'],Z))@Matrix.Rotation(a,4,'Z'); F=Marco(0,0,0); F.M=MH@Matrix.Translation((tH,-(h['D']/2-2),.02)); F.g=a; m=Malla('habitacion'); b=B/2; FO=10.6; HV=2.75
q=MH@Vector((tH,-(h['D']/2-2),0)); I_b=[k for k in I if k.startswith('bahia_b')]
for k in I_b: I[k]=[v for v in I[k] if math.dist(v[:2],q[:2])>1.0]
m.caja((-b,-2,A-.30),(b,.2,A),'blanco',F.M,quita='-x+x'); m.caja((-b-.11,-2,0),(-b+.11,.2,A-.30),'caliza',F.M); m.caja((-b+.11,0,0),(-1.75,.22,A-.3),'caliza',F.M); m.caja((2.0,0,0),(b-.11,.22,A-.3),'caliza',F.M); m.caja((-1.75,0,2.6),(2.0,.22,A-.3),'caliza',F.M)
for c,d in(((-1.75,.03,0),(-1.69,.19,2.6)),((1.94,.03,0),(2.0,.19,2.6)),((-1.75,.03,2.54),(2.0,.19,2.6)),((.1,.04,0),(.16,.1,2.54)),((.06,.12,0),(.12,.18,2.54)),((1.88,.12,0),(1.94,.18,2.54))): m.caja(c,d,'metal_negro',F.M)
m.cara([F.w(.1,.07,0),F.w(1.94,.07,0),F.w(1.94,.07,2.54),F.w(.1,.07,2.54)],'vidrio'); m.cara([F.w(.12,.15,0),F.w(1.94,.15,0),F.w(1.94,.15,2.54),F.w(.12,.15,2.54)],'vidrio'); col.caja((.06,0,0),(2.0,.2,2.6),'blanco',F.M)
m.caja((-b+.11,.0,-.01),(b-.11,6.4,.012),'madera_clara',F.M,quita='-z'); m.caja((-b+.11,6.4,-.01),(b-.11,FO,.013),'marmol_claro',F.M,quita='-z'); m.caja((-b+.11,.2,HV),(b-.11,FO,HV+.03),'techo_int',F.M)
for x0,x1,mt in((-b,-b+.11,'pared_int'),(b-.11,b,'pared_int')): m.caja((x0,.2,0),(x1,FO,HV),mt,F.M); col.caja((x0-.05,-2,0),(x1+.05,FO,HV),'blanco',F.M)
m.caja((-b,FO,0),(b,FO+.12,HV),'pared_int',F.M); col.caja((-b,FO,0),(b,FO+.2,HV),'blanco',F.M); m.caja((-.75,FO-.05,0),(.25,FO,2.15),'madera_oscura',F.M,.01); m.caja((-.82,FO-.06,0),(-.75,FO+.01,2.2),'metal_negro',F.M); m.caja((.25,FO-.06,0),(.32,FO+.01,2.2),'metal_negro',F.M); m.caja((-.70,FO-.1,1.0),(-.55,FO-.05,1.04),'laton',F.M)
m.caja((-b+.11,1.0,0),(-b+.17,4.9,2.4),'madera',F.M,.01)                    # panel tras la cama
for i in range(13): m.caja((-b+.17,1.1+i*.29,1.15),(-b+.20,1.14+i*.29,2.35),'madera_oscura',F.M)
F.pon('cama_doble',-b+.17+1.08,2.95,math.pi/2); F.pon('escritorio',b-.42,3.4,-math.pi/2); F.pon('butaca_azul',b-.75,1.35,-math.pi*.75); F.pon('silla_mimbre',b-1.05,3.4,math.pi/2+.2); alfombra(m,F,.3,2.9,1.5,2.6,'tela_gris','lona')
m.caja((-b+.11,6.3,0),(-.35,6.42,HV),'azulejo_claro',F.M); col.caja((-b+.11,6.3,0),(-.35,6.42,HV),'blanco',F.M); m.caja((-.45,6.28,0),(-.33,6.44,HV),'madera_oscura',F.M)
F.pon('banera',-b+1.2,7.05,0); F.pon('lavabo',b-.42,7.9,-math.pi/2); F.pon('inodoro',-b+.75,9.7,math.pi/2); F.pon('toallero',-b+.35,8.35,math.pi/2); m.caja((b-1.3,9.3,0),(b-1.26,FO,2.1),'vidrio',F.M); 
for s,(xa,an) in enumerate(((-2.0,.55),(1.55,.5))):
    V=[];C=[];U=[]
    for i in range(31): u=i/30; V+=[F.w(xa+an*u,.42+.06*math.sin(u*an*42),.03),F.w(xa+an*u,.42+.055*math.sin(u*an*42),HV-.02)]; U+=[(u*an*1.6,0),(u*an*1.6,3)]
    m.malla(V,[(2*i,2*i+2,2*i+3,2*i+1) for i in range(30)],'lona',U,True)
m.caja((-b+.14,.22,HV-.12),(b-.14,.6,HV),'techo_int',F.M)
for x,y,z,w in((-b+.45,1.35,.8,14),(-b+.45,4.55,.8,14),(.2,3,HV-.1,26),(.4,8.3,HV-.1,34),(0,5.8,HV-.1,16)): F.luz(x,y,z,w)
for x,y in((.2,3),(.4,8.3),(0,5.8),(.4,7.2)): m.tubo([F.w(x,y,HV-.004),F.w(x,y,HV-.012)],.05,'luz_calida',12)
OB.append(m.objeto()); e=[F.w(x,y) for x in(-b+.1,b-.1) for y in(.2,FO)]; INTER.append(dict(n='habitacion',caja=[min(q.x for q in e),min(q.y for q in e),Z+.06,max(q.x for q in e),max(q.y for q in e),Z+HV-.05],paso=.34)); p=F.w(0,3); SITIOS.append([round(p.x,1),round(p.y,1),Z,'Tu habitación',5]); HAB=F
F.asi(-b+1.25,2.9,math.pi/2,'tumbado',.62); F.asi(b-.78,1.35,-math.pi*.75)
# sendero de la habitacion a la piscina, abriendo los setos
lo2=Malla('suelo_sendero'); y0,y1=-14.5,-2.0; lo2.caja((-.9,y0,-.1),(.9,y1,.02),'losa',F.M,quita='-z'); lo2.caja((-b+.11,-2,-.1),(b-.11,.05,.016),'losa',F.M,quita='-z'); OB.append(lo2.objeto()); col.caja((-.9,y0,-.3),(.9,y1,.02),'blanco',F.M)
iM=F.M.inverted()
for k in('seto','croton','lirio','graminea','verde_a','tumbona','tumbona_toalla','sombrilla','mesita','washi_a','washi_b','washi_c'):
    if k in I: I[k]=[v for v in I[k] if not(abs((iM@Vector(v[:3])).x)<1.5 and y0-1.5<(iM@Vector(v[:3])).y<0)]
# ---------------------------------------------------------------- BAR DE LA PISCINA LARGA (122)
r=P['pub']['122'][0]['e']; e0,e1=Vector(r[0]),Vector(r[1]); cc=sum((Vector(q) for q in r),Vector((0,0)))/4; ex=(e1-e0) if (e1-e0).length>(Vector(r[2])-e1).length else Vector(r[2])-e1; g=math.atan2(ex.y,ex.x); g=g if abs(g)<math.pi/2 else g-math.pi; F=Marco(cc.x,cc.y,g); LX=max((Vector(q)-cc).dot(Vector((math.cos(g),math.sin(g)))) for q in r)-.8; LY=max((Vector(q)-cc).dot(Vector((-math.sin(g),math.cos(g)))) for q in r)-.8; m=Malla('bar_piscina'); HB=3.45
for x in(-LX,-LX/3,LX/3,LX):
    for y in(-LY,LY): columna(m,F,x,y,HB,.17,'madera_oscura')
techo_listones(m,F,-LX-.6,-LY-.6,LX+.6,LY+.6,HB,.3,.12,'madera')
bx,by=LX*.62,LY*.45
for x0,y0,x1,y1 in((-bx,-by-.55,bx,-by),(-bx,by,bx,by+.55),(-bx-.55,-by-.55,-bx,by+.55)): m.caja((x0,y0,0),(x1,y1,1.04),'azulejo_piscina',F.M,.015); m.caja((x0-.1,y0-.12,1.04),(x1+.1,y1+.12,1.11),'marmol_gris',F.M,.015); col.caja((x0-.1,y0-.12,0),(x1+.1,y1+.12,1.11),'blanco',F.M)
for i in range(3): F.pon('barra_bar_botellas',-bx*.6+i*2.5,0,0); col.caja((-bx*.6+i*2.5-1.2,-.2,0),(-bx*.6+i*2.5+1.2,.2,2),'blanco',F.M)
n=int(bx*2/1.15)
for i in range(n):
    x=-bx+.6+i*(2*bx-1.2)/(n-1)
    for s in(-1,1): F.pon('taburete_bar',x,s*(by+1.05),0 if s<0 else math.pi); F.asi(x,s*(by+1.05),math.pi if s<0 else 0,'sentado',.25)
    if i%2==0: F.pon('lampara_campana',x,-by-.3,0,2.3); F.luz(x,-by-.3,2.15,26); F.pon('lampara_campana',x,by+.3,0,2.3); F.luz(x,by+.3,2.15,26)
F.gen(0,-by+.55,0,'quieto'); F.gen(-2,by-.5,math.pi,'quieto'); F.gen(2.4,-by-1.7,.4,'bailar'); F.gen(3.6,-by-2.2,1.9,'bailar'); OB.append(m.objeto()); SITIOS.append([round(cc.x,1),round(cc.y,1),Z,'Bar de la piscina',11])
# ---------------------------------------------------------------- EMBARCADEROS del canal y de la playa
m=Malla('embarcaderos'); 
def nudo(p):
    """Punto de la orilla del canal mas cercano a p y direccion hacia el agua."""
    me_=None
    for q in P['canal']:
        for rr in [q['e']]+q['i']:
            for i in range(len(rr)):
                a_,b_=Vector(rr[i]),Vector(rr[(i+1)%len(rr)]); d=b_-a_; t=max(0,min(1,(p-a_).dot(d)/max(1e-6,d.length_squared))); c=a_+d*t; k=(c-p).length
                if me_ is None or k<me_[0]: me_=(k,c,d.normalized())
    return me_[1],me_[2]
EMB=[]
for nm,pp in(('Embarcadero del vestíbulo',VEST.w(29.3+20,30)),('Embarcadero del bufé',BUFE.w(36,27)),('Embarcadero de las piscinas',Vector((58,150,0)))):
    c,t=nudo(Vector(pp[:2])); nn=Vector((-t.y,t.x)); s=1
    dentro=lambda q:any(sum(((r_[i][1]>q.y)!=(r_[i-1][1]>q.y)) and q.x<(r_[i-1][0]-r_[i][0])*(q.y-r_[i][1])/(r_[i-1][1]-r_[i][1])+r_[i][0] for i in range(len(r_)))%2 for z_ in P['canal'] for r_ in [z_['e']]) and not any(sum(((r_[i][1]>q.y)!=(r_[i-1][1]>q.y)) and q.x<(r_[i-1][0]-r_[i][0])*(q.y-r_[i][1])/(r_[i-1][1]-r_[i][1])+r_[i][0] for i in range(len(r_)))%2 for z_ in P['canal'] for r_ in z_['i'])
    if not dentro(c+nn*2): nn=-nn
    G=Marco(c.x,c.y,math.atan2(-nn.x,nn.y),2.98)
    for i in range(26): m.caja((-1.3,-2.2+i*.24,-.05),(1.3,-2.2+i*.24+.225,0),'tarima',G.M,quita='-z')
    for x in(-1.2,1.2):
        m.caja((x-.06,-2.2,-.25),(x+.06,4.0,-.05),'madera_oscura',G.M)
        for y in(.8,2.3,3.9): m.tubo([G.w(x*1.1,y,-2.4),G.w(x*1.1,y,.9)],.075,'madera_oscura',10); col.caja((x*1.1-.08,y-.08,-1),(x*1.1+.08,y+.08,.9),'blanco',G.M)
        for y0,y1 in((.8,2.3),(2.3,3.9)): m.tubo([G.w(x*1.1,y0+(y1-y0)*k/6,.8-.16*math.sin(math.pi*k/6)) for k in range(7)],.018,'mimbre',6,False)
    col.caja((-1.3,-2.2,-.3),(1.3,4.05,0),'blanco',G.M); G.luz(0,1.5,1.4,18); G.pon('farolillo',-1.7,-1.6); q=G.w(0,5.6); EMB.append([round(q.x,2),round(q.y,2),2.35,round(G.g+math.pi/2,3)]); SITIOS.append([round(c.x,1),round(c.y,1),Z,nm,7])
G=Marco(258,104,-math.pi/2,1.75)     # playa: pasarela de madera hacia el mar (local y -> +x)
G.M=Matrix.Translation((258,104,1.72))@Matrix.Rotation(-math.pi/2,4,'Z'); G.g=-math.pi/2; LM=74
for i in range(int(LM/.24)): m.caja((-1.5,i*.24,-.05),(1.5,i*.24+.222,0),'tarima',G.M,quita='-z')
m.caja((-1.5,-4.5,-.85),(1.5,0,-.02),'tarima',G.M) if False else None
for i in range(int(LM/4)+1):
    y=i*4+.3
    for x in(-1.42,1.42): m.tubo([G.w(x,y,-4.2),G.w(x,y,.95)],.09,'madera_oscura',9)
    m.caja((-1.5,y-.07,-.27),(1.5,y+.07,-.05),'madera_oscura',G.M)
    if i<int(LM/4):
        for x in(-1.42,1.42): m.tubo([G.w(x,y+4*k/8,.86-.22*math.sin(math.pi*k/8)) for k in range(9)],.022,'mimbre',6,False)
        if i%3==1: G.luz(1.42,y,1.1,14); G.pon('farolillo',1.2,y)
for y0,y1,xx in((LM-.1,LM+7,5),): 
    for i in range(int((y1-y0)/.24)): m.caja((-xx,y0+i*.24,-.05),(xx,y0+i*.24+.222,0),'tarima',G.M,quita='-z')
    for x in(-4.4,0,4.4):
        for y in(y0+.6,y1-.6): m.tubo([G.w(x,y,-4.5),G.w(x,y,2.7 if x else -.1)],.11,'madera_oscura',9)
    # palapa: cubierta de paja a cuatro aguas con flecos
    c=(y0+y1)/2; V=[(-5.6,y0-.8,2.55),(5.6,y0-.8,2.55),(5.6,y1+.8,2.55),(-5.6,y1+.8,2.55),(-1.6,c,5.0),(1.6,c,5.0)]
    for f in((0,1,5,4),(1,2,5),(2,3,4,5),(3,0,4)):
        p_=[Vector(V[k]) for k in f]; ux=(p_[1]-p_[0]).normalized(); nn=(p_[1]-p_[0]).cross(p_[2]-p_[0]).normalized(); uy=nn.cross(ux); uv=[((q-p_[0]).dot(ux),(q-p_[0]).dot(uy)) for q in p_]; m.cara([G.M@q for q in p_],'paja',uv); m.cara([G.M@(q-Vector((0,0,.16))) for q in p_][::-1],'paja',uv[::-1])
        n_=int((p_[1]-p_[0]).length/.09)
        for k in range(n_): q=p_[0].lerp(p_[1],(k+R2.random())/n_); l=R2.uniform(.18,.42); w=ux*.05; o_=(q-Vector((0,c,q.z)))*0; m.cara([G.M@(q-w),G.M@(q+w),G.M@(q+w*.3-Vector((0,0,l))),G.M@(q-w*.3-Vector((0,0,l)))],'paja')
    G.pon('nido',-2.8,c,0); G.pon('nido',2.8,c,0); G.luz(0,c,2.4,70)
col.caja((-1.5,0,-.4),(1.5,LM,0),'blanco',G.M); col.caja((-5,LM,-.4),(5,LM+7,0),'blanco',G.M); col.cara([G.M@Vector(q) for q in((-1.5,-3.2,-.75),(1.5,-3.2,-.75),(1.5,0,0),(-1.5,0,0))],'blanco'); m.cara([G.M@Vector(q) for q in((-1.5,-3.2,-.75),(1.5,-3.2,-.75),(1.5,0,0),(-1.5,0,0))],'tarima')
for s in(-1,1): col.caja((s*1.42-.05,0,0),(s*1.42+.05,LM,1.0),'blanco',G.M)
OB.append(m.objeto()); p=G.w(0,LM+3); SITIOS.append([round(p.x,1),round(p.y,1),1.7,'Embarcadero de la playa',8]); SITIOS+= [[100,172,3,'Piscina larga',30],[245,150,2,'Playa',30]]
# ---------------------------------------------------------------- farolillos por los caminos y luces de habitaciones
qu=[]
for pq in P['losa']:
    for rr in [pq['e']]+pq['i']:
        ac=0
        for i in range(len(rr)):
            a_,b_=Vector(rr[i]),Vector(rr[(i+1)%len(rr)]); L_=(b_-a_).length
            while ac<L_:
                q=a_.lerp(b_,ac/max(L_,1e-6)); nn=Vector((b_.y-a_.y,-(b_.x-a_.x))).normalized()*.35; q=q+nn
                if all((q-Vector(w)).length>9.5 for w in qu) and not any((min(x for x,y in e_['e'])-1<q.x<max(x for x,y in e_['e'])+1 and min(y for x,y in e_['e'])-1<q.y<max(y for x,y in e_['e'])+1) for v_ in P['pub'].values() for e_ in v_): qu.append(tuple(q))
                ac+=5.5
            ac-=L_
for x,y in qu:
    if x<214: pon('farolillo',x,y,Z,0); LUCES.append([round(x,2),round(y,2),Z+.62,1,.66,.36,16,.09])
for k in [k for k in I if k.startswith('bahia')]:
    for x,y,z,g,e in I[k]:
        if R2.random()<.38: LUCES.append([round(x-math.sin(g)*1.9,2),round(y+math.cos(g)*1.9,2),round(z+1.5,2),1,.68,.38,30,.15])
        elif '_b' not in k and R2.random()<.5: LUCES.append([round(x+math.sin(g)*.6,2),round(y-math.cos(g)*.6,2),round(z+2.75,2),1,.72,.44,7,.05])
for q in P['pis']:
    for p_ in q['p']:
        rr=p_['e']; ac=0
        for i in range(len(rr)):
            a_,b_=Vector(rr[i]),Vector(rr[(i+1)%len(rr)]); L_=(b_-a_).length
            while ac<L_: c_=a_.lerp(b_,ac/max(L_,1e-6)); LUCES.append([round(c_.x,2),round(c_.y,2),2.2,.35,.85,1,22,.12]); ac+=7
            ac-=L_
print('interiores',len(INTER),'luces',len(LUCES),'farolillos',len(qu),'asientos',len(ASI))
