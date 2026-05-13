from __future__ import annotations

import json
import sys


def main() -> int:
    payload = json.loads(sys.stdin.read())
    skill = payload["skill"]
    case = payload["case"]

    rendered_instructions = (
        f"{skill['instructions'].strip()}\n\n"
        "Additional skill context:\n"
        f"- Domain focus: {case['domain']}\n"
        "- Follow the requested JSON schema strictly.\n"
        "- Prefer conservative legal judgments when facts are underspecified.\n"
    )

    result = {
        "rendered_instructions": rendered_instructions,
        "metadata": {
            "hook_name": "skill_hook_echo",
            "domain": case["domain"],
        },
    }
    sys.stdout.write(json.dumps(result, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
