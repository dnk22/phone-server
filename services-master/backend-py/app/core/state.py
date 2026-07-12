from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any


def _now_iso() -> str:
    return datetime.now(tz=timezone.utc).isoformat()


@dataclass
class DeviceRecord:
    id: str
    name: str
    status: str = 'offline'
    ping_ms: int = 0
    battery: int = 0
    updated_at: str = field(default_factory=_now_iso)
    metadata: dict[str, Any] = field(default_factory=dict)

    def snapshot(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class FarmState:
    license_state: str = 'trial'
    scripts_running: int = 0
    devices: dict[str, DeviceRecord] = field(default_factory=dict)
    script_runs: list[dict[str, Any]] = field(default_factory=list)

    def snapshot(self) -> dict[str, Any]:
        return {
            'updatedAt': _now_iso(),
            'licenseState': self.license_state,
            'scriptsRunning': self.scripts_running,
            'devices': [device.snapshot() for device in self.devices.values()],
            'scriptRuns': self.script_runs[-20:],
        }

    def upsert_device(self, payload: dict[str, Any]) -> DeviceRecord:
        device_id = str(payload.get('id') or payload.get('device_id') or 'unknown-device')
        record = self.devices.get(device_id, DeviceRecord(id=device_id, name=payload.get('name', device_id)))
        record.name = str(payload.get('name', record.name))
        record.status = str(payload.get('status', record.status))
        record.ping_ms = int(payload.get('pingMs', payload.get('ping_ms', record.ping_ms)))
        record.battery = int(payload.get('battery', record.battery))
        record.updated_at = payload.get('updatedAt', _now_iso())
        record.metadata = dict(payload.get('metadata', record.metadata))
        self.devices[device_id] = record
        return record

    def record_script_run(self, script_name: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        item = {
            'id': f'run-{len(self.script_runs) + 1}',
            'scriptName': script_name,
            'payload': payload or {},
            'status': 'queued',
            'createdAt': _now_iso(),
        }
        self.script_runs.append(item)
        self.scripts_running += 1
        return item


farm_state = FarmState()
farm_state.devices.update(
    {
        'device-01': DeviceRecord(id='device-01', name='Farm Device 01', status='online', ping_ms=18, battery=96),
        'device-02': DeviceRecord(id='device-02', name='Farm Device 02', status='busy', ping_ms=31, battery=81),
        'device-03': DeviceRecord(id='device-03', name='Farm Device 03', status='offline', ping_ms=0, battery=44),
    }
)
