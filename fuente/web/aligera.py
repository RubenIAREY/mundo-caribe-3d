# py aligera.py : texturas ligeras (l/tex para ordenador, l/tex/m a la mitad para movil) y luz en imagenes (l/luz)
import json,gzip,glob,os,io,numpy as np
from concurrent.futures import ThreadPoolExecutor as TP
from PIL import Image
yo=os.path.getmtime(__file__); viejo=lambda o,*f: not os.path.exists(o) or os.path.getmtime(o)<max(yo,*map(os.path.getmtime,f))
def tex(f):
    n=os.path.relpath(f,'tex').replace('\\','/');o='l/tex/'+os.path.splitext(n)[0]+'.webp';m='l/tex/m/'+os.path.splitext(n)[0]+'.webp'
    if not (viejo(o,f) or viejo(m,f)): return 0,0,0
    for q in (o,m): os.makedirs(os.path.dirname(q),exist_ok=True)
    i=Image.open(f);i=i.convert('RGBA' if i.mode in('RGBA','LA','P') else 'RGB');cielo='cielo_' in n;png=n.endswith('.png');w,h=i.size
    if cielo or 'pelo' in n or 'ramos' in n: open(o,'wb').write(open(f,'rb').read())
    else:
        s=min(w,1024) if '_r.' in n else w; (i if s==w else i.resize((s,h*s//w),Image.LANCZOS)).save(o,quality=92 if png else 80 if s<2048 else 74,method=6)
    if cielo: open(m,'wb').write(open(o,'rb').read())
    else: i.resize((max(256,w//2),max(256,h//2)),Image.LANCZOS).save(m,quality=90 if png else 80,method=6)
    return tuple(os.path.getsize(x)/1e6 for x in (f,o,m))
def luz(z):
    o=f'l/luz/{z}.webp';fb,fj=f'luz/{z}.bin.gz',f'luz/{z}.json'
    if not viejo(o,fb,fj): return
    j=json.load(open(fj));a=np.frombuffer(gzip.open(fb).read(),np.uint8);T=[];k=0;E=[]
    # cada capa de la rejilla es una baldosa; las tres primeras componentes van en color y la cuarta, en gris, en otra imagen
    W=4096;x=y=alto=0;pon=[]
    for v in j['vol']:
        nx,ny,nz=v['k'];n=nx*ny*nz*48;b=a[k:k+n].reshape(12*ny,nz,nx,4);k+=n;tw,th=(nx+15)//16*16,(nz+15)//16*16
        if x: x=0;y+=alto
        alto=th;v['y']=y
        for c in range(12*ny):
            if x+tw>W: x=0;y+=th
            pon.append((x,y,np.pad(b[c],((0,th-nz),(0,tw-nx),(0,0)),'edge')));x+=tw
    H=y+alto;I=np.zeros((H,W,4),np.uint8)
    for x,y,t in pon: I[y:y+t.shape[0],x:x+t.shape[1]]=t
    Image.fromarray(I[...,:3]).save(o,quality=88,method=6);Image.fromarray(I[...,3]).save(f'l/luz/{z}_a.webp',quality=88,method=6)
    json.dump(j,open(f'l/luz/{z}.json','w'),separators=(',',':'))
    R=np.asarray(Image.open(o).convert('RGB')).astype(int);A=np.asarray(Image.open(f'l/luz/{z}_a.webp').convert('L')).astype(int);u=[abs(R[y:y+t.shape[0],x:x+t.shape[1]]-t[...,:3]) for x,y,t in pon];ua=[abs(A[y:y+t.shape[0],x:x+t.shape[1]]-t[...,3].astype(int)) for x,y,t in pon]
    e=np.concatenate([q.ravel() for q in u]);ea=np.concatenate([q.ravel() for q in ua])
    return f"luz {z} {os.path.getsize(fb)/1e6:.2f} -> {(os.path.getsize(o)+os.path.getsize(f'l/luz/{z}_a.webp'))/1e6:.2f} MB, imagen {W}x{H}, error medio {e.mean():.2f}/{ea.mean():.2f}, p99 {np.percentile(e,99):.0f}/{np.percentile(ea,99):.0f}"
if __name__=='__main__':
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    with TP(12) as ex:
        L=[ex.submit(luz,os.path.basename(f)[:-7]) for f in glob.glob('luz/*.bin.gz')];R=list(ex.map(tex,glob.glob('tex/*.*')+glob.glob('tex/nuevo_pelo/*.*')))
        for l in L:
            if l.result(): print(l.result())
    if sum(r[0] for r in R): print('texturas MB: antes %.1f, ordenador %.1f, movil %.1f'%tuple(sum(r[i] for r in R) for i in range(3)))
