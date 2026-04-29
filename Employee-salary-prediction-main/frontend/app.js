/* ═══════════════════════════════════════════════════════
   SalaryIQ — App Logic v2
   Handles: navigation, predict, skill-lab, dashboard
═══════════════════════════════════════════════════════ */

const API = "";

/* ─── Skill registry ────────────────────────────────── */
const SKILLS = [
  {id:"python",       label:"Python",       icon:"🐍"},
  {id:"sql",          label:"SQL",          icon:"🗄️"},
  {id:"aws",          label:"AWS",          icon:"☁️"},
  {id:"gcp",          label:"GCP",          icon:"🌐"},
  {id:"pytorch",      label:"PyTorch",      icon:"🔥"},
  {id:"tensorflow",   label:"TensorFlow",   icon:"🤖"},
  {id:"scikit-learn", label:"Scikit-learn", icon:"📐"},
  {id:"spark",        label:"Spark",        icon:"⚡"},
  {id:"pandas",       label:"Pandas",       icon:"🐼"},
  {id:"nlp",          label:"NLP",          icon:"💬"},
  {id:"docker",       label:"Docker",       icon:"🐳"},
  {id:"airflow",      label:"Airflow",      icon:"🌀"},
  {id:"tableau",      label:"Tableau",      icon:"📈"},
  {id:"powerbi",      label:"Power BI",     icon:"💹"},
  {id:"excel",        label:"Excel",        icon:"📊"},
  {id:"r",            label:"R",            icon:"📦"},
];

const skillIconMap = Object.fromEntries(SKILLS.map(s => [s.id, s.icon]));
const selectedSkills = new Set();

/* ─── State ─────────────────────────────────────────── */
let skillData      = null;
let currentFilter  = "all";
let dashboardDone  = false;
let skillsDone     = false;
let skillCharts    = {};
let dashCharts     = {};

/* ─── Init ──────────────────────────────────────────── */
document.addEventListener("DOMContentLoaded", () => {
  renderChips();
  updateRemoteLabel(50);
  loadHomeStats();
});

/* ════════════════════════════════════════════════════
   NAVIGATION
════════════════════════════════════════════════════ */
function showView(name) {
  document.querySelectorAll(".view").forEach(v => v.classList.remove("active"));
  document.querySelectorAll(".nav-btn").forEach(b => b.classList.remove("active"));

  const view = document.getElementById("view-" + name);
  const btn  = document.getElementById("nav-" + name);
  if (view) { view.classList.add("active"); triggerAnim(view); }
  if (btn)  btn.classList.add("active");

  if (name === "skills")    loadSkillsView();
  if (name === "dashboard") loadDashboard();
  window.scrollTo({top:0,behavior:"smooth"});
}

function triggerAnim(el) {
  el.style.animation = "none";
  el.offsetHeight;
  el.style.animation = "";
}

/* ════════════════════════════════════════════════════
   CHIP RENDER
════════════════════════════════════════════════════ */
function renderChips() {
  const grid = document.getElementById("skills-grid");
  if (!grid) return;
  grid.innerHTML = SKILLS.map(s => `
    <button type="button" class="chip" id="chip-${s.id}" onclick="toggleChip('${s.id}')">
      <span class="chip-dot"></span>${s.icon} ${s.label}
    </button>
  `).join("");
}

function toggleChip(id) {
  const chip = document.getElementById("chip-" + id);
  if (!chip) return;
  if (selectedSkills.has(id)) { selectedSkills.delete(id); chip.classList.remove("on"); }
  else                        { selectedSkills.add(id);    chip.classList.add("on"); }
  document.getElementById("skills").value = [...selectedSkills].join(", ");
}

/* ════════════════════════════════════════════════════
   SLIDERS
════════════════════════════════════════════════════ */
function updateRemoteLabel(v) {
  const el = document.getElementById("remote-val");
  if (!el) return;
  v = parseInt(v);
  el.textContent = v === 0 ? "Onsite 0%" : v === 100 ? "Full Remote" : `Hybrid ${v}%`;
}

/* ════════════════════════════════════════════════════
   HOME STATS
════════════════════════════════════════════════════ */
async function loadHomeStats() {
  try {
    const res  = await fetch(`${API}/api/stats`);
    const data = await res.json();
    const o    = data.overall || {};
    animCount("home-avg", 0, o.avg_salary || 130000, "$", 1400);
    animCount("home-max", 0, o.max_salary || 350000, "$", 1400);
    const r2pct = Math.round((o.model_r2 || .99) * 100);
    safeText("home-r2", r2pct + "%");
  } catch(e) { /* silent */ }
}

/* ════════════════════════════════════════════════════
   PREDICT
════════════════════════════════════════════════════ */
async function handlePredict(e) {
  e.preventDefault();
  const btn    = document.getElementById("predict-btn");
  const btnTxt = document.getElementById("predict-btn-text");
  const loader = document.getElementById("predict-loader");

  btn.disabled = true;
  btnTxt.classList.add("hidden");
  loader.classList.remove("hidden");

  const payload = {
    job_title:          g("job_title"),
    job_level:          g("job_level"),
    experience_level:   g("experience_level"),
    education_level:    g("education_level"),
    company_industry:   g("company_industry"),
    company_size:       g("company_size"),
    company_location:   g("company_location"),
    employee_residence: g("employee_residence"),
    years_of_experience:parseInt(g("years_of_experience")),
    remote_ratio:       parseInt(g("remote_ratio")),
    skills:             g("skills"),
    certified:          document.querySelector('input[name="certified"]:checked')?.value || "No",
  };

  try {
    const res  = await fetch(`${API}/api/predict`, {
      method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)
    });
    const data = await res.json();
    if (data.error) throw new Error(data.error);
    showResult(data, payload);
    toast("Prediction ready! ✅", "ok");
  } catch(err) {
    toast("Error: " + err.message, "err");
  } finally {
    btn.disabled = false;
    btnTxt.classList.remove("hidden");
    loader.classList.add("hidden");
  }
}

function g(id) {
  const el = document.getElementById(id);
  return el ? el.value : "";
}

/* ─── Show result ─────────────────────────────────── */
function showResult(data, payload) {
  document.getElementById("result-placeholder").classList.add("hidden");
  const card = document.getElementById("result-card");
  card.classList.remove("hidden");

  // Badge
  const badge = document.getElementById("result-badge");
  badge.textContent = data.bucket + " Salary";
  const cols = {Low:"#f59e0b",Mid:"#06b6d4",High:"#10b981"};
  const bc   = cols[data.bucket] || "#10b981";
  badge.style.cssText = `background:${bc}22;border:1px solid ${bc}55;color:${bc}`;

  // Salary counter
  animCount("salary-counter", 0, Math.round(data.salary), "", 1800);

  // Range
  safeText("range-val", data.range_fmt || "—");

  // Percentile
  const pct = data.percentile || 50;
  setTimeout(() => {
    document.getElementById("pct-fill").style.width  = pct + "%";
    document.getElementById("pct-thumb").style.left  = pct + "%";
  }, 120);
  safeText("pct-num", pct + "th");
  safeText("pct-msg", `You're ahead of ${pct}% of the market`);

  // Skill breakdown
  const sbs = document.getElementById("skill-breakdown-section");
  const sbl = document.getElementById("skill-breakdown-list");
  if (data.skill_breakdown && data.skill_breakdown.length > 0) {
    sbs.classList.remove("hidden");
    const maxDelta = Math.max(...data.skill_breakdown.map(s => Math.abs(s.delta)));
    sbl.innerHTML = data.skill_breakdown.map(s => {
      const pct  = maxDelta > 0 ? Math.round((Math.abs(s.delta) / maxDelta) * 100) : 0;
      const sign = s.delta >= 0 ? "+" : "";
      const col  = s.delta >= 0 ? "var(--g)" : "var(--red)";
      return `
        <div class="sb-item">
          <div class="sb-name">${s.skill}</div>
          <div class="sb-bar-wrap"><div class="sb-bar" style="width:${pct}%;background:${col}"></div></div>
          <div class="sb-delta" style="color:${col}">${sign}$${Math.abs(Math.round(s.delta)).toLocaleString()}</div>
          <div class="sb-fp">${s.fp}/100</div>
        </div>`;
    }).join("");
  } else {
    sbs.classList.add("hidden");
  }

  // Profile grid
  const expL = {EN:"Entry",MI:"Mid",SE:"Senior",EX:"Executive"};
  const rows = [
    {l:"Role",   v:payload.job_title},
    {l:"Level",  v:payload.job_level},
    {l:"Exp",    v:expL[payload.experience_level] || payload.experience_level},
    {l:"Edu",    v:payload.education_level},
    {l:"Industry",v:payload.company_industry},
    {l:"Country",v:payload.company_location},
  ];
  document.getElementById("rc-grid").innerHTML = rows.map(r =>
    `<div class="rc-gi"><div class="rc-gi-l">${r.l}</div><div class="rc-gi-v">${r.v}</div></div>`
  ).join("");

  if (window.innerWidth < 860) card.scrollIntoView({behavior:"smooth",block:"start"});
}

function resetPredict() {
  document.getElementById("result-card").classList.add("hidden");
  document.getElementById("result-placeholder").classList.remove("hidden");
  document.getElementById("predict-form").reset();
  safeText("yoe-val",    "5 yrs");
  safeText("remote-val", "Hybrid 50%");
  selectedSkills.clear();
  document.querySelectorAll(".chip").forEach(c => c.classList.remove("on"));
  document.getElementById("skills").value = "";
  window.scrollTo({top:0,behavior:"smooth"});
}

/* ════════════════════════════════════════════════════
   SKILL LAB
════════════════════════════════════════════════════ */
async function loadSkillsView() {
  if (skillsDone) return;
  skillsDone = true;

  try {
    const res  = await fetch(`${API}/api/skill-impact`);
    skillData  = await res.json();

    const baseline = skillData.baseline_salary;
    safeText("baseline-text",
      `Baseline salary (Mid Data Scientist · US · Tech · 5 yrs · no skills): $${Number(baseline).toLocaleString()} USD. ` +
      `Each delta shows the model's predicted salary boost from adding that skill.`
    );

    renderSkillCards(skillData.skills);
    renderSkillCharts(skillData.skills);
    document.getElementById("skills-loading").classList.add("hidden");
    toast("Skill Lab loaded 🔬", "inf");
  } catch(err) {
    document.getElementById("skills-loading").innerHTML = `<p style="color:var(--red)">Failed to load: ${err.message}</p>`;
    skillsDone = false;
  }
}

/* ── Filter ────────────────────────────────────────── */
function filterSkills(cat, btn) {
  currentFilter = cat;
  document.querySelectorAll(".filter-btn").forEach(b => b.classList.remove("active"));
  btn.classList.add("active");
  if (skillData) sortAndRenderSkills();
}

function sortAndRenderSkills() {
  if (!skillData) return;
  const sort    = document.getElementById("skill-sort")?.value || "delta";
  let   skills  = currentFilter === "all"
    ? [...skillData.skills]
    : skillData.skills.filter(s => s.category === currentFilter);

  if (sort === "delta") skills.sort((a, b) => b.salary_delta - a.salary_delta);
  if (sort === "fp")    skills.sort((a, b) => b.future_proof - a.future_proof);
  if (sort === "count") skills.sort((a, b) => b.dataset_count - a.dataset_count);

  renderSkillCards(skills);
}

/* ── Skill card render ────────────────────────────── */
function renderSkillCards(skills) {
  const grid = document.getElementById("skill-cards-grid");
  if (!grid) return;

  // FP color
  function fpCol(score) {
    if (score >= 90) return "var(--g)";
    if (score >= 80) return "var(--c)";
    if (score >= 70) return "#a78bfa";
    if (score >= 60) return "var(--amb)";
    return "var(--red)";
  }
  function trendArrow(t) {
    if (t === "explosive") return "🚀";
    if (t === "strong")    return "📈";
    if (t === "growing")   return "↗️";
    if (t === "stable")    return "➡️";
    return "📉";
  }
  function iconBg(cat) {
    const m = {
      "AI/ML":"rgba(124,58,237,.2)","Cloud":"rgba(6,182,212,.2)",
      "Language":"rgba(16,185,129,.2)","DevOps":"rgba(59,130,246,.2)",
      "Data":"rgba(245,158,11,.2)","Viz":"rgba(239,68,68,.2)",
      "Big Data":"rgba(168,85,247,.2)","Productivity":"rgba(100,116,139,.2)",
    };
    return m[cat] || "rgba(255,255,255,.05)";
  }

  grid.innerHTML = skills.map(s => {
    const del  = s.salary_delta;
    const sign = del >= 0 ? "+" : "";
    const cls  = del >= 0 ? "pos" : "neg";
    const fp   = s.future_proof;
    const col  = fpCol(fp);
    const icon = skillIconMap[s.skill] || "🔧";

    return `
    <div class="skill-card" id="scard-${s.skill}">
      <div class="sk-top">
        <div class="sk-name-wrap">
          <div class="sk-icon" style="background:${iconBg(s.category)}">${icon}</div>
          <div>
            <div class="sk-name">${s.label}</div>
            <div class="sk-cat-tag">${s.category}</div>
          </div>
        </div>
        <div>
          <div class="sk-delta-big ${cls}">${sign}$${Math.abs(Math.round(del)).toLocaleString()}</div>
          <div class="sk-delta-lbl">salary delta</div>
        </div>
      </div>

      <div class="sk-fp-wrap">
        <div class="sk-fp-head">
          <span class="sk-fp-lbl">Future-Proof Score</span>
          <span class="sk-fp-num" style="color:${col}">${fp}<span style="font-size:11px;font-weight:400;color:var(--t3)">/100</span></span>
        </div>
        <div class="sk-fp-track">
          <div class="sk-fp-fill" style="width:${fp}%;background:linear-gradient(90deg,${col},${col}aa)"></div>
        </div>
      </div>

      <div class="sk-trend trend-${s.fp_trend}">
        <div class="trend-dot"></div>
        ${trendArrow(s.fp_trend)} ${s.fp_trend.charAt(0).toUpperCase() + s.fp_trend.slice(1)} demand
      </div>

      <div class="sk-dataset">
        <span class="sk-ds-i">👥 ${s.dataset_count} with skill</span>
        <span class="sk-ds-i">📊 avg $${s.dataset_avg_with > 0 ? (s.dataset_avg_with/1000).toFixed(0)+"k" : "—"}</span>
        <span class="sk-ds-i">📦 $${s.salary_with > 0 ? (s.salary_with/1000).toFixed(0)+"k" : "—"} predicted</span>
      </div>
    </div>`;
  }).join("");
}

/* ── Skill charts ──────────────────────────────────── */
function renderSkillCharts(skills) {
  const sorted = [...skills].sort((a,b) => b.salary_delta - a.salary_delta);

  // Destroy old
  if (skillCharts.delta) { skillCharts.delta.destroy(); }
  if (skillCharts.fp)    { skillCharts.fp.destroy(); }

  // Delta chart
  const ctxD = document.getElementById("chart-skill-delta")?.getContext("2d");
  if (ctxD) {
    skillCharts.delta = new Chart(ctxD, {
      type:"bar",
      data:{
        labels: sorted.map(s => s.label),
        datasets:[{
          data: sorted.map(s => s.salary_delta),
          backgroundColor: sorted.map(s => s.salary_delta >= 0 ? "rgba(16,185,129,.75)" : "rgba(239,68,68,.7)"),
          borderRadius:6, borderSkipped:false,
        }]
      },
      options:{
        ...chartOpts(),
        plugins:{
          ...chartOpts().plugins,
          tooltip:{
            ...chartOpts().plugins.tooltip,
            callbacks:{label: ctx => ` ${ctx.raw >= 0 ? "+" : ""}$${Number(ctx.raw).toLocaleString()} impact`}
          }
        },
        scales:{
          x:{grid:{color:"rgba(255,255,255,.04)"},ticks:{color:"#64748b",font:{size:10}}},
          y:{grid:{color:"rgba(255,255,255,.04)"},ticks:{color:"#64748b",font:{size:10},callback:v=>(v>=0?"+":"")+`$${(v/1000).toFixed(0)}k`}},
        }
      }
    });
  }

  // FP chart
  const sortedFP  = [...skills].sort((a,b) => b.future_proof - a.future_proof);
  const fpGradCol = sortedFP.map(s => {
    if (s.future_proof >= 90) return "rgba(16,185,129,.8)";
    if (s.future_proof >= 80) return "rgba(6,182,212,.8)";
    if (s.future_proof >= 70) return "rgba(124,58,237,.8)";
    if (s.future_proof >= 60) return "rgba(245,158,11,.8)";
    return "rgba(239,68,68,.7)";
  });
  const ctxFP = document.getElementById("chart-skill-fp")?.getContext("2d");
  if (ctxFP) {
    skillCharts.fp = new Chart(ctxFP, {
      type:"bar",
      data:{
        labels: sortedFP.map(s => s.label),
        datasets:[{
          data: sortedFP.map(s => s.future_proof),
          backgroundColor: fpGradCol,
          borderRadius:6, borderSkipped:false,
        }]
      },
      options:{
        ...chartOpts(),
        scales:{
          x:{grid:{color:"rgba(255,255,255,.04)"},ticks:{color:"#64748b",font:{size:10}}},
          y:{min:0,max:100,grid:{color:"rgba(255,255,255,.04)"},ticks:{color:"#64748b",font:{size:10},callback:v=>v+"%"}},
        },
        plugins:{
          ...chartOpts().plugins,
          tooltip:{
            ...chartOpts().plugins.tooltip,
            callbacks:{label:ctx=>` Future-proof: ${ctx.raw}/100`}
          }
        }
      }
    });
  }
}

/* ════════════════════════════════════════════════════
   DASHBOARD
════════════════════════════════════════════════════ */
async function loadDashboard() {
  if (dashboardDone) return;
  dashboardDone = true;

  try {
    const res  = await fetch(`${API}/api/stats`);
    const data = await res.json();
    fillKPIs(data.overall || {});
    mkBarH("chart-role",    data.by_job_title   || {});
    mkLine("chart-exp",     data.by_experience  || {}, ["Entry (EN)","Mid (MI)","Senior (SE)","Executive (EX)"],["EN","MI","SE","EX"]);
    mkBar ("chart-industry",data.by_industry    || {});
    mkDoughnut("chart-bucket", data.bucket_dist || {});
    mkBar ("chart-level",   data.by_job_level   || {});
    mkBar ("chart-country", data.by_location    || {});
    toast("Dashboard loaded 📊", "inf");
  } catch(err) {
    toast("Dashboard error: " + err.message, "err");
    dashboardDone = false;
  }
}

function fillKPIs(o) {
  safeText("kpi-records", (o.total_records || 0).toLocaleString());
  safeText("kpi-avg",     fmtK(o.avg_salary));
  safeText("kpi-median",  fmtK(o.median_salary));
  safeText("kpi-max",     fmtK(o.max_salary));
  safeText("kpi-r2",      (o.model_r2||0).toFixed(3));
}

/* ── Chart helpers ──────────────────────────────────── */
const PALETTE = [
  "rgba(124,58,237,.8)","rgba(99,102,241,.8)","rgba(6,182,212,.8)",
  "rgba(16,185,129,.8)","rgba(245,158,11,.8)","rgba(239,68,68,.75)",
  "rgba(168,85,247,.8)","rgba(59,130,246,.8)",
];

function chartOpts() {
  return {
    responsive:true, maintainAspectRatio:false,
    plugins:{
      legend:{display:false},
      tooltip:{
        backgroundColor:"rgba(7,7,14,.92)",
        titleColor:"#f0f4ff",bodyColor:"#94a3b8",
        borderColor:"rgba(255,255,255,.08)",borderWidth:1,padding:12,
        callbacks:{label:ctx=>" $"+Number(ctx.raw).toLocaleString()}
      }
    },
    scales:{
      x:{grid:{color:"rgba(255,255,255,.04)"},ticks:{color:"#64748b",font:{size:11}}},
      y:{grid:{color:"rgba(255,255,255,.04)"},ticks:{color:"#64748b",font:{size:11},callback:v=>"$"+(v/1000).toFixed(0)+"k"}},
    }
  };
}

function destroyChart(id) {
  if (dashCharts[id]) { dashCharts[id].destroy(); delete dashCharts[id]; }
}

function mkBarH(id, raw) {
  destroyChart(id);
  const ctx = document.getElementById(id)?.getContext("2d");
  if (!ctx) return;
  const labels = Object.keys(raw), values = Object.values(raw).map(Number);
  dashCharts[id] = new Chart(ctx, {
    type:"bar",
    data:{labels,datasets:[{data:values,backgroundColor:labels.map((_,i)=>PALETTE[i%PALETTE.length]),borderRadius:6,borderSkipped:false}]},
    options:{
      ...chartOpts(), indexAxis:"y",
      scales:{
        x:{...chartOpts().scales.x,ticks:{...chartOpts().scales.x.ticks,callback:v=>"$"+(v/1000).toFixed(0)+"k"}},
        y:{grid:{display:false},ticks:{color:"#94a3b8",font:{size:12}}}
      }
    }
  });
}

function mkBar(id, raw) {
  destroyChart(id);
  const ctx = document.getElementById(id)?.getContext("2d");
  if (!ctx) return;
  const labels = Object.keys(raw), values = Object.values(raw).map(Number);
  dashCharts[id] = new Chart(ctx, {
    type:"bar",
    data:{labels,datasets:[{data:values,backgroundColor:labels.map((_,i)=>PALETTE[i%PALETTE.length]),borderRadius:8,borderSkipped:false}]},
    options:{...chartOpts()}
  });
}

function mkLine(id, raw, displayLabels, keys) {
  destroyChart(id);
  const ctx = document.getElementById(id)?.getContext("2d");
  if (!ctx) return;
  const values = keys.map(k => raw[k] || 0);
  const grad   = ctx.createLinearGradient(0,0,0,260);
  grad.addColorStop(0,"rgba(124,58,237,.5)");
  grad.addColorStop(1,"rgba(6,182,212,.05)");
  dashCharts[id] = new Chart(ctx, {
    type:"line",
    data:{
      labels:displayLabels,
      datasets:[{data:values,borderColor:"#7c3aed",backgroundColor:grad,borderWidth:3,
        pointBackgroundColor:"#06b6d4",pointRadius:6,pointHoverRadius:9,fill:true,tension:0.4}]
    },
    options:{...chartOpts()}
  });
}

function mkDoughnut(id, raw) {
  destroyChart(id);
  const ctx = document.getElementById(id)?.getContext("2d");
  if (!ctx) return;
  dashCharts[id] = new Chart(ctx, {
    type:"doughnut",
    data:{
      labels:Object.keys(raw),
      datasets:[{data:Object.values(raw).map(Number),
        backgroundColor:["#f59e0b","#06b6d4","#10b981"],
        borderColor:"#07070e",borderWidth:3,hoverOffset:8}]
    },
    options:{
      responsive:true, maintainAspectRatio:false,
      plugins:{
        legend:{display:true,position:"bottom",labels:{color:"#94a3b8",padding:16,font:{size:12}}},
        tooltip:{
          backgroundColor:"rgba(7,7,14,.92)",titleColor:"#f0f4ff",bodyColor:"#94a3b8",
          borderColor:"rgba(255,255,255,.08)",borderWidth:1,
          callbacks:{label:ctx=>` ${ctx.label}: ${ctx.raw}`}
        }
      },
      cutout:"66%",
    }
  });
}

/* ════════════════════════════════════════════════════
   ANIMATE COUNTER
════════════════════════════════════════════════════ */
function animCount(elId, from, to, prefix="", dur=1200) {
  const el = document.getElementById(elId);
  if (!el) return;
  const start = performance.now();
  const range = to - from;
  const ease  = t => 1 - Math.pow(1-t, 3);
  const step  = now => {
    const p = Math.min((now - start)/dur, 1);
    el.textContent = prefix + Math.round(from + range * ease(p)).toLocaleString();
    if (p < 1) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}

/* ════════════════════════════════════════════════════
   TOAST
════════════════════════════════════════════════════ */
function toast(msg, type="inf") {
  const c = document.getElementById("toasts");
  const t = document.createElement("div");
  t.className = `toast ${type}`;
  t.textContent = msg;
  c.appendChild(t);
  setTimeout(() => { t.style.cssText="opacity:0;transform:translateX(16px);transition:all .3s"; setTimeout(()=>t.remove(),300); }, 3500);
}

/* ════════════════════════════════════════════════════
   UTILS
════════════════════════════════════════════════════ */
function safeText(id, val) { const el=document.getElementById(id); if(el) el.textContent=val; }
function fmtK(n) { if(!n) return "—"; return n>=1000?"$"+(n/1000).toFixed(0)+"k":"$"+n; }
