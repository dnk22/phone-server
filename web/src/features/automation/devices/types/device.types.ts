import { type BatteryTelemetry } from '@/lib/device-telemetry'

export type DeviceConnectionLabel = 'USB' | 'LAN' | 'Remote' | 'Local'
export type DevicePresenceSource = 'adb_usb' | 'agent'

export type DeviceCapabilities = Record<string, boolean>

export type DeviceBatteryHealth = BatteryTelemetry

export type DeviceCpuHealth = {
  usage_percent: number | null
  max_frequency_hz: number | null
}

export type DeviceCapacityHealth = {
  used_bytes: number | null
  physical_total_bytes: number | null
  usable_total_bytes: number | null
}

export type DeviceHealth = {
  battery: DeviceBatteryHealth
  cpu: DeviceCpuHealth
  memory: DeviceCapacityHealth & { available_bytes?: number | null }
  storage: DeviceCapacityHealth
  uptime_seconds: number | null
  updated_at: string
}

export type AutomationDevice = {
  device_id: string
  name: string
  model: string | null
  android_version: string | null
  resolution: string | null
  battery: number | null
  charging: boolean | null
  health: DeviceHealth | null
  connected: boolean
  connection_label: DeviceConnectionLabel
  presence_sources: DevicePresenceSource[]
  last_seen_at: string
  capabilities: DeviceCapabilities
  stream_available: boolean
  stream_state: string
}

export type AutomationDeviceListResponse = {
  items: AutomationDevice[]
}
