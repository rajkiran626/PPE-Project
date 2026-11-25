export const API_BASE = import.meta.env.VITE_API_URL || '/api';

async function parseResponse(response) {
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    throw new Error(data?.detail || `Request failed (${response.status})`);
  }
  return data;
}

export async function uploadFile(file, onProgress) {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open('POST', `${API_BASE}/session/upload`);
    xhr.upload.onprogress = (event) => {
      if (event.lengthComputable) onProgress?.(Math.round(event.loaded / event.total * 100));
    };
    xhr.onload = () => {
      try {
        const data = JSON.parse(xhr.responseText);
        if (xhr.status >= 200 && xhr.status < 300) resolve(data);
        else reject(new Error(data.detail || 'Upload failed'));
      } catch {
        reject(new Error('Upload failed'));
      }
    };
    xhr.onerror = () => reject(new Error('Network error during upload'));
    const form = new FormData();
    form.append('file', file);
    xhr.send(form);
  });
}

export function startSession(payload) {
  return fetch(`${API_BASE}/session/start`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload),
  }).then(parseResponse);
}

export function stopSession() {
  return fetch(`${API_BASE}/session/stop`, { method: 'POST' }).then(parseResponse);
}

export function getStatus() {
  return fetch(`${API_BASE}/status/`).then(parseResponse);
}

export function listReports() {
  return fetch(`${API_BASE}/reports/`).then(parseResponse);
}

export function getReport(filename) {
  return fetch(`${API_BASE}/reports/${encodeURIComponent(filename)}`).then(parseResponse);
}

export function listSnapshots() {
  return fetch(`${API_BASE}/reports/snapshots/list`).then(parseResponse);
}

export function snapshotUrl(filename) {
  return `${API_BASE}/reports/snapshots/${encodeURIComponent(filename)}`;
}

export function previewUrl() {
  return `${API_BASE}/session/preview`;
}

export function annotatedVideoUrl() {
  return `${API_BASE}/reports/video`;
}
