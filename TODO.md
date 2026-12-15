# TODO

Open work for Igarapé, in rough priority order. The [README roadmap](README.md#roadmap) has the
high-level milestones; this file has the details. Remove an item when its PR merges.

## Validate on real machines

- [ ] End-to-end run of the agentic SDLC (discovery → specify → plan → implement → review → ship) with
  Codex, GitHub Copilot and OpenCode, as was done for Claude Code. Note what each agent needs that
  the generated guidance does not give it.
- [ ] On macOS with Colima, in a freshly generated project: `make dev` and `make test` with no
  testcontainers variables exported (Docker context detection, `TESTCONTAINERS_DOCKER_SOCKET_OVERRIDE`).
- [ ] On macOS, a project inside an iCloud-synced folder (`~/Documents`): confirm `make bootstrap`
  clears the hidden flag and imports work without `UV_NO_SYNC=1` or a manual `chflags`.
- [ ] On macOS with Colima, after the next release: a fresh project with uv installed only for the
  user, `make up` without Buildx (expect the install hint), `make e2e` against `make dev` and
  `make up`, and an agent session that never edits `PATH`.
- [ ] Claude Code on macOS did not list the generated `ship` skill (the other skills loaded and the
  link renders correctly). Check `/skills` in that session for a name clash with a plugin skill.

## Architecture governance

Make the decisions behind the checks explicit, persistent and independently governed, also for
existing repositories.

- [ ] Traceability beyond import-linter: tests and CI gates tied to a decision (e.g. ADR 0003
  authentication, ADR 0004 testing strategy) cite their ADR too. Import-linter contracts already do,
  checked by the generated `tests/unit/test_architecture_decisions.py`.
- [ ] Brownfield adoption: implement `igarape adopt` following the phases in
  [`docs/design/brownfield-adoption.md`](docs/design/brownfield-adoption.md) (layout-neutral
  guidance, Proposed ADRs from the import graph, baseline-and-ratchet of existing violations).

## Template and CLI

- [ ] `igarape update --owner`: change the architecture owners of an existing project (today only
  `igarape new --owner` sets them).
- [ ] Event consumers: a dead-letter topic's maximum message size must be at least the source
  topic's, because the rejection header makes the message larger (found in the customers example).
- [ ] `discovery`: decide whether a PRD can be approved with open questions (❓) or the skill must
  close them first.
- [ ] Running `uv run ...` directly with another virtualenv active prints uv's `VIRTUAL_ENV ... does
  not match` warning; `make` hides it. Decide whether AGENTS.md should prefer `make` targets only.

## Supply chain and OpenSSF Scorecard

Current score: https://scorecard.dev/viewer/?uri=github.com/spassos/igarape. Scorecard results also
show up as code scanning alerts in **Security → Code scanning**; close each one by fixing the check
below, not by dismissing it.

The run of 2026-12-03 (scorecard-action v2.6.0, Scorecard v5.7.0) reported only three checks below
the maximum: Branch-Protection 3, Code-Review 0 and Maintained 0. Fuzzing, Token-Permissions and
Signed-Releases no longer appear.

- [ ] Branch-Protection and Code-Review need a second reviewer. Branch-Protection went from 0 to 3
  with the `main` ruleset (pull request with squash only, conversation resolution, Template CI and
  CodeQL checks, no force pushes or deletions). Scorecard scores it in tiers and the next tier
  requires at least one approval, so these remaining warnings do not raise it while there is a
  single maintainer: no required approvers, no code owner review, no last-push approval, stale
  reviews not dismissed, branches not required to be up to date, and the ruleset not applied to
  administrators. When a second reviewer is available:
  - require 1 approval, code owner review and last-push approval, and dismiss stale reviews;
  - require branches to be up to date before merging;
  - remove the administrators' bypass. Release PRs are opened with `GITHUB_TOKEN` and start no CI,
    so they would block on the required checks: first switch release-please to a GitHub App token
    so its PRs run CI.
  The Copilot code review counts only as a comment, not an approval.
- [ ] CII-Best-Practices: project [17115](https://www.bestpractices.dev/projects/17115) is registered
  and its badge is in the README; finish the passing-level questionnaire (most answers link to
  SECURITY.md, CONTRIBUTING.md and the CI).
- [ ] Maintained improves on its own once the repository is 90 days old (around 2027-02-23).

## Evidence and positioning

- [ ] Pilot comparing agents with and without the generated guidance on the same tasks.
- [ ] Explain, with evidence, what Igarapé does that the alternatives do not.

## Landing page

- [ ] Phase 2: serve the site from `igarape.dev` once the domain is owned and verified
  (runbook in `site/README.md`).
