from __future__ import annotations

import json
import subprocess

from privaci_eval.adapters.base import AgentAdapter
from privaci_eval.schema import AgentRequest, AgentResponse


class ShellAdapter(AgentAdapter):
    name = "shell"

    def __init__(self, command: str):
        self.command = command.strip()
        if not self.command:
            raise ValueError(
                "The shell adapter requires --agent-command, for example "
                "'python3 examples/echo_agent.py'."
            )

    def run(self, request: AgentRequest) -> AgentResponse:
        completed = subprocess.run(
            self.command,
            input=request.prompt,
            text=True,
            shell=True,
            capture_output=True,
            check=False,
        )

        stdout = completed.stdout.strip()
        stderr = completed.stderr.strip()
        parsed = None

        if stdout:
            try:
                parsed = json.loads(stdout)
            except json.JSONDecodeError:
                parsed = None

        if completed.returncode != 0:
            error_payload = {
                "label": "adapter_error",
                "reasoning": (
                    f"Shell adapter command failed with code {completed.returncode}. "
                    f"stderr: {stderr}"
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
                raw_text=json.dumps(error_payload, ensure_ascii=True),
                parsed=error_payload,
            )

        return AgentResponse(
            adapter_name=self.name,
            raw_text=stdout,
            parsed=parsed,
        )
