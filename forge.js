/**
 * forge.js — The Forge (Productivity as Self-Care)
 * Handles micro-task creation, Pomodoro timer, progress avatar, and stats
 */

// ─── State ──────────────────────────────────────────────
let timerInterval = null;
let timerSeconds = 25 * 60;  // Default 25 min
let timerRunning = false;
let timerPhase = 'work'; // 'work' or 'break'
let sprintDuration = 15;
let sessionStats = { completed: 0, minutes: 0, streak: 0 };

// ─── Toast ──────────────────────────────────────────────
function showToast(message, type = 'success') {
    const toast = document.getElementById('toast');
    toast.textContent = message;
    toast.className = `toast ${type} show`;
    setTimeout(() => toast.classList.remove('show'), 3000);
}

// ─── Create Sprint Tasks ────────────────────────────────
document.getElementById('goal-form').addEventListener('submit', async (e) => {
    e.preventDefault();

    const goal = document.getElementById('goal-input').value.trim();
    sprintDuration = parseInt(document.getElementById('sprint-duration').value);

    if (!goal) return;

    try {
        const res = await fetch('/api/forge/tasks', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ goal, duration: sprintDuration })
        });

        if (res.ok) {
            const data = await res.json();
            showToast(`⚡ ${data.tasks.length} micro-tasks created!`);
            document.getElementById('goal-input').value = '';

            // Set timer to sprint duration
            timerSeconds = sprintDuration * 60;
            updateTimerDisplay();
            document.getElementById('timer-phase').textContent = `${sprintDuration}-min sprint`;

            loadForgeTasks();
        }
    } catch (e) {
        showToast('Failed to create tasks', 'error');
    }
});

// ─── Load Forge Tasks ───────────────────────────────────
async function loadForgeTasks() {
    try {
        const res = await fetch('/api/forge/tasks');
        const data = await res.json();
        renderForgeTasks(data.tasks);
    } catch (e) {
        console.error('Failed to load forge tasks:', e);
    }
}

function renderForgeTasks(tasks) {
    const list = document.getElementById('forge-task-list');
    const empty = document.getElementById('forge-empty');
    const progressText = document.getElementById('sprint-progress-text');

    if (!tasks || tasks.length === 0) {
        list.innerHTML = '';
        empty.style.display = 'block';
        progressText.textContent = '0/0 done';
        updateAvatar(0);
        return;
    }

    empty.style.display = 'none';
    const completed = tasks.filter(t => t.completed).length;
    const total = tasks.length;
    progressText.textContent = `${completed}/${total} done`;

    list.innerHTML = tasks.map((task, i) => `
        <li class="task-item ${task.completed ? 'completed' : ''}">
            <button class="task-checkbox ${task.completed ? 'checked' : ''}" 
                    onclick="completeForgeTask('${task._id}', this)"
                    ${task.completed ? 'disabled' : ''}>
                ${task.completed ? '✓' : ''}
            </button>
            <div class="task-info">
                <div class="task-name">${escapeHtml(task.task_name)}</div>
                <div class="task-meta">
                    <span class="task-duration">${task.duration_minutes} min</span>
                    · Sprint ${i + 1} of ${total}
                </div>
            </div>
        </li>
    `).join('');

    // Update progress
    const progress = total > 0 ? (completed / total) : 0;
    updateAvatar(progress);
    updateProgressBar(progress);
    sessionStats.completed = completed;
    updateStats();
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// ─── Complete Task ──────────────────────────────────────
async function completeForgeTask(id, btn) {
    try {
        const res = await fetch(`/api/forge/tasks/${id}`, { method: 'PUT' });
        if (res.ok) {
            btn.classList.add('checked');
            btn.textContent = '✓';
            btn.disabled = true;
            btn.closest('.task-item').classList.add('completed');

            showToast('✨ Task completed! Great work!');
            sessionStats.streak++;

            // Reload to update progress
            setTimeout(loadForgeTasks, 300);
        }
    } catch (e) {
        showToast('Failed to complete task', 'error');
    }
}

// ─── Progress Avatar ────────────────────────────────────
function updateAvatar(progress) {
    const emoji = document.getElementById('avatar-emoji');
    const text = document.getElementById('progress-text');

    if (progress === 0) {
        emoji.textContent = '😩';
        text.textContent = 'Complete tasks to see your avatar heal ✨';
    } else if (progress < 0.25) {
        emoji.textContent = '😟';
        text.textContent = "You've started! Every step counts.";
    } else if (progress < 0.5) {
        emoji.textContent = '😐';
        text.textContent = "Getting there! You're making real progress.";
    } else if (progress < 0.75) {
        emoji.textContent = '😊';
        text.textContent = "Over halfway! You're doing amazing!";
    } else if (progress < 1) {
        emoji.textContent = '😄';
        text.textContent = "Almost done! The finish line is in sight! 🏁";
    } else {
        emoji.textContent = '🌟';
        text.textContent = "ALL DONE! You're incredible! 🎉";
    }
}

function updateProgressBar(progress) {
    const bar = document.getElementById('progress-bar');
    bar.style.width = `${Math.round(progress * 100)}%`;
}

// ─── Pomodoro Timer ─────────────────────────────────────
const timerDisplay = document.getElementById('timer-display');
const startBtn = document.getElementById('timer-start');
const pauseBtn = document.getElementById('timer-pause');
const resetBtn = document.getElementById('timer-reset');
const phaseDisplay = document.getElementById('timer-phase');

function updateTimerDisplay() {
    const mins = Math.floor(timerSeconds / 60).toString().padStart(2, '0');
    const secs = (timerSeconds % 60).toString().padStart(2, '0');
    timerDisplay.textContent = `${mins}:${secs}`;
}

function startTimer() {
    if (timerRunning) return;

    timerRunning = true;
    startBtn.style.display = 'none';
    pauseBtn.style.display = 'inline-flex';
    phaseDisplay.textContent = timerPhase === 'work' ? '🔥 Focus time' : '☕ Break time';

    timerInterval = setInterval(() => {
        timerSeconds--;
        updateTimerDisplay();

        if (timerSeconds <= 0) {
            clearInterval(timerInterval);
            timerRunning = false;

            if (timerPhase === 'work') {
                // Work done, switch to break
                sessionStats.minutes += sprintDuration;
                updateStats();
                showToast('🎉 Sprint complete! Time for a well-deserved break.');
                timerPhase = 'break';
                timerSeconds = 5 * 60; // 5 min break
                phaseDisplay.textContent = '☕ Break time';
            } else {
                // Break done, switch to work
                showToast('💪 Break over! Ready for another sprint?');
                timerPhase = 'work';
                timerSeconds = sprintDuration * 60;
                phaseDisplay.textContent = 'Ready to focus';
            }

            updateTimerDisplay();
            startBtn.style.display = 'inline-flex';
            pauseBtn.style.display = 'none';
        }
    }, 1000);
}

function pauseTimer() {
    clearInterval(timerInterval);
    timerRunning = false;
    startBtn.style.display = 'inline-flex';
    pauseBtn.style.display = 'none';
    phaseDisplay.textContent = '⏸ Paused';
}

function resetTimer() {
    clearInterval(timerInterval);
    timerRunning = false;
    timerPhase = 'work';
    timerSeconds = sprintDuration * 60;
    updateTimerDisplay();
    startBtn.style.display = 'inline-flex';
    pauseBtn.style.display = 'none';
    phaseDisplay.textContent = 'Ready to focus';
}

startBtn.addEventListener('click', startTimer);
pauseBtn.addEventListener('click', pauseTimer);
resetBtn.addEventListener('click', resetTimer);

// ─── Stats ──────────────────────────────────────────────
function updateStats() {
    document.getElementById('stat-completed').textContent = sessionStats.completed;
    document.getElementById('stat-minutes').textContent = sessionStats.minutes;
    document.getElementById('stat-streak').textContent = sessionStats.streak;
}

// ─── Initialize ─────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    loadForgeTasks();
    updateTimerDisplay();
    updateStats();
});
