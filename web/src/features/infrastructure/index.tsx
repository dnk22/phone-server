import { useState } from 'react'
import { Link } from '@tanstack/react-router'
import { ChevronRight, RefreshCw, Smartphone } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Main } from '@/components/layout/Main'
import { Detail } from './detail'
import { state, useNodes } from './nodes'

export function Infrastructure({ page }: { page: 'overview' | 'nodes' }) {
  const [selected, select] = useState('')
  const [filter, setFilter] = useState('')
  const query = useNodes()
  const list = query.data ?? []
  const overview = page === 'overview'
  return (
    <Main className='flex min-w-0 flex-1 flex-col gap-5'>
      <div className='flex items-center justify-between'>
        <div>
          <h2 className='text-2xl font-bold tracking-tight'>
            {overview ? 'Infrastructure' : 'Nodes'}
          </h2>
          <p className='text-sm text-muted-foreground'>
            Enrolled devices · Updates every 5 seconds
          </p>
        </div>
        <Button
          size='icon'
          variant='outline'
          aria-label='Refresh nodes'
          disabled={query.isFetching}
          onClick={() => void query.refetch()}
        >
          <RefreshCw />
        </Button>
      </div>
      {query.isError ? (
        <p role='alert'>
          Node inventory unavailable. Check permissions and connection.
        </p>
      ) : query.isPending ? (
        <p>Loading inventory…</p>
      ) : (
        <>
          {overview ? (
            <div className='grid grid-cols-2 gap-3 lg:grid-cols-5'>
              {['Online', 'Stale', 'Offline', 'Unknown', 'Revoked'].map((k) => (
                <Card key={k} className='gap-1 px-5'>
                  <span className='text-sm text-muted-foreground'>{k}</span>
                  <strong className='text-3xl tabular-nums'>
                    {list.filter((n) => state(n) === k).length}
                  </strong>
                </Card>
              ))}
            </div>
          ) : (
            <Input
              className='max-w-sm'
              placeholder='Search name or device ID'
              aria-label='Search nodes'
              value={filter}
              onChange={(e) => setFilter(e.target.value)}
            />
          )}
          {overview && (
            <div className='flex items-center justify-between'>
              <h3 className='font-semibold'>Fleet status</h3>
              <Button asChild variant='outline'>
                <Link to='/cms/infrastructure/nodes'>View nodes</Link>
              </Button>
            </div>
          )}
          {!list.length && <p>No nodes enrolled.</p>}
          {list
            .filter((n) =>
              (n.name + ' ' + n.device_id)
                .toLowerCase()
                .includes(filter.toLowerCase())
            )
            .map((node) => {
              const open = selected === node.device_id
              return (
                <Card
                  key={node.device_id}
                  className='min-w-0 gap-1 px-4 py-4 sm:px-6'
                >
                  <button
                    aria-expanded={open}
                    className='flex w-full items-center gap-3 text-left'
                    onClick={() => select(open ? '' : node.device_id)}
                  >
                    <Smartphone className='size-5 shrink-0 text-muted-foreground' />
                    <span className='min-w-0 flex-1'>
                      <span className='block truncate font-semibold'>
                        {node.name}
                      </span>
                      <span className='text-xs text-muted-foreground'>
                        {node.last_seen
                          ? new Date(node.last_seen).toLocaleString()
                          : 'Never connected'}
                      </span>
                    </span>
                    <Badge
                      variant={
                        state(node) === 'Online' ? 'default' : 'secondary'
                      }
                    >
                      {state(node)}
                    </Badge>
                    <ChevronRight
                      className={open ? 'size-4 rotate-90' : 'size-4'}
                    />
                  </button>
                  {open && <Detail node={node} />}
                </Card>
              )
            })}
        </>
      )}
    </Main>
  )
}
