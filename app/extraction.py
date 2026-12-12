
import os
import json
import mimetypes
import base64
import re

from dotenv import load_dotenv
from groq import Groq

from app.schemas import HealthDocument

load_dotenv()

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise ValueError("GROQ_API_KEY not found in .env file")

client = Groq(api_key=api_key)


EXTRACTION_PROMPT = """
Analyze the uploaded health document.

Identify:
- prescription
- lab_report
- unknown

For prescriptions extract:
- Medication name
- Dose
- Schedule
- Instructions
- Exact reminder times

IMPORTANT REMINDER RULES:

1. Extract clock times only when explicitly written.
2. Return times in 24-hour HH:MM format.
3. Example: 9:00 AM becomes 09:00.
4. Example: 9:00 PM becomes 21:00.
5. Never invent reminder times.
6. Twice daily does NOT mean you can invent two times.
7. If only frequency is written, reminder_times must be [].
8. Do not convert after meals into an assumed clock time.

For lab reports extract:
- Test name
- Value
- Unit
- Reference range
- Report date

Other instructions:
- Lifestyle advice
- Follow-up instructions

Never diagnose or provide medical advice.

Never invent missing information.
Use null for unclear fields.
Do not treat placeholders as actual medicines.

Return valid JSON only.

Required structure:

{
  "document_type": "prescription",
  "medications": [
    {
      "name": null,
      "dose": null,
      "schedule": null,
      "instructions": null,
      "reminder_times": [],
      "needs_review": true
    }
  ],
  "lab_results": [],
  "other_instructions": [],
  "uncertain_fields": [],
  "needs_review": true
}
"""


def extract_health_document(image_path: str):

    mime_type, _ = mimetypes.guess_type(image_path)

    if not mime_type or not mime_type.startswith("image/"):
        raise ValueError("Unsupported image format")

    with open(image_path, "rb") as image_file:
        image_bytes = image_file.read()

    base64_image = base64.b64encode(image_bytes).decode("utf-8")

    image_url = f"data:{mime_type};base64,{base64_image}"

    response = client.chat.completions.create(
        model="qwen/qwen3.8-27b",
        messages=[
            {
                "role": "system",
                "content": EXTRACTION_PROMPT
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": "Extract this health document."
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": image_url
                        }
                    }
                ]
            }
        ],
        response_format={"type": "json_object"},
        temperature=0,
        max_completion_tokens=4096
    )

    response_text = response.choices[0].message.content

    if not response_text:
        return None

    return validate_extraction(response_text)


def validate_extraction(response_text: str):

    try:
        data = json.loads(response_text)

        if isinstance(data, list):
            if not data:
                return None
            data = data[0]

        if not isinstance(data, dict):
            return None

        validated = HealthDocument.model_validate(data)

        for med in validated.medications:

            # Validate exact clock times
            valid_times = []

            for value in med.reminder_times:

                if not isinstance(value, str):
                    continue

                if not re.fullmatch(r"\d{2}:\d{2}", value):
                    continue

                hour, minute = map(int, value.split(":"))

                if 0 <= hour <= 23 and 0 <= minute <= 59:
                    valid_times.append(value)

            med.reminder_times = list(set(valid_times))

            # Check missing medicine details
            for field in ("name", "dose", "schedule"):

                value = getattr(med, field)

                if not value or not value.strip():
                    med.needs_review = True
                    validated.needs_review = True

        if (
            validated.document_type == "prescription"
            and not validated.medications
        ):
            validated.needs_review = True

        return validated.model_dump()

    except Exception as e:
        print("Extraction validation error:", str(e))
        return None
