// ─── API Base URL ─────────────────────────────────────────────────────────────
const API = "http://localhost:9001";

// ─── Navigation pages ─────────────────────────────────────────────────────────
const pages = [
  { id: "dashboard", label: "Dashboard", icon: "ti-layout-dashboard" },
  { id: "comments",  label: "Comments",  icon: "ti-message-circle" },
  { id: "tickets",   label: "Tickets",   icon: "ti-ticket" },
  { id: "settings",  label: "Settings",  icon: "ti-settings" },
];

// ─── App state ────────────────────────────────────────────────────────────────
let active             = "dashboard";
let commentTab         = "all";
let ticketTab          = "all";
let commentSearch      = "";
let ticketSearch       = "";
let confidenceThreshold = 0.72;   // loaded from /settings/ on boot

// ─── Auth helpers ─────────────────────────────────────────────────────────────
function getToken() {
  return localStorage.getItem("token") || "";
}

function authHeaders() {
  return {
    "Content-Type": "application/json",
    "Authorization": `Bearer ${getToken()}`,
  };
}

// ─── API Helpers ──────────────────────────────────────────────────────────────
async function apiFetch(path, options = {}) {
  try {
    const res = await fetch(API + path, {
      headers: authHeaders(),
      ...options,
      // Allow caller to override individual headers
      headers: { ...authHeaders(), ...(options.headers || {}) },
    });
    if (res.status === 401) {
      // Token expired or missing — redirect to login
      localStorage.removeItem("token");
      window.location.href = "login.html";
      return;
    }
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || "Request failed");
    }
    if (res.status === 204) return null;
    return await res.json();
  } catch (e) {
    console.error("API error:", e.message);
    throw e;
  }
}

function showLoading(msg = "Loading...") {
  document.getElementById("content").innerHTML = `
    <div style="display:flex;flex-direction:column;align-items:center;justify-content:center;height:300px;gap:12px;color:#888">
      <i class="ti ti-loader" style="font-size:32px;animation:spin 1s linear infinite"></i>
      <span style="font-size:13px">${msg}</span>
    </div>
    <style>@keyframes spin{to{transform:rotate(360deg)}}</style>`;
}

function showError(msg) {
  document.getElementById("content").innerHTML = `
    <div style="display:flex;flex-direction:column;align-items:center;justify-content:center;height:300px;gap:12px;color:#A32D2D">
      <i class="ti ti-alert-circle" style="font-size:32px"></i>
      <span style="font-size:13px">${msg}</span>
    </div>`;
}

// ─── Badge helpers ────────────────────────────────────────────────────────────
function pBadge(p) {
  const map = { High: "badge-red", Medium: "badge-amber", Low: "badge-green" };
  return `<span class="badge ${map[p] || "badge-gray"}">${p || "—"}</span>`;
}

function sBadge(s) {
  const map = {
    "Open": "badge-blue", "In Progress": "badge-amber", "Resolved": "badge-green",
    "Pending": "badge-purple", "Reviewed": "badge-gray", "Closed": "badge-gray",
  };
  return `<span class="badge ${map[s] || "badge-gray"}">${s || "—"}</span>`;
}

function formatDate(iso) {
  if (!iso) return "—";
  return new Date(iso).toLocaleDateString("en-GB", { day: "2-digit", month: "short", year: "numeric" });
}

function avatarColor(name) {
  const colors = ["#1D5FA6","#3B6D11","#A32D2D","#BA7517","#534AB7","#1D9E75"];
  let hash = 0;
  for (let c of (name || "?")) hash += c.charCodeAt(0);
  return colors[hash % colors.length];
}

function initials(name) {
  return (name || "?").split(" ").map(x => x[0]).join("").toUpperCase().slice(0, 2);
}

// ─── Search highlight helper ──────────────────────────────────────────────────
function highlight(text, query) {
  if (!query) return text;
  const escaped = query.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  return text.replace(new RegExp(`(${escaped})`, "gi"),
    `<mark style="background:#FEF3C7;padding:0 2px;border-radius:2px">$1</mark>`);
}

// ─── Dashboard ────────────────────────────────────────────────────────────────
function buildSentimentDonut(negative, neutral, positive) {
  const total = negative + neutral + positive || 1;
  const circ  = 2 * Math.PI * 32;
  const negP = negative / total;
  const neuP = neutral  / total;
  const posP = positive / total;
  const negDash = circ * negP;
  const neuDash = circ * neuP;
  const posDash = circ * posP;
  const negOffset = 0;
  const neuOffset = -(negDash);
  const posOffset = -(negDash + neuDash);
  return `
    <svg viewBox="0 0 90 90" width="110" height="110">
      <circle cx="45" cy="45" r="32" fill="none" stroke="#f3f4f6" stroke-width="18"/>
      ${negP > 0 ? `<circle cx="45" cy="45" r="32" fill="none" stroke="#E24B4A" stroke-width="18" stroke-dasharray="${negDash} ${circ}" stroke-dashoffset="${negOffset}" transform="rotate(-90 45 45)"/>` : ""}
      ${neuP > 0 ? `<circle cx="45" cy="45" r="32" fill="none" stroke="#94a3b8" stroke-width="18" stroke-dasharray="${neuDash} ${circ}" stroke-dashoffset="${neuOffset}" transform="rotate(-90 45 45)"/>` : ""}
      ${posP > 0 ? `<circle cx="45" cy="45" r="32" fill="none" stroke="#3B6D11" stroke-width="18" stroke-dasharray="${posDash} ${circ}" stroke-dashoffset="${posOffset}" transform="rotate(-90 45 45)"/>` : ""}
      <text x="45" y="41" text-anchor="middle" font-size="10" font-weight="600" fill="#111">${total}</text>
      <text x="45" y="53" text-anchor="middle" font-size="7" fill="#888">tickets</text>
    </svg>`;
}

function buildTypeDonut(tickets) {
  const total   = tickets.length || 1;
  const bugs    = tickets.filter(t => t.type === "Bug").length;
  const billing = tickets.filter(t => t.type === "Billing").length;
  const feature = tickets.filter(t => t.type === "Feature").length;
  const general = tickets.filter(t => t.type === "General").length;
  const circ = 2 * Math.PI * 32;
  const b  = circ * bugs    / total;
  const bi = circ * billing / total;
  const f  = circ * feature / total;
  const g  = circ * general / total;
  return `
    <svg viewBox="0 0 90 90" width="110" height="110">
      <circle cx="45" cy="45" r="32" fill="none" stroke="#f3f4f6" stroke-width="18"/>
      ${bugs    > 0 ? `<circle cx="45" cy="45" r="32" fill="none" stroke="#1D5FA6" stroke-width="18" stroke-dasharray="${b} ${circ}" stroke-dashoffset="0" transform="rotate(-90 45 45)"/>` : ""}
      ${billing > 0 ? `<circle cx="45" cy="45" r="32" fill="none" stroke="#E24B4A" stroke-width="18" stroke-dasharray="${bi} ${circ}" stroke-dashoffset="${-b}" transform="rotate(-90 45 45)"/>` : ""}
      ${feature > 0 ? `<circle cx="45" cy="45" r="32" fill="none" stroke="#FAC775" stroke-width="18" stroke-dasharray="${f} ${circ}" stroke-dashoffset="${-(b+bi)}" transform="rotate(-90 45 45)"/>` : ""}
      ${general > 0 ? `<circle cx="45" cy="45" r="32" fill="none" stroke="#94a3b8" stroke-width="18" stroke-dasharray="${g} ${circ}" stroke-dashoffset="${-(b+bi+f)}" transform="rotate(-90 45 45)"/>` : ""}
      <text x="45" y="41" text-anchor="middle" font-size="10" font-weight="600" fill="#111">${total}</text>
      <text x="45" y="53" text-anchor="middle" font-size="7" fill="#888">tickets</text>
    </svg>`;
}

async function renderDashboard() {
  showLoading("Loading dashboard...");
  try {
    const [comments, tickets] = await Promise.all([
      apiFetch("/comments/"),
      apiFetch("/tickets/"),
    ]);
    const open     = tickets.filter(t => t.status !== "Resolved" && t.status !== "Closed").length;
    const highPri  = tickets.filter(t => t.priority === "High").length;
    const resolved = tickets.filter(t => t.status === "Resolved").length;
    const pending  = comments.filter(c => c.status === "Pending").length;
    const negative = tickets.filter(t => t.sentiment === "Negative").length;
    const neutral  = tickets.filter(t => t.sentiment === "Neutral").length;
    const positive = tickets.filter(t => t.sentiment === "Positive").length;
    const totalSentiment = negative + neutral + positive || 1;
    const negPct = Math.round(negative / totalSentiment * 100);
    const neuPct = Math.round(neutral  / totalSentiment * 100);
    const posPct = Math.round(positive / totalSentiment * 100);
    const sentimentBars = `
      <div style="display:flex;flex-direction:column;gap:10px;flex:1">
        <div>
          <div style="display:flex;justify-content:space-between;font-size:11px;margin-bottom:4px">
            <span style="color:#A32D2D;font-weight:500">😡 Negative</span>
            <span style="font-weight:600">${negative} (${negPct}%)</span>
          </div>
          <div style="height:10px;background:#f3f4f6;border-radius:100px;overflow:hidden">
            <div style="height:100%;width:${negPct}%;background:#E24B4A;border-radius:100px;transition:width .5s"></div>
          </div>
        </div>
        <div>
          <div style="display:flex;justify-content:space-between;font-size:11px;margin-bottom:4px">
            <span style="color:#666;font-weight:500">😐 Neutral</span>
            <span style="font-weight:600">${neutral} (${neuPct}%)</span>
          </div>
          <div style="height:10px;background:#f3f4f6;border-radius:100px;overflow:hidden">
            <div style="height:100%;width:${neuPct}%;background:#94a3b8;border-radius:100px;transition:width .5s"></div>
          </div>
        </div>
        <div>
          <div style="display:flex;justify-content:space-between;font-size:11px;margin-bottom:4px">
            <span style="color:#3B6D11;font-weight:500">😊 Positive</span>
            <span style="font-weight:600">${positive} (${posPct}%)</span>
          </div>
          <div style="height:10px;background:#f3f4f6;border-radius:100px;overflow:hidden">
            <div style="height:100%;width:${posPct}%;background:#3B6D11;border-radius:100px;transition:width .5s"></div>
          </div>
        </div>
        <div style="font-size:11px;color:#888;margin-top:4px">Based on ${totalSentiment} AI-analyzed ticket${totalSentiment!==1?"s":""}</div>
      </div>`;
    const recentComments = comments.slice(0, 3).map(c => `
      <div class="comment-row">
        <div class="com-avatar" style="background:${avatarColor(c.author)}">${initials(c.author)}</div>
        <div>
          <div class="com-name">${c.author}</div>
          <div class="com-text">${c.text.slice(0, 60)}…</div>
        </div>
        ${pBadge(c.priority)}
      </div>`).join("") || "<div style='font-size:12px;color:#888;padding:8px 0'>No comments yet!</div>";
    const recentTickets = tickets.slice(0, 4).map(t => `
      <div class="comment-row" style="align-items:center;cursor:pointer" onclick="goDetail(${t.id})">
        <div style="flex:1;font-size:12px">
          <span style="font-weight:500">TK-${t.id}</span>
          <span style="color:#888"> ${t.title}</span>
        </div>
        ${pBadge(t.priority)} ${sBadge(t.status)}
      </div>`).join("") || "<div style='font-size:12px;color:#888;padding:8px 0'>No tickets yet.</div>";
    document.getElementById("content").innerHTML = `
      <div class="stat-grid">
        <div class="stat-card"><div class="stat-label">Pending Comments</div><div class="stat-val blue">${pending}</div></div>
        <div class="stat-card"><div class="stat-label">Tickets Open</div><div class="stat-val amber">${open}</div></div>
        <div class="stat-card"><div class="stat-label">High Priority</div><div class="stat-val red">${highPri}</div></div>
        <div class="stat-card"><div class="stat-label">Resolved</div><div class="stat-val green">${resolved}</div></div>
      </div>
      <div class="two-col">
        <div class="card">
          <div class="card-title">Sentiment analysis <span style="background:#EBF3FC;color:#1D5FA6;padding:2px 8px;border-radius:100px;font-size:11px">AI powered</span></div>
          <div style="display:flex;align-items:center;gap:16px">
            ${buildSentimentDonut(negative, neutral, positive)}
            ${sentimentBars}
          </div>
        </div>
        <div class="card">
          <div class="card-title">Ticket types</div>
          <div class="donut-wrap">
            ${buildTypeDonut(tickets)}
            <div class="legend">
              <div class="legend-row"><div class="legend-dot" style="background:#1D5FA6"></div><span style="color:#888;font-size:11px">Bug reports (${tickets.filter(t=>t.type==="Bug").length})</span></div>
              <div class="legend-row"><div class="legend-dot" style="background:#E24B4A"></div><span style="color:#888;font-size:11px">Billing issues (${tickets.filter(t=>t.type==="Billing").length})</span></div>
              <div class="legend-row"><div class="legend-dot" style="background:#FAC775"></div><span style="color:#888;font-size:11px">Feature requests (${tickets.filter(t=>t.type==="Feature").length})</span></div>
              <div class="legend-row"><div class="legend-dot" style="background:#94a3b8"></div><span style="color:#888;font-size:11px">General (${tickets.filter(t=>t.type==="General").length})</span></div>
            </div>
          </div>
        </div>
      </div>
      <div class="two-col">
        <div class="card">
          <div class="card-title">Recent comments <span>${comments.length} total</span></div>
          ${recentComments}
        </div>
        <div class="card">
          <div class="card-title">Recent tickets <span>${tickets.length} total</span></div>
          ${recentTickets}
        </div>
      </div>`;
  } catch (e) {
    showError("Could not load dashboard. Make sure the backend is running at localhost:9000");
  }
}

// ─── Comments ─────────────────────────────────────────────────────────────────
async function renderComments() {
  showLoading("Loading comments...");
  try {
    const comments = await apiFetch("/comments/");

    let filtered = comments;
    if (commentTab === "pending")  filtered = comments.filter(c => c.status === "Pending");
    else if (commentTab === "reviewed") filtered = comments.filter(c => c.status === "Reviewed");
    else if (commentTab === "high")     filtered = comments.filter(c => c.priority === "High");
    else if (commentTab === "medium")   filtered = comments.filter(c => c.priority === "Medium");
    else if (commentTab === "low")      filtered = comments.filter(c => c.priority === "Low");

    const q = commentSearch.toLowerCase().trim();
    if (q) {
      filtered = filtered.filter(c =>
        c.text.toLowerCase().includes(q) ||
        c.author.toLowerCase().includes(q)
      );
    }

    const counts = {
      all:      comments.length,
      pending:  comments.filter(c => c.status === "Pending").length,
      reviewed: comments.filter(c => c.status === "Reviewed").length,
      high:     comments.filter(c => c.priority === "High").length,
      medium:   comments.filter(c => c.priority === "Medium").length,
      low:      comments.filter(c => c.priority === "Low").length,
    };

    function tabStyle(id) {
      return commentTab === id
        ? "background:#EBF3FC;color:#1D5FA6;font-weight:500"
        : "color:#888";
    }

    const rows = filtered.map(c => `
      <div class="comment-list-row">
        <div style="width:34px;height:34px;border-radius:50%;background:${avatarColor(c.author)};display:flex;align-items:center;justify-content:center;font-size:11px;font-weight:500;color:#fff;flex-shrink:0">
          ${initials(c.author)}
        </div>
        <div class="com-body">
          <div style="display:flex;align-items:center;gap:8px;margin-bottom:3px">
            <span style="font-size:12px;font-weight:500">${highlight(c.author, q)}</span>
            ${pBadge(c.priority)} ${sBadge(c.status)}
          </div>
          <div class="text">${highlight(c.text, q)}</div>
        </div>
        <button class="btn-sm" onclick="analyzeAndCreateTicket(${c.id}, \`${c.text.replace(/`/g,'\\`')}\`)">🤖 AI Ticket</button>
      </div>`).join("") || `<div class="empty-slide"><i class="ti ti-inbox" style="font-size:32px;opacity:.3"></i>${q ? `No results for "${q}"` : "No comments here"}</div>`;

    document.getElementById("content").innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;flex-wrap:wrap;gap:8px">
        <div style="display:flex;gap:4px;flex-wrap:wrap">
          <div onclick="setCommentTab('all')" style="padding:6px 12px;cursor:pointer;border-radius:6px;font-size:12px;${tabStyle('all')}">
            All <span style="background:#f3f4f6;border-radius:100px;padding:1px 6px;font-size:10px">${counts.all}</span>
          </div>
          <div onclick="setCommentTab('pending')" style="padding:6px 12px;cursor:pointer;border-radius:6px;font-size:12px;${tabStyle('pending')}">
            Pending <span style="background:#FAEEDA;color:#854F0B;border-radius:100px;padding:1px 6px;font-size:10px">${counts.pending}</span>
          </div>
          <div onclick="setCommentTab('reviewed')" style="padding:6px 12px;cursor:pointer;border-radius:6px;font-size:12px;${tabStyle('reviewed')}">
            Reviewed <span style="background:#f3f4f6;border-radius:100px;padding:1px 6px;font-size:10px">${counts.reviewed}</span>
          </div>
          <div style="width:1px;background:#e0e0e0;margin:0 4px"></div>
          <div onclick="setCommentTab('high')" style="padding:6px 12px;cursor:pointer;border-radius:6px;font-size:12px;${tabStyle('high')}">
            🔴 High <span style="background:#FCEBEB;color:#A32D2D;border-radius:100px;padding:1px 6px;font-size:10px">${counts.high}</span>
          </div>
          <div onclick="setCommentTab('medium')" style="padding:6px 12px;cursor:pointer;border-radius:6px;font-size:12px;${tabStyle('medium')}">
            🟡 Medium <span style="background:#FAEEDA;color:#854F0B;border-radius:100px;padding:1px 6px;font-size:10px">${counts.medium}</span>
          </div>
          <div onclick="setCommentTab('low')" style="padding:6px 12px;cursor:pointer;border-radius:6px;font-size:12px;${tabStyle('low')}">
            🟢 Low <span style="background:#EAF3DE;color:#3B6D11;border-radius:100px;padding:1px 6px;font-size:10px">${counts.low}</span>
          </div>
        </div>
        <button class="btn-primary" onclick="showAddComment()">+ Add comment</button>
      </div>

      <div style="position:relative;margin-bottom:12px">
        <i class="ti ti-search" style="position:absolute;left:10px;top:50%;transform:translateY(-50%);color:#aaa;font-size:14px;pointer-events:none"></i>
        <input
          id="comment-search-input"
          type="text"
          placeholder="Search by author or comment text..."
          value="${commentSearch.replace(/"/g,'&quot;')}"
          oninput="commentSearch=this.value;renderComments()"
          style="width:100%;padding:8px 12px 8px 32px;font-size:12px;border:0.5px solid #e0e0e0;border-radius:8px;box-sizing:border-box;outline:none;background:#fafafa"
          onfocus="this.style.borderColor='#1D5FA6';this.style.background='#fff'"
          onblur="this.style.borderColor='#e0e0e0';this.style.background='#fafafa'"
        >
        ${commentSearch ? `<button onclick="commentSearch='';renderComments()" style="position:absolute;right:10px;top:50%;transform:translateY(-50%);border:none;background:none;cursor:pointer;color:#aaa;font-size:16px;padding:0;line-height:1">×</button>` : ""}
      </div>

      ${q ? `<div style="font-size:11px;color:#888;margin-bottom:8px">Showing ${filtered.length} result${filtered.length!==1?"s":""} for "<strong>${q}</strong>"</div>` : ""}

      <div class="full-card">${rows}</div>`;

    if (commentSearch) {
      const inp = document.getElementById("comment-search-input");
      if (inp) { inp.focus(); inp.setSelectionRange(inp.value.length, inp.value.length); }
    }
  } catch (e) {
    showError("Could not load comments.");
  }
}

// ─── AI Analyze and redirect to ticket ───────────────────────────────────────
async function analyzeAndCreateTicket(commentId, text) {
  const btn = event.target;
  const originalText = btn.textContent;
  btn.textContent = "⏳ Analyzing...";
  btn.disabled = true;

  try {
    const aiResult = await apiFetch("/analyze/", {
      method: "POST",
      body: JSON.stringify({ comment_id: commentId, text }),
    });

    const tickets = await apiFetch("/tickets/");
    const newTicket = tickets.find(t => t.comment_id === commentId);

    if (newTicket) {
      navigate("detail", newTicket.id);
      document.getElementById("page-title").textContent = "Ticket details";
    } else {
      renderComments();
    }

  } catch (e) {
    btn.textContent = originalText;
    btn.disabled = false;
    showError("AI analysis failed: " + e.message);
  }
}

function showAddComment() {
  document.getElementById("content").insertAdjacentHTML("beforeend", `
    <div id="add-comment-modal" style="position:fixed;inset:0;background:rgba(0,0,0,.4);display:flex;align-items:center;justify-content:center;z-index:999">
      <div style="background:#fff;border-radius:12px;padding:24px;width:420px;max-width:90vw">
        <div style="font-size:15px;font-weight:500;margin-bottom:16px">Add new comment</div>
        <input id="cm-author" placeholder="Author name" style="width:100%;padding:8px 12px;font-size:13px;border:0.5px solid #e0e0e0;border-radius:6px;margin-bottom:10px;box-sizing:border-box">
        <textarea id="cm-text" placeholder="Comment text..." style="width:100%;height:100px;padding:8px 12px;font-size:13px;border:0.5px solid #e0e0e0;border-radius:6px;resize:none;margin-bottom:10px;box-sizing:border-box"></textarea>
        <div style="display:flex;justify-content:flex-end;gap:8px">
          <button class="btn-sm" onclick="document.getElementById('add-comment-modal').remove()">Cancel</button>
          <button class="btn-primary" onclick="submitComment()">Submit</button>
        </div>
      </div>
    </div>`);
}

async function submitComment() {
  const author = document.getElementById("cm-author").value.trim();
  const text   = document.getElementById("cm-text").value.trim();
  if (!author || !text) { alert("Please fill in both fields."); return; }
  try {
    await apiFetch("/comments/", {
      method: "POST",
      body: JSON.stringify({ author, text }),
    });
    document.getElementById("add-comment-modal").remove();
    renderComments();
  } catch (e) {
    alert("Failed to add comment: " + e.message);
  }
}

// ─── Tickets ──────────────────────────────────────────────────────────────────
async function renderTickets() {
  showLoading("Loading tickets...");
  try {
    const tickets = await apiFetch("/tickets/");

    let filtered = ticketTab === "all"      ? tickets
                 : ticketTab === "open"     ? tickets.filter(t => t.status === "Open")
                 : ticketTab === "high"     ? tickets.filter(t => t.priority === "High")
                 :                           tickets.filter(t => t.status === "Resolved");

    const q = ticketSearch.toLowerCase().trim();
    if (q) {
      filtered = filtered.filter(t =>
        t.title.toLowerCase().includes(q) ||
        (t.description || "").toLowerCase().includes(q) ||
        (t.type || "").toLowerCase().includes(q) ||
        `tk-${t.id}`.includes(q)
      );
    }

    const tabLabels = { all: "All", open: "Open", high: "High Priority", resolved: "Resolved" };
    const tabBtns = ["all","open","high","resolved"].map(tab => `
      <div onclick="setTicketTab('${tab}')" style="padding:6px 12px;cursor:pointer;border-radius:6px;font-size:12px;${ticketTab===tab?"background:#EBF3FC;color:#1D5FA6;font-weight:500":"color:#888"}">
        ${tabLabels[tab]}
      </div>`).join("");

    const rows = filtered.map(t => `
      <div class="ticket-row" onclick="goDetail(${t.id})">
        <span style="font-size:11px;color:#888;min-width:52px">TK-${t.id}</span>
        <span class="ticket-title">${highlight(t.title, q)}</span>
        ${pBadge(t.priority)} ${sBadge(t.status)}
        <span class="ticket-meta" style="min-width:70px">${formatDate(t.created_at)}</span>
      </div>`).join("") || `<div class="empty-slide"><i class="ti ti-ticket" style="font-size:32px;opacity:.3"></i>${q ? `No results for "${q}"` : "No tickets yet!"}</div>`;

    document.getElementById("content").innerHTML = `
      <div style="margin-bottom:10px;display:flex;align-items:center;justify-content:space-between">
        <div style="display:flex;gap:4px">${tabBtns}</div>
        <button class="btn-primary" onclick="navigate('comments')">+ From comment</button>
      </div>

      <div style="position:relative;margin-bottom:12px">
        <i class="ti ti-search" style="position:absolute;left:10px;top:50%;transform:translateY(-50%);color:#aaa;font-size:14px;pointer-events:none"></i>
        <input
          id="ticket-search-input"
          type="text"
          placeholder="Search by title, type or ticket ID..."
          value="${ticketSearch.replace(/"/g,'&quot;')}"
          oninput="ticketSearch=this.value;renderTickets()"
          style="width:100%;padding:8px 12px 8px 32px;font-size:12px;border:0.5px solid #e0e0e0;border-radius:8px;box-sizing:border-box;outline:none;background:#fafafa"
          onfocus="this.style.borderColor='#1D5FA6';this.style.background='#fff'"
          onblur="this.style.borderColor='#e0e0e0';this.style.background='#fafafa'"
        >
        ${ticketSearch ? `<button onclick="ticketSearch='';renderTickets()" style="position:absolute;right:10px;top:50%;transform:translateY(-50%);border:none;background:none;cursor:pointer;color:#aaa;font-size:16px;padding:0;line-height:1">×</button>` : ""}
      </div>

      ${q ? `<div style="font-size:11px;color:#888;margin-bottom:8px">Showing ${filtered.length} result${filtered.length!==1?"s":""} for "<strong>${q}</strong>"</div>` : ""}

      <div class="full-card">
        <div style="padding:10px 16px;border-bottom:0.5px solid #e0e0e0">
          <span style="font-size:12px;color:#888">${filtered.length} ticket${filtered.length!==1?"s":""}</span>
        </div>
        ${rows}
      </div>`;

    if (ticketSearch) {
      const inp = document.getElementById("ticket-search-input");
      if (inp) { inp.focus(); inp.setSelectionRange(inp.value.length, inp.value.length); }
    }
  } catch (e) {
    showError("Could not load tickets.");
  }
}

// ─── Ticket Detail ────────────────────────────────────────────────────────────
async function renderDetail(tid) {
  showLoading("Loading ticket...");
  try {
    const [t, logs] = await Promise.all([
      apiFetch(`/tickets/${tid}`),
      apiFetch(`/tickets/${tid}/activity`),
    ]);

    const sentimentEmoji = t.sentiment === "Negative" ? "😡" : t.sentiment === "Positive" ? "😊" : "😐";
    const sentimentColor = t.sentiment === "Negative" ? "#A32D2D" : t.sentiment === "Positive" ? "#3B6D11" : "#666";

    const logRows = logs.map(l => `
      <div class="activity-item">
        <div style="flex:1">${l.action}</div>
        <div class="activity-time">${formatDate(l.created_at)}</div>
      </div>`).join("") || "<div style='font-size:12px;color:#888'>No activity yet</div>";

    const suggestedReplySection = t.suggested_reply ? `
      <div class="card" style="margin-bottom:14px;border-left:3px solid #3B6D11">
        <div class="card-title">💬 AI Suggested Reply</div>
        <div style="font-size:13px;color:#333;line-height:1.6;background:#f9fafb;border-radius:8px;padding:12px">${t.suggested_reply}</div>
        <button class="btn-sm" style="margin-top:10px" onclick="navigator.clipboard.writeText(\`${t.suggested_reply.replace(/`/g,'\\`')}\`).then(()=>alert('Copied!'))">📋 Copy reply</button>
      </div>` : "";

    document.getElementById("content").innerHTML = `
      <div style="display:flex;align-items:center;gap:8px;margin-bottom:16px">
        <button class="icon-btn" onclick="navigate('tickets')"><i class="ti ti-arrow-left" style="font-size:16px"></i></button>
        <span style="font-size:13px;color:#888">TK-${t.id}</span>
        <i class="ti ti-chevron-right" style="font-size:13px;color:#888"></i>
        <span style="font-size:13px;font-weight:500">${t.title}</span>
      </div>
      <div class="detail-grid">
        <div>
          <div class="card" style="margin-bottom:14px">
            <div class="card-title">Ticket details</div>
            <div style="display:flex;flex-wrap:wrap;gap:6px;margin-bottom:14px">
              ${pBadge(t.priority)} ${sBadge(t.status)} <span class="badge badge-gray">${t.type}</span>
            </div>
            <div class="detail-section">
              <div class="detail-label">Description</div>
              <div class="detail-val">${t.description || "No description"}</div>
            </div>
            <div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:14px">
              <div><div class="detail-label">Created</div><div class="detail-val">${formatDate(t.created_at)}</div></div>
              <div><div class="detail-label">Confidence</div><div class="detail-val">${t.confidence ? (t.confidence*100).toFixed(0)+"%" : "—"}</div></div>
            </div>
          </div>

          ${t.tags || t.sentiment ? `
          <div class="card" style="margin-bottom:14px;border-left:3px solid #1D5FA6">
            <div class="card-title">🤖 AI Analysis Results</div>
            <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:10px;margin-bottom:14px">
              <div style="background:#f3f4f6;border-radius:8px;padding:12px;text-align:center">
                <div class="detail-label">Type</div>
                <div style="font-size:14px;font-weight:600;margin-top:4px">${t.type}</div>
              </div>
              <div style="background:#f3f4f6;border-radius:8px;padding:12px;text-align:center">
                <div class="detail-label">Sentiment</div>
                <div style="font-size:14px;font-weight:600;color:${sentimentColor};margin-top:4px">${sentimentEmoji} ${t.sentiment || "—"}</div>
              </div>
              <div style="background:#f3f4f6;border-radius:8px;padding:12px;text-align:center">
                <div class="detail-label">Confidence</div>
                <div style="font-size:14px;font-weight:600;color:#1D5FA6;margin-top:4px">${t.confidence ? (t.confidence*100).toFixed(0)+"%" : "—"}</div>
              </div>
            </div>
            ${t.confidence ? `
            <div class="detail-label" style="margin-bottom:6px">AI Confidence Score</div>
            <div style="height:10px;background:#f3f4f6;border-radius:100px;overflow:hidden;margin-bottom:14px">
              <div style="height:100%;width:${(t.confidence*100).toFixed(0)}%;background:#1D5FA6;border-radius:100px"></div>
            </div>` : ""}
            ${t.tags ? `
            <div class="detail-label">Suggested Tags</div>
            <div class="tag-row">
              ${t.tags.split(",").map(tag => `<span class="badge badge-purple">${tag.trim()}</span>`).join("")}
            </div>` : ""}
          </div>` : ""}

          ${suggestedReplySection}

          <div class="card">
            <div class="card-title">Update status</div>
            <div style="display:flex;gap:8px;flex-wrap:wrap">
              ${["Open","In Progress","Resolved","Closed"].map(s => `
                <button class="btn-sm" style="${t.status===s?"background:#EBF3FC;border-color:#1D5FA6;":""}" onclick="updateTicketStatus(${t.id},'${s}')">
                  ${s}
                </button>`).join("")}
            </div>
          </div>
        </div>
        <div>
          <div class="card">
            <div class="card-title">Activity log</div>
            ${logRows}
          </div>
        </div>
      </div>`;
  } catch (e) {
    showError("Could not load ticket details.");
  }
}

async function updateTicketStatus(tid, status) {
  try {
    await apiFetch(`/tickets/${tid}`, {
      method: "PATCH",
      body: JSON.stringify({ status }),
    });
    renderDetail(tid);
  } catch (e) {
    alert("Failed to update: " + e.message);
  }
}

// ─── Settings ─────────────────────────────────────────────────────────────────
async function renderSettings() {
  showLoading("Loading settings...");
  try {
    const s = await apiFetch("/settings/");
    document.getElementById("content").innerHTML = `
      <div style="max-width:560px">
        <div class="card" style="margin-bottom:16px">
          <div class="card-title">AI configuration</div>
          <div class="settings-row">
            <div><div class="settings-label">AI model</div><div class="settings-desc">Language model for comment analysis</div></div>
            <select class="select-inp" id="s-model">
              ${["openai/gpt-oss-20b","gpt-4o","claude-sonnet","local"].map(m =>
                `<option value="${m}"${s.ai_model===m?" selected":""}>${m}</option>`).join("")}
            </select>
          </div>
          <div class="settings-row">
            <div><div class="settings-label">Confidence threshold</div><div class="settings-desc">Auto-create tickets above this score</div></div>
            <div class="slider-wrap">
              <input type="range" min="50" max="99" step="1" value="${Math.round(s.confidence_threshold*100)}" id="s-conf"
                     oninput="document.getElementById('conf-val').textContent=this.value+'%'">
              <span class="slider-val" id="conf-val">${Math.round(s.confidence_threshold*100)}%</span>
            </div>
          </div>
        </div>
        <div class="card" style="margin-bottom:16px">
          <div class="card-title">Automation</div>
          <div class="settings-row">
            <div><div class="settings-label">Auto assign rules</div><div class="settings-desc">Automatically assign tickets to agents</div></div>
            <div class="toggle${s.auto_assign?" on":""}" id="t-auto" onclick="this.classList.toggle('on')"></div>
          </div>
          <div class="settings-row">
            <div><div class="settings-label">Notifications</div><div class="settings-desc">In-app alerts for high-priority tickets</div></div>
            <div class="toggle${s.notifications?" on":""}" id="t-notif" onclick="this.classList.toggle('on')"></div>
          </div>
          <div class="settings-row">
            <div><div class="settings-label">Email alerts</div><div class="settings-desc">Email agents for unassigned tickets</div></div>
            <div class="toggle${s.email_alerts?" on":""}" id="t-email" onclick="this.classList.toggle('on')"></div>
          </div>
        </div>
        <div style="display:flex;justify-content:flex-end;gap:10px">
          <button class="btn-sm" onclick="renderSettings()">Reset</button>
          <button class="btn-primary" onclick="saveSettings()">Save settings</button>
        </div>
      </div>`;
  } catch (e) {
    showError("Could not load settings.");
  }
}

async function saveSettings() {
  try {
    const newThreshold = parseInt(document.getElementById("s-conf").value) / 100;
    await apiFetch("/settings/", {
      method: "PATCH",
      body: JSON.stringify({
        ai_model:             document.getElementById("s-model").value,
        confidence_threshold: newThreshold,
        auto_assign:          document.getElementById("t-auto").classList.contains("on"),
        notifications:        document.getElementById("t-notif").classList.contains("on"),
        email_alerts:         document.getElementById("t-email").classList.contains("on"),
      }),
    });
    // Keep in-memory threshold in sync
    confidenceThreshold = newThreshold;
    alert("Settings saved successfully!");
  } catch (e) {
    alert("Failed to save: " + e.message);
  }
}

// ─── Navigation ───────────────────────────────────────────────────────────────
function navigate(page, extra) {
  active = page;
  if (page === "comments") commentSearch = "";
  if (page === "tickets")  ticketSearch  = "";
  document.getElementById("page-title").textContent = pages.find(p => p.id === page)?.label || page;
  document.querySelectorAll(".nav-item[data-page]").forEach(el => {
    el.classList.toggle("active", el.dataset.page === page);
  });
  if      (page === "dashboard") renderDashboard();
  else if (page === "comments")  renderComments();
  else if (page === "tickets")   renderTickets();
  else if (page === "settings")  renderSettings();
  else if (page === "detail") {
    renderDetail(extra);
    document.getElementById("page-title").textContent = "Ticket details";
  }
}

function setCommentTab(t) { commentTab = t; renderComments(); }
function setTicketTab(t)  { ticketTab  = t; renderTickets();  }
function goDetail(tid)    { navigate("detail", tid); }

// ─── Bootstrap ────────────────────────────────────────────────────────────────
const navEl = document.getElementById("nav");
pages.forEach(p => {
  const el = document.createElement("div");
  el.className = "nav-item" + (p.id === active ? " active" : "");
  el.dataset.page = p.id;
  el.innerHTML = `<i class="ti ${p.icon}" aria-hidden="true"></i> ${p.label}`;
  el.onclick = () => navigate(p.id);
  navEl.appendChild(el);
});

// Load confidence threshold from settings on boot, then render dashboard
(async () => {
  try {
    const s = await apiFetch("/settings/");
    if (s && s.confidence_threshold) {
      confidenceThreshold = s.confidence_threshold;
    }
  } catch (_) { /* use default 0.72 */ }
  navigate("dashboard");
})();