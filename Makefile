PYTHON ?= python3
WORKERS ?= 2
I73 := $(CURDIR)/integration/i73
I72 := $(CURDIR)/integration/i72
export PYTHONDONTWRITEBYTECODE := 1
export PYTHONHASHSEED := 0
export PYTHONPATH := $(I73):$(I72)
ifneq ($(strip $(M1_ROOT)),)
export M1_ROOT := $(abspath $(M1_ROOT))
export PYTHONPATH := $(PYTHONPATH):$(M1_ROOT)/I62/code:$(M1_ROOT)/I65:$(M1_ROOT)/I67:$(M1_ROOT)/I69:$(M1_ROOT)/I33/positive/tools
endif
WORLD ?= $(M1_ROOT)/I73

.PHONY: status verify-fast verify-full serial bench bench-compact run inputs
status:
	@head -n 30 CURRENT.md
verify-fast:
	@$(PYTHON) $(I73)/test_cost.py
	@$(PYTHON) $(I73)/test_legacy_pages.py
ifneq ($(strip $(M1_ROOT)),)
	@$(PYTHON) $(I73)/test_recheck.py
endif
inputs:
	@test -n "$(M1_ROOT)" && test -f "$(M1_ROOT)/../files/I33.zip" || (echo "Set M1_ROOT to verified inputs" >&2; exit 1)
verify-full: inputs
	@test -n "$(OUT)" || (echo "Specify a fresh OUT directory" >&2; exit 1)
	@$(PYTHON) $(I73)/verify.py "$(WORLD)" "$(OUT)" --workers "$(WORKERS)"
	@set -eC; for f in 1 2 4; do $(PYTHON) $(I73)/screen.py measure "$(WORLD)" $$f >"$(OUT)/budget$$f.json"; done
	@set -eC; $(PYTHON) $(I73)/screen.py compare "$(OUT)" "$(OUT)" >"$(OUT)/gate.json"; cat "$(OUT)/gate.json"
	@$(PYTHON) -c 'import json,sys; sys.exit(json.load(open(sys.argv[1]))["gate_pass"] is not True)' "$(OUT)/gate.json"
serial: inputs
	@$(PYTHON) $(I73)/serial.py "$(WORLD)" "$(FACTOR)"
bench: inputs
	@$(PYTHON) $(I73)/bench.py
bench-compact: inputs
	@$(PYTHON) $(I73)/bench_compact.py "$(WORLD)"
run: inputs
	@test -n "$(OUT)" && mkdir "$(OUT)"
	@set -e; for f in 1 2 4; do $(PYTHON) $(I73)/produce.py $$f "$(OUT)"; done

.PHONY: bench-pages probe-change verify-levels verify-restart seal-full recheck
bench-pages: inputs
	@$(PYTHON) $(I73)/bench_pages.py
probe-change: inputs
	@$(PYTHON) $(I73)/reuse_probe.py "$(WORLD)"
verify-levels: inputs
	@$(PYTHON) $(I73)/test_levels.py
verify-restart: inputs
	@$(PYTHON) $(I73)/test_restart_window.py
# First complete both verification paths. Retain the resulting index digest
# externally only after reviewing the complete evidence.
seal-full: inputs
	@test -n "$(OUT)" && mkdir "$(OUT)"
	@$(MAKE) --no-print-directory verify-full WORLD="$(WORLD)" OUT="$(OUT)/ranges" WORKERS="$(WORKERS)"
	@set -eC; cp "$(OUT)/ranges/gate.json" "$(OUT)/gate.json"; for f in 1 2 4; do \
	  cp "$(OUT)/ranges/budget$$f.json" "$(OUT)/budget$$f.json"; \
	  $(PYTHON) $(I73)/serial.py "$(WORLD)" $$f >"$(OUT)/serial$$f.json"; \
	  $(PYTHON) $(I73)/seal.py "$(WORLD)" "$(OUT)/ranges" "$(OUT)" $$f >"$(OUT)/seal$$f.json"; \
	done
	@$(PYTHON) $(I73)/recheck.py "$(OUT)" --record
recheck: inputs
	@test -n "$(OUT)" && test -n "$(TRUSTED)" || (echo "Supply evidence OUT and externally retained TRUSTED digest" >&2; exit 1)
	@$(PYTHON) $(I73)/recheck.py "$(OUT)" --world "$(WORLD)" --trusted "$(TRUSTED)"

# Isolated E017/E018 integration. Does not write to WORLD.
AMR := $(I73)/amr
.PHONY: test-amr amr-run amr-replay amr-inventory amr-water
test-amr: inputs
	@$(PYTHON) $(AMR)/test_amr.py
	@$(PYTHON) $(AMR)/test_coarsen.py
amr-water: inputs
	@$(PYTHON) $(AMR)/origin_water.py
amr-run: inputs
	@test -n "$(OUT)" || (echo "Specify new OUT directory" >&2; exit 1)
	@$(PYTHON) $(AMR)/cycle.py "$(OUT)"
amr-replay amr-inventory: inputs
	@test -n "$(OUT)" && test -n "$(TRUSTED)" || (echo "Specify OUT and trusted writer SHA-256" >&2; exit 1)
	@if test "$@" = amr-replay; then $(PYTHON) $(AMR)/cycle.py "$(OUT)" --verify "$(TRUSTED)"; else $(PYTHON) $(AMR)/inventory.py "$(OUT)" "$(TRUSTED)"; fi

.PHONY: amr-scale
amr-scale: inputs
	@$(PYTHON) $(AMR)/check_scale.py

.PHONY: bench-amr
bench-amr: inputs
	@test -n "$(OUT)" && test -n "$(TRUSTED)" || (echo "Specify OUT and trusted writer SHA-256" >&2; exit 1)
	@$(PYTHON) $(AMR)/bench_support.py "$(OUT)" "$(TRUSTED)"

.PHONY: verify-license
verify-license:
	@$(PYTHON) tools/check_license.py
	@$(PYTHON) tools/test_license.py

# Field-driven Fan8 trial. Offline only. Never modify a sealed source.
THROUGH_MS ?= 1000
.PHONY: front-preflight test-front front-run front-replay front-inventory front-extend
front-preflight: inputs
	@$(PYTHON) -c "import os,pathlib,subprocess; from compact import Compact; from resume import environment,need; environment(); need('v1.5.7' in subprocess.check_output(['zstd','--version'],text=True),'zstd runtime'); Compact(pathlib.Path(os.environ['M1_ROOT']),1); print('PASS offline runtime and f1 input checks')"
test-front: front-preflight
	@$(PYTHON) $(AMR)/test_front.py
front-run: front-preflight
	@test -n "$(OUT)" && test -n "$(FACTOR)"
	@$(PYTHON) $(AMR)/run_front.py "$(OUT)" --produce "$(FACTOR)" --through-ms "$(THROUGH_MS)" $(if $(filter 1,$(DYADIC)),--dyadic)
front-extend: front-preflight
	@test -n "$(OUT)" && test -n "$(SOURCE)" && test -n "$(TRUSTED)"
	@$(PYTHON) $(AMR)/run_front.py "$(OUT)" --extend-from "$(SOURCE)" "$(TRUSTED)" --through-ms "$(THROUGH_MS)"
front-replay front-inventory: inputs
	@test -n "$(OUT)" && test -n "$(TRUSTED)"
	@if test "$@" = front-replay; then $(PYTHON) $(AMR)/run_front.py "$(OUT)" --verify "$(TRUSTED)"; else $(PYTHON) $(AMR)/inventory.py "$(OUT)" "$(TRUSTED)" --front; fi

.PHONY: front-support bench-front
front-support: front-preflight
	@$(PYTHON) $(AMR)/front_support.py
bench-front: inputs
	@test -n "$(OUT)" && test -n "$(TRUSTED)"
	@$(PYTHON) $(AMR)/bench_front.py "$(OUT)" "$(TRUSTED)"

# Free-surface trials have separate genesis events. Never resume a sealed world.
.PHONY: test-basin basin-run basin-replay basin-inventory bench-basin sea-front-run sea-front-replay sea-front-inventory
test-basin: front-preflight
	@$(PYTHON) $(I73)/test_basin.py
	@$(PYTHON) $(AMR)/test_sea_front.py
	@$(PYTHON) $(AMR)/test_sea_delivery.py
basin-run: front-preflight
	@test -n "$(OUT)" && test -n "$(FACTOR)"
	@$(PYTHON) $(I73)/run_basin.py "$(OUT)" --produce "$(FACTOR)" --through-ms "$(THROUGH_MS)" $(if $(filter 1,$(CONTROL)),,--local)
sea-front-run: front-preflight
	@test -n "$(OUT)" && test -n "$(FACTOR)"
	@$(PYTHON) $(AMR)/run_sea_front.py "$(OUT)" --produce "$(FACTOR)" --through-ms "$(THROUGH_MS)"
basin-replay sea-front-replay basin-inventory sea-front-inventory bench-basin: inputs
	@test -n "$(OUT)" && test -n "$(TRUSTED)"
	@case "$@" in \
	  basin-replay) $(PYTHON) $(I73)/run_basin.py "$(OUT)" --replay "$(TRUSTED)" ;; \
	  sea-front-replay) $(PYTHON) $(AMR)/run_sea_front.py "$(OUT)" --replay "$(TRUSTED)" ;; \
	  basin-inventory) $(PYTHON) $(I73)/basin_accounts.py "$(OUT)" "$(TRUSTED)" ;; \
	  sea-front-inventory) $(PYTHON) $(AMR)/sea_accounts.py "$(OUT)" "$(TRUSTED)" ;; \
	  bench-basin) $(PYTHON) $(I73)/bench_basin.py "$(OUT)" "$(TRUSTED)" ;; \
	esac

# Read-only consistency checks. Never rewrite an origin or open an event ledger for writing.
.PHONY: origin-projection test-origin
origin-projection: inputs
	@$(PYTHON) $(AMR)/origin_projection.py
test-origin: inputs
	@$(PYTHON) $(AMR)/test_origin_projection.py

.PHONY: test-sea-sources sea-sources
test-sea-sources: inputs
	@$(PYTHON) $(AMR)/test_sea_sources.py
sea-sources: inputs
	@test -n "$(SEA_MANIFEST)" && test -n "$(TRUSTED)" && test -d "$(M1_ROOT)/../L1/world"
	@$(PYTHON) $(AMR)/sea_sources.py "$(M1_ROOT)/.." "$(SEA_MANIFEST)" "$(TRUSTED)"

# Isolated read-only check. Does not produce, append to, or qualify a world.
.PHONY: test-sea-opening sea-opening
test-sea-opening: inputs
	@$(PYTHON) $(AMR)/test_sea_opening.py
sea-opening: inputs
	@test -n "$(SEA_MANIFEST)" && test -n "$(TRUSTED)" && test -d "$(M1_ROOT)/../L2/world"
	@$(PYTHON) $(AMR)/sea_opening.py "$(M1_ROOT)/.." "$(SEA_MANIFEST)" "$(TRUSTED)"

# Surface energy diagnostics. The AMR control uses a disposable ledger.
.PHONY: test-face-energy sea-face-energy sea-face-cycle sea-face-front
test-face-energy: inputs
	@$(PYTHON) $(AMR)/test_sea_energy.py
	@$(PYTHON) $(AMR)/test_sea_face_energy.py
sea-face-energy: inputs
	@test -f "$(SEA_MANIFEST)" && (test "$(CASE)" = L1 || test "$(CASE)" = L2)
	@$(PYTHON) $(AMR)/sea_face_energy.py "$(M1_ROOT)/.." "$(SEA_MANIFEST)" "$(CASE)"
sea-face-cycle: inputs
	@$(PYTHON) $(AMR)/sea_face_cycle.py "$(M1_ROOT)"
sea-face-front: inputs
	@test -f "$(SEA_MANIFEST)"
	@$(PYTHON) $(AMR)/sea_face_front.py "$(M1_ROOT)/.." "$(SEA_MANIFEST)"

# Read-only E018 validation. Never resume a production ledger from a witness.
.PHONY: e018-reference sea-window-compare test-e018-reference
e018-reference: inputs
	@$(PYTHON) $(AMR)/e018_reference.py
sea-window-compare: inputs
	@test -f "$(SEA_MANIFEST)"
	@$(PYTHON) $(AMR)/sea_window_compare.py "$(M1_ROOT)/.." "$(SEA_MANIFEST)"
test-e018-reference: inputs
	@$(PYTHON) $(AMR)/test_e018_reference.py

# Isolated E017/E018 fixed-bed replay and desktop fixture
.PHONY: amr-transport test-amr-transport export-amr-strip
amr-transport: inputs
	@$(PYTHON) $(AMR)/run_amr_transport.py --suite
test-amr-transport: inputs
	@$(PYTHON) $(AMR)/test_amr_transport.py
export-amr-strip: inputs
	@$(PYTHON) $(AMR)/export_amr_replay.py

.PHONY: sea-adaptive-cycle
sea-adaptive-cycle: inputs
	@$(PYTHON) $(AMR)/sea_adaptive_cycle.py "$(M1_ROOT)"

.PHONY: sea-adaptive-extension
sea-adaptive-extension: inputs
	@$(PYTHON) $(AMR)/sea_adaptive_extension.py "$(M1_ROOT)"
