export const SCREEN_STREAM_PROTOCOL_VERSION = 1 as const;

export type StreamProfile = "preview" | "focus";
export type StreamStatus = "starting" | "streaming" | "stopping" | "stopped" | "error";

export type StreamInitMessage = {
  type: "stream.init";
  protocol_version: typeof SCREEN_STREAM_PROTOCOL_VERSION;
  session_id: string;
  codec: "h264" | "h265";
  width: number;
  height: number;
  rotation: 0 | 90 | 180 | 270;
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

export type AgentMessage =
  | StreamInitMessage
  | StreamReadyMessage
  | StreamStatusMessage
  | StreamErrorMessage
  | StreamStopMessage
  | StreamKeyframeRequestMessage;

export type ControlMessage =
  | ControlTouchMessage
  | ControlKeyMessage
  | ControlScrollMessage
  | ControlNavigationMessage;

export type GatewayMessage = AgentMessage | ControlMessage;

export function parseJsonMessage(value: string): GatewayMessage | null {
  try {
    const candidate = JSON.parse(value) as Record<string, unknown>;
    if (
      typeof candidate.type !== "string" ||
      candidate.protocol_version !== SCREEN_STREAM_PROTOCOL_VERSION
    ) {
      return null;
    }
    return candidate as GatewayMessage;
  } catch {
    return null;
  }
}

export function isControlMessage(message: GatewayMessage): message is ControlMessage {
  return message.type.startsWith("control.");
}

export const VIDEO_PACKET_HEADER_SIZE = 13;
const VIDEO_PACKET_MAGIC = [0x50, 0x53, 0x53, 0x31] as const;
const VIDEO_PACKET_CONFIGURATION = 1;
const VIDEO_PACKET_KEYFRAME = 2;

export type EncodedVideoPacket = {
  type: "configuration" | "data";
  keyframe: boolean;
  pts: bigint;
  data: Uint8Array;
};

export function encodeVideoPacket(packet: EncodedVideoPacket): Uint8Array {
  const result = new Uint8Array(VIDEO_PACKET_HEADER_SIZE + packet.data.byteLength);
  result.set(VIDEO_PACKET_MAGIC, 0);
  result[4] = (packet.type === "configuration" ? VIDEO_PACKET_CONFIGURATION : 0)
    | (packet.keyframe ? VIDEO_PACKET_KEYFRAME : 0);
  new DataView(result.buffer).setBigInt64(5, packet.pts, false);
  result.set(packet.data, VIDEO_PACKET_HEADER_SIZE);
  return result;
}

export function decodeVideoPacket(value: ArrayBuffer): EncodedVideoPacket | null {
  if (value.byteLength < VIDEO_PACKET_HEADER_SIZE) return null;
  const bytes = new Uint8Array(value);
  if (VIDEO_PACKET_MAGIC.some((byte, index) => bytes[index] !== byte)) return null;
  const flags = bytes[4] ?? 0;
  return {
    type: flags & VIDEO_PACKET_CONFIGURATION ? "configuration" : "data",
    keyframe: Boolean(flags & VIDEO_PACKET_KEYFRAME),
    pts: new DataView(value).getBigInt64(5, false),
    data: bytes.subarray(VIDEO_PACKET_HEADER_SIZE),
  };
}

// stream.init precedes binary video packets. The gateway relays each packet
// unchanged and never inspects, base64-encodes, or transcodes the payload.
