import { Badge } from '@/components/ui/badge'
import { cn } from '@/lib/utils'
import { type NodeStatus } from '../presentation'

export function NodeStatusBadge({ status }: { status: NodeStatus }) {
  return (
    <Badge variant='outline' className={cn(
      status === 'Online' && 'border-emerald-500/25 bg-emerald-500/10 text-emerald-700 dark:text-emerald-400',
      status === 'Stale' && 'border-amber-500/25 bg-amber-500/10 text-amber-700 dark:text-amber-400',
      status === 'Revoked' && 'border-destructive/25 text-destructive',
      (status === 'Offline' || status === 'Unknown') && 'bg-muted text-muted-foreground'
    )}>
      <span aria-hidden='true' className='size-1.5 rounded-full bg-current' />
      {status}
    </Badge>
  )
}
