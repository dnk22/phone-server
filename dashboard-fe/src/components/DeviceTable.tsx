export interface DeviceRow {
  id: string;
  name: string;
  status: string;
  pingMs: number;
  battery: number;
  updatedAt: string;
}

interface DeviceTableProps {
  devices: DeviceRow[];
}

export function DeviceTable({ devices }: DeviceTableProps) {
  return (
    <div className="surface table-wrap">
      <table className="table">
        <thead>
          <tr>
            <th>Thiết bị</th>
            <th>Trạng thái</th>
            <th>Ping</th>
            <th>Pin</th>
            <th>Cập nhật</th>
          </tr>
        </thead>
        <tbody>
          {devices.map((device) => (
            <tr key={device.id}>
              <td>
                <strong>{device.name}</strong>
                <div style={{ color: "var(--muted)", fontSize: "0.85rem" }}>
                  {device.id}
                </div>
              </td>
              <td>
                <span className="status-pill">
                  <span className="status-dot" />
                  {device.status}
                </span>
              </td>
              <td>{device.pingMs} ms</td>
              <td>{device.battery}%</td>
              <td>{device.updatedAt}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
