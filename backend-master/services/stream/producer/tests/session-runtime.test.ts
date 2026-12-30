import assert from "node:assert/strict";
import { once } from "node:events";
import { test } from "node:test";
import { WebSocketServer } from "ws";
import { createMockScrcpyAdapter } from "../src/scrcpy-adapter.js";
import { SessionRuntime } from "../src/session-runtime.js";

test("concurrent stop waits for startup and exactly one completed cleanup", async () => {
  const server = new WebSocketServer({ host: "127.0.0.1", port: 0 });
  await once(server, "listening");
  const address = server.address();
  assert(address && typeof address !== "string");
  const adapter = createMockScrcpyAdapter();
  const start = adapter.start.bind(adapter);
  const stop = adapter.stop.bind(adapter);
  let entered!: () => void;
  let release!: () => void;
  let stopped!: () => void;
  let releaseStop!: () => void;
  const entering = new Promise<void>((resolve) => { entered = resolve; });
  const startupGate = new Promise<void>((resolve) => { release = resolve; });
  const stopping = new Promise<void>((resolve) => { stopped = resolve; });
  const stopGate = new Promise<void>((resolve) => { releaseStop = resolve; });
  let stopCalls = 0;
  let removed = 0;
  adapter.start = async (input) => {
    entered();
    await startupGate;
    assert.equal(input.physicalId, "fixture");
    return start(input);
  };
  adapter.stop = async () => {
    stopCalls++;
    stopped();
    await stopGate;
    return stop();
  };
  const session = new SessionRuntime({
    sessionId: "fixture", deviceId: "canonical", transport: "adb_overlay",
    adbTarget: "100.64.0.3:37123", physicalId: "fixture",
    gatewayUrl: `ws://127.0.0.1:${address.port}`, ingestToken: "fixture", profile: "preview",
  }, adapter, () => { removed++; });
  try {
    const starting = assert.rejects(session.start(), /stream closed during start/);
    await entering;
    const firstStop = session.stop();
    const secondStop = session.stop();
    assert.equal(stopCalls, 0);
    assert.equal(removed, 0);
    release();
    await stopping;
    assert.equal(stopCalls, 1);
    assert.equal(removed, 0);
    releaseStop();
    await Promise.all([starting, firstStop, secondStop]);
    assert.equal(removed, 1);
    assert.equal(adapter.getStatus().running, false);
  } finally {
    release();
    releaseStop();
    for (const socket of server.clients) socket.terminate();
    await new Promise<void>((resolve) => server.close(() => resolve()));
  }
});
