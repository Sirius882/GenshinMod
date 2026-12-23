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
# MavuikaMod/Mavuika.ini. These are separate skinning palettes.
TARGETS = {
    "Body": (92, "80b13a2f", "00088f8d", "3af262c1", "00323c91", "43f8af29",
             {0: "Head", 16914: "Body", 42618: "Dress"}),
    "Hair": (43, "039618b0", "64424fcd", "8403fb71", "890ec94f", "f6c93dd3", {0: "Head"}),
}
SLOT = re.compile(r"(?:ps|vs|cs)-[tu]\d+")
ORFIX = r"commandlist\global\orfix\orfix"
# ORFix can rewrite different slots on Mavuika's normal, outline, tattoo and LOD passes.
ORFIX_SLOTS = {f"ps-t{i}" for i in (*range(10), 11)}
# The same VS, PS and MRT test values apply throughout one indexed draw call.
PASSES = {
    shader + output: {"vs": vs, "ps": ps, "o4": o4}
    for shader, vs, ps in (("", 0, 0), ("tattoo_", 37730.2, 0), ("dress_tattoo_", 37730.2, 37740))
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
        elif section.startswith(("resource", "textureoverride", "commandlist", "customshader")):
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
        match = re.fullmatch(r"\s*(vs|ps|o4)\s*(==|!=)\s*(\d+(?:\.\d+)?)\s*", term)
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


def check_passes(lines, path, ref, vertices, referenced):
    results, summary = {}, None
    for name, context in PASSES.items():
        selected = list(select_path(lines, context))
        try:
            result = check_draws(selected, path, ref, vertices, referenced)
        except ValueError as exc:
            raise ValueError(f"{name}: {exc}") from exc
        if summary is None:
            summary = result
        require(result["draws_first_count"] == summary["draws_first_count"],
                f"{path.name}: {name} draw ranges differ from the MRT path")
        composites = [v for k, v in selected if k == "draw"]
        backups = selected.count(("run", r"commandlist\texfx\backupoutputs"))
        require(len(composites) == backups and all(tuple(map(int, v.split(","))) == (3, 0) for v in composites),
                f"{path.name}: {name} missing or invalid full-screen composite")
        require(not composites or context["o4"] == 1334.76, f"{path.name}: unexpected non-MRT composite")
        results[name] = {"indices": result["indices"], "composites": len(composites),
                         "restored_slot_count": len(result["restored_slots"])}
    summary["passes"] = results
    return summary


def check_skinning(sections, files, prefix, lines, position, texcoord, palette):
    """Check the live VB1 and bone source at the shared draw, including both fallbacks."""
    passes = BODY_PASSES if prefix == "Body" else {"native": {"vs": 0}}
    streams, checks = {}, {}
    for case, context in passes.items():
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
        info["unused_vertices"] = int((~referenced).sum())

    for h in ("5bee95b2", "8f86c652"):
        require(("handling", "skip") in override(h), f"missing skip for {h}")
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
