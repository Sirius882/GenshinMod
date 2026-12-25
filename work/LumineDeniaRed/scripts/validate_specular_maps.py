"""Offline material-data invariants, not a claim of in-game HDR acceptance."""
from pathlib import Path
import hashlib
import json
import re
import struct
import subprocess

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
WORK = ROOT/'work/LumineDeniaRed'
MOD = WORK/'Mod'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check():
    maps = {}
    for path in sorted((MOD/'Textures').glob('LightMapSpec*.dds')):
        raw = path.read_bytes()
        assert raw[:4] == b'DDS '
        h, w = struct.unpack_from('<II', raw, 12)
        mips = struct.unpack_from('<I', raw, 28)[0]
        assert (w, h, mips) == (1024, 1024, 11)
        # Legacy RGBA8 or DX10 RGBA8_UNORM, never an sRGB material-data view.
        if raw[84:88] == b'DX10':
            assert struct.unpack_from('<I', raw, 128)[0] == 28
            offset = 148
        else:
            assert struct.unpack_from('<5I', raw, 88) == (32, 255, 65280, 16711680, 4278190080)
            offset = 128
        levels = []
        for level in range(mips):
            data = np.frombuffer(raw[offset:offset+w*h*4], np.uint8).reshape(h, w, 4)
            assert (data[:,:,1] == 128).all(), (path, level, 'shadow G')
            assert (data[:,:,3] == 0).all(), (path, level, 'material ID A')
            assert data[:,:,0].max() < .9*255, (path, level, 'metal branch')
            assert data[:,:,0].max() > 0 and data[:,:,2].max() > 0
            if level == 0:
                assert np.array_equal(data, np.array(Image.open(WORK/'Textures'/path.with_suffix('.png').name)))
            levels.append({'size':[w,h], 'r':[int(data[:,:,0].min()),int(data[:,:,0].max())],
                           'b':[int(data[:,:,2].min()),int(data[:,:,2].max())]})
            offset += w*h*4
            w, h = max(1,w//2), max(1,h//2)
        assert offset == len(raw)
        maps[path.name] = {'sha256':sha(path), 'mips':levels}
    assert len(maps) == 5
    old = subprocess.check_output(['git','show','e13e8ff:work/LumineDeniaRed/Mod/LumineDeniaRed.ini'],cwd=ROOT).decode('utf-8').replace('\r\n','\n')
    new = (MOD/'LumineDeniaRed.ini').read_text(encoding='utf-8')
    expected = old
    mapping = {0:'Bangs01',1:'Cloth',2:'Down01',6:'Hair01',7:'Up01'}
    for n,name in mapping.items():
        expected = re.sub(r'(ps-t0 = ResourceDeniaDiffuse'+str(n)+r'\n)ps-t1 = ResourceDeniaLightMap\w+',
                          r'\1ps-t1 = ResourceDeniaLightMapSpec'+name,expected)
    suffix = ''.join('\n[ResourceDeniaLightMapSpec'+name+']\nfilename = Textures/LightMapSpec'+name+'.dds\n' for name in mapping.values())
    assert new.split('\n',1)[1] == (expected+suffix).split('\n',1)[1]
    sections = re.findall(r'^\[([^]]+)\]',new,re.M)
    assert len(sections) == len(set(sections))
    for name in re.findall(r'^filename = (.+)$',new,re.M):
        assert (MOD/name).is_file(),name
    # Every previously shipped binary/texture/shader remains byte-exact.
    baseline = json.loads(subprocess.check_output(['git','show','e13e8ff:work/LumineDeniaRed/Deployment.json'],cwd=ROOT))
    for f in baseline['files']:
        if f['path'].endswith(('.dds','.buf','.ib','.hlsl')):
            assert sha(MOD/f['path']) == f['sha256'], f['path']
    # Published nonmetal-specular formula sanity check; no arbitrary luminance gain.
    ndoth = np.linspace(0,1,1001)
    old_spec = ((1.03-0) < ndoth**16)*0
    new_spec = ((1.03-160/255) < ndoth**16)*(192/255)
    assert not old_spec.any() and new_spec.max() > 0 and not new_spec[:900].any()
    return {'status':'offline_pass_game_pending','maps':maps,
            'checks':['all_mip_shadow_G_and_ID_A_exact','no_metal_diffuse_branch','source_png_matches_dds',
                      'original_diffuse_geometry_skinning_shader_assets_exact','only_LightMap_bindings_changed',
                      'v023_routing_and_v024_fur_condition_preserved','specular_formula_sanity_only'],
            'runtime_verified':False}


if __name__ == '__main__':
    report = check()
    print(json.dumps(report,indent=2))
