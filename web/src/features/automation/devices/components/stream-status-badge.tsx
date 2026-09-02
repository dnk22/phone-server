import { cn } from '@/lib/utils'
import { Badge } from '@/components/ui/badge'
import {
  formatStreamState,
  normalizeStreamState,
  type KnownStreamState,
} from '../utils/device-formatters'

const STATUS_STYLES: Record<KnownStreamState, string> = {
  idle: 'border-muted-foreground/25 bg-muted text-muted-foreground',
  starting:
    'border-amber-500/30 bg-amber-500/10 text-amber-700 dark:text-amber-400',
  reserved:
    'border-sky-500/30 bg-sky-500/10 text-sky-700 dark:text-sky-400',
  streaming:
    'border-emerald-500/30 bg-emerald-500/10 text-emerald-700 dark:text-emerald-400',
  stopped: 'border-muted-foreground/25 bg-muted text-muted-foreground',
  error: 'border-destructive/30 bg-destructive/10 text-destructive',
}

const UNKNOWN_STATUS_STYLE =
  'border-muted-foreground/25 bg-background text-muted-foreground'

export function StreamStatusBadge({ streamState }: { streamState: string }) {
  const normalizedState = normalizeStreamState(streamState)
  const style = normalizedState in STATUS_STYLES
    ? STATUS_STYLES[normalizedState as KnownStreamState]
    : UNKNOWN_STATUS_STYLE

  return (
    <Badge variant='outline' className={cn('gap-1.5', style)}>
      <span className='size-1.5 rounded-full bg-current' />
      {formatStreamState(streamState)}
    </Badge>
  )
}
