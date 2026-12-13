SHELL := /bin/sh

# ============================================================
# Paths
# ============================================================

WEB_DIR := web/

BACKEND_DIR := backend-master/fast-api
BACKEND_VENV := $(BACKEND_DIR)/.venv
BACKEND_PYTHON := $(BACKEND_VENV)/bin/python

MEDIA_DIR := backend-master/services/multimedia
MEDIA_VENV := $(MEDIA_DIR)/.venv
MEDIA_PYTHON := $(MEDIA_VENV)/bin/python

AUTOMATION_DIR := backend-master/services/automation
AUTOMATION_VENV := $(AUTOMATION_DIR)/.venv
AUTOMATION_PYTHON := $(AUTOMATION_VENV)/bin/python

AUTOMATION_STREAM_DIR := $(AUTOMATION_DIR)/screen-stream-gateway
AUTOMATION_PRODUCER_DIR := $(AUTOMATION_DIR)/screen-stream-producer

WORKER_DIR := device-agent
WORKER_VENV := $(WORKER_DIR)/.venv
WORKER_PYTHON := $(WORKER_VENV)/bin/python

N8N_DIR := backend-master/runtimes/n8n
COMFYUI_DIR := backend-master/runtimes/comfyui
RUN_PROCESSES := python3 tooling/scripts/run_processes.py

WEB_HOST ?= 0.0.0.0
WEB_PORT ?= 5173
BACKEND_HOST ?= 0.0.0.0
BACKEND_PORT ?= 8000
MEDIA_HOST ?= 0.0.0.0
MEDIA_PORT ?= 8200
AUTOMATION_HOST ?= 127.0.0.1
AUTOMATION_PORT ?= 8300
AUTOMATION_STREAM_HOST ?= 0.0.0.0
AUTOMATION_STREAM_PORT ?= 8301
AUTOMATION_MASTER_URL ?= http://127.0.0.1:$(AUTOMATION_PORT)
AUTOMATION_WORKER_WS_PUBLIC_URL ?= ws://127.0.0.1:$(AUTOMATION_PORT)/ws/v1/device-agents
SCREEN_STREAM_GATEWAY_INTERNAL_URL ?= http://127.0.0.1:$(AUTOMATION_STREAM_PORT)
SCREEN_STREAM_GATEWAY_PUBLIC_URL ?= ws://127.0.0.1:$(AUTOMATION_STREAM_PORT)
DEVICE_AGENT_BOOTSTRAP_TOKEN ?= local-development-device-bootstrap-token-change-me
SCREEN_STREAM_INTERNAL_TOKEN ?= local-development-stream-internal-token-change-me
SCREEN_STREAM_PRODUCER_SOCKET_PATH ?= /tmp/phone-server-screen-stream-producer.sock
SCREEN_STREAM_PRODUCER_ADAPTER ?= scrcpy
SCRCPY_SERVER_VERSION ?= 3.3.4
SCRCPY_SERVER_PATH ?=
ADB_SERVER_HOST ?= 127.0.0.1
ADB_SERVER_PORT ?= 5037


# ============================================================
# Public targets
# ============================================================

.PHONY: \
	install run build \
	web-install web-run web-build \
	backend-install backend-run backend-build backend-migrate backend-create-admin \
	db-start db-stop db-restart db-status \
	media-install media-run media-build \
	automation-install automation-run automation-build \
	worker-install worker-run worker-build \
	n8n-install n8n-run n8n-update \
	comfyui-install comfyui-run comfyui-update


# ============================================================
# Everything
# ============================================================

install:
	$(MAKE) web-install
	$(MAKE) backend-install
	$(MAKE) media-install
	$(MAKE) automation-install
	$(MAKE) worker-install

run:
	AUTOMATION_MASTER_URL=$(AUTOMATION_MASTER_URL) \
	AUTOMATION_WORKER_WS_PUBLIC_URL=$(AUTOMATION_WORKER_WS_PUBLIC_URL) \
	DEVICE_AGENT_BOOTSTRAP_TOKEN=$(DEVICE_AGENT_BOOTSTRAP_TOKEN) \
	SCREEN_STREAM_GATEWAY_HOST=$(AUTOMATION_STREAM_HOST) \
	SCREEN_STREAM_GATEWAY_PORT=$(AUTOMATION_STREAM_PORT) \
	SCREEN_STREAM_GATEWAY_INTERNAL_URL=$(SCREEN_STREAM_GATEWAY_INTERNAL_URL) \
	SCREEN_STREAM_GATEWAY_PUBLIC_URL=$(SCREEN_STREAM_GATEWAY_PUBLIC_URL) \
	SCREEN_STREAM_INTERNAL_TOKEN=$(SCREEN_STREAM_INTERNAL_TOKEN) \
	SCREEN_STREAM_PRODUCER_SOCKET_PATH=$(SCREEN_STREAM_PRODUCER_SOCKET_PATH) \
	SCREEN_STREAM_PRODUCER_ADAPTER=$(SCREEN_STREAM_PRODUCER_ADAPTER) \
	SCRCPY_SERVER_VERSION=$(SCRCPY_SERVER_VERSION) \
	SCRCPY_SERVER_PATH=$(SCRCPY_SERVER_PATH) \
	ADB_SERVER_HOST=$(ADB_SERVER_HOST) \
	ADB_SERVER_PORT=$(ADB_SERVER_PORT) \
	$(RUN_PROCESSES) \
		--process "Web::$(WEB_DIR)::npm run dev -- --host $(WEB_HOST) --port $(WEB_PORT)" \
		--process "Core API::$(BACKEND_DIR)::.venv/bin/python -m uvicorn app.main:app --reload --host $(BACKEND_HOST) --port $(BACKEND_PORT)" \
		--process "Multimedia API::$(MEDIA_DIR)::.venv/bin/python -m uvicorn app.main:app --reload --host $(MEDIA_HOST) --port $(MEDIA_PORT)" \
		--process "Automation API::$(AUTOMATION_DIR)::.venv/bin/python -m uvicorn app.main:app --reload --host $(AUTOMATION_HOST) --port $(AUTOMATION_PORT)" \
		--process "Stream Gateway::$(AUTOMATION_STREAM_DIR)::npm run dev" \
		--process "Stream Producer::$(AUTOMATION_PRODUCER_DIR)::npm run dev" \
		--process "Device Worker::$(WORKER_DIR)::.venv/bin/python -m app.main"

build:
	$(MAKE) web-build
	$(MAKE) backend-build
	$(MAKE) media-build
	$(MAKE) automation-build
	$(MAKE) worker-build


# ============================================================
# Web
# ============================================================

web-install:
	npm install --prefix $(WEB_DIR)

web-run:
	cd $(WEB_DIR) && exec npm run dev -- --host $(WEB_HOST) --port $(WEB_PORT)

web-build:
	npm run build --prefix $(WEB_DIR)


# ============================================================
# Core Backend
# ============================================================

# Explicit management of the existing macOS system LaunchDaemon.
# Stop/restart affect every database in the cluster.
PG_ROOT ?= /Library/PostgreSQL/19
DB_SERVICE ?= system/postgresql-19

db-start:
	sudo launchctl kickstart $(DB_SERVICE)

db-stop:
	sudo -u postgres "$(PG_ROOT)/bin/pg_ctl" -D "$(PG_ROOT)/data" stop -m smart -w

db-restart:
	$(MAKE) db-stop
	$(MAKE) db-start

db-status:
	launchctl print $(DB_SERVICE)

backend-install:
	python3 -m venv $(BACKEND_VENV)
	$(BACKEND_PYTHON) -m pip install --upgrade pip
	$(BACKEND_PYTHON) -m pip install -r $(BACKEND_DIR)/requirements.txt

backend-run:
	cd $(BACKEND_DIR) && exec .venv/bin/python -m uvicorn app.main:app \
		--reload \
		--host $(BACKEND_HOST) \
		--port $(BACKEND_PORT)

backend-build:
	$(BACKEND_PYTHON) -m compileall $(BACKEND_DIR)/app

backend-migrate:
	cd $(BACKEND_DIR) && .venv/bin/python -m app.scripts.sync_catalog --check
	cd $(BACKEND_DIR) && .venv/bin/alembic upgrade head
	cd $(BACKEND_DIR) && .venv/bin/python -m app.scripts.verify_database_schema
	cd $(BACKEND_DIR) && .venv/bin/python -m app.scripts.sync_catalog
	cd $(BACKEND_DIR) && .venv/bin/python -m app.scripts.seed_core

backend-create-admin:
	cd $(BACKEND_DIR) && .venv/bin/python -m app.scripts.create_super_admin


# ============================================================
# Multimedia Service
# ============================================================

media-install:
	python3 -m venv $(MEDIA_VENV)
	$(MEDIA_PYTHON) -m pip install --upgrade pip
	$(MEDIA_PYTHON) -m pip install -r $(MEDIA_DIR)/requirements.txt

media-run:
	cd $(MEDIA_DIR) && exec .venv/bin/python -m uvicorn app.main:app \
		--reload \
		--host $(MEDIA_HOST) \
		--port $(MEDIA_PORT)

media-build:
	$(MEDIA_PYTHON) -m compileall $(MEDIA_DIR)/app


# ============================================================
# Automation Service
#
# Includes:
# - Python Automation FastAPI
# - Node Stream Gateway
# ============================================================

automation-install:
	python3 -m venv $(AUTOMATION_VENV)
	$(AUTOMATION_PYTHON) -m pip install --upgrade pip
	$(AUTOMATION_PYTHON) -m pip install -r $(AUTOMATION_DIR)/requirements.txt
	npm install --prefix $(AUTOMATION_STREAM_DIR)
	npm install --prefix $(AUTOMATION_PRODUCER_DIR)

automation-run:
	AUTOMATION_WORKER_WS_PUBLIC_URL=$(AUTOMATION_WORKER_WS_PUBLIC_URL) \
	DEVICE_AGENT_BOOTSTRAP_TOKEN=$(DEVICE_AGENT_BOOTSTRAP_TOKEN) \
	SCREEN_STREAM_GATEWAY_HOST=$(AUTOMATION_STREAM_HOST) \
	SCREEN_STREAM_GATEWAY_PORT=$(AUTOMATION_STREAM_PORT) \
	SCREEN_STREAM_GATEWAY_INTERNAL_URL=$(SCREEN_STREAM_GATEWAY_INTERNAL_URL) \
	SCREEN_STREAM_GATEWAY_PUBLIC_URL=$(SCREEN_STREAM_GATEWAY_PUBLIC_URL) \
	SCREEN_STREAM_INTERNAL_TOKEN=$(SCREEN_STREAM_INTERNAL_TOKEN) \
	SCREEN_STREAM_PRODUCER_SOCKET_PATH=$(SCREEN_STREAM_PRODUCER_SOCKET_PATH) \
	SCREEN_STREAM_PRODUCER_ADAPTER=$(SCREEN_STREAM_PRODUCER_ADAPTER) \
	SCRCPY_SERVER_VERSION=$(SCRCPY_SERVER_VERSION) \
	SCRCPY_SERVER_PATH=$(SCRCPY_SERVER_PATH) \
	ADB_SERVER_HOST=$(ADB_SERVER_HOST) \
	ADB_SERVER_PORT=$(ADB_SERVER_PORT) \
	$(RUN_PROCESSES) \
		--process "Automation API::$(AUTOMATION_DIR)::.venv/bin/python -m uvicorn app.main:app --reload --host $(AUTOMATION_HOST) --port $(AUTOMATION_PORT)" \
		--process "Stream Gateway::$(AUTOMATION_STREAM_DIR)::npm run dev" \
		--process "Stream Producer::$(AUTOMATION_PRODUCER_DIR)::npm run dev"

automation-build:
	$(AUTOMATION_PYTHON) -m compileall $(AUTOMATION_DIR)/app
	npm run build --prefix $(AUTOMATION_STREAM_DIR)
	npm run build --prefix $(AUTOMATION_PRODUCER_DIR)


# ============================================================
# Worker Device Agent
#
# Includes:
# - Python Device Agent
# ============================================================

worker-install:
	python3 -m venv $(WORKER_VENV)
	$(WORKER_PYTHON) -m pip install --upgrade pip
	$(WORKER_PYTHON) -m pip install -r $(WORKER_DIR)/requirements.txt

worker-run:
	cd $(WORKER_DIR) && exec env \
		AUTOMATION_MASTER_URL=$(AUTOMATION_MASTER_URL) \
		DEVICE_AGENT_BOOTSTRAP_TOKEN=$(DEVICE_AGENT_BOOTSTRAP_TOKEN) \
		.venv/bin/python -m app.main

worker-build:
	$(WORKER_PYTHON) -m compileall $(WORKER_DIR)/app


# ============================================================
# n8n Runtime
# ============================================================

n8n-install:
	$(N8N_DIR)/scripts/install.sh

n8n-run:
	$(N8N_DIR)/scripts/start.sh

n8n-update:
	$(N8N_DIR)/scripts/update.sh


# ============================================================
# ComfyUI Runtime
# ============================================================

comfyui-install:
	$(COMFYUI_DIR)/scripts/install.sh

comfyui-run:
	$(COMFYUI_DIR)/scripts/start.sh

comfyui-update:
	$(COMFYUI_DIR)/scripts/update.sh
