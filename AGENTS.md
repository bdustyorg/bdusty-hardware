# bdusty-hardware: notes for agents

CAD and PCB design sources for the bdusty cameras, laid out by camera id
(`n6cam/`, `rt1062cam/`, `xiaocam1/`) plus shared parts (`puck/`, `common/`).
Read `README.md` first, then the README of the part you touch.

## Rules

1. **Boards build only through `tsci-box`** (or a plain `tsci` install on a
   machine without the sandbox). On a machine with the tsci-box guard, host
   `npm`/`npx`/`node`/`bun`/`tsci` in a board dir are refused, and even plain
   commands run with a board dir as the working directory can be refused: run
   helper scripts by absolute path from outside the board dir and edit files
   with your editor tools. Board dirs: `n6cam/lora_hat/`.
2. **Never commit build output, `node_modules/` or lockfiles.** `dist/`,
   `.tscircuit/`, STEP/STL/3MF/GLB exports and renders are git-ignored; vendor
   models under `ref/` are the only tracked STEP files.
3. **`make privacy` is the pre-push check.** The tsci guard disables host git
   hooks in board repos (`git -c core.hooksPath=/dev/null ...`), so no
   pre-push hook runs here. Run `make privacy` by hand before every push and
   fix every hit; a justified exception goes in `tools/privacy_allow.txt`, one
   per line with its reason.
4. **No identifying details** in files or commit messages: no real mesh node
   names (use `BaseStation`, `Repeater1`), people's names (say "the owner"),
   host names, tailnet or LAN addresses, serials, home locations, or absolute
   machine paths (work, data, home or code directories of a real machine). Write
   instructions generically ("build with tsci (or tsci-box)", "a Python with
   cadgen installed").
5. Never open a serial port from anything in this repo.

## Verifying a change

- LoRa hat: `make hat` must end with `errors=0` from the build, netlist
  `Errors: 0`, and `CHECK PASSED` from `tools/check_hat.mjs` (net membership
  against `nets.expected.txt`, pin map, outline, copper zones, vias, RF path,
  clearance). Keep `tscircuit` pinned at 0.0.3012 in `package.json`: since v2
  every trace is frozen in `index.routes.json` (from `tools/routes_gen.py`; the
  autorouter is not used), and the frozen phase was verified on that version.
  After moving a part, re-run the generator, then rebuild. If you have a copper
  connectivity checker, run it on `dist/index/circuit.json` too (expect no
  split nets). The newer CLI's `check placement` lists parts as off-board
  because it ignores the custom outline; `check_hat.mjs` #4 is authoritative.
- CAD: run the part's `check*.py` with the pinned cadgen (`Makefile`
  `CADGEN_VERSION`); `make cad-check` is the quick smoke test.
- Moving a part or changing a footprint invalidates the hat's routing and the
  snapshots in `__snapshots__/`; rebuild and re-run the checks.
