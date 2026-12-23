"""Build and check Lily's editor PNGs and GIMI diffuse/TexFx DDS textures.

Run with Python + NumPy + Pillow, optionally --check to verify existing assets.
The bundled PMX reader and DirectXTex are used without starting Blender.
"""
import argparse
import hashlib
import json
from pathlib import Path
import runpy
import struct
import subprocess

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageOps


WORK = Path(__file__).resolve().parents[1]
ROOT = WORK.parents[1]
SOURCE = ROOT / "Models/Lily/Lily.pmx"
READER = ROOT / "tools/MMD/mmd_tools-4.5.14/core/pmx/__init__.py"
TEXCONV = ROOT / "tools/DirectXTex/texconv.exe"
PNG = WORK / "Textures"
DDS = WORK / "Mod/Textures"
TEMP = ROOT / "temp/MavuikaLily/tex"
REPORT = WORK / "Textures.json"

# The PMX overlays use the base triangles and UVs verbatim. Materials 30..33
# are expression cards used by morphs, outside the neutral static face.
HIGHLIGHTS = {1: 2, 21: 22, 23: 24}
EXPRESSION_CARDS = (30, 31, 32, 33)
MASKED = {16, 28, 29}


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_rgba(path):
    with Image.open(path) as image:
        return image.convert("RGBA")


def inputs():
    model = runpy.run_path(str(READER))["load"](str(SOURCE))
    require(len(model.materials) == 34, "Unexpected Lily material table")
    faces = np.split(np.asarray(model.faces), np.cumsum(
        [m.vertex_count // 3 for m in model.materials[:-1]]))
    uv = np.asarray([v.uv for v in model.vertices])
    xyz = np.asarray([v.co for v in model.vertices])
    paths = [Path(model.textures[m.texture].path) for m in model.materials]
    materials = {i: m.name for i, m in enumerate(model.materials)
                 if i not in HIGHLIGHTS.values() and i not in EXPRESSION_CARDS}
    overlays = {}
    for base, overlay in HIGHLIGHTS.items():
        for data in (xyz, uv):
            require(np.array_equal(data[faces[base]], data[faces[overlay]]),
                    f"Overlay {overlay} no longer matches material {base}")
        overlays[paths[base]] = paths[overlay]
        # The eyes, whites and glints share one atlas. Baking the iris layer
        # into it must leave both other materials' UV regions unchanged.
        for other in materials:
            if other == base or paths[other] != paths[base]:
                continue
            alpha = read_rgba(paths[overlay]).getchannel("A")
            coverage = Image.new("L", alpha.size)
            draw = ImageDraw.Draw(coverage)
            for tri in uv[faces[other]] * alpha.size:
                draw.polygon([tuple(point) for point in tri], fill=255)
            require(ImageChops.multiply(coverage, alpha).getbbox() is None,
                    f"Overlay {overlay} also covers material {other}")
    return materials, paths, overlays


def convert(image, dest, mask):
    path = TEMP / dest.with_suffix(".png").name
    image.save(path, compress_level=1)
    # A default BC7 fit may introduce nonzero alpha in dark/bright transitions.
    # Give alpha priority, then decode and check every mip below.
    subprocess.run([TEXCONV, "-nologo", "-y", "-sepalpha", "-aw", "100000",
                    "--ignore-srgb" if mask else "-srgb",
                    "-f", "BC7_UNORM" if mask else "BC7_UNORM_SRGB",
                    "-o", TEMP, path], check=True, stdout=subprocess.DEVNULL)


def validate_dds(path, expected, mask):
    data = path.read_bytes()
    require(data[:4] == b"DDS " and data[84:88] == b"DX10", path)
    h, w = struct.unpack_from("<II", data, 12)
    levels, = struct.unpack_from("<I", data, 28)
    fmt, = struct.unpack_from("<I", data, 128)
    require((w, h) == expected.size and levels == max(w, h).bit_length(), path)
    require(fmt == (98 if mask else 99), f"{path.name}: wrong color space")
    offset = 148
    for level in range(levels):
        size = ((w + 3) // 4) * ((h + 3) // 4) * 16
        decoded = Image.frombytes("RGBA", (w, h), data[offset:offset + size],
                                  "bcn", 7, "BC7")
        ranges = decoded.getextrema()
        active = 1 if mask else 3
        require(all(pair == (0, 0) for pair in ranges[active:]),
                f"{path.name}: unwanted channels on mip {level}: {ranges}")
        require(any(pair[1] for pair in ranges[:active]),
                f"{path.name}: empty mip {level}")
        if level == 0:
            errors = np.asarray(ImageChops.difference(decoded, expected)).mean(axis=(0, 1))
            require(errors.max() < 1.0, f"{path.name}: encoded color error {errors}")
        offset += size
        w, h = max(1, w // 2), max(1, h // 2)
    require(offset == len(data), f"{path.name}: invalid DDS length")
    return {"sha256": digest(path), "size": expected.size, "mips": levels,
            "format": "BC7_UNORM" if mask else "BC7_UNORM_SRGB",
            "zero_channels_all_mips": "GBA" if mask else "A",
            "mean_abs_error_rgba_8bit": errors.round(6).tolist()}


def build(check):
    if not check:
        for directory in (PNG, DDS, TEMP):
            directory.mkdir(parents=True, exist_ok=True)
    names, paths, overlays = inputs()
    materials, files, seen = {}, {}, {}
    for i, name in names.items():
        src = paths[i]
        if src not in seen:
            image = read_rgba(src)
            overlay = overlays.get(src)
            if overlay:
                require(image.getchannel("A").getextrema() == (255, 255), src)
                image = Image.alpha_composite(image, read_rgba(overlay))
            stem = f"M{i:02}"
            editable = PNG / (stem + ".png")
            if not check:
                image.save(editable)
            require(ImageChops.difference(read_rgba(editable), image).getbbox(
                alpha_only=False) is None, f"{editable.name}: PNG mismatch")
            files[editable.name] = {"sha256": digest(editable), "source": src.name,
                                    "overlay": overlay.name if overlay else None,
                                    "source_alpha_range": image.getchannel("A").getextrema()}
            masked = image.getchannel("A").getextrema() != (255, 255)
            diffuse = image.copy()
            diffuse.putalpha(0)
            outputs = {stem + ".dds": diffuse}
            mask = None
            if masked:
                mask = f"Mask{i:02}.dds"
                zero = Image.new("L", image.size)
                outputs[mask] = Image.merge("RGBA", (
                    ImageOps.invert(image.getchannel("A")), zero, zero, zero))
            for filename, expected in outputs.items():
                target = DDS / filename
                if not check:
                    convert(expected, target, filename == mask)
                    staged = TEMP / filename
                    files[filename] = validate_dds(staged, expected, filename == mask)
                    staged.replace(target)
                else:
                    files[filename] = validate_dds(target, expected, filename == mask)
                print(filename, files[filename]["mean_abs_error_rgba_8bit"], flush=True)
            seen[src] = {"png": editable.name, "diffuse": stem + ".dds", "mask": mask}
        require((seen[src]["mask"] is not None) == (i in MASKED), f"Opacity changed on {i}")
        materials[str(i)] = {"name": name, **seen[src]}

    report = {"source": SOURCE.relative_to(ROOT).as_posix(), "pmx_sha256": digest(SOURCE),
              "status": "offline_verified", "runtime_verified": False,
              "overlay_by_material": HIGHLIGHTS, "omitted_expression_cards": EXPRESSION_CARDS,
              "mask_encoding": "TexFx linear R = 255 - source alpha, GBA = 0",
              "materials": materials, "files": files}
    text = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
    if check:
        require(REPORT.read_text(encoding="utf-8") == text, "Texture manifest mismatch")
    else:
        REPORT.write_text(text, encoding="utf-8")
    print(f"Verified {len(materials)} materials, {len(seen)} diffuse atlases, {len(MASKED)} masks.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify assets without writing files")
    build(parser.parse_args().check)
