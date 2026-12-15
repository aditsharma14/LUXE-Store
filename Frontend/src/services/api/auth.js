import { request } from './http.js';
import { state } from '../state.js';

/**
 * Is the logged-in user (identified by the session token) an admin? Returns
 * false (never throws) when logged out or if the check fails.
 */
export async function checkIsAdmin() {
  if (!state.sessionToken) return false;
  try {
    const data = await request('/auth/is-admin');
    return !!data.is_admin;
  } catch {
    return false;
  }
}

/**
 * Register a new account (username, email, password) — stored in MongoDB.
 */
export async function registerUser(username, email, password) {
  return request('/auth/register', { method: 'POST', write: true, body: { username, email, password } });
}

/**
 * Log in with an email or username, plus password.
 */
export async function loginUser(identifier, password) {
  return request('/auth/login', { method: 'POST', write: true, body: { identifier, password } });
}

/**
 * Fetch the Google OAuth Client ID the backend is configured with (public, not a
 * secret). Returns '' if it isn't configured or the call fails.
 */
export async function getGoogleClientId() {
  try {
    const data = await request('/auth/google-client-id');
    return data.client_id || '';
  } catch {
    return '';
  }
}

/**
 * Log in (or auto-register) using a verified Google Identity Services ID token.
 */
export async function googleLogin(credential) {
  return request('/auth/google', { method: 'POST', write: true, body: { credential } });
}

/**
 * Fetch the logged-in user's profile (username, email, avatar).
 */
export async function getProfile() {
  return request('/auth/profile');
}

/**
 * Edit username/email/password. currentPassword must be correct to authorize the change.
 */
export async function updateProfile({ currentPassword, newUsername, newEmail, newPassword }) {
  return request('/auth/profile', {
    method: 'PUT',
    write: true,
    body: {
      current_password: currentPassword,
      new_username: newUsername || null,
      new_email: newEmail || null,
      new_password: newPassword || null,
    },
  });
}

/**
 * Upload/replace the current user's avatar image.
 */
export async function uploadAvatar(file) {
  const formData = new FormData();
  formData.append('avatar', file);
  return request('/auth/avatar', { method: 'POST', write: true, body: formData });
}

/**
 * Permanently delete an account (requires password confirmation).
 */
export async function deleteAccount(password) {
  return request('/auth/account', { method: 'DELETE', write: true, body: { password } });
}
