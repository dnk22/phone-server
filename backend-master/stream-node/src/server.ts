import { createServer } from "node:http";
import { WebSocket, WebSocketServer } from "ws";

const httpServer = createServer((_, response) => {
  response.writeHead(200, { "Content-Type": "application/json" });
  response.end(
    JSON.stringify({ service: "services-master-stream-node", status: "ok" }),
  );
});

const wss = new WebSocketServer({ server: httpServer });
const viewers = new Set<WebSocket>();

wss.on("connection", (socket) => {
  viewers.add(socket);
  socket.send(
    JSON.stringify({
      type: "welcome",
      message: "connected to master stream relay",
    }),
  );

  socket.on("message", (data, isBinary) => {
    const payload = isBinary ? Buffer.from(data as Buffer) : data.toString();
    const size =
      typeof payload === "string"
        ? Buffer.byteLength(payload)
        : payload.byteLength;

    console.log(`[stream-node] received ${size} bytes`);

    for (const viewer of viewers) {
      if (viewer.readyState === WebSocket.OPEN) {
        viewer.send(data, { binary: isBinary });
      }
    }
  });

  socket.on("close", () => {
    viewers.delete(socket);
  });
});

const port = Number(process.env.STREAM_PORT ?? 8101);
httpServer.listen(port, "0.0.0.0", () => {
  console.log(`[stream-node] listening on http://0.0.0.0:${port}`);
});
