
from .base import BaseSpecialist, SpecialistRequest, SpecialistResponse
from ..providers import analyze_image_with_gemini


class VisionSpecialist(BaseSpecialist):
    name = "vision"

    description = (
        "Spécialiste en analyse approfondie et compréhension "
        "d'images et de contenus visuels."
    )

    capabilities = [
        "analyse approfondie d'images",
        "compréhension de photographies",
        "analyse de captures d'écran",
        "lecture et interprétation de graphiques",
        "description visuelle détaillée",
        "analyse de documents scannés",
        "interprétation de scènes",
        "identification d'éléments visuels",
        "détection d'anomalies visuelles"
    ]

    async def execute(
        self,
        request: SpecialistRequest
    ) -> SpecialistResponse:

        images = request.context.get("images", [])
        prompt = request.context.get("prompt", "")

        if not images:
            return SpecialistResponse(
                specialist=self.name,
                content="Aucune image n'a été fournie.",
                success=False,
                error="missing_image"
            )

        try:
            analyses = []

            for image in images:
                image_data = image.get("data")
                mime_type = image.get("mime_type")

                if not image_data or not mime_type:
                    raise ValueError(
                        "Les données ou le format de l'image sont manquants."
                    )

                analysis = await analyze_image_with_gemini(
                    image_data=image_data,
                    mime_type=mime_type,
                    prompt=prompt
                )

                if not analysis:
                    raise ValueError(
                        "Le moteur de vision n'a retourné aucune analyse."
                    )

                analyses.append(analysis)

            content = "\n\n".join(analyses)

            return SpecialistResponse(
                specialist=self.name,
                content=content,
                success=True,
                metadata={
                    "provider": "gemini",
                    "images_analyzed": len(analyses)
                }
            )

        except Exception as error:
            return SpecialistResponse(
                specialist=self.name,
                content="",
                success=False,
                error=str(error),
                metadata={
                    "provider": "gemini",
                    "images_received": len(images)
                }
            )
