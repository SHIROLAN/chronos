import { useCallback, useEffect, useRef, useState } from "react";
import type { DashboardEvent } from "../types";

const WS_URL =
  (import.meta.env.VITE_WS_URL as string) ||
  `ws://${window.location.hostname}:8000/ws/events`;

interface UseWebSocketOptions {
  room?: string;
  reconnectInterval?: number;
  maxReconnectAttempts?: number;
  onEvent?: (event: DashboardEvent) => void;
}

interface UseWebSocketReturn {
  events: DashboardEvent[];
  isConnected: boolean;
  connectionError: string | null;
  reconnectAttempts: number;
  clearEvents: () => void;
}

export function useWebSocket(
  options: UseWebSocketOptions = {}
): UseWebSocketReturn {
  const {
    room = "default",
    reconnectInterval = 3000,
    maxReconnectAttempts = 10,
    onEvent,
  } = options;

  const [events, setEvents] = useState<DashboardEvent[]>([]);
  const [isConnected, setIsConnected] = useState(false);
  const [connectionError, setConnectionError] = useState<string | null>(null);
  const [reconnectAttempts, setReconnectAttempts] = useState(0);

  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const onEventRef = useRef(onEvent);
  onEventRef.current = onEvent;

  const clearEvents = useCallback(() => setEvents([]), []);

  useEffect(() => {
    let mounted = true;

    function connect() {
      if (!mounted) return;

      const url = `${WS_URL}?room=${room}`;
      const ws = new WebSocket(url);
      wsRef.current = ws;

      ws.onopen = () => {
        if (!mounted) return;
        setIsConnected(true);
        setConnectionError(null);
        setReconnectAttempts(0);
      };

      ws.onmessage = (e) => {
        if (!mounted) return;
        try {
          const event: DashboardEvent = JSON.parse(e.data);
          setEvents((prev) => [event, ...prev].slice(0, 200));
          onEventRef.current?.(event);
        } catch {
          // ignore malformed messages
        }
      };

      ws.onerror = () => {
        if (!mounted) return;
        setConnectionError("WebSocket connection error");
      };

      ws.onclose = () => {
        if (!mounted) return;
        setIsConnected(false);
        wsRef.current = null;

        setReconnectAttempts((prev) => {
          const next = prev + 1;
          if (next <= maxReconnectAttempts) {
            reconnectTimer.current = setTimeout(
              connect,
              reconnectInterval
            );
          } else {
            setConnectionError(
              "Max reconnection attempts reached"
            );
          }
          return next;
        });
      };
    }

    connect();

    return () => {
      mounted = false;
      if (reconnectTimer.current) {
        clearTimeout(reconnectTimer.current);
      }
      if (wsRef.current) {
        wsRef.current.close();
      }
    };
  }, [room, reconnectInterval, maxReconnectAttempts]);

  return { events, isConnected, connectionError, reconnectAttempts, clearEvents };
}
