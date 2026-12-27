import { createServer, type IncomingMessage, type ServerResponse } from "node:http";
import { URL } from "node:url";
import { WebSocket, WebSocketServer } from "ws";
import {
  SCREEN_STREAM_PROTOCOL_VERSION,
  isControlMessage,
  isStreamAudioCommandMessage,
  parseJsonMessage,
  type StreamInitMessage,
} from "@shared/screen-stream";
import { loadConfig } from "./config.js";
import {
  publicSession,
  SessionRegistry,
  type CreateSessionInput,
  type RefreshViewerCredentialsInput,
} from "./session-registry.js";

const config = loadConfig();
const registry = new SessionRegistry((sessionId) => {
  console.info("[gateway] idle cleanup", { session_id: sessionId });
  registry.destroy(sessionId, "idle timeout");
});
const websocketOptions = {
  noServer: true,
  handleProtocols(protocols: Set<string>) {
    return protocols.has("screen-stream.v1") ? "screen-stream.v1" : false;
  },
};
const ingestServer = new WebSocketServer(websocketOptions);
const viewerServer = new WebSocketServer(websocketOptions);

function json(response: ServerResponse, status: number, body: unknown): void {
  response.writeHead(status, { "content-type": "application/json" });
  response.end(JSON.stringify(body));
}

async function readJson(request: IncomingMessage): Promise<Record<string, unknown>> {
  const chunks: Buffer[] = [];
  let size = 0;
  for await (const chunk of request) {
    const part = Buffer.from(chunk);
    size += part.length;
    if (size > 64_000) throw new Error("REQUEST_TOO_LARGE");
    chunks.push(part);
  }
  return JSON.parse(Buffer.concat(chunks).toString("utf8")) as Record<string, unknown>;
}

function authorized(request: IncomingMessage): boolean {
  return request.headers["x-internal-token"] === config.internalToken;
}

function websocketToken(request: IncomingMessage, role: "ingest" | "viewer"): string {
  if (role === "ingest") {
    return request.headers.authorization?.replace(/^Bearer\s+/i, "").trim() ?? "";
  }
  const protocols = String(request.headers["sec-websocket-protocol"] ?? "")
    .split(",")
    .map((value) => value.trim());
  return protocols.find((value) => value.startsWith("token."))?.slice(6) ?? "";
}

const server = createServer(async (request, response) => {
  const url = new URL(request.url ?? "/", "http://gateway.local");
  if (request.method === "GET" && url.pathname === "/healthz") {
    json(response, 200, { service: "screen-stream-gateway", status: "ok" });
    return;
  }
  if (!authorized(request)) {
    json(response, 401, { error: { code: "STREAM_UNAUTHORIZED", message: "Unauthorized" } });
    return;
  }

  const match = url.pathname.match(/^\/internal\/v1\/stream-sessions\/([^/]+)$/);
  const viewerCredentialsMatch = url.pathname.match(
    /^\/internal\/v1\/stream-sessions\/([^/]+)\/viewer-credentials$/,
  );
  const viewerLeaseMatch = url.pathname.match(
    /^\/internal\/v1\/stream-sessions\/([^/]+)\/viewer-lease$/,
  );
  try {
    if (request.method === "GET" && url.pathname === "/internal/v1/stream-sessions") {
      json(response, 200, { sessions: [...registry.sessions.values()].map(publicSession) });
      return;
    }
    if (request.method === "POST" && url.pathname === "/internal/v1/stream-sessions") {
      const input = (await readJson(request)) as CreateSessionInput;
      if (
        !input.session_id || !input.device_id || !input.ingest_token || !input.viewer_token ||
        !["preview", "focus"].includes(input.profile) || input.idle_timeout_seconds < 1 ||
        !Number.isFinite(Date.parse(input.viewer_expires_at)) ||
        typeof input.allow_control !== "boolean"
      ) {
        json(response, 422, { error: { code: "INVALID_SESSION", message: "Invalid session payload" } });
        return;
      }
      const session = registry.create(input);
      console.info("[gateway] session reserved", {
        session_id: session.sessionId,
        device_id: session.deviceId,
      });
      json(response, 201, publicSession(session));
      return;
    }
    if (viewerLeaseMatch && request.method === "POST") {
      const session = registry.get(viewerLeaseMatch[1]);
      if (!session) {
        json(response, 404, {
          error: { code: "STREAM_SESSION_NOT_FOUND", message: "Session not found" },
        });
        return;
      }
      registry.renewViewerLease(session);
      json(response, 200, publicSession(session));
      return;
    }
    if (viewerCredentialsMatch && request.method === "PUT") {
      const session = registry.get(viewerCredentialsMatch[1]);
      if (!session) {
        json(response, 404, {
          error: { code: "STREAM_SESSION_NOT_FOUND", message: "Session not found" },
        });
        return;
      }
      const input = (await readJson(request)) as RefreshViewerCredentialsInput;
      if (
        typeof input.viewer_token !== "string" ||
        !input.viewer_token ||
        typeof input.viewer_expires_at !== "string" ||
        !Number.isFinite(Date.parse(input.viewer_expires_at))
      ) {
        json(response, 422, {
          error: { code: "INVALID_SESSION", message: "Invalid viewer credentials" },
        });
        return;
      }
      registry.refreshViewerCredentials(session, input);
      json(response, 200, publicSession(session));
      return;
    }
    if (match && request.method === "GET") {
      const session = registry.get(match[1]);
      if (!session) {
        json(response, 404, { error: { code: "STREAM_SESSION_NOT_FOUND", message: "Session not found" } });
        return;
      }
      json(response, 200, publicSession(session));
      return;
    }
    if (match && request.method === "DELETE") {
      if (!registry.destroy(match[1], "explicit destroy")) {
        json(response, 404, { error: { code: "STREAM_SESSION_NOT_FOUND", message: "Session not found" } });
        return;
      }
      response.writeHead(204).end();
      return;
    }
    json(response, 404, { error: { code: "NOT_FOUND", message: "Not found" } });
  } catch (error) {
    const code = error instanceof Error ? error.message : "INTERNAL_ERROR";
    json(response, code === "STREAM_ALREADY_ACTIVE" ? 409 : 500, {
      error: { code, message: "Gateway request failed" },
    });
  }
});

server.on("upgrade", (request, socket, head) => {
  const url = new URL(request.url ?? "/", "http://gateway.local");
  const match = url.pathname.match(/^\/ws\/v1\/streams\/([^/]+)\/(ingest|view)$/);
  if (!match) return socket.destroy();
  const [, sessionId, endpoint] = match;
  const session = registry.get(sessionId);
  const role = endpoint === "ingest" ? "ingest" : "viewer";
  const token = websocketToken(request, role);
  if (!session || !registry.tokenValid(session, role, token) || (role === "ingest" && session.producer)) {
    socket.write("HTTP/1.1 401 Unauthorized\r\nConnection: close\r\n\r\n");
    return socket.destroy();
  }
  const target = role === "ingest" ? ingestServer : viewerServer;
  target.handleUpgrade(request, socket, head, (websocket) => {
    target.emit("connection", websocket, request, sessionId);
  });
});

ingestServer.on("connection", (producer: WebSocket, _request: IncomingMessage, sessionId: string) => {
  const session = registry.get(sessionId);
  if (!session) return producer.close(1008, "unknown session");
  session.producer = producer;
  console.info("[gateway] producer connected", { session_id: sessionId, device_id: session.deviceId });

  producer.on("message", (data, isBinary) => {
    if (isBinary) {
      for (const viewer of session.viewers) {
        if (viewer.readyState === WebSocket.OPEN && viewer.bufferedAmount < config.maxBufferedBytes) {
          viewer.send(data, { binary: true });
        }
      }
      return;
    }
    const raw = data.toString();
    const message = parseJsonMessage(raw);
    if (!message || isControlMessage(message)) return;
    if (message.type === "stream.init") {
      session.metadata = message as StreamInitMessage;
      session.state = "streaming";
      console.info("[gateway] stream metadata", {
        session_id: sessionId,
        codec: message.codec,
        width: message.width,
        height: message.height,
      });
    } else if (message.type === "stream.error") {
      session.state = "error";
    } else if (message.type === "stream.stop") {
      session.state = "stopped";
    }
    for (const viewer of session.viewers) {
      if (viewer.readyState === WebSocket.OPEN) viewer.send(raw);
    }
  });
  producer.on("close", () => {
    if (session.producer === producer) session.producer = undefined;
    console.info("[gateway] producer disconnected", { session_id: sessionId, device_id: session.deviceId });
    registry.destroy(sessionId, "agent disconnected");
  });
});

viewerServer.on("connection", (viewer: WebSocket, _request: IncomingMessage, sessionId: string) => {
  const session = registry.get(sessionId);
  if (!session) return viewer.close(1008, "unknown session");
  session.viewers.add(viewer);
  registry.viewerConnected(session);
  if (session.metadata) viewer.send(JSON.stringify(session.metadata));
  if (session.producer?.readyState === WebSocket.OPEN) {
    session.producer.send(JSON.stringify({
      type: "stream.keyframe-request",
      protocol_version: SCREEN_STREAM_PROTOCOL_VERSION,
      session_id: sessionId,
    }));
  }
  console.info("[gateway] viewer connected", { session_id: sessionId, viewer_count: session.viewers.size });

  viewer.on("message", (data, isBinary) => {
    if (isBinary || !session.producer || session.producer.readyState !== WebSocket.OPEN) return;
    const raw = data.toString();
    const message = parseJsonMessage(raw);
    if (
      message &&
      (isStreamAudioCommandMessage(message) ||
        (session.allowControl && isControlMessage(message)))
    ) {
      session.producer.send(raw);
    }
  });
  viewer.on("close", () => {
    session.viewers.delete(viewer);
    registry.viewerDisconnected(session);
    console.info("[gateway] viewer disconnected", {
      session_id: sessionId,
      viewer_count: session.viewers.size,
    });
  });
});

server.listen(config.port, config.host, () => {
  console.info(`[gateway] listening on http://${config.host}:${config.port}`);
});
