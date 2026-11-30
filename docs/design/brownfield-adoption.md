# Design: adopting Igarapé in an existing repository

Status: proposal (spec only, nothing here is implemented). Audience: maintainers.

`igarape new` only creates repositories. A reviewer asked how constraints stay explicit, governed and
aligned with enforcement when Igarapé moves into existing enterprise repositories. This document
specifies `igarape adopt`: add the agentic guidance and an architecture-governance layer to a
repository that already exists, without rewriting it.

Facts about import-linter, grimp and Copier below were checked against the versions installed while
writing this (import-linter 2.17, grimp 3.20, Copier 9.19.1). Anything not checked is listed under
[Open questions](#7-risks-open-questions-alternatives).

## 1. Problem, goals, non-goals

**Problem.** In a greenfield project the layers, the forbidden dependencies and the ADRs that justify
them are generated together, so they agree. An existing repository has an architecture nobody wrote
down, imports that already break the intended rules, and teams that own different parts. Adding
rules fails CI on day one; adding rules with blanket ignores makes them meaningless; adding agent
guidance without the rules leaves agents free to make the debt worse.

**Goals**

- Give agents the same shared guidance, skills and roles as a generated project, in the layout of
  the agent(s) chosen.
- Record the architecture as it is today as *Proposed* ADRs plus enforceable import-linter contracts,
  so every rule has a human-readable reason and a check.
- Make CI green on day one, fail on any new violation, and let the recorded debt only shrink.
- Keep who may change a rule explicit (ADR + CODEOWNERS), reusing the traceability stream.
- Be safe to re-run and safe to review: a dry run, a plain diff, no hidden state.

**Non-goals**

- Rewriting or moving the user's code, or imposing the FastAPI/hexagonal layout of `igarape new`.
- Editing `pyproject.toml`, `Makefile`, CI workflows, Dockerfiles, tests or existing ADR content.
- Deciding what the architecture *should* be. The tool reports what *is*; a human accepts or edits it.
- Non-Python repositories, or enforcing anything beyond imports.

## 2. Proposed UX

```text
igarape adopt [DIR] [--agent AGENT]... [--owners @org/team ...] [--dry-run]
igarape adopt architecture [DIR] --root-package PKG [--layers a,b,c] [--report | --write]
igarape adopt baseline prune [DIR]
```

`DIR` defaults to the current directory and must be a Git work tree with a clean index (so the
result is one reviewable diff). `--agent` behaves as in `igarape new` (repeatable, same prompt rules).

### What `adopt` adds (guidance step)

| Added | Notes |
|---|---|
| `AGENTS.md` block | Shared commands/workflow/guardrails, inside a managed block (below). |
| `.agents/skills/*` | The SDLC skills. `.claude/skills/*` symlinks only with `--agent claude`. |
| Subagent roles | Rendered from `includes/roles.jinja` for the selected agents only. |
| `docs/adr/` scaffolding | ADR template and a *Registrar decisões* ADR, numbered after the highest existing ADR (also looks in `docs/decisions/`). Existing ADRs are never edited. |
| `CODEOWNERS` section | Only with `--owners`; see section 5. Owners are never guessed. |
| `.igarape/adopt.toml` | Manifest: igarape version/ref, answers, and a sha256 per installed file. |

The shared guidance must not assume the hexagonal layout: the adopted `AGENTS.md` omits the
FastAPI-specific sections and says "the architecture rules are in `architecture/` and
`docs/adr/`".

### What it never touches

Source code, tests, `pyproject.toml`, `Makefile`, `.github/workflows/`, `Dockerfile`, lock files,
existing ADR files, and any file that already exists outside the policy below. It prints the manual
steps instead (for example, `uv add --dev import-linter`).

### Per-file policy

| Situation | Action |
|---|---|
| File absent | Create it. |
| `AGENTS.md` / `CLAUDE.md` exist | Insert or replace only the block between `<!-- igarape:begin -->` and `<!-- igarape:end -->`; text outside is preserved byte for byte. First run appends the block at the end. |
| `CLAUDE.md` exists but not `AGENTS.md` | Create `AGENTS.md`; add `@AGENTS.md` to a managed block in `CLAUDE.md`. Claude Code keeps reading the user's own text. |
| `CLAUDE.md` is a symlink to `AGENTS.md` | Treat as one file. |
| Skill/role file exists, hash equals the manifest | Refresh it (template changed upstream). |
| Skill/role file exists, hash differs (user edited) or file is not in the manifest | Leave it, report it as `kept (locally modified)`, exit 0. |
| `CODEOWNERS` exists (`.github/`, root or `docs/`) | Replace only its managed section; never reorder user lines. |

### Idempotency and re-runs

Re-running with the same arguments yields no diff. Re-running with other `--agent` values adds those
agents' files and does not remove the previous ones (removal is a manual `git rm`; `adopt` never
deletes). `--dry-run` prints the plan (create/update/keep per path) and writes nothing. Failure
leaves the work tree untouched: render into a temporary directory first, then apply, as `igarape new`
already does.

### Copier or plain file generation?

Verified Copier behaviour (a scratch template, `run_copy` into a directory with existing files):

- Without `overwrite=True` and without a terminal, `run_copy(..., defaults=True)` raises
  `InteractiveSessionError` when a target file exists; with `overwrite=True` it replaces the file.
- `skip_if_exists` (and `_skip_if_exists`) keeps the existing file untouched but also never merges.
- Copier cannot merge Markdown, so the managed-block rule cannot live inside Copier.
- `run_copy` accepts `answers_file`, so a separate file such as `.igarape/answers.yml` is possible.
  `run_update` exists and is what the `igarape update` stream builds on; it needs the answers file
  to record the template ref (`_commit`), which is only set for a VCS-sourced template (not
  verified for a local path; see open questions).

**Decision: Copier renders, a small Python installer applies.** `adopt` renders the shared
sources (`includes/roles.jinja`, the skills, the agent macros) with Copier into a temporary
directory, exactly as `new` does, and then applies the per-file policy above itself. Reasons: roles
and skills stay single-sourced (AGENTS.md rule: "never copy role text into an agent's files");
merge, hash tracking and "never overwrite" are explicit and unit-testable; the answers live in
`.igarape/adopt.toml`, which is the only file the tool owns completely.

Trade-off accepted: we do not get `copier update` three-way merges for adopted files. The
replacement is cheaper and predictable: re-run `igarape adopt` (hash check as above). If the
`igarape update` stream later wants one mechanism for both, the adopt template can move to its own
Copier template with `answers_file` set and the installer reduced to the Markdown merge; the CLI
surface in this spec does not change.

## 3. Recording the current architecture

`igarape adopt architecture` reads the import graph; it does not run the user's code. The graph is
built with `grimp.build_graph(root, *more_roots, include_external_packages=..., exclude_type_checking_imports=..., cache_dir=...)`.
These two options must equal what import-linter will use (`_get_include_external_packages`,
`_get_exclude_type_checking_imports` in `importlinter.application.use_cases`), so the report and the
check see the same graph.

### Derivation (all with verified grimp 3.20 API)

1. **Units**: `graph.find_children(root)` gives the first-level packages. `--layers` skips inference
   and takes the intended order from the human instead (recommended when the team knows it).
2. **Unit dependency graph**: for each unit, `find_modules_directly_imported_by(unit, as_package=True)`
   reduced to units; edge weight is the number of imports (`count_imports` /
   `get_import_details`).
3. **Order**: topologically sort the unit graph after removing the edges returned by
   `graph.nominate_cycle_breakers(root)` (a set of `(importer, imported)` pairs that makes the
   packages acyclic; documented as a heuristic). Units at the same depth become one layer;
   siblings are written with `|` (independent) only if there are no imports between them,
   otherwise `:` (the two delimiters, `_INDEPENDENT_LAYER_DELIMITER` / `_NON_INDEPENDENT_LAYER_DELIMITER`
   in `importlinter.contracts.layers`).
4. **Violations**: `graph.find_illegal_dependencies_for_layers(layers=(grimp.Layer(...), ...), containers=...)`
   returns `PackageDependency` objects with `routes` (head modules, intermediate chain, tail
   modules). Direct routes (empty `middle`) become baseline entries; indirect routes are reported
   but, since they pass through direct edges that are baselined, need no entry of their own.
5. **External forbidden contracts**: with `include_external_packages=True`,
   `find_modules_that_directly_import("sqlalchemy")` (and similar) shows which units use a
   framework today. A `forbidden` contract is proposed only where the count is zero in a unit the
   team would call core (candidates come from a short curated list in the tool: web, ORM, HTTP
   client, queue); it locks in an absence and never baselines anything. Which units are "core" is
   asked, not inferred.

The same run prints a read-only report (`--report`, the default): units, proposed order, number of
imports per edge, violations with `line_number` and `line_contents` from `get_import_details`,
and cycles. `--write` produces files.

### Output: Proposed ADRs plus contracts

One ADR per contract, `Status: Proposed`, in `docs/adr/NNNN-*.md`: context with measured numbers
(modules, imports, violations, commit analysed), the decision phrased as the observed rule,
alternatives (including "layers a,b,c in a different order"), consequences, and a link to the
baseline. The text says explicitly that it records the *observed* architecture, so a reviewer
knows what to challenge. Contracts go to `architecture/importlinter.toml` (below) with an `id`
equal to the ADR key, for example `adr-0005-layers`. The contract-level `broken_contract_guidance`
option (exists in `layers`, see `LayersContract`) points the developer to the ADR when it fails.

A human accepts a rule by editing the ADR to `Accepted` in the adoption PR, after reviewing or
changing the layer order. With the traceability stream's check, a *Proposed* ADR with a live
contract is a warning and an Accepted ADR without a contract is a failure (to be reconciled;
open question 1).

Why a separate file: `lint-imports` accepts explicit config files
(`lint-imports architecture/importlinter.toml`, verified with a file with that name) and
`pyproject.toml` need not be rewritten (no TOML writer that preserves comments is a dependency of
igarape, and the repository keeps dependencies lean). Existing contracts in the user's config stay
as they are; combining two config files (`config_files` accepts several) is supported by the
CLI, but how their session options merge was not verified (open question 3).

## 4. Baseline and ratchet

### Mechanism (verified in the installed import-linter)

Every contract type has `ignore_imports` (set of `importer -> imported` expressions, wildcards `*`
and `**` allowed by `ModuleExpression`) and `unmatched_ignore_imports_alerting` (`none`, `warn`,
`error`; default `error`). Experiments with a three-package layers contract:

- An ignored import that exists: contract `KEPT (1 ignored import)`.
- A new import between other modules, or from an ignored module to a new target: contract `BROKEN`
  with the importer, the imported module and the line number; exit status 1.
- An ignore expression matching nothing (the debt was paid, or a module was renamed): with the
  default `error`, the whole run aborts with `No matches for ignored import A -> B.` and exit status
  1 (an exception, not a per-contract report, so other contracts are not reported in that run).
  With `warn` the message is a warning and the check continues.

So the default already gives half of a ratchet: **a baseline entry cannot outlive its violation**.
Igarapé keeps `error` and never generates `warn` or `none`.

### Gaps and how the ratchet closes them

| Gap | Closure |
|---|---|
| `ignore_imports` is per module pair, not per statement: a second `from a import b` in the same pair is invisible (`get_import_details` returns one entry per statement, but the ignore removes the whole edge). | The baseline stores the import count per pair; the check compares it with the graph (below). |
| Removing an edge hides indirect chains that pass through it. | Accepted and documented; entries are exact pairs, never wildcards, so the hidden area is the smallest possible. |
| Nothing stops a PR from adding a line to `ignore_imports` to make CI pass. | The ratchet check below, plus CODEOWNERS. |
| Pure renames look like "one entry removed, one added". | Open question 4. |

### Files

`architecture/importlinter.toml` is generated once and holds `[tool.importlinter]` (root package,
`include_external_packages`), the contracts, and per contract an `ignore_imports` list of exact
pairs under a "debt, shrink only" header comment. A sibling table
`[tool.igarape.baseline."adr-0005-layers"]` maps `"a.b -> c.d" = <count>` (import-linter reads only
`tool.importlinter`, so the extra table is inert for it; `TomlFileUserOptionReader` reads
`data["tool"]["importlinter"]`).

### Enforcement

`scripts/igarape_ratchet.py` (generated, standard library plus `grimp`, which import-linter already
depends on) runs in CI next to `lint-imports`:

1. **No growth.** Using `git show <base>:architecture/importlinter.toml` (base is `origin/main` or
   `$IGARAPE_BASE`), for every contract id that exists at base, the set of `ignore_imports` and every
   recorded count may only shrink; any added pair or a higher count fails. A contract id new at
   base may carry a baseline (the initial adoption, or a superseding ADR). Changing a contract's
   `layers` or `forbidden_modules` for an existing id fails: a revision is a new ADR with a new id
   that supersedes the old one (same rule the TODO already states).
2. **Counts are tight.** For each baselined pair, the count in the file must equal the number of
   statements `grimp` finds. Fewer statements than recorded fails with "lower the count to N", so
   progress is committed and the debt cannot be re-spent later. More statements fails like a new
   violation.
3. **No stale entries.** Provided by `lint-imports` itself (`error` default).

`igarape adopt baseline prune` removes entries that no longer match and lowers counts; it never adds
or raises, so it is safe to run and to let an agent run. Growing the baseline has no command.

### Review

`architecture/` and `docs/adr/` are owned by the architecture owners (section 5). A PR that only
shrinks the baseline is a normal change; the ratchet's diff output prints the entries removed and
the debt remaining per contract so reviewers see progress.

## 5. Governance

This reuses the parallel streams and adds no second mechanism:

- **ADR to contract traceability.** The contract `id` is the ADR key; the generated test from the
  traceability stream checks both directions (Accepted ADR has a contract; contract cites an ADR that
  is not Superseded). The adopted ADRs are normal ADRs for it. The ratchet script is cited by the
  same ADR as its enforcement.
- **CODEOWNERS.** With `--owners` the managed section covers `docs/adr/`, `architecture/`,
  `scripts/igarape_ratchet.py`, `.igarape/` and the `CODEOWNERS` file itself. The generated block
  uses the fragment from the CODEOWNERS stream, not a second copy.
- **Agents.** The adopted `AGENTS.md` block says: never add to `ignore_imports` or the baseline
  table; fix the import or ask for an ADR; `architecture/` changes need the owners.

| Change | Who | How it is enforced |
|---|---|---|
| Add or change a rule | Architecture owners | New ADR, new contract id, CODEOWNERS review |
| Shrink the baseline | Any contributor | Ratchet passes; no ADR needed |
| Grow the baseline | Nobody, except at adoption | Ratchet fails on existing ids |
| Refresh agent guidance | Any contributor | `igarape adopt` re-run; owners review via CODEOWNERS on `AGENTS.md` if listed |

CODEOWNERS only blocks merges when the platform requires code-owner review. `adopt` cannot set
that; it prints a reminder and the exact repository setting. This is a limit of the design.

## 6. Phased delivery plan

Each step ships alone. Acceptance criteria are phrased to become tests on fixture repositories under
`tests/fixtures/brownfield/` (plain package, src layout, existing `AGENTS.md`, existing
`CLAUDE.md`, existing `CODEOWNERS`, a layered package with known violations, a cyclic package).

**Prerequisite (other streams, not in this plan):** ADR/contract traceability test, CODEOWNERS
fragment, `make agents-check`.

| # | Step | Acceptance criteria |
|---|---|---|
| 1 | `igarape adopt` guidance only | In a fixture with existing `AGENTS.md`, only the managed block changes (bytes outside are identical). Second run: no diff, exit 0. `--dry-run` writes nothing. `pyproject.toml`, `Makefile`, source files unchanged (hash compare). Dirty work tree: refuses. Selected agents only: output never mentions unselected agents (same test as `new`). Locally edited skill is kept and reported. |
| 2 | ADR scaffolding and CODEOWNERS | New ADR number is max(existing)+1 including `docs/decisions/`. Existing ADR bytes unchanged. Without `--owners` no CODEOWNERS is written; with it only the managed section of an existing file changes; no owner is invented. |
| 3 | `adopt architecture --report` | Read-only (no file written). On the layered fixture, reports the expected order and the exact known violations with line numbers. On the cyclic fixture, lists the nominated cycle breakers and still proposes an order. Same numbers as `lint-imports` on the generated contract. |
| 4 | `--write`: contracts, baseline, Proposed ADRs | `lint-imports architecture/importlinter.toml` exits 0 on the fixture on day one. Adding one forbidden import makes it exit 1 naming importer, imported and line. Every generated ADR is `Proposed` and cites its contract id. `--layers` overrides inference and the result passes. Root package not importable: clear error, nothing written. |
| 5 | Ratchet script and `baseline prune` | Against a base commit: removing an entry passes; adding an entry to an existing id fails; raising a count fails; lowering `layers` of an existing id fails; adding a new id with its own baseline passes. A new `from a import b` statement in an already baselined pair fails. A statement removed without lowering the count fails with the new count. `prune` is idempotent and never adds or raises. |
| 6 | CI wiring | Optional new workflow file (only if absent), actions pinned by SHA, least-privilege permissions, validated with the repository's zizmor/actionlint step; runs `lint-imports` and the ratchet. Documented manual step for the dev dependency. |
| 7 | Governance docs | Generated `architecture/README.md` states the table of section 5; the README of this repository links this spec (coordinator). |

## 7. Risks, open questions, alternatives

### Risks

- **Observed is not intended.** Inference can bless a bad architecture. Mitigation: ADRs start
  `Proposed`, the report is the default mode, `--layers` is the recommended path for teams that know
  their design.
- **Dynamic imports** (`importlib`, imports inside functions, plugin registries) are visible only
  as far as grimp sees them. Rules are a floor, not proof.
- **Environment.** `lint-imports` puts the current directory on `sys.path` (`importlinter.cli`) and
  checks the root package is a real package (`_validate_root_package_names`); src layouts and
  namespace packages need the package installed or `PYTHONPATH` set. The tool must say so rather than fail obscurely.
- **Big monorepos.** Several roots are supported (`root_packages` session option), but cost and
  cache behaviour on large graphs were not measured.
- **Baseline fatigue.** A huge baseline is a report, not a rule. Show the debt per contract in CI
  output and cap proposals (for example refuse `--write` above a threshold without `--force`).
- **Two sources of truth** if a repository already has import-linter contracts in `pyproject.toml`.

### Open questions

1. Traceability stream: exact contract-id convention and the status of a *Proposed* ADR that already
   has a contract. This spec assumes `id = "adr-NNNN-slug"` and warning-only for Proposed.
2. Language of generated ADRs and docs in a foreign repository: Portuguese (template convention)
   or English, or `--lang`?
3. Combining `architecture/importlinter.toml` with an existing config in the same run: merge rules for
   session options across several config files were not verified.
4. Renames: a refactor that moves a baselined module looks like add plus remove. Allow it when the
   per-contract total does not grow and an explicit mapping is given? Not designed.
5. Whether `lint-imports` treats lazy imports (`is_lazy` appears in `get_import_details`) any
   differently from top-level ones was not verified.
6. Whether wildcard ignore expressions are checked for being unmatched in the same way as exact
   ones was not verified (the spec avoids wildcards).
7. Does a local-path template record `_commit` in the answers file? Relevant only if adopt moves to
   `copier update`.
8. Whether `igarape` should depend on `grimp` directly (analysis runs inside the user's
   environment or igarape's?). Preferred: run analysis with the user's project environment
   (`uv run`) so the graph matches `lint-imports`; not designed.
9. A machine-readable `lint-imports` output was not found in the installed CLI; the ratchet
   therefore uses grimp directly.

### Alternatives considered

| Alternative | Why not |
|---|---|
| `igarape new --adopt` / reuse `new` with an existing destination | `new` renders the FastAPI layout and refuses existing directories; a separate verb keeps the "never touches" promise obvious. |
| Pure Copier (`run_copy` with `skip_if_exists`) | Cannot merge Markdown; existing `AGENTS.md` would be skipped and the guidance lost. Considered again if `igarape update` wants it. |
| Edit the user's `pyproject.toml` | Needs a comment-preserving TOML writer (new dependency) and risks the user's file; a separate config file is explicit. |
| `unmatched_ignore_imports_alerting = "warn"` or wildcard baselines | Stale or too broad entries survive; defeats the shrink-only rule. |
| Baseline in a separate JSON with line numbers | Line numbers churn on every edit; module pair plus count is stable and reviewable. |
| ADRs only, no enforcement | The reviewer's concern is precisely alignment with enforcement. |
| Other architecture checkers (for example Tach, pytest-archon, ruff banned-api) | Not evaluated against installed versions; import-linter is already the chosen tool in generated projects (`template/pyproject.toml.jinja`), so reuse keeps one mechanism. |
