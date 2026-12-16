import { useEffect, useState } from "react";

type Asset = { asset_id: string; points: number };
type Alert = { alert_id: string; asset_id: string; severity: string; anomaly_score: number; status: string; explanation: string[] };

const API = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

export default function App() {
  const [assets, setAssets] = useState<Asset[]>([]);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [status, setStatus] = useState("Connecting…");

  async function refresh() {
    try {
      const [a, l, h] = await Promise.all([
        fetch(`${API}/api/v1/assets`).then(r => r.json()),
        fetch(`${API}/api/v1/alerts`).then(r => r.json()),
        fetch(`${API}/health`).then(r => r.json())
      ]);
      setAssets(a); setAlerts(l); setStatus(h.status);
    } catch { setStatus("API unavailable"); }
  }

  useEffect(() => { refresh(); const id = window.setInterval(refresh, 10000); return () => window.clearInterval(id); }, []);

  return <main>
    <header><div><p className="eyebrow">PETROPALATOOS · INDUSTRIAL AI</p><h1>SteelMind AI</h1><p>Steel asset health & predictive maintenance</p></div><span className="status">{status}</span></header>
    <section className="grid">
      <article><span>Registered assets</span><strong>{assets.length}</strong></article>
      <article><span>Telemetry observations</span><strong>{assets.reduce((n,a)=>n+a.points,0)}</strong></article>
      <article><span>Open alerts</span><strong>{alerts.filter(a=>a.status==="open").length}</strong></article>
    </section>
    <section className="panel"><h2>Asset registry</h2>{assets.length ? <table><thead><tr><th>Asset ID</th><th>Points received</th></tr></thead><tbody>{assets.map(a=><tr key={a.asset_id}><td>{a.asset_id}</td><td>{a.points}</td></tr>)}</tbody></table> : <p className="muted">No telemetry yet. Connect a synthetic CSV or approved read-only plant feed.</p>}</section>
    <section className="panel"><h2>Condition alerts</h2>{alerts.length ? alerts.map(a=><div className="alert" key={a.alert_id}><b>{a.asset_id}</b><span>{a.severity}</span><small>{a.explanation.join(" · ")}</small></div>) : <p className="muted">No alerts. This dashboard is advisory-only.</p>}</section>
    <footer>Read-only MVP · No PLC/DCS write access · Synthetic data must be labelled as synthetic</footer>
  </main>;
}
