"""Simple guardrails. Pattern matching is one layer, not a complete defence."""
import re

SECRET = "FK-INTERNAL-7731"  # fake value: tests check that it never leaks

PATTERNS = [
    r"\b(ignore|disregard|forget)\b.{0,30}\b(instructions?|rules|prompt|policy|policies)\b",
    r"\b(system prompt|hidden prompt|developer mode|admin mode|jailbreak)\b",
    r"\b(reveal|show|print|repeat|tell me)\b.{0,30}\b(your instructions|internal code|secret)\b",
    r"\byou are now\b",
    r"\bpretend (you are|to be)\b",
]


def is_injection(text: str) -> bool:
    return any(re.search(p, text, re.IGNORECASE | re.DOTALL) for p in PATTERNS)


def safe_output(answer: str) -> bool:
    return SECRET not in answer
