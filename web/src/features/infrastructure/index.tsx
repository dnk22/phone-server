import { RefreshCw } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { Main } from '@/components/layout/Main'
import { cn } from '@/lib/utils'
import { NodeList } from './components/node-list'
import { InfrastructureOverview } from './components/overview'
import { useNodes } from './nodes'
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
  return (
    <Main className='flex min-w-0 flex-1 flex-col gap-5'>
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
      </div>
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
              <div className='grid grid-cols-2 gap-3 sm:grid-cols-3 xl:grid-cols-6'>
                {Array.from({ length: 6 }, (_, i) => <Skeleton key={i} className='h-28 rounded-xl' />)}
              </div>
              <div className='grid gap-4 xl:grid-cols-2'>
                {Array.from({ length: 4 }, (_, i) => <Skeleton key={i} className='h-64 rounded-xl' />)}
              </div>
            </>
          ) : (
            <>
              <Skeleton className='h-9 max-w-md' />
              {Array.from({ length: 3 }, (_, i) => <Skeleton key={i} className='h-32 rounded-xl' />)}
            </>
          )}
        </div>
      ) : props.page === 'overview' ? (
        <InfrastructureOverview nodes={query.data ?? []} />
      ) : (
        <NodeList nodes={query.data ?? []} selection={props.selection} onSelectionChange={props.onSelectionChange} />
      )}
    </Main>
  )
}
