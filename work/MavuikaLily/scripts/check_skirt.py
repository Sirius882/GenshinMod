"""Run Skirt.hlsl on D3D11 WARP with synthetic, row-major 3x4 bone transforms.

Windows + NumPy. Run python -B scripts/check_skirt.py [optional Mod folder].
No game, Blender or installed GIMI libraries are needed.
"""
from contextlib import ExitStack, contextmanager
import ctypes as C
import hashlib
import json
from pathlib import Path
import re
import sys

import numpy as np


WORK = Path(__file__).resolve().parents[1]
SHAPE = (92, 3, 4)
ROWS = SHAPE[0] * SHAPE[1]
GROUPS = (2, 1, 1)
EPS = 3e-5
FINGERS = [*range(47, 62), *range(70, 85)]
PARENTS = [(64 if b < 70 else 87) if i % 3 == 0 else b - 1 for i, b in enumerate(FINGERS)]
UNCHANGED = sorted(set(range(92)) - set(FINGERS) - set(range(6, 10)))
P, U, I, Z = C.c_void_p, C.c_uint32, C.c_int32, C.c_size_t


def require(ok, message):
    if not ok:
        raise ValueError(message)


def check(hr, label):
    if hr < 0:
        raise RuntimeError(f"{label}: HRESULT 0x{hr & 0xffffffff:08x}")


def method(obj, index, result, *args):
    table = C.cast(obj, C.POINTER(C.POINTER(P))).contents
    return C.WINFUNCTYPE(result, P, *args)(table[index])


def blob_data(blob):
    return C.string_at(method(blob, 3, P)(blob), method(blob, 4, Z)(blob))


class Mapped(C.Structure):
    _fields_ = [("data", P), ("row_pitch", U), ("depth_pitch", U)]


@contextmanager
def warp(source):
    """Compile the actual compute shader. Read each dispatch back via a staging buffer."""
    with ExitStack() as stack:
        def release(obj):
            if obj:
                method(obj, 2, U)(obj)

        def handle():
            obj = P()
            stack.callback(release, obj)
            return obj

        device, ctx, level = handle(), handle(), U()
        create = C.WinDLL("d3d11.dll").D3D11CreateDevice
        create.argtypes = [P, U, P, U, P, U, U, C.POINTER(P), C.POINTER(U), C.POINTER(P)]
        create.restype = I
        check(create(None, 5, None, 0, None, 0, 7, C.byref(device), C.byref(level), C.byref(ctx)), "WARP")
        code, error = handle(), handle()
        compiler = C.WinDLL("d3dcompiler_47.dll").D3DCompile
        compiler.argtypes = [P, Z, C.c_char_p, P, P, C.c_char_p, C.c_char_p, U, U, C.POINTER(P), C.POINTER(P)]
        compiler.restype = I
        hr = compiler(source, len(source), b"Skirt.hlsl", None, None, b"main", b"cs_5_0",
                      0x800, 0, C.byref(code), C.byref(error))
        check(hr, blob_data(error).decode(errors="replace") if error else "D3DCompile")
        bytecode, shader = blob_data(code), handle()
        check(method(device, 18, I, P, Z, P, C.POINTER(P))(
            device, bytecode, len(bytecode), None, C.byref(shader)), "CreateComputeShader")

        def buffer(bind):
            # ByteWidth, Usage, BindFlags, CPUAccessFlags, MiscFlags, StructureByteStride.
            desc = (U * 6)(ROWS * 16, 0 if bind else 3, bind, 0 if bind else 0x20000, 0, 0)
            obj = handle()
            check(method(device, 3, I, P, P, C.POINTER(P))(device, desc, None, C.byref(obj)), "CreateBuffer")
            return obj

        def view(resource, index):
            # R32G32B32A32_FLOAT, BUFFER, first element, number of elements, unused union fields.
            desc = (U * 6)(2, 1, 0, ROWS, 0, 0)
            obj = handle()
            check(method(device, index, I, P, P, C.POINTER(P))(device, resource, desc, C.byref(obj)), "Buffer view")
            return obj

        src, dst, staging = buffer(8), buffer(128), buffer(0)
        srv, uav = view(src, 7), view(dst, 8)
        update = method(ctx, 48, None, P, U, P, P, U, U)
        missing = np.full(SHAPE, np.nan, dtype="<f4")

        def dispatch(bones):
            require(bones.shape == SHAPE and bones.dtype == np.float32 and bones.flags.c_contiguous,
                    "Expected a contiguous 92 x 3 x 4 float32 palette")
            update(ctx, src, 0, None, bones.ctypes.data, 0, 0)
            update(ctx, dst, 0, None, missing.ctypes.data, 0, 0)
            method(ctx, 69, None, P, P, U)(ctx, shader, None, 0)
            method(ctx, 67, None, U, U, P)(ctx, 0, 1, C.byref(srv))
            method(ctx, 68, None, U, U, P, P)(ctx, 0, 1, C.byref(uav), None)
            method(ctx, 41, None, U, U, U)(ctx, *GROUPS)
            method(ctx, 110, None)(ctx)  # ClearState before readback and the next UpdateSubresource.
            method(ctx, 47, None, P, P)(ctx, staging, dst)
            mapped = Mapped()
            check(method(ctx, 14, I, P, U, U, U, P)(ctx, staging, 0, 1, 0, C.byref(mapped)), "Map")
            try:
                data = C.string_at(mapped.data, bones.nbytes)
            finally:
                method(ctx, 15, None, P, U)(ctx, staging, 0)
            return np.frombuffer(data, dtype="<f4").reshape(SHAPE)

        yield dispatch


def rotate(axis, degrees):
    m = np.eye(4)
    i, j = (axis + 1) % 3, (axis + 2) % 3
    angle = np.deg2rad(degrees)
    m[i, i] = m[j, j] = np.cos(angle)
    m[i, j], m[j, i] = -np.sin(angle), np.sin(angle)
    return m


def finger_table(source):
    """Compare the actual HLSL constants to both independently fitted hands."""
    text = source.decode("ascii")
    begin, end = "// finger pivots begin", "// finger pivots end"
    require(text.count(begin) == text.count(end) == 1, "Expected a single finger table")
    entries = re.findall(r"float3\s*\(([^)]+)\)", text.split(begin)[1].split(end)[0])
    pivots = np.array([list(map(float, entry.split(","))) for entry in entries])
    require(pivots.shape == (15, 3), "Expected 15 finger pivots")
    data = (WORK / "Binding.json").read_bytes()
    table = json.loads(data)["finger_pivots"]
    require(np.array_equal(pivots, table["70"]), "Shader constants differ from positive-X binding")
    mirror = pivots * [-1, 1, 1]
    delta = float(np.linalg.norm(mirror - table["47"], axis=1).max())
    require(delta < 2e-6, f"Mirrored finger table differs from negative-X binding by {delta} m")
    return np.vstack([mirror, pivots]), np.vstack([table["47"], table["70"]]), {
        "binding_sha256": hashlib.sha256(data).hexdigest(), "positive_x_constants_exact": True,
        "negative_x_mirror_max_distance_m": delta, "negative_x_mirror_tolerance_m": 2e-6,
        "joints_per_case": len(FINGERS), "rotations_bit_exact": True,
    }


def trials(dispatch, pivots, binding_pivots):
    identity = np.eye(4)
    translation = np.eye(4)
    translation[:3, 3] = [2.15, -.46, 3.21]
    rotation = rotate(1, 71) @ rotate(0, -35) @ rotate(2, 18)
    scale = np.diag([1.27, 1.27, 1.27, 1.])
    combined = translation @ rotation @ scale
    cases = []
    finger_checks = {}

    def run(name, local, world, *, fingers=False):
        native = np.ascontiguousarray((world @ local)[:, :3], dtype="<f4")
        out = dispatch(native)
        require(np.isfinite(out).all(), f"{name}: non-finite or unwritten output")
        require(native[UNCHANGED].tobytes() == out[UNCHANGED].tobytes(), f"{name}: unrelated bone changed")
        require(native[FINGERS, :, :3].tobytes() == out[FINGERS, :, :3].tobytes(),
                f"{name}: phalanx rotation changed")
        # Both transforms meeting at a joint must place its rest pivot at the same world point.
        difference = out[FINGERS].astype(float) - out[PARENTS].astype(float)
        def joint_gap(points):
            p = np.column_stack([points, np.ones(len(points))])
            return float(np.linalg.norm(np.einsum("ijk,ik->ij", difference, p), axis=1).max())

        gap, fitted = joint_gap(pivots), joint_gap(binding_pivots)
        require(gap < 2e-6 and fitted < 6e-6, f"{name}: disconnected finger ({gap}, {fitted} m)")
        finger_checks[name] = {"joint_gap_m": gap, "binding_joint_gap_m": fitted}
        if fingers:
            result = np.repeat(identity[None], len(FINGERS), axis=0)
            result[:, :3] = out[FINGERS]
            return np.linalg.inv(world) @ result
        # Remove the pelvis transform, including its scale, before comparing hem travel.
        result = np.repeat(identity[None], 4, axis=0)
        result[:, :3] = out[6:10]
        return np.linalg.inv(world) @ result

    rest = np.repeat(identity[None], 92, axis=0)
    for case, world in [("neutral", identity), ("translation", translation), ("rotation", rotation),
                        ("uniform_scale", scale), ("combined", combined)]:
        error = float(np.abs(run(case, rest, world) - identity).max())
        require(error < EPS, f"{case}: spurious motion {error}")
        cases.append({"case": case, "max_local_error": error})

    # Distinguish all untouched rows, including old contents of the four repurposed slots.
    varied = np.stack([rotate(i % 3, i + 1) for i in range(92)])
    varied[:, :3, 3] = np.arange(92 * 3).reshape(92, 3) * .003
    varied[[23, 35, 36]] = identity
    error = float(np.abs(run("varied_native", varied, combined) - identity).max())
    require(error < EPS, f"Unrelated native bones influenced the skirt: {error}")
    cases.append({"case": "varied_native", "max_local_error": error})

    for case, axis, degrees in [("axial_twist", 1, 53), ("lateral", 2, 41), ("small_stride", 0, 5)]:
        pose = rest.copy()
        pose[35], pose[36] = rotate(axis, degrees), rotate(axis, -degrees)
        error = float(np.abs(run(case, pose, combined) - identity).max())
        require(error < EPS, f"{case}: spurious skirt motion {error}")
        cases.append({"case": case, "max_local_error": error})

    hinge = np.array([0., 1.028, .042, 1.])
    for side, x in enumerate((-.09, .09)):
        thigh = 35 + side
        pivot = np.array([x, 1., .05])
        for degrees in (-30, -65, 30, 65):
            pose = rest.copy()
            pose[thigh] = rotate(0, degrees)
            pose[thigh, :3, 3] = pivot - pose[thigh, :3, :3] @ pivot
            front = degrees < 0
            active = side if front else side + 2
            opposite = [2, 3] if front else [0, 1]
            sign = 1 if front else -1
            # A synthetic hem probe below the waist, in the reference model's +Z-forward frame.
            point = np.array([x, .52, .05 + sign * .13, 1.])
            baseline = None
            for frame, world in (("local", identity), ("combined", combined)):
                name = f"thigh{thigh}_x{degrees}_{frame}"
                result = run(name, pose, world)
                still = float(np.abs(result[opposite] - identity).max())
                travel = sign * ((result[active] @ point)[2] - point[2])
                adjacent = sign * ((result[active ^ 1] @ point)[2] - point[2])
                drift = float(np.abs(result @ hinge - hinge).max())
                require(still < EPS, f"{name}: opposite panel moved by {still}")
                require(travel > 1e-4, f"{name}: expected outward hem motion, got {travel}")
                require(0 < adjacent < travel, f"{name}: expected weaker opening on the other leg")
                require(drift < EPS, f"{name}: panel hinge moved by {drift}")
                if baseline is None:
                    baseline = result
                error = float(np.abs(result - baseline).max())
                require(error < EPS, f"{name}: response changed under global transform by {error}")
                cases.append({"case": name, "slot": active + 6, "outward_z_m": float(travel),
                              "adjacent_z_m": float(adjacent), "hinge_max_error": drift,
                              "opposite_max_error": still, "world_invariance_error": error})
    for mode in ("palm_only", "negative_x_curl", "positive_x_curl", "both_grip"):
        pose = rest.copy()
        for side, hand, start in ((-1, 64, 47), (1, 87, 70)):
            pose[hand] = rotate(1, 21 * side) @ rotate(0, 32 + side * 7)
            pose[hand, :3, 3] = [.11 * side, .02, -.03 * side]
            curl = mode == "both_grip" or mode == ("negative_x_curl" if side < 0 else "positive_x_curl")
            for i in range(15):
                parent = hand if i % 3 == 0 else start + i - 1
                pose[start + i] = pose[parent]
                if curl:
                    pose[start + i] = pose[parent] @ rotate(2, -side * (24 + i)) @ rotate(0, i - 6)
                    # Deliberately supply unrelated offsets from the donor hand.
                    pose[start + i, :3, 3] = [.02 * side, .002 * i, -.009]
        baseline = None
        for frame, world in (("local", identity), ("translation", translation), ("rotation", rotation),
                             ("uniform_scale", scale), ("combined", combined)):
            name = mode + "_" + frame
            result = run(name, pose, world, fingers=True)
            if baseline is None:
                baseline = result
            error = float(np.abs(result - baseline).max())
            require(error < EPS, f"{name}: local finger transform drift {error}")
            cases.append({"case": name, "world_invariance_error": error})
    for case in cases:
        case.update(finger_checks[case["case"]])
    return cases


def validate(mod_dir=WORK / "Mod"):
    source = (Path(mod_dir) / "Skirt.hlsl").read_bytes()
    pivots, fitted, fingers = finger_table(source)
    with warp(source) as dispatch:
        cases = trials(dispatch, pivots, fitted)
    fingers.update(max_joint_gap_m=max(row["joint_gap_m"] for row in cases),
                   max_binding_joint_gap_m=max(row["binding_joint_gap_m"] for row in cases))
    return {"status": "PASS", "backend": "D3D11 WARP", "profile": "cs_5_0", "dispatch": GROUPS,
            "sha256": hashlib.sha256(source).hexdigest(), "float4_rows": ROWS, "cases_checked": len(cases),
            "unchanged_native_bones_per_case": len(UNCHANGED), "tolerance": EPS, "fingers": fingers, "cases": cases,
            "game_verified": False, "scope": "Synthetic transforms, joint continuity and hem probes. No live draw or collision test."}


if __name__ == "__main__":
    try:
        report = validate(sys.argv[1] if len(sys.argv) > 1 else WORK / "Mod")
    except (OSError, RuntimeError, ValueError) as exc:
        report = {"status": "FAIL", "error": str(exc)}
    (WORK / "SkirtValidation.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if report["status"] == "FAIL":
        raise SystemExit(report["error"])
    print(f"D3D11 WARP passed {report['cases_checked']} skirt and hand cases")
