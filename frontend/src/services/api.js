const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000';

async function request(path, options = {}) {
  const config = { ...options, headers: { ...(options.body instanceof FormData ? {} : { 'Content-Type': 'application/json' }), ...(options.headers || {}) } };
  if (config.body && !(config.body instanceof FormData) && typeof config.body !== 'string') config.body = JSON.stringify(config.body);
  let response;
  try { response = await fetch(`${API_BASE}${path}`, config); }
  catch (error) { throw new Error(`Cannot reach backend at ${API_BASE}. Start the FastAPI server and try again.`); }
  const contentType = response.headers.get('content-type') || '';
  const payload = contentType.includes('application/json') ? await response.json() : await response.text();
  if (!response.ok) {
    const detail = typeof payload === 'object' ? payload.detail || JSON.stringify(payload) : payload;
    throw new Error(detail || `Request failed (${response.status})`);
  }
  return payload;
}

export const api = {
  get: (path) => request(path),
  post: (path, body = {}) => request(path, { method: 'POST', body }),
  put: (path, body = {}) => request(path, { method: 'PUT', body })
};

export const trainsetAPI = {
  list: () => api.get('/trainsets/'),
  refreshMaximo: (mode = 'demo') => api.post(`/integrations/maximo/sync?mode=${mode}`)
};
export const planAPI = {
  run: (params) => api.post('/plans/run', params),
  latest: () => api.get('/plans/latest'),
  stats: () => api.get('/plans/stats'),
  history: (limit = 10) => api.get(`/plans/history?limit=${limit}`)
};
export const iotAPI = {
  summary: () => api.get('/iot/summary'),
  scenario: (code, scenario) => api.post(`/iot/trainsets/${encodeURIComponent(code)}/scenario`, { scenario }),
  scenarios: () => api.get('/iot/scenarios')
};
export const integrationAPI = {
  maximoStatus: () => api.get('/integrations/maximo/status'),
  overview: () => api.get('/integrations/overview'),
  health: () => api.get('/health'),
  mlStatus: () => api.get('/ml/status')
};
export const adminAPI = {
  getTrainsets: () => api.get('/admin/trainsets'),
  getTrainset: (code) => api.get(`/admin/trainsets/${encodeURIComponent(code)}`),
  updateTrainset: (code, data) => api.put(`/admin/trainsets/${encodeURIComponent(code)}`, data),
  getBays: () => api.get('/admin/bays'),
  updateBay: (bayNumber, data) => api.put(`/admin/bays/${encodeURIComponent(bayNumber)}`, data),
  resetBays: () => api.post('/admin/config/reset-bays'),
  resetTeams: () => api.post('/admin/config/reset-teams'),
  getTeams: () => api.get('/admin/teams'),
  updateTeam: (name, data) => api.put(`/admin/teams/${encodeURIComponent(name)}`, data),
  audit: (limit = 40) => api.get(`/admin/audit?limit=${limit}`),
  loadBalancedDemo: () => api.post('/admin/demo/load-balanced-sample')
};
export { API_BASE };
