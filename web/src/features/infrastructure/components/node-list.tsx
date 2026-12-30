import { type ReactNode, useCallback, useState } from 'react'
import {
  ChevronDown,
  MonitorSmartphone,
  Search,
  Smartphone,
} from 'lucide-react'
import { cn } from '@/lib/utils'
import { Badge } from '@/components/ui/badge'
import { Card } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Detail } from '../detail'
import { type Node } from '../nodes'
import {
  availabilityCounts,
  displayStatus,
  NODE_STATES,
  type NodeSearch,
  RESOURCE_LABELS,
  resources,
} from '../presentation'
import { CopyValue } from './copy-value'
import { NodeStatusBadge } from './node-status'
import { NodeViewer } from './node-viewer'
import { ResourceMeter } from './resource-meter'

function ExpandedNode({ node }: { node: Node }) {
  const [paused, setPaused] = useState(false)
  const [detailBusy, setDetailBusy] = useState(false)
  const [deployBusy, setDeployBusy] = useState(false)
  const pause = useCallback(() => setPaused(true), [])
  return (
    <>
      <NodeViewer
        node={node}
        paused={paused}
        onPauseChange={setPaused}
        onPause={pause}
        resumeBlocked={detailBusy || deployBusy}
        onDeploymentBusy={setDeployBusy}
      />
      <Detail node={node} onPause={pause} onBusy={setDetailBusy} />
    </>
  )
}
export function NodeList({
  nodes,
  selection,
  onSelectionChange,
  refresh,
}: {
  nodes: Node[]
  selection: NodeSearch
  onSelectionChange: (selection: NodeSearch) => void
  refresh?: ReactNode
}) {
  const [search, setSearch] = useState('')
  const counts = availabilityCounts(nodes)
  const query = search.trim().toLowerCase()
  const visible = nodes.filter(
    (node) =>
      (!selection.status || displayStatus(node) === selection.status) &&
      [node.name, node.device_id, node.snapshot?.network.active_address].some(
        (value) => value?.toLowerCase().includes(query)
      )
  )

  return (
    <section className='@container space-y-3' aria-label='Devices'>
      {nodes[0]?.diagnostic && <p role='status'>{nodes[0].diagnostic}</p>}
      <header className='flex flex-wrap items-center justify-between gap-3 border-b pb-3'>
        <div className='flex min-w-0 items-center gap-3'>
          <div className='flex size-9 shrink-0 items-center justify-center rounded-md border bg-card text-primary'>
            <MonitorSmartphone aria-hidden='true' className='size-5' />
          </div>
          <div>
            <div className='flex items-center gap-2'>
              <h2 className='text-xl font-semibold tracking-tight'>Nodes</h2>
              <Badge
                variant='secondary'
                className='rounded-full font-mono tabular-nums'
              >
                {nodes.length}
              </Badge>
            </div>
            <p className='text-xs text-muted-foreground tabular-nums'>
              {counts.Online} online · {counts.Offline} offline
            </p>
          </div>
        </div>
        <div className='flex w-full flex-wrap items-center gap-2 lg:w-auto'>
          <div className='relative min-w-40 flex-1 lg:w-64 lg:flex-none'>
            <Search
              aria-hidden='true'
              className='pointer-events-none absolute top-1/2 left-2.5 size-4 -translate-y-1/2 text-muted-foreground'
            />
            <Input
              className='h-8 rounded-md pl-8 text-sm'
              placeholder='Filter name, ID, or IP...'
              aria-label='Search nodes'
              value={search}
              onChange={(event) => setSearch(event.target.value)}
            />
          </div>
          <div
            role='group'
            aria-label='Filter by status'
            className='inline-flex max-w-full flex-wrap items-center gap-1 rounded-md border bg-muted/50 p-1'
          >
            {(['All', ...NODE_STATES] as const).map((status) => {
              const selected = (selection.status ?? 'All') === status
              return (
                <button
                  key={status}
                  type='button'
                  aria-pressed={selected}
                  className={cn(
                    'cursor-pointer rounded border border-transparent px-2 py-1 text-xs font-medium whitespace-nowrap text-muted-foreground hover:text-foreground focus-visible:outline-2 focus-visible:outline-ring',
                    selected &&
                      'border-border bg-card text-foreground shadow-xs'
                  )}
                  onClick={() =>
                    onSelectionChange({
                      status: status === 'All' ? undefined : status,
                    })
                  }
                >
                  {status}{' '}
                  <span className='font-mono tabular-nums'>
                    ({status === 'All' ? nodes.length : counts[status]})
                  </span>
                </button>
              )
            })}
          </div>
          {refresh}
        </div>
      </header>
      <div className='flex items-center justify-between gap-2 text-xs text-muted-foreground'>
        <p>
          {visible.length} of {nodes.length} nodes
        </p>
        <span>Updates every 5 seconds</span>
      </div>
      {visible.length === 0 ? (
        <Card className='items-center gap-2 rounded-md p-8 text-center shadow-none'>
          <MonitorSmartphone
            aria-hidden='true'
            className='size-7 text-muted-foreground'
          />
          <h3 className='text-sm font-medium'>
            {nodes.length ? 'No matching nodes' : 'No nodes enrolled'}
          </h3>
          <p className='text-xs text-muted-foreground'>
            {nodes.length
              ? 'Clear your search or switch the status filter.'
              : 'Enrolled Device Agents will appear here.'}
          </p>
        </Card>
      ) : (
        <div className='space-y-2'>
          {visible.map((node) => {
            const status = displayStatus(node)
            const open = selection.node === node.device_id
            const usage = resources(node)
            const snapshot = node.snapshot
            const ip = snapshot?.network.active_address
            return (
              <Card
                key={node.device_id}
                className={cn(
                  'min-w-0 gap-0 overflow-hidden rounded-md p-0 shadow-none transition-colors hover:border-ring/60',
                  open && 'border-primary'
                )}
              >
                <div className='relative grid grid-cols-1 items-center gap-3 px-4 py-3 @3xl:grid-cols-12'>
                  <button
                    type='button'
                    aria-expanded={open}
                    aria-label={node.name + ' · ' + status}
                    onClick={() =>
                      onSelectionChange({
                        ...selection,
                        node: open ? undefined : node.device_id,
                      })
                    }
                    className='absolute inset-0 cursor-pointer rounded-md focus-visible:outline-2 focus-visible:outline-offset-[-2px] focus-visible:outline-ring'
                  />
                  <div className='pointer-events-none flex min-w-0 items-center gap-3 @3xl:col-span-4'>
                    <div className='flex size-9 shrink-0 items-center justify-center rounded-md border bg-muted/50'>
                      <Smartphone
                        aria-hidden='true'
                        className='size-4 text-muted-foreground'
                      />
                    </div>
                    <div className='min-w-0 flex-1'>
                      <div className='flex min-w-0 items-center gap-2'>
                        <span
                          className='truncate text-sm font-semibold'
                          title={node.name}
                        >
                          {node.name}
                        </span>
                        {node.usb_seen && (
                          <Badge variant='secondary'>USB</Badge>
                        )}
                        {(['lan', 'tailscale'] as const)
                          .filter(
                            (link) =>
                              node.connectivity?.[link].state === 'ready'
                          )
                          .map((link) => (
                            <Badge
                              key={link}
                              variant='secondary'
                              className='rounded-sm px-1.5 py-0 font-mono uppercase'
                            >
                              {link}
                            </Badge>
                          ))}
                      </div>
                      <div className='truncate text-xs text-muted-foreground'>
                        {snapshot?.device.android_version
                          ? 'Android ' + snapshot.device.android_version
                          : 'Platform unavailable'}
                      </div>
                      {status === 'Offline' && (
                        <div className='truncate text-xs text-muted-foreground'>
                          Last seen:{' '}
                          {node.last_seen
                            ? new Date(node.last_seen).toLocaleString()
                            : 'Never connected'}
                        </div>
                      )}
                    </div>
                  </div>
                  <div className='pointer-events-none flex min-w-0 items-center gap-1 @3xl:col-span-2'>
                    <span
                      className='font-mono text-xs break-all tabular-nums'
                      title={ip ?? undefined}
                    >
                      {ip ?? '—'}
                    </span>
                    {ip && (
                      <CopyValue
                        value={ip}
                        label={'IP address ' + ip}
                        className='pointer-events-auto relative z-10 px-1'
                      />
                    )}
                  </div>
                  <div className='pointer-events-none grid min-w-0 grid-cols-3 gap-3 @3xl:col-span-4'>
                    {RESOURCE_LABELS.map((resource) => (
                      <ResourceMeter
                        key={resource}
                        label={resource === 'Memory' ? 'RAM' : resource}
                        value={usage[resource]}
                        compact
                      />
                    ))}
                  </div>
                  <div className='pointer-events-none flex items-center justify-end gap-2 @3xl:col-span-2'>
                    <NodeStatusBadge status={status} />
                    <ChevronDown
                      aria-hidden='true'
                      className={cn(
                        'size-4 shrink-0 text-muted-foreground transition-transform',
                        open && 'rotate-180 text-primary'
                      )}
                    />
                  </div>
                </div>
                {open && (
                  <div className='grid min-w-0 gap-3 border-t bg-muted/30 p-3 @4xl:grid-cols-[minmax(17rem,32%)_minmax(0,1fr)]'>
                    <ExpandedNode node={node} />
                  </div>
                )}
              </Card>
            )
          })}
        </div>
      )}
    </section>
  )
}
