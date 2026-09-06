import { type EncodedAudioPacket } from '@shared/screen-stream'
import { type OpusAudioPlayerOptions } from '../types/stream-internal.types'

const OPUS_CONFIG: AudioDecoderConfig = {
  codec: 'opus',
  sampleRate: 48_000,
  numberOfChannels: 2,
}
const PLAYBACK_BUFFER_SECONDS = 0.08
const MAX_TIMELINE_DRIFT_SECONDS = 0.5

export class OpusAudioPlayer {
  private context: AudioContext | null = null
  private decoder: AudioDecoder | null = null
  private sources = new Set<AudioBufferSourceNode>()
  private pendingPackets: EncodedAudioPacket[] = []
  private configuration: Uint8Array | null = null
  private basePtsMicroseconds: number | null = null
  private baseContextTime = 0
  private closed = false

  constructor(private readonly options: OpusAudioPlayerOptions) {}

  async prepare(): Promise<void> {
    if (
      typeof AudioDecoder === 'undefined' ||
      typeof AudioContext === 'undefined'
    ) {
      throw new Error('This browser does not support Opus audio decoding.')
    }
    const support = await AudioDecoder.isConfigSupported(OPUS_CONFIG)
    if (!support.supported) {
      throw new Error('This browser cannot decode the device Opus stream.')
    }

    this.context ??= new AudioContext({ latencyHint: 'interactive' })
    await this.context.resume()
    if (this.context.state !== 'running') {
      throw new Error('Browser audio playback is blocked.')
    }
    const pendingPackets = this.pendingPackets
    this.pendingPackets = []
    for (const packet of pendingPackets) this.decode(packet)
  }

  decode(packet: EncodedAudioPacket): void {
    if (this.closed) return
    if (!this.context) {
      this.pendingPackets.push({ ...packet, data: packet.data.slice() })
      if (this.pendingPackets.length > 32) this.pendingPackets.shift()
      return
    }
    if (packet.type === 'configuration') {
      this.configureDecoder(packet.data)
      return
    }

    this.decoder ??= this.createDecoder()
    try {
      this.decoder.decode(
        new EncodedAudioChunk({
          type: 'key',
          timestamp: Number(packet.pts),
          data: packet.data,
        })
      )
    } catch (error) {
      this.reportError(error)
    }
  }

  close(): void {
    if (this.closed) return
    this.closed = true
    this.decoder?.close()
    this.decoder = null
    for (const source of this.sources) source.stop()
    this.sources.clear()
    this.pendingPackets = []
    this.configuration = null
    const context = this.context
    this.context = null
    if (context) void context.close()
  }

  private configureDecoder(description: Uint8Array): void {
    if (this.configuration && equalBytes(this.configuration, description))
      return
    this.configuration = description.slice()
    this.decoder?.close()
    this.decoder = this.createDecoder(
      new Uint8Array(description).buffer as ArrayBuffer
    )
  }

  private createDecoder(description?: ArrayBuffer): AudioDecoder {
    const decoder = new AudioDecoder({
      output: (audioData) => this.schedule(audioData),
      error: (error) => this.reportError(error),
    })
    decoder.configure({
      ...OPUS_CONFIG,
      ...(description ? { description } : {}),
    })
    return decoder
  }

  private schedule(audioData: AudioData): void {
    const context = this.context
    if (!context || context.state !== 'running' || this.closed) {
      audioData.close()
      return
    }

    try {
      const buffer = context.createBuffer(
        audioData.numberOfChannels,
        audioData.numberOfFrames,
        audioData.sampleRate
      )
      for (
        let channel = 0;
        channel < audioData.numberOfChannels;
        channel += 1
      ) {
        audioData.copyTo(buffer.getChannelData(channel), {
          planeIndex: channel,
          format: 'f32-planar',
        })
      }

      const now = context.currentTime
      const pts = audioData.timestamp
      if (this.basePtsMicroseconds === null) {
        this.resetTimeline(pts, now)
      }
      let startAt =
        this.baseContextTime +
        (pts - (this.basePtsMicroseconds ?? pts)) / 1_000_000
      if (
        startAt < now - MAX_TIMELINE_DRIFT_SECONDS ||
        startAt > now + MAX_TIMELINE_DRIFT_SECONDS
      ) {
        this.resetTimeline(pts, now)
        startAt = this.baseContextTime
      }

      const source = context.createBufferSource()
      source.buffer = buffer
      source.connect(context.destination)
      this.sources.add(source)
      source.onended = () => this.sources.delete(source)
      source.start(Math.max(startAt, now + 0.005))
    } finally {
      audioData.close()
    }
  }

  private resetTimeline(ptsMicroseconds: number, contextTime: number): void {
    this.basePtsMicroseconds = ptsMicroseconds
    this.baseContextTime = contextTime + PLAYBACK_BUFFER_SECONDS
  }

  private reportError(error: unknown): void {
    this.options.onError(
      error instanceof Error ? error.message : 'Device audio playback failed.'
    )
  }
}

function equalBytes(left: Uint8Array, right: Uint8Array): boolean {
  if (left.byteLength !== right.byteLength) return false
  return left.every((value, index) => value === right[index])
}
