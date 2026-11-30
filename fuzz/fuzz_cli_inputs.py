"""Fuzz the CLI's validation of untrusted text with Atheris.

`igarape new` writes `--mcp NAME=URL`, `--owner` and the destination name into generated files
(agent configs, CODEOWNERS, package names). Each validator must either reject a value or accept
one that is safe to write; ``check`` asserts that for any input.

Run (Linux x86_64, where Atheris has wheels):
    mkdir -p /tmp/corpus && uv run --group fuzz python fuzz/fuzz_cli_inputs.py /tmp/corpus fuzz/seeds -max_total_time=60

New inputs go to the first directory; `fuzz/seeds` holds valid examples to mutate from (a leading
0x01 byte makes FuzzedDataProvider read the rest as ASCII).

``tests/test_fuzz_harness.py`` runs ``check`` without Atheris, so the harness cannot rot.
"""

import argparse
import keyword
import re
import sys
from urllib.parse import urlsplit

from igarape.cli import mcp_server, owner_handle, package_slug

try:
    import atheris
except ImportError:  # the unit tests import ``check`` without Atheris installed
    atheris = None


def check_mcp_server(value: str) -> None:
    try:
        name, url = mcp_server(value)
    except argparse.ArgumentTypeError:
        return
    assert value == f"{name}={url}", value
    assert re.fullmatch(r"[A-Za-z0-9_-]+", name), value
    parts = urlsplit(url)
    assert parts.scheme == "https" and parts.hostname, value
    assert "@" not in parts.netloc, value  # no credentials in a committed config
    assert "?" not in url and "#" not in url, value
    assert url.isprintable() and not any(c.isspace() for c in url), value
    assert parts.port is None or 0 <= parts.port <= 65535, value


def check_owner_handle(value: str) -> None:
    try:
        handle = owner_handle(value)
    except argparse.ArgumentTypeError:
        return
    # One CODEOWNERS token: an ASCII @user or @org/team, nothing that could split or comment a line.
    assert handle == value and handle.startswith("@"), value
    assert handle.isascii() and handle.isprintable(), value
    assert not any(c.isspace() or c == "#" for c in handle), value


def check_package_slug(value: str) -> None:
    slug = package_slug(value)
    if slug is None:
        return
    package = slug.replace("-", "_")
    assert slug.isascii() and slug == slug.lower(), value
    assert package.isidentifier() and not keyword.iskeyword(package), value


def check(value: str) -> None:
    check_mcp_server(value)
    check_owner_handle(value)
    check_package_slug(value)


def test_one_input(data: bytes) -> None:
    assert atheris is not None
    check(atheris.FuzzedDataProvider(data).ConsumeUnicodeNoSurrogates(512))


if __name__ == "__main__":
    # Instrument everything loaded, including urllib.parse (pure Python): the validators' own
    # branches are few, and instrument_imports() did not reach igarape's code in our runs.
    atheris.instrument_all()
    atheris.Setup(sys.argv, test_one_input)
    atheris.Fuzz()
