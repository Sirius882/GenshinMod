"""Source-pivot CPU reference and cloth stress cases. Run through Blender MCP for mesh checks."""
import sys
sys.dont_write_bytecode=True
import json, math
from pathlib import Path
import numpy as np
WORK = Path(__file__).resolve().parents[1]

def turn(axis, degrees):
 a=math.radians(degrees);c=math.cos(a);s=math.sin(a)
 return np.array([[[1,0,0],[0,c,-s],[0,s,c]],[[c,0,s],[0,1,0],[-s,0,c]],[[c,-s,0],[s,c,0],[0,0,1]]][axis])

def orth(r):
 x=r[0]/np.linalg.norm(r[0]);y=r[1]-x*np.dot(x,r[1]);y/=np.linalg.norm(y)
 return np.array([x,y,np.cross(x,y)])

def matrices(native):
 rig=json.loads((WORK/'NaturalBinding.json').read_text(encoding='utf-8'))['bones'];drv=[]
 for b in rig:drv.append(orth(sum(orth(native[int(g),:3,:3])*w for g,w in b['drivers'].items()))@turn(2,b.get('arm_rest_correction_degrees',0)))
 rot=[]
 for b in rig:
  rel=drv[b['anchor_source']]@orth(native[31,:3,:3]).T if b['anchor_source']>=0 else np.eye(3);w=b['anchor_weight'];rot.append(orth((1-w)*np.eye(3)+w*rel)@drv[b['index']])
 out=np.repeat(np.eye(4)[None],len(rig),axis=0);scale=np.linalg.norm(native[31,0,:3])
 for b in rig:
  i=b['index'];p=b['parent'];out[i,:3,:3]=rot[i]*scale;out[i,:3,3]=native[31,:3,3] if p<0 else out[p,:3,3]+scale*(rot[p]-rot[i])@b['pivot_game']
 return out

def cases():
 upper=[107,108,109,2,68,70,64,84,85,89,67,103,104,*range(71,83),*range(90,102),*range(110,116)]
 for name,axis,bend,cloth in [('identity',0,0,0),('bend_back',0,-25,20),('bend_forward',0,25,20),('twist_left',1,25,20),('twist_right',1,-25,-20),('cloth_in',0,0,40),('cloth_out',0,0,-40),('bend_in',0,-35,40),('bend_out',0,35,-40),('twist_in',1,35,40),('twist_out',1,-35,-40)]:
  n=np.repeat(np.eye(4)[None],116,axis=0)
  for g in upper:n[g,:3,:3]=turn(axis,bend)
  for chain in [[48,49,50,51],[52,53,54,55]]:
   for j,g in enumerate(chain):n[g,:3,:3]=turn(0,cloth*(j+1)/4)
  yield name,matrices(n)

def skin(p,w,m):
 pg=p[:,[0,2,1]]*[1,1,-1];out=np.zeros_like(pg)
 for g in np.flatnonzero(w.sum(0)):
  ids=np.flatnonzero(w[:,g]);out[ids]+=(pg[ids]@m[g,:3,:3].T+m[g,:3,3])*w[ids,g,None]
 return out[:,[0,2,1]]*[1,-1,1]

def mesh_arrays(o):
 p=np.array([v.co[:] for v in o.data.vertices]);w=np.zeros((len(p),529))
 for v in o.data.vertices:
  for g in v.groups:w[v.index,g.group]=g.weight
 return p,w
