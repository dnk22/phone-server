import {
  type ControlStateMessage,
  type StreamAudioStateMessage,
} from '@shared/screen-stream'
import {
  type StreamClientSnapshot,
  type StreamProfile,
  type StreamSession,
  type TouchAction,
} from './stream.types'

export type StreamClientOptions = {
  session: StreamSession
  onSnapshot: (snapshot: StreamClientSnapshot) => void
  onFrame: (frame: VideoFrame) => void
  onControlState: (message: ControlStateMessage) => void
  onAudioForwardingState: (message: StreamAudioStateMessage) => void
  onAudioPlaybackError: (message: string) => void
}

export type OpusAudioPlayerOptions = {
  onError: (message: string) => void
}

export type H264DecoderOptions = {
  onFrame: (frame: VideoFrame) => void
  onError: (message: string) => void
}

export type CanvasTarget = {
  canvas: HTMLCanvasElement
  context: CanvasRenderingContext2D
}

export type NormalizedPoint = { x: number; y: number }

export type UseDeviceStreamOptions = {
  deviceId: string
  profile: StreamProfile
  enabled: boolean
  viewerOnly?: boolean
}

export type UseStreamSurfaceOptions = {
  canvasId: string
  snapshot: StreamClientSnapshot
  canControl: boolean
  controlMode: boolean
  onCanvasReady: (canvasId: string, canvas: HTMLCanvasElement | null) => void
  onTouch: (
    action: TouchAction,
    pointerId: number,
    x: number,
    y: number
  ) => void
  onScroll: (x: number, y: number, deltaX: number, deltaY: number) => void
}
