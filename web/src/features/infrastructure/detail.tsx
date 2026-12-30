import { type ReactNode, useState } from 'react'
import { useMutation } from '@tanstack/react-query'
import { apiClient } from '@/services/api/api-client'
import { RotateCw } from 'lucide-react'
import { createPortal } from 'react-dom'
import {
  batteryHealthLabel,
  chargingLabel,
  powerSourceLabel,
} from '@/lib/device-telemetry'
import { cn } from '@/lib/utils'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { ConfirmDialog } from '@/components/confirm-dialog'
import { CopyValue } from './components/copy-value'
import { ExtensionsPanel } from './components/extensions-panel'
import { NetworkPanel } from './components/network-panel'
import { ResourceMeter } from './components/resource-meter'
import { type Node, endpoint, metric, usePermissions, state } from './nodes'
import {
  batteryPercent,
  displayStatus,
  offlineReason,
  resources,
} from './presentation'

function InfoCard({
  label,
  children,
  copy,
  mono = false,
}: {
  label: string
  children: ReactNode
  copy?: string | null
  mono?: boolean
}) {
  return (
    <div className='min-w-0 space-y-1 rounded-md border bg-card p-3'>
      <div className='text-xs font-medium text-muted-foreground'>{label}</div>
      <div className='flex min-w-0 items-start justify-between gap-1'>
        <div
          className={cn(
            'min-w-0 text-sm break-all',
            mono && 'font-mono text-xs tabular-nums'
          )}
        >
          {children ?? 'Unavailable'}
        </div>
        {copy && (
          <CopyValue value={copy} label={label} className='-mt-1 px-1' />
        )}
      </div>
    </div>
  )
}

function yesNo(value: boolean | null | undefined) {
  return value == null ? 'Unavailable' : value ? 'Yes' : 'No'
}

function ServiceCard({
  name,
  status,
  fields,
}: {
  name: string
  status: string | null | undefined
  fields: Record<string, string>
}) {
  const running = status === 'running'
  const down = status === 'down'
  const label = running ? 'Running' : down ? 'Down' : (status ?? 'Unavailable')
  return (
    <div className='min-w-0 space-y-3 rounded-md border bg-card p-3'>
      <div className='flex flex-wrap items-center justify-between gap-2 border-b pb-2'>
        <h4 className='text-sm font-semibold'>{name}</h4>
        <Badge
          variant='outline'
          className={cn(
            'rounded-full',
            running &&
              'border-emerald-500/25 bg-emerald-500/10 text-emerald-700 dark:text-emerald-400',
            down && 'border-destructive/25 bg-destructive/10 text-destructive',
            !running && !down && 'text-muted-foreground'
          )}
        >
          <span
            aria-hidden='true'
            className='size-1.5 rounded-full bg-current'
          />
          {label}
        </Badge>
      </div>
      <dl className='space-y-2'>
        {Object.entries(fields).map(([key, value]) => (
          <div
            key={key}
            className='flex flex-wrap items-baseline justify-between gap-x-2 text-xs'
          >
            <dt className='text-muted-foreground'>{key}</dt>
            <dd className='font-mono'>{value}</dd>
          </div>
        ))}
      </dl>
    </div>
  )
}

function HealthCard({
  label,
  value,
  children,
  warn = true,
}: {
  label: string
  value: number | null
  children: ReactNode
  warn?: boolean
}) {
  return (
    <div className='flex min-w-0 flex-col gap-3 rounded-md border bg-card p-3'>
      <ResourceMeter label={label} value={value} warn={warn} compact />
      <div className='space-y-1 text-xs text-muted-foreground tabular-nums'>
        {children}
      </div>
    </div>
  )
}

function Logs({
  id,
  actionsHost,
}: {
  id: string
  actionsHost: HTMLDivElement | null
}) {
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
    <div className='space-y-3'>
      {actionsHost &&
        createPortal(
          <div className='flex flex-wrap items-center gap-2'>
            <Select
              disabled={logs.isPending}
              value={service}
              onValueChange={(value) => {
                logs.reset()
                setService(value)
              }}
            >
              <SelectTrigger
                size='sm'
                aria-label='Service'
                className='min-w-36 cursor-pointer'
              >
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value='device-agent'>Device Agent</SelectItem>
                <SelectItem value='sshd'>SSH Server</SelectItem>
              </SelectContent>
            </Select>
            <Button
              size='sm'
              className='cursor-pointer'
              onClick={() => logs.mutate()}
              disabled={logs.isPending}
            >
              {logs.isPending ? 'Reading…' : 'Read logs'}
            </Button>
          </div>,
          actionsHost
        )}
      {logs.isError && (
        <p role='alert' className='text-sm text-destructive'>
          Logs unavailable.
        </p>
      )}
      <div className='relative overflow-hidden rounded-md bg-zinc-950 text-zinc-100'>
        <div className='flex justify-end border-b border-zinc-800 px-2 py-1'>
          <CopyValue
            value={logs.data?.join('\n')}
            label='logs'
            className='text-zinc-300 hover:bg-zinc-800 hover:text-white'
          >
            Copy
          </CopyValue>
        </div>
        <pre className='h-48 overflow-auto p-3 font-mono text-xs break-words whitespace-pre-wrap'>
          {logs.data
            ? logs.data.join('\n') || 'No recent entries.'
            : logs.isPending
              ? 'Reading logs…'
              : 'Select a service source and click Read logs to fetch the latest entries.'}
        </pre>
      </div>
    </div>
  )
}

export function Detail({
  node,
  onPause,
  onBusy,
}: {
  node: Node
  onPause?: () => void
  onBusy?: (busy: boolean) => void
}) {
  const [confirmRestart, setConfirmRestart] = useState(false)
  const [tab, setTab] = useState('Overview')
  const [actionsHost, setActionsHost] = useState<HTMLDivElement | null>(null)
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
  const online = state(node) === 'Online'
  const connected = online && node.agent_connected !== false
  const canReadLogs = can('logs') && connected
  const activeTab = tab === 'Logs' && !canReadLogs ? 'Overview' : tab
  const restartDisabled = !connected || restart.isPending || !sv?.sshd.enabled
  const capabilities = s
    ? Object.keys(s.device.capabilities).filter(
        (key) => s.device.capabilities[key]
      )
    : []

  return (
    <Tabs value={activeTab} onValueChange={setTab} className='min-w-0 gap-3'>
      <div className='flex min-w-0 flex-wrap items-center justify-between gap-2'>
        <div className='max-w-full overflow-x-auto'>
          <TabsList className='h-9 min-w-max gap-1 rounded-md border bg-card p-1'>
            {[
              'Overview',
              'Health',
              'Services',
              'Network',
              'Extensions',
              ...(canReadLogs ? ['Logs'] : []),
            ].map((key) => (
              <TabsTrigger
                key={key}
                value={key}
                className='cursor-pointer rounded px-3 text-xs data-[state=active]:bg-primary data-[state=active]:text-primary-foreground dark:data-[state=active]:bg-primary dark:data-[state=active]:text-primary-foreground'
              >
                {key}
              </TabsTrigger>
            ))}
          </TabsList>
        </div>
        {activeTab === 'Logs' && canReadLogs && (
          <div
            ref={setActionsHost}
            role='group'
            aria-label='Log actions'
            className='ml-auto'
          />
        )}
        {activeTab === 'Services' && can('control') && (
          <>
            <Button
              size='sm'
              className='cursor-pointer'
              variant='outline'
              disabled={restartDisabled}
              onClick={() => setConfirmRestart(true)}
            >
              <RotateCw
                className={cn(
                  'size-4 text-primary',
                  restart.isPending && 'animate-spin'
                )}
              />
              {restart.isPending ? 'Restarting…' : 'Restart SSH'}
            </Button>
            <ConfirmDialog
              open={confirmRestart && activeTab === 'Services'}
              onOpenChange={setConfirmRestart}
              title='Restart SSH service?'
              desc={
                <div className='space-y-3'>
                  <p className='font-mono text-xs'>
                    {node.name}
                    {s?.network.active_address
                      ? ' · ' + s.network.active_address
                      : ''}
                  </p>
                  <p>
                    Restarting sshd will briefly interrupt active SSH sessions
                    or port-forwarding tunnels on this device.
                  </p>
                </div>
              }
              confirmText='Restart SSH'
              disabled={restartDisabled}
              handleConfirm={() => {
                if (!can('control') || restartDisabled) return
                setConfirmRestart(false)
                restart.mutate()
              }}
            />
          </>
        )}
      </div>
      {!online && (
        <p role='status' className='text-sm text-muted-foreground'>
          {displayStatus(node)} · Live actions unavailable
          {offlineReason(node) && ' — ' + offlineReason(node)}
          {s && ' Last reported details may be out of date.'}
        </p>
      )}
      {restart.isSuccess && (
        <p
          role='status'
          className='text-sm text-emerald-700 dark:text-emerald-400'
        >
          SSH restarted and responding locally.
        </p>
      )}
      {restart.isError && (
        <p role='alert' className='text-sm text-destructive'>
          Restart unconfirmed. Check service status before retrying.
        </p>
      )}

      <TabsContent value='Overview' className='min-w-0 space-y-3'>
        <div className='grid grid-cols-1 gap-3 sm:grid-cols-2'>
          <InfoCard label='Device ID' mono copy={node.device_id}>
            {node.device_id}
          </InfoCard>
          <InfoCard label='Platform'>
            <div>
              {s?.device.android_version
                ? 'Android ' + s.device.android_version
                : 'Unavailable'}
              {s?.device.arch && ' · ' + s.device.arch}
            </div>
            {s?.device.model && (
              <div className='mt-1 text-xs text-muted-foreground'>
                {s.device.model}
              </div>
            )}
          </InfoCard>
          <InfoCard label='Agent & Enrollment'>
            {s?.device.version ? 'v' + s.device.version : 'Unavailable'} ·{' '}
            {node.revoked_at
              ? 'Revoked'
              : node.enrollment === 'unregistered'
                ? 'Not enrolled'
                : 'Enrolled'}
            <p>
              Installation {node.installation ?? 'unknown'} ·{' '}
              {connected ? 'Connected' : 'No active Agent'}
            </p>
          </InfoCard>
          <InfoCard label='Last Sample' mono>
            <div>
              {s ? new Date(s.checked_at).toLocaleString() : 'Unavailable'}
            </div>
            <div className='mt-1 text-muted-foreground'>
              Uptime: {metric(h?.uptime_seconds, ' hours', 3600)}
            </div>
            <div className='mt-1 text-muted-foreground'>
              Last seen:{' '}
              {node.last_seen
                ? new Date(node.last_seen).toLocaleString()
                : 'Never connected'}
            </div>
          </InfoCard>
        </div>
        <div className='flex flex-wrap items-center gap-2 text-xs'>
          <span className='text-muted-foreground'>Capabilities:</span>
          {capabilities.length > 0 ? (
            capabilities.map((key) => (
              <Badge
                key={key}
                variant='outline'
                className='rounded-sm bg-card font-mono'
              >
                {key}
              </Badge>
            ))
          ) : (
            <span className='text-muted-foreground'>
              {s ? 'None reported' : 'Unavailable'}
            </span>
          )}
        </div>
        {s?.device.capabilities.root_telemetry_enabled && (
          <p className='text-xs text-muted-foreground'>
            Root telemetry:{' '}
            {s.device.capabilities.root_telemetry_available
              ? 'Available'
              : 'Not available / not yet required'}
          </p>
        )}
      </TabsContent>

      <TabsContent value='Health' className='min-w-0'>
        <div className='flex flex-wrap gap-2 text-xs text-muted-foreground'>
          {Object.entries(node.samples ?? {}).map(([key, sample]) => (
            <span key={key}>
              {key} · {sample.source.toUpperCase()} ·{' '}
              {new Date(sample.measured_at).toLocaleTimeString()}
            </span>
          ))}
        </div>
        <div className='grid grid-cols-1 gap-3 sm:grid-cols-2'>
          <HealthCard label='CPU' value={usage.CPU}>
            <div>Max freq: {metric(h?.cpu.max_frequency_hz, ' GHz', 1e9)}</div>
            {!online && (
              <div>Last usage: {metric(h?.cpu.usage_percent, '%')}</div>
            )}
          </HealthCard>
          <HealthCard label='Memory (RAM)' value={usage.Memory}>
            <div>Used: {metric(h?.memory.used_bytes, ' GiB', 2 ** 30)}</div>
            <div>
              Usable: {metric(h?.memory.usable_total_bytes, ' GiB', 2 ** 30)}
            </div>
            <div>
              Available: {metric(h?.memory.available_bytes, ' GiB', 2 ** 30)}
            </div>
            <div>
              Physical (estimated):{' '}
              {metric(h?.memory.physical_total_bytes, ' GiB', 2 ** 30)}
            </div>
          </HealthCard>
          <HealthCard label='Storage' value={usage.Storage}>
            <div>Used: {metric(h?.storage.used_bytes, ' GiB', 2 ** 30)}</div>
            <div>
              Physical{' '}
              {node.samples?.storage?.source === 'adb' && '(estimated)'}:{' '}
              {metric(h?.storage.physical_total_bytes, ' GB', 1e9)}
            </div>
          </HealthCard>
          <HealthCard
            label='Battery & Thermal'
            value={batteryPercent(node)}
            warn={false}
          >
            {!online && (
              <div>Last level: {metric(h?.battery.level_percent, '%')}</div>
            )}
            <div>Status: {chargingLabel(h?.battery)}</div>
            <div>Power: {powerSourceLabel(h?.battery)}</div>
            <div>Temperature: {metric(h?.battery.temperature_c, ' °C')}</div>
            <div>Health (Android): {batteryHealthLabel(h?.battery)}</div>
            <div>
              Voltage:{' '}
              {h?.battery.voltage_mv == null
                ? 'Unavailable'
                : (h.battery.voltage_mv / 1000).toFixed(3) + ' V'}
            </div>
            <div>
              Charge counter:{' '}
              {metric(h?.battery.charge_counter_uah, ' mAh', 1000)}
            </div>
            <div>
              Max charging current:{' '}
              {metric(h?.battery.max_charging_current_ua, ' mA', 1000)}
            </div>
            <div>
              Max charging voltage:{' '}
              {metric(h?.battery.max_charging_voltage_uv, ' V', 1000000)}
            </div>
            <div>Technology: {h?.battery.technology ?? 'Unavailable'}</div>
            <div>Uptime: {metric(h?.uptime_seconds, ' hours', 3600)}</div>
          </HealthCard>
        </div>
      </TabsContent>

      <TabsContent value='Services' className='min-w-0'>
        <div className='grid gap-3 sm:grid-cols-2 xl:grid-cols-3'>
          <ServiceCard
            name='Device Agent'
            status={sv?.['device-agent'].state}
            fields={{
              'Agent enabled': yesNo(sv?.['device-agent'].enabled),
              'Boot configured': yesNo(sv?.boot),
            }}
          />
          <ServiceCard
            name='SSH'
            status={sv?.sshd.state}
            fields={{
              'SSH enabled': yesNo(sv?.sshd.enabled),
              'Local SSH probe': yesNo(sv?.ssh_listening),
            }}
          />
          <ServiceCard
            name='Supervisor'
            status={
              sv?.supervisor == null ? null : sv.supervisor ? 'running' : 'down'
            }
            fields={{
              'Supervisor running': yesNo(sv?.supervisor),
              'Boot configured': yesNo(sv?.boot),
            }}
          />
        </div>
      </TabsContent>

      <TabsContent value='Network' className='min-w-0 space-y-3'>
        <NetworkPanel
          node={node}
          admin={!!data?.is_system_admin}
          onPause={onPause}
          onBusy={onBusy}
        />
        <div className='grid gap-3 sm:grid-cols-3'>
          <InfoCard label='Reported topology' mono>
            {s?.device.link.toUpperCase()}
          </InfoCard>
          <InfoCard
            label='Active Address'
            mono
            copy={s?.network.active_address}
          >
            {s?.network.active_address}
          </InfoCard>
          <InfoCard label='SSH Port' mono>
            {s?.network.ssh_port}
          </InfoCard>
        </div>
        {s && Object.keys(s.network.interfaces).length > 0 && (
          <div className='grid gap-3 sm:grid-cols-2 xl:grid-cols-3'>
            {Object.entries(s.network.interfaces).map(([name, value]) => (
              <InfoCard key={name} label={name} mono copy={value}>
                {value}
              </InfoCard>
            ))}
          </div>
        )}
      </TabsContent>

      <TabsContent value='Extensions'>
        <ExtensionsPanel
          node={node}
          admin={!!data?.is_system_admin}
          canManage={!!can('deploy')}
          onPause={onPause}
          onBusy={onBusy}
        />
      </TabsContent>
      {canReadLogs && (
        <TabsContent value='Logs'>
          <Logs id={node.device_id} actionsHost={actionsHost} />
        </TabsContent>
      )}
    </Tabs>
  )
}
