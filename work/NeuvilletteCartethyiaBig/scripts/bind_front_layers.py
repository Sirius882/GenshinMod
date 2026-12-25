"""Bind the complete white front strips to the existing blue lining surface; Blender MCP only."""
import sys
sys.dont_write_bytecode=True
import bpy,json,numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from pathlib import Path
W=Path(__file__).resolve().parents[1];assert not bpy.context.scene.get('front_strip_layer_version'), 'Already applied; start from v0.7 Natural.blend.';blue=next(o for o in bpy.data.objects if o.get('source_material_index')==16);white=next(o for o in bpy.data.objects if o.get('source_material_index')==11)
p=[v.co.copy() for v in blue.data.vertices];f=[tuple(t.vertices) for t in blue.data.polygons if all(p[i].y<-.025 for i in t.vertices) and t.normal.y<-.1];bvh=BVHTree.FromPolygons(p,f,all_triangles=True);changes=[];dist=[];pruned=0
def weights(v):return {g.group:g.weight for g in v.groups if g.weight>1e-7}
def bary(q,a,b,c):
 u=np.array(b-a);v=np.array(c-a);d=np.array(q-a);den=(u@u)*(v@v)-(u@v)**2;y=((v@v)*(d@u)-(u@v)*(d@v))/den;z=((u@u)*(d@v)-(u@v)*(d@u))/den;w=np.maximum([1-y-z,y,z],0);return w/w.sum()
for v in white.data.vertices:
 if v.co.z>=1.32:continue
 q,n,fi,d=bvh.find_nearest(v.co);assert q is not None;target={}
 for vi,k in zip(f[fi],bary(q,*[p[i] for i in f[fi]])):
  for g,value in weights(blue.data.vertices[vi]).items():target[g]=target.get(g,0)+float(k)*value
 t=max(0,min(1,(1.32-v.co.z)/.08));t=t*t*(3-2*t);old=weights(v);new={g:t*target.get(g,0)+(1-t)*old.get(g,0) for g in set(old)|set(target)};pruned+=sum(value>1e-7 for value in new.values())>4;keep=sorted(new,key=new.get,reverse=True)[:4];total=sum(new[g] for g in keep)
 for g in list(v.groups):white.vertex_groups[g.group].remove([v.index])
 for g in keep:
  if new[g]>1e-7:white.vertex_groups[g].add([v.index],new[g]/total,'REPLACE')
 changes.append(v.index);dist.append(d)
report={'version':'0.8','date':'2026-11-05','affected_material':11,'support_material':16,'changed_vertices_before_export':len(changes),'full_support_below_source_height':1.24,'blend_back_to_existing_attachment_by_source_height':1.32,'max_source_support_distance':max(dist),'vertices_requiring_four_weight_limit':int(pruned),'source_geometry_unchanged':True,'skirt_and_blue_lining_weights_unchanged':True,'actual_game_tested':False};(W/'FrontLayerBinding.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');bpy.context.scene['front_strip_layer_version']='0.8';print(json.dumps(report))
