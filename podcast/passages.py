"""Sample passages for a profile of the library, so a human can say which one sounds like it.

A profile on paper says how an episode should be told. Whether a model can write that way only shows in
text. So the model writes three short passages for a profile, all from the same invented material, and the
typical first draft it should not write. A second call removes the weakest of the three. The two that are
left are shown to a human as "A or B", and the program has no favourite among them. Nothing here reaches an
episode: the passages are style samples on invented material. Design: docs/style-profile.md.
"""

from podcast import styles
from podcast.ai import AI
from podcast.prompting import TEXT, list_of, object_of, one_of, system_prompt

WRITTEN = object_of(material=TEXT, passages=list_of(TEXT), first_draft=TEXT, why_not=TEXT)
SORTED = object_of(weakest=one_of("1", "2", "3"), reason=TEXT)
COUNT = 3
MAX_WRITTEN = 6_000
MAX_SORTED = 3_000


def describe(profile: dict) -> str:
    """A profile as the model reads it: whom it is for, who speaks, how it is built, and its values in words."""
    values = "\n".join(f"- {scale}: {styles.in_words(scale, value)}" for scale, value in profile["values"].items())
    rules = "\n".join(f"- {rule}" for rule in profile.get("rules") or [])
    return (
        f"<profile>\n<title>{profile['title']}</title>\n<for_whom>{profile['fits']}</for_whom>\n"
        f"<hosts>{profile['hosts']}</hosts>\n<structure>{profile['structure']}</structure>\n"
        f"<rules>\n{rules}\n</rules>\n<how_it_sounds>\n{values}\n</how_it_sounds>\n</profile>"
    )


def write(profile: dict, claude: AI, model: str) -> dict:
    """Three passages in the way of telling of a profile, and the first draft it should not be."""
    found = claude.ask(
        "passages", model, system_prompt("passages"), describe(profile), MAX_WRITTEN, schema=WRITTEN
    ).data
    passages = [text.strip() for text in found["passages"] if text.strip()]
    if len(passages) != COUNT:
        raise ValueError(f"'{profile['title']}': {COUNT} passages were asked for, {len(passages)} came back")
    return {"material": found["material"], "passages": passages, "first_draft": found["first_draft"].strip(),
            "why_not": found["why_not"]}  # fmt: skip


def sort(profile: dict, written: dict, claude: AI, model: str) -> dict:
    """Removes the weakest of the three. Such a judge is unreliable for taste, so it only names one to drop."""
    numbered = "\n".join(f'<passage number="{n}">\n{text}\n</passage>' for n, text in enumerate(written["passages"], 1))
    prompt = f"{describe(profile)}\n{numbered}"
    found = claude.ask("sorting", model, system_prompt("sorting"), prompt, MAX_SORTED, schema=SORTED).data
    dropped = int(found["weakest"]) - 1
    kept = [text for n, text in enumerate(written["passages"]) if n != dropped]
    return {"a": kept[0], "b": kept[1], "dropped": written["passages"][dropped], "why_dropped": found["reason"]}


def make(name: str, claude: AI, model: str, keep=lambda written: None) -> dict:
    """`keep` gets the three passages as soon as they are written, so they are not lost if the sorting fails."""
    profile = styles.load(name)
    written = write(profile, claude, model)
    keep({"profile": name} | written)
    return (
        {"profile": name, "title": profile["title"], "fits": profile["fits"]}
        | written
        | sort(profile, written, claude, model)
    )


def readable(results: list[dict]) -> str:
    """The pairs for a human to read. It does not say which passage was dropped or why."""
    parts = ["# A or B\n\nFor each way of telling: which passage sounds like it, A or B, or neither?"]
    for result in results:
        parts.append(
            f"## {result['title']}\n\n{result['fits']}\n\n"
            f"Both passages tell the same invented material: {result['material']}\n\n"
            f"### A\n\n{_lines(result['a'])}\n\n### B\n\n{_lines(result['b'])}"
        )
    return "\n\n".join(parts) + "\n"


def _lines(passage: str) -> str:
    """Each line of speech as a paragraph of its own, so it stays readable where single line breaks are joined."""
    return "\n\n".join(line.strip() for line in passage.splitlines() if line.strip())
