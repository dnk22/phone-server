export type DeviceStatus = "online" | "offline" | "busy" | "warning";

export interface DeviceSnapshot {
  id: string;
  name: string;
  status: DeviceStatus;
  pingMs: number;
  battery: number;
  updatedAt: string;
}

export interface FarmSnapshot {
  updatedAt: string;
  devices: DeviceSnapshot[];
  scriptsRunning: number;
  licenseState: "trial" | "active" | "expired";
}
