// Live password-strength meter. Scores come from the server (zxcvbn), so the
// meter uses exactly the same rules that decide whether a password is accepted.
(() => {
  const url = document.currentScript.dataset.url;
  const input = document.querySelector("[data-strength-meter]");
  const username = document.querySelector("input[name=username]");
  const box = document.getElementById("strength");
  if (!input || !box) return;
  const bar = box.querySelector(".strength-bar span");
  const label = box.querySelector(".strength-label");
  const feedback = box.querySelector(".strength-feedback");
  const csrf = document.querySelector("input[name=csrfmiddlewaretoken]").value;
  let timer, seq = 0;

  async function update() {
    const password = input.value;
    if (!password) { box.hidden = true; return; }
    const mine = ++seq;
    const resp = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-CSRFToken": csrf },
      body: JSON.stringify({ password, username: username ? username.value : "" }),
    });
    if (!resp.ok || mine !== seq) return; // ignore stale responses
    const r = await resp.json();
    box.hidden = false;
    box.dataset.score = r.score;
    bar.style.width = `${(r.score + 1) * 20}%`;
    let text = r.label;
    if (password.length < 9) text += " · must be more than 8 characters";
    else if (r.score === 0) text += " · will be rejected";
    label.textContent = text;
    feedback.textContent = [r.warning, ...r.suggestions].filter(Boolean).join(" ");
  }

  const schedule = () => { clearTimeout(timer); timer = setTimeout(update, 200); };
  input.addEventListener("input", schedule);
  if (username) username.addEventListener("input", schedule);
})();
