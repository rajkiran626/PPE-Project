export default function Header({ sessionId, running, done }) {
  const state = running ? 'running' : done ? 'done' : '';
  return (
    <header>
      <div className="logo"><div className="logo-mark">🦺</div><div><div className="logo-text">PPE_MONITOR</div><div className="logo-sub">CONSTRUCTION SAFETY SYSTEM</div></div></div>
      <div className="hdr-right">
        <div className="session-tag">SESSION <span>{sessionId ? sessionId.toUpperCase() : '—'}</span></div>
        <div className={`status-pill ${state}`}><div className="dot" /><span>{running ? 'LIVE' : done ? 'DONE' : 'IDLE'}</span></div>
      </div>
    </header>
  );
}
