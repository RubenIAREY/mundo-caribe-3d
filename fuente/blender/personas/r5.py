"""Retratos de estudio de los GLB de una carpeta, con los materiales como en el juego.
blender -b --factory-startup -P blender/personas5/r5.py -- salida=<carpeta> [dir=nuevo5] [personaje ...] [vistas] [pose=sentado|correr|brazos]"""
import bpy,os,sys,math
sys.dont_write_bytecode=True
from mathutils import Matrix
AQUI=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.dirname(AQUI))
from comun import RAIZ,MATS,limpia,mat,foto
src=open(os.path.join(AQUI,'retratos.py'),encoding='utf8').read(); exec(src[src.index('lin=lambda'):src.index('for n in nombres:')])
args=sys.argv[sys.argv.index('--')+1:]
ar=dict(a.split('=',1) for a in args if '=' in a); OUT=ar['salida']; os.makedirs(OUT,exist_ok=True)
CAM=dict(nape=((-.12,.75,1.62),(0,.06,1.43),110,600,500), zoom=((.42,-.62,1.63),(0,-.07,1.61),170,600,600), busto=((.5,-1.25,1.52),(0,0,1.38),90,600,600), cara=((0,-1.05,1.645),(0,0,1.625),150,420,500), tres=((.65,-.82,1.66),(0,0,1.625),150,420,500), perfil=((1.05,0,1.645),(0,0,1.625),150,420,500),
 cuerpo=((0,-3.9,1.05),(0,0,.90),72,420,900), lado=((2.6,-2.9,1.25),(0,0,.90),72,420,900), espalda=((-1.3,3.7,1.25),(0,0,.90),72,420,900),
 torso=((.55,-1.6,1.40),(0,0,1.20),85,600,640), hombro=((-.9,-.7,1.55),(-.17,0,1.28),85,500,500), axila=((1.0,-.9,.95),(.17,0,1.27),90,500,500))
POSES=dict(sentado={'UpLeg':(-88,'X'),'Leg':(88,'X')},brazos={'Arm':(-105,'Y')},correr={'UpLeg':(-55,'X',28),'Leg':(55,'X',95),'Arm':(40,'X',-40),'ForeArm':(-70,'X',-70)})
nombres=[a for a in args if a.startswith(('personaje','gente'))]; vistas=[a for a in args if a in CAM]
for n in nombres:
    limpia(); bpy.ops.import_scene.gltf(filepath=os.path.join(RAIZ,'web','glb',ar.get('dir','nuevo5'),n+'.glb'))
    col={}; k=1.0
    for o in bpy.context.scene.objects:
        if 'colores' in o: col={a:list(v) for a,v in o['colores'].items()}
        if 'altura' in o: k=o['altura']/1.75
    for o in [o for o in bpy.context.scene.objects if o.type=='MESH']:
        for s in o.material_slots:
            nm=s.material.name.split('.')[0]
            if nm.endswith(('_j','_imp')) or nm.rsplit('_',1)[0] in MATS and len(nm.rsplit('_',1)[-1])==6: continue
            s.material=material(nm,col.get(nm))
    pose=ar.get('pose')
    if pose:
        a=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
        for lado,i in(('Left',1),('Right',-1)):
            for h,g in POSES[pose].items():
                pb=a.pose.bones[lado+h]; M=pb.bone.matrix_local.to_3x3(); ang=g[0] if len(g)<3 or i>0 else g[2]
                if g[1]=='Y': ang*=i
                pb.matrix_basis=(M.inverted()@Matrix.Rotation(math.radians(ang),3,g[1])@M).to_4x4()
    for v in vistas:
        d,h,lente,w,al=CAM[v]
        foto(os.path.join(OUT,f'{n}-{v}.png'),tuple(c*k for c in d),tuple(c*k for c in h),lente=lente,w=w,h=al,muestras=16,sol=None)
