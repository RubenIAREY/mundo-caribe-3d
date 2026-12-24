# py haz_lista.py [puerto] : abre cada sitio en las dos calidades y apunta en l/lista.js que archivos usa y cuanto ocupan, para pedirlos todos de golpe
import sys,json,os
from concurrent.futures import ThreadPoolExecutor as TP
from playwright.sync_api import sync_playwright
P=sys.argv[1] if len(sys.argv)>1 else '8800'; Z=['hotel','joya','chichen','cenote','valladolid','xelha']; AQ=os.path.dirname(os.path.abspath(__file__))
def uno(t):
    z,c=t
    with sync_playwright() as p:
        b=p.chromium.launch(channel='chrome',headless=True,args=['--enable-unsafe-webgpu','--ignore-gpu-blocklist','--use-angle=d3d11']);g=b.new_page(viewport=dict(width=900,height=500));E=[];g.on('console',lambda m:E.append(m.text) if m.type=='error' else None)
        g.goto(f'http://localhost:{P}/?z={z}&cal={c}&prueba',wait_until='commit');g.wait_for_function('window.J&&J.listo',timeout=90000);g.wait_for_timeout(2500);k=g.evaluate('MC.kb');e=g.evaluate('J.errores');b.close()
    o=lambda u:(0 if 'datos/' in u else 1 if 'glb/' in u else 2 if 'luz/' in u else 3,-k[u]); return z,c,[[u,k[u]] for u in sorted(k,key=o)],E+e
if __name__=='__main__':
    R={}
    with TP(3) as ex:
        for z,c,L,E in ex.map(uno,[(z,c) for z in Z for c in ('alta','baja')]):
            R.setdefault(z,{})[c]=L;print(z,c,len(L),'archivos',round(sum(n for _,n in L)/1e6,1),'MB sin comprimir',E[:3])
    open(os.path.join(AQ,'l/lista.js'),'w',newline='').write('window.MC_LISTA='+json.dumps(R,separators=(',',':'))+';\n')
