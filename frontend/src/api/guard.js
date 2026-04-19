/**
 * AegisGuard API Client
 * Wraps fetch calls to the backend via Vite's dev proxy.
 */

const API_BASE = '/api';

// In dev mode, use the dev-key bypass. In production replace with real key.
const API_KEY = import.meta.env.VITE_AEGIS_KEY || 'dev-key';

/**
 * POST /v1/guard — Evaluate text against guardrails
 */
export async function evaluateGuard(text, template = 'generic', direction = 'input', apiKey = API_KEY) {
  const res = await fetch(`${API_BASE}/v1/guard`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-AEGIS-KEY': apiKey,
    },
    body: JSON.stringify({ text, template, direction }),
  });

  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || `API Error ${res.status}`);
  }

  return res.json();
}

/**
 * POST /v1/guard — Evaluate an image File object against guardrails
 */
export async function evaluateImageGuard(file, template = 'generic', apiKey = API_KEY) {
  // Convert File → base64 string
  const base64 = await new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result.split(',')[1]); // strip data-url prefix
    reader.onerror = reject;
    reader.readAsDataURL(file);
  });

  const res = await fetch(`${API_BASE}/v1/guard`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-AEGIS-KEY': apiKey,
    },
    body: JSON.stringify({ image_base64: base64, modality: 'image', template }),
  });

  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || `API Error ${res.status}`);
  }

  return res.json();
}


/**
 * GET /v1/health — Check backend health
 * Maps backend status strings ('healthy', 'initializing', 'unreachable') to
 * ('ok', 'degraded', 'offline') for the frontend badge logic.
 */
export async function checkHealth() {
  try {
    const res = await fetch(`${API_BASE}/v1/health`, {
      method: 'GET',
    });
    if (!res.ok) throw new Error(`Health check failed: ${res.status}`);
    const data = await res.json();

    // Normalize backend status → frontend status
    const statusMap = {
      healthy: 'ok',
      initializing: 'degraded',
    };
    return {
      ...data,
      status: statusMap[data.status] ?? data.status,
      components: {
        models: data.models
          ? Object.values(data.models).every((m) => m.loaded)
            ? 'loaded'
            : 'loading'
          : 'unknown',
        redis: data.redis_connected ? 'ok' : 'disconnected',
        db: data.db_connected ? 'ok' : 'disconnected',
      },
    };
  } catch (e) {
    return { status: 'unreachable', components: {}, error: e.message };
  }
}
