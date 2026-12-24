from math import hypot
from shapely.geometry import Polygon
from shapely.ops import unary_union
from pen import draw, sort
from rules import BESIDE, FULL, GAP, HOLE, LEG, LOOSE, SLIT, STEPS

def split(lines, box):
    out = []
    for line in lines:
        run = [line[0]]
        for a, b in zip(line, line[1:]):
            if len(run) > 1 and sort(run[-2], run[-1], box) != sort(a, b, box): out.append(run); run = [a]
            run.append(b)
        out.append(run)
    return out

def weigh(lines, box, rule, tall, left=None):
    size = (box[2] - box[0]) * (box[3] - box[1]); kinds = [sort(l[0], l[1], box) for l in lines]; all_ = range(len(lines))
    parts = [(i, a, b) for i, l in enumerate(lines) for a, b in zip(l, l[1:])]; count = range(len(parts)); way = [(b[0] - a[0], b[1] - a[1]) for _, a, b in parts]
    quads = lambda own: [Polygon(q).buffer(0) for _, q in draw(lines, box, own, square=True)]
    hair = rule['hair']; thin = quads([hair] * len(lines))
    near = [{k for k in count if k != i and thin[i].distance(thin[k]) <= 10} for i in count]
    slant = lambda u, v: abs(u[0] * v[1] - u[1] * v[0]) / hypot(*u) / hypot(*v)
    apart = {}
    for i in count:
        for k in range(i):
            far = thin[i].distance(thin[k])
            if left and left[parts[i][0]] != left[parts[k][0]]: apart[i, k] = BESIDE; continue
            if far <= 10: continue
            if slant(way[i], way[k]) < .19: apart[i, k] = min(GAP, .5 * far)
            elif not near[i] & near[k]: apart[i, k] = 0
    holes = lambda s, least: sum(1 for p in getattr(s, 'geoms', [s]) for r in p.interiors if Polygon(r).area > least)
    slits = lambda s: s.buffer(11, join_style='bevel').buffer(-11, join_style='bevel').difference(s).area
    dense = sum(hypot(x * (box[2] - box[0]), y * (box[3] - box[1])) / 100 for x, y in way) * 805000 / size
    bar = max(46, min(rule['bar'], rule['bar'] * (6400 / dense) ** .5)); keep = holes(unary_union(thin), 5200)
    crowd = sum(abs(y) for (x, y), (i, _, _) in zip(way, parts) if kinds[i] == 'post') / 100; post = rule['post'] * min(1, (rule.get('crowd', 99) / max(crowd, .1)) ** .5)
    goal = [tall[i] or (post if kinds[i] == 'post' else LEG * rule['tall'] if abs(lines[i][0][1] - lines[i][-1][1]) > 4 else bar) for i in all_]
    def grow(goal):
        own = [(hair[0] * 1.35, 44) if k == 'post' else (62, 44) for k in kinds]; live = set(all_); q = quads(own); s = unary_union(q); slit, least = slits(s), min(keep, holes(s, HOLE)); low = list(own); far = {(x, y): g for (x, y), g in apart.items() if (q[x].distance(q[y]) >= g if g else q[x].intersection(q[y]).area <= 900)}
        for step in range(1, STEPS + 1):
            for i in sorted(live, key=lambda i: kinds[i] == 'post'):
                a = 0 if kinds[i] == 'post' else 1; old = own[i]; new = list(old); new[a] = low[i][a] + (goal[i] - low[i][a]) * step / STEPS
                own[i] = tuple(new); q = quads(own)
                good = all(q[x].distance(q[y]) >= g if g else q[x].intersection(q[y]).area <= 900 for (x, y), g in far.items() if i in (parts[x][0], parts[y][0]))
                if good:
                    s = unary_union(q); now = slits(s); good = s.area / size <= FULL and holes(s, HOLE) >= least and now - slit <= SLIT
                    if good: slit = now
                if not good: own[i] = old; live.discard(i)
            if not live: break
        return own
    own = grow(goal); posts = sorted(own[i][0] for i in all_ if kinds[i] == 'post')
    if posts and posts[-1] > posts[0] * LOOSE: own = grow([min(goal[i], max(posts[0] * LOOSE, posts[len(posts) * 2 // 3] * 1.1)) if kinds[i] == 'post' else goal[i] for i in all_])
    return [(round(w), round(h)) for w, h in own]

def fine(lines, box, hair):
    level = [(l[0][1], *sorted((l[0][0], l[-1][0]))) for l in lines if len(l) == 2 and abs(l[0][1] - l[1][1]) <= 4]; tall = box[3] - box[1]
    near = [abs(a[0] - b[0]) / 100 * (tall - hair[1]) for i, a in enumerate(level) for b in level[:i] if min(a[2], b[2]) - max(a[1], b[1]) > 10 and abs(a[0] - b[0]) > 3]
    return hair[0], round(max(34, min([hair[1], *(.56 * n for n in near)])))
