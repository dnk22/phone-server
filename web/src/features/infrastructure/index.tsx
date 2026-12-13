import { RefreshCw } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { Main } from '@/components/layout/Main'
import { cn } from '@/lib/utils'
import { NodeList } from './components/node-list'
import { InfrastructureOverview } from './components/overview'
import { state, useNodes } from './nodes'
import { type NodeSearch } from './presentation'

type InfrastructureProps =
  | { page: 'overview' }
  | {
      page: 'nodes'
      selection: NodeSearch
      onSelectionChange: (selection: NodeSearch) => void
    }

export function Infrastructure(props: InfrastructureProps) {
  const query = useNodes()
  const overview = props.page === 'overview'
  const unknownCount = (query.data ?? []).filter((node) => state(node) === 'Unknown').length
  const refresh = (
    <Button
      size='icon'
      variant='outline'
      className='cursor-pointer'
      aria-label='Refresh nodes'
      disabled={query.isFetching}
      onClick={() => void query.refetch()}
    >
      <RefreshCw className={cn(query.isFetching && 'animate-spin')} />
    </Button>
  )
  return (
    <Main className='flex min-w-0 flex-1 flex-col gap-5'>
      {(overview || query.isPending || query.isError) && (
        <div className='flex items-center justify-between gap-3'>
          <div className='min-w-0'>
            <h2 className='text-2xl font-bold tracking-tight'>
              {overview ? 'Infrastructure Overview' : 'Nodes'}
            </h2>
            <p className='mt-1 text-sm text-muted-foreground'>
              {overview ? 'Monitor your infrastructure and server health.' : 'Manage enrolled server nodes.'}
            </p>
            <p className='mt-1 text-xs text-muted-foreground'>Updates every 5 seconds</p>
          </div>
          {refresh}
        </div>
      )}
      {!query.isError && !query.isPending && unknownCount > 0 && (
        <div role='status' className='rounded-lg border border-amber-500/25 bg-amber-500/10 p-3 text-sm text-amber-800 dark:text-amber-300'>
          Live connection status is unavailable for {unknownCount} {unknownCount === 1 ? 'node' : 'nodes'}.
          These nodes are shown as Offline; this does not confirm a disconnection.
        </div>
      )}
      {query.isError ? (
        <Card role='alert' className='items-start gap-3 p-5'>
          <p className='font-medium'>Node inventory unavailable</p>
          <p className='text-sm text-muted-foreground'>Check permissions and connection.</p>
          <Button variant='outline' disabled={query.isFetching} onClick={() => void query.refetch()}>Retry</Button>
        </Card>
      ) : query.isPending ? (
        <div role='status' aria-label='Loading inventory' className='space-y-4'>
          {overview ? (
            <>
              <div className='grid grid-cols-1 gap-3 sm:grid-cols-3'>
                {Array.from({ length: 3 }, (_, i) => <Skeleton key={i} className='h-28 rounded-xl' />)}
              </div>
              <div className='grid gap-4 xl:grid-cols-2'>
                {Array.from({ length: 4 }, (_, i) => <Skeleton key={i} className='h-64 rounded-xl' />)}
              </div>
            </>
          ) : (
            <>
              <Skeleton className='h-9 max-w-md' />
              {Array.from({ length: 3 }, (_, i) => <Skeleton key={i} className='h-20 rounded-md' />)}
            </>
          )}
        </div>
      ) : props.page === 'overview' ? (
        <InfrastructureOverview nodes={query.data ?? []} />
      ) : (
        <NodeList
          nodes={query.data ?? []}
          selection={props.selection}
          onSelectionChange={props.onSelectionChange}
          refresh={refresh}
        />
      )}
    </Main>
  )
}
