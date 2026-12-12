"""Paths of the corpus build. Outputs go to code/corpus/data/ (not part of the repository: PDFs and texts)."""
import os
from pathlib import Path

PIPELINE = Path(__file__).resolve().parent.parent                  # code/corpus
SPEC = PIPELINE / "spec"                                             # build-only inputs (session dates, ParlDok indexes, ...)
SPEAKGER = Path(os.environ.get("SPEAKGER_DIR", Path.home() / "thesis-data" / "speakger"))   # SpeakGer CSVs (fallback sittings)
