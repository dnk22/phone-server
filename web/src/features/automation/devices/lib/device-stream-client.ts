import {
  type NavigationAction,
  type StreamClientSnapshot,
  type StreamMetadata,
  type StreamSession,
  type TouchAction,
} from '../types/stream.types'
import { H264WebCodecsDecoder } from './h264-webcodecs-decoder'

type StreamClientOptions = {
  session: StreamSession
  onSnapshot: (snapshot: StreamClientSnapshot) => void
  onFrame: (frame: VideoFrame) => void
}

const PROTOCOL_VERSION = 1 as const

export class DeviceStreamClient {
  private socket: WebSocket | null = null
  private metadata: StreamMetadata | null = null
  private frameCount = 0
  private closedByClient = false
  private lastFrameNotificationAt = 0
  private decoder: H264WebCodecsDecoder | null = null

  constructor(private readonly options: StreamClientOptions) {}

  get canControl() {
    return this.options.session.viewer.can_control
  }

  connect() {
    const { ws_url: url, token } = this.options.session.viewer
    const socket = new WebSocket(url, ['screen-stream.v1', `token.${token}`])
    socket.binaryType = 'arraybuffer'
    this.socket = socket

    socket.addEventListener('message', (event) =>
      this.handleMessage(event.data)
    )
    socket.addEventListener('error', () => {
      this.emit('unavailable', 'Unable to connect to the screen gateway.')
    })
    socket.addEventListener('close', () => {
      if (!this.closedByClient) {
        this.emit('unavailable', 'The screen connection was closed.')
      }
    })
  }

  close() {
    this.closedByClient = true
    this.socket?.close(1000, 'viewer closed')
    this.socket = null
    this.decoder?.close()
    this.decoder = null
  }

  sendTouch(action: TouchAction, pointerId: number, x: number, y: number) {
    this.sendControl({
      type: 'control.touch',
      protocol_version: PROTOCOL_VERSION,
      action,
      pointer_id: pointerId,
      x,
      y,
    })
  }

  sendScroll(x: number, y: number, deltaX: number, deltaY: number) {
    this.sendControl({
      type: 'control.scroll',
      protocol_version: PROTOCOL_VERSION,
      x,
      y,
      delta_x: deltaX,
      delta_y: deltaY,
    })
  }

  sendNavigation(action: NavigationAction) {
    this.sendControl({
      type: 'control.navigation',
      protocol_version: PROTOCOL_VERSION,
      action,
    })
  }

  private handleMessage(data: string | ArrayBuffer | Blob) {
    if (data instanceof ArrayBuffer) {
      this.handleVideoPacket(data)
      return
    }
    if (data instanceof Blob) {
      void data.arrayBuffer().then((value) => this.handleVideoPacket(value))
      return
    }

    try {
      const message = JSON.parse(data) as Record<string, unknown>
      if (message.protocol_version !== PROTOCOL_VERSION) return
      if (message.type === 'stream.init') {
        this.metadata = message as StreamMetadata
        if (this.metadata.codec !== 'h264') {
          this.emit('unavailable', 'This browser stream only supports H.264.')
          return
        }
        this.decoder?.close()
        this.decoder = new H264WebCodecsDecoder({
          onFrame: (frame) => this.handleDecodedFrame(frame),
          onError: (message) => this.emit('unavailable', message),
        })
        this.emit('live', null)
      } else if (message.type === 'stream.error') {
        this.emit(
          'unavailable',
          typeof message.message === 'string'
            ? message.message
            : 'The stream reported an error.'
        )
      } else if (message.type === 'stream.stop') {
        this.emit('unavailable', 'The stream stopped.')
      }
    } catch {
      // Ignore unknown text messages; binary packets and protocol JSON are separate.
    }
  }

  private handleVideoPacket(data: ArrayBuffer) {
    if (!this.decoder) return
    try {
      this.decoder.decode(data)
    } catch (error) {
      this.emit(
        'unavailable',
        error instanceof Error ? error.message : 'Unable to decode the device screen.'
      )
    }
  }

  private handleDecodedFrame(frame: VideoFrame) {
    this.frameCount += 1
    this.options.onFrame(frame)
    const now = performance.now()
    if (now - this.lastFrameNotificationAt >= 500) {
      this.lastFrameNotificationAt = now
      this.emit('live', null)
    }
  }

  private sendControl(message: object) {
    if (
      !this.canControl ||
      !this.socket ||
      this.socket.readyState !== WebSocket.OPEN
    ) {
      return
    }
    this.socket.send(JSON.stringify(message))
  }

  private emit(state: StreamClientSnapshot['state'], error: string | null) {
    this.options.onSnapshot({
      state,
      metadata: this.metadata,
      frameCount: this.frameCount,
      error,
    })
  }
}
