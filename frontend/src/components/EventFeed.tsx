import type { DashboardEvent } from "../types";

const severityColors: Record<string, string> = {
  INFO: "#3b82f6",
  SUCCESS: "#22c55e",
  WARNING: "#f59e0b",
  ERROR: "#ef4444",
};

const typeIcons: Record<string, string> = {
  PRODUCT_CREATED: "➕",
  PRODUCT_UPDATED: "✏️",
  PRODUCT_DELETED: "🗑",
  PRODUCT_REPLAYED: "🔄",
  PRODUCT_RESTORED: "⏪",
  SNAPSHOT_CREATED: "📸",
  CACHE_UPDATED: "💾",
  CONSUMER_STATUS: "📡",
  SYSTEM_STATUS: "🏥",
};

export function EventFeed({
  events,
  maxItems = 50,
}: {
  events: DashboardEvent[];
  maxItems?: number;
}) {
  return (
    <div className="event-feed">
      <h3>Live Event Feed</h3>
      <div className="feed-list">
        {events.slice(0, maxItems).map((event) => (
          <EventFeedItem key={event.event_id} event={event} />
        ))}
        {events.length === 0 && (
          <div className="feed-empty">Waiting for events...</div>
        )}
      </div>
    </div>
  );
}

function EventFeedItem({ event }: { event: DashboardEvent }) {
  const time = new Date(event.timestamp).toLocaleTimeString();
  return (
    <div
      className="feed-item"
      style={{ borderLeftColor: severityColors[event.severity] || "#666" }}
    >
      <div className="feed-item-header">
        <span className="feed-icon">{typeIcons[event.type] || "📌"}</span>
        <span className="feed-type">{event.type}</span>
        <span className="feed-severity" data-severity={event.severity}>
          {event.severity}
        </span>
        <span className="feed-time">{time}</span>
      </div>
      <div className="feed-item-body">
        {event.aggregate && (
          <span className="feed-aggregate">{event.aggregate}</span>
        )}
        {event.version > 0 && (
          <span className="feed-version">v{event.version}</span>
        )}
        {event.duration_ms !== undefined && event.duration_ms > 0 && (
          <span className="feed-duration">{event.duration_ms.toFixed(1)}ms</span>
        )}
      </div>
    </div>
  );
}
