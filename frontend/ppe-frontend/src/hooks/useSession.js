import { useCallback, useEffect, useRef, useState } from 'react';
import { getStatus, startSession, stopSession, uploadFile } from '../services/api';

export function useSession(toast) {
  const [status, setStatus] = useState(null);
  const [running, setRunning] = useState(false);
  const [busy, setBusy] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [error, setError] = useState('');
  const pollRef = useRef(null);

  const poll = useCallback(async () => {
    try {
      const next = await getStatus();
      setStatus(next);
      setRunning(next.running);
      setError(next.last_error || '');
      if (!next.running) {
        clearInterval(pollRef.current);
        pollRef.current = null;
      }
    } catch (caught) {
      if (caught.message !== 'Request failed (404)') setError(caught.message);
    }
  }, []);

  useEffect(() => () => clearInterval(pollRef.current), []);

  const start = useCallback(async ({ source, config, file }) => {
    setBusy(true);
    setError('');
    try {
      let resolvedSource = source;
      if (file) {
        const upload = await uploadFile(file, setUploadProgress);
        resolvedSource = upload.path;
      }
      const result = await startSession({ source: resolvedSource, ...config, debug_window: false });
      setRunning(true);
      setStatus({ session_id: result.session_id, running: true, source: result.source });
      toast?.('Inference started', 'ok');
      await poll();
      clearInterval(pollRef.current);
      pollRef.current = setInterval(poll, 4000);
      return result;
    } catch (caught) {
      setError(caught.message);
      toast?.(caught.message, 'err');
      throw caught;
    } finally {
      setBusy(false);
    }
  }, [poll, toast]);

  const stop = useCallback(async () => {
    setBusy(true);
    setError('');
    try {
      const result = await stopSession();
      setRunning(false);
      toast?.('Stopping session…', 'ok');
      clearInterval(pollRef.current);
      pollRef.current = null;
      return result;
    } catch (caught) {
      setError(caught.message);
      toast?.(caught.message, 'err');
      throw caught;
    } finally {
      setBusy(false);
    }
  }, [toast]);

  const reset = useCallback(() => {
    clearInterval(pollRef.current);
    pollRef.current = null;
    setStatus(null);
    setRunning(false);
    setBusy(false);
    setUploadProgress(0);
    setError('');
  }, []);

  return { status, running, busy, uploadProgress, error, start, stop, reset, poll };
}
