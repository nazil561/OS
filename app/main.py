
from fastapi import FastAPI, UploadFile, File, HTTPException
from app.extraction import extract_health_document
from pydantic import BaseModel
from app.chat import chat_with_history

import tempfile
import os


app = FastAPI(
    title="HealthMemory AI Backend",
    description="AI Health Companion",
    version="1.0.0"
)

class ChatRequest(BaseModel):
    question: str
    health_history: str


@app.post("/chat")
async def chat_endpoint(request: ChatRequest):

    answer = chat_with_history(
        question=request.question,
        health_history=request.health_history
    )

    return {
        "question": request.question,
        "answer": answer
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

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Document extraction failed"
        )

    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)
