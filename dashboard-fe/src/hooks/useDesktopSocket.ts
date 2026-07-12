import { useEffect, useMemo, useState } from "react";

export interface DesktopDevice {
  id: string;
  name: string;
  status: string;
  pingMs: number;
  battery: number;
  updatedAt: string;
}

export interface DesktopSnapshot {
  updatedAt: string;
  devices: DesktopDevice[];
  scriptsRunning: number;
  licenseState: string;
}

interface DesktopSocketMessage {
  type: string;
  state?: DesktopSnapshot;
  message?: string;
}

const DEFAULT_URL =
  import.meta.env.VITE_DESKTOP_WS_URL ?? "ws://localhost:8000/ws/desktop";

export function useDesktopSocket(socketUrl: string = DEFAULT_URL) {
  const [connected, setConnected] = useState(false);
  const [lastSnapshot, setLastSnapshot] = useState<DesktopSnapshot | null>(
    null,
  );
  const [messages, setMessages] = useState<string[]>([]);

  useEffect(() => {
    const socket = new WebSocket(socketUrl);

    socket.onopen = () => setConnected(true);
    socket.onclose = () => setConnected(false);
    socket.onerror = () => setConnected(false);
    socket.onmessage = (event) => {
      try {
        const payload = JSON.parse(
          event.data as string,
        ) as DesktopSocketMessage;
        if (payload.type === "snapshot" && payload.state) {
          setLastSnapshot(payload.state);
        } else if (payload.message) {
          setMessages((current) =>
            [payload.message as string, ...current].slice(0, 8),
          );
        }
      } catch {
        setMessages((current) => [String(event.data), ...current].slice(0, 8));
      }
    };

    return () => socket.close();
  }, [socketUrl]);

  return useMemo(
    () => ({ connected, lastSnapshot, messages }),
    [connected, lastSnapshot, messages],
  );
}
