# Screen Stream Protocol v1

This source folder owns the protocol shared by the Node Stream Gateway and the
Master screen-stream producer. It is not an npm package and has no independent install, build,
runtime, or generated output. Consumers import it through
`@shared/screen-stream`; their own typecheck and production bundle include the
source directly.

JSON text frames carry lifecycle, metadata, keyframe requests, and normalized
control input. Binary WebSocket frames carry one encoded media packet and are
never base64 encoded. Each binary frame starts with the `PSS1` header, packet
flags, and a signed 64-bit presentation timestamp. Video keeps the existing
Annex B payload and flag values. Bit 7 marks an Opus audio packet while audio
forwarding is enabled.

The producer sends `stream.init` before binary packets and repeats codec
configuration before each keyframe. Touch and scroll coordinates use normalized
values from `0` to `1`, independent of viewer DOM dimensions.

Audio forwarding is session-scoped, defaults to off, and uses
`stream.audio.get`, `stream.audio.set`, and producer-authoritative
`stream.audio.state` messages. It is separate from Android media-volume
controls under `control.audio.*`.

Ingest authentication uses an `Authorization: Bearer` header. Browser viewers
send `screen-stream.v1` and `token.<viewer token>` WebSocket subprotocol values,
keeping credentials out of tokenized URLs and access logs.
