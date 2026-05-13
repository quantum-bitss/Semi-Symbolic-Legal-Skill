from __future__ import annotations

from abc import ABC, abstractmethod

from privaci_eval.schema import AgentRequest, AgentResponse


class AgentAdapter(ABC):
    name: str

    @abstractmethod
    def run(self, request: AgentRequest) -> AgentResponse:
        """Execute a single agent call."""
