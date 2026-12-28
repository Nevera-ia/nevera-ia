from .base import BaseSpecialist, SpecialistRequest, SpecialistResponse
from .. import config
from ..providers import ask_ollama, ask_gemini


class DocumentsSpecialist(BaseSpecialist):
    name = "documents"

    description = (
        "Spécialiste en lecture, analyse, synthèse "
        "et rédaction de documents."
    )

    capabilities = [
        "analyse de PDF",
        "analyse de DOCX",
        "lecture de fichiers TXT",
        "extraction d'informations",
        "résumé documentaire",
        "comparaison de documents",
        "rédaction de rapports",
        "structuration de contenus"
    ]

    SYSTEM_INSTRUCTION = """
Tu es le spécialiste Documents de Nevera.ia.

Ta mission est de travailler sur des documents avec précision.

Règles :
- Respecte les informations présentes dans les documents.
- Ne fabrique jamais de contenu prétendument extrait.
- Distingue les informations du document de tes propres analyses.
- Signale les passages ambigus ou incomplets.
- Organise les résultats avec des titres et des sections claires.
- Adapte le format au type de document demandé.
- Ne prétends jamais avoir lu un fichier qui ne t'a pas été transmis.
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