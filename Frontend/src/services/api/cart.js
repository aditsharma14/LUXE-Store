import { request } from './http.js';

// The backend identifies the user from the session token, never from an email
// we send — so none of these take an email any more.

/**
 * Add an item to the shopping cart. If the same product is already there, the
 * backend increases its quantity instead of adding a duplicate row.
 */
export async function addToCart(productName, quantity = 1) {
  return request('/cart/add', {
    method: 'POST',
    write: true,
    body: { product_name: productName, quantity },
  });
}

/** Fetch all items in your cart. */
export async function getCart() {
  return request('/cart');
}

/** Clear your cart completely. */
export async function clearCart() {
  return request('/cart', { method: 'DELETE', write: true });
}
