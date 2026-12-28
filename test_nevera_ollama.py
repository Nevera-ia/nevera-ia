import asyncio
import time
from app.providers import ask_ollama

messages = [
    {"role": "user", "content": "Bonjour, je travaille sur un projet."},
    {"role": "assistant", "content": "Ah oui ? Quel est ce projet ?"},
    {"role": "user", "content": "Il s'appelle Kzetral et concerne l'automobile."},
    {"role": "assistant", "content": "C'est ambitieux ! Tu développes quoi exactement ?"},
    {"role": "user", "content": "Je veux créer une berline électrique."},
    {"role": "assistant", "content": "Tu as déjà réfléchi à ses caractéristiques ?"},
    {"role": "user", "content": "Oui, je réfléchis à son autonomie et à sa technologie."},
    {"role": "assistant", "content": "Tu privilégies quelle technologie ?"},
    {"role": "user", "content": "Je veux étudier les batteries sodium-ion."},
    {"role": "assistant", "content": "C'est une piste intéressante à étudier."},
    {"role": "user", "content": "Tu peux m'aider à avancer sur ce projet ?"}
]

async def main():
    start = time.time()
    response = []

    async for token in ask_ollama(messages):
        response.append(token)

    print("Réponse :", "".join(response))
    print("Temps :", round(time.time() - start, 2), "secondes")

asyncio.run(main())