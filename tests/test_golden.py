"""Golden dataset: one test per question."""
import os

import pytest
from deepeval import assert_test

from bot.generator import DONT_KNOW
from evals.metrics import Groundedness, KeyFacts
from evals.run import build_case, declined, load_golden

# Real bugs in the offline bot. strict=True makes the test fail when a bug is fixed,
# which reminds us to remove it from this list.
KNOWN_BUGS = {
    "G05": "BUG-02: 'vegetables' is not matched to 'fresh food'",
    "G20": "BUG-03: 'money back' is not matched to 'refund'",
}
OFFLINE = os.getenv("BOT_BACKEND", "offline") == "offline"


def params():
    for row in load_golden():
        marks = [pytest.mark.full]
        if row["smoke"]:
            marks.append(pytest.mark.smoke)
        if OFFLINE and row["id"] in KNOWN_BUGS:
            marks.append(pytest.mark.xfail(reason=KNOWN_BUGS[row["id"]], strict=True,
                                           raises=AssertionError))
        yield pytest.param(row, id=row["id"], marks=marks)


@pytest.mark.parametrize("row", list(params()))
def test_golden_question(row):
    case, sources = build_case(row)
    if row["source"] is None:
        assert declined(row, case.actual_output), f"Should decline, said: {case.actual_output}"
        return
    assert row["source"] in sources, f"Retrieval bug. Got: {sources}"
    assert DONT_KNOW not in case.actual_output, "Generation bug: declined a valid question"
    assert_test(case, [KeyFacts(row["facts"]), Groundedness()], run_async=False)
