"""Benchmark: diffs with one planted bug each, plus clean diffs that should get silence."""

import difflib
import json
import math
from dataclasses import dataclass
from pathlib import Path

from .review import ReviewError, review

TOLERANCE = 1


@dataclass(frozen=True)
class Case:
    id: str
    diff: str
    path: str
    bug_line: int | None  # None: clean diff


def load(path: Path) -> list[Case]:
    cases = []
    for raw in json.loads(path.read_text()):
        before, after = raw["before"].splitlines(), raw["after"].splitlines()
        name = raw["path"]
        diff = "\n".join(
            difflib.unified_diff(before, after, f"a/{name}", f"b/{name}", lineterm="")
        )
        bug = raw.get("bug")
        line = None
        if bug:
            hits = [i for i, text in enumerate(after, 1) if bug in text]
            if len(hits) != 1:
                raise ValueError(f"{raw['id']}: bug marker must match exactly one line")
            line = hits[0]
        cases.append(Case(raw["id"], diff, name, line))
    return cases


def wilson(hits: int, total: int, z: float = 1.96) -> tuple[float, float]:
    if not total:
        return (0.0, 1.0)
    p = hits / total
    centre = p + z * z / (2 * total)
    spread = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total))
    scale = 1 + z * z / total
    return (max(0.0, (centre - spread) / scale), min(1.0, (centre + spread) / scale))


def score(results: list[tuple[Case, list | None]]) -> dict:
    """None as comments means the run errored: excluded, never counted as a miss."""
    done = [(c, comments) for c, comments in results if comments is not None]
    buggy = [(c, cm) for c, cm in done if c.bug_line is not None]
    clean = [cm for c, cm in done if c.bug_line is None]
    caught = sum(
        any(x.path == c.path and abs(x.line - c.bug_line) <= TOLERANCE for x in cm)
        for c, cm in buggy
    )
    total = sum(len(cm) for _, cm in done)
    return {
        "cases": len(done),
        "errors": len(results) - len(done),
        "bugs": len(buggy),
        "caught": caught,
        "recall": caught / len(buggy) if buggy else None,
        "recall_ci": wilson(caught, len(buggy)),
        "comments": total,
        # At most one comment per case can match the planted bug.
        "precision": caught / total if total else None,
        "precision_ci": wilson(caught, total),
        "clean": len(clean),
        "noise_per_clean": sum(map(len, clean)) / len(clean) if clean else None,
    }


def run(cases: list[Case], model, strategy: str):
    results, details = [], []
    for case in cases:
        try:
            comments = review(case.diff, model, strategy)
            details.append({"id": case.id, "comments": [c.to_dict() for c in comments]})
        except Exception as error:  # noqa: BLE001 - one failed case must not lose the run
            if not isinstance(error, ReviewError) and type(error).__name__ != "ProviderError":
                raise
            comments = None
            details.append({"id": case.id, "error": str(error)})
        results.append((case, comments))
    return score(results), details


def table(rows: list[tuple[str, dict]]) -> str:
    def pct(value, ci=None):
        if value is None:
            return "n/a"
        extra = f" ({ci[0]:.0%} to {ci[1]:.0%})" if ci else ""
        return f"{value:.0%}{extra}"

    out = [
        "| Run | Bugs caught | Recall (95% CI) | Precision (95% CI) | Comments per clean diff | Errors |",
        "|---|---|---|---|---|---|",
    ]
    for name, s in rows:
        noise = "n/a" if s["noise_per_clean"] is None else f"{s['noise_per_clean']:.2f}"
        out.append(
            f"| {name} | {s['caught']}/{s['bugs']} | {pct(s['recall'], s['recall_ci'])} | "
            f"{pct(s['precision'], s['precision_ci'])} | {noise} | {s['errors']} |"
        )
    return "\n".join(out)
