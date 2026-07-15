const API_BASE = "/api/v1";

async function request<T>(
  path: string,
  options?: RequestInit
): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const error = await res.json().catch(() => ({}));
    throw new Error(error.detail || `HTTP ${res.status}`);
  }
  return res.json();
}

export const api = {
  // Products
  getProducts: () => request<import("../types").Product[]>("/products"),
  getProduct: (id: string) =>
    request<import("../types").Product>(`/products/${id}`),
  createProduct: (data: Record<string, unknown>) =>
    request<import("../types").Product>("/products", {
      method: "POST",
      body: JSON.stringify(data),
    }),
  updateProduct: (
    id: string,
    data: Record<string, unknown>
  ) =>
    request<import("../types").Product>(`/products/${id}`, {
      method: "PATCH",
      body: JSON.stringify(data),
    }),
  deleteProduct: (id: string) =>
    request<import("../types").Product>(`/products/${id}`, {
      method: "DELETE",
    }),

  // Events
  getEvents: (params?: { aggregate_id?: string; event_type?: string; limit?: number }) => {
    const q = new URLSearchParams();
    if (params?.aggregate_id) q.set("aggregate_id", params.aggregate_id);
    if (params?.event_type) q.set("event_type", params.event_type);
    if (params?.limit) q.set("limit", String(params.limit));
    const qs = q.toString();
    return request<import("../types").DomainEvent[]>(`/events${qs ? `?${qs}` : ""}`);
  },
  getEvent: (id: string) =>
    request<import("../types").DomainEvent>(`/events/${id}`),
  getEventHistory: (aggregateId: string) =>
    request<import("../types").DomainEvent[]>(
      `/events/history/${aggregateId}`
    ),

  // Snapshots
  getSnapshots: (aggregateId?: string) => {
    const q = aggregateId ? `?aggregate_id=${aggregateId}` : "";
    return request<import("../types").Snapshot[]>(`/snapshots${q}`);
  },
  createSnapshot: (aggregateId: string) =>
    request<import("../types").Snapshot>(`/snapshots/${aggregateId}`, {
      method: "POST",
    }),
  restoreSnapshot: (snapshotId: string) =>
    request<Record<string, unknown>>(`/snapshots/${snapshotId}/restore`, {
      method: "POST",
    }),

  // Replay
  replayAggregate: (aggregateId: string, targetVersion?: number) => {
    const body: Record<string, unknown> = {};
    if (targetVersion) body.target_version = targetVersion;
    return request<Record<string, unknown>>(
      `/replay/${aggregateId}`,
      { method: "POST", body: JSON.stringify(body) }
    );
  },
  replayAll: () =>
    request<Record<string, unknown>>("/replay", { method: "POST" }),

  // Cache
  getCacheStats: () => request<import("../types").SystemMetrics["cache"]>("/cache/stats"),
  invalidateCache: (pattern: string) =>
    request<Record<string, unknown>>(`/cache/invalidate?pattern=${pattern}`, {
      method: "DELETE",
    }),

  // Compare
  compareVersions: (aggregateId: string, v1: number, v2: number) =>
    request<Record<string, unknown>>(
      `/compare/${aggregateId}?version1=${v1}&version2=${v2}`
    ),

  // System
  getSystemStatus: () =>
    request<import("../types").SystemStatus>("/system/status"),
  getSystemMetrics: () =>
    request<import("../types").SystemMetrics>("/system/metrics"),
  getConnections: () =>
    request<import("../types").ConnectionInfo>("/system/connections"),
};
