"""
00_setup_check.py -- Before you call Claude, make sure the plumbing works.

This script talks to NOBODY. It just checks two things:
  1. Is the 'anthropic' package installed?
  2. Is your API key sitting in the environment where the SDK can find it?

Run it:   python 00_setup_check.py
"""

import os

print("Checking your setup...\n")

# ---- Check 1: is the SDK installed? ----------------------------------------
try:
    import anthropic
    print("[OK] anthropic package found. Version:", anthropic.__version__)
except ImportError:
    print("[MISSING] anthropic package not installed.")
    print("          Fix it with:  pip install anthropic")

# ---- Check 2: is the API key in the environment? ---------------------------
# os.environ is a dictionary-like object holding your environment variables.
# .get() returns None instead of crashing when the key isn't there.
key = os.environ.get("ANTHROPIC_API_KEY")

if key:
    # NEVER print a full API key. Show just enough to confirm it's the right one.
    print("[OK] ANTHROPIC_API_KEY found. Starts with:", key[:12] + "...")
    print("     Length:", len(key), "characters")
else:
    print("[MISSING] ANTHROPIC_API_KEY is not set.")
    print("          Windows PowerShell:  $env:ANTHROPIC_API_KEY = \"sk-ant-...\"")
    print("          Windows CMD:         set ANTHROPIC_API_KEY=sk-ant-...")
    print("          macOS / Linux:       export ANTHROPIC_API_KEY=\"sk-ant-...\"")

print("\nDone checking.")
