import {
  type ControlAudioStateMessage,
  type ControlBrightnessStateMessage,
  type StreamAudioStateMessage,
  type StreamInitMessage,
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

export type StreamMetadata = StreamInitMessage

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
  audioForwardingState: StreamAudioStateMessage | null
  brightnessState: ControlBrightnessStateMessage | null
  requestAudioState: () => void
  toggleAudioMute: () => void
  setAudioState: (value: { levelPercent?: number; muted?: boolean }) => void
  requestAudioForwardingState: () => void
  toggleAudioForwarding: () => Promise<void>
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
