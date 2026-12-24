"""selva_x y selva_y de Xel-Ha con la tecnica de selva2.py (troncos, ramas, lianas, copas por capas, helechos, hoja ancha).
blender -b --factory-startup -P blender\\xelha_selva.py   -> web/glb/nuevo_selva/xelha.glb (copia de web/glb/xelha.glb con solo esos objetos cambiados)
Hay unas 2600 copias en la zona: de cerca unos 5.500 triangulos; de lejos, los mismos que antes (360)."""
import sys,os,tempfile; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from comun import *
from selva2 import Selva,ramillete,palo,curva,liana,helecho,ancha,mez,por,vari,azar,UP,TAU,R,MADERA
from arboles2 import injerta,triangulos,tris,tronco
CERCA=5500
TONOS=(((.028,.072,.014),(.12,.19,.04)),((.022,.058,.018),(.075,.16,.045)),((.045,.085,.012),(.16,.21,.038)),((.018,.05,.012),(.065,.13,.028)))
def selva(n,sem,meta,l1):
    R.seed(sem); m=Selva(n+('_l1' if l1 else '')); copas=[]; a0=R.uniform(0,TAU)
    def copa(a,r,z,rad,capa): copas.append((Vector((math.cos(a)*r,math.sin(a)*r,z)),rad,capa,R.randrange(len(TONOS))))
    for i in range(4): copa(a0+i*2.4,R.uniform(.5,3.2),R.uniform(4.2,5.1),R.uniform(1.35,1.8),2)
    for i in range(8): copa(a0+i*TAU/8+R.uniform(-.3,.3),R.uniform(2.9,5.3),R.uniform(2.4,3.5),R.uniform(1.1,1.6),1)
    for i in range(2): copa(a0+1+i*TAU/2,R.uniform(.3,1.8),R.uniform(2.3,3.1),R.uniform(1.4,1.8),1)
    for i in range(8): copa(a0+.4+i*TAU/8+R.uniform(-.3,.3),R.uniform(3.8,6.0),R.uniform(.5,1.1),R.uniform(.65,1.15),0)
    alta=[c for c in copas if c[2]]
    troncos=[x for x in copas if x[2]==2]+[x for x in copas if x[2]==1][:3]
    for c,rad,capa,_ in troncos:
        pie=Vector((c.x*R.uniform(.7,1.05)+R.uniform(-.7,.7),c.y*R.uniform(.7,1.05)+R.uniform(-.7,.7),-.65)); g=R.uniform(.17,.28) if capa==2 else R.uniform(.09,.15)
        T=curva(pie,c-UP*rad*.1,3 if not l1 else 2,0,.34 if not l1 else .2)
        if l1: palo(m,T,g*1.25,g*.6,3,por(MADERA[0],.8)); continue
        tronco(m,T,[g*1.3,g*.9,g*.65,g*.4],5,'corteza',0,.1)
        for k in range(2):
            j=R.randrange(1,3); q=T[j].lerp(T[j+1],R.random()); e=R.choice(sorted(alta,key=lambda x:(x[0]-q).length)[1:6])[0]+azar(.4); e=q+(e-q)*min(1,2.8/max(.1,(e-q).length))
            palo(m,curva(q,e,3,R.uniform(.15,.5),.13),g*R.uniform(.3,.46),.018,4,R.choice(MADERA))
    if not l1:
        for i in range(6):   # varas finas
            a=R.uniform(0,TAU); r=R.uniform(2.2,5.8); p=Vector((math.cos(a)*r,math.sin(a)*r,-.45)); T=curva(p,p+Vector((R.uniform(-.8,.8),R.uniform(-.8,.8),R.uniform(2,3.3))),3,0,.2)
            palo(m,T,R.uniform(.035,.065),.012,3,R.choice(MADERA)); ramillete(m,T[-1],(T[-1]-T[-2]).normalized(),Vector((-math.sin(a),math.cos(a),0)),R.uniform(.55,.8),.6,vari((.08,.16,.033),.2),(0,1),T[-1]-UP,False)
        for i in range(6):   # lianas
            c,rad,_,_=R.choice(alta); p=c+Vector((R.uniform(-1,1)*rad*.8,R.uniform(-1,1)*rad*.8,-rad*.35)); col=vari((.13,.11,.05),.2); g=R.uniform(.015,.028)
            if i%2==0:
                o=R.choice(sorted(alta,key=lambda x:(x[0]-p).length)[1:5]); palo(m,liana(p,o[0]+Vector((R.uniform(-.5,.5),R.uniform(-.5,.5),-o[1]*.4)),8,R.uniform(.8,1.6)),g,g,3,col)
            else: palo(m,liana(p,Vector((p.x+R.uniform(-.8,.8),p.y+R.uniform(-.8,.8),R.uniform(-.3,1.2))),8,R.uniform(-.2,.2)),g,g*.8,3,col)
        for i in range(10):
            a=i*TAU/10+R.uniform(-.2,.2); r=R.uniform(3.4,6.4) if i%4 else R.uniform(1.2,3); helecho(m,Vector((math.cos(a)*r,math.sin(a)*r,R.uniform(-.1,.15))),R.uniform(.9,1.5))
        for i in range(8):   # plantas de hoja ancha
            a=i*TAU/8+.3+R.uniform(-.2,.2); r=R.uniform(3.0,6.2); base=Vector((math.cos(a)*r,math.sin(a)*r,0)); col=vari(R.choice(((.07,.17,.028),(.11,.23,.04),(.045,.12,.032))),.15)
            for k in range(5):
                b=R.uniform(0,TAU); d=Vector((math.cos(b),math.sin(b),R.uniform(-.05,.7))); p=base+Vector((math.cos(b)*.1,math.sin(b)*.1,R.uniform(.1,.9)))
                palo(m,[base-UP*.2,base.lerp(p,.35)+UP*(p.z-base.z)*.35,p],.016,.01,3,(.09,.15,.035)); ancha(m,p,d,R.uniform(.5,.85),vari(col,.14),base-UP)
    else:
        for i in range(12):
            a=i*TAU/12+R.uniform(-.15,.15); r=R.uniform(2.2,5.6); d=(Vector((math.cos(a),math.sin(a),0))*.5+UP+azar(.25)).normalized()
            ramillete(m,Vector((math.cos(a)*r,math.sin(a)*r,-.2)),d,d.cross(Vector((math.cos(a),math.sin(a),0))),R.uniform(1.3,1.9),R.uniform(1.4,1.9),vari((.045,.10,.022),.25),(2,3),Vector((0,0,-2)),True)
    # --- copas: el relleno en penumbra primero y las hojas de fuera con lo que quede del presupuesto
    cada=2 if l1 else 4
    for j,(c,rad,capa,tono) in enumerate(copas):
        for i in range((1 if capa and j%2==0 else 0) if l1 else (3,4,5)[capa]):
            q=azar().normalized(); p=c+Vector((q.x,q.y,q.z*.65))*rad*R.uniform(.05,.4); d=(q+azar(.7)).normalized(); L=rad*R.uniform(.7,1.0) if not l1 else rad*1.25
            ramillete(m,p-d*L*.5,d,d.cross(azar()),L,L*.95,vari(por(TONOS[tono][0],.65 if not l1 else .85),.2),(2,3),c-UP*rad,True if (l1 or i%2) else False,.6)
    quedan=(meta-tris(m))//cada; pesos=[c[1]**2*(1.0 if c[2] else .8) for c in copas]; sp=sum(pesos); cont=[int(quedan*p/sp) for p in pesos]
    for i in range(quedan-sum(cont)): cont[i%len(copas)]+=1
    for (c,rad,capa,tono),num in zip(copas,cont):
        c1,c2=TONOS[tono]
        for i in range(num):
            z=1-1.75*(i+R.random())/num; a=i*2.39996+R.uniform(-.4,.4); h=math.sqrt(max(0,1-z*z)); q=Vector((math.cos(a)*h,math.sin(a)*h,z))
            p=c+Vector((q.x,q.y,q.z*.72))*rad*(R.uniform(.68,1.08) if R.random()<.88 else R.uniform(1.08,1.24)); p.z=max(.12,p.z)
            out=Vector((q.x,q.y,0)); out=out.normalized() if out.length>.05 else Vector((1,0,0))
            d=(q*.45+out*.8+azar(.38)-UP*R.uniform(.1,.55)).normalized(); s=d.cross(UP); s=s.normalized() if s.length>.05 else out.cross(UP); s=Matrix.Rotation(R.uniform(-1.15,1.15),3,d)@s
            f=max(0,min(1,.5+.55*q.z+.07*(c.z-3))); col=por(vari(mez(c1,c2,f*R.uniform(.55,1)),.2),(1.05 if l1 else 1.18)*(.72+.28*f))
            L=R.uniform(.6,.95) if not l1 else R.uniform(1.7,2.3)
            ramillete(m,p-d*L*.55,d,s,L,L*R.uniform(.82,1),col,(2,3,7,2,0) if not l1 else (2,3),c,l1)
    o=m.objeto(); me=o.data; N=[]
    for pl in me.polygons:
        ck=m.cen.get(pl.index)
        for li in pl.loop_indices:
            if ck is None: N.append((0,0,0)); continue
            v=me.vertices[me.loops[li].vertex_index].co; ce,k=ck
            N.append(tuple(((v-ce).normalized()*k+pl.normal*(1-k)+UP*.3).normalized()))
    me.normals_split_custom_set(N); return o
if __name__=='__main__':
    orig=RAIZ+'/web/glb/xelha.glb'; sal=RAIZ+'/web/glb/nuevo_selva/xelha.glb'; limpia(); O=[]; nombres=[]
    for n,sem in(('selva_x',61),('selva_y',67)):
        for l1 in(False,True):
            x=n+('_l1' if l1 else ''); o=selva(n,sem,triangulos(orig,x) if l1 else CERCA,l1); O.append(o); nombres.append(x)
            v=[p.co for p in o.data.vertices]; print('TRI',x,triangulos(orig,x),'->',sum(len(p.vertices)-2 for p in o.data.polygons),[round(min(q[i] for q in v),1) for i in range(3)],[round(max(q[i] for q in v),1) for i in range(3)])
    tmp=os.path.join(tempfile.gettempdir(),'xelha_selva_nuevos.glb'); exporta(O,tmp); injerta(orig,tmp,sal,nombres)
