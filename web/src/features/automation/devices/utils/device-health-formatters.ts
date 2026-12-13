import { GIBIBYTE } from '../constants/device-health.constants'
import { type DeviceCapacityHealth } from '../types/device.types'

const DECIMAL_GIGABYTE = 1_000_000_000

export function formatPercent(value: number | null) {
  return value == null ? '—' : `${Math.round(value)}%`
}

export function formatTemperature(value: number | null) {
  return value == null ? '—' : `${value.toFixed(1)}°C`
}

export function formatCpuFrequency(value: number | null) {
  return value == null ? null : `${(value / 1_000_000_000).toFixed(2)} GHz`
}

export function formatMemoryMetric(usage: DeviceCapacityHealth | null) {
  return formatCapacityMetric(usage, {
    unitBytes: GIBIBYTE,
    percentTotal: usage?.usable_total_bytes ?? null,
    displayTotal: usage?.usable_total_bytes ?? null,
    unit: 'GiB',
  })
}

export function formatStorageMetric(usage: DeviceCapacityHealth | null) {
  return formatCapacityMetric(usage, {
    unitBytes: DECIMAL_GIGABYTE,
    percentTotal: usage?.physical_total_bytes ?? null,
    displayTotal: usage?.physical_total_bytes ?? null,
    unit: 'GB',
  })
}

function formatCapacityMetric(
  usage: DeviceCapacityHealth | null,
  options: { unitBytes: number; percentTotal: number | null; displayTotal: number | null; unit: string }
) {
  if (usage?.used_bytes == null || options.displayTotal == null) {
    return { value: '—', detail: 'Unavailable' }
  }

  const used = formatGigabytes(usage.used_bytes, options.unitBytes, false)
  const total = formatGigabytes(
    options.displayTotal,
    options.unitBytes,
    true
  )
  const percent =
    options.percentTotal && options.percentTotal > 0
      ? ` · ${Math.round(
          Math.max(
            0,
            Math.min(100, (usage.used_bytes * 100) / options.percentTotal)
          )
        )}%`
      : ''

  return {
    value: `${used} ${options.unit}`,
    detail: `of ${total} ${options.unit}${percent}`,
  }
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

function formatGigabytes(bytes: number, unitBytes: number, wholeTier: boolean) {
  const value = bytes / unitBytes
  if (wholeTier && Math.abs(value - Math.round(value)) < 0.05) {
    return Math.round(value).toString()
  }
  return value < 10 ? value.toFixed(1) : Math.round(value).toString()
}
