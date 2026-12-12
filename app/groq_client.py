
import os
from io import BytesIO

from dotenv import load_dotenv
from groq import Groq

load_dotenv()

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise ValueError("GROQ_API_KEY not found in .env file")

client = Groq(api_key=api_key)


def test_connection():

    response = client.chat.completions.create(
        model="qwen/qwen3.8-27b",
        messages=[
            {
                "role": "user",
                "content": "Reply with exactly: Groq API connected successfully."
            }
        ],
        temperature=0
    )

    print(response.choices[0].message.content)


def transcribe_audio(audio_bytes: bytes, filename: str = "voice.ogg") -> str:

    audio_file = BytesIO(audio_bytes)
    audio_file.name = filename

    response = client.audio.transcriptions.create(
        file=audio_file,
        model="whisper-large-v3",
        response_format="json"
    )

    return response.text.strip()


if __name__ == "__main__":
    test_connection()
