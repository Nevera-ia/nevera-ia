import asyncio
from app.providers import ask_ollama

async def main():
    messages = [
        {
            "role": "user",
            "content": "Réponds simplement : Ollama fonctionne."
        }
    ]

    async for token in ask_ollama(messages):
        print(token, end="", flush=True)

asyncio.run(main())