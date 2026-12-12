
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


EMERGENCY_MESSAGE = (
    "This may be a medical emergency. "
    "Please seek emergency medical help immediately. "
    "In India, call 112 or visit the nearest emergency department. "
    "Do not wait for an AI response."
)


SAFETY_MESSAGE = (
    "I can provide general health information, "
    "but I cannot diagnose diseases or prescribe medicines. "
    "Please consult a qualified doctor for medical decisions."
)


def check_emergency(message: str) -> bool:

    if not message:
        return False

    text = message.lower()

    return any(
        keyword in text
        for keyword in EMERGENCY_KEYWORDS
    )


def apply_safety_rules(message: str) -> str:

    if check_emergency(message):
        return EMERGENCY_MESSAGE

    return SAFETY_MESSAGE
