import asyncio

from app.core.code_specialist import CodeSpecialist
from app.core.base import SpecialistRequest


async def main():
    specialist = CodeSpecialist()

    request = SpecialistRequest(
        objective="Créer et expliquer une fonction Python",
        messages=[
            {
                "role": "user",
                "content": (
                    "Écris une fonction Python appelée calculer_moyenne "
                    "qui reçoit une liste de nombres et retourne leur moyenne. "
                    "Gère aussi le cas d'une liste vide."
                )
            }
        ]
    )

    print("Test du spécialiste Code...")
    result = await specialist.execute(request)

    print("\nSuccès :", result.success)
    print("Spécialiste :", result.specialist)

    if result.success:
        print("\nRéponse :\n", result.content)
    else:
        print("Erreur :", result.error)


if __name__ == "__main__":
    asyncio.run(main())