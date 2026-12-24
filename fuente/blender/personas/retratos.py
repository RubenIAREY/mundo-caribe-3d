"""Fotos comparativas (actual | nuevo) con los materiales tratados como en el juego.
blender -b --factory-startup -P blender/personas5/retratos.py -- salida=<carpeta temporal> [personaje gente1 ...] [cara perfil nuca cuerpo tres espalda pies]"""
import bpy,os,sys,math
sys.dont_write_bytecode=True
AQUI=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.dirname(AQUI))
from comun import RAIZ,MATS,limpia,mat,foto
args=sys.argv[sys.argv.index('--')+1:]
OUT=next(a[7:] for a in args if a.startswith('salida=')); os.makedirs(OUT,exist_ok=True)
nombres=[a for a in args if a.startswith(('personaje','gente'))]
CAM=dict(cara=((.34,-.95,1.68),(0,-.01,1.625),115,560,640), perfil=((.99,-.12,1.66),(0,0,1.625),105,560,640), nuca=((-.55,.83,1.78),(0,0,1.60),100,560,640),
 cuerpo=((0,-3.9,1.05),(0,0,.90),72,420,900), tres=((2.35,-3.1,1.25),(0,0,.90),72,420,900), espalda=((-1.3,3.7,1.25),(0,0,.90),72,420,900),
 pies=((.65,-.85,.55),(0,-.02,.12),85,640,480), torso=((.55,-1.45,1.35),(0,0,1.20),85,640,640), cadera=((1.0,-1.6,.95),(0,0,.66),72,560,700))
vistas=[a for a in args if a in CAM]
lin=lambda c:[(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for x in c]
ANTES=dict(gente3='gente2',gente4='gente2',gente5='gente1')
def material(nm,col):
    clave=nm+'_'+''.join('%02x'%int(255*c) for c in col) if col else nm+'_j'
    if clave in bpy.data.materials: return bpy.data.materials[clave]
    if nm in bpy.data.materials: bpy.data.materials[nm].name=nm+'_imp'
    m=mat(nm); m.name=clave; T=m.node_tree; b=next(x for x in T.nodes if x.type=='BSDF_PRINCIPLED'); d=MATS[nm]; ent=b.inputs['Base Color']
    def por(factor_socket=None,color=None):
        x=T.nodes.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type='MULTIPLY'; x.inputs[0].default_value=1
        if ent.is_linked: T.links.new(ent.links[0].from_socket,x.inputs[6])
        else: x.inputs[6].default_value=ent.default_value
        if factor_socket: T.links.new(factor_socket,x.inputs[7])
        else: x.inputs[7].default_value=color
        T.links.new(x.outputs[2],ent)
    if col: por(color=[a/max(.004,e) for a,e in zip(lin(col),lin(d['c']))]+[1])
    if nm=='piel':
        for l in list(ent.links): T.links.remove(l)
        ent.default_value=[*[a/max(.004,e) for a,e in zip(lin(col or d['c']),[1,1,1])],1]
        a=T.nodes.new('ShaderNodeVertexColor'); y=T.nodes.new('ShaderNodeMix'); y.data_type='RGBA'; y.inputs[0].default_value=.5; y.inputs[6].default_value=(1,1,1,1); T.links.new(a.outputs[0],y.inputs[7]); por(factor_socket=y.outputs[2])
    return m
for n in nombres:
    for modo in ('actual','nuevo'):
        limpia(); quien=ANTES.get(n,n) if modo=='actual' else n
        ruta=os.path.join(RAIZ,'web','glb',*([] if modo=='actual' else ['nuevo5']),quien+'.glb')
        bpy.ops.import_scene.gltf(filepath=ruta)
        col={}; k=1.0
        for o in bpy.context.scene.objects:
            if 'colores' in o: col={a:list(v) for a,v in o['colores'].items()}
            if 'altura' in o: k=o['altura']/1.75
        for o in [o for o in bpy.context.scene.objects if o.type=='MESH']:
            for s in o.material_slots:
                nm=s.material.name.split('.')[0]
                if nm.endswith(('_j','_imp')) or nm.rsplit('_',1)[0] in MATS and len(nm.rsplit('_',1)[-1])==6: continue
                s.material=material(nm,col.get(nm))
        for v in vistas:
            d,h,lente,w,al=CAM[v]
            foto(os.path.join(OUT,f'{n}-{v}-{modo}.png'),tuple(c*k for c in d),tuple(c*k for c in h),lente=lente,w=w,h=al,muestras=24,sol=None)
