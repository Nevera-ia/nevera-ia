
from .base import BaseSpecialist, SpecialistRequest, SpecialistResponse
from .. import config
from ..providers import ask_ollama, ask_gemini
from .web_search import search_web

class ResearchSpecialist(BaseSpecialist):
    name = "research"

    description = (
        "Spécialiste en recherche d'informations, "
        "analyse de sources et vérification des faits."
    )

    capabilities = [
        "recherche d'informations",
        "analyse de sources",
        "vérification des faits",
        "comparaison de données",
        "détection de contradictions",
        "synthèse documentaire",
        "analyse de marché",
        "identification des incertitudes"
    ]

    SYSTEM_INSTRUCTION = """
Tu es le spécialiste Research de Nevera.ia.

Ta mission est d'analyser et de synthétiser des informations
avec rigueur et de vérifier les faits à partir des sources disponibles.

Règles :
- Distingue les faits vérifiés des hypothèses.
- Ne fabrique jamais de sources, de liens ou de citations.
- Utilise les résultats de recherche Internet lorsqu'ils sont fournis.
- Associe les affirmations importantes aux URL des sources correspondantes.
- Vérifie la date des informations lorsqu'elle est importante.
- Signale les contradictions entre les sources.
- Indique clairement les éléments qui restent incertains.
- Structure les comparaisons de manière neutre.
- Ne prétends jamais avoir vérifié une information si aucune source
  pertinente ne permet de le faire.
- Si aucune recherche Internet n'est disponible, indique cette limite.
"""

    async def execute(
        self,
        request: SpecialistRequest
    ) -> SpecialistResponse:

        provider = (
            request.context.get("provider")
            or self.provider
            or config.DEFAULT_PROVIDER
        )

        try:
            user_query = ""

            for message in reversed(request.messages):
                if message.get("role") == "user":
                    user_query = str(message.get("content", ""))
                    break

            search_query = (
                request.objective + "\n" + user_query
            ).strip()

            search_data = await search_web(
                query=search_query[:4000],
                max_results=5
            )

            enriched_messages = list(request.messages)

            if search_data["available"]:
                sources_context = []

                for index, result in enumerate(
                    search_data["results"],
                    start=1
                ):
                    sources_context.append(
                        f"SOURCE {index}\n"
                        f"Titre : {result['title']}\n"
                        f"URL : {result['url']}\n"
                        f"Informations : {result['content']}"
                    )

                if sources_context:
                    enriched_messages.append({
                        "role": "user",
                        "content": (
                            "RÉSULTATS DE RECHERCHE INTERNET TAVILY :\n\n"
                            + "\n\n".join(sources_context)
                            + "\n\nAnalyse ces sources avec esprit critique. "
                            "Ne considère pas automatiquement chaque source "
                            "comme fiable. Cite les URL réellement fournies."
                        )
                    })

            else:
                enriched_messages.append({
                    "role": "user",
                    "content": (
                        "LIMITATION DE RECHERCHE : aucune recherche Internet "
                        "n'a pu être effectuée. Ne prétends pas avoir vérifié "
                        "les faits sur Internet et signale cette limite."
                    )
                })

            enriched_request = SpecialistRequest(
                objective=request.objective,
                messages=enriched_messages,
                context=request.context
            )

            if provider == "gemini":
                content = await self._ask_gemini(enriched_request)
            else:
                content = await self._ask_ollama(enriched_request)

            return SpecialistResponse(
                specialist=self.name,
                content=content,
                success=True,
                metadata={
                    "provider": provider,
                    "web_search_used": search_data["available"],
                    "web_sources_count": len(search_data["results"]),
                    "web_search_error": search_data["error"],
                    "web_sources": [
                        {
                            "title": result["title"],
                            "url": result["url"]
                        }
                        for result in search_data["results"]
                        if result.get("url")
                    ]
                }
            )

        except Exception as error:
            return SpecialistResponse(
                specialist=self.name,
                content="",
                success=False,
                error=str(error),
                metadata={
                    "provider": provider,
                    "web_search_used": False
                }
            )

    async def _ask_ollama(self, request):
        response = []

        async for token in ask_ollama(
            request.messages,
            system_instruction=self.SYSTEM_INSTRUCTION
        ):
            response.append(token)

        return "".join(response)

    async def _ask_gemini(self, request):
        response = []

        async for token in ask_gemini(
            request.messages,
            getattr(config, "GEMINI_API_KEY", None),
            getattr(config, "GEMINI_MODEL", "gemini-3.5-flash-lite"),
            system_instruction=self.SYSTEM_INSTRUCTION
        ):
            response.append(token)

        return "".join(response)