from . import config
from .providers import (
    ask_ollama,
    ask_openai,
    ask_mistral,
    ask_gemini,
)


def get_last_user_message(messages):
    for message in reversed(messages):
        if message.get("role") == "user":
            content = message.get("content", "")
            return content if isinstance(content, str) else ""
    return ""


def assess_complexity(messages, understanding=None):
    """
    Évalue si la demande est une discussion simple (Ollama)
    ou une recherche d'information / tâche réfléchie (Gemini).
    """
    message = get_last_user_message(messages).strip()
    text = message.lower()
    score = 0

    # 1. Longueur du message
    if len(message) > 400:
        score += 2
    elif len(message) > 120:
        score += 1

    # 2. Questions d'information ou de compréhension ("comment", "pourquoi", "c'est quoi"...)
    question_triggers = (
        "comment ",
        "pourquoi ",
        "c'est quoi",
        "qu'est-ce que",
        "explique",
        "quelle est",
        "quels sont",
        "différence entre",
        "donne-moi",
        "aide-moi",
    )
    if any(trigger in text for trigger in question_triggers) or ("?" in text and len(message) > 25):
        score += 2

    # 3. Tâches techniques, analyses ou recherches approfondies
    complex_tasks = (
        "analyse",
        "étude",
        "architecture",
        "recherche",
        "compare",
        "développe",
        "code",
        "python",
        "erreur",
        "bug",
        "résume",
        "rédige",
        "conseil",
        "solution",
    )
    if any(term in text for term in complex_tasks):
        score += 2

    # 4. Analyse de compréhension (si fournie par Nevera)
    if understanding:
        intent = understanding.get("intent", "").lower()
        if any(term in intent for term in (
            "analyse",
            "développement",
            "conception",
            "recherche",
            "information",
            "explication",
            "aide",
        )):
            score += 2

    return score


def select_engine(messages, understanding=None):
    """
    Mode Hybride :
    - Score < 2 : Ollama (discussions simples, salutations, réponses rapides)
    - Score >= 2 : Gemini (vraies infos, explications, code, réflexion)
    """
    score = assess_complexity(messages, understanding)

    if score >= 4 and getattr(config, "OPENAI_API_KEY", None):
        return "openai"

    if score >= 4 and getattr(config, "MISTRAL_API_KEY", None):
        return "mistral"

    if score >= 2 and getattr(config, "GEMINI_API_KEY", None):
        return "gemini"

    return "ollama"


async def route_message(messages, provider="auto", understanding=None):
    selected = select_engine(messages, understanding) if provider == "auto" else provider
    print(f"[Nevera Router] Moteur actif : {selected.upper()}")

    if selected == "openai":
        answer = await ask_openai(
            messages,
            config.OPENAI_API_KEY,
            config.OPENAI_MODEL
        )
        yield answer
        return

    if selected == "mistral":
        answer = await ask_mistral(
            messages,
            config.MISTRAL_API_KEY,
            config.MISTRAL_MODEL
        )
        yield answer
        return

    if selected == "gemini":
        async for token in ask_gemini(
            messages,
            getattr(config, "GEMINI_API_KEY", None),
            getattr(config, "GEMINI_MODEL", "gemini-3.5-flash-lite"),
            understanding
        ):
            yield token
        return

    async for token in ask_ollama(messages, understanding):
        yield token
