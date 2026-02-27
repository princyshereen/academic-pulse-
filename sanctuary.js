/**
 * sanctuary.js — Sanctuary (CBT Chat)
 * Handles chat messaging, crisis modal, and sentiment-aware UI
 */

const chatMessages = document.getElementById('chat-messages');
const chatInput = document.getElementById('chat-input');
const chatSend = document.getElementById('chat-send');
const typingIndicator = document.getElementById('typing-indicator');
const emergencyBtn = document.getElementById('emergency-btn');
const crisisModal = document.getElementById('crisis-modal');
const crisisClose = document.getElementById('crisis-close');

// ─── Toast ──────────────────────────────────────────────
function showToast(message, type = 'success') {
    const toast = document.getElementById('toast');
    toast.textContent = message;
    toast.className = `toast ${type} show`;
    setTimeout(() => toast.classList.remove('show'), 3000);
}

// ─── Send Message ───────────────────────────────────────
async function sendMessage() {
    const message = chatInput.value.trim();
    if (!message) return;

    // Add user bubble
    addBubble(message, 'user');
    chatInput.value = '';

    // Show typing indicator
    typingIndicator.classList.add('active');
    scrollToBottom();

    // Simulate slight delay for natural feel
    await sleep(800 + Math.random() * 700);

    try {
        const res = await fetch('/api/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message })
        });

        const data = await res.json();
        typingIndicator.classList.remove('active');

        if (data.is_crisis) {
            addCrisisBubble(data);
            // Auto-open crisis modal
            setTimeout(() => crisisModal.classList.add('active'), 500);
        } else {
            addAssistantBubble(data);
        }

        // Check if sanctuary mode should activate
        checkSanctuaryMode();

    } catch (e) {
        typingIndicator.classList.remove('active');
        addBubble("I'm having trouble connecting right now. Please try again in a moment.", 'assistant');
    }

    scrollToBottom();
}

function addBubble(text, role) {
    const bubble = document.createElement('div');
    bubble.className = `chat-bubble ${role}`;
    bubble.innerHTML = `<p>${escapeHtml(text)}</p>`;
    // Insert before typing indicator
    chatMessages.insertBefore(bubble, typingIndicator);
}

function addAssistantBubble(data) {
    const bubble = document.createElement('div');
    bubble.className = 'chat-bubble assistant';

    let html = `<p>${escapeHtml(data.message)}</p>`;

    if (data.followup) {
        html += `<p class="chat-followup">${escapeHtml(data.followup)}</p>`;
    }

    if (data.context) {
        html += `<p style="margin-top:8px; font-size:0.85rem; color:var(--text-secondary);">📌 ${escapeHtml(data.context)}</p>`;
    }

    if (data.technique) {
        const techLabels = {
            behavioral_activation: 'Behavioral Activation',
            prioritization: 'Prioritization',
            cognitive_reframing: 'Cognitive Reframing',
            perspective_taking: 'Perspective Taking',
            evidence_gathering: 'Evidence Gathering',
            thought_challenging: 'Thought Challenging',
            validation: 'Validation',
            psychoeducation: 'Psychoeducation',
            permission_giving: 'Permission Giving',
            grounding: 'Grounding',
            acceptance: 'Acceptance',
            decatastrophizing: 'Decatastrophizing',
            normalization: 'Normalization',
            behavioral_experiment: 'Behavioral Experiment',
            active_listening: 'Active Listening',
            exploration: 'Exploration',
            solution_focused: 'Solution-Focused'
        };
        html += `<span class="chat-technique">CBT • ${techLabels[data.technique] || data.technique}</span>`;
    }

    bubble.innerHTML = html;
    chatMessages.insertBefore(bubble, typingIndicator);
}

function addCrisisBubble(data) {
    const bubble = document.createElement('div');
    bubble.className = 'chat-bubble crisis';

    let html = `<p style="font-weight:600; color:var(--danger);">⚠️ ${escapeHtml(data.message)}</p>`;

    if (data.resources) {
        html += '<div style="margin-top:12px;">';
        data.resources.forEach(r => {
            html += `
                <div class="crisis-resource" style="margin-top:8px;">
                    <div class="crisis-resource-name">${escapeHtml(r.name)}</div>
                    <div class="crisis-resource-contact">${escapeHtml(r.contact)} (${escapeHtml(r.available)})</div>
                </div>
            `;
        });
        html += '</div>';
    }

    bubble.innerHTML = html;
    chatMessages.insertBefore(bubble, typingIndicator);
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function scrollToBottom() {
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function sleep(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
}

// ─── Event Listeners ────────────────────────────────────
chatSend.addEventListener('click', sendMessage);

chatInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        sendMessage();
    }
});

// ─── Crisis Modal ───────────────────────────────────────
emergencyBtn.addEventListener('click', () => {
    crisisModal.classList.add('active');
});

crisisClose.addEventListener('click', () => {
    crisisModal.classList.remove('active');
});

crisisModal.addEventListener('click', (e) => {
    if (e.target === crisisModal) {
        crisisModal.classList.remove('active');
    }
});

// ─── Sanctuary Mode Check ───────────────────────────────
async function checkSanctuaryMode() {
    try {
        const res = await fetch('/api/pulse-score');
        const data = await res.json();
        if (data.sanctuary_mode && typeof activateSanctuaryMode === 'function') {
            activateSanctuaryMode();
        }
    } catch (e) { }
}

// ─── Load Chat History ──────────────────────────────────
async function loadChatHistory() {
    try {
        const res = await fetch('/api/chat/history');
        const data = await res.json();

        if (data.history && data.history.length > 0) {
            data.history.forEach(entry => {
                if (entry.role === 'user') {
                    addBubble(entry.message, 'user');
                } else {
                    addBubble(entry.message, 'assistant');
                }
            });
            scrollToBottom();
        }
    } catch (e) {
        console.error('Failed to load chat history:', e);
    }
}

// ─── Rapid Typing Detection (Bio-Dynamic UI) ────────────
let keyTimestamps = [];
chatInput.addEventListener('keydown', () => {
    const now = Date.now();
    keyTimestamps.push(now);

    // Keep only last 10 keystrokes
    if (keyTimestamps.length > 10) keyTimestamps.shift();

    // Check if last 10 keys were very fast (< 100ms avg)
    if (keyTimestamps.length >= 8) {
        const gaps = [];
        for (let i = 1; i < keyTimestamps.length; i++) {
            gaps.push(keyTimestamps[i] - keyTimestamps[i - 1]);
        }
        const avgGap = gaps.reduce((a, b) => a + b, 0) / gaps.length;

        if (avgGap < 100 && typeof activateSanctuaryMode === 'function') {
            // Very rapid typing detected — stress indicator
            activateSanctuaryMode();
        }
    }
});

// ─── Initialize ─────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    chatInput.focus();
    // Don't load history on first visit to keep welcome message clean
});
