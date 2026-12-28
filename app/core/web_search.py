
import asyncio
from typing import Any

from tavily import TavilyClient

from .. import config


async def search_web(
    query: str,
    max_results: int = 5
) -> dict[str, Any]:
    """
    Effectue une recherche web avec Tavily.
    """

    api_key = getattr(config, "TAVILY_API_KEY", "")

    if not api_key:
        return {
            "available": False,
            "results": [],
            "error": "Clé API Tavily manquante."
        }

    if not query or not query.strip():
        return {
            "available": False,
            "results": [],
            "error": "Requête de recherche vide."
        }

    try:
        client = TavilyClient(api_key=api_key)

        response = await asyncio.wait_for(
            asyncio.to_thread(
                client.search,
                query=query.strip(),
                search_depth="basic",
                max_results=max_results,
                include_answer=False
            ),
            timeout=20
        )

        results = []

        for item in response.get("results", []):
            results.append({
                "title": item.get("title", ""),
                "url": item.get("url", ""),
                "content": item.get("content", ""),
                "score": item.get("score", 0)
            })

        return {
            "available": True,
            "results": results,
            "error": None
        }

    except asyncio.TimeoutError:
        return {
            "available": False,
            "results": [],
            "error": "La recherche Tavily a dépassé le délai de 20 secondes."
        }

    except Exception as exc:
        return {
            "available": False,
            "results": [],
            "error": str(exc)
        }
