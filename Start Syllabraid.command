#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [ ! -x .venv/bin/syllabraid ]; then
  echo 'First launch installs Python 3.12 and packages locally. Internet required.'
  case "$(uname -s)-$(uname -m)" in
    Darwin-arm64) target=aarch64-apple-darwin; digest=fd5de59c5e2bb987ee79ecfc4176973a0ad0befa8a8833e2dbf09a17678a6c21 ;;
    Darwin-x86_64) target=x86_64-apple-darwin; digest=75e3ab5a3697d6dcc63c1a164d22e1737b7f3d14f81ee0a139eae6727f95def5 ;;
    Linux-x86_64) target=x86_64-unknown-linux-gnu; digest=0bfe1e1319fcf977189b2cae1e39de6525f9412714a580b5c6d209d03e7dceab ;;
    Linux-aarch64) target=aarch64-unknown-linux-gnu; digest=9c7ffc5ef480251577f6388ef1c09b5d717a61df5b23bdbd03ebf63ee9102767 ;;
    *) echo 'See README for manual installation.'; exit 1 ;;
  esac
  mkdir -p .tools
  curl -fLsS "https://github.com/astral-sh/uv/releases/download/0.13.15/uv-$target.tar.gz" -o .tools/uv.tar.gz
  if command -v sha256sum >/dev/null; then
    echo "$digest  .tools/uv.tar.gz" | sha256sum -c -
  else
    echo "$digest  .tools/uv.tar.gz" | shasum -a 256 -c -
  fi
  tar xzf .tools/uv.tar.gz -C .tools "uv-$target/uv"
  ".tools/uv-$target/uv" sync --frozen --python 3.12 --extra speakers --extra parakeet
fi
exec .venv/bin/python -m syllabraid gui "$@"
