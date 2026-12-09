#!/usr/bin/env python3
"""Deterministic routes for the N6 sense hat (LoRa hat v2) -> index.routes.json.

index.circuit.tsx feeds the file to <autoroutingphase pcbTracePaths={routes} />,
so tscircuit replays these exact wires and vias (build and viewer alike).
The phase must cover every connection: core rejects a partial file, so only
the full set (default) builds. A STEP argument is for checking one group
at a time offline (tree completeness, clearance, edge, keepouts).

Usage (plain python3, from any directory):
  1. build once so dist/index/circuit.json has the pad positions
     (tsci-box build <hat> --routing-disabled)
  2. python3 -I tools/routes_gen.py [STEP]    STEP = gnd | power | radio | pir | strobe (default: all)
     includes every group up to STEP; prints clearance / edge / keepout reports
  3. build again (full set); expect errors=0 and a copper-connectivity check
     with 0 split nets (the bottom pour is not counted, so GND is wired)
Exit status 1 if any new copper is under 0.2 mm from another net, too close
to the board edge (0.3 mm) or inside a keepout, or (full run) if a connection is
incomplete. Only a complete full run writes index.routes.json. It prints 22
vias; core merges v1's two GND vias at (27.78, 12.5), so the board has 21.

Radio, RF and most V3V3/GND links are the v1 copper, replayed verbatim from
tools/v1_routes.json (any angle). Everything new is 45-degree geometry below.
Widths: signals 0.25, V3V3/GND links 0.3, VBAT / LED / FET source 1.0 mm.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # works under python3 -I
from routelib import P, PATHS, Path, by, load_v1, raw
import routecheck

STEPS = ["gnd", "power", "radio", "pir", "strobe"]
upto = sys.argv[1] if len(sys.argv) > 1 else STEPS[-1]
assert upto in STEPS, upto
USE = set(STEPS[:STEPS.index(upto) + 1])
SIG, PW, HI = 0.25, 0.3, 1.0

V1_GROUP = {"GND": "gnd", "V3V3": "power"}
for tr in load_v1():
    raw(tr, V1_GROUP.get(tr["net"], "radio"))

# =============================================================================
# GND.  The v1 links on the module's right column stay (U2.GND1..8, U1, C1,
# C2, R3, R4, incl. the two-via GND5 -> U1.GND hop).  New:
#   - GND9 -> GND3 across under the module at y = 2.0 (top, above the ANT
#     keepout), GND10 -> GND9 just right of the ANT pad (x = 12.55);
#   - GND9 -> J1.GND_A on top above the J4/R5 keepout; J4's second ground
#     pad and R6 to J1.GND_A / J4.GND;
#   - strip: GND10 -> Q1.S down between Q1's G and D pads, then 1 mm Q1.S
#     and C4.pin2 -> J3.GND1 (the LED return wire pad);
#   - bottom-side PIR/LDO parts: U4 / C5 / C6 -> J1.GND_A on the bottom
#     (y = 0.03, under the RF run: GND only, as check_hat 6a allows);
#     U3 / C7 -> via -> top -> J3.GND2 -> U2.GND1;  R7 / J2.GND_B -> via -> U2.GND2.
# =============================================================================
G = "gnd"
Path("U2.GND9", "U2.GND3", PW, "top", G).dg(0.96, 0.96).h(25.3).v(P["U2.GND3"][1]).done()
Path("U2.GND10", "U2.GND9", PW, "top", G).h(12.55).v(P["U2.GND9"][1]).h(11.3).done()
Path("U2.GND9", "J1.GND_A", PW, "top", G).h(10.7).v(2.45).dg(-0.45, 0.45).hd(*P["J1.GND_A"]).done()
Path("J4.pin2_internal_1", "J1.GND_A", PW, "top", G).hd(*P["J1.GND_A"]).done()
Path("R6.pin2", "J4.GND", PW, "top", G).dh(*P["J4.GND"]).done()
Path("U2.GND10", "Q1.pin2", PW, "top", G).dg(-0.5, -0.5).vd(*P["Q1.pin2"]).done()
Path("Q1.pin2", "J3.GND1", HI, "top", G, "pwr").vd(*P["J3.GND1"]).done()
Path("C4.pin2", "J3.GND1", HI, "top", G, "pwr").vd(*P["J3.GND1"]).done()
Path("U4.GND", "J1.GND_A", PW, "bottom", G).hd(*P["J1.GND_A"]).done()
Path("C6.pin2", "U4.GND", PW, "bottom", G).vd(*P["U4.GND"]).done()
Path("C5.pin2", "U4.GND", PW, "bottom", G).h(13.0).vd(*P["U4.GND"]).done()
Path("J3.GND2", "U2.GND1", PW, "top", G).dg(1.6, 1.6).h(24.9).dg(0.9, 0.9).v(-1.5).h(25.3).done()
u3g = P["U3.GND"]
Path("U3.GND", "J3.GND2", PW, "bottom", G).v(-3.1).via().dv(*P["J3.GND2"]).done()
Path("C7.pin2", "U3.GND", PW, "bottom", G).h(u3g[0]).v(u3g[1]).done()
Path("R7.pin2", "U2.GND2", PW, "bottom", G).h(26.33).dg(0.47, 0.47).v(0.33).via().dg(-0.56, -0.56).h(25.3).done()
Path("J2.GND_B", "R7.pin2", PW, "bottom", G).dg(-1.27, -1.27).h(26.8).v(-0.13).dg(-0.47, -0.47).h(P["R7.pin2"][0]).done()

# =============================================================================
# Power.  V3V3: v1 tree (J1.V3V3_A, R1, R2, U2.VCC, C1, C2, U1.VCC) plus
#   - J3.V3V3 -> J2.V3V3_B on top (right of the RX7 line);
#   - J2.V3V3_B -> U1.VCC: bottom up-left, via at (29.0, 6.4), top into U1.VCC
#     (replaces v1's top loop around P13, which RX7 now needs);
#   - SJ1.V3V3 -> via -> top under the module at y = 4.7 -> R1.pin1.
# VBAT: 1 mm C4.pin1 -> J3.VBAT (top) and J3.VBAT -> J3.LED_A (bottom arc
#   under C4 / Q1); thin feed LED_A -> C5 -> U4.VIN for the optional PIR LDO.
# =============================================================================
G = "power"
Path("J3.V3V3", "J2.V3V3_B", PW, "top", G).dv(*P["J2.V3V3_B"]).done()
Path("J2.V3V3_B", "U1.VCC", PW, "bottom", G).dg(-2.46, 2.46).v(6.4).via().vd(*P["U1.VCC"]).done()
Path("SJ1.V3V3", "R1.pin1", PW, "bottom", G).v(4.7).via().hd(*P["R1.pin1"]).done()
Path("C4.pin1", "J3.VBAT", HI, "top", G, "pwr").vd(*P["J3.VBAT"]).done()
Path("J3.VBAT", "J3.LED_A", HI, "bottom", G, "pwr").v(-5.0).dg(0.7, 0.7).h(10.38).dg(0.7, -0.7).v(-6.3).done()
Path("C5.pin1", "J3.LED_A", PW, "bottom", G).h(11.8).dg(-0.72, -0.72).v(-6.3).done()
Path("U4.VIN", "C5.pin1", PW, "bottom", G).dh(*P["C5.pin1"]).done()

# =============================================================================
# PIR (all bottom, under the module) + UART7 wire pads.
#   PIR_V riser x = 16.16 from J3.5 up to SJ1.COM, branches to U3.VCC / C7.
#   PIR_OUT from J3.6 east under C7 / the U3.GND via, up x = 22.2 to R7.pin1,
#   U3.A and SJ2.DIRECT.  U3.Y runs through U3's body (between its pad rows)
#   up to SJ2.INV; SJ2.COM goes north at x = 21.0 to y = 16.9, then east
#   between P17 and P18 into P11.
#   TX7 (bottom) runs east above H2 and up the board edge into the J2 column
#   gap -> P14.  RX7 (top) runs north at x = 30.0 -> P13.
# =============================================================================
G = "pir"
Path("J3.PIR_V", "SJ1.COM", SIG, "bottom", G).v(3.14).dg(-0.16, 0.16).done()
Path("U3.VCC", "J3.PIR_V", SIG, "bottom", G).h(16.16).v(-6.3).done()
Path("C7.pin1", "J3.PIR_V", SIG, "bottom", G).h(16.16).v(-6.3).done()
Path("U4.VOUT", "C6.pin1", SIG, "bottom", G).vd(*P["C6.pin1"]).done()
Path("C6.pin1", "SJ1.LDO", SIG, "bottom", G).vd(*P["SJ1.LDO"]).done()
r7a = P["R7.pin1"]
Path("J3.PIR_OUT", "R7.pin1", SIG, "bottom", G).v(-4.7).h(21.5).dg(0.7, 0.7).v(r7a[1]).h(r7a[0]).done()
Path("U3.A", "R7.pin1", SIG, "bottom", G).h(r7a[0]).done()
Path("SJ2.DIRECT", "R7.pin1", SIG, "bottom", G).v(r7a[1]).h(r7a[0]).done()
Path("U3.Y", "SJ2.INV", SIG, "bottom", G).h(P["SJ2.INV"][0]).v(P["SJ2.INV"][1]).done()
Path("SJ2.COM", "J2.P11", SIG, "bottom", G).v(16.0).dg(0.9, 0.9).h(29.7).dg(1.21, 1.21).hd(*P["J2.P11"]).done()
Path("J3.TX7", "J2.P14", SIG, "bottom", G).v(-3.9).h(29.4).dg(0.9, 0.9).h(34.85).dg(0.4, 0.4).v(5.0) \
    .dg(-0.41, 0.41).h(33.14).dg(-0.41, 0.41).vd(*P["J2.P14"]).done()
Path("J3.RX7", "J2.P13", SIG, "top", G).dg(3.68, 3.68).vd(*P["J2.P13"]).done()

# =============================================================================
# IR strobe (top, left pocket and the -Y strip).
#   P4 down the left board edge (x = 0.25) into R8; R8 -> C3 -> gate node
#   (C3.pin2, R6.pin1) -> gate line at y = -3.0, under J4 and above C4 -> Q1.G.
#   Q1.D -> J3.LED_K 1 mm.
# =============================================================================
G = "strobe"
Path("J1.P4", "R8.pin1", SIG, "top", G).dg(-1.35, -1.35).v(0.6).dh(*P["R8.pin1"]).done()
Path("R8.pin2", "C3.pin1", SIG, "top", G).v(P["C3.pin1"][1]).done()
Path("C3.pin2", "R6.pin1", SIG, "top", G).hd(*P["R6.pin1"]).done()
Path("R6.pin1", "Q1.pin1", SIG, "top", G).dg(0.475, -0.475).hd(*P["Q1.pin1"]).done()
Path("Q1.pin3", "J3.LED_K", HI, "top", G, "pwr").h(P["J3.LED_K"][0]).v(-6.3).done()

# =============================================================================
sel = [p for p in PATHS if p.group in USE]
problems = routecheck.orient(sel)
ordered = routecheck.order(sel)
KO = []
for k in by["pcb_keepout"]:
    c, w, h = k["center"], k["width"], k["height"]
    for layer in k["layers"]:
        KO.append((layer, c["x"] - w / 2, c["y"] - h / 2, c["x"] + w / 2, c["y"] + h / 2,
                   "%s(%.1f,%.1f)" % (layer, c["x"], c["y"])))


def exempt(label, name):
    # the module keepout excludes U2: its own GND / RF copper may cross it
    return label.startswith("top(18.8") and "U2." in name


viol, worst, edge, ko = routecheck.check(ordered, KO, exempt)
v1only = [v for v in viol if all(s.startswith("v1 ") or ">" not in s for s in v[2:])]
viol = [v for v in viol if v not in v1only]
for v in sorted(v1only):
    print("  (v1 copper, unchanged) %.3f %s  %s  |  %s" % v)
full = upto == STEPS[-1]
# Only the complete set is written: core rejects a phase that misses a connection.
save = full and not problems
n, nvia, length = routecheck.write(ordered, save=save)
print("index.routes.json", "written" if save else "NOT written (partial step or incomplete)")
print("steps", sorted(USE, key=STEPS.index), "paths", n, "vias", nvia,
      "length mm", {k: round(v, 1) for k, v in length.items()}, "total", round(sum(length.values()), 1))
for m in problems:
    print("  INCOMPLETE", m)
print("worst clearance %.3f mm  %s" % worst)
for v in sorted(viol):
    print("  CLEARANCE %.3f %s  %s  |  %s" % v)
for e in sorted(edge):
    print("  EDGE %.3f %s" % e)
for k in sorted(ko):
    print("  KEEPOUT %.3f %s %s" % k)
print("violations (<%.2f mm): %d, edge: %d, keepout: %d" % (0.2, len(viol), len(edge), len(ko)))
sys.exit(1 if (viol or edge or ko or (full and problems)) else 0)
