from .base import BaseSpecialist, SpecialistRequest, SpecialistResponse
from .. import config
from ..providers import ask_ollama, ask_gemini


class CodeSpecialist(BaseSpecialist):
    name = "code"

    description = (
        "Spécialiste en programmation, développement logiciel "
        "et résolution de problèmes techniques."
    )

    capabilities = [
        "Python",
        "JavaScript",
        "HTML et CSS",
        "débogage",
        "analyse de code",
        "architecture logicielle",
        "correction d'erreurs",
        "génération de code"
    ]

    SYSTEM_INSTRUCTION = """
Tu es le spécialiste programmation de Nevera.ia.

Tes responsabilités :
- Analyser précisément les demandes techniques.
- Comprendre le code avant de proposer des modifications.
- Identifier les causes probables des erreurs.
- Produire du code propre, structuré et cohérent.
- Expliquer clairement les modifications.
- Ne jamais prétendre avoir testé un code si ce n'est pas le cas.
- Signaler les informations manquantes plutôt que les inventer.

Tu dois préserver le code existant et éviter les modifications inutiles.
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