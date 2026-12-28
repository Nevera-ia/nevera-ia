from dataclasses import dataclass, field
from typing import Any, Callable


@dataclass
class Specialist:
    name: str
    description: str
    capabilities: list[str] = field(default_factory=list)
    provider: str = "auto"
    enabled: bool = True
    handler: Callable | None = None
    instance: Any = None


class SpecialistRegistry:
    """
    Registre central des spécialistes disponibles.
    """

    def __init__(self):
        self._specialists: dict[str, Specialist] = {}

    def register(self, specialist: Specialist) -> None:
        if specialist.name in self._specialists:
            raise ValueError(
                f"Le spécialiste '{specialist.name}' existe déjà."
            )

        self._specialists[specialist.name] = specialist

    def get(self, name: str) -> Specialist | None:
        specialist = self._specialists.get(name)

        if specialist and specialist.enabled:
            return specialist

        return None

    def get_all(self) -> list[Specialist]:
        return [
            specialist
            for specialist in self._specialists.values()
            if specialist.enabled
        ]

    def get_capabilities(self) -> dict[str, list[str]]:
        return {
            specialist.name: specialist.capabilities
            for specialist in self.get_all()
        }

    def disable(self, name: str) -> bool:
        specialist = self._specialists.get(name)

        if specialist is None:
            return False

        specialist.enabled = False
        return True

    def enable(self, name: str) -> bool:
        specialist = self._specialists.get(name)

        if specialist is None:
            return False

        specialist.enabled = True
        return True

    def __len__(self) -> int:
        return len(self.get_all())