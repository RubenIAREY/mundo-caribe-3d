"""Palmeras y plantas por codigo, con hojas de geometria (sin transparencias). Cada una con version lejana _l1."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from comun import *
R=random.Random()
def vc(a,b,t): return tuple(a[i]+(b[i]-a[i])*t for i in range(3))
def varia(c,k=.18): j=1+R.uniform(-k,k); return (c[0]*j*(1+R.uniform(-.08,.08)),c[1]*j,c[2]*j)
VE1,VE2,AMA,SECO,SECO2=(.045,.105,.018),(.10,.19,.035),(.25,.24,.05),(.26,.17,.085),(.14,.085,.042)
def base(d,arr=Vector((0,0,1))):
    d=d.normalized(); s=d.cross(arr); s=s.normalized() if s.length>1e-3 else Vector((1,0,0)); return d,s,s.cross(d)
def abanico(m,o,d,r,seg,col,cae,mt='hoja',abre=2.7,det=True):
    """Hoja en abanico (washingtonia): dedos unidos hasta la mitad y puntas colgando."""
    d,s,u=base(d); V=[];F=[];C=[]
    for k in range(seg):
        a=(k+.5)/seg*2*abre/2-abre/2; a=-abre/2+(k+.5)/seg*abre; w=abre/seg*.5; cc=varia(col,.14); L=r*(1-.28*abs(a)/(abre/2))*R.uniform(.92,1.05); ple=.05*(1 if k%2 else -1)
        def P(t,b):
            q=o+d*math.cos(a+b)*t*L+s*math.sin(a+b)*t*L; return q+u*(ple*t*(1 if b>0 else -1)*L*.35-.10*math.sin(a)**2*t*L)-Vector((0,0,1))*cae*L*max(0,t-.45)**1.7
        i=len(V); T=((0.05,1),(.5,1),(.78,.42),(1.02,.0)) if det else ((.05,1),(.6,.9),(1,.0))
        for t,wd in T[:-1]: V+=[P(t,-w*wd),P(t,w*wd)]; C+=[vc(cc,col,.5)]*2
        V.append(P(T[-1][0],0)); C.append(vc(cc,AMA if mt=='hoja' else SECO,.45)); n=len(T)-1
        for j in range(n-1): F.append((i+2*j,i+2*j+1,i+2*j+3,i+2*j+2))
        F.append((i+2*n-2,i+2*n-1,i+2*n))
    m.malla(V,F,mt,None,True,C)
def washingtonia(n,H,sem,l1=False):
    R.seed(sem); m=Malla(n); k=14 if not l1 else 5; pts=[];rad=[]; dx,dy=R.uniform(-.35,.35),R.uniform(-.35,.35)
    for i in range(k+1):
        t=i/k; pts.append((dx*t*t,dy*t*t,H*t)); rad.append((.165+.15*(1-t)**5+.05*max(0,t-.75)*4*.5)*(1+(0 if l1 else R.uniform(-.02,.02))))
    m.tubo(pts,rad,'tronco_palma',14 if not l1 else 7,False); top=Vector(pts[-1])
    if not l1:   # restos de hojas viejas en lo alto del tronco
        for i in range(70):
            z=H-R.uniform(.0,1.7); a=i*2.399; q=Vector((dx*(z/H)**2+math.cos(a)*.19,dy*(z/H)**2+math.sin(a)*.19,z)); d=Vector((math.cos(a)*.5,math.sin(a)*.5,.9)).normalized(); s=Vector((-math.sin(a),math.cos(a),0))*.035; L=R.uniform(.14,.3); c=varia(SECO2,.3)
            m.cara([q-s,q+s,q+s*.6+d*L,q-s*.6+d*L],'hoja_seca',col=[c]*4)
    N=36 if not l1 else 15
    for i in range(N):
        t=(i+.5)/N; el=math.radians(82-112*t**1.15); a=i*2.39996+R.uniform(-.15,.15); d=Vector((math.cos(a)*math.cos(el),math.sin(a)*math.cos(el),math.sin(el))); L=R.uniform(.85,1.25)*(1 if t>.12 else .7)
        p0=top+Vector((0,0,.15*(1-t))); p1=p0+d*L-Vector((0,0,1))*L*.10; col=vc(VE2,VE1,min(1,t*1.4)); col=vc(col,AMA,max(0,t-.82)*3)
        s=base(d)[1]*(.022 if not l1 else .03); m.cara([p0-s,p0+s,p1+s*.6,p1-s*.6],'hoja',col=[vc(AMA,VE2,.4)]*4)
        dd=(p1-p0).normalized()-Vector((0,0,1))*(.10+.5*t); abanico(m,p1,dd,R.uniform(.85,1.1),24 if not l1 else 9,col,.5+.9*t,det=not l1)
    for i in range(26 if not l1 else 9):   # falda de hojas secas
        a=i*2.39996; z=-R.uniform(.05,.75); p=top+Vector((math.cos(a)*.24,math.sin(a)*.24,z)); d=Vector((math.cos(a)*.55,math.sin(a)*.55,-.85)); p1=p+d.normalized()*R.uniform(.4,.7)
        s=base(d)[1]*.02; c=varia(SECO,.25); m.cara([p-s,p+s,p1+s,p1-s],'hoja_seca',col=[c]*4); abanico(m,p1,d+Vector((0,0,-.8)),R.uniform(.7,.95),13 if not l1 else 6,c,.3,'hoja_seca',1.9,False)
    return m.objeto()
def pluma(m,o,d,L,pares,col,cae,l1,ancho=.6,gira=0):
    """Hoja de pluma (cocotero, palma real)."""
    n=9 if not l1 else 5; P=[];p=Vector(o); v=d.normalized(); pts=[p.copy()]
    for i in range(n): v=(v-Vector((0,0,1))*cae/n*(.6+1.1*i/n)).normalized(); p=p+v*L/n; pts.append(p.copy())
    m.tubo(pts,[.035*(1-.85*i/n) for i in range(n+1)],'hoja',4 if not l1 else 3,False,col=vc(AMA,col,.45))
    V=[];F=[];C=[]; 
    for k in range(pares):
        t=.13+.87*(k+.5)/pares; x=t*n; i=min(n-1,int(x)); q=pts[i].lerp(pts[i+1],x-i); tg=(pts[i+1]-pts[i]).normalized(); _,s,u=base(tg)
        lg=ancho*(math.sin(math.pi*min(1,(t*.93+.10)))**.55)*R.uniform(.9,1.08); wd=(.034 if not l1 else .034*2.9)*(1.1-.4*t)
        for lado in(-1,1):
            ab=math.radians(62-34*t); e=(tg*math.cos(ab)+s*lado*math.sin(ab)+u*(.30-.25*t)*R.uniform(.5,1.3)).normalized(); c=varia(col,.16); j=len(V); g=Vector((0,0,1))
            a0=q; a1=q+e*lg*.5-g*lg*.13; a2=q+e*lg*.9-g*lg*R.uniform(.42,.75); w=tg*wd
            if l1: V+=[a0-w*.5,a0+w*.5,a1+w,a1-w,a2]; C+=[c]*4+[vc(c,AMA,.3)]
            else: V+=[a0-w*.5,a0+w*.5,a1+w,a1-w,a2]; C+=[vc(c,VE1,.2)]*2+[c]*2+[vc(c,AMA,.35)]
            F+=[(j,j+1,j+2,j+3),(j+3,j+2,j+4)]
    m.malla(V,F,'hoja',None,True,C)
def cocotero(n,H,sem,incl,l1=False,real=False):
    R.seed(sem); m=Malla(n); k=14 if not l1 else 6; a0=R.uniform(0,6.28); pts=[];rad=[]
    for i in range(k+1):
        t=i/k; f=incl*(t**1.6 if not real else 0)+.12*math.sin(t*3.1)*(0 if real else 1); pts.append((math.cos(a0)*f,math.sin(a0)*f,H*t))
        rad.append((.13+.13*(1-t)**6+.015*math.sin(t*40)*(0 if l1 else .4)) if not real else (.17+.07*math.sin(t*2.6)**2))
    m.tubo(pts,rad,'tronco_coco',12 if not l1 else 6,False); top=Vector(pts[-1])
    if real: m.tubo([top,top+Vector((0,0,.6)),top+Vector((0,0,1.3))],[.17,.14,.06],'hoja',9 if not l1 else 5,False,col=(.10,.20,.045)); top=top+Vector((0,0,1.15))
    N=(27 if not real else 17) if not l1 else (15 if not real else 11)
    for i in range(N):
        t=(i+.5)/N; el=math.radians((66-104*t**.9) if not real else (70-78*t)); a=i*2.39996+R.uniform(-.2,.2); d=Vector((math.cos(a)*math.cos(el),math.sin(a)*math.cos(el),math.sin(el))); col=vc(VE2,VE1,min(1,t*1.5)); col=vc(col,AMA,max(0,t-.85)*4)
        pluma(m,top,d,R.uniform(3.4,4.2)*(.65 if t<.08 else 1),(46 if not l1 else 14),col,1.25+.55*t,l1,.86)
    if not real and not l1:
        for i in range(9):
            a=i*2.4; c=top+Vector((math.cos(a)*.27,math.sin(a)*.27,-.18-.1*(i%3))); bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=2,radius=.115); V=[c+Vector((v.co.x,v.co.y,v.co.z*1.25)) for v in bm.verts]; bm.verts.index_update(); cc=varia((.12,.17,.04) if i%3 else (.22,.17,.06),.2); m.malla(V,[[v.index for v in f.verts] for f in bm.faces],'hoja_seca',None,True,[cc]*len(V)); bm.free()
    return m.objeto()
def tarjeta(m,p,d,s,L,W,c,cas,l1):
    """Ramillete: una lamina algo curvada con el dibujo de una rama entera (web/tex/ramos.webp)."""
    k=R.choice(cas); u0,v0=(k%4)*.25,(.5 if k<4 else 0); n=s.cross(d).normalized()*L*R.uniform(-.10,.16); e=.004; a,b=(u0+e,u0+.25-e) if R.random()<.5 else (u0+.25-e,u0+e); s=s.normalized()*W*.5; o=tuple(x*.62 for x in c); h=tuple(x*1.12 for x in c)
    if l1: V=[p-s,p+s,p+d*L+s,p+d*L-s]; U=[(a,v0+e),(b,v0+e),(b,v0+.5-e),(a,v0+.5-e)]; C=[o,o,h,h]; F=[(0,1,2,3)]
    else: q=p+d*L*.5+n; V=[p-s,p+s,q+s,q-s,p+d*L+s,p+d*L-s]; vm=v0+.25; U=[(a,v0+e),(b,v0+e),(b,vm),(a,vm),(b,v0+.5-e),(a,v0+.5-e)]; C=[o,o,c,c,h,h]; F=[(0,1,2,3),(3,2,4,5)]
    m.malla(V,F,'hoja_ramo',U,False,C)
def normales(o,centro,k=.75):
    me=o.data; c=Vector(centro); N=[]
    for l in me.loops:
        v=me.vertices[l.vertex_index].co; N.append(tuple((me.polygons[0].normal*0+(v-c).normalized()*k+Vector((0,0,.35))).normalized()))
    me.normals_split_custom_set(N)
def mata(n,sem,rx,ry,rz,hojas,hl,ha,c1,c2,caja=False,l1=False,tallo=True,ramo=None):
    """Arbusto: hojas de 2 triangulos repartidas por la superficie de un volumen, con nucleo oscuro."""
    R.seed(sem); m=Malla(n); V=[];F=[];C=[]; 
    if ramo: hojas,hl=ramo[1:3]
    if l1: hojas=int(hojas*(.36 if ramo else .28)); hl*=1.6 if ramo else 1.75; ha*=1.75
    bul=[(R.uniform(-.6,.6)*rx,R.uniform(-.6,.6)*ry,(R.uniform(.1,.3) if _%2 else R.uniform(.35,.7))*rz,R.uniform(.38,.6)) for _ in range(11)]
    for i in range(hojas):
        if caja:
            e=R.choices(['z','x','-x','y','-y'],[rx*ry*4,ry*rz*2,ry*rz*2,rx*rz*2,rx*rz*2])[0]; p=Vector((R.uniform(-rx,rx),R.uniform(-ry,ry),R.uniform(.05,rz))); q=Vector((0,0,0))
            if e=='z': p.z=rz+R.gauss(0,.03); q.z=1
            elif 'x' in e: p.x=(-rx if '-' in e else rx)+R.gauss(0,.03); q.x=-1 if '-' in e else 1
            else: p.y=(-ry if '-' in e else ry)+R.gauss(0,.03); q.y=-1 if '-' in e else 1
        else:
            b=R.choice(bul); a=R.uniform(0,6.283); z=R.uniform(-.6,1); h=math.sqrt(max(0,1-z*z)); q=Vector((math.cos(a)*h,math.sin(a)*h,z)); p=Vector((b[0]+q.x*rx*b[3],b[1]+q.y*ry*b[3],max(.03,b[2]+q.z*rz*b[3]*.7)))*1.0; p=p*R.uniform(.80,1.04)
        d=(q+Vector((R.gauss(0,.55),R.gauss(0,.55),R.gauss(.35,.5)))).normalized(); s=d.cross(Vector((R.gauss(0,1),R.gauss(0,1),R.gauss(0,1)))).normalized()*ha*.5; L=hl*R.uniform(.7,1.2); prof=min(1,p.z/rz); c=varia(vc(c1,c2,R.random()**1.6*prof),.2); c=tuple(x*(.45+.55*prof) for x in c); j=len(V)
        if ramo: tarjeta(m,p-d*L*.35,d,s,L,L*.92,tuple(x*1.55 for x in c),ramo[0],l1); continue
        V+=[p,p+d*L*.42+s,p+d*L,p+d*L*.42-s]; C+=[tuple(x*.7 for x in c),c,tuple(x*1.15 for x in c),c]; F.append((j,j+1,j+2,j+3))
    if V: m.malla(V,F,'hoja',None,False,C)
    if caja: m.caja((-rx*.93,-ry*.9,0),(rx*.93,ry*.9,rz*.93),'hoja',quita='-z')
    else:
        for b in bul:
            bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=1,radius=1); W=[Vector((b[0]+v.co.x*rx*b[3]*.6,b[1]+v.co.y*ry*b[3]*.6,max(0,b[2]+v.co.z*rz*b[3]*.4))) for v in bm.verts]; bm.verts.index_update(); m.malla(W,[[v.index for v in f.verts] for f in bm.faces],'hoja',None,True,[tuple(x*.12 for x in c1)]*len(W)); bm.free()
    if caja:
        for i,c in enumerate(m.col):
            if c is None: m.col[i]=[tuple(x*.25 for x in c1)]*len(m.f[i])
    o=m.objeto(); normales(o,(0,0,rz*.1),.8); return o
def cinta(n,sem,briznas,alto,ancho,abre,c1,c2,l1=False):
    """Mata de cintas (graminea, lirio): hojas arqueadas."""
    R.seed(sem); m=Malla(n); V=[];F=[];C=[]; briznas=briznas if not l1 else briznas//3; ancho=ancho if not l1 else ancho*2.2
    for i in range(briznas):
        a=R.uniform(0,6.283); r=R.random()**.5*.10*abre*2; p=Vector((math.cos(a)*r,math.sin(a)*r,0)); d=Vector((math.cos(a),math.sin(a),0)); s=Vector((-d.y,d.x,0))*ancho*.5; h=alto*R.uniform(.6,1.1); ab=abre*R.uniform(.4,1.2); c=varia(vc(c1,c2,R.random()),.2); j=len(V)
        for t,w in((0,.8),(.45,1),(.8,.7)): q=p+d*ab*t*t+Vector((0,0,h*(t-.42*ab/alto*t**3))); V+=[q-s*w,q+s*w]; C+=[tuple(x*(.35+.65*t) for x in c)]*2
        V.append(p+d*ab*1.12+Vector((0,0,h*(1-.62*ab/alto)))); C.append(vc(c,AMA,.35)); F+=[(j,j+1,j+3,j+2),(j+2,j+3,j+5,j+4),(j+4,j+5,j+6)]
    m.malla(V,F,'hoja',None,True,C); o=m.objeto(); normales(o,(0,0,-alto*.4),.7); return o
def arbol(n,sem,H,copa,alto,hojas,hl,c1,c2,r0=.2,ramas=6,l1=False,liso=False,ramo=((2,3),.20,2.5)):
    """Arbol de hoja ancha: tronco, ramas y copa hecha de matas de hojas."""
    R.seed(sem); m=Malla(n); lad=9 if not l1 else 5; T=[Vector((0,0,-.2))]
    for i in range(1,5): T.append(Vector((R.uniform(-.12,.12)*i,R.uniform(-.12,.12)*i,H*i/4)))
    m.tubo(T,[r0*1.5,r0,r0*.85,r0*.78,r0*.7],'tronco_coco' if liso else 'corteza',lad,False); bul=[]
    for i in range(ramas):
        a=i*2.4+R.uniform(-.4,.4); q=T[-1].lerp(T[-2],R.uniform(0,.6)); e=q+Vector((math.cos(a)*copa*R.uniform(.45,.75),math.sin(a)*copa*R.uniform(.45,.75),alto*R.uniform(.25,.7))); mm=q.lerp(e,.5)+Vector((0,0,alto*.08)); m.tubo([q,mm,e],[r0*.5,r0*.33,r0*.12],'tronco_coco' if liso else 'corteza',max(4,lad-3),False)
        bul+=[(e,copa*R.uniform(.34,.5)),(mm+Vector((R.uniform(-1,1),R.uniform(-1,1),alto*.35)),copa*R.uniform(.3,.42))]
    bul.append((T[-1]+Vector((0,0,alto*.75)),copa*.45)); V=[];F=[];C=[]; z0=min(b[0].z-b[1]*.5 for b in bul); z1=max(b[0].z+b[1]*.7 for b in bul)
    hojas=int(hojas*ramo[1]); hl=min(.95,hl*ramo[2])
    if l1: hojas=int(hojas*.32); hl*=1.75
    for i in range(hojas):
        b,r=R.choice(bul); a=R.uniform(0,6.283); z=R.uniform(-.75,1); h=math.sqrt(1-z*z); q=Vector((math.cos(a)*h,math.sin(a)*h,z)); p=b+Vector((q.x*r,q.y*r,q.z*r*.72))*R.uniform(.72,1.05)
        d=(q+Vector((R.gauss(0,.6),R.gauss(0,.6),R.gauss(.1,.5)))).normalized(); s=d.cross(Vector((R.gauss(0,1),R.gauss(0,1),R.gauss(0,1)))).normalized()*hl*.24; L=hl*R.uniform(.7,1.2); f=(p.z-z0)/(z1-z0); c=varia(vc(c1,c2,R.random()**1.4*f),.2); c=tuple(x*(.4+.6*f)*(.75+.25*z)*1.55 for x in c); tarjeta(m,p-d*L*.4,d,s,L,L*.92,c,ramo[0],l1)
    for b,r in bul:
        bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=1,radius=1); W=[b+Vector((v.co.x*r*.62,v.co.y*r*.62,v.co.z*r*.42)) for v in bm.verts]; bm.verts.index_update(); m.malla(W,[[v.index for v in f.verts] for f in bm.faces],'hoja',None,True,[tuple(x*.14 for x in c1)]*len(W)); bm.free()
    o=m.objeto(); me=o.data; cz=(z0+z1)/2-alto*.3; N=[]
    hoj=[i for i,mt in enumerate(me.materials) if mt.name.startswith('hoja')]
    for pl in me.polygons:
        for li in pl.loop_indices:
            N.append(tuple(((me.vertices[me.loops[li].vertex_index].co-Vector((0,0,cz))).normalized()*.8+pl.normal*.3).normalized()) if pl.material_index in hoj else (0,0,0))
    me.normals_split_custom_set(N); return o
def selva(n,sem,l1=False):
    """Mancha de selva de 14 m: para fondos."""
    R.seed(sem); m=Malla(n); V=[];F=[];C=[]; bul=[(Vector((R.uniform(-5.5,5.5),R.uniform(-5.5,5.5),R.uniform(1.2,5.2))),R.uniform(1.5,2.6)) for _ in range(20)]; hojas=1500 if not l1 else 300; hl=1.05 if not l1 else 2.1
    for i in range(hojas):
        b,r=R.choice(bul); a=R.uniform(0,6.283); z=R.uniform(-.7,1); h=math.sqrt(1-z*z); q=Vector((math.cos(a)*h,math.sin(a)*h,z)); p=b+q*r*R.uniform(.75,1.08); p.z=max(.1,p.z); d=(q+Vector((R.gauss(0,.6),R.gauss(0,.6),R.gauss(.1,.5)))).normalized(); s=d.cross(Vector((R.gauss(0,1),R.gauss(0,1),R.gauss(0,1)))).normalized()*hl*.33; L=hl*R.uniform(.7,1.2); f=min(1,p.z/7); c=varia(vc((.03,.07,.014),(.11,.17,.04),R.random()**1.3*f),.22); c=tuple(x*(.35+.65*f)*(.75+.25*z)*1.55 for x in c); tarjeta(m,p-d*L*.4,d,s,L,L*.92,c,(2,3,2,7,0),l1)
    for b,r in bul:
        bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=1,radius=1); W=[Vector((b.x+v.co.x*r*.8,b.y+v.co.y*r*.8,max(0,b.z*.8+v.co.z*r*.8))) for v in bm.verts]; bm.verts.index_update(); m.malla(W,[[v.index for v in f.verts] for f in bm.faces],'hoja',None,True,[(.008,.018,.004)]*len(W)); bm.free()
    o=m.objeto(); normales(o,(0,0,-2),.8); return o
def todo():
    O=[]
    for l1 in(False,True):
        x='_l1' if l1 else ''
        O+=[washingtonia('washi_a'+x,10.5,3,l1),washingtonia('washi_b'+x,8.2,8,l1),washingtonia('washi_c'+x,12.4,21,l1)]
        O+=[cocotero('coco_a'+x,7.6,5,1.9,l1),cocotero('coco_b'+x,9.2,11,1.0,l1),cocotero('coco_c'+x,5.6,17,2.6,l1),cocotero('real_a'+x,8.5,23,0,l1,True)]
        O+=[mata('seto'+x,1,.5,.35,.62,2600,.055,.030,(.035,.10,.015),(.11,.24,.03),True,l1,ramo=((7,),560,.21)),
            mata('duna_a'+x,2,1.5,1.3,1.15,4600,.088,.052,(.035,.075,.018),(.13,.20,.05),False,l1,ramo=((7,2),760,.34)),mata('duna_b'+x,4,.8,.7,.6,2100,.075,.042,(.05,.09,.02),(.17,.22,.06),False,l1,ramo=((7,),380,.26)),
            mata('croton'+x,6,.6,.6,.85,1300,.17,.045,(.06,.10,.015),(.42,.16,.03),False,l1,ramo=((6,),240,.42)),mata('verde_a'+x,7,.75,.75,.95,2200,.10,.052,(.025,.075,.012),(.08,.19,.025),False,l1,ramo=((0,1,3),420,.32)),
            mata('uva_playa'+x,9,1.7,1.5,2.0,2600,.15,.135,(.04,.085,.02),(.12,.19,.045),False,l1,ramo=((4,5),560,.58)),
            cinta('graminea'+x,12,150,.75,.014,.42,(.10,.15,.04),(.26,.27,.10),l1),cinta('lirio'+x,14,46,.62,.055,.45,(.03,.09,.015),(.09,.20,.03),l1),cinta('cesped'+x,15,46,.09,.007,.05,(.045,.10,.015),(.11,.19,.03),l1)]
        O+=[arbol('arbol_a'+x,31,3.4,3.6,3.4,5200,.26,(.03,.08,.015),(.10,.18,.035),.22,7,l1),arbol('arbol_b'+x,37,2.3,2.6,2.2,3600,.20,(.035,.085,.02),(.13,.21,.05),.15,6,l1),arbol('ceiba'+x,41,9,6.5,5,7600,.36,(.03,.075,.015),(.09,.17,.03),.5,9,l1,True),selva('selva_a'+x,43,l1),selva('selva_b'+x,47,l1)]
    return O
if __name__=='__main__':
    limpia(); O=todo()
    for o in O: o['tri']=sum(len(p.vertices)-2 for p in o.data.polygons)
    print({o.name:o['tri'] for o in O}); exporta(O,RAIZ+'/web/glb/plantas.glb')
    if '--foto' in sys.argv:
        x=0
        for i,o in enumerate(O): o.location=((i%16)*(4.6 if i%16<7 else 2.6)-(0 if i%16<7 else -13),0 if i<16 else 60,0) if i%16<7 else ((i%16-7)*3.6+3,-9 if i<16 else 60,0)
        g=Malla('suelo'); g.caja((-60,-60,-.1),(90,90,0),'losa'); g.objeto(); foto(RAIZ+'/_capturas/plantas.png',(14,-24,3.2),(14,0,4.2),26,1500,900,64)
