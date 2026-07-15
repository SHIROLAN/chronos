import { useState } from "react";
import { useApi } from "../hooks/useApi";
import { api } from "../api/client";
import type { DomainEvent } from "../types";
import { formatDistanceToNow } from "date-fns";

const SEVERITY_COLORS: Record<string, string> = {
  PRODUCT_CREATED: "#22c55e",
  PRODUCT_UPDATED: "#3b82f6",
  PRODUCT_DELETED: "#ef4444",
  PRODUCT_RESTORED: "#f59e0b",
  SNAPSHOT_CREATED: "#8b5cf6",
};

export default function Timeline() {
  const [aggregateId, setAggregateId] = useState("PRD-0001");
  const [history, setHistory] = useState<DomainEvent[] | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetchHistory = async () => {
    setLoading(true);
    setError(null);
    try {
      const events = await api.getEventHistory(aggregateId);
      setHistory(events);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load");
    } finally {
      setLoading(false);
    }
  };

  // Also fetch all events for the overview timeline
  const { data: allEvents } = useApi(() => api.getEvents({ limit: 200 }));

  const timelineEvents = history || allEvents || [];

  return (
    <div className="page timeline-page">
      <h2>Event Timeline</h2>

      <div className="timeline-controls">
        <input
          type="text"
          placeholder="Aggregate ID (e.g. PRD-0001)"
          value={aggregateId}
          onChange={(e) => setAggregateId(e.target.value)}
        />
        <button onClick={fetchHistory} className="btn-primary">
          Load History
        </button>
      </div>

      {loading && <div className="loading">Loading timeline...</div>}
      {error && <div className="error-banner">{error}</div>}

      <div className="timeline-container">
        <div className="timeline-line" />
        {timelineEvents.map((event, idx) => (
          <TimelineNode key={event.event_id} event={event} index={idx} />
        ))}
        {timelineEvents.length === 0 && !loading && (
          <div className="timeline-empty">
            No events to display. Try loading history for an aggregate.
          </div>
        )}
      </div>
    </div>
  );
}

function TimelineNode({
  event,
  index,
}: {
  event: DomainEvent;
  index: number;
}) {
  const isLeft = index % 2 === 0;
  const color = SEVERITY_COLORS[event.event_type] || "#666";

  return (
    <div className={`timeline-node ${isLeft ? "left" : "right"}`}>
      <div className="timeline-dot" style={{ background: color }} />
      <div className="timeline-card">
        <div className="timeline-card-header">
          <span className="timeline-card-type">{event.event_type}</span>
          <span className="timeline-card-version">v{event.version}</span>
        </div>
        <div className="timeline-card-body">
          <div className="timeline-card-id mono">{event.aggregate_id}</div>
          <div className="timeline-card-time">
            {formatDistanceToNow(new Date(event.timestamp), {
              addSuffix: true,
            })}
          </div>
        </div>
        <div className="timeline-card-meta">
          <span>User: {event.user_id}</span>
          {Object.keys(event.payload || {}).length > 0 && (
            <details>
              <summary>Payload</summary>
              <pre>{JSON.stringify(event.payload, null, 2)}</pre>
            </details>
          )}
        </div>
      </div>
    </div>
  );
}
