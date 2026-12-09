"""Tree orientation, completeness, clearance checks and output for routelib."""
import collections
import json
import math
import os

from routelib import (BOARD, CONN, CONN_NAME, EDGE, MINCLR, OUT, P, PATHS, PID, SPK, WARNCLR,
                      by, conn_of, netof, par)


def orient(paths):
    """Per connection: assert a spanning tree, root it, point every path at the root."""
    groups = collections.defaultdict(list)
    for p in paths:
        groups[conn_of(p.start)].append(p)
        assert conn_of(p.end) == conn_of(p.start), ("path joins two connections", p.start, p.end)
    problems = []
    for c, ps in groups.items():
        ports = CONN[c]
        if len(ps) != len(ports) - 1:
            problems.append("%s: %d ports, %d paths" % (CONN_NAME[c], len(ports), len(ps)))
        adj = collections.defaultdict(list)
        for p in ps:
            adj[p.start].append(p)
            adj[p.end].append(p)
        root = sorted(ports)[0]
        seen, stack = {root}, [root]
        while stack:
            n = stack.pop()
            for p in adj[n]:
                other = p.end if p.start == n else p.start
                if other in seen:
                    continue
                if p.start != other:     # must run child -> parent
                    p.reverse()
                seen.add(other)
                stack.append(other)
        miss = sorted(set(ports) - seen)
        if miss:
            problems.append("%s: not reached %s" % (CONN_NAME[c], miss))
    for c in CONN:
        if c not in groups and len(CONN[c]) > 1:
            problems.append("%s: no paths (unrouted in this stage)" % CONN_NAME[c])
    return problems


def order(paths):
    starts = [p.start for p in paths]
    assert len(set(starts)) == len(starts), [s for s in starts if starts.count(s) > 1]
    pending, out = list(paths), []
    while pending:
        ready = [q for q in pending if not any(o.end == q.start for o in pending if o is not q)]
        assert ready, "cycle in path tree"
        for q in ready:
            out.append(q)
            pending.remove(q)
    return out


# ---- geometry -------------------------------------------------------------
def seg_pt(ax, ay, bx, by_, px, py):
    dx, dy = bx - ax, by_ - ay
    L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


def seg_seg(a, b):
    (ax, ay, bx, by_), (cx, cy, dx, dy) = a, b

    def o(px, py, qx, qy, rx, ry):
        return (qx - px) * (ry - py) - (qy - py) * (rx - px)
    o1, o2 = o(ax, ay, bx, by_, cx, cy), o(ax, ay, bx, by_, dx, dy)
    o3, o4 = o(cx, cy, dx, dy, ax, ay), o(cx, cy, dx, dy, bx, by_)
    if o1 * o2 < 0 and o3 * o4 < 0:
        return 0.0
    return min(seg_pt(ax, ay, bx, by_, cx, cy), seg_pt(ax, ay, bx, by_, dx, dy),
               seg_pt(cx, cy, dx, dy, ax, ay), seg_pt(cx, cy, dx, dy, bx, by_))


def dist(g1, g2):
    if g1[0] == "seg" and g2[0] == "seg":
        return seg_seg(g1[1:5], g2[1:5]) - g1[5] - g2[5]
    if g1[0] == "rect" and g2[0] == "rect":
        dx = max(g1[1] - g2[3], g2[1] - g1[3], 0)
        dy = max(g1[2] - g2[4], g2[2] - g1[4], 0)
        return math.hypot(dx, dy)
    if g1[0] == "rect":
        g1, g2 = g2, g1
    _, x1, y1, x2, y2, r = g1
    _, rx1, ry1, rx2, ry2 = g2
    if (rx1 <= x1 <= rx2 and ry1 <= y1 <= ry2) or (rx1 <= x2 <= rx2 and ry1 <= y2 <= ry2):
        return -r
    edges = [(rx1, ry1, rx2, ry1), (rx2, ry1, rx2, ry2), (rx2, ry2, rx1, ry2), (rx1, ry2, rx1, ry1)]
    return min(seg_seg((x1, y1, x2, y2), e) for e in edges) - r


def copper_objects(paths):
    obj, uniq = [], [0]

    def pad_net(e):
        k = PID.get(e.get("pcb_port_id"))
        if k and SPK[k] in par:
            return netof(k), k
        uniq[0] += 1
        return "nc%d" % uniq[0], k or "pad?"

    def rect(layer, net, name, x1, y1, x2, y2):
        obj.append((layer, net, name, ("rect", min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2))))

    def seg(layer, net, name, x1, y1, x2, y2, w):
        obj.append((layer, net, name, ("seg", x1, y1, x2, y2, w / 2)))
    for e in by["pcb_smtpad"]:
        net, name = pad_net(e)
        w, h = e["width"], e["height"]
        if e.get("ccw_rotation") in (90, 270):
            w, h = h, w
        rect(e["layer"], net, name, e["x"] - w / 2, e["y"] - h / 2, e["x"] + w / 2, e["y"] + h / 2)
    for e in by["pcb_plated_hole"]:
        net, name = pad_net(e)
        for layer in ("top", "bottom"):
            if e["shape"] == "circle":
                seg(layer, net, name, e["x"], e["y"], e["x"], e["y"], e["outer_diameter"])
            else:
                w = e.get("rect_pad_width") or e.get("outer_width")
                h = e.get("rect_pad_height") or e.get("outer_height")
                rect(layer, net, name, e["x"] - w / 2, e["y"] - h / 2, e["x"] + w / 2, e["y"] + h / 2)
    for e in by["pcb_hole"]:
        uniq[0] += 1
        for layer in ("top", "bottom"):   # 0.3 mm copper keep-back from bare holes
            seg(layer, "hole%d" % uniq[0], "hole", e["x"], e["y"], e["x"], e["y"], e["hole_diameter"] + 0.2)
    npads = len(obj)
    for p in paths:
        name = ("v1 " if p.raw else "") + p.start + ">" + p.end
        prev = None
        for it in p.items:
            if it[0] == "w":
                if prev and prev[4] == it[4]:
                    seg(it[4], netof(p.start), name, prev[1], prev[2], it[1], it[2], max(prev[3], it[3]))
                prev = it
            else:
                for layer in ("top", "bottom"):
                    seg(layer, netof(p.start), name + " via", it[1], it[2], it[1], it[2], it[3])
                prev = None
    return obj, npads


def check(paths, keepouts, keepout_exempt):
    obj, npads = copper_objects(paths)
    viol, worst = [], (9, None)
    for i in range(len(obj)):
        for j in range(max(i + 1, npads), len(obj)):
            a, b = obj[i], obj[j]
            if a[0] != b[0] or a[1] == b[1]:
                continue
            dd = dist(a[3], b[3])
            if dd < worst[0]:
                worst = (dd, (a[2], b[2], a[0]))
            if dd < MINCLR - 1e-3:
                viol.append((round(dd, 3), a[0], a[2], b[2]))
    x0, y0, x1, y1 = BOARD
    edge = []
    for o in obj[npads:]:
        g = o[3]
        lo = min(g[1] - x0, g[3] - x0, x1 - g[1], x1 - g[3], g[2] - y0, g[4] - y0, y1 - g[2], y1 - g[4]) - g[5]
        if lo < EDGE - 1e-3:
            edge.append((round(lo, 3), o[2]))
    ko = []
    for (layer, x_0, y_0, x_1, y_1, label) in keepouts:
        r = ("rect", x_0, y_0, x_1, y_1)
        for o in obj[npads:]:
            if o[0] != layer or keepout_exempt(label, o[2]):
                continue
            dd = dist(o[3], r)
            if dd < 0.0 - 1e-6:
                ko.append((round(dd, 3), label, o[2]))
    return viol, worst, edge, ko


def write(paths, save=True):
    """Serialize the ordered paths; save=False only measures (partial steps)."""
    out, nvia = [], 0
    length = collections.Counter()
    for p in paths:
        route, prev = [], None
        for it in p.items:
            if it[0] == "w":
                route.append({"route_type": "wire", "x": round(it[1], 6), "y": round(it[2], 6),
                              "width": it[3], "layer": it[4]})
                if prev and prev[4] == it[4]:
                    length[it[4]] += math.hypot(it[1] - prev[1], it[2] - prev[2])
                prev = it
            else:
                nvia += 1
                route.append({"route_type": "via", "x": round(it[1], 6), "y": round(it[2], 6),
                              "from_layer": it[5], "to_layer": it[6],
                              "via_diameter": it[3], "via_hole_diameter": it[4]})
                prev = None
        sx, sy = P[p.start]
        ex, ey = P[p.end]
        route[0]["x"], route[0]["y"] = sx, sy
        route[-1]["x"], route[-1]["y"] = ex, ey
        comp, pin = p.start.split(".")
        out.append({"connection": ".%s > .%s" % (comp, pin), "route": route})
    text = json.dumps(out, indent=1) + "\n"
    if save and (not os.path.exists(OUT) or open(OUT).read() != text):
        with open(OUT, "w") as f:       # one write(): the dev viewer watches this file
            f.write(text)
    return len(out), nvia, length
