import { useApi } from "../hooks/useApi";
import { api } from "../api/client";
import { useWsEvents } from "../components/Layout";
import { StatsCard } from "../components/StatsCard";

export default function Consumer() {
  const { events, isConnected } = useWsEvents();
  const { data: status, loading: statusLoading } = useApi(() =>
    api.getSystemStatus()
  );
  const { data: metrics, loading: metricsLoading } = useApi(() =>
    api.getSystemMetrics()
  );

  const consumerEvents = events.filter(
    (e) => e.type === "CONSUMER_STATUS"
  );

  const loading = statusLoading || metricsLoading;

  return (
    <div className="page consumer-page">
      <h2>Consumer & System Status</h2>

      {loading ? (
        <div className="loading">Loading system status...</div>
      ) : (
        <>
          <div className="stats-grid">
            <StatsCard
              title="Overall Status"
              value={status?.status || "unknown"}
              color={
                status?.status === "healthy" ? "#22c55e" : "#f59e0b"
              }
            />
            <StatsCard
              title="WebSocket"
              value={isConnected ? "Connected" : "Disconnected"}
              subtitle={`${metrics?.websocket.active_connections || 0} active`}
              color={isConnected ? "#22c55e" : "#ef4444"}
            />
            <StatsCard
              title="Total Messages"
              value={metrics?.websocket.total_messages || 0}
              subtitle={`${metrics?.websocket.total_connections || 0} total connections`}
              color="#3b82f6"
            />
            <StatsCard
              title="Cache Hit Rate"
              value={
                metrics
                  ? `${(metrics.cache.hit_rate * 100).toFixed(1)}%`
                  : "--"
              }
              subtitle={`${metrics?.cache.total_operations || 0} operations`}
              color="#8b5cf6"
            />
          </div>

          <div className="status-sections">
            <div className="status-card">
              <h3>Services</h3>
              <table className="status-table">
                <thead>
                  <tr>
                    <th>Service</th>
                    <th>Status</th>
                    <th>Details</th>
                  </tr>
                </thead>
                <tbody>
                  {status &&
                    Object.entries(status.services).map(
                      ([name, svc]) => (
                        <tr key={name}>
                          <td className="service-name">{name}</td>
                          <td>
                            <span
                              className={`status-indicator status-${svc.status}`}
                            >
                              {svc.status}
                            </span>
                          </td>
                          <td>
                            {svc.active_connections !== undefined &&
                              `${svc.active_connections} connections`}
                          </td>
                        </tr>
                      )
                    )}
                </tbody>
              </table>
            </div>

            <div className="status-card">
              <h3>WebSocket Rooms</h3>
              {metrics?.websocket.rooms &&
              Object.keys(metrics.websocket.rooms).length > 0 ? (
                <table className="status-table">
                  <thead>
                    <tr>
                      <th>Room</th>
                      <th>Connections</th>
                    </tr>
                  </thead>
                  <tbody>
                    {Object.entries(metrics.websocket.rooms).map(
                      ([room, count]) => (
                        <tr key={room}>
                          <td className="mono">{room}</td>
                          <td>{count}</td>
                        </tr>
                      )
                    )}
                  </tbody>
                </table>
              ) : (
                <div className="empty-state">No active rooms</div>
              )}
            </div>

            <div className="status-card">
              <h3>Recent Consumer Events</h3>
              <div className="event-list-compact">
                {consumerEvents.slice(0, 10).map((e) => (
                  <div key={e.event_id} className="event-compact">
                    <span className="event-compact-time">
                      {new Date(e.timestamp).toLocaleTimeString()}
                    </span>
                    <span className="event-compact-type">{e.type}</span>
                    <span>{JSON.stringify(e.metadata)}</span>
                  </div>
                ))}
                {consumerEvents.length === 0 && (
                  <div className="empty-state">
                    No consumer events yet
                  </div>
                )}
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
