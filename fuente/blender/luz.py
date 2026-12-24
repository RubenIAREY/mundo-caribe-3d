"""Luz calculada: rejilla de puntos con cielo visible, rebote del sol y lamparas, en 6 direcciones.
blender -b --factory-startup -P luz.py -- <zona> [muestras]   ->  web/luz/<zona>.json y .bin.gz
Lee web/datos/<zona>.json: amb.luz={caja:[x0,y0,z0,x1,y1,z1],paso:[dx,dy,dz]}, interiores:[{n,caja,paso}], luces:[[x,y,z,r,g,b,vatios,radio]]"""
import sys,os,gzip,time; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from comun import *; import numpy as np
A=sys.argv[sys.argv.index('--')+1:]; Z=A[0]; MU=int(A[1]) if len(A)>1 else 192; G=RAIZ+'/web/glb/'; D=json.load(open(f'{RAIZ}/web/datos/{Z}.json',encoding='utf8')); MED=json.load(open(RAIZ+'/web/datos/medias.json')); S=None
limpia(); S=bpy.context.scene
def trae(f):
    a=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=G+f+'.glb'); return [o for o in bpy.data.objects if o not in a]
FIJ=trae(Z); PZ={}
for f in('plantas','muebles','vehiculos'):
    if os.path.exists(G+f+'.glb'):
        for o in trae(f): PZ[o.name]=o
I=D.get('inst',{})
for o in list(FIJ):
    n=o.name[:-3] if o.name.endswith('_l1') else o.name
    if n in I or n in D.get('piezas',[]): PZ[o.name]=o; FIJ.remove(o)
col=S.collection; n=0; oculta=bpy.data.collections.new('pz')
for k,o in PZ.items():
    for c in list(o.users_collection): c.objects.unlink(o)
    oculta.objects.link(o)
for k,L in I.items():
    o=PZ.get(k+'_l1') or PZ.get(k)
    if not o or o.type!='MESH': 
        if not o: print('sin pieza',k)
        else: print('no malla',k,o.type)
        continue
    for x,y,z,g,e in L: q=bpy.data.objects.new(k,o.data); q.location=(x,y,z); q.rotation_euler=(0,0,g); q.scale=(e,e,e); col.objects.link(q); n+=1
lin=lambda c:[(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for x in c]
for m in bpy.data.materials:
    d=MATS.get(m.name.split('.')[0]) or dict(c=[.5,.5,.5]); c=lin(d['c'])
    if d.get('t'): e=MED[d['t']]; w=d.get('w',0); c=[c[i]*(e[i]*(1-w)+w) for i in range(3)]
    if d.get('v'): c=[.06,.11,.025]
    m.use_nodes=True; T=m.node_tree; T.nodes.clear(); u=T.nodes.new('ShaderNodeOutputMaterial'); vid=d.get('op',1)<.9
    b=T.nodes.new('ShaderNodeBsdfTransparent' if vid else 'ShaderNodeBsdfDiffuse'); b.inputs[0].default_value=(*( [.85]*3 if vid else [min(.85,x) for x in c]),1); T.links.new(b.outputs[0],u.inputs[0])
    if d.get('al'):
        i=T.nodes.new('ShaderNodeTexImage'); i.image=bpy.data.images.load(os.path.join(RAIZ,'web','tex','ramos.webp'),check_existing=True); tr=T.nodes.new('ShaderNodeBsdfTransparent'); mx=T.nodes.new('ShaderNodeMixShader'); T.links.new(i.outputs[1],mx.inputs[0]); T.links.new(tr.outputs[0],mx.inputs[1]); T.links.new(b.outputs[0],mx.inputs[2]); T.links.new(mx.outputs[0],u.inputs[0])
print('escena',len(FIJ),'fijos',n,'copias')
# rejillas
V=[]
def rej(nm,c,p):
    p=p if isinstance(p,list) else [p]*3; N=[max(2,int(math.ceil((c[i+3]-c[i])/p[i]))+1) for i in range(3)]; pr=[(c[i+3]-c[i])/(N[i]-1) for i in range(3)]; V.append(dict(n=nm,o=c[:3],d=pr,k=N,ini=sum(v['k'][0]*v['k'][1]*v['k'][2] for v in V)))
L=D['amb'].get('luz')
if L: rej('fuera',L['caja'],L['paso'])
for q in D.get('interiores',[]): rej(q['n'],q['caja'],q.get('paso',.7))
tot=sum(v['k'][0]*v['k'][1]*v['k'][2] for v in V); P=np.zeros((tot,3),np.float32)
for v in V:
    nx,ny,nz=v['k']; z,y,x=np.meshgrid(np.arange(nz),np.arange(ny),np.arange(nx),indexing='ij'); i=v['ini']; P[i:i+nx*ny*nz]=np.stack([x.ravel()*v['d'][0]+v['o'][0],y.ravel()*v['d'][1]+v['o'][1],z.ravel()*v['d'][2]+v['o'][2]],1)
DI=np.array([(1,0,0),(-1,0,0),(0,0,1),(0,0,-1),(0,-1,0),(0,1,0)],np.float32)   # orden del juego: +X -X +Y -Y +Z -Z
nq=tot*6; W=int(math.ceil(math.sqrt(nq)/64)*64); Hh=int(math.ceil(nq/W)); print('puntos',tot,'mapa',W,Hh)
h=.012; q=np.zeros((nq,4,3),np.float32)
for k,d in enumerate(DI):
    a=np.array((0,0,1) if abs(d[2])<.5 else (1,0,0),np.float32); s=np.cross(a,d); t=np.cross(d,s); c=P+d*.02
    for j,(e,f) in enumerate(((-1,-1),(1,-1),(1,1),(-1,1))): q[k::6,j]=c+(s*e+t*f)*h
me=bpy.data.meshes.new('sondas'); me.vertices.add(nq*4); me.vertices.foreach_set('co',q.ravel()); me.loops.add(nq*4); me.loops.foreach_set('vertex_index',np.arange(nq*4,dtype=np.int32)); me.polygons.add(nq); me.polygons.foreach_set('loop_start',np.arange(0,nq*4,4,dtype=np.int32)); me.update(calc_edges=True)
uv=me.uv_layers.new(name='u'); i=np.arange(nq); x=(i%W).astype(np.float32); y=(i//W).astype(np.float32); U=np.stack([np.stack([x+.02,y+.02],1),np.stack([x+.98,y+.02],1),np.stack([x+.98,y+.98],1),np.stack([x+.02,y+.98],1)],1)/np.array([W,Hh],np.float32); uv.data.foreach_set('uv',U.astype(np.float32).ravel())
ob=bpy.data.objects.new('sondas',me); col.objects.link(ob); ob.visible_diffuse=ob.visible_glossy=ob.visible_shadow=ob.visible_transmission=False
im=bpy.data.images.new('b',W,Hh,float_buffer=True,alpha=False); im.colorspace_settings.name='Non-Color'; m=bpy.data.materials.new('sm'); m.use_nodes=True; T=m.node_tree; T.nodes.clear(); u=T.nodes.new('ShaderNodeOutputMaterial'); b=T.nodes.new('ShaderNodeBsdfDiffuse'); b.inputs[0].default_value=(1,1,1,1); T.links.new(b.outputs[0],u.inputs[0]); t=T.nodes.new('ShaderNodeTexImage'); t.image=im; T.nodes.active=t; me.materials.append(m)
S.render.engine='CYCLES'; pf=bpy.context.preferences.addons['cycles'].preferences; pf.compute_device_type='OPTIX'; pf.get_devices(); [setattr(d,'use',d.type=='OPTIX') for d in pf.devices]; S.cycles.device='GPU'; S.cycles.samples=MU; S.cycles.max_bounces=6; S.cycles.diffuse_bounces=5; S.cycles.transparent_max_bounces=12; S.cycles.use_denoising=False; S.cycles.sample_clamp_indirect=6
wd=bpy.data.worlds.new('w'); wd.use_nodes=True; S.world=wd; T=wd.node_tree; bg=next(x for x in T.nodes if x.type=='BACKGROUND'); tc=T.nodes.new('ShaderNodeTexCoord'); sp=T.nodes.new('ShaderNodeSeparateXYZ'); cm=T.nodes.new('ShaderNodeMapRange'); T.links.new(tc.outputs['Generated'],sp.inputs[0]); T.links.new(sp.outputs[2],cm.inputs[0]); cm.inputs[1].default_value=-.01; cm.inputs[2].default_value=.01; cm.inputs[3].default_value=.3; cm.inputs[4].default_value=1; T.links.new(cm.outputs[0],bg.inputs[0])
sl=bpy.data.lights.new('sol','SUN'); so=bpy.data.objects.new('sol',sl); col.objects.link(so); el,az=math.radians(D['amb'].get('sol',[42,150])[0]),math.radians(D['amb'].get('sol',[42,150])[1]-D['amb'].get('norte',0)); so.rotation_euler=Vector((math.sin(az)*math.cos(el),math.cos(az)*math.cos(el),math.sin(el))).to_track_quat('Z','Y').to_euler(); sl.angle=.01
def dentro_solido():
    """Puntos metidos en paredes o columnas: ven caras por detras. Arbol propio con las mallas fijas cercanas (rapido)."""
    from mathutils.bvhtree import BVHTree
    r=np.zeros(tot,bool); RY=[Vector(v).normalized() for v in((1,.13,.07),(-1,.09,-.11),(.07,1,.12),(-.12,-1,.08),(.1,.06,1),(.08,-.1,-1))]
    for v in V:
        if v['n']=='fuera': continue
        nx,ny,nz=v['k']; lo=np.array(v['o'])-3; hi=np.array(v['o'])+np.array(v['d'])*(np.array(v['k'])-1)+3; VV=[]; FF=[]; n0=0
        for o in FIJ:
            if o.type!='MESH': continue
            M=np.array(o.matrix_world); c=np.empty(len(o.data.vertices)*3,np.float32); o.data.vertices.foreach_get('co',c); c=c.reshape(-1,3)@M[:3,:3].T+M[:3,3]
            if (c.max(0)<lo).any() or (c.min(0)>hi).any(): continue
            o.data.calc_loop_triangles(); f=np.empty(len(o.data.loop_triangles)*3,np.int32); o.data.loop_triangles.foreach_get('vertices',f); f=f.reshape(-1,3); t=c[f]; q=~((t.max(1)<lo).any(1)|(t.min(1)>hi).any(1)); VV.append(c); FF.append(f[q]+n0); n0+=len(c)
        if not VV: continue
        ar=BVHTree.FromPolygons(np.concatenate(VV).tolist(),np.concatenate(FF).tolist())
        for i in range(v['ini'],v['ini']+nx*ny*nz):
            k=0; q=Vector(P[i].tolist())
            for d in RY:
                h_=ar.ray_cast(q,d,3)
                if h_[0] and h_[1].dot(d)>0: k+=1
            r[i]=k>=2
    return r
t0=time.time(); SOL=dentro_solido(); print('dentro de paredes',int(SOL.sum()),round(time.time()-t0,1),'s')
LA=[]
for x,y,z,r,g,b,w,*rr in D.get('luces',[]): l=bpy.data.lights.new('l','POINT'); l.color=(r,g,b); l.energy=w; l.shadow_soft_size=rr[0] if rr else .08; o=bpy.data.objects.new('l',l); o.location=(x,y,z); col.objects.link(o); LA.append(o)
bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active=ob
def hornea(cielo,sol,lamp,filtro):
    t0=time.time(); bg.inputs[1].default_value=cielo; sl.energy=sol; so.hide_render=not sol
    for o in LA: o.hide_render=not lamp
    bpy.ops.object.bake(type='DIFFUSE',pass_filter=filtro,margin=0,use_clear=True); a=np.empty(W*Hh*4,np.float32); im.pixels.foreach_get(a); print('horneado',round(time.time()-t0,1),'s'); return a.reshape(-1,4)[:nq,:3].reshape(tot,6,3)
cie=hornea(1,0,False,{'DIRECT','INDIRECT'}).mean(2); reb=hornea(0,1,False,{'INDIRECT'}); lam=hornea(0,0,True,{'DIRECT','INDIRECT'}) if LA else np.zeros((tot,6,3),np.float32)
cie=np.clip(cie/np.array([.65,.65,1,.3,.65,.65]),0,1); ESC=[.5,float(max(.05,np.percentile(lam.max((1,2)),99.7)))]; B=[]
for v in V:
    nx,ny,nz=v['k']; i=v['ini']; c=cie[i:i+nx*ny*nz].reshape(nz,ny,nx,6,1); r=reb[i:i+nx*ny*nz].reshape(nz,ny,nx,6,3); l=lam[i:i+nx*ny*nz].reshape(nz,ny,nx,6,3); X=np.concatenate([c,r,l],4)
    mal=(c.max(3)[...,0]<.004)&(l.max((3,4))<.0006)   # puntos dentro de paredes: se rellenan con los vecinos
    if v['n']!='fuera': mal=mal|SOL[i:i+nx*ny*nz].reshape(nz,ny,nx)
    if 1:
        for _ in range(3):
            w=(~mal).astype(np.float32); s=np.zeros_like(X); k=np.zeros_like(w)
            for ax in(0,1,2):
                for d in(-1,1): ww=np.roll(w,d,ax); s+=np.roll(X,d,ax)*ww[...,None,None]; k+=ww
            f=mal&(k>0); X[f]=s[f]/k[f][...,None,None]; mal=mal&~f
    # a ejes del juego: x=x, y=z, z=-y ; textura (x, zj, dir*ny+yj)
    X=X[:,::-1].transpose(3,0,1,2,4).reshape(6*nz,ny,nx,7)
    E=lambda a,e: (np.sqrt(np.clip(a/e,0,1))*255+.5).astype(np.uint8)
    B+=[np.concatenate([E(X[...,1:4],ESC[0]),E(X[...,0:1],1)],3).tobytes(),np.concatenate([E(X[...,4:7],ESC[1]),np.full(X.shape[:3]+(1,),255,np.uint8)],3).tobytes()]
    v['o']=[round(v['o'][0],3),round(v['o'][2],3),round(-(v['o'][1]+v['d'][1]*(ny-1)),3)]; v['d']=[round(v['d'][0],5),round(v['d'][2],5),round(v['d'][1],5)]; v['k']=[nx,nz,ny]; del v['ini']
os.makedirs(RAIZ+'/web/luz',exist_ok=True); b=gzip.compress(b''.join(B),9); open(f'{RAIZ}/web/luz/{Z}.bin.gz','wb').write(b); json.dump(dict(esc=ESC,vol=V),open(f'{RAIZ}/web/luz/{Z}.json','w')); print('LUZ',Z,len(b)//1000,'KB',ESC,'cielo medio',cie.mean().round(3),'rebote',reb.mean().round(4),'lamp',lam.mean().round(4))
