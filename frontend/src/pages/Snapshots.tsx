import { useState } from "react";
import { useApi } from "../hooks/useApi";
import { api } from "../api/client";
import { formatDistanceToNow } from "date-fns";
import type { Snapshot } from "../types";

export default function Snapshots() {
  const [aggregateId, setAggregateId] = useState("");
  const {
    data: snapshots,
    loading,
    refetch,
  } = useApi(() => api.getSnapshots(aggregateId || undefined), [aggregateId]);

  const [createResult, setCreateResult] = useState<string | null>(null);
  const [creating, setCreating] = useState(false);

  const handleCreate = async () => {
    if (!aggregateId) return;
    setCreating(true);
    setCreateResult(null);
    try {
      await api.createSnapshot(aggregateId);
      setCreateResult(`Snapshot created for ${aggregateId}`);
      refetch();
    } catch (err) {
      setCreateResult(
        `Error: ${err instanceof Error ? err.message : "Failed"}`
      );
    } finally {
      setCreating(false);
    }
  };

  const handleRestore = async (snapshotId: string) => {
    try {
      await api.restoreSnapshot(snapshotId);
      refetch();
    } catch (err) {
      alert(
        `Restore failed: ${err instanceof Error ? err.message : "Unknown error"}`
      );
    }
  };

  return (
    <div className="page snapshots-page">
      <h2>Snapshots</h2>

      <div className="snapshot-controls">
        <input
          type="text"
          placeholder="Filter by Aggregate ID"
          value={aggregateId}
          onChange={(e) => setAggregateId(e.target.value)}
        />
        <button
          onClick={handleCreate}
          className="btn-primary"
          disabled={creating || !aggregateId}
        >
          {creating ? "Creating..." : "Create Snapshot"}
        </button>
        <button onClick={() => refetch()} className="btn-secondary">
          Refresh
        </button>
      </div>
      {createResult && <div className="info-banner">{createResult}</div>}

      {loading ? (
        <div className="loading">Loading snapshots...</div>
      ) : (
        <div className="snapshots-grid">
          {snapshots?.map((snap) => (
            <SnapshotCard
              key={snap.snapshot_id}
              snapshot={snap}
              onRestore={handleRestore}
            />
          ))}
          {snapshots?.length === 0 && (
            <div className="empty-state">
              No snapshots found. Create one above.
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function SnapshotCard({
  snapshot,
  onRestore,
}: {
  snapshot: Snapshot;
  onRestore: (id: string) => void;
}) {
  return (
    <div className="snapshot-card">
      <div className="snapshot-header">
        <span className="mono">{snapshot.aggregate_id}</span>
        <span className="snapshot-version">v{snapshot.version}</span>
      </div>
      <div className="snapshot-meta">
        <span>
          Created{" "}
          {formatDistanceToNow(new Date(snapshot.created_at), {
            addSuffix: true,
          })}
        </span>
      </div>
      <pre className="snapshot-data">
        {JSON.stringify(snapshot.data, null, 2)}
      </pre>
      <button
        onClick={() => onRestore(snapshot.snapshot_id)}
        className="btn-secondary"
      >
        Restore
      </button>
    </div>
  );
}
