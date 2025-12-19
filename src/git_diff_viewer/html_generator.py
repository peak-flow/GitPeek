"""Generate Bitbucket-style HTML diff pages."""

import html
from pathlib import Path
from pygments import highlight
from pygments.lexers import get_lexer_for_filename, TextLexer
from pygments.formatters import HtmlFormatter

from .diff_parser import DiffResult, FileDiff, DiffHunk, DiffLine


CSS_STYLES = """
:root {
    --bg-primary: #1e1e1e;
    --bg-secondary: #252526;
    --bg-tertiary: #2d2d30;
    --text-primary: #d4d4d4;
    --text-secondary: #858585;
    --border-color: #3c3c3c;
    --accent-blue: #4fc1ff;
    --added-bg: #2ea04326;
    --added-border: #2ea043;
    --added-text: #7ee787;
    --removed-bg: #f8514926;
    --removed-border: #f85149;
    --removed-text: #ffa198;
    --line-number-bg: #161b22;
    --hover-bg: #2a2d2e;
}

* {
    box-sizing: border-box;
    margin: 0;
    padding: 0;
}

body {
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, sans-serif;
    background: var(--bg-primary);
    color: var(--text-primary);
    line-height: 1.5;
}

.container {
    display: flex;
    height: 100vh;
}

/* Sidebar */
.sidebar {
    width: 300px;
    min-width: 250px;
    max-width: 400px;
    background: var(--bg-secondary);
    border-right: 1px solid var(--border-color);
    display: flex;
    flex-direction: column;
    resize: horizontal;
    overflow: hidden;
}

.sidebar-header {
    padding: 16px;
    border-bottom: 1px solid var(--border-color);
    background: var(--bg-tertiary);
}

.sidebar-header h2 {
    font-size: 14px;
    font-weight: 600;
    margin-bottom: 8px;
}

.branch-info {
    font-size: 12px;
    color: var(--text-secondary);
}

.branch-name {
    color: var(--accent-blue);
    font-weight: 500;
}

.stats {
    display: flex;
    gap: 16px;
    margin-top: 8px;
    font-size: 12px;
}

.stat-added {
    color: var(--added-text);
}

.stat-removed {
    color: var(--removed-text);
}

.file-search {
    padding: 12px 16px;
    border-bottom: 1px solid var(--border-color);
}

.file-search input {
    width: 100%;
    padding: 8px 12px;
    background: var(--bg-primary);
    border: 1px solid var(--border-color);
    border-radius: 4px;
    color: var(--text-primary);
    font-size: 13px;
}

.file-search input:focus {
    outline: none;
    border-color: var(--accent-blue);
}

.file-list {
    flex: 1;
    overflow-y: auto;
    padding: 8px 0;
}

.file-item {
    padding: 8px 16px;
    cursor: pointer;
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 13px;
    border-left: 3px solid transparent;
}

.file-item:hover {
    background: var(--hover-bg);
}

.file-item.active {
    background: var(--hover-bg);
    border-left-color: var(--accent-blue);
}

.file-status {
    font-size: 10px;
    padding: 2px 6px;
    border-radius: 3px;
    font-weight: 600;
    text-transform: uppercase;
}

.file-status.added {
    background: var(--added-bg);
    color: var(--added-text);
}

.file-status.modified {
    background: #1f6feb26;
    color: #58a6ff;
}

.file-status.deleted {
    background: var(--removed-bg);
    color: var(--removed-text);
}

.file-status.renamed {
    background: #a371f726;
    color: #d2a8ff;
}

.file-name {
    flex: 1;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}

.file-stats {
    font-size: 11px;
    color: var(--text-secondary);
}

.file-stats .added {
    color: var(--added-text);
}

.file-stats .removed {
    color: var(--removed-text);
}

/* Main content */
.main-content {
    flex: 1;
    overflow-y: auto;
    background: var(--bg-primary);
}

.diff-header {
    padding: 16px 24px;
    background: var(--bg-secondary);
    border-bottom: 1px solid var(--border-color);
    position: sticky;
    top: 0;
    z-index: 10;
}

.diff-header h1 {
    font-size: 16px;
    font-weight: 600;
    margin-bottom: 4px;
    word-break: break-all;
}

.diff-header .path {
    font-size: 12px;
    color: var(--text-secondary);
}

.diff-container {
    padding: 16px 24px;
}

.file-diff {
    margin-bottom: 32px;
    border: 1px solid var(--border-color);
    border-radius: 8px;
    overflow: hidden;
}

.file-diff-header {
    padding: 12px 16px;
    background: var(--bg-tertiary);
    border-bottom: 1px solid var(--border-color);
    display: flex;
    align-items: center;
    justify-content: space-between;
}

.file-diff-header .file-path {
    font-family: 'SF Mono', Monaco, 'Cascadia Code', monospace;
    font-size: 13px;
    font-weight: 500;
}

.hunk {
    border-bottom: 1px solid var(--border-color);
}

.hunk:last-child {
    border-bottom: none;
}

.hunk-header {
    padding: 8px 16px;
    background: var(--bg-secondary);
    color: var(--text-secondary);
    font-family: 'SF Mono', Monaco, 'Cascadia Code', monospace;
    font-size: 12px;
}

.diff-table {
    width: 100%;
    border-collapse: collapse;
    font-family: 'SF Mono', Monaco, 'Cascadia Code', monospace;
    font-size: 12px;
    line-height: 20px;
}

.diff-table td {
    vertical-align: top;
    white-space: pre-wrap;
    word-break: break-all;
}

.line-number {
    width: 50px;
    min-width: 50px;
    padding: 0 8px;
    text-align: right;
    color: var(--text-secondary);
    background: var(--line-number-bg);
    user-select: none;
    border-right: 1px solid var(--border-color);
}

.line-content {
    padding: 0 16px;
    width: 100%;
}

.line-added {
    background: var(--added-bg);
}

.line-added .line-number {
    background: #2ea04333;
    color: var(--added-text);
}

.line-added .line-content {
    color: var(--added-text);
}

.line-removed {
    background: var(--removed-bg);
}

.line-removed .line-number {
    background: #f8514933;
    color: var(--removed-text);
}

.line-removed .line-content {
    color: var(--removed-text);
}

.line-context {
    background: var(--bg-primary);
}

.binary-notice {
    padding: 24px;
    text-align: center;
    color: var(--text-secondary);
    font-style: italic;
}

.no-changes {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    height: 100%;
    color: var(--text-secondary);
}

.no-changes svg {
    width: 64px;
    height: 64px;
    margin-bottom: 16px;
    opacity: 0.5;
}

.no-changes h2 {
    font-size: 18px;
    margin-bottom: 8px;
}

/* Expand/collapse */
.expand-btn {
    padding: 8px 16px;
    background: var(--bg-secondary);
    color: var(--text-secondary);
    font-size: 12px;
    cursor: pointer;
    text-align: center;
}

.expand-btn:hover {
    background: var(--hover-bg);
    color: var(--text-primary);
}

/* Scrollbar */
::-webkit-scrollbar {
    width: 10px;
    height: 10px;
}

::-webkit-scrollbar-track {
    background: var(--bg-primary);
}

::-webkit-scrollbar-thumb {
    background: var(--border-color);
    border-radius: 5px;
}

::-webkit-scrollbar-thumb:hover {
    background: var(--text-secondary);
}

/* Syntax highlighting overrides */
.highlight pre {
    margin: 0;
    background: transparent !important;
}

.highlight .hll { background-color: transparent }
"""

JS_SCRIPT = """
document.addEventListener('DOMContentLoaded', function() {
    const fileItems = document.querySelectorAll('.file-item');
    const searchInput = document.getElementById('file-search');

    // File click navigation
    fileItems.forEach(item => {
        item.addEventListener('click', function() {
            const fileId = this.dataset.fileId;
            const element = document.getElementById(fileId);
            if (element) {
                element.scrollIntoView({ behavior: 'smooth', block: 'start' });

                // Update active state
                fileItems.forEach(f => f.classList.remove('active'));
                this.classList.add('active');
            }
        });
    });

    // File search
    if (searchInput) {
        searchInput.addEventListener('input', function() {
            const query = this.value.toLowerCase();
            fileItems.forEach(item => {
                const fileName = item.querySelector('.file-name').textContent.toLowerCase();
                item.style.display = fileName.includes(query) ? 'flex' : 'none';
            });
        });
    }

    // Keyboard navigation
    document.addEventListener('keydown', function(e) {
        if (e.key === '/' && e.target.tagName !== 'INPUT') {
            e.preventDefault();
            searchInput?.focus();
        }
        if (e.key === 'Escape') {
            searchInput?.blur();
        }
    });
});
"""


def escape_html(text: str) -> str:
    """Escape HTML special characters."""
    return html.escape(text)


def get_file_extension(path: str) -> str:
    """Get file extension from path."""
    return Path(path).suffix.lstrip('.')


def syntax_highlight(code: str, filename: str) -> str:
    """Apply syntax highlighting to code."""
    try:
        lexer = get_lexer_for_filename(filename)
    except Exception:
        lexer = TextLexer()

    formatter = HtmlFormatter(nowrap=True, noclasses=True)
    return highlight(code, lexer, formatter)


def generate_file_tree_item(file: FileDiff, index: int) -> str:
    """Generate HTML for a file in the sidebar."""
    status_class = file.status
    file_id = f"file-{index}"

    stats_html = ""
    if file.additions > 0 or file.deletions > 0:
        stats_html = f'<span class="file-stats">'
        if file.additions > 0:
            stats_html += f'<span class="added">+{file.additions}</span>'
        if file.additions > 0 and file.deletions > 0:
            stats_html += ' '
        if file.deletions > 0:
            stats_html += f'<span class="removed">-{file.deletions}</span>'
        stats_html += '</span>'

    return f'''
    <div class="file-item" data-file-id="{file_id}">
        <span class="file-status {status_class}">{file.status[0].upper()}</span>
        <span class="file-name" title="{escape_html(file.path)}">{escape_html(file.path)}</span>
        {stats_html}
    </div>
    '''


def generate_diff_line(line: DiffLine) -> str:
    """Generate HTML for a single diff line."""
    if line.type == "header":
        return ""

    line_class = f"line-{line.type}"
    old_num = str(line.old_line_no) if line.old_line_no else ""
    new_num = str(line.new_line_no) if line.new_line_no else ""

    content = escape_html(line.content) if line.content else "&nbsp;"

    return f'''
    <tr class="{line_class}">
        <td class="line-number">{old_num}</td>
        <td class="line-number">{new_num}</td>
        <td class="line-content">{content}</td>
    </tr>
    '''


def generate_hunk(hunk: DiffHunk) -> str:
    """Generate HTML for a diff hunk."""
    lines_html = "\n".join(generate_diff_line(line) for line in hunk.lines if line.type != "header")

    header_line = next((line for line in hunk.lines if line.type == "header"), None)
    header_text = escape_html(header_line.content) if header_line else ""

    return f'''
    <div class="hunk">
        <div class="hunk-header">{header_text}</div>
        <table class="diff-table">
            <tbody>
                {lines_html}
            </tbody>
        </table>
    </div>
    '''


def generate_file_diff(file: FileDiff, index: int) -> str:
    """Generate HTML for a complete file diff."""
    file_id = f"file-{index}"

    if file.is_binary:
        content = '<div class="binary-notice">Binary file not shown</div>'
    elif not file.hunks:
        content = '<div class="binary-notice">No changes to display</div>'
    else:
        content = "\n".join(generate_hunk(hunk) for hunk in file.hunks)

    stats_html = ""
    if file.additions > 0:
        stats_html += f'<span class="stat-added">+{file.additions}</span>'
    if file.deletions > 0:
        stats_html += f' <span class="stat-removed">-{file.deletions}</span>'

    return f'''
    <div id="{file_id}" class="file-diff">
        <div class="file-diff-header">
            <span class="file-path">{escape_html(file.path)}</span>
            <span class="file-status {file.status}">{file.status.upper()}</span>
        </div>
        {content}
    </div>
    '''


def generate_html(diff: DiffResult, title: str | None = None) -> str:
    """Generate complete HTML page for diff."""
    if title is None:
        title = f"Diff: {diff.base_ref}...{diff.head_ref}"

    # Generate sidebar file list
    file_list_html = "\n".join(
        generate_file_tree_item(file, i)
        for i, file in enumerate(diff.files)
    )

    # Generate main content
    if diff.files:
        diff_content = "\n".join(
            generate_file_diff(file, i)
            for i, file in enumerate(diff.files)
        )
    else:
        diff_content = '''
        <div class="no-changes">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <circle cx="12" cy="12" r="10"></circle>
                <path d="M8 12h8"></path>
            </svg>
            <h2>No changes</h2>
            <p>There are no differences between the branches.</p>
        </div>
        '''

    return f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{escape_html(title)}</title>
    <style>
{CSS_STYLES}
    </style>
</head>
<body>
    <div class="container">
        <aside class="sidebar">
            <div class="sidebar-header">
                <h2>Files changed</h2>
                <div class="branch-info">
                    <span class="branch-name">{escape_html(diff.base_ref)}</span>
                    <span> → </span>
                    <span class="branch-name">{escape_html(diff.head_ref)}</span>
                </div>
                <div class="stats">
                    <span class="stat-added">+{diff.total_additions} additions</span>
                    <span class="stat-removed">-{diff.total_deletions} deletions</span>
                </div>
            </div>
            <div class="file-search">
                <input type="text" id="file-search" placeholder="Search files... (press /)">
            </div>
            <div class="file-list">
                {file_list_html}
            </div>
        </aside>
        <main class="main-content">
            <div class="diff-container">
                {diff_content}
            </div>
        </main>
    </div>
    <script>
{JS_SCRIPT}
    </script>
</body>
</html>
'''
