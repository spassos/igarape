# Design: adopting Igarapé in an existing repository

Status: proposal (spec only, nothing here is implemented). Audience: maintainers.

`igarape new` only creates repositories. A reviewer asked how constraints stay explicit, governed and
aligned with enforcement when Igarapé moves into existing enterprise repositories. This document
specifies `igarape adopt`: add the agent guidance and an architecture-governance layer to a
repository that already exists, without rewriting it.

Claims about import-linter 2.17, grimp 3.20 and Copier 9.19.1 were checked against those installed
versions. It builds on the governance stream (`feat/adr-governance`): ADR citation in the contract
`name`, `**Enforced by:** import-linter`, a generated test, `--owner` and `.github/CODEOWNERS`.

## 1. Problem, goals, non-goals

**Problem.** In a new project the layers, the forbidden dependencies and the ADRs behind them are
generated together. An existing repository has an architecture nobody wrote down and imports that
already break the intended rules. Rules added as-is fail CI on day one; rules with blanket ignores
mean nothing; agent guidance without rules lets agents deepen the debt.

**Goals**

- Give agents the shared guidance, skills and roles, in the format of the chosen agent(s), without
  assuming the layout of a generated service.
- Record the architecture as it is as *Proposed* ADRs plus import-linter contracts.
- CI green on day one, red on any new violation, and recorded debt that can only shrink.
- Explicit ownership of rule changes, reusing the governance stream.
- Safe re-runs and reviewable results: a dry run and a plain `git diff`.

**Non-goals:** rewriting or moving code; imposing FastAPI or the hexagonal layout; editing
`pyproject.toml`, `Makefile`, workflows, Dockerfiles, tests or existing ADRs; deciding what the
architecture *should* be (the tool reports what *is*; a human accepts it); non-Python repositories;
external-package `forbidden` contracts (deferred, section 7).

## 2. Proposed UX

```text
igarape adopt [DIR] [--agent AGENT]... [--owner @USER_OR_TEAM]... [--dry-run] [--force]
                    [--architecture PKG[,PKG...] [--layers a,b,c] [--write]]
```

One flat command (argparse cannot take an optional `DIR` before sub-subcommands). `DIR` defaults to
`.`; it must be a Git work tree with a clean index so the result is one reviewable diff. `--agent`
and `--owner` behave as in `igarape new`. Without `--architecture` only the guidance step runs;
`--architecture PKG` prints a read-only report, and `--write` also writes files (section 3).

### Layout-neutral guidance (mechanism)

`includes/roles.jinja` and several skills name the service layout (hexagonal layers, `container.py`,
`tests/conftest.py`, `make test-unit`, `make audit`, `make check`, `make arch`,
`adapters/jwt_verifier.py`, `adapters/http_client.py`; `integrate` and its recipes point at
`adapters/postgres.py` and `make migration`). An adopted repository has none of them. So the
template gets a Copier question `layout: service|existing` (default `service`, so `new` is
unchanged). With `existing`:

- `roles.jinja`, `AGENTS.md.jinja` and the `implement`, `review`, `plan`, `ship` skills render
  layout-specific lines through one macro, `{{ layout_note(...) }}`, replaced by "use the
  repository's own lint/test commands, listed in the Commands section of AGENTS.md" and by the
  contracts in `architecture/` instead of fixed layer names.
- The `integrate` skill and its references are not rendered (they scaffold service adapters).
- The AGENTS.md block lists commands the maintainers fill in; `adopt` does not guess them.

New option, so per the repository rules a new scenario in `tests/test_template.py`; `adopt` renders
with `layout=existing`.

### What adopt installs, and what it does not

| Installed (only for the selected agents) | Policy |
|---|---|
| `AGENTS.md` block, `CLAUDE.md` block (Claude Code) | managed block, below |
| `.agents/skills/{discovery,specify,plan,implement,review,ship}` | create; existing files kept |
| `.claude/skills/*` symlinks, `.claude/agents/*`, `.codex/agents/*`, `.github/agents/*.agent.md`, `.opencode/agents/*` | create; existing files kept |
| `.github/copilot-instructions.md` (Copilot) | create; existing kept |
| `docs/adr/` template and ADR scaffolding | create; written to the repository's existing ADR directory if there is one (for example `docs/decisions/`) instead of a second `docs/adr/` |
| `.github/CODEOWNERS` | only with `--owner`, only if absent (section 5) |
| `architecture/`, `scripts/igarape_architecture.py` | only with `--architecture --write` |

Never installed or edited: source, tests, `pyproject.toml`, `Makefile`, lock files, Dockerfiles,
existing ADR files, `.github/workflows/*` (including `copilot-setup-steps.yml`, `claude-review.yml`,
`codex-review.yml`), and agent configuration that carries permissions or credentials: `.codex/config.toml`,
`.claude/settings.json`, `.mcp.json`, `.vscode/mcp.json`, `.github/mcp.json`, `opencode.json`. The
command lists the ones it skipped and the manual steps (for example `uv add --dev import-linter`).

### Merging and re-runs

- `AGENTS.md` / `CLAUDE.md`: only the text between `<!-- igarape:begin v0.4.0 -->` and
  `<!-- igarape:end -->` is created or replaced; the rest is preserved byte for byte. The first run
  appends the block. If `CLAUDE.md` exists without `AGENTS.md`, adopt creates `AGENTS.md` and puts
  `@AGENTS.md` in a block of `CLAUDE.md`. A `CLAUDE.md` that is a symlink to `AGENTS.md` is one file.
- Other files: an existing file is kept and reported; `--force` overwrites it. The managed blocks
  are always refreshed and carry the igarape version, which is the only state adopt records. There
  is no manifest: the tree is clean on entry, so `git diff` shows what changed, and re-running with
  the same arguments yields no diff.
- Adding an agent on a later run adds its files; nothing is ever deleted.
- `igarape update` refuses in an adopted repository (no `.copier-answers.yml`) and points to
  `igarape adopt`.
- `--dry-run` prints create/update/keep per path and writes nothing; it exits non-zero when a real
  run would change something, so it doubles as the drift check (`make agents-check` has no
  equivalent without a Makefile). Rendering happens in a temporary directory and files are applied
  only after every step succeeded, as `new` does.

### Copier or plain files?

Checked: `run_copy` into a directory with existing files raises `InteractiveSessionError` without a
terminal unless `overwrite=True`, which replaces files; `skip_if_exists` keeps files but never
merges; Copier cannot merge Markdown. **Decision:** Copier renders (single source for roles and
skills, `layout=existing`), a small Python installer applies the policy above. Not adopted: Copier
as the installer, because it would own `.copier-answers.yml` and promise `copier update` merges we
cannot make for Markdown, and a second state file next to the one `igarape update` relies on.

## 3. Recording the current architecture

`--architecture PKG` reads the import graph; it does not run the user's code. The analysis runs in
the project's environment (`uv run` or the active virtualenv) so it sees the same packages as
`lint-imports`: grimp finds packages through `importlib` (`find_spec`), so a `src` layout needs the
package installed or `src` on `PYTHONPATH`, and the command says so when the package is not found.
The graph is `grimp.build_graph(*roots, include_external_packages=False, exclude_type_checking_imports=False)`;
adopt writes both options explicitly into the config so the report and `lint-imports` see the same
graph (no use of import-linter internals).

### Derivation

1. **Units:** `graph.find_children(root)`. `--layers` replaces inference with the order the team
   states (recommended).
2. **Unit graph:** for each unit, `find_modules_directly_imported_by(unit, as_package=True)` reduced
   to units; edge weight is `len(graph.get_import_details(importer=..., imported=...))` summed over
   the modules of the pair.
3. **Order:** `graph.nominate_cycle_breakers(root)` returns module pairs; they are mapped to unit
   pairs and removed, the rest is topologically sorted. Units at the same depth form one layer
   (`|` if independent, `:` otherwise, the delimiters of `importlinter.contracts.layers`).
4. **Violations:** `graph.find_illegal_dependencies_for_layers(layers=(grimp.Layer(...), ...))`
   returns `PackageDependency` routes. Routes with a direct illegal edge become baseline pairs. A
   route with a non-empty `middle` and no direct illegal edge (for example a chain through the root
   `__init__`, or one reaching a unit left out of `--layers`) is also reported `BROKEN` by
   import-linter, so adopt baselines the first edge of that chain (head to first middle module).
   After choosing entries, adopt removes them from the graph (`remove_import`) and re-runs
   `find_illegal_dependencies_for_layers`; if anything remains it refuses `--write` and prints it.
5. The report shows units, order, edge weights, violations with `line_number` and `line_contents`,
   and cycles.

### Output: Proposed ADRs and contracts

One ADR per contract in the ADR directory, `Status: Proposed`, with `**Enforced by:** import-linter`:
context with measured numbers and the analysed commit, the observed rule, alternatives (including
other layer orders), consequences, and the baseline. It says it records the *observed*
architecture, so reviewers know what to challenge. Contracts go to `architecture/importlinter.toml`
(`[tool.importlinter]` with `root_packages`, `include_external_packages`,
`exclude_type_checking_imports`, then contracts) named `"ADR NNNN: ..."` as the governance stream
requires, plus an `id` (`adr-0005-layers`) that the ratchet uses to match contracts across commits
(ids are unique per file only). The `--contract` flag and `broken_contract_guidance` help point
developers to the ADR. A separate file means `pyproject.toml` stays untouched; the repository's
CI runs `lint-imports architecture/importlinter.toml` (a file passed explicitly is read by any name;
other configs in the repo keep their own options).

### Proposed versus Accepted

The governance test fails when a contract cites a Proposed ADR. Adopt keeps that rule: **CI stays
red until a human flips the ADRs to `Accepted` in the adoption PR.** That edit is the review act,
required from the owners by CODEOWNERS; a team that disagrees changes the layers (or `--layers`)
before accepting. No special "warn" mode.

### Where the traceability check runs

The generated test reads `pyproject.toml` from `tests/unit/`, and an adopted repository has neither.
Prerequisite for the governance stream: factor the check into functions that take the
import-linter config path and the ADR directory, and ship the same module as
`scripts/igarape_architecture.py` (stdlib only, subcommands `check` and `ratchet`), which `adopt`
copies next to the ratchet. Greenfield keeps calling it from `tests/unit/` with `pyproject.toml`.

## 4. Baseline and ratchet

### Baseline: `ignore_imports`

Every contract type accepts `ignore_imports` (exact or wildcard `importer -> imported` expressions)
and `unmatched_ignore_imports_alerting` (`none`, `warn`, `error`; default `error`). Tested on a
three-package layers contract:

- An ignored import that exists: `KEPT (1 ignored import)`.
- A new import, including from an ignored module to a new target: `BROKEN`, with importer,
  imported and line number; exit 1. Imports inside functions are reported like any other.
- An ignore matching nothing (debt paid, module renamed), wildcards included, aborts the run with
  `No matches for ignored import A -> B.` and exit 1, listing every stale entry in that one run.

So an entry cannot outlive its violation. Adopt writes exact pairs only, never wildcards, and leaves
the alerting at its default `error`. The baseline is the module pair, which is the unit of debt the
tool enforces; adopt does not track statement counts. Known limit: a second import statement in an
already baselined pair, and chains through an ignored edge, are not detected.

### Ratchet script

`scripts/igarape_architecture.py ratchet --base REF` (stdlib only: `tomllib` and
`git show REF:architecture/importlinter.toml`). For every contract `id` present at the base:

1. the contract must still exist, and its definition (type, layers, source/forbidden modules, every
   option except `ignore_imports`) must be unchanged;
2. its `ignore_imports` must be a subset of the base's.

It prints, for reviewers, the pairs removed, the debt left per contract, and every contract id
absent at base with its number of ignored pairs. Removing a contract is not failed by the script:
the traceability check fails if an Accepted ADR `Enforced by: import-linter` has no contract, so a
removal needs a superseding ADR first.

Base resolution: in a pull-request job, `actions/checkout` fetches one commit, so the workflow
fetches the base ref (`git fetch --depth=1 origin "$GITHUB_BASE_REF"`) and passes
`--base origin/$GITHUB_BASE_REF`. If the base or the file at the base cannot be resolved the script
exits 2 and the job fails (never passes silently). A file absent at base is the adoption PR itself:
the script reports "initial baseline" and passes. Locally, `--base` is required unless `origin/HEAD`
resolves. On pushes to the default branch the job is skipped.

### What the ratchet does not guarantee

A superseding contract with a new id can carry any baseline, and `--base` can be pointed at a
branch that already contains growth. The guard is owner review, not the script. Because
`architecture/` is under CODEOWNERS (section 5), every change to it, **including shrinking the
baseline**, needs an owner's approval. We accept that: removing an ignore line is a one-line,
low-risk review, and a looser path split would let the baseline be edited by anyone. If owners find
shrinks too frequent, the option is an owners team that includes the service's own maintainers, not
a weaker rule.

## 5. Governance

| Concern | Mechanism (from the governance stream) |
|---|---|
| ADR to contract | contract `name` cites `ADR NNNN`; ADR declares `**Enforced by:** import-linter`; `check` fails on a missing ADR, a Proposed or Superseded citation, or an Accepted ADR with no contract |
| Who can change a rule | `.github/CODEOWNERS`, generated with repeatable `--owner`; only if absent (adopt never merges into an existing CODEOWNERS and prints the lines to add) |
| Paths covered | the greenfield list (`docs/adr/`, `AGENTS.md`, `.github/workflows/`, the CODEOWNERS file) plus `architecture/`, `scripts/igarape_architecture.py` and the contract config; the list lives in one shared include used by both templates |
| Revising a rule | a new ADR that supersedes the old one, the contract cites the new ADR |

| Change | Who | Enforced by |
|---|---|---|
| Add or change a rule | architecture owners | new ADR, contract naming it, CODEOWNERS review |
| Shrink the baseline | anyone, owner approves | ratchet passes; CODEOWNERS |
| Grow the baseline | not allowed for an existing id; a new id needs owner approval | ratchet; owner review (see section 4) |
| Refresh agent guidance | anyone, owners if `AGENTS.md` is covered | `igarape adopt --dry-run` drift check; CODEOWNERS |

CODEOWNERS blocks merges only when the platform requires code-owner review; adopt cannot set that and
prints a reminder.

## 6. Phased delivery

Each step ships alone. Criteria become tests on fixtures under `tests/fixtures/brownfield/` (plain
package, src layout, existing `AGENTS.md`, existing `CLAUDE.md`, existing `CODEOWNERS`, layered
package with known violations, cyclic package, package with a root-`__init__` chain).

**Prerequisites (other streams):** `feat/adr-governance` merged; its check made parametrizable by
config path and ADR directory (section 3).

| # | Step | Acceptance criteria |
|---|---|---|
| 1 | `layout: existing` and `igarape adopt` guidance | Output for every agent never contains `make `, `container.py`, `adapters/`, `entrypoints/`, `FastAPI`, nor the `integrate` skill; unselected agents are never mentioned. Existing `AGENTS.md`: bytes outside the block unchanged. Second run: no diff. `--dry-run` writes nothing and exits non-zero when a run would change files. `pyproject.toml`, `Makefile`, workflows, agent configs unchanged. Dirty tree: refused. Existing skill file kept; `--force` replaces it. `igarape update` on the result refuses and mentions `adopt`. `copier.yml` option has a scenario in `tests/test_template.py`. |
| 2 | ADR scaffolding, `--owner` | New ADR number is max(existing)+1 in the repository's ADR directory; no second ADR directory. Existing ADRs unchanged. Without `--owner` no CODEOWNERS; with an existing CODEOWNERS nothing is modified and lines are printed. |
| 3 | `--architecture PKG` report | Writes no file. On the layered fixture, order and violations (with line numbers) equal the known ones; on the cyclic fixture, order is proposed and cycle breakers listed; the root-`__init__` fixture reports its chain. Not importable package: clear error. |
| 4 | `--write` | `lint-imports architecture/importlinter.toml` exits 0 on day one for each fixture (including the chain fixture); adding one forbidden import exits 1 naming importer, imported, line. ADRs are Proposed and `check` fails until they are Accepted; after accepting, `check` passes. `--layers` overrides inference. If leftover violations remain after the baseline is chosen, `--write` refuses and writes nothing. |
| 5 | Ratchet | Against a base commit: removing an ignore passes; adding an ignore to an existing id fails; changing `layers` of an existing id fails; a new id passes and is listed; base unresolvable exits 2; file absent at base passes as initial. |
| 6 | CI | Optional new workflow (only if absent): actions pinned by SHA, least privilege, fetches the base ref, runs `lint-imports`, `check`, `ratchet`; passes the repository's zizmor/actionlint step. |

## 7. Risks, open questions, alternatives

**Risks**

- Observed is not intended: inference can bless a bad design. Mitigation: Proposed ADRs and red CI
  until accepted, report by default, `--layers`.
- Dynamic imports (`importlib`, plugin registries) are invisible to grimp: rules are a floor.
- Module-pair granularity (section 4) leaves a second statement in a baselined pair undetected.
- A very large baseline is a report, not a rule. Adopt prints the debt per contract; a size cap
  would need an extra flag and is not proposed.
- Existing import-linter config in `pyproject.toml`: both configs may run together (each keeps its own
  session options; import-linter builds one graph per distinct combination of root packages,
  `include_external_packages` and `exclude_type_checking_imports`), so two rule sets exist. Adopt
  does not merge them.
- Large monorepos: several roots are supported (`root_packages`); cost on large graphs not measured.

**Open questions**

1. Language of generated ADRs in a foreign repository (Portuguese as in templates, English, or
   follow the repository)?
2. Renames: a refactor that moves a baselined module looks like a removed and an added entry, so
   the ratchet fails. Allow it when the number of pairs in the contract does not grow? Not designed.
3. Is the ADR-directory discovery (`docs/adr`, `docs/decisions`, `adr/`) enough, or an explicit
   `--adr-dir`?
4. Where the shared CODEOWNERS include lives so both templates use it (depends on the governance
   branch merging first).

Verified and therefore not open: lint-imports has no machine-readable output option in 2.17, so
the ratchet reads the TOML; unmatched wildcard ignores error like exact ones; a local git template
records `_commit` (for example `v0.3.0-2-g6ff224f`), relevant only if adopt ever moves to
`copier update`.

**Alternatives considered**

| Alternative | Why not |
|---|---|
| Reuse `igarape new` on an existing directory | It renders the service layout and refuses existing directories; a separate verb keeps "never touches" obvious. |
| Pure Copier (`skip_if_exists`) | Cannot merge Markdown; existing `AGENTS.md` would be skipped. |
| Edit the user's `pyproject.toml` | Needs a comment-preserving TOML writer (new dependency) and touches the user's file. |
| Per-pair statement counts, `[tool.igarape.baseline]`, `baseline prune` | Tight counts force owner-reviewed edits on ordinary refactors; `lint-imports` already lists every stale ignore. |
| `unmatched_ignore_imports_alerting = "warn"`, wildcard baselines | Stale or too broad entries survive. |
| Manifest with file hashes | A clean tree plus `git diff` gives the same; it adds a second state file. |
| ADRs without enforcement | The reviewer's concern is alignment with enforcement. |
| Other checkers (Tach, pytest-archon, ruff banned-api) | Not evaluated; import-linter is already the generated projects' tool. |
