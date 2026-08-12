import { Activity, BellRing, BrainCircuit, DatabaseZap, Gamepad2, LogOut, RadioTower, Search, ShieldCheck, UsersRound, Zap } from "lucide-react";
import { FormEvent, useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

type User = { id: string; email: string; display_name: string; role: string };
type Session = { token: string; user: User };
type Alert = { id: string; player_id: string | null; category: string; severity: string; title: string; status: string; created_at: string };
type Overview = { players: number; active_players: number; sessions_24h: number; events_24h: number; open_alerts: number; active_models: number; high_risk_players: number; regions: Array<{ region: string; players: number }>; model_health: Array<{ model_type: string; version: string; algorithm: string; metrics: Record<string, number>; status: string }>; recent_alerts: Alert[] };
type Player = { id: string; external_id: string; region: string; platform: string; segment: string; lifetime_value: number; last_seen_at: string; churn_risk: number | null; anomaly_score: number | null };
type Model = { id: string; model_type: string; version: string; algorithm: string; metrics: Record<string, number>; status: string; training_rows: number; trained_at: string };
type View = "overview" | "players" | "models" | "alerts" | "pipeline";
type StreamState = "connecting" | "healthy" | "offline";

const apiRoot = import.meta.env.VITE_API_URL || "/api/v1";
const api = async <T,>(path: string, token?: string, init?: RequestInit): Promise<T> => {
  const response = await fetch(`${apiRoot}${path}`, { ...init, headers: { "Content-Type": "application/json", ...(token ? { Authorization: `Bearer ${token}` } : {}) } });
  if (!response.ok) throw new Error((await response.json().catch(() => null))?.detail ?? "Request failed");
  return response.json() as Promise<T>;
};
const percent = (value: number | null) => value == null ? "—" : `${Math.round(value * 100)}%`;
const compact = (value: number) => new Intl.NumberFormat("en", { notation: value > 9999 ? "compact" : "standard" }).format(value);

function Login({ onLogin }: { onLogin: (session: Session) => void }) {
  const [email, setEmail] = useState("admin@astra-arena.local");
  const [password, setPassword] = useState("AstraArena!2026");
  const [error, setError] = useState("");
  const submit = async (event: FormEvent) => {
    event.preventDefault(); setError("");
    try {
      const result = await api<{ access_token: string; user: User }>("/auth/login", undefined, { method: "POST", body: JSON.stringify({ email, password }) });
      onLogin({ token: result.access_token, user: result.user });
    } catch (caught) { setError(caught instanceof Error ? caught.message : "Login failed"); }
  };
  return <main className="login">
    <section className="login-story"><div className="brand"><span><Gamepad2 /></span><div><strong>AstraArena</strong><small>Game intelligence platform</small></div></div><div className="orb"><BrainCircuit /></div><div className="headline"><p className="eyebrow">Telemetry meets machine learning</p><h1>Understand every match.<br />Protect every player journey.</h1><p>Operational intelligence—from ordered events to explainable predictions.</p></div><div className="proof"><b>96<span>Synthetic players</span></b><b>2<span>Models in service</span></b><b>C + Python<span>Native acceleration</span></b></div></section>
    <section className="login-form"><form onSubmit={(event) => void submit(event)}><ShieldCheck /><p className="eyebrow">Secure console</p><h2>Welcome back</h2><p>Use the preloaded demo account to explore.</p><label>Email<input value={email} onChange={event => setEmail(event.target.value)} /></label><label>Password<input type="password" value={password} onChange={event => setPassword(event.target.value)} /></label>{error && <div className="error">{error}</div>}<button>Enter command center</button><small>Fictional data · synthetic environment</small></form></section>
  </main>;
}

function Sidebar({ view, setView, session, stream, logout }: { view: View; setView: (view: View) => void; session: Session; stream: StreamState; logout: () => void }) {
  const items: Array<[View, string, typeof Activity]> = [["overview", "Command center", Activity], ["players", "Player intelligence", UsersRound], ["models", "Model registry", BrainCircuit], ["alerts", "Risk inbox", BellRing], ["pipeline", "Data pipelines", DatabaseZap]];
  return <aside><div className="brand"><span><Gamepad2 /></span><div><strong>AstraArena</strong><small>ML operations</small></div></div><div className="environment"><i />Production simulator <b>LIVE</b></div><nav>{items.map(([id, label, Icon]) => <button key={id} className={view === id ? "active" : ""} onClick={() => setView(id)}><Icon />{label}</button>)}</nav><div className="side-health"><span><RadioTower />Event stream <b>{stream}</b></span><span><ShieldCheck />Native engine <b>Enabled</b></span></div><div className="identity"><div><strong>{session.user.display_name}</strong><small>{session.user.role.replace("_", " ")}</small></div><button onClick={logout} aria-label="Sign out"><LogOut /></button></div></aside>;
}

function OverviewView({ data }: { data: Overview }) {
  return <div className="stack"><section className="hero"><div><p className="eyebrow">Live operational picture</p><h2>Player systems are stable.</h2><p>Telemetry, feature computation, and inference are flowing.</p></div><div className="signal"><Zap /><b>{compact(data.events_24h)}<span>events / 24h</span></b></div></section><section className="metrics"><article><span>Known players</span><b>{data.players}</b><small>{data.active_players} active this week</small></article><article><span>Sessions · 24h</span><b>{data.sessions_24h}</b><small>Cross-platform sessions</small></article><article><span>Players at risk</span><b>{data.high_risk_players}</b><small>Churn probability ≥ 70%</small></article><article><span>Open alerts</span><b>{data.open_alerts}</b><small>{data.active_models} models serving</small></article></section><section className="grid"><div className="panel"><header><p><span>Distribution</span>Population by region</p><i>Live</i></header><ResponsiveContainer width="100%" height={260}><BarChart data={data.regions}><CartesianGrid stroke="#252b3c" vertical={false} /><XAxis dataKey="region" stroke="#737b91" /><YAxis stroke="#737b91" /><Tooltip contentStyle={{ background: "#151a29", border: "1px solid #30374a" }} /><Bar dataKey="players" fill="#8979ff" radius={[6,6,0,0]} /></BarChart></ResponsiveContainer></div><div className="panel"><header><p><span>Registry health</span>Models in service</p></header><div className="models-mini">{data.model_health.map(model => <article key={model.model_type}><BrainCircuit /><div><b>{model.model_type}</b><span>{model.algorithm}</span></div><i>{model.status}</i></article>)}</div></div></section><div className="panel"><header><p><span>Investigation queue</span>Recent risk signals</p></header><div className="alerts">{data.recent_alerts.map(alert => <article key={alert.id}><BellRing /><div><b>{alert.title}</b><span>{alert.category} · {alert.player_id?.slice(0,8)}</span></div><i>{alert.severity}</i></article>)}</div></div></div>;
}

function PlayersView({ data }: { data: Player[] }) {
  const [search, setSearch] = useState("");
  const shown = data.filter(player => player.external_id.toLowerCase().includes(search.toLowerCase()));
  return <div className="stack"><div className="intro"><div><p className="eyebrow">Behavior intelligence</p><h2>Player population</h2></div><label className="search"><Search /><input placeholder="Search player ID" value={search} onChange={event => setSearch(event.target.value)} /></label></div><div className="panel table"><header><p><span>Feature store snapshot</span>{shown.length} player profiles</p></header><div className="scroll"><table><thead><tr><th>Player</th><th>Segment</th><th>Lifetime value</th><th>Churn risk</th><th>Anomaly score</th></tr></thead><tbody>{shown.map(player => <tr key={player.id}><td><b>{player.external_id}</b><small>{player.region} · {player.platform}</small></td><td><i>{player.segment}</i></td><td>${player.lifetime_value.toFixed(0)}</td><td><div className="risk"><span style={{ width: percent(player.churn_risk) }} />{percent(player.churn_risk)}</div></td><td>{player.anomaly_score?.toFixed(3) ?? "—"}</td></tr>)}</tbody></table></div></div></div>;
}

function ModelsView({ data }: { data: Model[] }) { return <div className="stack"><div className="intro"><div><p className="eyebrow">Machine learning operations</p><h2>Versioned model registry</h2></div></div><div className="model-grid">{data.map(model => <article className="model-card" key={model.id}><header><BrainCircuit /><div><span>{model.model_type} MODEL</span><h3>{model.version}</h3></div><i>{model.status}</i></header><section><span>{model.model_type === "CHURN" ? "ROC AUC" : "Alert threshold"}</span><b>{(model.metrics.roc_auc ?? model.metrics.alert_threshold)?.toFixed(3)}</b><small>{model.training_rows} training rows</small></section><dl><div><dt>Algorithm</dt><dd>{model.algorithm}</dd></div><div><dt>Integrity</dt><dd>SHA-256 verified</dd></div></dl></article>)}</div></div>; }
function AlertsView({ data }: { data: Alert[] }) { return <div className="stack"><div className="intro"><div><p className="eyebrow">Risk operations</p><h2>Investigation inbox</h2></div></div><div className="panel"><header><p><span>Newest first</span>Model-generated signals</p></header><div className="alerts large">{data.map(alert => <article key={alert.id}><BellRing /><div><b>{alert.title}</b><span>{alert.category} · {alert.status}</span></div><i>{alert.severity}</i></article>)}</div></div></div>; }
function PipelineView() {
  const stages = [
    ["Game servers", "Ordered batches"],
    ["Ingestion API", "Validate + dedupe"],
    ["PostgreSQL", "Atomic event store"],
    ["Feature worker", "Durable jobs"],
  ];
  const example = `POST /api/v1/telemetry/batches
Authorization: Bearer <token>

{
  "idempotency_key": "match-6f9814",
  "source": "eu-west-match-server-12",
  "events": [{
    "external_player_id": "ASTRA-0042",
    "session_id": "a95fc1bb-3ad8-52fd-be6d-516c532c24fd",
    "event_type": "combat.damage",
    "sequence": 142,
    "happened_at": "2026-08-12T12:00:00Z",
    "numeric_value": 84.5,
    "payload": { "synthetic": true }
  }]
}`;
  return <div className="stack"><div className="intro"><div><p className="eyebrow">Data engineering</p><h2>Telemetry ingestion</h2></div></div><div className="pipeline">{stages.map(([name, description], index) => <div key={name}><span>{index + 1}</span><b>{name}</b><small>{description}</small></div>)}</div><div className="panel code"><header><p><span>Example contract</span>Idempotent event batch</p></header><pre>{example}</pre></div></div>;
}

export function App() {
  const [session, setSession] = useState<Session | null>(null), [view, setView] = useState<View>("overview");
  const [overview, setOverview] = useState<Overview | null>(null), [players, setPlayers] = useState<Player[]>([]), [models, setModels] = useState<Model[]>([]), [alerts, setAlerts] = useState<Alert[]>([]);
  const [stream, setStream] = useState<StreamState>("offline");
  const [loadError, setLoadError] = useState("");
  useEffect(() => {
    if (!session) return;
    let active = true, reconnect: number | undefined, socket: WebSocket | undefined, attempts = 0;
    const refresh = async () => {
      try {
        await Promise.all([api<Overview>("/overview", session.token).then(setOverview), api<Player[]>("/players", session.token).then(setPlayers), api<Model[]>("/models", session.token).then(setModels), api<Alert[]>("/alerts", session.token).then(setAlerts)]);
        if (active) setLoadError("");
      } catch (caught) {
        if (active) setLoadError(caught instanceof Error ? caught.message : "Unable to load operational data");
      }
    };
    const connect = () => {
      setStream("connecting");
      const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
      const streamRoot = import.meta.env.VITE_WS_URL || `${protocol}//${window.location.host}/api/v1/live`;
      socket = new WebSocket(`${streamRoot}?token=${encodeURIComponent(session.token)}`);
      socket.onopen = () => { attempts = 0; setStream("healthy"); };
      socket.onmessage = (message) => {
        try {
          const event = JSON.parse(String(message.data)) as { type?: string };
          if (event.type !== "connected") void refresh();
        } catch { /* Ignore malformed notification; REST state remains authoritative. */ }
      };
      socket.onclose = () => { if (!active) return; setStream("offline"); attempts += 1; reconnect = window.setTimeout(connect, Math.min(1000 * 2 ** attempts, 10000)); };
      socket.onerror = () => socket?.close();
    };
    void refresh();
    connect();
    return () => { active = false; if (reconnect) window.clearTimeout(reconnect); socket?.close(); };
  }, [session]);
  if (!session) return <Login onLogin={setSession} />;
  return <div className="shell"><Sidebar view={view} setView={setView} session={session} stream={stream} logout={() => setSession(null)} /><main className="content"><header className="top"><div><p className="eyebrow">AstraArena / {view}</p><h1>{view === "overview" ? "Command center" : view}</h1></div><span><i />Event stream {stream}</span></header><div className="page">{!overview ? <div className="loading">{loadError || "Synchronizing operational data…"}</div> : view === "overview" ? <OverviewView data={overview} /> : view === "players" ? <PlayersView data={players} /> : view === "models" ? <ModelsView data={models} /> : view === "alerts" ? <AlertsView data={alerts} /> : <PipelineView />}</div></main></div>;
}
