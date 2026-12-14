const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:8000';

export function openLeadPhotosSocket() {
  const token = localStorage.getItem('token');
  if (!token) return null;

  const url = new URL('/ws/kam/lead-photos/', API_URL);
  url.protocol = url.protocol === 'https:' ? 'wss:' : 'ws:';
  const socket = new WebSocket(url);
  socket.addEventListener('open', () => socket.send(token), { once: true });
  return socket;
}

function isAbortError(error: unknown, signal?: AbortSignal | null): boolean {
  if (signal?.aborted) return true;
  if (!error) return false;
  if (typeof DOMException !== 'undefined' && error instanceof DOMException && error.name === 'AbortError') return true;
  if (error instanceof Error) {
    if (error.name === 'AbortError') return true;
    const msg = error.message.toLowerCase();
    if (msg.includes('aborted') || msg.includes('abort')) return true;
  }
  return false;
}

async function requestAPI(endpoint: string, options: RequestInit = {}) {
  const token = typeof window !== 'undefined' ? localStorage.getItem('token') : null;

  const headers = new Headers(options.headers);
  headers.set('Content-Type', 'application/json');
  if (token) {
    headers.set('Authorization', `Token ${token}`);
  }

  const targetUrl = `${API_URL}${endpoint}`;
  let response: Response;
  try {
    response = await fetch(targetUrl, {
      ...options,
      headers,
    });
  } catch (networkError: unknown) {
    if (isAbortError(networkError, options.signal)) {
      throw networkError;
    }
    console.error(`[API Network Error] Impossible de joindre ${targetUrl}:`, networkError);
    throw new Error(
      `Impossible de joindre le serveur backend (${API_URL}). Vérifiez que Django est démarré sur le port 8000.`
    );
  }

  if (!response.ok) {
    if (response.status === 401 && typeof window !== 'undefined') {
      localStorage.removeItem('token');
      localStorage.removeItem('user');
      window.dispatchEvent(new CustomEvent('auth:unauthorized'));
      if (window.location.pathname !== '/login') {
        window.location.href = '/login';
      }
    }
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || errorData.non_field_errors?.[0] || 'Une erreur est survenue.');
  }

  if (response.status === 204) return null;
  return response.json();
}

// Share simultaneous reads only. No response cache, so account changes and
// logout/login cannot serve stale data or another user's response.
const pendingReads = new Map<string, ReturnType<typeof requestAPI>>();

export function fetchAPI(endpoint: string, options: RequestInit = {}): ReturnType<typeof requestAPI> {
  const method = (options.method || 'GET').toUpperCase();
  if (method !== 'GET') pendingReads.clear();
  if (method !== 'GET' || Object.keys(options).length > 0 || typeof window === 'undefined') {
    return requestAPI(endpoint, options);
  }
  const key = `${localStorage.getItem('token') || ''}:${endpoint}`;
  const pending = pendingReads.get(key);
  if (pending) return pending;
  const request = requestAPI(endpoint, options).finally(() => {
    if (pendingReads.get(key) === request) pendingReads.delete(key);
  });
  pendingReads.set(key, request);
  return request;
}

export async function uploadAudioAPI(endpoint: string, formData: FormData) {
  const token = typeof window !== 'undefined' ? localStorage.getItem('token') : null;
  const headers: Record<string, string> = {};
  if (token) {
    headers['Authorization'] = `Token ${token}`;
  }

  const targetUrl = `${API_URL}${endpoint}`;
  let response: Response;
  try {
    response = await fetch(targetUrl, {
      method: 'POST',
      headers,
      body: formData,
    });
  } catch (networkError: unknown) {
    if (isAbortError(networkError)) {
      throw networkError;
    }
    console.error(`[API Network Error] Impossible de joindre ${targetUrl}:`, networkError);
    throw new Error(
      `Impossible de joindre le serveur backend (${API_URL}). Vérifiez que Django est démarré sur le port 8000.`
    );
  }

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    const errorMsg =
      errorData.detail ||
      errorData.error ||
      errorData.message ||
      errorData.non_field_errors?.[0] ||
      `Erreur serveur HTTP ${response.status} (${response.statusText || 'Échec de transcription'})`;
    throw new Error(errorMsg);
  }

    return response.json();
}

export async function downloadBlobAPI(endpoint: string, filename: string): Promise<void> {
  const token = typeof window !== 'undefined' ? localStorage.getItem('token') : null;
  const headers = new Headers();
  if (token) {
    headers.set('Authorization', `Token ${token}`);
  }

  const targetUrl = `${API_URL}${endpoint}`;
  let response: Response;
  try {
    response = await fetch(targetUrl, { method: 'GET', headers });
  } catch (err) {
    console.error(`[API Network Error] Impossible de joindre ${targetUrl}:`, err);
    throw new Error('Impossible de joindre le serveur pour le téléchargement.');
  }

  if (!response.ok) {
    throw new Error(`Erreur lors du téléchargement (HTTP ${response.status})`);
  }

  const blob = await response.blob();
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  window.URL.revokeObjectURL(url);
  document.body.removeChild(a);
}

