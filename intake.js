/**
 * intake.js — Intelligent Intake Page
 * Handles academic task CRUD and semester stress heatmap
 */

// ─── Toast Notification ─────────────────────────────────
function showToast(message, type = 'success') {
    const toast = document.getElementById('toast');
    toast.textContent = message;
    toast.className = `toast ${type} show`;
    setTimeout(() => toast.classList.remove('show'), 3000);
}

// ─── Load Tasks ─────────────────────────────────────────
async function loadTasks() {
    try {
        const res = await fetch('/api/tasks');
        const data = await res.json();
        renderTasks(data.tasks);
        loadHeatmap();
    } catch (e) {
        console.error('Failed to load tasks:', e);
    }
}

function renderTasks(tasks) {
    const list = document.getElementById('task-list');
    const empty = document.getElementById('task-empty');
    const count = document.getElementById('task-count');

    if (!tasks || tasks.length === 0) {
        list.innerHTML = '';
        empty.style.display = 'block';
        count.textContent = '0 tasks';
        return;
    }

    empty.style.display = 'none';
    count.textContent = `${tasks.length} task${tasks.length !== 1 ? 's' : ''}`;

    const typeEmojis = {
        assignment: '📄', exam: '📝', project: '🔧',
        quiz: '❓', presentation: '🎤', lab: '🔬'
    };

    list.innerHTML = tasks.map(task => {
        const daysLeft = Math.ceil((new Date(task.due_date) - new Date()) / 86400000);
        const daysText = daysLeft < 0 ? 'Overdue!' : daysLeft === 0 ? 'Due today!' : `${daysLeft} days left`;
        const urgentClass = daysLeft <= 3 ? 'color:var(--critical)' : '';

        return `
            <li class="task-item ${task.completed ? 'completed' : ''}">
                <div style="font-size:1.3rem;">${typeEmojis[task.task_type] || '📌'}</div>
                <div class="task-info">
                    <div class="task-name">${escapeHtml(task.name)}</div>
                    <div class="task-meta">
                        ${task.task_type} · ${task.weight * 100}% weight · 
                        <span style="${urgentClass}">${daysText}</span>
                        · Due: ${task.due_date}
                    </div>
                </div>
                <button class="task-delete" onclick="deleteTask('${task._id}')" title="Delete task">🗑️</button>
            </li>
        `;
    }).join('');
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// ─── Add Task ───────────────────────────────────────────
document.getElementById('task-form').addEventListener('submit', async (e) => {
    e.preventDefault();

    const name = document.getElementById('task-name').value.trim();
    const taskType = document.getElementById('task-type').value;
    const weight = parseFloat(document.getElementById('task-weight').value) / 100;
    const dueDate = document.getElementById('task-due').value;
    const desc = document.getElementById('task-desc').value.trim();

    if (!name || !dueDate || isNaN(weight)) {
        showToast('Please fill in all required fields', 'error');
        return;
    }

    try {
        const res = await fetch('/api/tasks', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                name, task_type: taskType, weight, due_date: dueDate, description: desc
            })
        });

        if (res.ok) {
            showToast('✨ Task added to your academic profile!');
            document.getElementById('task-form').reset();
            loadTasks();
        } else {
            const err = await res.json();
            showToast(err.error || 'Failed to add task', 'error');
        }
    } catch (e) {
        showToast('Connection error', 'error');
    }
});

// ─── Delete Task ────────────────────────────────────────
async function deleteTask(id) {
    try {
        const res = await fetch(`/api/tasks/${id}`, { method: 'DELETE' });
        if (res.ok) {
            showToast('Task removed');
            loadTasks();
        }
    } catch (e) {
        showToast('Failed to delete', 'error');
    }
}

// ─── Heatmap ────────────────────────────────────────────
async function loadHeatmap() {
    try {
        const res = await fetch('/api/heatmap');
        const data = await res.json();
        renderHeatmap(data.heatmap);
    } catch (e) {
        console.error('Failed to load heatmap:', e);
    }
}

function renderHeatmap(heatmapData) {
    const grid = document.getElementById('heatmap-grid');
    const empty = document.getElementById('heatmap-empty');

    if (!heatmapData || heatmapData.length === 0) {
        grid.innerHTML = '';
        empty.style.display = 'block';
        return;
    }

    empty.style.display = 'none';

    // Build a full date range from today to the last heatmap date
    const today = new Date();
    today.setHours(0, 0, 0, 0);

    const lastDate = new Date(heatmapData[heatmapData.length - 1].date);
    const intensityMap = {};
    heatmapData.forEach(d => intensityMap[d.date] = d.intensity);

    let cells = '';
    let currentDate = new Date(today);

    while (currentDate <= lastDate) {
        const dateStr = currentDate.toISOString().split('T')[0];
        const intensity = intensityMap[dateStr] || 0;
        const level = intensity > 0.8 ? 5 : intensity > 0.6 ? 4 : intensity > 0.4 ? 3 : intensity > 0.2 ? 2 : intensity > 0.05 ? 1 : 0;

        const dayName = currentDate.toLocaleDateString('en', { weekday: 'short' });
        const monthDay = currentDate.toLocaleDateString('en', { month: 'short', day: 'numeric' });

        cells += `
            <div class="heatmap-cell" data-intensity="${level}" data-date="${dateStr}">
                <div class="tooltip">${dayName}, ${monthDay}<br>Stress: ${Math.round(intensity * 100)}%</div>
            </div>
        `;

        currentDate.setDate(currentDate.getDate() + 1);
    }

    grid.innerHTML = cells;
}

// ─── Set minimum date to today ──────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    const dateInput = document.getElementById('task-due');
    const today = new Date().toISOString().split('T')[0];
    dateInput.setAttribute('min', today);
    loadTasks();
});
