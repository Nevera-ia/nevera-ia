from .base import BaseSpecialist, SpecialistRequest, SpecialistResponse
from .. import config
from ..providers import ask_ollama, ask_gemini


class ConversationSpecialist(BaseSpecialist):
    name = "conversation"

    description = (
        "Gère les conversations naturelles, "
        "le contexte utilisateur et la synthèse des réponses."
    )

    capabilities = [
        "conversation",
        "compréhension du contexte",
        "dialogue naturel",
        "continuité des échanges",
        "synthèse des résultats",
        "formulation des réponses finales"
    ]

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
            if provider == "gemini":
                content = await self._ask_gemini(request)
            else:
                content = await self._ask_ollama(request)

            return SpecialistResponse(
                specialist=self.name,
                content=content,
                success=True,
                metadata={"provider": provider}
            )

        except Exception as error:
            return SpecialistResponse(
                specialist=self.name,
                content="",
                success=False,
                error=str(error),
                metadata={"provider": provider}
            )

    async def _ask_ollama(self, request):
        response = []

        async for token in ask_ollama(
            request.messages,
            understanding=request.context.get("understanding"),
            system_instruction=request.context.get("system_instruction")
        ):
            response.append(token)

        return "".join(response)

    async def _ask_gemini(self, request):
        response = []

        async for token in ask_gemini(
            request.messages,
            getattr(config, "GEMINI_API_KEY", None),
            getattr(config, "GEMINI_MODEL", "gemini-3.5-flash-lite"),
            understanding=request.context.get("understanding"),
            system_instruction=request.context.get("system_instruction")
        ):
            response.append(token)

        return "".join(response)