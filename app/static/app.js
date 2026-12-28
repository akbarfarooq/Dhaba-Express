const root = document.querySelector("#dhaba");
const base = (document.querySelector("[data-api]")?.dataset.api ?? "").replace(/\/$/, "");
const requestUrl = (path) => path.startsWith("/auth/") ? path : base + path;
const $ = (id) => document.getElementById(id);
const currency = (amount) => `Rs ${Number(amount).toLocaleString("en-PK")}`;
const state = {
  token: "", user: null, menu: new Map(), cart: new Map(), streams: new Map(),
  orders: new Map(), offset: 0, staffDishes: [], chat: null, refreshing: null,
};

function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function button(label, onClick) {
  const node = element("button", label, "secondary");
  node.type = "button";
  node.addEventListener("click", () => run(onClick));
  return node;
}

function notice(text = "") {
  $("feedback").textContent = text;
}

async function run(action) {
  try {
    await action();
  } catch (error) {
    if (error.name !== "AbortError") notice(error.message || "Request failed");
  }
}

async function renew() {
  if (!state.refreshing) {
    state.refreshing = (async () => {
      const response = await fetch("/auth/refresh", { method: "POST", credentials: "include" });
      if (!response.ok) return false;
      state.token = (await response.json()).access_token;
      return true;
    })().finally(() => { state.refreshing = null; });
  }
  return state.refreshing;
}

async function request(path, options = {}, retry = true) {
  const headers = new Headers(options.headers);
  if (state.token) headers.set("Authorization", `Bearer ${state.token}`);
  const response = await fetch(requestUrl(path), { ...options, headers });
  if (response.status === 401 && retry && state.token && await renew()) {
    return request(path, options, false);
  }
  return response;
}

async function api(path, options, retry) {
  const response = await request(path, options, retry);
  if (response.status === 204) return null;
  const data = await response.json();
  if (!response.ok) {
    throw new Error(Array.isArray(data.detail) ? data.detail.map((error) => error.msg).join(". ") : data.detail || "Request failed");
  }
  return data;
}

function json(method, data) {
  return { method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(data) };
}

function renderCart() {
  const rows = [...state.cart].map(([id, quantity]) => {
    const dish = state.menu.get(id);
    const row = element("div", undefined, "row");
    row.append(element("span", `${quantity} × ${dish.name} · ${currency(quantity * dish.price)}`),
      button("Remove", () => { state.cart.delete(id); renderCart(); }));
    return row;
  });
  if (!rows.length) rows.push(element("p", "Your order is empty."));
  $("cart").replaceChildren(...rows);
}

async function loadMenu() {
  const form = new FormData($("filters"));
  const query = new URLSearchParams([...form].filter(([, value]) => value));
  const dishes = await api(`/menu?${query}`);
  $("menu").replaceChildren(...dishes.map((dish) => {
    state.menu.set(dish.id, dish);
    const card = element("article", undefined, "dish");
    const image = document.createElement("img");
    image.alt = dish.name;
    image.hidden = true;
    image.addEventListener("load", () => { image.hidden = false; });
    image.src = `${base}/menu/${dish.id}/photo`;
    const content = element("div", undefined, "dish-content");
    content.append(element("h3", dish.name), element("p", currency(dish.price) + (dish.spicy ? " · Spicy" : "")));
    if (state.user) {
      const row = element("div", undefined, "row");
      const quantity = document.createElement("input");
      Object.assign(quantity, { type: "number", min: "1", max: "20", value: "1" });
      quantity.setAttribute("aria-label", `Quantity for ${dish.name}`);
      row.append(quantity, button("Add", () => {
        const amount = Number(quantity.value);
        if (!Number.isInteger(amount) || amount < 1 || amount > 20) throw new Error("Quantity must be from 1 to 20");
        if (!state.cart.has(dish.id) && state.cart.size >= 10) throw new Error("Choose up to ten different dishes");
        state.cart.set(dish.id, amount);
        renderCart();
      }));
      content.append(row);
    }
    card.append(image, content);
    return card;
  }));
  if (!dishes.length) $("menu").append(element("p", "No dishes match your filters."));
}

function renderOrders() {
  $("orders").replaceChildren(...[...state.orders.values()].map((order) => {
    const card = element("article", undefined, "order stack");
    const stateLine = order.status === "delivered" && order.delivery_minutes
      ? `delivered · ${order.delivery_minutes} min estimate` : order.status;
    card.append(element("strong", `Order #${order.id} · ${stateLine}`),
      element("p", `${order.items.map((item) => `${item.quantity} × ${item.dish_name}`).join(", ")} · ${currency(order.total)}`));
    const actions = element("div", undefined, "row");
    actions.append(button("Chat", () => openChat(order.id)));
    if (order.status === "placed") {
      actions.append(button("Cancel", async () => {
        await api(`/orders/${order.id}/cancel`, { method: "POST" });
        await loadOrders();
      }));
    }
    card.append(actions);
    return card;
  }));
  if (!state.orders.size) $("orders").append(element("p", "No orders on this page."));
}

const terminal = new Set(["delivered", "failed", "cancelled"]);
const pause = (delay) => new Promise((resolve) => setTimeout(resolve, delay));

async function watchOrder(id, controller) {
  const { signal } = controller;
  while (!signal.aborted) {
    try {
      const response = await request(`/orders/${id}/events`, { signal });
      if (!response.ok || !response.body) return;
      const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
      let buffer = "";
      try {
        while (!signal.aborted) {
          const chunk = await reader.read();
          if (chunk.done) break;
          buffer += chunk.value;
          let end;
          while ((end = buffer.indexOf("\n\n")) !== -1) {
            const frame = buffer.slice(0, end);
            buffer = buffer.slice(end + 2);
            if (!frame.startsWith("data: ")) continue;
            const event = JSON.parse(frame.slice(6));
            const order = state.orders.get(event.order_id);
            if (order) Object.assign(order, event);
            renderOrders();
            if (terminal.has(event.status)) return;
          }
        }
      } finally {
        await reader.cancel().catch(() => {});
      }
      await pause(500);
    } catch {
      if (!signal.aborted) await pause(1000);
    }
  }
}

async function loadOrders() {
  if (!state.user) return;
  const orders = await api(`/orders?limit=20&offset=${state.offset}`);
  state.orders = new Map(orders.map((order) => [order.id, order]));
  for (const controller of state.streams.values()) controller.abort();
  state.streams.clear();
  for (const order of orders) {
    if (!terminal.has(order.status)) {
      const controller = new AbortController();
      state.streams.set(order.id, controller);
      void watchOrder(order.id, controller).finally(() => {
        if (state.streams.get(order.id) === controller) state.streams.delete(order.id);
      });
    }
  }
  $("previous-orders").hidden = state.offset === 0;
  $("next-orders").hidden = orders.length < 20;
  renderOrders();
}

function closeChat() {
  const active = state.chat;
  state.chat = null;
  if (active?.socket && active.socket.readyState < WebSocket.CLOSING) active.socket.close();
  $("chat").hidden = true;
}

function openChat(id) {
  closeChat();
  const active = { id, cursor: 0, socket: null };
  state.chat = active;
  $("chat-title").textContent = `Chat · Order #${id}`;
  $("messages").replaceChildren();
  $("chat").hidden = false;
  $("chat").scrollIntoView({ block: "nearest" });

  async function connect() {
    await api("/auth/me");
    if (state.chat !== active) return;
    const url = new URL(`${base}/orders/${id}/chat`, location.href);
    url.protocol = url.protocol === "https:" ? "wss:" : "ws:";
    const socket = new WebSocket(url);
    active.socket = socket;
    socket.addEventListener("open", () => socket.send(JSON.stringify({ token: state.token, last_seen_id: active.cursor })));
    socket.addEventListener("message", ({ data }) => {
      if (state.chat !== active) return;
      const message = JSON.parse(data);
      if (message.error) return notice(message.error);
      if (message.id <= active.cursor) return;
      active.cursor = message.id;
      $("messages").append(element("li", `${message.author}: ${message.text}`));
      $("messages").scrollTop = $("messages").scrollHeight;
    });
    socket.addEventListener("close", ({ code }) => {
      if (state.chat !== active) return;
      if (code === 1008) {
        notice("This chat is unavailable. Check the order ID or sign in again.");
        return;
      }
      setTimeout(() => { if (state.chat === active) void run(connect); }, 750);
    });
  }
  return connect();
}

async function loadSales() {
  const report = await api("/reports/sales");
  $("sales").replaceChildren(
    element("p", `${report.orders} orders · ${currency(report.revenue)} delivered revenue`),
    element("p", report.best_seller ? `Best seller: ${report.best_seller}` : "No delivered orders yet."),
    element("p", Object.entries(report.by_status).map(([name, count]) => `${name}: ${count}`).join(" · ")),
  );
}

async function loadStaffMenu(selected = "") {
  state.staffDishes = await api("/menu/manage");
  const picker = $("dish-picker");
  picker.replaceChildren(new Option("New dish", ""), ...state.staffDishes.map((dish) => new Option(dish.name, dish.id)));
  picker.value = selected;
  fillDish();
}

function fillDish() {
  const form = $("edit-dish");
  const dish = state.staffDishes.find(({ id }) => String(id) === $("dish-picker").value);
  form.elements.name.value = dish?.name ?? "";
  form.elements.price.value = dish?.price ?? "";
  form.elements.spicy.checked = dish?.spicy ?? false;
  form.elements.available.checked = dish?.available ?? true;
  form.elements.photo.value = "";
}

async function setIdentity(user) {
  state.user = user;
  $("identity").textContent = user ? `Signed in as ${user.username}` : "";
  $("logout").hidden = !user;
  $("auth").hidden = Boolean(user);
  $("customer").hidden = !user;
  $("staff").hidden = user?.role !== "staff";
  await loadMenu();
  if (user) await loadOrders();
  if (user?.role === "staff") await Promise.all([loadSales(), loadStaffMenu()]);
}

if (root) {
  $("auth").addEventListener("submit", (event) => {
    event.preventDefault();
    void run(async () => {
      const { username, password } = Object.fromEntries(new FormData(event.currentTarget));
      if (event.submitter?.value === "register") await api("/auth/register", json("POST", { username, password }));
      const token = await api("/auth/token", { method: "POST", credentials: "include", body: new URLSearchParams({ username, password }) }, false);
      state.token = token.access_token;
      $("auth").reset();
      await setIdentity(await api("/auth/me"));
      notice();
    });
  });
  $("logout").addEventListener("click", () => void run(async () => {
    await api("/auth/logout", { method: "POST", credentials: "include" }, false);
    for (const controller of state.streams.values()) controller.abort();
    state.streams.clear();
    state.cart.clear();
    state.orders.clear();
    state.offset = 0;
    state.token = "";
    closeChat();
    renderCart();
    await setIdentity(null);
    notice();
  }));
  $("filters").addEventListener("submit", (event) => { event.preventDefault(); void run(loadMenu); });
  $("checkout").addEventListener("submit", (event) => {
    event.preventDefault();
    void run(async () => {
      if (!state.cart.size) throw new Error("Choose a dish before placing an order");
      const { address, note } = Object.fromEntries(new FormData(event.currentTarget));
      const items = [...state.cart].map(([dish_id, quantity]) => ({ dish_id, quantity }));
      const order = await api("/orders", json("POST", { address, note: note || null, items }));
      state.cart.clear();
      state.offset = 0;
      renderCart();
      $("checkout").reset();
      await loadOrders();
      notice(`Order #${order.id} placed.`);
    });
  });
  $("reload-orders").addEventListener("click", () => void run(loadOrders));
  $("previous-orders").addEventListener("click", () => { state.offset -= 20; void run(loadOrders); });
  $("next-orders").addEventListener("click", () => { state.offset += 20; void run(loadOrders); });
  $("cook").addEventListener("click", () => void run(async () => {
    const result = await api("/kitchen/cook", { method: "POST" });
    notice(result.waiting ? `Started processing ${result.waiting} waiting order(s).` : "No waiting orders.");
  }));
  $("report").addEventListener("click", () => void run(loadSales));
  $("staff-chat").addEventListener("submit", (event) => {
    event.preventDefault();
    const id = Number(new FormData(event.currentTarget).get("id"));
    void run(() => openChat(id));
  });
  $("close-chat").addEventListener("click", closeChat);
  $("send").addEventListener("submit", (event) => {
    event.preventDefault();
    if (state.chat?.socket?.readyState !== WebSocket.OPEN) return notice("Chat is reconnecting. Try again shortly.");
    state.chat.socket.send(JSON.stringify({ text: new FormData(event.currentTarget).get("text") }));
    event.currentTarget.reset();
  });
  $("dish-picker").addEventListener("change", fillDish);
  $("edit-dish").addEventListener("submit", (event) => {
    event.preventDefault();
    void run(async () => {
      const data = new FormData(event.currentTarget);
      const id = data.get("id");
      const photo = data.get("photo");
      if (photo.size > 2 * 1024 * 1024) throw new Error("Photo must be 2 MiB or smaller");
      const dish = await api(id ? `/menu/${id}` : "/menu", json(id ? "PATCH" : "POST", {
        name: data.get("name"), price: Number(data.get("price")), spicy: data.has("spicy"), available: data.has("available"),
      }));
      if (photo.size) {
        const body = new FormData();
        body.set("photo", photo);
        await api(`/menu/${dish.id}/photo`, { method: "PUT", body });
      }
      await Promise.all([loadStaffMenu(String(dish.id)), loadMenu()]);
      notice(`${dish.name} saved.`);
    });
  });
  renderCart();
  void run(async () => {
    await loadMenu();
    if (await renew()) await setIdentity(await api("/auth/me"));
  });
}
