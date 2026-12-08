// Chat client: chặn paste/copy kịch bản, đo thời gian soạn + số lần xóa (không ghi từng phím).
(() => {
  const sid = window.NCKH_SID;
  const $ = id => document.getElementById(id);
  const chat = $("chat"), input = $("input"), form = $("composer"), send = $("send"), endBtn = $("end"), status = $("status");
  let composeStart = null, nDeletes = 0, nPaste = 0, busy = false, dots = null;

  const scrollEnd = () => { chat.scrollTop = chat.scrollHeight; };
  const add = (role, text) => {
    const d = document.createElement("div"); d.className = "msg " + role; d.textContent = text;
    chat.appendChild(d); scrollEnd(); return d;
  };
  const toast = msg => {
    const t = document.createElement("div"); t.className = "toast"; t.textContent = msg;
    document.body.appendChild(t); setTimeout(() => t.remove(), 2200);
  };
  const setBusy = b => {
    busy = b; send.disabled = b; endBtn.disabled = b;
    status.textContent = b ? "Đang nhập…" : "Trực tuyến";
    if (b && !dots) { dots = document.createElement("div"); dots.className = "msg agent typing-dots"; dots.innerHTML = "<i></i><i></i><i></i>"; chat.appendChild(dots); scrollEnd(); }
    if (!b && dots) { dots.remove(); dots = null; }
  };
  const autosize = () => { input.style.height = "auto"; input.style.height = Math.min(input.scrollHeight, 140) + "px"; };

  // Trên màn hẹp: thu gọn kịch bản sau tin nhắn đầu để thấy khung chat
  const brief = document.querySelector(".brief");
  const narrow = () => window.matchMedia("(max-width: 959px)").matches;

  document.querySelectorAll(".nocopy").forEach(el => ["copy", "cut"].forEach(ev => el.addEventListener(ev, e => e.preventDefault())));
  input.addEventListener("paste", e => { e.preventDefault(); nPaste++; toast("Vui lòng tự gõ, không dán."); });
  input.addEventListener("drop", e => { e.preventDefault(); nPaste++; });
  input.addEventListener("input", e => {
    if (composeStart === null && input.value.length) composeStart = performance.now();
    if (e.inputType && e.inputType.startsWith("delete")) nDeletes++;
    autosize();
  });
  input.addEventListener("keydown", e => { if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); form.requestSubmit(); } });

  const goNext = () => { send.disabled = true; endBtn.disabled = true; setTimeout(() => location.href = "/flow", 900); };

  form.addEventListener("submit", async e => {
    e.preventDefault();
    const text = input.value.trim(); if (!text || busy) return;
    const payload = {text, compose_ms: composeStart ? Math.round(performance.now() - composeStart) : null,
                     n_deletes: nDeletes, n_paste_blocked: nPaste};
    const mine = add("user", text);
    input.value = ""; autosize(); composeStart = null; nDeletes = 0; nPaste = 0;
    if (brief && narrow() && brief.open) brief.open = false;
    setBusy(true);
    try {
      const r = await fetch(`/api/task/${sid}/message`, {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(payload)});
      const j = await r.json();
      setBusy(false);
      if (!r.ok) { mine.remove(); input.value = text; autosize(); toast(j.error || "Có lỗi, thử lại."); if (j.done) goNext(); return; }
      (j.agent_messages || []).forEach(t => add("agent", t));
      if (j.done) { add("note", "Hội thoại đã kết thúc"); goNext(); }
      input.focus();
    } catch (err) { setBusy(false); mine.remove(); input.value = text; autosize(); toast("Mất kết nối, gửi lại nhé."); }
  });

  const sheet = $("confirm");
  endBtn.addEventListener("click", () => { if (!busy) sheet.hidden = false; });
  $("cancel-end").addEventListener("click", () => { sheet.hidden = true; });
  $("ok-end").addEventListener("click", async () => {
    sheet.hidden = true; busy = true; status.textContent = "Đang kết thúc…";
    await fetch(`/api/task/${sid}/end`, {method: "POST"}).catch(() => {});
    add("note", "Hội thoại đã kết thúc"); goNext();
  });
  scrollEnd();
})();
