import { EventEmitter } from "node:events";
import type { ControlMessage, StreamProfile } from "@shared/screen-stream";

export type StreamTransport = "adb_usb" | "adb_tcpip";

export type ScrcpyStartInput = {
  transport: StreamTransport;
  adbTarget: string;
  profile: StreamProfile;
};

export type ScrcpyStatus = {
  running: boolean;
  adapter: string;
  codec: "h264" | "h265";
  width: number;
  height: number;
  rotation: 0 | 90 | 180 | 270;
};

export type ScrcpyVideoPacket = {
  type: "configuration" | "data";
  keyframe: boolean;
  pts: bigint;
  data: Uint8Array;
};

export abstract class ScrcpyAdapter extends EventEmitter {
  abstract start(input: ScrcpyStartInput): Promise<ScrcpyStatus>;
  abstract stop(): Promise<void>;
  abstract getStatus(): ScrcpyStatus;
  abstract control(message: ControlMessage): Promise<void>;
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
  };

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
    this.status = { ...this.status, running: false };
  }

  getStatus(): ScrcpyStatus {
    return this.status;
  }

  async control(message: ControlMessage): Promise<void> {
    this.emit("control", message);
  }

  async requestKeyframe(): Promise<void> {}
}

export function createMockScrcpyAdapter(): ScrcpyAdapter {
  return new MockScrcpyAdapter();
}
