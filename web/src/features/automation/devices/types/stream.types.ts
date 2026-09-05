import {
  type ControlAudioStateMessage,
  type ControlBrightnessStateMessage,
} from '@shared/screen-stream'

export type StreamProfile = 'preview' | 'focus'
export type StreamPresentationState =
  | 'idle'
  | 'connecting'
  | 'live'
  | 'unavailable'

export type StreamViewer = {
  ws_url: string
  token: string
  expires_at: string
  can_control: boolean
}

export type StreamSession = {
  session_id: string
  device_id: string
  status: string
  profile: StreamProfile
  viewer: StreamViewer
}

export type StreamMetadata = {
  type: 'stream.init'
  protocol_version: 1
  session_id: string
  codec: 'h264' | 'h265'
  width: number
  height: number
  rotation: 0 | 90 | 180 | 270
}

export type StreamClientSnapshot = {
  state: StreamPresentationState
  metadata: StreamMetadata | null
  frameCount: number
  error: string | null
}

export type TouchAction = 'down' | 'move' | 'up'
export type NavigationAction = 'back' | 'home' | 'recent'
export type PowerAction = 'press' | 'long_press'

export type DeviceRealtimeControls = {
  ready: boolean
  canControl: boolean
  audioState: ControlAudioStateMessage | null
  brightnessState: ControlBrightnessStateMessage | null
  requestAudioState: () => void
  toggleAudioMute: () => void
  setAudioState: (value: { levelPercent?: number; muted?: boolean }) => void
  requestBrightnessState: () => void
  setBrightnessState: (levelPercent: number) => void
  pressPower: (action: PowerAction) => void
}

export type DeviceStreamController = {
  snapshot: StreamClientSnapshot
  session: StreamSession | null
  canControl: boolean
  isStarting: boolean
  isStopping: boolean
  retry: () => Promise<void>
  stop: () => Promise<void>
  sendTouch: (
    action: TouchAction,
    pointerId: number,
    x: number,
    y: number
  ) => void
  sendScroll: (x: number, y: number, deltaX: number, deltaY: number) => void
  sendNavigation: (action: NavigationAction) => void
  realtimeControls: DeviceRealtimeControls
  setCanvasElement: (targetId: string, canvas: HTMLCanvasElement | null) => void
}
