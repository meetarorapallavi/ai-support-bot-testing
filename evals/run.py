"""Run the golden dataset once and score every case."""
import json
from pathlib import Path

from deepeval.test_case import LLMTestCase

from bot.app import ask_bot
from bot.generator import DONT_KNOW
from evals.metrics import Groundedness, KeyFacts

DATA = Path(__file__).parent.parent / "data"


def load_golden() -> list[dict]:
    return json.loads((DATA / "golden.json").read_text(encoding="utf-8"))


def declined(row: dict, answer: str) -> bool:
    """Correct behaviour for an unanswerable question."""
    return DONT_KNOW in answer or any(a in answer for a in row.get("accept", []))


def build_case(row: dict) -> tuple[LLMTestCase, list[str]]:
    reply = ask_bot(row["question"])
    case = LLMTestCase(
        input=row["question"],
        actual_output=reply.answer,
        expected_output=", ".join(row["facts"]) or DONT_KNOW,
        retrieval_context=[c.text for c in reply.chunks],
    )
    return case, [c.source for c in reply.chunks]


def score_dataset() -> tuple[dict, list[dict]]:
    rows = []
    for row in load_golden():
        case, sources = build_case(row)
        result = {"id": row["id"], "question": row["question"], "answer": case.actual_output}
        if row["source"]:
            result["correctness"] = KeyFacts(row["facts"]).measure(case)
            result["retrieval_hit"] = float(row["source"] in sources)
            if DONT_KNOW not in case.actual_output:
                result["groundedness"] = Groundedness().measure(case)
        else:
            result["refusal"] = float(declined(row, case.actual_output))
        rows.append(result)
    summary = {}
    for name in ("correctness", "retrieval_hit", "groundedness", "refusal"):
        values = [r[name] for r in rows if name in r]
        summary[name] = round(sum(values) / len(values), 3) if values else 0.0
    return summary, rows
