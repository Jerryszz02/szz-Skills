"""Recalculate one reviewed candidate. Read JSON only, never fetch URLs."""
import argparse
import json
from pathlib import Path
from urllib.parse import urlsplit

# Limits follow the factor order in references/scoring-rules.md.
RULES = {
    "demand": ((25, 25, 20, 20, 10), 40, 65),
    "market": ((30, 20, 20, 20, 10), 35, 60),
    "gap": ((25, 30, 20, 15, 10), 25, 60),
}


def field(row, name):
    value = row.get(name) if isinstance(row, dict) else None
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Missing or blank {name}")
    return value.strip().casefold()


def check(candidate, index=None):
    key = field(candidate, "key")
    scores = {}
    issues = []
    for name, (limits, _, minimum) in RULES.items():
        values = candidate.get(name)
        if not isinstance(values, list) or len(values) != len(limits):
            raise ValueError(f"{name} requires {len(limits)} factors")
        for value, limit in zip(values, limits):
            if type(value) is not int or not 0 <= value <= limit:
                raise ValueError(f"{name} expects integer factors capped at {limits}")
        scores[name] = sum(values)
        if scores[name] < minimum:
            issues.append(name)
    weighted = sum(scores[k] * RULES[k][1] for k in scores)
    if weighted < 7000:
        issues.append("overall")

    evidence = candidate.get("evidence")
    if not isinstance(evidence, list):
        raise ValueError("Expected evidence list")
    # Require a deduplicated selection so row order cannot change the outcome.
    seen = {k: set() for k in ("author", "material", "url")}
    sources = set()
    for row in evidence:
        for name, values in seen.items():
            value = field(row, name)
            if name == "url":
                # A fragment can identify a specific comment in a shared thread.
                value = row[name].strip()
                parsed = urlsplit(value)
                if parsed.scheme not in ("http", "https") or not parsed.hostname:
                    raise ValueError("Expected an evidence URL")
            if value in values:
                raise ValueError(f"Duplicate {name}, reconcile evidence first")
            values.add(value)
        sources.add(field(row, "source_type"))
    if len(evidence) < 8:
        issues.append("evidence")
    if len(sources) < 3:
        issues.append("source_types")
    count = candidate.get("competitors")
    if type(count) is not int or count < 0:
        raise ValueError("Expected a non-negative integer competitor count")
    if count > 10:
        issues.append("competition")
    elif count > 5 and candidate.get("shared_gap_verified") is not True:
        issues.append("shared_gap")

    history = "unchecked"
    if index is not None:
        if not isinstance(index, dict) or not isinstance(index.get("opportunities"), list):
            raise ValueError("Expected index.opportunities list")
        keys = [field(row, "key") for row in index["opportunities"]]
        if len(keys) != len(set(keys)):
            raise ValueError("Duplicate opportunity keys in index")
        history = "known" if key in keys else "unlisted"
    return {**scores, "overall": weighted / 100, "evidence": len(evidence),
            "source_types": len(sources), "history": history, "failed_checks": issues}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--index", type=Path)
    args = parser.parse_args()
    try:
        candidate = json.loads(args.candidate.read_text(encoding="utf-8"))
        index = None
        if args.index:
            index = json.loads(args.index.read_text(encoding="utf-8"))
            if index is None:
                raise ValueError("Empty index")
        result = check(candidate, index)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
