"""Apply temporary posed coordinates to Lily editor meshes solely for a preview."""
import bpy,runpy,numpy as np
from pathlib import Path
E=runpy.run_path(str(Path(__file__).with_name("editor.py")))
def preview(name,angle=0,z=.89,span=1.89,width=630,height=850):
    base={}
    with np.load(E['TMP']/(name+'.npz')) as data:
        try:
            for o in bpy.context.scene.objects:
                if 'palette' not in o:continue
                v=o.data.vertices
                k=o['first_vertex']
                base[o]=np.empty(len(v)*3,'f')
                v.foreach_get('co',base[o])
                v.foreach_set('co',np.ascontiguousarray(E['coords'](data[o['palette']][k:k+len(v)]).ravel(),np.float32))
                o.data.update()
            E['render']('posed_'+name,angle,z,span,width,height)
        finally:
            for o,points in base.items():
                o.data.vertices.foreach_set('co',points)
                o.data.update()
            E['camera']()
            bpy.context.scene.render.filepath='//Preview.png'
