import { describe, expect, it } from 'vitest'
import {
  chargingLabel,
  powerSourceLabel,
  batteryHealthLabel,
  type BatteryTelemetry,
} from './device-telemetry'

const battery: BatteryTelemetry = {
  level_percent: 77,
  temperature_c: 25.7,
  charging: false,
  status: 'not_charging',
  health: 'good',
  plugged: true,
  power_sources: ['ac'],
}

describe('battery telemetry', () => {
  it('distinguishes AC power from active charging', () => {
    expect(chargingLabel(battery)).toBe('Not charging')
    expect(powerSourceLabel(battery)).toBe('AC')
    expect(batteryHealthLabel(battery)).toBe('Good')
  })
  it('preserves unknown and full battery states', () => {
    expect(chargingLabel({ ...battery, status: 'full' })).toBe('Full')
    expect(chargingLabel({ ...battery, status: 'unknown' })).toBe('Unavailable')
    expect(
      powerSourceLabel({ ...battery, plugged: false, power_sources: [] })
    ).toBe('Unplugged')
    expect(powerSourceLabel(undefined)).toBe('Unavailable')
    expect(chargingLabel(undefined)).toBe('Unavailable')
  })
})
