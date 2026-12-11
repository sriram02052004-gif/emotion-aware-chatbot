import axios from 'axios';

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000',
  headers: { 'Content-Type': 'application/json' },
  timeout: 15000,
});

export async function sendMessage(payload) {
  const { data } = await api.post('/chat', payload);
  return data;
}
export async function getVoiceConfig(session_id) {
  const { data } = await api.get('/voice-config', { params: { session_id } });
  return data;
}
export async function setVoiceConfig(session_id, preset) {
  const { data } = await api.post('/voice-config', { session_id, preset });
  return data;
}
export async function resetSession(session_id, user_id, clear_history = false) {
  const { data } = await api.post('/reset-session', { session_id, user_id, clear_history });
  return data;
}
export default api;
