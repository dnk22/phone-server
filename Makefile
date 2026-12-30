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

STREAM_DIR := backend-master/services/stream
STREAM_VENV := $(STREAM_DIR)/.venv
STREAM_PYTHON := $(STREAM_VENV)/bin/python
STREAM_BOOTSTRAP_PYTHON ?= python3
STREAM_GATEWAY_DIR := $(STREAM_DIR)/gateway
STREAM_PRODUCER_DIR := $(STREAM_DIR)/producer

WORKER_DIR := device-agent
WORKER_VENV := $(WORKER_DIR)/.venv
WORKER_PYTHON := $(WORKER_VENV)/bin/python

RUN_PROCESSES := python3 tooling/scripts/run_processes.py

WEB_HOST ?= 0.0.0.0
WEB_PORT ?= 5173
BACKEND_HOST ?= 0.0.0.0
BACKEND_PORT ?= 8000
CORE_INTERNAL_URL ?= http://127.0.0.1:$(BACKEND_PORT)
MEDIA_HOST ?= 0.0.0.0
MEDIA_PORT ?= 8200
AUTOMATION_HOST ?= 127.0.0.1
AUTOMATION_PORT ?= 8300
AUTOMATION_SERVICE_URL ?= http://127.0.0.1:$(AUTOMATION_PORT)
STREAM_API_HOST ?= 127.0.0.1
STREAM_API_PORT ?= 8302
STREAM_SERVICE_URL ?= http://127.0.0.1:$(STREAM_API_PORT)
STREAM_SERVICE_TOKEN ?= local-development-stream-service-token-change-me
STREAM_GATEWAY_HOST ?= 127.0.0.1
STREAM_GATEWAY_PORT ?= 8301
SCREEN_STREAM_GATEWAY_INTERNAL_URL ?= http://127.0.0.1:$(STREAM_GATEWAY_PORT)
SCREEN_STREAM_GATEWAY_PUBLIC_URL ?= ws://127.0.0.1:$(STREAM_GATEWAY_PORT)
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
	agent-ingress backend-install backend-run backend-build backend-migrate backend-create-admin \
	db-status db-backup db-restore \
	media-install media-run media-build \
	automation-install automation-run automation-build \
	stream-install stream-run stream-build \
	worker-install worker-run worker-build


# ============================================================
# Everything
# ============================================================

install:
	$(MAKE) web-install
	$(MAKE) backend-install
	$(MAKE) media-install
	$(MAKE) automation-install
	$(MAKE) stream-install
	$(MAKE) worker-install

run:
	@CORE_INTERNAL_URL=$(CORE_INTERNAL_URL) \
	AUTOMATION_SERVICE_URL=$(AUTOMATION_SERVICE_URL) \
	STREAM_SERVICE_URL=$(STREAM_SERVICE_URL) \
	STREAM_SERVICE_TOKEN=$(STREAM_SERVICE_TOKEN) \
	SCREEN_STREAM_GATEWAY_HOST=$(STREAM_GATEWAY_HOST) \
	SCREEN_STREAM_GATEWAY_PORT=$(STREAM_GATEWAY_PORT) \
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
		--process "Stream API::$(STREAM_DIR)::.venv/bin/python -m uvicorn app.main:app --host $(STREAM_API_HOST) --port $(STREAM_API_PORT)" \
		--process "Stream Gateway::$(STREAM_GATEWAY_DIR)::npm run dev" \
		--process "Stream Producer::$(STREAM_PRODUCER_DIR)::npm run dev"

build:
	$(MAKE) web-build
	$(MAKE) backend-build
	$(MAKE) media-build
	$(MAKE) automation-build
	$(MAKE) stream-build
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

# Standalone infrastructure, never a dependency of application targets.
db-status db-backup db-restore:
	@python3 deploy/postgresql/database.py $(@:db-%=%)

agent-ingress:
	@test -n "$(AGENT_BIND)" && test -f "$(AGENT_CERT)" && test -f "$(AGENT_KEY)"
	cd $(BACKEND_DIR) && exec .venv/bin/python -m uvicorn app.modules.infrastructure.ingress:app --host "$(AGENT_BIND)" --port 8443 --ssl-certfile "$(AGENT_CERT)" --ssl-keyfile "$(AGENT_KEY)" --ws-max-size 65536 --no-proxy-headers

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
# Automation Service — live device inventory and fixed operations
# ============================================================

automation-install:
	python3 -m venv $(AUTOMATION_VENV)
	$(AUTOMATION_PYTHON) -m pip install --upgrade pip
	$(AUTOMATION_PYTHON) -m pip install -r $(AUTOMATION_DIR)/requirements.txt

automation-run:
	@cd $(AUTOMATION_DIR) && CORE_INTERNAL_URL=$(CORE_INTERNAL_URL) STREAM_SERVICE_TOKEN=$(STREAM_SERVICE_TOKEN) exec .venv/bin/python -m uvicorn app.main:app \
		--reload --host $(AUTOMATION_HOST) --port $(AUTOMATION_PORT)

automation-build:
	$(AUTOMATION_PYTHON) -m compileall $(AUTOMATION_DIR)/app


# ============================================================
# Stream Service — API, Gateway, Producer as a single optional unit
# ============================================================

stream-install:
	$(STREAM_BOOTSTRAP_PYTHON) -c "import sys; assert sys.version_info >= (3, 11), 'Stream requires Python 3.11+'"
	$(STREAM_BOOTSTRAP_PYTHON) -m venv $(STREAM_VENV)
	$(STREAM_PYTHON) -c "import sys; assert sys.version_info >= (3, 11), 'Recreate the Stream venv with Python 3.11+'"
	$(STREAM_PYTHON) -m pip install -r $(STREAM_DIR)/requirements.txt
	npm ci --prefix $(STREAM_GATEWAY_DIR)
	npm ci --prefix $(STREAM_PRODUCER_DIR)

stream-run:
	@AUTOMATION_SERVICE_URL=$(AUTOMATION_SERVICE_URL) \
	STREAM_SERVICE_URL=$(STREAM_SERVICE_URL) \
	STREAM_SERVICE_TOKEN=$(STREAM_SERVICE_TOKEN) \
	SCREEN_STREAM_GATEWAY_HOST=$(STREAM_GATEWAY_HOST) \
	SCREEN_STREAM_GATEWAY_PORT=$(STREAM_GATEWAY_PORT) \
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
		--process "Stream API::$(STREAM_DIR)::.venv/bin/python -m uvicorn app.main:app --host $(STREAM_API_HOST) --port $(STREAM_API_PORT)" \
		--process "Stream Gateway::$(STREAM_GATEWAY_DIR)::npm run dev" \
		--process "Stream Producer::$(STREAM_PRODUCER_DIR)::npm run dev"

stream-build:
	$(STREAM_PYTHON) -m compileall $(STREAM_DIR)/app
	npm run build --prefix $(STREAM_GATEWAY_DIR)
	npm run build --prefix $(STREAM_PRODUCER_DIR)


# ============================================================
# Worker Device Agent
#
# Includes:
# - Python Device Agent
# ============================================================

worker-install:
	python3 -m venv $(WORKER_VENV)
	$(WORKER_PYTHON) -m pip install --upgrade pip
	$(WORKER_PYTHON) -m pip install --only-binary=:all: --platform any --no-deps --target $(WORKER_VENV)/agent-deps -r $(WORKER_DIR)/requirements.txt

worker-run:
	cd $(WORKER_DIR) && PYTHONPATH=.venv/agent-deps exec .venv/bin/python -m app.main

worker-build:
	$(WORKER_PYTHON) -m compileall $(WORKER_DIR)/app
