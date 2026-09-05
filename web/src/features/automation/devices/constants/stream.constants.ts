import { type StreamClientSnapshot } from '../types/stream.types'

export const SCREEN_STREAM_PROTOCOL_VERSION = 1 as const

export const INITIAL_STREAM_SNAPSHOT: StreamClientSnapshot = {
  state: 'idle',
  metadata: null,
  frameCount: 0,
  error: null,
}
