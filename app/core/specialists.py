from .registry import Specialist, SpecialistRegistry

from .conversation_specialist import ConversationSpecialist
from .code_specialist import CodeSpecialist
from .research_specialist import ResearchSpecialist
from .vision_specialist import VisionSpecialist
from .reasoning_specialist import ReasoningSpecialist
from .documents_specialist import DocumentsSpecialist


def create_specialist_registry() -> SpecialistRegistry:
    registry = SpecialistRegistry()

    specialists = [
        ConversationSpecialist(),
        CodeSpecialist(),
        ResearchSpecialist(),
        VisionSpecialist(),
        ReasoningSpecialist(),
        DocumentsSpecialist(),
    ]

    for specialist in specialists:
        registry.register(
            Specialist(
                name=specialist.name,
                description=specialist.description,
                capabilities=specialist.capabilities,
                provider="auto",
                handler=specialist.execute,
                instance=specialist,
            )
        )

    return registry