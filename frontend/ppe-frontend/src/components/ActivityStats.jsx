export default function ActivityStats({ status, report, running, error }) {
  const summary = report?.summary || {};
  return <>
    <section className="rail-section stats-section"><div className="stats-strip">
      <div className="stat"><div className="stat-n">{summary.total_violations ?? '—'}</div><div className="stat-lbl">VIOLATIONS</div></div>
      <div className="stat"><div className="stat-n r">{summary.no_helmet ?? '—'}</div><div className="stat-lbl">NO HELMET</div></div>
      <div className="stat"><div className="stat-n o">{summary.no_vest ?? '—'}</div><div className="stat-lbl">NO VEST</div></div>
    </div></section>
    <div className="log-wrap"><div className="eyebrow log-title">ACTIVITY LOG</div><div className="log-box">
      <span className="l-info">System ready. Select a source and start inference.</span>
      {status?.session_id && <><br /><span className="l-ok">Session {status.session_id} started</span></>}
      {error && <><br /><span className="l-viol">{error}</span></>}
      {running && <><br /><span className="l-info">Polling live status…</span></>}
    </div></div>
  </>;
}
