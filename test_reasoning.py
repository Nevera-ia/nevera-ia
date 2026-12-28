import asyncio
from app.core.reasoning_specialist import ReasoningSpecialist
from app.core.base import SpecialistRequest


async def main():
    specialist = ReasoningSpecialist()

    request = SpecialistRequest(
        objective="Analyser les avantages et les limites des batteries sodium-ion",
        messages=[
            {
                "role": "user",
                "content": "Analyse brièvement les enjeux techniques des batteries sodium-ion."
            }
        ],
        context={
            "provider": "gemini",
            "system_instruction": None,
            "understanding": None
        }
    )

    print("Démarrage du spécialiste Reasoning...")

    try:
        response = await asyncio.wait_for(
            specialist.execute(request),
            timeout=70
        )

        print("\nSUCCÈS :", response.success)
        print("SPÉCIALISTE :", response.specialist)

        print("\nRÉPONSE :")
        print(response.content)

        if response.error:
            print("\nERREUR :", response.error)

    except asyncio.TimeoutError:
        print("\nERREUR : délai de 70 secondes dépassé.")


if __name__ == "__main__":
    asyncio.run(main())