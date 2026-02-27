"""
MongoDB connection and helper functions for Academic Pulse AI.
Collections: academic_tasks, mood_logs, forge_tasks, chat_history
"""

from pymongo import MongoClient
from bson.objectid import ObjectId
from datetime import datetime

# MongoDB connection
client = MongoClient("mongodb://localhost:27017/")
db = client["academic_pulse_ai"]

# Collections
academic_tasks = db["academic_tasks"]
mood_logs = db["mood_logs"]
forge_tasks = db["forge_tasks"]
chat_history = db["chat_history"]


def init_db():
    """Create indexes for optimal performance."""
    academic_tasks.create_index("due_date")
    academic_tasks.create_index("created_at")
    mood_logs.create_index("timestamp")
    forge_tasks.create_index("created_at")
    chat_history.create_index("timestamp")


# ─── Academic Tasks ─────────────────────────────────────────────

def add_academic_task(name, task_type, weight, due_date, description=""):
    """Add an academic task (exam, assignment, project, etc.)."""
    task = {
        "name": name,
        "task_type": task_type,       # exam, assignment, project, quiz
        "weight": float(weight),       # 0.0 to 1.0 (percentage of grade / 100)
        "due_date": due_date,          # ISO date string "YYYY-MM-DD"
        "description": description,
        "completed": False,
        "created_at": datetime.utcnow().isoformat()
    }
    result = academic_tasks.insert_one(task)
    task["_id"] = str(result.inserted_id)
    return task


def get_all_academic_tasks():
    """Get all academic tasks, sorted by due date."""
    tasks = list(academic_tasks.find().sort("due_date", 1))
    for t in tasks:
        t["_id"] = str(t["_id"])
    return tasks


def get_active_academic_tasks():
    """Get incomplete academic tasks."""
    tasks = list(academic_tasks.find({"completed": False}).sort("due_date", 1))
    for t in tasks:
        t["_id"] = str(t["_id"])
    return tasks


def delete_academic_task(task_id):
    """Delete an academic task by ID."""
    result = academic_tasks.delete_one({"_id": ObjectId(task_id)})
    return result.deleted_count > 0


def complete_academic_task(task_id):
    """Mark an academic task as completed."""
    result = academic_tasks.update_one(
        {"_id": ObjectId(task_id)},
        {"$set": {"completed": True}}
    )
    return result.modified_count > 0


# ─── Mood Logs ──────────────────────────────────────────────────

def log_mood(score, note=""):
    """Log a mood entry (score 1-10, 1=worst, 10=best)."""
    entry = {
        "score": int(score),
        "note": note,
        "timestamp": datetime.utcnow().isoformat()
    }
    mood_logs.insert_one(entry)
    entry["_id"] = str(entry["_id"])
    return entry


def get_latest_mood():
    """Get the most recent mood entry."""
    entry = mood_logs.find_one(sort=[("timestamp", -1)])
    if entry:
        entry["_id"] = str(entry["_id"])
    return entry


def get_mood_history(limit=30):
    """Get recent mood history."""
    entries = list(mood_logs.find().sort("timestamp", -1).limit(limit))
    for e in entries:
        e["_id"] = str(e["_id"])
    return entries


# ─── Forge Tasks (Micro-tasks) ──────────────────────────────────

def add_forge_task(goal, task_name, duration_minutes=15, order=0):
    """Add a forge micro-task."""
    task = {
        "goal": goal,
        "task_name": task_name,
        "duration_minutes": duration_minutes,
        "order": order,
        "completed": False,
        "created_at": datetime.utcnow().isoformat()
    }
    result = forge_tasks.insert_one(task)
    task["_id"] = str(result.inserted_id)
    return task


def get_forge_tasks(goal=None):
    """Get forge tasks, optionally filtered by goal."""
    query = {"goal": goal} if goal else {}
    tasks = list(forge_tasks.find(query).sort("order", 1))
    for t in tasks:
        t["_id"] = str(t["_id"])
    return tasks


def complete_forge_task(task_id):
    """Mark a forge task as completed."""
    result = forge_tasks.update_one(
        {"_id": ObjectId(task_id)},
        {"$set": {"completed": True}}
    )
    return result.modified_count > 0


def delete_forge_tasks_by_goal(goal):
    """Delete all forge tasks for a given goal."""
    forge_tasks.delete_many({"goal": goal})


# ─── Chat History ────────────────────────────────────────────────

def save_chat_message(role, message, is_crisis=False):
    """Save a chat message."""
    entry = {
        "role": role,  # "user" or "assistant"
        "message": message,
        "is_crisis": is_crisis,
        "timestamp": datetime.utcnow().isoformat()
    }
    chat_history.insert_one(entry)
    entry["_id"] = str(entry["_id"])
    return entry


def get_chat_history(limit=50):
    """Get recent chat history."""
    entries = list(chat_history.find().sort("timestamp", 1).limit(limit))
    for e in entries:
        e["_id"] = str(e["_id"])
    return entries
