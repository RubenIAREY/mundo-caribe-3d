"""Personas v3 (pelo por mechones, ropa con pliegues y detalle, miembros anatomicos, calzado; policia, contrabandista y vestido).
blender -b --factory-startup -P blender/personas5/personaje.py [-- solo=personaje,gente3]
Sale en web/glb/nuevo5/. Mismo esqueleto (huesos, orden y reposo) y formato que personas2.
Cabeza, orejas, ojos y manos vienen de personas2; el resto esta en pelo.py, ropa.py, miembros.py y calzado.py."""
import bpy,sys,os,math,random
sys.dont_write_bytecode=True
import numpy as np
from types import SimpleNamespace
from mathutils import Vector
AQUI=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[AQUI,os.path.dirname(AQUI)]
from comun import RAIZ,Malla,exporta,limpia,foto
from base import *
import pelo,ropa,miembros,calzado

# ---------------------------------------------------------------- persona
BASE=dict(altura=1.75,genero='h',complexion=1.0,piel=(.72,.52,.42),pelo=(.09,.06,.045),iris=(.23,.14,.07),
    camiseta='camiseta',pantalon='pantalon',color_camiseta=None,color_pantalon=None,detalle=True,semilla=3,
    ropa='playa',peinado='corto',gorra=False,gafas=False)
DEDOS=('Thumb','Index','Middle','Ring','Pinky')

def persona(nombre,**kw):
    p=dict(BASE,**kw); rnd=random.Random(p['semilla']); mu=p['genero']=='m'; K=p['complexion']; hd=p['detalle']
    esc=p['altura']/1.75
    SX=.152 if mu else .172; HX=.095 if mu else .090
    a=math.radians(38)
    J={}
    def lado(s):
        d=np.array((s*math.sin(a),0,-math.cos(a))); S=np.array((s*SX,.006,1.405))
        E=S+d*.285+np.array((0,.012,0)); W=S+d*.545
        J[s]=dict(d=d,S=S,E=E,W=W,v=np.array((0,-1.,0)),n=np.array((-s*math.cos(a),0,-math.sin(a))),
            H=np.array((s*HX,.008,.915)),K=np.array((s*.095,-.002,.500)),A=np.array((s*.098,.018,.088)),
            B=np.array((s*.103,-.095,.025)),Te=np.array((s*.106,-.170,.022)),dedos={})
        j=J[s]; u=d; v=j['v']; n=j['n']
        for i,(nm,vk,largo,r) in enumerate((('Index',.030,.074,.0092),('Middle',.0095,.082,.0095),('Ring',-.0108,.076,.0089),('Pinky',-.0305,.062,.0079))):
            b=W+u*(.088-.004*abs(i-1))+v*vk
            dr=u+v*(vk*1.5)+n*.10; dr/=np.linalg.norm(dr); j['dedos'][nm]=(b,b+dr*largo,dr,r)
        b=W+u*.028+v*.030+n*.006; dr=u*.85+v*.30+n*.43; dr/=np.linalg.norm(dr); j['dedos']['Thumb']=(b,b+dr*.068,dr,.0115)
    lado(1); lado(-1)

    M=Malla(nombre); PESOS=[]; NORM=[]
    G2=(Malla(nombre+'_gafas'),[],[])
    def grad(f,V,e=.0015):
        g=np.stack([f(V+np.eye(3)[i]*e)-f(V-np.eye(3)[i]*e) for i in range(3)],1)
        return g/np.maximum(nrm(g),1e-12)[:,None]
    def pon(V,T,m,peso,col=None,suave=True,normales=None,destino=None):
        Md,Pd,Nd=destino or (M,PESOS,NORM)
        if not len(T): return
        if os.environ.get("DBG"): print("P",m,len(T),np.round(np.array(V)[np.unique(T)].mean(0),3))
        u=np.unique(T); mp=-np.ones(len(V),int); mp[u]=np.arange(len(u)); V=np.array(V)[u]; T=mp[T]
        cols=None
        if col is not None: cols=[tuple(c) for c in (col[u] if isinstance(col,np.ndarray) else [col]*len(V))]
        W=peso(V)
        Md.malla((V*esc).tolist(),np.asarray(T).tolist(),m,suave=suave,cols=cols); Pd.extend(W)
        N=np.zeros((len(V),3))
        if normales is not None:
            idx=u<len(normales); N[idx]=normales[u[idx]]
        Nd.extend(N.tolist())

    # ---------- pesos
    def cuerpo(V,brazo=None):
        x,y,z=V[:,0],V[:,1],V[:,2]; N=len(V); W={}
        def add(n,w):
            W[n]=W.get(n,0)+w
        arm={}
        for s in(1,-1):
            j=J[s]; d=j['d']; q=V-j['S']; t=q@d; r=nrm(q-t[:,None]*d)
            arm[s]=(t, ss(-.045,.055,t)*(1-ss(.068,.105,r))*ss(.04,.09,x*s))
        if brazo is not None: arm={s:(arm[s][0],brazo[s]) for s in(1,-1)}
        am=np.clip(arm[1][1]+arm[-1][1],0,1)
        leg=ss(.975,.835,z); resto=np.clip(1-am,0,1)
        for s,P in((1,'Left'),(-1,'Right')):
            t,w=arm[s]
            f=ss(.245,.33,t); h=ss(.527,.565,t)
            add(P+'Arm',w*(1-f)); add(P+'ForeArm',w*f*(1-h)); add(P+'Hand',w*f*h)
            lw=leg*ss(-.045,.045,x*s)*resto
            f=ss(.555,.445,z); h=ss(.12,.065,z); toe=ss(-.07,-.115,y)*ss(.09,.05,z)
            add(P+'UpLeg',lw*(1-f)); add(P+'Leg',lw*f*(1-h)); add(P+'Foot',lw*f*h*(1-toe)); add(P+'ToeBase',lw*f*h*toe)
        tr=resto*(1-leg)
        nod=(('Hips',.975),('Spine',1.09),('Spine1',1.21),('Spine2',1.34),('Neck',1.50),('Head',1.585))
        zz=z+np.maximum(0,-y-.02)*.55*ss(1.47,1.53,z)
        zs=[c for _,c in nod]
        hombro={s:ss(.055,.16,x*s)*ss(1.30,1.40,z)*.6 for s in(1,-1)}
        for i,(n,c) in enumerate(nod):
            val=np.zeros(len(zs)); val[i]=1
            add(n,tr*np.interp(zz,zs,val)*(1-hombro[1]-hombro[-1]))
        for s,P in((1,'Left'),(-1,'Right')): add(P+'Shoulder',tr*hombro[s])
        nombres=list(W); A=np.stack([np.broadcast_to(W[n],N) for n in nombres],1)
        out=[]
        for f in A:
            top=np.argsort(f)[::-1][:4]; l=[(nombres[i],float(f[i])) for i in top if f[i]>.004]
            s=sum(w for _,w in l) or 1
            out.append({n:w/s for n,w in l} if l else {'Hips':1.0})
        return out
    def fijo(n): return lambda V:[{n:1.0} for _ in V]
    cabeza_w=cuerpo

    # ---------- tono de la piel (multiplica el tinte; 1 = tinte puro). Solo se ve si 'piel' tiene v:1 en mats.json
    def gau(V,c,r): return np.exp(-np.sum(((V-np.array(c))/np.array(r))**2,1))
    def tono(V,calidos=(),sombras=()):
        N=len(V); x,y,z=V[:,0],V[:,1],V[:,2]; C=np.ones((N,3))
        def tinte(w,c):
            nonlocal C; w=np.clip(w,0,1)[:,None]; C=C*(1-w)+C*np.array(c)*w
        mota=(np.sin(x*431+z*197)*np.sin(y*389-z*263)+np.sin(x*947-y*613+z*801)*.6)
        C*=(1-.018-.016*np.clip(mota,-1,1))[:,None]*np.array((1.,.995,.99))
        for c,r,w in calidos: tinte(gau(V,c,r)*w,(1.,.76,.74))
        for c,r,w in sombras: tinte(gau(V,c,r)*w,(.66,.58,.56))
        return C
    cara_calidos=[((s*.040,-.066,1.600),(.020,.030,.017),.75 if mu else .6) for s in(1,-1)]+[((0,-.097,1.599),(.014,.016,.011),.8),((0,-.080,1.536),(.016,.02,.012),.3)]+[((s*.0115,-.087,1.596),(.007,.01,.007),.6) for s in(1,-1)]
    cara_sombras=[((s*.031,-.080,1.644),(.019,.014,.0065),.22) for s in(1,-1)]+[((s*.030,-.078,1.626),(.014,.012,.0045),.14) for s in(1,-1)]+[((0,-.02,1.515),(.06,.05,.016),.3)]
    def g_barba(Q):
        x,y,z=Q[:,0],Q[:,1],Q[:,2]; ax=np.abs(x)
        arriba=np.interp(ax,[0,.012,.026,.038,.050,.060,.070],[1.5500,1.5495,1.5505,1.5515,1.5555,1.5690,1.5960])
        g=np.maximum(z-arriba,1.512-z); g=np.maximum(g,y-np.interp(z,[1.55,1.58,1.62],[-.012,-.010,-.012]))
        big=np.maximum(np.maximum(1.5768-z,z-(1.5848+.0012*np.exp(-((ax-.010)/.008)**2)-.22*np.maximum(ax-.012,0))),ax-.028)             # bigote
        return np.minimum(g,np.maximum(big,y+.066))+.0007*np.sin(x*520+z*310)
    def piel_cara(V):
        C=tono(V,cara_calidos,cara_sombras); x,y,z=V[:,0],V[:,1],V[:,2]
        if not mu:  # sombra de barba
            w=ss(1.604,1.578,z)*ss(1.505,1.530,z)*ss(.004,-.030,y)*(1-.45*gau(V,(0,-.085,1.560),(.03,.03,.016)))
            w+=ss(.052,.068,np.abs(x))*ss(1.64,1.60,z)*ss(1.55,1.57,z)*ss(.02,-.01,y)*.6
            w=np.clip(w,0,1)*(1-.6*gau(V,(0,-.090,1.592),(.011,.02,.006)))
            C*=1-w[:,None]*np.array((.21,.19,.16))
        if F['barba']:
            grano=1+.16*np.sin(x*740+z*530)*np.sin(z*810-y*660)
            C*=1-(ss(.009,-.007,g_barba(V))*grano*(.8+.2*ss(1.575,1.535,z)))[:,None].clip(0,1)*np.array((.74,.76,.74))
        if F['edad']>.5:   # marcas de la edad, solo en el color
            e_=F['edad']-.5
            for zz_ in(1.678,1.690): C*=1-(.22*e_*np.exp(-((z-zz_-.02*x*x*40)/.0022)**2)*ss(.048,.025,np.abs(x))*(y<-.05))[:,None]
            C*=1-(.30*e_*np.exp(-((np.abs(x)-(.020+(1.600-z)*.45))/.0035)**2)*ss(1.565,1.580,z)*ss(1.603,1.592,z)*(y<-.05))[:,None]
        # sombra de la raiz: la piel se oscurece poco a poco bajo el nacimiento del pelo y en las patillas
        w=ss(-.017,.011,-linea(V))*ss(1.52,1.56,z)*(1-ss(.055,.075,np.abs(x))*ss(1.665,1.64,z)*ss(-.02,0,y)*ss(.04,.02,y))
        if estilo in('corto','medio'): w=np.maximum(w,.55*ss(1.612,1.63,z)*ss(1.668,1.655,z)*ss(.060,.068,np.abs(x))*ss(-.028,-.018,y)*ss(.004,-.004,y))
        C*=1-w[:,None]*np.array((.56,.60,.62))
        return C

    # ---------- cabeza
    F=dict(ancho=1.,mand=1.,menton=1.,nariz=1.,proy=1.,boca=1.,labios=1.,ojos=1.,sep=0.,incl=0.,ceja=1.,arco=1.,pomulo=1.,edad=.25,barba=False,giba=0.,punta=0.,ceno=0.); F.update(p.get('cara') or {})
    OJO=np.array((.0318+F['sep'],-.0665,1.6360)); R=.0119; AP=F['ojos']; BK=F['boca']*1.11; INCL=.0011+F['incl']
    jw=(.90 if mu else 1.0)*F['mand']; nk=(.90 if mu else 1.0)*F['nariz']; pr=.0014*(F['proy']-1)/.12; mz=(F['menton']-1)*.05
    def almendra(dx,dz):
        """>0 fuera de la abertura de los parpados. dx hacia la sien, dz hacia arriba, desde el centro del ojo."""
        u=np.clip(dx/.0133,-1,1); e=np.maximum(1-u*u,0); incl=INCL*u
        arr=(.0043*AP+(.0003 if mu else 0))*e**.75+incl; aba=-.0047*AP*e**.85+incl
        return np.maximum(np.maximum(dz-arr,aba-dz),np.abs(dx)-.0148)
    def campo_cabeza(P):
        P=np.array(P,float); w=1+(F['ancho']-1)*(1-ss(1.645,1.70,P[:,2])); P[:,0]/=w
        d=elip(P,(0,.015,1.662),(.0765,.096,.088))
        d=smin(d,elip(P,(0,-.030,1.674),(.064,.056,.050)),.02)
        d=smin(d,elip(P,(0,-.016,1.621),(.061,.062,.056)),.022)
        d=smin(d,elip(P,(0,-.052,1.574),(.030,.034,.028)),.020)
        d=smin(d,elip(P,(0,-.022,1.570),(.040,.054,.032)),.028)
        ch=1.5375-mz
        for s in(1,-1):
            d=smin(d,elip(P,(s*.046*F['pomulo'],-.047,1.612),(.0195,.0255,.0145)),.028)
            d=smin(d,elip(P,(s*.034,-.0525,1.588),(.0250,.0290,.0285)),.034)
            d=smin(d,tubo_sdf(P,[(s*.011*jw,-.0665,ch),(s*.027*jw,-.050,ch+.004),(s*.047*jw,-.010,1.5625),(s*.0585,.012,1.612)],[.0100,.0098,.0112,.0100]),.028)
        d=smin(d,elip(P,(0,-.0668,ch+.0015),(.0185*jw,.0150,.0130)),.013)
        d=smin(d,elip(P,(0,-.040,ch+.009),(.028*jw,.030,.013)),.024)
        d=resta(d,elip(P,(0,-.0875,1.5535-mz*.5),(.020,.0085,.0050)),.007)                    # surco bajo el labio
        # cuello, esternocleidomastoideo y nuez
        nr=.0475 if mu else .0535
        d=smin(d,cono(P,(0,.016,1.425),(0,.006,1.590),nr+.002,nr-.003),.018)
        for s in(1,-1): d=smin(d,cono(P,(s*.052,.014,1.570),(s*.015,-.028,1.458),.012,.0095),.016)
        if not mu: d=smin(d,elip(P,(0,-.0385,1.496),(.0095,.0085,.012)),.008)
        # cejas (hueso) y cuencas
        for s in(1,-1): d=smin(d,tubo_sdf(P,[(s*.010,-.0808-.0022*F['ceno'],1.6522),(s*.032,-.0808-.0022*F['ceno'],1.6565),(s*.053,-.067,1.6510)],[.0072,.0080,.0066]),.014)
        for s in(1,-1): d=resta(d,elip(P,(s*(OJO[0]+.0007),-.0950,1.6362),(.0205,.0180,.0142)),.011)
        # nariz: dorso, punta, aletas, columela
        d=smin(d,tubo_sdf(P,[(0,-.0830,1.6470),(0,-.0905-pr*.5,1.6245),(0,-.0975-pr,1.6050)],[.0046,.0052,.0058]),.009)
        for s in(1,-1): d=smin(d,cono(P,(s*.0040,-.083,1.636),(s*.0092*nk,-.0868,1.603),.0034,.0052),.008)
        d=smin(d,elip(P,(0,-.0978-pr,1.6010+F['punta']),(.0082*nk,.0090,.0076)),.006)
        for s in(1,-1): d=smin(d,cono(P,(s*.0028,-.0915-pr,1.6125),(s*.0098*nk,-.0862,1.6005),.0046,.0046),.006)
        for s in(1,-1):
            d=smin(d,elip(P,(s*.0118*nk,-.0868,1.5970),(.0068*nk,.0086,.0066)),.0035)
        d=smin(d,cono(P,(0,-.0990-pr,1.5950+F['punta']*.7),(0,-.0860,1.5912),.0030,.0034),.003)
        for s in(1,-1): d=resta(d,elip(P,(s*.0062*nk,-.0915,1.5900),(.0032*nk,.0058,.0026)),.0014)
        if F['giba']: d=smin(d,elip(P,(0,-.0920-pr*.6,1.6240),(.0046,.0044*F['giba'],.0085)),.005)
        # filtrum
        for s in(1,-1): d=smin(d,cono(P,(s*.0046,-.0860,1.5885),(s*.0062,-.0875,1.5785),.0018,.0021),.0028)
        d=resta(d,cono(P,(0,-.0897,1.5885),(0,-.0910,1.5780),.0018,.0024),.0028)
        # labios
        bx=np.array((BK,1,1.))
        sube=[tuple(np.array(q)*bx) for q in [(-.0250,-.0752,1.5690),(-.0170,-.0832,1.5715),(-.0072,-.0886,1.5752),(0,-.0890,1.5736),(.0072,-.0886,1.5752),(.0170,-.0832,1.5715),(.0250,-.0752,1.5690)]]
        baja=[tuple(np.array(q)*bx) for q in [(-.0250,-.0752,1.5680),(-.0165,-.0826,1.5636),(-.0075,-.0858,1.5614),(0,-.0864,1.5612),(.0075,-.0858,1.5614),(.0165,-.0826,1.5636),(.0250,-.0752,1.5680)]]
        g=(.95 if mu else .82)*F['labios']
        d=smin(d,tubo_sdf(P,sube,[.0012,.0030,.0040*g,.0038*g,.0040*g,.0030,.0012]),.0032)
        d=smin(d,tubo_sdf(P,baja,[.0012,.0033,.0050*g,.0052*g,.0050*g,.0033,.0012]),.0032)
        d=resta(d,tubo_sdf(P,[tuple(np.array(q)*bx) for q in [(-.0245,-.0790,1.5690),(-.0150,-.0893,1.5683),(0,-.0942,1.5680),(.0150,-.0893,1.5683),(.0245,-.0790,1.5690)]],[.0001,.0012,.0017,.0012,.0001]),.0012)
        if F['edad']>.2:   # surco de la nariz a la comisura: hundido suave sobre la piel, sin perforar
            x_,z_=np.abs(P[:,0]),P[:,2]
            a_=np.array((.0175*nk,1.600)); b_=np.array((.033*BK,1.569)); q_=np.stack([x_,z_],1)-a_; t_=np.clip(q_@(b_-a_)/((b_-a_)@(b_-a_)),0,1)
            d=d+.0011*F['edad']*np.exp(-(nrm(q_-t_[:,None]*(b_-a_))/.0028)**2)*np.sin(np.pi*(.1+.8*t_))*(P[:,1]<-.05)
        d=smin(d,elip(P,(0,-.066,1.551),(.019,.017,.0095)),.014)
        for s in(1,-1):
            c=OJO*np.array((s,1,1)); d=resta(d,nrm(P-c)-(R+.0006),.001)
        return d
    def nor_cabeza(V):
        """Paso corto en ojos, nariz y boca; paso largo en mejilla, mandibula y cuello para que no salgan caras."""
        V=np.asarray(V,float); fino=np.zeros(len(V))
        for c_,r_ in (((.031,-.080,1.636),(.022,.028,.017)),((-.031,-.080,1.636),(.022,.028,.017)),((0,-.095,1.602),(.020,.030,.026)),((0,-.086,1.569),(.032,.022,.016))):
            fino=np.maximum(fino,1-ss(.8,1.7,np.sqrt(np.sum(((V-np.array(c_))/np.array(r_))**2,1))))
        n=grad(campo_cabeza,V,.0009)*fino[:,None]+grad(campo_cabeza,V,.0055)*(1-fino)[:,None]
        return n/np.maximum(nrm(n),1e-9)[:,None]
    def sup_v(x,z):
        """y de la piel de la cara para listas de (x,z)."""
        y=np.arange(-.13,-.01,.0005); x=np.asarray(x,float); z=np.asarray(z,float)
        P=np.stack([np.repeat(x,len(y)),np.tile(y,len(x)),np.repeat(z,len(y))],1); d=campo_cabeza(P).reshape(len(x),len(y)); return y[np.argmax(d<0,1)]
    def aro_ojo(s,t):
        c=OJO*np.array((s,1,1)); u=np.cos(t); sn=np.sin(t)
        x=c[0]+s*u*.0182; z=c[2]+np.where(sn>=0,.0112,.0100)*sn+.0009*u
        return np.stack([x,sup_v(x,z),z],1)
    def g_ojos(V):
        out=[]
        for s in(1,-1):
            c=OJO*np.array((s,1,1)); u=(V[:,0]-c[0])*s/.0182; w=V[:,2]-c[2]-.0009*u
            b=np.where(w>=0,.0112,.0100); q=(np.sqrt(u*u+(w/b)**2)-1)*.0105
            out.append(np.maximum(q,V[:,1]+.050))
        return np.minimum(*out)
    estilo=p['peinado']
    def linea(V):
        """>0 por debajo del nacimiento del pelo."""
        x,y,z=V[:,0],V[:,1],V[:,2]; th=np.degrees(np.arctan2(np.abs(x),-(y-.01)))
        if estilo=='largo': h=np.interp(th,[0,35,55,70,85,100,120,180],[1.705,1.698,1.680,1.655,1.610,1.515,1.505,1.50])
        elif estilo=='coleta': h=np.interp(th,[0,30,48,62,74,82,94,108,125,150,180],[1.706,1.702,1.690,1.668,1.650,1.662,1.660,1.622,1.590,1.574,1.570])
        else: h=np.interp(th,[0,30,44,56,63,70,76,82,96,108,118,140,180],[1.710,1.708,1.692,1.672,1.640,1.630,1.646,1.662,1.658,1.618,1.592,1.572,1.568])
        return h+.0022*np.sin(th*.31+np.sign(x))+.0012*np.sin(th*.93)-z
    cabeza_h=.00135 if hd else .0024
    V,T=redes(campo_cabeza,(-.094,-.112,1.425),(.094,.118,1.758),cabeza_h)
    V,T=recorta(V,T,lambda V:np.maximum(1.440-V[:,2],-linea(V)-.020))
    def menos(V):
        x,y,z=V[:,0],V[:,1],V[:,2]
        w=np.full(len(V),.75)
        cara=(y<-.045)&(z>1.525)&(z<1.67)&(np.abs(x)<.062); w[cara]=.45
        fino=np.zeros(len(V),bool)
        for c,r in (((.031,-.078,1.636),(.019,.02,.012)),((-.031,-.078,1.636),(.019,.02,.012)),((0,-.093,1.597),(.019,.018,.012)),((0,-.084,1.569),(.032,.018,.013))):
            fino|=np.sum(((V-np.array(c))/np.array(r))**2,1)<1
        w[fino]=.20
        w[(z<1.56)&(y<-.02)]=np.minimum(w[(z<1.56)&(y<-.02)],.45)
        w[(z<1.515)|(y>.01)]=1.0
        return w
    V,T=reduce(V,T,2550 if hd else 1550,3 if hd else 2,menos=menos,fuerza=.6)
    V,T=recorta(V,T,lambda V:-g_ojos(V))
    # labios y ventanas de la nariz van en el material 'ojo' (es el que ya usa color por vertice)
    def g_labio(V):
        x,y,z=V[:,0],V[:,1],V[:,2]; u=x/(.0248*BK); e=np.maximum(1-u*u,0); g_=(.6+.4*F['labios'])
        top=1.5688+(.0080 if mu else .0072)*g_*e**.85-.0018*np.exp(-(u/.17)**2)*e; bot=1.5688-(.0104 if mu else .0094)*g_*e**.8
        g=np.maximum(np.maximum(z-top,bot-z),(np.abs(u)-1)*.024)
        return np.maximum(g,y+.062)
    def g_nariz(V):
        return np.minimum(*[(np.sqrt(np.sum(((V-np.array((s*.0062*nk,-.0915,1.5900)))/np.array((.0031*nk,.0060,.0026)))**2,1))-1)*.003 for s in(1,-1)])
    base_piel=np.array(lin(p['piel']))
    lab_col=base_piel*np.array((.80,.48,.52) if mu else (.84,.55,.56))
    def col_labio(V):
        x,z=V[:,0],V[:,2]; raya=0*z
        estr=1-.07*ss(1.5672,1.5690,z)
        w=ss(.0,-.0022,g_labio(V))[:,None]; t=np.array((.84,.50,.54) if mu else (.84,.60,.60))[None,:]*estr[:,None]; t=1-(1-t)*w
        return np.clip(2*t-1,.02,1)
    Vl,Tl=recorta(V,T,g_labio)
    pon(Vl,Tl,'piel',cabeza_w,col=col_labio(Vl),normales=nor_cabeza(Vl))
    V,T=recorta(V,T,lambda V:-g_labio(V))
    if hd:
        xs_=np.linspace(-.0228,.0228,13)*BK; zs_=1.5680+.0008*(xs_/(.0228*BK))**2; ys_=sup_v(xs_,zs_)
        ys_=np.minimum(ys_,np.minimum(sup_v(xs_,zs_+.0022),sup_v(xs_,zs_-.0022))+.0016)
        rr_=.00090*np.clip(1-(np.abs(xs_)/(.0235*BK))**4,.15,1)
        pon(*secciones(list(zip(xs_,ys_,zs_)),list(rr_),4),'ojo',cabeza_w,col=tuple(lab_col*.34))
    if not hd:
        xs_=np.linspace(-.021,.021,7)*BK; zs_=1.5681+.0008*(xs_/(.021*BK))**2; ys_=np.minimum(sup_v(xs_,zs_+.0022),sup_v(xs_,zs_-.0022))
        pon(*secciones(list(zip(xs_,ys_-.0001,zs_)),[.0002,.0005,.0007,.0006,.0007,.0005,.0002],3),'ojo',cabeza_w,col=tuple(lab_col*.34))
    Vn,Tn=recorta(V,T,g_nariz)
    if len(Tn): pon(Vn,Tn,'goma',cabeza_w,col=np.tile(base_piel*np.array((.30,.17,.15)),(len(Vn),1)),normales=nor_cabeza(Vn))
    V,T=recorta(V,T,lambda V:-g_nariz(V))
    pon(V,T,'piel',cabeza_w,col=piel_cara(V),normales=nor_cabeza(V))
    if F['barba']:
        rb_=np.random.default_rng(p['semilla']+9)
        Vb,Tb=recorta(V,T,lambda Q:g_barba(Q)-.002)
        a0,a1,a2=Vb[Tb[:,0]],Vb[Tb[:,1]],Vb[Tb[:,2]]; ac=np.cumsum(nrm(np.cross(a1-a0,a2-a0)))
        k=np.searchsorted(ac,rb_.random(3000)*ac[-1]); r1,r2=rb_.random(3000),rb_.random(3000); m_=r1+r2>1; r1[m_]=1-r1[m_]; r2[m_]=1-r2[m_]
        Q=a0[k]+(a1[k]-a0[k])*r1[:,None]+(a2[k]-a0[k])*r2[:,None]
        g=g_barba(Q); peso_=ss(.002,-.004,g)*(.35+.65*ss(1.575,1.530,Q[:,2])); Q=Q[rb_.random(len(Q))<peso_][:300]
        Nq=nor_cabeza(Q); Vh=[];Th=[];Nh=[]
        for q,n_ in zip(Q,Nq):
            dr=np.array((rb_.uniform(-.4,.4)+q[0]*6,0,-1.)); dr-=n_*(dr@n_); dr/=np.linalg.norm(dr); w_=np.cross(n_,dr)*.00034; i_=len(Vh)
            Vh+=[q-w_+n_*.0002,q+w_+n_*.0002,q+dr*rb_.uniform(.0028,.0052)+n_*.0012]; Nh+=[n_]*3
            tri=(i_,i_+1,i_+2)
            if np.cross(Vh[i_+1]-Vh[i_],Vh[i_+2]-Vh[i_])@n_<0: tri=(i_,i_+2,i_+1)
            Th.append(tri)
        pon(np.array(Vh),np.array(Th),'pelo',cabeza_w,col=np.ones((len(Vh),3))*.75,normales=np.array(Nh))

    # ---------- parpados: anillo limpio desde el borde del ojo hasta el hueco de la piel
    for s in(1,-1):
        c=OJO*np.array((s,1,1)); N_=26 if hd else 20
        t=np.linspace(0,2*math.pi,N_,endpoint=False); u=np.cos(t); sn=np.sin(t)
        dx=u*.0132; e=np.maximum(1-u*u,0); incl=INCL*u
        dz=np.where(sn>=0,(.0043*AP+(.0003 if mu else 0))*e**.75+incl,-.0047*AP*e**.85+incl)
        def esfera(dx_,dz_,rr): return -np.sqrt(np.maximum(rr*rr-dx_*dx_-dz_*dz_,1.5e-5))
        O=aro_ojo(s,t); O[:,0]=c[0]+(O[:,0]-c[0])*1.07; O[:,2]=c[2]+(O[:,2]-c[2])*1.09; O[:,1]=sup_v(O[:,0],O[:,2])-.00025; ox,oy,oz=O[:,0],O[:,1],O[:,2]
        filas=[]
        dentro=np.stack([c[0]+s*dx,c[1]+esfera(dx,dz,R+.0003),c[2]+dz],1); filas.append(dentro)
        dz2=dz+np.where(sn>=0,.0002,-.0002)
        borde=np.stack([c[0]+s*dx,c[1]+esfera(dx,dz2,R+.0019),c[2]+dz2],1); filas.append(borde)
        for f_,hund in ((.34,0),(.55,1),(.76,0)):
            x_=borde[:,0]+(ox-borde[:,0])*f_; z_=borde[:,2]+(oz-borde[:,2])*f_; ddx=(x_-c[0])*s; ddz=z_-c[2]
            yb=borde[:,1]+(oy-borde[:,1])*f_
            ye=c[1]+esfera(ddx,ddz,R+.0022)
            w=1-ss(.3,.8,f_); y_=yb*(1-w)+np.minimum(yb,ye)*w
            y_=np.where(ddx*ddx+ddz*ddz<(R+.0012)**2,np.minimum(yb,ye),y_)
            y_=y_+np.where(sn>.25,(.0017 if hund else -.0003)*np.clip((sn-.25)*3,0,1),0)
            filas.append(np.stack([x_,y_,z_],1))
        filas.append(O)
        V=np.concatenate(filas); T=[]
        for i in range(len(filas)-1):
            for k in range(N_):
                a=i*N_+k; b=i*N_+(k+1)%N_; T+=[(a,b,b+N_),(a,b+N_,a+N_)]
        T=np.array(T); fn=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]])
        if fn[:,1].sum()>0: T=T[:,::-1]
        NN=np.zeros_like(V); fn=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]])
        for k in range(3): np.add.at(NN,T[:,k],fn)
        NN/=np.maximum(nrm(NN),1e-12)[:,None]
        NN[-N_:]=nor_cabeza(V[-N_:])
        C=piel_cara(V); C[:N_]*=np.array((.80,.55,.55)); C[N_:2*N_]*=np.array((.90,.76,.74)); C[3*N_:4*N_]*=np.where(sn>.25,.86,1.0)[:,None]
        pon(V,T,'piel',cabeza_w,col=C,normales=NN)

    # ---------- orejas: pabellon con helix, antehelix, concha, trago y lobulo
    def campo_oreja(Q):
        """Q en mm locales: a hacia atras, b arriba, c hacia fuera."""
        a,b,c=Q[:,0],Q[:,1],Q[:,2]
        e1=(np.sqrt(((a-1.0)/14.5)**2+((b-4)/27.0)**2)-1)*14.5
        e2=np.sqrt((a+2.5)**2+(b+21)**2)-9.0
        d2=smin(e1,e2,8)
        plato=np.maximum(d2,np.abs(c+.6+.05*a)-2.0)-0.6
        d=plato
        helix=[(-8,6,.5),(-10,19,2.5),(-4,28,3.2),(5,30,3.4),(12,23,3.4),(14.5,11,3.2),(12.5,-3,2.6),(8,-13,1.6),(3,-20,.8)]
        d=smin(d,tubo_sdf(Q,helix,[2.0,2.5,2.7,2.8,2.8,2.7,2.4,2.1,1.6]),1.4)
        anti=[(-2,19,1.2),(5,13,2.6),(6.5,3,3.0),(4,-7,3.0),(-1,-12,2.2)]
        d=smin(d,tubo_sdf(Q,anti,[1.5,2.2,2.6,2.5,2.0]),1.8)
        d=smin(d,tubo_sdf(Q,[(-7,13,1.0),(-1,13,2.2),(5,11,2.4)],[1.3,1.7,2.0]),1.8)
        d=resta(d,elip(Q,(-1.5,-2,4.6),(6.6,9.0,6.0)),1.2)
        d=resta(d,elip(Q,(5.8,21,4.0),(3.0,6.5,3.4)),1.0)
        d=smin(d,elip(Q,(-10,-4,1.2),(3.2,5.0,3.6)),1.6)
        d=smin(d,elip(Q,(.5,-13.5,1.8),(3.0,2.6,2.8)),1.4)
        d=smin(d,elip(Q,(-2.5,-23,.2),(7.2,7.8,2.9)),3.0)
        d=smin(d,cono(Q,(-7,-4,-7),(2,4,-6),6.0,7.5),3.0)
        return d
    Vo,To=redes(campo_oreja,(-18,-33,-15),(20,34,9),.75 if hd else 1.6)
    Vo,To=reduce(Vo,To,300 if hd else 100,1)
    No=grad(campo_oreja,Vo,.4)
    for s in(1,-1):
        th=math.radians(11); a_,b_,c_=Vo[:,0]/1000,Vo[:,1]/1000,Vo[:,2]/1000
        def al_mundo(a_,b_,c_):
            return np.stack([s*(c_+.27*(a_+.008)),a_*math.cos(th)+b_*math.sin(th),-a_*math.sin(th)+b_*math.cos(th)],1)
        W=al_mundo(a_,b_,c_)+np.array((s*.0765,.014,1.620))
        Nw=al_mundo(No[:,0],No[:,1],No[:,2]); Nw/=np.maximum(nrm(Nw),1e-9)[:,None]
        Tw=To if s<0 else To[:,::-1]
        fn=np.cross(W[Tw[:,1]]-W[Tw[:,0]],W[Tw[:,2]]-W[Tw[:,0]])
        if np.sum(np.einsum('ij,ij->i',fn,Nw[Tw].mean(1)))<0: Tw=Tw[:,::-1]
        C=tono(W)*np.array((1.,.84,.82))
        C*=(1-.34*np.exp(-(((Vo[:,0]+1.5)/7)**2+((Vo[:,1]+2)/10)**2))*ss(3.5,0,Vo[:,2]))[:,None]
        pon(W,Tw,'piel',cabeza_w,col=C,normales=Nw)

    # ---------- ojos: esclera, iris con estrias, pupila, cornea abombada
    iris=np.array(lin(p['iris']))*1.9
    for s in(1,-1):
        c=OJO*np.array((s,1,1))
        angs=[0,9.5,11,19,28,32.5,56,88] if hd else [0,22,23,38,82]
        seg=18 if hd else 9
        V=[];C=[];T=[]
        for i,g in enumerate(angs):
            gr=math.radians(g); rr=R+(.0011*math.cos(math.radians(g)/math.radians(34)*math.pi/2) if g<34 else 0)
            for k in range(seg):
                f=2*math.pi*k/seg+(.5*math.pi/seg if i%2 else 0)
                v=c+rr*np.array((math.sin(gr)*math.cos(f),-math.cos(gr),math.sin(gr)*math.sin(f))); V.append(v)
                est=1+.28*math.sin(f*7+i*2.1)*math.sin(f*3+1)
                if g<=9.6: col=np.array((.004,.003,.003))
                elif g<=11: col=iris*1.35
                elif g<=17: col=iris*1.15*est
                elif g<=25: col=iris*.82*est
                elif g<=29: col=iris*.5
                elif g<=32.5: col=iris*.22+np.array((.04,.03,.03))
                else: col=np.array((.68,.64,.60))
                if g>32.5:
                    lat=min(1,abs(v[0]-c[0])/(R*.85)); col=col*(1-lat*np.array((.06,.22,.24)))
                col=col*(1-.30*float(ss(.0012,.0052,v[2]-c[2])))     # sombra del parpado de arriba
                C.append(col)
        for i in range(len(angs)-1):
            for k in range(seg):
                q=i*seg+k; r_=i*seg+(k+1)%seg
                if i: T.append((q,r_+seg,r_))
                T.append((q,q+seg,r_+seg))
        V=np.array(V); T=np.array(T); fn=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); m_=np.einsum('ij,ij->i',fn,V[T].mean(1)-c)<0; T[m_]=T[m_][:,::-1]
        anillo_=T.min(1)//seg
        oscuro=anillo_<(1 if hd else 1)
        pon(V,T[oscuro],'goma',fijo('Head'),col=np.array(C))
        pon(V,T[~oscuro],'ojo',fijo('Head'),col=np.array(C))
        def margen(u,arriba,sale=0.):
            dx=u*.0129; e=max(0,1-(dx/.0133)**2); incl=INCL*dx/.0133
            dz=((.0043*AP+(.0003 if mu else 0))*e**.75+incl) if arriba else (-.0047*AP*e**.85+incl)
            rr=R+.0019+sale
            return c+np.array((s*dx,-math.sqrt(max(rr*rr-dx*dx-dz*dz,1e-7)),dz))
        if hd:
            # carnosidad del lagrimal y linea humeda del parpado de abajo
            q=margen(-.93,1,-.0009)*.5+margen(-.93,0,-.0009)*.5
            pon(*secciones([q+np.array((-s*.0012,.0004,0)),q,q+np.array((s*.0024,-.0001,0))],[.0008,.0017,.0008],6,tapa=(True,True)),'ojo',fijo('Head'),col=tuple(base_piel*np.array((1.0,.55,.55))))
            L=[margen(u,0,-.0006) for u in np.linspace(-.92,.95,9)]
            pon(*secciones(L,[.00045]*9,4),'ojo',fijo('Head'),col=tuple(base_piel*np.array((.95,.62,.60))))
        # raya de pestanas y pestanas
        L=[margen(u,1,.0005) for u in np.linspace(-.97,1.0,11 if hd else 4)]
        rl=np.interp(np.linspace(0,1,len(L)),[0,.25,.65,1],[.0002,.0004,.00062,.0003])
        pon(*secciones(L,list(rl),4 if hd else 3),'pelo',fijo('Head'))
        V=[];T=[]
        def pelito(b,tip,ancho,lado_):
            i=len(V); w=lado_/np.linalg.norm(lado_)*ancho
            V.extend([b-w,b+w,tip]); T.append((i,i+1,i+2))
        for arriba,n,l in (((1,20,.0060 if mu else .0046),(0,8,.0022)) if hd else ((1,5,.0045),)):
            for i in range(n):
                u=-.80+1.78*(i+.5)/n+rnd.uniform(-.03,.03); b=margen(u,arriba,.0005)
                sg=1 if arriba else -1; li=l*(.65+.45*max(0,u+.2))*rnd.uniform(.85,1.1)
                tip=b+np.array((s*li*.42*u,-li*.82,sg*li*(.36 if arriba else .30)))
                pelito(b,tip,  .00030 if hd else .0005,np.array((1.,0,.15*u*s)))
        V=np.array(V); T=np.array(T)
        fn=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); m_=(fn[:,1]-.3*fn[:,2])>0; T[m_]=T[m_][:,::-1]
        pon(V,T,'pelo',fijo('Head'),normales=np.tile((0,-.8,.6),(len(V),1)))
        # cejas pelo a pelo
        n=(84 if not mu else 70) if hd else 22
        xs=[];zs=[];dirs=[]
        for i in range(n):
            t=(i+rnd.random())/n
            x=.0115+.041*t; z=1.6508+(.0058 if mu else .0042)*F['arco']*math.sin(min(1,t/.72)*math.pi/2)-.0060*F['arco']*max(0,t-.72)/.28+(.0008 if mu else 0)
            grosor=(.0024 if not mu else .0017)*F['ceja']*(1-.65*max(0,t-.55)/.45)
            z+=rnd.triangular(-grosor,grosor,0)
            ang=math.radians(55*max(0,1-t/.3)-16*max(0,t-.6)+8+rnd.uniform(-8,8))
            xs.append(s*x); zs.append(z); dirs.append(np.array((s*math.cos(ang),0,math.sin(ang))))
        ys=sup_v(xs,zs); pts=np.array(list(zip(xs,ys,zs)))
        dr=np.array(dirs); l_=np.array([rnd.uniform(.0048,.0078) for _ in range(n)])*(1 if hd else 1.5)
        tips=pts+dr*l_[:,None]; tips[:,1]=sup_v(tips[:,0],tips[:,2])-.0009
        Nn=grad(campo_cabeza,pts,.001)
        V=[];T=[];NN=[]
        for i in range(n):
            b=pts[i]+Nn[i]*.00025; w=np.cross(Nn[i],dr[i]); w/=np.linalg.norm(w); an=(.00036 if hd else .00075)*F['ceja']
            k=len(V); mid=(b+tips[i])/2+Nn[i]*.0010
            V.extend([b-w*an*.7,b+w*an*.7,mid+w*an*.55,mid-w*an*.55,tips[i]]); T.extend([(k,k+1,k+2),(k,k+2,k+3),(k+3,k+2,k+4)]); NN.extend([Nn[i]]*5)
        V=np.array(V); T=np.array(T); NN=np.array(NN)
        fn=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); m_=np.einsum('ij,ij->i',fn,NN[T].mean(1))<0; T[m_]=T[m_][:,::-1]
        pon(V,T,'pelo',fijo('Head'),normales=NN)

    Cx=SimpleNamespace(pon=pon,pon2=lambda V,T,m,peso,**kw:pon(V,T,m,peso,col=(1.,1.,1.),destino=G2,**kw),J=J,cuerpo=cuerpo,fijo=fijo,p=p,hd=hd,mu=mu,K=K,linea=linea,tono=tono,SX=SX,cabeza=campo_cabeza)
    pelo.pelo(Cx)
    ropa_=p['ropa']; sup=None
    if ropa_=='playa':
        ropa.torso(Cx,p['camiseta']); ropa.bermudas(Cx,p['pantalon'])
    elif ropa_=='policia':
        ropa.camisa_uniforme(Cx,'policia_celeste'); sup=ropa.pantalon_largo(Cx,'policia_tela',zf=.135,ancho=.98); ropa.cinturon_policia(Cx,sup)
    elif ropa_=='contra':
        st=ropa.torso(Cx,p['camiseta'],fuerza=.8,abajo=.965,tris=(3000,520),metido=True)[0]; ropa.chaleco(Cx,'cuero_marron'); ropa.panuelo(Cx,'tela_granate',st)
        sup=ropa.pantalon_largo(Cx,p['pantalon'],zf=.205,ancho=1.10,bolsillos=True); ropa.cintura(Cx,sup,.992,'cuero_marron',Cx.cuerpo,.042,.009,trabillas=False,boton=False,hebilla=True)
    elif ropa_=='vestido':
        ropa.vestido(Cx,p['camiseta'])
    if p['gorra']: ropa.gorra(Cx,'policia_tela')
    if p['gafas']: ropa.gafas(Cx)

    # ---------- brazos (anatomicos) y manos
    lb=10 if hd else 6; rk=K**.8*(.95 if mu else 1.11)
    for s in(1,-1):
        j=J[s]; S,E,W,d=j['S'],j['E'],j['W'],j['d']; v,n=j['v'],j['n']
        miembros.brazo(Cx,s,.030 if ropa_=='vestido' else .135)
        P_='Left' if s>0 else 'Right'
        kr=rk**.45; dor=-n
        cad={}
        for nm_ in DEDOS:
            b,t_,dr,r=j['dedos'][nm_]; r*=kr; L=np.linalg.norm(t_-b)
            fs=(0,.46,.73,.96) if nm_!='Thumb' else (0,.42,.68,.94)
            pts=[b+(t_-b)*f+n*(.11*L*max(0,f-.3)**2) for f in fs]
            cad[nm_]=(pts,[r*1.04,r*.97,r*.90,r*.74],r)
        def campo_mano(P,cad=cad,j=j,W=W,d=d,v=v,n=n):
            q=P-(W+d*.008); Q=np.stack([q@d,q@v,q@n],1)
            m=elip(Q,(.004,0,0),(.030,.0285*kr,.0170*kr))
            m=smin(m,cono(P,W-d*.022,W+d*.012,.0180*kr,.0185*kr),.012)
            for nm_ in('Index','Middle','Ring','Pinky'):
                pts,rr,r=cad[nm_]
                m=smin(m,cono(P,W+d*.014+v*(pts[0]-W).dot(v)*.55,pts[0],.0135*kr,r*1.08),.011)
            pts,rr,r=cad['Thumb']
            m=smin(m,cono(P,W+d*.006+v*.014+n*.006,pts[0]+d*.006,.0165*kr,r*1.1),.012)
            dedos=None
            for nm_,(pts,rr,r) in cad.items():
                f=tubo_sdf(P,pts,rr)
                for k_ in(1,2): f=smin(f,nrm(P-pts[k_])-rr[k_]*1.045,.003)
                dedos=f if dedos is None else np.minimum(dedos,f)
            m=smin(m,dedos,.0065)
            for nm_ in('Index','Middle','Ring','Pinky'):
                pts,rr,r=cad[nm_]; m=smin(m,nrm(P-(pts[0]-n*(r*.42)-d*.002))-r*.80,.0045)
            return m
        todos=np.array([q for c_ in cad.values() for q in c_[0]]+[W-d*.03])
        lo=todos.min(0)-.026; hi=todos.max(0)+.026
        V,T=redes(campo_mano,lo,hi,.0013 if hd else .003)
        V,T=recorta(V,T,lambda V,W=W,d=d:-((V-W)@d+.016))
        V,T=reduce(V,T,720 if hd else 228,1)
        def eje_muneca(V,W=W,d=d,v=v,n=n):
            q=V-W; t=q@d; a=q@v; b=q@n; ra=.0272*rk; rb=.0168*rk
            g=(a/ra**2)[:,None]*v+(b/rb**2)[:,None]*n; g/=np.linalg.norm(g,axis=1)[:,None]+1e-9
            return t,a,b,ra,rb,g
        t_m,a_m,b_m,ra_,rb_,_g=eje_muneca(V)
        k_m=np.sqrt((a_m/ra_)**2+(b_m/rb_)**2)+1e-6; obj_m=np.interp(t_m,(-.016,-.004,.006),(.90,.985,1.03)); w_m=ss(.018,-.002,t_m)
        f_m=1-w_m*np.clip(1-obj_m/k_m,0,1); V=V+((f_m-1)*a_m)[:,None]*v+((f_m-1)*b_m)[:,None]*n
        def peso_mano(V,P_=P_,S=S,W=W,d=d,j=j):
            N=len(V); mejor=np.full(N,9.); idx=np.zeros(N,int); hf=np.zeros(N)
            for i_,nm_ in enumerate(DEDOS):
                b,t_,dr,r=j['dedos'][nm_]; q=V-b; t=q@dr; L=np.linalg.norm(t_-b)
                dist=nrm(q-np.clip(t,0,L*1.1)[:,None]*dr)/(r*1.55)
                m_=dist<mejor; mejor[m_]=dist[m_]; idx[m_]=i_; hf[m_]=ss(-.008,.014,t[m_])
            hm=ss(.525,.562,(V-S)@d); out=[]
            for i in range(N):
                w=float(hf[i]) if mejor[i]<1.15 else 0.0
                if w>.004: o={P_+'Hand'+DEDOS[idx[i]]:w,P_+'Hand':1-w}
                else: o={P_+'Hand':float(hm[i]),P_+'ForeArm':float(1-hm[i])}
                out.append({k_:v_ for k_,v_ in o.items() if v_>.001})
            return out
        cal=[]
        for nm_,(pts,rr,r) in cad.items():
            cal+=[(pts[0]-n*r,(.008,.008,.008),.7),(pts[1]-n*r,(.006,.006,.006),.55),(pts[3],(.009,.009,.009),.55)]
        C=tono(V,cal); C*=(1-.05*np.clip((V-W)@n/.012,0,1)[:,None]*np.array((-1.,1,1)).clip(0,1))
        N_m=grad(campo_mano,V,.0006); w_m=ss(.022,.0,(V-W)@d)[:,None]; N_m=N_m*(1-w_m)+eje_muneca(V)[5]*w_m; N_m/=np.linalg.norm(N_m,axis=1)[:,None]+1e-9
        pon(V,T,'piel',peso_mano,col=C,normales=N_m)
        from mathutils.bvhtree import BVHTree
        malla_mano=BVHTree.FromPolygons(V.tolist(),T.tolist())
        # unas
        for nm_,(pts,rr,r) in cad.items():
            b,t_,dr,_=j['dedos'][nm_]
            eje_=pts[3]-pts[2]; eje_/=np.linalg.norm(eje_); arr=-n-eje_*(-n@eje_); arr/=np.linalg.norm(arr); lat=np.cross(eje_,arr)
            c_=pts[2]+(pts[3]-pts[2])*.55
            def a_piel(q):
                hit=malla_mano.ray_cast(Vector(q+arr*.02),Vector(-arr),.04)[0]
                return np.array(hit) if hit is not None else q+arr*r*.7
            nu=8 if hd else 6; la=min(.0075,r*.82); an=r*.66
            aro=[]
            for k_ in range(nu):
                f=2*math.pi*k_/nu; aro.append(a_piel(c_+eje_*math.cos(f)*la+lat*math.sin(f)*an)+arr*.0005)
            cen=a_piel(c_)+arr*.0016
            V=np.array(aro+[cen]); T=np.array([(k_,(k_+1)%nu,nu) for k_ in range(nu)])
            fn=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); T[(fn@arr)<0]=T[(fn@arr)<0][:,::-1]
            C=np.tile(np.array(lin(p['piel']))*np.array((1.03,.80,.80)),(len(V),1))
            C[:-1]*=np.where(((V[:-1]-c_)@eje_)>la*.6,1.18,1.0)[:,None]
            pon(V,T,'ojo',(lambda V,h=P_+'Hand'+nm_:[{h:1.0} for _ in V]),col=C)


    # ---------- piernas y calzado
    for s in(1,-1):
        j=J[s]; A=j['A']
        if ropa_ in('playa','vestido'): miembros.pierna(Cx,s,.70 if ropa_=='vestido' else .66)
        if ropa_=='playa':
            V,T=secciones([(A[0],A[1],.055),(A[0],A[1],.092),(A[0],A[1],.114),(A[0],A[1],.118)],[c_*K**.7*(1.02 if mu else 1.09) for c_ in (.038,.0378,.0384,.031)],lb,ejes=((1,0,0),(0,1,0)))
            pon(V,T,'metal_blanco',cuerpo)
    calzado.calzar(Cx,{'playa':'zapatilla','policia':'bota','contra':'bota','vestido':'plana'}[ropa_])

    # ---------- armadura
    cuenta={}
    for Md in(M,G2[0]):
        for i,f in enumerate(Md.f): cuenta[Md.mats[Md.m[i]]]=cuenta.get(Md.mats[Md.m[i]],0)+len(f)-2
    print('TRIS',nombre,sum(cuenta.values()),cuenta)
    if sum(cuenta.values())>(26000 if hd else 9000): print('Error PRESUPUESTO',nombre,sum(cuenta.values()))
    o=M.objeto()
    assert len(o.data.vertices)==len(NORM)
    o.data.normals_split_custom_set_from_vertices(NORM)
    arm=bpy.data.armatures.new(nombre+'_esq'); ao=bpy.data.objects.new(nombre+'_esq',arm); bpy.context.scene.collection.objects.link(ao)
    bpy.context.view_layer.objects.active=ao; bpy.ops.object.mode_set(mode='EDIT')
    def h(n,a_,b_,padre=None):
        e=arm.edit_bones.new(n); e.head=Vector([float(c)*esc for c in a_]); e.tail=Vector([float(c)*esc for c in b_])
        if padre: e.parent=arm.edit_bones[padre]
    h('Hips',(0,.012,.945),(0,.012,1.04)); h('Spine',(0,.012,1.04),(0,.012,1.15),'Hips'); h('Spine1',(0,.012,1.15),(0,.010,1.27),'Spine')
    h('Spine2',(0,.010,1.27),(0,.012,1.44),'Spine1'); h('Neck',(0,.014,1.47),(0,.004,1.56),'Spine2'); h('Head',(0,.004,1.56),(0,.004,1.75),'Neck')
    for s,P in((1,'Left'),(-1,'Right')):
        j=J[s]
        h(P+'Shoulder',(s*.025,.012,1.415),j['S'],'Spine2'); h(P+'Arm',j['S'],j['E'],P+'Shoulder'); h(P+'ForeArm',j['E'],j['W'],P+'Arm'); h(P+'Hand',j['W'],j['W']+j['d']*.088,P+'ForeArm')
        for nm_ in DEDOS: b,t_,_,_=j['dedos'][nm_]; h(P+'Hand'+nm_,b,t_,P+'Hand')
        h(P+'UpLeg',j['H'],j['K'],'Hips'); h(P+'Leg',j['K'],j['A'],P+'UpLeg'); h(P+'Foot',j['A'],j['B'],P+'Leg'); h(P+'ToeBase',j['B'],j['Te'],P+'Foot')
    bpy.ops.object.mode_set(mode='OBJECT')
    def viste(o,PESOS):
        assert len(o.data.vertices)==len(PESOS),(len(o.data.vertices),len(PESOS))
        G={b.name:o.vertex_groups.new(name=b.name) for b in arm.bones}
        for i,w in enumerate(PESOS):
            for n,v in w.items():
                if v>0: G[n].add([i],v,'REPLACE')
        o.parent=ao; m=o.modifiers.new('esq','ARMATURE'); m.object=ao
    viste(o,PESOS); extra=[]
    if G2[1]:
        g=G2[0].objeto(); g.data.normals_split_custom_set_from_vertices(G2[2]); viste(g,G2[1]); extra=[g]
    col={'piel':list(p['piel']),'pelo':list(p['pelo'])}
    if p['color_camiseta']: col[p['camiseta']]=list(p['color_camiseta'])
    if p['color_pantalon']: col[p['pantalon']]=list(p['color_pantalon'])
    ao['colores']=col; ao['altura']=p['altura']
    for m_ in o.data.materials:
        if m_.name in col:
            b=next(x for x in m_.node_tree.nodes if x.type=='BSDF_PRINCIPLED')
            if not b.inputs['Base Color'].is_linked: b.inputs['Base Color'].default_value=lin(col[m_.name])+[1]
    return ao,o,extra

PERSONAS={
 'personaje':dict(cara=dict(ancho=.99,mand=1.02,menton=1.02,edad=.2),peinado='corto'),
 'gente1':dict(cara=dict(ancho=.93,mand=.84,menton=.84,nariz=.84,proy=.90,punta=.0025,labios=1.32,boca=1.0,ojos=1.17,incl=.0011,sep=.0008,ceja=.82,arco=1.2,pomulo=1.03,edad=.05),genero='m',altura=1.65,detalle=False,peinado='largo',piel=(.80,.60,.48),pelo=(.19,.10,.05),camiseta='tela_coral',pantalon='tela_azul',semilla=11),
 'gente2':dict(cara=dict(ancho=1.08,mand=1.20,menton=1.04,nariz=1.34,punta=-.001,labios=1.26,boca=1.10,ojos=.90,sep=.0016,ceja=1.25,arco=.55,ceno=1.0,edad=.45,barba=True),altura=1.80,complexion=1.14,detalle=False,peinado='corto',piel=(.52,.35,.25),pelo=(.035,.028,.025),camiseta='tela_petroleo',pantalon='tela_gris',semilla=7),
 'gente3':dict(cara=dict(ancho=1.02,mand=1.15,menton=1.24,nariz=.88,proy=1.18,boca=.92,labios=.62,ojos=.83,ceja=1.0,arco=.6,ceno=.8,pomulo=1.05,edad=.72),altura=1.78,complexion=1.06,detalle=False,ropa='policia',peinado='corto',gorra=True,gafas=True,piel=(.70,.50,.38),pelo=(.06,.045,.035),semilla=21),
 'gente4':dict(cara=dict(ancho=.90,mand=.90,menton=.94,nariz=1.04,proy=1.38,giba=1.0,punta=-.0032,boca=.96,labios=.78,ojos=.85,sep=-.0018,incl=-.0012,ceja=1.15,arco=.7,ceno=.5,pomulo=1.09,edad=1.0),altura=1.76,complexion=1.08,detalle=False,ropa='contra',peinado='medio',pantalon='tela_caqui',mat_bota='cuero_marron',piel=(.66,.46,.34),pelo=(.12,.075,.045),color_camiseta=(.78,.70,.56),semilla=31),
 'gente5':dict(cara=dict(ancho=1.06,mand=.98,menton=.88,nariz=1.18,proy=.80,punta=.001,boca=.88,labios=1.20,ojos=1.04,sep=.0016,incl=.0015,ceja=1.0,arco=.75,pomulo=1.10,edad=.3),genero='m',altura=1.68,detalle=False,ropa='vestido',peinado='coleta',piel=(.72,.52,.40),pelo=(.14,.075,.035),color_camiseta=(.93,.72,.36),semilla=41),
}
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    solo=next((a.split('=')[1].split(',') for a in args if a.startswith('solo=')),None)
    os.makedirs(os.path.join(RAIZ,'web','glb','nuevo5'),exist_ok=True)
    for nombre,par in PERSONAS.items():
        if solo and nombre not in solo: continue
        limpia(); ao,o,extra=persona(nombre,**par)
        exporta([ao,o]+extra,os.path.join(RAIZ,'web','glb','nuevo5',nombre+'.glb'),export_skins=True,export_extras=True)
