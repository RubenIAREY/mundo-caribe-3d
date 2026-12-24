"""Brazos y piernas con forma anatomica: anillos con radio propio en cada angulo (codo, antebrazo, rodilla, gemelos, tobillo)."""
import math,numpy as np
from base import *
from util import orienta,uni

def anillos(C,U,W,R,lados):
    """C centros, U y W ejes por anillo, R(i,ang) -> radio en u y en w."""
    V=[];T=[];Cc=[]
    for i in range(len(C)):
        for k in range(lados):
            a=2*math.pi*k/lados; ru,rw=R(i,a); V.append(C[i]+U[i]*math.cos(a)*ru+W[i]*math.sin(a)*rw)
    for i in range(len(C)-1):
        for k in range(lados):
            a=i*lados+k; b=i*lados+(k+1)%lados; T+=[(a,b,b+lados),(a,b+lados,a+lados)]; Cc+=[(C[i]+C[i+1])/2]*2
    V,T=orienta(V,T,np.array(Cc)); return V,T
def bulto(t,a,t0,st,a0,sa,h):
    """Gaussiana en (altura, angulo en grados)."""
    da=(math.degrees(a)-a0+180)%360-180
    return h*math.exp(-((t-t0)/st)**2-(da/sa)**2)

def brazo(c,s,desde=.095):
    j=c.J[s]; S,E,W,v,n=j['S'],j['E'],j['W'],j['v'],j['n']; hd=c.hd; mu=c.mu; rk=c.K**.8*(.95 if mu else 1.10)
    T0=[.03,.065,.095,.13,.17,.21,.245,.268,.285,.300,.320,.345,.375,.41,.45,.49,.522,.540,.556]
    if not hd: T0=[.03,.095,.17,.245,.285,.315,.355,.41,.48,.525,.556]
    ts=[t for t in T0 if t>=desde-.001]
    perfil=np.array([(.02,.040,.040),(.065,.040,.039),(.11,.0355,.0355),(.17,.0365,.0345),(.235,.0325,.0325),(.268,.0295,.0325),(.285,.0300,.0350),(.305,.0320,.0345),(.345,.0375,.0335),(.39,.0345,.0300),(.45,.0285,.0235),(.50,.0250,.0185),(.530,.0280,.0172),(.556,.0272,.0165)])
    C=[S+(E-S)*(t/.285) if t<=.285 else E+(W-E)*((t-.285)/.26) for t in ts]
    d1=uni(E-S); d2=uni(W-E)
    U=[];Wv=[]
    for t in ts:
        d=d1 if t<.26 else d2 if t>.31 else uni(d1+d2)
        u=uni(v-d*(v@d)); w=np.cross(d,u); w=w if w@n>0 else -w; U.append(u); Wv.append(w)
    m=1.0 if mu else .55   # musculo
    def R(i,a):
        t=ts[i]; rv=np.interp(t,perfil[:,0],perfil[:,1]); rn=np.interp(t,perfil[:,0],perfil[:,2])
        # angulos: 0 delante, 90 dentro, 180 detras, 270 fuera
        x=(bulto(t,a,.070,.045,270,75,.0050*m+.001)+bulto(t,a,.165,.050,0,55,.0042*m)+bulto(t,a,.135,.055,180,60,.0040*m)
           +bulto(t,a,.288,.014,180,38,.0085)+bulto(t,a,.272,.012,180,70,-.0012)+bulto(t,a,.292,.016,0,45,-.0038)
           +bulto(t,a,.335,.040,300,60,.0062*m+.001)+bulto(t,a,.345,.040,75,55,.0030*m)+bulto(t,a,.528,.011,215,38,.0036))
        return ((rv+x)*rk,(rn+x)*rk)
    V,T=anillos(C,U,Wv,R,12 if hd else 8)
    col=c.tono(V,[(E-v*.035,(.022,.022,.028),.75),(S,(.0,.0,.0),0)],[(E+v*.036,(.022,.02,.022),.14)])
    c.pon(V,T,'piel',c.cuerpo,col=col)

def pierna(c,s,arriba=.66,peso=None):
    j=c.J[s]; H,Kn,A=j['H'],j['K'],j['A']; hd=c.hd; mu=c.mu; kk=c.K**.7*(1.02 if mu else 1.07)
    Z0=[.70,.66,.62,.58,.545,.522,.505,.488,.470,.450,.420,.390,.360,.320,.280,.235,.190,.150,.120,.098,.082,.062]
    if not hd: Z0=[.70,.60,.535,.502,.470,.400,.340,.240,.130,.085,.062]
    zs=[z for z in Z0 if z<=arriba]
    perfil=np.array([(.055,.0300,.0340,0),(.085,.0325,.0340,0),(.12,.0290,.0300,.001),(.19,.0300,.0315,.001),(.27,.0375,.0390,.003),(.35,.0470,.0485,.007),(.40,.0480,.0500,.008),(.45,.0440,.0455,.002),(.50,.0455,.0455,-.003),(.545,.0460,.0465,0),(.62,.0545,.0550,0),(.70,.0620,.0630,0)])
    C=[]
    for z in zs:
        q=Kn+(H-Kn)*((z-Kn[2])/(H[2]-Kn[2])) if z>Kn[2] else A+(Kn-A)*((z-A[2])/(Kn[2]-A[2]))
        C.append(np.array((q[0],q[1]+np.interp(z,perfil[:,0],perfil[:,3]),z)))
    U=[np.array((0,-1.,0))]*len(C); W=[np.array((s*1.,0,0))]*len(C)
    m=1.0 if mu else .65
    def R(i,a):
        z=zs[i]; rx=np.interp(z,perfil[:,0],perfil[:,1]); ry=np.interp(z,perfil[:,0],perfil[:,2])
        # angulos: 0 delante, 90 fuera, 180 detras, 270 dentro
        x=(bulto(z,a,.508,.020,0,38,.0085)+bulto(z,a,.505,.018,55,28,-.0022)+bulto(z,a,.505,.018,-55,28,-.0022)     # rotula y sus hoyos
           +bulto(z,a,.455,.016,0,30,.0038)+bulto(z,a,.40,.11,10,28,.0024)                                             # tuberosidad y espinilla
           +bulto(z,a,.505,.030,180,35,-.0045)+bulto(z,a,.505,.04,135,22,.0032)+bulto(z,a,.505,.04,225,22,.0032)     # hueco popliteo y tendones
           +bulto(z,a,.385,.048,218,48,.0100*m)+bulto(z,a,.405,.042,145,45,.0072*m)                                    # gemelos
           +bulto(z,a,.600,.055,320,45,.0048*m)                                                                        # vasto interno
           +bulto(z,a,.090,.014,95,35,.0052)+bulto(z,a,.100,.014,270,35,.0058)+bulto(z,a,.125,.06,180,22,.0045))      # tobillos y aquiles
        return ((ry+x)*kk,(rx+x)*kk)
    V,T=anillos(C,U,W,R,14 if hd else 8)
    col=c.tono(V,[(Kn+np.array((0,-.047,.008)),(.028,.025,.032),.55),(A+np.array((s*.03,0,0)),(.02,.02,.02),.3)],[(Kn+np.array((0,.045,0)),(.03,.02,.02),.16)])
    c.pon(V,T,'piel',peso or c.cuerpo,col=col)
