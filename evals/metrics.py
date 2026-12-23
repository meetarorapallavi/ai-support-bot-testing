"""Rule-based DeepEval metrics: free, fast and repeatable (no LLM judge)."""
import re

from deepeval.metrics import BaseMetric
from deepeval.test_case import LLMTestCase

from bot.text import keywords, sentences


class RuleMetric(BaseMetric):
    def __init__(self, threshold: float):
        self.threshold = threshold
        self.async_mode = False

    def score_case(self, case: LLMTestCase) -> tuple[float, str]:
        raise NotImplementedError

    def measure(self, test_case: LLMTestCase, *args, **kwargs) -> float:
        self.score, self.reason = self.score_case(test_case)
        self.success = self.score >= self.threshold
        return self.score

    async def a_measure(self, test_case: LLMTestCase, *args, **kwargs) -> float:
        return self.measure(test_case)


class KeyFacts(RuleMetric):
    """Correctness: share of the required facts that appear in the answer."""

    def __init__(self, facts: list[str], threshold: float = 1.0):
        super().__init__(threshold)
        self.facts = facts

    def score_case(self, case):
        missing = [f for f in self.facts if f.lower() not in case.actual_output.lower()]
        return 1 - len(missing) / len(self.facts), f"Missing facts: {missing}"

    @property
    def __name__(self):
        return "Key Facts"


class Groundedness(RuleMetric):
    """Approximate faithfulness: share of answer sentences supported by the context."""

    def __init__(self, threshold: float = 0.8):
        super().__init__(threshold)

    def score_case(self, case):
        context = " ".join(case.retrieval_context or [])
        known = set(keywords(context))
        numbers = set(re.findall(r"\d+", context))
        lines = sentences(case.actual_output)
        unsupported = []
        for line in lines:
            words = keywords(line)
            overlap = sum(w in known for w in words) / max(len(words), 1)
            if overlap < 0.7 or not set(re.findall(r"\d+", line)) <= numbers:
                unsupported.append(line)
        return 1 - len(unsupported) / max(len(lines), 1), f"Unsupported: {unsupported}"

    @property
    def __name__(self):
        return "Groundedness"
