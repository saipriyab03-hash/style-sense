/* ══════════════════════════════════════════════════════════════
   StyleSense AI — Frontend Application
   ══════════════════════════════════════════════════════════════ */

"use strict";

// ── CUSTOM CURSOR ────────────────────────────────────────────
const cursor    = document.getElementById("cursor");
const cursorDot = document.getElementById("cursorDot");

document.addEventListener("mousemove", e => {
  cursor.style.transform    = `translate(${e.clientX - 16}px, ${e.clientY - 16}px)`;
  cursorDot.style.transform = `translate(${e.clientX - 2}px, ${e.clientY - 2}px)`;
});

document.querySelectorAll("button, a, input, .chip, .upload-zone").forEach(el => {
  el.addEventListener("mouseenter", () => cursor.style.transform += " scale(1.5)");
  el.addEventListener("mouseleave", () => cursor.style.transform = cursor.style.transform.replace(" scale(1.5)", ""));
});

// ── NAVIGATION ───────────────────────────────────────────────
const PAGE_TITLES = {
  recommend: "Outfit Recommender",
  analyze:   "Image Style Analysis",
  trends:    "Fashion Trends",
  chat:      "AI Stylist Chat"
};

document.querySelectorAll(".sn-btn").forEach(btn => {
  btn.addEventListener("click", () => {
    const sec = btn.dataset.section;
    document.querySelectorAll(".sn-btn").forEach(b => b.classList.remove("active"));
    document.querySelectorAll(".page").forEach(p => p.classList.remove("active"));
    btn.classList.add("active");
    document.getElementById(`page-${sec}`).classList.add("active");
    document.getElementById("topbarTitle").textContent = PAGE_TITLES[sec] || sec;
  });
});

// ── CHIP SELECTION ───────────────────────────────────────────
document.querySelectorAll(".chip-row").forEach(row => {
  row.querySelectorAll(".chip").forEach(chip => {
    chip.addEventListener("click", () => {
      row.querySelectorAll(".chip").forEach(c => c.classList.remove("active"));
      chip.classList.add("active");
    });
  });
});

function getChip(name) {
  const row = document.querySelector(`.chip-row[data-name="${name}"]`);
  if (!row) return "";
  const active = row.querySelector(".chip.active");
  return active ? active.dataset.val : "";
}

// ── LOADING ──────────────────────────────────────────────────
const loadingScreen = document.getElementById("loadingScreen");
const lsText        = document.getElementById("lsText");
const LOADING_MSGS  = [
  "Curating your look…",
  "Consulting the archives…",
  "Scanning the runway…",
  "Matching your aesthetic…",
  "Building your style profile…"
];

function showLoader(msg) {
  lsText.textContent = msg || LOADING_MSGS[Math.floor(Math.random() * LOADING_MSGS.length)];
  loadingScreen.classList.add("on");
}
function hideLoader() { loadingScreen.classList.remove("on"); }

// ── AI STATUS CHECK ──────────────────────────────────────────
async function checkAIStatus() {
  try {
    const res  = await fetch("/api/status");
    const data = await res.json();
    const map  = { gemini: "dot-gemini", groq: "dot-groq", huggingface: "dot-hf", ibm: "dot-ibm" };
    Object.entries(map).forEach(([key, id]) => {
      const el = document.getElementById(id);
      if (el) { el.className = "dot " + (data[key] ? "on" : "off"); }
    });
    // Update provider badge
    const active = Object.entries(data).find(([,v]) => v);
    if (active) {
      const names = { gemini: "Gemini", groq: "Groq", huggingface: "HuggingFace", ibm: "IBM Watsonx" };
      document.getElementById("providerBadge").textContent = names[active[0]] + " Active";
    }
  } catch (e) { console.warn("Status check failed", e); }
}
checkAIStatus();

// ── HUGGINGFACE STYLE TAGS ───────────────────────────────────
document.getElementById("tagBtn").addEventListener("click", async () => {
  const desc = document.getElementById("vibeInput").value.trim();
  if (!desc) { alert("Please enter a style description first."); return; }

  document.getElementById("tagBtn").textContent = "Tagging…";
  try {
    const fd = new FormData();
    fd.append("description", desc);
    const res  = await fetch("/api/hf-style-tags", { method: "POST", body: fd });
    const data = await res.json();
    const container = document.getElementById("hfTags");
    container.innerHTML = (data.tags || []).map(t =>
      `<span class="hf-tag"># ${t}</span>`
    ).join("");
  } catch (e) {
    console.error(e);
  } finally {
    document.getElementById("tagBtn").textContent = "Tag →";
  }
});

// ════════════════════════════════════════════════════════════
//  SECTION: RECOMMEND
// ════════════════════════════════════════════════════════════

document.getElementById("recommendForm").addEventListener("submit", async e => {
  e.preventDefault();

  const fields = ["gender","style_preference","occasion","body_type","color_preference","season","budget"];
  const missing = fields.filter(f => !getChip(f));
  if (missing.length) {
    alert(`Please select: ${missing.join(", ")}`);
    return;
  }

  showLoader("Building your signature look…");

  const fd = new FormData();
  fields.forEach(f => fd.append(f, getChip(f)));

  try {
    const res  = await fetch("/api/recommend", { method: "POST", body: fd });
    const data = await res.json();
    renderOutfit(data);
    document.getElementById("providerBadge").textContent = "via " + (data.ai_provider || "AI");
  } catch (err) {
    alert("Something went wrong. Please try again.");
    console.error(err);
  } finally {
    hideLoader();
  }
});

function renderOutfit(d) {
  const panel = document.getElementById("recommendResult");

  const swatches = (d.color_palette || []).map(c =>
    `<div class="palette-swatch" style="background:${c}" title="${c}"></div>`
  ).join("");

  const items = (d.items || []).map(item => `
    <div class="item-card">
      <div class="ic-cat">${item.category}</div>
      <div class="ic-name">${item.item}</div>
      <div class="ic-desc">${item.description}</div>
      <div class="ic-meta">
        <span class="ic-color">${item.color}</span>
        <span class="ic-price">${item.price_range}</span>
      </div>
    </div>
  `).join("");

  const tips = (d.styling_tips || []).map(t =>
    `<div class="tip-item">${t}</div>`
  ).join("");

  const alts = (d.alternative_options || []).map(a =>
    `<div class="tip-item">${a}</div>`
  ).join("");

  const pct = d.confidence_score || 88;

  panel.innerHTML = `
    <div>
      <div class="outfit-header">
        <div class="outfit-title">${d.outfit_title}</div>
        <div class="confidence-ring" style="--pct:${pct}">
          <div class="cr-val">${pct}%</div>
        </div>
      </div>

      <p class="outfit-desc">${d.outfit_description}</p>

      ${swatches ? `<div class="palette-row"><span class="palette-label">Palette</span>${swatches}</div>` : ""}

      <div class="items-grid">${items}</div>

      <div class="tips-wrap">
        <div class="tips-label">Styling Tips</div>
        ${tips}
      </div>

      <div class="trend-box">
        <strong>Trend Context —</strong> ${d.trend_insight}
      </div>

      ${alts ? `<div class="tips-wrap" style="margin-top:1rem"><div class="tips-label">Alternatives</div>${alts}</div>` : ""}

      <div class="ai-badge">Powered by <span>${d.ai_provider || "AI"}</span></div>
    </div>
  `;
}

// ════════════════════════════════════════════════════════════
//  SECTION: IMAGE ANALYZE
// ════════════════════════════════════════════════════════════

const uploadZone  = document.getElementById("uploadZone");
const imageFile   = document.getElementById("imageFile");
const imgPreview  = document.getElementById("imgPreview");
const previewWrap = document.getElementById("previewWrap");

uploadZone.addEventListener("click", () => imageFile.click());

uploadZone.addEventListener("dragover", e => {
  e.preventDefault();
  uploadZone.classList.add("drag");
});
uploadZone.addEventListener("dragleave", () => uploadZone.classList.remove("drag"));
uploadZone.addEventListener("drop", e => {
  e.preventDefault();
  uploadZone.classList.remove("drag");
  const f = e.dataTransfer.files[0];
  if (f && f.type.startsWith("image/")) loadPreview(f);
});

imageFile.addEventListener("change", e => {
  const f = e.target.files[0];
  if (f) loadPreview(f);
});

function loadPreview(file) {
  const reader = new FileReader();
  reader.onload = ev => {
    imgPreview.src = ev.target.result;
    uploadZone.style.display = "none";
    previewWrap.style.display = "block";
  };
  reader.readAsDataURL(file);
}

document.getElementById("analyzeBtn").addEventListener("click", async () => {
  const file = imageFile.files[0];
  if (!file) return;

  showLoader("Reading your style DNA…");

  const fd = new FormData();
  fd.append("file", file);

  try {
    const res  = await fetch("/api/analyze-image", { method: "POST", body: fd });
    const data = await res.json();
    renderAnalysis(data);
    document.getElementById("providerBadge").textContent = "via " + (data.ai_provider || "AI");
  } catch (err) {
    alert("Analysis failed. Check console for details.");
    console.error(err);
  } finally {
    hideLoader();
  }
});

function renderAnalysis(d) {
  const panel = document.getElementById("analyzeResult");

  const tags     = (d.style_tags    || []).map(t => `<span class="tag-gold">${t}</span>`).join("");
  const detected = (d.detected_items|| []).map(t => `<span class="tag-dark">${t}</span>`).join("");
  const occasions= (d.occasion_suitability||[]).map(o=>`<span class="tag-dark">${o}</span>`).join("");
  const tips     = (d.suggestions   || []).map(s => `<div class="tip-item">${s}</div>`).join("");

  panel.innerHTML = `
    <div>
      ${d.style_score ? `
        <div class="score-big">${d.style_score}</div>
        <div class="score-label">Style Score / 100</div>
      ` : ""}

      <p class="analysis-text">${d.analysis}</p>

      ${tags     ? `<div class="tips-label">Style Tags</div><div class="tag-cloud" style="margin-bottom:1rem">${tags}</div>` : ""}
      ${detected ? `<div class="tips-label">Detected Items</div><div class="tag-cloud" style="margin-bottom:1rem">${detected}</div>` : ""}

      ${d.color_analysis ? `
        <div class="tips-label">Color Analysis</div>
        <p style="font-size:0.82rem;color:var(--text-2);margin-bottom:1rem;line-height:1.6">${d.color_analysis}</p>
      ` : ""}

      ${occasions ? `<div class="tips-label">Works For</div><div class="tag-cloud" style="margin-bottom:1rem">${occasions}</div>` : ""}

      ${tips ? `<div class="tips-wrap"><div class="tips-label">Suggestions</div>${tips}</div>` : ""}

      <div class="ai-badge">Powered by <span>${d.ai_provider || "AI"}</span></div>
    </div>
  `;
}

// ════════════════════════════════════════════════════════════
//  SECTION: TRENDS
// ════════════════════════════════════════════════════════════

document.getElementById("loadTrendsBtn").addEventListener("click", loadTrends);

async function loadTrends() {
  const cat = (() => {
    const row = document.getElementById("trendCatGroup");
    const a   = row ? row.querySelector(".chip.active") : null;
    return a ? a.dataset.val : "general";
  })();

  showLoader("Scanning the fashion landscape…");

  const fd = new FormData();
  fd.append("category", cat);
  fd.append("season", "current");

  try {
    const res  = await fetch("/api/trend-insights", { method: "POST", body: fd });
    const data = await res.json();
    renderTrends(data);
    document.getElementById("providerBadge").textContent = "via " + (data.ai_provider || "AI");
  } catch (err) {
    alert("Failed to load trends.");
    console.error(err);
  } finally {
    hideLoader();
  }
}

function renderTrends(d) {
  const grid = document.getElementById("trendsGrid");

  const cards = (d.trends || []).map(t => `
    <div class="trend-card">
      <div class="tc-head">
        <div class="tc-name">${t.trend_name}</div>
        <div class="tc-score" style="--s:${t.popularity_score}">
          <span>${t.popularity_score}</span>
        </div>
      </div>
      <p class="tc-desc">${t.description}</p>
      <div class="tc-pieces">
        ${(t.key_pieces || []).map(p => `<span class="tc-piece">${p}</span>`).join("")}
      </div>
    </div>
  `).join("");

  const colorPills = (d.must_have_colors || []).map(c =>
    `<span class="cp">${c}</span>`
  ).join("");

  const silhouettes = (d.key_silhouettes || []).map(s =>
    `<span class="cp">${s}</span>`
  ).join("");

  grid.innerHTML = `
    ${cards}
    <div class="trends-overview">
      <div class="to-title">Season Overview</div>
      <p class="to-text">${d.season_overview || ""}</p>
      ${colorPills ? `
        <div style="margin-bottom:0.75rem">
          <div class="tips-label">Must-Have Colors</div>
          <div class="color-pills-row" style="margin-top:0.5rem">${colorPills}</div>
        </div>
      ` : ""}
      ${silhouettes ? `
        <div>
          <div class="tips-label">Key Silhouettes</div>
          <div class="color-pills-row" style="margin-top:0.5rem">${silhouettes}</div>
        </div>
      ` : ""}
      ${d.trending_brands?.length ? `
        <div style="margin-top:0.75rem">
          <div class="tips-label">Trending Brands</div>
          <div class="color-pills-row" style="margin-top:0.5rem">
            ${d.trending_brands.map(b => `<span class="cp" style="border-color:var(--border-gold);color:var(--gold)">${b}</span>`).join("")}
          </div>
        </div>
      ` : ""}
      <div class="ai-badge" style="margin-top:1rem">Powered by <span>${d.ai_provider || "AI"}</span></div>
    </div>
  `;
}

// ════════════════════════════════════════════════════════════
//  SECTION: CHAT
// ════════════════════════════════════════════════════════════

const chatWindow = document.getElementById("chatWindow");
const chatInput  = document.getElementById("chatInput");

async function sendChat() {
  const msg = chatInput.value.trim();
  if (!msg) return;
  chatInput.value = "";

  appendMsg(msg, "user");
  const thinking = appendMsg("…", "ai");

  const fd = new FormData();
  fd.append("message", msg);

  try {
    const res  = await fetch("/api/chat", { method: "POST", body: fd });
    const data = await res.json();
    thinking.querySelector(".cm-bubble").textContent = data.response;
    document.getElementById("providerBadge").textContent = "via " + (data.ai_provider || "AI");
  } catch (e) {
    thinking.querySelector(".cm-bubble").textContent = "Sorry, something went wrong. Please try again.";
  }
}

function appendMsg(text, role) {
  const el = document.createElement("div");
  el.className = `cm ${role}`;
  el.innerHTML = `
    <div class="cm-avatar">${role === "ai" ? "SS" : "↑"}</div>
    <div class="cm-bubble">${text}</div>
  `;
  chatWindow.appendChild(el);
  chatWindow.scrollTop = chatWindow.scrollHeight;
  return el;
}

document.getElementById("chatSend").addEventListener("click", sendChat);
chatInput.addEventListener("keydown", e => {
  if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); sendChat(); }
});
