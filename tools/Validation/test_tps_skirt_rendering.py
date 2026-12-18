"""GPU regression for TPS skirt culling and native RGBM transparency; uses Windows D3D11 WARP.

Run with the mod directory as the first argument. Disposable results go to project temp.
"""
import ctypes as C
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
MOD = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'work/LumineTPSMitaobin/Mod'
CACHE = ROOT / 'temp/LumineTPSMitaobin/render-regression'
CACHE.mkdir(parents=True, exist_ok=True)
P, U, I, F, Z = C.c_void_p, C.c_uint, C.c_int32, C.c_float, C.c_size_t


def method(obj, index, result, *args):
    return C.WINFUNCTYPE(result, P, *args)(C.cast(obj, C.POINTER(C.POINTER(P))).contents[index])


def check(hr, label):
    assert hr >= 0, (label, hex(hr & 0xffffffff))


def blob_data(blob):
    return C.string_at(method(blob, 3, P)(blob), method(blob, 4, Z)(blob))


class TexDesc(C.Structure):
    _fields_ = [(n, U) for n in ['Width', 'Height', 'MipLevels', 'ArraySize', 'Format', 'Count', 'Quality', 'Usage', 'BindFlags', 'CPUAccessFlags', 'MiscFlags']]


class Data(C.Structure):
    _fields_ = [('pSysMem', P), ('SysMemPitch', U), ('SysMemSlicePitch', U)]


class Mapped(C.Structure):
    _fields_ = [('pData', P), ('RowPitch', U), ('DepthPitch', U)]


class Viewport(C.Structure):
    _fields_ = [(n, F) for n in ['x', 'y', 'w', 'h', 'min', 'max']]


class Raster(C.Structure):
    _fields_ = [('FillMode', U), ('CullMode', U), ('FrontCounterClockwise', I), ('DepthBias', I), ('DepthBiasClamp', F), ('SlopeScaledDepthBias', F), ('DepthClipEnable', I), ('ScissorEnable', I), ('MultisampleEnable', I), ('AntialiasedLineEnable', I)]


class TargetBlend(C.Structure):
    _fields_ = [('enabled', I), ('src', U), ('dst', U), ('op', U), ('srca', U), ('dsta', U), ('opa', U), ('mask', C.c_ubyte)]


class BlendDesc(C.Structure):
    _fields_ = [('atoc', I), ('independent', I), ('targets', TargetBlend * 8)]


device, context, level = P(), P(), U()
create = C.WinDLL('d3d11.dll').D3D11CreateDevice
create.argtypes = [P, U, P, U, P, U, U, C.POINTER(P), C.POINTER(U), C.POINTER(P)]
create.restype = I
check(create(None, 5, None, 0, None, 0, 7, C.byref(device), C.byref(level), C.byref(context)), 'WARP device')
compiler = C.WinDLL('d3dcompiler_47.dll').D3DCompile
compiler.argtypes = [P, Z, C.c_char_p, P, P, C.c_char_p, C.c_char_p, U, U, C.POINTER(P), C.POINTER(P)]
compiler.restype = I


def shader(source, stage):
    code, error = P(), P()
    hr = compiler(source, len(source), b'TPS-skirt-test', None, None, b'main', stage.encode(), 0x800, 0, C.byref(code), C.byref(error))
    check(hr, blob_data(error).decode() if error else stage)
    bytecode = blob_data(code)
    result = P()
    check(method(device, 12 if stage == 'vs_5_0' else 15, I, P, Z, P, C.POINTER(P))(device, bytecode, len(bytecode), None, C.byref(result)), 'Shader creation')
    return result


SIZE = 32


def texture(fmt=2, rgba=None, staging=False):
    desc = TexDesc(SIZE, SIZE, 1, 1, fmt, 1, 0, 3 if staging else 0, 0 if staging else 40, 0x20000 if staging else 0, 0)
    result = P()
    if rgba is None:
        initial = None
    else:
        pixel = bytes([round(rgba[0] * 255)]) if fmt == 61 else struct.pack('<4e' if fmt == 10 else '<4f', *rgba)
        width = len(pixel)
        memory = C.create_string_buffer(pixel * SIZE * SIZE)
        data = Data(C.cast(memory, P), SIZE * width, SIZE * SIZE * width)
        initial = C.byref(data)
    check(method(device, 5, I, C.POINTER(TexDesc), C.POINTER(Data), C.POINTER(P))(device, C.byref(desc), initial, C.byref(result)), 'Texture')
    return result


def view(resource, index):
    result = P()
    check(method(device, index, I, P, P, C.POINTER(P))(device, resource, None, C.byref(result)), 'View')
    return result


def encode(color):
    peak = max(color)
    return tuple(c / max(1, peak) for c in color) + (math.sqrt(min(1, peak * .05)),)


def decode(packed):
    return tuple(c * max(1, 20 * packed[3] ** 2) for c in packed[:3])


ini = (MOD / 'LumineTPSMitaobin.ini').read_text(encoding='utf-8-sig')
block = re.search(r'^\[CustomShaderMitaobinSkirtSmooth\]\n(.*?)(?=^\[)', ini, re.M | re.S)[1]
assert re.search(r'^cull\s*=\s*none\s*$', block, re.M)
opacity = float(re.search(r'^blend_factor\[0\]\s*=\s*([\d.]+)', block, re.M)[1])
assert all(float(re.search(r'^blend_factor\[' + str(c) + r'\]\s*=\s*([\d.]+)', block, re.M)[1]) == opacity for c in range(4))
composite = (MOD / 'SkirtComposite.hlsl').read_bytes()
assert float(re.search(rb'^#define SKIRT_OPACITY ([\d.]+)', composite, re.M)[1]) == opacity == .7
assert 'if vs != 037730.0 && vs != 037730.3' in ini
commands = ini.split('[CommandListMitaobinSkirtSmooth]')[1].split('[CustomShaderMitaobinSkirtComposite]')[0]
assert commands.index('ResourceMitaobinSkirtBackgroundClass = copy o3') < commands.index('run = CustomShaderMitaobinSkirtSmooth') < commands.index('ResourceMitaobinSkirtFrontClass = ref o3') < commands.index('run = BuiltInCommandListUnbindAllRenderTargets')
for slot, resource in [(77, 'BackgroundClass'), (78, 'FrontClass')]:
    save = commands.index(f'ResourceMitaobinSkirtPreviousT{slot} = ref ps-t{slot}')
    bind = commands.index(f'ps-t{slot} = ResourceMitaobinSkirt{resource}')
    restore = commands.index(f'ps-t{slot} = ref ResourceMitaobinSkirtPreviousT{slot}')
    assert save < bind < commands.index('run = CustomShaderMitaobinSkirtComposite') < restore
vertex_source = b'void main(uint id:SV_VertexID,out float4 p:SV_Position){float2 uv=float2((id<<1)&2,id&2); p=float4(uv*2-1,0,1); FLIP }'
vertices = [shader(vertex_source.replace(b'FLIP', b''), 'vs_5_0'), shader(vertex_source.replace(b'FLIP', b'p.x=-p.x;'), 'vs_5_0')]
composite_vs = shader(b'#define VERTEX_SHADER\n' + composite, 'vs_5_0')
composite_ps = shader(b'#define PIXEL_SHADER\n' + composite, 'ps_5_0')
rasters = {}
for cull in [1, 3]:
    state = P()
    rd = Raster(3, cull, 0, 0, 0, 0, 1, 0, 0, 0)
    check(method(device, 22, I, C.POINTER(Raster), C.POINTER(P))(device, C.byref(rd), C.byref(state)), 'Raster state')
    rasters[cull] = state
bd = BlendDesc()
bd.independent = 1
for i in range(8):
    bd.targets[i] = TargetBlend(0, 2, 1, 1, 2, 1, 1, 15)
bd.targets[2] = TargetBlend(1, 14, 15, 1, 2, 1, 1, 15)
blend = P()
check(method(device, 20, I, C.POINTER(BlendDesc), C.POINTER(P))(device, C.byref(bd), C.byref(blend)), 'Blend state')
readback = texture(staging=True)
viewport = Viewport(0, 0, SIZE, SIZE, 0, 1)
method(context, 44, None, U, C.POINTER(Viewport))(context, 1, C.byref(viewport))
method(context, 24, None, U)(context, 4)


def draw(vs, ps, cull, rtvs, blend_state=None):
    method(context, 43, None, P)(context, rasters[cull])
    method(context, 35, None, P, C.POINTER(F), U)(context, blend_state, (F * 4)(*([opacity] * 4)), 0xffffffff)
    method(context, 33, None, U, C.POINTER(P), P)(context, len(rtvs), (P * len(rtvs))(*rtvs), None)
    method(context, 11, None, P, P, U)(context, vs, None, 0)
    method(context, 9, None, P, P, U)(context, ps, None, 0)
    method(context, 13, None, U, U)(context, 3, 0)
    method(context, 33, None, U, C.POINTER(P), P)(context, 0, None, None)


def pixels(tex, fmt=2):
    staging = readback if fmt == 2 else texture(fmt=fmt, staging=True)
    width = 16 if fmt == 2 else 8
    method(context, 47, None, P, P)(context, staging, tex)
    mapped = Mapped()
    check(method(context, 14, I, P, U, U, U, C.POINTER(Mapped))(context, staging, 0, 1, 0, C.byref(mapped)), 'Readback')
    data = b''.join(C.string_at(mapped.pData + y * mapped.RowPitch, SIZE * width) for y in range(SIZE))
    method(context, 15, None, P, U)(context, staging, 0)
    assert data == data[:width] * SIZE * SIZE, 'Unexpected coverage pattern'
    return struct.unpack_from('<4f' if fmt == 2 else '<4e', data)


def render(front, background, winding, cull, *, scene_alpha=None, back_class=4):
    targets = [texture(rgba=(.08, .12, .16, .9)) for _ in range(6)]
    bg = texture(rgba=encode(background) if scene_alpha is None else (*background, scene_alpha))
    bg_class = texture(61, (back_class / 255,))
    front_class = texture(61)
    layer = texture(10)
    rtvs = [view(t, 9) for t in targets]
    layer_rtv = view(layer, 9)
    method(context, 50, None, P, C.POINTER(F))(context, layer_rtv, (F * 4)(0, 0, 0, -1))
    packed = ','.join(f'{x:.9f}' for x in encode(front))
    source = ('void main(out float4 a:SV_Target0,out float4 b:SV_Target1,out float4 c:SV_Target2,out float d:SV_Target3,out float e:SV_Target4,out float f:SV_Target5){'
              'a=float4(.3,.4,.8,.6);b=float4(' + packed + ');c=float4(.9,.4,.2,.37);d=4.0/255.0;e=.1;f=.3;}').encode()
    native_ps = shader(source, 'ps_5_0')
    draw(vertices[winding], native_ps, cull, [rtvs[0], layer_rtv, rtvs[2], view(front_class, 9)] + rtvs[4:], blend)
    method(context, 8, None, U, U, C.POINTER(P))(context, 75, 4, (P * 4)(view(layer, 7), view(bg, 7), view(bg_class, 7), view(front_class, 7)))
    draw(composite_vs, composite_ps, 1, [rtvs[1]])
    method(context, 8, None, U, U, C.POINTER(P))(context, 75, 4, (P * 4)())
    return [pixels(t) for t in targets], pixels(layer, 10)


cases = []
for fg, bg in [((.8, .25, .4), (.1, .2, .3)), ((1, .1, .1), (.02, .03, 20)), ((20, 2, .05), (.01, .01, .01))]:
    for winding in [0, 1]:
        got, packed = render(fg, bg, winding, 1)
        # Use the actual FLOAT16 capture; GPU conversion can round differently from Python.
        expected = tuple(a * opacity + b * (1 - opacity) for a, b in zip(decode(packed), bg))
        actual = decode(got[1])
        assert all(abs(a - b) < 3e-5 for a, b in zip(actual, expected)), (winding, actual, expected)
        assert all(abs(a - b) < 2e-6 for a, b in zip(got[0], (.3, .4, .8, .6)))
        assert all(abs(a - b) < 2e-6 for a, b in zip(got[2], (.9 * .7 + .08 * .3, .4 * .7 + .12 * .3, .2 * .7 + .16 * .3, .37)))
        cases.append(dict(winding=winding,foreground=fg,background=bg,decoded=actual,expected=expected))
scene_cases = []
for bg, tag in [((1., 1., 1.), 0), ((.6, .7, 1.), 2), ((.24, .3, .45), 4)]:
    for winding in [0, 1]:
        for alpha in [0., .5, 1.]:
            got, packed = render((.65, .22, .34), bg, winding, 1, scene_alpha=alpha, back_class=tag)
            actual = decode(got[1])
            expected = tuple(.7 * a + .3 * b for a, b in zip(decode(packed), bg))
            assert max(abs(a-b) for a, b in zip(actual, expected)) < 3e-5, (actual, expected)
            legacy = tuple(.7 * a + .3 * b for a, b in zip(decode(packed), decode((*bg, alpha))))
            if tag == 0 and alpha == 1.:
                assert min(legacy) > 6 and max(actual) < 1, 'White scene regression'
            scene_cases.append(dict(tag=tag, alpha=alpha, winding=winding, decoded=actual, legacy=legacy))
old = [render((.8, .25, .4), (.1, .2, .3), winding, 3) for winding in [0, 1]]
assert sum(all(abs(a - b) < 2e-6 for a, b in zip(result[0][0], (.08, .12, .16, .9))) for result in old) == 1, 'Old back-face culling regression not reproduced'
assert all(abs(a-b) < 2e-6 for a, b in zip(next(outputs[1] for outputs, layer in old if layer[3] < 0), (.08, .12, .16, .9)))
report = dict(D3D11_WARP=True,actual_composite_shader_sha256=hashlib.sha256(composite).hexdigest(),opacity=opacity,
              both_windings_HDR_cases=cases,scene_cases=scene_cases,old_one_sided_color_missing_reproduced=True,
              native_normals_and_material_metadata_preserved=True,continuous_pixels_no_dither=True,
              limits='Synthetic native MRT fixture, no game shader execution or real depth/stencil/outline identification. Game underside appearance remains unverified.')
(CACHE / 'result.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print(f'PASS: {len(cases)} HDR and {len(scene_cases)} scene cases, both windings, uncovered pixels and 70/30 blend.')
