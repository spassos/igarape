"""Run the Atheris harness's checks without Atheris: known tricky inputs plus Hypothesis text."""

import importlib.util
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

HARNESS = Path(__file__).resolve().parents[1] / "fuzz" / "fuzz_cli_inputs.py"
spec = importlib.util.spec_from_file_location("fuzz_cli_inputs", HARNESS)
assert spec is not None and spec.loader is not None
harness = importlib.util.module_from_spec(spec)
spec.loader.exec_module(harness)

TRICKY = [
    "",
    "docs=https://example.com/mcp",
    "docs=https://example.com/mcp?",
    "docs=https://example.com/mcp#",
    "docs=https://user:pw@example.com",
    "docs=https://:pw@example.com",
    "docs=https://example.com:99999",
    "docs=https://example.com/a b",
    "docs=https://example.com/\x00",
    "docs=http://example.com",
    "d o c s=https://example.com",
    "@alice",
    "@acme/platform",
    "@alice\n",
    "@alice #team",
    "@-bad",
    "orders-api",
    "Orders_API",
    "class",
    "import-lib",
    "1api",
    "ação",
    "İstanbul",
]


@pytest.mark.parametrize("value", TRICKY)
def test_harness_accepts_only_safe_values(value: str) -> None:
    harness.check(value)


@settings(max_examples=300, deadline=None)
@given(st.text(max_size=80) | st.builds(lambda name, rest: f"{name}=https://{rest}", st.text(), st.text()))
def test_validators_keep_their_invariants(value: str) -> None:
    harness.check(value)
