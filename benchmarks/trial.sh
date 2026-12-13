#!/usr/bin/env bash
set -eu
# Start from the repository root. First argument is a paired manifest.
mkdir -p "$2"
for condition in clean noise; do
    opts=()
    if [ "$condition" = noise ]; then opts=(--noise 10); fi
    python -m benchmarks.run "$1" base.en "${opts[@]}" > "$2/$condition-whisper.jsonl"
    python -m benchmarks.run "$1" parakeet "${opts[@]}" > "$2/$condition-parakeet.jsonl"
    python -m benchmarks.run "$1" base.en --second parakeet --mode offline "${opts[@]}" > "$2/$condition-pair.jsonl"
    python -m benchmarks.report "$2/$condition-"{whisper,parakeet,pair}.jsonl
done
