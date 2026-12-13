import { Badge } from '@/components/ui/badge'
import { cn } from '@/lib/utils'
import { type NodeStatus } from '../presentation'

export function NodeStatusBadge({ status }: { status: NodeStatus }) {
  return (
    <Badge
      variant='outline'
      className={cn(
        'rounded-full px-2.5',
        status === 'Online'
          ? 'border-emerald-500/25 bg-emerald-500/10 text-emerald-700 dark:text-emerald-400'
          : 'bg-muted text-muted-foreground'
      )}
    >
      <span aria-hidden='true' className='size-1.5 rounded-full bg-current' />
      {status}
    </Badge>
  )
}
