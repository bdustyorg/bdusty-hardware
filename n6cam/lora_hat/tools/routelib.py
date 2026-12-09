"""Frozen-route engine for the N6 sense hat (used by tools/routes_gen.py).

Adapted from an earlier tscircuit board's route generator. Reads the pad
positions from dist/index/circuit.json, lets routes_gen.py describe each
connection as a Path (45-degree segments, or raw v1 copper), then:

  - orients every net's paths as a tree toward one root port and emits them
    leaf-first (tscircuit core's pcbTracePaths rules: each path runs port ->
    port of the same connection, a port starts at most one path, and a path
    may only end on a port that has not been used as a start yet);
  - checks that each connection in the selected groups is complete (a
    spanning tree: n ports, n - 1 paths, no cycle);
  - checks copper-to-copper clearance between different nets, copper to the
    board edge and to bare holes, and keepout overlap;
  - writes index.routes.json in one write() call.

Pure python3 stdlib; never runs the tscircuit toolchain.
"""
import collections
import json
import math
import os

HAT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CJ = os.path.join(HAT, "dist", "index", "circuit.json")
OUT = os.path.join(HAT, "index.routes.json")
MINCLR = 0.2      # target copper-to-copper clearance between different nets (mm)
WARNCLR = 0.15    # hard floor (board minTraceToPadEdgeClearance)
EDGE = 0.3        # copper to board edge (same as the pour's boardEdgeMargin)
BOARD = (-0.3, -7.5, 35.7, 21.0)   # outline x0, y0, x1, y1

d = json.load(open(CJ))
by = collections.defaultdict(list)
for e in d:
    by[e["type"]].append(e)
SP = {e["source_port_id"]: e for e in by["source_port"]}
SC = {e["source_component_id"]: e["name"] for e in by["source_component"]}

P, PL, PID, SPK = {}, {}, {}, {}
for p in by["pcb_port"]:
    s = SP[p["source_port_id"]]
    k = SC[s["source_component_id"]] + "." + s["name"]
    P[k] = (p["x"], p["y"])
    PL[k] = p["layers"]
    PID[p["pcb_port_id"]] = k
    SPK[k] = p["source_port_id"]

par = {}


def find(x):
    while par.setdefault(x, x) != x:
        par[x] = par[par[x]]
        x = par[x]
    return x


for t in by["source_trace"]:
    ids = t["connected_source_port_ids"] + t.get("connected_source_net_ids", [])
    for a in ids[1:]:
        par[find(a)] = find(ids[0])


def netof(k):
    return find(SPK[k])


# connections as tscircuit core sees them: one per source_net, else per trace
CONN = collections.defaultdict(set)
CONN_NAME = {}
SN = {n["source_net_id"]: n["name"] for n in by["source_net"]}
SPK_INV = {v: k for k, v in SPK.items()}
for t in by["source_trace"]:
    nets = t.get("connected_source_net_ids", [])
    cid = nets[0] if nets else t["source_trace_id"]
    CONN_NAME[cid] = SN.get(cid, t.get("display_name") or cid)
    for sp in t["connected_source_port_ids"]:
        if sp in SPK_INV:
            CONN[cid].add(SPK_INV[sp])


def conn_of(k):
    cs = [c for c, v in CONN.items() if k in v]
    assert len(cs) == 1, ("port must be in exactly one connection", k, cs)
    return cs[0]


PATHS = []


class Path:
    """A port -> port copper path. `group` selects the build step."""

    def __init__(self, start, end, w, layer=None, group="?", kind="sig"):
        if layer is None:
            layer = "top" if list(PL[start]) == ["top"] else "bottom"
        assert start in P and end in P, (start, end)
        assert netof(end) == netof(start), (start, end)
        assert layer in PL[start], (start, layer)
        self.start, self.end, self.w, self.layer = start, end, w, layer
        self.group, self.kind, self.raw = group, kind, False
        x, y = P[start]
        self.items = [("w", x, y, w, layer)]
        PATHS.append(self)

    @property
    def xy(self):
        it = self.items[-1]
        return (it[1], it[2])

    def to(self, x, y, w=None):
        px, py = self.xy
        if w is not None and w != self.w:
            # width step: repeat the point so each real segment has one width
            # whichever end tscircuit reads it from (core may reverse a path)
            self.items.append(("w", px, py, self.w, self.layer))
            self.w = w
            self.items.append(("w", px, py, w, self.layer))
            self.items.append(("w", px, py, w, self.layer))
        dx, dy = abs(x - px), abs(y - py)
        assert dx < 1e-6 or dy < 1e-6 or abs(dx - dy) < 1e-6, \
            "non-45 segment in %s->%s: (%.4f,%.4f)->(%.4f,%.4f)" % (self.start, self.end, px, py, x, y)
        if dx > 1e-9 or dy > 1e-9:
            self.items.append(("w", x, y, self.w, self.layer))
        return self

    def h(self, x, w=None):
        return self.to(x, self.xy[1], w)

    def v(self, y, w=None):
        return self.to(self.xy[0], y, w)

    def dg(self, dx, dy, w=None):
        assert abs(abs(dx) - abs(dy)) < 1e-9, (dx, dy)
        return self.to(self.xy[0] + dx, self.xy[1] + dy, w)

    def hd(self, x, y, w=None):
        """horizontal, then a 45-degree diagonal landing on (x, y)"""
        px, py = self.xy
        return self.h(x - math.copysign(abs(y - py), x - px), w).to(x, y)

    def vd(self, x, y, w=None):
        """vertical, then a 45-degree diagonal landing on (x, y)"""
        px, py = self.xy
        return self.v(y - math.copysign(abs(x - px), y - py), w).to(x, y)

    def dh(self, x, y, w=None):
        """45-degree diagonal, then horizontal to (x, y)"""
        px, py = self.xy
        return self.to(px + math.copysign(abs(y - py), x - px), y, w).h(x)

    def dv(self, x, y, w=None):
        """45-degree diagonal, then vertical to (x, y)"""
        px, py = self.xy
        return self.to(x, py + math.copysign(abs(x - px), y - py), w).v(y)

    def via(self, dia=0.6, hole=0.3):
        x, y = self.xy
        other = "bottom" if self.layer == "top" else "top"
        self.items.append(("v", x, y, dia, hole, self.layer, other))
        self.layer = other
        self.items.append(("w", x, y, self.w, self.layer))
        return self

    def done(self):
        ex, ey = P[self.end]
        px, py = self.xy
        assert abs(px - ex) < 1e-6 and abs(py - ey) < 1e-6, \
            "%s->%s ends at (%.4f,%.4f), port is (%.4f,%.4f)" % (self.start, self.end, px, py, ex, ey)
        assert self.layer in PL[self.end], (self.end, self.layer)
        self.items[-1] = ("w", ex, ey, self.items[-1][3], self.layer)
        return self

    def finish(self, how="dv"):
        getattr(self, how)(*P[self.end])
        return self.done()

    def reverse(self):
        it = []
        for i in reversed(self.items):
            it.append(i if i[0] == "w" else ("v", i[1], i[2], i[3], i[4], i[6], i[5]))
        self.items = it
        self.start, self.end = self.end, self.start


def raw(tr, group):
    """Import one v1 trace verbatim (any angle) from tools/v1_routes.json."""
    p = Path(tr["a"], tr["b"], tr["items"][0][3], tr["items"][0][4], group=group, kind="v1")
    p.raw = True
    p.items = []
    for i in tr["items"]:
        p.items.append(("w", i[1], i[2], i[3], i[4]) if i[0] == "w" else ("v", i[1], i[2], i[3], i[4], i[5], i[6]))
    sx, sy = P[p.start]
    ex, ey = P[p.end]
    f, l = p.items[0], p.items[-1]
    assert abs(f[1] - sx) < 2e-3 and abs(f[2] - sy) < 2e-3, ("v1 start", tr["id"], f, P[p.start])
    assert abs(l[1] - ex) < 2e-3 and abs(l[2] - ey) < 2e-3, ("v1 end", tr["id"], l, P[p.end])
    p.items[0] = ("w", sx, sy) + tuple(f[3:])
    p.items[-1] = ("w", ex, ey) + tuple(l[3:])
    # v1's via records name their layers in arbitrary order; core wants
    # from_layer = layer of the wire before the via, to_layer = the one after
    for i, it in enumerate(p.items):
        if it[0] == "v":
            before = [q for q in p.items[:i] if q[0] == "w"][-1][4]
            after = [q for q in p.items[i + 1:] if q[0] == "w"][0][4]
            assert before != after, ("via without a layer change", tr["id"], it)
            p.items[i] = ("v", it[1], it[2], it[3], it[4], before, after)
    return p


def load_v1():
    return json.load(open(os.path.join(HAT, "tools", "v1_routes.json")))["traces"]
