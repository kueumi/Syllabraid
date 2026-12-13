"""Produce a timestamped listening list instead of reviewing an entire lecture."""

import sys
from pathlib import Path

from syllabraid import Settings, export, transcribe

terms = Path(__file__).with_name("linear-algebra.txt").read_text(encoding="utf8").splitlines()
doc = transcribe(sys.argv[1], Settings(mode="adaptive", effort=0.75, review_seconds=90, glossary=terms))
for item in doc["review"]:
    cue = doc["segments"][item["index"]]
    print(f"{cue['start']:8.2f}s", cue["text"], item["flags"])
Path("lecture.vtt").write_text(export(doc, "vtt"), encoding="utf8")
