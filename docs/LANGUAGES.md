# Language support in the public beta

**Choose Whisper Base and Auto-detect for an unfamiliar recording.** For short clips or a known language, choose the language explicitly. When a language is selected the editor disables incompatible models, explains any replacement and still requires a separate install action for missing weights. The CLI and Python reject incompatible declarations. Use one primary language per recording if possible.

```sh
syllabraid transcribe talk.wav --mode fast --model base --language auto --out runs/auto
syllabraid transcribe talk.wav --mode fast --model base --language zh --out runs/zh
syllabraid-proof talk.json --language ja --seconds 90 --method exact --summary
```

Use `Settings(language="es", model="base")` for Spanish. Omitting the language or passing `auto` lets a multilingual Whisper model identify each window. A wrong ID may carry into its cross-check. An incompatible second decoder is skipped for that window. Check `audit[].candidates`, `language` and `language_source` in the JSON. Region tags reduce to their primary code. Mandarin `cmn` maps to `zh`. Use `yue` specifically for Cantonese.

## What the installed checkpoints can accept

| Model in the Linux test installation | Scope | How language is handled |
|---|---|---|
| Whisper Tiny, Base | W99 below | Auto or forced |
| Whisper Base English | en only | Fixed, even in Auto |
| Whisper Large v3 Turbo | W99 plus yue | Auto or forced |
| Parakeet TDT 0.6B v3 int8 | P25 below | Automatic multilingual recognition. The ONNX adapter exposes no detected code. A manual choice declares the language for review and cross-checks, without forcing this decoder |
| 3D-Speaker | No transcription languages | Anonymous speaker embedding model. Cross-language quality unassessed |

**W99** uses Whisper's codes, including its legacy `jw` spelling. Each token is a model capability, with no guarantee of practical accuracy.

```text
af am ar as az ba be bg bn bo br bs ca cs cy da de el en es et eu fa fi fo fr
gl gu ha haw he hi hr ht hu hy id is it ja jw ka kk km kn ko la lb ln lo lt lv
mg mi mk ml mn mr ms mt my ne nl nn no oc pa pl ps pt ro ru sa sd si sk sl sn
so sq sr su sv sw ta te tg th tk tl tr tt uk ur uz vi yi yo zh
```

**P25** covers Bulgarian, Croatian, Czech, Danish, Dutch, English, Estonian, Finnish, French, German, Greek, Hungarian, Italian, Latvian, Lithuanian, Maltese, Polish, Portuguese, Romanian, Russian, Slovak, Slovenian, Spanish, Swedish and Ukrainian.

```text
bg cs da de el en es et fi fr hr hu it lt lv mt nl pl pt ro ru sk sl sv uk
```

The catalog also lists Small and Medium (W99) and Large v3 (W99 plus yue). Those weights were absent in this run. Custom Python adapters own their language contract. The [registry](../syllabraid/models.json) pins revisions. The installed CTranslate2 checkpoints were checked for multilingual mode and tokenizer boundaries against [Whisper's language table](https://github.com/openai/whisper/blob/main/whisper/tokenizer.py). Faster-Whisper 1.2.1 reports 100 supported codes even on Tiny and Base, which lack the Cantonese token. See [NVIDIA's list](https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3) and the [ONNX adapter card](https://huggingface.co/istupakov/parakeet-tdt-0.6b-v3-onnx).

## How much is validated?

* **Fully validated end to end across domains, dialects and human outcomes** — no language. English has the most evidence, including [four complete recordings](RESULTS-04.md), and English audiobook calibration for Tiny and Parakeet. Transfer to different decoders, lectures or noisy speech is uncertain.
* **Experimental** — the seven additional languages below passed a compatibility check. Other model codes are advertised upstream and untested here. Mixed-language recordings, right-to-left layout across platforms and glossary matching need native-speaker feedback.
* **Unsupported** — languages outside the selected model's list, forced Parakeet language control, non-English Adaptive routing and English cleanup for other languages. No fitted non-English error probabilities. The interface itself is in English.

### Proofreading external drafts

The grid optimizer uses time intervals and nonnegative values. It works independently of script or language. The source of those values matters. Unlabelled, mixed or non-English text defaults to heuristic ranking, with no fitted probabilities. Raw low confidence, pauses, repetition and optional glossary matches can prioritize intervals. Their reliability outside English has not been measured. Character-based windows can give dense scripts more weight per second.

In the application only check **English transcript** if you know the material is English. The library uses `analyze(data, language="en")` or an English JSON declaration with genuine word times and confidence. The CLI accepts `--language en`. An explicit conflict, mixed or unknown window evidence, `estimate=False` or `--unfitted` suppresses fitted scores. Check `report["quality"]["scoring"]`. Missing confidence or approximate times always suppress estimates for that position.

Chinese and Japanese unsegmented captions use Han and kana character units, preserving combining marks, adjacent punctuation and runs of Latin letters and numbers. Their timestamps are interpolated within the cue. The importer keeps supplied timestamped words intact and avoids inserting spaces between contiguous units. Plain text has character offsets and no playback. This is a fallback for searching and reviewing short passages. It cannot infer true word boundaries or recover real acoustic timings. Korean, Arabic and other spaced text use whitespace units. UTF-8 editing, direction-aware fields and exports do not guarantee fonts or shaping on every platform.

## Linux CPU compatibility check · 14 December 2026

One test recording per locale, 93.00 s total from [Google FLEURS](https://huggingface.co/datasets/google/fleurs) under CC BY 4.0. Each locale used the first regular archive WAV with a matching test.tsv row. No quality filter. Five installed ASR models, Fast mode, CPU int8, two threads. Counts below show the returned primary language codes. All 37 calls emitted text and rendered the six export formats. No human grading, WER, calibration, statistical comparison or language effectiveness conclusion is justified.

| Source locale | Tiny / Base / Turbo automatic ID | Base declared | Other runs that emitted text |
|---|---|---|---|
| English en_us | en / en / en | en | Base English, Parakeet |
| Spanish es_419 | es / es / es | es | Parakeet |
| French fr_fr | fr / fr / fr | fr | Parakeet |
| German de_de | de / de / de | de | Parakeet |
| Mandarin cmn_hans_cn | zh / zh / zh | zh | — |
| Japanese ja_jp | ja / ja / ja | ja | — |
| Korean ko_kr | ko / ko / ko | ko | — |
| Arabic ar_eg | ar / ar / ar | ar | — |

[IDs and SHA-256](../benchmarks/languages.json) · [37 recorded outcomes](../benchmarks/languages-smoke.jsonl) · [Script](../benchmarks/multilingual_smoke.py) · [Unicode fixtures](../tests/test_languages.py)

To repeat, after reviewing the dataset license, retrieve `data/{locale}/audio/test.tar.gz` and `data/{locale}/test.tsv` from [this pinned revision](https://huggingface.co/datasets/google/fleurs/tree/70bb2e84b976b7e960aa89f1c648e09c59f894dd/data). Save only the listed WAV from each archive as `runs/speech/{locale}.wav`. The script verifies hashes. In an installation with the Parakeet extra run the following from the source root. The first command downloads any missing models.

```sh
syllabraid install base tiny turbo base.en parakeet
python -m benchmarks.multilingual_smoke runs/speech --models base tiny parakeet base.en turbo
pytest -q tests/test_languages.py
```

Next, test native-speaker corrections, script-aware units, code switching and calibration on speaker-disjoint data before adding any language-specific effectiveness claim.
