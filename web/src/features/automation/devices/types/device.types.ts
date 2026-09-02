export type DeviceConnectionLabel = 'USB' | 'LAN' | 'Remote' | 'Local'
export type DevicePresenceSource = 'adb_usb' | 'agent'

export type DeviceCapabilities = Record<string, boolean>

export type AutomationDevice = {
  device_id: string
  name: string
  model: string | null
  android_version: string | null
  resolution: string | null
  battery: number | null
  charging: boolean | null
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
