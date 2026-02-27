/**
 * dashboard.js — Pulse Dashboard (Empathy Hub)
 * Handles Pulse Score, Countdown, Vibe Check, Greeting, and Forecast
 */

// ─── Toast ──────────────────────────────────────────────
function showToast(message, type = 'success') {
    const toast = document.getElementById('toast');
    toast.textContent = message;
    toast.className = `toast ${type} show`;
    setTimeout(() => toast.classList.remove('show'), 3000);
}

// ─── Load Greeting ──────────────────────────────────────
async function loadGreeting() {
    try {
        const res = await fetch('/api/greeting');
        const data = await res.json();
        document.getElementById('greeting-text').textContent = data.greeting;
        document.getElementById('greeting-suggestion').textContent = `💡 ${data.suggestion}`;
    } catch (e) {
        document.getElementById('greeting-text').textContent = "Welcome back. How are you feeling today?";
        document.getElementById('greeting-suggestion').textContent = '';
    }
}

// ─── Load Pulse Score ───────────────────────────────────
async function loadPulseScore() {
    try {
        const res = await fetch('/api/pulse-score');
        const data = await res.json();

        // Update score display
        const scorePercent = Math.round(data.score * 100);
        document.getElementById('pulse-score-value').textContent = scorePercent + '%';
        document.getElementById('pulse-level').textContent = data.level.charAt(0).toUpperCase() + data.level.slice(1);

        // Update gauge
        const gauge = document.getElementById('pulse-gauge');
        const color = getScoreColor(data.level);
        gauge.style.background = `conic-gradient(${color} ${scorePercent}%, var(--bg-elevated) ${scorePercent}%)`;

        // Score value color
        document.getElementById('pulse-score-value').style.color = color;

        // Badge
        const badge = document.getElementById('pulse-badge');
        badge.textContent = data.level.toUpperCase();
        badge.className = `stress-badge stress-${data.level}`;

        // Meta
        document.getElementById('active-tasks-count').textContent = data.active_tasks;
        document.getElementById('top-stressor').textContent = data.top_stressor || '—';

        // Auto sanctuary mode
        if (data.sanctuary_mode) {
            if (typeof activateSanctuaryMode === 'function') {
                activateSanctuaryMode();
            }
        }
    } catch (e) {
        console.error('Failed to load pulse score:', e);
    }
}

function getScoreColor(level) {
    const colors = {
        calm: '#4ecdc4',
        mild: '#95e1d3',
        moderate: '#f6d55c',
        high: '#f0a500',
        critical: '#ed553b'
    };
    return colors[level] || '#6c63ff';
}

// ─── Countdown Timer ────────────────────────────────────
let countdownTarget = null;

async function loadCountdown() {
    try {
        const res = await fetch('/api/forecast');
        const data = await res.json();

        if (data.forecast && data.forecast.length > 0) {
            const nearest = data.forecast.find(f => f.days_remaining >= 0) || data.forecast[0];
            document.getElementById('countdown-name').textContent = nearest.name;
            countdownTarget = new Date(nearest.due_date + 'T23:59:59');
            updateCountdown();
        } else {
            document.getElementById('countdown-name').textContent = 'No upcoming deadlines 🎉';
            document.getElementById('cd-days').textContent = '--';
            document.getElementById('cd-hours').textContent = '--';
            document.getElementById('cd-mins').textContent = '--';
        }
    } catch (e) {
        console.error('Failed to load countdown:', e);
    }
}

function updateCountdown() {
    if (!countdownTarget) return;

    const now = new Date();
    const diff = countdownTarget - now;

    if (diff <= 0) {
        document.getElementById('cd-days').textContent = '0';
        document.getElementById('cd-hours').textContent = '0';
        document.getElementById('cd-mins').textContent = '0';
        return;
    }

    const days = Math.floor(diff / 86400000);
    const hours = Math.floor((diff % 86400000) / 3600000);
    const mins = Math.floor((diff % 3600000) / 60000);

    document.getElementById('cd-days').textContent = days;
    document.getElementById('cd-hours').textContent = hours;
    document.getElementById('cd-mins').textContent = mins;

    // Color based on urgency
    const cdValues = document.querySelectorAll('.countdown-value');
    if (days <= 1) {
        cdValues.forEach(v => v.style.color = 'var(--critical)');
    } else if (days <= 3) {
        cdValues.forEach(v => v.style.color = 'var(--high)');
    } else if (days <= 7) {
        cdValues.forEach(v => v.style.color = 'var(--moderate)');
    }
}

// Update countdown every minute
setInterval(updateCountdown, 60000);

// ─── Vibe Check ─────────────────────────────────────────
const vibeEmojis = ['', '😢', '😞', '😟', '😔', '😐', '🙂', '😊', '😄', '😁', '🤩'];

const vibeSlider = document.getElementById('vibe-slider');
const vibeEmoji = document.getElementById('vibe-emoji');

vibeSlider.addEventListener('input', () => {
    const val = parseInt(vibeSlider.value);
    vibeEmoji.textContent = vibeEmojis[val];

    // Change slider track gradient position
    const percent = ((val - 1) / 9) * 100;
    vibeSlider.style.setProperty('--val', percent + '%');
});

document.getElementById('submit-vibe').addEventListener('click', async () => {
    const score = parseInt(vibeSlider.value);

    try {
        const res = await fetch('/api/mood', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ score })
        });

        if (res.ok) {
            showToast(`Mood logged: ${vibeEmojis[score]} (${score}/10)`);
            document.getElementById('last-vibe').textContent = `Last logged: ${vibeEmojis[score]} ${score}/10`;

            // Refresh pulse score with new mood data
            setTimeout(() => {
                loadPulseScore();
                loadGreeting();
            }, 500);
        }
    } catch (e) {
        showToast('Failed to log mood', 'error');
    }
});

// ─── Stress Forecast ────────────────────────────────────
async function loadForecast() {
    try {
        const res = await fetch('/api/forecast');
        const data = await res.json();
        renderForecast(data.forecast);
    } catch (e) {
        console.error('Failed to load forecast:', e);
    }
}

function renderForecast(forecast) {
    const container = document.getElementById('forecast-list');
    const empty = document.getElementById('forecast-empty');

    if (!forecast || forecast.length === 0) {
        container.innerHTML = '';
        empty.style.display = 'block';
        return;
    }

    empty.style.display = 'none';

    container.innerHTML = forecast.map(item => {
        const redZoneClass = item.is_red_zone ? 'red-zone' : '';
        const badge = item.is_red_zone ? '<span class="stress-badge stress-critical" style="margin-left:auto;">🔴 RED ZONE</span>' : '';

        return `
            <div class="forecast-item ${redZoneClass}">
                <div class="forecast-days">
                    <span class="forecast-days-value">${Math.round(item.days_remaining)}</span>
                    <span class="forecast-days-label">days</span>
                </div>
                <div class="forecast-info">
                    <div class="forecast-name">${escapeHtml(item.name)}</div>
                    <div class="forecast-type">${item.task_type} · ${Math.round(item.weight * 100)}% weight</div>
                </div>
                ${badge}
            </div>
        `;
    }).join('');
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// ─── Initialize ─────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    loadGreeting();
    loadPulseScore();
    loadCountdown();
    loadForecast();
});
