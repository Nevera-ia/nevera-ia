
import asyncio
import httpx


async def main():
    url = "http://127.0.0.1:8000/api/chat"

    payload = {
        "messages": [
            {
                "role": "user",
                "content": (
                    "Réalise une étude complète de faisabilité pour le lancement "
                    "d'une berline électrique européenne accessible utilisant "
                    "une batterie sodium-ion. "
                    "Analyse le marché automobile européen, les concurrents, "
                    "les contraintes techniques, les coûts de production, "
                    "les risques industriels et les perspectives commerciales. "
                    "Compare les technologies de batteries pertinentes, "
                    "propose un positionnement produit et termine par un "
                    "plan de lancement avec des recommandations argumentées. "
                    "Distingue clairement les données vérifiées, les estimations "
                    "et les hypothèses."
                )
            }
        ],
        "provider": "auto"
    }

    timeout = httpx.Timeout(
        connect=20,
        read=600,
        write=60,
        pool=20
    )

    async with httpx.AsyncClient(timeout=timeout) as client:
        async with client.stream(
            "POST",
            url,
            json=payload
        ) as response:

            print("STATUT HTTP :", response.status_code)
            print("\nRÉPONSE NEVERA :\n")

            async for chunk in response.aiter_text():
                print(chunk, end="", flush=True)

            print("\n\nFIN DU TEST")


if __name__ == "__main__":
    asyncio.run(main())
