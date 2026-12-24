"""py hoja.py <carpeta> <salida.jpg> vistas(coma) nombres..."""
import sys,os
from PIL import Image,ImageDraw,ImageFont
F,S,vs,*ns=sys.argv[1:]; vs=vs.split(',')
filas=[[Image.open(os.path.join(F,f'{n}-{v}.png')).convert('RGB') for v in vs] for n in ns]
W=sum(i.width for i in filas[0]); H=filas[0][0].height
C=Image.new('RGB',(W,H*len(ns)),(18,18,20)); D=ImageDraw.Draw(C); f=ImageFont.truetype('arial.ttf',22)
for j,(n,fi) in enumerate(zip(ns,filas)):
    x=0
    for i in fi: C.paste(i,(x,j*H)); x+=i.width
    D.text((8,j*H+6),n,font=f,fill=(255,200,80))
C.save(S,quality=90)
