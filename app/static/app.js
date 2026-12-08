// Chat client: chặn paste/copy kịch bản, đo thời gian soạn + số lần xóa (không ghi từng phím).
(() => {
  const sid = window.NCKH_SID;
  const chat = document.getElementById("chat"), input = document.getElementById("input");
  const form = document.getElementById("composer"), send = document.getElementById("send");
  const endBtn = document.getElementById("end"), status = document.getElementById("status");
  let composeStart = null, nDeletes = 0, nPaste = 0, busy = false;

  const add = (role, text) => {
    const d = document.createElement("div"); d.className = "msg " + role; d.textContent = text;
    chat.appendChild(d); chat.scrollTop = chat.scrollHeight; d.scrollIntoView({block: "nearest"});
  };
  const setBusy = (b, msg = "") => { busy = b; send.disabled = b; endBtn.disabled = b; input.disabled = b; status.textContent = msg; };

  document.querySelectorAll(".nocopy").forEach(el => ["copy", "cut"].forEach(ev => el.addEventListener(ev, e => e.preventDefault())));
  input.addEventListener("paste", e => { e.preventDefault(); nPaste++; status.textContent = "Không dán được, vui lòng tự gõ."; });
  input.addEventListener("drop", e => { e.preventDefault(); nPaste++; });
  input.addEventListener("input", e => {
    if (composeStart === null && input.value.length) composeStart = performance.now();
    if (e.inputType && e.inputType.startsWith("delete")) nDeletes++;
  });
  input.addEventListener("keydown", e => { if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); form.requestSubmit(); } });

  chat.scrollTop = chat.scrollHeight;
  const goNext = () => { setBusy(true, "Đang chuyển tiếp..."); setTimeout(() => location.href = "/flow", 800); };

  form.addEventListener("submit", async e => {
    e.preventDefault();
    const text = input.value.trim(); if (!text || busy) return;
    const payload = {text, compose_ms: composeStart ? Math.round(performance.now() - composeStart) : null,
                     n_deletes: nDeletes, n_paste_blocked: nPaste};
    setBusy(true, "Trợ lý đang trả lời...");
    try {
      const r = await fetch(`/api/task/${sid}/message`, {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(payload)});
      const j = await r.json();
      if (!r.ok) { setBusy(false, j.error || "Lỗi"); if (j.done) goNext(); return; }
      add("user", text); input.value = ""; composeStart = null; nDeletes = 0; nPaste = 0;
      (j.agent_messages || []).forEach(t => add("agent", t));
      if (j.done) { add("agent", "— Hội thoại đã kết thúc —"); goNext(); } else setBusy(false);
      input.focus();
    } catch (err) { setBusy(false, "Mất kết nối, vui lòng gửi lại."); }
  });

  endBtn.addEventListener("click", async () => {
    if (busy || !confirm("Kết thúc hội thoại này?")) return;
    setBusy(true, "Đang kết thúc...");
    await fetch(`/api/task/${sid}/end`, {method: "POST"}).catch(() => {});
    goNext();
  });
})();
