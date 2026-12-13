"""Take the first four chunks of at least 5 s per call in Earnings-22 shard 0."""

import json
import sys
from collections import Counter
from pathlib import Path

import pyarrow.parquet as pq


def build(path: Path, per_call: int = 4, skip: int = 0):
    used = Counter()
    for batch in pq.ParquetFile(path).iter_batches(batch_size=32):
        for x in batch.to_pylist():
            call = x["file_id"]
            if used[call] >= skip + per_call or x["end_ts"] - x["start_ts"] < 5:
                continue
            used[call] += 1
            if used[call] <= skip:
                continue
            uid = str(int(call)) + "-" + str(int(x["segment_id"]))
            target = path.with_name(uid + ".wav")
            target.write_bytes(x["audio"]["bytes"])
            yield {
                "id": uid,
                "language": "en",
                "speaker": call,
                "split": "earnings22-test",
                "audio": str(target.resolve()),
                "text": x["transcription"],
            }


if __name__ == "__main__":
    for row in build(Path(sys.argv[1])):
        print(json.dumps(row))
