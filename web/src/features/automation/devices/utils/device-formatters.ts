import { STREAM_STATE_LABELS } from '../constants/device-status.constants'
import { type KnownStreamState } from '../types/device-format.types'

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
