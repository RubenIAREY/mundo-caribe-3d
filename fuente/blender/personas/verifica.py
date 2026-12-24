"""Comprueba los GLB de nuevo3: huesos, orden, jerarquia y reposo iguales a gente1/personaje en uso; 4 huesos por vertice,
pesos que suman 1, sin JOINTS_1, color por vertice, triangulos, materiales y deformacion del pantalon y la falda al sentarse y correr.
blender -b --factory-startup -P blender/personas3/verifica.py"""
import bpy,os,json,struct,math
from mathutils import Matrix,Vector
import numpy as np
R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MATS=json.load(open(os.path.join(R,'web','datos','mats.json'),encoding='utf8'))
def lee(p):
    b=open(p,'rb').read(); L=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+L]); nm=lambda i:j['nodes'][i].get('name')
    huesos={n['name']:([round(x,5) for x in n.get('translation',[0,0,0])],[round(x,5) for x in n.get('rotation',[0,0,0,1])],[round(x,5) for x in n.get('scale',[1,1,1])],[nm(c) for c in n.get('children',[]) if 'mesh' not in j['nodes'][c]]) for n in j['nodes'] if 'mesh' not in n and not n['name'].endswith('_esq')}
    joints=[[nm(i) for i in s['joints']] for s in j['skins']]
    prims=[p for m in j['meshes'] for p in m['primitives']]
    return huesos,joints,sorted(m['name'] for m in j['materials']),sum(j['accessors'][p['indices']]['count']//3 for p in prims),any('JOINTS_1' in p['attributes'] for p in prims),all('COLOR_0' in p['attributes'] for p in prims),[n['extras'].get('altura') for n in j['nodes'] if n.get('extras')],[n['name'] for n in j['nodes'] if 'mesh' in n]
def carga(p):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=p)
    a=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
    return a,[o for o in bpy.context.scene.objects if o.type=='MESH' and any(m.type=='ARMATURE' for m in o.modifiers)]
def reposo(a): return {b.name:(b.parent.name if b.parent else None,np.array(b.matrix_local)) for b in a.data.bones}
def posa(a,giros):
    """giros: hueso -> grados alrededor del eje X del modelo (negativo lleva la pierna hacia delante)."""
    for pb in a.pose.bones:
        pb.matrix_basis=Matrix()
        if pb.name in giros:
            M=pb.bone.matrix_local.to_3x3(); q=(M.inverted()@Matrix.Rotation(math.radians(giros[pb.name]),3,'X')@M).to_4x4(); pb.matrix_basis=q
def puntos(obs):
    dg=bpy.context.evaluated_depsgraph_get(); out=[]
    for o in obs:
        e=o.evaluated_get(dg).to_mesh(); e.calc_loop_triangles(); out.append((np.array([o.matrix_world@v.co for v in e.vertices]),np.array([t.vertices for t in e.loop_triangles]),[o.data.materials[t.material_index].name.split('.')[0] for t in e.loop_triangles]))
    return out
def aristas(obs,mats):
    L=[];
    for V,T,m in puntos(obs):
        S=np.array([x in mats for x in m]); t=T[S]
        for a,b in((0,1),(1,2),(2,0)): L.append(np.linalg.norm(V[t[:,a]]-V[t[:,b]],axis=1))
    return np.concatenate(L)
POSES={'sentado':{'LeftUpLeg':-88,'RightUpLeg':-88,'LeftLeg':88,'RightLeg':88},'corriendo':{'LeftUpLeg':-62,'LeftLeg':58,'RightUpLeg':28,'RightLeg':98}}
PIERNAS=dict(personaje=('pantalon',),gente1=('tela_azul',),gente2=('tela_gris',),gente3=('policia_tela',),gente4=('tela_caqui',),gente5=('camiseta',))
mal_total=0
ref=lee(os.path.join(R,'web','glb','gente1.glb'))
for n in ('personaje','gente1','gente2','gente3','gente4','gente5'):
    base=os.path.join(R,'web','glb',{'gente3':'gente2','gente4':'gente2','gente5':'gente1'}.get(n,n)+'.glb')
    x=lee(base); y=lee(os.path.join(R,'web','glb','nuevo3',n+'.glb'))
    A,_=carga(base); ra=reposo(A); a,obs=carga(os.path.join(R,'web','glb','nuevo3',n+'.glb')); rb=reposo(a)
    k=y[6][0]/x[6][0]     # la gente nueva tiene otra altura: reposo comparado a escala
    dif=max(float(np.max(np.abs(np.r_[ra[h][1][:3,:3]-rb[h][1][:3,:3]].ravel()))) for h in ra); dpos=max(float(np.abs(ra[h][1][:3,3]*k-rb[h][1][:3,3]).max()) for h in ra)
    mx=0;mal=0
    for o in obs:
        for v in o.data.vertices:
            g=[q.weight for q in v.groups if q.weight>0]; mx=max(mx,len(g)); mal+=abs(sum(g)-1)>.02
    orden=all(s==x[1][0] for s in y[1]); padres={h:v[0] for h,v in ra.items()}=={h:v[0] for h,v in rb.items()}
    tope=26000 if n=='personaje' else 9000; faltan=[m for m in y[2] if m.split('.')[0] not in MATS]
    ok=orden and padres and dif<2e-3 and dpos<2e-3 and mx<=4 and not mal and not y[4] and y[5] and y[3]<=tope and not faltan
    mal_total+=not ok
    print('RES',n,'OK' if ok else 'MAL','| huesos',len(y[1][0]),'orden',orden,'padres',padres,'reposo giro %.5f pos %.5f'%(dif,dpos),'| max huesos/vert',mx,'pesos mal',mal,'| COLOR_0',y[5],'| tris',y[3],'| mallas',y[7],'| materiales',len(y[2]))
    r0=aristas(obs,PIERNAS[n])
    for pose,g in POSES.items():
        posa(a,g); bpy.context.view_layer.update(); r1=aristas(obs,PIERNAS[n]); est=r1[r0>.008]/r0[r0>.008]
        print('DEF',n,pose,'aristas de %s: mediana %.2f, p95 %.2f, p99 %.2f, estiradas >2x %.1f%%'%(PIERNAS[n][0],np.median(est),np.percentile(est,95),np.percentile(est,99),100*np.mean(est>2)))
    posa(a,{})
print('FIN',mal_total,'con fallos')
