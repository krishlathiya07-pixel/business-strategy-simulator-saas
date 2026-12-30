import axios from 'axios';

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || '/api/v1',
});

// Add a request interceptor to include the JWT token
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
}, (error) => {
  return Promise.reject(error);
});

// Add a response interceptor to handle 401 Unauthorized
api.interceptors.response.use((response) => {
  return response;
}, (error) => {
  if (error.response?.status === 401) {
    localStorage.removeItem('token');
    window.location.href = '/login';
  }
  return Promise.reject(error);
});

export const authApi = {
  login: (formData: FormData) => api.post('/auth/login/access-token', formData),
  register: (userData: any) => api.post('/auth/register', userData),
  getMe: () => api.get('/users/me'),
};

export const simulationApi = {
  getState: () => api.get('/simulation/state'),
  step: (action: string, amount: number) => api.post('/simulation/step', { action, amount }),
  reset: (task: string, difficulty: string, seed?: number) => 
    api.post('/simulation/reset', { task, difficulty, seed }),
  getHistory: () => api.get('/simulation/history'),
  getLeaderboard: () => api.get('/simulation/leaderboard'),
};

export const guestApi = {
  getState: (guestId?: string | null, task = 'grow_market_share', difficulty = 'medium') =>
    api.get('/simulation/guest/state', { params: { guest_id: guestId || undefined, task, difficulty } }),
  step: (guestId: string, action: string, amount: number) =>
    api.post('/simulation/guest/step', { guest_id: guestId, action, amount }),
  reset: (guestId: string | null, task: string, difficulty: string, seed?: number) =>
    api.post('/simulation/guest/reset', { guest_id: guestId, task, difficulty, seed }),
  getHistory: (guestId: string) =>
    api.get('/simulation/guest/history', { params: { guest_id: guestId } }),
};

export const agentApi = {
  reset: (task: string, difficulty = 'medium', seed = 42) =>
    api.post('/simulation/agent-reset', { task, difficulty, seed }),
  step: (sessionId: string | null, task: string, difficulty = 'medium', seed = 42) =>
    api.post('/simulation/agent-step', { session_id: sessionId, task, difficulty, seed }),
  compare: (task: string, difficulty = 'medium', seed = 42) =>
    api.post('/simulation/agent-compare', { task, difficulty, seed }),
};

export default api;
