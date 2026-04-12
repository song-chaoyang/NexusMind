/**
 * NexusMind - Frontend Application
 * Zero-framework, zero-build Vanilla JS application
 */

// ============================================
// State Management
// ============================================
const state = {
    currentSessionId: null,
    sessions: [],
    messages: [],
    isLoading: false,
    theme: 'dark',
    activePanel: null,
    slashCommandIndex: -1,
};

// ============================================
// API Client
// ============================================
const api = {
    async request(method, path, body = null) {
        const options = {
            method,
            headers: { 'Content-Type': 'application/json' },
        };
        if (body) options.body = JSON.stringify(body);
        const resp = await fetch(path, options);
        const data = await resp.json();
        if (!resp.ok) throw new Error(data.error || 'Request failed');
        return data;
    },

    get: (path) => api.request('GET', path),
    post: (path, body) => api.request('POST', path, body),
    delete: (path) => api.request('DELETE', path),

    // Sessions
    getSessions: (q) => api.get(`/api/sessions${q ? `?q=${encodeURIComponent(q)}` : ''}`),
    createSession: (data) => api.post('/api/sessions', data),
    getSession: (id) => api.get(`/api/sessions/${id}`),
    deleteSession: (id) => api.delete(`/api/sessions/${id}`),

    // Chat
    sendMessage: (sessionId, message, provider, model) =>
        api.post(`/api/sessions/${sessionId}/messages`, { message, provider, model }),

    // Memory
    getMemory: (q) => api.get(`/api/memory${q ? `?q=${encodeURIComponent(q)}` : ''}`),
    updateMemory: (action, data) => api.post('/api/memory', { action, ...data }),
    getProfile: () => api.get('/api/memory/profile'),
    getNotes: () => api.get('/api/memory/notes'),

    // Skills
    getSkills: (q) => api.get(`/api/skills${q ? `?q=${encodeURIComponent(q)}` : ''}`),
    createSkill: (data) => api.post('/api/skills', data),
    deleteSkill: (id) => api.delete(`/api/skills/${id}`),

    // Tools
    getTools: () => api.get('/api/tools'),
    executeTool: (tool, params) => api.post('/api/tools/execute', { tool, params }),

    // Workspace
    getWorkspace: (path) => api.get(`/api/workspace${path ? `?path=${encodeURIComponent(path)}` : ''}`),
    readFile: (path) => api.post('/api/workspace/read', { path }),
    writeFile: (path, content) => api.post('/api/workspace/write', { path, content }),

    // Config
    getConfig: () => api.get('/api/config'),
    updateConfig: (data) => api.post('/api/config', data),

    // Health
    health: () => api.get('/api/health'),
};

// ============================================
// Markdown Renderer
// ============================================
const md = {
    render(text) {
        if (!text) return '';
        let html = text;

        // Code blocks
        html = html.replace(/```(\w*)\n([\s\S]*?)```/g, (_, lang, code) => {
            const escaped = this.escapeHtml(code.trim());
            return `<pre><code class="language-${lang || 'text'}">${escaped}</code></pre>`;
        });

        // Inline code
        html = html.replace(/`([^`]+)`/g, '<code>$1</code>');

        // Tables
        html = html.replace(/((?:\|.+\|\n)+)/g, (match) => {
            const rows = match.trim().split('\n');
            if (rows.length < 2) return match;
            const headerCells = rows[0].split('|').filter(c => c.trim());
            const bodyRows = rows.slice(2);
            let table = '<table><thead><tr>';
            headerCells.forEach(cell => {
                table += `<th>${cell.trim()}</th>`;
            });
            table += '</tr></thead><tbody>';
            bodyRows.forEach(row => {
                const cells = row.split('|').filter(c => c.trim());
                table += '<tr>';
                cells.forEach(cell => {
                    table += `<td>${cell.trim()}</td>`;
                });
                table += '</tr>';
            });
            table += '</tbody></table>';
            return table;
        });

        // Headers
        html = html.replace(/^### (.+)$/gm, '<h3>$1</h3>');
        html = html.replace(/^## (.+)$/gm, '<h2>$1</h2>');
        html = html.replace(/^# (.+)$/gm, '<h1>$1</h1>');

        // Bold and italic
        html = html.replace(/\*\*\*(.+?)\*\*\*/g, '<strong><em>$1</em></strong>');
        html = html.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');
        html = html.replace(/\*(.+?)\*/g, '<em>$1</em>');

        // Blockquotes
        html = html.replace(/^> (.+)$/gm, '<blockquote>$1</blockquote>');

        // Horizontal rules
        html = html.replace(/^---$/gm, '<hr>');

        // Unordered lists
        html = html.replace(/^- (.+)$/gm, '<li>$1</li>');
        html = html.replace(/((?:<li>.*<\/li>\n?)+)/g, '<ul>$1</ul>');

        // Links
        html = html.replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>');

        // Paragraphs
        html = html.replace(/\n\n/g, '</p><p>');
        html = '<p>' + html + '</p>';
        html = html.replace(/<p>\s*<(h[1-3]|ul|ol|pre|blockquote|table|hr)/g, '<$1');
        html = html.replace(/<\/(h[1-3]|ul|ol|pre|blockquote|table|hr)>\s*<\/p>/g, '</$1>');
        html = html.replace(/<p>\s*<\/p>/g, '');

        return html;
    },

    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
};

// ============================================
// Toast Notifications
// ============================================
function showToast(message, type = 'info') {
    const container = document.querySelector('.toast-container') || (() => {
        const c = document.createElement('div');
        c.className = 'toast-container';
        document.body.appendChild(c);
        return c;
    })();

    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.textContent = message;
    container.appendChild(toast);

    setTimeout(() => toast.remove(), 3000);
}

// ============================================
// Session Management
// ============================================
async function loadSessions(query = '') {
    try {
        const data = await api.getSessions(query);
        state.sessions = data.sessions || [];
        renderSessionList();
    } catch (e) {
        console.error('Failed to load sessions:', e);
    }
}

function renderSessionList() {
    const list = document.getElementById('session-list');
    if (!state.sessions.length) {
        list.innerHTML = `
            <div style="text-align:center;padding:30px 10px;color:var(--text-muted);font-size:13px;">
                No sessions yet.<br>Start a new chat!
            </div>`;
        return;
    }

    list.innerHTML = state.sessions.map(s => `
        <div class="session-item ${s.id === state.currentSessionId ? 'active' : ''}"
             data-id="${s.id}" onclick="switchSession('${s.id}')">
            <span class="session-icon">💬</span>
            <div class="session-info">
                <div class="session-title">${escapeHtml(s.title)}</div>
                <div class="session-meta">${s.message_count || 0} messages · ${formatTime(s.updated_at)}</div>
            </div>
            <button class="session-delete" onclick="event.stopPropagation();deleteSession('${s.id}')" title="Delete">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>
            </button>
        </div>
    `).join('');
}

async function createSession() {
    try {
        const data = await api.createSession({ title: 'New Chat' });
        state.currentSessionId = data.session.id;
        state.messages = [];
        await loadSessions();
        renderMessages();
        document.getElementById('session-title').textContent = 'New Chat';
        document.getElementById('welcome-screen').classList.remove('hidden');
        document.getElementById('message-list').innerHTML = '';
    } catch (e) {
        showToast('Failed to create session', 'error');
    }
}

async function switchSession(id) {
    try {
        state.currentSessionId = id;
        const data = await api.getSession(id);
        state.messages = data.session.messages || [];
        renderMessages();
        renderSessionList();
        document.getElementById('session-title').textContent = data.session.title;
        document.getElementById('welcome-screen').classList.add('hidden');
        scrollToBottom();
    } catch (e) {
        showToast('Failed to load session', 'error');
    }
}

async function deleteSession(id) {
    if (!confirm('Delete this session?')) return;
    try {
        await api.deleteSession(id);
        if (state.currentSessionId === id) {
            state.currentSessionId = null;
            state.messages = [];
            document.getElementById('message-list').innerHTML = '';
            document.getElementById('welcome-screen').classList.remove('hidden');
            document.getElementById('session-title').textContent = 'NexusMind';
        }
        await loadSessions();
        showToast('Session deleted', 'success');
    } catch (e) {
        showToast('Failed to delete session', 'error');
    }
}

// ============================================
// Message Rendering
// ============================================
function renderMessages() {
    const list = document.getElementById('message-list');
    const welcome = document.getElementById('welcome-screen');

    if (!state.messages.length) {
        list.innerHTML = '';
        if (state.currentSessionId) welcome.classList.add('hidden');
        return;
    }

    welcome.classList.add('hidden');
    list.innerHTML = state.messages.map(msg => createMessageHTML(msg)).join('');
    scrollToBottom();
}

function createMessageHTML(msg) {
    const isUser = msg.role === 'user';
    const avatar = isUser ? '👤' : '🧠';
    const role = isUser ? 'You' : 'NexusMind';
    const time = formatTime(msg.timestamp);
    const content = isUser ? escapeHtml(msg.content) : md.render(msg.content);

    return `
        <div class="message ${msg.role}">
            <div class="message-header">
                <div class="message-avatar">${avatar}</div>
                <span class="message-role">${role}</span>
                <span class="message-time">${time}</span>
            </div>
            <div class="message-body">${content}</div>
        </div>
    `;
}

function addMessageToUI(msg) {
    const list = document.getElementById('message-list');
    list.insertAdjacentHTML('beforeend', createMessageHTML(msg));
    scrollToBottom();
}

function showTypingIndicator() {
    const list = document.getElementById('message-list');
    const indicator = document.createElement('div');
    indicator.id = 'typing';
    indicator.className = 'message assistant';
    indicator.innerHTML = `
        <div class="message-header">
            <div class="message-avatar">🧠</div>
            <span class="message-role">NexusMind</span>
        </div>
        <div class="message-body">
            <div class="typing-indicator"><span></span><span></span><span></span></div>
        </div>
    `;
    list.appendChild(indicator);
    scrollToBottom();
}

function removeTypingIndicator() {
    const indicator = document.getElementById('typing');
    if (indicator) indicator.remove();
}

function scrollToBottom() {
    const messages = document.getElementById('messages');
    requestAnimationFrame(() => {
        messages.scrollTop = messages.scrollHeight;
    });
}

// ============================================
// Chat Functionality
// ============================================
async function sendMessage(message) {
    if (!message.trim() || state.isLoading) return;

    // Create session if needed
    if (!state.currentSessionId) {
        try {
            const data = await api.createSession({ title: message.substring(0, 60) });
            state.currentSessionId = data.session.id;
            document.getElementById('welcome-screen').classList.add('hidden');
            document.getElementById('session-title').textContent = data.session.title;
            await loadSessions();
        } catch (e) {
            showToast('Failed to create session', 'error');
            return;
        }
    }

    // Add user message to UI
    const userMsg = { role: 'user', content: message, timestamp: new Date().toISOString() };
    state.messages.push(userMsg);
    addMessageToUI(userMsg);

    // Clear input
    const input = document.getElementById('message-input');
    input.value = '';
    input.style.height = 'auto';
    updateCharCount();

    // Show loading
    state.isLoading = true;
    document.getElementById('send-btn').disabled = true;
    showTypingIndicator();

    try {
        const model = document.getElementById('model-select').value;
        const data = await api.sendMessage(state.currentSessionId, message, null, model);
        removeTypingIndicator();

        const assistantMsg = {
            role: 'assistant',
            content: data.response,
            timestamp: new Date().toISOString()
        };
        state.messages.push(assistantMsg);
        addMessageToUI(assistantMsg);

        // Update session title
        if (data.session) {
            document.getElementById('session-title').textContent = data.session.title;
            await loadSessions();
        }
    } catch (e) {
        removeTypingIndicator();
        const errorMsg = {
            role: 'assistant',
            content: `❌ Error: ${e.message}`,
            timestamp: new Date().toISOString()
        };
        state.messages.push(errorMsg);
        addMessageToUI(errorMsg);
    } finally {
        state.isLoading = false;
        document.getElementById('send-btn').disabled = false;
    }
}

// ============================================
// Slash Commands
// ============================================
const SLASH_COMMANDS = [
    { name: '/help', desc: 'Show available commands' },
    { name: '/clear', desc: 'Clear conversation history' },
    { name: '/memory', desc: 'View persistent memory' },
    { name: '/remember', desc: 'Save to memory: /remember key value' },
    { name: '/forget', desc: 'Delete from memory' },
    { name: '/skills', desc: 'List available skills' },
    { name: '/learn', desc: 'Create a new skill' },
    { name: '/tools', desc: 'List available tools' },
    { name: '/workspace', desc: 'Show workspace files' },
    { name: '/config', desc: 'Show configuration' },
    { name: '/export', desc: 'Export session as markdown' },
    { name: '/agent', desc: 'Spawn a sub-agent' },
];

function handleSlashCommands(input) {
    const value = input.value;
    const slashPanel = document.getElementById('slash-commands');

    if (!value.startsWith('/')) {
        slashPanel.classList.add('hidden');
        state.slashCommandIndex = -1;
        return;
    }

    const query = value.toLowerCase();
    const matches = SLASH_COMMANDS.filter(cmd =>
        cmd.name.toLowerCase().startsWith(query) || cmd.desc.toLowerCase().includes(query)
    );

    if (!matches.length) {
        slashPanel.classList.add('hidden');
        return;
    }

    slashPanel.classList.remove('hidden');
    slashPanel.innerHTML = matches.map((cmd, i) => `
        <div class="slash-command-item ${i === state.slashCommandIndex ? 'selected' : ''}"
             data-command="${cmd.name}" onclick="selectSlashCommand('${cmd.name}')">
            <span class="cmd-name">${cmd.name}</span>
            <span class="cmd-desc">${cmd.desc}</span>
        </div>
    `).join('');
}

function selectSlashCommand(cmd) {
    const input = document.getElementById('message-input');
    input.value = cmd + ' ';
    input.focus();
    document.getElementById('slash-commands').classList.add('hidden');
    state.slashCommandIndex = -1;
}

// ============================================
// Panels
// ============================================
async function openPanel(panelName) {
    const panel = document.getElementById('right-panel');
    const title = document.getElementById('panel-title');
    const content = document.getElementById('panel-content');

    // Toggle if same panel
    if (state.activePanel === panelName) {
        panel.classList.add('hidden');
        state.activePanel = null;
        updateToolButtons();
        return;
    }

    state.activePanel = panelName;
    panel.classList.remove('hidden');
    updateToolButtons();

    switch (panelName) {
        case 'memory':
            title.textContent = '🧠 Memory';
            await loadMemoryPanel(content);
            break;
        case 'skills':
            title.textContent = '📚 Skills';
            await loadSkillsPanel(content);
            break;
        case 'workspace':
            title.textContent = '📁 Workspace';
            await loadWorkspacePanel(content);
            break;
        case 'settings':
            openSettingsModal();
            panel.classList.add('hidden');
            state.activePanel = null;
            updateToolButtons();
            break;
    }
}

async function loadMemoryPanel(container) {
    try {
        const data = await api.getMemory();
        const memories = data.memories || {};

        if (!Object.keys(memories).length) {
            container.innerHTML = `
                <div style="text-align:center;padding:40px 10px;color:var(--text-muted);">
                    <div style="font-size:32px;margin-bottom:12px;">🧠</div>
                    <p>No memories stored yet.</p>
                    <p style="font-size:12px;margin-top:8px;">Use <code>/remember key value</code> in chat to save memories.</p>
                </div>`;
            return;
        }

        let html = '';
        for (const [category, items] of Object.entries(memories)) {
            html += `<h4 style="margin:12px 0 8px;font-size:13px;color:var(--accent-primary);">${category}</h4>`;
            for (const [key, entry] of Object.entries(items)) {
                html += `
                    <div class="memory-item">
                        <div class="memory-key">${escapeHtml(key)}</div>
                        <div class="memory-value">${escapeHtml(String(entry.value || ''))}</div>
                        <div class="memory-meta">Accessed ${entry.access_count || 0} times</div>
                    </div>`;
            }
        }
        container.innerHTML = html;
    } catch (e) {
        container.innerHTML = `<p class="text-error">Failed to load memory</p>`;
    }
}

async function loadSkillsPanel(container) {
    try {
        const data = await api.getSkills();
        const skills = data.skills || [];

        if (!skills.length) {
            container.innerHTML = `
                <div style="text-align:center;padding:40px 10px;color:var(--text-muted);">
                    <div style="font-size:32px;margin-bottom:12px;">📚</div>
                    <p>No skills available.</p>
                </div>`;
            return;
        }

        container.innerHTML = skills.map(s => `
            <div class="skill-item">
                <div class="skill-name">
                    <span>${s.type === 'builtin' ? '🟢' : '🔵'}</span>
                    ${escapeHtml(s.name)}
                </div>
                <div class="skill-desc">${escapeHtml(s.description)}</div>
                ${s.tags && s.tags.length ? `
                    <div class="skill-tags">
                        ${s.tags.map(t => `<span class="skill-tag">${escapeHtml(t)}</span>`).join('')}
                    </div>
                ` : ''}
            </div>
        `).join('');
    } catch (e) {
        container.innerHTML = `<p class="text-error">Failed to load skills</p>`;
    }
}

async function loadWorkspacePanel(container) {
    try {
        const data = await api.getWorkspace();
        const files = data.files || '';

        if (!files || files.includes('No files found')) {
            container.innerHTML = `
                <div style="text-align:center;padding:40px 10px;color:var(--text-muted);">
                    <div style="font-size:32px;margin-bottom:12px;">📁</div>
                    <p>Workspace is empty.</p>
                </div>`;
            return;
        }

        const lines = files.split('\n').filter(l => l.trim());
        container.innerHTML = lines.map(line => {
            const isDir = line.trim().endsWith('/');
            const icon = isDir ? '📂' : getFileIcon(line);
            const name = line.trim().replace(/\s*\(.*\)$/, '');
            return `
                <div class="workspace-file">
                    <span class="file-icon">${icon}</span>
                    <span class="file-name">${escapeHtml(name)}</span>
                </div>`;
        }).join('');
    } catch (e) {
        container.innerHTML = `<p class="text-error">Failed to load workspace</p>`;
    }
}

function getFileIcon(line) {
    if (line.includes('.py')) return '🐍';
    if (line.includes('.js') || line.includes('.ts')) return '📜';
    if (line.includes('.md')) return '📝';
    if (line.includes('.json')) return '📋';
    if (line.includes('.html')) return '🌐';
    if (line.includes('.css')) return '🎨';
    if (line.includes('.yaml') || line.includes('.yml')) return '⚙️';
    return '📄';
}

function updateToolButtons() {
    document.querySelectorAll('.sidebar-tool-btn').forEach(btn => {
        const panel = btn.dataset.panel;
        btn.classList.toggle('active', panel === state.activePanel);
    });
}

// ============================================
// Settings Modal
// ============================================
function openSettingsModal() {
    document.getElementById('settings-modal').classList.remove('hidden');
    loadSettings();
}

function closeSettingsModal() {
    document.getElementById('settings-modal').classList.add('hidden');
}

async function loadSettings() {
    try {
        const data = await api.getConfig();
        const cfg = data;
        document.getElementById('setting-provider').value =
            cfg.llm?.default_provider || 'openai';
        document.getElementById('setting-theme').value =
            cfg.ui?.theme || 'dark';
        document.getElementById('setting-base-url').value =
            cfg.llm?.providers?.[cfg.llm?.default_provider || 'openai']?.base_url || '';
    } catch (e) {
        console.error('Failed to load settings:', e);
    }
}

async function saveSettings() {
    try {
        const provider = document.getElementById('setting-provider').value;
        const apiKey = document.getElementById('setting-api-key').value;
        const baseUrl = document.getElementById('setting-base-url').value;
        const theme = document.getElementById('setting-theme').value;

        const updates = {
            'llm.default_provider': provider,
            'ui.theme': theme,
        };

        if (apiKey) updates[`llm.providers.${provider}.api_key`] = apiKey;
        if (baseUrl) updates[`llm.providers.${provider}.base_url`] = baseUrl;

        await api.updateConfig(updates);

        // Apply theme
        if (theme !== state.theme) {
            state.theme = theme;
            document.documentElement.dataset.theme = theme;
        }

        closeSettingsModal();
        showToast('Settings saved!', 'success');
    } catch (e) {
        showToast('Failed to save settings', 'error');
    }
}

// ============================================
// Theme
// ============================================
function toggleTheme() {
    state.theme = state.theme === 'dark' ? 'light' : 'dark';
    document.documentElement.dataset.theme = state.theme;
    localStorage.setItem('nexusmind-theme', state.theme);
}

function loadTheme() {
    const saved = localStorage.getItem('nexusmind-theme');
    if (saved) {
        state.theme = saved;
        document.documentElement.dataset.theme = saved;
    }
}

// ============================================
// Utility Functions
// ============================================
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function formatTime(timestamp) {
    if (!timestamp) return '';
    const date = new Date(timestamp);
    const now = new Date();
    const diff = now - date;

    if (diff < 60000) return 'just now';
    if (diff < 3600000) return `${Math.floor(diff / 60000)}m ago`;
    if (diff < 86400000) return `${Math.floor(diff / 3600000)}h ago`;
    if (diff < 604800000) return `${Math.floor(diff / 86400000)}d ago`;
    return date.toLocaleDateString();
}

function updateCharCount() {
    const input = document.getElementById('message-input');
    const count = document.getElementById('char-count');
    const len = input.value.length;
    count.textContent = len > 0 ? `${len}` : '';
}

function autoResize(textarea) {
    textarea.style.height = 'auto';
    textarea.style.height = Math.min(textarea.scrollHeight, 200) + 'px';
}

// ============================================
// Event Bindings
// ============================================
function init() {
    loadTheme();

    // New chat
    document.getElementById('new-chat-btn').addEventListener('click', createSession);

    // Send message
    document.getElementById('send-btn').addEventListener('click', () => {
        const input = document.getElementById('message-input');
        sendMessage(input.value);
    });

    // Input handling
    const input = document.getElementById('message-input');
    input.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage(input.value);
        }

        // Slash command navigation
        if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
            const items = document.querySelectorAll('.slash-command-item');
            if (items.length) {
                e.preventDefault();
                if (e.key === 'ArrowDown') {
                    state.slashCommandIndex = Math.min(state.slashCommandIndex + 1, items.length - 1);
                } else {
                    state.slashCommandIndex = Math.max(state.slashCommandIndex - 1, 0);
                }
                items.forEach((item, i) => item.classList.toggle('selected', i === state.slashCommandIndex));
                items[state.slashCommandIndex]?.scrollIntoView({ block: 'nearest' });
            }
        }

        if (e.key === 'Tab') {
            const items = document.querySelectorAll('.slash-command-item');
            if (items.length && state.slashCommandIndex >= 0) {
                e.preventDefault();
                selectSlashCommand(items[state.slashCommandIndex].dataset.command);
            }
        }

        if (e.key === 'Escape') {
            document.getElementById('slash-commands').classList.add('hidden');
            state.slashCommandIndex = -1;
        }
    });

    input.addEventListener('input', () => {
        handleSlashCommands(input);
        autoResize(input);
        updateCharCount();
    });

    // Search sessions
    document.getElementById('session-search').addEventListener('input', (e) => {
        loadSessions(e.target.value);
    });

    // Theme toggle
    document.getElementById('theme-toggle').addEventListener('click', toggleTheme);

    // Sidebar toggle
    document.getElementById('sidebar-toggle').addEventListener('click', () => {
        document.getElementById('sidebar').classList.toggle('collapsed');
    });

    // Panel buttons
    document.querySelectorAll('.sidebar-tool-btn').forEach(btn => {
        btn.addEventListener('click', () => openPanel(btn.dataset.panel));
    });

    // Panel close
    document.getElementById('panel-close').addEventListener('click', () => {
        document.getElementById('right-panel').classList.add('hidden');
        state.activePanel = null;
        updateToolButtons();
    });

    // Settings modal
    document.querySelector('.modal-overlay').addEventListener('click', closeSettingsModal);
    document.querySelector('.modal-close').addEventListener('click', closeSettingsModal);
    document.getElementById('settings-save').addEventListener('click', saveSettings);

    // Welcome cards
    document.querySelectorAll('.welcome-card').forEach(card => {
        card.addEventListener('click', () => {
            const prompt = card.dataset.prompt;
            document.getElementById('message-input').value = prompt;
            sendMessage(prompt);
        });
    });

    // Load sessions
    loadSessions();

    // Focus input
    input.focus();
}

// Start the app
document.addEventListener('DOMContentLoaded', init);
