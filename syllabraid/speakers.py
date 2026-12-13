"""Windowed speaker embeddings and average-linkage clustering for non-overlapping speech."""

from __future__ import annotations

from collections.abc import Callable

import numpy as np

from .audio import RATE, samples
from .models import directory


def label(raw: np.ndarray, words: list[dict], count: int, cancel: Callable[[], None]) -> list[dict]:
    if not count or not words:
        return []
    import sherpa_onnx as so
    from scipy.cluster.hierarchy import cut_tree, fcluster, linkage

    extractor = so.SpeakerEmbeddingExtractor(
        so.SpeakerEmbeddingExtractorConfig(
            model=str(directory("speakers") / "embed.onnx"), num_threads=1
        )
    )
    spans = []
    for w in words:
        if not spans or w["start"] - spans[-1][1] > 0.55 or w["end"] - spans[-1][0] > 2.6:
            spans.append([w["start"], w["end"]])
        else:
            spans[-1][1] = w["end"]
    vectors = []
    for a, b in spans:
        cancel()
        stream = extractor.create_stream()
        x = samples(raw[max(0, int((a - 0.12) * RATE)) : int((b + 0.12) * RATE)])
        if len(x) < RATE:
            x = np.resize(x, RATE)
        stream.accept_waveform(RATE, x)
        stream.input_finished()
        vectors.append(extractor.compute(stream))
    mat = np.nan_to_num(np.array(vectors))
    mat /= np.maximum(1e-9, np.linalg.norm(mat, axis=1, keepdims=True))
    # Bound quadratic clustering memory. Assign remaining turns to centroids.
    subset = mat[:: max(1, int(np.ceil(len(mat) / 2000)))]
    labels = np.zeros(len(mat), dtype=int)
    if len(subset) > 1 and count != 1:
        tree = linkage(subset, method="average", metric="euclidean")
        ids = (
            cut_tree(tree, n_clusters=min(count, len(subset))).ravel()
            if count > 0
            else fcluster(tree, t=1.08, criterion="distance")
        )
        centers = np.vstack([subset[ids == i].mean(axis=0) for i in np.unique(ids)])
        centers /= np.maximum(1e-9, np.linalg.norm(centers, axis=1, keepdims=True))
        labels = np.concatenate(
            [(part @ centers.T).argmax(axis=1) for part in np.array_split(mat, len(mat) // 500 + 1)]
        )
    names = {}
    turns = []
    idx = 0
    for (a, b), k in zip(spans, labels):
        name = names.setdefault(int(k), f"Speaker {len(names) + 1}")
        turns.append({"start": a, "end": b, "speaker": name})
        while idx < len(words) and words[idx]["end"] <= b:
            words[idx]["speaker"] = name
            idx += 1
    return turns
