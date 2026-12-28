
from dataclasses import dataclass
from typing import Any


@dataclass
class QualityReport:
    approved: bool
    score: float
    issues: list[str]
    recommendations: list[str]


class QualityControl:
    """
    Vérifie la qualité et la fiabilité des résultats des spécialistes.
    """

    ERROR_MARKERS = (
        "erreur de l'api gemini",
        "erreur de configuration",
        "erreur réseau",
        "erreur inattendue",
        "limite de requêtes atteinte",
        "impossible de joindre les serveurs",
    )

    def __init__(self, minimum_score: float = 0.6):
        if not 0 <= minimum_score <= 1:
            raise ValueError("Le score minimum doit être entre 0 et 1.")

        self.minimum_score = minimum_score

    def evaluate(
        self,
        objective: str,
        results: list[Any]
    ) -> QualityReport:

        issues = []
        recommendations = []
        score = 1.0

        if not objective.strip():
            issues.append("Objectif manquant.")
            score -= 0.5

        if not results:
            issues.append("Aucun résultat fourni.")
            score -= 0.7

        for index, result in enumerate(results, start=1):
            status = getattr(result, "status", None)
            content = getattr(result, "content", "")

            if status is not None and str(status) not in (
                "TaskStatus.COMPLETED",
                "completed"
            ):
                issues.append(
                    f"Le résultat {index} n'est pas terminé."
                )
                score -= 0.25

            if not isinstance(content, str) or not content.strip():
                issues.append(
                    f"Le résultat {index} est vide."
                )
                score -= 0.25
                continue

            normalized_content = content.lower()

            detected_errors = [
                marker
                for marker in self.ERROR_MARKERS
                if marker in normalized_content
            ]

            if detected_errors:
                issues.append(
                    f"Le résultat {index} contient un message d'erreur technique."
                )
                score -= 0.35

        if issues:
            recommendations.append(
                "Vérifier ou relancer les spécialistes en échec avant "
                "de produire la réponse finale."
            )

        score = max(0.0, min(1.0, score))

        return QualityReport(
            approved=score >= self.minimum_score and not issues,
            score=round(score, 2),
            issues=issues,
            recommendations=recommendations
        )
