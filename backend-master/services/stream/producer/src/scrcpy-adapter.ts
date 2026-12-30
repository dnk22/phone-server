import { EventEmitter } from "node:events";
import {
  SCREEN_STREAM_PROTOCOL_VERSION,
  type ControlMessage,
  type ControlStateMessage,
  type StreamAudioStateMessage,
  type StreamProfile,
} from "@shared/screen-stream";

export type StreamTransport = "adb_usb" | "adb_tcpip" | "adb_overlay";

export type ScrcpyStartInput = {
  transport: StreamTransport;
  adbTarget: string;
  physicalId: string;
  profile: StreamProfile;
};

export type ScrcpyStatus = {
  running: boolean;
  adapter: string;
  codec: "h264" | "h265";
  width: number;
  height: number;
  rotation: 0 | 90 | 180 | 270;
  audioAvailable: boolean;
  audioForwardingEnabled: boolean;
};

export type ScrcpyVideoPacket = {
  type: "configuration" | "data";
  keyframe: boolean;
  pts: bigint;
  data: Uint8Array;
};

export type ScrcpyAudioPacket = {
  type: "configuration" | "data";
  pts: bigint;
  data: Uint8Array;
};

export abstract class ScrcpyAdapter extends EventEmitter {
  abstract start(input: ScrcpyStartInput): Promise<ScrcpyStatus>;
  abstract stop(): Promise<void>;
  abstract getStatus(): ScrcpyStatus;
  abstract control(
    message: ControlMessage,
  ): Promise<ControlStateMessage | void>;
  abstract getAudioForwardingState(): StreamAudioStateMessage;
  abstract setAudioForwarding(
    enabled: boolean,
  ): Promise<StreamAudioStateMessage>;
  abstract requestKeyframe(): Promise<void>;
}

class MockScrcpyAdapter extends ScrcpyAdapter {
  private timer?: NodeJS.Timeout;
  private status: ScrcpyStatus = {
    running: false,
    adapter: "mock-plumbing-only",
    codec: "h264",
    width: 720,
    height: 1280,
    rotation: 0,
    audioAvailable: true,
    audioForwardingEnabled: false,
  };
  private audioLevel = 50;
  private brightnessLevel = 50;

  async start(input: ScrcpyStartInput): Promise<ScrcpyStatus> {
    this.status = {
      ...this.status,
      running: true,
      width: input.profile === "focus" ? 1080 : 720,
      height: input.profile === "focus" ? 1920 : 1280,
    };
    let counter = 0;
    this.timer = setInterval(() => {
      const packet: ScrcpyVideoPacket = {
        type: "data",
        keyframe: counter % 4 === 0,
        pts: BigInt(counter * 250_000),
        data: Buffer.concat([
          Buffer.from(`mock-h264-${counter++}:`),
          Buffer.alloc(128, counter % 255),
        ]),
      };
      this.emit("video", packet);
    }, 250);
    return this.status;
  }

  async stop(): Promise<void> {
    if (this.timer) clearInterval(this.timer);
    this.timer = undefined;
    this.status = {
      ...this.status,
      running: false,
      audioForwardingEnabled: false,
    };
  }

  getStatus(): ScrcpyStatus {
    return this.status;
  }

  async control(message: ControlMessage): Promise<ControlStateMessage | void> {
    this.emit("control", message);
    if (
      message.type === "control.audio.get" ||
      message.type === "control.audio.set"
    ) {
      if (message.type === "control.audio.set") {
        if (message.level_percent !== undefined)
          this.audioLevel = message.level_percent;
        if (message.muted !== undefined)
          this.audioLevel = message.muted ? 0 : Math.max(this.audioLevel, 50);
      }
      return {
        type: "control.audio.state",
        protocol_version: SCREEN_STREAM_PROTOCOL_VERSION,
        level_percent: this.audioLevel,
        muted: this.audioLevel === 0,
      };
    }
    if (
      message.type === "control.brightness.get" ||
      message.type === "control.brightness.set"
    ) {
      if (message.type === "control.brightness.set")
        this.brightnessLevel = message.level_percent;
      return {
        type: "control.brightness.state",
        protocol_version: SCREEN_STREAM_PROTOCOL_VERSION,
        level_percent: this.brightnessLevel,
        mode: "manual",
      };
    }
  }

  getAudioForwardingState(): StreamAudioStateMessage {
    return {
      type: "stream.audio.state",
      protocol_version: SCREEN_STREAM_PROTOCOL_VERSION,
      enabled: this.status.audioForwardingEnabled,
      available: this.status.audioAvailable,
      codec: this.status.audioAvailable ? "opus" : null,
    };
  }

  async setAudioForwarding(
    enabled: boolean,
  ): Promise<StreamAudioStateMessage> {
    this.status = {
      ...this.status,
      audioForwardingEnabled: enabled && this.status.audioAvailable,
    };
    return this.getAudioForwardingState();
  }

  async requestKeyframe(): Promise<void> {}
}

export function createMockScrcpyAdapter(): ScrcpyAdapter {
  return new MockScrcpyAdapter();
}
