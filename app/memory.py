
import json
from pathlib import Path
from uuid import uuid4

MEMORY_FILE = Path(__file__).parent / "memory.json"

def load_memories():
    if not MEMORY_FILE.exists():
        return []

    try:
        data = json.loads(MEMORY_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except (json.JSONDecodeError, OSError):
        return []

def save_memories(memories):
    MEMORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    temporary_file = MEMORY_FILE.with_suffix(".tmp")

    temporary_file.write_text(
        json.dumps(memories, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    temporary_file.replace(MEMORY_FILE)

def add_memory(content):
    content = content.strip()

    if not content:
        raise ValueError("Le souvenir est vide.")

    if len(content) > 500:
        raise ValueError("Le souvenir est trop long.")

    memories = load_memories()

    memory = {
        "id": str(uuid4()),
        "content": content
    }

    memories.append(memory)
    save_memories(memories)

    return memory

def delete_memory(memory_id):
    memories = load_memories()
    updated = [m for m in memories if m.get("id") != memory_id]

    if len(updated) == len(memories):
        return False

    save_memories(updated)
    return True
