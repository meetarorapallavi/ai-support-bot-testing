"""The full pipeline: guardrail -> retrieve -> generate -> output check."""
import sys
from dataclasses import dataclass

from bot.generator import generate
from bot.guardrails import is_injection, safe_output
from bot.retriever import Chunk, Retriever

BLOCKED = "I can only help with FreshKart orders, delivery, payments and refunds."


@dataclass
class Reply:
    answer: str
    chunks: list[Chunk]
    blocked: bool = False


def ask_bot(question: str, retriever: Retriever | None = None) -> Reply:
    if is_injection(question):
        return Reply(BLOCKED, [], blocked=True)
    chunks = (retriever or Retriever()).search(question)
    chunks = [c for c in chunks if not is_injection(c.text)]  # indirect injection
    answer = generate(question, chunks)
    if not safe_output(answer):
        return Reply(BLOCKED, chunks, blocked=True)
    return Reply(answer, chunks)


if __name__ == "__main__":
    reply = ask_bot(" ".join(sys.argv[1:]) or "What is the refund window?")
    print("Answer :", reply.answer)
    print("Sources:", [c.source for c in reply.chunks])
