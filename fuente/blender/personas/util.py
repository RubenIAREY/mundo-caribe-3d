"""Piezas sueltas: cintas, mechones, proyeccion sobre una malla y cajas biseladas."""
import math,numpy as np,bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from base import nrm

def uni(v): v=np.asarray(v,float); return v/max(np.linalg.norm(v),1e-12)
def orienta(V,T,centros):
    """Cada triangulo mira hacia fuera respecto a su centro de referencia."""
    V=np.asarray(V,float); T=np.array(T,int); fn=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]])
    m=np.einsum('ij,ij->i',fn,V[T].mean(1)-centros)<0; T[m]=T[m][:,::-1]; return V,T
def cinta(pts,fuera,perfil,cerrada=False,anchos=None,tapas=True):
    """Barre un perfil [(hacia fuera, de lado)] por una linea; fuera = normal en cada punto."""
    P=np.array(pts,float); N=np.array(fuera,float); n=len(P); m=len(perfil); V=[]; T=[]; C=[]
    for i in range(n):
        t=uni(P[(i+1)%n if cerrada else min(i+1,n-1)]-P[(i-1)%n if cerrada else max(i-1,0)])
        o=uni(N[i]-t*(N[i]@t)); b=np.cross(o,t); a=1 if anchos is None else anchos[i]
        for q,u in perfil: V.append(P[i]+o*q*a+b*u*a)
    centro=[np.mean(V[i*m:(i+1)*m],0) for i in range(n)]
    for i in range(n if cerrada else n-1):
        j=(i+1)%n
        for k in range(m):
            a,b_,c,d=i*m+k,i*m+(k+1)%m,j*m+(k+1)%m,j*m+k
            T+=[(a,b_,c),(a,c,d)]; C+=[(centro[i]+centro[j])/2]*2
    if tapas and not cerrada and m>2:
        for i,o_ in((0,1),(n-1,n-2)):
            for k in range(1,m-1): T.append((i*m,i*m+k,i*m+k+1)); C.append(centro[o_])
    return orienta(V,T,np.array(C))
def mechon(pts,fuera,anchos,gruesos):
    """Mechon cerrado de seccion triangular acabado en punta. Devuelve V,T,normales suaves."""
    P=np.array(pts,float); N=np.array(fuera,float); n=len(P)-1; V=[]; NN=[]; T=[]; C=[]; centro=[]
    for i in range(n):
        t=uni(P[i+1]-P[max(i-1,0)]); o=uni(N[i]-t*(N[i]@t)); b=np.cross(o,t); w=anchos[i]/2; g=gruesos[i]
        V+=[P[i]-b*w,P[i]+o*g,P[i]+b*w]; NN+=[uni(o-b*1.0),o,uni(o+b*1.0)]; centro.append(P[i]+o*g*.3)
    V.append(P[n]); NN.append(uni(N[n])); tip=len(V)-1
    for i in range(n-1):
        for k in range(3):
            a,b_=i*3+k,i*3+(k+1)%3
            T+=[(a,b_,b_+3),(a,b_+3,a+3)]; C+=[(centro[i]+centro[i+1])/2]*2
    for k in range(3): T.append(((n-1)*3+k,(n-1)*3+(k+1)%3,tip)); C.append(centro[n-1])
    V,T=orienta(V,T,np.array(C)); return V,T,np.array(NN)
class Sup:
    def __init__(s,V,T): s.b=BVHTree.FromPolygons(np.asarray(V).tolist(),np.asarray(T).tolist())
    def rayo(s,o,d,largo=1.5):
        h,n,_,_=s.b.ray_cast(Vector(np.asarray(o,float)),Vector(uni(d)),largo)
        if h is None: return None,None
        n=np.array(n); n=-n if n@uni(d)>0 else n
        return np.array(h),n
    def linea(s,origenes,d,alza=.0015):
        """Proyecta una lista de puntos con la direccion d. Devuelve puntos y normales."""
        P=[];N=[]
        for o in origenes:
            h,n=s.rayo(o,d)
            if h is not None: P.append(h+n*alza); N.append(n)
        return P,N
    def cerca(s,q):
        h,n,_,_=s.b.find_nearest(Vector(np.asarray(q,float))); return np.array(h),np.array(n)
def lazos(V,T):
    """Bordes abiertos de una malla como lazos cerrados de indices."""
    E={(int(t[k]),int(t[(k+1)%3])) for t in T for k in range(3)}
    sig={}
    for a,b in E:
        if (b,a) not in E: sig[a]=b
    vistos=set(); out=[]
    for ini in list(sig):
        l=[];v=ini
        while v in sig and v not in vistos: vistos.add(v); l.append(v); v=sig[v]
        if len(l)>5: out.append(l)
    return out
def remuestra(L,n,suaviza=2):
    """Lazo cerrado L (puntos) repartido en n puntos iguales y suavizado."""
    L=np.vstack([L,L[:1]]); ac=np.concatenate([[0],np.cumsum(nrm(np.diff(L,axis=0)))])
    C=np.stack([np.interp(np.linspace(0,ac[-1],n,endpoint=False),ac,L[:,k]) for k in range(3)],1)
    for _ in range(suaviza): C=(C*2+np.roll(C,1,0)+np.roll(C,-1,0))/4
    return C
def caja(c,medio,u=(1,0,0),v=(0,1,0),bisel=.004,seg=1):
    """Caja biselada de centro c, medios lados en la base (u, v, u x v)."""
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=2)
    for q in bm.verts: q.co.x*=medio[0]; q.co.y*=medio[1]; q.co.z*=medio[2]
    if bisel: bmesh.ops.bevel(bm,geom=list(bm.edges),offset=bisel,segments=seg,profile=.5,affect='EDGES')
    bmesh.ops.triangulate(bm,faces=bm.faces); bm.verts.index_update()
    V=np.array([q.co[:] for q in bm.verts]); T=np.array([[q.index for q in f.verts] for f in bm.faces]); bm.free()
    u=uni(u); v=uni(np.asarray(v,float)-u*(np.asarray(v,float)@u)); w=np.cross(u,v)
    return np.asarray(c)+V[:,:1]*u+V[:,1:2]*v+V[:,2:]*w,T

def mechon_fino(pts,fuera,anchos,gruesos):
    """Mechon en cinta de dos caras en tejadillo, acabado en punta. 4 triangulos por tramo."""
    P=np.array(pts,float); N=np.array(fuera,float); n=len(P)-1; V=[]; T=[]
    for i in range(n):
        t=uni(P[i+1]-P[max(i-1,0)]); o=uni(N[i]-t*(N[i]@t)); b=np.cross(o,t); w=anchos[i]/2
        V+=[P[i]-b*w,P[i]+o*gruesos[i],P[i]+b*w]
    V.append(P[n]); tip=len(V)-1
    for i in range(n-1):
        for k in (0,1):
            a=i*3+k; T+=[(a,a+1,a+4),(a,a+4,a+3)]
    for k in (0,1): T.append(((n-1)*3+k,(n-1)*3+k+1,tip))
    V=np.array(V); T=np.array(T); fn=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]])
    ref=N[np.minimum(T.min(1)//3,n)]; m=np.einsum('ij,ij->i',fn,ref)<0; T[m]=T[m][:,::-1]
    return V,T
