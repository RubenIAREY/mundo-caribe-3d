"""py -X utf8 blender/personas6/textura.py  -> web/tex/nuevo_pelo/mechones.webp (1024x1024, 8 columnas; raiz arriba).
RGB = claro/oscuro de cada hebra (dato, no color); alfa = hebras finas con puntas desflecadas.
0 opaco (casquete, cejas, barba) · 1,2 densos · 3 suelto · 4 nacimiento · 5 rizado · 6 corto · 7 ondulado"""
import os,math,numpy as np
from PIL import Image,ImageDraw,ImageFilter
R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
S=1024; E=3; CW=S//8; rg=np.random.default_rng(12)
col=np.zeros((S,S),float); alfa=np.zeros((S,S),float)
def columna(k,n,ancho,largo,raiz,onda=(0,1),punta=.55,junta=0,recoge=.0,grupos=9,luz=(.45,.20),fondo=False,desvanece=0):
    W,H=CW*E,S*E; C=Image.new('L',(W,H),int(255*luz[0]*.75) if fondo else 0); A=Image.new('L',(W,H),255 if fondo else 0); dc=ImageDraw.Draw(C); da=ImageDraw.Draw(A)
    gx=rg.uniform(.10,.90,grupos); gl=rg.uniform(-.16,.16,grupos); gf=rg.uniform(0,6.3,grupos); gk=rg.uniform(*largo,grupos)
    hebras=[]
    for i in range(n):
        g=rg.integers(grupos); x0=np.clip(gx[g]+rg.normal(0,.085),.06,.94) if rg.random()<.8 else rg.uniform(.06,.94)
        y0=rg.uniform(*raiz); L=np.clip(gk[g]+rg.normal(0,.08),largo[0],largo[1]); v=np.clip(luz[0]+gl[g]+rg.normal(0,luz[1]),.06,.98)
        hebras.append((v,x0,y0,L,g,rg.uniform(*ancho)))
    hebras.sort(key=lambda h:h[0]+rg.uniform(-.25,.25))   # las claras suelen quedar encima
    for v,x0,y0,L,g,an in hebras:
        N=40; pts=[]
        fa=gf[g]+rg.normal(0,.35)
        for j in range(N+1):
            t=j/N; y=y0+(L-y0)*t if not fondo else -.05+1.1*t
            x=x0+(gx[g]-x0)*junta*t**1.6+onda[0]*math.sin(fa+y*onda[1]*6.283)*(.35+.65*t)+recoge*(t-.5)**2*(1 if x0<.5 else -1)
            x=min(.965,max(.035,x)); pts.append((x*W,y*H))
        for j in range(N):
            t=(j+.5)/N; w=an*E*(1 if fondo else min(1,(1-t)/punta+.12))
            brillo=v*(.92+.16*math.sin(t*3.1+g))
            dc.line([pts[j],pts[j+1]],fill=int(255*min(1,brillo)),width=max(1,int(round(w))))
            if not fondo:
                a=1.0 if not desvanece else min(1,.25+t/desvanece)
                da.line([pts[j],pts[j+1]],fill=int(255*a),width=max(1,int(round(w))))
    c=np.array(C.resize((CW,S),Image.LANCZOS),float)/255; a=np.array(A.resize((CW,S),Image.LANCZOS),float)/255
    # el color se ha pintado sobre negro: se divide por la cobertura
    if not fondo: c=np.where(a>.02,np.clip(c/np.maximum(a,.02),0,1),0)
    x=k*CW
    if not fondo: a[:,:3]=0; a[:,-3:]=0
    col[:,x:x+CW]=c; alfa[:,x:x+CW]=a
columna(0,520,(1.4,2.6),(1,1),(0,0),onda=(.018,1.0),fondo=True,luz=(.42,.16),grupos=12)
columna(1,190,(2.8,4.6),(.66,1.0),(-.03,.09),onda=(.025,.9),junta=.35,punta=.45,grupos=8)
columna(2,165,(2.8,4.6),(.55,1.0),(-.02,.12),onda=(.040,1.1),junta=.55,punta=.45,grupos=7)
columna(3,62,(2.6,4.4),(.55,1.0),(0,.18),onda=(.040,1.0),junta=.45,punta=.7,grupos=6,luz=(.48,.15))
columna(4,30,(2.0,3.2),(.35,.96),(.0,.34),onda=(.020,1.0),junta=.1,punta=.8,grupos=14,desvanece=.35,luz=(.40,.12))
columna(5,120,(3.6,5.6),(.62,1.0),(-.02,.10),onda=(.11,2.2),junta=.3,punta=.4,grupos=6)
columna(6,190,(2.8,4.6),(.45,1.0),(-.03,.14),onda=(.030,1.0),junta=.45,punta=.6,grupos=9)
columna(7,95,(2.6,4.4),(.60,1.0),(0,.12),onda=(.090,1.4),junta=.45,punta=.55,grupos=6)
# color dilatado bajo el alfa (dentro de cada columna), para que no salgan halos
for k in range(1,8):
    x=k*CW; c=col[:,x:x+CW]; a=alfa[:,x:x+CW]; lleno=a>.02; out=c.copy()
    for r in (2,5,12,30,80):
        num=np.array(Image.fromarray((np.clip(c*a,0,1)*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)),float)
        den=np.array(Image.fromarray((a*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)),float)
        ok=(~lleno)&(den>3); out[ok]=np.clip(num[ok]/den[ok],0,1); lleno=lleno|ok
    out[~lleno]=.45; col[:,x:x+CW]=out
g=(col*255).astype(np.uint8); d=os.path.join(R,'web','tex','nuevo_pelo'); os.makedirs(d,exist_ok=True)
Image.fromarray(np.dstack([g,g,g,(alfa*255).astype(np.uint8)]),'RGBA').save(os.path.join(d,'mechones.webp'),lossless=True,exact=True)
print('cobertura',[round(float((alfa[:,k*CW:(k+1)*CW]>.45).mean()),2) for k in range(8)],'media',round(float(col[alfa>.5].mean()),2))
if len(os.sys.argv)>1:
    f=Image.new('RGB',(S,S),(210,150,120)); f.paste(Image.fromarray(g).convert('RGB'),mask=Image.fromarray((alfa*255).astype(np.uint8))); f.save(os.sys.argv[1])
