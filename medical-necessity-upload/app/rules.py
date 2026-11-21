import json
from pathlib import Path

from app.models import Rule

RULES_PATH = Path(__file__).parent / "data" / "demo_rules.json"


def load_rules(path: Path = RULES_PATH) -> dict[str, Rule]:
    raw_rules = json.loads(path.read_text(encoding="utf-8"))
    rules = [Rule.model_validate(item) for item in raw_rules] if isinstance(raw_rules, list) else [
        Rule.model_validate(raw_rules)
    ]
    indexed = {rule.cpt_code.upper(): rule for rule in rules}
    if len(indexed) != len(rules):
        raise ValueError("Rule data contains duplicate procedure codes.")
    return indexed


RULES = load_rules()
