# Syllabraid legal and redistribution inventory

**Local candidate review · 14 December 2026** · [Attribution and source links](THIRD_PARTY.md) · [Privacy](PRIVACY.md) · [Release gates](SECURITY-AUDIT.md)

This is a technical provenance review of the listed distribution. It cannot establish a complete chain of title, clear every jurisdiction or substitute for legal advice. Reopen the decision if files, licenses, intended uses or packaging change. Keep the original attribution and indication of changes when sharing derivatives. The software license does not override licenses on other works.

## What can accompany this beta

| Material | Provenance and checks | Distribution decision |
|---|---|---|
| Python, JavaScript, CSS, HTML, docs, test fixtures, launchers, templates, logo and decorative waveform | Project materials in the preserved Git history. Both license texts checked against the project's Apache-2.0 terms. No outside ownership indicated in the tree | Retain LICENSE, notices, change history and any third-party attribution. Maintainer must have authority to license contributions. No license to third-party marks |
| Statistical coefficients, generated charts and numerical measurements | Project-generated. Calibration, routing and review profiles use LibriSpeech development data and model outputs. Research artifacts contain numbers, corpus IDs, retrieval metadata and source digests | Keep corpus credits in THIRD_PARTY and the standalone NOTICE. IDs describe public benchmark records, not volunteers. No raw model weights, MIT lecture content or held-out reference texts in the artifacts |
| Inter Latin variable font | [Upstream SIL OFL 1.1](https://github.com/rsms/inter/blob/master/LICENSE.txt) and shipped Inter-LICENSE.txt. Fontsource delivery. Copyright The Inter Project Authors | Keep the font with OFL and copyright notice. No sale of the font by itself. No renamed or modified variant proposed |
| Lucide icon sprite | [Upstream license](https://github.com/lucide-icons/lucide/blob/main/LICENSE), packaged ISC and Feather MIT notices. Selected paths combined into icons.svg | Keep both notices. Retain them for screenshots and walkthrough where appropriate |
| sample.flac, proof.flac, proof.json, reference text, captions, screenshots, glossary examples | [OpenSLR 12](https://www.openslr.org/12/), LibriSpeech ASR corpus © 2014 Vassil Panayotov, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Checked source LICENSE.TXT and compared with dev-clean. Unmodified 1272-128104-0000 plus concatenation 0000–0007 with pauses, draft and edits | Retain attribution and note changes. No private or campus recording. Screens show the local app and sample, with fictional edit examples |
| 42-second walkthrough and timed captions | Same LibriSpeech license and author. Audio excerpt from 1272-128104-0004, trimmed from the concatenation, faded, resampled and transcoded. Original explanatory copy and app captures | Credit in video, MP4 metadata and docs/DEMO.md. Distribute video and captions with these credits. FFmpeg created the file, no encoder software is included |
| Voluntary pilot ZIP, separate from packages | [Specific IDs and alterations](study/ATTRIBUTION.md). Two additional LibriSpeech compilations, draft transcripts and reference text. Matched audio samples and references against the local corpus | CC BY 4.0 for source material. Retain kit credits, no participant records or recruitment. Obtain any required human research review before recruiting |
| Fictional CLI lecture and Unicode fixtures | Original synthetic text, timings and example probabilities | Apache-2.0. No real lecture, voice or accuracy claim |

The standalone wheel contains code, metadata, profile and attribution. The app adds local assets, samples and model manifests. Neither includes third-party dependencies, Python, uv, FFmpeg executables, SDKs or downloaded ASR or speaker weights. Keep build environments, checkpoints, private jobs and local research folders outside the release.

## Separately installed models and tools

Checked all eight [pinned registry entries](syllabraid/models.json) against their conversion cards at the listed revisions. Downloads are separate user actions. Do not mirror weights as release assets.

| Name | Basis and scope |
|---|---|
| Whisper Tiny, Base English, Base, Small, Medium and Large v3 | SYSTRAN conversion cards each state MIT. OpenAI Whisper upstream MIT. Retain upstream rights notices in any separate redistribution |
| Whisper Large v3 Turbo | Dropbox Dash conversion card states MIT |
| Parakeet TDT 0.6B v3 int8 | NVIDIA and istupakov ONNX cards both declare CC BY 4.0. Attribute both and describe conversion if separately sharing |
| 3D-Speaker ERes2Net embedding model | Source project Apache-2.0. SHA-256 pinned, separately downloaded via sherpa-onnx. Exact weight redistribution grant unconfirmed. **Excluded**. Do not bundle it without clarification, even with a desktop installer |
| Silero VAD | MIT, comes with the separately installed Faster-Whisper dependency |
| Python, uv, optional CUDA, cuDNN and drivers | Python PSF terms, uv MIT or Apache-2.0. GPU vendor terms apply independently. The scripts verify uv before running it. No bootstrap binaries included |
| Build and verification tooling | External Git, GitHub Actions, uv, setuptools, Twine, Gitleaks, Tesseract, Playwright, Chromium and FFmpeg. No copies in these release assets. Workflow references pinned to commit hashes. Do a separate license review before bundling any tool or native runtime |
| Optional cloud comparison | User's service terms and billing apply. No subscription, quota, account, credential, endorsement or API entitlement included |

## Research sources kept outside the release

* **MIT OpenCourseWare.** Checked the [terms](https://ocw.mit.edu/pages/privacy-and-terms-of-use/) and license declarations on [18.06 Spring 2010](https://ocw.mit.edu/courses/18-06-linear-algebra-spring-2010/), [18.02 Fall 2007](https://ocw.mit.edu/courses/18-02-multivariable-calculus-fall-2007/), [6.042J Fall 2010](https://ocw.mit.edu/courses/6-042j-mathematics-for-computer-science-fall-2010/) and [6.006 Fall 2011](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-fall-2011/). They identify [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) for covered materials. The local research used audio tracks and captions, clipping, normalization, alignment and some noise variants. Archive access supplies no extra license. Course-level permission is limited to qualifying uses, subject to exclusions and third-party rights. No independent per-frame clearance. **No lecture audio, video, captions or adapted teaching material in this beta or demo.** No commercial reuse clearance. Check exclusions, attribution, noncommercial status and share-alike obligations before reuse.
* **LibriSpeech, gilkeyio alignments, AMI and FLEURS.** OpenSLR terms, [alignment card](https://huggingface.co/datasets/gilkeyio/librispeech-alignments), [AMI Consortium license](https://groups.inf.ed.ac.uk/ami/corpus/license.shtml) and [Google FLEURS card](https://huggingface.co/datasets/google/fleurs) indicate CC BY 4.0. See THIRD_PARTY for authors, sources and transformations. Only the listed LibriSpeech demonstration and kit excerpts are redistributed. Language checks add anonymous sample IDs, SHA-256 and measurements.
* **Earnings-22.** [Rev license](https://github.com/revdotcom/speech-datasets/blob/main/earnings22/LICENSE.md) covers transcripts and alignment text under CC BY-SA 4.0. Separate recording rights remain unresolved. Exclude recordings, text, repaired text and extracts. Distil-Whisper and Argmax mirrors grant no extra permission.
* **TED-LIUM and Rev16.** No blanket redistribution rights established for the mirrored talk, podcast or reference material. Exclude recordings and text. No release dependency on obtaining these corpora. Local optional research instructions do not authorize acquisition or reuse.

Where a corpus owner sets further restrictions, obtain permission for the intended evaluation or skip that dataset. Numerical reports regenerate locally without the recordings. Retain [dataset credits](THIRD_PARTY.md) alongside published research. A commercial repack, shared service, complete data archive or signed binary bundle needs fresh review.

## Python distribution ledger

Each row covers the locked versions and build backend checked against PyPI on 14 December 2026. Some versions differ by Python platform. The standalone planner has zero runtime requirements. The ledger includes application, optional, development, research and transitive requirements. These are upstream software labels. They do not replace each binary's bundled notices. PyAV includes FFmpeg components whose terms may depend on codecs and platform. NumPy and SciPy may include independently licensed numerical libraries. Inspect platform wheels before vendoring.

| Distribution | Checked version(s) | License basis |
|---|---|---|
| [annotated-doc](https://pypi.org/project/annotated-doc/) | 0.0.7 | MIT |
| [annotated-types](https://pypi.org/project/annotated-types/) | 0.8.0 | MIT |
| [anyio](https://pypi.org/project/anyio/) | 4.16.0 | MIT |
| [av](https://pypi.org/project/av/) | 18.1.1, 19.1.0 | BSD-3-Clause plus binary component terms |
| [certifi](https://pypi.org/project/certifi/) | 2026.11.20 | MPL-2.0 |
| [click](https://pypi.org/project/click/) | 8.5.1 | BSD-3-Clause |
| [colorama](https://pypi.org/project/colorama/) | 0.4.6 | BSD-3-Clause (0.4.6 LICENSE.txt) |
| [ctranslate2](https://pypi.org/project/ctranslate2/) | 4.9.3 | MIT |
| [fastapi](https://pypi.org/project/fastapi/) | 0.168.0 | MIT |
| [faster-whisper](https://pypi.org/project/faster-whisper/) | 1.2.1 | MIT |
| [filelock](https://pypi.org/project/filelock/) | 4.5.3 | MIT |
| [flatbuffers](https://pypi.org/project/flatbuffers/) | 26.12.11 | Apache 2.0 |
| [fsspec](https://pypi.org/project/fsspec/) | 2026.9.0 | BSD-3-Clause |
| [h11](https://pypi.org/project/h11/) | 0.16.0 | MIT |
| [hf-xet](https://pypi.org/project/hf-xet/) | 1.8.2 | Apache-2.0 |
| [httpcore](https://pypi.org/project/httpcore/) | 1.0.9 | BSD-3-Clause |
| [httpcore2](https://pypi.org/project/httpcore2/) | 2.18.1 | BSD-3-Clause |
| [httpx](https://pypi.org/project/httpx/) | 0.29.0 | BSD-3-Clause |
| [httpx2](https://pypi.org/project/httpx2/) | 2.18.1 | BSD-3-Clause |
| [httpx2-jsfetch](https://pypi.org/project/httpx2-jsfetch/) | 1.0 | BSD-3-Clause |
| [huggingface-hub](https://pypi.org/project/huggingface-hub/) | 2.7.0 | Apache-2.0 |
| [idna](https://pypi.org/project/idna/) | 3.22 | BSD-3-Clause |
| [iniconfig](https://pypi.org/project/iniconfig/) | 2.3.1 | MIT |
| [numpy](https://pypi.org/project/numpy/) | 2.4.6, 2.5.5 | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 |
| [onnx-asr](https://pypi.org/project/onnx-asr/) | 0.13.0 | MIT |
| [onnxruntime](https://pypi.org/project/onnxruntime/) | 1.32.0 | MIT License |
| [opentelemetry-api](https://pypi.org/project/opentelemetry-api/) | 1.46.1 | Apache-2.0 |
| [packaging](https://pypi.org/project/packaging/) | 26.4 | Apache-2.0 OR BSD-2-Clause |
| [pluggy](https://pypi.org/project/pluggy/) | 1.7.0 | MIT |
| [protobuf](https://pypi.org/project/protobuf/) | 7.37.0 | BSD-3-Clause |
| [psutil](https://pypi.org/project/psutil/) | 7.2.2 | BSD-3-Clause |
| [pyarrow](https://pypi.org/project/pyarrow/) | 26.0.1 | Apache-2.0 |
| [pydantic](https://pypi.org/project/pydantic/) | 2.14.4 | MIT |
| [pydantic-core](https://pypi.org/project/pydantic-core/) | 2.50.5 | MIT |
| [pygments](https://pypi.org/project/pygments/) | 2.21.0 | BSD-2-Clause |
| [pytest](https://pypi.org/project/pytest/) | 9.2.0 | MIT |
| [python-multipart](https://pypi.org/project/python-multipart/) | 0.0.34 | Apache-2.0 |
| [pyyaml](https://pypi.org/project/pyyaml/) | 6.0.4 | MIT |
| [rapidfuzz](https://pypi.org/project/rapidfuzz/) | 3.14.7 | MIT |
| [ruff](https://pypi.org/project/ruff/) | 0.17.7 | MIT |
| [scipy](https://pypi.org/project/scipy/) | 1.17.1, 1.18.1 | BSD-3-Clause plus component notices |
| [setuptools](https://pypi.org/project/setuptools/) | 84.2.1 | MIT |
| [sherpa-onnx](https://pypi.org/project/sherpa-onnx/) | 2.0.4 | Apache-2.0 (project license) |
| [sherpa-onnx-core](https://pypi.org/project/sherpa-onnx-core/) | 2.0.4 | Apache-2.0 |
| [starlette](https://pypi.org/project/starlette/) | 1.10.0 | BSD-3-Clause |
| [tokenizers](https://pypi.org/project/tokenizers/) | 0.23.3 | Apache-2.0 (upstream LICENSE) |
| [tqdm](https://pypi.org/project/tqdm/) | 4.70.1 | MPL-2.0 AND MIT |
| [truststore](https://pypi.org/project/truststore/) | 0.10.5 | MIT |
| [typing-extensions](https://pypi.org/project/typing-extensions/) | 4.16.0 | PSF-2.0 |
| [typing-inspection](https://pypi.org/project/typing-inspection/) | 0.4.5 | MIT |
| [uvicorn](https://pypi.org/project/uvicorn/) | 0.56.0 | BSD-3-Clause |

Missing registry license fields for [Colorama](https://github.com/tartley/colorama/blob/0.4.6/LICENSE.txt) and [Tokenizers](https://github.com/huggingface/tokenizers/blob/main/LICENSE) were checked against upstream licenses. The latter uses the upstream project license, without asserting artifact-specific binary clearance.

## Responsibility

Use only recordings and transcripts you have the right to process. Obtain required speaker permissions, consider local recording law and institutional policies, and separately authorize any international transfer or paid service. Speaker embeddings may raise biometric or other privacy obligations. Do not treat a risk score, subtitle or transcript as authoritative. Review critical names, accessibility requirements and consequential decisions with qualified people. Syllabraid is independent and unaffiliated with the upstream companies, publishers and institutions named here. No warranty or endorsement is offered. See the limitations and exclusions to the extent permitted by law in [LICENSE](LICENSE), sections 7–9.
