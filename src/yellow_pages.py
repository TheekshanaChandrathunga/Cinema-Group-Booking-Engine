from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class ServiceDescription:
    service_type: str
    ontology: str
    language: str
    protocol: str
    properties: Dict[str, str] = field(default_factory=dict)


class YellowPagesRegistry:
    """Centralized Directory Facilitator (DF) mapping to JADE Yellow Pages."""

    def __init__(self) -> None:
        self._entries: Dict[str, ServiceDescription] = {}

    def register(self, provider_name: str, description: ServiceDescription) -> None:
        self._entries[provider_name] = description

    def search(
        self,
        service_type: str,
        city: Optional[str] = None,
    ) -> List[str]:
        matches: List[str] = []
        for provider_name, desc in self._entries.items():
            if desc.service_type != service_type:
                continue
            if city and desc.properties.get("city", "").lower() != city.lower():
                continue
            matches.append(provider_name)
        return matches
