"""Step 0: list the Gemini models your API key can use, and check config/models.yaml against them.

Usage: python scripts/check_models.py
"""

from common.config import models_config
from common.llm.gemini import GeminiClient


def main() -> None:
    client = GeminiClient().raw
    available: dict[str, list[str]] = {}
    for m in client.models.list():
        name = m.name.removeprefix("models/")
        available[name] = list(getattr(m, "supported_actions", None) or [])

    print("Models that can answer (generateContent):")
    for name, actions in sorted(available.items()):
        if "generateContent" in actions:
            print("  ", name)
    print("\nModels that can embed (embedContent):")
    for name, actions in sorted(available.items()):
        if "embedContent" in actions:
            print("  ", name)

    print("\nChecking config/models.yaml:")
    ok = True
    for role, entry in models_config()["models"].items():
        found = entry["name"] in available
        ok &= found
        print(f"   {role:<10} {entry['name']:<30} {'OK' if found else 'NOT FOUND - update models.yaml'}")
    print("\nAll configured models available." if ok else "\nFix the models marked NOT FOUND.")


if __name__ == "__main__":
    main()
