"""Run via Blender MCP after poses.py. Subsets refer to the shipped triangles."""
from pathlib import Path
import json,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import intersect_ray_tri
WORK=Path(__file__).resolve().parents[1];TMP=WORK.parents[1]/'temp/MavuikaLily';MOD=WORK/'Mod'
info=json.loads((WORK/'Binding.json').read_text(encoding='utf8'))
poses=json.loads((WORK/'PoseValidation.json').read_text(encoding='utf8'))
g={};pos={};rest=np.load(TMP/'rest.npz')
for row in info['materials']:
    part,name=row['part'],row['name']
    a=np.fromfile(MOD/(part+row['section']+'.ib'),'<u4')[row['first']:row['first']+row['count']].reshape(-1,3)
    g[name]=(part,a)
    pos[name]=rest[part][a].mean(1)
def select(name,mesh,mask):
    part,a=g[mesh];g[name]=(part,a[mask])
x,y,z=pos['SkinBoots'].T
select('thigh','SkinBoots',(abs(x)<.204)&(y<1.05)&(y>.58))
select('arm','SkinBoots',(abs(x)>.19)&(y>1.0)&(y<1.34))
select('upper','SkinBoots',(abs(x)<.147)&(y>1.185)&(y<1.46))
x,y,z=pos['Coat'].T
select('coat_top','Coat',(abs(x)<.14)&(y>1.16))
select('hem','Coat',y<1.045)
x,y,z=pos['SkirtRibbons'].T
select('front','SkirtRibbons',(z>.08)&(y<1.045))
select('front_strip','SkirtRibbons',(z>.125)&(abs(x)<.092)&(y>1.045))
x,y,z=pos['BowPendants'].T
select('chest_decoration','BowPendants',y>1.10)
select('front_weights','BowPendants',y<1.10)
x,y,z=pos['BackClasps'].T
select('rear_weights','BackClasps',y<1.0)
x,y,z=pos['CrownBraid'].T
select('braid','CrownBraid',(x>.045)&(y<1.50)&(z>.017))
pairs=[('braid','upper'),('braid','coat_top'),('braid','chest_decoration'),('braid','front_strip'),('BraidFlowers','chest_decoration'),('hem','thigh'),('front','thigh'),('front_weights','thigh'),('rear_weights','thigh'),('chest_decoration','coat_top'),('front_strip','coat_top'),('BraidFlowers','coat_top'),('BraidFlowers','upper'),('Sleeve','arm'),('Lining','arm'),('Glass','coat_top'),('Glass','arm')]
x,y,z=pos['SkinBoots'].T
select('leg','SkinBoots',(abs(x)<.204)&(y<1.05))
x,y,z=pos['SkirtRibbons'].T
select('rear','SkirtRibbons',(z<=.08)&(y<1.045))
x,y,z=pos['Veil'].T
select('tail','Veil',y<1.26)
pairs+=[(k,'leg') for k in ['hem','front','rear','rear_weights','tail']]+[('tail','arm'),('tail','Sleeve'),('tail','hem'),('Locks','hem'),('Locks','coat_top')]
pairs += [('Locks','Veil'),('tail','Coat'),('Locks','upper'),('Veil','upper'),
          ('Veil','Sleeve'),('Veil','BackClasps'),('Veil','rear')]
def crosses(a,b):
    for tri,other in ((a,b),(b,a)):
        for n in range(3):
            start=tri[n];delta=tri[(n+1)%3]-start;length=delta.length
            if length<.00002:continue
            hit=intersect_ray_tri(*other,delta/length,start,True)
            if hit is not None and 1e-5<(hit-start).length<length-1e-5:return True
    return False
def evaluate(name,fallback=False):
    data=np.load(TMP/(name+'.npz'))
    mesh={}
    for key in set(i for item in pairs for i in item):
        part,tri=g[key]
        if fallback and part=='Body':part='Fallback'
        ids,inverse=np.unique(tri.reshape(-1),return_inverse=True)
        v=data[part][ids];f=inverse.reshape(-1,3)
        mesh[key]=(BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True),v[f])
    res={}
    for a,b in pairs:
        va,fa=mesh[a];vb,fb=mesh[b]
        res[a+' / '+b]=sum(crosses([Vector(v) for v in fa[i]],[Vector(v) for v in fb[j]]) for i,j in va.overlap(vb))
    return res
def run():
    records={}
    for row in poses['results']:
        name=row['case']
        records[name]=evaluate(name)
    controls={name:evaluate(name,True) for name in ['stride1','run1','ride']}
    report={'method':'BVH and bidirectional segment-triangle tests, 10 micrometre endpoint margin, synthetic poses, counts are intersecting triangle pairs and include source overlaps.','game_tested':False,'poses':records,'fallback_controls':controls}
    (WORK/'ContactValidation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    for k in records['rest']:
        print(k, 'rest',records['rest'][k],'peak',max((v[k],n) for n,v in records.items()),'step/run/ride',[records[n][k] for n in controls],'fallback',[v[k] for v in controls.values()])
