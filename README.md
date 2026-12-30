# Phone Server — Device Automation

Self-hosted device infrastructure platform: native Android/Termux VPS-like nodes, one logical Master and selectable services.

- [Project overview](docs/project/overview.md): goal, roles, capability and current/target status.
- [Architecture](docs/project/architecture.md): deployment profiles, ownership, stream and WAN direction.
- [Agent entrypoint](AGENTS.md), [execution harness](docs/engineering/harness.md) and [documentation graph](docs/README.md): scope routing, verification loop and handoff.

Current source layout below is not a claim of independent deployment or WAN readiness.

## Cấu trúc

- `web/`: React + Vite + TypeScript
- `backend-master/fast-api/`: Core FastAPI public boundary
- `backend-master/services/multimedia/`: independent Multimedia service
- `backend-master/services/automation/`: Automation FastAPI, live node inventory and fixed operations
- `backend-master/services/stream/`: independent Stream API, Node Gateway and Producer
- `device-agent/`: Native Termux Device Agent V2
- `shared/contracts/screen-stream/`: pure TypeScript screen-stream protocol source
- `deploy/`: cấu hình đóng gói và deployment
- `shared/`: types, constants, config mẫu

## External runtime cleanup

The external editor integrations and their empty workflow-list pages have been retired. Automation, Stream (USB/verified LAN/scoped private Tailscale screen/control) and Multimedia (Video Download) remain. Local LLM scaffolding is unchanged. See [cleanup and upgrade notes](docs/external-runtime-removal.md).

## Chạy

Cài dependencies cho từng service và [chuẩn bị PostgreSQL trên máy Master](docs/device-agent-v2/database.md).
Trên macOS, mở Postgres.app và chọn **Phone Server → Start** cho [cluster riêng](deploy/postgresql/README.md)
tại `127.0.0.1:5433`. Kiểm tra bằng `make db-status`. Dùng Postgres.app để dừng hoặc khởi động lại.
Sau khi cấu hình `backend-master/fast-api/.env`, chạy `make backend-migrate` và
`make backend-create-admin` để khởi tạo lần đầu. PostgreSQL chạy độc lập với các tiến trình sau.

```bash
make run
```

Nếu muốn chạy riêng từng phần, dùng các target:

- `make web-run`
- `make backend-run`
- `make automation-run` — Python-only device management
- `make stream-install`, `make stream-run`, `make stream-build` — optional [Stream service](backend-master/services/stream/README.md)
- `make agent-ingress` for a separately configured TLS listener

## Device Agent V2 — approved roadmap

[Architecture, contracts, implementation roadmap and acceptance](docs/device-agent-v2/README.md)

V2 runs on the development Master and K20 Pro. See the [Termux deployment guide](deploy/device-agent/termux/README.md) and [acceptance evidence](docs/device-agent-v2/acceptance.md#v2-development-acceptance).
