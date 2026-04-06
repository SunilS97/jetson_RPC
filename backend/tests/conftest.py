"""pytest configuration for the backend test suite."""

import sys
import pathlib

# Ensure the backend package root is on sys.path
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
