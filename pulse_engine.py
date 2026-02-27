"""
Pulse Score Algorithm and Stress Engine for Academic Pulse AI.

Core Formula: S = (W × 1/T) + M
Where:
  W = Academic weight (0.0 - 1.0)
  T = Days remaining until deadline
  M = Inverse mood score (0.0 - 1.0, higher = worse mood)
"""

from datetime import datetime, timedelta
from database import get_active_academic_tasks, get_latest_mood


def calculate_pulse_score():
    """
    Calculate the current Pulse Score based on active tasks and mood.
    Returns a dict with score (0-1), level, and contributing factors.
    """
    tasks = get_active_academic_tasks()
    mood_entry = get_latest_mood()

    # Inverse mood: mood is 1-10 (10=best), we invert to 0-1 (1=worst)
    if mood_entry:
        mood_inverse = 1.0 - (mood_entry["score"] / 10.0)
    else:
        mood_inverse = 0.5  # Default neutral

    if not tasks:
        # No tasks, score is just mood
        score = mood_inverse * 0.5
        return {
            "score": round(min(score, 1.0), 3),
            "level": _score_level(score),
            "mood_score": mood_entry["score"] if mood_entry else 5,
            "mood_inverse": round(mood_inverse, 3),
            "active_tasks": 0,
            "nearest_deadline": None,
            "top_stressor": None
        }

    now = datetime.utcnow()
    task_scores = []

    for task in tasks:
        try:
            due = datetime.strptime(task["due_date"], "%Y-%m-%d")
        except (ValueError, KeyError):
            continue

        days_remaining = (due - now).total_seconds() / 86400.0
        if days_remaining < 0.1:
            days_remaining = 0.1  # Prevent division by zero, overdue = max stress

        weight = float(task.get("weight", 0.5))
        task_stress = weight * (1.0 / days_remaining)
        task_scores.append({
            "name": task["name"],
            "weight": weight,
            "days_remaining": round(days_remaining, 1),
            "stress_contribution": round(task_stress, 4)
        })

    # Aggregate: take the max task stress + mood factor
    if task_scores:
        task_scores.sort(key=lambda x: x["stress_contribution"], reverse=True)
        max_task_stress = task_scores[0]["stress_contribution"]
        # Normalize task stress to 0-1 range (cap at 1)
        normalized_task = min(max_task_stress, 1.0)
        score = (normalized_task * 0.7) + (mood_inverse * 0.3)
    else:
        score = mood_inverse * 0.5

    score = round(min(score, 1.0), 3)

    # Find nearest deadline
    nearest = min(tasks, key=lambda t: t.get("due_date", "9999-12-31"))

    return {
        "score": score,
        "level": _score_level(score),
        "mood_score": mood_entry["score"] if mood_entry else 5,
        "mood_inverse": round(mood_inverse, 3),
        "active_tasks": len(tasks),
        "nearest_deadline": nearest.get("name"),
        "nearest_due_date": nearest.get("due_date"),
        "top_stressor": task_scores[0]["name"] if task_scores else None,
        "task_breakdown": task_scores[:5],  # Top 5 stressors
        "sanctuary_mode": score > 0.8
    }


def _score_level(score):
    """Classify stress level from score."""
    if score > 0.8:
        return "critical"
    elif score > 0.6:
        return "high"
    elif score > 0.4:
        return "moderate"
    elif score > 0.2:
        return "mild"
    else:
        return "calm"


def get_heatmap_data():
    """
    Generate a semester-long stress heatmap.
    Returns a list of {date, intensity} for each day with predicted stress.
    """
    tasks = get_active_academic_tasks()
    if not tasks:
        return []

    now = datetime.utcnow()
    # Look ahead 120 days (roughly a semester)
    heatmap = {}

    for task in tasks:
        try:
            due = datetime.strptime(task["due_date"], "%Y-%m-%d")
        except (ValueError, KeyError):
            continue

        weight = float(task.get("weight", 0.5))

        # Stress ramps up in the 14 days before deadline
        for days_before in range(14, -1, -1):
            date = due - timedelta(days=days_before)
            date_str = date.strftime("%Y-%m-%d")

            if date < now - timedelta(days=1):
                continue

            days_remaining = max(days_before, 0.1)
            intensity = weight * (1.0 / days_remaining) * 0.5
            intensity = min(intensity, 1.0)

            if date_str in heatmap:
                heatmap[date_str] = min(heatmap[date_str] + intensity, 1.0)
            else:
                heatmap[date_str] = intensity

    # Convert to sorted list
    result = [
        {"date": d, "intensity": round(v, 3)}
        for d, v in sorted(heatmap.items())
    ]
    return result


def get_stress_forecast():
    """
    Identify upcoming Red Zones — periods of peak stress.
    Returns upcoming high-stress events with countdown.
    """
    tasks = get_active_academic_tasks()
    now = datetime.utcnow()
    forecast = []

    for task in tasks:
        try:
            due = datetime.strptime(task["due_date"], "%Y-%m-%d")
        except (ValueError, KeyError):
            continue

        days_remaining = (due - now).total_seconds() / 86400.0
        if days_remaining < 0:
            days_remaining = 0

        weight = float(task.get("weight", 0.5))
        urgency = weight * (1.0 / max(days_remaining, 0.1))

        forecast.append({
            "name": task["name"],
            "task_type": task.get("task_type", "task"),
            "due_date": task["due_date"],
            "days_remaining": round(days_remaining, 1),
            "weight": weight,
            "urgency": round(min(urgency, 1.0), 3),
            "is_red_zone": urgency > 0.5 or days_remaining <= 3
        })

    forecast.sort(key=lambda x: x["urgency"], reverse=True)
    return forecast


def get_context_greeting():
    """
    Generate a context-aware greeting based on current state.
    """
    pulse = calculate_pulse_score()
    mood_entry = get_latest_mood()
    tasks = get_active_academic_tasks()

    mood_score = mood_entry["score"] if mood_entry else 5

    if pulse["score"] > 0.8:
        if pulse["top_stressor"]:
            return {
                "greeting": f"I see you have '{pulse['top_stressor']}' coming up soon. That's a big one. Let's take it one step at a time — you don't have to do it all right now.",
                "tone": "empathetic",
                "suggestion": "Consider starting with the Sanctuary for a moment of calm, then head to The Forge to break it down."
            }
        return {
            "greeting": "Things feel intense right now. That's completely valid. Let's breathe first, then plan.",
            "tone": "empathetic",
            "suggestion": "Try the breathing exercise in the Sanctuary."
        }
    elif pulse["score"] > 0.6:
        if pulse["nearest_deadline"]:
            return {
                "greeting": f"Your next deadline is '{pulse['nearest_deadline']}' on {pulse.get('nearest_due_date', 'soon')}. You've got this — let's make a plan.",
                "tone": "supportive",
                "suggestion": "Head to The Forge to break this into manageable pieces."
            }
        return {
            "greeting": "Stress is building a bit. A good time to plan ahead and stay on top of things.",
            "tone": "supportive",
            "suggestion": "Review your upcoming tasks and adjust your plan."
        }
    elif mood_score <= 4:
        return {
            "greeting": "It sounds like today is a tough day. That's okay — not every day has to be great.",
            "tone": "compassionate",
            "suggestion": "The Sanctuary is here whenever you need it."
        }
    else:
        return {
            "greeting": "You're in a good place right now. Great time to get ahead on upcoming work!",
            "tone": "encouraging",
            "suggestion": "Check The Forge to knock out some tasks while you're feeling good."
        }
