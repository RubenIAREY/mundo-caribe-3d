"""Funciones comunes (copiadas de personas2): campos de distancia, surface nets, reduccion, recortes, secciones."""
import bpy,bmesh,sys,os,math,random
sys.dont_write_bytecode=True
import numpy as np
from mathutils import Vector
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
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
def tubo_sdf(P,pts,rs):
    d=None
    for i in range(len(pts)-1):
        c=cono(P,pts[i],pts[i+1],rs[i],rs[i+1]); d=c if d is None else np.minimum(d,c)
    return d
def por_trozos(f,P,n=600000):
    return np.concatenate([f(P[i:i+n]) for i in range(0,len(P),n)])
def redes(f,lo,hi,h):
    """Surface nets de f(P)<0 en la caja lo..hi con celda h. Devuelve verts, triangulos."""
    ax=[np.arange(lo[i],hi[i]+h,h) for i in range(3)]; G=np.stack(np.meshgrid(*ax,indexing='ij'),-1); F=por_trozos(f,G.reshape(-1,3)).reshape(G.shape[:3])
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
def reduce(V,T,obj,suaviza=4,menos=None,fuerza=.3):
    me=bpy.data.meshes.new('t'); me.from_pydata(V.tolist(),[],T.tolist()); bm=bmesh.new(); bm.from_mesh(me)
    for _ in range(suaviza): bmesh.ops.smooth_vert(bm,verts=bm.verts,factor=.5,use_axis_x=True,use_axis_y=True,use_axis_z=True)
    bm.to_mesh(me); bm.free()
    o=bpy.data.objects.new('t',me); bpy.context.scene.collection.objects.link(o)
    m=o.modifiers.new('d','DECIMATE'); m.ratio=min(1,obj/max(1,len(T))); m.use_collapse_triangulate=True
    if menos is not None:
        g=o.vertex_groups.new(name='m'); w=menos(np.array([v.co[:] for v in me.vertices]))
        for i,x in enumerate(w): g.add([i],float(x),'REPLACE')
        m.vertex_group='m'; m.vertex_group_factor=fuerza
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
    V=np.array(V); T=np.array(out,int).reshape(-1,3); u=np.unique(T); m=-np.ones(len(V),int); m[u]=np.arange(len(u)); return V[u],m[T]
def dobladillo(V,T,hondo=.0045,ancho=.014,salta=None):
    """Da grosor a los bordes abiertos: vuelve la tela hacia dentro."""
    E={}
    for t in T:
        for k in range(3): E[(int(t[k]),int(t[(k+1)%3]))]=int(t[(k+2)%3])
    borde=[(a,b,c) for (a,b),c in E.items() if (b,a) not in E and not (salta and salta(V[a]))]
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

def cresta(f): return (1-np.abs(np.sin(f/2)))**2-.33
def ss(a,b,x):
    t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def lin(c): return [(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for x in c]


def suaviza_borde(V,T,it=4):
    """Alisa los lazos abiertos de una malla (quita los dientes que deja recortar)."""
    E={(int(t[k]),int(t[(k+1)%3])) for t in T for k in range(3)}
    ab=[(a,b) for a,b in E if (b,a) not in E]; vec={}
    for a,b in ab: vec.setdefault(a,[]).append(b); vec.setdefault(b,[]).append(a)
    V=np.array(V)
    for _ in range(it):
        N=V.copy()
        for v,l in vec.items():
            if len(l)==2: N[v]=V[v]*.5+(V[l[0]]+V[l[1]])*.25
        V=N
    return V
