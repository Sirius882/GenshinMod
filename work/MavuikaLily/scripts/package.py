"""Generate only Lily-local GIMI overrides. The installed MavuikaMod supplies draw identities."""
from pathlib import Path
import json,subprocess
from PIL import Image
from check_package import TARGETS, main as verify
WORK=Path(__file__).resolve().parents[1]
ROOT=WORK.parents[1]
MOD=WORK/'Mod'
TMP=ROOT/'temp/MavuikaLily/utility'
TMP.mkdir(parents=True,exist_ok=True)
rows=json.loads((WORK/'Binding.json').read_text(encoding='utf8'))['materials']
assert all(r['part']=='Body' for r in rows), 'Rebuild the combined Body streams before packaging'
assert {'Locks','Veil'} <= {r['name'] for r in rows if r['section']=='Body'}
tex=json.loads((WORK/'Textures.json').read_text(encoding='utf8'))['materials']
for name,rgba in {'FlatNormal':(128,102,128,118),'Skin':(1,128,0,255),'Cloth':(12,128,16,0),
                  'Metal':(156,128,104,0),'Hair':(28,128,38,0),'Eye':(0,128,0,126)}.items():
    path=TMP/(name+'.png')
    Image.new('RGBA',(16,16),rgba).save(path)
    subprocess.run([ROOT/'tools/DirectXTex/texconv.exe','-nologo','-y','-sepalpha','--ignore-srgb',
                    '-f','R8G8B8A8_UNORM','-o',MOD/'Textures',path],check=True,stdout=subprocess.DEVNULL)
    assert Image.open(MOD/'Textures'/(name+'.dds')).getpixel((0,0))==rgba
SLOTS=[*range(10),11,69,70,71,74,79]
lines=['; Mavuika -> Lily / local candidate 0.1.1 / see project README for credits',
       'namespace = MavuikaLily']
def block(key,*cmd):
    lines.extend(['','['+key+']',*cmd])
def target(label,h,*args):block('TextureOverrideLily'+label,'hash = '+h,*args)
def resource(label,*args):block('ResourceLily'+label,*args)
def draw(row):return f'drawindexed = {row["count"]}, {row["first"]}, 0'
def custom(label,*args):block('CustomShaderLily'+label,*args)
def command(label,*args):block('CommandListLily'+label,*args)

# ORFix assigns 037730.1 to both this FX shader and ordinary reflections.
# Preserve that filter exactly. Mark only the matching draw, make no global skip.
block('Constants','global $lily_outline_fx = 0')
block('ShaderOverrideLilyMavuikaFX','hash = 886b5d38f494fda4','allow_duplicate_hash = true',
      'filter_index = 037730.1','pre $lily_outline_fx = 1','post $lily_outline_fx = 0')
for part,(_,hp,hb,ht,hl,hi,sections) in TARGETS.items():
    n=sum(r['vertices'] for r in rows if r['part']==part)
    target(part+'Position',hp,'vb0 = ResourceLily'+part+'Position')
    target(part+'Texcoord',ht,'vb1 = ResourceLily'+part+'Texcoord')
    target('BodyBlend',hb,'handling = skip','vb1 = ResourceLilyBodyFallback',
            'if vs == 12345564',
            '    ResourceLilyBones = ref vs-t0',
            '    if ResourceLilyBones !== null',
            '        ResourceLilyPrevCS = ref cs-t0','        ResourceLilyPrevUAV = ref cs-u0',
            '        run = CustomShaderLilySkirt',
            '        cs-t0 = ref ResourceLilyPrevCS','        cs-u0 = ref ResourceLilyPrevUAV',
            '        vs-t0 = ref ResourceLilyPanelBones','        vb1 = ResourceLilyBodyBlend',
            '    endif','endif',f'draw = {n}, 0',
            'if vs == 12345564','    if ResourceLilyBones !== null','        vs-t0 = ref ResourceLilyBones','    endif','endif')
    target(part+'VertexLimitRaise',hl,f'override_vertex_count = {n}','override_byte_stride = 40')
    target(part+'IB',hi,'handling = skip')
    for first,label in sections.items():
        target(part+label,hi,f'match_first_index = {first}',
               'if vs != 037730.3 && $lily_outline_fx == 0',f'ib = ResourceLily{part}{label}IB',
               'run = CommandListLilySave')
        for row in rows:
            if row['part']!=part or row['section']!=label:continue
            m=row['id'];name=row['name'];t=tex[str(m)]
            light='Skin' if m in (9,15) else 'Eye' if m<9 else 'Hair' if m in (21,23) else 'Metal' if m in (19,25,28) else 'Cloth'
            lines.extend([f'; {name} / PMX {m}','run = CommandListLilyReset',
                         'ps-t0 = ResourceLilyFlatNormal','ps-t1 = ResourceLily'+Path(t['diffuse']).stem,'ps-t2 = ResourceLily'+light])
            lines.append('ps-t6 = null' if label=='Dress' else 'ps-t8 = null')
            lines.append('run = CommandListLilyShade')
            if t['mask']:
                lines.append('if vs != 037730.0')
                if m==16:
                    lines.extend(['ps-t79 = ResourceLilyMask16','run = CustomShaderLilyStar','ps-t79 = null'])
                else:
                    lines.extend(['ps-t79 = ResourceLily'+Path(t['mask']).stem,'if o4 == 1334.76',
                       'run = CommandListLily'+name+'Smooth','else','run = CustomShaderLily'+name,'endif','ps-t79 = null'])
                lines.append('endif')
            else:
                # Use native culling for the expanded outline hull and double-sided material passes.
                lines.extend(['if vs == 037730.0',draw(row),'else','run = CustomShaderLily'+name,'endif'])
        lines.extend(['run = CommandListLilyRestore','endif'])
target('HelmetOff','8f86c652','handling = skip')
target('HairOff','f6c93dd3','handling = skip')
target('Hair2Off','5bee95b2','handling = skip')
# Mavuika Hair2 IB changed from 5bee95b2 to 59eb991a in 5.4; skip both until verified in game.
target('Hair2V54Off','59eb991a','handling = skip')
# Mavuika skill long flaming back hair (FrameAnalysis 000369: ib=b7d843db, ps-t3=8b904bb1).
# Skipping b7d843db alone left the visible flaming hair rendered in game; skipping 8b904bb1 hid it.
target('HairFlameOff','b7d843db','handling = skip')
target('HairFlameTexOff','8b904bb1','handling = skip')
target('FaceCapture','3a7e93c8','match_priority = -2','ResourceLilyOriginalFace = ref this')
target('FaceHide','3a7e93c8','match_priority = 2','this = ref ResourceLilyOriginalFace','handling = skip')
resource('OriginalFace')
command('Save',*[f'ResourceLilyT{n} = ref ps-t{n}' for n in SLOTS])
command('Restore',r'run = CommandList\TexFx\ClearInstanceValues',*[f'ps-t{n} = ref ResourceLilyT{n}' for n in SLOTS])
command('Reset','run = CommandListLilyRestore',*[f'ps-t{n} = null' for n in SLOTS if n>=69])
command('Shade',r'run = CommandList\global\ORFix\ORFix','if vs == 037730.2','    if ps == 037740',
    '        ps-t9 = null','    else','        ps-t7 = null','    endif',
    'elif vs == 037730.4','    ps-t8 = null','elif vs == 037730.6','    ps-t5 = null','endif')
for n in SLOTS:resource(f'T{n}')
custom('Skirt','cs = Skirt.hlsl','cs-t0 = ref ResourceLilyBones','cs-u0 = ResourceLilyPanelBones','dispatch = 2, 1, 1','cs-u0 = null','cs-t0 = null')
for label in ['Bones','PrevCS','PrevUAV']:resource(label)
resource('PanelBones','type = RWBuffer','format = R32G32B32A32_FLOAT','array = 276')
for part,(_,hp,hb,ht,hl,hi,sections) in TARGETS.items():
    for suffix,stride in [('Position',40),('Texcoord',12),('Blend',32),('Fallback',32)]:
        resource(part+suffix,'type = Buffer','stride = '+str(stride),'filename = '+part+suffix+'.buf')
    for label in sections.values():
        resource(part+label+'IB','type = Buffer','format = DXGI_FORMAT_R32_UINT','filename = '+part+label+'.ib')
for filename in sorted((MOD/'Textures').glob('*.dds')):resource(filename.stem,'filename = Textures/'+filename.name)
for row in rows:
    name=row['name']
    custom(name,'cull = none',draw(row))
    if row['id'] not in [28,29]:continue
    fx='Glass' if row['id']==28 else 'Gauze'
    opacity='0.4' if fx=='Glass' else '0.921568627'
    custom(name+'Layer','cull = none','blend = disable','blend[2] = ADD BLEND_FACTOR INV_BLEND_FACTOR',
           'alpha[2] = ADD ONE ZERO',*[f'blend_factor[{i}] = {opacity}' for i in range(4)],'alpha_to_coverage = 0',draw(row))
    command(name+'Smooth',r'run = CommandList\TexFx\BackupOutputs','ResourceLilyOriginal1 = ref o1',
            'ResourceLilyBackground1 = copy o1','ResourceLilyBackgroundClass = copy o3','ResourceLilyLayer1 = copy_desc o1',
            'clear = ResourceLilyLayer1 0 0 0 -1','o1 = ref ResourceLilyLayer1','run = CustomShaderLily'+name+'Layer',
            'ResourceLilyFrontClass = ref o3',*[f'ResourceLilyT{k} = ref ps-t{k}' for k in range(75,79)],
            'run = BuiltInCommandListUnbindAllRenderTargets','o0 = ref ResourceLilyOriginal1',
            'ps-t75 = ResourceLilyLayer1','ps-t76 = ResourceLilyBackground1','ps-t77 = ResourceLilyBackgroundClass',
            'ps-t78 = ResourceLilyFrontClass','run = CustomShaderLily'+fx+'Composite',
            *[f'ps-t{k} = ref ResourceLilyT{k}' for k in range(75,79)],
            'run = BuiltInCommandListUnbindAllRenderTargets',r'run = CommandList\TexFx\RestoreOutputs')
for fx in ['Glass','Gauze']:
    custom(fx+'Composite',f'vs = {fx}.hlsl',f'ps = {fx}.hlsl','hs = null','ds = null','gs = null','cs = null',
           'blend = disable','alpha_to_coverage = 0','depth_enable = false','depth_write_mask = ZERO',
           'stencil_enable = false','scissor_enable = false','cull = none','topology = TRIANGLE_LIST','draw = 3, 0')
resource('Layer1','format = R16G16B16A16_FLOAT','bind_flags = render_target shader_resource')
resource('BackgroundClass','format = R8_UNORM')
for label in ['FrontClass','Original1','Background1',*[f'T{k}' for k in range(75,79)]]:resource(label)
# Apply our own mask only during the 4 selected native color draws. t71 / t74 belong to other projects.
lines.append(r"""
[ShaderRegexLilyGauze]
shader_model = ps_5_0
temps = lily_dim lily_mask

[ShaderRegexLilyGauze.Pattern]
(?s)(?<lily_prefix>dcl_output\ho0\.xyzw\ndcl_output\ho1\.xyzw\ndcl_output\ho2\.xyzw\ndcl_output\ho3\.x\ndcl_output\ho4\.x\ndcl_output\ho5\.x\n.*?)
(?<lily_sample>sample_(?:b_)?(?:aoffimmi_)?indexable(?:\(\d,\d,\d\))?\(texture2d\)\(float,float,float,float\)\h+r\d+\.[xyzw]{1,4},\h+(?<lily_uv>[rv]\d+\.[xyzw]{4}),\h+t[012]\.[xyzw]{4},\h+(?<lily_sampler>s\d+)(?:,\h+(?:cb\d+\[\d+\]|r\d+)\.[xyzw]{1,4})?\n)

[ShaderRegexLilyGauze.InsertDeclarations]
dcl_resource_texture2d (float,float,float,float) t79

[ShaderRegexLilyGauze.Pattern.Replace]
${lily_prefix}${lily_sample}
resinfo_indexable(texture2d)(float,float,float,float) ${lily_dim}.xyzw, l(0), t79.xyzw\n
if_nz ${lily_dim}.x\n
    sample_indexable(texture2d)(float,float,float,float) ${lily_mask}.xyzw, ${lily_uv}, t79.xyzw, ${lily_sampler}\n
    ge ${lily_mask}.x, ${lily_mask}.x, l(0.995)\n
    discard_nz ${lily_mask}.x\n
endif\n
""")
(MOD/'MavuikaLily.ini').write_text('\n'.join(lines),encoding='ascii')
verify()
