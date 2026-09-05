import {
  decodeVideoPacket,
  type EncodedVideoPacket,
} from '@shared/screen-stream'
import { type H264DecoderOptions } from '../types/stream-internal.types'

export class H264WebCodecsDecoder {
  private decoder: VideoDecoder | null = null
  private configuration: Uint8Array | null = null
  private lastTimestamp = -1

  constructor(private readonly options: H264DecoderOptions) {}

  decode(value: ArrayBuffer) {
    const packet = decodeVideoPacket(value)
    if (!packet) {
      this.options.onError('The screen gateway sent an invalid video packet.')
      return
    }
    if (packet.type === 'configuration') {
      this.configure(packet)
      return
    }
    if (!this.decoder || this.decoder.state !== 'configured') return
    if (this.decoder.decodeQueueSize > 2 && !packet.keyframe) return

    const rawTimestamp = Number(packet.pts)
    const timestamp = Math.max(
      Number.isSafeInteger(rawTimestamp) ? rawTimestamp : 0,
      this.lastTimestamp + 1
    )
    this.lastTimestamp = timestamp
    const data =
      packet.keyframe && this.configuration
        ? concatenate(this.configuration, packet.data)
        : packet.data
    this.decoder.decode(
      new EncodedVideoChunk({
        type: packet.keyframe ? 'key' : 'delta',
        timestamp,
        data,
      })
    )
  }

  close() {
    if (this.decoder && this.decoder.state !== 'closed') this.decoder.close()
    this.decoder = null
    this.configuration = null
  }

  private configure(packet: EncodedVideoPacket) {
    if (!('VideoDecoder' in window)) {
      this.options.onError(
        'This browser does not support WebCodecs video decoding.'
      )
      return
    }
    this.configuration = packet.data.slice()
    if (this.decoder && this.decoder.state !== 'closed') this.decoder.close()
    this.decoder = new VideoDecoder({
      output: this.options.onFrame,
      error: (error) => {
        this.options.onError(
          `Unable to decode the device screen: ${error.message}`
        )
      },
    })
    this.decoder.configure({
      codec: findAvcCodec(packet.data),
      optimizeForLatency: true,
    })
  }
}

function findAvcCodec(configuration: Uint8Array): string {
  for (let index = 0; index < configuration.length - 4; index += 1) {
    const startCodeLength =
      configuration[index] === 0 &&
      configuration[index + 1] === 0 &&
      configuration[index + 2] === 1
        ? 3
        : configuration[index] === 0 &&
            configuration[index + 1] === 0 &&
            configuration[index + 2] === 0 &&
            configuration[index + 3] === 1
          ? 4
          : 0
    if (!startCodeLength) continue
    const nalOffset = index + startCodeLength
    if ((configuration[nalOffset] ?? 0) % 32 !== 7) continue
    const profile = configuration.subarray(nalOffset + 1, nalOffset + 4)
    if (profile.length === 3) {
      return `avc1.${[...profile]
        .map((value) => value.toString(16).padStart(2, '0'))
        .join('')}`
    }
  }
  return 'avc1.42e01e'
}

function concatenate(first: Uint8Array, second: Uint8Array) {
  const result = new Uint8Array(first.byteLength + second.byteLength)
  result.set(first)
  result.set(second, first.byteLength)
  return result
}
