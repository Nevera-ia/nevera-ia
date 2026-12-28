import asyncio
from google import genai
from google.genai import types
from app import config


async def main():
    api_key = getattr(config, "GEMINI_API_KEY", None)
    model = getattr(config, "GEMINI_MODEL", "gemini-3.5-flash-lite")

    if not api_key:
        print("ERREUR : clé API Gemini introuvable.")
        return

    print("Connexion à Gemini...")
    print("Modèle :", model)

    try:
        client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(timeout=30000)
        )

        response = await asyncio.wait_for(
            client.aio.models.generate_content(
                model=model,
                contents="Réponds simplement : Gemini fonctionne correctement."
            ),
            timeout=40
        )

        print("\nRÉPONSE GEMINI :")
        print(response.text)

    except asyncio.TimeoutError:
        print("\nERREUR : délai de 40 secondes dépassé.")

    except Exception as error:
        print("\nERREUR GEMINI :")
        print(type(error).__name__, str(error))


if __name__ == "__main__":
    asyncio.run(main())