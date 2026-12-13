import { useState } from 'react'
import { ChevronRight, Search, Smartphone } from 'lucide-react'
import { Card } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { cn } from '@/lib/utils'
import { Detail } from '../detail'
import { type Node } from '../nodes'
import { displayStatus, NODE_STATES, type NodeSearch, RESOURCE_LABELS, resources } from '../presentation'
import { NodeStatusBadge } from './node-status'
import { ResourceMeter } from './resource-meter'

export function NodeList({
  nodes,
  selection,
  onSelectionChange,
}: {
  nodes: Node[]
  selection: NodeSearch
  onSelectionChange: (selection: NodeSearch) => void
}) {
  const [search, setSearch] = useState('')
  const visible = nodes.filter((node) =>
    (!selection.status || displayStatus(node) === selection.status) &&
    (node.name + ' ' + node.device_id).toLowerCase().includes(search.trim().toLowerCase())
  )
  return (
    <div className='space-y-3'>
      <div className='flex flex-wrap items-center gap-2'>
        <div className='relative min-w-40 flex-1 sm:max-w-sm'>
          <Search aria-hidden='true' className='pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-muted-foreground' />
          <Input
            className='pl-9'
            placeholder='Search name or device ID'
            aria-label='Search nodes'
            value={search}
            onChange={(event) => setSearch(event.target.value)}
          />
        </div>
        <Select value={selection.status ?? 'All'} onValueChange={(value) => onSelectionChange({ status: NODE_STATES.find((status) => status === value) })}>
          <SelectTrigger aria-label='Filter node status' className='min-w-32 cursor-pointer'><SelectValue /></SelectTrigger>
          <SelectContent>
            <SelectItem value='All'>All statuses</SelectItem>
            {NODE_STATES.map((status) => <SelectItem key={status} value={status}>{status}</SelectItem>)}
          </SelectContent>
        </Select>
      </div>
      <p className='text-sm text-muted-foreground'>{visible.length} of {nodes.length} nodes</p>
      {visible.length === 0 ? (
        <Card className='items-center gap-2 border-dashed p-10 text-center'>
          <Smartphone aria-hidden='true' className='size-8 text-muted-foreground' />
          <h3 className='font-medium'>{nodes.length ? 'No matching nodes' : 'No nodes enrolled'}</h3>
          <p className='text-sm text-muted-foreground'>{nodes.length ? 'Try another search or status filter.' : 'Enrolled Device Agents will appear here.'}</p>
        </Card>
      ) : (
        <div className='space-y-2'>
          {visible.map((node) => {
            const status = displayStatus(node)
            const open = selection.node === node.device_id
            const usage = resources(node)
            return (
              <Card key={node.device_id} className='min-w-0 gap-0 overflow-hidden p-0'>
                <button
                  type='button'
                  aria-expanded={open}
                  onClick={() => onSelectionChange({ ...selection, node: open ? undefined : node.device_id })}
                  className={cn('w-full cursor-pointer p-4 text-left outline-none transition-colors hover:bg-muted/40 focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-ring sm:p-5', open && 'bg-muted/30')}
                >
                  <span className='flex items-center gap-3'>
                    <span className='shrink-0 rounded-lg bg-muted p-2.5'>
                      <Smartphone aria-hidden='true' className='size-5 text-muted-foreground' />
                    </span>
                    <span className='min-w-0 flex-1'>
                      <span className='block truncate font-semibold'>{node.name}</span>
                      <span className='block truncate text-xs text-muted-foreground'>{node.device_id}</span>
                      <span className='mt-1 block text-xs text-muted-foreground'>Last seen: {node.last_seen ? new Date(node.last_seen).toLocaleString() : 'Never connected'}</span>
                    </span>
                    <NodeStatusBadge status={status} />
                    <ChevronRight aria-hidden='true' className={cn('size-4 shrink-0 text-muted-foreground transition-transform', open && 'rotate-90')} />
                  </span>
                </button>
                {status === 'Online' && (
                  <div className='grid grid-cols-3 gap-3 px-4 pb-4 sm:gap-5 sm:px-5 sm:pb-5'>
                    {RESOURCE_LABELS.map((resource) => <ResourceMeter key={resource} label={resource === 'Memory' ? 'RAM' : resource} value={usage[resource]} />)}
                  </div>
                )}
                {open && (
                  <div className='min-w-0 border-t px-4 pt-2 pb-5 sm:px-5'>
                    <Detail node={node} />
                  </div>
                )}
              </Card>
            )
          })}
        </div>
      )}
    </div>
  )
}
