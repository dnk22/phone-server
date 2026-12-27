import { createScrcpyAdapter } from "./create-scrcpy-adapter.js";
import { SessionRuntime, type StartStreamInput } from "./session-runtime.js";

export class ProducerRuntime {
  private readonly sessions = new Map<string, SessionRuntime>();

  async start(input: StartStreamInput): Promise<Record<string, unknown>> {
    if (this.sessions.has(input.sessionId) || [...this.sessions.values()].some((session) => session.status().device_id === input.deviceId)) {
      throw new Error("stream session already exists for device");
    }
    const session = new SessionRuntime(input, createScrcpyAdapter(), (sessionId) => {
      this.sessions.delete(sessionId);
    });
    this.sessions.set(input.sessionId, session);
    try {
      return await session.start();
    } catch (error) {
      this.sessions.delete(input.sessionId);
      throw error;
    }
  }

  async stop(sessionId: string): Promise<Record<string, unknown>> {
    const session = this.sessions.get(sessionId);
    if (!session) return { status: "not_active" };
    return session.stop();
  }

  status(sessionId?: string): Record<string, unknown> {
    if (sessionId) return this.sessions.get(sessionId)?.status() ?? { status: "not_active" };
    return { sessions: [...this.sessions.values()].map((session) => session.status()) };
  }

  async close(): Promise<void> {
    await Promise.all([...this.sessions.values()].map((session) => session.stop()));
  }
}
