"""Calzado: zapatilla con suela, cordones y puntera; bota de cordones; zapato plano de tira."""
import math,numpy as np
from base import *
from util import uni,cinta,Sup,lazos,remuestra,caja,orienta

def grad(f,V,e=.0015):
    g=np.stack([f(V+np.eye(3)[i]*e)-f(V-np.eye(3)[i]*e) for i in range(3)],1)
    return g/np.maximum(nrm(g),1e-12)[:,None]
def calzar(c,tipo):
    hd=c.hd
    for s in(1,-1):
        cxz=s*.101; P_='Left' if s>0 else 'Right'
        def peso_pie(V,P_=P_):
            out=[]
            for p in V:
                a=float(ss(-.065,-.115,p[1])); sube=float(ss(.115,.175,p[2]))
                d={P_+'Leg':sube,P_+'Foot':(1-sube)*(1-a),P_+'ToeBase':(1-sube)*a}
                out.append({k:v for k,v in d.items() if v>.003})
            return out
        def campo(P,cxz=cxz,s=s):
            d=elip(P,(cxz-s*.001,.022,.060),(.045,.058,.050))
            d=smin(d,cono(P,(cxz,.008,.062),(cxz+s*.003,-.092,.040),.0445,.0395),.025)
            d=smin(d,elip(P,(cxz+s*.004,-.114,.034),(.048,.060,.030)),.02)
            if tipo=='bota': d=smin(d,cono(P,(cxz,.018,.075),(cxz,.016,.262),.049,.053),.022)
            return d
        def corta(V,cxz=cxz):
            x,y,z=V[:,0],V[:,1],V[:,2]; boca=np.sqrt((x-cxz)**2+((y-.014)*.85)**2)
            if tipo=='bota': return np.maximum(.028-z,z-.235)
            if tipo=='plana': return np.maximum(.020-z,np.maximum(z-(.052+.35*np.maximum(y-.01,0)),np.minimum(.048-boca,-(y+.11))))
            return np.maximum(.026-z,np.minimum(.040-boca,z-(.092+.25*np.maximum(y-.02,0))))
        m={'zapatilla':'zapatilla','bota':c.p.get('mat_bota','plastico_negro'),'plana':'cuero_marron'}[tipo]
        V,T=redes(campo,(cxz-.075,-.20,.0),(cxz+.075,.10,.27 if tipo=='bota' else .135),.0042 if hd else .0085)
        V,T=reduce(V,T,(320 if hd else 150) if tipo!='bota' else 180,1)
        V,T=recorta(V,T,corta)
        sup=Sup(V,T)
        for l in lazos(V,T):
            L=V[l]
            if L[:,2].mean()>.06 or tipo=='plana':
                C=remuestra(L,(24 if hd else 8),1); ro=.0055 if tipo!='plana' else .0028
                c.pon(*cinta(C,grad(campo,C),[(math.cos(t)*ro-ro*.5,math.sin(t)*ro) for t in np.linspace(0,2*math.pi,6 if hd else 4,endpoint=False)],cerrada=True),m,peso_pie)
        nc=grad(campo,V); Vd,Td=(V,T) if not hd else dobladillo(V,T,.004,.008); c.pon(Vd,Td,m,peso_pie,normales=nc)
        # suela: canto con escalon y ranura
        n=22 if hd else 10
        def anillo(z,k,levanta=True):
            L=[]
            for i in range(n):
                t=2*math.pi*i/n; co,sn=math.cos(t),math.sin(t)
                y=-.048+.136*math.copysign(abs(sn)**.85,sn)
                w=np.interp(y,[-.185,-.12,-.04,.04,.088],[.046,.052,.043,.045,.042])
                x=cxz+s*.004*ss(.0,-.15,y)+w*math.copysign(abs(co)**.75,co)*k
                L.append((x,-.048+(y+.048)*(1+(k-1)*.45),z+(.012*max(0,(-.13-y)/.055) if levanta else 0)))
            return L
        def banda(a,b,mt):
            V=np.array(a+b); T=[]
            for i in range(n):
                q=(i+1)%n; T+=[(i,q,n+q),(i,n+q,n+i)]
            V,T=orienta(V,np.array(T),np.array([(cxz,np.mean([V[j][1] for j in t]),np.mean([V[j][2] for j in t])) for t in T])); c.pon(V,T,mt,peso_pie,suave=False)
        claro='zapatilla' if tipo=='zapatilla' else 'goma'
        if tipo=='plana': perf=[(.000,.93,'goma'),(.004,1.03,'goma'),(.014,1.02,m),(.021,.90,m),(.023,.74,None)]
        elif hd: perf=[(.000,.91,'goma'),(.005,1.035,'goma'),(.011,1.045,'goma'),(.013,1.0,claro),(.017,1.035,claro),(.028,1.030,claro),(.034,.95,claro),(.036,.78,None)]
        else: perf=[(.000,.93,'goma'),(.012,1.04,claro),(.030,1.00,claro),(.035,.80,None)]
        R=[anillo(z,k) for z,k,_ in perf]
        for i in range(len(perf)-1): banda(R[i],R[i+1],perf[i][2])
        for ring,sg in((R[0],-1),(R[-1],1)):
            V=np.array(ring+[tuple(np.mean(ring,0))]); T=np.array([(i,(i+1)%n,n) for i in range(n)])
            V,T=orienta(V,T,np.array([np.mean(ring,0)-np.array((0,0,sg*.01))]*n)); c.pon(V,T,'goma' if sg<0 else m,peso_pie,suave=False)
        def sobre(x,y,alza=.0022):
            h,nn=sup.rayo((x,y,.5),(0,0,-1))
            return (None,None) if h is None else (h+nn*alza,nn)
        if tipo=='plana':
            P=[];N=[]
            for x in np.linspace(cxz-.046,cxz+.046,9):
                h,nn=sup.rayo((x,-.050,.5),(0,0,-1))
                z=max(h[2] if h is not None else 0,.052+.030*max(0,1-((x-cxz)/.040)**2))
                P.append(np.array((x,-.050,z+.002))); N.append(uni((x-cxz,0,.03)))
            c.pon(*cinta(P,N,[(-.001,-.007),(.003,-.006),(.003,.006),(-.001,.007)]),m,peso_pie,suave=False)
            continue
        # lengueta y cordones cruzados con lazada
        cord='tela_gris' if tipo=='zapatilla' else c.p.get('mat_cordon','arma_cinta')
        ys=np.linspace(-.022,-.092,5 if hd else 4) if tipo=='zapatilla' else np.linspace(-.040,-.082,3)
        an=.020
        def tira(a,b,k=5):
            P=[];N=[]
            for t in np.linspace(0,1,k):
                q=a+(b-a)*t; h,nn=sobre(q[0],q[1],.0030)
                if h is not None: P.append(h); N.append(nn)
            if len(P)>1: c.pon(*cinta(P,N,[(-.0008,-.0028),(.0022,0),(-.0008,.0028)],tapas=False),cord,peso_pie,suave=False)
        for i in range(len(ys)-1):
            tira(np.array((cxz-an,ys[i])),np.array((cxz+an,ys[i+1])),5 if hd else 3); tira(np.array((cxz+an,ys[i])),np.array((cxz-an,ys[i+1])),5 if hd else 3)
        if tipo=='bota':
            for z in np.linspace(.11,.21,5 if hd else 3):
                P=[];N=[]
                for x in np.linspace(cxz-.022,cxz+.022,4 if hd else 3):
                    h,nn=sup.rayo((x,-.5,z),(0,1,0))
                    if h is not None: P.append(h+nn*.0035); N.append(nn)
                if len(P)>1:
                    for a,b in((0,len(P)-1),(len(P)-1,0)):
                        Q=[P[k] for k in range(len(P))] if a==0 else P[::-1]; Nq=N if a==0 else N[::-1]
                        c.pon(*cinta([q+np.array((0,0,.011*(k/(len(Q)-1)-.5)*2)) for k,q in enumerate(Q)],Nq,[(-.001,-.0028),(.0024,0),(-.001,.0028)],tapas=False),cord,peso_pie,suave=False)
        if hd:
            h,nn=sobre(cxz,ys[0]+.004,.006)
            if h is not None:
                for q_,sg in((1,1),(2,-1)):
                    lazo=[h,h+np.array((sg*.016,.010,.004)),h+np.array((sg*.024,.000,-.002)),h+np.array((sg*.012,-.004,-.001)),h]
                    c.pon(*cinta(lazo,[(0,0,1)]*5,[(-.0008,-.0024),(.0022,0),(-.0008,.0024)],tapas=False),cord,peso_pie,suave=False)
                    cabo=[h,h+np.array((sg*.020,-.012,-.006)),h+np.array((sg*.028,-.022,-.018))]
                    c.pon(*cinta(cabo,[(0,0,1)]*3,[(-.0008,-.0020),(.0020,0),(-.0008,.0020)]),cord,peso_pie,suave=False)
        # puntera y contrafuerte: piezas sobrepuestas
        if tipo=='zapatilla':
            n_=13 if hd else 7
            for franja,(y0,y1) in (('punta',(-.132,-.158)),):
                pass
            def arco(yy,zz,n_=n_,desde=1):
                P=[];N=[]
                for a in np.linspace(-1.9,1.9,n_):
                    d=np.array((math.sin(a)*1.0,-math.cos(a)*desde,0)); o=np.array((cxz,yy,zz))+d*.3
                    h,nn=sup.rayo(o,-d)
                    if h is not None: P.append(h+nn*.0022); N.append(nn)
                return P,N
            P,N=arco(-.105,.042)
            if len(P)>2: c.pon(*cinta(P,N,[(-.002,-.010),(.0022,-.009),(.0022,.006),(-.002,.008)]),'tela_gris',peso_pie,suave=False)
            P,N=arco(.040,.052,desde=-1)
            if len(P)>2: c.pon(*cinta(P,N,[(-.002,-.014),(.0022,-.012),(.0022,.010),(-.002,.012)]),'tela_gris',peso_pie,suave=False)
