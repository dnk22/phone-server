import { WebSocket } from "ws";

const masterUrl = process.env.MASTER_STREAM_URL ?? "ws://localhost:8101";
const deviceLabel = process.env.DEVICE_LABEL ?? "android-scrcpy-mock";

function createFrame(counter: number): Buffer {
  const header = Buffer.from(`frame-${deviceLabel}-${counter}-`);
  const payload = Buffer.alloc(128, counter % 255);
  return Buffer.concat([header, payload]);
}

function startClient() {
  const socket = new WebSocket(masterUrl);
  let counter = 0;
  let heartbeat: NodeJS.Timeout | undefined;

  socket.on("open", () => {
    console.log(`[device-stream] connected to ${masterUrl}`);
    heartbeat = setInterval(() => {
      if (socket.readyState !== WebSocket.OPEN) {
        return;
      }

      const frame = createFrame((counter += 1));
      socket.send(frame, { binary: true });
      console.log(`[device-stream] pushed ${frame.byteLength} bytes`);
    }, 1000);
  });

  socket.on("message", (data) => {
    console.log(`[device-stream] relay says: ${data.toString()}`);
  });

  socket.on("close", () => {
    if (heartbeat) {
      clearInterval(heartbeat);
    }
    console.log("[device-stream] disconnected, retrying in 2s");
    setTimeout(startClient, 2000);
  });

  socket.on("error", (error) => {
    console.log(`[device-stream] socket error: ${(error as Error).message}`);
  });
}

startClient();
