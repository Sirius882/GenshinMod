"""Offline checks of the shipped MavuikaLily streams and ordered GIMI commands.

validate() only reads the package. Running this file refreshes PackageValidation.json.
No game, Blender, original mod or source mesh is needed for this check.
"""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re

import numpy as np


WORK = Path(__file__).resolve().parents[1]
# Lily uses the same Body palette and IB draws in both skill states.
TARGETS = {
    "Body": (92, "80b13a2f", "00088f8d", "3af262c1", "00323c91", "43f8af29",
             {0: "Head", 16914: "Body", 42618: "Dress"}),
}
FX_FLAG = "$lily_outline_fx"
HAIR_STREAM_HASHES = {"039618b0", "64424fcd", "8403fb71", "890ec94f",
                      "834cea18", "8b254dde", "02c6dd96", "ddeec9b7"}
HIDDEN_IBS = ("f6c93dd3", "5bee95b2", "59eb991a", "b7d843db", "8f86c652")
HIDDEN_TEXTURES = ("8b904bb1",)
SLOT = re.compile(r"(?:ps|vs|cs)-[tu]\d+")
ORFIX = r"commandlist\global\orfix\orfix"
# ORFix can rewrite different slots on Mavuika's normal, outline, tattoo and LOD passes.
ORFIX_SLOTS = {f"ps-t{i}" for i in (*range(10), 11)}
# The same VS, PS and MRT test values apply throughout one indexed draw call.
PASSES = {
    shader + output: {"vs": vs, "ps": ps, "o4": o4, FX_FLAG: 0}
    for shader, vs, ps in (("", 0, 0), ("tattoo_", 37730.2, 0), ("dress_tattoo_", 37730.2, 37740),
                           ("body_tattoo_", 37730.4, 0), ("face_tattoo_", 37730.6, 0),
                           ("reflection_", 37730.1, 0))
    for output, o4 in (("mrt", 1334.76), ("fallback", 0))
}
# A non-target draw can follow a target draw that left a valid saved resource.
BODY_PASSES = {
    "target_vs": {"vs": 12345564, "vs-t0": True},
    "missing_bones": {"vs": 12345564, "vs-t0": False},
    "other_vs": {"vs": 0, "vs-t0": True},
}
# These rows are repurposed by the CS and have no matching motion in the reference Body.
REMAPPED_ROWS = {*range(6, 11), 13, 14, *range(19, 23), *range(24, 32), 42}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def parse_ini(path):
    """Keep duplicate keys and their order. ConfigParser would lose draw commands."""
    sections = {}
    section = ""
    for n, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        line = line.partition(";")[0].strip()
        if not line:
            continue
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1].strip().lower()
            require(section not in sections, f"line {n}: duplicate [{section}]")
            sections[section] = []
        elif section.startswith(("resource", "textureoverride", "commandlist", "customshader",
                                 "shaderoverride", "constants")):
            if re.match(r"^(?:if|elif|else|endif)\b", line, re.I):
                key, _, value = line.partition(" ")
            else:
                key, sep, value = line.partition("=")
                require(sep, f"line {n}: expected an assignment in [{section}]")
            sections[section].append((key.strip().lower(), value.strip()))
    return sections


def commands(sections, name, stack=()):
    """Resolve local shaders and command lists, keeping external calls as markers."""
    require(name in sections and name not in stack, f"missing or recursive command [{name}]")
    for key, raw in sections[name]:
        value = raw.lower()
        if key == "run" and value.startswith(("customshader", "commandlist")) and "\\" not in value:
            yield from commands(sections, value, (*stack, name))
        else:
            yield key, value


def condition(expr, context):
    """Evaluate filter comparisons and the captured bone reference null test."""
    def test(term):
        resource = re.fullmatch(r"\s*(resource\w+)\s*(!==|===)\s*null\s*", term)
        if resource:
            ref, op = resource.groups()
            require(ref in context, f"unknown resource test {term!r}")
            return context[ref] == (op == "!==")
        match = re.fullmatch(r"\s*(vs|ps|o4|\$lily_outline_fx)\s*(==|!=)\s*(\d+(?:\.\d+)?)\s*", term)
        require(match, f"unsupported filter test {term!r}")
        key, op, value = match.groups()
        return (context[key] == float(value)) == (op == "==")

    return any(all(test(term) for term in group.split("&&")) for group in expr.split("||"))


def select_path(lines, context):
    context = context.copy()
    if "vs-t0" in context:
        context["resourcelilybones"] = True
    stack = []
    active = True
    for key, value in lines:
        if key == "if":
            matched = condition(value, context)
            stack.append((active, matched, False))
            active = active and matched
        elif key in ("else", "elif"):
            require(stack and not stack[-1][2], f"unexpected {key}")
            parent, taken, _ = stack[-1]
            matched = key == "else" or condition(value, context)
            active = parent and not taken and matched
            stack[-1] = (parent, taken or matched, key == "else")
        elif key == "endif":
            require(stack, "unexpected endif")
            active = stack.pop()[0]
        elif active:
            if key == "resourcelilybones" and value in ("ref vs-t0", "null"):
                context[key] = value != "null" and context["vs-t0"]
            yield key, value
    require(not stack, "missing endif")


def check_files(mod, sections):
    files = {}
    for name, lines in sections.items():
        for key, value in lines:
            if key == "filename" or (key in {"cs", "vs", "ps", "gs", "ds", "hs"} and value.endswith(".hlsl")):
                path = (mod / value.replace("\\", "/")).resolve()
                require(path.is_relative_to(mod) and path.is_file(), f"invalid file in [{name}]: {value}")
                require(path.stat().st_size > 0, f"empty file: {path.name}")
                if path.suffix.lower() == ".dds":
                    with path.open("rb") as stream:
                        header = stream.read(148)
                    require(len(header) >= 128 and header[:8] == b"DDS |\0\0\0"
                            and all(int.from_bytes(header[i:i+4], "little") for i in (12, 16))
                            and path.stat().st_size > (148 if header[84:88] == b"DX10" else 128),
                            f"bad DDS header: {path.name}")
                if key == "filename":
                    require(name not in files, f"duplicate filename in [{name}]")
                    files[name] = path
            if key == "run" and "\\" not in value and not value.lower().startswith("builtin"):
                require(value.lower() in sections, f"missing command [{value}] in [{name}]")
            source = re.sub(r"^(ref|copy|copy_desc)\s+", "", value.lower()).partition(" ")[0]
            for ref in (key.removeprefix("post "), source):
                if ref and ref.startswith("resource") and "\\" not in ref and key != "filename":
                    require(ref in sections, f"undefined {ref} in [{name}]")
    return files


def buffer(sections, files, ref, filename, stride=None):
    ref = ref.removeprefix("ref ")
    path = files.get(ref)
    require(path is not None and path.name.lower() == filename.lower(), f"expected {filename}, got {ref}")
    fields = dict(sections[ref])
    require(fields.get("type", "").lower() == "buffer", f"{filename}: expected Buffer")
    if stride:
        require(fields.get("stride") == str(stride), f"{filename}: expected stride {stride}")
    else:
        require(fields.get("format", "").upper() == "DXGI_FORMAT_R32_UINT", f"{filename}: expected R32_UINT")
    require(path.stat().st_size % (stride or 12) == 0, f"{filename}: incomplete vertex or triangle")
    return path


def check_vertices(paths, palette):
    pos = np.fromfile(paths[0], "<f4").reshape(-1, 10)
    blend = np.fromfile(paths[1], dtype=[("w", "<4f"), ("g", "<4u4")])
    tex = np.fromfile(paths[2], dtype=[("color", "u1", 4), ("uv", "<2f")])
    n = len(pos)
    require(n == len(blend) == len(tex) > 0, f"{paths[0].name}: inconsistent vertex counts")
    require(np.isfinite(pos).all(), f"{paths[0].name}: non-finite values")
    require(np.isfinite(tex["uv"]).all(), f"{paths[2].name}: non-finite UV")
    w, g = blend["w"], blend["g"]
    error = abs(w.sum(axis=1, dtype="f8") - 1)
    require(np.isfinite(w).all() and w.min() >= 0 and w.max() <= 1.000001 and error.max() <= 1e-5,
            f"{paths[1].name}: invalid weights (max sum error {error.max()})")
    require(g.max() < palette, f"{paths[1].name}: bone {g.max()} outside 0..{palette - 1}")
    return {
        "vertices": n, "palette_size": palette, "used_groups": np.unique(g[w > 0]).tolist(),
        "influences_1_to_4": np.bincount((w > 0).sum(axis=1), minlength=5)[1:].tolist(),
        "max_weight_sum_error": float(error.max()),
        "bounds": [pos[:, :3].min(axis=0).tolist(), pos[:, :3].max(axis=0).tolist()],
    }


def check_slots(lines, label):
    """Trace ref identity, including writes ORFix may make inside the external library."""
    state, saved, touched = {}, {}, set()
    outputs_saved = False
    for key, val in lines:
        if key.startswith("resource") and val.startswith("ref "):
            src = val[4:]
            saved[key] = state.get(src, src)
        elif SLOT.fullmatch(key):
            touched.add(key)
            state[key] = saved.get(val.removeprefix("ref "), val)
        elif key == "run" and val == ORFIX:
            touched.update(ORFIX_SLOTS)
            state.update(dict.fromkeys(ORFIX_SLOTS, "ORFix"))
        elif key == "run" and val == r"commandlist\texfx\backupoutputs":
            require(not outputs_saved, f"{label}: nested render target backup")
            outputs_saved = True
        elif key == "run" and val == r"commandlist\texfx\restoreoutputs":
            require(outputs_saved, f"{label}: missing render target backup")
            outputs_saved = False
        elif re.fullmatch(r"o\d+", key) or (key == "run" and val == "builtincommandlistunbindallrendertargets"):
            require(outputs_saved, f"{label}: render target write outside backup/restore")
    require(not outputs_saved, f"{label}: missing render target restore")
    missing = sorted(slot for slot in touched if state.get(slot) != slot)
    require(not missing, f"{label}: original slot references not restored: {missing}")
    return sorted(touched, key=lambda s: (s[:4], int(s[4:])))


def check_draws(lines, path, ref, vertices, referenced):
    indices = np.fromfile(path, "<u4")
    require(indices.max() < vertices, f"{path.name}: index {indices.max()} >= {vertices}")
    referenced[indices] = True
    ranges, active_ib = [], None
    for key, val in lines:
        if key == "ib":
            active_ib = val
        if key == "drawindexed":
            require(active_ib == ref, f"{path.name}: drawing from the wrong index buffer")
            count, first, base = map(int, val.split(","))
            require(base == 0 and count > 0 and count % 3 == first % 3 == 0,
                    f"{path.name}: invalid drawindexed {val}")
            ranges.append((first, count))
    cursor = 0
    for first, count in sorted(ranges):
        require(first == cursor, f"{path.name}: gap or overlap at {cursor}, next start {first}")
        cursor += count
    require(cursor == len(indices), f"{path.name}: drew {cursor} of {len(indices)} indices")
    return {"indices": cursor, "triangles": cursor // 3, "min_index": int(indices.min()),
            "max_index": int(indices.max()), "draws_first_count": ranges,
            "restored_slots": check_slots(lines, path.name)}


def check_materials(selected, context, label):
    """Compare pre-ORFix materials and the mask actually active at each draw."""
    slots, draws = {}, []
    expected_clear = {37730.2: "ps-t9" if context["ps"] == 37740 else "ps-t7",
                      37730.4: "ps-t8", 37730.6: "ps-t5"}.get(context["vs"])
    material = None
    for key, value in selected:
        if key.startswith("ps-t"):
            slots[key] = value
        elif key == "run" and value == ORFIX:
            material = tuple(slots.get(f"ps-t{i}") for i in range(3))
            require(all(v and v.startswith("resourcelily") for v in material), f"{label}: missing material")
            if expected_clear:
                # A null before ORFix does not prevent it from restoring a tattoo texture.
                slots[expected_clear] = "ORFix"
        elif key == "drawindexed":
            require(material is not None, f"{label}: missing ORFix")
            if expected_clear:
                require(slots.get(expected_clear) == "null", f"{label}: tattoo active on {expected_clear}")
            draws.append((value, material, slots.get("ps-t79")))
            material = None
    return draws


def check_passes(lines, path, ref, vertices, referenced):
    results, summary, baseline = {}, None, None
    for name, context in PASSES.items():
        selected = list(select_path(lines, context))
        try:
            result = check_draws(selected, path, ref, vertices, referenced)
            materials = check_materials(selected, context, path.name)
        except ValueError as exc:
            raise ValueError(f"{name}: {exc}") from exc
        if summary is None:
            summary = result
            baseline = materials
        require(materials == baseline, f"{path.name}: {name} draw materials differ from the MRT path")
        require(result["draws_first_count"] == summary["draws_first_count"],
                f"{path.name}: {name} draw ranges differ from the MRT path")
        composites = [v for k, v in selected if k == "draw"]
        backups = selected.count(("run", r"commandlist\texfx\backupoutputs"))
        require(len(composites) == backups and all(tuple(map(int, v.split(","))) == (3, 0) for v in composites),
                f"{path.name}: {name} missing or invalid full-screen composite")
        require(not composites or context["o4"] == 1334.76, f"{path.name}: unexpected non-MRT composite")
        results[name] = {"indices": result["indices"], "composites": len(composites),
                         "restored_slot_count": len(result["restored_slots"])}
    # Native outlines draw opaque segments only. Both flame passes must leave
    # the original IB skipped and issue no replacements, even with MRT bound.
    for name, vs, mark in (("outline", 37730.0, 0), ("flame", 37730.3, 0), ("mavuika_fx", 37730.1, 1)):
        context = {"vs": vs, "ps": 0, "o4": 1334.76, FX_FLAG: mark}
        selected = list(select_path(lines, context))
        if name == "outline":
            expected = [entry for entry in baseline if entry[2] == "null"]
            require(expected and check_materials(selected, context, path.name) == expected,
                    f"{path.name}: opaque outline ranges or materials changed")
            require(not any(k in ("draw", "cull") for k, _ in selected),
                    f"{path.name}: unexpected outline composite or culling override")
            check_slots(selected, path.name)
        else:
            require(all(k in ("hash", "match_first_index") for k, _ in selected),
                    f"{path.name}: {name} still executes a replacement command")
        results[name] = {"indexed_draws": sum(k == "drawindexed" for k, _ in selected)}
    summary["passes"] = results
    return summary


def check_skinning(sections, files, prefix, lines, position, texcoord, palette):
    """Check the live VB1 and bone source at the shared draw, including both fallbacks."""
    streams, checks = {}, {}
    for case, context in BODY_PASSES.items():
        label = f"{prefix}/{case}"
        selected = list(select_path(lines, context))
        draws = [i for i, (key, _) in enumerate(selected) if key == "draw"]
        require(("handling", "skip") in selected and len(draws) == 1, f"{label}: expected a single skinning draw")
        before = selected[:draws[0]]
        draw = tuple(map(int, selected[draws[0]][1].split(",")))
        filename = "BodyFallback.buf" if case in ("missing_bones", "other_vs") else prefix + "Blend.buf"
        path = buffer(sections, files, dict(before).get("vb1", ""), filename, 32)
        if filename not in streams:
            streams[filename] = check_vertices([position, path, texcoord], palette)
        require(draw == (streams[filename]["vertices"], 0), f"{label}: incorrect skinning draw")
        dispatches = [i for i, (key, _) in enumerate(selected) if key == "dispatch"]
        if case == "target_vs":
            require(len(dispatches) == 1 and dispatches[0] < draws[0], f"{label}: expected CS before draw")
            cs = dict(selected[:dispatches[0]])
            require(cs.get("resourcelilybones") == "ref vs-t0", f"{label}: missing original bone buffer")
            require(any(k.startswith("cs-t") and v.removeprefix("ref ") == "resourcelilybones"
                        for k, v in cs.items()), f"{label}: missing CS bone input")
            output = dict(before).get("vs-t0", "").removeprefix("ref ")
            require(output.startswith("resource") and any(
                k.startswith("cs-u") and v.removeprefix("ref ") == output for k, v in cs.items()),
                f"{label}: VS must read the CS bone output")
        else:
            require(not dispatches and "vs-t0" not in dict(selected), f"{label}: must retain native bones")
        checks[case] = {"blend": filename, "vertices": draw[0], "dispatches": len(dispatches),
                        "restored_slots": check_slots(selected, label)}
    result = streams[prefix + "Blend.buf"]
    result["skinning_passes"] = checks
    result["restored_slots"] = next(iter(checks.values()))["restored_slots"]
    if "BodyFallback.buf" in streams:
        result["fallback"] = streams["BodyFallback.buf"]
        unsafe = REMAPPED_ROWS.intersection(result["fallback"]["used_groups"])
        require(not unsafe, f"BodyFallback.buf: CS-only groups {sorted(unsafe)}")
        result["fallback"]["excluded_groups"] = sorted(REMAPPED_ROWS)
    return result


def validate(mod_dir=WORK / "Mod"):
    mod = Path(mod_dir).resolve()
    ini = mod / "MavuikaLily.ini"
    sections = parse_ini(ini)
    files = check_files(mod, sections)
    overrides = defaultdict(dict)
    by_hash = defaultdict(list)
    for name in sections:
        if not name.startswith("textureoverride"):
            continue
        expanded = list(commands(sections, name))
        lines = [(k, v) for k, v in expanded if not k.startswith("post ")]
        lines.extend((k[5:], v) for k, v in expanded if k.startswith("post "))
        fields = dict(lines)
        h = fields.get("hash")
        require(h, f"missing target hash in [{name}]")
        by_hash[h].append(name)
        match = int(fields.get("match_first_index", -1))
        if h == "3a7e93c8":
            match = int(fields.get("match_priority", 0))
        require(match not in overrides[h], f"duplicate target {h}/{match}")
        overrides[h][match] = lines

    def override(h, match=-1):
        require(match in overrides[h], f"missing target {h}/{match}")
        return overrides[h][match]

    report = {"status": "PASS", "runtime_verified": False,
              "scope": "Static package checks only. External command lists are not executed.",
              "targets": dict(by_hash), "palettes": {}, "index_buffers": {}}
    require(sections.get("constants") == [("global " + FX_FLAG, "0")], "missing default FX flag")
    marker = [("hash", "886b5d38f494fda4"), ("allow_duplicate_hash", "true"),
              ("filter_index", "037730.1"), ("pre " + FX_FLAG, "1"), ("post " + FX_FLAG, "0")]
    require([lines for name, lines in sections.items() if name.startswith("shaderoverride")] == [marker],
            "unexpected ShaderOverride hooks")
    require(not HAIR_STREAM_HASHES.intersection(by_hash), "unexpected native hair stream override")
    require(not any(p.suffix.lower() in {".buf", ".ib"} and p.name.lower().startswith("hair")
                    for p in mod.rglob("*")), "obsolete separate hair buffers in runtime package")
    for h in HIDDEN_IBS:
        require(set(overrides[h]) == {-1} and override(h) == [("hash", h), ("handling", "skip")],
                f"native hair or helmet {h} must be skipped without redraw")
    for h in HIDDEN_TEXTURES:
        require(set(overrides[h]) == {-1} and override(h) == [("hash", h), ("handling", "skip")],
                f"native flame hair texture {h} must be skipped without redraw")
    report["skill_fx"] = {"hidden_ibs": HIDDEN_IBS, "hidden_textures": HIDDEN_TEXTURES,
                          "outline_marker": marker[0][1],
                          "ordinary_reflection_preserved": True, "body_hair_materials": {}}
    for prefix, (palette, hp, hb, ht, hl, hi, parts) in TARGETS.items():
        pos = buffer(sections, files, dict(override(hp)).get("vb0", ""), prefix + "Position.buf", 40)
        tex = buffer(sections, files, dict(override(ht)).get("vb1", ""), prefix + "Texcoord.buf", 12)
        info = check_skinning(sections, files, prefix, override(hb), pos, tex, palette)
        report["palettes"][prefix] = info
        n = info["vertices"]
        limit = dict(override(hl))
        require(limit.get("override_vertex_count") == str(n) and limit.get("override_byte_stride") == "40",
                f"{prefix}: inconsistent vertex limit")
        require(set(overrides[hi]) == {-1, *parts}, f"{prefix}: unexpected or missing first_index")
        require(("handling", "skip") in override(hi) and "drawindexed" not in dict(override(hi)),
                f"{prefix}: missing native IB skip or duplicate default draw")
        referenced = np.zeros(n, dtype=bool)
        for first, part in parts.items():
            lines = override(hi, first)
            filename = prefix + part + ".ib"
            ref = next((v for k, v in lines if k == "ib"), "")
            path = buffer(sections, files, ref, filename)
            report["index_buffers"][filename] = check_passes(lines, path, ref, n, referenced)
            if part == "Body":
                normal = list(select_path(lines, PASSES["fallback"]))
                entries = check_materials(normal, PASSES["fallback"], filename)
                for name, diffuse, light, mask in (("locks", "m23", "hair", "null"),
                                                   ("veil", "m29", "cloth", "resourcelilymask29")):
                    shader = "customshaderlily" + name
                    segment = dict(sections.get(shader, ())).get("drawindexed")
                    material = ("resourcelilyflatnormal", "resourcelily" + diffuse, "resourcelily" + light)
                    require(segment and entries.count((segment, material, mask)) == 1,
                            f"{name} must draw once on the permanent Body IB with its own material")
                    report["skill_fx"]["body_hair_materials"][name] = segment
        info["unused_vertices"] = int((~referenced).sum())
    capture = override("3a7e93c8", -2)
    hide = override("3a7e93c8", 2)
    face = next((k for k, v in capture if k.startswith("resource") and v == "ref this"), None)
    require(face and dict(hide).get("this") == "ref " + face and ("handling", "skip") in hide,
            "native face identity guard missing")
    for name in by_hash["3a7e93c8"]:
        require(not any(k.startswith("post ") for k, _ in sections[name]),
                "native face capture and restoration must run in the pre phase")
    report["sha256"] = {p.relative_to(mod).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                        for p in sorted(mod.rglob("*")) if p.is_file()}
    return report


def main():
    try:
        report = validate()
    except (ValueError, OSError) as exc:
        report = {"status": "FAIL", "error": str(exc)}
    (WORK / "PackageValidation.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                                                encoding="utf-8")
    if report["status"] == "FAIL":
        raise SystemExit(report["error"])
    print("Package validation passed", {k: v["vertices"] for k, v in report["palettes"].items()})
    return report


if __name__ == "__main__":
    main()
