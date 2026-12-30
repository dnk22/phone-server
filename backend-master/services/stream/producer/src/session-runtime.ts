import { WebSocket } from "ws";
import {
  SCREEN_STREAM_PROTOCOL_VERSION,
  encodeAudioPacket,
  encodeVideoPacket,
  isControlMessage,
  isStreamAudioCommandMessage,
  parseJsonMessage,
  type ControlMessage,
  type StreamAudioCommandMessage,
  type StreamAudioStateMessage,
  type StreamProfile,
} from "@shared/screen-stream";
import {
  type ScrcpyAudioPacket,
  type ScrcpyAdapter,
  type ScrcpyVideoPacket,
  type StreamTransport,
} from "./scrcpy-adapter.js";

export type StartStreamInput = {
  sessionId: string;
  deviceId: string;
  transport: StreamTransport;
  adbTarget: string;
  physicalId: string;
  gatewayUrl: string;
  ingestToken: string;
  profile: StreamProfile;
};

export class SessionRuntime {
  private socket?: WebSocket;
  private closed = false;
  private startup?: Promise<Record<string, unknown>>;
  private cleaning?: Promise<void>;
  private configurationPacket?: ScrcpyVideoPacket;
  private audioConfigurationPacket?: ScrcpyAudioPacket;
  private settingsControls: ControlMessage[] = [];
  private processingSettingsControls = false;
  private audioCommands: StreamAudioCommandMessage[] = [];
  private processingAudioCommands = false;
  private audioTask?: Promise<void>;

  constructor(
    readonly input: StartStreamInput,
    private readonly adapter: ScrcpyAdapter,
    private readonly onClosed: (sessionId: string) => void,
  ) {
    this.adapter.on("video", (packet: ScrcpyVideoPacket) => {
      if (this.socket?.readyState === WebSocket.OPEN) {
        if (packet.type === "configuration") this.configurationPacket = packet;
        if (
          packet.type === "data" &&
          packet.keyframe &&
          this.configurationPacket
        ) {
          this.socket.send(encodeVideoPacket(this.configurationPacket), {
            binary: true,
          });
        }
        this.socket.send(encodeVideoPacket(packet), { binary: true });
      }
    });
    this.adapter.on("audio", (packet: ScrcpyAudioPacket) => {
      if (packet.type === "configuration") {
        this.audioConfigurationPacket = packet;
      }
      if (
        this.adapter.getAudioForwardingState().enabled &&
        this.socket?.readyState === WebSocket.OPEN
      ) {
        this.socket.send(encodeAudioPacket(packet), { binary: true });
      }
    });
    this.adapter.on("audio-state", (state: StreamAudioStateMessage) => {
      if (this.socket?.readyState === WebSocket.OPEN) {
        this.socket.send(JSON.stringify(state));
      }
    });
    this.adapter.on("failure", (error: Error) => {
      console.error("[producer] scrcpy stream failed", {
        session_id: this.input.sessionId,
        error: error.message,
      });
      void this.stop().catch(() => console.error("[producer] session cleanup unconfirmed"));
    });
  }

  async start(): Promise<Record<string, unknown>> {
    this.startup = this.startCapture();
    try {
      return await this.startup;
    } catch (error) {
      this.socket?.close(1011, "adapter start failed");
      await this.cleanup();
      throw error;
    }
  }

  private async startCapture(): Promise<Record<string, unknown>> {
    const socket = new WebSocket(this.input.gatewayUrl, {
      headers: { authorization: `Bearer ${this.input.ingestToken}` },
    });
    this.socket = socket;
    await new Promise<void>((resolve, reject) => {
      socket.once("open", resolve);
      socket.once("error", reject);
    });
    {
      const status = await this.adapter.start({
        transport: this.input.transport,
        adbTarget: this.input.adbTarget,
        physicalId: this.input.physicalId,
        profile: this.input.profile,
      });
      if (this.closed || socket.readyState !== WebSocket.OPEN) throw new Error("stream closed during start");
      socket.send(
        JSON.stringify({
          type: "stream.init",
          protocol_version: SCREEN_STREAM_PROTOCOL_VERSION,
          session_id: this.input.sessionId,
          codec: status.codec,
          width: status.width,
          height: status.height,
          rotation: status.rotation,
          audio: {
            enabled: false,
            available: status.audioAvailable,
            codec: status.audioAvailable ? "opus" : null,
          },
        }),
      );
      socket.on("message", (data, isBinary) => {
        if (isBinary) return;
        const message = parseJsonMessage(data.toString());
        if (message && isControlMessage(message)) this.dispatchControl(message);
        if (message && isStreamAudioCommandMessage(message)) {
          this.dispatchAudioCommand(message);
        }
        if (message?.type === "stream.keyframe-request")
          void this.adapter.requestKeyframe();
        if (message?.type === "stream.stop") void this.stop();
      });
      socket.on("close", () => void this.cleanup().catch(() => console.error("[producer] session cleanup unconfirmed")));
      return { status: "streaming", adapter: status.adapter };
    }
  }

  private dispatchAudioCommand(message: StreamAudioCommandMessage): void {
    if (message.type === "stream.audio.set") {
      this.audioCommands = this.audioCommands.filter(
        (pending) => pending.type !== "stream.audio.set",
      );
    }
    this.audioCommands.push(message);
    if (!this.closed && !this.processingAudioCommands) this.audioTask = this.processAudioCommands();
  }

  private async processAudioCommands(): Promise<void> {
    this.processingAudioCommands = true;
    try {
      while (!this.closed && this.audioCommands.length > 0) {
        const message = this.audioCommands.shift();
        if (message) await this.handleAudioCommand(message);
      }
    } finally {
      this.processingAudioCommands = false;
    }
  }

  private async handleAudioCommand(
    message: StreamAudioCommandMessage,
  ): Promise<void> {
    if (
      message.type === "stream.audio.set" &&
      message.enabled &&
      !this.adapter.getAudioForwardingState().enabled
    ) {
      this.audioConfigurationPacket = undefined;
    }
    const state =
      message.type === "stream.audio.set"
        ? await this.adapter.setAudioForwarding(message.enabled)
        : this.adapter.getAudioForwardingState();
    if (this.socket?.readyState !== WebSocket.OPEN) return;
    this.socket.send(JSON.stringify(state));
    if (!state.enabled) this.audioConfigurationPacket = undefined;
    if (state.enabled && this.audioConfigurationPacket) {
      this.socket.send(encodeAudioPacket(this.audioConfigurationPacket), {
        binary: true,
      });
    }
  }

  private dispatchControl(message: ControlMessage): void {
    if (!isSettingsControl(message)) {
      void this.handleControl(message);
      return;
    }

    if (message.type.endsWith(".set")) {
      this.settingsControls = this.settingsControls.filter(
        (pending) => pending.type !== message.type,
      );
    }
    this.settingsControls.push(message);
    if (!this.processingSettingsControls) void this.processSettingsControls();
  }

  private async processSettingsControls(): Promise<void> {
    this.processingSettingsControls = true;
    try {
      while (this.settingsControls.length > 0) {
        const message = this.settingsControls.shift();
        if (message) await this.handleControl(message);
      }
    } finally {
      this.processingSettingsControls = false;
    }
  }

  private async handleControl(message: ControlMessage): Promise<void> {
    try {
      const response = await this.adapter.control(message);
      if (response && this.socket?.readyState === WebSocket.OPEN) {
        this.socket.send(JSON.stringify(response));
      }
    } catch (error) {
      console.error("[producer] device control failed", {
        session_id: this.input.sessionId,
        action: message.type,
        error: error instanceof Error ? error.message : "unknown error",
      });
      if (this.socket?.readyState === WebSocket.OPEN) {
        this.socket.send(
          JSON.stringify({
            type: "control.error",
            protocol_version: SCREEN_STREAM_PROTOCOL_VERSION,
            action: message.type,
            message: "The device control could not be applied.",
          }),
        );
      }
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
    this.closed = true;
    if (this.socket?.readyState === WebSocket.OPEN) {
      this.socket.send(
        JSON.stringify({
          type: "stream.stop",
          protocol_version: SCREEN_STREAM_PROTOCOL_VERSION,
          session_id: this.input.sessionId,
          reason: "producer stop",
        }),
      );
      this.socket.close(1000, "producer stop");
    }
    if (this.socket?.readyState === WebSocket.CONNECTING) this.socket.close();
    await this.startup?.catch(() => undefined);
    await this.cleanup();
    return { status: "stopped" };
  }

  private async cleanup(): Promise<void> {
    this.closed = true;
    if (!this.cleaning) {
      this.audioCommands = [];
      this.cleaning = (async () => {
        await this.audioTask?.catch(() => undefined);
        await this.adapter.stop();
        this.onClosed(this.input.sessionId);
      })();
    }
    await this.cleaning;
  }
}

function isSettingsControl(message: ControlMessage): boolean {
  return (
    message.type.startsWith("control.audio.") ||
    message.type.startsWith("control.brightness.")
  );
}
