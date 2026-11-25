import { useEffect, useState } from 'react';
import Header from './components/Header';
import SourceRail from './components/SourceRail';
import ActivityStats from './components/ActivityStats';
import ReportWorkspace from './components/ReportWorkspace';
import SnapshotWorkspace from './components/SnapshotWorkspace';
import LivePreview from './components/LivePreview';
import { useSession } from './hooks/useSession';
import { useReports } from './hooks/useReports';
import './styles.css';

export default function App() {
  const [config, setConfig] = useState({ confidence_threshold: 0.55, confirmation_frames: 5, cooldown_seconds: 45, report_interval_minutes: 10 });
  const [activePanel, setActivePanel] = useState('report');
  const [done, setDone] = useState(false);
  const [toast, setToast] = useState(null);
  const notify = (message, type = '') => { setToast({ message, type }); window.clearTimeout(window.__ppeToast); window.__ppeToast = window.setTimeout(() => setToast(null), 3000); };
  const session = useSession(notify);
  const reports = useReports();
  const { refreshReports, refreshSnapshots } = reports;

  useEffect(() => { refreshReports(); refreshSnapshots(); }, [refreshReports, refreshSnapshots]);

  useEffect(() => {
    if (session.status?.session_id && session.status.running === false) {
      refreshReports(true);
      refreshSnapshots();
    }
  }, [session.status, refreshReports, refreshSnapshots]);

  const handleStart = async (payload) => {
    setDone(false);
    await session.start({ ...payload, config });
  };

  const handleStop = async () => {
    await session.stop();
    setDone(true);
    window.setTimeout(() => { reports.refreshReports(); reports.refreshSnapshots(); }, 2500);
  };

  const handleReset = (message, type) => {
    if (message) return notify(message, type);
    session.reset(); reports.reset(); setDone(false); notify('Ready for a new source', 'ok');
  };

  return <div className="app-shell">
    <Header sessionId={session.status?.session_id} running={session.running} done={done || Boolean(session.status?.session_id && session.status.running === false)} />
    <div className="app-layout">
      <div className="rail">
        <SourceRail running={session.running} busy={session.busy} uploadProgress={session.uploadProgress} config={config} setConfig={setConfig} onStart={handleStart} onStop={handleStop} onReset={handleReset} />
        <ActivityStats status={session.status} report={reports.selectedReport} running={session.running} error={session.error} />
      </div>
      <main className="content">
        <LivePreview running={session.running} status={session.status} />
        <div className="content-tabs">
          <button className={`ctab ${activePanel === 'report' ? 'on' : ''}`} onClick={() => setActivePanel('report')}>REPORT <span className="ctab-badge">{reports.reports.length}</span></button>
          <button className={`ctab ${activePanel === 'snaps' ? 'on' : ''}`} onClick={() => setActivePanel('snaps')}>SNAPSHOTS <span className="ctab-badge">{reports.snapshots.length}</span></button>
        </div>
        {activePanel === 'report' ? <ReportWorkspace reports={reports.reports} selected={reports.selectedReport} onSelect={reports.selectReport} loading={reports.loadingReports} onRefresh={() => reports.refreshReports()} /> : <SnapshotWorkspace snapshots={reports.snapshots} loading={reports.loadingSnapshots} onRefresh={reports.refreshSnapshots} />}
      </main>
    </div>
    {toast && <div className={`toast show ${toast.type}`}>{toast.message}</div>}
  </div>;
}
