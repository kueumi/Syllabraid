"""Cache decodes on development recordings only for fitting reliability bins."""

import json
import sys
import tempfile
from dataclasses import asdict
from pathlib import Path

from syllabraid.audio import convert, pcm, samples
from syllabraid.config import Settings
from syllabraid.models import decode


def main():
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "clip.wav"
        for line in sys.stdin:
            row = json.loads(line)
            if not row["split"].startswith("dev"):
                raise ValueError("Use development data only")
            convert(Path(row["audio"]), path)
            x = samples(pcm(path))
            row["candidates"] = [
                asdict(decode(n, Settings(language="en", threads=3), x, b))
                for n, b in [("base.en", 5), ("parakeet", 1), ("base.en", 1)]
            ]
            del row["audio"]
            print(json.dumps(row), flush=True)


if __name__ == "__main__":
    main()
