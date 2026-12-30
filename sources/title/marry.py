import copy
import hashlib
import math
import multiprocessing as mp
import os
import pickle
import sys
import time
from collections import defaultdict

import numpy as np
from fontTools.otlLib.builder import buildStatTable
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables._f_v_a_r import Axis, NamedInstance
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphCoordinates
from fontTools.ttLib.tables._g_v_a_r import TupleVariation
from fontTools.varLib.iup import iup_delta_optimize
from fontTools.varLib.models import VariationModel
from scipy.optimize import linear_sum_assignment
from shapely.geometry import Polygon

def ang_diff(a, b):
    return abs((a - b + 180.0) % 360.0 - 180.0)

def signed_area(pts):
    if len(pts) < 3:
        return 0.0
    return 0.5 * float(np.sum(pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1]))

def poly_metrics(pts):
    v1 = pts - np.roll(pts, 1, axis=0)
    v2 = np.roll(pts, -1, axis=0) - pts
    l1 = np.hypot(v1[:, 0], v1[:, 1])
    l2 = np.hypot(v2[:, 0], v2[:, 1])
    dot = np.sum(v1 * v2, axis=1)
    cross = v1[:, 0] * v2[:, 1] - v1[:, 1] * v2[:, 0]
    ang = np.degrees(np.arctan2(cross, dot))
    dir_in = np.degrees(np.arctan2(v1[:, 1], v1[:, 0]))
    dir_out = np.degrees(np.arctan2(v2[:, 1], v2[:, 0]))
    return v1, v2, l1, l2, ang, dir_in, dir_out

def pt_to_segs_max_dist(points, seg_a, seg_b):
    ab = seg_b - seg_a
    ab2 = np.sum(ab * ab, axis=1)
    ap = points[:, None, :] - seg_a[None, :, :]
    dot = np.sum(ap * ab[None, :, :], axis=2)
    safe = np.where(ab2 > 1e-12, ab2, 1.0)
    t = np.where(ab2[None, :] > 1e-12, np.clip(dot / safe[None, :], 0.0, 1.0), 0.0)
    proj = seg_a[None, :, :] + t[:, :, None] * ab[None, :, :]
    d2 = np.sum((points[:, None, :] - proj) ** 2, axis=2)
    return float(np.sqrt(np.min(d2, axis=1)).max())

def polyline_hausdorff(p1, p2):
    def samp(p):
        return p if len(p) == 1 else np.vstack([p, 0.5 * (p[:-1] + p[1:])])
    s1, s2 = samp(p1), samp(p2)
    d12 = pt_to_segs_max_dist(s1, p2[:-1], p2[1:]) if len(p2) >= 2 else float(np.max(np.hypot(s1[:, 0] - p2[0, 0], s1[:, 1] - p2[0, 1])))
    d21 = pt_to_segs_max_dist(s2, p1[:-1], p1[1:]) if len(p1) >= 2 else float(np.max(np.hypot(s2[:, 0] - p1[0, 0], s2[:, 1] - p1[0, 1])))
    return max(d12, d21)

def closed_hausdorff(c1, c2):
    return polyline_hausdorff(np.vstack([c1, c1[0:1]]), np.vstack([c2, c2[0:1]]))

def arc_len_param(pts):
    m = len(pts)
    if m <= 1:
        return np.array([0.0])
    diffs = np.diff(pts, axis=0)
    lens = np.hypot(diffs[:, 0], diffs[:, 1])
    tot = float(lens.sum())
    if tot < 1e-9:
        return np.linspace(0.0, 1.0, m)
    u = np.concatenate([[0.0], np.cumsum(lens) / tot])
    u[-1] = 1.0
    return u

def extract_open_span(pts, i0, i1):
    if i0 == i1:
        return np.vstack([pts[i0:], pts[:i0 + 1]])
    if i1 > i0:
        return pts[i0:i1 + 1].copy()
    return np.vstack([pts[i0:], pts[:i1 + 1]])

def extract_glyph_contours(font, gname):
    glyf = font['glyf']
    g = glyf[gname]
    if g.numberOfContours == 0:
        return []
    if g.isComposite():
        gset = font.getGlyphSet()
        pen = DecomposingRecordingPen(gset)
        gset[gname].draw(pen)
        contours = []
        cur_pts = []
        cur_flags = []
        for op, args in pen.value:
            if op == 'moveTo':
                if cur_pts:
                    contours.append((np.array(cur_pts, dtype=float), np.array(cur_flags, dtype=np.uint8)))
                cur_pts = [args[0]]
                cur_flags = [1]
            elif op == 'lineTo':
                cur_pts.append(args[0])
                cur_flags.append(1)
            elif op == 'qCurveTo':
                for p in args[:-1]:
                    cur_pts.append(p)
                    cur_flags.append(0)
                if args[-1] is not None:
                    cur_pts.append(args[-1])
                    cur_flags.append(1)
            elif op in ('closePath', 'endPath'):
                if cur_pts:
                    if len(cur_pts) > 1 and cur_pts[0] == cur_pts[-1] and cur_flags[0] == cur_flags[-1]:
                        cur_pts.pop()
                        cur_flags.pop()
                    if cur_pts:
                        contours.append((np.array(cur_pts, dtype=float), np.array(cur_flags, dtype=np.uint8)))
                cur_pts = []
                cur_flags = []
        return contours

    coords, ends, flags = g.getCoordinates(glyf)
    res = []
    s = 0
    for e in ends:
        pts = np.array(coords[s:e + 1], dtype=float)
        fls = np.array([int(f) & 1 for f in flags[s:e + 1]], dtype=np.uint8)
        if len(pts) > 0:
            res.append((pts, fls))
        s = e + 1
    return res

def tt_contour_to_segments(pts, flags, keep_zero=False):
    n = len(pts)
    if n == 0:
        return []
    on_idx = [i for i in range(n) if flags[i] & 1]
    if not on_idx:

        segs = []
        for i in range(n):
            q_prev = pts[(i - 1) % n]
            q = pts[i]
            q_next = pts[(i + 1) % n]
            p0 = 0.5 * (q_prev + q)
            p1 = 0.5 * (q + q_next)
            segs.append(('Q', p0, q, p1))
        return segs

    r = on_idx[0]
    pts = np.roll(pts, -r, axis=0)
    flags = np.roll(flags, -r)
    segs = []
    i = 0
    while i < n:
        p0 = pts[i]
        j = (i + 1) % n
        if flags[j] & 1:
            p1 = pts[j]
            if keep_zero or math.hypot(p1[0] - p0[0], p1[1] - p0[1]) > 1e-9:
                segs.append(('L', p0.copy(), p1.copy()))
            i += 1
        else:

            offs = []
            k = i + 1
            while k < n and not (flags[k] & 1):
                offs.append(pts[k])
                k += 1
            p_end = pts[k % n]
            cur_p = p0.copy()
            for oi, q in enumerate(offs):
                if oi < len(offs) - 1:
                    mid = 0.5 * (q + offs[oi + 1])
                    segs.append(('Q', cur_p, q.copy(), mid))
                    cur_p = mid
                else:
                    segs.append(('Q', cur_p, q.copy(), p_end.copy()))
            i = k
    return segs

def flatten_tt_contour(pts, flags, steps_per_quad=24):
    if np.all(flags & 1):

        if len(pts) > 1:
            nxt = np.roll(pts, -1, axis=0)
            keep = np.hypot(nxt[:, 0] - pts[:, 0], nxt[:, 1] - pts[:, 1]) > 1e-6
            pts = pts[keep]
        return pts
    segs = tt_contour_to_segments(pts, flags)
    out = []
    t = np.linspace(0.0, 1.0, steps_per_quad + 1)[:-1]
    om = 1.0 - t
    w0 = om * om
    w1 = 2.0 * t * om
    w2 = t * t
    for seg in segs:
        if seg[0] == 'L':
            out.append(seg[1])
        else:
            _, p0, q, p1 = seg
            pts_q = w0[:, None] * p0 + w1[:, None] * q + w2[:, None] * p1
            out.extend(pts_q)
    arr = np.array(out, dtype=float)
    if len(arr) > 1:
        nxt = np.roll(arr, -1, axis=0)
        arr = arr[np.hypot(nxt[:, 0] - arr[:, 0], nxt[:, 1] - arr[:, 1]) > 1e-6]
    return arr

def segments_to_tt_multi(segs_by_m):
    M = len(segs_by_m)
    n = len(segs_by_m[0])

    drop_on = [False] * n
    for i in range(n):
        if all(segs_by_m[m][(i - 1) % n][0] == 'Q' and segs_by_m[m][i][0] == 'Q' for m in range(M)):
            implied_ok = True
            for m in range(M):
                q_prev = np.round(segs_by_m[m][(i - 1) % n][2])
                p_on = segs_by_m[m][i][1]
                q_next = np.round(segs_by_m[m][i][2])
                mid = 0.5 * (q_prev + q_next)
                if math.hypot(mid[0] - p_on[0], mid[1] - p_on[1]) > 0.25:
                    implied_ok = False
                    break
            if implied_ok:
                drop_on[i] = True
    res = []
    for m in range(M):
        coords = []
        flags = []
        for i, seg in enumerate(segs_by_m[m]):
            if seg[0] == 'L':
                coords.append(np.round(seg[1]))
                flags.append(1)
            else:
                if not drop_on[i]:
                    coords.append(np.round(seg[1]))
                    flags.append(1)
                coords.append(np.round(seg[2]))
                flags.append(0)
        res.append((np.array(coords, dtype=float), np.array(flags, dtype=np.uint8)))
    return res

def split_quad_at(p0, q, p1, t=0.5):
    q0 = (1.0 - t) * p0 + t * q
    q1 = (1.0 - t) * q + t * p1
    m = (1.0 - t) * q0 + t * q1
    return ('Q', p0, q0, m), ('Q', m, q1, p1)

def seg_length_approx(seg):
    if seg[0] == 'L':
        return math.hypot(seg[2][0] - seg[1][0], seg[2][1] - seg[1][1])
    _, p0, q, p1 = seg
    chord = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    poly = math.hypot(q[0] - p0[0], q[1] - p0[1]) + math.hypot(p1[0] - q[0], p1[1] - q[1])
    return 0.5 * (chord + poly)

def seg_tangents(seg):
    if seg[0] == 'L':
        v = seg[2] - seg[1]
        d = math.degrees(math.atan2(v[1], v[0]))
        return d, d
    _, p0, q, p1 = seg
    v_in = q - p0
    if math.hypot(v_in[0], v_in[1]) < 1e-6:
        v_in = p1 - p0
    v_out = p1 - q
    if math.hypot(v_out[0], v_out[1]) < 1e-6:
        v_out = p1 - p0
    return math.degrees(math.atan2(v_in[1], v_in[0])), math.degrees(math.atan2(v_out[1], v_out[0]))

def reverse_segments(segs):
    rev = []
    for seg in reversed(segs):
        if seg[0] == 'L':
            rev.append(('L', seg[2].copy(), seg[1].copy()))
        else:
            rev.append(('Q', seg[3].copy(), seg[2].copy(), seg[1].copy()))
    return rev

def marry_quadratic_contours_multi(raw_contours):
    M = len(raw_contours)
    segs_list = [tt_contour_to_segments(p, f) for p, f in raw_contours]
    flat_list = [flatten_tt_contour(p, f, 8) for p, f in raw_contours]
    ref_area = signed_area(flat_list[0])
    for m in range(1, M):
        if signed_area(flat_list[m]) * ref_area < 0:
            segs_list[m] = reverse_segments(segs_list[m])
            flat_list[m] = flat_list[m][::-1].copy()

    def seg_corners(segs):
        n = len(segs)
        pts = np.array([s[1] for s in segs], dtype=float)
        din = np.zeros(n)
        dout = np.zeros(n)
        ang = np.zeros(n)
        for i in range(n):
            _, d_in = seg_tangents(segs[(i - 1) % n])
            d_out, _ = seg_tangents(segs[i])
            din[i] = d_in
            dout[i] = d_out
            d = (d_out - d_in + 180.0) % 360.0 - 180.0
            ang[i] = d
        corners = [i for i in range(n) if abs(ang[i]) >= 22.0]
        return pts, corners, ang, din, dout

    info = [seg_corners(s) for s in segs_list]

    if all(len(inf[1]) == 0 for inf in info):
        def split_at_cardinals(segs):

            refined = []
            for seg in segs:
                if seg[0] == 'L':
                    refined.append(seg)
                    continue
                _, p0, q, p1 = seg
                ts = []
                for axis in (0, 1):
                    denom = p0[axis] - 2.0 * q[axis] + p1[axis]
                    if abs(denom) > 1e-9:
                        t = (p0[axis] - q[axis]) / denom
                        if 0.02 < t < 0.98:
                            ts.append(t)
                ts.sort()
                cur = seg
                prev_t = 0.0
                for t in ts:
                    lt = (t - prev_t) / (1.0 - prev_t)
                    if 0.02 < lt < 0.98:
                        s_a, s_b = split_quad_at(cur[1], cur[2], cur[3], lt)
                        refined.append(s_a)
                        cur = s_b
                        prev_t = t
                refined.append(cur)

            pts = np.array([s[1] for s in refined], dtype=float)
            area = signed_area(pts)
            specs = [(1, +1), (0, -1), (1, -1), (0, +1)] if area > 0 else [(1, +1), (0, +1), (1, -1), (0, -1)]
            idxs = [int(np.argmax(pts[:, ax] * sgn)) for ax, sgn in specs]
            return refined, idxs

        ref_segs = []
        ref_idxs = []
        for s in segs_list:
            rs, idxs = split_at_cardinals(s)
            ref_segs.append(rs)
            ref_idxs.append(idxs)

        out_segs = [[] for _ in range(M)]
        for k in range(4):
            spans = []
            for m in range(M):
                rs = ref_segs[m]
                ia, ib = ref_idxs[m][k], ref_idxs[m][(k + 1) % 4]
                sp = rs[ia:ib] if ib > ia else (rs[ia:] + rs[:ib])
                if not sp:
                    pt = rs[ia][1]
                    sp = [('L', pt.copy(), pt.copy())]
                spans.append(sp)
            matched = equalize_quad_spans(spans)
            for m in range(M):
                out_segs[m].extend(matched[m])
        return segments_to_tt_multi(out_segs)

    pts0, c0, ang0, din0, dout0 = info[0]
    if len(c0) == 0:

        out_segs = []
        spans = []
        for m in range(M):
            pts_m = np.array([s[1] for s in segs_list[m]], dtype=float)
            st = int(np.argmax(pts_m[:, 1]))
            spans.append(segs_list[m][st:] + segs_list[m][:st])
        matched = equalize_quad_spans(spans)
        return segments_to_tt_multi(matched)

    corner_maps = [{i: c0[i] for i in range(len(c0))}]
    for m in range(1, M):
        ptsm, cm, angm, dinm, doutm = info[m]
        if len(cm) == 0:

            tot_m = sum(seg_length_approx(s) for s in segs_list[m])
            cmap = {}
            for i in range(len(c0)):
                cmap[i] = int(round(i / len(c0) * len(segs_list[m]))) % len(segs_list[m])
            corner_maps.append(cmap)
            continue
        ops, _ = align_corners_cyclic(pts0, c0, ang0, din0, dout0, ptsm, cm, angm, dinm, doutm)
        cmap = {}
        for op in ops:
            if op[0] == 'M':
                cmap[op[1]] = cm[op[2]]
            elif op[0] == 'B0':
                cmap[op[1]] = cm[op[3]]
                cmap[op[2]] = cm[op[3]]
            elif op[0] == 'B1':
                cmap[op[1]] = cm[op[2]]
        corner_maps.append(cmap)

    common_i = [i for i in range(len(c0)) if all(i in corner_maps[m] for m in range(M))]
    if not common_i:
        spans = []
        for m in range(M):
            pts_m = np.array([s[1] for s in segs_list[m]], dtype=float)
            st = int(np.argmax(pts_m[:, 1]))
            spans.append(segs_list[m][st:] + segs_list[m][:st])
        matched = equalize_quad_spans(spans)
        return segments_to_tt_multi(matched)

    out_segs = [[] for _ in range(M)]
    nc = len(common_i)
    for k in range(nc):
        ia_key = common_i[k]
        ib_key = common_i[(k + 1) % nc]
        spans = []
        for m in range(M):
            sm = segs_list[m]
            ia = corner_maps[m][ia_key]
            ib = corner_maps[m][ib_key]
            if ia == ib:
                if nc == 1:
                    sp = sm[ia:] + sm[:ia]
                else:
                    pt = sm[ia][1]
                    sp = [('L', pt.copy(), pt.copy())]
            elif ib > ia:
                sp = sm[ia:ib]
            else:
                sp = sm[ia:] + sm[:ib]
            spans.append(sp)
        matched = equalize_quad_spans(spans)
        for m in range(M):
            out_segs[m].extend(matched[m])
    return segments_to_tt_multi(out_segs)

def equalize_quad_spans(spans):
    if all(len(sp) == 1 and sp[0][0] == 'L' for sp in spans):
        return spans

    q_spans = []
    for sp in spans:
        qs = []
        for seg in sp:
            if seg[0] == 'L':
                qs.append(('Q', seg[1].copy(), 0.5 * (seg[1] + seg[2]), seg[2].copy()))
            else:
                qs.append(('Q', seg[1].copy(), seg[2].copy(), seg[3].copy()))
        q_spans.append(qs)
    target_n = max(len(qs) for qs in q_spans)
    for m in range(len(q_spans)):
        qs = q_spans[m]
        while len(qs) < target_n:

            idx = max(range(len(qs)), key=lambda i: seg_length_approx(qs[i]))
            s_a, s_b = split_quad_at(qs[idx][1], qs[idx][2], qs[idx][3], 0.5)
            qs = qs[:idx] + [s_a, s_b] + qs[idx + 1:]
        q_spans[m] = qs
    return q_spans

def build_nesting_tree(flat_contours):
    n = len(flat_contours)
    areas = [signed_area(c) for c in flat_contours]
    polys = [Polygon(c) if len(c) >= 3 else Polygon() for c in flat_contours]
    parents = [-1] * n
    order = sorted(range(n), key=lambda i: abs(areas[i]))
    for i in order:
        if polys[i].is_empty:
            continue
        p_pt = polys[i].representative_point()
        best = -1
        best_a = float('inf')
        for j in range(n):
            if i == j or abs(areas[j]) <= abs(areas[i]) or areas[i] * areas[j] > 0:
                continue
            if not polys[j].is_empty and polys[j].contains(p_pt) and abs(areas[j]) < best_a:
                best_a = abs(areas[j])
                best = j
        parents[i] = best
    children = [[] for _ in range(n)]
    roots = []
    for i, p in enumerate(parents):
        if p == -1:
            roots.append(i)
        else:
            children[p].append(i)
    return parents, children, roots, areas, polys

def subtree_sig(children, u):
    return tuple(sorted(subtree_sig(children, v) for v in children[u]))

def pair_contours_two(cs0, cs1):
    if len(cs0) != len(cs1):
        return None
    if not cs0:
        return []
    p0, ch0, r0, a0, poly0 = build_nesting_tree(cs0)
    p1, ch1, r1, a1, poly1 = build_nesting_tree(cs1)
    if len(r0) != len(r1):
        return None
    all0 = np.vstack(cs0)
    g0_min, g0_max = all0.min(axis=0), all0.max(axis=0)
    all1 = np.vstack(cs1)
    g1_min, g1_max = all1.min(axis=0), all1.max(axis=0)
    g0_span = np.maximum(g0_max - g0_min, 1.0)
    g1_span = np.maximum(g1_max - g1_min, 1.0)

    def norm_feat(pts, bmin, bspan):
        pmin, pmax = pts.min(axis=0), pts.max(axis=0)
        return (0.5 * (pmin + pmax) - bmin) / bspan, (pmax - pmin) / bspan

    pairs = []

    def match_level(nodes0, nodes1, ref_min0, ref_span0, ref_min1, ref_span1):
        if len(nodes0) != len(nodes1):
            return False
        m = len(nodes0)
        if m == 0:
            return True
        sigs0 = [subtree_sig(ch0, u) for u in nodes0]
        sigs1 = [subtree_sig(ch1, v) for v in nodes1]
        if sorted(sigs0) != sorted(sigs1):
            return False
        cost = np.full((m, m), 1e9)
        f0 = [norm_feat(cs0[u], ref_min0, ref_span0) for u in nodes0]
        f1 = [norm_feat(cs1[v], ref_min1, ref_span1) for v in nodes1]
        for i in range(m):
            for j in range(m):
                if sigs0[i] != sigs1[j]:
                    continue
                c0, s0 = f0[i]
                c1, s1 = f1[j]
                d_c = math.hypot(c0[0] - c1[0], c0[1] - c1[1])
                d_s = abs(s0[0] - s1[0]) + abs(s0[1] - s1[1])
                if poly0[nodes0[i]].is_valid and poly1[nodes1[j]].is_valid:
                    inter = poly0[nodes0[i]].intersection(poly1[nodes1[j]]).area
                    union = poly0[nodes0[i]].union(poly1[nodes1[j]]).area
                    iou = inter / max(union, 1.0)
                else:
                    iou = 0.0
                cost[i, j] = d_c + 0.5 * d_s - 0.25 * iou
        ri, ci = linear_sum_assignment(cost)
        for r, c in zip(ri, ci):
            if cost[r, c] >= 1e8:
                return False
            u, v = nodes0[r], nodes1[c]
            pairs.append((u, v))
            if ch0[u]:
                b0min = cs0[u].min(axis=0)
                b0span = np.maximum(cs0[u].max(axis=0) - b0min, 1.0)
                b1min = cs1[v].min(axis=0)
                b1span = np.maximum(cs1[v].max(axis=0) - b1min, 1.0)
                if not match_level(ch0[u], ch1[v], b0min, b0span, b1min, b1span):
                    return False
        return True

    if not match_level(r0, r1, g0_min, g0_span, g1_min, g1_span):
        return None
    return pairs

def pair_contours_multi(flat_contours_by_master):
    M = len(flat_contours_by_master)
    if M == 1:
        return [(i,) for i in range(len(flat_contours_by_master[0]))]
    maps = []
    for m in range(1, M):
        pairs = pair_contours_two(flat_contours_by_master[0], flat_contours_by_master[m])
        if pairs is None:
            return None
        maps.append(dict(pairs))

    n0 = len(flat_contours_by_master[0])
    return [tuple([i0] + [mp_[i0] for mp_ in maps]) for i0 in range(n0)]

def clean_polyline(pts, col_ang_deg=0.20, dist_tol=0.08, micro_len=3.0):
    pts = [p.copy() for p in pts]
    changed = True
    while changed and len(pts) > 3:
        changed = False
        i = 0
        while i < len(pts) and len(pts) > 3:
            n = len(pts)
            p0 = pts[(i - 1) % n]
            p1 = pts[i]
            p2 = pts[(i + 1) % n]
            v1 = p1 - p0
            v2 = p2 - p1
            l1 = math.hypot(v1[0], v1[1])
            l2 = math.hypot(v2[0], v2[1])
            if l1 < 1e-6 or l2 < 1e-6:
                pts.pop(i)
                changed = True
                continue
            vc = p2 - p0
            lc = math.hypot(vc[0], vc[1])
            if lc < 1e-6:
                pts.pop(i)
                changed = True
                continue
            perp = abs((p1[0] - p0[0]) * vc[1] - (p1[1] - p0[1]) * vc[0]) / lc
            dot = v1[0] * v2[0] + v1[1] * v2[1]
            cross = v1[0] * v2[1] - v1[1] * v2[0]
            ang = abs(math.degrees(math.atan2(cross, dot)))
            proj = ((p1[0] - p0[0]) * vc[0] + (p1[1] - p0[1]) * vc[1]) / lc
            between = (-0.5 <= proj <= lc + 0.5)
            if between and ang < col_ang_deg and perp <= dist_tol and dot > 0:
                pts.pop(i)
                changed = True
                continue
            if between and min(l1, l2) <= micro_len and perp <= dist_tol:
                pts.pop(i)
                changed = True
                continue
            i += 1
    return np.array(pts, dtype=float)

def detect_sharp_corners(pts):
    n = len(pts)
    v1, v2, l1, l2, ang, dir_in, dir_out = poly_metrics(pts)
    prev_a = np.roll(ang, 1)
    next_a = np.roll(ang, -1)
    prev2_a = np.roll(ang, 2)
    next2_a = np.roll(ang, -2)
    corners = []
    for i in range(n):
        a = abs(ang[i])

        sum_prev = prev_a[i] + (prev2_a[i] if l1[(i - 1) % n] < 22.0 else 0.0)
        sum_next = next_a[i] + (next2_a[i] if l2[(i + 1) % n] < 22.0 else 0.0)
        fillet_in = (l1[i] < 22.0 and ang[i] * sum_prev > 0 and abs(sum_prev) >= 10.0)
        fillet_out = (l2[i] < 22.0 and ang[i] * sum_next > 0 and abs(sum_next) >= 10.0)
        if a < 50.0 and (fillet_in or fillet_out):
            continue
        if a >= 38.0:
            corners.append(i)
        elif a >= 18.0 and min(l1[i], l2[i]) >= 22.0:
            p_same = abs(prev_a[i]) if ang[i] * prev_a[i] > 0 else 0.0
            n_same = abs(next_a[i]) if ang[i] * next_a[i] > 0 else 0.0
            if a > 2.8 * max(p_same, n_same, 2.0):
                corners.append(i)
        elif a >= 15.0 and max(l1[i], l2[i]) >= 120.0:

            if l2[i] >= 120.0:
                curve_turn = prev_a[i] + prev2_a[i] + ang[(i - 3) % n]
                if ang[i] * curve_turn < 0 and abs(curve_turn) >= 5.0:
                    corners.append(i)
            elif l1[i] >= 120.0:
                curve_turn = next_a[i] + next2_a[i] + ang[(i + 3) % n]
                if ang[i] * curve_turn < 0 and abs(curve_turn) >= 5.0:
                    corners.append(i)
    return corners, ang, dir_in, dir_out, l1, l2

def find_cardinal_landmarks(pts):
    n = len(pts)
    area = signed_area(pts)
    if area > 0:
        specs = [(1, +1, 180.0), (0, -1, -90.0), (1, -1, 0.0), (0, +1, 90.0)]
    else:
        specs = [(1, +1, 0.0), (0, +1, -90.0), (1, -1, 180.0), (0, -1, 90.0)]
    v2 = np.roll(pts, -1, axis=0) - pts
    l2 = np.hypot(v2[:, 0], v2[:, 1])
    d2 = np.degrees(np.arctan2(v2[:, 1], v2[:, 0]))
    marks = []
    for axis, sign, fdir in specs:
        vals = pts[:, axis] * sign
        vmax = float(vals.max())
        flat_edges = [
            i for i in range(n)
            if ang_diff(d2[i], fdir) <= 1.0 and vals[i] >= vmax - 2.0 and vals[(i + 1) % n] >= vmax - 2.0
        ]
        if flat_edges:
            best_e = max(flat_edges, key=lambda i: l2[i])
            if l2[best_e] >= 40.0 or (l2[best_e] >= 20.0 and l2[best_e] >= 1.5 * min(l2[(best_e - 1) % n], l2[(best_e + 1) % n])):
                marks.append((best_e, (best_e + 1) % n, True))
                continue
        ties = [i for i in range(n) if vals[i] >= vmax - 0.5]
        if len(ties) == 1:
            idx = ties[0]
        else:
            tset = set(ties)
            starts = [i for i in ties if (i - 1) % n not in tset]
            st = starts[0] if starts else ties[0]
            run = [st]
            cur = (st + 1) % n
            while cur in tset and len(run) < len(ties):
                run.append(cur)
                cur = (cur + 1) % n
            idx = run[len(run) // 2]
        marks.append((idx, idx, False))
    return marks

def align_corners_cyclic(pts0, corners0, ang0, din0, dout0, pts1, corners1, ang1, din1, dout1):
    p, q = len(corners0), len(corners1)
    b0min, b0max = pts0.min(axis=0), pts0.max(axis=0)
    b1min, b1max = pts1.min(axis=0), pts1.max(axis=0)
    s0 = np.maximum(b0max - b0min, 1.0)
    s1 = np.maximum(b1max - b1min, 1.0)
    np0 = (pts0[corners0] - b0min) / s0
    np1 = (pts1[corners1] - b1min) / s1
    perim0 = float(np.sum(np.hypot(np.diff(pts0[:, 0], append=pts0[0, 0]), np.diff(pts0[:, 1], append=pts0[0, 1]))))
    perim1 = float(np.sum(np.hypot(np.diff(pts1[:, 0], append=pts1[0, 0]), np.diff(pts1[:, 1], append=pts1[0, 1]))))

    def match_cost(i, j):
        ii, jj = corners0[i], corners1[j]
        da_in = ang_diff(din0[ii], din1[jj]) / 180.0
        da_out = ang_diff(dout0[ii], dout1[jj]) / 180.0
        dt = abs(ang0[ii] - ang1[jj]) / 180.0
        sign_pen = 3.0 if (ang0[ii] * ang1[jj] < 0) else 0.0
        dp = math.hypot(np0[i, 0] - np1[j, 0], np0[i, 1] - np1[j, 1])
        return 2.0 * (da_in + da_out) + 1.5 * dt + sign_pen + 1.5 * dp

    def flag_cost(pts, corners, ang, perim, idx, cnt):
        ia, ib = corners[idx], corners[(idx + 1) % cnt]
        net = abs(ang[ia] + ang[ib])
        if net > 30.0 or ang[ia] * ang[ib] > 0:
            return 1e9
        span = extract_open_span(pts, ia, ib)
        if len(span) > 4:
            return 1e9
        step_len = float(np.sum(np.hypot(np.diff(span[:, 0]), np.diff(span[:, 1]))))
        return 0.6 + 2.0 * (step_len / max(perim, 1.0)) + net / 60.0

    def bevel0_cost(i, j):
        ia, ib = corners0[i], corners0[(i + 1) % p]
        jj = corners1[j]
        if ang0[ia] * ang0[ib] <= 0:
            return 1e9
        span = extract_open_span(pts0, ia, ib)
        blen = float(np.sum(np.hypot(np.diff(span[:, 0]), np.diff(span[:, 1]))))
        if blen > 0.08 * perim0 or len(span) > 3:
            return 1e9
        da_in = ang_diff(din0[ia], din1[jj]) / 180.0
        da_out = ang_diff(dout0[ib], dout1[jj]) / 180.0
        dt = abs((ang0[ia] + ang0[ib]) - ang1[jj]) / 180.0
        dp = math.hypot(0.5 * (np0[i, 0] + np0[(i + 1) % p, 0]) - np1[j, 0],
                        0.5 * (np0[i, 1] + np0[(i + 1) % p, 1]) - np1[j, 1])
        return 0.8 + 2.0 * (da_in + da_out) + 1.5 * dt + 1.5 * dp

    def bevel1_cost(i, j):
        ii = corners0[i]
        ja, jb = corners1[j], corners1[(j + 1) % q]
        if ang1[ja] * ang1[jb] <= 0:
            return 1e9
        span = extract_open_span(pts1, ja, jb)
        blen = float(np.sum(np.hypot(np.diff(span[:, 0]), np.diff(span[:, 1]))))
        if blen > 0.08 * perim1 or len(span) > 3:
            return 1e9
        da_in = ang_diff(din0[ii], din1[ja]) / 180.0
        da_out = ang_diff(dout0[ii], dout1[jb]) / 180.0
        dt = abs(ang0[ii] - (ang1[ja] + ang1[jb])) / 180.0
        dp = math.hypot(np0[i, 0] - 0.5 * (np1[j, 0] + np1[(j + 1) % q, 0]),
                        np0[i, 1] - 0.5 * (np1[j, 1] + np1[(j + 1) % q, 1]))
        return 0.8 + 2.0 * (da_in + da_out) + 1.5 * dt + 1.5 * dp

    def skip_cost(ang_val):
        return 0.7 + 1.5 * (abs(ang_val) / 90.0)

    mc = [[match_cost(i, j) for j in range(q)] for i in range(p)]
    fc0 = [flag_cost(pts0, corners0, ang0, perim0, i, p) for i in range(p)]
    fc1 = [flag_cost(pts1, corners1, ang1, perim1, j, q) for j in range(q)]
    bc0 = [[bevel0_cost(i, j) for j in range(q)] for i in range(p)]
    bc1 = [[bevel1_cost(i, j) for j in range(q)] for i in range(p)]
    sc0 = [skip_cost(ang0[corners0[i]]) for i in range(p)]
    sc1 = [skip_cost(ang1[corners1[j]]) for j in range(q)]

    best_total = 1e18
    best_ops = None
    if p == q:
        for rot in range(q):
            tot = sum(mc[i][(rot + i) % q] for i in range(p))
            if tot < best_total:
                best_total = tot
                best_ops = [('M', i, (rot + i) % q) for i in range(p)]
        if best_total < 0.35 * p:
            return best_ops, best_total

    band = abs(p - q) + 4
    start0_cands = [0] if p <= 2 else [0, 1, 2]
    INF = 1e18
    for st0 in start0_cands:
        for rot in range(q):
            dp = [[INF] * (q + 1) for _ in range(p + 1)]
            bt = [[None] * (q + 1) for _ in range(p + 1)]
            dp[0][0] = 0.0
            for a in range(p + 1):
                b_lo = max(0, a - band)
                b_hi = min(q, a + band)
                i = (st0 + a) % p
                i_n = (st0 + a + 1) % p
                fc0_i = fc0[i]
                sc0_i = sc0[i]
                mc_i = mc[i]
                bc0_i = bc0[i]
                bc1_i = bc1[i]
                dp_a = dp[a]
                for b in range(b_lo, b_hi + 1):
                    cur = dp_a[b]
                    if cur >= best_total:
                        continue
                    j = (rot + b) % q
                    if a < p and b < q:
                        c = cur + mc_i[j]
                        if c < dp[a + 1][b + 1]:
                            dp[a + 1][b + 1] = c
                            bt[a + 1][b + 1] = ('M', a, b, i, j)
                    if a + 2 <= p and fc0_i < 1e8:
                        c = cur + fc0_i
                        if c < dp[a + 2][b]:
                            dp[a + 2][b] = c
                            bt[a + 2][b] = ('F0', a, b, i, i_n)
                    if b + 2 <= q:
                        fc1_j = fc1[j]
                        if fc1_j < 1e8:
                            c = cur + fc1_j
                            if c < dp[a][b + 2]:
                                dp[a][b + 2] = c
                                bt[a][b + 2] = ('F1', a, b, j, (rot + b + 1) % q)
                    if a + 2 <= p and b < q:
                        bc = bc0_i[j]
                        if bc < 1e8:
                            c = cur + bc
                            if c < dp[a + 2][b + 1]:
                                dp[a + 2][b + 1] = c
                                bt[a + 2][b + 1] = ('B0', a, b, i, i_n, j)
                    if a < p and b + 2 <= q:
                        bc = bc1_i[j]
                        if bc < 1e8:
                            c = cur + bc
                            if c < dp[a + 1][b + 2]:
                                dp[a + 1][b + 2] = c
                                bt[a + 1][b + 2] = ('B1', a, b, i, j, (rot + b + 1) % q)
                    if a < p:
                        c = cur + sc0_i
                        if c < dp[a + 1][b]:
                            dp[a + 1][b] = c
                            bt[a + 1][b] = ('S0', a, b, i)
                    if b < q:
                        c = cur + sc1[j]
                        if c < dp[a][b + 1]:
                            dp[a][b + 1] = c
                            bt[a][b + 1] = ('S1', a, b, j)
            if dp[p][q] < best_total:
                best_total = dp[p][q]
                ops = []
                a, b = p, q
                while a > 0 or b > 0:
                    step = bt[a][b]
                    ops.append((step[0],) + step[3:])
                    a, b = step[1], step[2]
                ops.reverse()
                best_ops = ops
    return best_ops, best_total

def is_straight_seg_in_span(span, idx):
    m = len(span) - 1
    v = span[idx + 1] - span[idx]
    L = math.hypot(v[0], v[1])
    if L < 25.0:
        return False
    adj = []
    if idx > 0:
        vp = span[idx] - span[idx - 1]
        adj.append(math.hypot(vp[0], vp[1]))
    if idx + 1 < m:
        vn = span[idx + 2] - span[idx + 1]
        adj.append(math.hypot(vn[0], vn[1]))
    if not adj:
        return True
    min_adj = min(adj)
    d = math.degrees(math.atan2(v[1], v[0]))
    is_hv = any(ang_diff(d, c) <= 0.5 for c in (0.0, 90.0, 180.0, -90.0))
    if is_hv and L >= 35.0 and L >= 1.8 * min_adj:
        return True
    if L >= 100.0 and L >= 3.0 * min_adj:
        return True
    return False

def find_tangent_point_idx(span, target_dir):
    if len(span) <= 2:
        return 0
    v = np.diff(span, axis=0)
    dirs = np.degrees(np.arctan2(v[:, 1], v[:, 0]))
    errs = [ang_diff(d, target_dir) for d in dirs]
    best_e = int(np.argmin(errs))
    if best_e == 0:
        return 0
    if best_e == len(dirs) - 1:
        return len(span) - 1
    return best_e if ang_diff(dirs[best_e - 1], target_dir) < ang_diff(dirs[best_e + 1], target_dir) else best_e + 1

def split_straight_legs_multi(spans):
    M = len(spans)
    if all(len(s) == 2 for s in spans):
        return [(spans, True)]

    def edge_dir(p, q):
        return math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))

    spans = list(spans)
    parts = []

    leads = [len(s) >= 3 and is_straight_seg_in_span(s, 0) for s in spans]
    if any(leads):
        ref_m = leads.index(True)
        ref_dir = edge_dir(spans[ref_m][0], spans[ref_m][1])
        ok = True
        for m in range(M):
            if len(spans[m]) < 2:
                ok = False
                break
            d_m = edge_dir(spans[m][0], spans[m][1])
            tol = 12.0 if leads[m] else 15.0
            if ang_diff(ref_dir, d_m) > tol:
                ok = False
                break
        if ok:
            lead_sub = []
            for m in range(M):
                if leads[m]:
                    lead_sub.append(spans[m][:2])
                    spans[m] = spans[m][1:]
                else:
                    lead_sub.append(np.vstack([spans[m][0:1], spans[m][0:1]]))
            parts.append((lead_sub, True))

    tail_part = None
    trails = [len(s) >= 3 and is_straight_seg_in_span(s, len(s) - 2) for s in spans]
    if any(trails):
        ref_m = trails.index(True)
        ref_dir = edge_dir(spans[ref_m][-2], spans[ref_m][-1])
        ok = True
        for m in range(M):
            if len(spans[m]) < 2:
                ok = False
                break
            d_m = edge_dir(spans[m][-2], spans[m][-1])
            tol = 12.0 if trails[m] else 15.0
            if ang_diff(ref_dir, d_m) > tol:
                ok = False
                break
        if ok:
            tail_sub = []
            for m in range(M):
                if trails[m]:
                    tail_sub.append(spans[m][-2:])
                    spans[m] = spans[m][:-1]
                else:
                    tail_sub.append(np.vstack([spans[m][-1:], spans[m][-1:]]))
            tail_part = (tail_sub, True)

    def find_interior_straights(sp):
        res = []
        for idx in range(1, len(sp) - 2):
            v = sp[idx + 1] - sp[idx]
            L = math.hypot(v[0], v[1])
            if L < 80.0:
                continue
            vp = sp[idx] - sp[idx - 1]
            vn = sp[idx + 2] - sp[idx + 1]
            if L >= 2.2 * max(math.hypot(vp[0], vp[1]), math.hypot(vn[0], vn[1])):
                res.append((idx, L, edge_dir(sp[idx], sp[idx + 1])))
        return res

    ints = [find_interior_straights(s) if len(s) >= 4 else [] for s in spans]
    if any(ints):

        best_cand = None
        for m in range(M):
            for idx, L, d in ints[m]:
                if best_cand is None or L > best_cand[1]:
                    best_cand = (m, L, d, idx)
        if best_cand is not None:
            ref_m, _, ref_dir, _ = best_cand
            left_s = []
            mid_s = []
            right_s = []
            ok = True
            for m in range(M):

                cands_m = [(idx, ang_diff(d, ref_dir)) for idx, _, d in ints[m] if ang_diff(d, ref_dir) <= 12.0]
                if cands_m:
                    idx_m = min(cands_m, key=lambda x: x[1])[0]
                    left_s.append(spans[m][:idx_m + 1])
                    mid_s.append(spans[m][idx_m:idx_m + 2])
                    right_s.append(spans[m][idx_m + 1:])
                elif len(spans[m]) >= 4:
                    km = find_tangent_point_idx(spans[m], ref_dir)
                    if 0 < km < len(spans[m]) - 1:
                        left_s.append(spans[m][:km + 1])
                        mid_s.append(np.vstack([spans[m][km:km + 1], spans[m][km:km + 1]]))
                        right_s.append(spans[m][km:])
                    else:
                        ok = False
                        break
                else:
                    ok = False
                    break
            if ok:
                parts.extend(split_straight_legs_multi(left_s))
                parts.append((mid_s, True))
                parts.extend(split_straight_legs_multi(right_s))
                if tail_part is not None:
                    parts.append(tail_part)
                return parts

    is_mid_str = all(len(s) == 2 for s in spans)
    parts.append((spans, is_mid_str))
    if tail_part is not None:
        parts.append(tail_part)
    return parts

def snap_point_on_seg(a, b, frac):
    dx, dy = b[0] - a[0], b[1] - a[1]
    px = a[0] + frac * dx
    py = a[1] + frac * dy
    rx, ry = round(px), round(py)
    if abs(px - rx) < 1e-6 and abs(py - ry) < 1e-6:
        return np.array([rx, ry], dtype=float)
    fx, fy = math.floor(px), math.floor(py)
    seg_l = math.hypot(dx, dy)
    best_pt = (rx, ry)
    best_sc = 1e18
    for cx in (fx, fx + 1):
        for cy in (fy, fy + 1):
            perp = abs((cx - a[0]) * dy - (cy - a[1]) * dx) / seg_l if seg_l > 1e-9 else math.hypot(cx - px, cy - py)
            sc = perp + 0.05 * math.hypot(cx - px, cy - py)
            if sc < best_sc:
                best_sc = sc
                best_pt = (cx, cy)
    return np.array(best_pt, dtype=float)

def eval_poly_grid_snap(pts, u_pts, u_query):
    m = len(pts)
    n = len(u_query)
    out = np.zeros((n, 2), dtype=float)
    out[0] = pts[0]
    out[-1] = pts[-1]
    if n <= 2:
        return out
    uq = u_query[1:-1]
    js = np.clip(np.searchsorted(u_pts, uq, side='right') - 1, 0, m - 2)
    du = u_pts[js + 1] - u_pts[js]
    frac = np.where(du > 1e-12, (uq - u_pts[js]) / np.maximum(du, 1e-12), 0.0)
    a = pts[js]
    b = pts[js + 1]
    ab = b - a
    px = a[:, 0] + frac * ab[:, 0]
    py = a[:, 1] + frac * ab[:, 1]
    seg_l = np.hypot(ab[:, 0], ab[:, 1])
    fx = np.floor(px)
    fy = np.floor(py)
    cx = np.stack([fx, fx + 1, fx, fx + 1], axis=0)
    cy = np.stack([fy, fy, fy + 1, fy + 1], axis=0)
    safe_l = np.where(seg_l > 1e-9, seg_l, 1.0)
    perp = np.where(
        seg_l[None, :] > 1e-9,
        np.abs((cx - a[None, :, 0]) * ab[None, :, 1] - (cy - a[None, :, 1]) * ab[None, :, 0]) / safe_l[None, :],
        np.hypot(cx - px[None, :], cy - py[None, :]),
    )
    score = perp + 0.05 * np.hypot(cx - px[None, :], cy - py[None, :])
    best_c = np.argmin(score, axis=0)
    idx = np.arange(n - 2)
    out[1:-1, 0] = cx[best_c, idx]
    out[1:-1, 1] = cy[best_c, idx]
    return out

def eval_cr_balanced(pts, u_pts, u_query, max_bow=0.40):
    m = len(pts)
    n = len(u_query)
    if m <= 2 or n <= 2:
        return eval_poly_grid_snap(pts, u_pts, u_query)
    out = np.zeros((n, 2), dtype=float)
    out[0] = pts[0]
    out[-1] = pts[-1]
    uq = u_query[1:-1]
    js = np.clip(np.searchsorted(u_pts, uq, side='right') - 1, 0, m - 2)
    du = u_pts[js + 1] - u_pts[js]
    tau = np.where(du > 1e-12, (uq - u_pts[js]) / np.maximum(du, 1e-12), 0.0)
    p1 = pts[js]
    p2 = pts[js + 1]
    p0 = np.where((js > 0)[:, None], pts[np.maximum(js - 1, 0)], 2.0 * p1 - p2)
    p3 = np.where((js + 2 < m)[:, None], pts[np.minimum(js + 2, m - 1)], 2.0 * p2 - p1)
    d01 = np.maximum(np.hypot(p1[:, 0] - p0[:, 0], p1[:, 1] - p0[:, 1]), 1e-6)
    d12 = np.maximum(np.hypot(p2[:, 0] - p1[:, 0], p2[:, 1] - p1[:, 1]), 1e-6)
    d23 = np.maximum(np.hypot(p3[:, 0] - p2[:, 0], p3[:, 1] - p2[:, 1]), 1e-6)
    t1 = d12[:, None] * ((p1 - p0) / d01[:, None] * d12[:, None] + (p2 - p1) / d12[:, None] * d01[:, None]) / (d01 + d12)[:, None]
    t2 = d12[:, None] * ((p2 - p1) / d12[:, None] * d23[:, None] + (p3 - p2) / d23[:, None] * d12[:, None]) / (d12 + d23)[:, None]
    t1 = np.where((js == 0)[:, None], p2 - p1, t1)
    t2 = np.where((js == m - 2)[:, None], p2 - p1, t2)
    t2_ = tau * tau
    t3_ = t2_ * tau
    p_cr = ((2 * t3_ - 3 * t2_ + 1)[:, None] * p1 + (t3_ - 2 * t2_ + tau)[:, None] * t1
            + (-2 * t3_ + 3 * t2_)[:, None] * p2 + (t3_ - t2_)[:, None] * t2)
    p_lin = (1.0 - tau)[:, None] * p1 + tau[:, None] * p2
    diff = p_cr - p_lin
    dl = np.hypot(diff[:, 0], diff[:, 1])
    scale = np.where(dl > max_bow, max_bow / np.maximum(dl, 1e-9), 1.0)
    target = p_lin + diff * scale[:, None]
    ab = p2 - p1
    seg_l = np.hypot(ab[:, 0], ab[:, 1])
    fx = np.floor(p_lin[:, 0])
    fy = np.floor(p_lin[:, 1])
    cx = np.stack([fx, fx + 1, fx, fx + 1], axis=0)
    cy = np.stack([fy, fy, fy + 1, fy + 1], axis=0)
    safe_l = np.where(seg_l > 1e-9, seg_l, 1.0)
    perp = np.where(
        seg_l[None, :] > 1e-9,
        np.abs((cx - p1[None, :, 0]) * ab[None, :, 1] - (cy - p1[None, :, 1]) * ab[None, :, 0]) / safe_l[None, :],
        np.hypot(cx - p_lin[None, :, 0], cy - p_lin[None, :, 1]),
    )
    d_targ = np.hypot(cx - target[None, :, 0], cy - target[None, :, 1])
    score = d_targ + np.where(perp > 0.52, 100.0 * perp, 0.0)
    best_c = np.argmin(score, axis=0)
    idx = np.arange(n - 2)
    out[1:-1, 0] = cx[best_c, idx]
    out[1:-1, 1] = cy[best_c, idx]
    return out

def align_monotonic_vertices(u_dense, u_sparse):
    N = len(u_dense) - 1
    K = len(u_sparse) - 1
    if K == 1:
        return [0, N]
    if K == N:
        return list(range(N + 1))
    INF = 1e18
    dp = np.full((K, N), INF)
    bt = np.zeros((K, N), dtype=int)
    for i in range(1, N - (K - 1) + 1):
        d = u_dense[i] - u_sparse[1]
        dp[1, i] = d * d
    for j in range(2, K):
        i_lo = j
        i_hi = N - (K - j)
        best_prev = INF
        best_pi = j - 1
        for i in range(i_lo, i_hi + 1):
            if dp[j - 1, i - 1] < best_prev:
                best_prev = dp[j - 1, i - 1]
                best_pi = i - 1
            d = u_dense[i] - u_sparse[j]
            dp[j, i] = best_prev + d * d
            bt[j, i] = best_pi
    best_last = int(np.argmin(dp[K - 1, K - 1:N])) + (K - 1)
    res = [0] * (K + 1)
    res[K] = N
    cur = best_last
    for j in range(K - 1, 0, -1):
        res[j] = cur
        cur = int(bt[j, cur])
    return res

def subdivide_sparse_to_dense(dense_pts, u_dense, sparse_pts, u_sparse):
    match_idx = align_monotonic_vertices(u_dense, u_sparse)
    N = len(dense_pts) - 1
    K = len(sparse_pts) - 1
    out_sparse = np.zeros((N + 1, 2), dtype=float)
    out_sparse[0] = sparse_pts[0]
    out_sparse[N] = sparse_pts[K]
    for j in range(K):
        i_a = match_idx[j]
        i_b = match_idx[j + 1]
        out_sparse[i_a] = sparse_pts[j]
        out_sparse[i_b] = sparse_pts[j + 1]
        if i_b > i_a + 1:
            du = u_dense[i_b] - u_dense[i_a]
            for k in range(i_a + 1, i_b):
                frac = (u_dense[k] - u_dense[i_a]) / du if du > 1e-12 else (k - i_a) / (i_b - i_a)
                out_sparse[k] = snap_point_on_seg(sparse_pts[j], sparse_pts[j + 1], frac)
    return out_sparse

def shared_density_grid_multi(u_list, N):
    t = np.linspace(0.0, 1.0, N + 1)
    acc = np.zeros(N + 1)
    for u in u_list:
        tu = np.linspace(0.0, 1.0, len(u))
        acc += np.interp(t, tu, u)
    uq = acc / len(u_list)
    du = np.diff(uq)
    if len(du) >= 3:
        du_sm = du.copy()
        du_sm[1:-1] = 0.2 * du[:-2] + 0.6 * du[1:-1] + 0.2 * du[2:]
        du_sm = np.maximum(du_sm, 0.25 / N)
        uq = np.concatenate([[0.0], np.cumsum(du_sm) / float(du_sm.sum())])
    uq[0] = 0.0
    uq[-1] = 1.0
    return uq

def span_pair_max_kink(p0, p1):
    n = len(p0)
    if n < 3:
        return 0.0

    def inner_turns(pts):
        v1 = pts[1:-1] - pts[:-2]
        v2 = pts[2:] - pts[1:-1]
        l1 = np.hypot(v1[:, 0], v1[:, 1])
        l2 = np.hypot(v2[:, 0], v2[:, 1])
        valid = (l1 > 1e-6) & (l2 > 1e-6)
        ang = np.degrees(np.arctan2(v1[:, 0] * v2[:, 1] - v1[:, 1] * v2[:, 0], np.sum(v1 * v2, axis=1)))
        return ang, valid

    a0, v0 = inner_turns(p0)
    a1, v1 = inner_turns(p1)
    smooth = v0 & v1 & (np.abs(a0) <= 30.0) & (np.abs(a1) <= 30.0)
    if not np.any(smooth):
        return 0.0
    mx = 0.0
    for t in (0.25, 0.5, 0.75):
        at, vt = inner_turns((1.0 - t) * p0 + t * p1)
        ok = smooth & vt
        if np.any(ok):
            ex = float(np.max(np.abs(at[ok]) - np.maximum(np.abs(a0[ok]), np.abs(a1[ok]))))
            if ex > mx:
                mx = ex
    return mx

def span_multi_max_kink(plist):
    return max((span_pair_max_kink(plist[m], plist[m + 1]) for m in range(len(plist) - 1)), default=0.0)

def polish_span_kinks_multi(plist, orig_spans, max_err=0.62, kink_target=3.5):
    plist = [p.copy() for p in plist]
    M = len(plist)
    n = len(plist[0])
    if n < 3:
        return plist
    for _ in range(4):
        worst_ex = 0.0
        worst_k = -1
        worst_m = 0
        for m in range(M - 1):
            p0, p1 = plist[m], plist[m + 1]
            v10, v20 = p0[1:-1] - p0[:-2], p0[2:] - p0[1:-1]
            v11, v21 = p1[1:-1] - p1[:-2], p1[2:] - p1[1:-1]
            a0 = np.degrees(np.arctan2(v10[:, 0] * v20[:, 1] - v10[:, 1] * v20[:, 0], np.sum(v10 * v20, axis=1)))
            a1 = np.degrees(np.arctan2(v11[:, 0] * v21[:, 1] - v11[:, 1] * v21[:, 0], np.sum(v11 * v21, axis=1)))
            smooth = (np.abs(a0) <= 30.0) & (np.abs(a1) <= 30.0)
            if not np.any(smooth):
                continue
            for t in (0.25, 0.5, 0.75):
                pt = (1.0 - t) * p0 + t * p1
                v1t, v2t = pt[1:-1] - pt[:-2], pt[2:] - pt[1:-1]
                at = np.degrees(np.arctan2(v1t[:, 0] * v2t[:, 1] - v1t[:, 1] * v2t[:, 0], np.sum(v1t * v2t, axis=1)))
                ex = np.where(smooth, np.abs(at) - np.maximum(np.abs(a0), np.abs(a1)), -999.0)
                mi = int(np.argmax(ex))
                if ex[mi] > worst_ex:
                    worst_ex = float(ex[mi])
                    worst_k = mi + 1
                    worst_m = m
        if worst_ex <= kink_target or worst_k < 1 or worst_k >= n - 1:
            break
        best_mk = span_multi_max_kink(plist)
        best_move = None
        for m in (worst_m, worst_m + 1):
            arr = plist[m]
            orig_pt = arr[worst_k].copy()
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if dx == 0 and dy == 0:
                        continue
                    arr[worst_k] = orig_pt + (dx, dy)
                    if math.hypot(*(arr[worst_k] - arr[worst_k - 1])) < 1.0 or math.hypot(*(arr[worst_k + 1] - arr[worst_k])) < 1.0:
                        continue
                    mk = span_multi_max_kink(plist)
                    if mk < best_mk - 0.15 and polyline_hausdorff(orig_spans[m], arr) <= max_err:
                        best_mk = mk
                        best_move = (m, dx, dy)
            arr[worst_k] = orig_pt
        if best_move is not None:
            m, dx, dy = best_move
            plist[m][worst_k] += (dx, dy)
        else:
            break
    return plist

def worst_orig_vertex_u(orig, u_orig, approx):
    ab = approx[1:] - approx[:-1]
    ab2 = np.sum(ab * ab, axis=1)
    ap = orig[:, None, :] - approx[:-1][None, :, :]
    dot = np.sum(ap * ab[None, :, :], axis=2)
    safe = np.where(ab2 > 1e-12, ab2, 1.0)
    t = np.where(ab2[None, :] > 1e-12, np.clip(dot / safe[None, :], 0.0, 1.0), 0.0)
    proj = approx[:-1][None, :, :] + t[:, :, None] * ab[None, :, :]
    d2 = np.sum((orig[:, None, :] - proj) ** 2, axis=2)
    min_d = np.sqrt(np.min(d2, axis=1))
    mi = int(np.argmax(min_d))
    return float(min_d[mi]), float(u_orig[mi])

def match_curved_span_multi(spans, max_err=0.58, max_kink_tol=3.6):
    M = len(spans)
    if all(len(s) == 2 for s in spans):
        return [s.copy() for s in spans]

    u_list = [arc_len_param(s) for s in spans]
    lens_n = [len(s) - 1 for s in spans]
    n_max = max(lens_n)
    n_min = max(2, min(lens_n))
    m_dense = int(np.argmax(lens_n))

    vp_list = []
    for m in range(M):
        if m == m_dense:
            vp_list.append(spans[m].copy())
        else:
            vp_list.append(subdivide_sparse_to_dense(spans[m_dense], u_list[m_dense], spans[m], u_list[m]))

    vp_no_zero = all(np.all(np.hypot(np.diff(p[:, 0]), np.diff(p[:, 1])) >= 1e-6) for p in vp_list)
    if vp_no_zero:
        mk_vp = span_multi_max_kink(vp_list)
        if mk_vp <= max_kink_tol:
            return vp_list
        vp_pol = polish_span_kinks_multi(vp_list, spans, max_err=0.62, kink_target=max_kink_tol)
        if span_multi_max_kink(vp_pol) <= max_kink_tol:
            return vp_pol

    arc_lens = [float(np.sum(np.hypot(np.diff(s[:, 0]), np.diff(s[:, 1])))) for s in spans]
    n_cap = max(n_max, int(min(arc_lens) / 3.5))
    cands = sorted(set(x for x in [
        max(2, int(round(0.65 * n_max))),
        max(2, int(round(0.85 * n_max))),
        n_min,
        n_max,
    ] if 2 <= x <= max(n_max, 2)))

    best = None
    best_uq = None
    best_score = (9, 9, 9, 1e9, 1e9)

    def eval_cand(uq, use_cr=True):
        nonlocal best, best_uq, best_score
        if use_cr:
            plist = [eval_cr_balanced(spans[m], u_list[m], uq) for m in range(M)]
        else:
            plist = [eval_poly_grid_snap(spans[m], u_list[m], uq) for m in range(M)]
        if any(np.any(np.hypot(np.diff(p[:, 0]), np.diff(p[:, 1])) < 1e-6) for p in plist):
            return False, None
        em = max(polyline_hausdorff(spans[m], plist[m]) for m in range(M))
        mk = span_multi_max_kink(plist)
        fh = 0 if em <= max_err else (1 if em <= 0.68 else (2 if em <= 0.72 else 3))
        fk = 0 if mk <= max_kink_tol else (1 if mk <= 3.9 else 2)
        hard_fail = (1 if fh >= 3 else 0) + (1 if fk >= 2 else 0)
        score = (hard_fail, fh, fk, em * 10.0 + max(0.0, mk - max_kink_tol), len(uq))
        if score < best_score:
            best_score = score
            best = plist
            best_uq = uq
        return (fh == 0 and fk == 0), plist

    for N in cands:
        if N > n_cap and N > n_min:
            continue
        ok, _ = eval_cand(shared_density_grid_multi(u_list, N), True)
        if ok:
            return best
    for m_ord in sorted(range(M), key=lambda m: -lens_n[m]):
        ok, _ = eval_cand(u_list[m_ord], True)
        if ok:
            return best
        ok, _ = eval_cand(u_list[m_ord], False)
        if ok:
            return best
    for N in cands:
        if N > n_cap and N > n_min:
            continue
        ok, _ = eval_cand(shared_density_grid_multi(u_list, N), False)
        if ok:
            return best

    if best is not None and best_score[1] > 0:
        cur_uq = best_uq.copy()
        cur_pl = best
        for _ in range(16):
            worst_d = 0.0
            u_new = 0.0
            for m in range(M):
                dm, um = worst_orig_vertex_u(spans[m], u_list[m], cur_pl[m])
                if dm > worst_d:
                    worst_d = dm
                    u_new = um
            if worst_d <= max_err or u_new <= 1e-6 or u_new >= 1.0 - 1e-6:
                break
            if np.min(np.abs(cur_uq - u_new)) < 0.0015:
                break
            cand_uq = np.sort(np.append(cur_uq, u_new))
            ok, pl1 = eval_cand(cand_uq, True)
            if ok:
                return best
            ok2, pl2 = eval_cand(cand_uq, False)
            if ok2:
                return best
            if pl2 is not None:
                cur_uq = cand_uq
                cur_pl = pl2
            elif pl1 is not None:
                cur_uq = cand_uq
                cur_pl = pl1
            else:
                break

    if best is None or best_score[0] > 0 or best_score[1] >= 2:
        for N in [n_max + 4, n_max + 10, int(1.4 * n_max) + 2]:
            ok, _ = eval_cand(shared_density_grid_multi(u_list, N), True)
            if ok:
                return best
            ok, _ = eval_cand(shared_density_grid_multi(u_list, N), False)
            if ok:
                return best
            if best_score[0] == 0 and best_score[1] <= 1 and best_score[2] == 0:
                return best

    if best is not None:
        if span_multi_max_kink(best) > max_kink_tol:
            best = polish_span_kinks_multi(best, spans, max_err=0.68, kink_target=max_kink_tol)
        em_fb = max(polyline_hausdorff(spans[m], best[m]) for m in range(M))
        mk_fb = span_multi_max_kink(best)
        if em_fb <= 0.68 and mk_fb <= 3.9:
            return best
        if vp_no_zero:
            em_vp = max(polyline_hausdorff(spans[m], vp_list[m]) for m in range(M))
            mk_vp = span_multi_max_kink(vp_list)
            if (em_vp <= 0.68 and mk_vp <= 3.9) or (em_vp < em_fb and mk_vp <= 3.9):
                return vp_list
        return best

    if vp_no_zero:
        return vp_list
    uq = np.linspace(0.0, 1.0, 3)
    return [eval_poly_grid_snap(spans[m], u_list[m], uq) for m in range(M)]

def slice_open_span(span, f_a, f_b):
    u = arc_len_param(span)
    f_a = max(0.0, min(1.0, f_a))
    f_b = max(f_a, min(1.0, f_b))
    pa = span[0] if f_a < 1e-6 else (span[-1] if f_a > 1.0 - 1e-6 else eval_poly_grid_snap(span, u, np.array([0.0, f_a, 1.0]))[1])
    pb = span[0] if f_b < 1e-6 else (span[-1] if f_b > 1.0 - 1e-6 else eval_poly_grid_snap(span, u, np.array([0.0, f_b, 1.0]))[1])
    inner = [span[k] for k in range(len(span)) if f_a + 1e-4 < u[k] < f_b - 1e-4]
    res = [pa] + inner + [pb]
    clean = [res[0]]
    for pt in res[1:]:
        if math.hypot(pt[0] - clean[-1][0], pt[1] - clean[-1][1]) > 1e-6:
            clean.append(pt)
    if len(clean) == 1:
        clean.append(clean[0].copy())
    return np.array(clean, dtype=float)

def point_on_span_at_frac(span, frac):
    u = arc_len_param(span)
    return eval_poly_grid_snap(span, u, np.array([0.0, max(0.0, min(1.0, frac)), 1.0]))[1]

def contour_turns_and_hv_mask(pts):
    n = len(pts)
    v_in = np.zeros_like(pts)
    v_out = np.zeros_like(pts)
    for i in range(n):
        k = (i - 1) % n
        while k != i and math.hypot(pts[i, 0] - pts[k, 0], pts[i, 1] - pts[k, 1]) < 1e-6:
            k = (k - 1) % n
        v_in[i] = pts[i] - pts[k]
        k = (i + 1) % n
        while k != i and math.hypot(pts[k, 0] - pts[i, 0], pts[k, 1] - pts[i, 1]) < 1e-6:
            k = (k + 1) % n
        v_out[i] = pts[k] - pts[i]
    ang = np.degrees(np.arctan2(v_in[:, 0] * v_out[:, 1] - v_in[:, 1] * v_out[:, 0], np.sum(v_in * v_out, axis=1)))
    e = np.roll(pts, -1, axis=0) - pts
    el = np.hypot(e[:, 0], e[:, 1])
    ed = np.degrees(np.arctan2(e[:, 1], e[:, 0]))
    return ang, el, ed

def polish_contour_kinks(out_list, raw_list, max_err=0.68, kink_target=3.7):
    M = len(out_list)
    n = len(out_list[0])
    if n < 4:
        return out_list
    out_list = [o.copy() for o in out_list]

    hv_lock_x = np.zeros(n, dtype=bool)
    hv_lock_y = np.zeros(n, dtype=bool)
    for m in range(M - 1):
        _, l0, d0 = contour_turns_and_hv_mask(out_list[m])
        _, l1, d1 = contour_turns_and_hv_mask(out_list[m + 1])
        for i in range(n):
            if l0[i] >= 5.0 and l1[i] >= 5.0:
                if (ang_diff(d0[i], 0.0) <= 0.5 and ang_diff(d1[i], 0.0) <= 0.5) or (ang_diff(d0[i], 180.0) <= 0.5 and ang_diff(d1[i], 180.0) <= 0.5):
                    hv_lock_y[i] = True
                    hv_lock_y[(i + 1) % n] = True
                if (ang_diff(d0[i], 90.0) <= 0.5 and ang_diff(d1[i], 90.0) <= 0.5) or (ang_diff(d0[i], -90.0) <= 0.5 and ang_diff(d1[i], -90.0) <= 0.5):
                    hv_lock_x[i] = True
                    hv_lock_x[(i + 1) % n] = True

    def max_contour_kink():
        worst = 0.0
        wi = -1
        wm = 0
        for m in range(M - 1):
            a0, _, _ = contour_turns_and_hv_mask(out_list[m])
            a1, _, _ = contour_turns_and_hv_mask(out_list[m + 1])
            smooth = (np.abs(a0) <= 30.0) & (np.abs(a1) <= 30.0)
            if not np.any(smooth):
                continue
            for t in (0.25, 0.5, 0.75):
                at, _, _ = contour_turns_and_hv_mask((1.0 - t) * out_list[m] + t * out_list[m + 1])
                ex = np.where(smooth, np.abs(at) - np.maximum(np.abs(a0), np.abs(a1)), -999.0)
                idx = int(np.argmax(ex))
                if ex[idx] > worst:
                    worst = float(ex[idx])
                    wi = idx
                    wm = m
        return worst, wi, wm

    for _ in range(5):
        worst, wi, wm = max_contour_kink()
        if worst <= kink_target or wi < 0:
            break
        best_mk = worst
        best_move = None
        dxs = [0] if hv_lock_x[wi] else [-1, 0, 1]
        dys = [0] if hv_lock_y[wi] else [-1, 0, 1]
        for m in (wm, wm + 1):
            orig_pt = out_list[m][wi].copy()
            for dx in dxs:
                for dy in dys:
                    if dx == 0 and dy == 0:
                        continue
                    out_list[m][wi] = orig_pt + (dx, dy)
                    mk, _, _ = max_contour_kink()
                    if mk < best_mk - 0.15 and closed_hausdorff(raw_list[m], out_list[m]) <= max_err:
                        best_mk = mk
                        best_move = (m, dx, dy)
            out_list[m][wi] = orig_pt
        if best_move is not None:
            m, dx, dy = best_move
            out_list[m][wi] += (dx, dy)
        else:
            break
    return out_list

def _make_qweights(steps):
    t = np.linspace(0.0, 1.0, steps + 1)[:-1]
    om = 1.0 - t
    return (om * om)[:, None], (2.0 * t * om)[:, None], (t * t)[:, None]

_W24 = _make_qweights(24)
_BASIS_CACHE = {}
_SPAN_FIT_CACHE = {}

def _qbspline_basis(s, k):
    s = np.clip(s, 0.0, float(k))
    N = len(s)
    j = np.minimum(np.floor(s).astype(int), k - 1)
    t = s - j
    om = 1.0 - t
    w0, w1, w2 = om * om, 2.0 * t * om, t * t
    wA = np.zeros(N)
    wB = np.zeros(N)
    M = np.zeros((N, k))
    idx = np.arange(N)
    if k == 1:
        wA[:] = w0
        M[:, 0] = w1
        wB[:] = w2
        return wA, wB, M
    mf = (j == 0)
    ml = (j == k - 1)
    mm = (~mf) & (~ml)
    if np.any(mf):
        ii = idx[mf]
        wA[ii] = w0[ii]
        M[ii, 0] += w1[ii] + 0.5 * w2[ii]
        M[ii, 1] += 0.5 * w2[ii]
    if np.any(mm):
        ii = idx[mm]
        jj = j[mm]
        M[ii, jj - 1] += 0.5 * w0[ii]
        M[ii, jj] += 0.5 * w0[ii] + w1[ii] + 0.5 * w2[ii]
        M[ii, jj + 1] += 0.5 * w2[ii]
    if np.any(ml):
        ii = idx[ml]
        M[ii, k - 2] += 0.5 * w0[ii]
        M[ii, k - 1] += 0.5 * w0[ii] + w1[ii]
        wB[ii] = w2[ii]
    return wA, wB, M

def _grid_basis(k, st=8):
    key = (k, st)
    res = _BASIS_CACHE.get(key)
    if res is None:
        sg = np.linspace(0.0, float(k), k * st + 1)
        res = _qbspline_basis(sg, k)
        _BASIS_CACHE[key] = res
    return res

def eval_qbspline_fast(A, Q, B, w=_W24):
    k = len(Q)
    w0, w1, w2 = w
    st = len(w0)
    out = np.empty((k * st + 1, 2), dtype=float)
    for j in range(k):
        S = A if j == 0 else 0.5 * (Q[j - 1] + Q[j])
        E = B if j == k - 1 else 0.5 * (Q[j] + Q[j + 1])
        out[j * st:(j + 1) * st] = w0 * S + w1 * Q[j] + w2 * E
    out[-1] = B
    return out

def _fast_sym_hausdorff(samp_pts, pts_a, pts_ab, pts_ab2, pts_safe, poly):

    pb = poly[1:] - poly[:-1]
    pb2 = pb[:, 0] * pb[:, 0] + pb[:, 1] * pb[:, 1]
    psafe = np.where(pb2 > 1e-12, pb2, 1.0)
    dx1 = samp_pts[:, 0:1] - poly[:-1, 0][None, :]
    dy1 = samp_pts[:, 1:2] - poly[:-1, 1][None, :]
    t1 = np.clip((dx1 * pb[:, 0][None, :] + dy1 * pb[:, 1][None, :]) / psafe[None, :], 0.0, 1.0)
    rx1 = dx1 - t1 * pb[:, 0][None, :]
    ry1 = dy1 - t1 * pb[:, 1][None, :]
    d1 = float(np.sqrt(np.min(rx1 * rx1 + ry1 * ry1, axis=1).max()))

    dx2 = poly[:, 0:1] - pts_a[:, 0][None, :]
    dy2 = poly[:, 1:2] - pts_a[:, 1][None, :]
    t2 = np.clip((dx2 * pts_ab[:, 0][None, :] + dy2 * pts_ab[:, 1][None, :]) / pts_safe[None, :], 0.0, 1.0)
    rx2 = dx2 - t2 * pts_ab[:, 0][None, :]
    ry2 = dy2 - t2 * pts_ab[:, 1][None, :]
    d2 = float(np.sqrt(np.min(rx2 * rx2 + ry2 * ry2, axis=1).max()))
    return max(d1, d2)

def _polish_Q_int(pts, samp_pts, pts_a, pts_ab, pts_ab2, pts_safe, A, Q_flt, B, max_err):
    Q_int = np.round(Q_flt)
    k = len(Q_int)
    wA8, wB8, M8 = _grid_basis(k, 8)
    base8 = wA8[:, None] * A + wB8[:, None] * B

    def ev8(Q):
        return _fast_sym_hausdorff(samp_pts, pts_a, pts_ab, pts_ab2, pts_safe, base8 + M8 @ Q)

    best_e = ev8(Q_int)

    if best_e > max_err:
        for p_idx in range(2):
            improved = False
            for j in range(k):
                orig = Q_int[j].copy()
                fx, fy = math.floor(Q_flt[j, 0]), math.floor(Q_flt[j, 1])
                if p_idx == 0:
                    cands = {(fx, fy), (fx + 1, fy), (fx, fy + 1), (fx + 1, fy + 1)}
                else:
                    cands = {
                        (orig[0] - 1, orig[1]), (orig[0] + 1, orig[1]),
                        (orig[0], orig[1] - 1), (orig[0], orig[1] + 1),
                    }
                best_q = orig
                for cx, cy in cands:
                    if cx == orig[0] and cy == orig[1]:
                        continue
                    Q_int[j] = (cx, cy)
                    e = ev8(Q_int)
                    if e < best_e - 1e-4:
                        best_e = e
                        best_q = np.array([cx, cy], dtype=float)
                        improved = True
                Q_int[j] = best_q
                if best_e <= max_err * 0.96:
                    break
            if not improved or best_e <= max_err * 0.96:
                break
    if best_e > max_err + 0.05:
        return None, best_e

    wA24, wB24, M24 = _grid_basis(k, 24)
    poly24 = wA24[:, None] * A + M24 @ Q_int + wB24[:, None] * B
    e_exact = _fast_sym_hausdorff(samp_pts, pts_a, pts_ab, pts_ab2, pts_safe, poly24)
    if e_exact <= max_err:
        return Q_int, e_exact
    return None, e_exact

def fit_qbspline_sym_gn(pts, k, max_err=0.66, n_iter=6):
    A, B = pts[0], pts[-1]
    if len(pts) <= 2:
        fracs = np.linspace(0.0, 1.0, k + 2)[1:-1]
        return np.round((1.0 - fracs)[:, None] * A + fracs[:, None] * B), 0.0

    mids = 0.5 * (pts[:-1] + pts[1:])
    samp = np.empty((2 * len(pts) - 1, 2), dtype=float)
    samp[0::2] = pts
    samp[1::2] = mids
    u_v = arc_len_param(pts)

    uq = np.linspace(0.0, 1.0, k + 2)[1:-1]
    Q = np.column_stack([np.interp(uq, u_v, pts[:, 0]), np.interp(uq, u_v, pts[:, 1])])
    if len(pts) - 2 >= k:
        s0 = (k * u_v)[1:-1]
        wA0, wB0, M0 = _qbspline_basis(s0, k)
        R0 = pts[1:-1] - wA0[:, None] * A - wB0[:, None] * B
        Ql = np.linalg.solve(M0.T @ M0 + 1e-3 * np.eye(k), M0.T @ R0)
        pmin = pts.min(axis=0) - 250.0
        pmax = pts.max(axis=0) + 250.0
        if np.all(np.isfinite(Ql)) and np.all(Ql >= pmin) and np.all(Ql <= pmax):
            Q = Ql

    pts_a = pts[:-1]
    cd = pts[1:] - pts_a
    cd2 = cd[:, 0] * cd[:, 0] + cd[:, 1] * cd[:, 1]
    safe_cd2 = np.where(cd2 > 1e-12, cd2, 1.0)
    st = 6
    wA_g, wB_g, M_g = _grid_basis(k, st)
    base_g = wA_g[:, None] * A + wB_g[:, None] * B
    idx1 = np.arange(len(samp))
    idx2 = np.arange(k * st + 1)

    def eval_proj(Q_cur):
        poly = base_g + M_g @ Q_cur
        ab = poly[1:] - poly[:-1]
        ab2 = ab[:, 0] * ab[:, 0] + ab[:, 1] * ab[:, 1]
        safe_ab2 = np.where(ab2 > 1e-12, ab2, 1.0)
        dx1 = samp[:, 0:1] - poly[:-1, 0][None, :]
        dy1 = samp[:, 1:2] - poly[:-1, 1][None, :]
        t1 = np.clip((dx1 * ab[:, 0][None, :] + dy1 * ab[:, 1][None, :]) / safe_ab2[None, :], 0.0, 1.0)
        rx1 = t1 * ab[:, 0][None, :] - dx1
        ry1 = t1 * ab[:, 1][None, :] - dy1
        j1 = np.argmin(rx1 * rx1 + ry1 * ry1, axis=1)
        v1 = np.column_stack([rx1[idx1, j1], ry1[idx1, j1]])
        d1 = np.hypot(v1[:, 0], v1[:, 1])
        s_f = (j1 + t1[idx1, j1]) / st

        dx2 = poly[:, 0:1] - pts_a[:, 0][None, :]
        dy2 = poly[:, 1:2] - pts_a[:, 1][None, :]
        t2 = np.clip((dx2 * cd[:, 0][None, :] + dy2 * cd[:, 1][None, :]) / safe_cd2[None, :], 0.0, 1.0)
        rx2 = dx2 - t2 * cd[:, 0][None, :]
        ry2 = dy2 - t2 * cd[:, 1][None, :]
        j2 = np.argmin(rx2 * rx2 + ry2 * ry2, axis=1)
        v2 = np.column_stack([rx2[idx2, j2], ry2[idx2, j2]])
        d2 = np.hypot(v2[:, 0], v2[:, 1])
        return v1, d1, s_f, v2, d2, max(float(d1.max()), float(d2.max()))

    v1, d1, s_f, v2, d2, cur_e = eval_proj(Q)
    best_Q = Q.copy()
    best_e = cur_e
    lam = 1e-3

    for it in range(n_iter):
        if best_e <= max_err * 0.72:
            break
        if it == 1 and best_e > max_err * 3.0:
            break
        if it == 3 and best_e > max_err * 1.8:
            break

        sf_in = s_f[1:-1]
        v1_in = v1[1:-1]
        d1_in = d1[1:-1]
        _, _, M_f = _qbspline_basis(sf_in, k)
        n1 = np.where((d1_in > 1e-6)[:, None], v1_in / np.maximum(d1_in, 1e-6)[:, None], 0.0)
        J1 = np.hstack([M_f * n1[:, 0:1], M_f * n1[:, 1:2]])

        v2_in = v2[1:-1]
        d2_in = d2[1:-1]
        M2_in = M_g[1:-1]
        n2 = np.where((d2_in > 1e-6)[:, None], v2_in / np.maximum(d2_in, 1e-6)[:, None], 0.0)
        J2 = np.hstack([M2_in * n2[:, 0:1], M2_in * n2[:, 1:2]])

        J = np.vstack([J1, J2])
        r = np.concatenate([d1_in, d2_in])
        mx = max(float(r.max()), 0.1)
        w = 0.1 + (r / mx) ** 4
        Jw = J * w[:, None]
        H = Jw.T @ J + lam * np.eye(2 * k)
        g = -Jw.T @ r
        try:
            dsol = np.linalg.solve(H, g)
        except np.linalg.LinAlgError:
            break
        dQ = np.column_stack([dsol[:k], dsol[k:]])

        accepted = False
        for alpha in (1.0, 0.5, 0.25):
            Qn = Q + alpha * dQ
            nv1, nd1, ns_f, nv2, nd2, en = eval_proj(Qn)
            if en < cur_e - 1e-4:
                Q = Qn
                v1, d1, s_f, v2, d2, cur_e = nv1, nd1, ns_f, nv2, nd2, en
                if cur_e < best_e:
                    best_e = cur_e
                    best_Q = Q.copy()
                lam = max(lam * 0.5, 1e-5)
                accepted = True
                break
        if not accepted:
            lam *= 5.0
            if lam > 1e2:
                break

    if best_e > max_err + 0.20:
        return None, best_e
    return _polish_Q_int(pts, samp, pts_a, cd, cd2, safe_cd2, A, best_Q, B, max_err)

def cached_fit_bspline(pts, k, max_err=0.66):
    p0 = pts[0]
    rel = pts - p0
    key = (rel.astype(np.int32).tobytes(), k)
    hit = _SPAN_FIT_CACHE.get(key)
    if hit is not None:
        Q_rel, e = hit
        return (None if Q_rel is None else Q_rel + p0), e
    Q, e = fit_qbspline_sym_gn(rel, k, max_err=max_err)
    _SPAN_FIT_CACHE[key] = (Q, e)
    return (None if Q is None else Q + p0), e

def _check_ctrl_poly_consistency(spans, Qs):
    M = len(spans)
    for m in range(M - 1):
        c0 = np.vstack([spans[m][0:1], Qs[m], spans[m][-1:]])
        c1 = np.vstack([spans[m + 1][0:1], Qs[m + 1], spans[m + 1][-1:]])
        d0 = np.diff(c0, axis=0)
        d1 = np.diff(c1, axis=0)
        if np.any(np.hypot(d0[:, 0], d0[:, 1]) < 1.0) or np.any(np.hypot(d1[:, 0], d1[:, 1]) < 1.0):
            return False
        a0 = np.degrees(np.arctan2(d0[:, 1], d0[:, 0]))
        a1 = np.degrees(np.arctan2(d1[:, 1], d1[:, 0]))
        if any(ang_diff(x, y) > 42.0 for x, y in zip(a0, a1)):
            return False
    return True

def try_fit_curved_span_quad_multi(spans, max_err=0.69, depth=0):
    M = len(spans)
    max_n = max(len(s) for s in spans) - 1
    if max_n <= 3:
        return None

    v = np.diff(spans[0], axis=0)
    tot_turn = float(np.sum(np.abs(np.degrees(np.arctan2(
        v[:-1, 0] * v[1:, 1] - v[:-1, 1] * v[1:, 0], np.sum(v[:-1] * v[1:], axis=1)
    ))))) if len(v) >= 2 else 0.0

    if depth > 0:
        k_cands = [1, 2, 3] if max_n <= 12 else [2, 3, 4]
    elif max_n <= 14 and tot_turn <= 60.0:
        k_cands = [1, 2, 3, 4]
    elif max_n <= 16:
        k_cands = [2, 3, 4]
    elif max_n <= 28:
        k_cands = [2, 3, 4, 5]
    else:
        k_cands = [3, 4, 5, 6]
    k_cands = [k for k in k_cands if k + 1 < max_n]

    for k in k_cands:
        Qs = []
        ok = True
        for m in range(M):
            Qm, _ = cached_fit_bspline(spans[m], k, max_err=max_err)
            if Qm is None:
                ok = False
                break
            Qs.append(Qm)
        if ok and _check_ctrl_poly_consistency(spans, Qs):
            return [np.vstack([spans[m][0:1], Qs[m]]) for m in range(M)], np.array([1] + [0] * k, dtype=np.uint8)

    if depth < 2 and max_n >= 8:
        u_list = [arc_len_param(s) for s in spans]
        m_idxs = [int(np.argmin(np.abs(u - 0.5))) for u in u_list]
        if all(1 <= mi <= len(spans[m]) - 2 for m, mi in enumerate(m_idxs)):
            lefts = [spans[m][:m_idxs[m] + 1] for m in range(M)]
            rights = [spans[m][m_idxs[m]:] for m in range(M)]
            res_l = try_fit_curved_span_quad_multi(lefts, max_err=max_err, depth=depth + 1)
            if res_l is not None:
                res_r = try_fit_curved_span_quad_multi(rights, max_err=max_err, depth=depth + 1)
                if res_r is not None:
                    lp, lf = res_l
                    rp, rf = res_r

                    if (lf[-1] == 0) and (rf[0] == 1) and len(rf) >= 2 and (rf[1] == 0):
                        drop_mid = all(
                            math.hypot(0.5 * (lp[m][-1][0] + rp[m][1][0]) - rp[m][0][0],
                                       0.5 * (lp[m][-1][1] + rp[m][1][1]) - rp[m][0][1]) <= 0.38
                            for m in range(M)
                        )
                        if drop_mid:
                            rp = [p[1:] for p in rp]
                            rf = rf[1:]
                    n_out = len(lf) + len(rf)
                    if n_out < max_n:
                        return [np.vstack([lp[m], rp[m]]) for m in range(M)], np.concatenate([lf, rf])
    return None

def drop_contour_implied_midpoints(c_pts, c_fl, tol=0.38):
    M = len(c_pts)
    n = len(c_fl)
    if n < 3 or np.all(c_fl & 1):
        return c_pts, c_fl
    keep = np.ones(n, dtype=bool)
    for i in range(n):
        if (c_fl[i] & 1) and not (c_fl[(i - 1) % n] & 1) and not (c_fl[(i + 1) % n] & 1):
            ok = True
            for m in range(M):
                mid = 0.5 * (c_pts[m][(i - 1) % n] + c_pts[m][(i + 1) % n])
                if math.hypot(mid[0] - c_pts[m][i][0], mid[1] - c_pts[m][i][1]) > tol:
                    ok = False
                    break
            if ok:
                keep[i] = False
    if np.all(keep):
        return c_pts, c_fl
    return [p[keep] for p in c_pts], c_fl[keep]

def _seg_tangent_in_out(seg):
    if seg[0] == 'L':
        v = seg[2] - seg[1]
        L = math.hypot(v[0], v[1])
        return v, v, L
    v_out = seg[2] - seg[1]
    if math.hypot(v_out[0], v_out[1]) < 1e-6:
        v_out = seg[3] - seg[1]
    v_in = seg[3] - seg[2]
    if math.hypot(v_in[0], v_in[1]) < 1e-6:
        v_in = seg[3] - seg[1]
    return v_out, v_in, 0.0

def _contour_quad_kink_hv_multi(c_pts, c_fl):
    def turns_and_lines(pts):
        segs = tt_contour_to_segments(pts, c_fl, keep_zero=True)
        m = len(segs)
        if m == 0:
            return np.array([]), {}
        v_outs = []
        v_ins = []
        non_zero = []
        lines = {}
        for i, sc in enumerate(segs):
            vo, vi, L = _seg_tangent_in_out(sc)
            v_outs.append(vo)
            v_ins.append(vi)
            nz = (math.hypot(vo[0], vo[1]) > 1e-6 and math.hypot(vi[0], vi[1]) > 1e-6)
            non_zero.append(nz)
            if sc[0] == 'L' and L > 1e-6:
                lines[i] = (L, math.degrees(math.atan2(vo[1], vo[0])))
        turns = np.zeros(m)
        for i in range(m):

            kp = (i - 1) % m
            steps = 0
            while not non_zero[kp] and steps < m:
                kp = (kp - 1) % m
                steps += 1

            kn = i
            steps = 0
            while not non_zero[kn] and steps < m:
                kn = (kn + 1) % m
                steps += 1
            if non_zero[kp] and non_zero[kn]:
                vi = v_ins[kp]
                vo = v_outs[kn]
                turns[i] = math.degrees(math.atan2(vi[0] * vo[1] - vi[1] * vo[0], vi[0] * vo[0] + vi[1] * vo[1]))
        return turns, lines

    max_kink = 0.0
    max_hv = 0.0
    M = len(c_pts)
    for m in range(M - 1):
        a0, l0 = turns_and_lines(c_pts[m])
        a1, l1 = turns_and_lines(c_pts[m + 1])
        if len(a0) != len(a1) or len(a0) == 0:
            return 999.0, 999.0
        smooth = (np.abs(a0) <= 30.0) & (np.abs(a1) <= 30.0)
        hv_segs = []
        for idx, (L0, d0) in l0.items():
            if idx in l1 and L0 >= 5.0 and l1[idx][0] >= 5.0:
                d1 = l1[idx][1]
                for c_ang in (0.0, 90.0, 180.0, -90.0):
                    if ang_diff(d0, c_ang) <= 0.5 and ang_diff(d1, c_ang) <= 0.5:
                        hv_segs.append((idx, c_ang))
                        break
        for t in (0.25, 0.5, 0.75):
            at, lt = turns_and_lines((1.0 - t) * c_pts[m] + t * c_pts[m + 1])
            if len(at) == len(a0) and np.any(smooth):
                mx = float(np.max(np.abs(at[smooth]) - np.maximum(np.abs(a0[smooth]), np.abs(a1[smooth]))))
                if mx > max_kink:
                    max_kink = mx
            for idx, c_ang in hv_segs:
                if idx in lt and lt[idx][0] >= 1.0:
                    err = ang_diff(lt[idx][1], c_ang)
                    if err > max_hv:
                        max_hv = err
    return max_kink, max_hv

def _collect_aligned_spans_multi(pts_list):
    M = len(pts_list)
    c_info = [detect_sharp_corners(p) for p in pts_list]
    span_items = []

    def push_spans(span_list):
        for sub_spans, is_str in split_straight_legs_multi(span_list):
            span_items.append((sub_spans, is_str))

    if all(len(ci[0]) == 0 for ci in c_info):
        marks = [find_cardinal_landmarks(p) for p in pts_list]
        for k in range(4):
            if any(marks[m][k][2] for m in range(M)):
                flats = []
                for m in range(M):
                    sa, sb, has_f = marks[m][k]
                    if has_f:
                        fl_sp = extract_open_span(pts_list[m], sa, sb)
                        flats.append(np.vstack([fl_sp[0:1], fl_sp[-1:]]))
                    else:
                        flats.append(np.vstack([pts_list[m][sa:sa + 1], pts_list[m][sa:sa + 1]]))
                push_spans(flats)
            arcs = [extract_open_span(pts_list[m], marks[m][k][1], marks[m][(k + 1) % 4][0]) for m in range(M)]
            push_spans(arcs)
        return span_items

    if any(len(ci[0]) == 0 for ci in c_info):
        spans = []
        for m in range(M):
            st = int(np.argmax(pts_list[m][:, 1]))
            spans.append(np.vstack([pts_list[m][st:], pts_list[m][:st + 1]]))
        return [(spans, False)]

    if M == 2:
        pts0, pts1 = pts_list
        c0, ang0, din0, dout0, _, _ = c_info[0]
        c1, ang1, din1, dout1, _, _ = c_info[1]
        ops, _ = align_corners_cyclic(pts0, c0, ang0, din0, dout0, pts1, c1, ang1, din1, dout1)
        anchor_pos = [k for k, op in enumerate(ops) if op[0] in ('M', 'B0', 'B1')]
        if not anchor_pos:
            spans = [np.vstack([p[int(np.argmax(p[:, 1])):], p[:int(np.argmax(p[:, 1])) + 1]]) for p in pts_list]
            return [(spans, False)]

        first_a = anchor_pos[0]
        ops = ops[first_a:] + ops[:first_a]
        anchor_pos = [k for k, op in enumerate(ops) if op[0] in ('M', 'B0', 'B1')]
        n_anch = len(anchor_pos)
        for ai in range(n_anch):
            k_start = anchor_pos[ai]
            k_end = anchor_pos[(ai + 1) % n_anch]
            op_s = ops[k_start]
            op_e = ops[k_end]
            if op_s[0] == 'B0':
                ia, ib, jj = c0[op_s[1]], c0[op_s[2]], c1[op_s[3]]
                bev0 = extract_open_span(pts0, ia, ib)
                push_spans([np.vstack([bev0[0:1], bev0[-1:]]), np.repeat(pts1[jj:jj + 1], 2, axis=0)])
                cur0, cur1 = ib, jj
            elif op_s[0] == 'B1':
                ii, ja, jb = c0[op_s[1]], c1[op_s[2]], c1[op_s[3]]
                bev1 = extract_open_span(pts1, ja, jb)
                push_spans([np.repeat(pts0[ii:ii + 1], 2, axis=0), np.vstack([bev1[0:1], bev1[-1:]])])
                cur0, cur1 = ii, jb
            else:
                cur0, cur1 = c0[op_s[1]], c1[op_s[2]]

            end0 = c0[op_e[1]]
            end1 = c1[op_e[3]] if op_e[0] == 'B0' else c1[op_e[2]]

            mids = ops[k_start + 1:k_end] if k_end > k_start else ops[k_start + 1:]
            if not mids:
                push_spans([extract_open_span(pts0, cur0, end0), extract_open_span(pts1, cur1, end1)])
            else:
                full0 = extract_open_span(pts0, cur0, end0)
                full1 = extract_open_span(pts1, cur1, end1)

                def cum_frac(pts, start_i, target_i, full_sp):
                    sub = extract_open_span(pts, start_i, target_i)
                    l_sub = float(np.sum(np.hypot(np.diff(sub[:, 0]), np.diff(sub[:, 1]))))
                    l_tot = float(np.sum(np.hypot(np.diff(full_sp[:, 0]), np.diff(full_sp[:, 1]))))
                    return l_sub / max(l_tot, 1e-9)

                f0_prev = 0.0
                f1_prev = 0.0
                for mop in mids:
                    if mop[0] == 'F0':
                        ia, ib = c0[mop[1]], c0[mop[2]]
                        fa = cum_frac(pts0, cur0, ia, full0)
                        fb = cum_frac(pts0, cur0, ib, full0)
                        rem0 = max(fa + (1.0 - fb), 1e-6)
                        f1_mid = max(f1_prev, min(1.0, fa / rem0))
                        push_spans([slice_open_span(full0, f0_prev, fa), slice_open_span(full1, f1_prev, f1_mid)])
                        pt_col = point_on_span_at_frac(full1, f1_mid)
                        push_spans([extract_open_span(pts0, ia, ib), np.vstack([pt_col, pt_col])])
                        f0_prev, f1_prev = fb, f1_mid
                    elif mop[0] == 'F1':
                        ja, jb = c1[mop[1]], c1[mop[2]]
                        fa = cum_frac(pts1, cur1, ja, full1)
                        fb = cum_frac(pts1, cur1, jb, full1)
                        rem1 = max(fa + (1.0 - fb), 1e-6)
                        f0_mid = max(f0_prev, min(1.0, fa / rem1))
                        push_spans([slice_open_span(full0, f0_prev, f0_mid), slice_open_span(full1, f1_prev, fa)])
                        pt_col = point_on_span_at_frac(full0, f0_mid)
                        push_spans([np.vstack([pt_col, pt_col]), extract_open_span(pts1, ja, jb)])
                        f0_prev, f1_prev = f0_mid, fb
                    elif mop[0] == 'S0':
                        ia = c0[mop[1]]
                        fa = cum_frac(pts0, cur0, ia, full0)
                        f1_m = max(f1_prev, min(1.0, fa))
                        push_spans([slice_open_span(full0, f0_prev, fa), slice_open_span(full1, f1_prev, f1_m)])
                        f0_prev, f1_prev = fa, f1_m
                    elif mop[0] == 'S1':
                        ja = c1[mop[1]]
                        fa = cum_frac(pts1, cur1, ja, full1)
                        f0_m = max(f0_prev, min(1.0, fa))
                        push_spans([slice_open_span(full0, f0_prev, f0_m), slice_open_span(full1, f1_prev, fa)])
                        f0_prev, f1_prev = f0_m, fa
                push_spans([slice_open_span(full0, f0_prev, 1.0), slice_open_span(full1, f1_prev, 1.0)])
        return span_items

    pts0 = pts_list[0]
    c0, ang0, din0, dout0, _, _ = c_info[0]
    anchor_map = [dict() for _ in range(M)]
    for i in range(len(c0)):
        anchor_map[0][i] = (c0[i], c0[i])
    for m in range(1, M):
        cm, angm, dinm, doutm, _, _ = c_info[m]
        ops, _ = align_corners_cyclic(pts0, c0, ang0, din0, dout0, pts_list[m], cm, angm, dinm, doutm)
        for op in ops:
            if op[0] == 'M':
                anchor_map[m][op[1]] = (cm[op[2]], cm[op[2]])
            elif op[0] == 'B0':
                anchor_map[m][op[1]] = (cm[op[3]], cm[op[3]])
                anchor_map[m][op[2]] = (cm[op[3]], cm[op[3]])
            elif op[0] == 'B1':
                anchor_map[m][op[1]] = (cm[op[2]], cm[op[3]])

    common_i = [i for i in range(len(c0)) if all(i in anchor_map[m] for m in range(M))]
    if not common_i:
        spans = [np.vstack([p[int(np.argmax(p[:, 1])):], p[:int(np.argmax(p[:, 1])) + 1]]) for p in pts_list]
        return [(spans, False)]

    n_anch = len(common_i)
    for ai in range(n_anch):
        i_s = common_i[ai]
        i_e = common_i[(ai + 1) % n_anch]
        if any(anchor_map[m][i_s][0] != anchor_map[m][i_s][1] for m in range(M)):
            bev_spans = []
            for m in range(M):
                ja, jb = anchor_map[m][i_s]
                if ja != jb:
                    sp = extract_open_span(pts_list[m], ja, jb)
                    bev_spans.append(np.vstack([sp[0:1], sp[-1:]]))
                else:
                    bev_spans.append(np.repeat(pts_list[m][ja:ja + 1], 2, axis=0))
            push_spans(bev_spans)

        cur_idx = [anchor_map[m][i_s][1] for m in range(M)]
        end_idx = [anchor_map[m][i_e][0] for m in range(M)]
        full_spans = [extract_open_span(pts_list[m], cur_idx[m], end_idx[m]) for m in range(M)]

        mid_c0 = []
        k = (i_s + 1) % len(c0)
        while k != i_e:
            mid_c0.append(k)
            k = (k + 1) % len(c0)

        if not mid_c0:
            push_spans(full_spans)
        else:
            def span_cum_frac(pts, si, ti, fsp):
                sub = extract_open_span(pts, si, ti)
                ls = float(np.sum(np.hypot(np.diff(sub[:, 0]), np.diff(sub[:, 1]))))
                lt = float(np.sum(np.hypot(np.diff(fsp[:, 0]), np.diff(fsp[:, 1]))))
                return ls / max(lt, 1e-9)

            events = []
            idx_m = 0
            while idx_m < len(mid_c0):
                ia = mid_c0[idx_m]
                if idx_m + 1 < len(mid_c0):
                    ib = mid_c0[idx_m + 1]
                    if abs(ang0[c0[ia]] + ang0[c0[ib]]) <= 30.0 and ang0[c0[ia]] * ang0[c0[ib]] < 0:
                        events.append(('F', ia, ib))
                        idx_m += 2
                        continue
                events.append(('S', ia))
                idx_m += 1

            f_prev = [0.0] * M
            for ev in events:
                if ev[0] == 'F':
                    ia, ib = ev[1], ev[2]
                    fa0 = span_cum_frac(pts0, cur_idx[0], c0[ia], full_spans[0])
                    fb0 = span_cum_frac(pts0, cur_idx[0], c0[ib], full_spans[0])
                    rem0 = max(fa0 + (1.0 - fb0), 1e-6)
                    f_col_ratio = fa0 / rem0
                    pre_spans = []
                    step_spans = []
                    for m in range(M):
                        if ia in anchor_map[m] and ib in anchor_map[m]:
                            ja = anchor_map[m][ia][0]
                            jb = anchor_map[m][ib][1]
                            fam = span_cum_frac(pts_list[m], cur_idx[m], ja, full_spans[m])
                            fbm = span_cum_frac(pts_list[m], cur_idx[m], jb, full_spans[m])
                            pre_spans.append(slice_open_span(full_spans[m], f_prev[m], fam))
                            step_spans.append(extract_open_span(pts_list[m], ja, jb))
                            f_prev[m] = fbm
                        else:
                            fm_mid = max(f_prev[m], min(1.0, f_col_ratio))
                            pre_spans.append(slice_open_span(full_spans[m], f_prev[m], fm_mid))
                            pt_c = point_on_span_at_frac(full_spans[m], fm_mid)
                            step_spans.append(np.vstack([pt_c, pt_c]))
                            f_prev[m] = fm_mid
                    push_spans(pre_spans)
                    push_spans(step_spans)
                else:
                    ia = ev[1]
                    fa0 = span_cum_frac(pts0, cur_idx[0], c0[ia], full_spans[0])
                    pre_spans = []
                    for m in range(M):
                        if ia in anchor_map[m]:
                            ja = anchor_map[m][ia][0]
                            fam = span_cum_frac(pts_list[m], cur_idx[m], ja, full_spans[m])
                        else:
                            fam = max(f_prev[m], min(1.0, fa0))
                        pre_spans.append(slice_open_span(full_spans[m], f_prev[m], fam))
                        f_prev[m] = fam
                    push_spans(pre_spans)
            push_spans([slice_open_span(full_spans[m], f_prev[m], 1.0) for m in range(M)])
    return span_items

def marry_polyline_contours_multi(raw_pts_list, fit_curves=True):
    M = len(raw_pts_list)
    pts_list = [clean_polyline(p) for p in raw_pts_list]
    ref_area = signed_area(pts_list[0])
    for m in range(1, M):
        if signed_area(pts_list[m]) * ref_area < 0:
            pts_list[m] = pts_list[m][::-1].copy()

    if len(set(len(p) for p in pts_list)) == 1 and len(pts_list[0]) <= 16:
        aligned = [pts_list[0]]
        n = len(pts_list[0])
        for m in range(1, M):
            best_s = min(range(n), key=lambda s: float(np.sum((pts_list[0] - np.roll(pts_list[m], s, axis=0)) ** 2)))
            aligned.append(np.roll(pts_list[m], best_s, axis=0))
        ok_fast = True
        for m in range(M - 1):
            a0, _, _ = contour_turns_and_hv_mask(aligned[m])
            a1, _, _ = contour_turns_and_hv_mask(aligned[m + 1])
            if np.any((np.abs(a0) <= 30.0) & (np.abs(a1) <= 30.0)) or np.any(a0 * a1 < 0):
                ok_fast = False
                break
        if ok_fast:
            fl1 = np.ones(n, dtype=np.uint8)
            return [(p, fl1) for p in aligned]

    span_items = _collect_aligned_spans_multi(pts_list)

    if fit_curves and any(not is_str for _, is_str in span_items):
        span_quads = []
        any_quad = False
        for sub_spans, is_str in span_items:
            if is_str:
                span_quads.append(None)
            else:
                qres = try_fit_curved_span_quad_multi(sub_spans, max_err=0.69)
                span_quads.append(qres)
                if qres is not None:
                    any_quad = True

        def assemble_and_validate(q_list):
            if not any(q is not None for q in q_list):
                return None, 999.0, 999.0
            out_pts = [[] for _ in range(M)]
            out_fl = []
            for (sub_spans, is_str), qr in zip(span_items, q_list):
                if is_str:
                    for m in range(M):
                        out_pts[m].append(sub_spans[m][:-1])
                    out_fl.append(np.ones(len(sub_spans[0]) - 1, dtype=np.uint8))
                elif qr is not None:
                    for m in range(M):
                        out_pts[m].append(qr[0][m])
                    out_fl.append(qr[1])
                else:
                    matched = match_curved_span_multi(sub_spans)
                    for m in range(M):
                        out_pts[m].append(matched[m][:-1])
                    out_fl.append(np.ones(len(matched[0]) - 1, dtype=np.uint8))
            c_pts = [np.vstack(out_pts[m]) for m in range(M)]
            c_fl = np.concatenate(out_fl)
            c_pts, c_fl = drop_contour_implied_midpoints(c_pts, c_fl)
            mk, mhv = _contour_quad_kink_hv_multi(c_pts, c_fl)
            if mk > 3.7 or mhv > 0.45:
                return None, mk, mhv
            flats = [flatten_tt_contour(c_pts[m], c_fl, 24) for m in range(M)]
            max_h = max(closed_hausdorff(raw_pts_list[m], flats[m]) for m in range(M))
            if max_h > 0.72:
                return None, mk, mhv
            valid_all = all(Polygon(fl).is_valid and Polygon(fl).area >= 1.0 for fl in flats)
            if valid_all:
                for m in range(M - 1):
                    for t in (0.25, 0.5, 0.75):
                        fl_t = flatten_tt_contour((1.0 - t) * c_pts[m] + t * c_pts[m + 1], c_fl, 16)
                        p_t = Polygon(fl_t)
                        if not p_t.is_valid or p_t.area < 1.0:
                            valid_all = False
                            break
                    if not valid_all:
                        break
            if valid_all:
                return [(c_pts[m], c_fl) for m in range(M)], mk, mhv
            return None, mk, mhv

        if any_quad:
            validated, mk, mhv = assemble_and_validate(span_quads)
            if validated is not None:
                return validated

            q_indices = [idx for idx, q in enumerate(span_quads) if q is not None]
            if mk > 3.7 and 2 <= len(q_indices) <= 8:
                best_partial = None
                for drop_i in q_indices:
                    trial = list(span_quads)
                    trial[drop_i] = None
                    val_t, _, _ = assemble_and_validate(trial)
                    if val_t is not None:
                        if best_partial is None or len(val_t[0][0]) < len(best_partial[0][0]):
                            best_partial = val_t
                if best_partial is not None:
                    return best_partial

    out_list = [[] for _ in range(M)]
    for sub_spans, is_str in span_items:
        matched = sub_spans if is_str else match_curved_span_multi(sub_spans)
        for m in range(M):
            out_list[m].extend(matched[m][:-1])
    res = [np.array(o, dtype=float) for o in out_list]
    res = polish_contour_kinks(res, raw_pts_list)
    fl1 = np.ones(len(res[0]), dtype=np.uint8)
    return [(p, fl1) for p in res]

def _pair_glyph_task(task):
    gname, contours_by_master, adv_by_master = task
    if all(len(cs) == 0 for cs in contours_by_master):
        return ('empty', gname, None, adv_by_master)
    n_c = len(contours_by_master[0])
    if any(len(cs) != n_c for cs in contours_by_master):
        return ('mismatch', gname, None, adv_by_master)
    flat_by_m = [[flatten_tt_contour(pts, fls) for pts, fls in cs] for cs in contours_by_master]
    tuples = pair_contours_multi(flat_by_m)
    if tuples is None:
        return ('mismatch', gname, None, adv_by_master)
    return ('paired', gname, tuples, adv_by_master)

def _marry_unique_contour_task(task):
    ckey_id, has_curves, rel_contours = task
    if has_curves:
        res = marry_quadratic_contours_multi(rel_contours)
    else:
        raw_p = [p for p, _ in rel_contours]
        res = marry_polyline_contours_multi(raw_p)
    coords_m = [np.round(p).astype(np.int32) for p, _ in res]
    fls = res[0][1].astype(np.uint8)

    n = len(fls)
    if n > 1:
        p0 = coords_m[0]
        rot = min(range(n), key=lambda i: (int(p0[i, 0]), int(p0[i, 1])))
        if rot > 0:
            coords_m = [np.roll(c, -rot, axis=0) for c in coords_m]
            fls = np.roll(fls, -rot)
    return ckey_id, coords_m, fls

def rel_contours(contours_m, tup):
    has_curves = any(not np.all(contours_m[m][k][1] & 1) for m, k in enumerate(tup))
    origins, rel, key = [], [], []
    for m, k in enumerate(tup):
        pts, fls = contours_m[m][k]
        if not has_curves:
            pts = flatten_tt_contour(pts, fls)
            fls = np.ones(len(pts), dtype=np.uint8)
        orig = (np.round(pts[0]).astype(np.int32) // 2) * 2
        rel_p = pts - orig
        origins.append(orig)
        rel.append((rel_p, fls))
        key.append(rel_p.astype(np.int32).tobytes() + b'|' + fls.tobytes())
    return has_curves, rel, origins, key

def once_round(rel, coords_m, fls):
    for (pts, f), c in zip(rel, coords_m):
        want, got = (signed_area(flatten_tt_contour(np.asarray(x, dtype=float), y)) for x, y in ((pts, f), (c, fls)))
        edge = flatten_tt_contour(np.asarray(pts, dtype=float), f)
        if abs(want - got) > .03 * abs(want) + .8 * float(np.hypot(*(edge - np.roll(edge, 1, axis=0)).T).sum()):
            return False
    return True

def holds(rel, coords_m, fls):
    import shapely
    if not once_round(rel, coords_m, fls):
        return False
    flat = [flatten_tt_contour(np.asarray(c, dtype=float), fls) for c in coords_m]
    for (pts, f), got in zip(rel, flat):
        if len(got) < 3 or closed_hausdorff(flatten_tt_contour(pts, f), got) > HOLD:
            return False
    for a, b in zip(coords_m, coords_m[1:]):
        if np.array_equal(a, b):
            continue
        mid = flatten_tt_contour((np.asarray(a, dtype=float) + b) / 2, fls)
        p = Polygon(mid)
        if not p.is_valid and shapely.make_valid(p).area > abs(signed_area(mid)) * 1.01 + 40:
            return False
    return True

HOLD = 1.5
LEVEL = 1.0
HOME = 0

def _marry_and_hold(task):
    cid, c, fl = _marry_unique_contour_task(task)
    return cid, c, fl, holds(task[2], c, fl)

def _marry_block(tasks):
    return [_marry_and_hold(t) for t in tasks]

def _strict_runs_task(task):
    gname, cs, adv = task
    M, i, out = len(cs), 0, []

    def clamp(i, j):
        name = gname if i <= HOME <= j else f"{gname}.m{i}"
        return name, [cs[min(max(m, i), j)] for m in range(M)], [adv[min(max(m, i), j)] for m in range(M)]

    def good(i, j):
        res = _pair_glyph_task(clamp(i, j))
        if res[0] == 'empty':
            return True
        if res[0] != 'paired':
            return False
        held = clamp(i, j)[1]
        for tup in res[2]:
            curves, rel, _, _ = rel_contours(held, tup)
            if not _marry_and_hold((0, curves, rel))[3]:
                return False
        return True

    while i < M:
        j = i
        while j + 1 < M and good(i, j + 1):
            j += 1
        out.append((i, j))
        i = j + 1
    return gname, out

def _runs_task(task):
    gname, cs, adv = task
    M, i, out = len(cs), 0, []
    while i < M:
        j = i
        while j + 1 < M and _pair_glyph_task((gname, cs[i:j + 2], adv))[0] in ('paired', 'empty'):
            j += 1
        name = gname if i <= HOME <= j else f"{gname}.m{i}"
        held = [cs[min(max(m, i), j)] for m in range(M)]
        wide = [adv[min(max(m, i), j)] for m in range(M)]
        out.append((i, j, name, held, _pair_glyph_task((name, held, wide))))
        i = j + 1
    return gname, out

def _iup_glyph_task(task):
    gn0, master_full, end_pts, fls, locations, iup_tol = task
    x, full = [l['wght'] for l in locations], np.stack([np.asarray(m, dtype=float) for m in master_full])
    home = full[HOME]
    coords0_full = [(int(a), int(b)) for a, b in home]
    starts = [0] + [e + 1 for e in end_pts]

    def same(k, a, b):
        t = full[a] + (full[b] - full[a]) * (x[k] - x[a]) / (x[b] - x[a])
        if np.abs(t[-4:] - full[k][-4:]).max() > LEVEL:
            return False
        if np.abs(t - full[k]).max() <= LEVEL:
            return True
        return all(closed_hausdorff(flatten_tt_contour(t[i:j], fls[i:j]), flatten_tt_contour(full[k][i:j], fls[i:j])) <= LEVEL * 1.5 for i, j in zip(starts, starts[1:]))

    tv_specs = []
    for side in (range(HOME, len(x)), range(HOME, -1, -1)):
        side, knots, at = list(side), [HOME], 0
        while at < len(side) - 1:
            to = len(side) - 1
            while to > at + 1:
                a, b = side[at], side[to]
                if all(same(k, a, b) for k in side[at + 1:to]):
                    break
                to -= 1
            at = to
            knots.append(side[at])
        for i in range(1, len(knots)):
            d_arr = np.rint(full[knots[i]] - home).astype(int)
            if not d_arr.any():
                continue
            peak, near = x[knots[i]], x[knots[i - 1]]
            far = x[knots[i + 1]] if i + 1 < len(knots) else peak
            sup = {'wght': (min(near, far, peak), peak, max(near, far, peak))}
            deltas = [(int(u), int(v)) for u, v in d_arr]
            if iup_tol is not None and iup_tol >= 0.0:
                deltas = list(iup_delta_optimize(deltas, coords0_full, end_pts, tolerance=iup_tol))
            tv_specs.append((sup, deltas))
    return gn0, tv_specs

def marry_single_glyph(task):
    status, gname, tuples, adv_by_master = _pair_glyph_task(task)
    if status != 'paired':
        return (status, gname, adv_by_master) if status == 'empty' else ('mismatch', gname, None, None, None, adv_by_master)
    _, contours_by_master, _ = task
    M = len(contours_by_master)
    flat_by_m = [[flatten_tt_contour(pts, fls) for pts, fls in cs] for cs in contours_by_master]
    coords_by_m = [[] for _ in range(M)]
    flags_all = []
    end_pts = []
    pt_cursor = 0
    for tup in tuples:
        has_curves = any(not np.all(contours_by_master[m][tup[m]][1] & 1) for m in range(M))
        if has_curves:
            res_c = marry_quadratic_contours_multi([contours_by_master[m][tup[m]] for m in range(M)])
        else:
            res_c = marry_polyline_contours_multi([flat_by_m[m][tup[m]] for m in range(M)])
        n_pts = len(res_c[0][0])
        for m in range(M):
            coords_by_m[m].append(res_c[m][0])
        flags_all.append(res_c[0][1])
        pt_cursor += n_pts
        end_pts.append(pt_cursor - 1)
    return ('ok', gname, [np.vstack(coords_by_m[m]).astype(np.int32) for m in range(M)],
            np.concatenate(flags_all).astype(np.uint8), end_pts, adv_by_master)

def make_glyph_from_arrays(coords_int, flags_u8, end_pts):
    g = Glyph()
    g.numberOfContours = len(end_pts)
    g.coordinates = GlyphCoordinates([(int(x), int(y)) for x, y in coords_int])
    g.flags = bytearray(int(f) for f in flags_u8)
    g.endPtsOfContours = [int(e) for e in end_pts]
    from fontTools.ttLib.tables import ttProgram
    g.program = ttProgram.Program()
    g.program.fromBytecode(b'')
    return g

def build_variable_font(font_paths, weights, out_path, only_text=None, workers=None, iup_tol=None, default=None):
    global HOME, LEVEL
    HOME = sorted(float(w) for w in weights).index(float(default)) if default is not None else 0
    t_start = time.time()
    if len(font_paths) < 2:
        raise ValueError("Need at least two input fonts")
    if len(font_paths) != len(weights):
        raise ValueError("Number of --weights must match number of input fonts")

    order = sorted(range(len(weights)), key=lambda i: weights[i])
    font_paths = [font_paths[i] for i in order]
    weights = [float(weights[i]) for i in order]
    M = len(font_paths)

    fonts = [TTFont(p) for p in font_paths]
    cmaps = [f.getBestCmap() for f in fonts]

    common_cps = sorted(set.intersection(*(set(cm.keys()) for cm in cmaps)))
    if only_text is not None:
        want = {ord(ch) for ch in only_text}
        want.add(0x20)
        common_cps = [cp for cp in common_cps if cp in want]

    base_font = fonts[0]
    base_font.flavor = None
    LEVEL = base_font['head'].unitsPerEm / 1000

    for sub in base_font['cmap'].tables:
        _ = sub.cmap

    cp_to_gname = {}
    want_g = {'.notdef'}
    for cp in common_cps:
        gn = cmaps[0][cp]
        cp_to_gname[cp] = gn
        want_g.add(gn)
    keep_gnames = [gn for gn in base_font.getGlyphOrder() if gn in want_g]
    seen_g = set(keep_gnames)

    gname_in_m = {'.notdef': ['.notdef'] * M}
    for cp, gn0 in cp_to_gname.items():
        if gn0 not in gname_in_m:
            gname_in_m[gn0] = [cmaps[m][cp] for m in range(M)]

    raw_by_glyph = {}
    pair_tasks = []
    for gn0 in keep_gnames:
        gns = gname_in_m[gn0]
        contours_m = [extract_glyph_contours(fonts[m], gns[m]) for m in range(M)]
        adv_m = [int(fonts[m]['hmtx'][gns[m]][0]) for m in range(M)]
        raw_by_glyph[gn0] = (contours_m, adv_m)
        pair_tasks.append((gn0, contours_m, adv_m))

    n_workers = workers if workers is not None else min(4, os.cpu_count() or 1)
    if n_workers > 1 and len(pair_tasks) > 32:
        with mp.Pool(n_workers) as pool:
            pair_results = pool.map(_pair_glyph_task, pair_tasks, chunksize=max(1, len(pair_tasks) // (n_workers * 8)))
    else:
        pair_results = [_pair_glyph_task(t) for t in pair_tasks]

    split = {r[1] for r in pair_results if r[0] == 'mismatch'}
    split_tasks = [t for t in pair_tasks if t[0] in split]
    if n_workers > 1 and len(split_tasks) > 32:
        with mp.Pool(n_workers) as pool:
            runs = pool.map(_runs_task, split_tasks, chunksize=max(1, len(split_tasks) // (n_workers * 8)))
    else:
        runs = [_runs_task(t) for t in split_tasks]
    run_rules = []
    pair_results = [r for r in pair_results if r[0] != 'mismatch']
    for gn0, parts in runs:
        for i, j, name, held, res in parts:
            pair_results.append(res)
            raw_by_glyph[name] = (held, res[3])
            if not i <= HOME <= j:
                run_rules.append((i, j, gn0, name))

    uniq, glyph_contour_refs, married_by_id = {}, {}, {}
    kept_path, kept = os.fspath(out_path) + '.kept', {}
    if os.path.exists(kept_path):
        with open(kept_path, 'rb') as f:
            try:
                while True:
                    kept.update(pickle.load(f))
            except (EOFError, pickle.UnpicklingError):
                pass

    def settle(results):
        tasks, order = [], []
        for status, gn0, tuples, _ in results:
            if status != 'paired':
                continue
            refs = []
            for tup in tuples:
                curves, rel, origins, key = rel_contours(raw_by_glyph[gn0][0], tup)
                key = hashlib.sha256(bytes([curves, len(key)]) + b''.join(hashlib.sha256(k).digest() for k in key)).digest()
                if key not in uniq:
                    uniq[key] = len(uniq)
                    if key in kept:
                        c, fl, ok = kept[key]
                        married_by_id[uniq[key]] = (c, fl, ok and once_round(rel, c, fl))
                    else:
                        p0 = rel[0][0]
                        order.append((curves, len(p0), int(np.ptp(p0[:, 0])) // 16, int(np.ptp(p0[:, 1])) // 16, len(tasks)))
                        tasks.append((key, curves, rel))
                refs.append((uniq[key], origins))
            glyph_contour_refs[gn0] = refs
        todo, done, last = [tasks[o[4]] for o in sorted(order)], 0, time.time()
        print(f"{len(uniq)} shapes, {len(todo)} to marry, {time.time() - t_start:.0f} s", flush=True)
        blocks = [todo[i:i + 24] for i in range(0, len(todo), 24)]
        pool = mp.Pool(n_workers) if n_workers > 1 and len(blocks) > 1 else None
        with open(kept_path, 'ab') as f:
            for got in (pool.imap_unordered(_marry_block, blocks) if pool else map(_marry_block, blocks)):
                fresh = {key: (c, fl, ok) for key, c, fl, ok in got}
                pickle.dump(fresh, f)
                f.flush()
                for key, v in fresh.items():
                    married_by_id[uniq[key]] = v
                done += len(got)
                if time.time() - last > 60:
                    last = time.time()
                    print(f"{done} of {len(todo)}, {last - t_start:.0f} s", flush=True)
        if pool:
            pool.close()
            pool.join()

    settle(pair_results)
    torn = {gn0 for gn0, refs in glyph_contour_refs.items() if not all(married_by_id[cid][2] for cid, _ in refs)}
    if torn:
        origin_of = {name: gn0 for _, _, gn0, name in run_rules}
        torn = {origin_of.get(g, g) for g in torn}
        print(f"{len(torn)} signs with a shape that does not hold, each split where it has to be", flush=True)
        again = [t for t in pair_tasks if t[0] in torn]
        run_rules = [r for r in run_rules if r[2] not in torn]
        gone = torn | {name for name, gn0 in origin_of.items() if gn0 in torn}
        pair_results = [r for r in pair_results if r[1] not in gone]
        name_of = {t[0]: hashlib.sha256(repr((HOLD, [a for a in t[2]], [[(p.tobytes(), f.tobytes()) for p, f in c] for c in t[1]])).encode()).digest() for t in again}
        runs, last = [], time.time()
        with mp.Pool(n_workers) as pool, open(kept_path, 'ab') as f:
            for gn0, cuts in pool.imap_unordered(_strict_runs_task, [t for t in again if name_of[t[0]] not in kept], chunksize=1):
                kept[name_of[gn0]] = cuts
                pickle.dump({name_of[gn0]: cuts}, f)
                f.flush()
                if time.time() - last > 60:
                    last = time.time()
                    print(f"split so far {sum(n in kept for n in name_of.values())} of {len(again)}, {last - t_start:.0f} s", flush=True)
        for t in again:
            parts = []
            for i, j in kept[name_of[t[0]]]:
                name = t[0] if i <= HOME <= j else f"{t[0]}.m{i}"
                held, wide = ([x[min(max(m, i), j)] for m in range(M)] for x in (t[1], t[2]))
                parts.append((i, j, name, held, _pair_glyph_task((name, held, wide))))
            runs.append((t[0], parts))
        fresh = []
        for gn0, parts in runs:
            for i, j, name, held, res in parts:
                fresh.append(res)
                raw_by_glyph[name] = (held, res[3])
                if not i <= HOME <= j:
                    run_rules.append((i, j, gn0, name))
        for g in gone:
            glyph_contour_refs.pop(g, None)
        pair_results += fresh
        split |= torn
        settle(fresh)
        left = {gn0 for _, gn0, _, _ in fresh if not all(married_by_id[cid][2] for cid, _ in glyph_contour_refs.get(gn0, []))}
        print(f"{len(left)} still do not hold: {' '.join(sorted(left)[:40])}", flush=True)

    w_min, w_max = weights[0], weights[-1]
    w_home = weights[HOME]
    norm_coords = [(w - w_home) / ((w_home - w_min) if w < w_home else max(w_max - w_home, 1e-9)) for w in weights]
    locations = [{'wght': nc} for nc in norm_coords]
    var_model = VariationModel(locations, axisOrder=['wght'])

    new_glyf = base_font['glyf']
    new_hmtx = base_font['hmtx']
    gvar = newTable('gvar')
    gvar.version = 1
    gvar.reserved = 0
    gvar.variations = {}

    final_glyph_order = list(keep_gnames)
    mismatched_gnames = sorted(split)
    mid_norms = [0.5 * (norm_coords[m] + norm_coords[m + 1]) for m in range(M - 1)]
    rvrn_rules = [{} for _ in range(M)]
    for i, j, gn0, name in run_rules:
        final_glyph_order.append(name)
        for m in range(i, j + 1):
            rvrn_rules[m][gn0] = name

    any_adv_diff = False
    adv_deltas_by_glyph = {}

    if only_text is not None:
        for old_g in list(new_glyf.glyphs.keys()):
            if old_g not in seen_g:
                del new_glyf.glyphs[old_g]
                if old_g in new_hmtx.metrics:
                    del new_hmtx.metrics[old_g]

    iup_tasks = []
    n_ok = 0

    for status, gn0, tuples, adv_m in pair_results:
        if status == 'empty':
            gvar.variations[gn0] = []
            if any(a != adv_m[0] for a in adv_m):
                any_adv_diff = True
                adv_deltas_by_glyph[gn0] = adv_m
            continue

        if status == 'paired':
            n_ok += 1
            refs = glyph_contour_refs[gn0]
            coords_by_m = [[] for _ in range(M)]
            flags_all = []
            end_pts = []
            pt_cursor = 0
            for cid, origins in refs:
                m_coords, m_fls, _ = married_by_id[cid]
                n_pts = len(m_fls)
                for m in range(M):
                    coords_by_m[m].append(m_coords[m] + origins[m])
                flags_all.append(m_fls)
                pt_cursor += n_pts
                end_pts.append(pt_cursor - 1)

            stacked_coords = [np.vstack(coords_by_m[m]).astype(np.int32) for m in range(M)]
            stacked_flags = np.concatenate(flags_all).astype(np.uint8)

            g0 = make_glyph_from_arrays(stacked_coords[HOME], stacked_flags, end_pts)
            g0.recalcBounds(new_glyf)
            new_glyf[gn0] = g0
            new_hmtx[gn0] = (adv_m[HOME], g0.xMin if g0.numberOfContours > 0 else 0)

            if any(a != adv_m[0] for a in adv_m):
                any_adv_diff = True
                adv_deltas_by_glyph[gn0] = adv_m

            master_full = []
            for m in range(M):
                ph = np.array([[0, 0], [adv_m[m], 0], [0, 0], [0, 0]], dtype=np.int32)
                master_full.append(np.vstack([stacked_coords[m], ph]))
            iup_tasks.append((gn0, master_full, end_pts, stacked_flags, locations, iup_tol))

    if n_workers > 1 and len(iup_tasks) > 64:
        chunk_i = max(1, len(iup_tasks) // (n_workers * 8))
        with mp.Pool(n_workers) as pool:
            iup_results = pool.map(_iup_glyph_task, iup_tasks, chunksize=chunk_i)
    else:
        iup_results = [_iup_glyph_task(t) for t in iup_tasks]

    for gn0, tv_specs in iup_results:
        gvar.variations[gn0] = [TupleVariation(sup, deltas) for sup, deltas in tv_specs]

    base_font.setGlyphOrder(final_glyph_order)
    if only_text is not None:
        for sub in base_font['cmap'].tables:
            sub.cmap = {cp: cp_to_gname[cp] for cp in common_cps if cp <= 0xFFFF or sub.format == 12}

    name_tbl = base_font['name']
    next_name_id = max((r.nameID for r in name_tbl.names), default=255) + 1
    next_name_id = max(next_name_id, 256)

    def add_name(text):
        nonlocal next_name_id
        nid = next_name_id
        next_name_id += 1
        name_tbl.setName(text, nid, 3, 1, 0x0409)
        return nid

    axis_name_id = add_name("Weight")
    fvar = newTable('fvar')
    ax = Axis()
    ax.axisTag = 'wght'
    ax.minValue = w_min
    ax.defaultValue = w_home
    ax.maxValue = w_max
    ax.axisNameID = axis_name_id
    fvar.axes = [ax]
    fvar.instances = []
    weight_labels = {100: "Thin", 200: "ExtraLight", 300: "Light", 400: "Regular",
                     500: "Medium", 600: "SemiBold", 700: "Bold", 800: "ExtraBold", 900: "Black"}
    stat_values = []
    for w in weights:
        lbl = weight_labels.get(int(round(w)), f"Weight {int(round(w))}")
        inst = NamedInstance()
        inst.subfamilyNameID = add_name(lbl)
        inst.coordinates = {'wght': w}
        fvar.instances.append(inst)
        stat_values.append({'name': lbl, 'value': w, 'flags': 2 if w == w_home else 0})

    base_font['fvar'] = fvar
    base_font['gvar'] = gvar

    buildStatTable(base_font, [{'tag': 'wght', 'name': 'Weight', 'values': stat_values}], macNames=False)

    if any_adv_diff:
        from fontTools.varLib.builder import buildVarStore, buildVarRegionList, buildVarData
        from fontTools.ttLib.tables import otTables
        region_list = buildVarRegionList(
            [{'wght': sup['wght']} for sup in var_model.supports[1:]],
            ['wght'],
        )
        items = []
        for gn in final_glyph_order:
            if gn in adv_deltas_by_glyph:
                ds = var_model.getDeltas(adv_deltas_by_glyph[gn])
                items.append([int(round(ds[k])) for k in range(1, len(ds))])
            else:
                items.append([0] * (M - 1))
        var_data = buildVarData(list(range(M - 1)), items, optimize=False)
        hvar = newTable('HVAR')
        hvar.table = otTables.HVAR()
        hvar.table.Version = 0x00010000
        hvar.table.VarStore = buildVarStore(region_list, [var_data])
        hvar.table.AdvWidthMap = None
        hvar.table.LsbMap = None
        hvar.table.RsbMap = None
        base_font['HVAR'] = hvar

    cond_substs = []
    for k in range(M):
        if not rvrn_rules[k]:
            continue
        lo = mid_norms[k - 1] if k else norm_coords[0]
        hi = mid_norms[k] if k < M - 1 else 1.0

        cond_substs.append(([{'wght': (lo, hi)}], rvrn_rules[k]))
    if cond_substs:

        cond_substs.reverse()

    base_font['OS/2'].usWeightClass = int(round(w_home))
    base_font['maxp'].numGlyphs = len(final_glyph_order)

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    if out_path.lower().endswith('.woff2'):
        base_font.flavor = 'woff2'
    else:
        base_font.flavor = None
    base_font.save(out_path)

    elapsed = time.time() - t_start
    print(f"Married {n_ok} glyphs ({len(mismatched_gnames)} signs in {len(mismatched_gnames) + len(run_rules)} runs, {len(uniq)} unique contours) across {M} masters "
          f"in {elapsed:.2f}s -> {out_path}")
    return {
        'rules': cond_substs,
        'elapsed': elapsed,
        'married': n_ok,
        'mismatched': mismatched_gnames,
    }
