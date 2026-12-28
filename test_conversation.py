import asyncio
from app.core.conversation_specialist import ConversationSpecialist
from app.core.base import SpecialistRequest


async def main():
    specialist = ConversationSpecialist()

    request = SpecialistRequest(
        objective="Répondre naturellement à l'utilisateur",
        messages=[
            {
                "role": "user",
                "content": "Explique en deux phrases ce qu'est une batterie sodium-ion."
            }
        ],
        context={
            "provider": "gemini",
            "system_instruction": None,
            "understanding": None
        }
    )

    print("Démarrage du spécialiste Conversation...")

    try:
        response = await asyncio.wait_for(
            specialist.execute(request),
            timeout=50
        )

        print("\nSUCCÈS :", response.success)
        print("SPÉCIALISTE :", response.specialist)
        print("\nRÉPONSE :")
        print(response.content)

        if response.error:
            print("\nERREUR :", response.error)

    except asyncio.TimeoutError:
        print("\nERREUR : délai de 50 secondes dépassé.")


if __name__ == "__main__":
    asyncio.run(main())