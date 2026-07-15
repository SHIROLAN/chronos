import { useState } from "react";
import { api } from "../api/client";

interface ReplayResult {
  success?: boolean;
  aggregate_id?: string;
  replayed_events?: number;
  final_version?: number;
  error?: string;
}

export default function Replay() {
  const [aggregateId, setAggregateId] = useState("PRD-0001");
  const [targetVersion, setTargetVersion] = useState("");
  const [result, setResult] = useState<ReplayResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [replayAllResult, setReplayAllResult] =
    useState<ReplayResult | null>(null);
  const [replayAllLoading, setReplayAllLoading] = useState(false);

  const handleReplay = async () => {
    setLoading(true);
    setResult(null);
    try {
      const tv = targetVersion ? parseInt(targetVersion) : undefined;
      const res = await api.replayAggregate(aggregateId, tv);
      setResult(res as ReplayResult);
    } catch (err) {
      setResult({
        error: err instanceof Error ? err.message : "Replay failed",
      });
    } finally {
      setLoading(false);
    }
  };

  const handleReplayAll = async () => {
    setReplayAllLoading(true);
    setReplayAllResult(null);
    try {
      const res = await api.replayAll();
      setReplayAllResult(res as ReplayResult);
    } catch (err) {
      setReplayAllResult({
        error: err instanceof Error ? err.message : "Replay all failed",
      });
    } finally {
      setReplayAllLoading(false);
    }
  };

  return (
    <div className="page replay-page">
      <h2>Event Replay</h2>

      <div className="replay-sections">
        <div className="replay-card">
          <h3>Replay Aggregate</h3>
          <p className="description">
            Replay all events for a specific aggregate to rebuild its state.
          </p>
          <div className="replay-form">
            <input
              type="text"
              placeholder="Aggregate ID (e.g. PRD-0001)"
              value={aggregateId}
              onChange={(e) => setAggregateId(e.target.value)}
            />
            <input
              type="number"
              placeholder="Target version (optional)"
              value={targetVersion}
              onChange={(e) => setTargetVersion(e.target.value)}
              min={1}
            />
            <button
              onClick={handleReplay}
              className="btn-primary"
              disabled={loading || !aggregateId}
            >
              {loading ? "Replaying..." : "Replay"}
            </button>
          </div>
          {result && (
            <div
              className={`result-card ${result.error ? "error" : "success"}`}
            >
              {result.error ? (
                <div className="result-error">{result.error}</div>
              ) : (
                <dl className="result-details">
                  <dt>Aggregate</dt>
                  <dd className="mono">{result.aggregate_id}</dd>
                  <dt>Events Replayed</dt>
                  <dd>{result.replayed_events}</dd>
                  <dt>Final Version</dt>
                  <dd>{result.final_version}</dd>
                </dl>
              )}
            </div>
          )}
        </div>

        <div className="replay-card">
          <h3>Replay All Aggregates</h3>
          <p className="description">
            Replay events for all known aggregates. Use with caution in
            production.
          </p>
          <button
            onClick={handleReplayAll}
            className="btn-danger"
            disabled={replayAllLoading}
          >
            {replayAllLoading ? "Replaying All..." : "Replay All"}
          </button>
          {replayAllResult && (
            <div
              className={`result-card ${
                replayAllResult.error ? "error" : "success"
              }`}
            >
              {replayAllResult.error ? (
                <div className="result-error">{replayAllResult.error}</div>
              ) : (
                <pre>{JSON.stringify(replayAllResult, null, 2)}</pre>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
