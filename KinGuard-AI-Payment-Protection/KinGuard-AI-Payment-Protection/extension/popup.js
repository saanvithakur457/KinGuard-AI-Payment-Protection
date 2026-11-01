// The popup only analyzes text the user pastes. It calls the local KinGuard
// server, so no API keys or PayPal secrets ever live in the extension.
const API_BASE = "http://127.0.0.1:5000";
const $ = (id) => document.getElementById(id);
const TITLES = { low: "\u2713 Low risk", caution: "! Be careful", high: "\u2715 High risk: pause" };

$("go").addEventListener("click", async () => {
  $("err").textContent = "";
  $("out").hidden = true;

  const text = $("text").value.trim();
  if (!text) { $("err").textContent = "Paste a message first."; return; }

  try {
    const res = await fetch(API_BASE + "/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, amount: parseFloat($("amount").value) || 0 }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Request failed.");

    $("out").className = data.level;
    $("badge").textContent = TITLES[data.level] + " (" + data.score + "/100)";
    $("why").textContent = data.explanation;
    $("next").textContent = data.next_step;
    const list = $("list");
    list.textContent = "";
    data.signals.forEach((s) => {
      const li = document.createElement("li");
      li.textContent = s.label;
      list.appendChild(li);
    });
    $("out").hidden = false;
  } catch (err) {
    $("err").textContent = "Could not reach KinGuard. Start the server with: python app.py";
  }
});
