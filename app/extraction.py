
import os
import json
import mimetypes
import base64

from dotenv import load_dotenv
from groq import Groq

from app.schemas import HealthDocument


# Load environment variables
load_dotenv()

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise ValueError("GROQ_API_KEY not found in .env file")


# Initialize Groq client
client = Groq(api_key=api_key)


# Extraction prompt
EXTRACTION_PROMPT = """
Analyze the uploaded health document.

Identify whether it is:
- prescription
- lab_report
- unknown

Extract visible information into the required JSON schema.

For prescriptions, extract:
- Medication name
- Dose or strength exactly as written
- Schedule exactly as written
- Instructions

For lab reports, extract:
- Test name
- Result value
- Unit
- Reference range
- Report date

For other instructions, extract:
- Lifestyle advice
- General instructions
- Follow-up instructions

Rules:
- Never guess missing or unclear information.
- Never treat template placeholders as actual values.
- Examples of placeholders: [Drug Name], [Strength],
  [Dosage form], Dr., Patient Name.
- If a medicine name is unclear, use null.
- If dose or schedule is unclear, use null.
- If important information is missing, set needs_review to true.
- Add unclear fields to uncertain_fields.
- Do not create medicines from random numbers.
- Preserve the original written information.
- Do not provide medical advice.

IMPORTANT EXTRACTION RULES:

- Only actual medicines should be added to medications.
- Do not treat lifestyle advice as medication.
- Do not treat follow-up dates as medication.
- Instructions such as "drink plenty of fluids"
  or "avoid cold drinks" belong in other_instructions.
- Keep medicine name, strength and dosage form separate.
- Do not invent missing information.
- If a numbered entry contains advice instead of a medicine,
  add it to other_instructions.

Return a single JSON object, not a list.

IMPORTANT:
- Inspect every numbered medicine entry separately.
- Do not skip an entry just because some fields are unclear.
- Create one medication object for each identifiable medicine.
- Use null for unreadable fields.
- Do not create medication entries from headings,
  random numbers or unrelated text.
- If no medicine entry can be identified, return an empty list
  and set needs_review to true.
- If a numbered entry contains only template placeholders,
  do not treat them as actual medication information.
- If a medicine name is identifiable but some fields are missing,
  create the medication object and set missing fields to null.
- Never invent medication names or strengths.
- Preserve the complete Sig text exactly as written.

Required JSON structure:
{
    "document_type": "prescription",
    "medications": [
        {
            "name": null,
            "dose": null,
            "schedule": null,
            "instructions": null,
            "needs_review": true
        }
    ],
    "lab_results": [],
    "other_instructions": [],
    "uncertain_fields": [],
    "needs_review": true
}

Return valid JSON only.
"""


def extract_health_document(image_path: str):

    mime_type, _ = mimetypes.guess_type(image_path)

    if not mime_type or not mime_type.startswith("image/"):
        raise ValueError("Unsupported image format")

    # Read image
    with open(image_path, "rb") as image_file:
        image_bytes = image_file.read()

    # Convert image to Base64
    base64_image = base64.b64encode(image_bytes).decode("utf-8")

    # Create image data URL
    image_url = f"data:{mime_type};base64,{base64_image}"

    # Send image and prompt to Groq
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
                        "text": "Extract the information from this health document."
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
        print("Groq returned an empty response")
        return None

    return validate_extraction(response_text)


def validate_extraction(response_text: str):

    try:
        data = json.loads(response_text)

        # Handle unexpected list response
        if isinstance(data, list):
            if not data:
                raise ValueError("Groq returned an empty list")

            data = data[0]

        if not isinstance(data, dict):
            raise ValueError("Expected a JSON object")

        # Validate using Pydantic
        validated_data = HealthDocument.model_validate(data)

        # Check prescription data
        if validated_data.document_type == "prescription":

            if not validated_data.medications:
                validated_data.needs_review = True

        # Check each medication
        for med in validated_data.medications:

            placeholder_values = {
                "[Drug Name]",
                "[Strength]",
                "[Dosage form]",
                "Drug Name",
                "Strength",
                "Dosage form"
            }

            for field in ("name", "dose", "schedule"):

                value = getattr(med, field)

                is_missing = (
                    not value
                    or value.strip().lower() in {
                        item.lower() for item in placeholder_values
                    }
                )

                if is_missing:

                    if value:
                        setattr(med, field, None)

                    med.needs_review = True
                    validated_data.needs_review = True

                    marker = f"medications.{field}"

                    if marker not in validated_data.uncertain_fields:
                        validated_data.uncertain_fields.append(marker)

        # Final output
        return validated_data.model_dump()

    except Exception as e:
        print("Validation error:", e)
        return None
