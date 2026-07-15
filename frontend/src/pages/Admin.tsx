import { useState } from "react";
import { useApi } from "../hooks/useApi";
import { api } from "../api/client";
import { StatsCard } from "../components/StatsCard";

export default function Admin() {
  const {
    data: metrics,
    refetch: refetchMetrics,
  } = useApi(() => api.getSystemMetrics());

  const [cachePattern, setCachePattern] = useState("product:*");
  const [cacheResult, setCacheResult] = useState<string | null>(null);
  const [invalidating, setInvalidating] = useState(false);

  const [compareAgg, setCompareAgg] = useState("PRD-0001");
  const [compareV1, setCompareV1] = useState("1");
  const [compareV2, setCompareV2] = useState("2");
  const [compareResult, setCompareResult] = useState<Record<string, unknown> | null>(null);
  const [comparing, setComparing] = useState(false);

  const handleInvalidateCache = async () => {
    setInvalidating(true);
    setCacheResult(null);
    try {
      await api.invalidateCache(cachePattern);
      setCacheResult("Cache invalidated successfully");
      refetchMetrics();
    } catch (err) {
      setCacheResult(
        `Error: ${err instanceof Error ? err.message : "Failed"}`
      );
    } finally {
      setInvalidating(false);
    }
  };

  const handleCompare = async () => {
    setComparing(true);
    setCompareResult(null);
    try {
      const res = await api.compareVersions(
        compareAgg,
        parseInt(compareV1),
        parseInt(compareV2)
      );
      setCompareResult(res);
    } catch (err) {
      setCompareResult({
        error: err instanceof Error ? err.message : "Failed",
      });
    } finally {
      setComparing(false);
    }
  };

  return (
    <div className="page admin-page">
      <h2>Admin Panel</h2>

      <div className="stats-grid">
        <StatsCard
          title="Uptime"
          value={
            metrics
              ? `${Math.floor(metrics.uptime_seconds / 3600)}h ${Math.floor((metrics.uptime_seconds % 3600) / 60)}m`
              : "--"
          }
          color="#3b82f6"
        />
        <StatsCard
          title="Cache Operations"
          value={metrics?.cache.total_operations || 0}
          subtitle={`L1: ${metrics?.cache.l1_size || 0} | L2: ${metrics?.cache.l2_size || 0}`}
          color="#22c55e"
        />
        <StatsCard
          title="Broadcasts"
          value={metrics?.broadcaster.total_broadcasts || 0}
          color="#8b5cf6"
        />
        <StatsCard
          title="WS Connections"
          value={metrics?.websocket.active_connections || 0}
          subtitle={`${metrics?.websocket.total_connections || 0} total`}
          color="#f59e0b"
        />
      </div>

      <div className="admin-sections">
        <div className="admin-card">
          <h3>Cache Management</h3>
          <div className="admin-form">
            <input
              type="text"
              placeholder="Pattern (e.g. product:*)"
              value={cachePattern}
              onChange={(e) => setCachePattern(e.target.value)}
            />
            <button
              onClick={handleInvalidateCache}
              className="btn-danger"
              disabled={invalidating}
            >
              {invalidating ? "Invalidating..." : "Invalidate Cache"}
            </button>
          </div>
          {cacheResult && <div className="info-banner">{cacheResult}</div>}

          <div className="cache-stats">
            <h4>Cache Statistics</h4>
            {metrics?.cache ? (
              <table className="status-table">
                <tbody>
                  <tr>
                    <td>Hits</td>
                    <td>{metrics.cache.hits}</td>
                  </tr>
                  <tr>
                    <td>Misses</td>
                    <td>{metrics.cache.misses}</td>
                  </tr>
                  <tr>
                    <td>Hit Rate</td>
                    <td>
                      {(metrics.cache.hit_rate * 100).toFixed(1)}%
                    </td>
                  </tr>
                  <tr>
                    <td>L1 Size</td>
                    <td>{metrics.cache.l1_size}</td>
                  </tr>
                  <tr>
                    <td>L2 Size</td>
                    <td>{metrics.cache.l2_size}</td>
                  </tr>
                </tbody>
              </table>
            ) : (
              <div className="loading">Loading...</div>
            )}
          </div>
        </div>

        <div className="admin-card">
          <h3>Version Compare</h3>
          <p className="description">
            Compare two versions of an aggregate to see the diff.
          </p>
          <div className="admin-form">
            <input
              type="text"
              placeholder="Aggregate ID"
              value={compareAgg}
              onChange={(e) => setCompareAgg(e.target.value)}
            />
            <input
              type="number"
              placeholder="Version 1"
              value={compareV1}
              onChange={(e) => setCompareV1(e.target.value)}
              min={1}
            />
            <input
              type="number"
              placeholder="Version 2"
              value={compareV2}
              onChange={(e) => setCompareV2(e.target.value)}
              min={1}
            />
            <button
              onClick={handleCompare}
              className="btn-primary"
              disabled={comparing}
            >
              {comparing ? "Comparing..." : "Compare"}
            </button>
          </div>
          {compareResult && (
            <div className="compare-result">
              <pre>{JSON.stringify(compareResult, null, 2)}</pre>
            </div>
          )}
        </div>
      </div>

      <div className="admin-card full-width">
        <h3>Raw System Metrics</h3>
        <button onClick={() => refetchMetrics()} className="btn-secondary">
          Refresh
        </button>
        <pre className="metrics-raw">
          {metrics ? JSON.stringify(metrics, null, 2) : "Loading..."}
        </pre>
      </div>
    </div>
  );
}
