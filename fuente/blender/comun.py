"""Herramientas comunes para los guiones de Blender 5.3 (blender -b -P guion.py).
Unidades: metros. Z hacia arriba; +X es el mar en el hotel. UV0 siempre en METROS (la web divide por 'm' de mats.json).
Los materiales se llaman como en web/datos/mats.json: aqui solo se previsualizan; la web los monta de verdad."""
import bpy,bmesh,json,os,math,random
from mathutils import Vector,Matrix
RAIZ=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); MATS=json.load(open(os.path.join(RAIZ,'web','datos','mats.json'),encoding='utf8'))
MEDIAS=json.load(open(os.path.join(RAIZ,'web','datos','medias.json')))
CILINDROS=dict(washi_a=.24,washi_b=.24,washi_c=.24,coco_a=.17,coco_b=.17,coco_c=.17,real_a=.2,arbol_a=.26,arbol_b=.2,ceiba=.6)
CAJAS=dict(tumbona=(.34,1.0,.42),tumbona_toalla=(.34,1.0,.42),mesita=(.23,.23,.45),sombrilla=(.06,.06,2.4),seto=(.5,.34,.6),cama_balinesa=(1.05,1.05,.5),nido=(.8,.8,.9))
def choques_inst(col,I,cajas=None):
    """Anade a la malla de choques los troncos y muebles de las copias. cajas={pieza:(medio_ancho,medio_fondo,alto)}"""
    for n,rr in CILINDROS.items():
        for x,y,z,g,e in I.get(n,[]): col.tubo([(x,y,z-.3),(x,y,z+3)],rr*e,'blanco',6,False)
    for n,(a,b,c) in {**CAJAS,**(cajas or {})}.items():
        for x,y,z,g,e in I.get(n,[]): col.caja((-a*e,-b*e,-.2),(a*e,b*e,c*e),'blanco',Matrix.Translation((x,y,z))@Matrix.Rotation(g,4,'Z'),quita='-z')
def limpia():
    bpy.ops.wm.read_factory_settings(use_empty=True)
def mat(n):
    if n in bpy.data.materials: return bpy.data.materials[n]
    d=MATS[n]; m=bpy.data.materials.new(n); m.use_nodes=True; T=m.node_tree; L=T.links; b=next(x for x in T.nodes if x.type=='BSDF_PRINCIPLED')
    lin=lambda c:[(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for x in c]+[1]
    b.inputs['Roughness'].default_value=min(1,d.get('r',1)); b.inputs['Metallic'].default_value=d.get('me',0); b.inputs['Base Color'].default_value=lin(d['c'])
    if d.get('op'): b.inputs['Alpha'].default_value=d['op']
    if d.get('e'): b.inputs['Emission Color'].default_value=lin(d['e']); b.inputs['Emission Strength'].default_value=6
    if d.get('t'):
        base=os.path.join(RAIZ,'web','tex',d['t'])
        uv=T.nodes.new('ShaderNodeUVMap'); mp=T.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=[1/d['m']]*3; L.new(uv.outputs[0],mp.inputs[0])
        def tex(s,cs):
            i=T.nodes.new('ShaderNodeTexImage'); i.image=bpy.data.images.load(base+s,check_existing=True); i.image.colorspace_settings.name=cs; L.new(mp.outputs[0],i.inputs[0]); return i
        c=tex('.webp','sRGB'); x=T.nodes.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type='MULTIPLY'; x.inputs[0].default_value=1; L.new(c.outputs[0],x.inputs[6]); x.inputs[7].default_value=[a*(1-d.get('w',0)+d.get('w',0)/max(.01,e)) for a,e in zip(lin(d['c']),MEDIAS[d['t']])]+[1]; L.new(x.outputs[2],b.inputs['Base Color'])
        a=tex('_r.webp','Non-Color'); q=T.nodes.new('ShaderNodeSeparateColor'); L.new(a.outputs[0],q.inputs[0]); L.new(q.outputs[2],b.inputs['Roughness'])
        k=T.nodes.new('ShaderNodeCombineColor'); L.new(q.outputs[0],k.inputs[0]); L.new(q.outputs[1],k.inputs[1]); k.inputs[2].default_value=1; nm=T.nodes.new('ShaderNodeNormalMap'); nm.inputs[0].default_value=d.get('n',1); L.new(k.outputs[0],nm.inputs[1]); L.new(nm.outputs[0],b.inputs['Normal'])
    if d.get('al'): i=T.nodes.new('ShaderNodeTexImage'); i.image=bpy.data.images.load(os.path.join(RAIZ,'web','tex','ramos.webp'),check_existing=True); L.new(i.outputs[1],b.inputs['Alpha'])
    if d.get('v'):
        a=T.nodes.new('ShaderNodeVertexColor'); a.layer_name='Color'; L.new(a.outputs[0],b.inputs['Base Color'])
    return m
class Malla:
    """Junta cajas, cilindros y caras sueltas en un solo objeto, con varios materiales."""
    def __init__(s,nombre): s.n=nombre; s.v=[]; s.f=[]; s.m=[]; s.uv=[]; s.col=[]; s.suave=[]; s.mats=[]; s.usa_col=False
    def _mi(s,m):
        if m not in s.mats: s.mats.append(m)
        return s.mats.index(m)
    def cara(s,pts,m,uv=None,suave=False,col=None):
        i=len(s.v); s.v+= [tuple(p) for p in pts]; s.f.append(tuple(range(i,i+len(pts)))); s.m.append(s._mi(m)); s.uv.append(uv); s.suave.append(suave); s.col.append(col)
        if col is not None: s.usa_col=True
    def malla(s,verts,caras,m,uvs=None,suave=True,cols=None,M=None):
        """verts compartidos (sombreado suave). uvs y cols, por vertice."""
        i=len(s.v); s.v+=[tuple(M@Vector(p)) if M else tuple(p) for p in verts]
        for f in caras:
            s.f.append(tuple(i+k for k in f)); s.m.append(s._mi(m)); s.uv.append([uvs[k] for k in f] if uvs else None); s.suave.append(suave); s.col.append([cols[k] for k in f] if cols else None)
        if cols: s.usa_col=True
    def caja(s,a,b,m,M=None,bisel=0,quita=''):
        """Caja de esquina a a esquina b. quita: caras que no se ven, p. ej. '-z'."""
        x0,y0,z0=a;x1,y1,z1=b; P=[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
        if bisel:
            bm=bmesh.new(); V=[bm.verts.new(p) for p in P]
            for f in((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)): bm.faces.new([V[i] for i in f])
            bmesh.ops.bevel(bm,geom=list(bm.edges),offset=bisel,segments=2,profile=.6,affect='EDGES'); bm.verts.index_update()
            s.malla([v.co[:] for v in bm.verts],[[v.index for v in f.verts] for f in bm.faces],m,M=M,suave=True); bm.free(); return
        for k,f in(('-z',(0,3,2,1)),('+z',(4,5,6,7)),('-y',(0,1,5,4)),('+x',(1,2,6,5)),('+y',(2,3,7,6)),('-x',(3,0,4,7))):
            if k in quita: continue
            s.cara([M@Vector(P[i]) if M else P[i] for i in f],m)
    def tubo(s,pts,r,m,lados=10,tapas=True,col=None):
        """Tubo por una lista de puntos; r numero o lista de radios. UV en metros."""
        pts=[Vector(p) for p in pts]; R=r if isinstance(r,(list,tuple)) else [r]*len(pts); V=[];U=[];F=[]; L=0; ref=None
        for i,p in enumerate(pts):
            t=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized()
            if ref is None: ref=(Vector((1,0,0)) if abs(t.x)<.9 else Vector((0,1,0)))
            u=(ref-t*ref.dot(t)).normalized(); w=t.cross(u); ref=u
            if i: L+=(p-pts[i-1]).length
            for k in range(lados+1):
                a=2*math.pi*k/lados; V.append(p+(u*math.cos(a)+w*math.sin(a))*R[i]); U.append((k/lados*2*math.pi*max(R),L))
        n=lados+1
        for i in range(len(pts)-1):
            for k in range(lados): F.append((i*n+k,i*n+k+1,(i+1)*n+k+1,(i+1)*n+k))
        s.malla(V,F,m,U,True,[col]*len(V) if col else None)
        if tapas:
            s.cara([V[k] for k in range(lados)][::-1],m,col=[col]*lados if col else None); s.cara([V[(len(pts)-1)*n+k] for k in range(lados)],m,col=[col]*lados if col else None)
    def objeto(s,union=True):
        me=bpy.data.meshes.new(s.n); me.from_pydata(s.v,[],s.f); o=bpy.data.objects.new(s.n,me); bpy.context.scene.collection.objects.link(o)
        for m in s.mats: me.materials.append(mat(m))
        uv=me.uv_layers.new(name='UVMap').data; ca=me.color_attributes.new('Color','BYTE_COLOR','CORNER').data if s.usa_col else None
        for p in me.polygons:
            i=p.index; p.material_index=s.m[i]; p.use_smooth=s.suave[i]; n=p.normal; U=s.uv[i]; C=s.col[i]
            for j,l in enumerate(p.loop_indices):
                if U: uv[l].uv=U[j]
                else:
                    c=me.vertices[me.loops[l].vertex_index].co; ax=max(range(3),key=lambda k:abs(n[k])); uv[l].uv=(c.y,c.z) if ax==0 else (c.x,c.z) if ax==1 else (c.x,c.y)
                if ca: ca[l].color=(*C[j],1) if C else (1,1,1,1)
        me.validate(); me.update(); return o
def exporta(objs,ruta,**k):
    """GLB comprimido (meshopt), sin imagenes: la web pone los materiales por su nombre."""
    import io_scene_gltf2.io.exp.meshopt as mo; mo.EXP_FILTER_BITS=18   # con los 12 de serie, los vertices se mueven hasta 6 cm
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    a=dict(filepath=ruta,export_format='GLB',use_selection=True,export_image_format='NONE',export_apply=True,export_extras=True,export_yup=True,export_meshopt_compression_enable=True,export_vertex_color='ACTIVE',export_animations=False); a.update(k)
    bpy.ops.export_scene.gltf(**a); print('GLB',os.path.basename(ruta),round(os.path.getsize(ruta)/1e6,2),'MB',sum(len(p.vertices)-2 for o in objs if o.type=='MESH' for p in o.data.polygons),'triangulos')
def foto(ruta,desde,hacia,lente=35,w=960,h=640,muestras=48,sol=(40,140),cielo='kloofendal_48d_partly_cloudy_puresky'):
    """Render rapido en Cycles para mirar la pieza."""
    S=bpy.context.scene; S.render.engine='CYCLES'; P=bpy.context.preferences.addons['cycles'].preferences; P.compute_device_type='OPTIX'; P.get_devices(); [setattr(d,'use',d.type=='OPTIX') for d in P.devices]; S.cycles.device='GPU'; S.cycles.samples=muestras; S.cycles.use_denoising=True
    c=bpy.data.cameras.new('c'); c.lens=lente; o=bpy.data.objects.new('c',c); S.collection.objects.link(o); o.location=desde; o.rotation_euler=(Vector(hacia)-Vector(desde)).to_track_quat('-Z','Y').to_euler(); S.camera=o
    w_=bpy.data.worlds.new('w'); w_.use_nodes=True; S.world=w_; T=w_.node_tree; e=T.nodes.new('ShaderNodeTexEnvironment'); e.image=bpy.data.images.load(os.path.join(RAIZ,'_materiales','hdris',cielo+'.hdr'),check_existing=True); T.links.new(e.outputs[0],next(n for n in T.nodes if n.type=='BACKGROUND').inputs[0])
    S.render.resolution_x=w; S.render.resolution_y=h; S.view_settings.view_transform='AgX'; S.render.filepath=ruta; bpy.ops.render.render(write_still=True)
