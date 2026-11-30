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

## Supply chain and OpenSSF Scorecard

Current score: https://scorecard.dev/viewer/?uri=github.com/spassos/igarape. Scorecard results also
show up as code scanning alerts in **Security → Code scanning** (4 open on 2026-11-30); close each
one by fixing the check below, not by dismissing it.

- [ ] Verify the 0.4.0 release: the `attest` and `release-assets` jobs upload the wheel, sdist and
  `igarape.intoto.jsonl` to the GitHub release (`gh attestation verify <file> --repo
  spassos/igarape`), and Token-Permissions and Signed-Releases improve on the next Scorecard run.
- [ ] Branch-Protection: the `main` ruleset is active (pull request with squash only, conversation
  resolution, Template CI and CodeQL checks, no force pushes or deletions, admins bypass only through
  pull requests so release PRs, which start no CI, can merge). Confirm on the next Scorecard run.
- [ ] Code-Review: require one approval in the same ruleset. With a single maintainer this needs a
  second reviewer (or the Copilot code review counts only as a comment, not an approval), so decide
  who reviews before turning it on.
- [ ] CII-Best-Practices: project [17115](https://www.bestpractices.dev/projects/17115) is registered
  and its badge is in the README; finish the passing-level questionnaire (most answers link to
  SECURITY.md, CONTRIBUTING.md and the CI).
- [ ] Fuzzing: fuzz the CLI's input validation (`mcp_server`, `owner_handle`, the destination
  name check) with Atheris if it supports the Python versions in use; the property tests with
  Hypothesis already cover part of it but Scorecard only recognises fuzzers.
- [ ] Maintained improves on its own once the repository is 90 days old (around 2027-02-23).

## Evidence and positioning

- [ ] Pilot comparing agents with and without the generated guidance on the same tasks.
- [ ] Explain, with evidence, what Igarapé does that the alternatives do not.

## Landing page

- [ ] Phase 2: serve the site from `igarape.dev` once the domain is owned and verified
  (runbook in `site/README.md`).
