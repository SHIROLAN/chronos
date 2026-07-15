import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
} from "recharts";
import { useWsEvents } from "../components/Layout";
import { EventFeed } from "../components/EventFeed";
import { StatsCard } from "../components/StatsCard";
import { useApi } from "../hooks/useApi";
import { api } from "../api/client";
import type { DashboardEvent } from "../types";

const SEVERITY_COLORS: Record<string, string> = {
  INFO: "#3b82f6",
  SUCCESS: "#22c55e",
  WARNING: "#f59e0b",
  ERROR: "#ef4444",
};

function buildEventTypeData(events: DashboardEvent[]) {
  const counts: Record<string, number> = {};
  for (const e of events) {
    counts[e.type] = (counts[e.type] || 0) + 1;
  }
  return Object.entries(counts)
    .map(([name, value]) => ({ name: name.replace("PRODUCT_", ""), value }))
    .sort((a, b) => b.value - a.value);
}

function buildSeverityData(events: DashboardEvent[]) {
  const counts: Record<string, number> = {};
  for (const e of events) {
    counts[e.severity] = (counts[e.severity] || 0) + 1;
  }
  return Object.entries(counts).map(([name, value]) => ({
    name,
    value,
    fill: SEVERITY_COLORS[name] || "#666",
  }));
}

function buildTimelineData(events: DashboardEvent[]) {
  const buckets: Record<string, number> = {};
  const now = Date.now();
  for (const e of events) {
    const diff = (now - new Date(e.timestamp).getTime()) / 60000;
    const bucket = Math.floor(diff / 5) * 5;
    const label = `-${bucket}m`;
    buckets[label] = (buckets[label] || 0) + 1;
  }
  return Object.entries(buckets)
    .slice(0, 12)
    .reverse()
    .map(([time, count]) => ({ time, count }));
}

export default function Dashboard() {
  const { events, isConnected } = useWsEvents();
  const { data: metrics } = useApi(() => api.getSystemMetrics());

  const eventTypeData = buildEventTypeData(events);
  const severityData = buildSeverityData(events);
  const timelineData = buildTimelineData(events);

  const errorCount = events.filter((e) => e.severity === "ERROR").length;
  const warningCount = events.filter((e) => e.severity === "WARNING").length;

  return (
    <div className="page dashboard-page">
      <h2>Dashboard</h2>

      <div className="stats-grid">
        <StatsCard
          title="Total Events"
          value={events.length}
          color="#3b82f6"
        />
        <StatsCard
          title="Connection"
          value={isConnected ? "Live" : "Offline"}
          subtitle={isConnected ? "WebSocket active" : "Reconnecting..."}
          color={isConnected ? "#22c55e" : "#ef4444"}
        />
        <StatsCard
          title="Errors"
          value={errorCount}
          subtitle={`${warningCount} warnings`}
          color="#ef4444"
        />
        <StatsCard
          title="Uptime"
          value={
            metrics
              ? `${Math.floor(metrics.uptime_seconds / 60)}m`
              : "--"
          }
          subtitle={
            metrics
              ? `Cache hit: ${(metrics.cache.hit_rate * 100).toFixed(0)}%`
              : "Loading..."
          }
          color="#8b5cf6"
        />
      </div>

      <div className="charts-grid">
        <div className="chart-card">
          <h3>Event Types</h3>
          {eventTypeData.length > 0 ? (
            <ResponsiveContainer width="100%" height={250}>
              <BarChart data={eventTypeData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#333" />
                <XAxis dataKey="name" tick={{ fill: "#aaa", fontSize: 11 }} />
                <YAxis tick={{ fill: "#aaa", fontSize: 11 }} />
                <Tooltip
                  contentStyle={{
                    background: "#1a1a2e",
                    border: "1px solid #333",
                  }}
                />
                <Bar dataKey="value" fill="#3b82f6" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <div className="chart-empty">No data yet</div>
          )}
        </div>

        <div className="chart-card">
          <h3>Severity Distribution</h3>
          {severityData.length > 0 ? (
            <ResponsiveContainer width="100%" height={250}>
              <PieChart>
                <Pie
                  data={severityData}
                  dataKey="value"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  outerRadius={80}
                  label={({ name, percent }: { name?: string; percent?: number }) =>
                    `${name || ""} ${((percent || 0) * 100).toFixed(0)}%`
                  }
                >
                  {severityData.map((entry, i) => (
                    <Cell key={i} fill={entry.fill} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{
                    background: "#1a1a2e",
                    border: "1px solid #333",
                  }}
                />
              </PieChart>
            </ResponsiveContainer>
          ) : (
            <div className="chart-empty">No data yet</div>
          )}
        </div>

        <div className="chart-card">
          <h3>Event Activity (5min buckets)</h3>
          {timelineData.length > 0 ? (
            <ResponsiveContainer width="100%" height={250}>
              <BarChart data={timelineData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#333" />
                <XAxis dataKey="time" tick={{ fill: "#aaa", fontSize: 11 }} />
                <YAxis tick={{ fill: "#aaa", fontSize: 11 }} />
                <Tooltip
                  contentStyle={{
                    background: "#1a1a2e",
                    border: "1px solid #333",
                  }}
                />
                <Bar dataKey="count" fill="#22c55e" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <div className="chart-empty">No data yet</div>
          )}
        </div>
      </div>

      <EventFeed events={events} />
    </div>
  );
}
