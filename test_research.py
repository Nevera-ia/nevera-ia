import asyncio
from app.core.research_specialist import ResearchSpecialist
from app.core.base import SpecialistRequest


async def main():
    specialist = ResearchSpecialist()

    request = SpecialistRequest(
        objective="Rechercher les avantages et limites des batteries sodium-ion",
        messages=[
            {
                "role": "user",
                "content": "Donne une courte analyse des batteries sodium-ion."
            }
        ],
        context={
            "provider": "gemini",
            "system_instruction": None,
            "understanding": None
        }
    )

    print("Démarrage du spécialiste Research...")

    try:
        response = await asyncio.wait_for(
            specialist.execute(request),
            timeout=70
        )

        print("\nSUCCÈS :", response.success)
        print("SPÉCIALISTE :", response.specialist)
        print("Recherche Tavily utilisée :", response.metadata.get("web_search_used"))

        print("\nRÉPONSE :")
        print(response.content)

        if response.error:
            print("\nERREUR :", response.error)

    except asyncio.TimeoutError:
        print("\nERREUR : délai de 70 secondes dépassé.")


if __name__ == "__main__":
    asyncio.run(main())