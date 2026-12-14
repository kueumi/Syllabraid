from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

PARAKEET_LANGUAGES = {
    "en",
    "es",
    "fr",
    "de",
    "bg",
    "hr",
    "cs",
    "da",
    "nl",
    "et",
    "fi",
    "el",
    "hu",
    "it",
    "lv",
    "lt",
    "mt",
    "pl",
    "pt",
    "ro",
    "sk",
    "sl",
    "sv",
    "ru",
    "uk",
}


# Whisper checkpoints before large-v3 lack the Cantonese language token,
# even though faster-whisper advertises a common 100-code list.
WHISPER_LANGUAGES = frozenset(
    [
        "af",
        "am",
        "ar",
        "as",
        "az",
        "ba",
        "be",
        "bg",
        "bn",
        "bo",
        "br",
        "bs",
        "ca",
        "cs",
        "cy",
        "da",
        "de",
        "el",
        "en",
        "es",
        "et",
        "eu",
        "fa",
        "fi",
        "fo",
        "fr",
        "gl",
        "gu",
        "ha",
        "haw",
        "he",
        "hi",
        "hr",
        "ht",
        "hu",
        "hy",
        "id",
        "is",
        "it",
        "ja",
        "jw",
        "ka",
        "kk",
        "km",
        "kn",
        "ko",
        "la",
        "lb",
        "ln",
        "lo",
        "lt",
        "lv",
        "mg",
        "mi",
        "mk",
        "ml",
        "mn",
        "mr",
        "ms",
        "mt",
        "my",
        "ne",
        "nl",
        "nn",
        "no",
        "oc",
        "pa",
        "pl",
        "ps",
        "pt",
        "ro",
        "ru",
        "sa",
        "sd",
        "si",
        "sk",
        "sl",
        "sn",
        "so",
        "sq",
        "sr",
        "su",
        "sv",
        "sw",
        "ta",
        "te",
        "tg",
        "th",
        "tk",
        "tl",
        "tr",
        "tt",
        "uk",
        "ur",
        "uz",
        "vi",
        "yi",
        "yo",
        "zh",
    ]
)


def languages_for(model: str) -> frozenset[str] | None:
    if model.startswith("custom."):
        return None
    if model == "parakeet":
        return frozenset(PARAKEET_LANGUAGES)
    if model == "base.en":
        return frozenset({"en"})
    if model in ("turbo", "large-v3"):
        return WHISPER_LANGUAGES | {"yue"}
    if model in ("tiny", "base", "small", "medium"):
        return WHISPER_LANGUAGES
    raise ValueError("Unknown ASR model")


def home() -> Path:
    return Path(os.environ.get("SYLLABRAID_HOME", Path.home() / ".syllabraid")).expanduser()


class Settings(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    mode: Literal["fast", "accurate", "offline", "hybrid", "adaptive"] = "accurate"
    model: str = "base"
    second: str | None = None
    language: str | None = Field(default=None, pattern="^[a-z]{2,3}$")
    device: Literal["auto", "cpu", "cuda"] = "auto"
    threads: int = Field(default=min(4, os.cpu_count() or 1), ge=1, le=128)
    precision: Literal["auto", "int8", "float16", "int8_float16", "float32"] = "auto"
    threshold: float = Field(default=0.78, ge=0, le=1)
    terms: str = Field(default="", max_length=500)
    speakers: int = Field(default=0, ge=-1, le=20)
    denoise: bool = False
    clean: bool = False
    budget: float = Field(default=0, ge=0, le=1000)
    consent: bool = False
    effort: float = Field(default=0.75, ge=0, le=1)
    reserve: float = Field(default=0, ge=0, le=1)
    review_seconds: float = Field(default=120, ge=0, le=86400)
    glossary: list[str] = Field(default_factory=list, max_length=500)

    @field_validator("language", mode="before")
    @classmethod
    def normalize_language(cls, value):
        if not isinstance(value, str):
            return value
        code = value.strip().lower()
        if code in ("", "auto"):
            return None
        import re

        if re.fullmatch(r"[a-z]{2,3}(?:[-_][a-z0-9]{2,4})*", code):
            code = re.split("[-_]", code)[0]
        return {"cmn": "zh"}.get(code, code)

    @model_validator(mode="after")
    def valid(self) -> Settings:
        from .models import ASR

        if any(not t.strip() or len(t) > 180 for t in self.glossary):
            raise ValueError("Each glossary entry must be 1–180 characters")
        if self.mode == "adaptive":
            if (
                self.language not in (None, "en")
                or self.device == "cuda"
                or self.precision not in ("auto", "int8")
            ):
                raise ValueError("Adaptive v1 is profiled for English on CPU int8 only")
            if ("model" in self.model_fields_set and self.model != "tiny") or self.second not in (
                None,
                "parakeet",
            ):
                raise ValueError("Adaptive selects Tiny and Parakeet automatically")
            self.model, self.second, self.language, self.device, self.precision = (
                "tiny",
                "parakeet",
                "en",
                "cpu",
                "int8",
            )

        def valid_model(name):
            return name in ASR or name.startswith("custom.") and name[7:].isidentifier()

        if not valid_model(self.model) or self.second is not None and not valid_model(self.second):
            raise ValueError("Unknown ASR model")
        if self.second == self.model:
            raise ValueError("Choose two distinct models or leave the second empty")
        if self.model == "parakeet" and self.mode != "fast" and not self.second:
            raise ValueError("Choose a Whisper cross-check for Parakeet or use Fast")
        if self.language not in (None, "en") and "base.en" in (self.model, self.second):
            raise ValueError("base.en is English only")
        if (
            self.language
            and self.language not in PARAKEET_LANGUAGES
            and "parakeet" in (self.model, self.second)
        ):
            raise ValueError(
                "Parakeet v3 does not cover that language. Choose a multilingual Whisper model."
            )
        for name in (self.model, self.second):
            if name and self.language:
                codes = languages_for(name)
                if codes is not None and self.language not in codes:
                    raise ValueError(f"Language unavailable for {name}. Check the supported codes.")
        if self.mode == "hybrid" and (not self.consent or self.budget <= 0):
            raise ValueError("Hybrid requires consent and a positive per-file budget")
        if self.mode != "hybrid" and self.consent:
            raise ValueError("Upload consent only applies to Hybrid")
        return self


@dataclass
class Word:
    text: str
    start: float
    end: float
    confidence: float
    flags: list[str] = field(default_factory=list)

    @property
    def mid(self) -> float:
        return (self.start + self.end) / 2


@dataclass
class Hypothesis:
    source: str
    words: list[Word]
    language: str | None = None
    runtime: str | None = None


def render(words: list[Word]) -> str:
    return "".join(w.text for w in words).strip()
