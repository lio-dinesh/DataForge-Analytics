/**
 * DataForge Analytics — Copilot UI Controller
 */

const CopilotUI = {
    isOpen: false,
    history: [],

    init() {
        this.renderContainer();
        this.bindEvents();
    },

    renderContainer() {
        if (document.getElementById('copilotContainer')) return;

        const container = document.createElement('div');
        container.id = 'copilotContainer';
        container.innerHTML = `
            <!-- Floating Copilot Action Button -->
            <button class="copilot-trigger-btn" id="copilotTriggerBtn" onclick="CopilotUI.togglePanel()">
                <span class="copilot-trigger-icon">🤖</span>
                <span>Ask DataForge Copilot</span>
            </button>

            <!-- Glass Sliding Side Panel -->
            <div class="copilot-side-panel" id="copilotSidePanel">
                <div class="copilot-panel-header">
                    <div class="copilot-brand">
                        <div class="copilot-logo">🤖</div>
                        <div class="copilot-title">
                            <h3>DataForge Copilot</h3>
                            <span>AI Data Analyst Engine</span>
                        </div>
                    </div>
                    <div class="copilot-actions">
                        <button class="copilot-icon-btn" title="Clear Conversation" onclick="CopilotUI.clearHistory()">🧹</button>
                        <button class="copilot-icon-btn" title="Close Panel" onclick="CopilotUI.closePanel()">✕</button>
                    </div>
                </div>

                <!-- Dataset Quick Prompt Chips -->
                <div class="copilot-quick-prompts" id="copilotQuickPrompts">
                    <div class="copilot-prompt-chip" onclick="CopilotUI.sendQuickPrompt('Provide a general summary of my dataset.')">📊 Dataset Overview</div>
                    <div class="copilot-prompt-chip" onclick="CopilotUI.sendQuickPrompt('What are the biggest data-quality problems in this dataset?')">⚠️ Quality Defects</div>
                    <div class="copilot-prompt-chip" onclick="CopilotUI.sendQuickPrompt('Which category generated the highest total revenue?')">🏆 Top Revenue</div>
                    <div class="copilot-prompt-chip" onclick="CopilotUI.sendQuickPrompt('Explain the detected outliers in my dataset.')">🔍 Outliers</div>
                    <div class="copilot-prompt-chip" onclick="CopilotUI.sendQuickPrompt('What cleaning transformations were applied?')">✨ Cleaning History</div>
                </div>

                <!-- Chat Message Log Area -->
                <div class="copilot-messages" id="copilotMessages">
                    <div class="copilot-msg-ai">
                        <p><strong>Hello! I am your DataForge AI Data Analyst.</strong></p>
                        <p style="font-size:12px; color:#64748b;">Upload a dataset and ask questions about revenue, data quality defects, outliers, cleaning history, or custom DuckDB SQL aggregations.</p>
                    </div>
                </div>

                <!-- Input Footer -->
                <form class="copilot-input-area" id="copilotForm" onsubmit="CopilotUI.handleSubmit(event)">
                    <input type="text" id="copilotInput" class="copilot-input" placeholder="Ask anything about your dataset..." autocomplete="off">
                    <button type="submit" class="copilot-send-btn" title="Send Question">➔</button>
                </form>
            </div>
        `;
        document.body.appendChild(container);
    },

    bindEvents() {
        const input = document.getElementById('copilotInput');
        if (input) {
            input.addEventListener('keydown', (e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                    e.preventDefault();
                    this.handleSubmit(e);
                }
            });
        }
    },

    togglePanel() {
        this.isOpen = !this.isOpen;
        const panel = document.getElementById('copilotSidePanel');
        if (panel) {
            if (this.isOpen) {
                panel.classList.add('active');
                this.loadQuickPrompts();
            } else {
                panel.classList.remove('active');
            }
        }
    },

    openPanel() {
        this.isOpen = true;
        const panel = document.getElementById('copilotSidePanel');
        if (panel) panel.classList.add('active');
        this.loadQuickPrompts();
    },

    closePanel() {
        this.isOpen = false;
        const panel = document.getElementById('copilotSidePanel');
        if (panel) panel.classList.remove('active');
    },

    async loadQuickPrompts() {
        if (typeof AppState === 'undefined' || !AppState.datasetId) return;

        try {
            const url = typeof getApiUrl === 'function' ? getApiUrl(`/api/copilot/quick-prompts/${AppState.datasetId}`) : `/api/copilot/quick-prompts/${AppState.datasetId}`;
            const res = await fetch(url);
            const data = await res.json();

            const container = document.getElementById('copilotQuickPrompts');
            if (container && data.prompts) {
                container.innerHTML = data.prompts.map(p => `
                    <div class="copilot-prompt-chip" onclick="CopilotUI.sendQuickPrompt('${p.prompt.replace(/'/g, "\\'")}')">
                        <span>${p.icon}</span>
                        <span>${p.label}</span>
                    </div>
                `).join('');
            }
        } catch (err) {
            console.error('Quick prompts error:', err);
        }
    },

    sendQuickPrompt(promptText) {
        const input = document.getElementById('copilotInput');
        if (input) {
            input.value = promptText;
            this.sendPrompt(promptText);
        }
    },

    handleSubmit(e) {
        if (e) e.preventDefault();
        const input = document.getElementById('copilotInput');
        if (!input) return;
        const text = input.value.trim();
        if (!text) return;
        
        input.value = '';
        this.sendPrompt(text);
    },

    async sendPrompt(userMessage) {
        if (typeof AppState === 'undefined' || !AppState.datasetId) {
            this.appendMessage('ai', '⚠️ Please upload a dataset before asking analytical questions.');
            return;
        }

        this.appendMessage('user', userMessage);
        const loadingId = this.appendLoadingState('Analyzing dataset with Copilot engine...');

        try {
            const url = typeof getApiUrl === 'function' ? getApiUrl('/api/copilot/chat') : '/api/copilot/chat';
            const res = await fetch(url, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    dataset_id: AppState.datasetId,
                    conversation_id: 'default',
                    message: userMessage
                })
            });

            const data = await res.json();
            this.removeLoadingState(loadingId);
            this.renderAIResponse(data);
        } catch (err) {
            this.removeLoadingState(loadingId);
            this.appendMessage('ai', `❌ Copilot execution error: ${err.message}`);
        }
    },

    async explain(featureType, contextData = {}) {
        if (typeof AppState === 'undefined' || !AppState.datasetId) return;

        this.openPanel();
        const loadingId = this.appendLoadingState(`Explaining '${featureType}' with Copilot...`);

        try {
            const url = typeof getApiUrl === 'function' ? getApiUrl('/api/copilot/explain') : '/api/copilot/explain';
            const res = await fetch(url, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    dataset_id: AppState.datasetId,
                    feature_type: featureType,
                    context_data: contextData
                })
            });

            const data = await res.json();
            this.removeLoadingState(loadingId);
            this.renderAIResponse(data);
        } catch (err) {
            this.removeLoadingState(loadingId);
            this.appendMessage('ai', `❌ Explanation error: ${err.message}`);
        }
    },

    appendMessage(sender, text) {
        const msgs = document.getElementById('copilotMessages');
        if (!msgs) return;

        const div = document.createElement('div');
        div.className = sender === 'user' ? 'copilot-msg-user' : 'copilot-msg-ai';
        div.innerHTML = this.formatMarkdown(text);
        msgs.appendChild(div);
        msgs.scrollTop = msgs.scrollHeight;
    },

    appendLoadingState(label) {
        const msgs = document.getElementById('copilotMessages');
        if (!msgs) return null;

        const id = 'loading_' + Date.now();
        const div = document.createElement('div');
        div.id = id;
        div.className = 'copilot-msg-ai';
        div.innerHTML = `<span style="color:#2563eb; font-weight:600;">⏳ ${label}</span>`;
        msgs.appendChild(div);
        msgs.scrollTop = msgs.scrollHeight;
        return id;
    },

    removeLoadingState(id) {
        if (!id) return;
        const el = document.getElementById(id);
        if (el) el.remove();
    },

    renderAIResponse(res) {
        const msgs = document.getElementById('copilotMessages');
        if (!msgs) return;

        const div = document.createElement('div');
        div.className = 'copilot-msg-ai';

        let html = `<div>${this.formatMarkdown(res.answer || '')}</div>`;

        // Render Metric Cards
        if (res.metrics && res.metrics.length > 0) {
            html += `<div class="copilot-metrics-grid">`;
            res.metrics.forEach(m => {
                html += `
                    <div class="copilot-metric-card">
                        <div class="lbl">${m.label}</div>
                        <div class="val">${m.value}</div>
                    </div>
                `;
            });
            html += `</div>`;
        }

        // Render Table Data
        if (res.table_data && res.table_data.length > 0 && res.table_columns && res.table_columns.length > 0) {
            html += `
                <div style="margin-top:12px; max-height:180px; overflow:auto; border:1px solid #e2e8f0; border-radius:8px;">
                    <table style="width:100%; font-size:11px; border-collapse:collapse;">
                        <thead style="background:#f8fafc; text-align:left;">
                            <tr>${res.table_columns.map(c => `<th style="padding:6px 8px; border-bottom:1px solid #e2e8f0;">${c}</th>`).join('')}</tr>
                        </thead>
                        <tbody>
                            ${res.table_data.slice(0, 8).map(row => `
                                <tr>${res.table_columns.map(c => `<td style="padding:6px 8px; border-bottom:1px solid #f1f5f9;">${row[c] !== null && row[c] !== undefined ? row[c] : '-'}</td>`).join('')}</tr>
                            `).join('')}
                        </tbody>
                    </table>
                </div>
            `;
        }

        // Render Evidence Box
        if (res.evidence) {
            const ev = res.evidence;
            html += `
                <div class="copilot-evidence-card">
                    <details>
                        <summary>🔍 Verification Evidence (${ev.execution_time_ms} ms)</summary>
                        <div style="margin-top:6px; font-size:10px; color:#64748b;">
                            <div>Rows Analyzed: <strong>${ev.rows_analyzed}</strong></div>
                            <div>Columns Used: <strong>${(ev.columns_used || []).join(', ')}</strong></div>
                            <div>Tool Executed: <code>${ev.tool_executed}</code></div>
                            ${ev.sql_query ? `<div style="margin-top:4px; font-family:monospace; background:#ffffff; padding:6px; border-radius:4px; border:1px solid #cbd5e1;">${ev.sql_query}</div>` : ''}
                        </div>
                    </details>
                </div>
            `;
        }

        div.innerHTML = html;
        msgs.appendChild(div);
        msgs.scrollTop = msgs.scrollHeight;
    },

    clearHistory() {
        const msgs = document.getElementById('copilotMessages');
        if (msgs) {
            msgs.innerHTML = `
                <div class="copilot-msg-ai">
                    <p><strong>Conversation cleared.</strong></p>
                    <p style="font-size:12px; color:#64748b;">Ask a new question about your dataset or select a quick prompt above.</p>
                </div>
            `;
        }
    },

    formatMarkdown(txt) {
        if (!txt) return '';
        return txt
            .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
            .replace(/\*(.*?)\*/g, '<em>$1</em>')
            .replace(/`([^`]+)`/g, '<code style="background:#f1f5f9; padding:2px 5px; border-radius:4px; font-size:11px;">$1</code>')
            .replace(/\n/g, '<br>');
    }
};

// Initialize Copilot UI when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    CopilotUI.init();
});
