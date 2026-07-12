import { DeviceTable } from "../components/DeviceTable";
import { MetricCard } from "../components/MetricCard";
import { useDesktopSocket } from "../hooks/useDesktopSocket";

const fallbackDevices = [
  {
    id: "device-01",
    name: "Farm Device 01",
    status: "online",
    pingMs: 18,
    battery: 96,
    updatedAt: "just now",
  },
  {
    id: "device-02",
    name: "Farm Device 02",
    status: "busy",
    pingMs: 31,
    battery: 81,
    updatedAt: "2s ago",
  },
  {
    id: "device-03",
    name: "Farm Device 03",
    status: "offline",
    pingMs: 0,
    battery: 44,
    updatedAt: "1m ago",
  },
];

export function DeviceList() {
  const { connected, lastSnapshot, messages } = useDesktopSocket();
  const devices = lastSnapshot?.devices.length
    ? lastSnapshot.devices
    : fallbackDevices;
  const scriptsRunning = lastSnapshot?.scriptsRunning ?? 2;
  const licenseState = lastSnapshot?.licenseState ?? "trial";

  return (
    <section className="dashboard-page">
      <header className="page-header">
        <div>
          <p className="eyebrow">Realtime view</p>
          <h2>Device List</h2>
          <p>Theo dõi máy, ping, pin và trạng thái kết nối từ `/ws/desktop`.</p>
        </div>
        <div className="status-pill">
          <span className="status-dot" />
          {connected ? "Socket connected" : "Socket reconnecting"}
        </div>
      </header>

      <div className="metrics-grid">
        <MetricCard
          title="Devices online"
          value={`${devices.filter((device) => device.status === "online").length}`}
          caption="Máy đang bật và phản hồi"
        />
        <MetricCard
          title="Scripts running"
          value={`${scriptsRunning}`}
          caption="Job đang chạy đồng thời"
        />
        <MetricCard
          title="License"
          value={licenseState}
          caption="Trạng thái license của farm"
        />
        <MetricCard
          title="Last update"
          value={lastSnapshot?.updatedAt ? "live" : "seeded"}
          caption="Snapshot mới nhất từ backend"
        />
      </div>

      <div className="panel-stack">
        <DeviceTable devices={devices} />

        <div className="surface table-wrap">
          <h3 style={{ marginTop: 0 }}>Recent messages</h3>
          <ul
            style={{
              margin: 0,
              paddingLeft: "20px",
              color: "var(--muted)",
              lineHeight: 1.8,
            }}
          >
            {messages.length ? (
              messages.map((message) => <li key={message}>{message}</li>)
            ) : (
              <li>Chưa có message mới từ backend.</li>
            )}
          </ul>
        </div>
      </div>
    </section>
  );
}
