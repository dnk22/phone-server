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
} from "@shared/screen-stream";
import {
  ScrcpyAdapter,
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
  private adb?: Awaited<ReturnType<AdbServerClient["createAdb"]>>;
  private reader?: ReadableStreamDefaultReader<
    import("@yume-chan/scrcpy").ScrcpyMediaStreamPacket
  >;
  private readTask?: Promise<void>;
  private status: ScrcpyStatus = {
    running: false,
    adapter: `scrcpy-${SERVER_VERSION}`,
    codec: "h264",
    width: 0,
    height: 0,
    rotation: 0,
  };

  async start(input: ScrcpyStartInput): Promise<ScrcpyStatus> {
    const serverPath = await findServerPath();
    const connector = new AdbServerNodeTcpConnector({
      host: process.env.ADB_SERVER_HOST ?? "127.0.0.1",
      port: Number(process.env.ADB_SERVER_PORT ?? 5037),
    });
    const server = new AdbServerClient(connector);
    this.adb = await server.createAdb({ serial: input.adbTarget });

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
      },
      { version: SERVER_VERSION },
    );
    this.client = await AdbScrcpyClient.start(
      this.adb,
      DefaultServerPath,
      options,
    );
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
    };
    video.sizeChanged((size) => {
      this.status = { ...this.status, ...size };
    });
    this.reader = video.stream.getReader();
    this.readTask = this.readVideo();
    return this.status;
  }

  async stop(): Promise<void> {
    this.status = { ...this.status, running: false };
    await this.reader?.cancel().catch(() => undefined);
    this.reader = undefined;
    await this.client?.close().catch(() => undefined);
    this.client = undefined;
    await this.adb?.close().catch(() => undefined);
    this.adb = undefined;
    await this.readTask?.catch(() => undefined);
    this.readTask = undefined;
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

  private async readVideo(): Promise<void> {
    try {
      while (this.reader) {
        const { done, value } = await this.reader.read();
        if (done) break;
        const packet: ScrcpyVideoPacket = {
          type: value.type,
          keyframe: value.type === "data" && Boolean(value.keyframe),
          pts: value.type === "data" ? (value.pts ?? 0n) : 0n,
          data: value.data,
        };
        this.emit("video", packet);
      }
    } catch (error) {
      if (this.status.running) this.emit("failure", error);
    }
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
