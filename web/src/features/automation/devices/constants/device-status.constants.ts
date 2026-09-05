import { type KnownStreamState } from '../types/device-format.types'

export const STREAM_STATE_LABELS: Record<KnownStreamState, string> = {
  idle: 'Idle',
  starting: 'Starting',
  reserved: 'Reserved',
  streaming: 'Streaming',
  stopped: 'Stopped',
  error: 'Error',
}

export const STREAM_STATUS_STYLES: Record<KnownStreamState, string> = {
  idle: 'border-muted-foreground/25 bg-muted text-muted-foreground',
  starting:
    'border-amber-500/30 bg-amber-500/10 text-amber-700 dark:text-amber-400',
  reserved: 'border-sky-500/30 bg-sky-500/10 text-sky-700 dark:text-sky-400',
  streaming:
    'border-emerald-500/30 bg-emerald-500/10 text-emerald-700 dark:text-emerald-400',
  stopped: 'border-muted-foreground/25 bg-muted text-muted-foreground',
  error: 'border-destructive/30 bg-destructive/10 text-destructive',
}

export const UNKNOWN_STREAM_STATUS_STYLE =
  'border-muted-foreground/25 bg-background text-muted-foreground'
