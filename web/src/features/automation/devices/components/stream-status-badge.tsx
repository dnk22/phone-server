import { cn } from '@/lib/utils'
import { Badge } from '@/components/ui/badge'
import {
  STREAM_STATUS_STYLES,
  UNKNOWN_STREAM_STATUS_STYLE,
} from '../constants/device-status.constants'
import { type StreamStatusBadgeProps } from '../types/device-component.types'
import { type KnownStreamState } from '../types/device-format.types'
import {
  formatStreamState,
  normalizeStreamState,
} from '../utils/device-formatters'

export function StreamStatusBadge({ streamState }: StreamStatusBadgeProps) {
  const normalizedState = normalizeStreamState(streamState)
  const style =
    normalizedState in STREAM_STATUS_STYLES
      ? STREAM_STATUS_STYLES[normalizedState as KnownStreamState]
      : UNKNOWN_STREAM_STATUS_STYLE

  return (
    <Badge variant='outline' className={cn('gap-1.5', style)}>
      <span className='size-1.5 rounded-full bg-current' />
      {formatStreamState(streamState)}
    </Badge>
  )
}
