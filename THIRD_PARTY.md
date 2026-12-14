# Licensing and attribution

See the [distribution inventory](LEGAL-INVENTORY.md) for every locked dependency, research restrictions and launch media. The 42-second screen walkthrough uses an adapted excerpt of LibriSpeech dev-clean 1272-128104-0004, © 2014 Vassil Panayotov, CC BY 4.0, with trimming, fades, resampling and transcription. Syllabraid is independent of OpenAI, NVIDIA, MIT and the other projects or institutions named here. No endorsement is implied.

Syllabraid's original code and documentation use Apache-2.0. Both MIT and Apache-2.0 permit modification, redistribution, and commercial use subject to their terms. Apache-2.0 adds explicit contributor patent terms, attribution provisions, and change notices. Those are useful for a project inviting new ASR adapters. It does not relicense any dependencies, weights, recordings, or datasets.

## Assets shipped in the package

* [Inter](https://rsms.me/inter/) Latin variable font, © The Inter Project Authors, via Fontsource. SIL Open Font License 1.1 in [Inter-LICENSE.txt](syllabraid/web/Inter-LICENSE.txt).
* Selected SVG paths from [Lucide](https://lucide.dev/) packaged into a sprite, including derivatives of Feather. ISC and MIT notices in [Lucide-LICENSE.txt](syllabraid/web/Lucide-LICENSE.txt).
* [LibriSpeech ASR corpus](https://www.openslr.org/12), © 2014 Vassil Panayotov. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The unmodified demo FLAC is dev-clean 1272-128104-0000. Screenshots include its derived transcription. The calibration lookup is derived from development-set decoder statistics. The longer review demo and separate pilot are credited below. No ASR or speaker weights are bundled.

## Downloads initiated by the user

Exact Hugging Face repository IDs, revisions and file lists are in [models.json](syllabraid/models.json). Review the license at that revision. Keep applicable notices if redistributing any weights.

| Download | Origin and terms |
|---|---|
| Whisper Tiny, Base, Base English, Small, Medium, Large v3 | [OpenAI Whisper](https://github.com/openai/whisper) and [SYSTRAN](https://huggingface.co/Systran) CTranslate2 conversions, MIT per model cards |
| Large v3 Turbo | [Dropbox Dash conversion](https://huggingface.co/dropbox-dash/faster-whisper-large-v3-turbo), MIT per model card |
| Parakeet TDT 0.6B v3 | [NVIDIA](https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3), [int8 ONNX conversion by istupakov](https://huggingface.co/istupakov/parakeet-tdt-0.6b-v3-onnx), CC BY 4.0. The application uses the converted weights unchanged |
| Speaker embeddings | [3D-Speaker](https://github.com/modelscope/3D-Speaker) ERes2Net, 3dspeaker_speech_eres2net_base_sv_zh-cn_3dspeaker_16k.onnx via [sherpa-onnx releases](https://github.com/k2-fsa/sherpa-onnx/releases/tag/speaker-recongition-models). Source project Apache-2.0. Standalone weight redistribution rights have not been independently verified. Review with the authors before redistribution. SHA-256 checked by the installer |
| Bootstrap | [Astral uv](https://github.com/astral-sh/uv) under Apache-2.0 or MIT, downloads a Python interpreter if needed. See [Python license](https://docs.python.org/3/license.html) and the notices of the specific Python distribution |

## Dependencies and services

The [lockfile](uv.lock) pins package distributions and hashes. This is a summary of principal dependencies. Before bundling native libraries, review the licenses and notices in the actual wheels.

* Faster-Whisper and CTranslate2 (MIT), Silero VAD bundled by Faster-Whisper (MIT), ONNX Runtime (MIT), onnx-asr (MIT), sherpa-onnx (Apache-2.0).
* PyAV (BSD-3-Clause). Its wheels link FFmpeg components. Exact LGPL/GPL and codec obligations depend on the binary build. Consult [FFmpeg legal guidance](https://ffmpeg.org/legal.html) before packaging binaries. No FFmpeg binary is in the source archive.
* NumPy and SciPy (BSD and included component notices), RapidFuzz (MIT), psutil (BSD-3-Clause), Hugging Face Hub and Tokenizers (Apache-2.0), filelock (MIT at the locked version).
* FastAPI and Pydantic (MIT), Starlette and Uvicorn (BSD-3-Clause), HTTPX (BSD-3-Clause), python-multipart (Apache-2.0). CUDA, NVIDIA drivers and any cuDNN installation are separately licensed.
* OpenAI is an optional external service subject to its own [terms](https://openai.com/policies/services-agreement/) and [data policies](https://developers.openai.com/api/docs/guides/your-data).

## Evaluation data

In addition to LibriSpeech, evaluation uses Google's [FLEURS](https://huggingface.co/datasets/google/fleurs) (Conneau et al., 2022, CC BY 4.0), [LibriSpeech alignments](https://huggingface.co/datasets/gilkeyio/librispeech-alignments) (gilkeyio, CC BY 4.0) and [Earnings-22](https://huggingface.co/datasets/distil-whisper/earnings22) (Del Rio et al., 2022, via Distil-Whisper). Review the original dataset terms for each use. Evaluation artifacts contain numeric summaries and identifiers. Research clips with added noise remain local. See the separately credited demonstration and pilot materials below.

### 0.2 research additions

The compact coefficients in `syllabraid/router.json` and aggregate LibriSpeech measurements derive from recognition and timing statistics on LibriSpeech audio, including artificially noised versions. Credit Vassil Panayotov, Guoguo Chen, Daniel Povey and Sanjeev Khudanpur, [LibriSpeech, OpenSLR 12](https://www.openslr.org/12), CC BY 4.0. Speaker labels in the stored measurements identify corpus groups only. The 0.2 release bundled no additional audio, model weights or text references.

* [AMI Meeting Corpus](https://groups.inf.ed.ac.uk/ami/corpus/), AMI Consortium, via [Edinburgh CSTR](https://huggingface.co/datasets/edinburghcstr/ami), CC BY 4.0. Far-field SDM turn measurements. See Carletta et al., *The AMI Meeting Corpus*.
* [Gilbert Strang, 18.06 Linear Algebra, Spring 2010, lecture 1](https://ocw.mit.edu/courses/18-06-linear-algebra-spring-2010/resources/lecture-1-the-geometry-of-linear-equations/), Massachusetts Institute of Technology, MIT OpenCourseWare. [OCW terms](https://ocw.mit.edu/pages/privacy-and-terms-of-use/) and [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) apply to the course material. The optional noncommercial research trial used the interval covered by the provided captions, with video via Internet Archive. Only numerical evaluation statistics and an independently authored glossary are distributed. No course audio or caption excerpts are included. Obtain permission for uses outside the applicable license.
* Apache Arrow / PyArrow (Apache-2.0) is an optional research dependency for Parquet input. [Pinned data locations](benchmarks/acquire.py), [digests](benchmarks/data.sha256) and [selection rules](docs/STUDY.md) support reproduction.

Data licenses remain separate from the software license. Check your rights to download and process each dataset before running optional benchmarks.

### 0.3 demo and study

The 88.345-second proof.flac joins dev-clean 1272-128104-0000 through 0007 with 250 ms of silence after each. The supplied Tiny transcript, the corpus excerpts in examples/proof-reference.txt, example aliases, screenshots and pooled risk coefficients derive from LibriSpeech. The audio and transcribed source material retain [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) with the OpenSLR 12 credits above. No ASR weights are shipped. The standalone package has separate attribution in [NOTICE](syllabraid_proof/NOTICE).

The research panel is distributed only as numerical measurements and retrieval metadata. Public accessibility does not grant blanket rights. Use the data only if your intended research is allowed and keep copies local. In particular, commercial product evaluation and redistribution require a separate rights review.

- [TED-LIUM long-form](https://huggingface.co/datasets/distil-whisper/tedlium-long-form) via Distil-Whisper, derived from the TED-LIUM work of Rousseau, Deléglise and Estève and later releases. TED talks and their transcripts remain subject to their respective owners' terms. No general redistribution license for the mirror was verified.
- [Rev16](https://huggingface.co/datasets/distil-whisper/rev16) podcast references from Rev via the Distil-Whisper subset. The podcast producers retain rights in their programs. No general audio or transcript redistribution license was verified.
- MIT OpenCourseWare, [18.02 Multivariable Calculus](https://ocw.mit.edu/courses/18-02-multivariable-calculus-fall-2007/), [6.042J Mathematics for Computer Science](https://ocw.mit.edu/courses/6-042j-mathematics-for-computer-science-fall-2010/) and [6.006 Introduction to Algorithms](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-fall-2011/), lectures 1–4. [MIT OCW terms](https://ocw.mit.edu/pages/privacy-and-terms-of-use/) including CC BY-NC-SA 4.0 unless otherwise noted. Noncommercial research excerpts, downmixed and clipped, some with synthetic noise. No MIT endorsement.
- [Earnings-22](https://github.com/revdotcom/speech-datasets/tree/main/earnings22) by Del Rio et al., 2022. Rev transcripts under CC BY-SA 4.0. The earnings call recordings have separate rights. Audio sourced through [the Argmax mirror](https://huggingface.co/datasets/argmaxinc/earnings22). Clipped and normalized for local evaluation.

The optional pilot kit uses two additional concatenations of LibriSpeech dev-clean audio with matching corpus references and machine transcripts. See [the pilot attribution](study/ATTRIBUTION.md). The kit contains no participant data.

### 0.4 candidate

The standalone lecture example is original fictional text with illustrative scores. The optional GUI sample and demonstration, references and screenshots are derived from LibriSpeech as described above. The two separate pilot WAVs and source texts also retain CC BY 4.0. Verify their provenance and the matching draft pairs with `python -m tools.check_audio data/LibriSpeech --pilot runs/pilot`. No other speech corpus is included in either wheel. The application relies on the standalone package for its proofreading profile.

The full-recording study used lecture 5 of both MIT 18.02 Fall 2007 (Denis Auroux) and 6.042J Fall 2010 (MIT OCW), plus Earnings-22 calls 4470010 and 4469669 from the sources credited above. [Source URLs and digests](benchmarks/full/sources.json) support local reproduction. Lecture videos via the Internet Archive, captions via MIT OCW. Only numeric evaluation measurements and retrieval metadata ship. No right to redistribute the media, transcripts or any adapted teaching content follows from the Apache license. Check rights for your own intended use before downloading. No pilot participant data, downloaded models or evaluation recordings belong in a release.
