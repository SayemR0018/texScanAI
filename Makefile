SHELL := bash
.SHELLFLAGS := -ec
.PHONY: setup data train-fabric train-stitch evaluate export test dev paper
PAPER_PYTHON := $(if $(wildcard .venv/Scripts/python.exe),.venv/Scripts/python.exe,.venv/bin/python)
setup:
	bash scripts/setup.sh
data:
	source scripts/env.sh; python scripts/download_data.py bdfd9; python -m ml.audit_fabric
	source scripts/env.sh; python scripts/download_data.py stitchingnet; python -m ml.audit_stitch
train-fabric:
	source scripts/env.sh; python -m ml.training.train_fabric $(ARGS)
train-stitch:
	source scripts/env.sh; python -m ml.training.train_stitch $(ARGS)
evaluate:
	bash scripts/evaluate_all.sh $(ARGS)
export:
	bash scripts/export_models.sh $(ARGS)
dev:
	bash scripts/run_local.sh
test:
	source scripts/env.sh; python -m pytest backend/tests --cov=backend --cov=ml.inference --cov-report=term-missing
	source scripts/env.sh; cd frontend; npm run lint; npm test; npm run build; npm run e2e
paper:
	"$(PAPER_PYTHON)" -B "paper/build.py" $(ARGS)
