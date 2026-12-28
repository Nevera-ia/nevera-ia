from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class SpecialistRequest:
    objective: str
    messages: list[dict[str, Any]]
    context: dict[str, Any] = field(default_factory=dict)


@dataclass
class SpecialistResponse:
    specialist: str
    content: str
    success: bool = True
    error: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


class BaseSpecialist(ABC):
    """
    Interface commune de tous les spécialistes Nevera.
    """

    name: str = "base"
    description: str = ""
    capabilities: list[str] = []

    def __init__(self, provider=None):
        self.provider = provider

    @abstractmethod
    async def execute(
        self,
        request: SpecialistRequest
    ) -> SpecialistResponse:
        """
        Exécute la mission confiée au spécialiste.
        Chaque spécialiste implémente sa propre logique.
        """
        raise NotImplementedError

    def get_info(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "capabilities": self.capabilities,
            "provider": type(self.provider).__name__
            if self.provider is not None else None
        }