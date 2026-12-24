"""Luz del cenote: igual que luz.py, pero la roca (color por vertice) rebota como caliza y no como hoja verde."""
import sys,os; R_=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,R_+'/blender')
import comun
for k in('cen_roca_a','cen_roca_b','cen_roca_c'): d=comun.MATS[k]; d.pop('v',None); d.pop('t',None); d['c']=[.60,.55,.43]
p=R_+'/blender/luz.py'; exec(compile(open(p,encoding='utf8').read(),p,'exec'),dict(__name__='__main__',__file__=p))
