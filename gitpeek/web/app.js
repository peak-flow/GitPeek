/* ============================================================
   gitpeek — Frontend SPA (vanilla JS, no framework)
   Communicates with Go backend via /api/* endpoints
   ============================================================ */

// --- State ---
let currentMode = 'uncommitted';
let currentRef = '';
let currentFiles = [];
let activeFileIdx = -1;

// --- DOM References ---
const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => document.querySelectorAll(sel);

const repoNameEl = $('#repo-name');
const branchBadgeEl = $('#branch-badge');
const modeBtnGroupEl = $('#mode-btn-group');
const branchSelectEl = $('#branch-select');
const refInputEl = $('#ref-input');
const refDrawerEl = $('#ref-drawer');
const drawerLabelEl = $('#drawer-label');
const refreshBtnEl = $('#refresh-btn');
const summaryEl = $('#summary');
const fileListEl = $('#file-list');
const diffContentEl = $('#diff-content');
const layoutEl = $('#layout');
const modes = ['staged', 'uncommitted', 'branch', 'commit'];

// --- Initialization ---
document.addEventListener('DOMContentLoaded', async () => {
  await fetchStatus();
  await fetchDiff('uncommitted', '');
  setupEventListeners();
  setupKeyboardShortcuts();
});

// --- API Fetchers ---

/**
 * Fetch repository status and update the top bar.
 */
async function fetchStatus() {
  try {
    const res = await fetch('/api/status');
    if (!res.ok) throw new Error(`Status ${res.status}`);
    const data = await res.json();
    repoNameEl.textContent = data.repoName || 'repo';
    branchBadgeEl.textContent = data.currentBranch || 'detached';
    document.title = `gitpeek \u2014 ${data.repoName}`;
  } catch (err) {
    console.error('Failed to fetch status:', err);
    repoNameEl.textContent = 'error';
    branchBadgeEl.textContent = '?';
  }
}

/**
 * Fetch branch list and populate the branch select dropdown.
 */
async function fetchBranches() {
  try {
    const res = await fetch('/api/branches');
    if (!res.ok) throw new Error(`Branches ${res.status}`);
    const branches = await res.json();

    // Clear existing options except the placeholder
    branchSelectEl.innerHTML = '<option value="">Select branch...</option>';
    branches.forEach((b) => {
      const opt = document.createElement('option');
      opt.value = b.name;
      opt.textContent = b.name + (b.current ? ' (current)' : '');
      branchSelectEl.appendChild(opt);
    });
  } catch (err) {
    console.error('Failed to fetch branches:', err);
  }
}

/**
 * Fetch diff data and render it.
 * @param {string} mode - One of: staged, uncommitted, branch, commit
 * @param {string} ref  - Branch name or commit SHA (for branch/commit modes)
 */
async function fetchDiff(mode, ref) {
  currentMode = mode;
  currentRef = ref;
  activeFileIdx = -1;

  // Show loading state
  refreshBtnEl.classList.add('loading');
  diffContentEl.innerHTML = '<div class="empty-state">Loading...</div>';
  fileListEl.innerHTML = '';
  summaryEl.innerHTML = '';

  try {
    let url = `/api/diff?mode=${encodeURIComponent(mode)}`;
    if (ref) {
      url += `&ref=${encodeURIComponent(ref)}`;
    }

    const res = await fetch(url);
    if (!res.ok) {
      const errData = await res.json().catch(() => ({}));
      throw new Error(errData.error || `HTTP ${res.status}`);
    }

    const data = await res.json();
    currentFiles = data.files || [];

    renderDiff(data);
    renderFileSidebar(currentFiles);
    renderSummary(data);
  } catch (err) {
    console.error('Failed to fetch diff:', err);
    diffContentEl.innerHTML = `<div class="error-state">Error: ${escapeHtml(err.message)}</div>`;
    fileListEl.innerHTML = '';
    summaryEl.innerHTML = '';
  } finally {
    refreshBtnEl.classList.remove('loading');
  }
}

// --- Renderers ---

/**
 * Render the summary badge in the top bar.
 */
function renderSummary(data) {
  const fileCount = (data.files || []).length;
  const additions = data.totalAdditions || 0;
  const deletions = data.totalDeletions || 0;

  if (fileCount === 0) {
    summaryEl.innerHTML = '<span style="color: var(--text-muted)">No changes</span>';
    return;
  }

  summaryEl.innerHTML =
    `${fileCount} file${fileCount !== 1 ? 's' : ''} ` +
    `<span class="additions">+${additions}</span> ` +
    `<span class="deletions">\u2212${deletions}</span>`;
}

/**
 * Render the full diff content for all files.
 * @param {object} data - DiffResult from the API
 */
function renderDiff(data) {
  const files = data.files || [];

  if (files.length === 0) {
    diffContentEl.innerHTML =
      '<div class="empty-state">No changes to display</div>';
    return;
  }

  const fragment = document.createDocumentFragment();

  files.forEach((file, idx) => {
    const section = document.createElement('div');
    section.className = 'file-section';
    section.dataset.fileIdx = idx;
    section.id = `file-${idx}`;

    // File header
    const header = document.createElement('div');
    header.className = 'file-header';
    header.innerHTML = `
      <span class="file-status ${statusClass(file.status)}">${statusLetter(file.status)}</span>
      <span class="file-header-path" title="${escapeHtml(file.path)}">${escapeHtml(file.path)}</span>
      <span class="file-header-stats">
        <span class="stat-add">+${file.additions}</span>
        <span class="stat-del">\u2212${file.deletions}</span>
      </span>
    `;
    section.appendChild(header);

    // Binary file notice
    if (file.isBinary) {
      const notice = document.createElement('div');
      notice.className = 'binary-notice';
      notice.textContent = 'Binary file — diff not available';
      section.appendChild(notice);
      fragment.appendChild(section);
      return;
    }

    // Hunks
    const hunks = file.hunks || [];
    hunks.forEach((hunk, hunkIdx) => {
      const hunkDiv = document.createElement('div');
      hunkDiv.className = 'hunk';
      hunkDiv.dataset.hunkIdx = hunkIdx;

      // Hunk header
      const hunkHeader = document.createElement('div');
      hunkHeader.className = 'hunk-header';
      hunkHeader.textContent = hunk.header;
      hunkDiv.appendChild(hunkHeader);

      // Diff table
      const table = document.createElement('table');
      table.className = 'diff-table';
      const tbody = document.createElement('tbody');

      const lines = hunk.lines || [];
      lines.forEach((line) => {
        const tr = document.createElement('tr');
        tr.className = `diff-line line-${line.type}`;

        // Old line number
        const tdOld = document.createElement('td');
        tdOld.className = 'line-no line-no-old';
        tdOld.textContent = line.oldNo != null ? line.oldNo : '';
        tr.appendChild(tdOld);

        // New line number
        const tdNew = document.createElement('td');
        tdNew.className = 'line-no line-no-new';
        tdNew.textContent = line.newNo != null ? line.newNo : '';
        tr.appendChild(tdNew);

        // Content
        const tdContent = document.createElement('td');
        tdContent.className = 'line-content';

        const prefix = document.createElement('span');
        prefix.className = 'line-content-prefix';
        prefix.textContent = linePrefix(line.type);
        tdContent.appendChild(prefix);

        const text = document.createTextNode(line.content || '');
        tdContent.appendChild(text);

        tr.appendChild(tdContent);
        tbody.appendChild(tr);
      });

      table.appendChild(tbody);
      hunkDiv.appendChild(table);
      section.appendChild(hunkDiv);
    });

    fragment.appendChild(section);
  });

  diffContentEl.innerHTML = '';
  diffContentEl.appendChild(fragment);
}

/**
 * Render the file list in the sidebar.
 * @param {Array} files - Array of FileDiff objects
 */
function renderFileSidebar(files) {
  fileListEl.innerHTML = '';

  if (files.length === 0) {
    fileListEl.innerHTML =
      '<div style="padding: 16px; color: var(--text-muted); font-size: 13px;">No files changed</div>';
    return;
  }

  const fragment = document.createDocumentFragment();

  // "All files" item (hidden by default, shown when a file is selected)
  const allItem = document.createElement('div');
  allItem.className = 'file-item file-item-all hidden';
  allItem.innerHTML = `
    <span class="all-files-icon">&larr;</span>
    <span class="file-info"><span class="file-name">All files</span></span>
  `;
  allItem.addEventListener('click', () => showAllFiles());
  fragment.appendChild(allItem);

  files.forEach((file, idx) => {
    const item = document.createElement('div');
    item.className = 'file-item';
    item.dataset.idx = idx;

    const parts = splitPath(file.path);

    item.innerHTML = `
      <span class="file-status ${statusClass(file.status)}">${statusLetter(file.status)}</span>
      <span class="file-info">
        <span class="file-name">${escapeHtml(parts.name)}</span>
        ${parts.dir ? `<span class="file-dir" title="${escapeHtml(file.path)}">${escapeHtml(parts.dir)}</span>` : ''}
      </span>
      <span class="file-stats">
        <span class="stat-add">+${file.additions}</span>
        <span class="stat-del">\u2212${file.deletions}</span>
      </span>
    `;

    item.addEventListener('click', () => scrollToFile(idx));
    fragment.appendChild(item);
  });

  fileListEl.appendChild(fragment);
}

// --- Event Listeners ---

function setupEventListeners() {
  // Mode button group
  modeBtnGroupEl.addEventListener('click', (e) => {
    const btn = e.target.closest('.mode-btn');
    if (!btn) return;
    activateMode(btn.dataset.mode);
  });

  // Branch select
  branchSelectEl.addEventListener('change', (e) => {
    const branch = e.target.value;
    if (branch) {
      fetchDiff('branch', branch);
    }
  });

  // Ref input (commit SHA)
  refInputEl.addEventListener('keydown', (e) => {
    if (e.key === 'Enter') {
      const ref = refInputEl.value.trim();
      if (ref) {
        fetchDiff('commit', ref);
      }
    }
  });

  // Refresh button
  refreshBtnEl.addEventListener('click', () => {
    refreshCurrent();
  });
}

/**
 * Activate a mode: update button group, open/close drawer, fetch diff.
 */
function activateMode(mode) {
  // Update active button
  modeBtnGroupEl.querySelectorAll('.mode-btn').forEach((btn) => {
    btn.classList.toggle('active', btn.dataset.mode === mode);
  });

  // Drawer logic
  if (mode === 'branch') {
    drawerLabelEl.textContent = 'Compare against:';
    branchSelectEl.style.display = 'block';
    refInputEl.style.display = 'none';
    refDrawerEl.classList.remove('closed');
    refDrawerEl.classList.add('open');
    layoutEl.classList.add('drawer-open');
    fetchBranches();
  } else if (mode === 'commit') {
    drawerLabelEl.textContent = 'Show commit:';
    branchSelectEl.style.display = 'none';
    refInputEl.style.display = 'block';
    refInputEl.value = '';
    refDrawerEl.classList.remove('closed');
    refDrawerEl.classList.add('open');
    layoutEl.classList.add('drawer-open');
    setTimeout(() => refInputEl.focus(), 310);
  } else {
    refDrawerEl.classList.remove('open');
    refDrawerEl.classList.add('closed');
    layoutEl.classList.remove('drawer-open');
    fetchDiff(mode, '');
  }
}

// --- Keyboard Shortcuts ---

function setupKeyboardShortcuts() {
  document.addEventListener('keydown', (e) => {
    // Ignore if user is typing in an input/select
    const tag = e.target.tagName.toLowerCase();
    if (tag === 'input' || tag === 'select' || tag === 'textarea') {
      return;
    }

    switch (e.key.toLowerCase()) {
      case 'r':
        e.preventDefault();
        refreshCurrent();
        break;

      case 'j':
        e.preventDefault();
        navigateFile(1);
        break;

      case 'k':
        e.preventDefault();
        navigateFile(-1);
        break;

      case ']':
        e.preventDefault();
        navigateHunk(1);
        break;

      case '[':
        e.preventDefault();
        navigateHunk(-1);
        break;

      case '1':
        e.preventDefault();
        switchMode(0);
        break;

      case '2':
        e.preventDefault();
        switchMode(1);
        break;

      case '3':
        e.preventDefault();
        switchMode(2);
        break;

      case '4':
        e.preventDefault();
        switchMode(3);
        break;

      case 'escape':
        e.preventDefault();
        showAllFiles();
        break;
    }
  });
}

// --- Navigation Helpers ---

/**
 * Select a file: highlight in sidebar and show only that file's diff.
 * Clicking the same file again deselects and shows all files.
 * @param {number} index - File index
 */
function scrollToFile(index) {
  if (index < 0 || index >= currentFiles.length) return;

  // Toggle: clicking the active file deselects it
  if (activeFileIdx === index) {
    showAllFiles();
    return;
  }

  activeFileIdx = index;

  // Update sidebar active state
  $$('.file-item').forEach((el, i) => {
    el.classList.toggle('active', i === index);
  });

  // Show "All files" item
  const allItem = $('.file-item-all');
  if (allItem) allItem.classList.remove('hidden');

  // Filter diff pane to show only the selected file
  $$('.file-section').forEach((el, i) => {
    el.classList.toggle('filtered-out', i !== index);
  });

  // Scroll to top of diff pane
  const diffPane = $('#diff-pane');
  if (diffPane) diffPane.scrollTop = 0;
}

/**
 * Clear file filter and show all files.
 */
function showAllFiles() {
  activeFileIdx = -1;

  // Remove sidebar highlight
  $$('.file-item').forEach((el) => el.classList.remove('active'));

  // Hide "All files" item
  const allItem = $('.file-item-all');
  if (allItem) allItem.classList.add('hidden');

  // Show all file sections
  $$('.file-section').forEach((el) => el.classList.remove('filtered-out'));
}

/**
 * Navigate to next/prev file.
 * @param {number} direction - 1 for next, -1 for previous
 */
function navigateFile(direction) {
  if (currentFiles.length === 0) return;
  let next = activeFileIdx + direction;
  if (next < 0) next = 0;
  if (next >= currentFiles.length) next = currentFiles.length - 1;
  scrollToFile(next);
}

/**
 * Navigate to next/prev hunk within the visible area.
 * @param {number} direction - 1 for next, -1 for previous
 */
function navigateHunk(direction) {
  const hunks = $$('.hunk-header');
  if (hunks.length === 0) return;

  const diffPane = $('#diff-pane');
  const scrollTop = diffPane.scrollTop;
  const offset = 60; // account for sticky header

  if (direction > 0) {
    // Find next hunk below current scroll position
    for (const hunk of hunks) {
      const top = hunk.offsetTop - diffPane.offsetTop;
      if (top > scrollTop + offset + 5) {
        diffPane.scrollTo({ top: top - offset, behavior: 'smooth' });
        return;
      }
    }
  } else {
    // Find previous hunk above current scroll position
    for (let i = hunks.length - 1; i >= 0; i--) {
      const top = hunks[i].offsetTop - diffPane.offsetTop;
      if (top < scrollTop + offset - 5) {
        diffPane.scrollTo({ top: top - offset, behavior: 'smooth' });
        return;
      }
    }
  }
}

/**
 * Switch mode by index (0=staged, 1=uncommitted, 2=branch, 3=commit).
 */
function switchMode(modeIndex) {
  if (modeIndex >= 0 && modeIndex < modes.length) {
    activateMode(modes[modeIndex]);
  }
}

/**
 * Re-fetch the current diff with current mode/ref.
 */
function refreshCurrent() {
  fetchStatus();
  fetchDiff(currentMode, currentRef);
}

// --- Utility Helpers ---

/**
 * Return the CSS class for a file status.
 */
function statusClass(status) {
  const map = {
    added: 'status-added',
    modified: 'status-modified',
    deleted: 'status-deleted',
    renamed: 'status-renamed',
  };
  return map[status] || 'status-modified';
}

/**
 * Return the single-letter badge for a file status.
 */
function statusLetter(status) {
  const map = {
    added: 'A',
    modified: 'M',
    deleted: 'D',
    renamed: 'R',
  };
  return map[status] || 'M';
}

/**
 * Return the line prefix character for a diff line type.
 */
function linePrefix(type) {
  if (type === 'added') return '+';
  if (type === 'removed') return '\u2212';
  return ' ';
}

/**
 * Split a file path into directory and filename parts.
 */
function splitPath(filepath) {
  const lastSlash = filepath.lastIndexOf('/');
  if (lastSlash === -1) {
    return { name: filepath, dir: '' };
  }
  return {
    name: filepath.substring(lastSlash + 1),
    dir: filepath.substring(0, lastSlash),
  };
}

/**
 * Escape HTML special characters to prevent XSS.
 */
function escapeHtml(str) {
  const div = document.createElement('div');
  div.textContent = str;
  return div.innerHTML;
}
