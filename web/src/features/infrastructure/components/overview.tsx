import { Link } from '@tanstack/react-router'
import {
  Activity,
  AlertTriangle,
  ArrowUpRight,
  Cpu,
  HardDrive,
  MemoryStick,
  Server,
  Smartphone,
  WifiOff,
} from 'lucide-react'
import { cn } from '@/lib/utils'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { type Node } from '../nodes'
import {
  availabilityCounts,
  CORE_SERVICES,
  displayStatus,
  coreServiceState,
  fleetResource,
  NODE_STATES,
  type NodeStatus,
  percentLabel,
  RESOURCE_LABELS,
  snapshotAlerts,
} from '../presentation'
import { ResourceMeter } from './resource-meter'

const STATUS_STYLE = {
  Online: {
    icon: Activity,
    text: 'text-emerald-700 dark:text-emerald-400',
    fill: 'fill-emerald-500',
    stroke: 'stroke-emerald-500',
  },
  Offline: {
    icon: WifiOff,
    text: 'text-muted-foreground',
    fill: 'fill-slate-400',
    stroke: 'stroke-slate-400',
  },
}

function SummaryCard({
  label,
  count,
  status,
}: {
  label: string
  count: number
  status?: NodeStatus
}) {
  const Icon = status ? STATUS_STYLE[status].icon : Server
  return (
    <Card className='gap-0 p-0'>
      <Link
        to='/cms/infrastructure/nodes'
        search={status ? { status } : {}}
        className='flex h-full cursor-pointer flex-col gap-2 rounded-xl p-4 transition-colors outline-none hover:bg-muted/50 focus-visible:ring-2 focus-visible:ring-ring sm:p-5'
      >
        <div className='flex items-center justify-between gap-2'>
          <span className='text-sm font-medium text-muted-foreground'>
            {label}
          </span>
          <Icon
            aria-hidden='true'
            className={cn(
              'size-4 shrink-0',
              status ? STATUS_STYLE[status].text : 'text-muted-foreground'
            )}
          />
        </div>
        <strong
          className={cn(
            'text-3xl font-semibold tabular-nums',
            status && STATUS_STYLE[status].text
          )}
        >
          {count}
        </strong>
        <span className='flex items-center gap-1 text-xs text-muted-foreground'>
          View nodes <ArrowUpRight aria-hidden='true' className='size-3' />
        </span>
      </Link>
    </Card>
  )
}

function FleetAvailability({
  counts,
  total,
}: {
  counts: Record<NodeStatus, number>
  total: number
}) {
  const percentage = (count: number) => (total ? (count / total) * 100 : 0)
  const segments = NODE_STATES.map((status, index) => ({
    status,
    length: percentage(counts[status]),
    offset: percentage(
      NODE_STATES.slice(0, index).reduce(
        (sum, previous) => sum + counts[previous],
        0
      )
    ),
  }))
  return (
    <Card className='gap-4 p-5'>
      <div>
        <h3 className='font-semibold'>Fleet availability</h3>
        <p className='mt-1 text-xs text-muted-foreground'>
          Current management availability, not historical uptime
        </p>
      </div>
      <div className='flex flex-wrap items-center gap-5 sm:gap-8'>
        <div className='relative mx-auto size-36 shrink-0 sm:mx-0'>
          <svg viewBox='0 0 120 120' className='size-full' aria-hidden='true'>
            <circle
              cx='60'
              cy='60'
              r='48'
              fill='none'
              className='stroke-muted'
              strokeWidth='12'
            />
            {segments
              .filter(({ length }) => length > 0)
              .map(({ status, length, offset: start }) => (
                <circle
                  key={status}
                  cx='60'
                  cy='60'
                  r='48'
                  fill='none'
                  pathLength={100}
                  className={STATUS_STYLE[status].stroke}
                  strokeWidth='12'
                  strokeDasharray={length + ' ' + (100 - length)}
                  strokeDashoffset={-start}
                  transform='rotate(-90 60 60)'
                />
              ))}
          </svg>
          <div className='absolute inset-0 flex flex-col items-center justify-center'>
            <strong className='text-2xl font-semibold tabular-nums'>
              {total ? percentLabel((counts.Online / total) * 100) : '—'}
            </strong>
            <span className='text-xs text-muted-foreground'>Online</span>
          </div>
        </div>
        <div className='min-w-32 flex-1 space-y-2'>
          {NODE_STATES.map((status) => (
            <div key={status} className='flex items-center gap-2 text-sm'>
              <svg
                viewBox='0 0 10 10'
                className='size-2.5 shrink-0'
                aria-hidden='true'
              >
                <circle
                  cx='5'
                  cy='5'
                  r='5'
                  className={STATUS_STYLE[status].fill}
                />
              </svg>
              <span className='flex-1 text-muted-foreground'>{status}</span>
              <span className='font-medium tabular-nums'>{counts[status]}</span>
            </div>
          ))}
        </div>
      </div>
      <p className='text-xs text-muted-foreground'>
        Offline includes nodes that are not currently available for management.
      </p>
    </Card>
  )
}

const RESOURCE_ICONS = { CPU: Cpu, Memory: MemoryStick, Storage: HardDrive }

export function InfrastructureOverview({ nodes }: { nodes: Node[] }) {
  const counts = availabilityCounts(nodes)
  const online = nodes.filter((node) => displayStatus(node) === 'Online')
  const alerts = snapshotAlerts(nodes)
  return (
    <div className='space-y-4'>
      <div className='grid grid-cols-1 gap-3 sm:grid-cols-3'>
        <SummaryCard label='Total nodes' count={nodes.length} />
        {NODE_STATES.map((status) => (
          <SummaryCard
            key={status}
            label={status}
            count={counts[status]}
            status={status}
          />
        ))}
      </div>
      <div className='grid gap-4 xl:grid-cols-2'>
        <FleetAvailability counts={counts} total={nodes.length} />
        <Card className='gap-4 p-5'>
          <div className='flex items-start justify-between gap-2'>
            <div>
              <h3 className='font-semibold'>Resource utilization</h3>
              <p className='mt-1 text-xs text-muted-foreground'>
                Average of valid online node samples
              </p>
            </div>
            <span className='shrink-0 text-xs text-muted-foreground'>
              {online.length} online
            </span>
          </div>
          {RESOURCE_LABELS.map((resource) => {
            const Icon = RESOURCE_ICONS[resource]
            const { average, samples } = fleetResource(nodes, resource)
            return (
              <div key={resource} className='flex items-center gap-3'>
                <Icon
                  aria-hidden='true'
                  className='size-4 shrink-0 text-muted-foreground'
                />
                <ResourceMeter
                  label={resource}
                  value={average}
                  className='flex-1'
                />
                <span className='w-16 text-right text-xs text-muted-foreground tabular-nums'>
                  {samples}/{online.length} nodes
                </span>
              </div>
            )
          })}
        </Card>
        <Card className='gap-3 p-5'>
          <div className='flex items-start justify-between gap-2'>
            <div>
              <h3 className='font-semibold'>Active alerts</h3>
              <p className='mt-1 text-xs text-muted-foreground'>
                Snapshot warnings · no alert history
              </p>
            </div>
            <span
              className={cn(
                'text-sm font-medium tabular-nums',
                alerts.length > 0 && 'text-amber-700 dark:text-amber-400'
              )}
            >
              {alerts.length} alerts
            </span>
          </div>
          {alerts.length === 0 ? (
            <div className='rounded-lg border border-dashed p-4 text-sm text-muted-foreground'>
              {nodes.length ? 'No current warnings.' : 'No nodes enrolled.'}
            </div>
          ) : (
            <div className='max-h-80 divide-y overflow-y-auto'>
              {alerts.map((alert) => (
                <Link
                  key={alert.key}
                  to='/cms/infrastructure/nodes'
                  search={{ node: alert.node.device_id }}
                  className='flex cursor-pointer items-center gap-3 rounded-md py-3 outline-none hover:bg-muted/50 focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-inset'
                >
                  <div className='shrink-0 rounded-lg bg-muted p-2'>
                    <AlertTriangle
                      aria-hidden='true'
                      className={cn(
                        'size-4',
                        alert.severity === 'critical'
                          ? 'text-destructive'
                          : 'text-amber-700 dark:text-amber-400'
                      )}
                    />
                  </div>
                  <div className='min-w-0 flex-1'>
                    <div className='text-sm font-medium'>{alert.title}</div>
                    <div className='text-xs break-words text-muted-foreground'>
                      {alert.node.name} · {alert.description}
                    </div>
                  </div>
                  <ArrowUpRight
                    aria-hidden='true'
                    className='size-4 shrink-0 text-muted-foreground'
                  />
                </Link>
              ))}
            </div>
          )}
        </Card>
        <Card className='gap-3 p-5'>
          <div>
            <h3 className='font-semibold'>Core services</h3>
            <p className='mt-1 text-xs text-muted-foreground'>
              Service status across online nodes
            </p>
          </div>
          <div className='divide-y'>
            {CORE_SERVICES.map((service) => {
              const running = online.filter(
                (node) => coreServiceState(node, service) === 'Running'
              ).length
              const down = online.filter(
                (node) => coreServiceState(node, service) === 'Down'
              ).length
              const unknown = online.length - running - down
              return (
                <div
                  key={service}
                  className='flex items-center justify-between gap-3 py-3 text-sm'
                >
                  <span className='flex items-center gap-2 font-medium'>
                    <Activity
                      aria-hidden='true'
                      className='size-4 shrink-0 text-muted-foreground'
                    />
                    {service}
                  </span>
                  <div className='shrink-0 text-right'>
                    <div
                      className={cn(
                        'font-medium tabular-nums',
                        down > 0
                          ? 'text-amber-700 dark:text-amber-400'
                          : running > 0 && !unknown
                            ? 'text-emerald-700 dark:text-emerald-400'
                            : 'text-muted-foreground'
                      )}
                    >
                      {online.length
                        ? running + '/' + online.length + ' running'
                        : 'Unavailable'}
                    </div>
                    {down + unknown > 0 && (
                      <div className='text-xs text-muted-foreground'>
                        {down} down · {unknown} unavailable
                      </div>
                    )}
                  </div>
                </div>
              )
            })}
          </div>
        </Card>
      </div>
      <Button
        asChild
        variant='outline'
        className='w-full cursor-pointer sm:w-auto'
      >
        <Link to='/cms/infrastructure/nodes' search={{}}>
          <Smartphone /> Manage all nodes <ArrowUpRight />
        </Link>
      </Button>
    </div>
  )
}
