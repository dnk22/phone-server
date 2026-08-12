.ONESHELL:
SHELL := /bin/sh

MASTER_BACKEND_DIR := backend-master/fast-api
MASTER_BACKEND_VENV := $(MASTER_BACKEND_DIR)/.venv
MASTER_BACKEND_PYTHON := $(MASTER_BACKEND_VENV)/bin/python

DEVICE_CORE_DIR := device-agent/core-py
DEVICE_CORE_VENV := $(DEVICE_CORE_DIR)/.venv
DEVICE_CORE_PYTHON := $(DEVICE_CORE_VENV)/bin/python

N8N_RUNTIME_DIR := backend-master/runtimes/n8n
COMFYUI_RUNTIME_DIR := backend-master/runtimes/comfyui
MULTIMEDIA_SERVICE_DIR := backend-master/services/multimedia
MULTIMEDIA_SERVICE_VENV := $(MULTIMEDIA_SERVICE_DIR)/.venv
MULTIMEDIA_SERVICE_PYTHON := $(MULTIMEDIA_SERVICE_VENV)/bin/python

.PHONY: \
	run \
	run-dashboard \
	run-master-backend \
	run-master-stream \
	run-device-core \
	run-device-stream \
	migrate-master-backend \
	create-admin-account \
	build-dashboard \
	build-master-backend \
	build-master-stream \
	build-device-core \
	build-device-stream \
	install \
	install-dashboard \
	install-master-backend \
	install-master-stream \
	install-device-core \
	install-device-stream \
	n8n-install \
	n8n-start \
	n8n-update \
	comfyui-install \
	comfyui-start \
	comfyui-update \
	multimedia-install \
	multimedia-run

install:
	set -e
	$(MAKE) install-dashboard
	$(MAKE) install-master-backend
	$(MAKE) install-master-stream
	$(MAKE) multimedia-install

install-dashboard:
	cd web && npm install

install-master-backend:
	set -e
	python3 -m venv $(MASTER_BACKEND_VENV)
	$(MASTER_BACKEND_PYTHON) -m pip install --upgrade pip
	$(MASTER_BACKEND_PYTHON) -m pip install -r $(MASTER_BACKEND_DIR)/requirements.txt

install-master-stream:
	cd backend-master/stream-node && npm install

install-device-core:
	set -e
	python3 -m venv $(DEVICE_CORE_VENV)
	$(DEVICE_CORE_PYTHON) -m pip install --upgrade pip
	$(DEVICE_CORE_PYTHON) -m pip install -r $(DEVICE_CORE_DIR)/requirements.txt

install-device-stream:
	cd device-agent/stream-node && npm install

run:
	set -e
	$(MAKE) run-dashboard &
	$(MAKE) run-master-backend &
	$(MAKE) run-master-stream &
	$(MAKE) run-device-core &
	$(MAKE) run-device-stream &
	$(MAKE) multimedia-run &
	wait

run-dashboard:
	cd web && npm run dev -- --host 0.0.0.0 --port 5173

run-master-backend:
	cd $(MASTER_BACKEND_DIR) && .venv/bin/python -m uvicorn app.main:app \
		--reload \
		--host 0.0.0.0 \
		--port 8000

run-master-stream:
	cd backend-master/stream-node && npm run dev

run-device-core:
	cd $(DEVICE_CORE_DIR) && .venv/bin/python main.py

run-device-stream:
	cd device-agent/stream-node && npm run dev

migrate-master-backend:
	cd $(MASTER_BACKEND_DIR) && .venv/bin/python -m app.scripts.sync_catalog --check
	cd $(MASTER_BACKEND_DIR) && .venv/bin/alembic upgrade head
	cd $(MASTER_BACKEND_DIR) && .venv/bin/python -m app.scripts.sync_catalog
	cd $(MASTER_BACKEND_DIR) && .venv/bin/python -m app.scripts.seed_core

build-dashboard:
	cd web && npm run build

build-master-backend:
	cd $(MASTER_BACKEND_DIR) && .venv/bin/python -m compileall app

build-master-stream:
	cd backend-master/stream-node && npm run build

build-device-core:
	cd $(DEVICE_CORE_DIR) && .venv/bin/python -m compileall .

build-device-stream:
	cd device-agent/stream-node && npm run build

create-admin-account:
	cd $(MASTER_BACKEND_DIR) && .venv/bin/python -m app.scripts.create_super_admin

n8n-install:
	$(N8N_RUNTIME_DIR)/scripts/install.sh

n8n-start:
	$(N8N_RUNTIME_DIR)/scripts/start.sh

n8n-update:
	$(N8N_RUNTIME_DIR)/scripts/update.sh

comfyui-install:
	$(COMFYUI_RUNTIME_DIR)/scripts/install.sh

comfyui-start:
	$(COMFYUI_RUNTIME_DIR)/scripts/start.sh

comfyui-update:
	$(COMFYUI_RUNTIME_DIR)/scripts/update.sh

multimedia-install:
	set -e
	python3 -m venv $(MULTIMEDIA_SERVICE_VENV)
	$(MULTIMEDIA_SERVICE_PYTHON) -m pip install --upgrade pip
	$(MULTIMEDIA_SERVICE_PYTHON) -m pip install -r $(MULTIMEDIA_SERVICE_DIR)/requirements.txt

multimedia-run:
	cd $(MULTIMEDIA_SERVICE_DIR) && .venv/bin/python -m uvicorn app.main:app \
		--reload \
		--host 127.0.0.1 \
		--port 8200
