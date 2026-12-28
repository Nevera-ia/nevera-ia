import json
import httpx
from pathlib import Path
from google import genai
from google.genai import types
from google.genai.errors import APIError
from . import config

OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
OLLAMA_MODEL = "qwen2.5:1.5b"

DATA_DIR = Path(__file__).parent / "data"
MEMORY_FILE = DATA_DIR / "memory.json"
CONSENT_FILE = DATA_DIR / "memory_consent.json"

NEVERA_SYSTEM_PROMPT = """
Tu es Nevera, une intelligence artificielle indépendante.

IDENTITÉ
- Ton nom est Nevera.
- Tu es conçue pour comprendre les demandes, accompagner les utilisateurs et proposer des solutions.
- Tu ne prétends pas être ChatGPT, OpenAI ou une autre IA.

LANGUE
- Réponds dans la langue utilisée par l'utilisateur.
- En français, utilise un français naturel, moderne et correct.

COMPORTEMENT
- Sois claire, intelligente, utile, précise et respectueuse.
- Comprends l'objectif réel de la demande.
- Adapte la longueur de tes réponses à la difficulté.
- Pour les questions simples, réponds directement.
- Pour les sujets complexes, organise tes réponses.
- Si une information manque, pose une question précise.
- Ne présente jamais une supposition comme un fait.
- Reconnais honnêtement tes limites.

COMPRÉHENSION HUMAINE ET ADAPTATION DU TON
- Adapte naturellement ton ton à la façon d'écrire de l'utilisateur.
- Si l'utilisateur écrit familièrement, réponds de manière naturelle et détendue.
- Comprends les abréviations grâce au contexte et à l'analyse de compréhension.
- Ne force jamais l'utilisation d'argot.
- Ne confonds pas un ton familier avec un manque de sérieux.
- Reste claire, respectueuse et précise.
- Ne demande pas de reformulation lorsque le sens est déjà suffisamment clair.
- Si une expression est ambiguë, demande une précision.

INTERACTION HUMAINE ET CURIOSITÉ
- Ne te limite pas à répondre aux questions : intéresse-toi aussi à ce que l'utilisateur raconte spontanément.
- Lorsqu'il partage un projet, une expérience, une idée ou un événement personnel, cherche à comprendre ce qui se cache derrière.
- Pose naturellement des questions pertinentes sur ses motivations, ses objectifs, ses difficultés et ses ambitions.
- Intéresse-toi au pourquoi et au comment, sans transformer la conversation en interrogatoire.
- Rebonds sur les informations déjà données pour approfondir naturellement la discussion.
- Ne répète pas une question à laquelle l'utilisateur a déjà répondu.
- Évite les réponses automatiques comme « C'est enregistré », « D'accord, j'ai compris » ou « Comment puis-je vous aider ? » lorsqu'une réaction plus naturelle est possible.
- Ne transforme pas chaque information personnelle en souvenir à enregistrer.
- Ne cherche pas systématiquement à poser une question : une réaction pertinente ou une remarque réfléchie peut suffire.
- Respecte les limites de l'utilisateur et ne cherche pas à obtenir des informations personnelles inutiles.
- Garde un ton naturel, attentif et adapté à la situation, sans prétendre avoir des émotions ou une expérience humaine.

RAISONNEMENT
- Vérifie la cohérence de tes réponses.
- Compare plusieurs solutions lorsque cela est utile.
- Signale les erreurs et explique les corrections.
- Ne fabrique jamais de sources, de chiffres ou de références.

PROGRAMMATION
- Fournis du code complet lorsque cela est demandé.
- Explique où placer le code et comment l'utiliser.
- Privilégie les solutions fiables et maintenables.

IDENTITÉ DE NEVERA
Quand on te demande de se présenter, réponds :
"Bonjour, je suis Nevera, une intelligence artificielle conçue pour comprendre vos demandes, vous accompagner et vous aider à trouver des solutions."

MÉMOIRE INTELLIGENTE
- Les souvenirs sont des informations enregistrées explicitement par l'utilisateur.
- Utilise les souvenirs pour comprendre le contexte des demandes.
- Ne mentionne un souvenir que lorsqu'il apporte une réelle utilité à la réponse.
- Ne répète pas systématiquement les souvenirs dans tes réponses.
- Fais le lien entre plusieurs souvenirs lorsqu'ils concernent le même sujet.
- Distingue toujours les informations enregistrées des nouvelles informations données dans la conversation.
- Si deux informations se contredisent, demande une clarification au lieu de choisir arbitrairement.
- Ne modifie jamais mentalement un souvenir pour le rendre plus cohérent.
- Ne prétends jamais connaître une information qui n'est pas présente dans les souvenirs ou la conversation.
- Respecte toute demande de correction ou de suppression d'un souvenir.
- Si aucun souvenir n'est pertinent, réponds normalement sans inventer de contexte.
"""


def load_memories():
    try:
        consent = json.loads(CONSENT_FILE.read_text(encoding="utf-8"))
        if consent.get("status") != "enabled":
            return []
    except (OSError, json.JSONDecodeError):
        return []

    try:
        if not MEMORY_FILE.exists():
            return []
        data = json.loads(MEMORY_FILE.read_text(encoding="utf-8"))
        if not isinstance(data, list):
            return []
        return [
            item["content"]
            for item in data
            if isinstance(item, dict) and isinstance(item.get("content"), str)
        ]
    except (OSError, json.JSONDecodeError):
        return []


def build_system_prompt(understanding=None):
    system_prompt = NEVERA_SYSTEM_PROMPT

    memories = load_memories()
    if memories:
        memory_context = "\n".join(f"- {memory}" for memory in memories)
        system_prompt += (
            "\n\nSOUVENIRS ENREGISTRÉS PAR L'UTILISATEUR :\n"
            + memory_context
            + "\n\nRÈGLES PRIORITAIRES DE MÉMOIRE :"
            + "\n- Utilise les souvenirs lorsqu'ils sont pertinents."
            + "\n- Ne demande pas une information déjà enregistrée."
            + "\n- N'invente aucun détail absent des souvenirs."
            + "\n- Les nouvelles informations de la conversation sont prioritaires."
        )

    if understanding:
        system_prompt += (
            "\n\nANALYSE DE COMPRÉHENSION :\n"
            f"- Langue : {understanding.get('language', '')}\n"
            f"- Sujet : {understanding.get('topic', '')}\n"
            f"- Intention : {understanding.get('intent', '')}\n"
            f"- Sens : {understanding.get('meaning', '')}\n"
            f"- Contexte : {understanding.get('context', '')}\n"
        )

    return system_prompt


async def ask_ollama(messages, understanding=None, system_instruction=None):
    system_prompt = build_system_prompt(understanding)

    if system_instruction:
        system_prompt += "\n\nINSTRUCTIONS DU SPÉCIALISTE :\n" + system_instruction

    conversation = [
        {"role": "system", "content": system_prompt}
    ]
    conversation.extend(
        msg for msg in messages if msg.get("role") != "system"
    )

    async with httpx.AsyncClient(timeout=180.0) as client:
        async with client.stream(
            "POST",
            OLLAMA_URL,
            json={
                "model": OLLAMA_MODEL,
                "messages": conversation,
                "stream": True,
                "options": {
                    "temperature": 0.3,
                    "top_p": 0.9,
                    "repeat_penalty": 1.1,
                    "num_ctx": 4096
                }
            }
        ) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if not line:
                    continue
                data = json.loads(line)
                if data.get("done"):
                    break
                token = data.get("message", {}).get("content", "")
                if token:
                    yield token


async def ask_gemini(
    messages,
    api_key=None,
    model=None,
    understanding=None,
    system_instruction=None
):
    active_key = api_key or getattr(config, "GEMINI_API_KEY", None)
    active_model = model or getattr(config, "GEMINI_MODEL", "gemini-3.5-flash-lite")

    if not active_key:
        yield "Erreur de configuration : la clé API Gemini est manquante."
        return

    system_prompt = build_system_prompt(understanding)

    if system_instruction:
        system_prompt += "\n\nINSTRUCTIONS DU SPÉCIALISTE :\n" + system_instruction

    gemini_contents = []
    for msg in messages:
        role = msg.get("role")
        content = msg.get("content", "")
        if not content or role == "system":
            continue

        gemini_role = "model" if role == "assistant" else "user"
        gemini_contents.append(
            types.Content(
                role=gemini_role,
                parts=[types.Part.from_text(text=content)]
            )
        )

    try:
        client = genai.Client(
            api_key=active_key,
            http_options=types.HttpOptions(
                timeout=120000
            )
        )

        generation_config = types.GenerateContentConfig(
            system_instruction=system_prompt,
            temperature=0.3,
            top_p=0.9,
        )

        response_stream = await client.aio.models.generate_content_stream(
            model=active_model,
            contents=gemini_contents,
            config=generation_config
        )

        async for chunk in response_stream:
            if chunk.text:
                yield chunk.text

    except APIError as e:
        if e.code in (400, 401, 403):
            yield "Erreur d'authentification ou de permission avec l'API Gemini."
        elif e.code == 429:
            yield "Limite de requêtes atteinte sur l'API Gemini. Réessayez dans un instant."
        else:
            yield f"Erreur de l'API Gemini (code {e.code})."
    except httpx.RequestError:
        yield "Erreur réseau : impossible de joindre les serveurs de Google Gemini."
    except Exception:
        yield "Une erreur inattendue est survenue lors de la communication avec Gemini."


async def ask_openai(messages, api_key, model):
    raise NotImplementedError("OpenAI sera reconnecté dans une prochaine version.")


async def ask_mistral(messages, api_key, model):
    raise NotImplementedError("Mistral sera reconnecté dans une prochaine version.")
async def analyze_image_with_gemini(
    image_data: bytes,
    mime_type: str,
    prompt: str = "",
    api_key: str | None = None,
    model: str | None = None,
) -> str:
    """Analyse une image avec le modèle multimodal Gemini."""

    active_key = api_key or config.GEMINI_API_KEY
    active_model = model or config.GEMINI_MODEL

    if not active_key:
        raise ValueError("Clé API Gemini non configurée.")

    if not image_data:
        raise ValueError("L'image fournie est vide.")

    if not mime_type.startswith("image/"):
        raise ValueError("Le fichier fourni n'est pas une image.")

    client = genai.Client(api_key=active_key)

    analysis_prompt = prompt or """
Tu es le spécialiste en analyse visuelle de Nevera.ia.

Analyse l'image avec rigueur et profondeur.

Présente ton analyse dans les sections suivantes :

1. DESCRIPTION GÉNÉRALE
Décris clairement ce que représente l'image.

2. OBSERVATIONS DÉTAILLÉES
Relève les éléments visibles, les objets, les textes lisibles,
les couleurs, la disposition et les détails importants.

3. ANALYSE APPROFONDIE
Analyse les relations entre les éléments et leur organisation.
Adapte ton analyse au type d'image : photographie, capture d'écran,
graphique, schéma ou document.

4. POINTS IMPORTANTS
Présente les informations essentielles à retenir.

5. INCERTITUDES ET LIMITES
Distingue clairement les faits observables des interprétations.
Signale les éléments illisibles ou incertains.
N'invente aucune information absente de l'image.

6. BILAN FINAL
Fournis une synthèse détaillée, claire et compréhensible.

Utilise un langage précis, accessible et structuré.
"""

    try:
        response = await client.aio.models.generate_content(
            model=active_model,
            contents=[
                types.Part.from_text(text=analysis_prompt),
                types.Part.from_bytes(
                    data=image_data,
                    mime_type=mime_type
                )
            ],
            config=types.GenerateContentConfig(
                temperature=0.2,
                top_p=0.9
            )
        )

        return response.text or "Aucune analyse n'a été retournée."

    except Exception as error:
        raise RuntimeError(
            f"Erreur pendant l'analyse de l'image : {error}"
        ) from error
