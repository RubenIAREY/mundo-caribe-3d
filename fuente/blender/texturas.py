"""Pasa las texturas de Poly Haven al formato del juego: web/tex/<n>.webp (color con sombras de rendija) y <n>_r.webp (relieve en rojo y verde, rugosidad en azul)."""
import os,glob,json
from concurrent.futures import ProcessPoolExecutor
from PIL import Image
import numpy as np
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'); GR={'sandy_gravel','moon_footprints_01','concrete_floor_02','damp_beach_sand','white_sandstone_blocks_02','leafy_grass'}
def f(d):
    n=os.path.basename(d); s=2048 if n in GR else 1024; g=lambda k:(glob.glob(d+f'/textures/*_{k}_2k.jpg') or [None])[0]
    o=lambda p,m:np.asarray(Image.open(p).convert(m).resize((s,s),Image.LANCZOS),dtype=np.float32)
    c=o(g('diff') or g('col_01') or g('albedo'),'RGB'); N=o(g('nor_gl'),'RGB'); a=g('arm')
    if a: A=o(a,'RGB'); c=c*(A[...,:1]/255)**.7; r=A[...,1]
    else: r=o(g('rough'),'L')
    Image.fromarray(c.clip(0,255).astype('uint8')).save(f'{R}/web/tex/{n}.webp',quality=82,method=4)
    Image.fromarray(np.dstack([N[...,0],N[...,1],r]).clip(0,255).astype('uint8')).save(f'{R}/web/tex/{n}_r.webp',quality=86,method=4)
    m=(c.reshape(-1,3)/255); lin=np.where(m<.04045,m/12.92,((m+.055)/1.055)**2.4).mean(0); return n,[round(float(x),4) for x in lin]
if __name__=='__main__':
    with ProcessPoolExecutor(10) as ex: M=dict(ex.map(f,glob.glob(R+'/_materiales/textures/*')))
    json.dump(M,open(R+'/web/datos/medias.json','w')); print(len(M),sum(os.path.getsize(p) for p in glob.glob(R+'/web/tex/*'))/1e6,'MB')
