import { createServer } from "node:net";
import { unlink } from "node:fs/promises";
import type { StreamProfile } from "@shared/screen-stream";
import { ProducerRuntime } from "./producer-runtime.js";
import type { StreamTransport } from "./scrcpy-adapter.js";

const socketPath = process.env.SCREEN_STREAM_PRODUCER_SOCKET_PATH
  ?? "/tmp/phone-server-screen-stream-producer.sock";
const runtime = new ProducerRuntime();

await unlink(socketPath).catch((error: NodeJS.ErrnoException) => {
  if (error.code !== "ENOENT") throw error;
});

const server = createServer((connection) => {
  let buffer = "";
  connection.setEncoding("utf8");
  connection.on("data", (chunk) => {
    buffer += chunk;
    const newline = buffer.indexOf("\n");
    if (newline < 0) return;
    void handle(buffer.slice(0, newline))
      .then((response) => connection.end(`${JSON.stringify(response)}\n`))
      .catch((error: Error) => {
        console.error("[producer] command failed", { error: error.message });
        connection.end(`${JSON.stringify({
          status: "error",
          code: "STREAM_START_FAILED",
          message: "Master screen stream producer could not start the stream",
        })}\n`);
      });
  });
});

async function handle(raw: string): Promise<Record<string, unknown>> {
  const message = JSON.parse(raw) as Record<string, unknown>;
  if (message.command === "GET_STATUS") {
    return runtime.status(typeof message.session_id === "string" ? message.session_id : undefined);
  }
  if (message.command === "STOP_STREAM") {
    if (typeof message.session_id !== "string") throw new Error("invalid STOP_STREAM payload");
    return runtime.stop(message.session_id);
  }
  if (message.command === "START_STREAM") {
    const profile = message.profile;
    const transport = message.transport;
    if (
      typeof message.session_id !== "string"
      || typeof message.device_id !== "string"
      || typeof message.adb_target !== "string"
      || typeof message.physical_id !== "string"
      || !message.physical_id || message.physical_id.length > 256
      || typeof message.gateway_url !== "string"
      || typeof message.ingest_token !== "string"
      || (profile !== "preview" && profile !== "focus")
      || (transport !== "adb_usb" && transport !== "adb_tcpip" && transport !== "adb_overlay")
    ) {
      throw new Error("invalid START_STREAM payload");
    }
    return runtime.start({
      sessionId: message.session_id,
      deviceId: message.device_id,
      transport: transport as StreamTransport,
      adbTarget: message.adb_target,
      physicalId: message.physical_id,
      gatewayUrl: message.gateway_url,
      ingestToken: message.ingest_token,
      profile: profile as StreamProfile,
    });
  }
  throw new Error("unsupported IPC command");
}

server.listen(socketPath, () => {
  console.info("[producer] local IPC ready", { socket_path: socketPath });
});

for (const signal of ["SIGINT", "SIGTERM"] as const) {
  process.on(signal, () => {
    void runtime.close().finally(() => {
      server.close(() => void unlink(socketPath).finally(() => process.exit(0)));
    });
  });
}
