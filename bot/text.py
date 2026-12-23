"""Small text helpers shared by the bot and the metrics."""
import re

STOP_WORDS = set(
    "a an the is are was be been do does did i my me we you your it its of to in on at for from by "
    "with and or if can could will would how what when where which who why this that there have has "
    "had get am not no after before only any much many long please "
    "freshkart".split()  # brand name is in many chunks, so it says nothing about the topic (BUG-01)
)


def stem(word: str) -> str:
    for suffix in ("ing", "ed", "es", "s"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            word = word[: -len(suffix)]
            break
    if len(word) > 4 and word[-1] == word[-2]:  # cancelled -> cancell -> cancel
        word = word[:-1]
    return word.rstrip("e") if len(word) > 4 else word


def keywords(text: str) -> list[str]:
    return [stem(w) for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP_WORDS]


def sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
