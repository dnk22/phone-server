import type { FarmSnapshot } from "./types";

export const demoFarmSnapshot: FarmSnapshot = {
  updatedAt: new Date().toISOString(),
  devices: [],
  scriptsRunning: 0,
  licenseState: "trial",
};
