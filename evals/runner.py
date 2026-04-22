"""Eval runner stub. Each agent will ship with a JSONL dataset of
(input, expected_substring_or_rubric) pairs. CI runs this on every prompt /
model change; no agent ships to production without a green eval run.

Wire-up schedule: weeks 3–4 (with the first real agents), weeks 5–8 (in CI),
weeks 9–12 (gating deploys)."""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path


@dataclass
class EvalCase:
    name: str
    input: str
    expect_contains: list[str]


@dataclass
class EvalResult:
    case_name: str
    passed: bool
    output: str
    reason: str


def load_cases(path: Path) -> list[EvalCase]:
    cases: list[EvalCase] = []
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        row = json.loads(line)
        cases.append(
            EvalCase(
                name=row["name"],
                input=row["input"],
                expect_contains=row.get("expect_contains", []),
            )
        )
    return cases


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: orchestra-eval <path/to/cases.jsonl>", file=sys.stderr)
        return 2
    cases = load_cases(Path(sys.argv[1]))
    print(f"loaded {len(cases)} case(s); runner implementation lands in weeks 3–4")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
