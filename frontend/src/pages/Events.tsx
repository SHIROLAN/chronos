import { useState } from "react";
import { useApi } from "../hooks/useApi";
import { api } from "../api/client";
import { SeverityBadge } from "../components/SeverityBadge";
import { formatDistanceToNow } from "date-fns";
import type { DomainEvent } from "../types";

const EVENT_TYPES = [
  "",
  "PRODUCT_CREATED",
  "PRODUCT_UPDATED",
  "PRODUCT_DELETED",
  "PRODUCT_RESTORED",
];

export default function Events() {
  const [eventType, setEventType] = useState("");
  const [aggregateId, setAggregateId] = useState("");
  const [selectedEvent, setSelectedEvent] =
    useState<DomainEvent | null>(null);

  const { data: events, loading, refetch } = useApi(
    () =>
      api.getEvents({
        event_type: eventType || undefined,
        aggregate_id: aggregateId || undefined,
        limit: 100,
      }),
    [eventType, aggregateId]
  );

  const { data: eventDetail, loading: detailLoading } = useApi(
    () =>
      selectedEvent ? api.getEvent(selectedEvent.event_id) : Promise.resolve(null),
    [selectedEvent?.event_id]
  );

  return (
    <div className="page events-page">
      <h2>Event Store</h2>

      <div className="filters-bar">
        <select
          value={eventType}
          onChange={(e) => setEventType(e.target.value)}
        >
          <option value="">All Types</option>
          {EVENT_TYPES.filter(Boolean).map((t) => (
            <option key={t} value={t}>
              {t}
            </option>
          ))}
        </select>
        <input
          type="text"
          placeholder="Aggregate ID (e.g. PRD-0001)"
          value={aggregateId}
          onChange={(e) => setAggregateId(e.target.value)}
        />
        <button onClick={() => refetch()} className="btn-primary">
          Refresh
        </button>
      </div>

      <div className="events-layout">
        <div className="events-table-container">
          {loading ? (
            <div className="loading">Loading events...</div>
          ) : (
            <table className="events-table">
              <thead>
                <tr>
                  <th>Type</th>
                  <th>Aggregate</th>
                  <th>Version</th>
                  <th>Timestamp</th>
                  <th>User</th>
                </tr>
              </thead>
              <tbody>
                {events?.map((e) => (
                  <tr
                    key={e.event_id}
                    onClick={() => setSelectedEvent(e)}
                    className={
                      selectedEvent?.event_id === e.event_id ? "selected" : ""
                    }
                  >
                    <td>
                      <SeverityBadge
                        severity={
                          e.event_type.includes("DELETED")
                            ? "WARNING"
                            : e.event_type.includes("RESTORED")
                              ? "SUCCESS"
                              : "INFO"
                        }
                      />{" "}
                      {e.event_type}
                    </td>
                    <td className="mono">{e.aggregate_id}</td>
                    <td>{e.version}</td>
                    <td>
                      {formatDistanceToNow(new Date(e.timestamp), {
                        addSuffix: true,
                      })}
                    </td>
                    <td>{e.user_id}</td>
                  </tr>
                ))}
                {events?.length === 0 && (
                  <tr>
                    <td colSpan={5} className="empty-row">
                      No events found
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          )}
        </div>

        <div className="event-detail">
          {selectedEvent ? (
            <div className="detail-card">
              <h3>Event Detail</h3>
              {detailLoading ? (
                <div className="loading">Loading...</div>
              ) : (
                <dl className="detail-list">
                  <dt>Event ID</dt>
                  <dd className="mono">
                    {eventDetail?.event_id || selectedEvent.event_id}
                  </dd>
                  <dt>Type</dt>
                  <dd>{selectedEvent.event_type}</dd>
                  <dt>Aggregate</dt>
                  <dd className="mono">{selectedEvent.aggregate_id}</dd>
                  <dt>Version</dt>
                  <dd>{selectedEvent.version}</dd>
                  <dt>Timestamp</dt>
                  <dd>{new Date(selectedEvent.timestamp).toLocaleString()}</dd>
                  <dt>Correlation ID</dt>
                  <dd className="mono">{selectedEvent.correlation_id}</dd>
                  <dt>Trace ID</dt>
                  <dd className="mono">{selectedEvent.trace_id}</dd>
                  <dt>User</dt>
                  <dd>{selectedEvent.user_id}</dd>
                  <dt>Payload</dt>
                  <dd>
                    <pre>{JSON.stringify(selectedEvent.payload, null, 2)}</pre>
                  </dd>
                  <dt>Metadata</dt>
                  <dd>
                    <pre>{JSON.stringify(selectedEvent.metadata, null, 2)}</pre>
                  </dd>
                </dl>
              )}
            </div>
          ) : (
            <div className="detail-empty">
              Select an event to view details
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
