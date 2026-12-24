"""Cielos y texturas calculadas (agua, espuma, ruido) para el juego. py cielos.py"""
import numpy as np,cv2,json,os,math
from PIL import Image
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'); W=R+'/web/tex/'; os.environ['OPENCV_IO_ENABLE_OPENEXR']='1'
C=dict(dia='kloofendal_48d_partly_cloudy_puresky',tarde='qwantani_late_afternoon_puresky',ocaso='belfast_sunset_puresky',ocaso2='industrial_sunset_02_puresky',anochece='qwantani_dusk_2_puresky',noche='qwantani_night_puresky',tormenta='kloofendal_overcast_puresky',manana='table_mountain_2_puresky')
D={}
for k,f in C.items():
    a=cv2.imread(f'{R}/_materiales/hdris/{f}.hdr',cv2.IMREAD_UNCHANGED)[...,::-1].astype(np.float32); h,w=a.shape[:2]; L=a@np.array([.2126,.7152,.0722],np.float32)
    up=a[:h//2]; LU=cv2.GaussianBlur(L[:h//2],(0,0),3); y,x=np.unravel_index(LU.argmax(),LU.shape); el=90-(y+.5)/h*180; az=(x+.5)/w*360   # az: columna de la imagen
    med=float(np.median(L[:h//2])); S=float(np.percentile(up,99.0))*1.35; q=np.clip(up/S,0,1); 
    q=cv2.resize(q,(4096,1024),interpolation=cv2.INTER_AREA); q=np.vstack([q,q[-1:].repeat(0,0)]); e=q**(1/2.2)*255+np.random.default_rng(1).uniform(-.5,.5,q.shape)
    Image.fromarray(e.clip(0,255).round().astype('uint8')).save(f'{W}cielo_{k}.webp',quality=93,method=5)
    c=np.minimum(up,S); th=np.sin((np.arange(h//2)+.5)/h*np.pi)*np.cos((np.arange(h//2)+.5)/h*np.pi); irr=(c*th[:,None,None]).sum((0,1))*(np.pi/h)*(2*np.pi/w); hor=c[h//2-40:h//2-6].mean((0,1))
    D[k]=dict(s=round(S,4),el=round(float(el),1),az=round(float(az),1),irr=[round(float(v),4) for v in irr],hor=[round(float(v),4) for v in hor],med=round(med,4)); print(k,D[k],os.path.getsize(f'{W}cielo_{k}.webp')//1000,'KB')
json.dump(D,open(R+'/web/datos/cielos.json','w'))
rg=np.random.default_rng(5); N=512; fx=np.fft.fftfreq(N)*N; KX,KY=np.meshgrid(fx,fx); K=np.hypot(KX,KY); K[0,0]=1
def campo(pend,k0,k1,dirx=0): 
    A=K**(-pend)*np.exp(-(k0/K)**4)*np.exp(-(K/k1)**2); 
    if dirx: A=A*(.25+np.abs(KX/K)**dirx)
    A[0,0]=0; z=np.fft.ifft2(np.fft.fft2(rg.normal(size=(N,N)))*A).real; return z/z.std()
def nor(z,f):
    dx=(np.roll(z,-1,1)-np.roll(z,1,1))*f; dy=(np.roll(z,-1,0)-np.roll(z,1,0))*f; n=np.dstack([-dx,-dy,np.ones_like(z)]); return n/np.linalg.norm(n,axis=2,keepdims=True)
z=campo(1.7,4,60); n=nor(z,3.2); Image.fromarray(np.dstack([n[...,0]*.5+.5,n[...,1]*.5+.5,(z*.18+.5)]).clip(0,1).__mul__(255).astype('uint8')).save(W+'agua_n.png')
z=campo(1.55,3,90,2); n=nor(z,3.2); Image.fromarray(np.dstack([n[...,0]*.5+.5,n[...,1]*.5+.5,(z*.18+.5)]).clip(0,1).__mul__(255).astype('uint8')).save(W+'mar_n.png')
def fbm(p): z=campo(p,2,200); return (z*.2+.5).clip(0,1)
Image.fromarray((np.dstack([fbm(1.9),fbm(1.4),fbm(1.0)])*255).astype('uint8')).save(W+'ruido.png')
def worley(n,s):
    P=np.random.default_rng(s).uniform(0,N,(n,2)); Q=np.vstack([P+[a,b] for a in(-N,0,N) for b in(-N,0,N)]); from scipy.spatial import cKDTree; yy,xx=np.mgrid[:N,:N]; d,_=cKDTree(Q).query(np.c_[yy.ravel(),xx.ravel()],k=2); return (d[:,1]-d[:,0]).reshape(N,N)*math.sqrt(n)/N,(d[:,0]).reshape(N,N)*math.sqrt(n)/N
a1,_=worley(90,1); a2,_=worley(420,2); a3,_=worley(1600,3); lace=np.exp(-a1*7)*.6+np.exp(-a2*6)*.55+np.exp(-a3*5)*.35; fo=lace*(.35+1.1*fbm(1.5)); g=np.dstack([fo.clip(0,1),np.exp(-a1*9)*.8+np.exp(-a2*9)*.4,fbm(1.7)]); Image.fromarray((g.clip(0,1)*255).astype('uint8')).save(W+'espuma.png')
print('ok')
