// Global application state

const LOGIN_KEY = 'luxe_logged_in_email';
const USERNAME_KEY = 'luxe_username';
// Signed session token from the backend. This, not the email, is what proves
// who you are: every API call sends it as `Authorization: Bearer <token>`.
const TOKEN_KEY = 'luxe_session_token';

// Old sessions (an email with no token, from before tokens existed) count as logged out.
const getToken = () => localStorage.getItem(TOKEN_KEY);
const getLoggedInEmail = () => (getToken() ? localStorage.getItem(LOGIN_KEY) : null);

export const state = {
  sessionId: getLoggedInEmail() || '',   // the logged-in email, for display only
  sessionToken: getToken() || '',
  isLoggedIn: !!getLoggedInEmail(),
  username: getLoggedInEmail() ? (localStorage.getItem(USERNAME_KEY) || '') : '',
  isAdmin: false, // refreshed asynchronously via checkIsAdmin() — see main.js / Profile.js
  cartItemCount: 0,
  chatOpen: false,
  chatMessages: [],
  chatInput: '',
  chatLoading: false,
  currentCategory: '',
  priceFilter: { min: null, max: null },  // price range filter
  products: [],
  productList: [],

  // Per-page UI toggles, cleared by resetTransientUi() on navigation.
  ui: {
    profileEditOpen: false,
    profileDeleteOpen: false,
    authMode: 'login',       // 'login' | 'register'
  },

  // State for admin
  isEditing: false,
  editId: null,
  adminForm: {
    name: '',
    description: '',
    price: 0,
    category: 'men',
    image: '',
    size: [],
    color: []
  },
  imageFile: null
};

/**
 * Reset the short-lived UI toggles. Called by the router whenever the route's
 * page changes, so opening the edit form on Profile and navigating away doesn't
 * leave it open on the next visit.
 */
export function resetTransientUi() {
  state.ui = {
    profileEditOpen: false,
    profileDeleteOpen: false,
    authMode: 'login',
  };
}


/**
 * Store a successful login. `token` is the backend's signed session token; it is
 * optional only for profile edits, which keep the existing token.
 */
export function login(email, username, token) {
  localStorage.setItem(LOGIN_KEY, email);
  localStorage.setItem(USERNAME_KEY, username);
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
    state.sessionToken = token;
  }
  state.sessionId = email;
  state.username = username;
  state.isLoggedIn = true;
}

/**
 * Log out: forget the token and the cached identity.
 */
export function logout() {
  localStorage.removeItem(LOGIN_KEY);
  localStorage.removeItem(USERNAME_KEY);
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem('luxe_session');  // legacy guest id from the old version
  state.sessionId = '';
  state.sessionToken = '';
  state.username = '';
  state.isLoggedIn = false;
  state.isAdmin = false;
}

export function resetAdminForm() {
  state.isEditing = false;
  state.editId = null;
  state.imageFile = null;
  state.adminForm = {
    name: '',
    description: '',
    price: 0,
    category: 'men',
    image: '',
    size: [],
    color: []
  };
}
