"""The rules of the writing guide, and which of them go into an order.

A rule says for which steps it has a wording and for which choices of the listener it holds. The program only
picks them, without AI, so the same brief always gives the same orders. The rules are private, as part `regeln`
of the guide: docs/decisions/0038.

    - name: ...
      schritte: {step: wording, ...}     # a rule may say it differently in each step
      gilt: {scale: [choice, ...]}       # optional: only if the brief has one of these choices, on every scale named
      zusatz: {scale: {choice: wording}} # optional: said in addition for this choice
"""

import yaml

from podcast.guide import GuideError

PART = "regeln"
KEYS = {"name", "schritte", "gilt", "zusatz"}


def load(guide: dict) -> list[dict]:
    """The rules of the guide in their order. A rule that could never hold is refused, not left out quietly."""
    if PART not in guide["parts"]:
        raise GuideError(f"Version {guide['version']} of the writing guide has no part '{PART}' with the rules.")
    try:
        rules = yaml.safe_load(guide["parts"][PART])
    except yaml.YAMLError as exc:
        raise GuideError(f"The rules of the writing guide are not valid YAML: {exc}") from exc
    if not isinstance(rules, list) or not rules:
        raise GuideError("The rules of the writing guide are not a list.")
    for rule in rules:
        _check(rule, guide["scales"])
    return rules


def lines(guide: dict, step: str, values: dict) -> str:
    """The wording of all rules for this step and these values, one line each. Empty if none holds."""
    chosen, steps = [], set()
    for rule in load(guide):
        steps |= set(rule["schritte"])
        if step in rule["schritte"] and all(values.get(scale) in given for scale, given in _holds(rule).items()):
            added = [by_choice.get(values.get(scale)) for scale, by_choice in rule.get("zusatz", {}).items()]
            chosen.append("- " + " ".join([rule["schritte"][step].strip(), *filter(None, added)]))
    if step not in steps:
        raise GuideError(f"The writing guide has no rule for the step '{step}'.")
    return "\n".join(chosen)


def _holds(rule: dict) -> dict:
    return rule.get("gilt", {})


def _check(rule: dict, scales: dict) -> None:
    name = rule.get("name") if isinstance(rule, dict) else None
    if not name or not isinstance(rule.get("schritte"), dict) or not rule["schritte"] or set(rule) - KEYS:
        raise GuideError(f"A rule of the writing guide is not complete or has unknown entries: {name or rule}")
    if not all(isinstance(text, str) and text.strip() for text in rule["schritte"].values()):
        raise GuideError(f"The rule '{name}' has a step without wording.")
    for key in ("gilt", "zusatz"):
        given, kind = rule.get(key, {}), list if key == "gilt" else dict
        if not isinstance(given, dict) or not all(isinstance(choices, kind) for choices in given.values()):
            raise GuideError(f"The rule '{name}' does not say for which choices '{key}' is meant.")
        for scale, choices in given.items():
            unknown = [choice for choice in choices if choice not in scales.get(scale, {}).get("auswahl", {})]
            if unknown or not choices:
                raise GuideError(f"The rule '{name}' names a choice that does not exist: {scale} {unknown}")
