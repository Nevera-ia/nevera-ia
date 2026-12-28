import asyncio
from app.core.documents_specialist import DocumentsSpecialist
from app.core.base import SpecialistRequest


async def main():
    specialist = DocumentsSpecialist()

    request = SpecialistRequest(
        objective="Rédiger un rapport synthétique sur les batteries sodium-ion",
        messages=[
            {
                "role": "user",
                "content": "Rédige un court rapport présentant les avantages et limites des batteries sodium-ion."
            }
        ],
        context={
            "provider": "gemini",
            "system_instruction": None,
            "understanding": None
        }
    )

    print("Démarrage du spécialiste Documents...")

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