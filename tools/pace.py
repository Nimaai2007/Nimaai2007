#!/usr/bin/env python3
"""Slow the contribution snake to the same pace as the rest of the profile."""
import sys
from pathlib import Path

from art import slow
from build import SLOWDOWN

for file in Path(sys.argv[1]).glob("snake-*.svg"):
    file.write_text(slow(file.read_text(encoding="utf-8"), SLOWDOWN), encoding="utf-8")
    print(f"  slowed {file.name} x{SLOWDOWN}")
