import { useCallback, useState } from 'react';
import { getReport, listReports, listSnapshots } from '../services/api';

export function useReports() {
  const [reports, setReports] = useState([]);
  const [selectedReport, setSelectedReport] = useState(null);
  const [snapshots, setSnapshots] = useState([]);
  const [loadingReports, setLoadingReports] = useState(false);
  const [loadingSnapshots, setLoadingSnapshots] = useState(false);
  const [error, setError] = useState('');

  const refreshReports = useCallback(async (selectLatest = true) => {
    setLoadingReports(true);
    setError('');
    try {
      const list = await listReports();
      setReports(list);
      if (selectLatest && list.length) {
        const report = await getReport(list[0].filename);
        setSelectedReport(report);
      }
    } catch (caught) {
      setError(caught.message);
      setReports([]);
    } finally {
      setLoadingReports(false);
    }
  }, []);

  const selectReport = useCallback(async (filename) => {
    try {
      setSelectedReport(await getReport(filename));
    } catch (caught) {
      setError(caught.message);
    }
  }, []);

  const refreshSnapshots = useCallback(async () => {
    setLoadingSnapshots(true);
    try {
      setSnapshots(await listSnapshots());
    } catch (caught) {
      if (!caught.message.includes('(404)')) setError(caught.message);
      setSnapshots([]);
    } finally {
      setLoadingSnapshots(false);
    }
  }, []);

  const reset = useCallback(() => {
    setReports([]);
    setSelectedReport(null);
    setSnapshots([]);
    setError('');
  }, []);

  return { reports, selectedReport, snapshots, loadingReports, loadingSnapshots, error, refreshReports, selectReport, refreshSnapshots, reset };
}
