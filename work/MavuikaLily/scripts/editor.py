"""Run in a dedicated Blender scene (via MCP) after bind.py. Reads the exported streams."""
from pathlib import Path
import bpy, math, json, numpy as np
from mathutils import Vector

WORK=Path(__file__).resolve().parents[1]
MOD=WORK/'Mod'
TMP=WORK.parents[1]/'temp/MavuikaLily'
MODEL=WORK/'MavuikaLily.blend'
ROWS=json.loads((WORK/'Binding.json').read_text(encoding='utf8'))['materials']
TEX=json.loads((WORK/'Textures.json').read_text(encoding='utf8'))['materials']
def coords(x):return x[..., [0,2,1]]*[1,-1,1]
def material(mid):
    info=TEX[str(mid)]
    name='Lily '+info['png'][:-4]
    if name in bpy.data.materials:return bpy.data.materials[name]
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    tree=m.node_tree
    tree.nodes.clear()
    def add(kind,x,y):
        a=tree.nodes.new(kind);a.location=(x,y);return a
    image=add('ShaderNodeTexImage',-640,120)
    image.image=bpy.data.images.load(str(WORK/'Textures'/info['png']),check_existing=True)
    image.image.filepath='//Textures/'+info['png'] if bpy.data.filepath==str(MODEL) else str(WORK/'Textures'/info['png'])
    shader=add('ShaderNodeBsdfPrincipled',-100,110)
    shader.inputs['Roughness'].default_value=.86
    shader.inputs['Specular IOR Level'].default_value=.13
    shader.inputs['Emission Strength'].default_value=.53
    tree.links.new(image.outputs['Color'],shader.inputs['Base Color'])
    tree.links.new(image.outputs['Color'],shader.inputs['Emission Color'])
    if info['mask']:
        tree.links.new(image.outputs['Alpha'],shader.inputs['Alpha'])
        m.surface_render_method='DITHERED'
    out=add('ShaderNodeOutputMaterial',220,100)
    tree.links.new(shader.outputs[0],out.inputs[0])
    return m

def read(part):
    p=np.fromfile(MOD/(part+'Position.buf'),'<f4').reshape(-1,10)
    t=np.fromfile(MOD/(part+'Texcoord.buf'),'<f4').reshape(-1,3)
    b=np.fromfile(MOD/(part+'Blend.buf'),'<f4').reshape(-1,8)
    return p,t,b[:,4:].view('<u4'),b[:,:4]

def setup():
    assert not bpy.data.filepath or Path(bpy.data.filepath)==MODEL
    if not bpy.data.filepath:assert {a.name for a in bpy.data.objects}=={'Light','Camera','Cube'} or all(a.name in ('Key','Fill','Rim','Lily camera') or 'palette' in a for a in bpy.data.objects)
    scene=bpy.context.scene
    for obj in list(scene.objects):bpy.data.objects.remove(obj,do_unlink=True)
    for mat in list(bpy.data.materials):
        if mat.name.startswith('Lily '):bpy.data.materials.remove(mat)
    for part in dict.fromkeys(row['part'] for row in ROWS):
        p,t,i,w=read(part)
        maps=np.load(WORK/(part+'Map.npz'))
        for row in ROWS:
            if row['part']!=part:continue
            mid,k,count=row['id'],row['offset'],row['vertices']
            v=slice(k,k+count)
            ib=np.fromfile(MOD/(part+row['section']+'.ib'),'<u4')
            tri=ib[row['first']:row['first']+row['count']].astype(int).reshape(-1,3)-k
            assert tri.min()>=0 and tri.max()<count
            name=f'{part}_{mid:02}_{row["name"]}'
            mesh=bpy.data.meshes.new(name)
            mesh.from_pydata(coords(p[v,:3]).tolist(),[],tri.tolist())
            mesh.update()
            mesh.polygons.foreach_set('use_smooth',np.ones(len(tri),bool))
            uv=t[v,1:].copy();uv[:,1]=1-uv[:,1]
            mesh.uv_layers.new(name='TEXCOORD.xy').data.foreach_set('uv',np.ascontiguousarray(uv[tri].ravel(),np.float32))
            colors=mesh.color_attributes.new(name='COLOR',type='BYTE_COLOR',domain='POINT')
            colors.data.foreach_set('color_srgb',np.ascontiguousarray(t[v,:1].view('u1').ravel()/255,np.float32))
            mesh.attributes.new(name='PMX_SOURCE_VERTEX',type='INT',domain='POINT').data.foreach_set('value',maps['source'][v].astype(np.int32))
            mesh.normals_split_custom_set_from_vertices(coords(p[v,3:6]).tolist())
            obj=bpy.data.objects.new(name,mesh)
            scene.collection.objects.link(obj)
            mesh.materials.append(material(mid))
            obj['lily_section']=row['section'];obj['palette']=part;obj['first_vertex']=k;obj['pmx_material']=mid
            for group in range(92):
                vg=obj.vertex_groups.new(name=str(group))
                vid,col=np.where((i[v]==group)&(w[v]>0))
                if not len(vid):continue
                val=w[v][vid,col]
                one=val==1
                if one.any():vg.add(vid[one].tolist(),1.0,'REPLACE')
                for idx,value in zip(vid[~one].tolist(),val[~one].tolist()):vg.add([idx],value,'REPLACE')
    scene.world=bpy.data.worlds.new('Lily Preview')
    scene.world.use_nodes=True
    bg=next(n for n in scene.world.node_tree.nodes if n.type=='BACKGROUND')
    bg.inputs[0].default_value=(.21,.22,.29,1)
    bg.inputs[1].default_value=.72
    def light(name,pos,energy,r):
        data=bpy.data.lights.new(name,'AREA');data.energy=energy;data.size=r
        ob=bpy.data.objects.new(name,data);scene.collection.objects.link(ob);ob.location=pos
        ob.rotation_euler=(Vector((0,0,1.1))-ob.location).to_track_quat('-Z','Y').to_euler()
    light('Key',(-2,-3,4),115,4)
    light('Fill',(2,-2,2),42,3)
    light('Rim',(1,2,3),95,3)
    cam=bpy.data.cameras.new('Lily orthographic')
    ob=bpy.data.objects.new('Lily camera',cam);scene.collection.objects.link(ob)
    scene.camera=ob;cam.type='ORTHO'
    scene.render.engine='CYCLES';scene.cycles.samples=5;scene.cycles.max_bounces=2
    scene.cycles.transparent_max_bounces=12;scene.cycles.use_denoising=True
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.view_settings.view_transform='Standard'
    scene.view_settings.exposure=-.46
    scene.render.film_transparent=False
    for a in bpy.context.screen.areas:
        if a.type=='VIEW_3D':
            v=a.spaces.active;v.overlay.show_overlays=False
            v.shading.color_type='TEXTURE'
            v.region_3d.view_rotation=(.70710678,.70710678,0,0)
            v.region_3d.view_distance=1.63;v.region_3d.view_location=(0,0,.91);v.region_3d.view_perspective='ORTHO'
    camera(0)
    scene.render.filepath='//Preview.png'
    bpy.context.view_layer.update()
    print('Created',len(ROWS),'mesh objects')
def camera(degrees=0,z=.89,span=1.89,width=690,height=950):
    scene=bpy.context.scene;cam=scene.camera
    angle=math.radians(degrees)
    cam.location=(4*math.sin(angle),-4*math.cos(angle),z)
    cam.rotation_euler=(Vector((0,0,z))-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=span
    scene.render.resolution_x=width;scene.render.resolution_y=height
def render(name,*args):
    TMP.mkdir(parents=True,exist_ok=True)
    camera(*args)
    scene=bpy.context.scene
    scene.render.filepath=str(TMP/(name+'.png'))
    bpy.ops.render.render(write_still=True)
    print(name,'rendered')
def save():
    camera(0)
    bpy.context.scene.render.filepath='//Preview.png'
    old=bpy.context.preferences.filepaths.save_version
    try:
        bpy.context.preferences.filepaths.save_version=0
        _save_scene()
    finally:
        bpy.context.preferences.filepaths.save_version=old
def _save_scene():
    bpy.ops.wm.save_as_mainfile(filepath=str(MODEL),compress=True,relative_remap=True)
    for im in bpy.data.images:
        if im.source=='FILE' and im.filepath and 'Textures' in im.filepath:
            name=im.filepath.replace(chr(92),'/').split('/')[-1]
            assert (WORK/'Textures'/name).is_file(),name
            im.filepath='//Textures/'+name
    bpy.ops.wm.save_as_mainfile(filepath=str(MODEL),compress=True)
def verify():
    result=[]
    for part in dict.fromkeys(row['part'] for row in ROWS):
        p,t,i,w=read(part)
        used=0
        for row in ROWS:
            if row['part']!=part:continue
            mid,k,count=row['id'],row['offset'],row['vertices']
            ob=bpy.data.objects[f'{part}_{mid:02}_{row["name"]}'];mesh=ob.data
            src=mesh.attributes['PMX_SOURCE_VERTEX']
            assert len(src.data)==count
            v=slice(k,k+count)
            assert np.max(np.abs(np.array([a.co[:] for a in mesh.vertices])-coords(p[v,:3])))<1e-6
            ib=np.fromfile(MOD/(part+row['section']+'.ib'),'<u4')[row['first']:row['first']+row['count']].reshape(-1,3)
            assert np.array_equal(np.array([a.vertices[:] for a in mesh.polygons])+k,ib)
            uv=t[ib,1:].copy().reshape(-1,2);uv[:,1]=1-uv[:,1]
            assert np.allclose(uv,np.array([a.uv[:] for a in mesh.uv_layers[0].data]))
            expected=np.zeros((count,len(ob.vertex_groups)))
            np.add.at(expected,(np.arange(count)[:,None],i[v]),w[v])
            actual=np.zeros_like(expected)
            for a in mesh.vertices:
                for g in a.groups:actual[a.index,g.group]=g.weight
            assert np.max(abs(expected-actual))<1e-6
            used+=count
        assert used==len(p)
        result.append([part,used])
    for im in bpy.data.images:
        if im.source=='FILE' and im.filepath and 'Textures' in im.filepath:
            assert im.filepath.replace(chr(92),'/').startswith('//Textures/') and Path(bpy.path.abspath(im.filepath)).is_file() and min(im.size)>0
    (WORK/'EditorValidation.json').write_text(json.dumps(dict(reopened=True,palettes=result,meshes=len(ROWS),position_uv_index_weight_match=True,game_tested=False),indent=2)+'\n')
    print(result)
