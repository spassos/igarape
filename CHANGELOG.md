# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/). Security fixes are listed under **Security** with
their advisory or CVE identifier.

## [0.4.0](https://github.com/spassos/igarape/compare/v0.3.0...v0.4.0) (2026-11-30)


### Added

* add make agents-check to generated projects ([ee06255](https://github.com/spassos/igarape/commit/ee062554221a6a8e62e1b344367c4fc9f5f024d5))
* **ci:** attest and upload release provenance, narrow token permissions ([cde4db1](https://github.com/spassos/igarape/commit/cde4db113e5ff444440cbcfa60e98607f4d7bb16))
* **cli:** add igarape update to change a generated project's profile ([6cb4346](https://github.com/spassos/igarape/commit/6cb4346483538240a045822dc043b1efece6c74d))
* govern architecture decisions with ADR-linked contracts and CODEOWNERS ([2b98562](https://github.com/spassos/igarape/commit/2b98562d54bb8baf6fcb06c964d178a181fff323))
* supply-chain hardening, architecture governance, igarape update and agents-check ([36b6998](https://github.com/spassos/igarape/commit/36b6998c6a4eb952a034c974cbe00e313507ffdb))


### Fixed

* agents-check diff snippet, skill dir filter and unreadable roles ([1df44fc](https://github.com/spassos/igarape/commit/1df44fc16c57197e9395fd8b2e8da53bd1ff3814))
* **ci:** address review of release provenance workflow ([b990e95](https://github.com/spassos/igarape/commit/b990e956e79004b92da48d893b6b69c1ef1aeb19))
* **cli:** keep the template revision and report update results reliably ([e1cf7a1](https://github.com/spassos/igarape/commit/e1cf7a1c5b05e721b1509742eafd3f89c33a7fc9))
* **cli:** refine update failure hints and restore the lock revision ([b382c92](https://github.com/spassos/igarape/commit/b382c92173bd4870b4547b4e939f3fd5fca8ce22))
* own the review prompt in CODEOWNERS and re-wrap the ways-of-working note ([a92b407](https://github.com/spassos/igarape/commit/a92b4077e826177ab71a908e0f4f4e2a297c01a7))
* **template:** let architecture owners review the agents-check script ([879db86](https://github.com/spassos/igarape/commit/879db865c938869b22234f1b14ca961bf63c4f42))
* tighten ADR governance checks, owner coverage and CI scenario list ([e78ca90](https://github.com/spassos/igarape/commit/e78ca9001e211661086ca7906568dd278240018a))


### Changed

* apply review follow-ups to brownfield adoption spec ([6452718](https://github.com/spassos/igarape/commit/64527189c64e827d94cfb197e4c935debfe83b8a))
* design spec for adopting Igarapé in existing repositories ([6ff224f](https://github.com/spassos/igarape/commit/6ff224ffe323ce713aef40b904efa8f4a412da39))
* fix placeholder slug and tighten brownfield spec ([d9a2bc8](https://github.com/spassos/igarape/commit/d9a2bc8b49f0def64f905d757c4c73b66b667ed9))
* mark delivered TODO items, link the brownfield adoption spec and re-wrap release docs ([2d14127](https://github.com/spassos/igarape/commit/2d141270b498cc5c75a4f57ca79e8c483dc3e608))
* revise brownfield adoption spec after review ([1325e1d](https://github.com/spassos/igarape/commit/1325e1d0c98101b91869e51b2158a5607ae7ac65))
* track open work in TODO.md and add architecture governance to the roadmap ([24d9aef](https://github.com/spassos/igarape/commit/24d9aef27ddb22250e4a3c428b2cdc352c1a905c))

## [0.3.0](https://github.com/spassos/igarape/compare/v0.2.2...v0.3.0) (2026-11-26)


### Added

* generate guidance only for the selected coding agents ([b8feef0](https://github.com/spassos/igarape/commit/b8feef0e4d5af28ee8409a6c4db5bcd925e40c3e))
* one-command local dev and agent-specific generated guidance ([5103cb8](https://github.com/spassos/igarape/commit/5103cb808bdd0b1b3f7f6c902ed5d7f45f1d9179))
* one-command local development and clearer `igarape new` output ([d108459](https://github.com/spassos/igarape/commit/d108459da1de94c33e17836a205bbdd931b3374c))


### Fixed

* **cli:** report a skipped initial commit as skipped ([7756148](https://github.com/spassos/igarape/commit/7756148088f753df282cb4261b91a54607cd68b5))
* **template:** keep the developer's .env out of generated tests ([771ccad](https://github.com/spassos/igarape/commit/771ccadc3a03e6a8a569644f4cc0ade9633c3955))
* **template:** work with Colima and macOS iCloud folders out of the box ([6ead63a](https://github.com/spassos/igarape/commit/6ead63a492da96824867183a296d78d39cc4b5f1))

## [0.2.2](https://github.com/spassos/igarape/compare/v0.2.1...v0.2.2) (2026-11-25)


### Changed

* **site:** redesign the Igarapé landing page ([e1e0c7a](https://github.com/spassos/igarape/commit/e1e0c7aa2672673638fe03cb391d5594194b410e))
* **site:** redesign the Igarapé landing page ([4687b71](https://github.com/spassos/igarape/commit/4687b71d112f9cd2cb3486e10a528ac26c5d4539))

## [0.2.1](https://github.com/spassos/igarape/compare/v0.2.0...v0.2.1) (2026-11-25)


### Fixed

* make PyPI installs self-contained and harden generated workflows ([c49ed9c](https://github.com/spassos/igarape/commit/c49ed9cb506671beefb798a6d76e0c5cecbd61f0))
* make PyPI installs self-contained and harden generated workflows ([b5de0a8](https://github.com/spassos/igarape/commit/b5de0a855a6b9bb7dc0f6c081d84aefab3e02f52))

## [0.2.0](https://github.com/spassos/igarape/compare/v0.1.0...v0.2.0) - 2026-11-25

### Added

- Landing page at https://spassos.github.io/igarape/, in `site/` and deployed by `pages.yml`
  (GitHub Pages). It is static HTML and CSS with no scripts or third-party resources, and a test
  (`uv run pytest site/tests`, run on pull requests that touch the site or `README.md`) checks that
  every sentence comes literally from the README and that the agents, Python versions, skills and
  quick start match the repository. The site is not part of the CLI package or generated projects.
- `igarape new` commits the generated scaffold (`chore: initial scaffold from igarape`), so the
  first agent change starts from a clean tree. Without a Git user identity it still succeeds and
  prints how to commit.

### Security

- Generated services no longer write local variables into exception logs. `dict_tracebacks`
  rendered every frame's locals, so an unhandled error could log bearer tokens, token subjects
  (often e-mail addresses) or other personal data. Tracebacks now keep the frames without locals,
  and a generated test fails if a local value reaches the log. Affects projects generated with
  0.1.0; no advisory has been published.

### Changed

- Releases need no manual tagging. This repository runs release-please in `publish-pypi.yml`: the
  release PR bumps `pyproject.toml`, `uv.lock` and the manifest from Conventional Commits and adds
  the `CHANGELOG.md` entry; merging it tags `vX.Y.Z`, publishes the GitHub release and publishes
  that version to PyPI in the same run.
- Generated services run release-please (`ENABLE_RELEASES=true`) as a `release` job of `cd.yml`,
  after CI and before the image build (`release.yml` is removed). Merging the release PR tags the
  commit and, with CD, deploys it as that version: the image gets a `:X.Y.Z` tag, `APP_VERSION` and
  `/health/live` report `X.Y.Z` and the smoke test checks it. Other merges still ship the SHA.
- Generated Claude Code settings allow `git` (the `implement` skill commits each task) and ask
  before `git push`. The generated README explains that project permissions apply only after the
  folder's trust dialog is accepted, and how to pass them to headless runs.
- README: a "Why Igarapé" section, with the former "What you get" merged into it.

### Fixed

- Generated release PRs only updated `CHANGELOG.md` (release type `simple`): the version in
  `pyproject.toml` never moved. They now use the `python` release type and also bump the project's
  entry in `uv.lock`, so the release commit still passes `uv sync --locked` and `uv lock --check`.
- The reference spec and plan (`docs/specs/001-items/`) describe only the integrations chosen at
  generation. An in-memory project no longer documents a PostgreSQL table, migrations, Redis or
  the `items.import` worker, which led coding agents to write acceptance criteria the service
  cannot meet. The worker criterion is now the last one (AC-11, with a broker), so AC-1 to AC-10
  keep the same ids in every scenario.

## [0.1.0] - 2026-11-25

First release of the `igarape` CLI and template.

### Added

- `igarape new <dir>` CLI (Copier underneath; `copier update` for upgrades) with `--agent`
  (repeatable: `claude`, `codex`, `copilot`, `opencode`), `--postgres`, `--redis`,
  `--broker kafka|rabbit`, `--mcp NAME=URL`, `--python`, `--template` and `--ref`.
- Agent-neutral guidance written once: `AGENTS.md`, seven SDLC skills and four subagent roles
  rendered for Codex, Claude Code, GitHub Copilot and OpenCode.
- Generated FastAPI service with hexagonal layers enforced by import-linter, in-memory by
  default, with opt-in PostgreSQL, Redis and Kafka/RabbitMQ.
- Security by default in generated services (OWASP API Security Top 10 2023): generic
  JWT/OIDC authentication (JWKS, scopes, deny by default), object-level authorization,
  `/v1` routes, RFC 9457 problem details, security headers, request-body limit, `/docs` off in
  production and an SSRF guard for outbound HTTP.
- `make check` gate in generated services: Ruff, mypy `--strict`, import-linter, pip-audit and
  pytest with branch coverage ≥ 90%, including Schemathesis contract tests, Hypothesis property
  tests and an Alembic migration round-trip.
- Generated CI/CD with pinned actions, gitleaks, zizmor, Trivy, provenance attestation, opt-in
  CD with smoke test and rollback, an OWASP ZAP baseline against staging and release-please.
- Repository controls: Template CI over six scenarios with real PostgreSQL, Redis, Kafka and
  RabbitMQ, image build and scan of generated services, CodeQL, OpenSSF Scorecard and Dependabot.

### Security

- Base images of the generated `Dockerfile` pinned by digest; Debian security updates applied at
  build time and pip removed from the runtime image (fixable HIGH CVEs failed the image scan).
- The CLI rejects `--mcp` URLs with an empty `?` or `#`, which slipped past the
  no-query/fragment rule (found by property-based testing).

[Unreleased]: https://github.com/spassos/igarape/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/spassos/igarape/releases/tag/v0.1.0
