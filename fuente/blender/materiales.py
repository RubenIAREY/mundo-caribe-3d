"""Baja los materiales gratuitos (CC0) de Poly Haven a _materiales, con tope de 5 GB, y apunta cada uno en CREDITOS.md.  Uso: py materiales.py"""
import urllib.request,json,os
from concurrent.futures import ThreadPoolExecutor
AQ=os.path.dirname(os.path.abspath(__file__)); M=os.path.join(AQ,'..','_materiales'); H={'User-Agent':'texture-fetch/1.0'}; TOPE=5e9
G=lambda u:urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=120).read()
TEX='''sandy_gravel aerial_beach_01 moon_footprints_01 damp_beach_sand dense_sand coral_ground_02 white_sandstone_blocks_02 sandstone_blocks_08 sandstone_blocks_04 rustic_stone_wall_02 castle_wall_slates
floor_tiles_02 large_grey_tiles granite_tile marble_01 wood_floor wood_floor_deck old_wood_floor weathered_planks palm_bark palm_tree_bark leafy_grass sparse_grass forrest_ground_01 thatch_roof_angled
stone_wall yellow_stone_wall old_stone_wall plaster_stone_wall_02 rock_pitted_mossy worn_rock_natural_01 stadium_limestone_gravel_floor white_plaster_02 painted_plaster_wall concrete_floor_02 asphalt_02 fabric_pattern_05 rough_linen denim_fabric clay_roof_tiles_02 brown_leather'''.split()
MOD='''fern_02 pachira_aquatica_01 shrub_01 shrub_02 shrub_03 shrub_04 searsia_lucida othonna_cerarioides periwinkle_plant anthurium_botany_01 calathea_orbifolia_01 island_tree_01 island_tree_02 jacaranda_tree tree_small_02 grass_bermuda_01 grass_medium_01 weed_plant_02 potted_plant_02 potted_plant_04 coast_land_rocks_02 coast_rocks_03 root_cluster_01 street_lamp_01 street_lamp_02 lambis_shell'''.split()
HDR='''kloofendal_48d_partly_cloudy_puresky qwantani_late_afternoon_puresky belfast_sunset_puresky industrial_sunset_02_puresky qwantani_dusk_2_puresky qwantani_night_puresky kloofendal_overcast_puresky table_mountain_2_puresky'''.split()
def plan(k,t):
    try: F=json.loads(G('https://api.polyhaven.com/files/'+k))
    except Exception as e: print('NO',k,e); return []
    if t=='hdris': f=F['hdri']['4k']['hdr']; return [(f['url'],f'{t}/{k}.hdr',f['size'])]
    g=F['gltf']['2k' if t=='textures' else '1k']['gltf']
    return [(g['url'],f'{t}/{k}/{k}.gltf',g['size'])]+[(v['url'],f'{t}/{k}/{p}',v['size']) for p,v in g['include'].items()]
L=[(k,'textures') for k in TEX]+[(k,'models') for k in MOD]+[(k,'hdris') for k in HDR]
with ThreadPoolExecutor(8) as ex: P=[x for r in ex.map(lambda a:plan(*a),L) for x in r]
tot=sum(p[2] for p in P); print('archivos',len(P),'MB',round(tot/1e6)); assert tot<TOPE
def baja(p,n=3):
    d=os.path.join(M,p[1])
    if os.path.exists(d) and os.path.getsize(d)==p[2]: return
    os.makedirs(os.path.dirname(d),exist_ok=True)
    try: open(d,'wb').write(G(p[0]))
    except Exception:
        if n: return baja(p,n-1)
        raise
with ThreadPoolExecutor(8) as ex: list(ex.map(baja,P))
A={t:json.loads(G('https://api.polyhaven.com/assets?t='+t)) for t in('textures','models','hdris')}
with open(os.path.join(AQ,'..','CREDITOS.md'),'w',encoding='utf8') as f:
    f.write('# Créditos\n\n**Planos:** © colaboradores de OpenStreetMap, licencia ODbL (https://www.openstreetmap.org/copyright).\n**Motor:** three.js (MIT), three-mesh-bvh (MIT), esbuild (MIT, solo para construir).\n**Materiales:** Poly Haven, CC0 (https://polyhaven.com/license). Los usados o probados:\n\n| Material | Tipo | Autoría |\n|---|---|---|\n')
    for k,t in L:
        if k in A[t]: f.write(f"| [{k}](https://polyhaven.com/a/{k}) | {t} | {', '.join(A[t][k].get('authors',{}))} |\n")
print('hecho')
