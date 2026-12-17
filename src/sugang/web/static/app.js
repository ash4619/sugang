// 수강계획 도우미 웹 화면. 학생 데이터는 localStorage에만 두고, 계산은 서버 API(Python services)가 한다.
"use strict";

const STORAGE_KEY = "sugang.v1";
const $ = (id) => document.getElementById(id);
const SHORT = { 전공필수: "전필", 전공선택: "전선", 교양필수: "교필", 교양선택: "교선", 교직: "교직", 일반선택: "일선" };
const PRIORITY = { 0: "최우선", 1: "높음", 2: "보통", 3: "보통", 4: "낮음" };
const UNDECIDED = "__undecided", NOT_COUNTED = "__excluded";

let state = load();
let cat = null; // 현재 교육과정 (서버 /api/catalog)
let refs = []; // 선택 가능한 교육과정 목록
let geCourses = []; // 교양필수 항목을 채우는 과목 (예: 실용영어 I(말하기)초급)
let last = null; // 마지막 /api/analyze 결과
let recAuto = true; // 추천 기준을 내 다음 학기에 자동으로 맞출지
const wiChoice = {}; // What-If 가정 성적 (수강내역 id → 선택값)

// ---------- 저장 ----------
function load() {
  try {
    const s = JSON.parse(localStorage.getItem(STORAGE_KEY));
    if (s && Array.isArray(s.enrollments)) return s;
  } catch (_) { /* 손상된 값은 무시 */ }
  return { catalog: "", entry_year: null, enrollments: [], plans: [], cert: {}, nextId: 1 };
}
function save() { localStorage.setItem(STORAGE_KEY, JSON.stringify(state)); }
function newId() { return state.nextId++; }

// ---------- 공통 ----------
async function api(path, body) {
  const res = await fetch(path, body === undefined ? {} : {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
  });
  if (!res.ok) {
    let msg = res.statusText;
    try { msg = (await res.json()).detail || msg; } catch (_) { /* 본문 없음 */ }
    throw new Error(typeof msg === "string" ? msg : JSON.stringify(msg));
  }
  return res.json();
}
function student() {
  return { catalog: state.catalog, entry_year: state.entry_year, enrollments: state.enrollments, plans: state.plans, certification: state.cert };
}
function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
}
const fmt = (n) => (Math.round(n * 10) / 10).toString();
const badge = (category) => `<span class="badge b-${esc(category)}" title="${esc(category)}">${esc(SHORT[category] || category)}</span>`;
const termLabel = (y, t) => (t === "1" || t === "2" ? `${y}-${t}학기` : `${y} ${t}계절`);
const termOrder = (y, t) => y * 10 + Math.max(0, (cat?.terms || ["1", "여름", "2", "겨울"]).indexOf(t));
function el(id, html) { $(id).innerHTML = html; }
function toast(msg) { alert(msg); }

// ---------- 탭 ----------
function showTab(name) {
  document.querySelectorAll("#tabs button").forEach((b) => b.classList.toggle("active", b.dataset.tab === name));
  document.querySelectorAll(".tab").forEach((s) => s.classList.toggle("active", s.id === `tab-${name}`));
  if (location.hash !== `#${name}`) history.replaceState(null, "", `#${name}`);
}
$("tabs").addEventListener("click", (e) => { if (e.target.dataset.tab) showTab(e.target.dataset.tab); });
document.querySelectorAll("[data-goto]").forEach((a) => a.addEventListener("click", (e) => { e.preventDefault(); showTab(a.dataset.goto); }));

// ---------- 시작 ----------
async function start() {
  refs = await api("/api/catalogs");
  if (!refs.length) { document.body.innerHTML = "<p class='empty'>서버에 교육과정 데이터가 없습니다.</p>"; return; }
  if (!state.catalog || !refs.some((r) => r.path === state.catalog)) {
    const ok = await onboarding(true);
    if (!ok) return;
  }
  await loadCatalog();
  const hash = location.hash.slice(1);
  if (hash && $(`tab-${hash}`)) showTab(hash);
  await refresh();
}

async function loadCatalog() {
  cat = await api(`/api/catalog/${state.catalog}`);
  $("catalog-label").textContent = `기준: ${cat.label}`;
  geCourses = cat.ge_required.flatMap((g) => g.offered.map((o) => ({ ...o, ge: g.id })));
  $("course-list").innerHTML = cat.courses.map((c) => `<option value="${esc(c.code)} ${esc(c.name)}">${esc(c.category)} · ${fmt(c.credits)}학점 · ${c.year}학년</option>`).join("")
    + geCourses.map((o) => `<option value="${esc(o.code)} ${esc(o.name)}">교양필수 · ${fmt(o.credits)}학점${o.term ? ` · ${o.term}학기` : ""}</option>`).join("");
  $("c-category").innerHTML = cat.categories.map((c) => `<option>${esc(c)}</option>`).join("");
  $("c-term").innerHTML = cat.terms.map((t) => `<option value="${esc(t)}">${esc(t === "1" || t === "2" ? t + "학기" : t + "계절")}</option>`).join("");
  $("c-grade").innerHTML = `<option value="">수강중 (성적 없음)</option>` + cat.grades.map((g) => `<option>${esc(g)}</option>`).join("");
  $("c-ge").innerHTML = `<option value="">— 해당 없음</option>` + cat.ge_required.map((g) => `<option value="${esc(g.id)}">${esc(g.name)} (${fmt(g.credits)}학점)</option>`).join("");
  $("wi-catalog").innerHTML = refs.filter((r) => r.dept === state.catalog.split("/").slice(0, -1).join("/"))
    .map((r) => `<option value="${esc(r.path)}">${esc(r.label)}${r.path === state.catalog ? " (현재)" : ""}</option>`).join("");
  $("wi-catalog").value = state.catalog;
  $("rec-entry").value = state.entry_year || new Date().getFullYear();
  recAuto = true;
}

// ---------- 학과·학번 선택 ----------
function onboarding(first) {
  const dlg = $("dlg-onboarding");
  const depts = [...new Map(refs.map((r) => [r.dept, `${r.university} ${r.major}`])).entries()];
  $("ob-dept").innerHTML = depts.map(([d, l]) => `<option value="${esc(d)}">${esc(l)}</option>`).join("");
  if (state.catalog) $("ob-dept").value = state.catalog.split("/").slice(0, -1).join("/");
  $("ob-year").value = state.entry_year || new Date().getFullYear();
  $("ob-cancel").hidden = first;
  const update = async () => {
    const r = await api("/api/catalog-for", { dept: $("ob-dept").value, entry_year: Number($("ob-year").value) });
    const n = $("ob-notice");
    if (!r) { n.textContent = "선택할 수 있는 교육과정 데이터가 없습니다."; n.className = "warn"; }
    else if (Number(r.year) !== Number($("ob-year").value)) {
      n.textContent = `⚠ ${$("ob-year").value}학번 교육과정 데이터가 아직 없어 ${r.year} 교육과정 기준으로 계산합니다. 학번마다 졸업요건이 다를 수 있으니 학교 편람과 꼭 대조하세요.`;
      n.className = "warn";
    } else { n.textContent = `✔ ${r.label}을 사용합니다.`; n.className = "ok"; }
    return r;
  };
  $("ob-dept").onchange = update;
  $("ob-year").oninput = update;
  update();
  dlg.returnValue = "";
  dlg.showModal();
  return new Promise((resolve) => {
    dlg.onclose = async () => {
      if (dlg.returnValue !== "ok") { if (first) dlg.showModal(); else resolve(false); return; }
      const r = await update();
      if (!r) { dlg.showModal(); return; }
      state.catalog = r.path;
      state.entry_year = Number($("ob-year").value);
      save();
      resolve(true);
    };
  });
}
$("btn-settings").onclick = async () => {
  if (await onboarding(false)) { await loadCatalog(); await refresh(); }
};

// ---------- 전체 갱신 ----------
async function refresh() {
  renderEnrollments();
  last = await api("/api/analyze", student());
  renderHome();
  renderGraduation();
  renderPlanner();
  renderGPA();
  if (recAuto) {
    $("rec-entry").value = state.entry_year || last.start.year - last.grade + 1;
    $("rec-grade").value = String(last.grade);
    $("rec-term").value = last.start.term === "2" ? "2" : "1";
  }
  await Promise.all([refreshRecommend(), refreshWhatIf()]);
}

// ---------- 홈 ----------
function bars(report) {
  return ["total", "major", "general_required"].map((k) => {
    const p = report[k];
    const pct = Math.min(100, (p.earned / p.required) * 100);
    return `<div class="bar"><span>${p.satisfied ? "✅" : "⬜"} ${esc(p.label)}</span>
      <div class="track"><div class="fill ${p.satisfied ? "done" : ""}" style="width:${pct}%"></div></div>
      <span class="num">${fmt(p.earned)} / ${fmt(p.required)}</span></div>`;
  }).join("");
}
function renderHome() {
  const r = last.report, o = last.outlook;
  $("home-title").textContent = cat.label;
  $("home-sub").textContent = state.entry_year ? `${state.entry_year}학번 · 다음 학기 ${last.grade}학년` : "학번 미설정";
  $("home-track").textContent = r.satisfied ? "졸업요건 충족 🎓" : `남은 학점 ${fmt(r.total.remaining)}`;
  el("home-bars", bars(r));
  const certDone = Object.values(r.certification).filter(Boolean).length;
  const parts = [`미이수 전공필수 ${r.missing_major_required.length}과목`];
  if (r.in_progress_major_required.length) parts.push(`수강중 전공필수 ${r.in_progress_major_required.length}과목`);
  parts.push(`졸업인증제 ${certDone}/${Object.keys(r.certification).length}`);
  $("home-track-detail").textContent = parts.join(" · ");

  const planCount = state.plans.length;
  if (o.already_met) { $("home-plan").textContent = "수강중 과목까지 이수하면 충족"; $("home-plan-detail").textContent = "졸업인증제만 확인하세요."; }
  else if (o.graduation_term) {
    $("home-plan").textContent = `예상 졸업 ${o.graduation_term.label}`;
    $("home-plan-detail").textContent = `남은 ${o.terms_left}학기 · 계획 ${planCount}과목 ${fmt(o.planned_credits)}학점`;
  } else if (planCount) { $("home-plan").textContent = "계획이 아직 부족합니다"; $("home-plan-detail").textContent = o.shortfalls.slice(0, 4).join(" / "); }
  else { $("home-plan").textContent = "아직 계획이 없습니다"; $("home-plan-detail").textContent = "학기 계획 탭에서 [자동 계획 생성]을 눌러 졸업까지의 계획을 만들어 보세요."; }

  $("home-next-title").textContent = last.start.label;
  if (last.next_plans.length) {
    el("home-next", last.next_plans.map((p) => `<li>${badge(p.category)} ${esc(p.name)} <span class="muted">${fmt(p.credits)}학점</span></li>`).join(""));
    $("home-next-hint").textContent = `계획한 ${last.next_plans.length}과목 · ${fmt(last.next_plans.reduce((a, p) => a + p.credits, 0))}학점`;
  } else {
    el("home-next", last.next_recs.map((x) => `<li>${badge(x.course.category)} ${esc(x.course.name)} <span class="muted">${fmt(x.course.credits)}학점</span></li>`).join(""));
    $("home-next-hint").textContent = "이 학기 계획이 없어 추천 과목을 보여줍니다.";
  }
  $("home-notes").textContent = r.notes.map((n) => `※ ${n}`).join("  ");
}

// ---------- 수강내역 ----------
function renderEnrollments() {
  const rows = [...state.enrollments].sort((a, b) => termOrder(a.taken_year, a.term) - termOrder(b.taken_year, b.term) || a.name.localeCompare(b.name));
  $("enrollment-empty").hidden = rows.length > 0;
  el("enrollment-rows", rows.map((e) => `<tr class="${e.grade ? "" : "dim"}">
    <td>${esc(termLabel(e.taken_year, e.term))}</td><td>${esc(e.code)}</td><td>${esc(e.name)}</td>
    <td>${badge(e.category)}</td><td class="num">${fmt(e.credits)}</td>
    <td>${e.grade ? esc(e.grade) : '<span class="pill">수강중</span>'}</td>
    <td class="actions"><button class="small" data-edit="${e.id}">수정</button> <button class="small danger" data-del="${e.id}">삭제</button></td></tr>`).join(""));
}
$("enrollment-rows").addEventListener("click", async (ev) => {
  const id = Number(ev.target.dataset.edit || ev.target.dataset.del);
  if (!id) return;
  const e = state.enrollments.find((x) => x.id === id);
  if (ev.target.dataset.del) {
    if (!confirm(`'${e.name}' 수강 기록을 삭제할까요?`)) return;
    state.enrollments = state.enrollments.filter((x) => x.id !== id);
  } else {
    const updated = await courseDialog({ kind: "enrollment", item: e });
    if (!updated) return;
    Object.assign(e, updated);
  }
  save(); refresh();
});
$("btn-add-enrollment").onclick = async () => {
  const e = await courseDialog({ kind: "enrollment" });
  if (!e) return;
  state.enrollments.push({ ...e, id: newId() });
  save(); refresh();
};

// ---------- 과목 입력 대화상자 ----------
function courseDialog({ kind, item, defaults }) {
  const dlg = $("dlg-course"), isPlan = kind === "plan";
  $("course-title").textContent = (item ? "수정" : "추가") + (isPlan ? " — 학기 계획" : " — 수강내역");
  $("c-grade-row").hidden = isPlan;
  $("c-year-label").textContent = isPlan ? "계획 연도" : "수강 연도";
  const v = item || defaults || {};
  $("c-search").value = "";
  $("c-name").value = v.name || "";
  $("c-code").value = v.code || "";
  $("c-credits").value = v.credits ?? 3;
  $("c-category").value = v.category || "전공선택";
  $("c-ge").value = v.ge_area || "";
  $("c-year").value = (isPlan ? v.plan_year : v.taken_year) || last?.start.year || new Date().getFullYear();
  $("c-term").value = v.term || "1";
  $("c-grade").value = v.grade || "";
  $("c-errors").textContent = "";
  const syncGE = () => { $("c-ge-row").hidden = !["교양필수", "교양선택"].includes($("c-category").value); };
  syncGE();
  $("c-category").onchange = syncGE;
  $("c-search").oninput = () => {
    const code = $("c-search").value.split(" ")[0];
    const c = cat.courses.find((x) => x.code === code);
    const g = !c && geCourses.find((x) => x.code === code);
    if (g) {
      $("c-name").value = g.name; $("c-code").value = g.code; $("c-credits").value = g.credits; $("c-category").value = "교양필수";
      if (g.term) $("c-term").value = g.term;
      syncGE(); $("c-ge").value = g.ge;
      return;
    }
    if (!c) return;
    $("c-name").value = c.name; $("c-code").value = c.code; $("c-credits").value = c.credits; $("c-category").value = c.category;
    if (!c.semesters.includes($("c-term").value) && c.semesters.length) $("c-term").value = c.semesters[0];
    syncGE();
  };
  dlg.showModal();
  return new Promise((resolve) => {
    const form = $("form-course");
    form.onsubmit = async (ev) => {
      if (ev.submitter?.value !== "ok") return;
      ev.preventDefault();
      const out = {
        name: $("c-name").value.trim(), code: $("c-code").value.trim(), credits: Number($("c-credits").value),
        category: $("c-category").value, term: $("c-term").value,
        ge_area: ["교양필수", "교양선택"].includes($("c-category").value) ? $("c-ge").value : "",
      };
      const year = Number($("c-year").value);
      if (isPlan) Object.assign(out, { plan_year: year, auto: false });
      else Object.assign(out, { taken_year: year, grade: $("c-grade").value || null });
      if (!isPlan) {
        const errs = (await api("/api/validate", { catalog: state.catalog, enrollments: [{ ...out, id: 0 }] }))[0];
        if (errs.length) { $("c-errors").textContent = errs.join("\n"); return; }
      } else if (!out.name || !(out.credits > 0)) { $("c-errors").textContent = "과목명과 학점을 입력하세요."; return; }
      dlg.onclose = null;
      dlg.close();
      resolve(out);
    };
    dlg.onclose = () => resolve(null);
  });
}

// ---------- 졸업요건 ----------
function renderGraduation() {
  const r = last.report;
  $("grad-status").textContent = r.satisfied ? "졸업요건을 모두 충족했습니다 🎓" : `졸업까지 ${fmt(r.total.remaining)}학점 남음`;
  el("grad-bars", bars(r));
  el("grad-ge", r.ge_items.map((i) => `<li><span>${i.satisfied ? "✅" : i.in_progress ? "⏳" : "⬜"}</span>
    <span>${esc(i.name)} <span class="muted small">${esc(i.area)} · ${fmt(Math.min(i.earned, i.credits))}/${fmt(i.credits)}학점</span></span></li>`).join(""));
  const missing = r.missing_major_required.map((c) => `<li>${badge(c.category)} ${esc(c.name)} <span class="muted small">${c.year}학년 ${esc(c.semesters.join("/"))}학기 · ${fmt(c.credits)}학점</span></li>`);
  const taking = r.in_progress_major_required.map((c) => `<li>${badge(c.category)} ${esc(c.name)} <span class="pill">수강중</span></li>`);
  el("grad-missing", missing.concat(taking).join("") || "<li class='muted'>없음 ✅</li>");
  el("grad-cert", Object.entries(cat.cert_keys).map(([k, label]) =>
    `<label class="row"><input type="checkbox" data-cert="${esc(k)}" ${r.certification[k] ? "checked" : ""}> ${esc(label)}</label>`).join(""));
  $("grad-notes").textContent = r.notes.map((n) => `※ ${n}`).join("  ");
}
$("grad-cert").addEventListener("change", (ev) => {
  const k = ev.target.dataset.cert;
  if (!k) return;
  state.cert[k] = ev.target.checked;
  save(); refresh();
});

// ---------- 학기 계획 ----------
function renderPlanner() {
  const o = last.outlook;
  if (o.already_met) { $("plan-summary").textContent = "수강중 과목까지 이수하면 학점·과목 요건을 모두 채웁니다 🎓"; $("plan-detail").textContent = "졸업인증제만 확인하세요."; }
  else if (o.graduation_term) {
    $("plan-summary").textContent = `예상 졸업: ${o.graduation_term.label} (남은 ${o.terms_left}학기)`;
    $("plan-detail").textContent = `계획 ${state.plans.length}과목 · ${fmt(o.planned_credits)}학점 · 계획대로 모두 이수했을 때 기준`;
  } else if (state.plans.length) { $("plan-summary").textContent = "이 계획으로는 졸업요건을 다 채우지 못합니다"; $("plan-detail").textContent = o.shortfalls.join(" / "); }
  else { $("plan-summary").textContent = "아직 계획이 없습니다"; $("plan-detail").textContent = "[자동 계획 생성]으로 시작해 보세요."; }

  const byId = new Map(state.plans.map((p) => [p.id, p]));
  const gradKey = o.graduation_term ? o.graduation_term.label : null;
  el("plan-terms", o.terms.map((t) => `<div class="term ${t.label === gradKey ? "grad" : ""}">
    <header><strong>${esc(t.label)}</strong><span class="muted small">${fmt(t.credits)}학점${t.label === gradKey ? " · 🎓 예상 졸업" : ""}</span></header>
    <ul>${t.plan_ids.map((id) => byId.get(id)).filter(Boolean).map((p) => `<li class="${p.auto && !p.code ? "free" : ""}">
      ${badge(p.category)}<span class="name">${esc(p.name)}</span><span class="muted small">${fmt(p.credits)}</span>
      ${p.auto ? "" : '<span class="pill">직접</span>'}
      <span class="ops"><button class="small" data-pedit="${p.id}">수정</button><button class="small" data-pdone="${p.id}" title="수강내역(수강중)으로 옮기기">수강</button><button class="small danger" data-pdel="${p.id}">✕</button></span>
    </li>`).join("")}</ul></div>`).join(""));
}
$("plan-terms").addEventListener("click", async (ev) => {
  const d = ev.target.dataset, id = Number(d.pedit || d.pdone || d.pdel);
  if (!id) return;
  const p = state.plans.find((x) => x.id === id);
  if (d.pdel) state.plans = state.plans.filter((x) => x.id !== id);
  else if (d.pdone) {
    const e = { id: newId(), name: p.name, credits: p.credits, category: p.category, taken_year: p.plan_year, term: p.term, grade: null, code: p.code, ge_area: p.ge_area };
    const errs = (await api("/api/validate", { catalog: state.catalog, enrollments: [e] }))[e.id];
    if (errs.length) { toast("먼저 [수정]으로 과목 정보를 채워 주세요.\n" + errs.join("\n")); return; }
    state.enrollments.push(e);
    state.plans = state.plans.filter((x) => x.id !== id);
  } else {
    const u = await courseDialog({ kind: "plan", item: p });
    if (!u) return;
    Object.assign(p, u);
  }
  save(); refresh();
});
$("btn-add-plan").onclick = async () => {
  const p = await courseDialog({ kind: "plan", defaults: { plan_year: last.start.year, term: last.start.term } });
  if (!p) return;
  state.plans.push({ ...p, id: newId() });
  save(); refresh();
};
$("btn-auto-plan").onclick = async () => {
  const manual = state.plans.filter((p) => !p.auto);
  const created = await api("/api/auto-plan", { ...student(), plans: manual, max_credits: Number($("plan-max").value) || 18 });
  state.plans = manual.concat(created.map((p) => ({ ...p, id: newId() })));
  save(); await refresh();
  if (!created.length) toast("더 채울 졸업요건이 없습니다 (현재 수강내역과 직접 넣은 계획 기준).");
};
$("btn-clear-auto").onclick = () => { state.plans = state.plans.filter((p) => !p.auto); save(); refresh(); };

// ---------- What-If ----------
async function refreshWhatIf() {
  const current = state.enrollments.filter((e) => !e.grade);
  $("wi-none").hidden = current.length > 0;
  el("wi-grades", current.map((e) => `<tr><td>${esc(e.name)} <span class="muted small">${esc(termLabel(e.taken_year, e.term))}</span></td>
    <td class="num">${fmt(e.credits)}학점</td><td><select data-wi="${e.id}">
      <option value="${UNDECIDED}">이수 (성적 미정)</option>${cat.grades.map((g) => `<option>${esc(g)}</option>`).join("")}
      <option value="${NOT_COUNTED}">결과 반영 안 함</option></select></td></tr>`).join(""));
  current.forEach((e) => { if (wiChoice[e.id]) document.querySelector(`[data-wi="${e.id}"]`).value = wiChoice[e.id]; });
  await computeWhatIf();
}
async function computeWhatIf() {
  const overrides = {}, excluded = [];
  for (const [id, v] of Object.entries(wiChoice)) {
    if (!state.enrollments.some((e) => e.id === Number(id) && !e.grade)) continue;
    if (v === NOT_COUNTED) excluded.push(Number(id));
    else overrides[id] = v === UNDECIDED ? null : v;
  }
  const alt = $("wi-catalog").value;
  const res = await api("/api/whatif", { ...student(), alt_catalog: alt === state.catalog ? "" : alt, overrides, excluded, include_plans: $("wi-plans").checked });
  const prog = (p) => `${fmt(p.earned)} / ${fmt(p.required)}`;
  const gpa = (s) => (s.gpa.gpa == null ? "-" : s.gpa.gpa.toFixed(2));
  const rows = [
    ["졸업학점", prog(res.now.report.total), prog(res.then.report.total)],
    ["전공학점", prog(res.now.report.major), prog(res.then.report.major)],
    ["교양필수", prog(res.now.report.general_required), prog(res.then.report.general_required)],
    ["미이수 전공필수", `${res.now.report.missing_major_required.length}과목`, `${res.then.report.missing_major_required.length}과목`],
    ["누적 평점", gpa(res.now), gpa(res.then)],
    ["학점·과목 요건", res.now.met ? "충족" : "미충족", res.then.met ? "충족" : "미충족"],
  ];
  el("wi-result", rows.map(([n, a, b]) => `<tr><td>${n}</td><td>${esc(a)}</td><td class="${a !== b ? "changed" : ""}">${esc(b)}</td></tr>`).join(""));
  const t = res.then.report;
  if (res.then.met) $("wi-verdict").textContent = "✅ 이 가정대로라면 학점·과목 요건을 모두 채웁니다 (졸업인증제 별도).";
  else {
    const miss = ["total", "major", "general_required"].filter((k) => !t[k].satisfied).map((k) => `${t[k].label} ${fmt(t[k].remaining)}학점`);
    if (t.missing_major_required.length) miss.push(`전공필수 ${t.missing_major_required.length}과목`);
    $("wi-verdict").textContent = "❌ 아직 부족: " + miss.join(", ");
  }
}
$("wi-grades").addEventListener("change", (ev) => { wiChoice[ev.target.dataset.wi] = ev.target.value; computeWhatIf(); });
$("wi-catalog").onchange = computeWhatIf;
$("wi-plans").onchange = computeWhatIf;

// ---------- 성적 ----------
function renderGPA() {
  const g = last.gpa;
  $("gpa-total").textContent = g.gpa == null ? "누적 평점 -" : `누적 평점 ${g.gpa.toFixed(2)} / ${fmt(cat.max_point)}`;
  $("gpa-sub").textContent = `평점 반영 ${fmt(g.gpa_credits)}학점 · 취득 ${fmt(g.earned_credits)}학점${cat.scale_verified ? "" : " · 성적 환산표는 4.5 만점 가정값(학교 규정 미확인)"}`;
  el("gpa-rows", last.term_gpas.map((t) => `<tr><td>${esc(termLabel(t.year, t.term))}</td>
    <td class="num">${t.gpa == null ? "-" : t.gpa.toFixed(2)}</td>
    <td style="width:40%"><div class="gpa-bar" style="width:${t.gpa == null ? 0 : (t.gpa / cat.max_point) * 100}%"></div></td>
    <td class="num">${fmt(t.gpa_credits)}</td><td class="num">${fmt(t.earned_credits)}</td></tr>`).join("") ||
    "<tr><td colspan='5' class='muted'>성적이 나온 과목이 없습니다.</td></tr>");
}

// ---------- 수강 추천 ----------
async function refreshRecommend() {
  const entry = Number($("rec-entry").value), grade = Number($("rec-grade").value), term = $("rec-term").value;
  const res = await api("/api/recommend", {
    ...student(), rec_entry_year: entry, grade, term,
    teaching: $("rec-teaching").checked, use_history: $("rec-history").checked,
  });
  const basis = $("rec-history").checked ? "내 수강내역 반영" : "교육과정 배정 과목만 (수강내역 무시)";
  let info = `${entry}학번 ${grade}학년 ${term}학기 = ${res.when} · ${res.catalog} 기준 · ${basis}`;
  if (res.mismatch_year) info += `\n⚠ ${entry}학번 교육과정 데이터가 없어 ${res.mismatch_year} 교육과정으로 추천합니다. 학교 편람과 대조하세요.`;
  if (state.entry_year && entry !== state.entry_year) info += `\n(내 학번은 ${state.entry_year}학번 — 다른 학번 기준으로 보는 중)`;
  $("rec-info").textContent = info;
  $("rec-info").style.whiteSpace = "pre-line";
  $("rec-info").style.color = res.mismatch_year ? "var(--warn)" : "";
  const [y] = res.when.split("-");
  el("rec-rows", res.recs.map((r) => `<tr class="${r.blocked ? "dim" : ""}">
    <td>${r.blocked ? '<span class="pill warn">선수과목 필요</span>' : esc(PRIORITY[r.priority] || "")}</td>
    <td>${esc(r.course.code)}</td><td>${esc(r.course.name)}</td><td>${badge(r.course.category)}</td>
    <td class="num">${fmt(r.course.credits)}</td><td class="small">${esc(r.reasons.join(" · "))}</td>
    <td class="actions">${state.plans.some((p) => p.code === r.course.code) ? '<span class="pill">계획됨</span>'
      : `<button class="small" data-plan="${esc(r.course.code)}" data-year="${esc(y)}" data-term="${esc(term)}">계획에 추가</button>`}</td></tr>`).join(""));
  const ok = res.recs.filter((r) => !r.blocked);
  $("rec-total").textContent = `추천 ${ok.length}과목 · 상위 6과목 합계 ${fmt(ok.slice(0, 6).reduce((a, r) => a + r.course.credits, 0))}학점`;
}
["rec-entry", "rec-grade", "rec-term"].forEach((id) => $(id).addEventListener("change", () => { recAuto = false; refreshRecommend(); }));
["rec-teaching", "rec-history"].forEach((id) => $(id).addEventListener("change", refreshRecommend));
$("rec-rows").addEventListener("click", (ev) => {
  const d = ev.target.dataset;
  if (!d.plan) return;
  const c = cat.courses.find((x) => x.code === d.plan);
  if (!c) { toast("이 과목은 현재 교육과정에 없어 계획에 넣을 수 없습니다."); return; }
  state.plans.push({ id: newId(), name: c.name, credits: c.credits, category: c.category, plan_year: Number(d.year), term: d.term, code: c.code, ge_area: "", auto: false });
  save(); refresh();
});

// ---------- 백업 ----------
$("btn-export").onclick = () => {
  const blob = new Blob([JSON.stringify(state, null, 2)], { type: "application/json" });
  const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(blob), download: `sugang-backup-${new Date().toISOString().slice(0, 10)}.json` });
  a.click();
  URL.revokeObjectURL(a.href);
};
$("file-import").onchange = async (ev) => {
  const file = ev.target.files[0];
  if (!file) return;
  try {
    const data = JSON.parse(await file.text());
    if (!Array.isArray(data.enrollments) || !Array.isArray(data.plans)) throw new Error("수강계획 도우미 백업 파일이 아닙니다.");
    if (!confirm(`수강내역 ${data.enrollments.length}건, 계획 ${data.plans.length}건으로 지금 데이터를 바꿀까요?`)) return;
    state = { cert: {}, nextId: 1, ...data };
    state.nextId = Math.max(state.nextId, ...state.enrollments.map((e) => e.id + 1), ...state.plans.map((p) => p.id + 1), 1);
    save();
    if (!refs.some((r) => r.path === state.catalog)) await onboarding(true);
    await loadCatalog(); await refresh();
  } catch (e) { toast("불러오기 실패: " + e.message); }
  ev.target.value = "";
};

window.addEventListener("unhandledrejection", (e) => toast("오류: " + (e.reason?.message || e.reason)));
start();
