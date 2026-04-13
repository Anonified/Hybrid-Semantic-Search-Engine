

const API = '';  

let filtersVisible = false;
let searchTimeout  = null;
let indexingPoller = null;

//keyboard shortcuts
document.addEventListener('keydown', (e) => {
  if ((e.metaKey || e.ctrlKey) && e.key === 'k') {
    e.preventDefault();
    document.getElementById('searchInput').focus();
  }
  if (e.key === 'Escape') {
    closeIndexModal();
    closePreviewModalDirect();
    closeClearModalDirect();
  }
  if (e.key === 'Enter' && document.activeElement === document.getElementById('searchInput')) {
    performSearch();
  }
});


function setQuery(q) {
  document.getElementById('searchInput').value = q;
  document.getElementById('searchInput').focus();
  performSearch();
}

function toggleFilters() {
  filtersVisible = !filtersVisible;
  const toggle = document.getElementById('filterToggle');
  const chips  = document.getElementById('filterChips');
  toggle.classList.toggle('active', filtersVisible);
  if (filtersVisible) {
    chips.classList.add('show');
    chips.style.display = 'flex';
  } else {
    chips.style.display = '';
    chips.classList.remove('show');
  }
}

// search
async function performSearch() {
  const query = document.getElementById('searchInput').value.trim();
  if (!query) return;

  setLoading(true);
  hideAll();

  const payload = {
    query,
    top_k: 10,
    filters: {
      extension: document.getElementById('extFilter').value || null,
      dir_scope: document.getElementById('dirScope').value.trim() || null,
      date_from: document.getElementById('dateFrom').value || null,
      date_to:   document.getElementById('dateTo').value || null,
    }
  };

  try {
    const res  = await fetch(`${API}/api/search`, {
      method:  'POST',
      headers: { 'Content-Type': 'application/json' },
      body:    JSON.stringify(payload),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    renderResults(data);
  } catch (err) {
    showToast(`❌ Search failed: ${err.message}`);
  } finally {
    setLoading(false);
  }
}

// res
function renderResults(data) {
  const section  = document.getElementById('resultsSection');
  const grid     = document.getElementById('resultsGrid');
  const meta     = document.getElementById('resultsMeta');
  const expanded = document.getElementById('expandedBadge');
  const empty    = document.getElementById('emptyState');

  grid.innerHTML = '';

  if (!data.results || data.results.length === 0) {
    empty.classList.remove('hidden');
    return;
  }


  const rawScores = data.results.map(r => r.score);
  const maxScore  = Math.max(...rawScores);
  const minScore  = Math.min(...rawScores);
  const range     = maxScore - minScore || 1;
  data.results = data.results.map(r => ({
    ...r,
    score: (r.score - minScore) / range,   
  }));

  section.classList.remove('hidden');
  meta.innerHTML = `Found <strong>${data.total}</strong> results in <strong>${data.elapsed_ms}ms</strong>`;

  if (data.expanded_query !== data.query) {
    expanded.textContent = `🧠 Expanded: ${data.expanded_query}`;
    expanded.classList.remove('hidden');
  } else {
    expanded.classList.add('hidden');
  }

  data.results.forEach((r, i) => {
    const card = buildCard(r, i);
    grid.appendChild(card);
  });


  grid.onclick = (e) => {
    const btn = e.target.closest('button[data-action]');
    if (!btn) return;
    const action = btn.dataset.action;
    const path   = btn.closest('.result-card').dataset.path;
    const name   = btn.closest('.result-card').dataset.name;
    if (action === 'preview') previewFile(path, name);
    if (action === 'open')    openFile(path);
  };
}

function buildCard(r, idx) {
  const card       = document.createElement('div');
  card.className   = 'result-card';
  card.style.animationDelay = `${idx * 0.05}s`;

  card.dataset.path = r.file_path;
  card.dataset.name = r.file_name;

  const icon  = fileIcon(r.extension);
  const color = fileColor(r.extension);
  const date  = r.mtime ? new Date(r.mtime * 1000).toLocaleDateString() : '-';
  const size  = humanSize(r.size_bytes);
  const pct   = Math.round(Math.min(1, Math.max(0, r.score)) * 100);

  card.innerHTML = `
    <div class="card-header">
      <div class="file-icon" style="background:${color}22;font-size:1.4rem;">${icon}</div>
      <div class="card-info">
        <div class="file-name" title="${escHtml(r.file_name)}">${escHtml(r.file_name)}</div>
        <div class="file-path" title="${escHtml(r.file_path)}">${escHtml(r.file_path)}</div>
      </div>
      <div class="score-badge">
        <div class="score-bar" title="Relevance ${pct}%">
          <div class="score-fill" style="width:${pct}%;background:linear-gradient(90deg,${color},var(--blue))"></div>
        </div>
        <span class="score-num">${pct}%</span>
      </div>
    </div>

    <div class="snippet">${r.snippet || '<em style="color:var(--text-3)">No preview available</em>'}</div>

    <div class="card-footer">
      <div class="card-meta">
        <span class="meta-tag" style="background:${color}18;color:${color}">${r.extension || 'file'}</span>
        <span class="meta-tag" style="background:rgba(255,255,255,0.04);color:var(--text-3)">${size}</span>
        <span class="meta-tag" style="background:rgba(255,255,255,0.04);color:var(--text-3)">📅 ${date}</span>
      </div>
      <div class="card-actions">
        <button class="btn-card" data-action="preview">👁 Preview</button>
        <button class="btn-card primary" data-action="open">↗ Copy Path</button>
      </div>
    </div>
  `;

  return card;
}

// preview
async function previewFile(path, name) {
  document.getElementById('previewTitle').textContent = name;
  document.getElementById('previewText').textContent = 'Loading…';
  document.getElementById('previewModal').classList.remove('hidden');

  try {
    const res = await fetch(`${API}/api/search/preview?path=${encodeURIComponent(path)}&max_chars=3000`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    document.getElementById('previewText').textContent = data.preview || '(empty file)';
  } catch (err) {
    document.getElementById('previewText').textContent = `Could not load preview: ${err.message}`;
  }
}

function openFile(path) {
  navigator.clipboard?.writeText(path).then(() => {
    showToast('📋 Path copied to clipboard!');
  }).catch(() => {
    showToast(`📂 ${path}`, 5000);
  });
}

function closePreviewModal(e) {
  if (e.target === document.getElementById('previewModal')) closePreviewModalDirect();
}
function closePreviewModalDirect() {
  document.getElementById('previewModal').classList.add('hidden');
}

function openIndexModal() {
  document.getElementById('indexModal').classList.remove('hidden');
}
function closeModal(e) {
  if (e.target === document.getElementById('indexModal')) closeIndexModal();
}
function closeIndexModal() {
  document.getElementById('indexModal').classList.add('hidden');
  stopPolling();
}

async function startIndexing() {
  const dir   = document.getElementById('indexPath').value.trim();
  const force = document.getElementById('forceReindex').checked;

  if (!dir) { showToast('⚠️ Enter a directory path'); return; }

  const btn = document.getElementById('startIndexBtn');
  btn.disabled = true;
  btn.textContent = 'Starting…';

  try {
    const res = await fetch(`${API}/api/index`, {
      method:  'POST',
      headers: { 'Content-Type': 'application/json' },
      body:    JSON.stringify({ directory: dir, force_reindex: force }),
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || `HTTP ${res.status}`);
    }

    document.getElementById('progressWrap').classList.remove('hidden');
    startPolling();
  } catch (err) {
    showToast(`❌ ${err.message}`);
    btn.disabled = false;
    btn.textContent = '▶ Start Indexing';
  }
}

function startPolling() {
  stopPolling();
  indexingPoller = setInterval(pollStatus, 1000);
}
function stopPolling() {
  if (indexingPoller) { clearInterval(indexingPoller); indexingPoller = null; }
}

async function pollStatus() {
  try {
    const res  = await fetch(`${API}/api/status`);
    const data = await res.json();

    const { progress, indexing, last_error } = data;
    const { indexed, total, current_file }   = progress;

    const pct = total > 0 ? Math.round((indexed / total) * 100) : 0;
    document.getElementById('progressFill').style.width = `${pct}%`;
    document.getElementById('progressLabel').textContent =
      indexing ? `Indexing… ${pct}%` : '✅ Indexing complete!';
    document.getElementById('progressStats').textContent =
      `${indexed} / ${total} files${current_file ? ` · ${current_file}` : ''}`;

    if (last_error) {
      document.getElementById('progressLabel').textContent = `❌ Error: ${last_error}`;
    }

    if (!indexing) {
      stopPolling();
      const btn = document.getElementById('startIndexBtn');
      btn.disabled = false;
      btn.innerHTML = `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polygon points="5 3 19 12 5 21 5 3"/></svg> Start Indexing`;
      showToast(`✅ Indexed ${indexed} files`);
    }
  } catch { /* ignore */ }
}


async function loadStatus() {
  try {
    const res  = await fetch(`${API}/api/status`);
    const data = await res.json();

    const panel = document.getElementById('statsPanel');
    const grid  = document.getElementById('statsGrid');
    panel.classList.remove('hidden');

    grid.innerHTML = `
      <div class="stat-card">
        <div class="stat-value">${data.total_files ?? 0}</div>
        <div class="stat-label">Files Indexed</div>
      </div>
      <div class="stat-card">
        <div class="stat-value">${data.total_chunks ?? 0}</div>
        <div class="stat-label">Text Chunks</div>
      </div>
      <div class="stat-card">
        <div class="stat-value">${data.vector_count ?? 0}</div>
        <div class="stat-label">Vector Embeddings</div>
      </div>
      <div class="stat-card">
        <div class="stat-value" style="font-size:1.2rem">${data.indexing ? '🔄 Running' : '✅ Idle'}</div>
        <div class="stat-label">Index Status</div>
      </div>
    `;
  } catch (err) {
    showToast(`❌ Could not load status: ${err.message}`);
  }
}


function setLoading(loading) {
  const btn  = document.getElementById('searchButton');
  const text = btn.querySelector('.btn-text');
  const spin = document.getElementById('btnLoader');
  text.classList.toggle('hidden', loading);
  spin.classList.toggle('hidden', !loading);
  btn.disabled = loading;
}

function hideAll() {
  ['resultsSection', 'emptyState', 'statsPanel'].forEach(id => {
    document.getElementById(id).classList.add('hidden');
  });
}

function showToast(msg, duration = 3000) {
  const t = document.getElementById('toast');
  t.textContent = msg;
  t.classList.remove('hidden');
  setTimeout(() => t.classList.add('hidden'), duration);
}

function humanSize(bytes) {
  if (!bytes) return '0 B';
  const units = ['B','KB','MB','GB'];
  let i = 0;
  while (bytes >= 1024 && i < units.length - 1) { bytes /= 1024; i++; }
  return `${bytes.toFixed(1)} ${units[i]}`;
}

function escHtml(str) {
  return String(str)
    .replace(/&/g,'&amp;').replace(/</g,'&lt;')
    .replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}

function fileIcon(ext) {
  const map = {
    '.pdf':'📄', '.docx':'📝', '.doc':'📝', '.pptx':'📊', '.xlsx':'📈',
    '.xls':'📈', '.txt':'📃', '.md':'📋', '.csv':'📊', '.py':'🐍',
    '.js':'🟨', '.ts':'🔷', '.java':'☕', '.cpp':'⚙️', '.c':'⚙️',
    '.html':'🌐', '.css':'🎨', '.json':'📦', '.yaml':'⚙️', '.sql':'🗄️',
    '.png':'🖼️', '.jpg':'🖼️', '.jpeg':'🖼️', '.go':'🐹', '.rs':'🦀',
    '.sh':'💻', '.bat':'💻', '.rb':'💎', '.php':'🐘',
  };
  return map[ext?.toLowerCase()] || '📄';
}

function fileColor(ext) {
  const map = {
    '.pdf':'#f87171', '.docx':'#60a5fa', '.doc':'#60a5fa',
    '.pptx':'#fb923c', '.xlsx':'#34d399', '.xls':'#34d399',
    '.txt':'#94a3b8', '.md':'#c084fc', '.csv':'#34d399',
    '.py':'#facc15', '.js':'#facc15', '.ts':'#38bdf8',
    '.html':'#fb923c', '.css':'#818cf8', '.json':'#94a3b8',
    '.png':'#f472b6', '.jpg':'#f472b6', '.jpeg':'#f472b6',
  };
  return map[ext?.toLowerCase()] || '#a78bfa';
}

// ── Clear Index ────────────────────────────────────────────────
function openClearModal() {
  document.getElementById('clearModal').classList.remove('hidden');
}
function closeClearModal(e) {
  if (e.target === document.getElementById('clearModal')) closeClearModalDirect();
}
function closeClearModalDirect() {
  document.getElementById('clearModal').classList.add('hidden');
}

async function confirmClearIndex() {
  const btn = document.getElementById('confirmClearBtn');
  btn.disabled = true;
  btn.textContent = 'Clearing…';

  try {
    const res = await fetch(`${API}/api/index/all`, { method: 'DELETE' });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || `HTTP ${res.status}`);
    }
    closeClearModalDirect();
    hideAll();
    showToast('🗑️ Index cleared — ready for a fresh start!', 4000);
  } catch (err) {
    showToast(`❌ Clear failed: ${err.message}`);
  } finally {
    btn.disabled = false;
    btn.innerHTML = `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/></svg> Yes, Clear Everything`;
  }
}
