const SESSION_KEY = "daily-supply.chat.session";
const PENDING_KEY = "daily-supply.chat.pending";
const app = document.querySelector("#chat-app");
const drawer = document.querySelector("#chat-drawer");
const isPayment = location.pathname === "/payment";
const params = new URLSearchParams(location.search);
const paymentId = params.get("id");
const state = {session: null, pending: null, payment: null, products: [], busy: false, error: "", draft: "",
  couponDraft: "", quantities: {}, search: "", category: params.get("category") || "all", sort: "featured",
  view: location.hash.slice(1) || "shop", chatOpen: location.pathname === "/chat" && !location.hash,
  report: null, coupons: [], adminLoading: false};
const productInfo = {
  coffee: {category: "pantry", description: "Coffee beans for your daily ritual", label: "The daily favorite", order: 0},
  tea: {category: "pantry", description: "A little pause, beautifully brewed", label: "A quieter moment", order: 1},
  mug: {category: "brewing", description: "Ceramic mug, your everyday companion", order: 2},
  kettle: {category: "brewing", description: "A considered essential for your kitchen", order: 3},
  filter: {category: "brewing", description: "Coffee filters for a smoother cup", order: 4},
};
const money = cents => new Intl.NumberFormat("en-US", {style: "currency", currency: "USD"}).format(cents / 100);
const escape = value => String(value).replace(/[&<>"']/g, char => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[char]));
const icon = name => `<svg class="icon" aria-hidden="true"><use href="#i-${name}"/></svg>`;
const disabled = condition => condition ? " disabled" : "";
const locked = () => state.busy || !!state.pending;
const itemCount = () => state.session?.cart.status === "open" ? state.session.cart.items.reduce((sum, item) => sum + item.quantity, 0) : 0;
const imagePath = id => productInfo[id] ? `/assets/products/${id}.jpg` : "/assets/daily-ritual.jpg";
const breadcrumb = text => `<p class="breadcrumb"><a href="/#shop">Home</a>${icon("chevron")}<span>${escape(text)}</span></p>`;

function read(key, perTab = false) { try { return (perTab ? sessionStorage : localStorage).getItem(key); } catch { return null; } }
function save(key, value, perTab = false) {
  try { (perTab ? sessionStorage : localStorage).setItem(key, value); }
  catch { throw new Error("Enable browser storage to keep your shopping session and retries safe, then reload."); }
}
function clearPending() { sessionStorage.removeItem(PENDING_KEY); state.pending = null; }
async function api(path, body) {
  const response = await fetch(path, body === undefined ? {} : {
    method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body),
  });
  let result;
  try { result = await response.json(); }
  catch { throw new Error("The store response was interrupted. Retry to recover the result safely."); }
  if (!response.ok) {
    const error = new Error(result.error?.message || "The request could not be completed.");
    error.status = response.status;
    error.code = result.error?.code;
    error.details = result.error?.details || {};
    throw error;
  }
  return result;
}
function errorText(error) {
  if (error.code === "INSUFFICIENT_STOCK") return `${state.products.find(product => product.id === error.details.product_id)?.name || "This product"} has ${error.details.available ?? "limited stock"} available. Please adjust your quantity.`;
  if (error.code === "COUPON_NOT_FOUND") return "We couldn’t find that coupon. Check the code and try again.";
  if (error.code === "COUPON_ALREADY_REDEEMED") return "That coupon has already been used. Please try another code or remove it.";
  if (error.code === "NO_ELIGIBLE_MILESTONE") return `Your next coupon is available at ${error.details.next_milestone} completed orders (${error.details.successful_orders} so far).`;
  return error.message;
}
let toastTimer;
function toast(text) {
  const element = document.querySelector("#shop-toast");
  clearTimeout(toastTimer);
  element.textContent = text;
  element.hidden = false;
  toastTimer = setTimeout(() => { element.hidden = true; }, 4500);
}
function notices() {
  return (state.error ? `<div class="notice error" role="alert">${escape(state.error)}</div>` : "") +
    (state.pending && !state.busy ? '<div class="notice">Your previous request needs a reply. <button class="text-link" data-open-chat>Open chat to retry it safely →</button></div>' : "");
}
function empty(title, text, action = '<a class="button primary" href="/#shop">Explore the collection →</a>') {
  return `<div class="empty-state">${icon("bag")}<h2>${title}</h2><p>${text}</p>${action}</div>`;
}
function productPrice(cents) {
  return `<p class="product-price"><small>$</small>${(cents / 100).toFixed(2)}</p>`;
}
function filteredProducts() {
  const search = state.search.trim().toLowerCase();
  return state.products.filter(product => (state.category === "all" || productInfo[product.id]?.category === state.category) &&
    `${product.name} ${product.id}`.toLowerCase().includes(search)).sort((a, b) => {
    if (state.sort === "price-low") return a.unit_price_cents - b.unit_price_cents;
    if (state.sort === "price-high") return b.unit_price_cents - a.unit_price_cents;
    return (productInfo[a.id]?.order ?? 99) - (productInfo[b.id]?.order ?? 99);
  });
}
function productCards() {
  const products = filteredProducts();
  if (!products.length) return empty("No little discoveries here yet", "Try another search or explore all five essentials.", '<button class="button" id="clear-search">Clear search & filters</button>');
  return products.map(product => {
    const info = productInfo[product.id] || {};
    const quantity = state.quantities[product.id] || 1;
    return `<article class="product-card" aria-label="${escape(product.name)}"><div class="product-visual"><img src="${imagePath(product.id)}" alt="${escape(product.name)}" width="800" height="800" loading="lazy">${info.label ? `<span class="product-tag">${info.label}</span>` : ""}<button class="add-button" data-add="${escape(product.id)}" aria-label="Add ${escape(product.name)} to bag"${disabled(locked() || !product.inventory)}>${icon("bag")}</button></div><h3 class="product-name">${escape(product.name)}</h3><p class="product-description">${escape(info.description || "An everyday essential.")}</p>${productPrice(product.unit_price_cents)}<div class="product-lower"><span class="stock ${product.inventory < 5 ? "low" : ""} ${!product.inventory ? "out" : ""}">${product.inventory ? product.inventory < 5 ? `Only ${product.inventory} available` : "Available to order" : "Currently sold out"}</span><select class="quantity-select" data-add-quantity="${escape(product.id)}" aria-label="Quantity to add for ${escape(product.name)}"${disabled(locked() || !product.inventory)}>${Array.from({length: Math.min(5, Math.max(1, product.inventory))}, (_, i) => `<option value="${i + 1}"${quantity === i + 1 ? " selected" : ""}>${i + 1}</option>`).join("")}</select></div></article>`;
  }).join("");
}
function collectionView() {
  return breadcrumb("Everyday essentials") + notices() +
    `<section class="collection-hero" aria-label="The everyday edit"><div class="hero-copy"><p class="eyebrow">THE EVERYDAY EDIT · NO. 001</p><h1>Good days start <br>with little things.</h1><p>Your first cup. Your favorite mug. A few good things that make every day feel a little better.</p><button class="text-link" id="explore-products">Find your everyday favorites ${icon("arrow")}</button></div><div class="hero-photo"><img src="/assets/daily-ritual.jpg" alt="Coffee, green tea, and simple brewing essentials on a sunlit kitchen counter" width="2172" height="724"><div class="hero-photo-note"><strong>A slower start. A better day.</strong>Make room for your daily ritual.</div></div></section>
    <section id="collection" aria-label="Product collection"><div class="collection-heading"><div><h2>Small essentials. Big everyday energy.</h2><p class="subtitle">A considered collection for coffee people, tea people, and the little moments in between.</p></div><span id="result-count" class="result-caption">${filteredProducts().length} ${filteredProducts().length === 1 ? "product" : "products"}</span></div><div class="collection-toolbar">${[["all", "All products"], ["pantry", "Coffee & tea"], ["brewing", "Made for brewing"]].map(([key, text]) => `<button class="filter-pill" data-category="${key}" aria-pressed="${state.category === key}">${text}</button>`).join("")}<label class="sort-label">Sort by<select id="product-sort"><option value="featured"${state.sort === "featured" ? " selected" : ""}>Our everyday edit</option><option value="price-low"${state.sort === "price-low" ? " selected" : ""}>Price: low to high</option><option value="price-high"${state.sort === "price-high" ? " selected" : ""}>Price: high to low</option></select></label></div><div class="product-grid" id="product-grid">${productCards()}</div><div class="collection-note"><span><strong>Good things, thoughtfully selected.</strong><br>Just five essentials. Plenty of possibilities.</span><button class="button" data-open-chat>${icon("chat")}A little help with your order?</button></div></section>`;
}
function totals(quote) {
  return `<div class="summary-line"><span>Subtotal</span><strong>${money(quote.gross_cents)}</strong></div><div class="summary-line"><span>Coupon savings</span><strong>−${money(quote.discount_cents)}</strong></div><div class="summary-line summary-total"><span>Total</span><strong>${money(quote.net_cents)}</strong></div>`;
}
function bagItem(item, paid = false) {
  const name = item.name || item.product_name;
  return `<article class="bag-item"><img src="${imagePath(item.product_id)}" alt="${escape(name)}" width="145" height="145"><div><h2>${escape(name)}</h2><p>${escape(productInfo[item.product_id]?.description || "Everyday essential")}<br>${money(item.unit_price_cents)} each</p>${paid ? `<p>Quantity: ${item.quantity}</p>` : `<div class="quantity-control"><button data-adjust="${escape(item.product_id)}" data-delta="-1" aria-label="Decrease ${escape(name)} quantity"${disabled(locked() || item.quantity <= 1)}>${icon("minus")}</button><input type="number" min="1" max="1000000" step="1" value="${item.quantity}" data-cart-quantity="${escape(item.product_id)}" aria-label="${escape(name)} quantity in bag"${disabled(locked())}><button data-adjust="${escape(item.product_id)}" data-delta="1" aria-label="Increase ${escape(name)} quantity"${disabled(locked())}>${icon("plus")}</button></div><button class="remove-item" data-remove="${escape(item.product_id)}"${disabled(locked())}>Remove product</button>`}</div><strong class="bag-line-price">${money(item.line_total_cents)}</strong></article>`;
}
function bagView() {
  const session = state.session;
  const paid = !!session.order;
  const cart = session.cart;
  const items = paid ? session.order.items : cart.items;
  if (!items.length) return breadcrumb("Shopping bag") + '<h1 class="bag-title">Shopping bag (0)</h1>' + notices() + empty("Your bag has room for good things", "Find your favorite coffee, a new everyday mug, or a quieter cup of tea.");
  const quote = paid ? session.order : session.quote || {gross_cents: cart.gross_cents, discount_cents: 0, net_cents: cart.gross_cents};
  return breadcrumb(paid ? "Order confirmation" : "Shopping bag") + `<h1 class="bag-title">${paid ? "Thank you. Your order is confirmed." : `Shopping bag (${itemCount()})`}</h1>` + notices() +
    `<div class="bag-layout"><section aria-label="Items in shopping bag">${paid ? `<div class="notice success">Demo payment complete. Your order is saved.</div><p class="receipt-id">Order ${escape(session.order.id)}</p>` : ""}<div class="bag-list-heading"><span>Item</span><span>Price</span></div>${items.map(item => bagItem(item, paid)).join("")}<a class="text-link" href="/#shop">Continue shopping ${icon("arrow")}</a></section><aside class="order-summary" aria-label="Order summary"><h2>Order summary</h2>${!paid ? `<details class="coupon-details"${state.couponDraft ? " open" : ""}><summary>Use a discount code</summary><form id="coupon-form" class="coupon-form"><input class="text-input" id="coupon-code" aria-label="Coupon code" placeholder="Enter your coupon code" maxlength="128" value="${escape(state.couponDraft)}" required${disabled(locked())}><button class="button" type="submit"${disabled(locked())}>Apply</button></form></details>` : ""}${session.coupon_code ? `<div class="applied-coupon">${icon("check")}<code>${escape(session.coupon_code)}</code>${!paid ? '<button id="remove-coupon"' + disabled(locked()) + '>Remove</button>' : ""}</div>` : ""}${session.quote_error && !paid ? `<div class="notice error">${escape(session.quote_error.message)}</div>` : ""}${totals(quote)}<p class="summary-note">${paid ? "Your purchase is stored as an order receipt." : "Demo order · USD. No delivery fees or taxes are added."}</p>${paid ? '<a class="checkout-button" href="/#shop">Find your next good thing<span>' + icon("arrow") + '</span></a>' : `<button class="checkout-button" data-command="checkout"${disabled(locked())}>Continue to checkout<span>${icon("arrow")}</span></button>`}<div class="assurance"><p>${icon("bag")}Review your order before you confirm.</p><p>${icon("check")}Demo payment only. No real charge.</p></div></aside></div>`;
}
function paymentView() {
  const payment = state.payment;
  if (!payment) return breadcrumb("Demo checkout") + '<h1 class="bag-title">Demo checkout</h1>' + notices() + '<button class="button" id="reload-page">Try again</button> <a class="button" href="/">Back to the shop</a>';
  const paid = !!payment.order;
  const quote = payment.order || payment.quote;
  const back = `/chat?session=${encodeURIComponent(payment.session_id)}#bag`;
  return breadcrumb(paid ? "Order confirmation" : "Demo checkout") + notices() + `<div class="payment-layout"><section class="payment-explainer"><span class="mode-label">${paid ? "ORDER CONFIRMED" : "DEMO CHECKOUT"}</span>${paid ? `<div class="receipt-check">${icon("check")}</div>` : ""}<h1>${paid ? "A good choice.<br>All confirmed." : "One last step to<br>your daily ritual."}</h1><p>${paid ? "Thank you for shopping with The Daily Supply. Your order is saved and your demo payment is complete." : "A few good things, ready for your everyday. Review your bag and confirm your demo payment below."}</p><p>${paid ? "Refreshing this page returns your original receipt." : "No card details are needed. No money is charged. Selecting Pay demo places your order and confirms stock and coupon availability."}</p>${payment.status === "superseded" ? '<div class="notice error">Your bag changed. Return to your bag and continue to checkout again.</div>' : ""}<p class="receipt-id">${paid ? `Order ${escape(payment.order.id)}` : `Demo payment ${escape(payment.id)}`}</p><a class="button" href="${back}">Back to your bag${icon("arrow")}</a></section><aside class="order-summary"><h2>${paid ? "Your receipt" : "Order summary"}</h2>${quote.items.map(item => `<div class="payment-item"><img src="${imagePath(item.product_id)}" alt="${escape(item.product_name)}" width="65" height="65"><div><strong>${escape(item.product_name)}</strong><p>Quantity: ${item.quantity}</p></div><span>${money(item.line_total_cents)}</span></div>`).join("")}${quote.coupon_code ? `<div class="applied-coupon"><code>${escape(quote.coupon_code)}</code></div>` : ""}${totals(quote)}${!paid && payment.status === "ready" ? `<button class="checkout-button" id="pay-demo"${disabled(state.busy)}>${state.busy ? "Confirming…" : `Pay demo · ${money(quote.net_cents)}`}<span>${icon("arrow")}</span></button>` : `<div class="notice ${paid ? "success" : "error"}">${paid ? "Payment complete. Enjoy your good things." : "This payment link is no longer active."}</div>`}<p class="summary-note">Demo payment only · no real charge</p></aside></div>`;
}
function adminHeading(title, subtitle, action) {
  return breadcrumb("Administration") + `<div class="admin-heading"><div><h1>${title}</h1><p class="subtitle">${subtitle}</p></div>${action}</div>` + notices();
}
function reportView() {
  const heading = adminHeading("A little perspective.", "Your store overview, from completed orders.", '<button class="button" id="refresh-admin"' + disabled(state.adminLoading || state.busy) + '>Refresh report</button>');
  if (state.adminLoading) return heading + '<div class="loading-state"><span class="loader"></span>Gathering your store report…</div>';
  if (!state.report) return heading + empty("Report unavailable", "Please refresh the report to try again.", "");
  const report = state.report;
  return heading + `<div class="stat-grid">${[["Gross revenue", money(report.gross_revenue_cents)], ["Coupon savings", money(report.total_discounts_cents)], ["Net revenue", money(report.net_revenue_cents)], ["Completed orders", report.successful_orders]].map(([label, value]) => `<article class="stat"><p>${label}</p><strong>${value}</strong></article>`).join("")}</div><section class="admin-panel"><h2>The good things people picked</h2>${report.purchased_quantity_by_product.length ? `<table><thead><tr><th>PRODUCT</th><th>UNITS PURCHASED</th></tr></thead><tbody>${report.purchased_quantity_by_product.map(item => `<tr><td>${escape(state.products.find(product => product.id === item.product_id)?.name || item.product_id)}</td><td>${item.quantity}</td></tr>`).join("")}</tbody></table>` : '<p class="subtitle">Completed purchases will appear here.</p>'}</section><section class="admin-panel"><h2>A little thank you, by the numbers</h2><p class="subtitle">${report.coupons.generated} coupons generated · ${report.coupons.available} available · ${report.coupons.redeemed} redeemed</p><a class="text-link" href="/#coupons">Manage coupons ${icon("arrow")}</a></section>`;
}
function couponsView() {
  const heading = adminHeading("A little thank you.", "Generate an eligible reward, then use its code in your shopping bag or chat.", '<button class="button primary" id="generate-coupon"' + disabled(locked() || state.adminLoading) + '>Generate coupon</button>');
  if (state.adminLoading) return heading + '<div class="loading-state"><span class="loader"></span>Loading coupons…</div>';
  if (!state.coupons.length) return heading + empty("Good things are worth a little reward", "Coupons become available after each configured order milestone. Complete enough orders, then generate a code.", "");
  return heading + `<div class="coupon-list">${state.coupons.map(coupon => `<article class="coupon-card"><div><strong>${coupon.discount_percent}% off your order</strong><code>${escape(coupon.code)}</code><p>Completed order milestone ${coupon.milestone}</p></div><span class="badge ${coupon.status}">${coupon.status}</span>${coupon.status === "available" ? `<button class="button small" data-apply-coupon="${escape(coupon.code)}"${disabled(locked())}>Apply to bag ${icon("arrow")}</button>` : ""}</article>`).join("")}</div>`;
}
function chatMessage(role, text, turn = null) {
  return `<article class="chat-message ${role}${turn?.error ? " error" : ""}"><span class="chat-speaker">${role === "user" ? "You" : "Daily assistant"}</span><p>${escape(text)}</p>${turn?.error ? `<span class="error-code">${escape(turn.error.code)}</span>` : ""}${turn?.trace.length ? `<details class="tool-trace"><summary>See tool steps · ${turn.trace.length}</summary><ol>${turn.trace.map(trace => `<li><strong>${escape(trace.tool)}</strong> · ${escape(trace.status)}<pre>${escape(JSON.stringify({arguments: trace.arguments, result: trace.result, error: trace.error}, null, 2))}</pre></li>`).join("")}</ol></details>` : ""}</article>`;
}
function renderChat() {
  if (!state.session || isPayment) return;
  const session = state.session;
  const ai = session.mode === "groq";
  const modeNote = ai
    ? `AI shopping assistant · Groq (${session.model}). Describe what you'd like, or use the example commands. Chat and the shop share your bag.`
    : "Offline demo · try the example commands. Chat and the shop share your bag.";
  const hint = ai ? "Try: Could you put two bags of coffee and a mug in my basket, then get checkout ready?"
    : "One command per message. You can set coffee to 3, remove mug, or remove coupon.";
  drawer.innerHTML = `<header class="chat-drawer-header">${icon("chat")}<div><h2>A little help, right here.</h2><p>The Daily Supply · shopping chat</p></div><button class="icon-button" id="close-chat" aria-label="Close shopping chat">${icon("close")}</button></header><p class="chat-mode-note">${escape(modeNote)}</p>${state.error ? `<div class="notice error" role="alert">${escape(state.error)}</div>` : ""}${state.pending && !state.busy ? '<div class="notice">Retry your last message to confirm its saved result.</div>' : ""}<div class="chat-log" role="log" aria-label="Chat messages" aria-live="polite">${chatMessage("assistant", 'Welcome! Try “add 2 coffee and 1 mug”, “apply coupon YOUR-CODE”, or “checkout”. You can also browse the collection and add things to the same bag.')}${session.turns.map(turn => chatMessage("user", turn.user_message) + chatMessage("assistant", turn.message, turn)).join("")}${state.pending && !session.turns.some(turn => turn.request_id === state.pending.request_id) ? chatMessage("user", state.pending.message) : ""}${state.busy ? chatMessage("assistant", "Taking care of that…") : ""}</div><div class="chat-suggestions">${["Show products", "Show cart", "Add 1 tea", "Checkout"].map(command => `<button data-command="${command}"${disabled(locked())}>${command}</button>`).join("")}</div><form id="chat-form" class="chat-composer"><label for="chat-message">What can we help you find?</label><div class="chat-input-row"><input id="chat-message" class="text-input" maxlength="500" autocomplete="off" placeholder="e.g. add 1 green tea" value="${escape(state.draft)}" required${disabled(locked())}><button class="button primary" type="submit"${disabled(locked())}>Send →</button></div><p class="chat-hint">${escape(hint)}</p>${state.pending && !state.busy ? '<button class="button small chat-retry" type="button" id="retry-message">Retry last message safely →</button>' : ""}</form><button class="chat-new" id="new-chat"${disabled(locked())}>Start a new shopping session</button>`;
  if (state.chatOpen && !drawer.open) drawer.showModal();
  if (!state.chatOpen && drawer.open) drawer.close();
  const log = drawer.querySelector(".chat-log");
  log.scrollTop = log.scrollHeight;
}
function render() {
  const modeMenu = document.querySelector("[data-chat-mode]");
  if (modeMenu) modeMenu.textContent = state.session?.mode === "groq" ? "Shopping chat · Groq AI" : "Shopping chat · offline demo";
  app.setAttribute("aria-busy", String(state.busy || state.adminLoading));
  const count = isPayment && !state.session && state.payment?.status === "ready" ? state.payment.quote.items.reduce((sum, item) => sum + item.quantity, 0) : itemCount();
  const badge = document.querySelector("#bag-count");
  badge.textContent = count;
  badge.hidden = !count;
  document.querySelector(".chat-launcher").hidden = isPayment || state.view !== "shop";
  document.querySelector(".bag-link").setAttribute("aria-label", `Shopping bag (${count} ${count === 1 ? "item" : "items"})`);
  document.querySelectorAll(".header-bottom [data-category]").forEach(button => button.setAttribute("aria-pressed", String(button.dataset.category === state.category && state.view === "shop" && !isPayment)));
  if (isPayment) app.innerHTML = paymentView();
  else if (!state.session) app.innerHTML = breadcrumb("Everyday essentials") + notices() + '<div class="loading-state">The store is unavailable. Please reconnect.<button class="button" id="reload-page">Reconnect</button></div>';
  else app.innerHTML = ({bag: bagView, report: reportView, coupons: couponsView}[state.view] || collectionView)();
  document.title = `The Daily Supply · ${isPayment ? "Demo checkout" : ({bag: "Shopping bag", report: "Admin overview", coupons: "Coupons"}[state.view] || "Everyday essentials")}`;
  renderChat();
}
async function loadSession(id) { state.session = await api(`/chat/sessions/${encodeURIComponent(id)}`); }
async function refreshProducts() { state.products = (await api("/products")).products; }
async function send(text, retry = false) {
  if (state.busy || (!retry && state.pending) || !state.session) return;
  state.busy = true;
  state.error = "";
  try {
    if (!retry) {
      const pending = {sessionId: state.session.id, request_id: crypto.randomUUID(), message: text, expected_version: state.session.version};
      // Persist this exact turn per tab before sending. Repeated adds must replay rather than run twice.
      save(PENDING_KEY, JSON.stringify(pending), true);
      state.pending = pending;
      state.draft = "";
    }
    render();
    const {sessionId, ...body} = state.pending;
    const result = await api(`/chat/sessions/${encodeURIComponent(sessionId)}/messages`, body);
    await loadSession(sessionId);
    clearPending();
    if (result.error) state.error = errorText(result.error);
    else { state.couponDraft = ""; toast(result.message); }
    try { await refreshProducts(); } catch { /* The completed turn remains authoritative if catalog refresh fails. */ }
    if (result.redirect_url) { location.assign(result.redirect_url); return; }
    return result;
  } catch (error) {
    state.error = errorText(error) || "Connection interrupted. Open chat and retry your last message safely.";
    if (error.status >= 400 && error.status < 500 && error.status !== 408) {
      const id = state.pending?.sessionId || state.session.id;
      try { await loadSession(id); clearPending(); } catch { /* Keep the pending envelope until recovery is possible. */ }
    }
  } finally {
    state.busy = false;
    render();
    if (state.chatOpen && !state.pending) drawer.querySelector("#chat-message")?.focus();
  }
}
async function pay() {
  if (state.busy) return;
  state.busy = true;
  state.error = "";
  render();
  try {
    const order = await api(`/payments/${encodeURIComponent(paymentId)}/confirm`, {});
    state.payment = {...state.payment, order, status: "paid"};
    try { await loadSession(state.payment.session_id); } catch { state.session = null; /* Keep a confirmed payment visible. */ }
  } catch (error) { state.error = errorText(error) || "Connection interrupted. Select Pay demo again to recover your original order."; }
  finally { state.busy = false; render(); }
}
async function loadAdmin() {
  state.adminLoading = true;
  render();
  try { [state.report, {coupons: state.coupons}] = await Promise.all([api("/admin/report"), api("/admin/coupons")]); }
  catch (error) { state.error = errorText(error); }
  finally { state.adminLoading = false; render(); }
}
function updateProductGrid() {
  const grid = document.querySelector("#product-grid");
  if (grid) { grid.innerHTML = productCards(); document.querySelector("#result-count").textContent = `${filteredProducts().length} ${filteredProducts().length === 1 ? "product" : "products"}`; }
}
function openChat() {
  if (isPayment) { location.assign(`/chat?session=${encodeURIComponent(state.payment?.session_id || "")}`); return; }
  state.chatOpen = true;
  renderChat();
  drawer.querySelector("#chat-message")?.focus();
}
function closeChat() { state.chatOpen = false; drawer.close(); document.querySelector("#chat-toggle").focus(); }
function shopCategory(category) {
  if (isPayment) { location.assign(`/?category=${encodeURIComponent(category)}#shop`); return; }
  state.category = category;
  state.view = "shop";
  if (location.hash !== "#shop") location.hash = "shop";
  render();
}
async function route() {
  state.view = ["bag", "report", "coupons"].includes(location.hash.slice(1)) ? location.hash.slice(1) : "shop";
  state.error = "";
  if (state.session && ["report", "coupons"].includes(state.view)) await loadAdmin();
  else render();
  document.querySelector("#site-menu").hidden = true;
  document.querySelector("#menu-toggle").setAttribute("aria-expanded", "false");
}
document.addEventListener("input", event => {
  if (event.target.id === "chat-message") state.draft = event.target.value;
  if (event.target.id === "coupon-code") state.couponDraft = event.target.value;
  if (event.target.id === "product-search") {
    state.search = event.target.value;
    if (isPayment) return;
    if (state.view !== "shop") { state.view = "shop"; location.hash = "shop"; render(); }
    updateProductGrid();
  }
});
document.addEventListener("change", event => {
  if (event.target.id === "product-sort") { state.sort = event.target.value; updateProductGrid(); }
  if (event.target.dataset.addQuantity) state.quantities[event.target.dataset.addQuantity] = Number(event.target.value);
  if (event.target.dataset.cartQuantity && !locked()) {
    const quantity = Number(event.target.value);
    if (!Number.isInteger(quantity) || quantity < 1 || quantity > 1000000) { state.error = "Choose a whole-number quantity between 1 and 1,000,000."; render(); return; }
    send(`set ${event.target.dataset.cartQuantity} to ${quantity}`);
  }
});
document.addEventListener("submit", event => {
  if (event.target.id === "search-form") { event.preventDefault(); if (isPayment) location.assign(`/?search=${encodeURIComponent(state.search)}#shop`); else document.querySelector("#collection")?.scrollIntoView({block: "start"}); }
  if (event.target.id === "chat-form") { event.preventDefault(); if (state.draft.trim()) send(state.draft.trim()); }
  if (event.target.id === "coupon-form") { event.preventDefault(); if (state.couponDraft.trim()) send(`apply coupon ${state.couponDraft.trim()}`); }
});
document.addEventListener("click", async event => {
  const button = event.target.closest("button");
  if (!button || button.disabled) return;
  if (button.hasAttribute("data-open-chat")) { openChat(); return; }
  if (button.id === "close-chat") { closeChat(); return; }
  if (button.id === "menu-toggle") {
    const menu = document.querySelector("#site-menu");
    menu.hidden = !menu.hidden;
    button.setAttribute("aria-expanded", String(!menu.hidden));
    return;
  }
  if (button.dataset.category) { shopCategory(button.dataset.category); return; }
  if (button.id === "explore-products") { document.querySelector("#collection").scrollIntoView({behavior: "smooth", block: "start"}); return; }
  if (button.id === "clear-search") { state.search = ""; state.category = "all"; document.querySelector("#product-search").value = ""; render(); return; }
  if (button.id === "reload-page") { location.reload(); return; }
  if (button.id === "pay-demo") { pay(); return; }
  if (button.id === "retry-message") { send(null, true); return; }
  if (button.id === "refresh-admin") { loadAdmin(); return; }
  if (button.dataset.command) { send(button.dataset.command); return; }
  if (button.dataset.add) {
    const id = button.dataset.add;
    const quantity = state.quantities[id] || 1;
    const result = await send(`add ${quantity} ${id}`);
    if (result && !result.error) { state.quantities[id] = 1; updateProductGrid(); }
    return;
  }
  if (button.dataset.adjust && !locked()) {
    const item = state.session.cart.items.find(item => item.product_id === button.dataset.adjust);
    if (item) send(`set ${item.product_id} to ${item.quantity + Number(button.dataset.delta)}`);
    return;
  }
  if (button.dataset.remove) { send(`remove ${button.dataset.remove}`); return; }
  if (button.id === "remove-coupon") { send("remove coupon"); return; }
  if (button.dataset.applyCoupon) {
    state.view = "bag";
    location.hash = "bag";
    await send(`apply coupon ${button.dataset.applyCoupon}`);
    return;
  }
  if (button.id === "generate-coupon" && !locked()) {
    state.busy = true;
    state.error = "";
    render();
    try { const coupon = await api("/admin/coupons", {}); toast(`Your ${coupon.discount_percent}% coupon is ready.`); await loadAdmin(); }
    catch (error) { state.error = errorText(error); }
    finally { state.busy = false; render(); }
  }
  if (button.id === "new-chat" && !locked()) {
    state.busy = true;
    render();
    try {
      const session = await api("/chat/sessions", {});
      save(SESSION_KEY, session.id);
      state.session = session;
      state.error = state.draft = state.couponDraft = "";
      state.view = "shop";
      history.replaceState(null, "", "/#shop");
    } catch (error) { state.error = errorText(error); }
    finally { state.busy = false; render(); }
  }
});
drawer.addEventListener("cancel", event => { event.preventDefault(); closeChat(); });
window.addEventListener("hashchange", route);
document.addEventListener("keydown", event => {
  if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") { event.preventDefault(); if (drawer.open) closeChat(); document.querySelector("#product-search").focus(); }
  if (event.key === "Escape") { document.querySelector("#site-menu").hidden = true; document.querySelector("#menu-toggle").setAttribute("aria-expanded", "false"); }
});
async function initialize() {
  try {
    state.search = params.get("search") || "";
    document.querySelector("#product-search").value = state.search;
    if (isPayment) {
      if (!paymentId) throw new Error("The payment link is missing. Return to your shopping bag and continue to checkout.");
      state.payment = await api(`/payments/${encodeURIComponent(paymentId)}`);
      try { await loadSession(state.payment.session_id); } catch { /* A readable receipt remains useful if the bag refresh fails. */ }
    } else {
      await refreshProducts();
      let pending;
      try { pending = JSON.parse(read(PENDING_KEY, true)); } catch { pending = null; }
      state.pending = pending && typeof pending.sessionId === "string" && typeof pending.request_id === "string" && typeof pending.message === "string" && Number.isInteger(pending.expected_version) ? pending : null;
      const id = state.pending?.sessionId || params.get("session") || read(SESSION_KEY);
      if (id) {
        try { await loadSession(id); }
        catch (error) { if (error.code !== "CHAT_NOT_FOUND") throw error; clearPending(); }
      }
      if (!state.session) state.session = await api("/chat/sessions", {});
      save(SESSION_KEY, state.session.id);
      if (state.pending) state.chatOpen = true;
      if (["report", "coupons"].includes(state.view)) await loadAdmin();
    }
  } catch (error) { state.error = errorText(error) || "The store is unavailable. Please reconnect."; }
  finally { render(); }
}
initialize();
