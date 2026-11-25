import { useState } from 'react';
import { snapshotUrl } from '../services/api';

export default function SnapshotWorkspace({ snapshots, loading, onRefresh }) {
  const [filter, setFilter] = useState('all');
  const [lightbox, setLightbox] = useState(null);
  const filtered = filter === 'all' ? snapshots : snapshots.filter((s) => s.filename.includes(filter));

  return <><div className="panel on"><div className="snap-panel"><div className="snap-toolbar"><div className="eyebrow">FILTER</div><div className="snap-filter">{['all', 'no_helmet', 'no_vest'].map((item) => <button key={item} className={`filt ${filter === item ? 'on' : ''}`} onClick={() => setFilter(item)}>{item.replaceAll('_', ' ').toUpperCase()}</button>)}</div><button className="btn-sm" onClick={onRefresh} style={{ marginLeft: 'auto' }}>↻ Refresh</button></div>
    <div className="snap-grid">{loading ? <div className="snap-empty">Loading snapshots…</div> : !filtered.length ? <div className="snap-empty"><span className="empty-icon">📷</span>{snapshots.length ? 'No snapshots match this filter.' : 'Snapshots appear here during inference.'}</div> : filtered.map((snapshot) => {
      const helmet = snapshot.filename.includes('no_helmet');
      const label = helmet ? 'NO HELMET' : snapshot.filename.includes('no_vest') ? 'NO VEST' : 'VIOLATION';
      const track = snapshot.filename.split('_')[0];
      return <button key={snapshot.filename} className="snap-card" onClick={() => setLightbox({ url: snapshotUrl(snapshot.filename), filename: snapshot.filename })}><img className="snap-img" src={snapshotUrl(snapshot.filename)} loading="lazy" alt={snapshot.filename} /><div className="snap-meta"><div className="snap-type" style={{ color: helmet ? 'var(--red)' : 'var(--orange)' }}>{label}</div><div className="snap-id">Track ID #{track}</div></div></button>;
    })}</div>
  </div></div>
  {lightbox && <div className="lb open" onClick={(e) => { if (e.target === e.currentTarget) setLightbox(null); }}><button className="lb-close" onClick={() => setLightbox(null)}>✕ Close</button><img className="lb-img" src={lightbox.url} alt={lightbox.filename} /><div className="lb-caption">{lightbox.filename}</div></div>}
  </>;
}
