
const EXAMPLES = [
  "给 props 里的对象或数组设置默认值时，为什么非得用工厂函数返回？",
  "Vue 靠什么机制自动更新页面？",
  "用 declare module 'vue' 扩展类型时，为什么要加 export {}？",
  "Vue 3 官方付费技术支持的年费是多少？"
];

const $ = (id) => document.getElementById(id);

// 多轮：只保留最近 5 轮，与后端 rewrite_max_history 默认值一致
const MAX_TURNS = 5;
const thread = [];

function renderThread() {
  const box = $("thread");
  box.textContent = "";
  if (!thread.length) {
    box.classList.add("hidden");
    return;
  }
  box.classList.remove("hidden");
  for (const t of thread) {
    const item = document.createElement("div");
    item.className = "turn";
    const q = document.createElement("div");
    q.className = "turn-q";
    q.textContent = "问：" + t.question;
    const a = document.createElement("div");
    a.className = "turn-a";
    a.textContent = t.refused
      ? "（资料不足，已拒答）"
      : t.answer.slice(0, 140) + (t.answer.length > 140 ? " …" : "");
    item.append(q, a);
    box.appendChild(item);
  }
}

function renderAnswer(el, text) {
  el.textContent = "";
  const parts = text.split(/(\[\d+\])/g);
  for (const part of parts) {
    const m = part.match(/^\[(\d+)\]$/);
    if (m) {
      const span = document.createElement("span");
      span.className = "cite";
      span.textContent = m[1];
      el.appendChild(span);
    } else {
      el.appendChild(document.createTextNode(part));
    }
  }
}

function renderSources(list) {
  const box = $("sources");
  box.textContent = "";
  for (const s of list) {
    const card = document.createElement("div");
    card.className = "src";
    const head = document.createElement("div");
    head.className = "head";
    const left = document.createElement("div");
    const title = document.createElement("div");
    title.className = "title";
    title.textContent = "[" + s.idx + "] " + s.title_path;
    const path = document.createElement("div");
    path.className = "path";
    path.textContent = s.source + " · " + s.kind;
    left.append(title, path);
    const scores = document.createElement("div");
    scores.className = "scores";
    scores.textContent = "cos " + s.vector_score.toFixed(3);
    head.append(left, scores);
    const pre = document.createElement("pre");
    pre.textContent = s.text.length > 700 ? s.text.slice(0, 700) + " …" : s.text;
    card.append(head, pre);
    box.appendChild(card);
  }
}

async function ask() {
  const q = $("q").value.trim();
  if (!q) return;
  const btn = $("ask");
  btn.disabled = true;
  $("error").classList.add("hidden");
  try {
    const resp = await fetch("/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        question: q,
        history: thread.map((t) => ({ question: t.question, answer: t.answer }))
      })
    });
    if (!resp.ok) {
      let msg = "HTTP " + resp.status;
      const body = await resp.text();
      try { msg += " · " + (JSON.parse(body).detail || body); }
      catch { msg += " · " + body.slice(0, 200); }
      throw new Error(msg);
    }
    const data = await resp.json();
    $("result").classList.remove("hidden");
    const status = $("status");
    status.textContent = data.refused ? "已拒答（资料不足）" : "已回答";
    status.className = "tag " + (data.refused ? "refuse" : "ok");
    $("latency").textContent = "耗时 " + (data.total_latency_ms / 1000).toFixed(1) + "s";
    $("count").textContent = data.sources.length ? "引用 " + data.sources.length + " 条片段" : "";
    renderAnswer($("answer"), data.answer);
    renderSources(data.sources);
    thread.push({ question: q, answer: data.answer, refused: data.refused });
    if (thread.length > MAX_TURNS) thread.shift();
    renderThread();
    $("result").scrollIntoView({ behavior: "smooth", block: "start" });
  } catch (err) {
    $("error").textContent = "请求失败：" + err.message;
    $("error").classList.remove("hidden");
  } finally {
    btn.disabled = false;
  }
}

for (const text of EXAMPLES) {
  const chip = document.createElement("span");
  chip.className = "chip";
  chip.textContent = text;
  chip.onclick = () => { $("q").value = text; ask(); };
  $("chips").appendChild(chip);
}

$("ask").onclick = ask;
$("q").addEventListener("keydown", (e) => {
  if ((e.ctrlKey || e.metaKey) && e.key === "Enter") ask();
});
