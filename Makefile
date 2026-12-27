SHELL := /usr/bin/env bash

IMAGE_NAME       ?= balik-tahmin
TARGET           ?= gpu
IMAGE            := $(IMAGE_NAME):$(TARGET)

UID              := $(shell id -u)
GID              := $(shell id -g)

MEMORY_LIMIT     ?= 10g
SHM_SIZE         ?= 2g
CPUS             ?=
DATA_DIR         ?=
ENV_FILE         ?= .env
AGY_VOLUME       ?= balik-tahmin-agy

JUPYTER_PORT     ?= 8888
JUPYTER_TOKEN    ?= balik-tahmin
MLFLOW_PORT      ?= 5000
TENSORBOARD_PORT ?= 6006

DOCKER_COMMON_FLAGS := \
	--rm \
	--security-opt=no-new-privileges:true \
	--shm-size=$(SHM_SIZE) \
	--memory=$(MEMORY_LIMIT) \
	-v "$(CURDIR):/workspace" \
	-v "$(AGY_VOLUME):/home/dev/.gemini"

ifneq ($(strip $(CPUS)),)
DOCKER_COMMON_FLAGS += --cpus=$(CPUS)
endif

ifneq ($(strip $(DATA_DIR)),)
DOCKER_COMMON_FLAGS += -v "$(DATA_DIR):/data"
endif

ifneq ($(wildcard $(ENV_FILE)),)
DOCKER_COMMON_FLAGS += --env-file "$(ENV_FILE)"
endif

.PHONY: help build-cpu build-gpu shell agy jupyter mlflow tensorboard run-cpu run-gpu smoke-test

help:
	@echo "Balik-Tahmin Docker Targets:"
	@echo "  make build-cpu                  Build CPU target ($(IMAGE_NAME):cpu)"
	@echo "  make build-gpu                  Build GPU CUDA 12.6 target ($(IMAGE_NAME):gpu)"
	@echo "  make shell [TARGET=cpu|gpu]     Open interactive non-root bash shell"
	@echo "  make agy [TARGET=cpu|gpu]       Launch Antigravity CLI (agy) inside container"
	@echo "  make jupyter [TARGET=cpu|gpu]   Start JupyterLab on 127.0.0.1:$(JUPYTER_PORT)"
	@echo "  make mlflow [TARGET=cpu|gpu]    Start MLflow UI on 127.0.0.1:$(MLFLOW_PORT)"
	@echo "  make tensorboard [TARGET=...]   Start TensorBoard on 127.0.0.1:$(TENSORBOARD_PORT)"
	@echo "  make run-cpu CMD='...'          Run command in CPU container"
	@echo "  make run-gpu CMD='...'          Run command in GPU container (--gpus all)"
	@echo "  make smoke-test [TARGET=...]    Verify user, CLI tools, agy, and Python imports"
	@echo ""
	@echo "Options: TARGET=$(TARGET) MEMORY_LIMIT=$(MEMORY_LIMIT) SHM_SIZE=$(SHM_SIZE) DATA_DIR=<path> JUPYTER_TOKEN=<token>"

build-cpu:
	docker build \
		--target cpu \
		--build-arg UID=$(UID) \
		--build-arg GID=$(GID) \
		-t $(IMAGE_NAME):cpu \
		.

build-gpu:
	docker build \
		--target gpu \
		--build-arg UID=$(UID) \
		--build-arg GID=$(GID) \
		-t $(IMAGE_NAME):gpu \
		.

shell:
	docker run -it $(DOCKER_COMMON_FLAGS) $(IMAGE) bash

agy:
	docker run -it $(DOCKER_COMMON_FLAGS) $(IMAGE) agy

jupyter:
	docker run -it $(DOCKER_COMMON_FLAGS) \
		-p 127.0.0.1:$(JUPYTER_PORT):8888 \
		$(IMAGE) \
		jupyter lab \
			--ip=0.0.0.0 \
			--port=8888 \
			--no-browser \
			--IdentityProvider.token='$(JUPYTER_TOKEN)' \
			--ServerApp.root_dir=/workspace

mlflow:
	docker run -it $(DOCKER_COMMON_FLAGS) \
		-p 127.0.0.1:$(MLFLOW_PORT):5000 \
		$(IMAGE) \
		mlflow ui \
			--host 0.0.0.0 \
			--port 5000 \
			--backend-store-uri file:///workspace/mlruns

tensorboard:
	docker run -it $(DOCKER_COMMON_FLAGS) \
		-p 127.0.0.1:$(TENSORBOARD_PORT):6006 \
		$(IMAGE) \
		tensorboard \
			--host 0.0.0.0 \
			--port 6006 \
			--logdir /workspace/runs

run-cpu:
	@if [ -z "$(CMD)" ]; then echo "Usage: make run-cpu CMD='python script.py'"; exit 1; fi
	docker run $(DOCKER_COMMON_FLAGS) $(IMAGE_NAME):cpu bash -lc "$(CMD)"

run-gpu:
	@if [ -z "$(CMD)" ]; then echo "Usage: make run-gpu CMD='python script.py'"; exit 1; fi
	docker run --gpus all $(DOCKER_COMMON_FLAGS) $(IMAGE_NAME):gpu bash -lc "$(CMD)"

smoke-test:
	docker run $(DOCKER_COMMON_FLAGS) $(IMAGE) bash -lc '\
		set -euo pipefail; \
		echo "=== User & Security ==="; \
		id; \
		test "$$(id -u)" -ne 0; \
		! command -v sudo >/dev/null 2>&1; \
		grep -E "^NoNewPrivs:" /proc/self/status; \
		echo "=== CLI Tools ==="; \
		for tool in agy uv git curl jq rg fd tmux make; do \
			command -v "$$tool" >/dev/null && echo "OK: $$tool -> $$(command -v $$tool)"; \
		done; \
		agy --version; \
		jupyter lab --version; \
		echo "=== Python Imports ==="; \
		python -c "\
import importlib; \
pkgs = [ \
    \"torch\", \"lightgbm\", \"xgboost\", \"catboost\", \"sklearn\", \
    \"copernicusmarine\", \"pyobis\", \"pygbif\", \
    \"xarray\", \"netCDF4\", \"h5netcdf\", \"zarr\", \"dask\", \
    \"scipy\", \"numpy\", \"pandas\", \"matplotlib\", \"seaborn\", \
    \"geopandas\", \"rasterio\", \"rioxarray\", \"shapely\", \"pyproj\", \"cartopy\", \"folium\", \"h3\", \
    \"polars\", \"duckdb\", \"pyarrow\", \
    \"mlflow\", \"optuna\", \"shap\", \"tensorboard\", \
    \"jupyterlab\", \"ipykernel\", \"ipywidgets\" \
]; \
[importlib.import_module(p) for p in pkgs]; \
import torch; \
print(f\"All {len(pkgs)} packages imported successfully! torch={torch.__version__}, cuda_available={torch.cuda.is_available()}\") \
"'
