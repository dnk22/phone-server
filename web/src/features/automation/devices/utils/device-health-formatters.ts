import { type DeviceResourceUsage } from '../types/device.types'

const GIBIBYTE = 1024 ** 3

export function formatBattery(
  levelPercent: number | null,
  charging: boolean | null
) {
  const level = levelPercent == null ? '—' : `${Math.round(levelPercent)}%`
  const state = charging == null ? '—' : charging ? 'Charging' : 'Discharging'
  return `${level} · ${state}`
}

export function formatPercent(value: number | null) {
  return value == null ? '—' : `${Math.round(value)}%`
}

export function formatTemperature(value: number | null) {
  return value == null ? '—' : `${value.toFixed(1)}°C`
}

export function formatResourceUsage(usage: DeviceResourceUsage) {
  if (usage.used_bytes == null || usage.total_bytes == null) return '—'

  const used = formatGigabytes(usage.used_bytes)
  const total = formatGigabytes(usage.total_bytes)
  const percent = usage.used_percent == null
    ? ''
    : ` · ${Math.round(usage.used_percent)}%`
  return `${used} / ${total} GB${percent}`
}

export function formatUptime(seconds: number | null) {
  if (seconds == null) return '—'

  const totalMinutes = Math.floor(seconds / 60)
  const days = Math.floor(totalMinutes / 1440)
  const hours = Math.floor((totalMinutes % 1440) / 60)
  const minutes = totalMinutes % 60
  if (days > 0) return `${days}d ${hours}h`
  if (hours > 0) return `${hours}h ${minutes}m`
  return `${minutes}m`
}

export function formatHealthUpdatedAt(value: string, now: number) {
  const timestamp = Date.parse(value)
  if (!Number.isFinite(timestamp)) return 'Updated —'

  const elapsedSeconds = Math.max(0, Math.floor((now - timestamp) / 1000))
  if (elapsedSeconds < 5) return 'Updated just now'
  if (elapsedSeconds < 60) return `Updated ${elapsedSeconds}s ago`

  const elapsedMinutes = Math.floor(elapsedSeconds / 60)
  if (elapsedMinutes < 60) return `Updated ${elapsedMinutes}m ago`

  const elapsedHours = Math.floor(elapsedMinutes / 60)
  return `Updated ${elapsedHours}h ago`
}

function formatGigabytes(bytes: number) {
  const value = bytes / GIBIBYTE
  return value < 10 ? value.toFixed(1) : Math.round(value).toString()
}
