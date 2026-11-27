import {prepareCheckout, isPendingCheckout, shouldRetainCheckout} from "/assets/checkout-state.mjs";

const CART_KEY = "daily-supply.cart";
const CHECKOUT_KEY = "daily-supply.checkout";
const main = document.querySelector("#main");
const state = {view: "products", products: [], cart: null, order: null, pending: null,
  coupon: "", search: "", category: "all", busy: false, ready: false, error: "",
  report: null, coupons: [], adminLoading: false};
const details = {
  coffee: {category: "pantry", icon: "cup", description: "A better start to your morning.", sku: "DS-001"},
  tea: {category: "pantry", icon: "leaf", description: "A quiet moment, beautifully brewed.", sku: "DS-002"},
  mug: {category: "home", icon: "cup", description: "Made for your everyday rituals.", sku: "DS-003"},
  filter: {category: "home", icon: "filter", description: "Small details. A smoother cup.", sku: "DS-004"},
  kettle: {category: "home", icon: "kettle", description: "A considered kitchen essential.", sku: "DS-005"},
};
const money = cents => new Intl.NumberFormat("en-US", {style: "currency", currency: "USD"}).format(cents / 100);
const escape = value => String(value).replace(/[&<>"']/g, char => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[char]));
const icon = name => `<svg class="icon" aria-hidden="true"><use href="#i-${name}"/></svg>`;
const disabled = condition => condition ? " disabled" : "";
const locked = () => state.busy || !!state.pending;
const itemCount = () => state.cart?.status === "open" ? state.cart.items.reduce((sum, item) => sum + item.quantity, 0) : 0;
const productName = id => state.products.find(product => product.id === id)?.name || id;
const art = id => `<span class="product-art ${escape(id)}">${icon(details[id]?.icon || "box")}</span>`;

class RequestError extends Error {
  constructor(status, error) { super(error.message); this.status = status; this.code = error.code; this.details = error.details || {}; }
}

async function api(path, {method = "GET", body, key} = {}) {
  const headers = {};
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (key) headers["Idempotency-Key"] = key;
  let response;
  try { response = await fetch(path, {method, headers, body: body === undefined ? undefined : JSON.stringify(body)}); }
  catch { throw new Error("We couldn’t reach the store. Check your connection and try again."); }
  let result;
  try { result = await response.json(); }
  catch { throw new RequestError(response.status >= 400 ? response.status : 500,
    {message: "The store returned an unexpected response. Please try again."}); }
  if (!response.ok) throw new RequestError(response.status, result.error || {message: "Something went wrong. Please try again."});
  return result;
}

function readStorage(key) { try { return localStorage.getItem(key); } catch { return null; } }
function saveStorage(key, value) {
  try { localStorage.setItem(key, value); }
  catch { throw new Error("Enable browser storage to keep your cart and checkout safe, then try again."); }
}
function clearPending() {
  state.pending = null;
  try { localStorage.removeItem(CHECKOUT_KEY); } catch { /* A closed cart still prevents duplicate orders. */ }
}
function friendlyError(error) {
  if (error.code === "NO_ELIGIBLE_MILESTONE") return `The next coupon unlocks at ${error.details.next_milestone} successful orders (${error.details.successful_orders} so far).`;
  if (error.code === "INSUFFICIENT_STOCK") return `${productName(error.details.product_id)} has ${error.details.available ?? "limited"} available. Please adjust your cart.`;
  if (error.code === "COUPON_NOT_FOUND") return "We couldn’t find that coupon. Check the code and try again.";
  if (error.code === "COUPON_ALREADY_REDEEMED") return "That coupon has already been used. Please try another code.";
  return error.message;
}
let toastTimer;
function toast(message, error = false) {
  const element = document.querySelector("#toast");
  clearTimeout(toastTimer);
  element.textContent = message;
  element.className = `toast${error ? " error" : ""}`;
  element.hidden = false;
  toastTimer = setTimeout(() => { element.hidden = true; }, error ? 6500 : 3200);
}

function heading(title, subtitle, action = "", count = null) {
  const admin = ["report", "coupons"].includes(state.view);
  return `<p class="eyebrow">${admin ? "Administration / Store insights" : "The Daily Supply / Your storefront"}</p>
    <div class="page-heading"><div><h1>${title}${count === null ? "" : `<span class="heading-count">${count} ${count === 1 ? "item" : "items"}</span>`}</h1><p class="subtitle">${subtitle}</p></div>${action}</div>`;
}
function empty(title, text, action = '<a class="button primary" href="#products">Explore products '+icon("arrow")+'</a>', symbol = "bag") {
  return `<div class="empty-state">${icon(symbol)}<h2>${title}</h2><p>${text}</p>${action}</div>`;
}
function loading() { return '<div class="loading-state"><span class="loader"></span>Just a moment…</div>'; }

function productCards() {
  const products = state.products.filter(product => {
    const matchesSearch = `${product.name} ${product.id}`.toLowerCase().includes(state.search.toLowerCase());
    return matchesSearch && (state.category === "all" || details[product.id]?.category === state.category);
  });
  return products.length ? products.map(product => {
    const inCart = state.cart?.status === "open" ? state.cart.items.find(item => item.product_id === product.id)?.quantity || 0 : 0;
    const available = product.inventory > inCart;
    const stock = product.inventory === 0 ? "Sold out" : product.inventory <= 5 ? `Only ${product.inventory} left` : "In stock";
    return `<article class="product-card"><div class="product-top">${art(product.id)}<div>
      <h2 class="product-title">${escape(product.name)}</h2><p class="product-description">${escape(details[product.id]?.description || "An everyday essential.")}</p>
      <span class="stock-label ${product.inventory === 0 ? "out" : product.inventory <= 5 ? "low" : ""}">${stock}</span></div></div>
      <div class="product-meta"><div><span class="meta-label">UNIT PRICE</span><span class="price">${money(product.unit_price_cents)}</span></div>
      <div class="product-sku"><span class="meta-label">PRODUCT NO.</span><span>${escape(details[product.id]?.sku || product.id)}</span></div>
      <button class="button small" data-action="add" data-id="${escape(product.id)}" aria-label="Add ${escape(product.name)} to cart"${disabled(locked() || !available)}>${icon("plus")}${product.inventory === 0 ? "Sold out" : !available ? "All in cart" : "Add to cart"}</button></div></article>`;
  }).join("") : empty("Nothing here just yet", "Try another search or browse a different collection.", '<button class="button" data-action="clear-search">Clear filters</button>', "search");
}

function productsView() {
  return heading("Products", "A considered collection for your everyday.", `<a class="button primary" href="#cart">${icon("bag")}View cart${itemCount() ? ` · ${itemCount()}` : ""}</a>`, state.products.length) +
    `<div class="search-toolbar"><label class="search-box">${icon("search")}<input id="product-search" type="search" placeholder="Search the collection…" aria-label="Search products" value="${escape(state.search)}"></label><span class="view-caption">GOOD THINGS, SIMPLY SELECTED.</span></div>
    <div class="filters" aria-label="Product categories">${[["all", "All products"], ["pantry", "Coffee & tea"], ["home", "Home & brewing"]].map(([value, label]) => `<button class="chip" data-category="${value}" aria-pressed="${state.category === value}">${label}</button>`).join("")}<span class="filter-total">THE EVERYDAY COLLECTION</span></div>
    <div id="product-grid" class="product-grid">${productCards()}</div><div class="collection-note">${icon("leaf")}Thoughtful essentials. Current prices. Nothing more than you need.</div>`;
}

function receiptView() {
  const order = state.order;
  return heading("Your order", "A few good things are now yours.") +
    `<section class="panel"><div class="receipt-banner"><span class="success-icon">${icon("check")}</span><div><h2>Order confirmed</h2><p>Thank you for shopping with The Daily Supply.</p></div></div><div class="table-wrap"><table><thead><tr><th>PRODUCT</th><th>QTY</th><th>UNIT PRICE</th><th>TOTAL</th></tr></thead><tbody>${order.items.map(item => `<tr><td>${escape(item.product_name)}</td><td>${item.quantity}</td><td>${money(item.unit_price_cents)}</td><td>${money(item.line_total_cents)}</td></tr>`).join("")}</tbody></table></div>
    <div class="summary-line"><span>Subtotal</span><strong>${money(order.gross_cents)}</strong></div><div class="summary-line"><span>Discount${order.coupon_code ? ` (${order.discount_percent}%)` : ""}</span><strong>−${money(order.discount_cents)}</strong></div><div class="summary-line summary-total"><span>Total paid</span><strong>${money(order.net_cents)}</strong></div>
    <a class="button primary" href="#products">Continue shopping ${icon("arrow")}</a><p class="receipt-id">Order ${escape(order.id)}<br>${escape(new Date(order.created_at).toLocaleString())}${order.coupon_code ? `<br>Coupon: ${escape(order.coupon_code)}` : ""}</p></section>`;
}

function cartView() {
  if (state.order && state.cart?.status === "checked_out") return receiptView();
  const count = itemCount();
  const title = heading("Your cart", "Good choices. One step closer to your everyday.", '<a class="button" href="#products">Continue browsing '+icon("arrow")+'</a>', count);
  if (!count) return title + empty("Your everyday starts here", "Your cart is empty. Find a few essentials you’ll look forward to using.");
  return title + (state.pending ? '<div class="notice">Your last checkout response wasn’t received. Your cart and coupon are saved. Use <strong>Retry checkout</strong> to safely retrieve the result.</div>' : "") +
    `<div class="cart-layout"><section class="cart-list" aria-label="Cart items">${state.cart.items.map(item => `<article class="cart-item"><div class="cart-item-top">${art(item.product_id)}<div><h2 class="product-title">${escape(item.name)}</h2><p class="product-description">${money(item.unit_price_cents)} each · ${item.available_inventory} available</p></div><strong class="cart-item-price">${money(item.line_total_cents)}</strong></div>
    <div class="cart-item-bottom"><div class="quantity"><button data-action="decrease" data-id="${escape(item.product_id)}" aria-label="Decrease ${escape(item.name)} quantity"${disabled(locked() || item.quantity <= 1)}>${icon("minus")}</button><input type="number" inputmode="numeric" min="1" max="1000000" value="${item.quantity}" data-quantity="${escape(item.product_id)}" aria-label="${escape(item.name)} quantity"${disabled(locked())}><button data-action="increase" data-id="${escape(item.product_id)}" aria-label="Increase ${escape(item.name)} quantity"${disabled(locked() || item.quantity >= item.available_inventory)}>${icon("plus")}</button></div><button class="remove-button" data-action="remove" data-id="${escape(item.product_id)}"${disabled(locked())}>Remove item</button></div></article>`).join("")}</section>
    <form id="checkout-form" class="summary-card"><h2>Order summary</h2><div class="summary-line"><span>Subtotal (${count} ${count === 1 ? "item" : "items"})</span><strong>${money(state.cart.gross_cents)}</strong></div><div class="summary-line"><span>Shipping & taxes</span><span>Not applicable</span></div>
    <label class="field-label" for="coupon-code">Have a coupon?</label><input class="text-input" id="coupon-code" name="coupon" placeholder="Enter your coupon code" autocomplete="off" spellcheck="false" maxlength="128" value="${escape(state.pending?.couponCode || state.coupon)}"${disabled(locked())}><p class="field-note">Your discount will be verified and applied at checkout. Each coupon can be used once.</p>
    <div class="summary-line summary-total"><span>Subtotal before discount</span><strong>${money(state.cart.gross_cents)}</strong></div><button type="submit" class="button primary full"${disabled(state.busy)}>${state.busy ? "Please wait…" : state.pending ? "Retry checkout" : "Place order"}${icon("arrow")}</button><p class="checkout-note">${icon("check")} Your order is confirmed immediately.<br>No payment details needed for this demo.</p></form></div>
    <div class="collection-note">${icon("box")}Prices and stock are checked again when you place your order.</div>`;
}

function couponCards() {
  if (!state.coupons.length) return empty("The next good thing is a reward", "Coupons become eligible at configured order milestones. Generate one after enough orders have been placed.", "", "ticket");
  return `<div class="coupon-list">${state.coupons.map(coupon => `<article class="coupon-card"><span class="coupon-symbol">${icon("ticket")}</span><div class="coupon-info"><strong>${coupon.discount_percent}% off your order</strong><p class="coupon-code">${escape(coupon.code)}</p><small>Order milestone ${coupon.milestone} · ${escape(new Date(coupon.created_at).toLocaleDateString())}</small></div><span class="badge ${coupon.status === "redeemed" ? "redeemed" : ""}">${escape(coupon.status)}</span>${coupon.status === "available" ? `<button class="button small" data-action="use-coupon" data-code="${escape(coupon.code)}"${disabled(locked())}>Use in cart ${icon("arrow")}</button>` : ""}</article>`).join("")}</div>`;
}

function reportView() {
  if (state.adminLoading) return heading("Admin report", "The bigger picture, at a glance.") + loading();
  if (!state.report) return heading("Admin report", "The bigger picture, at a glance.") + empty("Report unavailable", "Please reconnect to the store and refresh the report.", '<button class="button" data-action="refresh-admin">Refresh report</button>', "chart");
  const report = state.report;
  return heading("Admin report", "The bigger picture, from successfully placed orders.", `<button class="button" data-action="refresh-admin"${disabled(state.busy)}>${icon("refresh")}Refresh report</button>`) +
    `<div class="stat-grid">${[["Gross revenue", money(report.gross_revenue_cents), "Before discounts"], ["Discounts granted", money(report.total_discounts_cents), "Savings passed on"], ["Net revenue", money(report.net_revenue_cents), "After discounts"], ["Successful orders", report.successful_orders, "Confirmed purchases"]].map(([label, value, detail]) => `<article class="stat"><p class="stat-label">${label}</p><p class="stat-value">${value}</p><span class="stat-detail">${detail}</span></article>`).join("")}</div>
    <div class="admin-grid"><section class="panel"><div class="panel-heading"><h2>Purchased products</h2>${icon("box")}</div>${report.purchased_quantity_by_product.length ? `<table><thead><tr><th>PRODUCT</th><th>QUANTITY SOLD</th></tr></thead><tbody>${report.purchased_quantity_by_product.map(item => `<tr><td>${escape(productName(item.product_id))}</td><td>${item.quantity}</td></tr>`).join("")}</tbody></table>` : '<p class="panel-copy">No purchases yet. Successfully purchased quantities will appear here.</p>'}</section>
    <section class="panel"><div class="panel-heading"><h2>Coupon overview</h2>${icon("ticket")}</div><div class="coupon-stats">${Object.entries(report.coupons).map(([label, count]) => `<div class="coupon-stat"><strong>${count}</strong><span>${label[0].toUpperCase()+label.slice(1)}</span></div>`).join("")}</div><p class="panel-copy">A little reward for every milestone. Generate eligible coupons in the coupon manager.</p><a class="button text" href="#coupons">Manage coupons ${icon("arrow")}</a></section></div>
    <div class="notice success">Revenue is calculated from confirmed orders. Generating a coupon doesn’t change revenue; discounts count when a coupon is redeemed.</div>`;
}

function couponsView() {
  return heading("Coupons", "A little thank you for every order milestone.", `<button class="button primary" data-action="generate-coupon"${disabled(state.busy || state.adminLoading)}>${icon("plus")}Generate coupon</button>`) +
    (state.adminLoading ? loading() : `<div class="notice">Each coupon is worth the store’s configured discount. Generate one for the next eligible milestone, then use its code at checkout.</div>${couponCards()}`);
}

function render() {
  main.setAttribute("aria-busy", String(!state.ready || state.busy || state.adminLoading));
  document.title = `The Daily Supply · ${{products: "Products", cart: "Your cart", report: "Admin report", coupons: "Coupons"}[state.view]}`;
  document.querySelectorAll("[data-nav]").forEach(link => {
    if (link.dataset.nav === state.view) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  });
  document.querySelector("#cart-count").textContent = itemCount();
  if (!state.ready) {
    main.innerHTML = state.error ? heading("Welcome to The Daily Supply", "We’re having trouble connecting.") + `<div class="notice error" role="alert">${escape(state.error)}</div><button class="button" data-action="reconnect">Try again ${icon("refresh")}</button>` : loading();
    return;
  }
  const view = {products: productsView, cart: cartView, report: reportView, coupons: couponsView}[state.view]();
  main.innerHTML = (state.error ? `<div class="notice error" role="alert">${escape(state.error)}</div>` : "") + view;
}

async function loadCart(id) {
  try { state.cart = await api(`/carts/${encodeURIComponent(id)}`); }
  catch (error) {
    if (error.code !== "CART_NOT_FOUND") throw error;
    state.cart = null;
    clearPending();
    return;
  }
  if (state.cart.status === "checked_out") {
    state.order = await api(`/orders/${encodeURIComponent(state.cart.order_id)}`);
    clearPending();
  }
}

async function ensureCart() {
  if (state.pending) throw new Error("Please resolve the pending checkout in your cart before making changes.");
  if (state.cart?.status === "open") return;
  const cart = await api("/carts", {method: "POST", body: {}});
  saveStorage(CART_KEY, cart.id);
  state.cart = cart;
  state.order = null;
}

async function loadAdmin() {
  state.adminLoading = true;
  render();
  try {
    [state.report, {coupons: state.coupons}] = await Promise.all([api("/admin/report"), api("/admin/coupons")]);
  } catch (error) { state.error = friendlyError(error); }
  finally { state.adminLoading = false; }
}

async function action(operation) {
  if (state.busy) return;
  state.busy = true;
  state.error = "";
  render();
  try { await operation(); }
  catch (error) { state.error = friendlyError(error); toast(state.error, true); }
  finally { state.busy = false; render(); }
}

async function checkout() {
  if (!state.cart?.items.length) return;
  await action(async () => {
    const intent = prepareCheckout(state.cart.id, state.coupon, state.pending);
    // Persist before making the request: a reload after a lost response reuses the same intent.
    saveStorage(CHECKOUT_KEY, JSON.stringify(intent));
    state.pending = intent;
    try {
      state.order = await api(`/carts/${encodeURIComponent(intent.cartId)}/checkout`, {
        method: "POST", body: {coupon_code: intent.couponCode}, key: intent.key,
      });
      state.cart = {...state.cart, status: "checked_out", order_id: state.order.id};
      clearPending();
      state.coupon = "";
      // A catalog refresh failure must not turn a confirmed order into a checkout error.
      try { state.products = (await api("/products")).products; } catch { /* Next reload refreshes stock. */ }
      toast("Your order is confirmed. Thank you!");
    } catch (error) {
      if (error.code === "CART_ALREADY_CHECKED_OUT") {
        await loadCart(intent.cartId);
        if (state.order) return;
      }
      if (!shouldRetainCheckout(error.status, error.code)) clearPending();
      throw error;
    }
  });
}

async function route() {
  state.view = ["products", "cart", "report", "coupons"].includes(location.hash.slice(1)) ? location.hash.slice(1) : "products";
  state.error = "";
  if (state.ready && ["report", "coupons"].includes(state.view)) await loadAdmin();
  render();
}

main.addEventListener("input", event => {
  if (event.target.id === "product-search") {
    state.search = event.target.value;
    document.querySelector("#product-grid").innerHTML = productCards();
  }
  if (event.target.id === "coupon-code") state.coupon = event.target.value;
});
main.addEventListener("change", event => {
  const id = event.target.dataset.quantity;
  if (!id) return;
  const quantity = Number(event.target.value);
  if (!Number.isInteger(quantity) || quantity < 1 || quantity > 1000000) {
    state.error = "Choose a whole-number quantity between 1 and 1,000,000.";
    render();
    return;
  }
  if (locked()) return;
  action(async () => { state.cart = await api(`/carts/${state.cart.id}/items/${encodeURIComponent(id)}`, {method: "PUT", body: {quantity}}); });
});
main.addEventListener("submit", event => {
  if (event.target.id === "checkout-form") { event.preventDefault(); checkout(); }
});
main.addEventListener("click", async event => {
  const category = event.target.closest("[data-category]");
  if (category) { state.category = category.dataset.category; render(); return; }
  const button = event.target.closest("[data-action]");
  if (!button || button.disabled) return;
  const {action: name, id} = button.dataset;
  if (name === "reconnect") { initialize(); return; }
  if (name === "clear-search") { state.search = ""; state.category = "all"; render(); return; }
  if (name === "use-coupon" && !locked()) {
    const code = button.dataset.code;
    await action(async () => {
      await ensureCart();
      state.coupon = code;
      location.hash = "cart";
      toast("Coupon saved for your cart. Add your essentials, then place your order.");
    });
    return;
  }
  await action(async () => {
    if (name === "refresh-admin") await loadAdmin();
    if (name === "generate-coupon") {
      const coupon = await api("/admin/coupons", {method: "POST", body: {}});
      await loadAdmin();
      toast(`Your ${coupon.discount_percent}% coupon is ready to use.`);
    }
    if (["add", "increase", "decrease", "remove"].includes(name)) {
      if (state.pending) throw new Error("Retry your pending checkout before changing your cart.");
      await ensureCart();
      const path = `/carts/${state.cart.id}/items`;
      if (name === "add") {
        // Absolute PUT on existing lines avoids additive retries doubling a cart quantity.
        const existing = state.cart.items.find(item => item.product_id === id);
        state.cart = existing ? await api(`${path}/${encodeURIComponent(id)}`, {method: "PUT", body: {quantity: existing.quantity + 1}}) :
          await api(path, {method: "POST", body: {product_id: id, quantity: 1}});
        toast(`${productName(id)} added to your cart.`);
      } else if (name === "remove") state.cart = await api(`${path}/${encodeURIComponent(id)}`, {method: "DELETE"});
      else {
        const current = state.cart.items.find(item => item.product_id === id);
        state.cart = await api(`${path}/${encodeURIComponent(id)}`, {method: "PUT", body: {quantity: current.quantity + (name === "increase" ? 1 : -1)}});
      }
    }
  });
});
window.addEventListener("hashchange", route);
document.querySelector(".skip-link").addEventListener("click", event => {
  event.preventDefault();
  main.focus();
  main.scrollIntoView({block: "start"});
});

async function initialize() {
  state.error = "";
  state.ready = false;
  render();
  try {
    state.products = (await api("/products")).products;
    let stored;
    try { stored = JSON.parse(readStorage(CHECKOUT_KEY)); } catch { stored = null; }
    state.pending = isPendingCheckout(stored) ? stored : null;
    const cartId = state.pending?.cartId || readStorage(CART_KEY);
    if (cartId) await loadCart(cartId);
    state.ready = true;
    document.querySelector("#connection-state").textContent = "Store connected · USD";
    document.querySelector("#connection-dot").classList.add("connected");
    await route();
  } catch (error) {
    state.error = friendlyError(error);
    document.querySelector("#connection-state").textContent = "Connection unavailable";
    document.querySelector("#connection-dot").classList.remove("connected");
    render();
  }
}
initialize();
