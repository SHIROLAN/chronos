export interface Product {
  product_id: string;
  name: string;
  description: string;
  price: number;
  stock: number;
  category: string;
  version: number;
  created_at: string;
  updated_at: string;
}

export interface DomainEvent {
  event_id: string;
  event_type: string;
  aggregate_type: string;
  aggregate_id: string;
  version: number;
  timestamp: string;
  correlation_id: string;
  trace_id: string;
  user_id: string;
  payload: Record<string, unknown>;
  metadata: Record<string, unknown>;
}

export interface DashboardEvent {
  event_id: string;
  type: string;
  aggregate: string;
  version: number;
  timestamp: string;
  severity: "INFO" | "SUCCESS" | "WARNING" | "ERROR";
  metadata: Record<string, unknown>;
  duration_ms?: number;
}

export interface Snapshot {
  snapshot_id: string;
  aggregate_id: string;
  version: number;
  data: Record<string, unknown>;
  created_at: string;
}

export interface SystemStatus {
  status: "healthy" | "degraded";
  uptime_seconds: number;
  services: Record<
    string,
    {
      status: string;
      active_connections?: number;
      rooms?: Record<string, number>;
    }
  >;
}

export interface SystemMetrics {
  uptime_seconds: number;
  cache: {
    hits: number;
    misses: number;
    hit_rate: number;
    total_operations: number;
    l1_size: number;
    l2_size: number;
  };
  websocket: {
    active_connections: number;
    total_connections: number;
    total_messages: number;
    rooms: Record<string, number>;
    history_size: number;
  };
  broadcaster: {
    total_broadcasts: number;
    last_broadcast: number;
    active_connections: number;
  };
}

export interface ConnectionInfo {
  active_connections: number;
  total_connections: number;
  total_messages: number;
  rooms: Record<string, number>;
  history_size: number;
}
