import { BrowserRouter, Routes, Route } from "react-router-dom";
import Layout from "./components/Layout";
import Dashboard from "./pages/Dashboard";
import Events from "./pages/Events";
import Timeline from "./pages/Timeline";
import Replay from "./pages/Replay";
import Snapshots from "./pages/Snapshots";
import Consumer from "./pages/Consumer";
import Admin from "./pages/Admin";

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<Layout />}>
          <Route path="/" element={<Dashboard />} />
          <Route path="/events" element={<Events />} />
          <Route path="/timeline" element={<Timeline />} />
          <Route path="/replay" element={<Replay />} />
          <Route path="/snapshots" element={<Snapshots />} />
          <Route path="/consumer" element={<Consumer />} />
          <Route path="/admin" element={<Admin />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
