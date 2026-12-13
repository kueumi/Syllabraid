@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\syllabraid.exe" goto run
echo First launch installs Python 3.12 and packages locally. Internet required.
echo Using a verified Windows x64 build of uv from Astral.
if not exist ".tools" mkdir ".tools"
powershell.exe -NoProfile -Command "$ErrorActionPreference='Stop'; $p='.tools\uv.zip'; Invoke-WebRequest -UseBasicParsing https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-pc-windows-msvc.zip -OutFile $p; if ((Get-FileHash $p -Algorithm SHA256).Hash -ne 'acd56d3aa1f34368c52f7f5d3230abdf3e17f43247c396c0096821f5219b5c6c') {throw 'uv checksum failed'}; Expand-Archive -Force $p .tools"
if errorlevel 1 goto fail
".tools\uv.exe" sync --frozen --python 3.12 --extra speakers --extra parakeet
if errorlevel 1 goto fail
:run
".venv\Scripts\python.exe" -m syllabraid gui
if errorlevel 1 goto fail
exit /b 0
:fail
echo Setup or launch failed. See the README troubleshooting section.
pause
exit /b 1
