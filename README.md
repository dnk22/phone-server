# k20-farm-monorepo

Monorepo scaffold cho dashboard, master services, device agent, deploy helpers, và shared config.

## Cấu trúc

- `dashboard-fe/`: React + Vite + TypeScript
- `services-master/backend-py/`: FastAPI master server
- `services-master/stream-node/`: Node.js stream relay
- `device-agent/core-py/`: Python worker agent
- `device-agent/stream-node/`: Node.js stream client
- `deploy/`: cấu hình đóng gói và deployment
- `shared/`: types, constants, config mẫu

## Chạy

Cài dependencies cho từng service trước, rồi chạy:

```bash
make run
```

Nếu muốn chạy riêng từng phần, dùng các target:

- `make run-dashboard`
- `make run-master-backend`
- `make run-master-stream`
- `make run-device-core`
- `make run-device-stream`
