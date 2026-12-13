import { describe, expect, it } from 'vitest'
import { type Node } from './nodes'
import {
  availabilityCounts,
  coreServiceState,
  displayStatus,
  offlineReason,
  fleetResource,
  parseNodeSearch,
  resources,
  snapshotAlerts,
} from './presentation'

const node: Node = {
  device_id: 'device-' + 'a'.repeat(20),
  name: 'Test node',
  online: true,
  stale: false,
  revoked_at: null,
  last_seen: '2026-12-13T00:00:00Z',
  snapshot: {
    checked_at: '2026-12-13T00:00:00Z',
    device: { version: '2.0.0', model: null, arch: 'aarch64', android_version: null, link: 'lan', capabilities: {} },
    network: { active_address: null, interfaces: {}, ssh_port: 18022 },
    health: {
      cpu: { usage_percent: 0, max_frequency_hz: null },
      memory: { used_bytes: 4, usable_total_bytes: 5, physical_total_bytes: 6 },
      storage: { used_bytes: 80, usable_total_bytes: 70, physical_total_bytes: 100 },
      battery: { level_percent: 0, charging: false, temperature_c: null },
      uptime_seconds: null,
    },
    services: {
      sshd: { state: 'running', enabled: true },
      'device-agent': { state: 'running', enabled: true },
      boot: true,
      supervisor: true,
      ssh_listening: false,
    },
  },
}

describe('Infrastructure presentation', () => {
  it('uses the usable RAM and physical storage denominators and preserves zero', () => {
    expect(resources(node)).toEqual({ CPU: 0, Memory: 80, Storage: 80 })
    expect(resources({ ...node, snapshot: null })).toEqual({ CPU: null, Memory: null, Storage: null })
  })

  it('excludes stale, offline and missing telemetry from averages', () => {
    const nodes = [node, { ...node, stale: true }, { ...node, online: false }, { ...node, snapshot: null }]
    expect(fleetResource(nodes, 'CPU')).toEqual({ average: 0, samples: 1 })
    expect(fleetResource(nodes, 'Storage')).toEqual({ average: 80, samples: 1 })
    expect(fleetResource([], 'Memory')).toEqual({ average: null, samples: 0 })
  })

  it('does not report unavailable or stale service data as running', () => {
    expect(coreServiceState(node, 'SSH Server')).toBe('Down')
    expect(coreServiceState(node, 'Device Agent')).toBe('Running')
    expect(coreServiceState({ ...node, stale: true }, 'SSH Server')).toBe('Unavailable')
  })

  it('derives snapshot warnings without using stale resource values', () => {
    expect(snapshotAlerts([node]).map((alert) => alert.title)).toEqual([
      'SSH Server unavailable',
      'Memory usage at or above 80%',
      'Storage usage at or above 80%',
    ])
    expect(snapshotAlerts([{ ...node, stale: true }]).map((alert) => alert.title)).toEqual(['Telemetry stale'])
    expect(snapshotAlerts([{ ...node, revoked_at: '2026-12-13T00:00:00Z' }])).toEqual([])
  })

  it('maps every internal state to exactly one display status', () => {
    const unavailable = [
      { ...node, stale: true },
      { ...node, online: false },
      { ...node, online: null },
      { ...node, revoked_at: '2026-12-13T00:00:00Z' },
    ]
    expect(displayStatus(node)).toBe('Online')
    expect(unavailable.map(displayStatus)).toEqual([
      'Offline', 'Offline', 'Offline', 'Offline',
    ])
    expect(availabilityCounts([node, ...unavailable])).toEqual({ Online: 1, Offline: 4 })
    expect(availabilityCounts([])).toEqual({ Online: 0, Offline: 0 })
    expect(offlineReason(unavailable[0])).toBe('Telemetry is out of date.')
    expect(offlineReason(unavailable[1])).toBeNull()
    expect(offlineReason(unavailable[2])).toBe('Master could not obtain live connection status.')
    expect(offlineReason(unavailable[3])).toBe('Agent credential has been revoked.')
  })

  it('validates presentation-only deep links', () => {
    expect(parseNodeSearch({ status: 'Offline', node: node.device_id })).toEqual({ status: 'Offline', node: node.device_id })
    expect(parseNodeSearch({ status: 'invalid', node: ['invalid'] })).toEqual({ status: undefined, node: undefined })
    for (const status of ['Stale', 'Unknown', 'Revoked']) {
      expect(parseNodeSearch({ status }).status).toBeUndefined()
    }
  })
})
