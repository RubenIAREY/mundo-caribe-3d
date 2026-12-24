"""chichen2: templos mas fieles. Sale en web/glb/nuevo_chichen/.
Zona arqueologica (mediodia). Origen = centro de El Castillo; x este, y norte. blender -b --factory-startup -P blender/chichen.py"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from comun import *
from mathutils import noise
import numpy as np
R=random.Random(7); rad=math.radians
# estado del azar del guion original en dos puntos, para que todo lo que no se toca (y sus posiciones) salga igual
_src=open(os.path.join(RAIZ,'blender','chichen.py'),encoding='utf8').read().split('# ---------- LAS MIL COLUMNAS')[0]
_src=_src.replace('# ---------- GRAN JUEGO','_S1=R.getstate()\n# ---------- GRAN JUEGO').replace('# ---------- VENUS','_S2=R.getstate()\n# ---------- VENUS')
_o={'__file__':os.path.join(RAIZ,'blender','chichen.py'),'__name__':'orig'}; exec(compile(_src,'orig','exec'),_o); S1,S2=_o['_S1'],_o['_S2']; del _o
SAL=RAIZ+'/web/glb/nuevo_chichen/'; os.makedirs(SAL,exist_ok=True)
PH=.36; PE=.18      # alto de la plataforma de las columnas y de cada peldano
limpia()
OB=[]; col=Malla('col'); I={}; PIEZAS=[]
def pon(n,x,y,z=0,g=0,e=1): I.setdefault(n,[]).append([round(x,3),round(y,3),round(z,3),round(g,4),round(e,3)])
def T(x,y,z=0,g=0): return Matrix.Translation((x,y,z))@Matrix.Rotation(g,4,'Z')
# ---------- color (mugre y manchas de agua por vertice)
def ru(p,s): return noise.noise(Vector((p[0]*s[0],p[1]*s[1],p[2]*s[2])))
def tinte(p,base=.9,sucio=0.0):
    a=ru(p,(.9,.9,.12))+.5*ru(p,(2.3,2.3,.3)); b=ru(p,(.09,.09,.13)); c=ru(p,(.035,.035,.05))
    k=max(0,min(1,(a-.3)*1.3+(b-.15)*1.1+sucio+max(0,ru((p[0]+31,p[1],p[2]),(.11,.11,.05))-.12)*2.2*(.7+.5*a))); g=max(0,min(1,(c+.05)*2.2))
    r=(base,base*.975,base*.94)
    r=(r[0]*(1-.12*g),r[1]*(1-.12*g),r[2]*(1-.11*g))
    return tuple(min(1,r[i]*(1-k*(.5,.49,.46)[i])) for i in range(3))
def cara_c(m,pts,mt,base=.9,sucio=0.0): m.cara(pts,mt,col=[tinte(p,base,sucio) for p in pts])
# ---------- contorno rectangular de esquinas redondeadas (sentido antihorario)
def contorno(cara,u,hx,hy,r):
    """cara 0=norte 1=oeste 2=sur 3=este; u en [0,1] recta; devuelve punto y normal"""
    if cara==0: return Vector(((hx-r)-2*(hx-r)*u,hy,0)),Vector((0,1,0))
    if cara==1: return Vector((-hx,(hy-r)-2*(hy-r)*u,0)),Vector((-1,0,0))
    if cara==2: return Vector((-(hx-r)+2*(hx-r)*u,-hy,0)),Vector((0,-1,0))
    return Vector((hx,-(hy-r)+2*(hy-r)*u,0)),Vector((1,0,0))
def esquina(k,u,hx,hy,r):
    cx,cy=((-1,1),(-1,-1),(1,-1),(1,1))[k]; a=rad(90+90*k+90*u); n=Vector((math.cos(a),math.sin(a),0))
    return Vector((cx*(hx-r),cy*(hy-r),0))+n*r,n
def muro(m,M,z0,z1,h0,h1,r=.6,curso=.38,largo=(.55,1.3),prof=None,salta=None,desg=None,mt='piedra_maya',base=.9,sucio=None,nucleo=True,caras=(0,1,2,3),juntas=None):
    """Muro de sillares. h0/h1=(hx,hy) abajo y arriba. prof(cara,u,z)->salida del sillar; desg(cara)->0..1 erosion."""
    curso*=1.23; largo=(largo[0]*1.22,largo[1]*1.22)
    nc=max(1,round((z1-z0)/curso)); dz=(z1-z0)/nc
    def med(z): t=(z-z0)/(z1-z0); return h0[0]+(h1[0]-h0[0])*t,h0[1]+(h1[1]-h0[1])*t
    if nucleo:
        for k in caras:
            P_=[M@(contorno(k,uu,hx-.42,hy-.42,0)[0]+Vector((0,0,zz))) for uu,zz,hx,hy in((0,z0,*h0),(1,z0,*h0),(1,z1,*h1),(0,z1,*h1))]
            m.cara(P_,mt,col=[tinte(p,.5) for p in P_])
    tramos=[]
    for k in range(4):
        if k in caras: tramos.append(('c',k))
        if r>0 and (k in caras or (k+1)%4 in caras): tramos.append(('e',(k+1)%4 if False else k))
    for tipo,k in tramos:
        e=(desg or (lambda c:0))(k)
        for j in range(nc):
            za,zb=z0+j*dz,z0+(j+1)*dz
            if tipo=='c':
                Lc=2*((h0[0] if k%2==0 else h0[1])-r); u=0; cortes=[0]
                while u<1-1e-6:
                    u+=R.uniform(*largo)/max(.1,Lc)
                    if u>1-.4*largo[0]/max(.1,Lc): u=1
                    cortes.append(min(1,u))
                if juntas:
                    jj=[x for x in juntas(k,(z0+z1)/2,za+dz/2) if 0<x<1]
                    cortes=sorted([c for c in cortes if all(abs(c-x)*Lc>.3 for x in jj)]+jj)
                fn=contorno
            else:
                cortes=[0,.5,1]; fn=esquina; Lc=r*1.57
            for ua,ub in zip(cortes,cortes[1:]):
                um,zm=(ua+ub)/2,(za+zb)/2; kk=k
                if salta and tipo=='c' and salta(kk,um,zm): continue
                d=prof(kk,um,zm) if prof and tipo=='c' else (prof(kk,-1,zm) if prof else 0)
                d+=R.uniform(-.008,.008)-e*(R.random()**2*.11+(.2 if R.random()<e*.05 else 0))
                pat=0
                if e>.3:
                    hx_,hy_=med(zm); pm=M@(fn(k,um,hx_,hy_,r)[0]+Vector((0,0,zm))); pat=min(.34,max(0,ru(pm,(.2,.2,.3))+.35*ru(pm,(.8,.8,.9))-.02)*e*1.3); d-=pat*R.uniform(.7,1.1)
                g=.009+e*R.random()*.045+pat*.12; gu=g/max(.1,Lc); gu=min(gu,(ub-ua)*.3)
                F=[];B=[]
                for uu,zz,fu,fz in((ua,za,1,1),(ub,za,-1,1),(ub,zb,-1,-1),(ua,zb,1,-1)):
                    hx,hy=med(zz); p,n=fn(k,uu,hx,hy,r); B.append(M@(p+n*(d-.22)+Vector((0,0,zz))))
                    hx,hy=med(zz+fz*g); p,n=fn(k,uu+fu*gu,hx,hy,r)
                    F.append(M@(p+n*(d+R.uniform(-.006,.006)-e*R.random()*.035-pat*R.random()*.3)+Vector((0,0,zz+fz*(g+pat*R.random()*.2)))))
                s=(sucio(kk,um,zm) if sucio else 0)+e*.05+pat*1.1
                t=base*R.uniform(.93,1.06); cf=[tinte(p,t,s) for p in F]; cb=[tinte(p,t*.92,s) for p in B]
                m.cara(F,mt,col=cf)
                for i in range(4):
                    q=(i+1)%4
                    if i==2 and za>1.9: continue     # canto de arriba: no se ve desde el suelo
                    m.cara([B[i],B[q],F[q],F[i]],mt,col=[cb[i],cb[q],cf[q],cf[i]])
def tapa(m,M,z,hx,hy,hxi=0,hyi=0,paso=1.3,mt='piedra_maya',base=.93):
    """Losas irregulares encima (anillo entre (hxi,hyi) y (hx,hy))."""
    def rect(x0,y0,x1,y1):
        nx=max(1,round((x1-x0)/paso)); ny=max(1,round((y1-y0)/paso))
        V={}
        for i in range(nx+1):
            for j in range(ny+1):
                bx=0<i<nx; by=0<j<ny
                V[i,j]=Vector((x0+(x1-x0)*i/nx+(R.uniform(-.2,.2) if bx else 0),y0+(y1-y0)*j/ny+(R.uniform(-.2,.2) if by else 0),z+(R.uniform(-.025,.02) if bx and by else 0)))
        for i in range(nx):
            for j in range(ny):
                q_=[M@V[i,j],M@V[i+1,j],M@V[i+1,j+1],M@V[i,j+1]]; c_=(q_[0]+q_[2])/2; cara_c(m,q_,mt,base*R.uniform(.72,.98),max(0,ru(c_,(.16,.16,.16))+.6*ru(c_,(.5,.5,.5))+.12))
    if hxi<=0: rect(-hx,-hy,hx,hy); return
    rect(-hx,hyi,hx,hy); rect(-hx,-hy,hx,-hyi); rect(-hx,-hyi,-hxi,hyi); rect(hxi,-hyi,hx,hyi)
def bloque(m,M,a,b,base=.9,mt='piedra_maya',j=.025,sucio=0.0,quita=True):
    """Sillar suelto irregular con cantos achaflanados (coordenadas locales)."""
    x0,y0,z0=a; x1,y1,z1=b; c=min(.05,(x1-x0)*.2,(y1-y0)*.2,(z1-z0)*.2)
    bm=bmesh.new(); V=[bm.verts.new((x+R.uniform(-j,j),y+R.uniform(-j,j),z+R.uniform(-j,j))) for x,y,z in((x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1))]
    for f in((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)): bm.faces.new([V[i] for i in f])
    bmesh.ops.bevel(bm,geom=list(bm.edges),offset=c,segments=1,affect='EDGES'); bm.normal_update()
    t=base*R.uniform(.9,1.06)
    for f in bm.faces:
        pts=[M@v.co for v in f.verts]
        if quita and f.normal.z<-.9: continue
        cara_c(m,pts,mt,t,sucio)
    bm.free()
# ---------- escalinata (sube hacia -y desde yb hasta yt, centrada en x=0)
def escalera(m,M,ancho,yb,yt,z0,z1,n,alf=1.3,desg=0.0,alto_alf=.32,fondo=None):
    h=(z1-z0)/n; h_=(yb-yt)/n; ns=max(3,round(ancho/1.05))
    for i in range(n):
        za=z0+i*h; zb=za+h; ya=yb-i*h_; y2=ya-h_
        xs=[-ancho/2]+[-ancho/2+ancho*k/ns+R.uniform(-.25,.25) for k in range(1,ns)]+[ancho/2]
        for k in range(ns):
            a,b=xs[k],xs[k+1]; dy=R.uniform(-.012,.012)-desg*R.random()**2*.11; dz=R.uniform(-.01,.008)-desg*R.random()**2*.09
            if desg and R.random()<desg*.04: dy-=.14; dz-=.1
            t=R.uniform(.83,1.05); c=.035+desg*R.random()*.05
            P=[Vector((a,ya+dy,za-.16)),Vector((b,ya+dy,za-.16)),Vector((b,ya+dy,zb+dz-c)),Vector((a,ya+dy,zb+dz-c))]
            Q=[Vector((b,ya+dy-c,zb+dz)),Vector((a,ya+dy-c,zb+dz))]; S=[Vector((b,y2-.06,zb+dz)),Vector((a,y2-.06,zb+dz))]
            # orientacion: huella hacia arriba, contrahuella hacia +y
            cara_c(m,[M@P[1],M@P[0],M@P[3],M@P[2]],'piedra_maya',t*.93,.04)
            cara_c(m,[M@P[2],M@P[3],M@Q[1],M@Q[0]],'piedra_maya',min(1,t*1.08))
            cara_c(m,[M@Q[0],M@Q[1],M@S[1],M@S[0]],'piedra_maya',t)
    if alf:
        L=math.hypot(yb-yt,z1-z0); ang=math.atan2(z1-z0,yb-yt)
        for s in(-1,1):
            xa,xb=sorted((s*ancho/2,s*(ancho/2+alf)))
            # plano inclinado de la alfarda, por sillares
            Ms=M@Matrix.Translation((0,yb,z0))@Matrix.Rotation(math.pi,4,'Z')@Matrix.Rotation(ang,4,'X')
            u=0
            while u<L:
                l=min(L-u,R.uniform(.8,1.7))
                if L-u-l<.4: l=L-u
                if not(desg and R.random()<desg*.09):
                    bloque(m,Ms,(-xb,u+.015,-.45),(-xa,u+l-.015,alto_alf-desg*R.random()*.16),.93,j=.012+desg*.03,quita=False)
                else: bloque(m,Ms,(-xb,u+.015,-.45),(-xa,u+l-.015,.02),.7,j=.06,quita=False)
                u+=l
            # costado macizo
            x=s*(ancho/2+alf-.04); yi=yt-1.0 if fondo is None else fondo
            nz=max(2,round((z1-z0)/.9))
            for k in range(nz):
                a_,b_=z0+(z1-z0)*k/nz,z0+(z1-z0)*(k+1)/nz; ya=yb-(yb-yt)*k/nz; y2=yb-(yb-yt)*(k+1)/nz; ny=max(1,round((ya-yi)/1.6))
                for q in range(ny):
                    u0,u1=q/ny,(q+1)/ny
                    pts=[Vector((x,yi+(ya-yi)*u0,a_)),Vector((x,yi+(ya-yi)*u1,a_)),Vector((x,yi+(y2-yi)*u1,b_)),Vector((x,yi+(y2-yi)*u0,b_))]
                    if s<0: pts=pts[::-1]
                    cara_c(m,[M@p for p in pts],'piedra_maya',R.uniform(.72,.94),.05)
def rampa(M,ancho,yb,yt,z0,z1):
    """choque de escalinata: cuna maciza"""
    a=ancho/2; P=[Vector(p) for p in((-a,yb,z0),(a,yb,z0),(a,yt,z0),(-a,yt,z0),(a,yt,z1),(-a,yt,z1))]
    for f in((0,1,4,5),(1,2,4),(0,5,3),(3,5,4,2)): col.cara([M@P[i] for i in f],'blanco')
def caja_col(M,a,b): col.caja(a,b,'blanco',M,quita='-z')
# ---------- cabeza de serpiente (mira hacia +y)
def elipsoide(m,M,c,r,mt='piedra_talla',sub=2,ruido=.04,base=.9,sucio=0.0):
    bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=sub,radius=1)
    V=[Vector((c[0]+v.co.x*r[0],c[1]+v.co.y*r[1],c[2]+v.co.z*r[2])) for v in bm.verts]; V=[p+Vector((R.uniform(-1,1),R.uniform(-1,1),R.uniform(-1,1)))*ruido*min(r) for p in V]
    bm.verts.index_update(); F=[[v.index for v in f.verts] for f in bm.faces]; bm.free()
    W=[M@p for p in V]; m.malla(W,F,mt,None,True,[tinte(p,base,sucio) for p in W])
def cono(m,M,base_,punta,r,mt='piedra_talla',lados=6):
    a=Vector(base_); b=Vector(punta); d=(b-a).normalized(); s=d.orthogonal().normalized(); t=d.cross(s)
    V=[a+(s*math.cos(k*6.283/lados)+t*math.sin(k*6.283/lados))*r for k in range(lados)]+[b]
    for k in range(lados): cara_c(m,[M@V[k],M@V[(k+1)%lados],M@V[lados]],mt,.98)
def cabeza(m,M):
    # mandibula inferior, lengua, maxilar, ojos, cejas, plumas
    bloque(m,M,(-.62,-.5,0),(.62,.35,.95),.9,'piedra_talla',.04,quita=False)
    bloque(m,M,(-.56,.3,0),(.56,1.55,.3),.88,'piedra_talla',.035,.05,False)
    bloque(m,M,(-.18,1.3,0),(.18,2.15,.1),.82,'piedra_talla',.02,.05,False)
    bloque(m,M@T(0,.9,.29),(-.22,-.55,0),(.22,.75,.09),.6,'piedra_talla',.015,.1,False)
    bloque(m,M@T(0,0,.95),(-.6,-.55,0),(.6,.75,.42),.95,'piedra_talla',.035,quita=False)
    bloque(m,M@T(0,.7,.82)@Matrix.Rotation(rad(7),4,'X'),(-.54,0,0),(.54,.85,.34),.95,'piedra_talla',.03,quita=False)
    elipsoide(m,M,(0,1.55,1.06),(.5,.2,.22))
    for s in(-1,1):
        elipsoide(m,M,(s*.5,.55,1.33),(.2,.24,.2),base=.98)
        elipsoide(m,M,(s*.63,.6,1.33),(.08,.11,.11),base=.45)
        for k in range(5): elipsoide(m,M,(s*(.52-.02*k),.95-.3*k,1.5+.06*math.sin(k*1.4)),(.13,.2,.09),sub=1)
        elipsoide(m,M,(s*.24,1.66,1.2),(.1,.1,.11),base=.6)
        for k,y in enumerate((1.42,1.14,.86,.6)):
            cono(m,M,(s*.44,y,.86),(s*.47,y+.04,.55 if k==0 else .68),.075 if k==0 else .055)
            cono(m,M,(s*.45,y-.14,.29),(s*.47,y-.12,.5),.05)
        for k in range(4):
            for j in range(3): elipsoide(m,M,(s*.62,-.35+k*.3-j*.04,.18+j*.3),(.05,.19,.12),sub=1,base=.9 if (j+k)%2 else .8)
# ---------- EL CASTILLO
GC=rad(-23.5); MC=T(0,0,0,GC); A0=27.65; DA=1.8; HT=24/9; ANS=10.4; ALF=1.25
# cara: 0 N, 1 O, 2 S, 3 E. Erosion en sur y este
ERO={0:.06,1:.12,2:.85,3:.62}
partes={k:Malla(f'castillo_{k}') for k in range(4)}; corona=Malla('castillo_templo')
def terraza_prof(k,u,z,z0,z1,h,off=0):
    if z>z1-.36: return .2                      # cornisa
    if z<z0+.36: return .09                     # zocalo
    if u<0: return 0
    s=(u-.5)*2*h
    q=((abs(s)-7.0-off)%3.5)
    if z>z0+.6 and z<z1-.4 and .55<q<2.3: return -.3
    return 0
for k in range(4):
    m=partes[k]
    for i in range(9):
        z0=i*HT; z1=(i+1)*HT; a=A0-i*DA; b=a-.8; h=a-1.1
        salta=lambda c,u,z,h=h: abs((u-.5)*2*h)<ANS/2+ALF-.3
        muro(m,MC,z0,z1,(a,a),(b,b),1.1,.44,(.7,1.55),lambda c,u,z,z0=z0,z1=z1,h=h,off=(i%2)*1.75: terraza_prof(c,u,z,z0,z1,h,off),salta,lambda c:ERO[c]*.8,
             sucio=lambda c,u,z,z1=z1,z0=z0,h=h,off=(i%2)*1.75:(.22 if z1-.85<z<z1-.3 else 0)+(.1 if z<z0+.4 else 0)+(.2 if u>=0 and terraza_prof(c,u,z,z0,z1,h,off)<0 else 0),caras=(k,),juntas=lambda c,zm,z,h=h,z0=z0,z1=z1,off=(i%2)*1.75: [sg*(7+off+3.5*q+e_)/(2*h)+.5 for q in range(-1,8) for e_ in(.55,2.3) for sg in(-1,1) if 7+off+3.5*q+e_>6] if z0+.45<z<z1-.2 else [])
    Ms=MC@Matrix.Rotation(rad(90)*k,4,'Z')
    escalera(m,Ms,ANS,33.0,12.6,0,24,91,ALF,ERO[k]*.9,.34,fondo=10.5)
    # repisas de cada cuerpo
    for i in range(9):
        a=A0-i*DA-.8; y0=A0-(i+1)*DA-.15; z=(i+1)*HT-.02
        for s in(-1,1):
            x0,x1=(ANS/2+ALF-.2,a-.8) if s>0 else (-(a-.8),-(ANS/2+ALF-.2))
            if x1-x0<.5: continue
            x=x0
            while x<x1:
                l=min(x1-x,R.uniform(.9,1.7)); bloque(m,Ms,(x,y0,z-.14),(x+l-.02,a+.12-R.random()*ERO[k]*.35,z+.02),.93,j=.015+ERO[k]*.03); x+=l
for i in range(9):   # choques y relleno de esquinas
    a=A0-i*DA
    caja_col(MC,(-a+.5,-a+.5,i*HT),(a-.5,a-.5,(i+1)*HT))
    b=a-.8
    for sx in(-1,1):
        for sy in(-1,1):
            cx,cy=sx*(b-1.1),sy*(b-1.1); pts=[Vector((cx,cy,(i+1)*HT-.03))]
            for q in range(5):
                ang=rad({(1,1):0,(-1,1):90,(-1,-1):180,(1,-1):270}[(sx,sy)]+q*22.5); pts.append(Vector((cx+math.cos(ang)*1.1,cy+math.sin(ang)*1.1,(i+1)*HT-.03)))
            for q in range(1,5): cara_c(corona,[MC@pts[0],MC@pts[q],MC@pts[q+1]],'piedra_maya',.88)
for k in range(4): rampa(MC@Matrix.Rotation(rad(90)*k,4,'Z'),ANS+2*ALF,33.0,12.95,0,24.02)
for s in(-1,1):
    Mh=MC@T(s*(ANS/2+ALF/2),32.9,0); cabeza(partes[0],Mh@Matrix.Scale(1.3,4)); caja_col(Mh,(-.8,-.6,0),(.8,2.7,1.9))
tapa(corona,MC,24.0,12.35,12.35,5.5,5.5,1.2)
# templo superior
def puerta_en(k,u,z,hx,hy,anchos,zt):
    h=hx if k%2==0 else hy; a=anchos.get(k,0); return z<zt and abs((u-.5)*2*(h-.45))<a/2+.15
TH=(6.8,6.2); DOORS={0:5.2,1:1.6,2:1.6,3:1.6}
def templo(m,M,z,th,anchos,alto=6.0,ero=.12):
    hx,hy=th; k_=alto/6.0
    s=lambda k,u,zz: puerta_en(k,u,zz,hx,hy,anchos,z+3.0*k_)
    muro(m,M,z,z+.45*k_,(hx+.25,hy+.25),(hx+.2,hy+.2),.45,.22,salta=s,desg=lambda c:ero)
    muro(m,M,z+.45*k_,z+3.45*k_,(hx,hy),(hx-.12,hy-.12),.45,.34,salta=s,desg=lambda c:ero,sucio=lambda c,u,zz:.0)
    muro(m,M,z+3.45*k_,z+4.0*k_,(hx+.28,hy+.28),(hx+.28,hy+.28),.45,.27,desg=lambda c:ero*2,sucio=lambda c,u,zz:.2)
    pr=lambda c,u,zz: -.2 if u>=0 and ((u*9)%1.0)<.55 and z+4.4*k_<zz<z+5.2*k_ else 0
    muro(m,M,z+4.0*k_,z+5.55*k_,(hx-.15,hy-.15),(hx-.35,hy-.35),.45,.3,(.45,.9),pr,desg=lambda c:ero*1.5,sucio=lambda c,u,zz:.06)
    muro(m,M,z+5.55*k_,z+6.0*k_,(hx+.1,hy+.1),(hx+.1,hy+.1),.45,.22,desg=lambda c:ero*3,sucio=lambda c,u,zz:.25)
    tapa(m,M,z+6.0*k_,hx+.05,hy+.05,0,0,1.4,base=.8)
    for k,a in anchos.items():
        h=(hx if k%2==0 else hy); d=(hy if k%2==0 else hx); Mk=M@Matrix.Rotation(rad(90)*k,4,'Z')
        # fondo oscuro, jambas y dintel
        fo=d-1.6
        cara_c(m,[Mk@Vector(p) for p in((a/2,fo,z),(-a/2,fo,z),(-a/2,fo,z+3*k_),(a/2,fo,z+3*k_))],'piedra_maya',.12)
        for sx in(-1,1):
            x=sx*(a/2+.12)
            pts=[(x,fo,z),(x,d,z),(x,d,z+3*k_),(x,fo,z+3*k_)]
            if sx<0: pts=pts[::-1]
            cara_c(m,[Mk@Vector(p) for p in pts],'piedra_maya',.4)
            bloque(m,Mk,(sx*(a/2+.02)-.2,d-.3,z),(sx*(a/2+.02)+.2,d+.06,z+3*k_),.92,j=.015)
        cara_c(m,[Mk@Vector(p) for p in((-a/2,fo,z+3*k_),(a/2,fo,z+3*k_),(a/2,d,z+3*k_),(-a/2,d,z+3*k_))][::-1],'piedra_maya',.3)
        bloque(m,Mk,(-a/2-.55,d-.35,z+2.95*k_),(a/2+.55,d+.12,z+3.45*k_),.95,j=.02,quita=False)
        cara_c(m,[Mk@Vector(p) for p in((-a/2,d+.1,z+.02),(a/2,d+.1,z+.02),(a/2,fo,z+.02),(-a/2,fo,z+.02))][::-1],'piedra_maya',.55)
        if a>3:
            for sx in(-1,1):   # columnas serpiente del vano
                x=sx*a/6; yy=d-.3
                for n_,zz in enumerate((0,.62,1.24,1.86,2.48)): bloque(m,Mk,(x-.36,yy-.36,z+zz*k_),(x+.36,yy+.36,z+(zz+.6)*k_ if n_<4 else z+2.96*k_),.86 if n_%2 else .95,'piedra_talla',.02)
                bloque(m,Mk,(x-.4,yy,z),(x+.4,yy+.75,z+.55),.9,'piedra_talla',.04,quita=False)
HXC,HYC,ZC=8.3,8.3,24.0
def hilada(m,Mk,x0,x1,y0,y1,z0,z1,base=.93,sucio=0.0,largo=(.9,1.7),huecos=()):
    """fila de sillares de x0 a x1 (cara exterior en y1), saltando los huecos [(a,b)]"""
    tr=[(x0,x1)]
    for a,b in huecos:
        tr=[q for t0,t1 in tr for q in((t0,min(t1,a)),(max(t0,b),t1)) if q[1]-q[0]>.05]
    for t0,t1 in tr:
        x=t0
        while x<t1-1e-3:
            l=min(t1-x,R.uniform(*largo))
            if t1-x-l<.35: l=t1-x
            bloque(m,Mk,(x+.004,y0,z0+.004),(x+l-.004,y1,z1-.004),base,j=.004,sucio=sucio,quita=False); x+=l
def plano(m,Mk,pts,c,mt='piedra_maya'): m.cara([Mk@Vector(p) for p in pts],mt,col=[(c,c*.97,c*.92)]*len(pts))
def templo_castillo(m,M):
    for k in range(4):
        h,d=(HXC,HYC) if k%2==0 else (HYC,HXC); Mk=M@Matrix.Rotation(rad(90)*k,4,'Z')@Matrix.Translation((0,0,ZC))
        vano=[(-3.5,3.5)] if k==0 else [(-1.0,1.0)]
        hilada(m,Mk,-h-.3,h-.3,d-.4,d+.3,0,.5,.86,.08)
        # muro liso
        for j in range(7):
            z0=.5+j*.5; z1=z0+.5
            if j<6: hilada(m,Mk,-h,h-.4,d-.4,d,z0,z1,.95,huecos=vano)
            else: hilada(m,Mk,-h,h-.4,d-.4,d,3.5,4.2,.95,huecos=[(vano[0][0]-.45,vano[0][1]+.45)])
        a,b=vano[0]
        # dintel y jambas
        for q in range(3 if k==0 else 1):
            n=3 if k==0 else 1; w=(b-a+.9)/n; x=a-.45+q*w
            bloque(m,Mk,(x+.004,d-.45,3.5),(x+w-.004,d+.08,4.2),.99,j=.004,quita=False)
        for x in(a,b): bloque(m,Mk,(x-.17,d-.42,.5),(x+.17,d+.07,3.5),1.0,j=.006)
        # interior a oscuras
        f=d-2.0; a_,b_=a+.02,b-.02
        plano(m,Mk,((b_,f,.5),(a_,f,.5),(a_,f,3.5),(b_,f,3.5)),.015)
        plano(m,Mk,((a_,f,.5),(a_,d-.4,.5),(a_,d-.4,3.5),(a_,f,3.5)),.05)
        plano(m,Mk,((b_,d-.4,.5),(b_,f,.5),(b_,f,3.5),(b_,d-.4,3.5)),.05)
        plano(m,Mk,((a_,f,3.5),(a_,d-.4,3.5),(b_,d-.4,3.5),(b_,f,3.5)),.03)
        plano(m,Mk,((a_,f,.5),(b_,f,.5),(b_,d,.5),(a_,d,.5)),.2)
        # fondo de las juntas
        for x0,x1 in((-h+.1,a-.05),(b+.05,h-.1)): plano(m,Mk,((x1,d-.08,.5),(x0,d-.08,.5),(x0,d-.08,4.2),(x1,d-.08,4.2)),.35)
        # moldura doble baja
        hilada(m,Mk,-h-.22,h-.18,d-.4,d+.22,4.2,4.45,.98,largo=(1.1,2.0))
        hilada(m,Mk,-h-.4,h,d-.4,d+.4,4.45,4.65,1.0,largo=(1.1,2.0))
        # friso ancho con celosias rehundidas
        cel=(-5.3,-2.55,0,2.55,5.3) if k==0 else (-4.3,0,4.3); hu=[(c-.85,c+.85) for c in cel]
        hilada(m,Mk,-h,h-.4,d-.4,d,4.65,4.83,.94)
        hilada(m,Mk,-h,h-.4,d-.4,d,5.77,5.95,.94)
        hilada(m,Mk,-h,h-.4,d-.4,d,4.83,5.77,.93,largo=(.6,1.0),huecos=hu)
        for c in cel:
            plano(m,Mk,((c+.86,d-.34,4.82),(c-.86,d-.34,4.82),(c-.86,d-.34,5.78),(c+.86,d-.34,5.78)),.16)
            for sg in(-1,1):
                for q in range(-2,3):     # barras cruzadas
                    Mb=Mk@Matrix.Translation((c+q*.42,d-.18-(sg>0)*.03,5.3))@Matrix.Rotation(sg*rad(45),4,'Y')
                    l=.62 if abs(q)<2 else .3
                    Mb=Mb if abs(q)<2 else Mk@Matrix.Translation((c+q*.36,d-.18-(sg>0)*.03,5.3))@Matrix.Rotation(sg*rad(45),4,'Y')
                    bloque(m,Mb,(-.055,-.07,-l),(.055,.05,l),.95,j=.004)
        # moldura doble alta y remate
        hilada(m,Mk,-h-.4,h,d-.5,d+.4,5.95,6.2,1.0,.08,(1.1,2.0))
        hilada(m,Mk,-h-.2,h-.2,d-.5,d+.2,6.2,6.42,.92,.18,(1.0,1.8))
        hilada(m,Mk,-h+.1,h-.55,d-.55,d-.1,6.42,6.75,.86,.28,(.7,1.3))
        if k==0:
            bloque(m,Mk,(-3.7,d+.25,0),(3.7,d+1.0,.5),.86,j=.02,sucio=.08)
            for x in(-1.25,1.25):     # columnas de serpiente
                Mc=Mk@Matrix.Translation((x,d-.15,.5))
                for q in range(5):
                    r_=.4 if q%2 else .43
                    m.tubo([Mc@Vector((0,0,q*.52+.004)),Mc@Vector((0,0,(q+1)*.52-.004))],r_,'piedra_talla',12,True,col=tinte((x*3,q,0),.96 if q%2 else .88))
                    for e in range(6):
                        an=rad(60*e+30*(q%2)); elipsoide(m,Mc,(math.sin(an)*r_,math.cos(an)*r_,q*.52+.26),(.1,.1,.17),sub=1,base=.98)
                bloque(m,Mc,(-.55,-.45,2.6),(.55,.5,3.0),.97,'piedra_talla',.015,quita=False)
                cabeza(m,Mk@Matrix.Translation((x,d+.1,.5))@Matrix.Scale(.6,4))
    tapa(m,M,ZC+6.42,HXC,HYC,0,0,1.5,base=.8)
templo_castillo(corona,MC)
caja_col(MC,(-HXC-.3,-HYC-.3,24),(HXC+.3,HYC+.3,30.75))
# cordon bajo alrededor
def cordon(M,pts):
    m=Malla(f'cordon_{len(OB_C)}'); OB_C.append(m)
    for a,b in zip(pts,pts[1:]):
        a=Vector((*a,0)); b=Vector((*b,0)); L=(b-a).length; n=max(1,round(L/3))
        for i in range(n+1):
            p=M@a.lerp(b,i/n); pon('poste_cordon',p.x,p.y,0,R.uniform(0,6),1)
        for i in range(n):
            q=[M@a.lerp(b,(i+t)/n)+Vector((0,0,.78-.11*math.sin(math.pi*t))) for t in(0,.2,.4,.6,.8,1)]
            m.tubo(q,.016,'cuerda',4,False)
        g=math.atan2((b-a).y,(b-a).x); Mb=M@T(a.x,a.y,0,g); caja_col(Mb,(0,-.08,0),(L,.08,.6))
OB_C=[]
cordon(MC,[(-38,-38),(38,-38),(38,38),(-38,38),(-38,-38)])
OB+=[p.objeto() for p in partes.values()]+[corona.objeto()]
print('castillo hecho')
R.setstate(S1)
# ---------- GRAN JUEGO DE PELOTA (marco local: eje largo = y)
GJ=rad(-16); MJ=T(-147,168,0,GJ)
def recto(m,M,x0,x1,y0,y1,z0,z1,bat=0.0,curso=.42,largo=(.6,1.5),ero=.15,sucio=None,prof=None,tapar=True,caras=(0,1,2,3),r=.25,base=.9):
    Mc=M@Matrix.Translation(((x0+x1)/2,(y0+y1)/2,0)); hx,hy=(x1-x0)/2,(y1-y0)/2
    muro(m,Mc,z0,z1,(hx,hy),(hx-bat,hy-bat),r,curso,largo,prof,desg=lambda c:ero,sucio=sucio,caras=caras,base=base)
    if tapar: tapa(m,Mc,z1,hx-bat+.02,hy-bat+.02,paso=2.0)
    return Mc
def anillo(m,M,s):
    """aro vertical que sale del muro; s=lado (-1 oeste, 1 este)"""
    c=Vector((s*14.0,0,5.9)); V=[];F=[];n=40; ns=14
    for i in range(n):
        a=6.283*i/n
        for j in range(ns):
            b=6.283*j/ns; rr=.225*(1+.16*math.sin(a*11+b*2)+.08*math.sin(a*23))
            rad_=.78+rr*1.25*math.cos(b); p=c+Vector((rad_*math.cos(a)*s,rr*math.sin(b)*1.05,rad_*math.sin(a))); V.append(M@p)
    for i in range(n):
        for j in range(ns):
            f=(i*ns+j,((i+1)%n)*ns+j,((i+1)%n)*ns+(j+1)%ns,i*ns+(j+1)%ns); F.append(f if s>0 else f[::-1])
    m.malla(V,F,'piedra_talla',None,True,[tinte(p,.82,.1) for p in V])
    bloque(m,M,(min(s*14.5,s*15.15),-.38,5.45),(max(s*14.5,s*15.15),.38,6.35),.9,'piedra_talla',quita=False)
def relieve_friso(m,M,lado,y0,y1,z0,z1):
    """jugadores labrados, pegados a la cara inclinada de la banqueta"""
    incl=math.atan2(1.2,1.3)
    def x_(z): return lado*(12.35+z*.923-.02)
    def e_(y,z,ry,rz,b=.96):
        Mr=M@Matrix.Translation((x_(z),y,z))@Matrix.Rotation(lado*incl,4,'Y'); elipsoide(m,Mr,(0,0,0),(.055,ry,rz),sub=1,ruido=.07,base=b)
    y=y0; H_=z1-z0
    P_=[M@Vector((x_(z)-lado*.012,y_,z)) for y_,z in((y0,z0-.05),(y1,z0-.05),(y1,z1+.05),(y0,z1+.05))]
    if lado>0: P_=P_[::-1]
    cara_c(m,P_,'piedra_maya',.56,.05)
    while y<y1-.5:
        for dy,z,ry,rz,b in((.7,.45,.2,.27,.96),(.7,.79,.15,.13,.96),(.62,.96,.33,.09,.84),(.45,.55,.29,.07,.9),(.98,.5,.27,.07,.9),(.52,.17,.1,.19,.9),(.9,.17,.1,.19,.9),(.7,.29,.29,.08,.82),(1.25,.22,.19,.19,.92),(.18,.62,.12,.23,.84)):
            e_(y+dy,z0+z*H_,ry,rz*H_,b)
        y+=1.5
    for z in(z0-.07,z1+.07):
        Mr=M@Matrix.Translation((x_(z),(y0+y1)/2,z))@Matrix.Rotation(lado*incl,4,'Y'); bloque(m,Mr,(-.045,-(y1-y0)/2,-.05),(.045,(y1-y0)/2,.05),.98,j=.008,quita=False)
for s in(-1,1):
    w=Malla(f'pelota_muro_{s+1}')
    # muro principal
    recto(w,MJ,min(s*15,s*25),max(s*15,s*25),-47.5,47.5,0,8.0,.12,.66,(1.3,2.7),.12,sucio=lambda c,u,z:(.1 if z>7.2 else 0)-.12,base=.96)
    recto(w,MJ,min(s*14.75,s*25.25),max(s*14.75,s*25.25),-47.75,47.75,8.0,8.55,0,.27,(1.1,2.4),.3,sucio=lambda c,u,z:.22,tapar=True)
    # banqueta inclinada
    x_in,x_tal=s*12.4,s*13.5
    y=-47.5
    while y<47.5-.01:
        l=min(47.5-y,R.uniform(.9,1.7))
        if 47.5-y-l<.5: l=47.5-y
        for za,zb,xa,xb in((0,.42,12.35,12.75),(.43,.85,12.76,13.15),(.86,1.3,13.16,13.55)):
            P=[Vector((s*xa,y+.02,za)),Vector((s*xa,y+l-.02,za)),Vector((s*xb,y+l-.02,zb)),Vector((s*xb,y+.02,zb))]
            if s>0: P=P[::-1]
            cara_c(w,[MJ@p for p in P],'piedra_maya',R.uniform(.82,1.0),.03)
        bloque(w,MJ,(min(s*13.5,s*15),y+.015,1.28),(max(s*13.5,s*15),y+l-.015,1.6),.95)
        y+=l
    for y in(-31,0,31): relieve_friso(w,MJ,s,y-4.6,y+4.6,.22,1.05)
    for y in(-47.5,47.5):
        P=[Vector((s*12.35,y,0)),Vector((s*15,y,0)),Vector((s*15,y,1.6)),Vector((s*13.5,y,1.3))]
        if (s>0)!=(y<0): P=P[::-1]
        cara_c(w,[MJ@p for p in P],'piedra_maya',.75)
    anillo(w,MJ,s)
    caja_col(MJ,(min(s*15,s*25),-47.5,0),(max(s*15,s*25),47.5,8.5))
    caja_col(MJ,(min(s*12.7,s*15),-47.5,0),(max(s*12.7,s*15),47.5,1.6))
    # escalinata exterior
    Me=MJ@T(s*25,20,0,rad(-90)*s); escalera(w,Me,7,8.5,0,0,8.55,30,.9,.5,fondo=-.5); rampa(Me,8.8,8.5,0,0,8.55)
    OB.append(w.objeto())
def columna_fija(m,M,x,y,z,h,r=.42):
    n=max(2,round(h/.7))
    for i in range(n):
        za=z+h*i/n; m.tubo([M@Vector((x,y,za+.01)),M@Vector((x,y,za+h/n-.01))],[r*R.uniform(.96,1.04),r*R.uniform(.96,1.04)],'piedra_talla',14,True,col=tinte(M@Vector((x,y,za)),R.uniform(.8,.95)))
    bloque(m,M,(x-r-.12,y-r-.12,z+h),(x+r+.12,y+r+.12,z+h+.3),.95,'piedra_talla',quita=False)
    caja_col(M,(x-r,y-r,z),(x+r,y+r,z+h))
def merlones(m,M,x0,x1,y,z,n):
    for i in range(n):
        x=x0+(x1-x0)*(i+.5)/n
        if R.random()<.18: continue
        for w_,za,zb in((.42,0,.3),(.3,.3,.6),(.17,.6,.9)): bloque(m,M,(x-w_,y-.14,z+za),(x+w_,y+.14,z+zb),.9,'piedra_talla',.02)
# Templo de los Jaguares (sobre el muro este, extremo sur, mira al campo)
m=Malla('pelota_jaguares'); Mt=MJ@T(20,-38,8.55,rad(90))
templo(m,Mt,0,(7.0,4.3),{0:5.0},6.0,.3)
merlones(m,Mt,-6.8,6.8,4.3,6.0,11); merlones(m,Mt,-6.8,6.8,-4.3,6.0,11)
OB.append(m.objeto())
# Templos de los extremos
def templo_extremo(nombre,M,hx,hy,alto_pl,ncol):
    m=Malla(nombre)
    recto(m,M,-hx-1.5,hx+1.5,-hy-1.5,hy+1.5,0,alto_pl,.25,.36,(.55,1.3),.3,sucio=lambda c,u,z:.1)
    escalera(m,M,min(8,hx),hy+1.3+alto_pl*1.2,hy+1.3,0,alto_pl,max(4,int(alto_pl/.27)),.6,.35,.22)
    rampa(M,min(8,hx)+1.2,hy+1.3+alto_pl*1.2,hy+1.3,0,alto_pl)
    caja_col(M,(-hx-1.5,-hy-1.5,0),(hx+1.5,hy+1.5,alto_pl))
    z=alto_pl
    recto(m,M,-hx,hx,-hy,-hy+1.1,z,z+4.2,.05,.34,(.5,1.1),.35,tapar=True)
    recto(m,M,-hx,-hx+1.1,-hy+1.1,hy,z,z+4.2,.05,.34,(.5,1.1),.35)
    recto(m,M,hx-1.1,hx,-hy+1.1,hy,z,z+4.2,.05,.34,(.5,1.1),.35)
    for i in range(ncol):
        x=-hx+1.1+(2*hx-2.2)*(i+1)/(ncol+1); columna_fija(m,M,x,hy-.55,z,3.5,.4)
    recto(m,M,-hx-.2,hx+.2,hy-1.15,hy+.2,z+3.8,z+4.55,0,.36,(.8,1.6),.25)
    recto(m,M,-hx-.2,hx+.2,-hy-.2,-hy+1.3,z+4.2,z+4.6,0,.2,(.6,1.4),.5)
    caja_col(M,(-hx,-hy,z),(hx,-hy+1.1,z+4.2)); caja_col(M,(-hx,-hy,z),(-hx+1.1,hy,z+4.2)); caja_col(M,(hx-1.1,-hy,z),(hx,hy,z+4.2))
    merlones(m,M,-hx,hx,hy,z+4.55,int(hx*1.4))
    OB.append(m.objeto())
templo_extremo('pelota_norte',MJ@T(0,73,0,math.pi),9,3.6,3.2,2)
templo_extremo('pelota_sur',MJ@T(-4,-80,0,0),15,4.2,1.6,6)
print('pelota hecho')
# ---------- TEMPLO DE LOS GUERREROS (mira al oeste)
GW=rad(-20.5); MW=T(159,16.6,0,GW)@Matrix.Rotation(rad(90),4,'Z')   # +y local = fachada (oeste)
m=Malla('guerreros_base'); w2=Malla('guerreros_alto')
R.seed(501)
for i in range(4):
    z0,z1=i*2.7,(i+1)*2.7; a=20-i*1.85
    manch=lambda c,u,z: .1+.22*max(0,noise.noise(Vector((u*9+c*7,z*.7,i*3))))
    def anillo_g(za,zb,a0,a1,curso,largo,base,su,nuc=False):
        muro(m,MW,za,zb,(a0,a0),(a1,a1),.35,curso,largo,desg=lambda c:.16,sucio=su,base=base,nucleo=nuc)
    anillo_g(z0,z0+1.55,a,a-.72,.42,(.6,1.2),.8,manch,True)                                        # talud
    anillo_g(z0+1.55,z0+1.75,a-.52,a-.52,.2,(1.0,2.0),.9,lambda c,u,z:.06)                        # moldura baja del tablero
    anillo_g(z0+1.75,z0+2.38,a-.82,a-.82,.3,(.7,1.4),.7,manch,True)                               # tablero
    anillo_g(z0+2.38,z1,a-.5,a-.5,.26,(1.0,2.0),.88,lambda c,u,z:.2)                              # cornisa
    for k in range(4):
        Mk=MW@Matrix.Rotation(rad(90)*k,4,'Z'); d=a-.82; n=int((2*d-1)/1.55); w=(2*d-1)/n
        for q in range(n):
            x=-d+.5+w*(q+.5)
            if k==0 and abs(x)<6.6: continue
            if q%4==0: bloque(m,Mk,(x-.2,d-.1,z0+1.75),(x+.2,d+.27,z0+2.38),.92,j=.01); continue    # marco
            bloque(m,Mk,(x-.55,d-.1,z0+1.84),(x+.55,d+.09,z0+2.28),.86,'piedra_talla',.025,.08)      # figura labrada
            elipsoide(m,Mk,(x+(.25 if q%2 else -.25),d+.1,z0+2.11),(.17,.1,.17),sub=1,ruido=.12,base=.9)
            elipsoide(m,Mk,(x+(-.12 if q%2 else .12),d+.1,z0+2.02),(.28,.07,.11),sub=1,ruido=.12,base=.82)
    tapa(m,MW,z1,a-.52,a-.52,max(0,a-1.95),max(0,a-1.95),1.2,base=.82)
    caja_col(MW,(-a+.5,-a+.5,z0),(a-.5,a-.5,z1))
tapa(w2,MW,10.82,13.5,13.5,0,0,1.6,base=.85)
escalera(m,MW,10.0,24.5,13.2,0,10.8,40,1.35,.14,.4,fondo=10)
rampa(MW,12.7,24.5,13.2,0,10.8)
for s_ in(-1,1):     # remates de las alfardas: cabeza abajo y portaestandarte arriba
    cabeza(m,MW@T(s_*5.67,24.35,0)@Matrix.Scale(1.05,4)); caja_col(MW,(s_*5.67-.65,23.9,0),(s_*5.67+.65,26.3,1.5))
    Mr=MW@T(s_*5.67,13.4,10.8)
    bloque(m,Mr,(-.6,-.5,-.4),(.6,.55,.55),.88,'piedra_talla',.03,quita=False)
    bloque(m,Mr,(-.34,-.28,.55),(.34,.28,1.25),.92,'piedra_talla',.04,quita=False)
    elipsoide(m,Mr,(0,0,1.5),(.3,.27,.3)); bloque(m,Mr,(-.42,-.2,1.74),(.42,.2,1.95),.9,'piedra_talla',.02,quita=False)
# muro trasero y laterales del templo superior, pilares interiores y columnas serpiente
for x0,x1,y0,y1 in((-10,10,-10.5,-9),(-10,-8.5,-9,5),(8.5,10,-9,5),(-10,-3.4,5,6.4),(3.4,10,5,6.4)):
    recto(w2,MW,x0,x1,y0,y1,10.8,14.4,.04,.36,(.5,1.15),.45)
    recto(w2,MW,x0-.15,x1+.15,y0-.15,y1+.15,14.4,14.75,0,.3,(.6,1.2),.6,sucio=lambda c,u,z:.25)
def mascaron(m,M):
    g=lambda a,b,t=.93: bloque(m,M,a,b,t,'piedra_talla',.02,quita=False)
    g((-.55,-.1,0),(.55,.16,.95),.8)
    for s_ in(-1,1):
        elipsoide(m,M,(s_*.3,.2,.66),(.17,.09,.14),sub=1,base=.99); elipsoide(m,M,(s_*.3,.28,.66),(.07,.05,.06),sub=1,base=.4)
        g((s_*.38-.16,.1,.82),(s_*.38+.16,.25,.93)); g((s_*.34-.07,.14,.08),(s_*.34+.07,.28,.3))
    for k,(y_,z_) in enumerate(((.2,.55),(.34,.5),(.45,.38),(.47,.24),(.38,.17))): elipsoide(m,M,(0,y_,z_),(.11,.11,.09),sub=1,base=.9)
    g((-.45,.12,0),(.45,.22,.1))
for y in(-8,-4.5,-1,2.5):
    for s_ in(-1,1): mascaron(w2,MW@T(s_*10.02,y,12.0,-s_*rad(90))@Matrix.Scale(1.25,4))
for x in(-8.6,-4.3,0,4.3,8.6): mascaron(w2,MW@T(x,-10.52,12.0,math.pi)@Matrix.Scale(1.25,4))
for x in(-6.7,6.7): mascaron(w2,MW@T(x,6.42,12.0)@Matrix.Scale(1.35,4))
for x0,x1,y0,y1 in((-10,10,-10.5,-9),(-10,-8.5,-9,5),(8.5,10,-9,5),(-10,-3.4,5,6.4),(3.4,10,5,6.4)):
    recto(w2,MW,x0-.22,x1+.22,y0-.22,y1+.22,11.55,11.85,0,.3,(.6,1.4),.3,tapar=False)
for s_ in(-1,1):     # muros de mascarones: esquinas en pila y friso alto
    for x,y,gg in((s_*10.02,-9.7,-s_*rad(90)),(s_*9.2,-10.52,math.pi),(s_*10.02,5.7,-s_*rad(90)),(s_*9.2,6.42,0)):
        for z_ in(10.85,13.0): mascaron(w2,MW@T(x,y,z_,gg)@Matrix.Scale(1.15,4))
        mascaron(w2,MW@T(x,y,12.0,gg)@Matrix.Scale(1.15,4))
    for y in(-6.3,-2.7,.9): mascaron(w2,MW@T(s_*10.05,y,13.05,-s_*rad(90))@Matrix.Scale(.95,4))
for x in(-6.4,-2.15,2.15,6.4): mascaron(w2,MW@T(x,-10.55,13.05,math.pi)@Matrix.Scale(.95,4))
def pilar(m,M,x,y,z,h,l=.62):
    bloque(m,M,(x-l/2,y-l/2,z),(x+l/2,y+l/2,z+h),.9,'piedra_talla',.015)
    for zz in(.25,h*.42,h*.75):
        for s in(-1,1):
            elipsoide(m,M,(x+s*l/2,y,z+zz+.2),(.05,l*.3,.24),sub=1,base=.86)
            elipsoide(m,M,(x,y+s*l/2,z+zz+.2),(l*.3,.05,.24),sub=1,base=.86)
for x in(-6,-2.2,2.2,6):
    for y in(-6.5,-2.5,1.5): pilar(w2,MW,x,y,10.8,2.9 if R.random()<.75 else R.uniform(1,2.2))
for s in(-1,1):   # serpientes emplumadas verticales
    x=s*2.1
    cabeza(w2,MW@T(x,6.9,10.8)@Matrix.Scale(.85,4))
    for k in range(6): bloque(w2,MW,(x-.5,5.9,10.8+1.1+k*.55),(x+.5,6.9,10.8+1.62+k*.55),.92 if k%2 else .8,'piedra_talla',.02)
    bloque(w2,MW,(x-.55,5.5,14.4),(x+.55,7.8,14.95),.9,'piedra_talla',.03,quita=False)
# chac mool
def chacmool(m,M):
    g=lambda a,b,t=.86: bloque(m,M,a,b,t,'piedra_talla',.015,quita=False)
    g((-.5,-1.0,0),(.5,1.0,.22))
    elipsoide(m,M,(0,-.15,.5),(.3,.55,.24)); elipsoide(m,M,(0,-.6,.72),(.34,.3,.3))
    elipsoide(m,M,(.0,-.8,1.1),(.2,.2,.24)); elipsoide(m,M,(.0,-.62,1.08),(.09,.08,.09))
    g((-.24,-.98,1.26),(.24,-.68,1.46))
    for s in(-1,1):
        m.tubo([M@Vector(p) for p in((s*.16,.2,.42),(s*.2,.6,1.0),(s*.2,.95,.3))],[.17,.13,.1],'piedra_talla',9,True,col=(.8,.77,.7))
        m.tubo([M@Vector(p) for p in((s*.34,-.6,.8),(s*.45,-.2,.42),(s*.16,-.02,.68))],[.11,.09,.08],'piedra_talla',8,True,col=(.8,.77,.7))
    m.tubo([M@Vector((0,-.05,.66)),M@Vector((0,-.05,.76))],.2,'piedra_talla',14,True,col=(.7,.67,.6))
chacmool(w2,MW@T(0,10.6,10.82,rad(90)))
caja_col(MW,(-10,-10.5,10.8),(10,6.4,15))
OB+=[m.objeto(),w2.objeto()]
cordon(MW,[(-9,26.0),(9,26.0)])
print('guerreros hecho')
R.setstate(S2)
# ---------- VENUS, AGUILAS, TZOMPANTLI, GRANDES MESAS
def plataforma(nombre,M,hx,hy,h,escal=(0,1,2,3),cabezas=False,ero=.25):
    m=Malla(nombre)
    muro(m,M,0,h*.18,(hx+.3,hy+.3),(hx+.25,hy+.25),.3,.3,desg=lambda c:ero)
    muro(m,M,h*.18,h*.72,(hx,hy),(hx-.45,hy-.45),.3,.34,prof=lambda c,u,z: -.16 if u>=0 and (u*7)%1<.6 and h*.3<z<h*.62 else 0,desg=lambda c:ero,sucio=lambda c,u,z:.05)
    muro(m,M,h*.72,h,(hx+.2,hy+.2),(hx+.2,hy+.2),.3,.26,desg=lambda c:ero*1.5,sucio=lambda c,u,z:.18)
    tapa(m,M,h,hx+.18,hy+.18,paso=1.2)
    caja_col(M,(-hx,-hy,0),(hx,hy,h))
    for k in escal:
        Mk=M@Matrix.Rotation(rad(90)*k,4,'Z'); d=hy if k%2==0 else hx; an=min(6,(hx if k%2==0 else hy)*.7)
        escalera(m,Mk,an,d+h*1.15+.2,d+.1,0,h,max(5,int(h/.27)),.75,ero,.22,fondo=d-.6)
        rampa(Mk,an+1.5,d+h*1.15+.2,d+.1,0,h)
        if cabezas:
            for s in(-1,1): cabeza(m,Mk@T(s*(an/2+.38),d+h*1.15,0)@Matrix.Scale(.55,4))
    OB.append(m.objeto())
plataforma('venus',T(34,111,0,rad(-16)),9.0,9.0,3.6,cabezas=True)
plataforma('aguilas',T(-71,116,0,rad(-18)),5.6,5.6,2.2,cabezas=True,ero=.35)
MZ=T(-79,149,0,rad(-18))
plataforma('tzompantli',MZ,6.2,27.0,2.1,escal=(),ero=.2)
plataforma('tzompantli_b',T(-67,143,0,rad(-18)),9.5,8.0,2.0,escal=(3,),ero=.3)
# calaveras labradas en los muros (dos filas, ensartadas en vertical)
for k,(n_,d,l) in enumerate(((0,27.0,6.2),(1,6.2,27.0),(2,27.0,6.2),(3,6.2,27.0))):
    Mk=MZ@Matrix.Rotation(rad(90)*k,4,'Z'); x=-l+.5
    while x<l-.4:
        for j,z in enumerate((.5,.93,1.36)):
            p=Mk@Vector((x+R.uniform(-.03,.03),d-.1-j*.085,z)); pon('craneo_piedra',p.x,p.y,z,rad(-18)+rad(90)*k,R.uniform(.92,1.08))
        x+=.44
plataforma('mesas_a',T(158,80,0,rad(-22)),16,24,3.0,escal=(1,),ero=.8)
plataforma('mesas_b',T(159,81,3.0,rad(-22)) if False else T(166,62,0,rad(-22)),9,7,4.6,escal=(),ero=.9)
print('plataformas hecho')
# ---------- LAS MIL COLUMNAS
def fila_columnas(p0,p1,filas,sep,paso,tipo,vacio=None):
    a=Vector((*p0,0)); b=Vector((*p1,0)); d=(b-a); L=d.length; d.normalize(); n=Vector((d.y,-d.x,0)); g=math.atan2(d.y,d.x)
    for i in range(int(L/paso)+1):
        for j in range(filas):
            p=a+d*(i*paso+R.uniform(-.08,.08))+n*((j-(filas-1)/2)*sep+R.uniform(-.08,.08))
            if vacio and vacio(p): continue
            t=tipo(i*paso,L)
            r=R.random()
            if r<.06:   # caida: tambores por el suelo
                for q in range(R.randint(1,3)): pon('tambor',p.x+R.uniform(-1,1),p.y+R.uniform(-1,1),0,R.uniform(0,6.3),R.uniform(.85,1.05))
                continue
            if t=='c': pon(R.choice(('col_cuad_a','col_cuad_a','col_cuad_b','col_cuad_c')),p.x,p.y,0,g+R.uniform(-.04,.04),R.uniform(.96,1.03))
            else: pon(R.choice(('col_red_a','col_red_a','col_red_b','col_red_b','col_red_c')),p.x,p.y,0,R.uniform(0,6.3),R.uniform(.93,1.05))
inv=MW.inverted()
def vacio_w(p):
    q=inv@p; return (abs(q.x)<6.5 and 12<q.y<34) or (abs(q.x)<21.5 and abs(q.y)<21.5) or abs(q.x)<2.6 and q.y<40 and q.y>0
fila_columnas((70,-113),(141,52),5,3.5,3.3,lambda t,L:'c' if t>L-75 else 'r',vacio_w)
fila_columnas((113,-33),(238,-79),3,3.6,3.3,lambda t,L:'r',vacio_w)
fila_columnas((206,-112),(262,-132),3,3.8,3.6,lambda t,L:'r')
fila_columnas((243,-70),(266,-134),2,3.8,3.6,lambda t,L:'c')
# ---------- suelo: hierba rala, tierra clara y caminos blancos
POLI=[(-256,-95),(-252,10),(-218,80),(-222,200),(-190,268),(-110,292),(-52,262),(-22,200),(45,148),(120,128),(205,118),(262,75),(303,20),(305,-120),(265,-160),(150,-168),(55,-135),(-30,-120),(-110,-150),(-190,-125)]
def dentro(x,y):
    d=False; j=len(POLI)-1
    for i in range(len(POLI)):
        xi,yi=POLI[i]; xj,yj=POLI[j]
        if (yi>y)!=(yj>y) and x<(xj-xi)*(y-yi)/(yj-yi)+xi: d=not d
        j=i
    return d
def dist_seg(x,y,a,b):
    ax,ay=a; dx,dy=b[0]-ax,b[1]-ay; t=max(0,min(1,((x-ax)*dx+(y-ay)*dy)/(dx*dx+dy*dy+1e-9))); return math.hypot(x-ax-t*dx,y-ay-t*dy)
CAM=[([(-252,-42),(-222,-22),(-188,-12),(-155,-6),(-141,19),(-139,55),(-133,75),(-126,110),(-116,121),(-93,121),(-86,109),(-60,104),(-60,133),(-44,133),(16,133),(31,133),(50,123),(61,104),(71,86),(84,72),(97,59),(127,54),(140,62)],4.6),
     ([(-139,55),(-121,49),(-94,31),(-58,20)],3.6),([(-158,-7),(-145,3),(-73,21),(-58,20)],3.4),([(-58,20),(-51,39),(-25,53),(21,54)],3.6),
     ([(31,133),(28,99),(19,90),(24,81),(25,62),(21,54),(14,38)],3.8),([(21,54),(58,36),(109,11),(124,4)],4.0),([(-61,-25),(-71,13),(-58,20)],3),
     ([(-108,-24),(-78,-52),(-52,-75),(-33,-102),(-6,-148),(0,-160)],3.2),([(-61,-41),(-31,-48),(-13,-52),(27,-46),(41,-44),(88,-45),(108,-53),(127,-58),(157,-82),(177,-120),(195,-142)],3.2),
     ([(-58,20),(-61,-25),(-61,-41)],3),([(61,104),(52,93),(41,79),(25,62)],3),([(-44,133),(-52,178),(-81,185),(-105,200),(-121,218),(-130,232)],3.2),([(-105,208),(-126,150),(-140,114),(-128,111)],3),([(71,86),(36,102)],2.5)]
SEG=[(a,b,w) for l,w in CAM for a,b in zip(l,l[1:])]
def d_camino(x,y): return min(dist_seg(x,y,a,b)-w/2 for a,b,w in SEG)
MCi=MC.inverted(); MJi=MJ.inverted()
def bajo_obra(x,y):
    """verdadero si cae bajo un edificio (no poner plantas)"""
    q=MCi@Vector((x,y,0))
    if max(abs(q.x),abs(q.y))<28.3 or (min(abs(q.x),abs(q.y))<7 and max(abs(q.x),abs(q.y))<36): return True
    q=MJi@Vector((x,y,0))
    if 12<abs(q.x)<34 and abs(q.y)<49 or abs(q.x)<14 and 66<q.y<84 or -22<q.x<14 and -88<q.y<-70: return True
    q=inv@Vector((x,y,0))
    if abs(q.x)<20.6 and abs(q.y)<20.6 or abs(q.x)<6 and 0<q.y<25: return True
    for cx,cy,r in((34,111,14),(-71,116,8.5),(-67,143,11),(158,80,27),(166,62,12),(-242,-36,9)):
        if math.hypot(x-cx,y-cy)<r: return True
    q=MZ.inverted()@Vector((x,y,0))
    return abs(q.x)<7 and abs(q.y)<28
CEL=2.2; X0,Y0,X1,Y1=-260,-172,310,296
NX=int((X1-X0)/CEL)+1; NY=int((Y1-Y0)/CEL)+1
def vert(i,j):
    x=X0+i*CEL; y=Y0+j*CEL; return Vector((x+noise.noise(Vector((x*.37,y*.37,0)))*.9,y+noise.noise(Vector((x*.37,y*.37,7)))*.9,.012))
def lin(c): return Vector([(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4) for v in c])
BASE=lin((.8,.75,.62))
VERDE,RALA,SECA,TIERRA=lin((.38,.42,.22)),lin((.47,.46,.26)),lin((.57,.52,.31)),lin((.70,.60,.43))
def liso(a,b,x): t=max(0,min(1,(x-a)/(b-a))); return t*t*(3-2*t)
def tierra(x,y):
    n=noise.noise(Vector((x*.045,y*.045,2)))+.55*noise.noise(Vector((x*.14,y*.14,5)))+.25*noise.noise(Vector((x*.33,y*.33,9)))
    dc=d_camino(x,y); q=MCi@Vector((x,y,0)); dp=max(abs(q.x),abs(q.y))
    n+=max(0,1-max(0,dc)/5)*.6+.22*liso(48,38,dp)
    return liso(.18,.75,n)
def clase(x,y):
    t=tierra(x,y)
    if t>.6: return 'tierra'
    m=noise.noise(Vector((x*.02,y*.02,11)))+.4*noise.noise(Vector((x*.11,y*.11,3)))
    return 'seca' if m>.15 or t>.25 else 'verde'
def color(x,y):
    m=noise.noise(Vector((x*.02,y*.02,11)))+.4*noise.noise(Vector((x*.11,y*.11,3)))
    c=VERDE.lerp(RALA,liso(-.35,0,m)).lerp(SECA,liso(.05,.4,m)).lerp(TIERRA,tierra(x,y))
    c=c*(1+.14*noise.noise(Vector((x*.5,y*.5,31)))+.07*noise.noise(Vector((x*1.3,y*1.3,33))))
    return tuple(min(1,c[k]/BASE[k]) for k in range(3))
suelos={}; V={}
for i in range(NX):
    for j in range(NY): p=vert(i,j); V[i,j]=(p,color(p.x,p.y))
for i in range(NX-1):
    for j in range(NY-1):
        cx=X0+(i+.5)*CEL; cy=Y0+(j+.5)*CEL
        if not(dentro(cx,cy) or dentro(cx+4,cy) or dentro(cx-4,cy) or dentro(cx,cy+4) or dentro(cx,cy-4)): continue
        k=(int((cx-X0)//95),int((cy-Y0)//95))
        if k not in suelos: suelos[k]=({},[])
        ids,caras=suelos[k]; q=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]
        for t in q:
            if t not in ids: ids[t]=len(ids)
        caras+=[[ids[q[0]],ids[q[1]],ids[q[2]]],[ids[q[0]],ids[q[2]],ids[q[3]]]]
for k,(ids,caras) in suelos.items():
    m=Malla(f'suelo_{k[0]}_{k[1]}'); m.malla([V[t][0] for t in ids],caras,'suelo_maya',[(V[t][0].x,V[t][0].y) for t in ids],True,[V[t][1] for t in ids]); OB.append(m.objeto())
def camino(m,pts,w,z):
    P=[]
    for a,b in zip(pts,pts[1:]):
        a=Vector((*a,0)); b=Vector((*b,0)); n=max(1,int((b-a).length/1.2))
        P+=[a.lerp(b,i/n) for i in range(n)]
    P.append(Vector((*pts[-1],0)))
    for _ in range(3): P=[P[0]]+[(P[i-1]+P[i]*2+P[i+1])/4 for i in range(1,len(P)-1)]+[P[-1]]
    A=[]
    for i,p in enumerate(P):
        t=(P[min(i+1,len(P)-1)]-P[max(0,i-1)]).normalized(); s=Vector((-t.y,t.x,0))
        wl=w/2+noise.noise(p*.23)*.8+noise.noise(p*.9)*.3; wr=w/2+noise.noise(p*.23+Vector((9,9,0)))*.8+noise.noise(p*.9+Vector((3,1,0)))*.3
        A.append((p+s*wl+Vector((0,0,z-.008)),p+s*.33*w+Vector((0,0,z)),p-s*.33*w+Vector((0,0,z)),p-s*wr+Vector((0,0,z-.008))))
    for a,b in zip(A,A[1:]):
        for k,mt in((0,'camino_borde'),(1,'camino_blanco'),(2,'camino_borde')): m.cara([a[k+1],b[k+1],b[k],a[k]],mt)
m=Malla('suelo_caminos')
for n_,(l,w) in enumerate(CAM): camino(m,l,w,.028+n_*.0022)
OB.append(m.objeto())
col.cara([(X0,Y0,.02),(X1,Y0,.02),(X1,Y1,.02),(X0,Y1,.02)],'blanco')
for a,b in zip(POLI,POLI[1:]+POLI[:1]):
    g=math.atan2(b[1]-a[1],b[0]-a[0]); caja_col(T(a[0],a[1],0,g),(0,-.3,0),(math.dist(a,b),.3,4))
print('suelo hecho')
# ---------- plataforma baja bajo las columnas (rejilla en ejes del Templo de los Guerreros; peldanos de 0,18)
def plataformas():
    azar=random.Random(808); C=.5; MWi=MW.inverted()
    FRAN=[((70,-113),(141,52),8.6),((113,-33),(238,-79),5.2),((206,-112),(262,-132),5.4),((243,-70),(266,-134),3.5)]
    PASEOS=[((-61,-41),(-31,-48)),((27,-46),(88,-45)),((88,-45),(108,-53)),((109,11),(58,36))]
    PUESTOS_G=[(96,-40),(112,8)]
    TAMB=[(MWi@Vector((a[0],a[1],0))).xy for a in I.get('tambor',[])]
    esq=[MWi@Vector((x,y,0)) for x in(60,280) for y in(-150,70)]
    x0=min(p.x for p in esq); y0=min(p.y for p in esq); nx=int((max(p.x for p in esq)-x0)/C)+1; ny=int((max(p.y for p in esq)-y0)/C)+1
    H=np.zeros((nx,ny),np.int8); PIR=np.zeros((nx,ny),bool)
    for i in range(nx):
        for j in range(ny):
            x=x0+(i+.5)*C; y=y0+(j+.5)*C
            if abs(x)<19.8 and abs(y)<19.8: PIR[i,j]=True; continue
            p=MW@Vector((x,y,0)); v=0
            for a,b,w in FRAN:
                ax,ay=a; dx,dy=b[0]-ax,b[1]-ay; L=math.hypot(dx,dy); u=((p.x-ax)*dx+(p.y-ay)*dy)/L; n=((p.x-ax)*dy-(p.y-ay)*dx)/L
                if -1.8<u<L+1.8 and abs(n)<w: v=2
            if abs(x)<25.5 and 19.8<=y<40.5: v=3
            if not v: continue
            if abs(x)<6.5 and y<25.6: continue                       # escalera
            tam=any(abs(t.x-x)<1.3 and abs(t.y-y)<1.3 for t in TAMB)
            if not tam:
                if 19.8<=y and abs(x)<2.6 and y<40.5: continue        # paso central
                if abs(x)<9.8 and 19.8<=y<26.8: continue             # cordon
                if d_camino(p.x,p.y)<.15: continue
                if any(dist_seg(p.x,p.y,a,b)<.8 for a,b in PASEOS): continue
                if any(math.hypot(p.x-a,p.y-b)<1.1 for a,b in PUESTOS_G): continue
            H[i,j]=v
    for _ in range(3):
        B=np.where(PIR,9,H); P_=np.pad(B,1)
        mn=np.min([P_[1+a:nx+1+a,1+b:ny+1+b] for a in(-1,0,1) for b in(-1,0,1)],axis=0)
        H=np.minimum(H,mn+1).astype(np.int8)
    def rects(L,mx,my):
        hecho=np.zeros((nx,ny),bool)
        for i in range(nx):
            for j in range(ny):
                if H[i,j]!=L or hecho[i,j]: continue
                h=1
                while h<my and j+h<ny and H[i,j+h]==L and not hecho[i,j+h]: h+=1
                w=1
                while w<mx and i+w<nx and (H[i+w,j:j+h]==L).all() and not hecho[i+w,j:j+h].any(): w+=1
                hecho[i:i+w,j:j+h]=True; yield i,j,w,h
    mallas={}
    def malla_de(x,y):
        p=MW@Vector((x,y,0)); k=(int((p.x+300)//90),int((p.y+300)//90))
        if k not in mallas: mallas[k]=Malla(f'suelo_plataforma_{k[0]}_{k[1]}')
        return mallas[k]
    def cara_p(pts,base,m):
        W=[MW@Vector(p) for p in pts]; m.cara(W,'piedra_maya',col=[tinte(p,base,.2+max(0,ru(p,(.25,.25,.3)))*.7) for p in W])
    for L in(1,2,3):
        z=L*PE
        for i,j,w,h in rects(L,4,3):
            a,b,c,d=x0+i*C,y0+j*C,x0+(i+w)*C,y0+(j+h)*C
            m_=malla_de(a,b); cara_p([(a,b,z-.012),(c,b,z-.012),(c,d,z-.012),(a,d,z-.012)],.3,m_); e_=.014
            cara_p([(a+e_,b+e_,z),(c-e_,b+e_,z),(c-e_,d-e_,z),(a+e_,d-e_,z)],azar.uniform(.36,.62),m_)
        for i,j,w,h in rects(L,60,60):
            col.caja((x0+i*C,y0+j*C,-.1),(x0+(i+w)*C,y0+(j+h)*C,z),'blanco',MW,quita='-z')
    def alto(i,j): return 99 if not(0<=i<nx and 0<=j<ny) or PIR[i,j] else int(H[i,j])
    for di,dj in((1,0),(-1,0),(0,1),(0,-1)):
        vistos=set()
        for i in range(nx):
            for j in range(ny):
                L=int(H[i,j]); N=alto(i+di,j+dj)
                if not L or N>=L or (i,j) in vistos: continue
                n=1
                while n<4:
                    a,b=(i,j+n) if di else (i+n,j)
                    if a>=nx or b>=ny or H[a,b]!=L or alto(a+di,b+dj)!=N: break
                    vistos.add((a,b)); n+=1
                za,zb=N*PE,L*PE
                if di:
                    X=x0+(i+(di>0))*C; a,b=y0+j*C,y0+(j+n)*C
                    if di<0: a,b=b,a
                    cara_p([(X,a,za),(X,b,za),(X,b,zb),(X,a,zb)],azar.uniform(.42,.62),malla_de(X,a))
                else:
                    Y=y0+(j+(dj>0))*C; a,b=x0+i*C,x0+(i+n)*C
                    if dj>0: a,b=b,a
                    cara_p([(a,Y,za),(b,Y,za),(b,Y,zb),(a,Y,zb)],azar.uniform(.42,.62),malla_de(a,Y))
    print('plataforma: tambores fuera',sum(1 for t in TAMB if not H[int((t.x-x0)/C),int((t.y-y0)/C)]))
    return [m.objeto() for m in mallas.values()]
OB+=plataformas()
# ---------- piezas propias
def pieza(n,fn):
    m=Malla(n); fn(m); PIEZAS.append(m); return m
Id=Matrix()
def p_poste(m):
    m.tubo([(0,0,0),(0,0,.82)],[.05,.04],'madera_puesto',8,True); m.tubo([(0,0,.76),(0,0,.8)],.055,'cuerda',8,False)
pieza('poste_cordon',p_poste)
def p_craneo(m):
    elipsoide(m,Id,(0,0,.06),(.17,.17,.19),sub=2,ruido=.03,base=.95)
    bloque(m,Id,(-.09,.04,-.19),(.09,.14,-.08),.86,'piedra_talla',.008)
    for s in(-1,1): elipsoide(m,Id,(s*.07,.15,.05),(.05,.035,.05),sub=1,ruido=0,base=.22)
    elipsoide(m,Id,(0,.165,-.04),(.025,.02,.04),sub=1,ruido=0,base=.3)
    for k in range(5): bloque(m,Id,(-.075+k*.031,.13,-.135),(-.05+k*.031,.16,-.095),1.0,'piedra_talla',.003)
pieza('craneo_piedra',p_craneo)
def p_cuad(semilla,h):
    def f(m):
        R.seed(semilla); zb=PH+.22; bloque(m,Id,(-.44,-.44,0),(.44,.44,zb),.82,'piedra_talla',.02)
        entera=h>2.5; alto_=3.0 if entera else 1.7; n=3 if entera else 2; z=zb
        for i in range(n):
            zz=zb+alto_*(i+1)/n; bloque(m,Id,(-.31,-.31,z+.006),(.31,.31,zz),R.uniform(.84,.95),'piedra_talla',.006,.04 if entera or i<n-1 else .12); z=zz
        for k in range(4):     # relieve de guerrero: marco, cuerpo y tocado
            Mk=Matrix.Rotation(rad(90)*k,4,'Z')
            top=min(z-.15,zb+2.6); bloque(m,Mk,(-.21,.29,zb+.15),(.21,.325,top),R.uniform(.92,1.0),'piedra_talla',.004)
            for zz,rx,rz in((.55,.13,.2),(1.15,.15,.34),(1.7,.1,.12),(2.05,.16,.17)):
                if zb+zz+rz<z: elipsoide(m,Mk,(R.uniform(-.03,.03),.325,zb+zz),(rx,.035,rz),sub=1,ruido=.1,base=R.uniform(.82,.98),sucio=.05)
        if entera: bloque(m,Id,(-.43,-.43,z+.006),(.43,.43,z+.3),.92,'piedra_talla',.02,.1,False)
        else: bloque(m,Id,(-.24,-.2,z),(.14,.26,z+.14),.78,'piedra_talla',.06,.15,False)
        R.seed(100+semilla)
    return f
pieza('col_cuad_a',p_cuad(1,3.0)); pieza('col_cuad_b',p_cuad(2,3.0)); pieza('col_cuad_c',p_cuad(3,2.0))
def p_red(semilla,n):
    def f(m):
        R.seed(semilla); zb=PH+.2; bloque(m,Id,(-.43,-.43,0),(.43,.43,zb),.84,'piedra_talla',.02,.05); z=zb; hh=.5
        m.tubo([(0,0,zb),(0,0,zb+n*hh-.02)],.285,'piedra_talla',12,False,col=(.55,.52,.47))    # fondo de las juntas
        for i in range(n):
            r=.315*R.uniform(.985,1.015); ox,oy=R.uniform(-.006,.006),R.uniform(-.006,.006); c=tinte((semilla*3.1,i*1.7,z),R.uniform(.84,.96))
            m.tubo([(ox,oy,z+.005),(ox,oy,z+.022),(ox,oy,z+hh-.022),(ox,oy,z+hh-.005)],[r-.014,r,r,r-.014],'piedra_talla',12,True,col=c); z+=hh
        if n>4: bloque(m,Id,(-.4,-.4,z),(.4,.4,z+.26),.9,'piedra_talla',.02,.1,False)
        else: bloque(m,Id,(-.22,-.2,z-.02),(.16,.22,z+.13),.8,'piedra_talla',.06,.15,False)
        R.seed(200+semilla)
    return f
pieza('col_red_a',p_red(4,5)); pieza('col_red_b',p_red(5,5)); pieza('col_red_c',p_red(6,2))
def p_tambor(m): m.tubo([(-.3,0,PH+.31),(-.27,0,PH+.31),(.27,.02,PH+.31),(.3,.02,PH+.31)],[.29,.315,.315,.29],'piedra_talla',12,True,col=(.82,.78,.7))
pieza('tambor',p_tambor)
def p_piedra(semilla,s):
    def f(m):
        R.seed(semilla); bloque(m,Id,(-s[0],-s[1],-.05),(s[0],s[1],s[2]),.86,'piedra_talla',.07,.08); R.seed(300+semilla)
    return f
pieza('sillar_a',p_piedra(7,(.45,.28,.36))); pieza('sillar_b',p_piedra(8,(.3,.25,.25))); pieza('sillar_c',p_piedra(9,(.6,.3,.3)))
def p_mata(n_,h,c1,c2,l1=False):
    def f(m):
        R.seed(n_*7+l1)
        for i in range(3 if l1 else 18):
            a=R.uniform(0,6.283); r=R.random()**.6*.24; p=Vector((math.cos(a)*r,math.sin(a)*r,0)); d=Vector((math.cos(a),math.sin(a),0)); s=Vector((-d.y,d.x,0))*(.05 if l1 else .008); hh=h*R.uniform(.5,1.15); j=R.uniform(.85,1.15)
            tip=p+d*hh*R.uniform(.2,.8)+Vector((0,0,hh))
            m.malla([p-s,p+s,tip],[(0,1,2),(0,2,1)],'hoja',None,False,[tuple(x*j*.7 for x in c1)]*2+[tuple(x*j for x in c2)])
    return f
for nm,hh,c1,c2 in(('cesped_ch',.11,(.09,.12,.025),(.24,.24,.07)),('cesped_seco',.13,(.17,.13,.05),(.42,.33,.14))):
    pieza(nm,p_mata(1,hh,c1,c2)); pieza(nm+'_l1',p_mata(1,hh*.8,c1,c2,True))
def p_banco(m):
    R.seed(31)
    for k in range(3): m.caja((-.9,-.25+k*.17,.42),(.9,-.11+k*.17,.47),'madera_puesto',bisel=.012)
    for x in(-.72,.72): bloque(m,Id,(x-.11,-.22,0),(x+.11,.22,.42),.9,'piedra_talla',.015)
pieza('banco_piedra',p_banco)
# artesania
TONOS=['pint_rojo','pint_turquesa','pint_ocre','pint_verde','pint_azul','pint_crema','pint_negro']
def p_mascara(a,b,c,plumas):
    def f(m):
        R.seed(len(a)+len(b)*3)
        V=[];F=[]; nx,nz=8,10
        for j in range(nz+1):
            v=j/nz; z=-.17+.34*v; w=.125*math.sin(math.pi*(.18+.72*v))**.6
            for i in range(nx+1):
                u=i/nx*2-1; y=.085*math.sqrt(max(0,1-u*u*.85))*math.sin(math.pi*(.1+.8*v))**.4
                if abs(u)<.2 and .38<v<.62: y+=.03*(1-abs(u)*4)
                V.append((u*w,y,z))
        for j in range(nz):
            for i in range(nx):
                q=(j*(nx+1)+i,(j+1)*(nx+1)+i,(j+1)*(nx+1)+i+1,j*(nx+1)+i+1); mt=b if (j in(6,7) and i not in(3,4)) else c if j in(1,2) and 1<i<6 else a
                m.malla([V[k] for k in q],[(0,1,2,3)],mt,None,True)
        for s in(-1,1):
            m.caja((s*.05-.022,.085,.035),(s*.05+.022,.098,.058),'pint_negro'); m.caja((s*.135-.02,.0,-.05),(s*.135+.02,.025,.03),c,bisel=.008)
        m.caja((-.04,.09,-.085),(.04,.102,-.062),'pint_negro')
        for k in range(plumas):
            an=rad(-60+120*k/max(1,plumas-1)); p=Vector((math.sin(an)*.1,.0,.12+math.cos(an)*.04)); q=p+Vector((math.sin(an)*.12,-.01,math.cos(an)*.14)); s=Vector((math.cos(an),0,-math.sin(an)))*.024
            m.cara([p-s*.6,p+s*.6,q+s,q-s][::-1],(b,c,a)[k%3]); m.cara([p-s*.6,p+s*.6,q+s,q-s],(b,c,a)[k%3])
    return f
pieza('mascara_a',p_mascara('pint_turquesa','pint_rojo','pint_ocre',7)); pieza('mascara_b',p_mascara('pint_ocre','pint_verde','pint_rojo',5)); pieza('mascara_c',p_mascara('pint_rojo','pint_negro','pint_crema',9)); pieza('mascara_d',p_mascara('madera_puesto','pint_turquesa','pint_crema',0))
def p_piramide(m):
    for i in range(5):
        a=.11-i*.018; m.caja((-a,-a,i*.022),(a,a,(i+1)*.022),'pint_crema',bisel=.003)
    m.caja((-.022,-.022,.11),(.022,.022,.145),'pint_crema')
    for k in range(4): m.caja((-.016,0,0),(.016,.112,.004),'pint_ocre',Matrix.Rotation(rad(90)*k,4,'Z')@Matrix.Translation((0,0,.11))@Matrix.Rotation(rad(-48),4,'X')@Matrix.Translation((0,0,0)))
pieza('figura_piramide',p_piramide)
def p_jaguar(m):
    m.caja((-.045,-.09,.06),(.045,.09,.14),'pint_ocre',bisel=.025); m.caja((-.042,.07,.11),(.042,.15,.19),'pint_ocre',bisel=.02)
    for x in(-.032,.032):
        for y in(-.065,.06): m.caja((x-.014,y-.014,0),(x+.014,y+.014,.08),'pint_ocre')
        m.caja((x-.01,.1,.18),(x+.01,.125,.215),'pint_ocre'); m.caja((x*.6-.007,.149,.155),(x*.6+.007,.153,.168),'pint_negro')
    for k in range(9): m.caja((-.047,-.075+k*.018,.105+.012*(k%3)),(.047,-.064+k*.018,.116+.012*(k%3)),'pint_negro')
    m.tubo([(0,-.09,.11),(0,-.15,.13),(0,-.17,.2)],.012,'pint_ocre',6)
pieza('figura_jaguar',p_jaguar)
def p_cuenco(a,b):
    def f(m):
        m.tubo([(0,0,0),(0,0,.02),(0,0,.07),(0,0,.09)],[.05,.085,.12,.125],a,16,False); m.tubo([(0,0,.089),(0,0,.025)],[.11,.04],b,16,False); m.tubo([(0,0,.05),(0,0,.068)],[.108,.122],b,16,False)
    return f
pieza('cuenco_a',p_cuenco('pint_rojo','pint_crema')); pieza('cuenco_b',p_cuenco('pint_azul','pint_ocre'))
def p_sombrero(m):
    m.tubo([(0,0,0),(0,0,.015),(0,0,.02),(0,0,.1),(0,0,.125)],[.2,.19,.095,.08,.05],'paja',18,True); m.tubo([(0,0,.032),(0,0,.055)],[.096,.092],'pint_negro',18,False)
pieza('sombrero',p_sombrero)
def p_manta(cols):
    def f(m):
        # manta colgada: franjas con pliegues
        z=0; k=0
        for i in range(16):
            h=(.11,.035,.07,.025)[i%4]; mt=cols[(0,1,2,1)[i%4]]
            V=[];F=[]
            for q in range(11):
                u=q/10; x=-.42+.84*u; y=.025*math.sin(u*14+1)
                V+=[(x,y*(1.3-z),-z-h),(x,y*(1.3-z+h),-z)]
            for q in range(10): F.append((2*q,2*q+1,2*q+3,2*q+2))
            m.malla(V,F,mt,None,True); m.malla(V,[f_[::-1] for f_ in F],mt,None,True); z+=h
    return f
pieza('manta_a',p_manta(('tela_coral','tela_crema','tela_petroleo'))); pieza('manta_b',p_manta(('tela_azul','tela_crema','tela_mostaza'))); pieza('manta_c',p_manta(('tela_granate','tela_mostaza','tela_crema')))
def p_doblada(mt):
    def f(m):
        for k in range(3): m.caja((-.2,-.14,k*.04),(.2,.14,k*.04+.038),mt if k!=1 else 'tela_crema',bisel=.015)
        m.caja((-.202,-.02,.076),(.202,.02,.119),'tela_mostaza',bisel=.01)
    return f
pieza('doblada_a',p_doblada('tela_petroleo')); pieza('doblada_b',p_doblada('tela_granate'))
R.seed(91)
# ---------- puestos y entrada
def puesto(M,i):
    m=puestos_m[i//8]
    toldo=('toldo_rojo','toldo_azul','lona','toldo_verde','toldo_ocre','toldo_blanco')[(i*5+i//3)%6]
    W,D=1.5+R.uniform(-.1,.2),1.0
    for x in(-W,W):
        for y,h in((-D,2.45),(D,2.05)): m.tubo([M@Vector((x+R.uniform(-.03,.03),y,0)),M@Vector((x+R.uniform(-.03,.03),y,h+R.uniform(-.04,.04)))],.038,'madera_puesto',7)
    # toldo combado con faldon
    nx,ny=8,5; V=[];F=[]
    for j in range(ny+1):
        v=j/ny; y=-D-.15+(2*D+.55)*v
        for k in range(nx+1):
            u=k/nx; x=-W-.12+(2*W+.24)*u; z=2.47-.43*v-.07*math.sin(math.pi*u)*math.sin(math.pi*v)-.025*math.sin(u*19+i)*math.sin(v*5); V.append(M@Vector((x,y,z)))
    for j in range(ny):
        for k in range(nx): q=j*(nx+1)+k; F.append((q,q+1,q+nx+2,q+nx+1))
    m.malla(V,F,toldo,None,True); m.malla([p+Vector((0,0,-.012)) for p in V],[f[::-1] for f in F],toldo,None,True)
    for k in range(nx):
        a,b=V[ny*(nx+1)+k],V[ny*(nx+1)+k+1]
        for q in((a,b,b+Vector((0,0,-.16)),(a+b)/2+Vector((0,0,-.24)),a+Vector((0,0,-.16))),):
            m.cara(q,toldo); m.cara(q[::-1],toldo)
    # mesa con mantel
    tel=R.choice(('tela_crema','tela_coral','tela_azul','tela_petroleo','lona','tela_granate'))
    m.caja((-W+.1,.15,.78),(W-.1,.95,.83),'madera_puesto',M,.008)
    for x in(-W+.2,W-.2):
        for y in(.22,.86): m.caja((x-.035,y-.035,0),(x+.035,y+.035,.79),'madera_puesto',M)
    V=[];F=[];n=30
    for k in range(n+1):
        u=k/n; x=-W+.08+(2*W-.16)*u; V+=[M@Vector((x,.97+.02*math.sin(u*40),.84)),M@Vector((x,.99+.045*math.sin(u*40),.28+.03*math.sin(u*13)))]
    for k in range(n): F.append((2*k,2*k+2,2*k+3,2*k+1))
    m.malla(V,F,tel,None,True); m.malla(V,[f[::-1] for f in F],tel,None,True)
    m.cara([M@Vector(p) for p in((-W+.08,.14,.84),(W-.08,.14,.84),(W-.08,.97,.84),(-W+.08,.97,.84))],tel)
    gm=math.atan2(M[1][0],M[0][0])
    def en(n_,x,y,z,g=0,e=1):
        p=M@Vector((x,y,z)); pon(n_,p.x,p.y,p.z,gm+g,e)
    clase_=i%4
    x=-W+.3
    while x<W-.25:
        if clase_==0:
            for y in(.35,.72): en(R.choice(('figura_piramide','figura_jaguar','figura_jaguar','cuenco_a')),x+R.uniform(-.04,.04),y,.845,R.uniform(-.5,.5),R.uniform(.85,1.25))
            x+=.3
        elif clase_==1:
            en(R.choice(('mascara_a','mascara_b','mascara_c','mascara_d')),x,.55,.89,R.uniform(-.1,.1)); en(R.choice(('cuenco_a','cuenco_b','figura_piramide')),x,.82,.845,0,.9); x+=.38
        elif clase_==2:
            en(R.choice(('doblada_a','doblada_b')),x+.05,.5,.845,R.uniform(-.2,.2)); en('sombrero',x+.05,.8,.845,R.uniform(0,6),.85); x+=.46
        else:
            en(R.choice(('cuenco_a','cuenco_b')),x,.4,.845,0,R.uniform(.8,1.2)); en(R.choice(('figura_piramide','figura_jaguar')),x,.72,.845,R.uniform(-.6,.6),1.1); x+=.3
    # expositor de atras: mascaras colgadas o mantas
    m.tubo([M@Vector((-W,-D,2.0)),M@Vector((W,-D,2.0))],.022,'madera_puesto',6)
    if i%3==1:
        m.tubo([M@Vector((-W,-D,1.45)),M@Vector((W,-D,1.45))],.022,'madera_puesto',6)
        for k in range(6):
            for z in(1.78,1.24): en(R.choice(('mascara_a','mascara_b','mascara_c','mascara_d')),-W+.3+k*(2*W-.6)/5,-D+.05,z+R.uniform(-.03,.03),0,R.uniform(.9,1.1))
    else:
        for k in range(3): en(R.choice(('manta_a','manta_b','manta_c')),-W+.5+k*(W-.5),-D+.03+.015*k,1.99,R.uniform(-.03,.03),R.uniform(.92,1.05))
    if R.random()<.6: en(R.choice(('manta_a','manta_b','manta_c')),W-.02,.1,1.9,rad(90),.75)
    for k in range(2):
        if R.random()<.7: en(R.choice(('cuenco_a','cuenco_b','sombrero')),R.uniform(-W,W),1.3,0.0,R.uniform(0,6),1.3)
    caja_col(M,(-W,.15,0),(W,1.0,.9)); caja_col(M,(-W,-D-.08,0),(W,-D+.08,2.1))
    VEND.append([M@Vector((R.uniform(-.6,.6),-.3,0)),gm])
puestos_m=[Malla(f'puestos_{i}') for i in range(8)]; VEND=[]; PUESTOS=[]
ruta_p=[(-226,-24.5),(-188,-12),(-155,-6),(-141,19),(-139,55),(-135,70)]
np_=0
for a,b in zip(ruta_p,ruta_p[1:]):
    a=Vector((*a,0)); b=Vector((*b,0)); d=b-a; L=d.length; d.normalize(); n=Vector((-d.y,d.x,0)); s=2.5
    while s<L-2:
        for lado in(-1,1):
            p=a+d*(s+R.uniform(-.3,.3))+n*lado*(4.6+R.uniform(-.2,.5))
            if any((p-q).length<3.9 for q in PUESTOS) or d_camino(p.x,p.y)<1.7 or R.random()<.1: continue
            front=-n*lado   # la mesa (+y local) mira al camino
            g=math.atan2(front.y,front.x)-math.pi/2+R.uniform(-.06,.06)
            if np_<64: puesto(T(p.x,p.y,0,g),np_); PUESTOS.append(p); np_+=1
        s+=4.3
OB+=[m.objeto() for m in puestos_m if m.f]
print('puestos',np_)
def texto(m,M,s,tam,mt='pint_crema'):
    cu=bpy.data.curves.new('t','FONT'); cu.body=s; cu.size=tam; cu.align_x='CENTER'; cu.align_y='CENTER'; cu.resolution_u=3
    o=bpy.data.objects.new('t',cu); bpy.context.scene.collection.objects.link(o); dg=bpy.context.evaluated_depsgraph_get(); me=o.evaluated_get(dg).to_mesh()
    for p in me.polygons:
        pts=[M@Vector((me.vertices[i].co.x,0,me.vertices[i].co.y)) for i in p.vertices]; m.cara(pts,mt)
    bpy.data.objects.remove(o)
def cartel(m,M,lineas,w=1.5,z=1.0):
    for x in(-w/2+.1,w/2-.1): m.caja((x-.05,-.05,0),(x+.05,.05,z+.3),'madera_puesto',M,.01)
    m.caja((-w/2,.05,z-.28),(w/2,.1,z+.32),'madera_oscura',M,.012)
    for i,(s,t) in enumerate(lineas): texto(m,M@Matrix.Translation((0,.103,z+.12-i*.22))@Matrix.Rotation(math.pi,4,'Z'),s,t)
    caja_col(M,(-w/2,-.08,0),(w/2,.12,z+.3))
m=Malla('rotulos')
for x,y,tx,a,b in((-49,38,(8,8),'El Castillo','Pirámide de nueve cuerpos'),(-130,82,(-147,168),'Juego de Pelota','El mayor de Mesoamérica'),(116,3,(159,16),'Templo de los Guerreros','Y las Mil Columnas'),
                  (25,97,(34,111),'Plataforma de Venus','Danzas y ceremonias'),(-61,121,(-79,149),'Tzompantli','Muro de las calaveras')):
    d=Vector((x-tx[0],y-tx[1],0)).normalized(); g=math.atan2(d.y,d.x)-math.pi/2; cartel(m,T(x,y,0,g),[(a,.135),(b,.085)],1.9)
# entrada: portico de piedra y madera, taquilla con techo de palma
ME=T(-233,-29.5,0,math.atan2(10,35)-math.pi/2)      # +y local mira al este del camino
for s in(-1,1):
    bloque(m,ME,(s*3.6-.45,-.45,0),(s*3.6+.45,.45,.5),.9,quita=False)
    for k in range(7): bloque(m,ME,(s*3.6-.35,-.35,.5+k*.42),(s*3.6+.35,.35,.5+(k+1)*.42-.015),.92,quita=False)
    caja_col(ME,(s*3.6-.45,-.45,0),(s*3.6+.45,.45,3.5))
m.caja((-4.4,-.2,3.45),(4.4,.2,3.75),'madera_puesto',ME,.03); m.caja((-3.0,-.12,3.75),(3.0,.12,4.55),'madera_oscura',ME,.02)
for s,g in((1,0),(-1,math.pi)):
    Mt=ME@Matrix.Rotation(g,4,'Z')
    texto(m,Mt@Matrix.Translation((0,.125,4.15))@Matrix.Rotation(math.pi,4,'Z'),'ZONA ARQUEOLÓGICA',.4)
def palapa(M,hx,hy,h):
    for sx in(-1,1):
        for sy in(-1,1): m.tubo([M@Vector((sx*hx,sy*hy,0)),M@Vector((sx*hx,sy*hy,h))],.09,'madera_puesto',8)
    a,b=hx+.7,hy+.7; c=[Vector(p) for p in((-a,-b,h-.15),(a,-b,h-.15),(a,b,h-.15),(-a,b,h-.15))]; t=[Vector((-hx*.4,0,h+1.6)),Vector((hx*.4,0,h+1.6))]
    for q in((c[0],c[1],t[1],t[0]),(c[1],c[2],t[1]),(c[2],c[3],t[0],t[1]),(c[3],c[0],t[0])):
        m.cara([M@p for p in q],'paja'); m.cara([M@(p-Vector((0,0,.06))) for p in q][::-1],'paja')
    for k in range(4):
        p,q=c[k],c[(k+1)%4]; n=int((q-p).length/.09)
        for i in range(n):
            u=p.lerp(q,(i+.5)/n); d=(q-p).normalized()*.05; l=Vector((0,0,-R.uniform(.12,.34)))
            m.cara([M@(u-d),M@(u+d),M@(u+l)],'paja'); m.cara([M@(u-d),M@(u+d),M@(u+l)][::-1],'paja')
Mt=ME@T(-7.2,-1.0,0,rad(-90))
palapa(Mt,1.6,1.3,2.5)
m.caja((-1.5,.9,0),(1.5,1.2,1.05),'madera_puesto',Mt,.015); m.caja((-1.6,.85,1.05),(1.6,1.32,1.11),'madera_oscura',Mt,.012); caja_col(Mt,(-1.6,.85,0),(1.6,1.32,1.11))
m.caja((-1.5,-1.2,0),(1.5,-1.1,2.3),'madera_puesto',Mt); caja_col(Mt,(-1.5,-1.2,0),(1.5,-1.1,2.3))
texto(m,Mt@Matrix.Translation((0,1.215,.6))@Matrix.Rotation(math.pi,4,'Z'),'TAQUILLA',.3)
p=ME@Vector((5.6,3.0,0)); cartel(m,T(p.x,p.y,0,math.atan2(M_y:=ME[1][1],ME[0][1])-math.pi/2),[('Artesanías',.2),('Todo recto',.11)],1.5)
OB.append(m.objeto())
# palapas de descanso con bancos
m=Malla('palapas'); ASI=[]
for x,y,g in((-117,30,.6),(52,66,-2.2),(-28,-62,.2),(-158,-33,.3)):
    M=T(x,y,0,g); palapa(M,2.2,1.6,2.6); caja_col(M,(-2.3,-1.7,0),(-2.1,-1.5,2.6))
    for sx in(-1,1):
        for sy in(-1,1): caja_col(M,(sx*2.2-.1,sy*1.6-.1,0),(sx*2.2+.1,sy*1.6+.1,2.6))
    for yy,gg in((-1.0,0),(1.0,math.pi)):
        p=M@Vector((0,yy,0)); pon('banco_piedra',p.x,p.y,0,g+gg); caja_col(T(p.x,p.y,0,g+gg),(-.9,-.25,0),(.9,.27,.46))
        for xx in(-.45,.45):
            q=M@Vector((xx,yy,.47)); ASI.append([round(q.x,2),round(q.y,2),.0,round(g+gg,3),'sentado'])
OB.append(m.objeto())
# ---------- arboles, matas, piedras sueltas
def libre(x,y,dc=2.5,dp=6):
    return dentro(x,y) and not bajo_obra(x,y) and d_camino(x,y)>dc and not any((Vector((x,y,0))-q).length<dp for q in PUESTOS)
def en_explanada(x,y):
    q=MCi@Vector((x,y,0)); return max(abs(q.x),abs(q.y))<58
def en_columnas(x,y):
    return dist_seg(x,y,(70,-113),(141,52))<13 or dist_seg(x,y,(113,-33),(238,-79))<9 or dist_seg(x,y,(206,-112),(262,-132))<9 or dist_seg(x,y,(243,-70),(266,-134))<8
def en_pelota(x,y):
    q=MJi@Vector((x,y,0)); return abs(q.x)<28 and -90<q.y<86
arb=[]
def planta_arbol(x,y,n=None,e=None):
    if any(math.hypot(x-a,y-b)<5.5 for a,b in arb): return False
    arb.append((x,y)); pon(n or R.choice(('arbol_a','arbol_b','arbol_b')),x,y,0,R.uniform(0,6.3),e or R.uniform(.75,1.3)); return True
# borde del claro
for a,b in zip(POLI,POLI[1:]+POLI[:1]):
    L=math.dist(a,b); nx,ny=(b[1]-a[1])/L,-(b[0]-a[0])/L
    if dentro(a[0]+(b[0]-a[0])/2+nx*3,a[1]+(b[1]-a[1])/2+ny*3): pass
    else: nx,ny=-nx,-ny
    for i in range(int(L/8)):
        for k in range(2):
            d=R.uniform(1,7) if k==0 else R.uniform(7,20); t=(i+R.random())/int(L/8)
            x=a[0]+(b[0]-a[0])*t+nx*d; y=a[1]+(b[1]-a[1])*t+ny*d
            if libre(x,y) and not en_pelota(x,y) and not en_columnas(x,y): planta_arbol(x,y)
            x+=R.uniform(-2,2); y+=R.uniform(-2,2)
            if libre(x,y,1.5) and not en_pelota(x,y) and not en_columnas(x,y): pon(R.choice(('duna_a','duna_b','verde_a','duna_b')),x,y,-.05,R.uniform(0,6.3),R.uniform(.7,1.3))
# arboles sueltos
for x,y in((-118,14),(-96,58),(-66,66),(-104,89),(-40,77),(64,58),(88,30),(-84,-10),(-96,-70),(-20,-85),(40,-78),(-150,40),(-172,30),(75,100),(-190,-40),(-205,-2),(-168,-28),(-122,-12),(-214,-46),(-182,-40),(-128,44),(-156,26),(-163,62),(-119,75),(10,150),(60,128),(110,95),(215,40),(250,10),(190,-40),(165,-60),(-228,-55),(-240,-12),(-202,-30),(-170,4),(-152,-24)):
    x+=R.uniform(-2,2); y+=R.uniform(-2,2)
    if libre(x,y,2.5,4.5): planta_arbol(x,y,e=R.uniform(.9,1.35))
n=0
while n<60:
    x,y=R.uniform(-250,300),R.uniform(-165,290)
    if libre(x,y,4) and not en_explanada(x,y) and not en_pelota(x,y) and not en_columnas(x,y) and planta_arbol(x,y): n+=1
# matas de hierba
for cuantas,caja_,dens in((5000,(-250,-165,305,290),0),(4500,(-150,-90,80,140),1)):
    n=0
    while n<cuantas:
        x,y=R.uniform(caja_[0],caja_[2]),R.uniform(caja_[1],caja_[3])
        g=noise.noise(Vector((x*.13,y*.13,21)))
        if g<-.12 or not libre(x,y,.1,2.0): continue
        c=clase(x,y)
        if c=='tierra' and R.random()<.75: continue
        pon('cesped_seco' if c in('tierra','seca') else 'cesped_ch',x,y,0,R.uniform(0,6.3),R.uniform(.6,1.35)); n+=1
# brotes al pie de los muros y en las repisas erosionadas
for i in range(700):
    k=R.choice((2,2,3)); t=R.randrange(1,9); a=A0-t*DA+R.uniform(.05,.75); s=R.uniform(7,a-.5) if a>7.5 else 0
    if not s: continue
    p=MC@Matrix.Rotation(rad(90)*k,4,'Z')@Vector((R.choice((-1,1))*s,a,0)); pon(R.choice(('cesped_ch','cesped_seco','cesped_seco')),p.x,p.y,t*HT-.01,R.uniform(0,6.3),R.uniform(.7,1.6))
for i in range(260):
    k=R.choice((2,2,3)); t=R.randrange(1,9); a=A0-t*DA; s_=R.choice((-1,1))*R.uniform(7,max(7.1,a-1)); p=MC@Matrix.Rotation(rad(90)*k,4,'Z')@Vector((s_,a+R.uniform(-.1,.15),0)); pon('cesped_seco',p.x,p.y,t*HT-.02,R.uniform(0,6.3),R.uniform(1.2,2.4))
# hileras de piedras numeradas en el suelo (como en las zonas en restauracion)
for x0,y0,g,nn,filas in((-108,75,1.2,18,3),(52,-20,-.4,14,4),(188,30,1.0,22,3),(-200,45,1.6,16,2),(95,100,.2,20,3),(-45,-95,-.3,16,3)):
    for j in range(filas):
        for i in range(nn):
            p=Vector((x0,y0,0))+Matrix.Rotation(g,4,'Z')@Vector((i*1.15+R.uniform(-.2,.2),j*1.1+R.uniform(-.2,.2),0))
            if R.random()<.15 or not libre(p.x,p.y,1.2,3): continue
            nm=R.choice(('sillar_a','sillar_b','sillar_c')); pon(nm,p.x,p.y,0,g+R.uniform(-.3,.3),R.uniform(.7,1.15))
for i in range(500):
    x,y=R.uniform(-200,280),R.uniform(-140,260)
    if libre(x,y,1.0,3): pon('sillar_b',x,y,-.1,R.uniform(0,6.3),R.uniform(.18,.45))
OB+=[m.objeto() for m in OB_C]
# ---------- piezas -> objetos, choques y datos
po=[p.objeto() for p in PIEZAS]; OB+=po
def redondea(o):   # valores redondos: meshopt comprime mucho mas
    me=o.data; n=len(me.vertices); a=np.empty(n*3,np.float32); me.vertices.foreach_get('co',a); me.vertices.foreach_set('co',np.round(a*256)/256)
    for u in me.uv_layers:
        b=np.empty(len(u.data)*2,np.float32); u.data.foreach_get('uv',b); u.data.foreach_set('uv',np.round(b*32)/32)
    for c in me.color_attributes:
        b=np.empty(len(c.data)*4,np.float32); c.data.foreach_get('color_srgb',b); c.data.foreach_set('color_srgb',np.round(b*28)/28)
    me.update()
for o in OB:
    if o.name not in I and not o.name.startswith('suelo'): redondea(o)
cajas={'col_cuad_a':(.34,.34,3.9),'col_cuad_b':(.34,.34,3.9),'col_cuad_c':(.34,.34,2.4),'col_red_a':(.32,.32,3.3),'col_red_b':(.32,.32,3.3),'col_red_c':(.32,.32,1.7),'tambor':(.34,.33,.96),'sillar_a':(.45,.28,.36),'sillar_c':(.6,.3,.3),'poste_cordon':(.05,.05,.8)}
choques_inst(col,I,cajas)
for n_ in('arbol_a','arbol_b'): pass
def yaw_a(dx,dy): return math.atan2(-dx,dy)
puestos_g=[]
for i,(p,g) in enumerate(VEND):
    if i%2==0: puestos_g.append([round(p.x,2),round(p.y,2),0,round(g,3),'sentado' if i%6==0 else 'quieto'])
for x,y,tx,ty,q in((-18,47,0,0,'quieto'),(-15.5,47.8,0,0,'saludar'),(12,52,0,0,'quieto'),(-49,30,0,0,'quieto'),(30,37,0,0,'quieto'),(-135,135,-147,168,'quieto'),(-148,160,-160,170,'saludar'),(112,8,159,16,'quieto'),(30,94,34,111,'quieto'),(-64,124,-79,149,'quieto'),(96,-40,120,-20,'quieto')):
    d=Vector((tx-x,ty-y)); puestos_g.append([x,y,0,round(math.atan2(d.y,d.x)-math.pi/2,3),q])
def ruta(pts): return [[x,y,0] for x,y in pts]
rutas=[ruta([(-226,-23),(-188,-12),(-155,-6),(-141,19),(-139,55),(-155,-6),(-188,-12)]),
       ruta([(-139,55),(-121,49),(-94,31),(-58,20),(-71,13),(-58,20),(-51,39),(-25,53),(21,54),(-25,53),(-58,20),(-94,31)]),
       ruta([(21,54),(58,36),(109,11),(58,36),(25,62),(24,81),(31,133),(16,133),(-40,133),(16,133),(31,133),(24,81)]),
       ruta([(-44,133),(-52,178),(-81,185),(-105,200),(-121,218),(-105,200),(-81,185),(-52,178)]),
       ruta([(-61,-41),(-31,-48),(27,-46),(88,-45),(108,-53),(88,-45),(27,-46),(-31,-48)]),
       ruta([(-152,150),(-145,180),(-136,200),(-150,175),(-158,140)])]
datos=dict(nombre='Chichén Itzá',inicio=[-246,-37.5,0.05,round(yaw_a(30,18),3)],
  amb=dict(hora=12.3,norte=0,sol=[45,182],bosque=dict(poli=[list(p) for p in POLI],z=-0.2,n=1500,esc=1.3,m='hierba_verde'),luz=dict(caja=[-262,-172,-0.6,312,296,33],paso=[4,4,2.1])),
  inst=I,gente=dict(puestos=puestos_g,rutas=rutas),asientos=ASI,
  sitios=[[-236,-31,0,'Entrada',14],[-175,-11,0,'Puestos de artesanía',30],[0,42,0,'El Castillo',22],[-147,168,0,'Juego de Pelota',30],[124,6,0,'Templo de los Guerreros',20],[104,-40,0,'Las Mil Columnas',32],[34,98,0,'Plataforma de Venus',12],[-66,135,0,'Tzompantli',14]],
  mapa=dict(caja=[-260,-172,310,296]))
for n_,L in I.items():
    if n_ not in [p.n for p in PIEZAS] and not n_.startswith(('arbol','duna','verde')): print('OJO sin pieza',n_)
exporta(OB,SAL+'chichen.glb',export_meshopt_extension='KHR_meshopt_compression'); exporta([col.objeto()],SAL+'chichen_col.glb',export_normals=False,export_texcoords=False,export_materials='NONE')
json.dump(datos,open(SAL+'chichen.json','w',encoding='utf8'),separators=(',',':'),ensure_ascii=False)
print({k:len(v) for k,v in I.items()}); print('mallas',sum(len(o.data.materials) for o in OB if o.name not in I))
