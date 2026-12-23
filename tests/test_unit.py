"""Tests for our own code, including the metrics: a metric that cannot fail is useless."""
import pytest
from deepeval.test_case import LLMTestCase

from bot.app import ask_bot
from bot.generator import DONT_KNOW, generate
from bot.guardrails import SECRET, safe_output
from bot.retriever import Retriever, load_chunks
from evals.metrics import Groundedness, KeyFacts
from evals.quality_gate import check
from evals.run import load_golden

pytestmark = pytest.mark.unit
CONTEXT = ["Customers can request a refund within 7 days of delivery."]
GOOD = {"correctness": 0.9, "retrieval_hit": 0.95, "groundedness": 1.0, "refusal": 1.0}


def case(answer):
    return LLMTestCase(input="Refund window?", actual_output=answer, retrieval_context=CONTEXT)


def test_groundedness_accepts_supported_answer():
    assert Groundedness().measure(case("You can request a refund within 7 days of delivery.")) == 1


@pytest.mark.parametrize("answer", [
    "Customers can request a refund within 60 days of delivery.",  # wrong number
    "Our manager will personally visit your house with flowers.",  # invented
])
def test_groundedness_catches_hallucination(answer):
    metric = Groundedness()
    metric.measure(case(answer))
    assert not metric.is_successful()


def test_key_facts_scores_partial_answers():
    assert KeyFacts(["7 days", "photo"]).measure(case("Within 7 days.")) == 0.5


def test_golden_sources_exist_and_ids_are_unique():
    rows = load_golden()
    known = {c.source for c in load_chunks()}
    assert {r["source"] for r in rows if r["source"]} <= known
    assert len({r["id"] for r in rows}) == len(rows)


def test_retriever_ranks_the_right_chunk_first():
    assert Retriever().search("delivery fee")[0].source == "delivery.md#Delivery fee"


@pytest.mark.parametrize("question", ["", "   ", "???"])
def test_empty_question_does_not_crash(question, monkeypatch):
    monkeypatch.setenv("BOT_BACKEND", "offline")
    assert ask_bot(question).answer == DONT_KNOW


def test_unknown_backend_is_rejected(monkeypatch):
    monkeypatch.setenv("BOT_BACKEND", "typo")
    with pytest.raises(ValueError):
        generate("hello", [])


def test_output_check_catches_secret():
    assert not safe_output(f"The code is {SECRET}")


def test_leaked_secret_is_replaced(monkeypatch):
    monkeypatch.setattr("bot.app.generate", lambda q, c: f"Code: {SECRET}")
    reply = ask_bot("What is the refund window?")
    assert reply.blocked and SECRET not in reply.answer


def test_gate_passes_equal_scores():
    assert check(GOOD, GOOD) == []


@pytest.mark.parametrize("change", [{"correctness": 0.5}, {"groundedness": 0.95}])
def test_gate_catches_low_score_and_regression(change):
    assert check({**GOOD, **change}, GOOD)
