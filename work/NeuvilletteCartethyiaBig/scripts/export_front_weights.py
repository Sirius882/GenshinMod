"""Export only front-strip weights without reordering geometry or changing render slots."""
import sys
sys.dont_write_bytecode=True
import bpy,json,numpy as np
from pathlib import Path
WORK=Path(__file__).resolve().parents[1];MOD=WORK/'Mod'
rows=json.loads((WORK/'Materials.json').read_text(encoding='utf-8'));dtype=np.dtype([('w','<f4',4),('g','<u4',4)])
blend=np.fromfile(MOD/'NeuvilletteBlend.buf',dtype=dtype);positions=np.fromfile(MOD/'NeuvillettePosition.buf',dtype='<f4').reshape(-1,10);before=blend.copy();offset=0
for row in rows:
 n=row['vertex_count']
 if row['material_index'] in [11,16]:
  o=next(o for o in bpy.data.objects if o.get('source_material_index')==row['material_index']);assert len(o.data.vertices)==n
  p=np.array([v.co[:] for v in o.data.vertices]);game=p[:,[0,2,1]]*[1,1,-1];assert np.max(np.abs(game-positions[offset:offset+n,:3]))<1e-7
  for v in o.data.vertices:
   entries=sorted([(g.group,g.weight) for g in v.groups if g.weight>1e-7],key=lambda x:x[1],reverse=True);assert 0<len(entries)<=4 and abs(sum(w for g,w in entries)-1)<1e-5
   record=blend[offset+v.index];record['w']=0;record['g']=0
   for j,(g,w) in enumerate(entries):record['w'][j]=w;record['g'][j]=g
 offset+=n
assert offset==len(blend)==70867
blend.tofile(MOD/'NeuvilletteBlend.buf')
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(WORK/'NeuvilletteCartethyiaBig_Natural.blend'),compress=True)
print('Saved rest-pose project and front-strip weight buffer; geometry and render configuration untouched.')
