"""Optional: DeepEval's own metrics with a free local judge. Skipped unless JUDGE_MODEL is set."""
import os

import pytest
from deepeval import assert_test

from evals.run import build_case, load_golden

JUDGE = os.getenv("JUDGE_MODEL")
pytestmark = [pytest.mark.judge, pytest.mark.skipif(not JUDGE, reason="JUDGE_MODEL is not set")]


@pytest.mark.parametrize("row", [r for r in load_golden() if r["smoke"] and r["source"]],
                         ids=lambda r: r["id"])
def test_llm_judge(row):
    from deepeval.metrics import AnswerRelevancyMetric, FaithfulnessMetric
    from deepeval.models import OllamaModel

    judge = OllamaModel(model=JUDGE, base_url="http://localhost:11434", temperature=0)
    case, _ = build_case(row)
    assert_test(case, [
        FaithfulnessMetric(threshold=0.7, model=judge, async_mode=False),
        AnswerRelevancyMetric(threshold=0.5, model=judge, async_mode=False),
    ], run_async=False)
