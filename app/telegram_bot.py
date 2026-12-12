
import os
import json
import re
import html
import asyncio
import httpx

from dotenv import load_dotenv
from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters
)

from app.groq_client import transcribe_audio

load_dotenv()

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

BACKEND_URL = os.getenv(
    "BACKEND_URL",
    "http://127.0.0.1:8000"
).rstrip("/")


def format_answer(text: str) -> str:
    """Convert Markdown bold into safe Telegram HTML."""
    safe_text = html.escape(text)

    safe_text = re.sub(
        r"\*\*(.+?)\*\*",
        r"<b>\1</b>",
        safe_text,
        flags=re.DOTALL
    )

    return safe_text


def get_health_history(context):
    """Get all previously uploaded health documents."""
    history = context.user_data.get("health_history", [])

    if isinstance(history, str):
        try:
            old_data = json.loads(history)
            history = old_data if isinstance(old_data, list) else [old_data]
        except json.JSONDecodeError:
            history = []

    if not isinstance(history, list):
        history = []

    return history


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message:
        return

    await update.message.reply_text(
        "Welcome to HealthMemory!\n\n"
        "You can:\n"
        "1. Send prescription or lab report photos.\n"
        "2. Upload multiple health documents.\n"
        "3. View your registered medicine reminders.\n"
        "4. Ask health questions by text.\n"
        "5. Ask questions about uploaded health records.\n"
        "6. Send voice notes to ask health questions.\n\n"
        "Commands:\n"
        "/start - Start the bot\n"
        "/reminders - View active reminders\n"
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

        times = med.get("reminder_times") or []

        if times:
            lines.append("Reminder times: " + ", ".join(times))
        else:
            lines.append("Reminder times: Not specified")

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
        "\nIMPORTANT: Verify extracted information against the original document."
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

        # Get previous documents
        history = get_health_history(context)

        # Add new document without deleting old documents
        history.append(result)

        # Save all documents in user session
        context.user_data["health_history"] = history

        await update.message.reply_text(
            format_extraction_result(result)[:4000]
        )

        # Register reminders only for prescriptions
        if result.get("document_type") != "prescription":
            return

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

        if scheduled > 0:
            message = (
                "Reminder registration completed!\n\n"
                f"Registered reminders: {scheduled}\n"
                f"Skipped entries: {skipped}\n\n"
                "Use /reminders to view them.\n"
                "Please verify all timings against the prescription "
                "and your healthcare professional's instructions."
            )
        else:
            message = (
                "No medicine reminders were registered.\n\n"
                f"Skipped entries: {skipped}\n\n"
                "The document does not contain verified exact clock times.\n"
                "Please confirm the timings with a doctor or pharmacist "
                "before setting reminders."
            )

        await update.message.reply_text(message)

    except httpx.HTTPStatusError as e:
        print("Photo API error:", e.response.status_code, e.response.text)

        await update.message.reply_text(
            "The document service returned an error. Please try again later."
        )

    except Exception as e:
        print("Telegram photo error:", repr(e))

        await update.message.reply_text(
            "Could not process the document. Please try again later."
        )


async def ask_health_question(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    question: str,
    is_voice: bool = False
):
    if not update.message:
        return

    # Convert all saved documents into JSON for backend
    health_history = get_health_history(context)

    health_history_json = json.dumps(
        health_history,
        ensure_ascii=False,
        indent=2
    )

    try:
        async with httpx.AsyncClient(timeout=90) as client:
            response = await client.post(
                f"{BACKEND_URL}/chat",
                json={
                    "question": question,
                    "health_history": health_history_json
                }
            )

            response.raise_for_status()

        result = response.json()

        answer = result.get(
            "answer",
            "Sorry, no answer is available."
        )

        if is_voice:
            message = (
                "I heard:\n"
                f"{question}\n\n"
                "HEALTHMEMORY ANSWER:\n"
                f"{answer}"
            )
        else:
            message = answer

        await update.message.reply_text(
            format_answer(message[:3500]),
            parse_mode=ParseMode.HTML
        )

    except Exception as e:
        print("Chat error:", repr(e))

        await update.message.reply_text(
            "Health assistant is temporarily unavailable."
        )


async def handle_question(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.text:
        return

    question = update.message.text.strip()

    if question:
        await ask_health_question(update, context, question)


async def handle_voice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.voice:
        return

    voice = update.message.voice

    if voice.file_size and voice.file_size > 20 * 1024 * 1024:
        await update.message.reply_text(
            "This voice message is too large. Please send a shorter recording."
        )
        return

    if voice.duration and voice.duration > 120:
        await update.message.reply_text(
            "Please send a voice message shorter than 2 minutes."
        )
        return

    await update.message.reply_text(
        "Listening to your voice message. Please wait..."
    )

    try:
        telegram_file = await context.bot.get_file(voice.file_id)

        audio_bytes = await telegram_file.download_as_bytearray()

        question = await asyncio.to_thread(
            transcribe_audio,
            bytes(audio_bytes),
            filename="voice.ogg"
        )

        if not question:
            await update.message.reply_text(
                "I could not understand the voice message. Please try again."
            )
            return

        await ask_health_question(
            update,
            context,
            question,
            is_voice=True
        )

    except Exception as e:
        print("Voice processing error:", repr(e))

        await update.message.reply_text(
            "Could not process your voice message. Please try again later."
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
                "You have no active medicine reminders.\n\n"
                "Upload a prescription with verified exact timings "
                "to register reminders."
            )
            return

        lines = ["YOUR MEDICINE REMINDERS\n"]

        for reminder in reminders:
            lines.append(
                f"Medicine: {reminder['medicine_name']}\n"
                f"Dose: {reminder.get('dose') or 'Not available'}\n"
                f"Time: {reminder['reminder_time']}\n"
            )

        await update.message.reply_text(
            "\n".join(lines)[:4000]
        )

    except Exception as e:
        print("Reminder list error:", repr(e))

        await update.message.reply_text(
            "Could not retrieve reminders."
        )


async def cancel_all_reminders(update: Update, context: ContextTypes.DEFAULT_TYPE):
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


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE):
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
        MessageHandler(filters.VOICE, handle_voice)
    )

    application.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            handle_question
        )
    )

    application.add_error_handler(error_handler)

    return application
