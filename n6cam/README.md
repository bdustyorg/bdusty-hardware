# n6cam hardware (OpenMV Cam N6)

The board runs bare; the enclosures and the LoRa hat are the design work here.

## Case: [`case/`](case/) — 3-part printed case with a bq25185 solar charger and 1S LiPo

Designed 2026-08-12, rev B–D on 2026-09-02, rev E on 2026-09-12. Front cup,
camera plate and back cup, parametric build123d in `case/caselib.py` with one
`*.step.py` generator per part and `fitcheck.step.py` for the sectioned review
assembly. STEP/STL outputs and renders are build products (git-ignored).
Rev E carries the Adafruit 6091 bq25185 charger on the back of the plate,
a panel-mount DC barrel jack up through the bottom wall under it, and the
battery behind the charger; `case/check.py` is the fail-closed
interference check (static pairs + slide-in sweep). `case/ref/` holds the N6
board model (`openmv-n6.py` / `.step`, measured from OpenMV's published GLB
models), `DIMENSIONS.md`, and the charger's part facts (`bq25185-part.yaml`).
The vendor charger STEP is kept once in the repo, at
`../xiaocam1/ref/bq25185/`; `caselib.py` uses it unless a local copy sits in
`case/ref/`. Not printed yet.

## Camera puck: [`camera_puck/`](camera_puck/)

A camera-only enclosure in the same rounded-rectangle face as the power puck
([`../puck/power_puck/`](../puck/power_puck/)), so the two stack. The LoRa hat
fits inside it unchanged.

## LoRa hat: [`lora_hat/`](lora_hat/) — planned 2026-09-13

`lora_hat/PLAN.md`: an SX1262 (Ebyte E22-900M22S) hat on the N6's 2×8
headers, driven over SPI2 from the MicroPython bundle (`meshcore.py`
group-text packets on a MeshCore mesh), inside the camera puck
with a flex antenna. tscircuit design, JLCPCB assembly. Nothing ordered yet;
gates in the plan's §8. Build it with `tsci-box` (or plain `tsci`), see
`lora_hat/README.md`.

## What an enclosure needs (checklist)

Kept from the pre-measurement notes, as the list of what any new enclosure
needs before CAD starts:

- PCB outline L x W x thickness, corner radius
- mounting hole centres + diameter
- USB-C shell size, its centre offset from the board datum, protrusion past
  the PCB edge, and **which edge it is on** (that edge becomes the floor)
- tallest component above and below the PCB
- M12 lens barrel diameter, its axis position, and height above the PCB
- any connector that must stay reachable, and the SD slot position

Then the case follows the usual recipe: stand it on the connector edge, ports
down, tripod insert on the back, and reuse [`../common/caseskit.py`](../common/caseskit.py).

Keep the USB port reachable: a first boot of new N6 firmware is best done
near USB.
