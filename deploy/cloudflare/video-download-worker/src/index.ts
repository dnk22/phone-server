interface Env {
  STREAM_TICKET_SECRET: string;
  STREAM_DEBUG?: string;
}

interface StreamTicketHeaders {
  user_agent?: string;
  referer?: string;
  origin?: string;
}

interface StreamTicket {
  kind: "upstream";
  url: string;
  filename: string;
  content_type: string;
  headers?: StreamTicketHeaders;
  exp: number;
}

const PASSTHROUGH_HEADERS = [
  "content-type",
  "content-range",
  "accept-ranges",
] as const;

const SUCCESS_STATUSES = new Set([200, 206]);
const TICKET_HEADER_KEYS = new Set(["user_agent", "referer", "origin"]);

export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    const requestUrl = new URL(request.url);
    const match = requestUrl.pathname.match(/^\/d\/([A-Za-z0-9_-]+)$/);
    if (!match || !["GET", "HEAD"].includes(request.method)) {
      return textResponse("Not found", 404);
    }
    if (!env.STREAM_TICKET_SECRET || env.STREAM_TICKET_SECRET.length < 32) {
      return textResponse("Worker is not configured", 503);
    }

    let ticket: StreamTicket;
    try {
      ticket = await decryptTicket(match[1], env.STREAM_TICKET_SECRET);
      validateTicket(ticket);
    } catch (error) {
      console.error("stream_ticket_invalid", {
        error: serializeError(error),
      });
      return textResponse("Invalid or expired download ticket", 403);
    }

    const upstreamUrl = new URL(ticket.url);
    console.log("stream_request", {
      method: request.method,
      upstream_host: upstreamUrl.hostname,
      has_range: Boolean(request.headers.get("Range")),
      has_user_agent: Boolean(ticket.headers?.user_agent),
      has_referer: Boolean(ticket.headers?.referer),
      has_origin: Boolean(ticket.headers?.origin),
    });

    if (env.STREAM_DEBUG === "true") {
      return Response.json({
        ok: true,
        ticket_valid: true,
        filename: ticket.filename,
        content_type: ticket.content_type,
        expires_at: ticket.exp,
        upstream_host: upstreamUrl.hostname,
      });
    }

    try {
      const upstream = await fetchUpstream(
        ticket.url,
        request.headers.get("Range"),
        request.method,
        ticket.headers,
      );
      console.log("stream_upstream_response", {
        status: upstream.status,
        content_type: upstream.headers.get("content-type"),
        content_length: upstream.headers.get("content-length"),
        content_range: upstream.headers.get("content-range"),
        accept_ranges: upstream.headers.get("accept-ranges"),
      });

      if (!SUCCESS_STATUSES.has(upstream.status)) {
        await cancelBody(upstream.body);
        console.error("stream_upstream_bad_status", {
          status: upstream.status,
          upstream_host: upstreamUrl.hostname,
        });
        return textResponse("Upstream download is unavailable", 502);
      }

      const headers = new Headers();
      for (const name of PASSTHROUGH_HEADERS) {
        const value = upstream.headers.get(name);
        if (value) headers.set(name, value);
      }
      headers.set(
        "Content-Type",
        upstream.headers.get("content-type") || ticket.content_type || "application/octet-stream",
      );
      headers.set("Content-Disposition", contentDisposition(ticket.filename));
      headers.set("Cache-Control", "private, no-store");
      headers.set("X-Content-Type-Options", "nosniff");
      return new Response(request.method === "HEAD" ? null : upstream.body, {
        status: upstream.status,
        statusText: upstream.statusText,
        headers,
      });
    } catch (error) {
      console.error("stream_upstream_failed", {
        error: serializeError(error),
      });
      return textResponse("Upstream download is unavailable", 502);
    }
  },
} satisfies ExportedHandler<Env>;

async function decryptTicket(token: string, secret: string): Promise<StreamTicket> {
  const raw = decodeBase64Url(token);
  if (raw.byteLength <= 28) throw new Error("Invalid ticket");
  const keyBytes = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(secret));
  const key = await crypto.subtle.importKey("raw", keyBytes, "AES-GCM", false, ["decrypt"]);
  const plaintext = await crypto.subtle.decrypt(
    { name: "AES-GCM", iv: raw.slice(0, 12) },
    key,
    raw.slice(12),
  );
  return JSON.parse(new TextDecoder().decode(plaintext)) as StreamTicket;
}

function validateTicket(ticket: StreamTicket): void {
  if (
    ticket.kind !== "upstream" ||
    !Number.isInteger(ticket.exp) ||
    ticket.exp <= Math.floor(Date.now() / 1000) ||
    typeof ticket.filename !== "string" ||
    typeof ticket.content_type !== "string"
  ) {
    throw new Error("Invalid ticket payload");
  }
  validatePublicUrl(new URL(ticket.url));
  validateTicketHeaders(ticket.headers);
}

async function fetchUpstream(
  initialUrl: string,
  range: string | null,
  method: string,
  ticketHeaders: StreamTicketHeaders | undefined,
): Promise<Response> {
  let url = new URL(initialUrl);
  let allowContextHeaders = true;
  for (let redirect = 0; redirect <= 4; redirect += 1) {
    validatePublicUrl(url);
    const headers = upstreamRequestHeaders(ticketHeaders, allowContextHeaders);
    if (range) headers.set("Range", range);
    const response = await fetch(url, { method, headers, redirect: "manual" });
    if (![301, 302, 303, 307, 308].includes(response.status)) return response;
    const location = response.headers.get("Location");
    if (!location || redirect === 4) throw new Error("Invalid redirect");
    const nextUrl = new URL(location, url);
    validatePublicUrl(nextUrl);
    console.log("stream_upstream_redirect", {
      redirect,
      from_host: url.hostname,
      status: response.status,
      to_host: nextUrl.hostname,
    });
    await cancelBody(response.body);
    if (nextUrl.hostname !== url.hostname) {
      allowContextHeaders = false;
    }
    url = nextUrl;
  }
  throw new Error("Too many redirects");
}

function validateTicketHeaders(headers: StreamTicketHeaders | undefined): void {
  if (headers === undefined) return;
  if (headers === null || typeof headers !== "object" || Array.isArray(headers)) {
    throw new Error("Invalid ticket headers");
  }
  if (Object.keys(headers).some((key) => !TICKET_HEADER_KEYS.has(key))) {
    throw new Error("Invalid ticket headers");
  }
  validateOptionalHeader(headers.user_agent, 1024);
  validateOptionalHeader(headers.referer, 4096);
  validateOptionalHeader(headers.origin, 4096);
}

function validateOptionalHeader(value: unknown, maxLength: number): void {
  if (value === undefined) return;
  if (typeof value !== "string" || !value || value.length > maxLength || /[\r\n]/.test(value)) {
    throw new Error("Invalid ticket header value");
  }
}

function upstreamRequestHeaders(
  ticketHeaders: StreamTicketHeaders | undefined,
  allowContextHeaders: boolean,
): Headers {
  const headers = new Headers({ Accept: "*/*" });
  if (ticketHeaders?.user_agent) {
    headers.set("User-Agent", ticketHeaders.user_agent);
  }
  if (allowContextHeaders && ticketHeaders?.referer) {
    headers.set("Referer", ticketHeaders.referer);
  }
  if (allowContextHeaders && ticketHeaders?.origin) {
    headers.set("Origin", ticketHeaders.origin);
  }
  return headers;
}

function validatePublicUrl(url: URL): void {
  if (!["http:", "https:"].includes(url.protocol) || isPrivateHostname(url.hostname)) {
    throw new Error("Forbidden upstream");
  }
}

function isPrivateHostname(hostname: string): boolean {
  const host = hostname.replace(/^\[|\]$/g, "").toLowerCase();
  if (host === "localhost" || host.endsWith(".localhost") || host.endsWith(".local")) return true;
  if (host.includes(":")) return true;
  const parts = host.split(".").map(Number);
  if (parts.length !== 4 || parts.some((part) => !Number.isInteger(part) || part < 0 || part > 255)) return false;
  const [a, b] = parts;
  return (
    a === 0 || a === 10 || a === 127 ||
    (a === 100 && b >= 64 && b <= 127) ||
    (a === 169 && b === 254) ||
    (a === 172 && b >= 16 && b <= 31) ||
    (a === 192 && b === 168) ||
    a >= 224
  );
}

function decodeBase64Url(value: string): Uint8Array {
  const normalized = value.replace(/-/g, "+").replace(/_/g, "/");
  const decoded = atob(normalized.padEnd(Math.ceil(normalized.length / 4) * 4, "="));
  return Uint8Array.from(decoded, (character) => character.charCodeAt(0));
}

function contentDisposition(filename: string): string {
  const fallback = filename.replace(/[^A-Za-z0-9._ -]/g, "_").slice(0, 140) || "download";
  return `attachment; filename="${fallback.replace(/["\\]/g, "_")}"; filename*=UTF-8''${encodeURIComponent(filename)}`;
}

async function cancelBody(body: ReadableStream | null): Promise<void> {
  try {
    await body?.cancel();
  } catch (error) {
    console.warn("stream_upstream_body_cancel_failed", {
      error: serializeError(error),
    });
  }
}

function serializeError(error: unknown): string {
  return error instanceof Error ? `${error.name}: ${error.message}` : String(error);
}

function textResponse(message: string, status: number): Response {
  return new Response(message, {
    status,
    headers: { "Content-Type": "text/plain; charset=utf-8", "Cache-Control": "no-store" },
  });
}
