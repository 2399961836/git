/* 领域知识个性化生成 · 多智能体协同决策 —— 单页前端逻辑 */
"use strict";

const $ = (sel) => document.querySelector(sel);
const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");

const EXAMPLES = [
  "我懂一点Python语法，想做数据分析师，每周4小时，Pandas分组和可视化不熟",
  "我是零基础，想转行做数据分析师，喜欢看视频学习，每周10小时",
  "我会用Pandas做数据清洗，每周2小时，想做开发工程师，matplotlib绘图不懂",
];

let lastInput = "";
let radarChart = null;

async function post(url, body) {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || `请求失败（${res.status}）`);
  }
  return res.json();
}

async function getJSON(url) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`请求失败（${res.status}）`);
  return res.json();
}

/* ---------- 富文本渲染（教程小节） ---------- */
function inline(s) {
  return s.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>").replace(/`([^`]+)`/g, '<code class="inline">$1</code>');
}

function renderRich(text) {
  let html = "", inCode = false, inList = false;
  const codeBuf = [];
  const flushList = () => { if (inList) { html += "</ul>"; inList = false; } };
  for (const line of esc(text).split("\n")) {
    const t = line.trim();
    if (t.startsWith("```")) {
      if (inCode) { html += `<pre class="code">${codeBuf.join("\n")}</pre>`; codeBuf.length = 0; inCode = false; }
      else { flushList(); inCode = true; }
      continue;
    }
    if (inCode) { codeBuf.push(line); continue; }
    if (!t) { flushList(); continue; }
    if (t.startsWith("- ")) {
      if (!inList) { html += "<ul>"; inList = true; }
      html += `<li>${inline(t.slice(2))}</li>`;
      continue;
    }
    flushList();
    html += `<p>${inline(t)}</p>`;
  }
  flushList();
  if (inCode) html += `<pre class="code">${codeBuf.join("\n")}</pre>`;
  return html;
}

/* ---------- 雷达图（ECharts 优先，离线时回退 SVG） ---------- */
function drawRadar(el, modules, values) {
  if (window.echarts) {
    if (!radarChart) radarChart = echarts.init(el, null, { renderer: "canvas" });
    radarChart.setOption({
      radar: {
        indicator: modules.map((m) => ({ name: m, max: 100 })),
        radius: "68%",
        axisName: { color: "#64748b", fontSize: 11 },
        splitArea: { show: false },
      },
      series: [{
        type: "radar",
        data: [{ value: values, name: "掌握度", areaStyle: { opacity: 0.25 }, lineStyle: { width: 2 } }],
      }],
    });
    radarChart.resize();
    return;
  }
  const n = modules.length, size = 320, cx = size / 2, cy = size / 2 + 4, R = 104;
  const pt = (i, r) => {
    const a = -Math.PI / 2 + (i * 2 * Math.PI) / n;
    return [cx + r * Math.cos(a), cy + r * Math.sin(a)];
  };
  const pts = (r) => modules.map((_, i) => pt(i, r).map((v) => v.toFixed(1)).join(",")).join(" ");
  const valPts = values.map((v, i) => pt(i, R * Math.max(0.05, v / 100)));
  const labels = modules.map((m, i) => {
    const [x, y] = pt(i, R + 20);
    return `<text x="${x.toFixed(1)}" y="${(y + 4).toFixed(1)}" text-anchor="middle" class="radarLabel">${esc(m)}</text>`;
  }).join("");
  const dots = valPts.map(([x, y]) => `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="3.5" class="radarDot"/>`).join("");
  const lines = modules.map((_, i) => {
    const [x, y] = pt(i, R);
    return `<line x1="${cx}" y1="${cy}" x2="${x.toFixed(1)}" y2="${y.toFixed(1)}" class="radarGrid"/>`;
  }).join("");
  el.innerHTML =
    `<svg viewBox="0 0 ${size} ${size}" class="radar">
      ${[1, 0.75, 0.5, 0.25].map((f) => `<polygon points="${pts(R * f)}" class="radarGrid"/>`).join("")}
      ${lines}
      <polygon points="${valPts.map((p) => p.map((v) => v.toFixed(1)).join(",")).join(" ")}" class="radarArea"/>
      ${dots}${labels}
    </svg>`;
}

/* ---------- 各区块渲染 ---------- */
function chip(text, cls = "") {
  return `<span class="chip ${cls}">${esc(text)}</span>`;
}

function renderProfile(profile, topic, related) {
  $("#profileMeta").innerHTML =
    `基础：<b>${esc(profile.knowledge_base)}</b><span class="sep">|</span>` +
    `风格：<b>${esc(profile.learning_style)}</b><span class="sep">|</span>` +
    `目标：<b>${esc(profile.career_goal)}</b><span class="sep">|</span>` +
    `每周：<b>${esc(profile.time_per_week)}</b><span class="sep">|</span>` +
    `建议起点：<b>${esc(profile.recommended_stage)}</b>`;
  $("#profileChips").innerHTML =
    chip(`主题：${topic}`) +
    profile.weak_points.map((w) => chip(`弱项：${w}`, "weak")).join("") +
    profile.mastered_skills.map((s) => chip(`已掌握：${s}`, "master")).join("") +
    (related || []).map((r) => chip(`相关：${r.title}`, "muted")).join("");
  $("#profileCard").hidden = false;
}

function renderTutorial(content) {
  const t = content.text_tutorial;
  const sections = t.sections.map((sec) => {
    const src = sec.source ? `<span class="srcTag">来源 [${esc(sec.source)}]</span>` : "";
    return `<h3>${esc(sec.heading)}${src}</h3>${renderRich(sec.text)}`;
  }).join("");
  $("#tab-tutorial").innerHTML = `<div class="tutorial"><h3 style="margin-top:0">${esc(t.title)}</h3>${sections}</div>`;
}

function renderQuiz(content, learnerId) {
  const box = $("#tab-quiz");
  const items = content.quiz.map((q, idx) => {
    let body;
    if (q.type === "choice") {
      const options = Array.isArray(q.options) ? q.options : [];
      body = options.map((opt, i) =>
        `<label class="choice"><input type="radio" name="q${idx}" value="${i}">${esc(String.fromCharCode(65 + i))}. ${esc(opt)}</label>`).join("");
    } else if (q.type === "judge") {
      const options = Array.isArray(q.options) && q.options.length ? q.options : ["对", "错"];
      body = options.map((opt, i) =>
        `<label class="choice"><input type="radio" name="q${idx}" value="${i}">${esc(opt)}</label>`).join("");
    } else {
      body = `<input type="text" name="q${idx}" placeholder="输入你的答案">`;
    }
    return `<div class="quizItem" data-idx="${idx}"><div class="stem">${idx + 1}. [${esc(q.type)}] ${esc(q.stem)}</div>${body}<div class="verdict" hidden></div></div>`;
  }).join("");
  box.innerHTML = `<div>${items}</div>
    <div class="row"><button id="submitQuiz" class="primary">提交练习</button><span id="quizResult"></span></div>`;
  $("#submitQuiz").onclick = () => submitQuiz(content, learnerId);
}

function normalize(s) {
  return String(s).toLowerCase().replace(/[`\s，。；;:,."'"()（）]/g, "");
}

function answerIndex(q) {
  /* 兼容数字下标 / 字母 "A"-"D" / "对""错" 等答案表示 */
  if (typeof q.answer === "number") return q.answer;
  const s = String(q.answer).trim().toUpperCase();
  if (q.type === "judge") {
    return (s === "对" || s === "TRUE" || s === "T" || s === "0") ? 0 : 1;
  }
  const idx = "ABCD".indexOf(s.charAt(0));
  return idx;
}

function submitQuiz(content, learnerId) {
  let correct = 0;
  content.quiz.forEach((q, idx) => {
    const item = document.querySelector(`.quizItem[data-idx="${idx}"]`);
    const verdict = item.querySelector(".verdict");
    let answer = null;
    if (q.type === "choice" || q.type === "judge") {
      const picked = item.querySelector(`input[name="q${idx}"]:checked`);
      answer = picked ? Number(picked.value) : null;
      const ans = answerIndex(q);
      var ok = answer !== null && ans >= 0 && answer === ans;
    } else {
      const text = item.querySelector(`input[name="q${idx}"]`).value;
      const a = normalize(q.answer), b = normalize(text);
      var ok = b.length > 0 && (a === b || (a.length >= 2 && a.includes(b)) || (b.length >= 2 && b.includes(a)));
      answer = text;
    }
    verdict.hidden = false;
    verdict.className = `verdict ${ok ? "right" : "wrong"}`;
    let shown;
    if (q.type === "choice") {
      const ans = answerIndex(q);
      shown = ans >= 0 ? String.fromCharCode(65 + ans) : String(q.answer);
    } else if (q.type === "judge") {
      const ans = answerIndex(q);
      const options = Array.isArray(q.options) && q.options.length ? q.options : ["对", "错"];
      shown = ans >= 0 && ans < options.length ? options[ans] : String(q.answer);
    } else {
      shown = q.answer;
    }
    verdict.innerHTML = ok
      ? `回答正确！${q.explain ? "解析：" + esc(q.explain) : ""}`
      : `回答有误。正确答案：<b>${esc(shown)}</b>${q.explain ? "；解析：" + esc(q.explain) : ""}`;
    if (ok) correct += 1;
  });
  const percent = Math.round((correct / content.quiz.length) * 100);
  $("#quizResult").innerHTML = `得分：${correct}/${content.quiz.length}（${percent} 分）`;
  if (learnerId != null) {
    post("/api/feedback", { learner_id: learnerId, quiz_score: percent, feedback: `quiz:${percent}` })
      .then((data) => renderReport(data.report))
      .catch(() => {});
  }
}

function renderRunMeta(data) {
  const verdict = data.review.verdict;
  const badge = verdict === "pass"
    ? `<b style="color:var(--ok)">审核通过</b>`
    : `<b style="color:var(--warn)">未通过（已到最大轮次）</b>`;
  $("#runMeta").innerHTML =
    `主题：<b>${esc(data.topic)}</b><span class="sep">|</span>` +
    `轮次：<b>${data.rounds}</b><span class="sep">|</span>交叉审核：${badge}` +
    `<span class="sep">|</span>置信度：<b>${data.review.confidence}</b><span class="sep">|</span>` +
    `learner_id：<b>${data.learner_id}</b>`;
  if (data.review.summary) {
    $("#runMeta").innerHTML += `<br>${esc(data.review.summary)}`;
  }
}

function renderSources(content, chunks) {
  const titleMap = Object.fromEntries(chunks.map((c) => [c.id, c.title]));
  $("#sourceChips").innerHTML = content.sources.map((id) => chip(`${id} ${titleMap[id] || ""}`, "muted")).join("");
  $("#sourcesCard").hidden = false;
}

function renderReport(report) {
  $("#progressBar").style.width = `${report.progress}%`;
  $("#progressText").innerHTML =
    `总进度：<b>${report.progress}%</b>` +
    (report.avg_quiz_score != null ? `<span class="sep">|</span>练习均分：<b>${report.avg_quiz_score}</b>` : "") +
    `<span class="sep">|</span>学习记录：<b>${report.records.length}</b> 条`;
  drawRadar($("#radar"), report.modules, report.mastery);
  $("#reportCard").hidden = false;
}

function renderLog(log) {
  $("#logTimeline").innerHTML = log.map((e) => {
    const extra = e.verdict ? ` · ${e.verdict} · 置信度 ${e.confidence}` : "";
    return `<div class="step ${e.verdict || ""}"><b>round ${e.round}</b> · ${esc(e.agent)} · ${esc(e.action)}${extra}</div>`;
  }).join("");
}

function renderResult(data) {
  if (data.status === "out_of_scope") {
    $("#profileCard").hidden = true;
    $("#reportCard").hidden = true;
    $("#sourcesCard").hidden = true;
    $("#runMeta").innerHTML = "";
    $("#tab-tutorial").innerHTML = "";
    $("#tab-quiz").innerHTML = "";
    $("#tab-tutorial").innerHTML =
      `<div class="verdict wrong" style="font-size:0.95rem;padding:12px">⚠️ ${esc(data.message)}</div>`;
    $("#resourceCard").hidden = false;
    switchTab("tutorial");
    return;
  }
  renderProfile(data.profile, data.topic, data.related_topics);
  renderRunMeta(data);
  renderTutorial(data.content);
  renderQuiz(data.content, data.learner_id);
  renderSources(data.content, data.chunks);
  renderLog(data.decision_log);
  $("#resourceCard").hidden = false;
  getJSON(`/api/report?learner_id=${data.learner_id}`)
    .then((rep) => renderReport(rep))
    .catch(() => {});
  switchTab("tutorial");
}

/* ---------- Tab 切换 ---------- */
function switchTab(name) {
  document.querySelectorAll(".tab").forEach((t) => t.classList.toggle("active", t.dataset.tab === name));
  ["tutorial", "quiz"].forEach((k) => { $(`#tab-${k}`).hidden = k !== name; });
}

/* ---------- 生成入口 ---------- */
async function generate() {
  const input = $("#learnerInput").value.trim();
  if (!input) { $("#learnerInput").focus(); return; }
  lastInput = input;
  const btn = $("#generateBtn");
  btn.disabled = true;
  btn.textContent = "生成中…（诊断→检索→生成→审核）";
  try {
    const data = await post("/api/generate", {
      input,
      simulate_reject: $("#simulateReject").checked ? 1 : 0,
    });
    renderResult(data);
  } catch (err) {
    alert(`生成失败：${err.message}`);
  } finally {
    btn.disabled = false;
    btn.textContent = "生成个性化内容";
  }
}

/* ---------- 初始化 ---------- */
function init() {
  $("#examples").innerHTML = EXAMPLES.map((t, i) => `<span class="chip click" data-i="${i}">示例 ${i + 1}</span>`).join("");
  document.querySelectorAll("#examples .chip").forEach((el) => {
    el.onclick = () => { $("#learnerInput").value = EXAMPLES[Number(el.dataset.i)]; };
  });
  document.querySelectorAll(".tab").forEach((t) => { t.onclick = () => switchTab(t.dataset.tab); });
  $("#generateBtn").onclick = generate;
  $("#regenBtn").onclick = () => { if (lastInput) { $("#learnerInput").value = lastInput; generate(); } };

  getJSON("/api/health").then((h) => {
    const badge = $("#modelBadge");
    if (h.mock) {
      badge.textContent = "Mock 模式（未配置模型接口，内容来自知识库模板）";
      badge.classList.add("mock");
    } else {
      badge.textContent = `诊断/生成：${h.models.generation} ｜ 审核：${h.models.reviewer}`;
    }
  }).catch(() => { $("#modelBadge").textContent = "后端未连接"; });
}

init();
