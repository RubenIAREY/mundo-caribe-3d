"""Personaje neutro y gente de fondo, todo por codigo.  blender -b -P blender/personaje.py [-- solo=personaje foto]
Se modela a 1,75 m mirando a -Y (glTF +Z), en postura en A; luego se escala a la altura pedida.
Cabeza, ropa, calzado y pelo: campos de distancia -> surface nets -> reduccion -> recortes con dobladillo.
Brazos, piernas, dedos: secciones encadenadas. Pesos: analiticos, la misma funcion para piel y ropa."""
import bpy,bmesh,sys,os,math,random
import numpy as np
from mathutils import Vector
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from comun import RAIZ,Malla,exporta,limpia,foto

# ---------------------------------------------------------------- campos de distancia
def nrm(v): return np.linalg.norm(v,axis=-1)
def elip(P,c,r):
    q=P-np.array(c); r=np.array(r); k0=nrm(q/r); k1=nrm(q/(r*r))
    return np.where(k1>1e-9,k0*(k0-1)/np.maximum(k1,1e-9),-r.min())
def cono(P,a,b,ra,rb):
    a=np.array(a,float);b=np.array(b,float);ab=b-a; t=np.clip(((P-a)@ab)/(ab@ab),0,1)
    return nrm(P-a-t[:,None]*ab)-(ra+(rb-ra)*t)
def smin(a,b,k):
    h=np.clip(.5+.5*(b-a)/k,0,1); return b+(a-b)*h-k*h*(1-h)
def resta(a,b,k): return -smin(-a,b,k)
def loft_sdf(P,S):
    """S: filas (z, medio ancho x, medio fondo y, centro y), z creciente."""
    S=np.array(S,float); z=P[:,2]; rx=np.interp(z,S[:,0],S[:,1]); ry=np.interp(z,S[:,0],S[:,2]); cy=np.interp(z,S[:,0],S[:,3])
    q=np.stack([P[:,0]/rx,(P[:,1]-cy)/ry],1); k=nrm(q); d=(k-1)*np.minimum(rx,ry)
    return np.maximum(d,np.maximum(S[0,0]-z,z-S[-1,0]))
def redes(f,lo,hi,h):
    """Surface nets de f(P)<0 en la caja lo..hi con celda h. Devuelve verts, triangulos."""
    ax=[np.arange(lo[i],hi[i]+h,h) for i in range(3)]; G=np.stack(np.meshgrid(*ax,indexing='ij'),-1); F=f(G.reshape(-1,3)).reshape(G.shape[:3])
    I=F<0; n=np.array(F.shape)-1; S=np.zeros((*n,3)); C=np.zeros(n)
    offs=[(i,j,k) for i in(0,1) for j in(0,1) for k in(0,1)]
    sl=lambda o:tuple(slice(o[d],o[d]+n[d]) for d in range(3))
    for a in offs:
        for d in range(3):
            if a[d]: continue
            b=list(a); b[d]=1; fa=F[sl(a)]; fb=F[sl(b)]; x=(fa<0)!=(fb<0)
            t=np.where(x,fa/np.where(x,fa-fb,1),0)
            p=np.array(a,float)+0*S; p[...,d]=t
            S+=p*x[...,None]; C+=x
    act=C>0; idx=-np.ones(n,int); idx[act]=np.arange(act.sum())
    cell=np.argwhere(act); V=np.array(lo)+(cell+S[act]/C[act][:,None])*h
    T=[]
    for d in range(3):
        u,v=[(1,2),(2,0),(0,1)][d]
        a=[slice(None)]*3; b=[slice(None)]*3; a[d]=slice(0,-1); b[d]=slice(1,None)
        x=np.argwhere(I[tuple(a)]!=I[tuple(b)])
        x=x[(x[:,u]>0)&(x[:,v]>0)&(x[:,u]<n[u])&(x[:,v]<n[v])]
        if not len(x): continue
        def q(du,dv):
            y=x.copy(); y[:,u]-=du; y[:,v]-=dv; return idx[y[:,0],y[:,1],y[:,2]]
        Q=np.stack([q(1,1),q(0,1),q(0,0),q(1,0)],1); inv=~I[x[:,0],x[:,1],x[:,2]]
        Q[inv]=Q[inv][:,::-1]
        T.append(np.concatenate([Q[:,[0,1,2]],Q[:,[0,2,3]]]))
    return V,np.concatenate(T)
def reduce(V,T,obj,suaviza=4):
    me=bpy.data.meshes.new('t'); me.from_pydata(V.tolist(),[],T.tolist()); bm=bmesh.new(); bm.from_mesh(me)
    for _ in range(suaviza): bmesh.ops.smooth_vert(bm,verts=bm.verts,factor=.5,use_axis_x=True,use_axis_y=True,use_axis_z=True)
    bm.to_mesh(me); bm.free()
    o=bpy.data.objects.new('t',me); bpy.context.scene.collection.objects.link(o)
    m=o.modifiers.new('d','DECIMATE'); m.ratio=min(1,obj/max(1,len(T))); m.use_collapse_triangulate=True
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles()
    V2=np.array([v.co[:] for v in e.vertices]); T2=np.array([t.vertices[:] for t in e.loop_triangles])
    bpy.data.objects.remove(o); bpy.data.meshes.remove(me); return V2,T2
def recorta(V,T,g):
    """Quita donde g>0 cortando los triangulos justo en g=0."""
    G=g(V); V=list(V); nuevo={}; out=[]
    def corte(i,j):
        k=(min(i,j),max(i,j))
        if k not in nuevo:
            a,b=k; t=G[a]/(G[a]-G[b]); nuevo[k]=len(V); V.append(V[a]+(V[b]-V[a])*t)
        return nuevo[k]
    for tri in T:
        s=[G[i]<=0 for i in tri]
        if all(s): out.append(tuple(tri)); continue
        if not any(s): continue
        pol=[]
        for k in range(3):
            i,j=tri[k],tri[(k+1)%3]
            if s[k]: pol.append(i)
            if s[k]!=s[(k+1)%3]: pol.append(corte(i,j))
        for k in range(1,len(pol)-1): out.append((pol[0],pol[k],pol[k+1]))
    V=np.array(V); T=np.array(out); u=np.unique(T); m=-np.ones(len(V),int); m[u]=np.arange(len(u)); return V[u],m[T]
def dobladillo(V,T,hondo=.0045,ancho=.014):
    """Da grosor a los bordes abiertos: vuelve la tela hacia dentro."""
    E={}
    for t in T:
        for k in range(3): E[(int(t[k]),int(t[(k+1)%3]))]=int(t[(k+2)%3])
    borde=[(a,b,c) for (a,b),c in E.items() if (b,a) not in E]
    N=np.zeros_like(V)
    fn=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]])
    for k in range(3): np.add.at(N,T[:,k],fn)
    N/=np.maximum(nrm(N),1e-12)[:,None]
    dentro={}
    for a,b,c in borde:
        for v in(a,b): dentro.setdefault(v,[]).append(V[c]-V[v])
    V=list(V); r1={}; r2={}; out=[tuple(t) for t in T]
    for v,l in dentro.items():
        d=np.mean(l,0); d-=N[v]*(d@N[v]); d/=max(np.linalg.norm(d),1e-9)
        r1[v]=len(V); V.append(V[v]-N[v]*hondo*.8-d*.001); r2[v]=len(V); V.append(V[v]-N[v]*hondo+d*ancho)
    for a,b,c in borde:
        out+=[(b,a,r1[a]),(b,r1[a],r1[b]),(r1[b],r1[a],r2[a]),(r1[b],r2[a],r2[b])]
    return np.array(V),np.array(out)

# ---------------------------------------------------------------- mallas por secciones
def secciones(C,R,lados,ejes=None,tapa=(False,False),fase=0):
    """C centros; R radios (r) o (ru,rv). ejes=(u,v) fijos opcionales. Normales hacia fuera."""
    C=[np.array(c,float) for c in C]; V=[]; T=[]; ref=None
    for i,c in enumerate(C):
        t=C[min(i+1,len(C)-1)]-C[max(i-1,0)]; t/=np.linalg.norm(t)
        if ejes: u=np.array(ejes[0],float); u-=t*(u@t); u/=np.linalg.norm(u)
        else:
            if ref is None: ref=np.array((1.,0,0)) if abs(t[0])<.9 else np.array((0,1.,0))
            u=ref-t*(ref@t); u/=np.linalg.norm(u); ref=u
        w=np.cross(t,u); r=R[i]; ru,rv=(r,r) if np.isscalar(r) else r
        for k in range(lados):
            a=2*math.pi*k/lados+fase; V.append(c+u*math.cos(a)*ru+w*math.sin(a)*rv)
    for i in range(len(C)-1):
        for k in range(lados):
            a=i*lados+k; b=i*lados+(k+1)%lados; T+=[(a,b,b+lados),(a,b+lados,a+lados)]
    for j,(s,quiere) in enumerate(((0,tapa[0]),(len(C)-1,tapa[1]))):
        if not quiere: continue
        r=R[s]; r=r if np.isscalar(r) else min(r); t=C[s]-C[s-1 if s else 1]; t/=np.linalg.norm(t)
        p=len(V); V.append(C[s]+t*r*.7)
        for k in range(lados):
            a=s*lados+k; b=s*lados+(k+1)%lados; T.append((a,b,p) if s else (b,a,p))
    return np.array(V),np.array(T)

def ss(a,b,x):
    t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def lin(c): return [(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for x in c]

# ---------------------------------------------------------------- persona
BASE=dict(altura=1.75,genero='h',complexion=1.0,piel=(.72,.52,.42),pelo=(.09,.06,.045),iris=(.23,.14,.07),
    camiseta='camiseta',pantalon='pantalon',color_camiseta=None,color_pantalon=None,detalle=True,semilla=3)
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
        b=W+u*.028+v*.030+n*.006; dr=u*.72+v*.52+n*.26; dr/=np.linalg.norm(dr); j['dedos']['Thumb']=(b,b+dr*.068,dr,.0115)
    lado(1); lado(-1)

    M=Malla(nombre); PESOS=[]; NORM=[]
    def grad(f,V,e=.0015):
        g=np.stack([f(V+np.eye(3)[i]*e)-f(V-np.eye(3)[i]*e) for i in range(3)],1)
        return g/np.maximum(nrm(g),1e-12)[:,None]
    def pon(V,T,m,peso,col=None,suave=True,normales=None):
        if not len(T): return
        u=np.unique(T); mp=-np.ones(len(V),int); mp[u]=np.arange(len(u)); V=np.array(V)[u]; T=mp[T]
        cols=None
        if col is not None: cols=[tuple(c) for c in (col[u] if isinstance(col,np.ndarray) else [col]*len(V))]
        W=peso(V)
        M.malla((V*esc).tolist(),T.tolist(),m,suave=suave,cols=cols); PESOS.extend(W)
        N=np.zeros((len(V),3))
        if normales is not None:
            idx=u<len(normales); N[idx]=normales[u[idx]]
        NORM.extend(N.tolist())

    # ---------- pesos
    def cuerpo(V):
        x,y,z=V[:,0],V[:,1],V[:,2]; N=len(V); W={}
        def add(n,w):
            W[n]=W.get(n,0)+w
        arm={}
        for s in(1,-1):
            j=J[s]; d=j['d']; q=V-j['S']; t=q@d; r=nrm(q-t[:,None]*d)
            arm[s]=(t, ss(-.045,.055,t)*(1-ss(.068,.105,r))*ss(.04,.09,x*s))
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

    # ---------- cabeza
    def campo_cabeza(P):
        d=elip(P,(0,.012,1.655),(.078,.094,.095))
        d=smin(d,elip(P,(0,-.012,1.620),(.067,.072,.088)),.03)
        jw=.90 if mu else 1.0
        d=smin(d,elip(P,(0,-.032,1.573),(.043*jw,.048,.040)),.028)
        for s in(1,-1):
            d=smin(d,cono(P,(0,-.055,1.541),(s*.053*jw,.000,1.576),.018,.021),.03)
            d=smin(d,elip(P,(s*.037,-.049,1.600),(.027,.025,.030)),.025)
            d=smin(d,elip(P,(s*.030*jw,-.030,1.570),(.027,.034,.028)),.03)
        d=smin(d,elip(P,(0,-.0600,1.5415),(.021*jw,.0145,.015)),.02)
        d=smin(d,cono(P,(0,.014,1.43),(0,.002,1.585),.056 if not mu else .051,.048 if not mu else .045),.022)
        for s in(1,-1):
            d=smin(d,cono(P,(s*.056,-.060,1.652),(s*.012,-.077,1.655),.008,.0085),.014)
            d=resta(d,elip(P,(s*.031,-.087,1.636),(.019,.020,.013)),.008)
        nk=.92 if mu else 1.0
        d=smin(d,cono(P,(0,-.078,1.642),(0,-.096,1.601),.0058,.0078*nk),.008)
        d=smin(d,elip(P,(0,-.0945,1.599),(.0095*nk,.0095,.0082)),.006)
        for s in(1,-1): d=smin(d,elip(P,(s*.0105*nk,-.0855,1.5965),(.0075,.0085,.0065)),.005)
        for s in(1,-1): d=resta(d,elip(P,(s*.0065,-.093,1.5895),(.0034,.0048,.0026)),.002)
        d=resta(d,cono(P,(-.021,-.080,1.5685),(.021,-.080,1.5685),.0022,.0022),.004)
        return d
    def sup(x,z):
        """y de la piel de la cara en (x,z)."""
        y=np.arange(-.13,0,.0006); P=np.stack([np.full_like(y,x),y,np.full_like(y,z)],1); d=campo_cabeza(P); i=np.argmax(d<0); return y[i]
    largo=mu
    def linea(V):
        x,y,z=V[:,0],V[:,1],V[:,2]; th=np.degrees(np.arctan2(np.abs(x),-(y-.01)))  # 0 frente, 180 nuca
        if largo: h=np.interp(th,[0,35,55,80,100,120,180],[1.700,1.690,1.668,1.625,1.515,1.505,1.50])
        else: h=np.interp(th,[0,30,45,62,75,86,100,115,140,180],[1.703,1.698,1.682,1.628,1.662,1.668,1.648,1.595,1.578,1.575])
        return h+.0035*np.sin(th*.55)-z
    V,T=redes(campo_cabeza,(-.10,-.125,1.425),(.10,.125,1.765),.0032 if hd else .006)
    V,T=recorta(V,T,lambda V:np.maximum(1.445-V[:,2],-linea(V)-(.022 if hd else .032)))
    V,T=reduce(V,T,3850 if hd else 580,3 if hd else 1)
    pon(V,T,'piel',cabeza_w,normales=grad(campo_cabeza,V))
    # orejas
    for s in(1,-1):
        n=13 if hd else 7; C=[]; R=[]
        for i in range(n):
            t=math.radians(-95+i*265/(n-1)); C.append((s*(.0765+.0055*math.cos(t/2)),.016+.0145*math.cos(t)-.003*math.sin(t),1.622+.027*math.sin(t))); R.append(.0048 if 1<i<n-2 else .0035)
        pon(*secciones(C,R,6 if hd else 4,tapa=(True,True)),'piel',cabeza_w)
        pon(*secciones([(s*.0735,.017,1.621),(s*.0785,.017,1.621)],[(.021,.014)]*2,10 if hd else 6,ejes=((0,0,1),(0,1,0)),tapa=(False,True)),'piel',cabeza_w)
    # ojos, parpados, cejas, labios
    iris=np.array(lin(p['iris']))
    for s in(1,-1):
        c=np.array((s*.0312,-.0655,1.6362)); R=.0124
        angs=[0,11,12.5,25,27,48,85,130] if hd else [0,13,25,27,75,130]; seg=14 if hd else 8
        V=[];C=[];T=[]
        for i,g in enumerate(angs):
            g=math.radians(g)
            col=(.004,.003,.003) if angs[i]<=(11 if hd else 0) else (tuple(iris) if angs[i]<=25 else (.55,.53,.50))
            if angs[i]==25: col=tuple(iris*.45)
            for k in range(seg):
                f=2*math.pi*k/seg; V.append(c+R*np.array((math.sin(g)*math.cos(f),-math.cos(g),math.sin(g)*math.sin(f)))); C.append(col)
        for i in range(len(angs)-1):
            for k in range(seg):
                q=i*seg+k; r=i*seg+(k+1)%seg
                if i: T.append((q,r+seg,r))
                T.append((q,q+seg,r+seg))
        T=np.array(T)
        # orientacion hacia fuera
        V=np.array(V); fn=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); T[np.einsum('ij,ij->i',fn,V[T].mean(1)-c)<0]=T[np.einsum('ij,ij->i',fn,V[T].mean(1)-c)<0][:,::-1]
        pon(V,T,'ojo',fijo('Head'),col=np.array(C))
        def arco(elev,r,n=9):
            L=[]
            for i in range(n):
                t=i/(n-1); az=math.radians(-66+132*t); el=math.radians(elev(t))
                L.append(c+r*np.array((math.sin(az)*math.cos(el),-math.cos(az)*math.cos(el),math.sin(el))))
            return L
        if hd:
            pon(*secciones(arco(lambda t:-3+33*math.sin(math.pi*t),R+.0012),[.0016,.0022,.0028,.003,.0031,.003,.0028,.0022,.0016],6,tapa=(True,True)),'piel',fijo('Head'))
            pon(*secciones(arco(lambda t:-5-26*math.sin(math.pi*t),R+.0008),[.0014,.0018,.0022,.0024,.0024,.0024,.0022,.0018,.0014],6,tapa=(True,True)),'piel',fijo('Head'))
            pon(*secciones(arco(lambda t:-3.5+29*math.sin(math.pi*t),R+.0032),[.0004,.0007,.0009,.001,.0011,.001,.001,.0008,.0005],4),'pelo',fijo('Head'))
        else:
            pon(*secciones(arco(lambda t:2+26*math.sin(math.pi*t),R+.0015,5),[.0012,.002,.0022,.002,.0012],4),'pelo',fijo('Head'))
        xs=np.linspace(.010,.053,8 if hd else 4)
        C=[(s*x,sup(s*x,z)-.0016,z) for x,z in zip(xs,1.6555+.0075*np.sin(np.linspace(.25,2.6,len(xs))))]
        rr=np.interp(np.linspace(0,1,len(xs)),[0,.3,.75,1],[.0024,.0030 if mu else .0038,.0023,.0008])
        pon(*secciones(C,[(r*.55,r) for r in rr],6 if hd else 4,ejes=((0,1,0),(0,0,1)),tapa=(True,True)),'pelo',fijo('Head'))
    labio=np.array(lin(p['piel']))*np.array((.86,.55,.55) if not mu else (.95,.40,.42))
    ancho=.0235
    for arriba in(1,0):
        n=11 if hd else 6; C=[];R=[]
        for i,x in enumerate(np.linspace(-ancho,ancho,n)):
            u=x/ancho; e=max(0,1-u*u)
            if arriba: z=1.5690+.0036*e**.7-.0012*math.exp(-(u/.16)**2); r=(.0007+.0030*e**.8)
            else: z=1.5682-.0050*e**.8; r=(.0007+.0041*e**.8)
            C.append((x,sup(x,z)-.0001+.0006*(1-e),z)); R.append((r*.62,r))
        pon(*secciones(C,R,8 if hd else 4,ejes=((0,1,0),(0,0,1)),tapa=(True,True)),'ojo',fijo('Head'),col=tuple(labio))

    # ---------- pelo
    def campo_pelo(P):
        x,y,z=P[:,0],P[:,1],P[:,2]
        base=np.minimum(campo_cabeza(P),elip(P,(0,.012,1.655),(.078,.094,.095)))
        g=(.0050 if hd else .0078)+.0095*ss(1.66,1.735,z)
        d=base-g
        d=smin(d,elip(P,(.006,-.030,1.722),(.066,.072,.036)),.02)
        if largo:
            d=smin(d,elip(P,(0,.030,1.655),(.100,.100,.105)),.03)
            d=smin(d,loft_sdf(P,[(1.485,.080,.050,.055),(1.52,.100,.064,.050),(1.58,.100,.075,.04),(1.66,.094,.09,.022)]),.03)
        ang=np.arctan2(x,y+.02)
        if hd: d+=.0022*np.sin(ang*26+z*120+np.sin(z*63+ang*5)*2)+.0012*np.sin(ang*51-z*210+x*90)
        else: d-=.003
        return d
    lo,hi=(-.125,-.135,1.42 if largo else 1.55),(.125,.155,1.785)
    V,T=redes(campo_pelo,lo,hi,.0042 if hd else .008)
    V,T=reduce(V,T,int((2600 if largo else 1650)*(1 if hd else .22)),1 if hd else 2)
    V,T=recorta(V,T,linea)
    if hd: V,T=dobladillo(V,T,.004,.006)
    peso_pelo=(lambda V:[({'Head':1.0} if v[2]>1.55 else {'Head':.6,'Neck':.4}) for v in V])
    pon(V,T,'pelo',peso_pelo)
    # mechones
    nm=(105 if hd else 0)
    base=V[(V[:,2]>1.675)&(~((V[:,1]<-.05)&(V[:,2]<1.712)))]
    elegidos=[]
    for i in rnd.sample(range(len(base)),len(base)):
        if len(elegidos)>=nm: break
        if all(np.linalg.norm(base[i]-q)>(.0125 if hd else .028) for q in elegidos): elegidos.append(base[i])
    cen=np.array((0,.012,1.65))
    for q in elegidos:
        n=q-cen; n/=np.linalg.norm(n)
        flujo=np.array((-.75 if q[0]<.028 else .55,-.45 if q[1]<0 else .5,-.15 if q[2]>1.72 else -.7))
        flujo+=np.array((rnd.uniform(-.25,.25),rnd.uniform(-.25,.25),rnd.uniform(-.2,.2)))
        flujo-=n*(flujo@n); flujo/=max(1e-6,np.linalg.norm(flujo)); l=rnd.uniform(.020,.032)*(1.3 if largo else 1)
        C=[q-n*.0035-flujo*.008,q+n*.0004+flujo*l*.4,q+flujo*l-n*(l*l*6+.0016)]
        w=np.cross(n,flujo)
        pon(*secciones(C,[(.0085,.0018),(.0068,.0019),(.0012,.0005)],4,ejes=(w,n)),'pelo',fijo('Head'),suave=hd)

    # ---------- camiseta
    cx=[(.925,.167,.128,.004),(.99,.156,.118,.004),(1.07,.142,.104,.004),(1.18,.156,.112,0),(1.28,.172,.117,-.004),(1.35,.178,.116,.002),(1.40,.162,.098,.008),(1.44,.122,.078,.012),(1.475,.078,.063,.012),(1.50,.060,.054,.012)]
    if mu: cx=[(.925,.170,.125,.006),(.99,.146,.108,.006),(1.07,.122,.090,.004),(1.18,.136,.100,-.002),(1.27,.148,.122,-.012),(1.34,.152,.106,0),(1.40,.142,.090,.008),(1.44,.108,.070,.012),(1.475,.068,.056,.012),(1.50,.052,.048,.012)]
    cx=[(z,x*K,y*K**(1.6 if z<1.2 else 1),c-(K-1)*.08*(1 if z<1.2 else 0)) for z,x,y,c in cx]
    rb=(K**.8)*(.86 if mu else 1)
    def campo_camiseta(P):
        x,y,z=P[:,0],P[:,1],P[:,2]
        d=loft_sdf(P,cx)
        for s in(1,-1):
            j=J[s]
            d=smin(d,cono(P,(s*.055,.014,1.425),(s*(SX-.012),.008,1.392),.046*rb,.049*rb),.045)
            d=smin(d,cono(P,j['S'],j['S']+j['d']*.20,.055*rb,.047*rb),.028)
        ang=np.arctan2(x,-y)
        d+=.0022*np.sin(z*105+2.5*np.sin(ang*2)+ang*1.3)*np.exp(-((z-1.035)/.055)**2)
        d+=.0030*np.sin((z*.8+np.abs(x)*.9)*150)*np.exp(-((z-1.29)/.05)**2)*ss(.08,.15,np.abs(x))
        d+=.0020*np.sin(ang*9+z*14)*ss(1.10,.96,z)
        return d
    def corta_camiseta(V):
        x,y,z=V[:,0],V[:,1],V[:,2]
        g=.938+.006*np.sin(np.arctan2(x,y)*3)-z
        r=np.sqrt(x*x+((y-.006)*1.05)**2); cuello=(.061 if not mu else .058)*(1 if K<1.1 else 1.06)
        g=np.maximum(g,np.minimum(cuello-r,(z-(1.452+.55*np.minimum(y,.03)))*1.0))
        for s in(1,-1):
            j=J[s]; q=V-j['S']; t=q@j['d']; rr=nrm(q-t[:,None]*j['d'])
            g=np.maximum(g,np.where((rr<.10)&(x*s>.12),t-.158,-1))
        return g
    V,T=redes(campo_camiseta,(-.36,-.18,.90),(.36,.18,1.52),.0075 if hd else .014)
    V,T=reduce(V,T,2650 if hd else 480,2 if hd else 1)
    V,T=recorta(V,T,corta_camiseta)
    E={(int(t[k]),int(t[(k+1)%3])) for t in T for k in range(3)}
    sig={a_:b_ for a_,b_ in E if (b_,a_) not in E and V[a_][2]>1.40 and abs(V[a_][0])<.09}
    vistos=set(); lazo=[]
    for ini in sig:
        l=[]; v_=ini
        while v_ in sig and v_ not in vistos: vistos.add(v_); l.append(v_); v_=sig[v_]
        if len(l)>len(lazo): lazo=l
    if len(lazo)>6:
        L=V[lazo+lazo[:1]]; ac=np.concatenate([[0],np.cumsum(nrm(np.diff(L,axis=0)))]); n_=28 if hd else 12
        C=np.stack([np.interp(np.linspace(0,ac[-1],n_+1),ac,L[:,k]) for k in range(3)],1)
        for _ in range(2): C[:-1]=(C[:-1]*2+np.roll(C[:-1],1,0)+np.roll(C[:-1],-1,0))/4; C[-1]=C[0]
        pon(*secciones(C,[.0058]*len(C),6 if hd else 4),p['camiseta'],cuerpo)
    nc=grad(campo_camiseta,V)
    V,T=dobladillo(V,T,.0045,.012)
    pon(V,T,p['camiseta'],cuerpo,normales=nc)

    # ---------- pantalon corto
    px=[(.815,.070,.070,.012),(.86,.138,.100,.012),(.90,.160,.114,.012),(.95,.146,.104,.006),(1.00,.130,.094,.005),(1.03,.130,.094,.005)]
    if mu: px=[(.815,.072,.072,.012),(.86,.152,.106,.012),(.90,.174,.118,.012),(.95,.152,.104,.008),(1.00,.118,.086,.006),(1.03,.118,.086,.006)]
    px=[(z,x*K,y*K**1.3,c) for z,x,y,c in px]
    largo_p=.555 if not mu else .60
    def campo_pantalon(P):
        x,y,z=P[:,0],P[:,1],P[:,2]
        d=loft_sdf(P,px)
        piernas=np.minimum(*[cono(P,(s*.084,.010,.905),(s*.097,.000,largo_p-.04),.079*K*(1.02 if mu else 1),.0615*K) for s in(1,-1)])
        d=smin(d,piernas,.022)
        d=np.maximum(d,np.where(z<.80,.0045-np.abs(x),-1))
        ang=np.arctan2(x,-y)
        d+=.0032*np.sin((z-np.abs(x)*.75)*150)*np.exp(-((z-.845)/.045)**2)*ss(.02,-.06,y)
        d+=.0022*np.sin(z*95+np.sin(np.abs(x)*70)*2+ang)*np.exp(-((z-.64)/.06)**2)
        return d
    V,T=redes(campo_pantalon,(-.22,-.16,largo_p-.03),(.22,.17,1.035),.0075 if hd else .014)
    V,T=reduce(V,T,1500 if hd else 320,2 if hd else 1)
    V,T=recorta(V,T,lambda V:np.maximum(largo_p-V[:,2],V[:,2]-1.012))
    nc=grad(campo_pantalon,V)
    V,T=dobladillo(V,T,.0045,.014)
    pon(V,T,p['pantalon'],cuerpo,normales=nc)

    # ---------- brazos y manos
    lb=12 if hd else 6; rk=K**.8*(.95 if mu else 1.11)
    for s in(1,-1):
        j=J[s]; S,E,W,d=j['S'],j['E'],j['W'],j['d']; v,n=j['v'],j['n']
        ts=[.095,.15,.22,.262,.285,.31,.35,.40,.47,.525,.542,.553]
        rs=[(.031,.033),(.0365,.0385),(.037,.0385),(.033,.035),(.033,.035),(.036,.037),(.040,.037),(.036,.032),(.0285,.023),(.0285,.020),(.0285,.0175),(.027,.016)]
        if not hd: ts=[ts[i] for i in(0,2,4,6,8,10,11)]; rs=[rs[i] for i in(0,2,4,6,8,10,11)]
        C=[S+(E-S)*(t/.285) if t<=.285 else E+(W-E)*((t-.285)/.26) for t in ts]
        rs=[(a_*rk,b_*rk) for a_,b_ in rs]
        V,T=secciones(C,rs,lb,ejes=(v,n))
        pon(V,T,'piel',cuerpo)
        P_='Left' if s>0 else 'Right'
        def peso_mano(V,P_=P_,S=S,d=d):
            t=(V-S)@d; h=ss(.525,.562,t)
            return [{P_+'Hand':float(a_),P_+'ForeArm':float(1-a_)} if a_<.999 else {P_+'Hand':1.0} for a_ in h]
        C=[W-d*.012,W+d*.018,W+d*.048,W+d*.076,W+d*.092]
        R=[(.028,.018),(.035,.0170),(.042,.0148),(.042,.0118),(.036,.0075)]
        C[1]=C[1]+v*.004+n*.001
        V,T=secciones(C,[(a_*(rk**.6),b_*(rk**.6)) for a_,b_ in R],lb,ejes=(v,n),tapa=(False,True))
        pon(V,T,'piel',peso_mano)
        # eminencia del pulgar
        pon(*secciones([W+d*.006+v*.018+n*.004,W+d*.030+v*.027+n*.008,W+d*.052+v*.034+n*.008],[.011,.0135,.009],8 if hd else 5,tapa=(True,True)),'piel',peso_mano)
        for nm_ in DEDOS:
            b,t_,dr,r=j['dedos'][nm_]; r*=(rk**.5); L=np.linalg.norm(t_-b)
            fs=[-.14,.08,.36,.48,.68,.90,1.0] if nm_!='Thumb' else [-.1,.15,.45,.62,.82,.95,1.0]
            rr=[1.06,1.0,.90,.93,.82,.80,.55]
            if not hd: fs=[-.14,.45,1.0]; rr=[1.1,.95,.65]
            C=[b+(t_-b)*f+n*(.10*L*max(0,f-.3)**2) for f in fs]
            V,T=secciones(C,[r*x_ for x_ in rr],7 if hd else 4,tapa=(False,True))
            hueso=P_+'Hand'+nm_
            def pd(V,hueso=hueso,b=b,dr=dr,P_=P_):
                t=(V-b)@dr; h=ss(-.008,.014,t)
                return [{hueso:float(a_),P_+'Hand':float(1-a_)} if a_<.999 else {hueso:1.0} for a_ in h]
            pon(V,T,'piel',pd)
            if hd:
                q=b+(t_-b)*.86-n*(r*.64)+n*(.10*L*.3); 
                pon(*secciones([q-dr*.006,q,q+dr*.007],[(r*.45,.0012),(r*.55,.0018),(r*.3,.001)],6,ejes=(v,n),tapa=(True,True)),'ojo',fijo(hueso),col=tuple(np.array(lin(p['piel']))*np.array((1.08,.9,.9))))

    # ---------- piernas
    for s in(1,-1):
        j=J[s]; H,Kn,A=j['H'],j['K'],j['A']
        zs=[.66,.60,.545,.515,.49,.455,.40,.345,.27,.19,.125,.085,.062]
        rs=[.058,.054,.0465,.0475,.045,.046,.0535,.051,.040,.031,.031,.033,.030]
        dy=[0,0,-.002,-.006,-.004,.004,.012,.011,.006,.002,0,0,0]
        if not hd: ix=(0,2,4,6,8,10,12); zs=[zs[i] for i in ix]; rs=[rs[i] for i in ix]; dy=[dy[i] for i in ix]
        C=[]
        for z,y_ in zip(zs,dy):
            q=Kn+(H-Kn)*((z-Kn[2])/(H[2]-Kn[2])) if z>Kn[2] else A+(Kn-A)*((z-A[2])/(Kn[2]-A[2]))
            C.append(q+np.array((0,y_,0)))
        V,T=secciones(C,[(r*K**.7*(1.02 if mu else 1.09),r*K**.7*(1.04 if mu else 1.11)) for r in rs],lb,ejes=((1,0,0),(0,1,0)))
        fn=np.cross(V[T[0,1]]-V[T[0,0]],V[T[0,2]]-V[T[0,0]])
        if fn@(V[T[0]].mean(0)-C[0])<0: T=T[:,::-1]
        pon(V,T,'piel',cuerpo)
        # calcetin
        V,T=secciones([(A[0],A[1],.055),(A[0],A[1],.092),(A[0],A[1],.114),(A[0],A[1],.118)],[c_*K**.7*(1.02 if mu else 1.09) for c_ in (.038,.0372,.0378,.031)],lb,ejes=((1,0,0),(0,1,0)))
        pon(V,T,'metal_blanco',cuerpo)

    # ---------- zapatillas
    for s in(1,-1):
        cxz=s*.101
        P_='Left' if s>0 else 'Right'
        def peso_pie(V,P_=P_):
            h=ss(-.065,-.115,V[:,1])
            return [{P_+'Foot':float(1-a_),P_+'ToeBase':float(a_)} if 0.001<a_<.999 else ({P_+'ToeBase':1.0} if a_>=.999 else {P_+'Foot':1.0}) for a_ in h]
        def campo(P,cxz=cxz,s=s):
            d=elip(P,(cxz-s*.001,.020,.060),(.045,.060,.050))
            d=smin(d,cono(P,(cxz,.008,.060),(cxz+s*.003,-.092,.039),.044,.039),.025)
            d=smin(d,elip(P,(cxz+s*.004,-.113,.033),(.048,.060,.029)),.02)
            return d
        def corta(V,cxz=cxz):
            x,y,z=V[:,0],V[:,1],V[:,2]
            return np.maximum(.026-z,np.minimum(.040-np.sqrt((x-cxz)**2+((y-.014)*.85)**2),z-(.092+.25*np.maximum(y-.02,0))))
        V,T=redes(campo,(cxz-.07,-.20,.0),(cxz+.07,.10,.13),.0055 if hd else .010)
        V,T=reduce(V,T,480 if hd else 100,1)
        V,T=recorta(V,T,corta)
        nc=grad(campo,V)
        V,T=dobladillo(V,T,.004,.008)
        pon(V,T,'zapatilla',peso_pie,normales=nc)
        # suela
        n=22 if hd else 8
        def anillo(z,m,levanta=True):
            L=[]
            for k in range(n):
                t=2*math.pi*k/n; c,sn=math.cos(t),math.sin(t)
                y=-.048+.136*math.copysign(abs(sn)**.85,sn)
                w=np.interp(y,[-.185,-.12,-.04,.04,.088],[.046,.052,.043,.045,.042])
                x=cxz+s*.004*ss(.0,-.15,y)+w*math.copysign(abs(c)**.75,c)*m
                L.append((x,-.048+(y+.048)*m,z+(.012*max(0,(-.13-y)/.055) if levanta else 0)))
            return L
        def banda(a_,b_,mt):
            V=np.array(a_+b_); T=[]
            for k in range(n):
                q=(k+1)%n; T+=[(k,q,n+q),(k,n+q,n+k)]
            pon(V,np.array(T),mt,peso_pie,suave=True)
        R=[anillo(.000,.90),anillo(.006,.995),anillo(.011,1.015),anillo(.024,1.0),anillo(.031,.93),anillo(.033,.78)]
        for i,mt in enumerate(('goma','goma','zapatilla','tela_gris' if hd else 'zapatilla','zapatilla')): banda(R[i],R[i+1],mt)
        for ring,sg in((R[0],-1),(R[-1],1)):
            V=np.array(ring+[tuple(np.mean(ring,0))]); T=np.array([(k,(k+1)%n,n) if sg>0 else ((k+1)%n,k,n) for k in range(n)])
            pon(V,T,'goma' if sg<0 else 'zapatilla',peso_pie,suave=False)
        if hd:
            for i in range(4):
                y=-.030-.022*i
                def alto(x,y):
                    z=np.arange(.14,.02,-.001); P=np.stack([np.full_like(z,x),np.full_like(z,y),z],1); return z[np.argmax(campo(P)<0)]+.0016
                xs=np.linspace(cxz-.019,cxz+.019,5)
                pon(*secciones([(x,y-(x-cxz)*.25*(1 if i%2 else -1),alto(x,y)) for x in xs],[.0024]*5,4,tapa=(True,True)),'metal_blanco',peso_pie)

    # ---------- armadura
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
    assert len(o.data.vertices)==len(PESOS),(len(o.data.vertices),len(PESOS))
    G={b.name:o.vertex_groups.new(name=b.name) for b in arm.bones}
    for i,w in enumerate(PESOS):
        for n,v in w.items():
            if v>0: G[n].add([i],v,'REPLACE')
    o.parent=ao; m=o.modifiers.new('esq','ARMATURE'); m.object=ao
    col={'piel':list(p['piel']),'pelo':list(p['pelo'])}
    if p['color_camiseta']: col[p['camiseta']]=list(p['color_camiseta'])
    if p['color_pantalon']: col[p['pantalon']]=list(p['color_pantalon'])
    ao['colores']=col; ao['altura']=p['altura']
    for m_ in o.data.materials:
        if m_.name in col:
            b=next(x for x in m_.node_tree.nodes if x.type=='BSDF_PRINCIPLED')
            if not b.inputs['Base Color'].is_linked: b.inputs['Base Color'].default_value=lin(col[m_.name])+[1]
    return ao,o

PERSONAS={
 'personaje':dict(),
 'gente1':dict(genero='m',altura=1.65,complexion=1.0,detalle=False,piel=(.80,.60,.48),pelo=(.19,.10,.05),camiseta='tela_coral',pantalon='tela_azul',semilla=11),
 'gente2':dict(altura=1.80,complexion=1.14,detalle=False,piel=(.52,.35,.25),pelo=(.035,.028,.025),camiseta='tela_petroleo',pantalon='tela_gris',semilla=7),
}
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    solo=next((a.split('=')[1] for a in args if a.startswith('solo=')),None)
    for nombre,par in PERSONAS.items():
        if solo and nombre!=solo: continue
        limpia(); ao,o=persona(nombre,**par)
        exporta([ao,o],os.path.join(RAIZ,'web','glb',nombre+'.glb'),export_skins=True,export_extras=True)
        if 'foto' in args:
            d=os.path.join(RAIZ,'_capturas','personaje-blender-'+nombre)
            foto(d+'-cara.png',(.28,-.62,1.66),(0,0,1.62),lente=70,muestras=32)
            foto(d+'.png',(1.4,-3.3,1.15),(0,0,.89),lente=60,muestras=32,w=640,h=960)
