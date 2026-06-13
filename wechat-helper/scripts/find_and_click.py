#!/usr/bin/env python3
import os
import sys
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
BASE = (SCRIPT_DIR / "../../computer-use/scripts/find_and_click.py").resolve()

os.execv(sys.executable, [sys.executable, str(BASE), *sys.argv[1:]])
