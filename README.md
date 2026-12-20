# bdusty-hardware

CAD and PCB sources for the bdusty cameras, by camera id. Part of the bdusty
family: [`bdusty`](https://github.com/bdustyorg/bdusty) (mesh CLI, base station,
relay), [`bdusty-cam`](https://github.com/bdustyorg/bdusty-cam) (camera firmware,
phone app, camera hub) and this repo (the physical parts).

Everything here is design source. STEP/STL/3MF/GLB exports, renders and board
build output are regenerated from it and are git-ignored. Nothing has been
ordered or printed unless a part's README says so.

## Layout

| Path | What |
|---|---|
| `n6cam/case/` | OpenMV Cam N6 3-part printed case with a bq25185 solar charger and 1S LiPo (rev E; rev D in `archive/`) |
| `n6cam/camera_puck/` | N6 camera-only puck enclosure, same face as the power puck |
| `n6cam/lora_hat/` | SX1262 (E22-900M22S) LoRa hat for the N6, tscircuit board |
| `rt1062cam/case/` | OpenMV Cam RT1062 case (cup + plate) |
| `xiaocam1/puckcase/` | Seeed XIAO ESP32S3 Sense puck case (v2.4 built, v3/v4 holder variants) |
| `xiaocam1/tubecase/` | XIAO Sense tube camera with a solar compartment |
| `xiaocam1/ref/` | vendor reference models (XIAO, bq25185, LiPo, MG90S, N20) and a reference tripod case |
| `puck/power_puck/` | shared: stand-alone solar power puck (bq25185 + 1S LiPo + DC jack) |
| `puck/tripod_mount/` | shared: glue-on 1/4-20 tripod pad for either puck |
| `common/` | shared build123d helpers: `pcbkit.py` (board primitives), `caseskit.py` (enclosure features) |

Each part directory has its own README with dimensions, print notes and the
checks it has passed.

## CAD toolchain

Models are [build123d](https://github.com/gumyr/build123d) scripts
(`*.step.py`) run with [cadgen](https://pypi.org/project/cadgen/). The pinned
version is in the `Makefile` (`CADGEN_VERSION`, 0.7.26) and in the release
workflow. With [uv](https://docs.astral.sh/uv/):

```sh
uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.26 python <model>.step.py
```

Two script contracts are in use:

- **cadgen decorators** (`@step`, `@stl`, `@threemf`; cadgen >= 0.5): running
  the script writes its outputs. Used by `xiaocam1/puckcase/` and its
  `print/`, `snaps/` subfolders.
- **`gen_step()`** (the retired cadgen 0.4 contract): the script only defines
  the model. Running it checks that it imports and builds; exporting it needs a
  checkout of the text-to-cad CAD skill's 0.4-era generator scripts, which the
  part READMEs call `$CAD_SKILL` (`$CAD_SKILL/scripts/gen <model>.step.py --write`).
  The `check*.py` interference checks run with plain cadgen.

Vendor and reference models under `ref/` are inputs and stay tracked. The
Adafruit bq25185 charger model is kept once, in `xiaocam1/ref/bq25185/`;
`n6cam/case` and `puck/power_puck` fall back to it.

## Boards (tscircuit)

`n6cam/lora_hat/` is a [tscircuit](https://tscircuit.com) project. Build it
with `tsci` or with `tsci-box` (a sandboxed tscircuit wrapper), never with a
lockfile or `node_modules` committed. See `n6cam/lora_hat/README.md`
"Build and verify"; `make hat` runs the build and its checks through `tsci-box`.

## Releases

`.github/workflows/release-part.yml` builds and publishes a part's exports
when a `<part dir>/v<N>` tag is pushed (for example `xiaocam1/puckcase/v5`).
It runs the part's `check*.py` first. Only parts on the decorator contract
produce exports; a tag on a `gen_step()` part fails instead of publishing an
empty release.

## Make targets

| Target | What |
|---|---|
| `make privacy` | privacy scan of the working tree; required before every push (see `AGENTS.md`) |
| `make hat` | build `n6cam/lora_hat` with tsci-box and run netlist + `tools/check_hat.mjs` |
| `make cad-check` | run two representative CAD scripts and one interference check with the pinned cadgen |

## License

MIT, see `LICENSE`. Vendor reference models under `ref/` keep their
publishers' licences (see each `part.yaml` for the source).
