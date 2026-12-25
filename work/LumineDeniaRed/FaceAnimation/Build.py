"""Build the ordinary Lumine mouth-to-Denia displacement map; authoring only.

Run with the project's existing NumPy Python. Runtime needs only the Mod files.
"""
import hashlib
import json
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
MOD = HERE.parent / 'Mod'


def components(triangles):
    parent = {int(i): int(i) for i in triangles.flat}

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for a, b, c in triangles:
        parent[find(int(b))] = find(int(a))
        parent[find(int(c))] = find(int(a))
    groups = {}
    for i in parent:
        groups.setdefault(find(i), []).append(i)
    return sorted((np.array(g) for g in groups.values()), key=len, reverse=True)


def subset(triangles, ids):
    return triangles[np.isin(triangles, ids).all(axis=1)]


def closest(point, positions, triangles):
    a, b, c = positions[triangles].transpose(1, 0, 2)
    ab, ac = b-a, c-a
    v = point-a
    aa, bb, cc = (ab*ab).sum(1), (ab*ac).sum(1), (ac*ac).sum(1)
    denom = aa*cc-bb*bb
    safe = np.where(abs(denom) > 1e-20, denom, 1)
    s = ((v*ab).sum(1)*cc-(v*ac).sum(1)*bb)/safe
    t = ((v*ac).sum(1)*aa-(v*ab).sum(1)*bb)/safe
    weights = np.stack((1-s-t, s, t), axis=1)
    projected = np.einsum('ij,ijk->ik', weights, positions[triangles])
    distance = ((projected-point)**2).sum(1)
    distance[(weights < -1e-9).any(1) | (abs(denom) < 1e-20)] = np.inf
    all_weights, all_distances = [weights], [distance]
    for first, last in [(0, 1), (1, 2), (2, 0)]:
        start, end = positions[triangles[:, first]], positions[triangles[:, last]]
        edge = end-start
        fraction = np.clip(((point-start)*edge).sum(1)/np.maximum((edge*edge).sum(1), 1e-20), 0, 1)
        w = np.zeros_like(weights)
        w[:, first], w[:, last] = 1-fraction, fraction
        all_weights.append(w)
        all_distances.append(((start+fraction[:, None]*edge-point)**2).sum(1))
    distances = np.stack(all_distances)
    case, triangle = np.unravel_index(np.argmin(distances), distances.shape)
    w = np.maximum(all_weights[case][triangle], 0)
    return triangles[triangle], w/w.sum(), float(np.sqrt(distances[case, triangle]))


def lip_boundary(positions, triangles, native=False):
    # Weld UV splits before identifying the actual mouth opening.
    _, indices, inverse = np.unique(np.round(positions, 5), axis=0, return_index=True, return_inverse=True)
    edges = Counter(tuple(sorted((int(a), int(b)))) for t in inverse[triangles]
                    for a, b in zip(t, np.roll(t, 1)))
    boundary = np.array([[a, b, b] for (a, b), count in edges.items() if count == 1])
    groups = components(boundary)
    candidates = []
    for g in groups:
        p = positions[indices[g]]
        if native:
            valid = abs(p[:, 2]).max() < .025 and p[:, 0].min() > -.02
        else:
            valid = abs(p[:, 0]).max() < .02 and 1.32 < p[:, 1].mean() < 1.34
        if valid:
            candidates.append(g)
    assert len(candidates) == 1, 'Mouth boundary is ambiguous'
    g = set(int(i) for i in candidates[0])
    return np.array([[indices[a], indices[b], indices[b]] for (a, b), count in edges.items()
                     if count == 1 and a in g and b in g])


def lip_arcs(positions, edges):
    adjacent = {}
    for a, b, _ in edges:
        adjacent.setdefault(int(a), []).append(int(b))
        adjacent.setdefault(int(b), []).append(int(a))
    assert all(len(v) == 2 for v in adjacent.values())
    first = min(adjacent, key=lambda i: positions[i, 0])
    last = max(adjacent, key=lambda i: positions[i, 0])
    paths = []
    for second in adjacent[first]:
        path = [first, second]
        while path[-1] != last:
            nxt = [i for i in adjacent[path[-1]] if i != path[-2]]
            assert len(nxt) == 1 and nxt[0] not in path
            path.append(nxt[0])
        paths.append(np.array(path))
    return sorted(paths, key=lambda g: positions[g[1:-1], 1].mean(), reverse=True)


def curve_binding(x, source_positions, arc):
    order = arc[np.argsort(source_positions[arc, 0])]
    widths = source_positions[order, 0]
    along = np.clip(x, widths[0], widths[-1])
    k = int(np.clip(np.searchsorted(widths, along)-1, 0, len(order)-2))
    f = (along-widths[k])/max(float(widths[k+1]-widths[k]), 1e-12)
    return np.array([order[k], order[k+1], order[k+1]]), np.array([1-f, f, 0])


def retarget(current, neutral, mapping):
    result = np.fromfile(MOD/'TravelerGirlPosition.buf', dtype='<f4').reshape(-1, 10).copy()
    drift = (current[[130, 239, 463], :3]-neutral[[130, 239, 463], :3]).mean(0)
    displacement = current[:, :3]-neutral[:, :3]-drift
    for row in mapping:
        dest, i, j, k = row[0].astype(int)
        d = row[1, :3] @ displacement[[i, j, k]]
        # Native local X is down, Y is forward, Z is character left.
        result[dest, :3] += np.array([-d[2], -d[0], d[1]])*row[2, :3]
    return result


def build():
    neutral = np.fromfile(HERE/'NativeMouthNeutral.buf', dtype='<f4').reshape(-1, 10)
    speech = np.fromfile(HERE/'NativeMouthSpeech.buf', dtype='<f4').reshape(-1, 10)
    triangles = np.fromfile(HERE/'NativeMouth.ib', dtype='<u2').reshape(-1, 3)
    assert neutral.shape == speech.shape == (877, 10) and triangles.shape == (1338, 3)
    assert np.isfinite(neutral).all() and np.isfinite(speech).all() and triangles.max() < 877
    pos = np.fromfile(MOD/'TravelerGirlPosition.buf', dtype='<f4').reshape(-1, 10)
    body = np.fromfile(MOD/'TravelerGirlBody.ib', dtype='<u4')
    assert pos.shape == (78588, 10)
    groups = components(triangles)
    assert [len(g) for g in groups[:4]] == [265, 265, 109, 100]
    source_skin = subset(triangles, np.concatenate(groups[:2]))
    source_oral = subset(triangles, groups[2])
    source_tongue = subset(triangles, groups[3])
    upper_teeth = subset(triangles, np.arange(639, 703))
    lower_teeth = subset(triangles, np.arange(703, 777))
    native_lip = lip_boundary(neutral[:, :3], source_skin, True)
    skin_tri = body[7968:14478].reshape(-1, 3)
    denia_lip = lip_boundary(pos[:, :3], skin_tri)
    lip_ids = np.unique(denia_lip)
    lip = pos[lip_ids, :3]
    native_lip_pos = neutral[np.unique(native_lip), :3]
    native_face_coordinates = np.stack((-neutral[:, 2], -neutral[:, 0], neutral[:, 1]), axis=1)
    native_upper, native_lower = lip_arcs(native_face_coordinates, native_lip)
    denia_upper, denia_lower = lip_arcs(pos[:, :3], denia_lip)
    lip_y, lip_z = lip[:, 1].mean(), lip[:, 2].mean()
    native_lip_y = -native_lip_pos[:, 0].mean()
    native_nose = neutral[np.argmax(neutral[:, 1]), :3]
    skin_ids = np.unique(skin_tri)
    denia_nose = pos[skin_ids[np.argmax(pos[skin_ids, 2])], :3]
    native_y = [-neutral[:, 0].max(), native_lip_y, -native_nose[0], .0635, .1743269]
    denia_y = [pos[skin_ids, 1].min(), lip_y, denia_nose[1], 1.37234, pos[skin_ids, 1].max()]
    assert np.diff(native_y).min() > 0 and np.diff(denia_y).min() > 0
    sx = float(abs(lip[:, 0]).max()/abs(native_lip_pos[:, 2]).max())
    sy = float((lip_y-denia_y[0])/(native_lip_y-native_y[0]))
    sz = float((denia_nose[2]-lip_z)/(native_nose[1]-native_lip_pos[:, 1].mean()))
    warped = np.empty((877, 3))
    side = -neutral[:, 2]
    widen = np.clip((abs(side)-.015)/.05, 0, 1)
    warped[:, 0] = side*(sx+(.847-sx)*widen)
    warped[:, 1] = np.interp(-neutral[:, 0], native_y, denia_y)
    warped[:, 2] = lip_z+(neutral[:, 1]-native_lip_pos[:, 1].mean())*sz
    # Fit the two lip arcs separately; a nearest point on a closed thin ring crosses lips.
    lip_roles = {int(i): native_upper for i in denia_upper}
    lip_roles.update({int(i): native_lower for i in denia_lower[1:-1]})
    for native_arc, denia_arc in [(native_upper, denia_upper), (native_lower, denia_lower)]:
        d = denia_arc[np.argsort(pos[denia_arc, 0])]
        for i in native_arc:
            x = native_face_coordinates[i, 0]*sx
            warped[i, 0] = x
            warped[i, 1] = np.interp(x, pos[d, 0], pos[d, 1])
            warped[i, 2] = np.interp(x, pos[d, 0], pos[d, 2])
    rows, distances, counts = [], [], {}

    def add(ids, source, donor_points, scale, label, lip_seam=False):
        counts[label] = counts.get(label, 0) + len(ids)
        for dest in ids:
            q = pos[dest, :3]
            tris = source
            if lip_seam or dest in lip_ids:
                top = denia_upper[np.argsort(pos[denia_upper, 0])]
                low = denia_lower[np.argsort(pos[denia_lower, 0])]
                middle = (np.interp(q[0], pos[top, 0], pos[top, 1]) + np.interp(q[0], pos[low, 0], pos[low, 1]))/2
                arc = lip_roles.get(int(dest), native_upper if q[1] >= middle else native_lower)
                donors, weights = curve_binding(q[0]/sx, native_face_coordinates, arc)
                distance = float(np.linalg.norm(q-weights@warped[donors]))
            else:
                if label == 'skin' and abs(q[0]) < .025 and abs(q[1]-lip_y) < .018:
                    native_mid = -neutral[tris, 0].mean(1)
                    # Keep dense Denia vertices on the same side of the narrow native opening.
                    tris = tris[native_mid >= native_lip_y] if q[1] >= lip_y else tris[native_mid <= native_lip_y]
                donors, weights, distance = closest(q, donor_points, tris)
            influence = 1.
            if label == 'skin':
                influence = float(np.clip((1.37-q[1])/.015, 0, 1))
            rows.append(np.array([[dest, *donors], [*weights, 0], [*(np.array(scale)*influence), 0]]))
            distances.append(distance)

    add(skin_ids[pos[skin_ids, 1] < 1.37], source_skin, warped, [sx, sy, sz], 'skin')
    add(np.unique(body[2952:3000]), source_skin, warped, [sx, sy, sz], 'nose_outline')
    oral_tri = body[1530:2952].reshape(-1, 3)
    for group in components(oral_tri):
        mean_y = pos[group, 1].mean()
        if len(group) == 52 and pos[group, 0].max() < .0101:
            add(group, source_skin, warped, [sx, sy, sz], 'inner_lip', True)
            continue
        if len(group) == 75:
            donor, label = source_oral, 'cavity'
        elif mean_y < 1.330:
            donor, label = lower_teeth, 'lower_teeth'
        else:
            donor, label = upper_teeth, 'upper_teeth'
        ids = np.unique(donor)
        fitted = warped.copy()
        a, b = neutral[ids, :3], pos[group, :3]
        converted = np.stack((-a[:, 2], -a[:, 0], a[:, 1]), axis=1)
        # Keep both halves of the cavity in a single symmetric fitting space.
        minimum, maximum = b.min(0).copy(), b.max(0).copy()
        if label == 'cavity':
            minimum[0], maximum[0] = -.018301584, .018301584
        fitted[ids] = minimum+(converted-converted.min(0))/np.maximum(np.ptp(converted, axis=0), 1e-9)*(maximum-minimum)
        add(group, donor, fitted, [sx, sy, sz], label)
    tongue_ids = np.unique(body[3000:3798])
    source_ids = np.unique(source_tongue)
    a, b = neutral[source_ids, :3], pos[tongue_ids, :3]
    converted = np.stack((-a[:, 2], -a[:, 0], a[:, 1]), axis=1)
    fitted = warped.copy()
    fitted[source_ids] = b.min(0)+(converted-converted.min(0))/np.ptp(converted, axis=0)*np.ptp(b, axis=0)
    add(tongue_ids, source_tongue, fitted, [sx, sy, sz], 'tongue')
    mapping = np.array(rows, dtype='<f4')
    # Identical seam positions must receive identical displacements across materials.
    seam = {}
    for row in mapping:
        key = tuple(np.round(pos[int(row[0, 0]), :3], 6))
        if key in seam:
            row[0, 1:] = seam[key][0, 1:]
            row[1:] = seam[key][1:]
        else:
            seam[key] = row.copy()
    assert len(np.unique(mapping[:, 0, 0])) == len(mapping)
    assert (mapping[:, 1, :3] >= 0).all() and np.allclose(mapping[:, 1, :3].sum(1), 1)
    assert np.isfinite(mapping).all() and mapping[:, 0, 1:].max() < 877
    baseline = retarget(neutral, neutral, mapping)
    opened = retarget(speech, neutral, mapping)
    shifted = speech.copy(); shifted[:, :3] += [.02, -.03, .04]
    assert np.array_equal(baseline, pos)
    assert np.max(abs(retarget(shifted, neutral, mapping)-opened)) < 3e-7
    active = mapping[:, 0, 0].astype(int)
    unchanged = np.ones(len(pos), dtype=bool); unchanged[active] = False
    assert np.array_equal(opened[unchanged], pos[unchanged])
    assert np.array_equal(opened[:, 3:], pos[:, 3:])
    assert np.isfinite(opened).all()
    lip_changes = opened[lip_ids, :3]-pos[lip_ids, :3]
    assert np.linalg.norm(lip_changes, axis=1).max() > .002, 'Speech did not reach the lips'
    (MOD/'MouthMap.buf').write_bytes(mapping.tobytes())
    (MOD/'MouthNeutral.buf').write_bytes(neutral.tobytes())
    cache = HERE.parents[2]/'.cache/LumineDeniaRed/face-animation'
    cache.mkdir(parents=True, exist_ok=True)
    opened.tofile(cache/'CapturedSpeechPreview.buf')
    widths = np.linspace(-.008, .008, 17)
    def lip_height(arc, points):
        order = arc[np.argsort(pos[arc, 0])]
        return np.interp(widths, pos[order, 0], points[order, 1])
    gap = lip_height(denia_upper, opened)-lip_height(denia_lower, opened)
    assert gap.min() > 0, 'Upper and lower lips crossed in the captured expression'
    edges = np.concatenate((skin_tri[:, [0, 1]], skin_tri[:, [1, 2]], skin_tri[:, [2, 0]]))
    rest_length = np.linalg.norm(pos[edges[:, 0], :3]-pos[edges[:, 1], :3], axis=1)
    new_length = np.linalg.norm(opened[edges[:, 0], :3]-opened[edges[:, 1], :3], axis=1)
    edge_ratio = new_length[rest_length > .0001]/rest_length[rest_length > .0001]
    report = {'candidate': 'v0.20', 'date': '2026-10-16', 'status': 'offline_mapping_checks_only_runtime_game_unverified',
              'native_vertices': 877, 'mapped_vertices': len(mapping), 'counts': counts,
              'native_to_denia_displacement': '(-nativeZ, -nativeX, nativeY) * anatomical scale',
              'scale': [sx, sy, sz], 'anchors': [130, 239, 463],
              'neutral_exactly_preserves_rest': True, 'rigid_translation_invariant': True,
              'body_hair_eyes_unchanged': True, 'normals_uv_and_tangents_unchanged': True,
              'lip_max_speech_displacement_m': float(np.linalg.norm(lip_changes, axis=1).max()),
              'captured_expression_upper_lower_lips_do_not_cross': True,
              'central_lip_gap_min_m': float(gap.min()),
              'skin_edge_length_ratio_max': float(edge_ratio.max()),
              'closest_surface_distance_max_m': max(distances),
              'position_sha256': hashlib.sha256((MOD/'TravelerGirlPosition.buf').read_bytes()).hexdigest(),
              'native_neutral_sha256': hashlib.sha256(neutral.tobytes()).hexdigest(),
              'map_sha256': hashlib.sha256(mapping.tobytes()).hexdigest(),
              'latency_frames': 1, 'game_tested': False,
              'limits': 'Two captured expressions validate the transfer, not all phonemes. Rest normals retained; eyes/brows remain the accepted static Denia geometry.'}
    (HERE/'Validation.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    build()
