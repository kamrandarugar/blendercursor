import os
import asyncio
from openai import AsyncOpenAI
from dotenv import load_dotenv

load_dotenv()

async def test():
    client = AsyncOpenAI(
        base_url="https://api.gmi-serving.com/v1",
        api_key=os.environ.get("GMI_API_KEY", "missing_key")
    )
    print("Sending request to GMI...")
    try:
        response = await client.chat.completions.create(
            model="gemini-3.1-pro",
            messages=[{"role": "user", "content": "Hello!"}],
            timeout=10.0
        )
        print("Response:", response.choices[0].message.content)
    except Exception as e:
        print("Error:", type(e).__name__, str(e))

asyncio.run(test())
