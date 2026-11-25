import { annotatedVideoUrl } from '../services/api';

const fmt = (value) => value ? new Date(value).toLocaleString() : '—';

export default function ReportWorkspace({ reports, selected, onSelect, loading, onRefresh }) {
  const summary = selected?.summary || {};
  const violations = selected?.violations || [];

  function downloadJson(report) {
    const blob = new Blob([JSON.stringify(report, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `report_${report.session_id}_${report.final ? 'final' : 'interval'}.json`;
    link.click();
    URL.revokeObjectURL(url);
  }

  return <div className="panel on"><div className="report-panel">
    <div className="rp-left"><div className="pane-header"><div className="pane-title">SAVED REPORTS</div><button className="btn-sm" onClick={onRefresh}>↻ Refresh</button></div>
      <div className="report-list">{loading ? <div className="empty-list">Loading reports…</div> : !reports.length ? <div className="empty-list">No reports yet.</div> : reports.map((report, index) => {
        const final = report.filename.includes('final');
        const active = selected?.session_id && report.filename === selected.filename;
        return <button key={report.filename} className={`report-item ${index === 0 && !active ? '' : active ? 'active' : ''}`} onClick={() => onSelect(report.filename)}>
          <div className="ri-name">{report.filename}<span className={`ri-badge ${final ? 'badge-final' : 'badge-interval'}`}>{final ? 'FINAL' : 'INTERVAL'}</span></div>
          <div className="ri-meta">{(report.size_bytes / 1024).toFixed(1)} KB</div>
        </button>;
      })}</div>
    </div>

    <div className="rp-right"><div className="pane-header"><div className="pane-title">{selected ? 'REPORT DETAILS' : 'SELECT A REPORT'}</div>{selected && <div className="report-actions"><button className="btn-sm" onClick={() => navigator.clipboard.writeText(JSON.stringify(selected, null, 2))}>⎘ Copy</button><button className="btn-sm" onClick={() => downloadJson(selected)}>↓ JSON</button><a className="btn-sm" href={annotatedVideoUrl()} download="annotated.mp4">↓ Video</a></div>}</div>
      <div className="json-viewer">{!selected ? <div className="json-empty">Select a report from the list to view it.</div> : <>
        <div className="summary-row"><div className="sum-box"><div className="sum-n">{summary.total_violations ?? 0}</div><div className="sum-l">TOTAL</div></div><div className="sum-box"><div className="sum-n red">{summary.no_helmet ?? 0}</div><div className="sum-l">NO HELMET</div></div><div className="sum-box"><div className="sum-n orange">{summary.no_vest ?? 0}</div><div className="sum-l">NO VEST</div></div></div>
        <div className="report-meta">Period: {fmt(selected.report_period?.from)} → {fmt(selected.report_period?.to)} &nbsp;|&nbsp; Session: <span>{selected.session_id}</span></div>
        {violations.length ? <div className="viol-section"><table className="viol-table"><thead><tr><th>TRACK ID</th><th>VIOLATION</th><th>COUNT</th><th>AVG CONF</th><th>FIRST SEEN</th><th>LAST SEEN</th></tr></thead><tbody>{violations.map((v, i) => <tr key={`${v.track_id}-${v.type}-${i}`}><td className="yellow">#{v.track_id}</td><td><span className={`vtype ${v.type === 'no_helmet' ? 'vt-nh' : 'vt-nv'}`}>{v.type.replaceAll('_', ' ')}</span></td><td>{v.occurrence_count}</td><td>{v.confidence_avg}</td><td>{fmt(v.first_seen)}</td><td>{fmt(v.last_seen)}</td></tr>)}</tbody></table></div> : <div className="empty-list">No violations recorded in this period.</div>}
        {violations.some(v => v.snapshots?.length) && <details className="raw-json"><summary>RAW JSON</summary><pre>{JSON.stringify(selected, null, 2)}</pre></details>}
        {selected.video_url && <div className="video-download"><a href={annotatedVideoUrl(selected.video_url)} className="btn-sm" download>⬇️ Download Video</a></div>}
        <div className="json-download"><a href={`data:text/json;charset=utf-8,${encodeURIComponent(JSON.stringify(selected, null, 2))}`} className="btn-sm" download>⬇️ Download JSON</a></div>
      </>}</div>
    </div>
  </div></div>;
}
