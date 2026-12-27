import { createHash, timingSafeEqual } from "node:crypto";
import type { WebSocket } from "ws";
import type { StreamInitMessage, StreamProfile } from "@shared/screen-stream";

export type SessionState = "reserved" | "streaming" | "stopped" | "error";

export type StreamSession = {
  sessionId: string;
  deviceId: string;
  profile: StreamProfile;
  idleTimeoutSeconds: number;
  ingestTokenHash: Buffer;
  viewerTokenHash: Buffer;
  viewerExpiresAt: number;
  allowControl: boolean;
  state: SessionState;
  producer?: WebSocket;
  viewers: Set<WebSocket>;
  metadata?: StreamInitMessage;
  idleTimer?: NodeJS.Timeout;
};

export type CreateSessionInput = {
  session_id: string;
  device_id: string;
  profile: StreamProfile;
  idle_timeout_seconds: number;
  ingest_token: string;
  viewer_token: string;
  viewer_expires_at: string;
  allow_control: boolean;
};

export type RefreshViewerCredentialsInput = {
  viewer_token: string;
  viewer_expires_at: string;
};

const hashToken = (token: string) => createHash("sha256").update(token).digest();

export class SessionRegistry {
  readonly sessions = new Map<string, StreamSession>();

  constructor(private readonly onIdle: (sessionId: string) => void) {}

  create(input: CreateSessionInput): StreamSession {
    if (this.sessions.has(input.session_id) || [...this.sessions.values()].some((session) => session.deviceId === input.device_id)) {
      throw new Error("STREAM_ALREADY_ACTIVE");
    }
    const session: StreamSession = {
      sessionId: input.session_id,
      deviceId: input.device_id,
      profile: input.profile,
      idleTimeoutSeconds: input.idle_timeout_seconds,
      ingestTokenHash: hashToken(input.ingest_token),
      viewerTokenHash: hashToken(input.viewer_token),
      viewerExpiresAt: Date.parse(input.viewer_expires_at),
      allowControl: input.allow_control,
      state: "reserved",
      viewers: new Set(),
    };
    this.sessions.set(session.sessionId, session);
    this.scheduleIdle(session);
    return session;
  }

  get(sessionId: string): StreamSession | undefined {
    return this.sessions.get(sessionId);
  }

  refreshViewerCredentials(
    session: StreamSession,
    input: RefreshViewerCredentialsInput,
  ): void {
    session.viewerTokenHash = hashToken(input.viewer_token);
    session.viewerExpiresAt = Date.parse(input.viewer_expires_at);
  }

  renewViewerLease(session: StreamSession): void {
    if (session.viewers.size === 0) this.scheduleIdle(session);
  }

  tokenValid(session: StreamSession, role: "ingest" | "viewer", token: string): boolean {
    if (role === "viewer" && Date.now() >= session.viewerExpiresAt) return false;
    const expected = role === "ingest" ? session.ingestTokenHash : session.viewerTokenHash;
    const actual = hashToken(token);
    return actual.length === expected.length && timingSafeEqual(actual, expected);
  }

  viewerConnected(session: StreamSession): void {
    if (session.idleTimer) clearTimeout(session.idleTimer);
    session.idleTimer = undefined;
  }

  viewerDisconnected(session: StreamSession): void {
    if (session.viewers.size === 0) this.scheduleIdle(session);
  }

  destroy(sessionId: string, reason: string): boolean {
    const session = this.sessions.get(sessionId);
    if (!session) return false;
    if (session.idleTimer) clearTimeout(session.idleTimer);
    session.state = "stopped";
    session.producer?.close(1000, reason);
    for (const viewer of session.viewers) viewer.close(1000, reason);
    this.sessions.delete(sessionId);
    return true;
  }

  private scheduleIdle(session: StreamSession): void {
    if (session.idleTimer) clearTimeout(session.idleTimer);
    session.idleTimer = setTimeout(
      () => this.onIdle(session.sessionId),
      session.idleTimeoutSeconds * 1000,
    );
  }
}

export function publicSession(session: StreamSession) {
  return {
    session_id: session.sessionId,
    device_id: session.deviceId,
    state: session.state,
    producer_connected: session.producer?.readyState === 1,
    viewer_count: session.viewers.size,
    codec: session.metadata?.codec ?? null,
    width: session.metadata?.width ?? null,
    height: session.metadata?.height ?? null,
    allow_control: session.allowControl,
  };
}
