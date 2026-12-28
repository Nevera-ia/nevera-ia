
import re
import unicodedata


ABBREVIATIONS = {
    "cbn": "c'est bon",
    "jsp": "je ne sais pas",
    "jpp": "je n'en peux plus",
    "tkt": "ne t'inquiète pas",
    "pk": "pourquoi",
    "pq": "pourquoi",
    "pcq": "parce que",
    "cv": "ça va",
    "vrm": "vraiment",
    "stp": "s'il te plaît",
    "wsh": "interpellation familière",
    "go": "on peut commencer",
    "mdr": "expression de rire",
    "ptdr": "expression de rire",
}


CONTINUATION_TERMS = (
    "continue",
    "continuer",
    "fais pareil",
    "comme avant",
    "la suite",
    "reprends",
    "on continue",
    "vas-y",
    "go",
)


CORRECTION_TERMS = (
    "je voulais dire",
    "non,",
    "non ",
    "corrige",
    "en fait",
    "plutôt",
    "je me suis trompé",
)


def normalize_text(text):
    text = unicodedata.normalize("NFKD", text.casefold())
    text = "".join(
        char for char in text
        if not unicodedata.combining(char)
    )
    return re.sub(r"\s+", " ", text).strip()


def get_last_user_message(messages):
    for message in reversed(messages):
        if not isinstance(message, dict):
            continue

        if message.get("role") == "user":
            content = message.get("content", "")
            return content if isinstance(content, str) else ""

    return ""


def validate_analysis(data):
    if not isinstance(data, dict):
        return None

    defaults = {
        "language": "inconnue",
        "topic": "non identifié",
        "intent": "autre",
        "meaning": "",
        "context": "",
        "uncertainty": True,
        "memory_candidate": False,
        "memory_content": "",
        "sensitivity": "none"
    }

    result = defaults.copy()

    for key in defaults:
        if key in data:
            result[key] = data[key]

    for key in (
        "language",
        "topic",
        "intent",
        "meaning",
        "context",
        "memory_content"
    ):
        if not isinstance(result[key], str):
            result[key] = defaults[key]

    if not isinstance(result["uncertainty"], bool):
        result["uncertainty"] = True

    if not isinstance(result["memory_candidate"], bool):
        result["memory_candidate"] = False

    if result["sensitivity"] not in (
        "none", "low", "medium", "high"
    ):
        result["sensitivity"] = "high"

    if result["sensitivity"] in ("medium", "high"):
        result["memory_candidate"] = False

    if not result["memory_candidate"]:
        result["memory_content"] = ""

    return result


def analyze_message(messages, model=None, url=None):
    if not messages:
        return None

    message = get_last_user_message(messages)

    if not message.strip():
        return None

    normalized = normalize_text(message)
    words = normalized.split()

    previous_user_messages = [
        item.get("content", "")
        for item in messages[:-1]
        if isinstance(item, dict)
        and item.get("role") == "user"
        and isinstance(item.get("content"), str)
    ]

    previous_context = (
        previous_user_messages[-3:]
        if previous_user_messages else []
    )

    language = "français"
    intent = "autre"
    topic = "conversation générale"
    meaning = message
    uncertainty = False

    if normalized in ABBREVIATIONS:
        meaning = ABBREVIATIONS[normalized]
        intent = "réponse courte"

    elif any(term in normalized for term in CORRECTION_TERMS):
        intent = "correction"

    elif any(term in normalized for term in CONTINUATION_TERMS):
        intent = "continuation"

    elif normalized.endswith("?"):
        intent = "question"

    elif any(term in normalized for term in (
        "crée", "cree", "développe", "developpe",
        "construis", "programme", "code", "ajoute",
        "modifie", "installe", "configure"
    )):
        intent = "action"

    elif any(term in normalized for term in (
        "explique", "comment fonctionne",
        "pourquoi", "qu'est-ce que"
    )):
        intent = "demande d'explication"

    topic_text = normalized + " " + " ".join(
        normalize_text(item)
        for item in previous_context
    )

    if any(term in topic_text for term in (
        "nevera", "intelligence artificielle",
        "assistant", "ollama", "qwen"
    )):
        topic = "Nevera et intelligence artificielle"

    elif any(term in topic_text for term in (
        "site", "html", "css", "javascript",
        "python", "serveur", "code"
    )):
        topic = "développement informatique"

    elif any(term in topic_text for term in (
        "mémoire", "souvenir", "contexte"
    )):
        topic = "mémoire et contexte"

    context = "\n".join(previous_context)

    return {
        "language": language,
        "topic": topic,
        "intent": intent,
        "meaning": meaning,
        "context": context,
        "uncertainty": uncertainty,
        "memory_candidate": False,
        "memory_content": "",
        "sensitivity": "none"
    }
