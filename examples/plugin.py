"""Minimal external decoder contract. Supply your own recognizer callable."""

from collections.abc import Callable

import numpy as np

from syllabraid import Hypothesis, Settings, Word, transcribe


class External:
    def __init__(self, recognizer: Callable[[np.ndarray], list[Word]]):
        self.recognizer = recognizer

    def decode(self, x, language, beam, terms):
        return Hypothesis("my-engine", self.recognizer(x), language)


def keep_primary(candidates, terms):
    return candidates[0].words, []


def cross_check(path, recognizer):
    return transcribe(
        path,
        Settings(mode="offline", model="custom.university", second="tiny"),
        adapters={"custom.university": External(recognizer)},
        reconcile=keep_primary,
    )
