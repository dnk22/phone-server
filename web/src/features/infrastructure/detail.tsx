import { useState } from 'react'
import { useMutation } from '@tanstack/react-query'
import { apiClient } from '@/services/api/api-client'
import { Button } from '@/components/ui/button'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { type Node, endpoint, metric, usePermissions, state } from './nodes'
import { batteryPercent, displayStatus, offlineReason, RESOURCE_LABELS, resources } from './presentation'
import { ResourceMeter } from './components/resource-meter'

function Fields({
  data,
}: {
  data: Record<string, string | number | undefined | null | boolean>
}) {
  return (
    <dl className='grid gap-x-6 sm:grid-cols-2'>
      {Object.entries(data).map(([key, value]) => (
        <div key={key} className='min-w-0 border-b py-3'>
          <dt className='text-sm text-muted-foreground'>{key}</dt>
          <dd className='mt-1 font-medium break-words'>
            {value == null
              ? 'Unavailable'
              : typeof value === 'boolean'
                ? value
                  ? 'Yes'
                  : 'No'
                : value}
          </dd>
        </div>
      ))}
    </dl>
  )
}

function Logs({ id }: { id: string }) {
  const [service, setService] = useState('device-agent')
  const logs = useMutation({
    mutationFn: async () => {
      const { data } = await apiClient.get<{
        ok: boolean
        result: { lines: string[] }
      }>(endpoint + '/' + id + '/logs', { params: { service } })
      if (!data.ok) throw Error('Logs unavailable')
      return data.result.lines
    },
    retry: false,
    gcTime: 0,
  })
  return (
    <div className='space-y-4'>
      <div className='flex flex-wrap gap-2'>
        <select
          aria-label='Service'
          className='h-9 cursor-pointer rounded-md border bg-background px-3 text-sm'
          disabled={logs.isPending}
          value={service}
          onChange={(e) => {
            logs.reset()
            setService(e.target.value)
          }}
        >
          <option value='device-agent'>Device Agent</option>
          <option value='sshd'>SSH</option>
        </select>
        <Button className='cursor-pointer' onClick={() => logs.mutate()} disabled={logs.isPending}>
          Read logs
        </Button>
      </div>
      {logs.isError && <p role='alert'>Logs unavailable.</p>}
      {logs.data && (
        <pre className='max-h-72 overflow-auto rounded-lg bg-muted p-4 text-xs whitespace-pre-wrap'>
          {logs.data.join('\n') || 'No recent entries.'}
        </pre>
      )}
    </div>
  )
}

export function Detail({ node }: { node: Node }) {
  const { data } = usePermissions()
  const can = (key: string) =>
    data?.is_system_admin || data?.permissions.includes('infra.nodes.' + key)
  const restart = useMutation({
    retry: false,
    mutationFn: async () => {
      const r = await apiClient.post<{
        ok: boolean
        result: { listening: boolean }
      }>(endpoint + '/' + node.device_id + '/restart-ssh')
      if (!r.data.ok || !r.data.result.listening) throw Error('SSH unavailable')
    },
  })
  const s = node.snapshot
  const h = s?.health
  const sv = s?.services
  const usage = resources(node)
  const capacity = (kind: 'memory' | 'storage') =>
    metric(h?.[kind].used_bytes, ' GiB', 2 ** 30)
  return (
    <Tabs defaultValue='Overview' className='mt-3 min-w-0 gap-4'>
      <div className='overflow-x-auto'>
        <TabsList className='min-w-max'>
          {[
            'Overview',
            'Health',
            'Services',
            'Network',
            ...(can('logs') && state(node) === 'Online' ? ['Logs'] : []),
          ].map((key) => (
            <TabsTrigger key={key} value={key} className='cursor-pointer'>
              {key}
            </TabsTrigger>
          ))}
        </TabsList>
      </div>
      {state(node) !== 'Online' && (
        <p role='status' className='text-sm text-muted-foreground'>
          {displayStatus(node)} · Live actions unavailable
          {offlineReason(node) && ' — ' + offlineReason(node)}
        </p>
      )}
      <TabsContent value='Overview' className='rounded-lg border px-3 sm:px-4'>
        <Fields
          data={{
            'Device ID': node.device_id,
            Enrollment: node.revoked_at ? 'Revoked' : 'Enrolled',
            Model: s?.device.model,
            Android: s?.device.android_version,
            Architecture: s?.device.arch,
            'Agent version': s?.device.version,
            Capabilities:
              s &&
              Object.keys(s.device.capabilities)
                .filter((k) => s.device.capabilities[k])
                .join(', '),
            'Last seen':
              node.last_seen && new Date(node.last_seen).toLocaleString(),
            'Last sample': s && new Date(s.checked_at).toLocaleString(),
          }}
        />
      </TabsContent>
      <TabsContent value='Health' className='min-w-0'>
        <div className='mb-2 grid grid-cols-2 gap-3 lg:grid-cols-4'>
          {RESOURCE_LABELS.map((resource) => (
            <ResourceMeter key={resource} label={resource} value={usage[resource]} className='rounded-lg border p-3' />
          ))}
          <ResourceMeter label='Battery' value={batteryPercent(node)} warn={false} className='rounded-lg border p-3' />
        </div>
        <Fields
          data={{
            'CPU usage': metric(h?.cpu.usage_percent, '%'),
            'Max frequency': metric(h?.cpu.max_frequency_hz, ' GHz', 1e9),
            'RAM used': capacity('memory'),
            'Usable RAM': metric(h?.memory.usable_total_bytes, ' GiB', 2 ** 30),
            'Storage used': capacity('storage'),
            'Physical storage': metric(
              h?.storage.physical_total_bytes,
              ' GB',
              1e9
            ),
            Battery: metric(h?.battery.level_percent, '%'),
            Charging: h?.battery.charging,
            Temperature: metric(h?.battery.temperature_c, ' °C'),
            Uptime: metric(h?.uptime_seconds, ' hours', 3600),
          }}
        />
      </TabsContent>
      <TabsContent value='Network' className='rounded-lg border px-3 sm:px-4'>
        <Fields
          data={{
            Topology: s?.device.link,
            'Active address': s?.network.active_address,
            'SSH port': s?.network.ssh_port,
            ...s?.network.interfaces,
          }}
        />
      </TabsContent>
      <TabsContent value='Services' className='rounded-lg border p-3 sm:p-4'>
        <Fields
          data={{
            'Supervisor running': sv?.supervisor,
            'Boot configured': sv?.boot,
            'Device Agent': sv?.['device-agent'].state,
            'Agent enabled': sv?.['device-agent'].enabled,
            SSH: sv?.sshd.state,
            'SSH enabled': sv?.sshd.enabled,
            'Local SSH probe': sv?.ssh_listening,
          }}
        />
        {can('control') && (
          <Button
            className='mt-4 cursor-pointer'
            variant='outline'
            disabled={
              state(node) !== 'Online' || restart.isPending || !sv?.sshd.enabled
            }
            onClick={() => {
              if (
                window.confirm(
                  'Restart SSH on ' +
                    node.name +
                    '? Active connections may be interrupted.'
                )
              )
                restart.mutate()
            }}
          >
            Restart SSH
          </Button>
        )}
        {restart.isSuccess && (
          <p role='status'>SSH restarted and responding locally.</p>
        )}
        {restart.isError && (
          <p role='alert'>
            Restart unconfirmed. Check service status before retrying.
          </p>
        )}
      </TabsContent>
      {can('logs') && state(node) === 'Online' && (
        <TabsContent value='Logs'>
          <Logs id={node.device_id} />
        </TabsContent>
      )}
    </Tabs>
  )
}
