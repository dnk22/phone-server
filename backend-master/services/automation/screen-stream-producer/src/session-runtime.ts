import { WebSocket } from "ws";
import {
  SCREEN_STREAM_PROTOCOL_VERSION,
  encodeVideoPacket,
  isControlMessage,
  parseJsonMessage,
  type StreamProfile,
} from "@shared/screen-stream";
import {
  type ScrcpyAdapter,
  type ScrcpyVideoPacket,
  type StreamTransport,
} from "./scrcpy-adapter.js";

export type StartStreamInput = {
  sessionId: string;
  deviceId: string;
  transport: StreamTransport;
  adbTarget: string;
  gatewayUrl: string;
  ingestToken: string;
  profile: StreamProfile;
};

export class SessionRuntime {
  private socket?: WebSocket;
  private closed = false;
  private configurationPacket?: ScrcpyVideoPacket;

  constructor(
    readonly input: StartStreamInput,
    private readonly adapter: ScrcpyAdapter,
    private readonly onClosed: (sessionId: string) => void,
  ) {
    this.adapter.on("video", (packet: ScrcpyVideoPacket) => {
      if (this.socket?.readyState === WebSocket.OPEN) {
        if (packet.type === "configuration") this.configurationPacket = packet;
        if (packet.type === "data" && packet.keyframe && this.configurationPacket) {
          this.socket.send(encodeVideoPacket(this.configurationPacket), { binary: true });
        }
        this.socket.send(encodeVideoPacket(packet), { binary: true });
      }
    });
    this.adapter.on("failure", (error: Error) => {
      console.error("[producer] scrcpy stream failed", {
        session_id: this.input.sessionId,
        error: error.message,
      });
      void this.stop();
    });
  }

  async start(): Promise<Record<string, unknown>> {
    const socket = new WebSocket(this.input.gatewayUrl, {
      headers: { authorization: `Bearer ${this.input.ingestToken}` },
    });
    this.socket = socket;
    await new Promise<void>((resolve, reject) => {
      socket.once("open", resolve);
      socket.once("error", reject);
    });
    try {
      const status = await this.adapter.start({
        transport: this.input.transport,
        adbTarget: this.input.adbTarget,
        profile: this.input.profile,
      });
      socket.send(JSON.stringify({
        type: "stream.init",
        protocol_version: SCREEN_STREAM_PROTOCOL_VERSION,
        session_id: this.input.sessionId,
        codec: status.codec,
        width: status.width,
        height: status.height,
        rotation: status.rotation,
      }));
      socket.on("message", (data, isBinary) => {
        if (isBinary) return;
        const message = parseJsonMessage(data.toString());
        if (message && isControlMessage(message)) void this.adapter.control(message);
        if (message?.type === "stream.keyframe-request") void this.adapter.requestKeyframe();
        if (message?.type === "stream.stop") void this.stop();
      });
      socket.on("close", () => void this.cleanup());
      return { status: "streaming", adapter: status.adapter };
    } catch (error) {
      socket.close(1011, "adapter start failed");
      await this.cleanup();
      throw error;
    }
  }

  status(): Record<string, unknown> {
    return {
      session_id: this.input.sessionId,
      device_id: this.input.deviceId,
      transport: this.input.transport,
      ...this.adapter.getStatus(),
    };
  }

  async stop(): Promise<Record<string, unknown>> {
    if (this.socket?.readyState === WebSocket.OPEN) {
      this.socket.send(JSON.stringify({
        type: "stream.stop",
        protocol_version: SCREEN_STREAM_PROTOCOL_VERSION,
        session_id: this.input.sessionId,
        reason: "producer stop",
      }));
      this.socket.close(1000, "producer stop");
    }
    await this.cleanup();
    return { status: "stopped" };
  }

  private async cleanup(): Promise<void> {
    if (this.closed) return;
    this.closed = true;
    await this.adapter.stop();
    this.onClosed(this.input.sessionId);
  }
}
