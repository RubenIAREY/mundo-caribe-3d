"""Prueba en el juego sin tocar ningun archivo: el navegador recibe los GLB de nuevo3 en lugar de los actuales.
py -X utf8 blender/personas3/juego.py <carpeta temporal>   (con el servidor 8800 encendido)"""
import os,sys
from playwright.sync_api import sync_playwright
from PIL import Image,ImageDraw,ImageFont
R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); F=sys.argv[1]; os.makedirs(F,exist_ok=True)
TANDAS=[dict(gente1='gente1',gente2='gente2',personaje='personaje'),dict(gente1='gente3',gente2='gente4',personaje='gente5')]
fotos=[]
with sync_playwright() as p:
    b=p.chromium.launch(channel='chrome',headless=True,args=['--enable-unsafe-webgpu','--ignore-gpu-blocklist','--use-angle=d3d11'])
    for t,T in enumerate(TANDAS):
        g=b.new_page(viewport=dict(width=1200,height=800)); err=[]
        g.on('pageerror',lambda e:err.append(str(e)[:200])); g.on('console',lambda m:err.append(m.text[:200]) if m.type=='error' else None)
        for viejo,nuevo in T.items():
            g.route(f'**/glb/{viejo}.glb*',lambda r,q,n=nuevo:r.fulfill(path=os.path.join(R,'web','glb','nuevo3',n+'.glb'),content_type='model/gltf-binary'))
        g.goto('http://localhost:8800/?z=hotel&h=11'); g.wait_for_function('window.J&&J.listo',timeout=120000); g.wait_for_timeout(2500)
        for clip in ('quieto','sentado','correr'):
            g.evaluate("""(clip)=>{const j=J.jug,T=J.THREE; if(!window.base){window.base=j.p.clone(); window.rb=j.rumbo;} const b=window.base,f=new T.Vector3(Math.sin(rb),0,Math.cos(rb)),l=new T.Vector3(f.z,0,-f.x);
              J.gente.L.length=0; [0,1,2].forEach(m=>{const q=b.clone().addScaledVector(l,.3+m*.85).addScaledVector(f,.6); const a=J.gente.nueva(clip,q.x,q.y,q.z,rb+(clip=='quieto'?0:1.0)); a.m=m; a.s=1; J.gente.L.push(a);});
              const c=b.clone().addScaledVector(l,1.15).addScaledVector(f,.6); J.cam.fov=38; J.cam.updateProjectionMatrix(); j.libre=[c.clone().addScaledVector(f,3.6).add(new T.Vector3(0,1.35,0)),c.add(new T.Vector3(0,.85,0))];}""",clip)
            g.wait_for_timeout(1800); r=os.path.join(F,f'juego-{t}-{clip}.png'); g.screenshot(path=r,clip=dict(x=170,y=60,width=860,height=690)); fotos.append((r,f"{', '.join(T.values())}: {clip}"))
        print('tanda',t,'errores',list(dict.fromkeys(err))[:4]); g.close()
    b.close()
W,H=Image.open(fotos[0][0]).size; C=Image.new('RGB',(W*3,(H+30)*2),(18,18,20)); D=ImageDraw.Draw(C); f=ImageFont.truetype('arial.ttf',20)
for i,(r,tx) in enumerate(fotos):
    x,y=(i%3)*W,(i//3)*(H+30); D.text((x+8,y+5),tx,font=f,fill=(255,200,80)); C.paste(Image.open(r).convert('RGB'),(x,y+30))
C.save(os.path.join(R,'_capturas','personas3_juego.jpg'),quality=90)
