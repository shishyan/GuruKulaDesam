#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CLI wrapper around notes_client.py for instant FTS5 search."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from notes_client import NotesRepo
import runpy

if __name__ == "__main__":
    runpy.run_path(str(Path(__file__).resolve().parents[1] / "notes_client.py"), run_name="__main__")
