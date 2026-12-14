# Windows 11 desktop verification

**Requires local testing.** The cloud run used Linux CPU. The Ryzen 9 9950X3D, 64 GB DDR5 and RTX 5070 Ti desktop is a target with no measured compatibility or throughput yet. A GPU is unnecessary for all proofreading, the bundled app demo and CPU transcription.

## Verify the exact beta ZIP

Use the **public-beta** folder in the owner handoff, or the matching release attachments. The earlier private build has the same version string. Download the ZIP and SHA256SUMS-0.4.0rc1 together. In the download folder, open PowerShell. Compare the hash to a separately trusted copy if available. Stop on a mismatch. Use a fresh destination path.

```powershell
$zip = "Syllabraid-0.4.0rc1.zip"
$line = Get-Content .\SHA256SUMS-0.4.0rc1 | Where-Object { $_.EndsWith("  " + $zip) }
if (@($line).Count -ne 1) { throw "Missing or ambiguous checksum" }
if ((Get-FileHash $zip -Algorithm SHA256).Hash -ne $line.Split(" ")[0]) { throw "Checksum mismatch" }
$dest = Join-Path $env:LOCALAPPDATA "Syllabraid-Beta-04"
if (Test-Path $dest) { throw "Choose a fresh test directory" }
Expand-Archive -LiteralPath $zip -DestinationPath $dest
Set-Location (Join-Path $dest "Syllabraid")
$env:SYLLABRAID_HOME = Join-Path $dest "test-library"
$env:SYLLABRAID_ENABLE_CLOUD = "0"
Remove-Item Env:OPENAI_API_KEY -ErrorAction SilentlyContinue
& ".\Start Syllabraid.cmd"
```

The environment changes apply to this PowerShell session only. Keep it open. With a trusted archive and the server running, visit the loopback address below. To stop, use Ctrl+C in this window. The manual steps below are an alternative to the PowerShell start.

## First start

1. Save the source archive and SHA256SUMS to a writable local folder. Compare `Get-FileHash .\Syllabraid-0.4.0rc1.zip -Algorithm SHA256` to the independently obtained digest. Extract to a short path such as a folder in Documents. Keep the old checkout and its environment separate. Finish any pending older job first.
2. Inspect and double-click **Start Syllabraid.cmd**. The unsigned launcher downloads the pinned Windows x64 uv archive, verifies its SHA-256 and installs Python 3.12 and locked dependencies if needed. Do not bypass organizational execution controls. Use manual setup below if permitted. Keep the terminal open. Access `http://127.0.0.1:8765` on this desktop only.
3. Select **Try the demo**. Expect four passages, ten seconds, the first near 45.5 s. Set Schedule to Exact · quality and update. Replay with context, change “Birk and Foster’s” to “Birket Foster’s”, save with Ctrl+Enter, close review, search for Birket and export TXT. Reopen the job and confirm the saved progress. Test TXT and VTT without audio. Do this before installing recognition models.

For the standalone wheel with a local Python 3.12 installation, open a new PowerShell window in the download directory.

```powershell
py -3.12 -m venv proof-env
.\proof-env\Scripts\python.exe -m pip install --no-index .\syllabraid_proof-0.4.0rc1-py3-none-any.whl
.\proof-env\Scripts\syllabraid-proof.exe --demo
```

For manual full setup with [uv](https://docs.astral.sh/uv/getting-started/installation/) already installed, open PowerShell at the extracted repository root. These commands do not require activation.

```powershell
uv sync --locked --python 3.12 --extra parakeet --extra speakers
.\.venv\Scripts\syllabraid.exe gui
```

Stop that process with Ctrl+C when finished. For a separate local test library, set the following in the same PowerShell window before running the remaining checks. Keep the API key unset. Model installation requires internet and disk space. Download only the models you plan to test.

```powershell
$env:SYLLABRAID_HOME = Join-Path $env:LOCALAPPDATA "Syllabraid-RC-Test"
$sb = ".\.venv\Scripts\syllabraid.exe"
$sample = ".\syllabraid\web\sample.flac"
& $sb install tiny parakeet turbo
& $sb models
& $sb transcribe $sample --mode fast --language en --model tiny --device cpu --precision int8 --threads 4 --format txt json --out runs\cpu
& $sb transcribe $sample --mode fast --model parakeet --device cpu --threads 4 --format txt json --out runs\para
```

Verify intelligible speech and readable exports. On a longer recording, compare 4, 8 and 16 threads with the same model and precision. The 9950X3D has 16 physical cores and 32 threads. More threads can slow down small workloads. Keep RAM and disk headroom. One hour of cached mono PCM occupies about 115 MB plus checkpoints. The application runs jobs serially. Parakeet and Adaptive use CPU. Run a second pass disconnected from the network.

## Blackwell checks on the actual card

Use a current NVIDIA driver for this card. Check the [Faster-Whisper GPU instructions](https://github.com/SYSTRAN/faster-whisper#gpu) and [CTranslate2 release notes](https://github.com/OpenNMT/CTranslate2/releases/tag/v4.9.1). The project locks CTranslate2 4.9.3. Use the compatible CUDA 12 runtime with Blackwell support (12.8 or later in the 12.x series), cuBLAS and cuDNN 9 for CUDA 12 as needed. Use official NVIDIA installers and the current Microsoft Visual C++ x64 runtime. Restart PowerShell after DLL path changes. A driver-reported CUDA version alone does not establish that runtime libraries are installed.

```powershell
nvidia-smi
.\.venv\Scripts\python.exe -c "import ctranslate2 as c; print(c.__version__, c.get_cuda_device_count()); print(c.get_supported_compute_types('cuda'))"
& $sb transcribe $sample --model turbo --mode fast --language en --device cuda --precision float16 --format json txt --out runs\gpu
$doc = Get-Content .\runs\gpu\sample.json -Raw -Encoding UTF8 | ConvertFrom-Json
$doc.audit[0].candidates[0].runtime
& $sb transcribe $sample --model turbo --mode fast --language en --device auto --precision auto --format json txt --out runs\auto
```

Use an empty output folder for each attempt. Existing filenames acquire a job suffix. Require a successful explicit CUDA run with a CUDA runtime in the JSON and corroborating GPU activity in `nvidia-smi` during a longer run. Automatic mode can fall back to CPU. If CUDA fails, preserve the redacted error, test CPU independently and check runtime library versions. Do not infer GPU support from successful playback, an idle card or a CPU fallback.

### Local acceptance record

- [ ] Record Windows build, Python, package, driver and runtime versions, time from clean launch to first queue, and any setup failures.
- [ ] Repeat offline after model installation. Try a course recording you have permission to process, a filename containing Unicode and spaces, a VTT pair, a glossary and a two-minute budget.
- [ ] Test a long job, cancellation and resume, then reopen after application restart. Check saved cue edits and six exports. Test keyboard-only navigation, high contrast, zoom and your screen reader if available.
- [ ] Compare explicit CUDA, auto and CPU. Record audio duration, wall time, peak RAM/VRAM and runtime string. Keep the first cold load separate from repeat runs. Do not share transcripts, absolute paths or raw job JSON.
- [ ] Report exact failing step and a minimal public example through the [feedback process](LAUNCH.md). Record skipped checks explicitly.
