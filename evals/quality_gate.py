"""Fail the pipeline if quality is below the minimum or drops from the baseline.

python -m evals.quality_gate                   check
python -m evals.quality_gate --save-baseline   save new scores (review before committing)
"""
import json
import sys
from pathlib import Path

from evals.run import score_dataset

BASELINE = Path(__file__).parent / "baseline.json"
MINIMUM = {"correctness": 0.85, "retrieval_hit": 0.90, "groundedness": 0.90, "refusal": 0.80}
MAX_DROP = 0.03


def check(current: dict, baseline: dict) -> list[str]:
    problems = []
    for name, minimum in MINIMUM.items():
        if current[name] < minimum:
            problems.append(f"{name} {current[name]:.2f} is below the minimum {minimum:.2f}")
        if baseline[name] - current[name] > MAX_DROP:
            problems.append(f"{name} fell from {baseline[name]:.2f} to {current[name]:.2f}")
    return problems


def main() -> int:
    current, rows = score_dataset()
    Path("results.json").write_text(json.dumps({"summary": current, "cases": rows}, indent=2))
    for name, value in current.items():
        print(f"{name:15} {value:.2f}")
    for r in rows:
        if min(v for v in r.values() if isinstance(v, float)) < 1:
            print(f"  weak {r['id']}: {r['question']} -> {r['answer']}")
    if "--save-baseline" in sys.argv:
        BASELINE.write_text(json.dumps(current, indent=2) + "\n")
        print("Baseline saved.")
        return 0
    problems = check(current, json.loads(BASELINE.read_text()))
    for p in problems:
        print("FAIL:", p)
    print("GATE FAILED" if problems else "GATE PASSED")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
