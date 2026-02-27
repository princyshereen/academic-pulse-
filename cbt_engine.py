"""
CBT-Style Response Engine for Academic Pulse AI.

Provides rule-based Cognitive Behavioral Therapy responses with:
- Pattern matching for common student stress themes
- CBT reframing techniques
- Crisis detection (regex-based safety layer)
- Context-aware responses incorporating academic deadlines
"""

import re
import random
from datetime import datetime
from database import get_chat_history, save_chat_message
from pulse_engine import calculate_pulse_score, get_stress_forecast

# ─── Crisis Detection Patterns ────────────────────────────────────

CRISIS_PATTERNS = [
    r'\b(kill\s*(my)?self|suicide|suicidal)\b',
    r'\b(want\s*to\s*die|wanna\s*die|wish\s*i\s*was\s*dead)\b',
    r'\b(end\s*(my|it\s*all)|no\s*reason\s*to\s*live)\b',
    r'\b(self[- ]?harm|cut(ting)?\s*myself|hurt(ing)?\s*myself)\b',
    r'\b(don\'?t\s*want\s*to\s*(be\s*here|exist|live))\b',
    r'\b(overdose|jump\s*off|hang\s*myself)\b',
]

CRISIS_RESPONSE = {
    "message": "I hear you, and I want you to know that what you're feeling matters. You're not alone in this. Please reach out to someone who can help right now.",
    "resources": [
        {"name": "National Suicide Prevention Lifeline", "contact": "988 (call or text)", "available": "24/7"},
        {"name": "Crisis Text Line", "contact": "Text HOME to 741741", "available": "24/7"},
        {"name": "SAMHSA Helpline", "contact": "1-800-662-4357", "available": "24/7"},
        {"name": "International Association for Suicide Prevention", "contact": "https://www.iasp.info/resources/Crisis_Centres/", "available": "Directory"},
    ],
    "is_crisis": True,
    "tone": "urgent_care"
}


# ─── CBT Response Templates ──────────────────────────────────────

# Theme: Deadline Anxiety
DEADLINE_PATTERNS = [
    r'\b(deadline|due\s*date|submit|submission|hand\s*in)\b',
    r'\b(running\s*out\s*of\s*time|no\s*time|last\s*minute)\b',
    r'\b(procrastinat|putting\s*off|haven\'?t\s*started)\b',
    r'\b(behind\s*schedule|falling\s*behind|late)\b',
]

DEADLINE_RESPONSES = [
    {
        "message": "It sounds like a deadline is weighing on you. Let's pause and look at this clearly — what's the *smallest* step you could take right now to move forward?",
        "technique": "behavioral_activation",
        "followup": "Sometimes our brain makes the task seem bigger than it is. What would 15 focused minutes look like?"
    },
    {
        "message": "Deadline pressure can make everything feel urgent. But not everything is equally important. What's the one thing that would make you feel most relieved to finish?",
        "technique": "prioritization",
        "followup": "Let's focus on just that one piece. The rest can wait."
    },
    {
        "message": "I notice you're worried about a deadline. That worry is actually useful — it means you care about doing well. Can we turn that energy into a small action plan?",
        "technique": "cognitive_reframing",
        "followup": "Try the Forge to break your task into 15-minute sprints."
    },
]

# Theme: Grade Anxiety / Perfectionism
GRADE_PATTERNS = [
    r'\b(fail(ing|ed)?|flunk|bomb(ed)?)\b',
    r'\b(grade|marks?|score|GPA|percentage)\b',
    r'\b(not\s*good\s*enough|perfect|imperfect)\b',
    r'\b(disappoint|let\s*down|mess(ed)?\s*up)\b',
    r'\b(stupid|dumb|idiot|can\'?t\s*do\s*(this|anything))\b',
]

GRADE_RESPONSES = [
    {
        "message": "It sounds like you're being really hard on yourself right now. Let me ask — if your best friend was in this same situation, what would you tell them?",
        "technique": "perspective_taking",
        "followup": "You deserve that same compassion from yourself."
    },
    {
        "message": "One grade or one assignment doesn't define your ability or your worth. What evidence do you have that you *are* capable? Think about past successes, even small ones.",
        "technique": "evidence_gathering",
        "followup": "Your worth isn't measured by a number on a paper."
    },
    {
        "message": "The thought 'I'm going to fail' feels very real right now. But thoughts aren't facts. What's the *actual* evidence for and against this thought?",
        "technique": "thought_challenging",
        "followup": "Often, when we examine the evidence, things look less hopeless than our anxiety suggests."
    },
]

# Theme: Burnout / Exhaustion
BURNOUT_PATTERNS = [
    r'\b(exhaust(ed|ing)|burnt?\s*out|tired|drained)\b',
    r'\b(can\'?t\s*(take|handle|cope|do)\s*(it|this|anymore))\b',
    r'\b(overwhelm(ed|ing)|too\s*much|swamp(ed)?)\b',
    r'\b(no\s*(energy|motivation)|give\s*up|what\'?s\s*the\s*point)\b',
]

BURNOUT_RESPONSES = [
    {
        "message": "Feeling overwhelmed is your mind's way of saying it needs a break. That's not weakness — that's wisdom. When was the last time you took a real rest?",
        "technique": "validation",
        "followup": "Even 10 minutes of something non-academic can help reset your mind."
    },
    {
        "message": "It sounds like you've been pushing hard for a while. Burnout doesn't mean you're not trying enough — it means you've been trying too hard without enough recovery.",
        "technique": "psychoeducation",
        "followup": "What's one small thing that usually makes you feel a tiny bit better?"
    },
    {
        "message": "You don't have to do everything today. Let's think about what's truly urgent vs. what can wait. Your brain works better when it has permission to rest.",
        "technique": "permission_giving",
        "followup": "Try the breathing exercise — sometimes your body needs to relax before your mind can."
    },
]

# Theme: General Anxiety / Worry
ANXIETY_PATTERNS = [
    r'\b(anxi(ous|ety)|worry|worrie[ds]|nervous|panic)\b',
    r'\b(can\'?t\s*(sleep|focus|concentrate|think|breathe))\b',
    r'\b(stress(ed|ful)?|tense|racing\s*(thoughts?|mind))\b',
    r'\b(scared|afraid|fear|dread)\b',
]

ANXIETY_RESPONSES = [
    {
        "message": "Anxiety often comes from trying to control things we can't predict. Right now, in this moment — are you safe? Let's ground ourselves in what's real and present.",
        "technique": "grounding",
        "followup": "Try this: Name 5 things you can see, 4 you can touch, 3 you can hear, 2 you can smell, and 1 you can taste."
    },
    {
        "message": "Your anxiety is trying to protect you, even if it feels uncomfortable. Let's acknowledge it without fighting it. What specific thought is driving this feeling?",
        "technique": "acceptance",
        "followup": "Once we name the thought, we can gently examine whether it's completely accurate."
    },
    {
        "message": "When anxiety hits, everything feels urgent and catastrophic. Let's slow down. On a scale of 1-10, how likely is the worst-case scenario you're imagining?",
        "technique": "decatastrophizing",
        "followup": "Most of the time, our feared outcomes are much less likely than anxiety makes them seem."
    },
]

# Theme: Loneliness / Isolation
LONELINESS_PATTERNS = [
    r'\b(alone|lonely|isolat(ed|ion)|no\s*(one|friends))\b',
    r'\b(nobody\s*(cares|understands)|all\s*alone)\b',
    r'\b(left\s*out|don\'?t\s*belong|misfit)\b',
]

LONELINESS_RESPONSES = [
    {
        "message": "Feeling alone, especially during stressful academic periods, is more common than you might think. Right now, other students are going through similar struggles.",
        "technique": "normalization",
        "followup": "Check the Ghost Mode counter — you're not as alone as it feels."
    },
    {
        "message": "Isolation can make every problem feel bigger. You reaching out here shows courage. What's one small connection you could make today — even just a text to someone?",
        "technique": "behavioral_experiment",
        "followup": "Connection doesn't have to be deep to be healing. Even small interactions count."
    },
]

# Default / General responses
GENERAL_RESPONSES = [
    {
        "message": "Thank you for sharing that with me. Tell me more about what's on your mind — I'm here to listen without judgment.",
        "technique": "active_listening",
        "followup": "Sometimes just putting thoughts into words can help make them clearer."
    },
    {
        "message": "I hear you. It sounds like a lot is going on right now. What feels like the biggest weight on your shoulders?",
        "technique": "exploration",
        "followup": "Let's focus on one thing at a time."
    },
    {
        "message": "It's brave to talk about how you're feeling. What would make today even just slightly better for you?",
        "technique": "solution_focused",
        "followup": "Small improvements add up more than we realize."
    },
]


def detect_crisis(text):
    """Check if the message contains crisis/self-harm indicators."""
    text_lower = text.lower()
    for pattern in CRISIS_PATTERNS:
        if re.search(pattern, text_lower):
            return True
    return False


def get_response_theme(text):
    """Determine the dominant emotional theme from user input."""
    text_lower = text.lower()

    theme_checks = [
        (DEADLINE_PATTERNS, "deadline"),
        (GRADE_PATTERNS, "grades"),
        (BURNOUT_PATTERNS, "burnout"),
        (ANXIETY_PATTERNS, "anxiety"),
        (LONELINESS_PATTERNS, "loneliness"),
    ]

    scores = {}
    for patterns, theme in theme_checks:
        score = sum(1 for p in patterns if re.search(p, text_lower))
        if score > 0:
            scores[theme] = score

    if not scores:
        return "general"

    return max(scores, key=scores.get)


def get_cbt_response(user_message):
    """
    Generate a CBT-style response to the user's message.
    Returns a response dict with message, technique, and metadata.
    """
    # 1. Check for crisis
    if detect_crisis(user_message):
        save_chat_message("user", user_message, is_crisis=True)
        save_chat_message("assistant", CRISIS_RESPONSE["message"], is_crisis=True)
        return CRISIS_RESPONSE

    # 2. Determine theme
    theme = get_response_theme(user_message)

    # 3. Select response
    response_map = {
        "deadline": DEADLINE_RESPONSES,
        "grades": GRADE_RESPONSES,
        "burnout": BURNOUT_RESPONSES,
        "anxiety": ANXIETY_RESPONSES,
        "loneliness": LONELINESS_RESPONSES,
        "general": GENERAL_RESPONSES,
    }

    responses = response_map.get(theme, GENERAL_RESPONSES)
    response = random.choice(responses)

    # 4. Add context if available
    try:
        pulse = calculate_pulse_score()
        if pulse["score"] > 0.7 and pulse["top_stressor"]:
            response = dict(response)  # Copy to avoid mutation
            response["context"] = f"I also notice your '{pulse['top_stressor']}' is coming up soon. Let's make sure you have a plan for it."
    except Exception:
        pass

    # 5. Save to chat history
    save_chat_message("user", user_message)
    save_chat_message("assistant", response["message"])

    return {
        "message": response["message"],
        "technique": response["technique"],
        "followup": response.get("followup", ""),
        "context": response.get("context", ""),
        "theme": theme,
        "is_crisis": False,
        "tone": "therapeutic"
    }
