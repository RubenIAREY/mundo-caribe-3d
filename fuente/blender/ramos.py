"""Atlas de ramilletes de hojas (dibujado por codigo) -> web/tex/ramos.webp. 4x2 casillas de 512.
0,1 ramita de hoja ancha | 2,3 rama tupida | 4,5 uva de playa (hojas redondas) | 6 hoja larga (croton) | 7 matorral menudo. RGB=claridad de la hoja (el color lo pone el vertice), A=silueta."""
import math,random,os; from PIL import Image,ImageDraw,ImageFilter; import numpy as np
S=4; T=512*S; R=random.Random(5); RAIZ=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def hoja(im,al,x,y,a,L,W,tono,redonda=False,forma=1.0):
    """hoja con nervio, borde claro y dos mitades distintas; se pinta la sombra que echa sobre las de abajo"""
    ca,sa=math.cos(a),math.sin(a); n=26; I=[];D=[]
    for i in range(n+1):
        t=i/n; w=(math.sin(math.pi*t**.8)**.75 if redonda else math.sin(math.pi*t**(.72*forma))**.95)*W*(1 if redonda else (1-.25*t)); cur=.10*L*math.sin(t*2.2)
        px,py=t*L,cur; I.append((x+ca*px-sa*(py-w),y+sa*px+ca*(py-w))); D.append((x+ca*px-sa*(py+w),y+sa*px+ca*(py+w)))
    eje=[(x+ca*(i/n*L)-sa*(.10*L*math.sin(i/n*2.2)),y+sa*(i/n*L)+ca*(.10*L*math.sin(i/n*2.2))) for i in range(n+1)]
    som=Image.new('L',im.size,0); ImageDraw.Draw(som).polygon([(p[0]+5*S,p[1]+7*S) for p in I+D[::-1]],fill=95); x0=int(max(0,x-L*1.3)); y0=int(max(0,y-L*1.3)); x1=int(min(T,x+L*1.3)); y1=int(min(T,y+L*1.3))
    if x1<=x0 or y1<=y0: return
    c=som.crop((x0,y0,x1,y1)).filter(ImageFilter.GaussianBlur(3*S)); im.paste(Image.new('RGB',c.size,(58,62,58)),(x0,y0),c)
    d=ImageDraw.Draw(im); g=lambda k:tuple(int(max(0,min(255,v*k*tono))) for v in(196,198,188))
    d.polygon(I+eje[::-1],fill=g(1.0)); d.polygon(D+eje[::-1],fill=g(.82))
    for i in range(3,n-2,3):
        for lado,k in((I,1.14),(D,.95)): j=min(n,i+3); d.line([eje[i],(eje[j][0]+(lado[j][0]-eje[j][0])*.86,eje[j][1]+(lado[j][1]-eje[j][1])*.86)],fill=g(k),width=S)
    d.line(eje,fill=g(1.28),width=int(1.8*S)); d.line(I,fill=g(1.12),width=S); d.line(D,fill=g(.7),width=S); ImageDraw.Draw(al).polygon(I+D[::-1],fill=255)
def rama(im,al,x,y,a,L,gr,hojas,lh,wh,redonda=False,forma=1.0,sub=0):
    P=[]; c=R.uniform(-.35,.35)
    for i in range(21): t=i/20; P.append((x+math.cos(a+c*t)*L*t,y+math.sin(a+c*t)*L*t))
    ds=[ImageDraw.Draw(im),ImageDraw.Draw(al)]
    for i in range(20): w=int(gr*S*(1-.7*i/20))+1; ds[0].line([P[i],P[i+1]],fill=(120,98,74),width=w); ds[1].line([P[i],P[i+1]],fill=255,width=w)
    for k in range(sub):
        t=.12+.78*k/sub; q=P[int(t*20)]; rama(im,al,q[0],q[1],a+c*t+(1 if k%2 else -1)*R.uniform(.55,.95),L*R.uniform(.38,.55)*(1.15-.5*t),gr*.6,hojas,lh,wh,redonda,forma)
    for k in range(hojas):
        t=.16+.84*k/max(1,hojas-1); q=P[min(20,int(t*20))]; s=0 if k==hojas-1 else (1 if k%2 else -1)
        hoja(im,al,q[0],q[1],a+c*t+s*R.uniform(.55,1.05)*(1.1-.35*t),lh*S*R.uniform(.8,1.15)*(1.05-.25*t),wh*S*R.uniform(.85,1.1),R.uniform(.72,1.12),redonda,forma)
def casilla(k):
    im=Image.new('RGB',(T,T),(104,112,96)); al=Image.new('L',(T,T),0); x,y,a=T/2,T*.985,-math.pi/2
    if k<2: rama(im,al,x,y,a,T*.74,7,17,128,31); 
    elif k<4: rama(im,al,x,y,a,T*.80,7,9,74,18,sub=9)
    elif k<6: rama(im,al,x,y,a,T*.62,10,9,150,66,True); 
    elif k==6: rama(im,al,x,y,a,T*.45,8,15,220,24,False,.9)
    else: rama(im,al,x,y,a,T*.84,5,12,46,14,sub=13)
    im=im.resize((512,512),Image.LANCZOS); al=al.resize((512,512),Image.LANCZOS)
    A=np.array(al).astype(float)/255; B=np.array(im).astype(float); pes=A.copy(); C=B*A[...,None]   # el color se extiende fuera de la silueta para que no salgan cercos
    for r in(2,6,18,60):
        a2=np.array(Image.fromarray((A*255).astype('uint8')).filter(ImageFilter.GaussianBlur(r))).astype(float)/255; c2=np.stack([np.array(Image.fromarray(C[...,i].clip(0,255).astype('uint8')).filter(ImageFilter.GaussianBlur(r))).astype(float) for i in range(3)],-1); f=(1-pes.clip(0,1))[...,None]; B=np.where(pes[...,None]>.98,B,c2/np.maximum(a2,.004)[...,None]*f+B*(1-f)) if r==2 else np.where((pes<.02)[...,None]&(a2>.01)[...,None],c2/np.maximum(a2,.004)[...,None],B); pes=np.maximum(pes,(a2>.05)*1.0)
    print(k,'cubre',round(A.mean(),2)); return Image.fromarray(np.dstack([B.clip(0,255),A*255]).astype('uint8'),'RGBA')
at=Image.new('RGBA',(2048,1024))
for k in range(8): at.paste(casilla(k),((k%4)*512,(k//4)*512))
at.save(os.path.join(RAIZ,'web','tex','ramos.webp'),quality=88,exact=True); f=Image.new('RGB',at.size,(40,60,120)); f.paste(at,(0,0),at); f.save(os.path.join(RAIZ,'_capturas','ramos.jpg')); print(os.path.getsize(os.path.join(RAIZ,'web','tex','ramos.webp'))//1024,'KB')
