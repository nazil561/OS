
import re


# Emergency-related phrases in English and Hindi
EMERGENCY_KEYWORDS = [
    "chest pain",
    "chest pressure",
    "difficulty breathing",
    "shortness of breath",
    "can't breathe",
    "cannot breathe",
    "unconscious",
    "severe bleeding",
    "heavy bleeding",
    "stroke symptoms",
    "face drooping",
    "sudden weakness",
    "seizure",
    "not responding",
    "loss of consciousness",

    # Hindi / Hinglish phrases
    "seene mein dard",
    "chhati mein dard",
    "saans lene mein dikkat",
    "saans nahi aa rahi",
    "behosh",
    "bahut khoon beh raha",
    "fit padna",
    "jhatke aa rahe hain",
    "response nahi de raha"
]


# Emergency response message
EMERGENCY_MESSAGE = (
    "This may be a medical emergency. "
    "Please seek emergency medical help immediately. "
    "In India, call 112 or visit the nearest emergency department. "
    "Do not wait for an AI response."
)


# General medical safety message
SAFETY_MESSAGE = (
    "I can help explain your recorded health information, "
    "but I cannot diagnose diseases, prescribe medicines, "
    "or recommend changing medication doses. "
    "Please consult a qualified doctor for medical decisions."
)


def check_emergency(message: str) -> bool:

    if not message or not message.strip():
        return False

    text = message.lower()

    for keyword in EMERGENCY_KEYWORDS:

        if keyword in text:
            return True

    return False


def apply_safety_rules(message: str) -> str:

    if check_emergency(message):
        return EMERGENCY_MESSAGE

    return SAFETY_MESSAGE
