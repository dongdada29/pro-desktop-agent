import { useState } from "react";
import { invoke } from "@tauri-apps/api/core";
import "./App.css";

function App() {
  const [status, setStatus] = useState("Ready");
  const [loading, setLoading] = useState(false);
  const [screenInfo, setScreenInfo] = useState("");

  async function testConnection() {
    setLoading(true);
    setStatus("Connecting...");
    try {
      const result = await invoke<string>("connect_to_service");
      setStatus(result);
    } catch (error) {
      setStatus(`Error: ${error}`);
    }
    setLoading(false);
  }

  async function testScreenCapture() {
    setLoading(true);
    setStatus("Capturing screen...");
    try {
      const result = await invoke<string>("get_screen_size");
      const data = JSON.parse(result);
      setScreenInfo(`Screen: ${data.width} x ${data.height}`);
      setStatus("Screen size retrieved successfully!");
    } catch (error) {
      setStatus(`Capture Error: ${error}`);
    }
    setLoading(false);
  }

  async function testMouseMove() {
    setLoading(true);
    setStatus("Moving mouse to (100, 100)...");
    try {
      await invoke("mouse_move", { x: 100, y: 100 });
      setStatus("Mouse moved to (100, 100)!");
    } catch (error) {
      setStatus(`Mouse Error: ${error}`);
    }
    setLoading(false);
  }

  return (
    <main className="container">
      <h1>ProDesktop Agent POC</h1>
      <p>Phase 2: Desktop Core Integration</p>

      <div className="row" style={{ gap: "10px", flexWrap: "wrap" }}>
        <button onClick={testConnection} disabled={loading}>
          Test Service Connection
        </button>
        <button onClick={testScreenCapture} disabled={loading}>
          Get Screen Size
        </button>
        <button onClick={testMouseMove} disabled={loading}>
          Move Mouse (100, 100)
        </button>
      </div>

      <p style={{ marginTop: "20px", fontFamily: "monospace" }}>
        Status: {status}
      </p>
      {screenInfo && (
        <p style={{ fontFamily: "monospace", color: "#4ade80" }}>
          {screenInfo}
        </p>
      )}
    </main>
  );
}

export default App;
