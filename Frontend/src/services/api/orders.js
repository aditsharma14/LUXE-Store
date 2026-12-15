import { request } from './http.js';

/**
 * Place a new order. The price is decided by the server from the catalog;
 * the user comes from the session token.
 */
export async function placeOrder(productName, quantity = 1) {
  return request('/orders', {
    method: 'POST',
    write: true,
    body: { product_name: productName, quantity },
  });
}

/** Fetch your past orders, most recent first. */
export async function getOrderHistory() {
  return request('/orders');
}
