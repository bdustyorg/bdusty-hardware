# bdusty-hardware. Boards build only through tsci-box (or a plain tsci install);
# CAD scripts run with the pinned cadgen below.

PYTHON ?= python3
TSCI_BOX ?= tsci-box
CADGEN_VERSION ?= 0.7.26
CADGEN = uvx --no-config --managed-python --python 3.13 --from cadgen==$(CADGEN_VERSION) python
HAT := n6cam/lora_hat

.PHONY: help privacy hat cad-check

help:
	@echo "make privacy    privacy scan (required before every push)"
	@echo "make hat        build $(HAT) with tsci-box and run its checks"
	@echo "make cad-check  run representative CAD scripts with cadgen $(CADGEN_VERSION)"

# Host git hooks are disabled in board repos (tsci guard), so this is the
# pre-push check: run it by hand before every push.
privacy:
	$(PYTHON) tools/privacy_check.py .

hat:
	$(TSCI_BOX) install $(HAT)
	$(TSCI_BOX) build $(HAT)
	$(TSCI_BOX) run $(HAT) -- check netlist index.circuit.tsx
	$(TSCI_BOX) shell $(HAT) -- sh -c 'cd /work/lora_hat && node tools/check_hat.mjs dist/index/circuit.json'

# Imports through common/ (pcbkit), a decorator-contract export, and an
# interference check that loads the shared vendor charger model.
cad-check:
	cd xiaocam1/ref/tripodcase && $(CADGEN) xiao_esp32s3_sense_board.step.py
	cd xiaocam1/puckcase/print && $(CADGEN) coupon_front_plate.step.py
	cd n6cam/case && $(CADGEN) check.py --quick
