
from fastapi import FastAPI, UploadFile, File, HTTPException
from pydantic import BaseModel
from typing import Optional

from app.extraction import extract_health_document
from app.chat import chat_with_history
from app.schemas import Medication
from app.reminders import (
    start_scheduler,
    register_reminders,
    list_reminders,
    cancel_reminders
)

import tempfile
import os


app = FastAPI(
    title="HealthMemory AI Backend",
    description="AI Health Companion",
    version="2.0.0"
)


class ChatRequest(BaseModel):
    question: str
    health_history: Optional[str] = ""


class ReminderRequest(BaseModel):
    chat_id: str
    medications: list[Medication]


@app.on_event("startup")
async def startup():

    start_scheduler()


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


@app.get("/reminders/{chat_id}")
async def get_reminders(chat_id: str):

    return {
        "reminders": list_reminders(chat_id)
    }


@app.delete("/reminders/{chat_id}")
async def remove_reminders(chat_id: str):

    deleted = cancel_reminders(chat_id)

    return {
        "message": "Reminders cancelled",
        "deleted": deleted
    }


@app.get("/")
def home():

    return {
        "message": "Welcome to HealthMemory AI",
        "status": "Running"
    }


@app.get("/health")
def health():

    return {"status": "online"}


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

    image_bytes = await file.read(10 * 1024 * 1024 + 1)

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
