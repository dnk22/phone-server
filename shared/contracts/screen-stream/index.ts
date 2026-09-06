export const SCREEN_STREAM_PROTOCOL_VERSION = 1 as const;

export type StreamProfile = "preview" | "focus";
export type StreamStatus =
  | "starting"
  | "streaming"
  | "stopping"
  | "stopped"
  | "error";

export type StreamAudioCodec = "opus";

export type StreamAudioMetadata = {
  enabled: boolean;
  available: boolean;
  codec: StreamAudioCodec | null;
};

export type StreamInitMessage = {
  type: "stream.init";
  protocol_version: typeof SCREEN_STREAM_PROTOCOL_VERSION;
  session_id: string;
  codec: "h264" | "h265";
  width: number;
  height: number;
  rotation: 0 | 90 | 180 | 270;
  audio: StreamAudioMetadata;
};

export type StreamReadyMessage = {
  type: "stream.ready";
  protocol_version: typeof SCREEN_STREAM_PROTOCOL_VERSION;
  session_id: string;
};

export type StreamStatusMessage = {
  type: "stream.status";
  protocol_version: typeof SCREEN_STREAM_PROTOCOL_VERSION;
  session_id: string;
  status: StreamStatus;
};

export type StreamErrorMessage = {
  type: "stream.error";
  protocol_version: typeof SCREEN_STREAM_PROTOCOL_VERSION;
  session_id: string;
  code: string;
  message: string;
};

export type StreamStopMessage = {
  type: "stream.stop";
  protocol_version: typeof SCREEN_STREAM_PROTOCOL_VERSION;
  session_id: string;
  reason?: string;
};

export type StreamKeyframeRequestMessage = {
  type: "stream.keyframe-request";
  protocol_version: typeof SCREEN_STREAM_PROTOCOL_VERSION;
  session_id: string;
};

export type StreamAudioGetMessage = {
  type: "stream.audio.get";
  protocol_version: typeof SCREEN_STREAM_PROTOCOL_VERSION;
};

export type StreamAudioSetMessage = {
  type: "stream.audio.set";
  protocol_version: typeof SCREEN_STREAM_PROTOCOL_VERSION;
  enabled: boolean;
};

export type StreamAudioStateMessage = StreamAudioMetadata & {
  type: "stream.audio.state";
  protocol_version: typeof SCREEN_STREAM_PROTOCOL_VERSION;
};

export type ControlTouchMessage = {
  type: "control.touch";
  protocol_version: typeof SCREEN_STREAM_PROTOCOL_VERSION;
  action: "down" | "move" | "up";
  pointer_id: number;
  x: number;
  y: number;
};

export type ControlKeyMessage = {
  type: "control.key";
  protocol_version: typeof SCREEN_STREAM_PROTOCOL_VERSION;
  action: "down" | "up";
  key_code: number;
};

export type ControlScrollMessage = {
  type: "control.scroll";
  protocol_version: typeof SCREEN_STREAM_PROTOCOL_VERSION;
  x: number;
  y: number;
  delta_x: number;
  delta_y: number;
};

export type ControlNavigationMessage = {
  type: "control.navigation";
  protocol_version: typeof SCREEN_STREAM_PROTOCOL_VERSION;
  action: "back" | "home" | "recent";
};

export type ControlAudioGetMessage = {
  type: "control.audio.get";
  protocol_version: typeof SCREEN_STREAM_PROTOCOL_VERSION;
};

export type ControlAudioSetMessage = {
  type: "control.audio.set";
  protocol_version: typeof SCREEN_STREAM_PROTOCOL_VERSION;
  level_percent?: number;
  muted?: boolean;
};

export type ControlAudioStateMessage = {
  type: "control.audio.state";
  protocol_version: typeof SCREEN_STREAM_PROTOCOL_VERSION;
  level_percent: number;
  muted: boolean;
};

export type ControlBrightnessGetMessage = {
  type: "control.brightness.get";
  protocol_version: typeof SCREEN_STREAM_PROTOCOL_VERSION;
};

export type ControlBrightnessSetMessage = {
  type: "control.brightness.set";
  protocol_version: typeof SCREEN_STREAM_PROTOCOL_VERSION;
  level_percent: number;
};

export type ControlBrightnessStateMessage = {
  type: "control.brightness.state";
  protocol_version: typeof SCREEN_STREAM_PROTOCOL_VERSION;
  level_percent: number;
  mode: "automatic" | "manual";
};

export type ControlPowerMessage = {
  type: "control.power";
  protocol_version: typeof SCREEN_STREAM_PROTOCOL_VERSION;
  action: "press" | "long_press";
};

export type ControlErrorMessage = {
  type: "control.error";
  protocol_version: typeof SCREEN_STREAM_PROTOCOL_VERSION;
  action: string;
  message: string;
};

export type AgentMessage =
  | StreamInitMessage
  | StreamReadyMessage
  | StreamStatusMessage
  | StreamErrorMessage
  | StreamStopMessage
  | StreamKeyframeRequestMessage
  | StreamAudioStateMessage
  | ControlAudioStateMessage
  | ControlBrightnessStateMessage
  | ControlErrorMessage;

export type ControlMessage =
  | ControlTouchMessage
  | ControlKeyMessage
  | ControlScrollMessage
  | ControlNavigationMessage
  | ControlAudioGetMessage
  | ControlAudioSetMessage
  | ControlBrightnessGetMessage
  | ControlBrightnessSetMessage
  | ControlPowerMessage;

export type StreamAudioCommandMessage =
  | StreamAudioGetMessage
  | StreamAudioSetMessage;

export type ControlStateMessage =
  | ControlAudioStateMessage
  | ControlBrightnessStateMessage
  | ControlErrorMessage;

export type GatewayMessage =
  | AgentMessage
  | ControlMessage
  | StreamAudioCommandMessage;

export function parseJsonMessage(value: string): GatewayMessage | null {
  try {
    const candidate = JSON.parse(value) as Record<string, unknown>;
    if (
      typeof candidate.type !== "string" ||
      candidate.protocol_version !== SCREEN_STREAM_PROTOCOL_VERSION
    ) {
      return null;
    }
    return isValidMessage(candidate) ? (candidate as GatewayMessage) : null;
  } catch {
    return null;
  }
}

export function isControlMessage(
  message: GatewayMessage,
): message is ControlMessage {
  return [
    "control.touch",
    "control.key",
    "control.scroll",
    "control.navigation",
    "control.audio.get",
    "control.audio.set",
    "control.brightness.get",
    "control.brightness.set",
    "control.power",
  ].includes(message.type);
}

export function isControlStateMessage(
  message: GatewayMessage,
): message is ControlStateMessage {
  return [
    "control.audio.state",
    "control.brightness.state",
    "control.error",
  ].includes(message.type);
}

export function isStreamAudioCommandMessage(
  message: GatewayMessage,
): message is StreamAudioCommandMessage {
  return ["stream.audio.get", "stream.audio.set"].includes(message.type);
}

function isValidMessage(message: Record<string, unknown>): boolean {
  switch (message.type) {
    case "stream.init":
      return isStreamAudioMetadata(message.audio);
    case "stream.audio.get":
      return true;
    case "stream.audio.set":
      return typeof message.enabled === "boolean";
    case "stream.audio.state":
      return isStreamAudioMetadata(message);
    case "control.audio.get":
    case "control.brightness.get":
      return true;
    case "control.audio.set":
      return (
        (message.level_percent === undefined ||
          isPercent(message.level_percent)) &&
        (message.muted === undefined || typeof message.muted === "boolean") &&
        (message.level_percent !== undefined || message.muted !== undefined)
      );
    case "control.audio.state":
      return (
        isPercent(message.level_percent) && typeof message.muted === "boolean"
      );
    case "control.brightness.set":
      return isPercent(message.level_percent);
    case "control.brightness.state":
      return (
        isPercent(message.level_percent) &&
        ["automatic", "manual"].includes(String(message.mode))
      );
    case "control.power":
      return ["press", "long_press"].includes(String(message.action));
    case "control.error":
      return (
        typeof message.action === "string" &&
        typeof message.message === "string"
      );
    default:
      return true;
  }
}

function isPercent(value: unknown): value is number {
  return (
    typeof value === "number" &&
    Number.isFinite(value) &&
    value >= 0 &&
    value <= 100
  );
}

function isStreamAudioMetadata(value: unknown): value is StreamAudioMetadata {
  if (!value || typeof value !== "object") return false;
  const audio = value as Record<string, unknown>;
  return (
    typeof audio.enabled === "boolean" &&
    typeof audio.available === "boolean" &&
    (!audio.enabled || audio.available) &&
    (audio.available ? audio.codec === "opus" : audio.codec === null)
  );
}

export const MEDIA_PACKET_HEADER_SIZE = 13;
export const VIDEO_PACKET_HEADER_SIZE = MEDIA_PACKET_HEADER_SIZE;
const MEDIA_PACKET_MAGIC = [0x50, 0x53, 0x53, 0x31] as const;
const MEDIA_PACKET_CONFIGURATION = 1;
const MEDIA_PACKET_KEYFRAME = 2;
const MEDIA_PACKET_AUDIO = 128;

export type EncodedVideoPacket = {
  type: "configuration" | "data";
  keyframe: boolean;
  pts: bigint;
  data: Uint8Array;
};

export type EncodedAudioPacket = {
  type: "configuration" | "data";
  pts: bigint;
  data: Uint8Array;
};

export type EncodedMediaPacket =
  | ({ media_type: "video" } & EncodedVideoPacket)
  | ({ media_type: "audio" } & EncodedAudioPacket);

export function encodeVideoPacket(packet: EncodedVideoPacket): Uint8Array {
  return encodeMediaPacket({ media_type: "video", ...packet });
}

export function encodeAudioPacket(packet: EncodedAudioPacket): Uint8Array {
  return encodeMediaPacket({ media_type: "audio", ...packet });
}

export function decodeVideoPacket(
  value: ArrayBuffer,
): EncodedVideoPacket | null {
  const packet = decodeMediaPacket(value);
  if (!packet || packet.media_type !== "video") return null;
  return {
    type: packet.type,
    keyframe: packet.keyframe,
    pts: packet.pts,
    data: packet.data,
  };
}

export function decodeMediaPacket(
  value: ArrayBuffer,
): EncodedMediaPacket | null {
  if (value.byteLength < MEDIA_PACKET_HEADER_SIZE) return null;
  const bytes = new Uint8Array(value);
  if (MEDIA_PACKET_MAGIC.some((byte, index) => bytes[index] !== byte))
    return null;
  const flags = bytes[4] ?? 0;
  const type = flags & MEDIA_PACKET_CONFIGURATION ? "configuration" : "data";
  const pts = new DataView(value).getBigInt64(5, false);
  const data = bytes.subarray(MEDIA_PACKET_HEADER_SIZE);
  if (flags & MEDIA_PACKET_AUDIO) {
    return { media_type: "audio", type, pts, data };
  }
  return {
    media_type: "video",
    type,
    keyframe: Boolean(flags & MEDIA_PACKET_KEYFRAME),
    pts,
    data,
  };
}

function encodeMediaPacket(packet: EncodedMediaPacket): Uint8Array {
  const result = new Uint8Array(
    MEDIA_PACKET_HEADER_SIZE + packet.data.byteLength,
  );
  result.set(MEDIA_PACKET_MAGIC, 0);
  result[4] =
    (packet.type === "configuration" ? MEDIA_PACKET_CONFIGURATION : 0) |
    (packet.media_type === "video" && packet.keyframe
      ? MEDIA_PACKET_KEYFRAME
      : 0) |
    (packet.media_type === "audio" ? MEDIA_PACKET_AUDIO : 0);
  new DataView(result.buffer).setBigInt64(5, packet.pts, false);
  result.set(packet.data, MEDIA_PACKET_HEADER_SIZE);
  return result;
}

// stream.init precedes binary media packets. The gateway relays each packet
// unchanged and never inspects, base64-encodes, or transcodes the payload.
