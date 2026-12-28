
from dataclasses import dataclass, field
from typing import Any
from uuid import uuid4


@dataclass
class Task:
    specialist: str
    objective: str
    dependencies: list[str] = field(default_factory=list)
    task_id: str = field(default_factory=lambda: uuid4().hex[:12])


@dataclass
class ExecutionPlan:
    intent: str
    tasks: list[Task]
    requires_collaboration: bool = False


class NeveraPlanner:
    """
    Analyse les demandes et prépare des plans d'exécution TRINITY.
    """

    def create_plan(
        self,
        messages: list[dict[str, Any]],
        understanding: dict | None = None,
    ) -> ExecutionPlan:

        last_message = self._get_last_message(messages)
        text = last_message.casefold()

        intent = (
            understanding.get("intent", "unknown")
            if understanding else "unknown"
        )

        specialists = self._detect_specialists(text)

        tasks = []
        root_task_id = None

        for name in specialists:
            if name == "vision":
                continue

            task = Task(
                specialist=name,
                objective=self._build_objective(name, last_message),
                dependencies=(
                    [root_task_id] if root_task_id else []
                )
            )

            tasks.append(task)

            if root_task_id is None:
                root_task_id = task.task_id

        return ExecutionPlan(
            intent=intent,
            tasks=tasks,
            requires_collaboration=len(tasks) > 1
        )

    @staticmethod
    def _get_last_message(messages: list[dict]) -> str:
        for message in reversed(messages):
            if message.get("role") == "user":
                content = message.get("content", "")
                return content if isinstance(content, str) else ""
        return ""

    @staticmethod
    def _detect_specialists(text: str) -> list[str]:
        specialists = []

        code_terms = (
            "python", "code", "programmation", "programmer",
            "bug", "erreur", "javascript", "html", "css",
            "développe", "développer", "site web", "application",
            "logiciel", "fonction", "script", "api"
        )

        research_terms = (
            "recherche", "actualité", "sources", "marché",
            "étude", "compare", "comparaison", "informations",
            "concurrents", "concurrence", "données", "vérifie",
            "vérification"
        )

        document_terms = (
            "rapport", "document", "pdf", "dossier",
            "présentation", "rédige", "rédiger", "résume",
            "résumé", "compte rendu", "fichier"
        )

        vision_terms = (
            "image", "photo", "capture", "illustration",
            "visuel", "graphique", "screenshot", "dessin"
        )

        reasoning_terms = (
            "analyse", "stratégie", "architecture", "plan",
            "complexe", "évalue", "évaluer", "problème",
            "solution", "conception", "décision", "organiser"
        )

        if any(term in text for term in code_terms):
            specialists.append("code")

        if any(term in text for term in research_terms):
            specialists.append("research")

        if any(term in text for term in document_terms):
            specialists.append("documents")

        if any(term in text for term in vision_terms):
            specialists.append("vision")

        if any(term in text for term in reasoning_terms):
            specialists.append("reasoning")

        if not specialists:
            specialists.append("conversation")

        return specialists

    @staticmethod
    def _build_objective(specialist: str, message: str) -> str:
        objectives = {
            "code": (
                "Analyser et traiter les aspects de programmation "
                "et de développement."
            ),
            "research": (
                "Identifier et analyser les informations et les sources "
                "nécessaires. Signaler les éléments non vérifiés."
            ),
            "documents": (
                "Structurer, analyser ou préparer les contenus "
                "documentaires demandés."
            ),
            "vision": (
                "Analyser les éléments visuels transmis dans la demande."
            ),
            "reasoning": (
                "Analyser le problème, examiner les contraintes "
                "et comparer les solutions."
            ),
            "conversation": (
                "Répondre naturellement à la demande de l'utilisateur."
            )
        }

        return f"{objectives[specialist]}\nDemande : {message}"
