export type BatteryStatus =
  | 'unknown'
  | 'charging'
  | 'discharging'
  | 'not_charging'
  | 'full'

export type BatteryHealthState =
  | 'unknown'
  | 'good'
  | 'overheat'
  | 'dead'
  | 'over_voltage'
  | 'unspecified_failure'
  | 'cold'

export type BatteryTelemetry = {
  level_percent: number | null
  charging: boolean | null
  temperature_c: number | null
  status?: BatteryStatus | null
  health?: BatteryHealthState | null
  plugged?: boolean | null
  power_sources?: ('ac' | 'usb' | 'wireless' | 'dock')[] | null
  voltage_mv?: number | null
  charge_counter_uah?: number | null
  max_charging_current_ua?: number | null
  max_charging_voltage_uv?: number | null
  technology?: string | null
}

export function chargingLabel(battery: BatteryTelemetry | null | undefined) {
  switch (battery?.status) {
    case 'charging':
      return 'Charging'
    case 'discharging':
      return 'Discharging'
    case 'not_charging':
      return 'Not charging'
    case 'full':
      return 'Full'
    case 'unknown':
      return 'Unavailable'
    default:
      return battery?.charging == null
        ? 'Unavailable'
        : battery.charging
          ? 'Charging'
          : 'Not charging'
  }
}

export function powerSourceLabel(battery: BatteryTelemetry | null | undefined) {
  if (battery?.power_sources?.length)
    return battery.power_sources
      .map((source) => source.toUpperCase())
      .join(', ')
  if (battery?.plugged === false) return 'Unplugged'
  if (battery?.plugged === true) return 'Connected'
  return 'Unavailable'
}

export function batteryHealthLabel(
  battery: BatteryTelemetry | null | undefined
) {
  if (!battery?.health || battery.health === 'unknown') return 'Unavailable'
  const label = battery.health.replace(/_/g, ' ')
  return label.charAt(0).toUpperCase() + label.slice(1)
}
