export const STREAM_STATE_LABELS = {
  idle: 'Idle',
  starting: 'Starting',
  reserved: 'Reserved',
  streaming: 'Streaming',
  stopped: 'Stopped',
  error: 'Error',
} as const

export type KnownStreamState = keyof typeof STREAM_STATE_LABELS

export function normalizeStreamState(value: string) {
  return value.trim().toLocaleLowerCase()
}

export function formatStreamState(value: string) {
  const streamState = normalizeStreamState(value)
  if (streamState in STREAM_STATE_LABELS) {
    return STREAM_STATE_LABELS[streamState as KnownStreamState]
  }
  if (!streamState) return 'Unknown'
  return streamState
    .replace(/[_-]+/g, ' ')
    .replace(/\b\w/g, (character) => character.toLocaleUpperCase())
}

export function formatLastSeen(value: string) {
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(new Date(value))
}
