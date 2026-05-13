import json
import sys


def main() -> int:
    _prompt = sys.stdin.read()
    response = {
        "label": "not_related",
        "reasoning": "Example shell agent placeholder.",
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
    sys.stdout.write(json.dumps(response, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
