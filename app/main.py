
import os
import hmac
import tempfile

from contextlib import asynccontextmanager
from typing import Optional

from fastapi import (
    FastAPI,
    UploadFile,
    File,
    HTTPException,
    Request
)
from pydantic import BaseModel

from telegram import Update
from app.telegram_bot import build_application

from app.extraction import extract_health_document
from app.chat import chat_with_history
from app.schemas import Medication

from app.reminders import (
    start_scheduler,
    register_reminders,
    list_reminders,
    cancel_reminders
)


# Environment variables
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")

telegram_app = None


# Application lifecycle
@asynccontextmanager
async def lifespan(app: FastAPI):

    global telegram_app

    # Start medicine reminder scheduler
    start_scheduler()

    # Start Telegram webhook application
    if not WEBHOOK_SECRET or not WEBHOOK_URL:
        raise RuntimeError(
            "WEBHOOK_SECRET or WEBHOOK_URL is missing"
        )

    telegram_app = build_application()

    await telegram_app.initialize()

    await telegram_app.start()

    await telegram_app.bot.set_webhook(
        url=f"{WEBHOOK_URL.rstrip('/')}/telegram/webhook",
        secret_token=WEBHOOK_SECRET
    )

    print("HealthMemory Telegram Webhook is running!")

    yield

    # Shutdown Telegram application
    if telegram_app:
        await telegram_app.bot.delete_webhook()
        await telegram_app.stop()
        await telegram_app.shutdown()


app = FastAPI(
    title="HealthMemory AI Backend",
    description="AI Health Companion",
    version="3.0.0",
    lifespan=lifespan
)


# Request models
class ChatRequest(BaseModel):
    question: str
    health_history: Optional[str] = ""


class ReminderRequest(BaseModel):
    chat_id: str
    medications: list[Medication]


# Telegram webhook endpoint
@app.post("/telegram/webhook")
async def telegram_webhook(request: Request):

    if not WEBHOOK_SECRET or not hmac.compare_digest(
        request.headers.get(
            "X-Telegram-Bot-Api-Secret-Token", ""
        ),
        WEBHOOK_SECRET
    ):
        raise HTTPException(
            status_code=403,
            detail="Invalid webhook secret"
        )

    if telegram_app is None:
        raise HTTPException(
            status_code=503,
            detail="Telegram bot is not ready"
        )

    try:
        update_data = await request.json()

        update = Update.de_json(
            update_data,
            telegram_app.bot
        )

        await telegram_app.update_queue.put(update)

        return {"ok": True}

    except Exception as e:

        print("Telegram webhook error:", str(e))

        raise HTTPException(
            status_code=400,
            detail="Could not process Telegram update"
        )


# Chat endpoint
@app.post("/chat")
async def chat_endpoint(request: ChatRequest):

    answer = chat_with_history(
        question=request.question,
        health_history=request.health_history or ""
    )

    return {
        "question": request.question,
        "answer": answer
    }


# Register medicine reminders
@app.post("/reminders/register")
async def create_reminders(request: ReminderRequest):

    result = register_reminders(
        request.chat_id,
        [
            med.model_dump()
            for med in request.medications
        ]
    )

    return result


# List reminders
@app.get("/reminders/{chat_id}")
async def get_reminders(chat_id: str):

    return {
        "reminders": list_reminders(chat_id)
    }


# Cancel reminders
@app.delete("/reminders/{chat_id}")
async def remove_reminders(chat_id: str):

    deleted = cancel_reminders(chat_id)

    return {
        "message": "Reminders cancelled",
        "deleted": deleted
    }


# Home endpoint
@app.get("/")
def home():

    return {
        "message": "Welcome to HealthMemory AI",
        "status": "Running"
    }


# Health check
@app.get("/health")
def health():

    return {
        "status": "online",
        "telegram_webhook": telegram_app is not None
    }


# Extract prescription or lab report
@app.post("/extract")
async def extract_document(file: UploadFile = File(...)):

    allowed_types = {
        "image/jpeg": ".jpg",
        "image/png": ".png",
        "image/webp": ".webp"
    }

    if file.content_type not in allowed_types:

        raise HTTPException(
            status_code=400,
            detail="Only JPG, PNG and WEBP images are allowed"
        )

    image_bytes = await file.read(
        10 * 1024 * 1024 + 1
    )

    if len(image_bytes) > 10 * 1024 * 1024:

        raise HTTPException(
            status_code=413,
            detail="Image size must be under 10 MB"
        )

    temp_path = None

    try:

        with tempfile.NamedTemporaryFile(
            suffix=allowed_types[file.content_type],
            delete=False
        ) as temp_file:

            temp_file.write(image_bytes)
            temp_path = temp_file.name

        result = extract_health_document(temp_path)

        if result is None:

            raise HTTPException(
                status_code=422,
                detail="Could not extract document information"
            )

        return result

    except HTTPException:
        raise

    except Exception as e:

        print("Extraction error:", str(e))

        raise HTTPException(
            status_code=500,
            detail="Document extraction failed"
        )

    finally:

        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)
