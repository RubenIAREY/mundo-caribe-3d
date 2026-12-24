"""py -X utf8 junta.py <carpeta> <salida.jpg> nombre:vista,vista ...  -> una fila por nombre, parejas ACTUAL | NUEVO."""
import sys,os
from PIL import Image,ImageDraw,ImageFont
F=sys.argv[1]; R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
filas=[]
for a in sys.argv[3:]:
    n,vs=a.split(':'); trozos=[]
    for v in vs.split(','):
        for m in('actual','nuevo'):
            p=os.path.join(F,f'{n}-{v}-{m}.png')
            if os.path.exists(p): trozos.append((Image.open(p).convert('RGB'),f'{n} {v}: '+('ACTUAL' if m=='actual' else 'NUEVO'),m))
    filas.append(trozos)
W=max(sum(i.width+(8 if m=='nuevo' else 0) for i,_,m in f) for f in filas); H=sum(max(i.height for i,_,_ in f)+30 for f in filas)
C=Image.new('RGB',(W,H),(18,18,20)); D=ImageDraw.Draw(C); f_=ImageFont.truetype('arial.ttf',18); y=0
for f in filas:
    x=0
    for i,t,m in f:
        D.text((x+8,y+5),t,font=f_,fill=(240,240,240) if m=='actual' else (255,200,80)); C.paste(i,(x,y+30)); x+=i.width+(8 if m=='nuevo' else 0)
    y+=max(i.height for i,_,_ in f)+30
C.save(os.path.join(R,'_capturas',sys.argv[2]),quality=90)
