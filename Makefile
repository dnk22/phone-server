.ONESHELL:
SHELL := /bin/sh

.PHONY: run run-dashboard run-master-backend run-master-stream run-device-core run-device-stream build-dashboard build-master-backend build-master-stream build-device-core build-device-stream install install-dashboard install-master-backend install-master-stream install-device-core install-device-stream

install:
	set -e
	$(MAKE) install-dashboard
	$(MAKE) install-master-backend
	$(MAKE) install-master-stream
	$(MAKE) install-device-core
	$(MAKE) install-device-stream

install-dashboard:
	cd dashboard-fe && npm install

install-master-backend:
	cd services-master/backend-py && python3 -m pip install -r requirements.txt

install-master-stream:
	cd services-master/stream-node && npm install

install-device-core:
	cd device-agent/core-py && python3 -m pip install -r requirements.txt

install-device-stream:
	cd device-agent/stream-node && npm install

run:
	set -e
	$(MAKE) run-dashboard &
	$(MAKE) run-master-backend &
	$(MAKE) run-master-stream &
	$(MAKE) run-device-core &
	$(MAKE) run-device-stream &
	wait

run-dashboard:
	cd dashboard-fe && npm run dev -- --host 0.0.0.0 --port 5173

run-master-backend:
	cd services-master/backend-py && python3 -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

run-master-stream:
	cd services-master/stream-node && npm run dev

run-device-core:
	cd device-agent/core-py && python3 main.py

run-device-stream:
	cd device-agent/stream-node && npm run dev

build-dashboard:
	cd dashboard-fe && npm run build

build-master-backend:
	cd services-master/backend-py && python3 -m compileall app

build-master-stream:
	cd services-master/stream-node && npm run build

build-device-core:
	cd device-agent/core-py && python3 -m compileall .

build-device-stream:
	cd device-agent/stream-node && npm run build
