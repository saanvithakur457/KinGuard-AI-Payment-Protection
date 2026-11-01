/* PayPal Sandbox buttons. The client SECRET never appears here: orders are
   created and captured by the Flask server (/api/create-order, /api/capture-order). */
const KinPay = (() => {
  let sdkPromise = null;

  function loadSdk(clientId) {
    if (window.paypal) return Promise.resolve();
    if (!sdkPromise) {
      sdkPromise = new Promise((resolve, reject) => {
        const script = document.createElement("script");
        script.src = "https://www.paypal.com/sdk/js?client-id=" + encodeURIComponent(clientId) + "&currency=USD&intent=capture";
        script.onload = resolve;
        script.onerror = () => reject(new Error("Could not load the PayPal SDK."));
        document.head.appendChild(script);
      });
    }
    return sdkPromise;
  }

  async function post(path, body) {
    const res = await fetch(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.error || "Request failed (" + res.status + ").");
    return data;
  }

  /** Render PayPal buttons into containerId for the given amount. */
  async function render({ containerId, clientId, amount, onSuccess, onError }) {
    const container = document.getElementById(containerId);
    container.textContent = "";
    try {
      await loadSdk(clientId);
      await window.paypal.Buttons({
        createOrder: async () => (await post("/api/create-order", { amount })).id,
        onApprove: async (data) => onSuccess(await post("/api/capture-order", { order_id: data.orderID })),
        onError: (err) => onError(new Error((err && err.message) || "PayPal reported a problem.")),
      }).render("#" + containerId);
    } catch (err) {
      onError(err);
    }
  }

  return { render };
})();
/* KinGuard front end: connects the form to the Flask API.
   User-supplied text is only ever written with textContent, never innerHTML. */
(() => {
  const $ = (id) => document.getElementById(id);

  const LEVELS = {
    low: { icon: "\u2713", title: "Low risk" },
    caution: { icon: "!", title: "Be careful" },
    high: { icon: "\u2715", title: "High risk: pause" },
  };

  const state = { config: { paypal_enabled: false, paypal_client_id: "", ai_enabled: false }, analysis: null, amount: 0, timer: null };

  async function api(path, options = {}) {
    const res = await fetch(path, { headers: { "Content-Type": "application/json" }, ...options });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.error || "Request failed (" + res.status + ").");
    return data;
  }

  function show(el, visible) { el.classList.toggle("hidden", !visible); }

  /* ---------- 1. AI Shield ---------- */
  async function onCheck(event) {
    event.preventDefault();
    $("check-error").textContent = "";
    stopCooling();
    $("review-msg").textContent = "";
    $("pay-msg").textContent = "";
    $("pay-error").textContent = "";
    $("paypal-buttons").textContent = "";

    const button = $("check-btn");
    button.disabled = true;
    button.textContent = "Checking...";

    state.amount = parseFloat($("amount").value) || 0;

    try {
      const result = await api("/api/analyze", {
        method: "POST",
        body: JSON.stringify({
          text: $("text").value,
          amount: state.amount,
          save_history: $("save-history").checked,
          share_with_ai: state.config.ai_enabled && $("share-ai").checked,
        }),
      });
      state.analysis = result;
      renderResult(result);
      prepareNextSteps(result);
    } catch (err) {
      $("check-error").textContent = err.message;
    } finally {
      button.disabled = false;
      button.textContent = "Check before I pay";
    }
  }

  function renderResult(a) {
    const meta = LEVELS[a.level];
    $("result").dataset.level = a.level;
    show($("result-empty"), false);
    show($("result-body"), true);
    $("badge").textContent = meta.icon + "  " + meta.title;
    $("score").textContent = "Risk score " + a.score + " out of 100" + (a.source === "rules+ai" ? " (explained by AI helper)" : "");
    $("explanation").textContent = a.explanation;
    $("next-step").textContent = a.next_step;

    const list = $("signals");
    list.textContent = "";
    a.signals.forEach((s) => {
      const li = document.createElement("li");
      const strong = document.createElement("strong");
      strong.textContent = s.label + (s.by === "ai" ? " (AI)" : "") + ": ";
      li.appendChild(strong);
      li.appendChild(document.createTextNode(s.why));
      list.appendChild(li);
    });

    $("result").scrollIntoView({ behavior: "smooth", block: "nearest" });
  }

  /* ---------- 2 + 3. what happens after a result ---------- */
  function prepareNextSteps(a) {
    const verified = $("verified-btn");
    show(verified, false);
    verified.disabled = false;

    if (a.level === "high") {
      $("checkout-note").textContent = "This looks risky. Wait out the cooling-off time and ask someone you trust before paying.";
      startCooling(a.cooling_off_seconds || 600);
      verified.disabled = true;
      show(verified, true);
    } else if (a.level === "caution") {
      $("checkout-note").textContent = "Confirm who is asking and why, then continue.";
      show(verified, true);
    } else {
      $("checkout-note").textContent = "No strong warning signs found. You can continue to sandbox checkout.";
      show(verified, true);
    }
  }

  function startCooling(seconds) {
    stopCooling();
    show($("cooling"), true);
    let left = seconds;
    const tick = () => {
      const m = String(Math.floor(left / 60)).padStart(1, "0");
      const s = String(left % 60).padStart(2, "0");
      $("cool-time").textContent = m + ":" + s;
      if (left <= 0) {
        stopCooling();
        $("verified-btn").disabled = false;
        $("checkout-note").textContent = "Cooling-off finished. Only continue if you have verified this request.";
        return;
      }
      left -= 1;
    };
    tick();
    state.timer = setInterval(tick, 1000);
  }

  function stopCooling() {
    if (state.timer) clearInterval(state.timer);
    state.timer = null;
    show($("cooling"), false);
  }

  function onSkipCooling() {
    stopCooling();
    $("verified-btn").disabled = false;
    $("checkout-note").textContent = "Cooling-off skipped for the demo. Only continue if you have verified this request.";
  }

  /* ---------- Family Circle ---------- */
  async function loadContacts() {
    const contacts = await api("/api/contacts");
    const select = $("contact-select");
    const list = $("contact-list");
    select.textContent = "";
    list.textContent = "";

    if (!contacts.length) {
      const opt = document.createElement("option");
      opt.value = "";
      opt.textContent = "Add a trusted person first";
      select.appendChild(opt);
    }

    contacts.forEach((c) => {
      const opt = document.createElement("option");
      opt.value = c.id;
      opt.textContent = c.name + (c.relation ? " (" + c.relation + ")" : "");
      select.appendChild(opt);

      const li = document.createElement("li");
      const label = document.createElement("span");
      label.textContent = c.name + (c.relation ? " \u2013 " + c.relation : "");
      const remove = document.createElement("button");
      remove.type = "button";
      remove.textContent = "Remove";
      remove.setAttribute("aria-label", "Remove " + c.name);
      remove.addEventListener("click", async () => {
        await api("/api/contacts/" + c.id, { method: "DELETE" });
        loadContacts();
      });
      li.append(label, remove);
      list.appendChild(li);
    });
  }

  async function onAddContact(event) {
    event.preventDefault();
    try {
      await api("/api/contacts", {
        method: "POST",
        body: JSON.stringify({ name: $("c-name").value, relation: $("c-rel").value, contact: $("c-contact").value }),
      });
      event.target.reset();
      loadContacts();
    } catch (err) {
      $("review-msg").textContent = err.message;
    }
  }

  async function onReviewRequest() {
    $("review-msg").textContent = "";
    try {
      const res = await api("/api/review-request", {
        method: "POST",
        body: JSON.stringify({ contact_id: $("contact-select").value, level: state.analysis ? state.analysis.level : "high" }),
      });
      $("review-msg").textContent = "Saved a review request for " + res.name + ". Demo only: no message was sent.";
    } catch (err) {
      $("review-msg").textContent = err.message;
    }
  }

  /* ---------- PayPal Sandbox ---------- */
  function onVerified() {
    $("pay-error").textContent = "";
    $("pay-msg").textContent = "";

    if (!state.config.paypal_enabled) {
      $("pay-error").textContent = "PayPal Sandbox is not set up yet. Add your sandbox keys to the .env file and restart the server.";
      return;
    }
    if (state.amount < 0.01) {
      $("pay-error").textContent = "Enter an amount in step 1 and check again to use sandbox checkout.";
      return;
    }

    KinPay.render({
      containerId: "paypal-buttons",
      clientId: state.config.paypal_client_id,
      amount: state.amount,
      onSuccess: (r) => {
        $("pay-msg").textContent = "Sandbox payment " + (r.status || "done").toLowerCase() + ": " + (r.amount || "") + " " + (r.currency || "") + " (order " + r.id + "). Test money only.";
      },
      onError: (err) => { $("pay-error").textContent = err.message; },
    });
  }

  /* ---------- start up ---------- */
  async function init() {
    $("check-form").addEventListener("submit", onCheck);
    $("contact-form").addEventListener("submit", onAddContact);
    $("review-btn").addEventListener("click", onReviewRequest);
    $("skip-cool").addEventListener("click", onSkipCooling);
    $("verified-btn").addEventListener("click", onVerified);

    try { state.config = await api("/api/config"); } catch (_) { /* keep defaults */ }
    show($("ai-consent-row"), state.config.ai_enabled);
    loadContacts().catch(() => {});
  }

  init();
})();


/* Integration status band + self-test: makes PayPal and AI visibly work. */
(() => {
  const $ = (id) => document.getElementById(id);

  function paint(kind, ok, text) {
    $("dot-" + kind).textContent = ok ? "\u2713" : "!";
    $("dot-" + kind).className = "dot " + (ok ? "ok" : "warn");
    $("txt-" + kind).textContent = text;
  }

  async function loadStatus() {
    try {
      const s = await (await fetch("/api/status")).json();
      paint("paypal", s.paypal.configured, s.paypal.configured ? "Connected (" + s.paypal.mode + ")" : "Not configured: add sandbox keys to .env");
      paint("ai", s.ai.configured, s.ai.configured ? "Connected (" + s.ai.model + ")" : "Not configured: add AI_API_KEY to .env");
    } catch (_) {
      paint("paypal", false, "Server not reachable");
      paint("ai", false, "Server not reachable");
    }
  }

  async function runSelfTest() {
    const btn = $("selftest-btn"), out = $("selftest-out");
    btn.disabled = true; btn.textContent = "Testing...";
    out.classList.remove("hidden");
    out.textContent = "Calling the AI and PayPal Sandbox...";
    try {
      const res = await fetch("/api/selftest", { method: "POST" });
      const d = await res.json();
      if (!res.ok) throw new Error(d.error || "Self-test failed.");
      const line = (name, r) => (r.ok ? "[OK]   " : "[FAIL] ") + name + ": " + r.detail + (r.order_id ? " (order " + r.order_id + ")" : "");
      out.textContent = [
        "Sample message: " + d.sample,
        "Rules:       " + d.rules.level + " (" + d.rules.score + "/100)",
        line("AI (Claude API)", d.ai),
        line("PayPal Sandbox", d.paypal),
      ].join("\n");
    } catch (err) {
      out.textContent = err.message;
    } finally {
      btn.disabled = false; btn.textContent = "Run integration self-test";
    }
  }

  $("selftest-btn").addEventListener("click", runSelfTest);
  loadStatus();
})();
