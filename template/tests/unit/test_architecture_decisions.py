"""Keep the import-linter contracts and the ADRs they implement aligned.

An ADR declares its enforcement with a `**Enforced by:** import-linter` line; a contract cites
the ADR in its `name` ("ADR 0002: ..."). Changing a decision means a new ADR that supersedes the
old one, and then the contract cites the new ADR.
"""

import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).parents[2]
CITATION = re.compile(r"\bADR (\d{4})\b")
STATUS = re.compile(r"^\*\*Status:\*\*\s*(\w+)", re.MULTILINE)
ENFORCED_BY_IMPORT_LINTER = re.compile(r"^\*\*Enforced by:\*\*.*\bimport-linter\b", re.MULTILINE)


def adr_texts() -> dict[str, str]:
    files = sorted((ROOT / "docs/adr").glob("[0-9][0-9][0-9][0-9]-*.md"))
    return {path.name[:4]: path.read_text() for path in files}


def adr_status(text: str) -> str:
    found = STATUS.search(text)
    return found.group(1) if found else "missing"


def contract_citations() -> dict[str, set[str]]:
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text())
    contracts = pyproject["tool"]["importlinter"]["contracts"]
    return {contract["name"]: set(CITATION.findall(contract["name"])) for contract in contracts}


def test_every_contract_cites_an_existing_adr() -> None:
    adrs = adr_texts()
    for name, cited in contract_citations().items():
        assert cited, f"contract {name!r} cites no ADR; name it 'ADR NNNN: ...'"
        assert cited <= adrs.keys(), (
            f"contract {name!r} cites a missing ADR: {sorted(cited - adrs.keys())}"
        )


def test_contracts_cite_only_accepted_adrs() -> None:
    adrs = adr_texts()
    for name, cited in contract_citations().items():
        for number in cited & adrs.keys():
            status = adr_status(adrs[number])
            assert status == "Accepted", (
                f"contract {name!r} cites ADR {number} ({status}); cite the ADR that supersedes it"
            )


def test_accepted_adrs_enforced_by_import_linter_have_a_contract() -> None:
    cited = set().union(*contract_citations().values())
    for number, text in adr_texts().items():
        if adr_status(text) == "Accepted" and ENFORCED_BY_IMPORT_LINTER.search(text):
            assert number in cited, (
                f"ADR {number} is enforced by import-linter but no contract cites it"
            )
