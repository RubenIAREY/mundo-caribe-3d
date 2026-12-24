"""Hoja de muestras de Poly Haven: py muestrario.py salida.png t|h|m palabra..."""
import urllib.request,json,sys,io
from concurrent.futures import ThreadPoolExecutor
from PIL import Image,ImageDraw
H={'User-Agent':'texture-fetch/1.0'}; G=lambda u:urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=40).read()
T={'t':'textures','h':'hdris','m':'models'}[sys.argv[2]]; A=json.loads(G('https://api.polyhaven.com/assets?t='+T)); K=[]
for w in sys.argv[3:]:
    for k,v in A.items():
        if (w in k or w in v.get('tags',[]) or w in v.get('categories',[])) and k not in K: K.append(k)
K=K[:88]; C=11; S=150; im=Image.new('RGB',(C*S,((len(K)-1)//C+1)*(S+12))); d=ImageDraw.Draw(im)
def f(k):
    try: return k,Image.open(io.BytesIO(G(f'https://cdn.polyhaven.com/asset_img/thumbs/{k}.png?width=150&height=150'))).convert('RGBA')
    except Exception as e: return k,None
with ThreadPoolExecutor(8) as ex:
    for i,(k,t) in enumerate(ex.map(f,K)):
        x,y=i%C*S,i//C*(S+12)
        if t: t.thumbnail((S,S)); b=Image.new('RGBA',t.size,(90,90,90,255)); b.alpha_composite(t); im.paste(b.convert('RGB'),(x,y))
        d.text((x+1,y+S),k[:26],fill=(255,255,0))
im.save(sys.argv[1]); print(len(K))
