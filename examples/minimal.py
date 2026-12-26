"""Offline dry-run example; no network calls."""
import os
import sys

print("OCR_BACKEND:", os.environ.get("OCR_BACKEND", "<unset>"))
print("image:", sys.argv[1] if len(sys.argv) > 1 else "./test.png")
print("cost_units(method=1): 1  (dry-run only)")
