"""Stream a single embedded audio track to a seekable mono PCM cache."""

from __future__ import annotations

import wave
from collections.abc import Callable
from pathlib import Path

import av
import numpy as np

RATE = 16000


def convert(source: Path, target: Path, cancel: Callable[[], None] = lambda: None) -> None:
    if not source.is_file():
        raise ValueError("Choose a local media file")
    resampler = av.AudioResampler(format="s16", layout="mono", rate=RATE)
    temp = target.with_suffix(".partial")
    with (
        source.open("rb") as src,
        av.open(src, options={"protocol_whitelist": "pipe"}) as container,
        wave.open(str(temp), "wb") as out,
    ):
        if not container.streams.audio:
            raise ValueError("No audio track")
        out.setparams((1, 2, RATE, 0, "NONE", ""))
        for frame in container.decode(audio=0):
            cancel()
            frame.pts = None
            for block in resampler.resample(frame):
                out.writeframesraw(block.to_ndarray().astype("<i2", copy=False).tobytes())
        for block in resampler.resample(None):
            out.writeframesraw(block.to_ndarray().astype("<i2", copy=False).tobytes())
        if not out.tell():
            raise ValueError("Empty audio")
    temp.replace(target)


def pcm(path: Path) -> np.ndarray:
    # Only read WAVs written above (44-byte PCM header).
    return np.memmap(path, mode="r", offset=44, dtype="<i2")


def samples(raw: np.ndarray) -> np.ndarray:
    return raw.astype(np.float32) / 32768


def reduce_noise(x: np.ndarray) -> np.ndarray:
    """Mild spectral subtraction with a gain floor and overlap-add."""
    n = 512
    win = np.hanning(n)
    padded = np.pad(x, n)
    frames = np.lib.stride_tricks.sliding_window_view(padded, n)[::128]
    spec = np.fft.rfft(frames * win)
    mag = np.abs(spec)
    floor = np.quantile(mag, 0.12, axis=0)
    filtered = np.fft.irfft(spec * np.maximum(0.3, 1 - floor / (mag + 1e-9))) * win
    y = np.zeros_like(padded)
    for i, f in enumerate(filtered):
        y[128 * i : 128 * i + n] += f
    return y[n:-n] / 1.497


def windows(raw: np.ndarray, cancel: Callable[[], None]) -> list[tuple[int, int]]:
    """Return disjoint core intervals. Prefer pauses, split sustained speech at low energy."""
    import onnxruntime as ort
    from faster_whisper.vad import VadOptions, get_speech_timestamps

    ort.disable_telemetry_events()
    spans = []
    block = 120 * RATE
    for i in range(0, len(raw), block):
        cancel()
        chunk = samples(raw[i : i + block])
        vad = get_speech_timestamps(
            chunk,
            VadOptions(
                threshold=0.35,
                min_speech_duration_ms=120,
                min_silence_duration_ms=300,
                speech_pad_ms=180,
            ),
        )
        spans.extend((i + d["start"], i + d["end"]) for d in vad)
    groups: list[tuple[int, int]] = []
    for a, b in spans:
        if groups and a - groups[-1][1] < RATE * 1.3 and b - groups[-1][0] <= RATE * 22:
            groups[-1] = (groups[-1][0], b)
        else:
            groups.append((a, b))
    result = []
    for a, b in groups:
        while b - a > 22 * RATE:
            search = a + 16 * RATE
            energy = np.mean(samples(raw[search : search + 5 * RATE]).reshape(-1, 320) ** 2, axis=1)
            cut = search + int(energy.argmin()) * 320 + 160
            result.append((a, cut))
            a = cut
        result.append((a, min(len(raw), b)))
    return result
