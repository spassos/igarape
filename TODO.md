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

Current score: https://scorecard.dev/viewer/?uri=github.com/spassos/igarape

- [ ] Confirm on the next release that the `attest` and `release-assets` jobs upload the wheel, sdist
  and `igarape.intoto.jsonl` to the GitHub release, and that Scorecard's Token-Permissions and
  Signed-Releases checks improve.
- [ ] Fuzzing: fuzz the CLI's input validation (for example `--mcp` parsing) if Atheris supports the
  Python versions in use.
- [ ] CII-Best-Practices: register for the OpenSSF Best Practices badge.
- [ ] Branch-Protection and Code-Review: protect `main`, require reviews and allow squash merging
  only. Squash merges also stop release-please from listing a PR twice in the CHANGELOG (once for the
  merge commit, once for its commits).
- [ ] Maintained improves on its own once the repository is 90 days old (around 2027-02-23).

## Evidence and positioning

- [ ] Pilot comparing agents with and without the generated guidance on the same tasks.
- [ ] Explain, with evidence, what Igarapé does that the alternatives do not.

## Landing page

- [ ] Phase 2: serve the site from `igarape.dev` once the domain is owned and verified
  (runbook in `site/README.md`).
