"""
Academic Pulse AI — Flask Backend
AI-Enabled Mental Health Support Platform for Students
"""

from flask import Flask, render_template, request, jsonify, redirect, url_for
from database import (
    init_db, add_academic_task, get_all_academic_tasks,
    get_active_academic_tasks, delete_academic_task,
    log_mood, get_latest_mood, get_mood_history,
    add_forge_task, get_forge_tasks, complete_forge_task,
    get_chat_history
)
from pulse_engine import (
    calculate_pulse_score, get_heatmap_data,
    get_stress_forecast, get_context_greeting
)
from cbt_engine import get_cbt_response
import random

app = Flask(__name__)


# ─── Page Routes ──────────────────────────────────────────────────

@app.route("/")
def index():
    return redirect(url_for("intake"))


@app.route("/intake")
def intake():
    return render_template("intake.html", active_page="intake")


@app.route("/dashboard")
def dashboard():
    return render_template("dashboard.html", active_page="dashboard")


@app.route("/sanctuary")
def sanctuary():
    return render_template("sanctuary.html", active_page="sanctuary")


@app.route("/forge")
def forge():
    return render_template("forge.html", active_page="forge")


# ─── Academic Tasks API ───────────────────────────────────────────

@app.route("/api/tasks", methods=["GET"])
def api_get_tasks():
    tasks = get_all_academic_tasks()
    return jsonify({"tasks": tasks})


@app.route("/api/tasks", methods=["POST"])
def api_add_task():
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided"}), 400

    required = ["name", "task_type", "weight", "due_date"]
    for field in required:
        if field not in data:
            return jsonify({"error": f"Missing field: {field}"}), 400

    task = add_academic_task(
        name=data["name"],
        task_type=data["task_type"],
        weight=data["weight"],
        due_date=data["due_date"],
        description=data.get("description", "")
    )
    return jsonify({"task": task, "message": "Task added successfully"}), 201


@app.route("/api/tasks/<task_id>", methods=["DELETE"])
def api_delete_task(task_id):
    success = delete_academic_task(task_id)
    if success:
        return jsonify({"message": "Task deleted"})
    return jsonify({"error": "Task not found"}), 404


# ─── Mood API ─────────────────────────────────────────────────────

@app.route("/api/mood", methods=["POST"])
def api_log_mood():
    data = request.get_json()
    if not data or "score" not in data:
        return jsonify({"error": "Mood score required"}), 400

    score = int(data["score"])
    if score < 1 or score > 10:
        return jsonify({"error": "Score must be 1-10"}), 400

    entry = log_mood(score, data.get("note", ""))
    return jsonify({"mood": entry, "message": "Mood logged"})


@app.route("/api/mood/history", methods=["GET"])
def api_mood_history():
    entries = get_mood_history()
    return jsonify({"history": entries})


# ─── Pulse Score API ──────────────────────────────────────────────

@app.route("/api/pulse-score", methods=["GET"])
def api_pulse_score():
    pulse = calculate_pulse_score()
    return jsonify(pulse)


@app.route("/api/heatmap", methods=["GET"])
def api_heatmap():
    data = get_heatmap_data()
    return jsonify({"heatmap": data})


@app.route("/api/forecast", methods=["GET"])
def api_forecast():
    forecast = get_stress_forecast()
    return jsonify({"forecast": forecast})


@app.route("/api/greeting", methods=["GET"])
def api_greeting():
    greeting = get_context_greeting()
    return jsonify(greeting)


# ─── Chat API ─────────────────────────────────────────────────────

@app.route("/api/chat", methods=["POST"])
def api_chat():
    data = request.get_json()
    if not data or "message" not in data:
        return jsonify({"error": "Message required"}), 400

    response = get_cbt_response(data["message"])
    return jsonify(response)


@app.route("/api/chat/history", methods=["GET"])
def api_chat_history():
    history = get_chat_history()
    return jsonify({"history": history})


# ─── Forge (Micro-Tasker) API ─────────────────────────────────────

@app.route("/api/forge/tasks", methods=["GET"])
def api_get_forge_tasks():
    goal = request.args.get("goal")
    tasks = get_forge_tasks(goal)
    return jsonify({"tasks": tasks})


@app.route("/api/forge/tasks", methods=["POST"])
def api_create_forge_tasks():
    data = request.get_json()
    if not data or "goal" not in data:
        return jsonify({"error": "Goal required"}), 400

    goal = data["goal"]
    duration = data.get("duration", 15)

    # Auto-split into micro-tasks
    subtasks = data.get("subtasks", [])
    if not subtasks:
        # Generate generic subtasks if none provided
        subtasks = [
            f"Research and gather materials for: {goal}",
            f"Create an outline for: {goal}",
            f"Work on the first section of: {goal}",
            f"Continue working on: {goal}",
            f"Review and refine: {goal}",
            f"Final polish and submission prep: {goal}",
        ]

    created = []
    for i, task_name in enumerate(subtasks):
        task = add_forge_task(goal, task_name, duration, i)
        created.append(task)

    return jsonify({
        "tasks": created,
        "message": f"Created {len(created)} micro-tasks for '{goal}'"
    }), 201


@app.route("/api/forge/tasks/<task_id>", methods=["PUT"])
def api_complete_forge_task(task_id):
    success = complete_forge_task(task_id)
    if success:
        return jsonify({"message": "Task completed! Great work! 🌟"})
    return jsonify({"error": "Task not found"}), 404


# ─── Ghost Mode API ──────────────────────────────────────────────

@app.route("/api/ghost-count", methods=["GET"])
def api_ghost_count():
    # Simulated peer presence — varies realistically
    base = random.randint(80, 250)
    return jsonify({
        "count": base,
        "message": f"{base} students are studying right now"
    })


# ─── Run ──────────────────────────────────────────────────────────

if __name__ == "__main__":
    init_db()
    print("\n🌐 Academic Pulse AI is running!")
    print("   Open http://localhost:5000 in your browser\n")
    app.run(debug=True, port=5000)
