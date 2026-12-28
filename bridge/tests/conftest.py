import os
import tempfile

from agent_bridge.config import use_temp_dir

if said := use_temp_dir():  # TEMP_DIR (.env): pytest's own folders and the tests' go there too
    print(said)

# every test keeps the bridge's own files in a scratch folder, never in the owner's real one
os.environ.setdefault("AAD_DATA_DIR", tempfile.mkdtemp(prefix="aad-test-"))
# no test sends a trace to the owner's real collector (otel.py reads the address from .env; an empty value here wins)
os.environ["OTEL_EXPORTER_OTLP_ENDPOINT"] = ""

import pytest


@pytest.fixture(autouse=True)
def no_ledger(monkeypatch):
    """Tests written before the idea ledger (plan 744e27b6 s6) open plans without one: they ask questions with no slot
    and move to Build freely, and each tests another feature. test_ledger.py turns the ledger on for its own tests."""
    from agent_bridge import ledger

    monkeypatch.setattr(ledger, "LEDGER_ON", False)


@pytest.fixture(autouse=True)
def no_real_dry_run(monkeypatch):
    """Auto-tick is on by default and dry-runs the proposed check on a done report (the owner's pick 2026-12-28): a
    done report in a test never starts PowerShell; the dry run passes. A test sets ib.check_runner for its own case."""
    from agent_bridge import stepcheck

    monkeypatch.setattr(stepcheck, "run_command", lambda cmd, cwd, timeout=600: (0, "", 0.0))
