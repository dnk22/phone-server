export type GatewayConfig = {
  host: string;
  port: number;
  internalToken: string;
  maxBufferedBytes: number;
};

export function loadConfig(): GatewayConfig {
  const internalToken = process.env.SCREEN_STREAM_INTERNAL_TOKEN?.trim();
  if (!internalToken || internalToken.length < 32) {
    throw new Error("SCREEN_STREAM_INTERNAL_TOKEN must contain at least 32 characters");
  }
  return {
    host: process.env.SCREEN_STREAM_GATEWAY_HOST ?? "127.0.0.1",
    port: Number(process.env.SCREEN_STREAM_GATEWAY_PORT ?? 8301),
    internalToken,
    maxBufferedBytes: Number(process.env.SCREEN_STREAM_MAX_BUFFERED_BYTES ?? 2_000_000),
  };
}
