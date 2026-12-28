import asyncio
import time
from typing import Any, AsyncIterator

from .. import config
from ..router import select_engine

from .base import SpecialistRequest, SpecialistResponse
from .planner import NeveraPlanner
from .specialists import create_specialist_registry
from .task_manager import TaskManager, ManagedTask
from .quality_control import QualityControl


class NeveraCore:
    """
    Cœur central de Nevera.ia.
    Coordonne les spécialistes avec TRINITY.
    """

    def __init__(
        self,
        registry=None,
        planner=None,
        task_manager=None,
        quality_control=None
    ):
        self.registry = (
            registry if registry is not None
            else create_specialist_registry()
        )

        self.planner = (
            planner if planner is not None
            else NeveraPlanner()
        )

        self.task_manager = (
            task_manager if task_manager is not None
            else TaskManager()
        )

        self.quality_control = (
            quality_control if quality_control is not None
            else QualityControl()
        )

    def _select_provider(self, messages, provider, understanding):
        if provider == "auto":
            selected = select_engine(messages, understanding)
        else:
            selected = provider

        if selected not in ("ollama", "gemini"):
            if getattr(config, "GEMINI_API_KEY", None):
                return "gemini"
            return "ollama"

        return selected

    async def process(
        self,
        messages: list[dict[str, Any]],
        provider: str = "auto",
        understanding: dict | None = None,
    ) -> AsyncIterator[str]:

        start_time = time.monotonic()

        def log(message):
            elapsed = time.monotonic() - start_time
            print(
                f"[TRINITY {elapsed:.1f}s] {message}",
                flush=True
            )

        if not messages:
            yield "Aucun message reçu."
            return

        log("Début du traitement.")

        selected_provider = self._select_provider(
            messages,
            provider,
            understanding
        )

        log(f"Fournisseur sélectionné : {selected_provider}")

        plan = self.planner.create_plan(
            messages,
            understanding
        )

        log(f"Plan créé : {len(plan.tasks)} tâche(s).")

        if not plan.tasks:
            yield "Aucun spécialiste adapté n'est disponible."
            return

        task_manager = TaskManager()
        task_definitions = {}

        for planned_task in plan.tasks:
            if planned_task.specialist == "vision":
                continue

            managed_task = ManagedTask(
                task_id=planned_task.task_id,
                specialist=planned_task.specialist,
                objective=planned_task.objective,
                dependencies=planned_task.dependencies
            )

            task_manager.add_task(managed_task)
            task_definitions[planned_task.task_id] = planned_task

        if not task_definitions:
            yield "Aucun spécialiste adapté n'est disponible."
            return

        async def execute_task(task_id):
            planned_task = task_definitions[task_id]
            specialist = self.registry.get(planned_task.specialist)

            log(f"Démarrage spécialiste : {planned_task.specialist}")

            if specialist is None or specialist.handler is None:
                task_manager.start_task(task_id)
                task_manager.fail_task(
                    task_id,
                    "Spécialiste indisponible."
                )
                log(f"Spécialiste indisponible : {planned_task.specialist}")
                return

            try:
                task_manager.start_task(task_id)

                dependency_results = [
                    result
                    for result in task_manager.get_results()
                    if result.task_id in planned_task.dependencies
                    and result.status.value == "completed"
                ]

                dependency_context = "\n\n".join(
                    f"RÉSULTAT DU SPÉCIALISTE {result.specialist.upper()} :\n"
                    f"{result.content}"
                    for result in dependency_results
                )

                enriched_messages = list(messages)

                if dependency_context:
                    enriched_messages.append({
                        "role": "user",
                        "content": (
                            "CONTEXTE DES SPÉCIALISTES PRÉCÉDENTS :\n\n"
                            + dependency_context
                            + "\n\nUtilise ces résultats pour accomplir "
                            "ta propre mission. Ne les ignore pas."
                        )
                    })

                request = SpecialistRequest(
                    objective=planned_task.objective,
                    messages=enriched_messages,
                    context={
                        "provider": selected_provider,
                        "understanding": understanding,
                        "intent": plan.intent,
                        "dependency_results": dependency_results
                    }
                )

                try:
                    response = await asyncio.wait_for(
                        specialist.handler(request),
                        timeout=150
                    )
                except asyncio.TimeoutError:
                    task_manager.fail_task(
                        task_id,
                        "Délai dépassé : le spécialiste a mis trop de temps à répondre."
                    )
                    log(f"TIMEOUT spécialiste : {planned_task.specialist}")
                    return

                if response.success and response.content.strip():
                    task_manager.complete_task(
                        task_id,
                        response.content,
                        metadata=response.metadata
                    )
                    log(
                        f"Terminé : {planned_task.specialist} "
                        f"({len(response.content)} caractères)."
                    )
                else:
                    task_manager.fail_task(
                        task_id,
                        response.error or "Réponse vide du spécialiste."
                    )
                    log(
                        f"Échec : {planned_task.specialist} "
                        f"— {response.error or 'réponse vide'}"
                    )

            except Exception as error:
                if task_manager.tasks[task_id].status.value == "running":
                    task_manager.fail_task(
                        task_id,
                        str(error)
                    )
                log(f"Exception {planned_task.specialist} : {error}")

        wave_number = 0

        while True:
            ready_tasks = task_manager.get_ready_tasks()

            if not ready_tasks:
                break

            wave_number += 1

            log(
                f"Vague {wave_number} : "
                + ", ".join(task.specialist for task in ready_tasks)
            )

            await asyncio.gather(
                *[
                    execute_task(task.task_id)
                    for task in ready_tasks
                ],
                return_exceptions=True
            )

            log(f"Fin de la vague {wave_number}.")

        unfinished_tasks = [
            task for task in task_manager.tasks.values()
            if task.status.value in ("pending", "blocked", "running")
        ]

        for task in unfinished_tasks:
            if task.status.value == "pending":
                task.status = type(task.status).BLOCKED

        results = task_manager.get_results()

        log(f"Résultats récupérés : {len(results)}.")

        report = self.quality_control.evaluate(
            objective=plan.intent,
            results=results
        )

        log(
            f"Contrôle qualité terminé : "
            f"score {report.score}/1.0, approuvé={report.approved}."
        )

        if not report.approved:
            quality_warnings = "\n".join(
                f"- {issue}" for issue in report.issues
            )

            quality_context = (
                "\n\nAVERTISSEMENT DU CONTRÔLE QUALITÉ :\n"
                f"Score : {report.score}/1.0\n"
                f"Problèmes détectés :\n{quality_warnings}\n"
                "La réponse finale doit tenir compte de ces limites "
                "et signaler les incertitudes."
            )
        else:
            quality_context = ""

        successful_results = [
            result for result in results
            if result.status.value == "completed"
            and result.content.strip()
        ]

        web_sources = []
        seen_urls = set()

        for result in successful_results:
            sources = result.metadata.get("web_sources", [])

            for source in sources:
                url = source.get("url", "").strip()

                if url and url not in seen_urls:
                    seen_urls.add(url)

                    web_sources.append({
                        "title": source.get("title", "Source"),
                        "url": url
                    })

        if not successful_results:
            errors = [
                result.error for result in results
                if result.error
            ]

            log("Aucun spécialiste n'a produit de résultat exploitable.")

            yield (
                "Je n'ai pas pu obtenir de résultat exploitable "
                "auprès des spécialistes."
            )

            if errors:
                yield "\n\nDétail : " + "; ".join(errors)

            return

        conversation = self.registry.get("conversation")

        if conversation is None or conversation.handler is None:
            log("Spécialiste Conversation indisponible.")

            for result in successful_results:
                yield result.content + "\n\n"
            return

        synthesis = "\n\n".join(
            f"SPÉCIALISTE : {result.specialist}\n"
            f"RÉSULTAT :\n{result.content}"
            for result in successful_results
        )

        synthesis += quality_context

        if web_sources:
            synthesis += "\n\nSOURCES INTERNET DISPONIBLES :\n"

            for index, source in enumerate(web_sources, start=1):
                synthesis += (
                    f"{index}. {source['title']}\n"
                    f"URL : {source['url']}\n"
                )

            synthesis += (
                "\nUtilise uniquement ces URL pour les références. "
                "N'invente aucune source et signale les informations "
                "qui ne sont pas confirmées par ces sources."
            )

        synthesis_request = SpecialistRequest(
            objective=(
                "Produire une réponse finale cohérente à partir "
                "des résultats des spécialistes."
            ),
            messages=messages + [
                {
                    "role": "user",
                    "content": (
                        "Voici les résultats obtenus par les spécialistes :\n\n"
                        + synthesis
                        + "\n\nRédige une réponse finale claire et cohérente. "
                        "Ne présente pas les résultats comme vérifiés "
                        "s'ils ne le sont pas. Signale les incertitudes."
                    )
                }
            ],
            context={
                "provider": selected_provider,
                "understanding": understanding,
                "system_instruction": (
                    "Tu es le coordinateur final de Nevera.ia. "
                    "Tu dois synthétiser les résultats fournis, "
                    "éviter les répétitions et ne pas inventer "
                    "d'informations absentes des résultats."
                )
            }
        )

        log("Démarrage de la synthèse finale.")

        try:
            final_response = await asyncio.wait_for(
                conversation.handler(synthesis_request),
                timeout=150
            )

            if final_response.success and final_response.content.strip():
                log(
                    f"Synthèse terminée : "
                    f"{len(final_response.content)} caractères."
                )
                yield final_response.content
            else:
                log("Synthèse échouée : utilisation des résultats individuels.")

                for result in successful_results:
                    yield result.content + "\n\n"

        except asyncio.TimeoutError:
            log("TIMEOUT pendant la synthèse finale.")

            yield (
                "La synthèse finale a dépassé le délai autorisé. "
                "Voici les résultats obtenus par les spécialistes :\n\n"
            )

            for result in successful_results:
                yield result.content + "\n\n"

        except Exception as error:
            log(f"Exception pendant la synthèse finale : {error}")

            for result in successful_results:
                yield result.content + "\n\n"

    async def analyze_image(
        self,
        image_data: bytes,
        mime_type: str,
        prompt: str = ""
    ) -> SpecialistResponse:

        specialist = self.registry.get("vision")

        if specialist is None or specialist.handler is None:
            return SpecialistResponse(
                specialist="vision",
                content="",
                success=False,
                error="Le spécialiste Vision est indisponible."
            )

        request = SpecialistRequest(
            objective=prompt or "Analyser l'image transmise en détail.",
            messages=[
                {
                    "role": "user",
                    "content": prompt or "Analyse cette image en détail."
                }
            ],
            context={
                "images": [
                    {
                        "data": image_data,
                        "mime_type": mime_type
                    }
                ],
                "prompt": prompt
            }
        )

        return await specialist.handler(request)