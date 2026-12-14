import { type Node, state } from './nodes'

// Display availability only. Keep the original state() for command guards
// and diagnostic reasons; Offline does not mean the physical device is off.
export const NODE_STATES = ['Online', 'Offline'] as const

export type NodeStatus = (typeof NODE_STATES)[number]
export type NodeSearch = { status?: NodeStatus; node?: string }

export function displayStatus(node: Node): NodeStatus {
  return state(node) === 'Online' ? 'Online' : 'Offline'
}

export function offlineReason(node: Node): string | null {
  switch (state(node)) {
    case 'Stale':
      return 'Telemetry is out of date.'
    case 'Unknown':
      return 'Master could not obtain live connection status.'
    case 'Revoked':
      return 'Agent credential has been revoked.'
    default:
      return null
  }
}

export function availabilityCounts(nodes: Node[]): Record<NodeStatus, number> {
  const online = nodes.filter((node) => displayStatus(node) === 'Online').length
  return { Online: online, Offline: nodes.length - online }
}

export function parseNodeSearch(search: Record<string, unknown>): NodeSearch {
  return {
    status: NODE_STATES.find((status) => status === search.status),
    node:
      typeof search.node === 'string' &&
      /^device-[a-f0-9]{20}$/.test(search.node)
        ? search.node
        : undefined,
  }
}

export const RESOURCE_WARNING = 80
export const RESOURCE_LABELS = ['CPU', 'Memory', 'Storage'] as const
export type Resource = (typeof RESOURCE_LABELS)[number]

function validPercent(value: number | null | undefined): number | null {
  return value != null && Number.isFinite(value) && value >= 0 && value <= 100
    ? value
    : null
}

function capacityPercent(
  used: number | null | undefined,
  total: number | null | undefined
) {
  return used != null && total != null && total > 0
    ? validPercent((used / total) * 100)
    : null
}

export function resources(node: Node): Record<Resource, number | null> {
  const health = state(node) === 'Online' ? node.snapshot?.health : undefined
  return {
    CPU: validPercent(health?.cpu.usage_percent),
    Memory: capacityPercent(
      health?.memory.used_bytes,
      health?.memory.usable_total_bytes
    ),
    // The Agent calculates storage used against physical_total_bytes.
    Storage: capacityPercent(
      health?.storage.used_bytes,
      health?.storage.physical_total_bytes
    ),
  }
}

export function batteryPercent(node: Node) {
  return state(node) === 'Online'
    ? validPercent(node.snapshot?.health?.battery.level_percent)
    : null
}

export function percentLabel(value: number | null) {
  return value == null ? 'Unavailable' : Math.round(value) + '%'
}

export function fleetResource(nodes: Node[], resource: Resource) {
  const values = nodes
    .map((node) => resources(node)[resource])
    .filter((value): value is number => value !== null)
  return {
    average: values.length
      ? values.reduce((sum, value) => sum + value, 0) / values.length
      : null,
    samples: values.length,
  }
}

export const CORE_SERVICES = [
  'Device Agent',
  'SSH Server',
  'runit Supervisor',
] as const
type CoreService = (typeof CORE_SERVICES)[number]
type ServiceState = 'Running' | 'Down' | 'Unavailable'

export function coreServiceState(
  node: Node,
  service: CoreService
): ServiceState {
  const snapshot =
    state(node) === 'Online' ? node.snapshot?.services : undefined
  if (!snapshot) return 'Unavailable'
  if (service === 'runit Supervisor') {
    return snapshot.supervisor === true
      ? 'Running'
      : snapshot.supervisor === false
        ? 'Down'
        : 'Unavailable'
  }
  const value = snapshot[service === 'SSH Server' ? 'sshd' : 'device-agent']
  if (value.state === 'down') return 'Down'
  if (service === 'SSH Server' && snapshot.ssh_listening === false)
    return 'Down'
  return value.state === 'running' ? 'Running' : 'Unavailable'
}

export type SnapshotAlert = {
  key: string
  node: Node
  title: string
  severity: 'warning' | 'critical'
  description: string
}

// Presentation only: no persistence, notification dispatch or new API calls.
export function snapshotAlerts(nodes: Node[]): SnapshotAlert[] {
  const alerts: SnapshotAlert[] = []
  for (const node of nodes) {
    const status = state(node)
    const add = (
      key: string,
      title: string,
      description: string,
      severity: SnapshotAlert['severity'] = 'warning'
    ) =>
      alerts.push({
        key: node.device_id + ':' + key,
        node,
        title,
        description,
        severity,
      })
    if (status === 'Stale')
      add('stale', 'Telemetry stale', 'Live actions unavailable')
    if (status === 'Offline')
      add('offline', 'Node disconnected', 'No active Agent session')
    if (status === 'Unknown')
      add(
        'unknown',
        'Connection status unknown',
        'Master could not obtain live status'
      )
    if (status !== 'Online') continue
    for (const service of CORE_SERVICES) {
      if (coreServiceState(node, service) === 'Down') {
        add(
          service,
          service + ' unavailable',
          'Reported by the current snapshot',
          'critical'
        )
      }
    }
    const usage = resources(node)
    for (const resource of RESOURCE_LABELS) {
      const value = usage[resource]
      if (value !== null && value >= RESOURCE_WARNING) {
        add(
          resource,
          resource + ' usage at or above 80%',
          percentLabel(value) + ' used'
        )
      }
    }
  }
  return alerts.sort(
    (a, b) =>
      Number(b.severity === 'critical') - Number(a.severity === 'critical')
  )
}
