import { useQuery } from '@tanstack/react-query'
import { apiClient } from '@/services/api/api-client'
import { type BatteryTelemetry } from '@/lib/device-telemetry'

type Capacity = {
  used_bytes: number | null
  usable_total_bytes: number | null
  physical_total_bytes: number | null
}
type Service = { state: string; enabled: boolean | null }
type Observation = {
  state: string
  transport: string | null
  observed_at: string | null
  reason: string | null
}
export type Node = {
  connectivity?:
    | (Record<
        'management' | 'ssh' | 'usb' | 'lan' | 'tailscale' | 'stream_target',
        Observation
      > & { stream_service: string; capture_transport: string | null })
    | null
  usb_seen?: string | null
  agent_connected?: boolean
  diagnostic?: string | null
  stream_available?: boolean
  resolution?: string | null
  enrollment?: 'unregistered' | 'enrolled' | 'revoked'
  installation?: 'unknown' | 'installed' | 'removed'
  samples?: Record<string, { source: string; measured_at: string }>
  device_id: string
  name: string
  last_seen: string | null
  online: boolean | null
  stale: boolean
  revoked_at: string | null
  snapshot: null | {
    checked_at: string
    device: {
      version: string | null
      model: string | null
      arch: string | null
      android_version: string | null
      link: string
      capabilities: Record<string, boolean>
    }
    network: {
      active_address: string | null
      interfaces: Record<string, string>
      ssh_port: number | null
    }
    health: null | {
      battery: BatteryTelemetry
      cpu: { usage_percent: number | null; max_frequency_hz: number | null }
      memory: Capacity & { available_bytes?: number | null }
      storage: Capacity
      uptime_seconds: number | null
    }
    services: null | {
      sshd: Service
      'device-agent': Service
      boot: boolean
      supervisor: boolean | null
      ssh_listening: boolean
    }
  }
}
export const endpoint = '/infrastructure/nodes'
export function useNodes() {
  return useQuery({
    queryKey: ['infra', 'nodes'],
    queryFn: async () => (await apiClient.get<Node[]>(endpoint)).data,
    refetchInterval: 5000,
    retry: 1,
  })
}
export function usePermissions() {
  return useQuery({
    queryKey: ['infra', 'permissions'],
    queryFn: async () =>
      (
        await apiClient.get<{
          is_system_admin: boolean
          permissions: string[]
        }>('/rbac/effective-permissions')
      ).data,
  })
}
export function metric(
  value: number | null | undefined,
  suffix: string,
  scale = 1
) {
  return value == null
    ? 'Unavailable'
    : (value / scale).toLocaleString(undefined, { maximumFractionDigits: 1 }) +
        suffix
}
export function state(node: Node) {
  if (node.usb_seen && node.online && !node.stale) return 'Online'
  return node.revoked_at
    ? 'Revoked'
    : node.online == null
      ? 'Unknown'
      : !node.online
        ? 'Offline'
        : node.stale
          ? 'Stale'
          : 'Online'
}
