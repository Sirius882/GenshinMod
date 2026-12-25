"""Build native LightMap R/B controls. Does not change diffuse, shadow G or ID A."""
from pathlib import Path
import json
import subprocess

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
WORK = ROOT / 'work/LumineDeniaRed'
SOURCE = ROOT / 'Models/deniaRed'
SIZE = 1024


def image(path, mode):
    return np.asarray(Image.open(path).convert(mode).resize((SIZE, SIZE), Image.Resampling.LANCZOS), dtype=np.float32) / 255


def ramp(x, lo, hi):
    t = np.clip((x - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def build(name):
    suffix = 'DH' if name == 'Bangs01' else 'D'
    rgb = image(SOURCE / f'TEX/T_R2T1DaniyaMd10011{name}_{suffix}.png', 'RGB')
    r, g, b = np.moveaxis(rgb, -1, 0)
    luminance = rgb @ np.array([.2126, .7152, .0722])
    masks = {}
    if name in ('Hair01', 'Bangs01'):
        hint = image(SOURCE / f'AONMPB/T_R2T1DaniyaMd10011{name}_Hi.png', 'RGB').max(axis=2)
        # Source highlight artwork only modulates native light-dependent specular.
        strength = 36 + 60 * hint
        width = 48 + 40 * hint
        masks['source_hair_highlight'] = hint
    else:
        saturation = (rgb.max(axis=2) - rgb.min(axis=2)) / np.maximum(rgb.max(axis=2), .001)
        gold = ramp(r - b, .065, .20) * ramp(g - b, .025, .11) * ramp(luminance, .24, .48)
        # Mixed Up01 contains skin and leather: keep its base response very weak.
        strength = np.full((SIZE, SIZE), 4 if name == 'Up01' else 16, dtype=np.float32)
        width = np.full((SIZE, SIZE), 16 if name == 'Up01' else 28, dtype=np.float32)
        if name != 'Up01':
            satin = ramp(luminance, .55, .80) * (1 - ramp(saturation, .12, .30))
            strength += 20 * satin
            width += 20 * satin
            masks['pale_satin'] = satin
            gem = ramp(b - r, .12, .30) * ramp(g - r, .04, .18) * ramp(g, .45, .70)
            strength = strength * (1 - gem) + 160 * gem
            width = width * (1 - gem) + 120 * gem
            masks['cyan_gem_candidate'] = gem
        strength = strength * (1 - gold) + 192 * gold
        width = width * (1 - gold) + 160 * gold
        masks['warm_trim_candidate'] = gold
    rgba = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
    rgba[:, :, 0] = np.rint(strength).astype(np.uint8)
    rgba[:, :, 1] = 128
    rgba[:, :, 2] = np.rint(width).astype(np.uint8)
    assert np.all(rgba[:, :, 1] == 128) and np.all(rgba[:, :, 3] == 0)
    # Never activate the metallic branch, which also changes native diffuse shading.
    assert rgba[:, :, 0].max() < .9 * 255
    return rgba, {k: {'mean': float(v.mean()), 'coverage_above_half': float((v > .5).mean())} for k, v in masks.items()}


def main():
    stats = {}
    for name in ['Cloth', 'Down01', 'Up01', 'Hair01', 'Bangs01']:
        rgba, masks = build(name)
        path = WORK / f'Textures/LightMapSpec{name}.png'
        Image.fromarray(rgba).save(path)
        # Linear, uncompressed material data preserves G/A exactly in every mip.
        subprocess.run([str(ROOT/'tools/DirectXTex/texconv.exe'), '-nologo', '-y', '-sepalpha', '-f', 'R8G8B8A8_UNORM',
                        '-o', str(WORK/'Mod/Textures'), str(path)], check=True)
        stats[name] = {'r_range': [int(rgba[:,:,0].min()), int(rgba[:,:,0].max())],
                       'b_range': [int(rgba[:,:,2].min()), int(rgba[:,:,2].max())], 'masks': masks}
    print(json.dumps(stats, indent=2))


if __name__ == '__main__':
    main()
