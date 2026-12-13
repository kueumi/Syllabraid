"""Explicit installation only. Inference always uses a local path."""

from __future__ import annotations

import hashlib
import json
import logging
import math
from functools import lru_cache
from importlib.util import find_spec
from pathlib import Path
from typing import Protocol

import numpy as np
from filelock import FileLock

from .config import Hypothesis, Settings, Word, home

ASR = json.loads(Path(__file__).with_name("models.json").read_text())
SPEAKER_URL = "https://github.com/k2-fsa/sherpa-onnx/releases/download/speaker-recongition-models/3dspeaker_speech_eres2net_base_sv_zh-cn_3dspeaker_16k.onnx"
SPEAKER_HASH = "f1ee61be04000b50392a63442e5dd9feaea7e81dddd494d3647cf1c3d88a1498"


def directory(name: str) -> Path:
    if name not in ASR and name != "speakers":
        raise ValueError("Unknown model")
    return home() / "models" / name


def installed(name: str) -> bool:
    folder = directory(name)
    files = ASR[name]["files"] if name in ASR else ["embed.onnx"]
    return all((folder / f).is_file() for f in files)


def install(name: str) -> None:
    folder = directory(name)
    folder.mkdir(parents=True, exist_ok=True)
    with FileLock(folder / ".install.lock"):
        if installed(name):
            return
        if name == "speakers":
            import httpx

            r = httpx.get(SPEAKER_URL, follow_redirects=True, timeout=120)
            r.raise_for_status()
            if hashlib.sha256(r.content).hexdigest() != SPEAKER_HASH:
                raise ValueError("Speaker model checksum mismatch")
            temp = folder / "download.part"
            temp.write_bytes(r.content)
            temp.replace(folder / "embed.onnx")
        else:
            from huggingface_hub import hf_hub_download

            spec = ASR[name]
            for f in spec["files"]:
                hf_hub_download(
                    spec["repo"], f, revision=spec["revision"], local_dir=folder, token=False
                )


def check(s: Settings, adapters: dict | None = None) -> None:
    for name in [s.model, s.second if s.mode != "fast" else None, "speakers" if s.speakers else None]:
        if not name:
            continue
        if name.startswith("custom."):
            if adapters and name in adapters:
                continue
            raise ValueError("Supply a matching adapter via the Python API")
        module = {"parakeet": "onnx_asr", "speakers": "sherpa_onnx"}.get(name)
        if module and not find_spec(module):
            raise ValueError(f"Install the {name} package extra first")
        if not installed(name):
            raise ValueError(f"Install {name} first")


class Decoder(Protocol):
    def decode(self, x: np.ndarray, language: str | None, beam: int, terms: str) -> Hypothesis: ...


def cuda_available() -> bool:
    import ctranslate2

    try:
        return ctranslate2.get_cuda_device_count() > 0
    except RuntimeError:
        return False


class Whisper:
    def __init__(self, name: str, device: str, precision: str, threads: int):
        from faster_whisper import WhisperModel

        self.name = name
        self.model = WhisperModel(
            str(directory(name)),
            device=device,
            cpu_threads=threads,
            compute_type=("int8" if device == "cpu" else "float16")
            if precision == "auto"
            else precision,
            local_files_only=True,
        )

    def decode(self, x: np.ndarray, language: str | None, beam: int, terms: str) -> Hypothesis:
        parts, info = self.model.transcribe(
            x,
            language=language,
            beam_size=beam,
            temperature=0.0,
            word_timestamps=True,
            condition_on_previous_text=False,
            hotwords=terms or None,
        )
        words = [
            Word(w.word, float(w.start), float(w.end), float(w.probability))
            for seg in parts
            for w in seg.words or []
        ]
        return Hypothesis(
            f"{self.name}/{beam}",
            words,
            info.language,
            f"{self.model.model.device}/{self.model.model.compute_type}",
        )


class Parakeet:
    def __init__(self, threads: int):
        import onnx_asr
        import onnxruntime as ort

        ort.disable_telemetry_events()
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = threads
        self.model = onnx_asr.load_model(
            "nemo-parakeet-tdt-0.6b-v3",
            path=directory("parakeet"),
            quantization="int8",
            sess_options=opts,
            providers=["CPUExecutionProvider"],
        ).with_timestamps()

    def decode(self, x: np.ndarray, language: str | None, beam: int, terms: str) -> Hypothesis:
        r = self.model.recognize(x)
        words: list[Word] = []
        for token, start, end, lp in zip(
            r.tokens, r.timestamps, r.end_timestamps, r.logprobs, strict=True
        ):
            p = min(1.0, math.exp(lp))
            if words and not token.startswith(" "):
                w = words[-1]
                w.text += token
                w.end = float(end)
                if token.isalnum():
                    w.confidence = min(w.confidence, p)
            else:
                words.append(Word(token, float(start), float(end), p))
        return Hypothesis("parakeet", words, language, "cpu/int8")


@lru_cache(maxsize=2)
def load(name: str, device: str, precision: str, threads: int) -> Decoder:
    if not installed(name):
        raise ValueError(f"Missing model {name}")
    if name == "parakeet":
        return Parakeet(threads)
    return Whisper(name, device, precision, threads)


_cuda_failed: set[tuple[str, str]] = set()


def decode(name: str, s: Settings, x: np.ndarray, beam: int, language: str | None = None) -> Hypothesis:
    device = s.device
    if name == "parakeet":
        return load(name, "cpu", "int8", s.threads).decode(x, s.language or language, beam, s.terms)
    if device == "auto" and (name, s.precision) in _cuda_failed:
        return load(name, "cpu", "int8", s.threads).decode(x, s.language or language, beam, s.terms)
    if device == "auto":
        device = "cuda" if cuda_available() else "cpu"
    language = s.language or language
    try:
        return load(name, device, s.precision, s.threads).decode(x, language, beam, s.terms)
    except (RuntimeError, OSError, ValueError):
        if s.device != "auto" or device != "cuda" or name == "parakeet":
            raise
        logging.getLogger(__name__).warning("CUDA decode failed, falling back to CPU int8")
        _cuda_failed.add((name, s.precision))
        load.cache_clear()
        return load(name, "cpu", "int8", s.threads).decode(x, language, beam, s.terms)
