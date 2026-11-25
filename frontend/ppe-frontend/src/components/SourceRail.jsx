import { useRef, useState } from 'react';

export default function SourceRail({ running, busy, uploadProgress, config, setConfig, onStart, onStop, onReset }) {
  const [tab, setTab] = useState('file');
  const [file, setFile] = useState(null);
  const [rtsp, setRtsp] = useState('');
  const [dragging, setDragging] = useState(false);
  const inputRef = useRef(null);

  const chooseSource = () => tab === 'webcam' ? '0' : tab === 'rtsp' ? rtsp.trim() : null;
  const start = () => {
    const source = chooseSource();
    if (tab === 'file' && !file) return onReset('Select a file first.', 'err');
    if (tab === 'rtsp' && !source) return onReset('Enter RTSP URL.', 'err');
    onStart({ source, file: tab === 'file' ? file : null });
  };

  return (
    <aside className="source-rail">
      <section className="rail-section">
        <div className="eyebrow">Input Source</div>
        <div className="tabs">
          {['file', 'webcam', 'rtsp'].map((item) => <button key={item} className={`tab ${tab === item ? 'on' : ''}`} onClick={() => setTab(item)}>{item.toUpperCase()}</button>)}
        </div>
        {tab === 'file' && <div className={`dropzone ${dragging ? 'over' : ''}`} onDragOver={(e) => { e.preventDefault(); setDragging(true); }} onDragLeave={() => setDragging(false)} onDrop={(e) => { e.preventDefault(); setDragging(false); setFile(e.dataTransfer.files[0] || null); }}>
          <input ref={inputRef} type="file" accept="video/*,image/*" onChange={(e) => setFile(e.target.files[0] || null)} />
          <div className="dz-icon">📂</div><div className="dz-text">Drop video / image here<br />or <b>browse</b></div>
          {file && <div className="dz-file" style={{ display: 'block' }}>📎 {file.name}</div>}
          {busy && <div className="prog-wrap" style={{ display: 'block' }}><div className="prog-track"><div className="prog-fill" style={{ width: `${uploadProgress}%` }} /></div><div className="prog-label">Uploading… {uploadProgress}%</div></div>}
        </div>}
        {tab === 'webcam' && <div className="source-note">Primary webcam &nbsp;<b>index 0</b> will be used.</div>}
        {tab === 'rtsp' && <div className="field"><label>RTSP URL</label><input type="text" value={rtsp} onChange={(e) => setRtsp(e.target.value)} placeholder="rtsp://192.168.1.10/live" /></div>}
      </section>

      <section className="rail-section"><div className="eyebrow">Detection Config</div><div className="cfg-grid">
        <div className="field"><label>CONFIDENCE</label><input type="number" value={config.confidence_threshold} min="0.1" max="1" step="0.05" onChange={(e) => setConfig({ ...config, confidence_threshold: parseFloat(e.target.value) })} /></div>
        <div className="field"><label>CONFIRM FRAMES</label><input type="number" value={config.confirmation_frames} min="1" max="30" onChange={(e) => setConfig({ ...config, confirmation_frames: parseInt(e.target.value) })} /></div>
        <div className="field"><label>COOLDOWN (sec)</label><input type="number" value={config.cooldown_seconds} min="5" max="300" onChange={(e) => setConfig({ ...config, cooldown_seconds: parseInt(e.target.value) })} /></div>
        <div className="field"><label>REPORT (min)</label><input type="number" value={config.report_interval_minutes} min="1" max="60" onChange={(e) => setConfig({ ...config, report_interval_minutes: parseInt(e.target.value) })} /></div>
      </div></section>

      <section className="rail-section"><div className="eyebrow">Control</div>
        <button className="btn-start" disabled={running || busy} onClick={start}>▶ &nbsp;{busy ? 'Starting…' : 'Start Inference'}</button>
        {running && <button className="btn-stop show" onClick={onStop}>■ &nbsp;Stop &amp; Export Report</button>}
        {!running && <button className="btn-reset show" onClick={() => { setFile(null); onReset(); }}>↺ &nbsp;Test Another Source</button>}
      </section>
    </aside>
  );
}
