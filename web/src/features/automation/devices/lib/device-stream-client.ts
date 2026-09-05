import { resolveBrowserUrl } from '@/config/env'
import {
  isControlStateMessage,
  parseJsonMessage,
  SCREEN_STREAM_PROTOCOL_VERSION,
} from '@shared/screen-stream'
import { type StreamClientOptions } from '../types/stream-internal.types'
import {
  type NavigationAction,
  type PowerAction,
  type StreamClientSnapshot,
  type StreamMetadata,
  type TouchAction,
} from '../types/stream.types'
import { H264WebCodecsDecoder } from './h264-webcodecs-decoder'

export class DeviceStreamClient {
  private socket: WebSocket | null = null
  private metadata: StreamMetadata | null = null
  private frameCount = 0
  private closedByClient = false
  private lastFrameNotificationAt = 0
  private decoder: H264WebCodecsDecoder | null = null
  private audioMuted: boolean | null = null
  private toggleAudioWhenStateArrives = false

  constructor(private readonly options: StreamClientOptions) {}

  get canControl() {
    return this.options.session.viewer.can_control
  }

  connect() {
    const { ws_url, token } = this.options.session.viewer
    const socket = new WebSocket(resolveBrowserUrl(ws_url), [
      'screen-stream.v1',
      `token.${token}`,
    ])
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
      protocol_version: SCREEN_STREAM_PROTOCOL_VERSION,
      action,
      pointer_id: pointerId,
      x,
      y,
    })
  }

  sendScroll(x: number, y: number, deltaX: number, deltaY: number) {
    this.sendControl({
      type: 'control.scroll',
      protocol_version: SCREEN_STREAM_PROTOCOL_VERSION,
      x,
      y,
      delta_x: deltaX,
      delta_y: deltaY,
    })
  }

  sendNavigation(action: NavigationAction) {
    this.sendControl({
      type: 'control.navigation',
      protocol_version: SCREEN_STREAM_PROTOCOL_VERSION,
      action,
    })
  }

  requestAudioState() {
    this.sendControl({
      type: 'control.audio.get',
      protocol_version: SCREEN_STREAM_PROTOCOL_VERSION,
    })
  }

  setAudioState(value: { levelPercent?: number; muted?: boolean }) {
    this.sendControl({
      type: 'control.audio.set',
      protocol_version: SCREEN_STREAM_PROTOCOL_VERSION,
      ...(value.levelPercent === undefined
        ? {}
        : { level_percent: value.levelPercent }),
      ...(value.muted === undefined ? {} : { muted: value.muted }),
    })
  }

  toggleAudioMute() {
    if (this.audioMuted === null) {
      this.toggleAudioWhenStateArrives = true
      this.requestAudioState()
      return
    }
    this.setAudioState({ muted: !this.audioMuted })
  }

  requestBrightnessState() {
    this.sendControl({
      type: 'control.brightness.get',
      protocol_version: SCREEN_STREAM_PROTOCOL_VERSION,
    })
  }

  setBrightnessState(levelPercent: number) {
    this.sendControl({
      type: 'control.brightness.set',
      protocol_version: SCREEN_STREAM_PROTOCOL_VERSION,
      level_percent: levelPercent,
    })
  }

  pressPower(action: PowerAction) {
    this.sendControl({
      type: 'control.power',
      protocol_version: SCREEN_STREAM_PROTOCOL_VERSION,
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
      const message = parseJsonMessage(data)
      if (!message) return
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
        if (this.canControl) {
          this.requestAudioState()
          this.requestBrightnessState()
        }
      } else if (isControlStateMessage(message)) {
        if (message.type === 'control.audio.state') {
          this.audioMuted = message.muted
          if (this.toggleAudioWhenStateArrives) {
            this.toggleAudioWhenStateArrives = false
            this.setAudioState({ muted: !message.muted })
          }
        }
        this.options.onControlState(message)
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
        error instanceof Error
          ? error.message
          : 'Unable to decode the device screen.'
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
