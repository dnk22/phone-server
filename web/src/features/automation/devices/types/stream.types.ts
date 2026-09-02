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
