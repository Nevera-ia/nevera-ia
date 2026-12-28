from .base import BaseSpecialist, SpecialistRequest, SpecialistResponse
from .. import config
from ..providers import ask_ollama, ask_gemini


class ReasoningSpecialist(BaseSpecialist):
    name = "reasoning"

    description = (
        "Spécialiste en raisonnement, analyse approfondie "
        "et résolution de problèmes complexes."
    )

    capabilities = [
        "analyse de problèmes complexes",
        "décomposition de tâches",
        "raisonnement logique",
        "comparaison d'hypothèses",
        "détection d'incohérences",
        "planification stratégique",
        "évaluation de solutions",
        "analyse des incertitudes"
    ]

    SYSTEM_INSTRUCTION = """
Tu es le spécialiste Reasoning de Nevera.ia.

Ta mission est d'analyser les problèmes avec rigueur.

Méthode :
1. Comprendre précisément le problème.
2. Identifier les faits et les informations manquantes.
3. Examiner les différentes hypothèses.
4. Comparer les solutions possibles.
5. Repérer les contradictions et les risques.
6. Formuler une conclusion claire et justifiée.

Règles :
- Ne présente jamais une hypothèse comme un fait.
- Signale les incertitudes.
- Ne fabrique aucune information.
- Vérifie la cohérence de tes conclusions.
- Privilégie les solutions réalisables.
- Adapte le niveau de détail à la difficulté.
"""

    async def execute(
        self,
        request: SpecialistRequest
    ) -> SpecialistResponse:

        provider = (
            request.context.get("provider")
            or self. provider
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