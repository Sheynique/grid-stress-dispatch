"""Shared pytest setup: run from any folder, and load the trained models only once per test run."""
import os
import sys

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("ARTIFACTS", os.path.join(ROOT, "artifacts"))


@pytest.fixture(scope="session")
def service():
    """The real ScoringService with the saved models (about 4 s to load)."""
    import api
    return api.svc()
