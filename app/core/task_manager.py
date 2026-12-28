
from dataclasses import dataclass, field
from enum import Enum


class TaskStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    BLOCKED = "blocked"


@dataclass
class TaskResult:
    task_id: str
    specialist: str
    status: TaskStatus
    content: str = ""
    error: str | None = None
    metadata: dict = field(default_factory=dict)


@dataclass
class ManagedTask:
    task_id: str
    specialist: str
    objective: str
    dependencies: list[str] = field(default_factory=list)
    status: TaskStatus = TaskStatus.PENDING


class TaskManager:
    """Organise les tâches et suit leur état d'exécution."""

    def __init__(self):
        self.tasks: dict[str, ManagedTask] = {}
        self.results: dict[str, TaskResult] = {}

    def add_task(self, task: ManagedTask) -> None:
        if not task.task_id.strip():
            raise ValueError("Identifiant de tâche vide.")

        if task.task_id in self.tasks:
            raise ValueError(f"Tâche déjà présente : {task.task_id}")

        if task.task_id in task.dependencies:
            raise ValueError("Une tâche ne peut pas dépendre d'elle-même.")

        if len(task.dependencies) != len(set(task.dependencies)):
            raise ValueError("Dépendances dupliquées.")

        for dependency in task.dependencies:
            if dependency not in self.tasks:
                raise ValueError(f"Dépendance inconnue : {dependency}")

        self.tasks[task.task_id] = task

        if self._has_cycle():
            del self.tasks[task.task_id]
            raise ValueError("Cycle détecté dans les dépendances.")

    def _has_cycle(self) -> bool:
        visited = set()
        active = set()

        def visit(task_id):
            if task_id in active:
                return True

            if task_id in visited:
                return False

            active.add(task_id)

            for dependency in self.tasks[task_id].dependencies:
                if visit(dependency):
                    return True

            active.remove(task_id)
            visited.add(task_id)
            return False

        return any(
            visit(task_id)
            for task_id in self.tasks
            if task_id not in visited
        )

    def get_ready_tasks(self) -> list[ManagedTask]:
        ready = []

        for task in self.tasks.values():
            if task.status != TaskStatus.PENDING:
                continue

            dependencies_completed = all(
                self.tasks[dependency].status == TaskStatus.COMPLETED
                for dependency in task.dependencies
            )

            if dependencies_completed:
                ready.append(task)

        return ready

    def start_task(self, task_id: str) -> None:
        task = self._get_task(task_id)

        if task.status != TaskStatus.PENDING:
            raise ValueError("La tâche n'est pas en attente.")

        if task not in self.get_ready_tasks():
            raise ValueError("Les dépendances ne sont pas terminées.")

        task.status = TaskStatus.RUNNING

    def complete_task(
        self,
        task_id: str,
        content: str,
        metadata: dict | None = None
    ) -> None:
        task = self._get_task(task_id)

        if task.status != TaskStatus.RUNNING:
            raise ValueError("La tâche n'est pas en cours.")

        task.status = TaskStatus.COMPLETED

        self.results[task_id] = TaskResult(
            task_id=task_id,
            specialist=task.specialist,
            status=TaskStatus.COMPLETED,
            content=content,
            metadata=metadata or {}
        )

    def fail_task(self, task_id: str, error: str) -> None:
        task = self._get_task(task_id)

        if task.status != TaskStatus.RUNNING:
            raise ValueError("La tâche n'est pas en cours.")

        task.status = TaskStatus.FAILED

        self.results[task_id] = TaskResult(
            task_id=task_id,
            specialist=task.specialist,
            status=TaskStatus.FAILED,
            error=error
        )

        self._block_dependents(task_id)

    def _block_dependents(self, failed_task_id: str) -> None:
        for task in self.tasks.values():
            if (
                task.status == TaskStatus.PENDING
                and failed_task_id in task.dependencies
            ):
                task.status = TaskStatus.BLOCKED
                self._block_dependents(task.task_id)

    def _get_task(self, task_id: str) -> ManagedTask:
        task = self.tasks.get(task_id)

        if task is None:
            raise KeyError(f"Tâche introuvable : {task_id}")

        return task

    def get_results(self) -> list[TaskResult]:
        return list(self.results.values())

    def reset(self) -> None:
        self.tasks.clear()
        self.results.clear()
