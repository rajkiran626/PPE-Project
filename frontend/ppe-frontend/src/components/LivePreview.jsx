import { useEffect, useState } from 'react';
import { previewUrl } from '../services/api';

export default function LivePreview({ running, status }) {
  const [tick, setTick] = useState(0);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    if (!running) return undefined;
    const timer = window.setInterval(() => setTick((value) => value + 1), 700);
    return () => window.clearInterval(timer);
  }, [running]);

  if (!running) return null;

  const current = status?.last_frame_idx != null ? status.last_frame_idx + 1 : 0;
  const total = status?.total_frames || 0;
  const percent = total ? Math.min(100, Math.round((current / total) * 100)) : 0;

  return <section className="live-preview">
    <div className="live-preview-title"><span className="live-dot" /> LIVE PROCESSING <span>{total ? `${current} / ${total} frames` : 'Starting inference…'}</span></div>
    <div className="preview-frame">
      <img
        src={`${previewUrl()}?t=${tick}`}
        alt="Live annotated inference preview"
        onLoad={() => setReady(true)}
        onError={() => setReady(false)}
      />
      {!ready && <div className="preview-loading">Waiting for first frame…</div>}
    </div>
    {total > 0 && <div className="processing-track"><div style={{ width: `${percent}%` }} /></div>}
  </section>;
}
