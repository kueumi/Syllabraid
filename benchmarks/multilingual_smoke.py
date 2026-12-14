"""Offline integration check. See docs/LANGUAGES.md for the pinned FLEURS source."""

import argparse
import hashlib
import json
from pathlib import Path

from syllabraid import Settings, export, transcribe
from syllabraid.config import languages_for
from syllabraid.exports import FORMATS


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--models", nargs="+", default=["base", "tiny", "turbo", "base.en", "parakeet"])
    args = parser.parse_args()
    samples = json.loads(Path(__file__).with_name("languages.json").read_bytes())
    for model in args.models:
        for code, item in samples.items():
            if code not in languages_for(model):
                continue
            source = args.folder / (item["locale"] + ".wav")
            if hashlib.sha256(source.read_bytes()).hexdigest() != item["sha256"]:
                raise ValueError("Sample hash mismatch")
            for lang in [None, code] if model == "base" else [None]:
                settings = Settings(
                    model=model, mode="fast", device="cpu", precision="int8", threads=2, language=lang
                )
                doc = transcribe(source, settings)
                for fmt in FORMATS:
                    export(doc, fmt).encode("utf8")
                print(
                    json.dumps(
                        {
                            "model": model,
                            "language": code,
                            "manual": bool(lang),
                            "result": [a["language"] for a in doc["audit"]],
                            "words": len(doc["words"]),
                            "duration": doc["duration"],
                        }
                    ),
                    flush=True,
                )


if __name__ == "__main__":
    main()
