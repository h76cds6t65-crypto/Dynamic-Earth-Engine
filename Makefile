PYTHON ?= python3
WORKERS ?= 4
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
