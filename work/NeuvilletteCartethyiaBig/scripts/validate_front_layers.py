"""Regression for overlapping white/blue front surfaces, using actual exported topology."""
import sys
sys.dont_write_bytecode=True
import json,subprocess
from pathlib import Path
import numpy as np
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import intersect_ray_tri
sys.path.insert(0,str(Path(__file__).resolve().parent))
from cloth_pose_checks import WORK,cases,skin,mesh_arrays,matrices,turn
ROOT=WORK.parents[1]

def layer_cases():
 yield from cases()
 for axis in range(3):
  for angle in [-40,-20,0,20,40]:
   native=np.repeat(np.eye(4)[None],116,axis=0)
   for j,g in enumerate([48,49,50,51,52,53,54,55]):native[g,:3,:3]=turn(axis,angle*(.4+(j%4)*.2))
   yield f'front_axis_{axis}_{angle}',matrices(native)
 for bend,front in [(-25,-30),(25,-30),(-25,30),(25,30)]:
  native=np.repeat(np.eye(4)[None],116,axis=0)
  for g in [107,108,109,2,68,70,64,84,85,89,67,103,104,*range(71,83),*range(90,102),*range(110,116)]:native[g,:3,:3]=turn(1,bend)
  for j,g in enumerate([48,49,50,51,52,53,54,55]):native[g,:3,:3]=turn(0,front*(.4+(j%4)*.2))
  yield f'upper_twist_{bend}_front_{front}',matrices(native)

def crosses(a,b):
 for tri,other in [(a,b),(b,a)]:
  for i in range(3):
   start=tri[i];delta=tri[(i+1)%3]-start;length=delta.length
   if length<1e-9:continue
   hit=intersect_ray_tri(*other,delta/length,start,True)
   if hit is not None and 1e-5<(hit-start).length<length-1e-5:return True
 return False

def overlap_count(data,posed):
 trees={mi:BVHTree.FromPolygons(posed[mi].tolist(),data[mi]['faces'].tolist(),all_triangles=True) for mi in data};count=0
 for a,b in trees[11].overlap(trees[16]):
  ta=[Vector(x) for x in posed[11][data[11]['faces'][a]]];tb=[Vector(x) for x in posed[16][data[16]['faces'][b]]]
  if crosses(ta,tb):count+=1
 return count

raw=subprocess.check_output(['git','show','50892cb:work/NeuvilletteCartethyiaBig/Mod/NeuvilletteBlend.buf'],cwd=ROOT);prior=np.frombuffer(raw,dtype=np.dtype([('w','<f4',4),('g','<u4',4)]));offset=0;data={};objects={int(o['source_material_index']):o for o in bpy.data.objects if 'source_material_index' in o}
for row in json.loads((WORK/'Materials.json').read_text(encoding='utf-8')):
 n=row['vertex_count'];mi=row['material_index']
 if mi in [11,16]:
  o=objects[mi];p,w=mesh_arrays(o);assert len(p)==n;old=np.zeros_like(w)
  for i,record in enumerate(prior[offset:offset+n]):
   for g,value in zip(record['g'],record['w']):old[i,int(g)]+=value
  actual=np.fromfile(WORK/f'Mod/Neuvillette{row["part"]}.ib',dtype='<u4')[row['index_offset']:row['index_offset']+row['index_count']].reshape(-1,3).astype(int)-offset
  assert {tuple(sorted(t)) for t in actual.tolist()}=={tuple(sorted(f.vertices)) for f in o.data.polygons}
  faces=actual[(p[actual,1].max(1)<-.025)&(p[actual,2].mean(1)>.89)&(p[actual,2].mean(1)<1.32)]
  edges=np.array([e.vertices[:] for e in o.data.edges]);length=np.linalg.norm(p[edges[:,0]]-p[edges[:,1]],axis=1);assert length.min()>0
  data[mi]={'p':p,'w':w,'old':old,'faces':faces,'edges':edges,'length':length}
 offset+=n
# The source geometry and existing skinning metadata stay unchanged.
source=bpy.data.objects['cartethyiaBig_mesh'];xyz=np.array([v.co[:] for v in source.data.vertices]);maxerror=0.
for o in objects.values():
 p,w=mesh_arrays(o);ids=np.array([a.value for a in o.data.attributes['PMX_SOURCE_VERTEX'].data]);maxerror=max(maxerror,float(np.abs(p-xyz[ids]*.73).max()));assert np.allclose(w.sum(1),1,atol=1e-5) and (w>1e-7).sum(1).max()<=4
assert maxerror<1e-7
bp,bw=mesh_arrays(objects[10]);bodyfaces=[tuple(f.vertices) for f in objects[10].data.polygons if all(abs(bp[i,0])<.20 and .99<bp[i,2]<1.59 for i in f.vertices)]
def local(p,m):
 game=p[:,[0,2,1]]*[1,1,-1];game=(game-m[:3,3])@np.linalg.inv(m[:3,:3]).T
 return game[:,[0,2,1]]*[1,-1,1]
rows=[]
for name,m in layer_cases():
 before={mi:skin(d['p'],d['old'],m) for mi,d in data.items()};after={mi:skin(d['p'],d['w'],m) for mi,d in data.items()};oldcount=overlap_count(data,before);newcount=overlap_count(data,after);parts=[]
 body=BVHTree.FromPolygons(local(skin(bp,bw,m),m[3]).tolist(),bodyfaces,all_triangles=True)
 for mi,d in data.items():
  e=d['edges'];q=after[mi];ratio=np.linalg.norm(q[e[:,0]]-q[e[:,1]],axis=1)/d['length'];posed=local(q,m[3]);ids=np.flatnonzero((d['p'][:,1]<-.025)&(d['p'][:,2]>1.17)&(d['p'][:,2]<1.50));bad=0
  for i in ids:
   hit=body.ray_cast(Vector((posed[i,0],-1,posed[i,2])),Vector((0,1,0)),2.)
   if hit[0] is not None and hit[0].y-posed[i,1]<-.001:bad+=1
  parts.append({'material':mi,'max_edge_ratio':float(ratio.max()),'edges_above_2x':int((ratio>2).sum()),'upper_torso_penetration_samples':bad})
 assert newcount==0,(name,newcount)
 assert all(p['edges_above_2x']==0 and p['upper_torso_penetration_samples']==0 for p in parts),(name,parts)
 rows.append({'case':name,'white_blue_intersections_v07':oldcount,'white_blue_intersections_v08':newcount,'parts':parts})
result={'version':'0.8','date':'2026-11-05','baseline_git_commit':'50892cb','actual_exported_IB_topology_matches_editor':True,'source_vertex_max_error':maxerror,'changed_vertices':{str(mi):int((np.abs(d['w']-d['old']).max(1)>1e-6).sum()) for mi,d in data.items()},'case_count':len(rows),'cases':rows,'max_edge_ratio':max(p['max_edge_ratio'] for r in rows for p in r['parts']),'white_blue_intersections_v07':sum(r['white_blue_intersections_v07'] for r in rows),'white_blue_intersections_v08':sum(r['white_blue_intersections_v08'] for r in rows),'actual_game_tested':False,'limits':'Triangle edge intersection checks cover the overlapping front white/blue surfaces below source height 1.32 m. Torso rays cover 1.17 to 1.50 m. Other extreme short-skirt occlusion and unknown real game animations are not excluded.'}
(WORK/'FrontLayerValidation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps({k:v for k,v in result.items() if k!='cases'},ensure_ascii=False))
