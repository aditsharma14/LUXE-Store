import { request } from './http.js';

/**
 * Send a message to the AI chatbot and await its response
 * ({ type: 'text' | 'products', message, data }).
 */
// A chat runs 3-4 model calls (guards + agent + guard); on Groq's free tier a
// rate-limit retry can push that well past the 20 s default used for other calls.
const CHAT_TIMEOUT_MS = 90000;

export async function sendChatMessage(message) {
  return request('/chat', { method: 'POST', body: { message }, timeoutMs: CHAT_TIMEOUT_MS });
}
