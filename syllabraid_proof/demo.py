"""A fictitious lecture with hand-made times and confidences, for demonstration only."""

from .formats import Word

GLOSSARY = "eigenvalue | eye gen value\neigenvector | eye gen vector"


def lecture() -> list[Word]:
    words = [
        "Suppose",
        "we",
        "multiply",
        "the",
        "matrix",
        "by",
        "this",
        "vector.",
        "Look",
        "at",
        "the",
        "the",
        "result.",
        "What",
        "is",
        "the",
        "eye",
        "gen",
        "value",
        "in",
        "our",
        "example?",
        "It",
        "is",
        "two.",
    ]
    return [
        Word(w, i * 0.56, i * 0.56 + 0.39, 0.32 if i in (11, 16, 17, 18) else 0.98)
        for i, w in enumerate(words)
    ]
