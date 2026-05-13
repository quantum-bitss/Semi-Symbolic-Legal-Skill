from privaci_eval.adapters.base import AgentAdapter
from privaci_eval.adapters.mock import MockAdapter
from privaci_eval.adapters.shell import ShellAdapter


def build_adapter(name: str, **kwargs) -> AgentAdapter:
    normalized = name.strip().lower()
    if normalized == "mock":
        return MockAdapter()
    if normalized == "shell":
        return ShellAdapter(command=kwargs.get("agent_command", ""))
    raise ValueError(
        f"Unknown adapter '{name}'. Available adapters: mock, shell. "
        "Add new adapters in privaci_eval/adapters/__init__.py."
    )
