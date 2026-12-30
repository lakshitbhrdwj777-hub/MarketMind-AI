const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api/v1';
const TOKEN_KEY = 'marketmind_access_token';

export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token) {
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
}

async function request(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  const token = getToken();
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }
  if (!(options.body instanceof FormData) && options.body && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json';
  }

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (res.status === 204) return null;

  const contentType = res.headers.get('content-type') || '';
  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    if (contentType.includes('application/json')) {
      const errData = await res.json().catch(() => ({}));
      message = errData.detail || message;
    }
    const err = new Error(message);
    err.status = res.status;
    throw err;
  }

  if (contentType.includes('application/json')) {
    return res.json();
  }
  return res.blob();
}

export const api = {
  // Auth
  login: (email, password) =>
    request('/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) }),
  register: (full_name, email, password) =>
    request('/auth/register', { method: 'POST', body: JSON.stringify({ full_name, email, password }) }),
  me: () => request('/auth/me'),
  listUsers: () => request('/auth/users'),
  updateUser: (id, data) =>
    request(`/auth/users/${id}`, { method: 'PATCH', body: JSON.stringify(data) }),

  // Dashboard
  getDashboard: (categoryId) =>
    request(`/dashboard/overview${categoryId ? `?category_id=${categoryId}` : ''}`),

  // Catalog
  getCategories: () => request('/categories'),
  createCategory: (data) =>
    request('/categories', { method: 'POST', body: JSON.stringify(data) }),
  deleteCategory: (id) => request(`/categories/${id}`, { method: 'DELETE' }),
  getBrands: () => request('/brands'),
  createBrand: (data) =>
    request('/brands', { method: 'POST', body: JSON.stringify(data) }),
  getCompetitors: () => request('/competitors'),
  createCompetitor: (data) =>
    request('/competitors', { method: 'POST', body: JSON.stringify(data) }),
  getProducts: (params = {}) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') qs.set(k, String(v));
    });
    const suffix = qs.toString() ? `?${qs.toString()}` : '';
    return request(`/products${suffix}`);
  },
  getProduct: (id) => request(`/products/${id}`),
  createProduct: (data) =>
    request('/products', { method: 'POST', body: JSON.stringify(data) }),
  deleteProduct: (id) => request(`/products/${id}`, { method: 'DELETE' }),
  addPriceObservation: (id, data) =>
    request(`/products/${id}/prices`, { method: 'POST', body: JSON.stringify(data) }),
  addReview: (id, data) =>
    request(`/products/${id}/reviews`, { method: 'POST', body: JSON.stringify(data) }),

  // Analytics
  getPricingAnalytics: (categoryId, brandIds) => {
    const qs = new URLSearchParams();
    if (categoryId) qs.set('category_id', categoryId);
    if (brandIds?.length) qs.set('brand_ids', brandIds.join(','));
    return request(`/analytics/pricing${qs.toString() ? `?${qs}` : ''}`);
  },
  getCompetitorAnalytics: (categoryId, brandIds) => {
    const qs = new URLSearchParams();
    if (categoryId) qs.set('category_id', categoryId);
    if (brandIds?.length) qs.set('brand_ids', brandIds.join(','));
    return request(`/analytics/competitors${qs.toString() ? `?${qs}` : ''}`);
  },
  getProductGaps: (categoryId, minRequests = 2, maxCoverage = 50) => {
    const qs = new URLSearchParams({ min_request_count: minRequests, max_coverage_pct: maxCoverage });
    if (categoryId) qs.set('category_id', categoryId);
    return request(`/analytics/product-gaps?${qs}`);
  },

  // AI Agents & Advisor
  getAgentStatus: () => request('/agents/status'),
  runAgent: (agentKey, payload = {}) =>
    request(`/agents/run/${agentKey}`, { method: 'POST', body: JSON.stringify(payload) }),
  runAllAgents: (payload = {}) =>
    request('/agents/run-all', { method: 'POST', body: JSON.stringify(payload) }),
  advisorChat: (question, history = [], category_id = null) =>
    request('/agents/advisor/chat', {
      method: 'POST',
      body: JSON.stringify({ question, history, category_id: category_id || null }),
    }),
  getAgentHistory: () => request('/agents/history'),

  // Reports
  getReports: () => request('/reports'),
  generateReport: (data) =>
    request('/reports/generate', { method: 'POST', body: JSON.stringify(data) }),
  downloadReport: async (reportId, fmt) => {
    const blob = await request(`/reports/${reportId}/export/${fmt}`);
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `marketmind_report_${reportId}.${fmt}`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    window.URL.revokeObjectURL(url);
  },

  // Admin & Ingestion
  getActivityLogs: () => request('/admin/activity'),
  getDataSources: () => request('/admin/data-sources'),
  getUploadBatches: () => request('/admin/upload-batches'),
  getConnectors: () => request('/ingestion/connectors'),
  uploadDataset: (file, commit = true) => {
    const form = new FormData();
    form.append('file', file);
    return request(`/ingestion/upload?commit=${commit}`, { method: 'POST', body: form });
  },
};
