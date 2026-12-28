
from pathlib import Path
import json
import uuid
import re
import unicodedata


def normalize_memory(text):
    text = unicodedata.normalize("NFKD", text.casefold())
    text = "".join(
        char for char in text
        if not unicodedata.combining(char)
    )
    words = re.findall(r"[a-z0-9]+", text)

    ignored = {
        "je", "tu", "il", "elle", "mon", "ma", "mes",
        "est", "suis", "un", "une", "le", "la", "les",
        "de", "du", "des", "et", "qui", "que"
    }

    return set(word for word in words if word not in ignored)


def are_memories_similar(first, second):
    words_a = normalize_memory(first)
    words_b = normalize_memory(second)

    if not words_a or not words_b:
        return False

    similarity = len(words_a & words_b) / len(words_a | words_b)
    return similarity >= 0.65

from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .router import route_message
from .understanding import analyze_message
from .providers import OLLAMA_MODEL, OLLAMA_URL
from .core.engine import NeveraCore

ROOT = Path(__file__).parent
DATA_DIR = ROOT / "data"
MEMORY_FILE = DATA_DIR / "memory.json"

CONSENT_FILE = DATA_DIR / "memory_consent.json"


def read_memory_consent():
    try:
        data = json.loads(CONSENT_FILE.read_text(encoding="utf-8"))
        status = data.get("status", "pending")

        if status not in ("pending", "enabled", "disabled"):
            return "pending"

        return status
    except (json.JSONDecodeError, OSError):
        return "pending"


def save_memory_consent(status):
    CONSENT_FILE.write_text(
        json.dumps({"status": status}, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )
def require_memory_consent():
    if read_memory_consent() != "enabled":
        raise HTTPException(
            403,
            "La mémorisation n'est pas autorisée."
        )

DATA_DIR.mkdir(exist_ok=True)

if not MEMORY_FILE.exists():
    MEMORY_FILE.write_text("[]", encoding="utf-8")

app = FastAPI(title="Nevera.ia", version="0.2.0")
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")

nevera_core = NeveraCore()


class ChatRequest(BaseModel):
    messages: list[dict] = Field(default_factory=list)
    provider: str = "auto"


class MemoryRequest(BaseModel):
    content: str = Field(min_length=1, max_length=500)


def read_memories():
    try:
        return json.loads(MEMORY_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []


def save_memories(memories):
    MEMORY_FILE.write_text(
        json.dumps(memories, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )


@app.get("/")
async def home():
    return FileResponse(ROOT / "static" / "index.html")


@app.get("/api/health")
async def health():
    return {"status": "ok", "app": "Nevera.ia", "version": "0.2.0"}

@app.post("/api/analyze-image")
async def analyze_image(
    image: UploadFile = File(...),
    prompt: str = Form("")
):
    allowed_types = {
        "image/jpeg",
        "image/png",
        "image/webp"
    }

    if image.content_type not in allowed_types:
        raise HTTPException(
            415,
            "Format non accepté. Utilisez PNG, JPEG ou WebP."
        )

    image_data = await image.read(10 * 1024 * 1024 + 1)

    if not image_data:
        raise HTTPException(400, "L'image est vide.")

    if len(image_data) > 10 * 1024 * 1024:
        raise HTTPException(413, "L'image dépasse la limite de 10 Mo.")

    try:
        result = await nevera_core.analyze_image(
            image_data=image_data,
            mime_type=image.content_type,
            prompt=prompt
        )

        if not result.success:
            print(
                f"Erreur spécialiste Vision : {result.error}",
                flush=True
            )
            raise HTTPException(
                502,
                "Impossible d'analyser cette image avec Nevera."
            )

        return {
            "success": True,
            "analysis": result.content
        }

    except HTTPException:
        raise

    except Exception as error:
        print(f"Erreur analyse image : {error}", flush=True)
        raise HTTPException(
            502,
            "Une erreur est survenue pendant l'analyse de l'image."
        )

    finally:
        await image.close()


@app.post("/api/chat")
async def chat(body: ChatRequest):
    if not body.messages:
        raise HTTPException(400, "Aucun message reçu.")

    messages = body.messages[-20:]
    understanding = analyze_message(messages)

    async def generate():
        try:
             async for token in nevera_core.process(
                messages,
                body.provider,
                understanding
            ):
                yield token

        except Exception as exc:
            import traceback
            print("\nERREUR COMPLETE API CHAT :", flush=True)
            traceback.print_exc()
            yield "\n[ERREUR NEVERA] Une erreur est survenue pendant la génération."

    return StreamingResponse(
        generate(),
        media_type="text/plain; charset=utf-8"
    )
@app.get("/api/memory/consent")
async def get_memory_consent():
    return {"status": read_memory_consent()}


@app.post("/api/memory/consent")
async def set_memory_consent(body: dict):
    status = body.get("status")

    if status not in ("enabled", "disabled"):
        raise HTTPException(
            400,
            "Choix invalide. Utilisez enabled ou disabled."
        )

    save_memory_consent(status)

    return {"status": status}

@app.get("/api/memory")
async def get_memory():
    return {"memories": read_memories()}


@app.post("/api/memory")
async def add_memory(body: MemoryRequest):
    require_memory_consent()
    content = body.content.strip()

    if not content:
        raise HTTPException(400, "Le souvenir est vide.")

    memories = read_memories()

    normalized_content = " ".join(content.casefold().split())

    for memory in memories:
        existing_content = memory.get("content", "")
        existing = " ".join(existing_content.casefold().split())

        if existing == normalized_content:
            return {
                "status": "already_exists",
                "memory": memory
            }

        if are_memories_similar(existing_content, content):
            return {
                "status": "similar_exists",
                "memory": memory
            }

    memory = {
        "id": str(uuid.uuid4()),
        "content": content
    }

    memories.append(memory)
    save_memories(memories)

    return {
        "status": "saved",
        "memory": memory
    }
@app.put("/api/memory/{memory_id}")
async def update_memory(memory_id: str, body: MemoryRequest):
    require_memory_consent()
    content = body.content.strip()

    if not content:
        raise HTTPException(400, "Le souvenir est vide.")

    memories = read_memories()

    memory = next(
        (m for m in memories if m.get("id") == memory_id),
        None
    )

    if memory is None:
        raise HTTPException(404, "Souvenir introuvable.")

    normalized_content = " ".join(content.casefold().split())

    for existing in memories:
        if existing.get("id") != memory_id:
            normalized_existing = " ".join(
                existing.get("content", "").casefold().split()
            )

            if normalized_existing == normalized_content:
                raise HTTPException(
                    409,
                    "Un souvenir identique existe déjà."
                )

    memory["content"] = content
    save_memories(memories)

    return {
        "status": "updated",
        "memory": memory
    }

@app.delete("/api/memory/{memory_id}")
async def delete_memory(memory_id: str):
    memories = read_memories()
    updated = [m for m in memories if m.get("id") != memory_id]

    if len(updated) == len(memories):
        raise HTTPException(404, "Souvenir introuvable.")

    save_memories(updated)
    return {"status": "deleted"}
