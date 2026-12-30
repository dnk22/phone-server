import { access, readFile } from "node:fs/promises";
import { AdbServerClient } from "@yume-chan/adb";
import { AdbServerNodeTcpConnector } from "@yume-chan/adb-server-node-tcp";
import { AdbScrcpyClient, AdbScrcpyOptionsLatest } from "@yume-chan/adb-scrcpy";
import {
  AndroidKeyCode,
  AndroidKeyEventAction,
  AndroidKeyEventMeta,
  AndroidMotionEventAction,
  AndroidMotionEventButton,
  DefaultServerPath,
  ScrcpyVideoCodecId,
  type AndroidKeyCode as AndroidKeyCodeValue,
} from "@yume-chan/scrcpy";
import {
  ReadableStream,
  type ReadableStreamDefaultReader,
} from "@yume-chan/stream-extra";
import {
  SCREEN_STREAM_PROTOCOL_VERSION,
  type ControlAudioStateMessage,
  type ControlBrightnessStateMessage,
  type ControlMessage,
  type ControlStateMessage,
  type StreamAudioStateMessage,
} from "@shared/screen-stream";
import {
  ScrcpyAdapter,
  type ScrcpyAudioPacket,
  type ScrcpyStartInput,
  type ScrcpyStatus,
  type ScrcpyVideoPacket,
} from "./scrcpy-adapter.js";

const SERVER_VERSION = process.env.SCRCPY_SERVER_VERSION ?? "3.3.4";
const SERVER_PATHS = [
  process.env.SCRCPY_SERVER_PATH,
  "/opt/homebrew/opt/scrcpy/share/scrcpy/scrcpy-server",
  "/opt/homebrew/share/scrcpy/scrcpy-server",
  "/usr/local/share/scrcpy/scrcpy-server",
].filter((value): value is string => Boolean(value));

const profileOptions = {
  preview: { maxSize: 720, maxFps: 15, videoBitRate: 2_000_000 },
  focus: { maxSize: 1080, maxFps: 30, videoBitRate: 6_000_000 },
} as const;

export class RealScrcpyAdapter extends ScrcpyAdapter {
  private client?: AdbScrcpyClient<AdbScrcpyOptionsLatest<true>>;
  private audioClient?: AdbScrcpyClient<AdbScrcpyOptionsLatest<false>>;
  private adbServer?: AdbServerClient;
  private adb?: Awaited<ReturnType<AdbServerClient["createAdb"]>>;
  private audioAdb?: Awaited<ReturnType<AdbServerClient["createAdb"]>>;
  private videoReader?: ReadableStreamDefaultReader<
    import("@yume-chan/scrcpy").ScrcpyMediaStreamPacket
  >;
  private audioReader?: ReadableStreamDefaultReader<
    import("@yume-chan/scrcpy").ScrcpyMediaStreamPacket
  >;
  private videoReadTask?: Promise<void>;
  private audioReadTask?: Promise<void>;
  private adbTarget?: string;
  private physicalId?: string;
  private serverUploadReadyAt = 0;
  private status: ScrcpyStatus = {
    running: false,
    adapter: `scrcpy-${SERVER_VERSION}`,
    codec: "h264",
    width: 0,
    height: 0,
    rotation: 0,
    audioAvailable: false,
    audioForwardingEnabled: false,
  };

  async start(input: ScrcpyStartInput): Promise<ScrcpyStatus> {
    this.adbTarget = input.adbTarget;
    this.physicalId = input.physicalId;
    const serverPath = await findServerPath();
    const connector = new AdbServerNodeTcpConnector({
      host: process.env.ADB_SERVER_HOST ?? "127.0.0.1",
      port: Number(process.env.ADB_SERVER_PORT ?? 5037),
    });
    const server = new AdbServerClient(connector);
    this.adbServer = server;
    this.adb = await server.createAdb({ serial: input.adbTarget });
    await this.verifyIdentity(this.adb);
    const sdkLevel = Number.parseInt(
      (await this.shell("getprop", "ro.build.version.sdk")).trim(),
      10,
    );

    const serverBytes = await readFile(serverPath);
    await AdbScrcpyClient.pushServer(
      this.adb,
      ReadableStream.from([new Uint8Array(serverBytes)]),
    );

    const options = new AdbScrcpyOptionsLatest(
      {
        ...profileOptions[input.profile],
        audio: false,
        control: true,
        video: true,
        videoCodec: "h264",
        sendCodecMeta: true,
        sendDeviceMeta: true,
        sendFrameMeta: true,
        tunnelForward: true,
        logLevel: "info",
        scid: createScrcpyId(),
      },
      { version: SERVER_VERSION },
    );
    this.client = await AdbScrcpyClient.start(
      this.adb,
      DefaultServerPath,
      options,
    );
    this.serverUploadReadyAt = Date.now() + 300;
    const video = await this.client.videoStream;
    if (!video || video.metadata.codec !== ScrcpyVideoCodecId.H264) {
      throw new Error("scrcpy did not provide an H.264 video stream");
    }

    this.status = {
      running: true,
      adapter: `scrcpy-${SERVER_VERSION}`,
      codec: "h264",
      width: video.metadata.width ?? profileOptions[input.profile].maxSize,
      height: video.metadata.height ?? profileOptions[input.profile].maxSize,
      rotation: 0,
      audioAvailable: Number.isFinite(sdkLevel) && sdkLevel >= 30,
      audioForwardingEnabled: false,
    };
    video.sizeChanged((size) => {
      this.status = { ...this.status, ...size };
    });
    this.videoReader = video.stream.getReader();
    this.videoReadTask = this.readVideo();
    return this.status;
  }

  async stop(): Promise<void> {
    this.status = {
      ...this.status,
      running: false,
      audioForwardingEnabled: false,
    };
    await this.stopAudioForwarding();
    await this.videoReader?.cancel().catch(() => undefined);
    this.videoReader = undefined;
    await this.client?.close().catch(() => undefined);
    this.client = undefined;
    await this.adb?.close().catch(() => undefined);
    this.adb = undefined;
    this.adbServer = undefined;
    this.adbTarget = undefined;
    this.physicalId = undefined;
    this.serverUploadReadyAt = 0;
    await this.videoReadTask?.catch(() => undefined);
    this.videoReadTask = undefined;
  }

  getStatus(): ScrcpyStatus {
    return this.status;
  }

  async control(message: ControlMessage): Promise<ControlStateMessage | void> {
    const controller = this.client?.controller;
    if (!controller || !this.status.running) return;
    const width = this.status.width;
    const height = this.status.height;

    switch (message.type) {
      case "control.touch":
        await controller.injectTouch({
          action: touchAction(message.action),
          pointerId: BigInt(message.pointer_id),
          pointerX: Math.round(clamp(message.x, 0, 1) * width),
          pointerY: Math.round(clamp(message.y, 0, 1) * height),
          videoWidth: width,
          videoHeight: height,
          pressure: message.action === "up" ? 0 : 1,
          actionButton: AndroidMotionEventButton.Primary,
          buttons:
            message.action === "up"
              ? AndroidMotionEventButton.None
              : AndroidMotionEventButton.Primary,
        });
        return;
      case "control.scroll":
        await controller.injectScroll({
          pointerX: Math.round(clamp(message.x, 0, 1) * width),
          pointerY: Math.round(clamp(message.y, 0, 1) * height),
          videoWidth: width,
          videoHeight: height,
          scrollX: clamp(message.delta_x, -1, 1),
          scrollY: clamp(message.delta_y, -1, 1),
          buttons: AndroidMotionEventButton.None,
        });
        return;
      case "control.key":
        await controller.injectKeyCode({
          action:
            message.action === "down"
              ? AndroidKeyEventAction.Down
              : AndroidKeyEventAction.Up,
          keyCode: message.key_code as AndroidKeyCodeValue,
          repeat: 0,
          metaState: AndroidKeyEventMeta.None,
        });
        return;
      case "control.navigation":
        await this.injectNavigation(message.action);
        return;
      case "control.audio.get":
        return this.readAudioState();
      case "control.audio.set":
        return this.setAudioState(message.level_percent, message.muted);
      case "control.brightness.get":
        return this.readBrightnessState();
      case "control.brightness.set":
        return this.setBrightnessState(message.level_percent);
      case "control.power":
        await this.injectPower(message.action);
    }
  }

  async requestKeyframe(): Promise<void> {
    await this.client?.controller?.resetVideo();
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
    if (!enabled) {
      this.status = { ...this.status, audioForwardingEnabled: false };
      await this.stopAudioForwarding();
      return this.getAudioForwardingState();
    }
    if (!this.status.audioAvailable || this.status.audioForwardingEnabled) {
      return this.getAudioForwardingState();
    }

    try {
      await this.startAudioForwarding();
    } catch (error) {
      this.status = {
        ...this.status,
        audioAvailable: false,
        audioForwardingEnabled: false,
      };
      await this.stopAudioForwarding();
      console.error("[producer] scrcpy audio forwarding unavailable", {
        error: error instanceof Error ? error.message : "unknown error",
        output: scrcpyErrorOutput(error),
      });
    }
    return this.getAudioForwardingState();
  }

  private async readVideo(): Promise<void> {
    try {
      while (this.videoReader) {
        const { done, value } = await this.videoReader.read();
        if (done) break;
        const packet: ScrcpyVideoPacket = {
          type: value.type,
          keyframe: value.type === "data" && Boolean(value.keyframe),
          pts: value.type === "data" ? (value.pts ?? 0n) : 0n,
          data: value.data,
        };
        this.emit("video", packet);
      }
      if (this.status.running) this.emit("failure", new Error("ADB video transport closed"));
    } catch (error) {
      if (this.status.running) this.emit("failure", error);
    }
  }

  private async startAudioForwarding(): Promise<void> {
    if (!this.adbServer || !this.adbTarget) {
      throw new Error("ADB server connection is unavailable");
    }
    const audioAdb = await this.adbServer.createAdb({
      serial: this.adbTarget,
    });
    this.audioAdb = audioAdb;
    await this.verifyIdentity(audioAdb);
    // The primary scrcpy instance removes its uploaded server asynchronously.
    // Wait for that cleanup before uploading the audio-only instance's copy.
    await delay(Math.max(0, this.serverUploadReadyAt - Date.now()));
    const serverBytes = await readFile(await findServerPath());
    await AdbScrcpyClient.pushServer(
      audioAdb,
      ReadableStream.from([new Uint8Array(serverBytes)]),
    );
    const options = new AdbScrcpyOptionsLatest(
      {
        audio: true,
        audioCodec: "opus",
        audioSource: "output",
        audioDup: false,
        control: false,
        video: false,
        sendCodecMeta: true,
        sendDeviceMeta: false,
        sendFrameMeta: true,
        tunnelForward: false,
        logLevel: "info",
        scid: createScrcpyId(),
      },
      { version: SERVER_VERSION },
    );
    const client = await AdbScrcpyClient.start(
      audioAdb,
      DefaultServerPath,
      options,
    );
    this.audioClient = client;
    const audio = await client.audioStream;
    if (!audio || audio.type !== "success") {
      throw new Error(`scrcpy audio stream is ${audio?.type ?? "missing"}`);
    }
    if (audio.codec.optionValue !== "opus") {
      throw new Error(`Unexpected scrcpy audio codec: ${audio.codec.optionValue}`);
    }
    this.status = { ...this.status, audioForwardingEnabled: true };
    this.audioReader = audio.stream.getReader();
    this.audioReadTask = this.readAudio();
  }

  private async stopAudioForwarding(): Promise<void> {
    const reader = this.audioReader;
    const client = this.audioClient;
    const readTask = this.audioReadTask;
    const audioAdb = this.audioAdb;
    this.audioReader = undefined;
    this.audioClient = undefined;
    this.audioReadTask = undefined;
    this.audioAdb = undefined;
    await reader?.cancel().catch(() => undefined);
    await client?.close().catch(() => undefined);
    await audioAdb?.close().catch(() => undefined);
    await readTask?.catch(() => undefined);
  }

  private async readAudio(): Promise<void> {
    try {
      while (this.audioReader) {
        const { done, value } = await this.audioReader.read();
        if (done) break;
        const packet: ScrcpyAudioPacket = {
          type: value.type,
          pts: value.type === "data" ? (value.pts ?? 0n) : 0n,
          data: value.data,
        };
        this.emit("audio", packet);
      }
      if (this.status.audioForwardingEnabled) this.handleAudioFailure();
    } catch (error) {
      if (this.status.audioForwardingEnabled) {
        console.error("[producer] scrcpy audio stream failed", {
          error: error instanceof Error ? error.message : "unknown error",
        });
        this.handleAudioFailure();
      }
    }
  }

  private handleAudioFailure(): void {
    const client = this.audioClient;
    const audioAdb = this.audioAdb;
    this.audioReader = undefined;
    this.audioClient = undefined;
    this.audioReadTask = undefined;
    this.audioAdb = undefined;
    this.status = {
      ...this.status,
      audioAvailable: false,
      audioForwardingEnabled: false,
    };
    this.emit("audio-state", this.getAudioForwardingState());
    void client?.close().catch(() => undefined);
    void audioAdb?.close().catch(() => undefined);
  }

  private async injectNavigation(action: "back" | "home" | "recent") {
    const keyCode =
      action === "back"
        ? AndroidKeyCode.AndroidBack
        : action === "home"
          ? AndroidKeyCode.AndroidHome
          : AndroidKeyCode.AndroidAppSwitch;
    const controller = this.client?.controller;
    if (!controller) return;
    for (const keyAction of [
      AndroidKeyEventAction.Down,
      AndroidKeyEventAction.Up,
    ]) {
      await controller.injectKeyCode({
        action: keyAction,
        keyCode,
        repeat: 0,
        metaState: AndroidKeyEventMeta.None,
      });
    }
  }

  private async readAudioState(): Promise<ControlAudioStateMessage> {
    const [output, audioDump] = await Promise.all([
      this.shell("cmd", "media_session", "volume", "--stream", "3", "--get"),
      this.shell("dumpsys", "audio"),
    ]);
    const match = output.match(
      /volume is\s+(\d+)\s+in range\s+\[(\d+)\.\.(\d+)\]/i,
    );
    if (!match) throw new Error("Unable to read media volume");
    const current = Number(match[1]);
    const minimum = Number(match[2]);
    const maximum = Number(match[3]);
    const levelPercent = nativeToPercent(current, minimum, maximum);
    const musicBlock = audioDump.match(
      /- STREAM_MUSIC:\s*([\s\S]*?)(?=\n- STREAM_|$)/i,
    )?.[1];
    const muted = /Muted:\s*true/i.test(musicBlock ?? "");
    return {
      type: "control.audio.state",
      protocol_version: SCREEN_STREAM_PROTOCOL_VERSION,
      level_percent: levelPercent,
      muted,
    };
  }

  private async setAudioState(
    requestedLevel?: number,
    muted?: boolean,
  ): Promise<ControlAudioStateMessage> {
    const currentState = await this.readAudioState();
    if (muted !== undefined && muted !== currentState.muted) {
      await this.injectKeyPress(AndroidKeyCode.VolumeMute);
      await delay(100);
      if (requestedLevel === undefined) return this.readAudioState();
    }

    if (requestedLevel === undefined) return this.readAudioState();
    if (requestedLevel > 0) {
      const state = await this.readAudioState();
      if (state.muted) {
        await this.injectKeyPress(AndroidKeyCode.VolumeMute);
        await delay(100);
      }
    }

    const output = await this.shell(
      "cmd",
      "media_session",
      "volume",
      "--stream",
      "3",
      "--get",
    );
    const range = output.match(/range\s+\[(\d+)\.\.(\d+)\]/i);
    if (!range) throw new Error("Unable to read media volume range");
    const nativeLevel = percentToNative(
      requestedLevel,
      Number(range[1]),
      Number(range[2]),
    );
    await this.shell(
      "cmd",
      "media_session",
      "volume",
      "--stream",
      "3",
      "--set",
      String(nativeLevel),
    );
    let resultingState = await this.readAudioState();
    const resultingNativeLevel = percentToNative(
      resultingState.level_percent,
      Number(range[1]),
      Number(range[2]),
    );
    const difference = nativeLevel - resultingNativeLevel;
    if (difference !== 0) {
      const keyCode =
        difference > 0 ? AndroidKeyCode.VolumeUp : AndroidKeyCode.VolumeDown;
      for (let index = 0; index < Math.abs(difference); index += 1) {
        await this.injectKeyPress(keyCode);
      }
      await delay(100);
      resultingState = await this.readAudioState();
    }
    return resultingState;
  }

  private async readBrightnessState(): Promise<ControlBrightnessStateMessage> {
    const [rawMode, rawBrightness] = await Promise.all([
      this.shell("settings", "get", "system", "screen_brightness_mode"),
      this.shell("settings", "get", "system", "screen_brightness"),
    ]);
    const nativeLevel = Number.parseInt(rawBrightness.trim(), 10);
    if (!Number.isFinite(nativeLevel))
      throw new Error("Unable to read screen brightness");
    return {
      type: "control.brightness.state",
      protocol_version: SCREEN_STREAM_PROTOCOL_VERSION,
      level_percent: nativeToPercent(nativeLevel, 0, 255),
      mode: rawMode.trim() === "1" ? "automatic" : "manual",
    };
  }

  private async setBrightnessState(
    levelPercent: number,
  ): Promise<ControlBrightnessStateMessage> {
    await this.shell(
      "settings",
      "put",
      "system",
      "screen_brightness_mode",
      "0",
    );
    await this.shell(
      "settings",
      "put",
      "system",
      "screen_brightness",
      String(percentToNative(levelPercent, 0, 255)),
    );
    return this.readBrightnessState();
  }

  private async injectPower(action: "press" | "long_press"): Promise<void> {
    const controller = this.client?.controller;
    if (!controller) return;
    await controller.injectKeyCode({
      action: AndroidKeyEventAction.Down,
      keyCode: AndroidKeyCode.Power,
      repeat: 0,
      metaState: AndroidKeyEventMeta.None,
    });
    if (action === "long_press") await delay(700);
    await controller.injectKeyCode({
      action: AndroidKeyEventAction.Up,
      keyCode: AndroidKeyCode.Power,
      repeat: 0,
      metaState: AndroidKeyEventMeta.None,
    });
  }

  private async injectKeyPress(keyCode: AndroidKeyCodeValue): Promise<void> {
    const controller = this.client?.controller;
    if (!controller) return;
    for (const action of [
      AndroidKeyEventAction.Down,
      AndroidKeyEventAction.Up,
    ]) {
      await controller.injectKeyCode({
        action,
        keyCode,
        repeat: 0,
        metaState: AndroidKeyEventMeta.None,
      });
    }
    await delay(35);
  }

  private async verifyIdentity(adb: NonNullable<typeof this.adb>): Promise<void> {
    const result = await adb.subprocess.shellProtocol?.spawnWaitText(["getprop", "ro.serialno"]);
    if (!result || result.exitCode !== 0 || !this.physicalId || result.stdout.trim() !== this.physicalId) {
      throw new Error("ADB target identity changed");
    }
  }

  private async shell(...command: string[]): Promise<string> {
    const shell = this.adb?.subprocess.shellProtocol;
    if (!shell) throw new Error("ADB shell protocol is unavailable");
    const result = await shell.spawnWaitText(command);
    if (result.exitCode !== 0) {
      throw new Error(result.stderr.trim() || "ADB shell command failed");
    }
    return result.stdout;
  }
}

async function findServerPath(): Promise<string> {
  for (const path of SERVER_PATHS) {
    try {
      await access(path);
      return path;
    } catch {
      // Try the next platform-specific scrcpy installation path.
    }
  }
  throw new Error("scrcpy-server was not found; set SCRCPY_SERVER_PATH");
}

function touchAction(action: "down" | "move" | "up") {
  if (action === "down") return AndroidMotionEventAction.Down;
  if (action === "move") return AndroidMotionEventAction.Move;
  return AndroidMotionEventAction.Up;
}

function clamp(value: number, minimum: number, maximum: number) {
  return Math.min(maximum, Math.max(minimum, value));
}

function nativeToPercent(
  value: number,
  minimum: number,
  maximum: number,
): number {
  if (maximum <= minimum) return 0;
  return Math.round(clamp((value - minimum) / (maximum - minimum), 0, 1) * 100);
}

function percentToNative(
  value: number,
  minimum: number,
  maximum: number,
): number {
  return Math.round(
    minimum + (clamp(value, 0, 100) / 100) * (maximum - minimum),
  );
}

function delay(milliseconds: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, milliseconds));
}

function createScrcpyId(): string {
  return Math.floor(Math.random() * 0x7fff_ffff)
    .toString(16)
    .padStart(8, "0");
}

function scrcpyErrorOutput(error: unknown): readonly string[] | undefined {
  if (!error || typeof error !== "object" || !("output" in error)) return;
  const output = error.output;
  return Array.isArray(output)
    ? output.filter((line): line is string => typeof line === "string")
    : undefined;
}
