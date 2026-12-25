"""Run in Blender MCP before export. Compares front strips with Git v0.6 weights."""
import sys
sys.dont_write_bytecode=True
import bpy,json,subprocess
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from cloth_pose_checks import WORK,cases,skin,mesh_arrays
root=WORK.parents[1]
raw=subprocess.check_output(['git','show','bb7bc0f:work/NeuvilletteCartethyiaBig/Mod/NeuvilletteBlend.buf'],cwd=root)
prior=np.frombuffer(raw,dtype=np.dtype([('w','<f4',4),('g','<u4',4)]));rows=json.loads((WORK/'Materials.json').read_text());offset=0;data={}
for row in rows:
 n=row['vertex_count'];mi=row['material_index']
 if mi in [11,16]:
  o=next(o for o in bpy.data.objects if o.get('source_material_index')==mi);p,w=mesh_arrays(o);assert len(p)==n;old=np.zeros_like(w)
  for i,record in enumerate(prior[offset:offset+n]):
   for g,value in zip(record['g'],record['w']):old[i,int(g)]+=value
  e=np.array([edge.vertices[:] for edge in o.data.edges]);length=np.linalg.norm(p[e[:,0]]-p[e[:,1]],axis=1);assert length.min()>0
  data[mi]=(o,p,w,old,e,length)
 offset+=n
body=next(o for o in bpy.data.objects if o.get('source_material_index')==10);bp,bw=mesh_arrays(body)
faces=[tuple(f.vertices) for f in body.data.polygons if all(abs(bp[i,0])<.20 and .99<bp[i,2]<1.59 for i in f.vertices)]
source=bpy.data.objects['cartethyiaBig_mesh'];xyz=np.array([v.co[:] for v in source.data.vertices]);maxerror=0.
for o in bpy.data.objects:
 if 'source_material_index' not in o:continue
 ids=np.array([x.value for x in o.data.attributes['PMX_SOURCE_VERTEX'].data]);p,w=mesh_arrays(o);maxerror=max(maxerror,float(np.abs(p-xyz[ids]*.73).max()));assert np.allclose(w.sum(1),1,atol=1e-5) and (w>1e-7).sum(1).max()<=4
assert maxerror<1e-7
report=[]
def local(p,m):
 game=p[:,[0,2,1]]*[1,1,-1];game=(game-m[:3,3])@np.linalg.inv(m[:3,:3]).T
 return game[:,[0,2,1]]*[1,-1,1]
for name,m in cases():
 bvh=BVHTree.FromPolygons(local(skin(bp,bw,m),m[3]).tolist(),faces,all_triangles=True);parts=[]
 for mi,(o,p,w,old,e,length) in data.items():
  row={'material':mi}
  for label,weights in [('v06',old),('repaired',w)]:
   posed=skin(p,weights,m);ratio=np.linalg.norm(posed[e[:,0]]-posed[e[:,1]],axis=1)/length
   q=local(posed,m[3]);ids=np.flatnonzero((p[:,1]<-.025)&(p[:,2]>1.17)&(p[:,2]<1.50));penetrating=[]
   for i in ids:
    hit=bvh.ray_cast(Vector((q[i,0],-1,q[i,2])),Vector((0,1,0)),2.)
    if hit[0] is not None and hit[0].y-q[i,1]<-.001:penetrating.append(int(i))
   row[label]={'max_edge_ratio':float(ratio.max()),'edges_above_2x':int((ratio>2).sum()),'torso_penetrating_samples':len(penetrating)}
  assert row['repaired']['edges_above_2x']==0,(name,mi,row)
  assert row['repaired']['torso_penetrating_samples']==0,(name,mi,row)
  parts.append(row)
 report.append({'case':name,'parts':parts})
changed={str(mi):int((np.max(np.abs(w-old),axis=1)>1e-6).sum()) for mi,(o,p,w,old,e,length) in data.items()}
result={'version':'0.7','date':'2026-11-05','baseline_git_commit':'bb7bc0f','method':'Common longitudinal support field for front/back white cloth and blue lining. Existing source positions and thickness unchanged. Fade into original weights outside source-scaled heights 0.98 to 1.30 m.','changed_vertices':changed,'cases':report,'all_edges_checked_including_under_1mm':True,'max_before':max(part['v06']['max_edge_ratio'] for c in report for part in c['parts']),'max_after':max(part['repaired']['max_edge_ratio'] for c in report for part in c['parts']),'torso_penetrating_samples_after':sum(part['repaired']['torso_penetrating_samples'] for c in report for part in c['parts']),'source_geometry_unchanged':True,'source_vertex_max_error':maxerror,'actual_game_tested':False,'limit':'CPU source-rig synthetic cases; front torso ray samples are not full triangle collision or actual game animation acceptance.'}
(WORK/'FrontStripSeamValidation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in result.items() if k!='cases'},ensure_ascii=False));print([(r['case'],[(p['material'],p['repaired']['torso_penetrating_samples']) for p in r['parts']]) for r in report])
