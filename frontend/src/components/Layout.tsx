import { NavLink, Outlet } from "react-router-dom";
import { useWebSocket } from "../hooks/useWebSocket";
import { createContext, useContext } from "react";
import type { DashboardEvent } from "../types";

interface WsContextValue {
  events: DashboardEvent[];
  isConnected: boolean;
}

export const WsContext = createContext<WsContextValue>({
  events: [],
  isConnected: false,
});

export function useWsEvents() {
  return useContext(WsContext);
}

const navItems = [
  { to: "/", label: "Dashboard", icon: "📊" },
  { to: "/events", label: "Events", icon: "📋" },
  { to: "/timeline", label: "Timeline", icon: "⏱" },
  { to: "/replay", label: "Replay", icon: "🔄" },
  { to: "/snapshots", label: "Snapshots", icon: "📸" },
  { to: "/consumer", label: "Consumer", icon: "📡" },
  { to: "/admin", label: "Admin", icon: "⚙" },
];

export default function Layout() {
  const { events, isConnected } = useWebSocket({
    room: "dashboard",
    maxReconnectAttempts: 50,
  });

  return (
    <WsContext.Provider value={{ events, isConnected }}>
      <div className="app-layout">
        <aside className="sidebar">
          <div className="sidebar-header">
            <h1 className="sidebar-title">Chronos</h1>
            <div
              className={`ws-status ${isConnected ? "connected" : "disconnected"}`}
            >
              <span className="ws-dot" />
              {isConnected ? "Live" : "Offline"}
            </div>
          </div>
          <nav className="sidebar-nav">
            {navItems.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === "/"}
                className={({ isActive }) =>
                  `nav-item ${isActive ? "active" : ""}`
                }
              >
                <span className="nav-icon">{item.icon}</span>
                <span className="nav-label">{item.label}</span>
              </NavLink>
            ))}
          </nav>
          <div className="sidebar-footer">
            <small>
              {events.length} event{events.length !== 1 ? "s" : ""} received
            </small>
          </div>
        </aside>
        <main className="main-content">
          <Outlet />
        </main>
      </div>
    </WsContext.Provider>
  );
}
