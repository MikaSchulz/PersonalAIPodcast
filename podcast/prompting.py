"""What the steps that ask the AI have in common: prompts from files, the wish and answer formats."""

from pathlib import Path

PROMPTS = Path(__file__).parent / "prompts"

TEXT = {"type": "string"}


def object_of(**properties) -> dict:
    """The JSON schema of an object in which every field is required."""
    return {
        "type": "object",
        "properties": properties,
        "required": list(properties),
        "additionalProperties": False,
    }


def list_of(items: dict) -> dict:
    return {"type": "array", "items": items}


def one_of(*values: str) -> dict:
    return {"type": "string", "enum": list(values)}


SEARCHES = list_of(object_of(terms=TEXT, angle=TEXT))


def system_prompt(name: str, **values) -> str:
    return (PROMPTS / f"{name}.md").read_text(encoding="utf-8").format(**values)


def wish(order: dict) -> str:
    """Only what every step may know. Personal details stay out, because search queries leave our hands."""
    return f"<topic>{order['topic']}</topic>\n<listener_note>{order['note'] or 'none'}</listener_note>"


def bullets(texts: list[str]) -> str:
    return "\n".join(f"- {text}" for text in texts) or "none"
