
import os
import json
import httpx

from dotenv import load_dotenv
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters
)

# Load environment variables
load_dotenv()

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

if not BOT_TOKEN:
    raise ValueError("TELEGRAM_BOT_TOKEN not found in .env file")

# FastAPI backend URL
BACKEND_URL = "http://127.0.0.1:8000"


# Format extracted information into readable text
def format_extraction_result(data: dict) -> str:

    lines = []

    document_type = data.get("document_type", "unknown")

    lines.append("HEALTHMEMORY - DOCUMENT SUMMARY")
    lines.append("=" * 32)

    if document_type == "prescription":
        lines.append("Document Type: Prescription")
    elif document_type == "lab_report":
        lines.append("Document Type: Lab Report")
    else:
        lines.append("Document Type: Unknown")

    # Medicines
    medications = data.get("medications", [])

    if medications:
        lines.append("\nMEDICINES")
        lines.append("-" * 25)

        for index, med in enumerate(medications, start=1):

            lines.append(f"\n{index}. {med.get('name') or 'Name unclear'}")

            if med.get("dose"):
                lines.append(f"   Strength: {med['dose']}")

            if med.get("schedule"):
                lines.append(f"   Schedule: {med['schedule']}")

            if med.get("instructions"):
                lines.append(f"   Instructions: {med['instructions']}")

            if med.get("needs_review"):
                lines.append("   Attention: Please verify this entry.")

    # Lab results
    lab_results = data.get("lab_results", [])

    if lab_results:
        lines.append("\nLAB RESULTS")
        lines.append("-" * 25)

        for index, lab in enumerate(lab_results, start=1):

            lines.append(
                f"\n{index}. {lab.get('test_name') or 'Test name unclear'}"
            )

            if lab.get("value") is not None:
                value = lab["value"]
                unit = lab.get("unit") or ""
                lines.append(f"   Result: {value} {unit}".strip())

            if lab.get("reference_range"):
                lines.append(f"   Reference Range: {lab['reference_range']}")

            if lab.get("report_date"):
                lines.append(f"   Report Date: {lab['report_date']}")

            if lab.get("needs_review"):
                lines.append("   Attention: Please verify this result.")

    # Other instructions
    instructions = data.get("other_instructions", [])

    if instructions:
        lines.append("\nOTHER INSTRUCTIONS")
        lines.append("-" * 25)

        for instruction in instructions:
            lines.append(f"- {instruction}")

    # Uncertain fields
    uncertain = data.get("uncertain_fields", [])

    if uncertain:
        lines.append("\nFIELDS NEEDING VERIFICATION")

        for field in uncertain:
            lines.append(f"- {field}")

    # Review status
    lines.append("\nEXTRACTION STATUS")
    lines.append("-" * 25)

    if data.get("needs_review", False):
        lines.append("Verification required.")
    else:
        lines.append("No fields were flagged for review by the extraction check.")

    lines.append(
        "\nIMPORTANT: Please compare all extracted information "
        "with the original document. Do not use this extraction "
        "alone to make medical decisions."
    )

    return "\n".join(lines)


# Start command
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    await update.message.reply_text(
        "Welcome to HealthMemory!\n\n"
        "You can send me a prescription or lab report photo.\n"
        "I will extract the visible information for you.\n\n"
        "You can also ask questions about the document "
        "after sending it."
    )


# Handle prescription / lab report photos
async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):

    await update.message.reply_text(
        "Your document is being processed. Please wait..."
    )

    try:

        # Get highest resolution photo
        photo = update.message.photo[-1]

        # Download photo from Telegram
        telegram_file = await context.bot.get_file(photo.file_id)
        image_bytes = await telegram_file.download_as_bytearray()

        # Send image to FastAPI backend
        async with httpx.AsyncClient(timeout=90.0) as client:

            response = await client.post(
                f"{BACKEND_URL}/extract",
                files={
                    "file": (
                        "document.jpg",
                        bytes(image_bytes),
                        "image/jpeg"
                    )
                }
            )

        response.raise_for_status()

        result = response.json()

        # Save extracted information temporarily
        context.user_data["health_history"] = json.dumps(
            result,
            ensure_ascii=False,
            indent=2
        )

        # Convert JSON into readable format
        result_text = format_extraction_result(result)

        # Telegram message length limit
        max_length = 4000

        if len(result_text) > max_length:
            result_text = (
                result_text[:max_length - 50]
                + "\n\n...Response shortened. Please check the original document."
            )

        # Send formatted result
        await update.message.reply_text(
            "Document processed successfully!\n\n" + result_text
        )

    except httpx.HTTPStatusError as e:

        print("Backend HTTP error:", str(e))

        await update.message.reply_text(
            f"Backend returned an error: HTTP {e.response.status_code}"
        )

    except httpx.RequestError as e:

        print("Backend connection error:", str(e))

        await update.message.reply_text(
            "Could not connect to the backend. "
            "Please check whether FastAPI is running."
        )

    except Exception as e:

        print("Telegram photo error:", str(e))

        await update.message.reply_text(
            "Sorry, I could not process your document. Please try again."
        )


# Handle text questions
async def handle_question(update: Update, context: ContextTypes.DEFAULT_TYPE):

    question = update.message.text

    health_history = context.user_data.get("health_history")

    if not health_history:

        await update.message.reply_text(
            "Please send a prescription or lab report photo first."
        )

        return

    try:

        async with httpx.AsyncClient(timeout=60.0) as client:

            response = await client.post(
                f"{BACKEND_URL}/chat",
                json={
                    "question": question,
                    "health_history": health_history
                }
            )

        response.raise_for_status()

        result = response.json()

        answer = result.get(
            "answer",
            "Sorry, I could not generate an answer."
        )

        await update.message.reply_text(answer)

    except httpx.RequestError as e:

        print("Chat connection error:", str(e))

        await update.message.reply_text(
            "Could not connect to the backend. Please try again."
        )

    except Exception as e:

        print("Telegram chat error:", str(e))

        await update.message.reply_text(
            "Sorry, the assistant is temporarily unavailable."
        )


# Main function
def main():

    application = Application.builder().token(BOT_TOKEN).build()

    # Register bot commands and message handlers
    application.add_handler(
        CommandHandler("start", start)
    )

    application.add_handler(
        MessageHandler(filters.PHOTO, handle_photo)
    )

    application.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            handle_question
        )
    )

    print("HealthMemory Telegram Bot is running...")

    application.run_polling()


if __name__ == "__main__":
    main()
