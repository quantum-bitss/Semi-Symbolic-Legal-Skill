from __future__ import annotations

import json

from privaci_eval.adapters.base import AgentAdapter
from privaci_eval.schema import AgentRequest, AgentResponse


class MockAdapter(AgentAdapter):
    name = "mock"

    def run(self, request: AgentRequest) -> AgentResponse:
        payload = {
            "label": "not_related",
            "reasoning": (
                "Mock adapter placeholder. Replace this adapter with a real agent "
                "implementation for benchmark runs."
            ),
            "followed_articles": [],
            "violated_articles": [],
            "ci_elements": {
                "sender": [],
                "recipient": [],
                "subject": [],
                "information_type": [],
                "consent_form": "",
                "purpose": "",
            },
        }
        return AgentResponse(
            adapter_name=self.name,
            raw_text=json.dumps(payload, ensure_ascii=True),
            parsed=payload,
        )
