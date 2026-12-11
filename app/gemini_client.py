
import os
from dotenv import load_dotenv
from google import genai

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("GEMINI_API_KEY not found in .env file")

client = genai.Client(api_key=api_key)


def test_connection():
    response = client.interactions.create(
        model="gemini-3.8-flash",
        input="Reply with exactly: Gemini API connected successfully."
    )

    print(response.output_text)


if __name__ == "__main__":
    test_connection()
