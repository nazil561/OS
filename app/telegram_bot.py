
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

load_dotenv()

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

BACKEND_URL = os.getenv(
    "BACKEND_URL",
    "http://127.0.0.1:8000"
).rstrip("/")


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if update.message:
        await update.message.reply_text(
            "Welcome to HealthMemory!\n\n"
            "You can:\n"
            "1. Send prescription or lab report photos.\n"
            "2. Receive medicine reminders.\n"
            "3. Ask general health questions.\n"
            "4. Ask questions about uploaded health records.\n\n"
            "Commands:\n"
            "/reminders - View reminders\n"
            "/cancelreminders - Cancel all reminders\n\n"
            "Send your health question whenever you want."
        )


def format_extraction_result(data):

    lines = [
        "HEALTHMEMORY - DOCUMENT SUMMARY",
        "=" * 32,
        f"Document Type: {data.get('document_type', 'unknown')}"
    ]

    for index, med in enumerate(data.get("medications", []), 1):

        lines.append(f"\n{index}. {med.get('name') or 'Name unclear'}")
        lines.append(f"Dose: {med.get('dose') or 'Unclear'}")
        lines.append(f"Schedule: {med.get('schedule') or 'Unclear'}")

        if med.get("instructions"):
            lines.append(f"Instructions: {med['instructions']}")

        if med.get("reminder_times"):
            lines.append(
                "Reminder times: "
                + ", ".join(med["reminder_times"])
            )
        else:
            lines.append("Reminder times: Not clearly available")

    for lab in data.get("lab_results", []):

        lines.append(
            f"\n{lab.get('test_name') or 'Unknown test'}: "
            f"{lab.get('value') or 'Unclear'} "
            f"{lab.get('unit') or ''}"
        )

        if lab.get("reference_range"):
            lines.append(f"Reference range: {lab['reference_range']}")

    instructions = data.get("other_instructions", [])

    if instructions:
        lines.append("\nOTHER INSTRUCTIONS")

        for instruction in instructions:
            lines.append(f"- {instruction}")

    if data.get("needs_review"):
        lines.append(
            "\nPlease verify unclear information with the original document."
        )

    lines.append(
        "\nIMPORTANT: Verify all extracted information "
        "against the original document."
    )

    return "\n".join(lines)


async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if not update.message:
        return

    await update.message.reply_text(
        "Processing your document. Please wait..."
    )

    try:

        photo = update.message.photo[-1]
        telegram_file = await context.bot.get_file(photo.file_id)
        image_bytes = await telegram_file.download_as_bytearray()

        async with httpx.AsyncClient(timeout=120) as client:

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

        context.user_data["health_history"] = json.dumps(
            result,
            ensure_ascii=False,
            indent=2
        )

        await update.message.reply_text(
            format_extraction_result(result)[:4000]
        )

        if result.get("document_type") == "prescription":

            medications = result.get("medications", [])

            async with httpx.AsyncClient(timeout=30) as client:

                reminder_response = await client.post(
                    f"{BACKEND_URL}/reminders/register",
                    json={
                        "chat_id": str(update.effective_chat.id),
                        "medications": medications
                    }
                )

                reminder_response.raise_for_status()

                reminder_result = reminder_response.json()

            scheduled = reminder_result.get("scheduled", 0)
            skipped = reminder_result.get("skipped", 0)

            await update.message.reply_text(
                f"Reminder setup completed!\n\n"
                f"Scheduled reminders: {scheduled}\n"
                f"Skipped entries: {skipped}\n\n"
                "Please verify the prescription and reminder times "
                "with a qualified healthcare professional."
            )

    except Exception as e:

        print("Telegram photo error:", repr(e))

        await update.message.reply_text(
            "Could not process the document. "
            "Please try again later."
        )


async def handle_question(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if not update.message or not update.message.text:
        return

    question = update.message.text

    health_history = context.user_data.get(
        "health_history",
        ""
    )

    try:

        async with httpx.AsyncClient(timeout=90) as client:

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
            "Sorry, no answer is available."
        )

        await update.message.reply_text(answer[:4000])

    except Exception as e:

        print("Chat error:", repr(e))

        await update.message.reply_text(
            "Health assistant is temporarily unavailable."
        )


async def show_reminders(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if not update.message:
        return

    try:

        chat_id = str(update.effective_chat.id)

        async with httpx.AsyncClient(timeout=30) as client:

            response = await client.get(
                f"{BACKEND_URL}/reminders/{chat_id}"
            )

            response.raise_for_status()

        reminders = response.json().get("reminders", [])

        if not reminders:
            await update.message.reply_text(
                "You have no active medicine reminders."
            )
            return

        lines = ["YOUR MEDICINE REMINDERS\n"]

        for reminder in reminders:

            lines.append(
                f"Medicine: {reminder['medicine_name']}\n"
                f"Dose: {reminder.get('dose') or 'Not available'}\n"
                f"Time: {reminder['reminder_time']}\n"
            )

        await update.message.reply_text("\n".join(lines)[:4000])

    except Exception as e:

        print("Reminder list error:", repr(e))

        await update.message.reply_text(
            "Could not retrieve reminders."
        )


async def cancel_all_reminders(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    if not update.message:
        return

    try:

        chat_id = str(update.effective_chat.id)

        async with httpx.AsyncClient(timeout=30) as client:

            response = await client.delete(
                f"{BACKEND_URL}/reminders/{chat_id}"
            )

            response.raise_for_status()

        deleted = response.json().get("deleted", 0)

        await update.message.reply_text(
            f"Cancelled {deleted} medicine reminders."
        )

    except Exception as e:

        print("Reminder cancellation error:", repr(e))

        await update.message.reply_text(
            "Could not cancel reminders."
        )


async def error_handler(
    update: object,
    context: ContextTypes.DEFAULT_TYPE
):

    print("TELEGRAM HANDLER ERROR:", repr(context.error))


def build_application():

    if not BOT_TOKEN:
        raise ValueError("TELEGRAM_BOT_TOKEN not found")

    application = Application.builder().token(BOT_TOKEN).build()

    application.add_handler(CommandHandler("start", start))

    application.add_handler(
        CommandHandler("reminders", show_reminders)
    )

    application.add_handler(
        CommandHandler("cancelreminders", cancel_all_reminders)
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

    application.add_error_handler(error_handler)

    return application
