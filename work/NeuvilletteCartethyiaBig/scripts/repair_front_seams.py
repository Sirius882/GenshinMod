"""Keep front-strip transition weights on the pelvis-supported lower branches.
Run in the saved Natural.blend through Blender MCP. Does not move or weld geometry.
"""
import sys
sys.dont_write_bytecode=True
import bpy,json
from pathlib import Path
WORK=Path(__file__).resolve().parents[1]
assert not bpy.context.scene.get('front_strip_seam_version'), 'Already repaired; start from the v0.6 Natural.blend Git baseline.'
rig=json.loads((WORK/'NaturalBinding.json').read_text(encoding='utf-8'))['bones'];byname={b['name']:b['index'] for b in rig}
import numpy as np
objects=[next(o for o in bpy.data.objects if o.get('source_material_index')==mi) for mi in [11,16]]
# A common longitudinal field prevents front, back, trim and blue lining from
# selecting unrelated body triangles or different cloth branches at the same height.
profiles={}
white=objects[0];coords=np.array([v.co[:] for v in white.data.vertices])
for side,sign in [('L',1),('R',-1)]:
 rows=[]
 for height in [0.98,1.02,1.06,1.10,1.14,1.18,1.22,1.26,1.30]:
  distance=(coords[:,0]-sign*.085)**2+(coords[:,2]-height)**2+(coords[:,1]+.145)**2
  v=white.data.vertices[int(distance.argmin())];w={g.group:g.weight for g in v.groups if g.weight>1e-7};new={}
  for g,value in w.items():
   if rig[g]['name'].startswith(('Dress_A','Dress_B','Dress_C','Piao_A')):
    g=byname[f'Dress_A_6_3.{side}'] if height<1.10 else byname[f'Dress_A_6_1.{side}']
   new[g]=new.get(g,0)+value
  rows.append((height,new))
 profiles[side]=rows
report={}
for o in objects:
 changed=[]
 for v in o.data.vertices:
  z=v.co.z
  if v.co.y>=-.025 or not .98<z<1.30:continue
  old={g.group:g.weight for g in v.groups if g.weight>1e-7};rows=profiles['L' if v.co.x>0 else 'R']
  lo,hi=next((a,b) for a,b in zip(rows,rows[1:]) if a[0]<=z<=b[0]);t=(z-lo[0])/(hi[0]-lo[0]);target={}
  for g in set(lo[1])|set(hi[1]):target[g]=(1-t)*lo[1].get(g,0)+t*hi[1].get(g,0)
  # Fade to the existing attachment at both ends of the repaired band.
  blend=min(1,max(0,(z-.98)/.04),max(0,(1.30-z)/.04));result={g:(1-blend)*old.get(g,0)+blend*target.get(g,0) for g in set(old)|set(target)}
  keep=sorted(result,key=result.get,reverse=True)[:4];total=sum(result[g] for g in keep)
  for g in list(v.groups):o.vertex_groups[g.group].remove([v.index])
  for g in keep:
   if result[g]>1e-7:o.vertex_groups[g].add([v.index],result[g]/total,'REPLACE')
  changed.append(v.index)
 report[str(o['source_material_index'])]=changed
bpy.context.scene['front_strip_seam_version']='0.7'
(WORK/'FrontStripSeamBinding.json').write_text(json.dumps({'version':'0.7','source_height_band':[.98,1.30],'end_fade_length':.04,'profile_bone_weights':profiles,'affected_materials':[11,16],'source_geometry_unchanged':True,'max_vertex_influences':4,'actual_game_tested':False},ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'changed_vertices':{mi:len(ids) for mi,ids in report.items()},'method':'shared longitudinal profile'}))
bpy.app.driver_namespace['front_seam_repair']=report
