"""Syllabraid public API."""

import os

# Opt out before native initializers run. The runtime API alone can be too late.
os.environ["ORT_DISABLE_TELEMETRY"] = "1"
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"

from .api import Reconciler, transcribe
from .config import Hypothesis, Settings, Word
from .exports import export
from .jobs import Cancelled
from .models import Decoder, install

__all__ = [
    "Cancelled",
    "Decoder",
    "Hypothesis",
    "Reconciler",
    "Settings",
    "Word",
    "export",
    "install",
    "transcribe",
]
__version__ = "0.4.0rc1"
