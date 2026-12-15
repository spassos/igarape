"""Igarapé CLI: generate a Python service ready for coding agents (`igarape new orders-api`)."""

import argparse
import importlib.metadata
import keyword
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import warnings
from collections.abc import Callable
from pathlib import Path
from urllib.parse import urlsplit

from copier import VcsRef, run_copy, run_update
from copier.errors import CopierError

TEMPLATE = "https://github.com/spassos/igarape.git"
AGENTS = ("claude", "codex", "copilot", "opencode")
INITIAL_COMMIT = "chore: initial scaffold from igarape"
AGENT_NAMES = {"claude": "Claude Code", "codex": "Codex", "copilot": "GitHub Copilot", "opencode": "OpenCode"}
DEFAULT_AGENT = "codex"
# How to open the project with each agent, for the final hint.
OPEN_WITH = {
    "claude": "run `claude`",
    "codex": "run `codex`",
    "copilot": "open it in VS Code with Copilot agent mode",
    "opencode": "run `opencode`",
}


def step[T](label: str, action: Callable[[], T]) -> T:
    """Run one generation step, reporting it on stderr so stdout keeps only the summary."""
    print(f"  {label} ...", end=" ", file=sys.stderr, flush=True)
    started = time.monotonic()
    try:
        result = action()
    except BaseException:
        print("failed", file=sys.stderr, flush=True)
        raise
    # A tool that reports failure without raising (the initial commit) is skipped, not done.
    outcome = "skipped" if isinstance(result, subprocess.CompletedProcess) and result.returncode else "done"
    print(f"{outcome} ({time.monotonic() - started:.1f}s)", file=sys.stderr, flush=True)
    return result


def run_tool(command: list[str], cwd: Path, verbose: bool) -> None:
    """Run a helper tool quietly, showing its output only when it fails or with --verbose."""
    if verbose:
        subprocess.run(command, cwd=cwd, check=True)
        return
    result = subprocess.run(
        command,
        check=False,
        cwd=cwd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        errors="replace",
    )
    if result.returncode:
        print(f"\n{result.stdout.rstrip()}", file=sys.stderr)
        raise subprocess.CalledProcessError(result.returncode, command)


def choose_agents() -> list[str]:
    """Ask which coding agents to configure; only their files are generated."""
    print("Which coding agent will you use? Only its files are generated.", file=sys.stderr)
    for number, agent in enumerate(AGENTS, 1):
        print(f"  {number}. {AGENT_NAMES[agent]}", file=sys.stderr)
    default = AGENTS.index(DEFAULT_AGENT) + 1
    while True:
        print(f"Number, or several separated by commas [{default}]: ", end="", file=sys.stderr, flush=True)
        answer = input().replace(",", " ").split() or [str(default)]
        if all(item.isdigit() and 1 <= int(item) <= len(AGENTS) for item in answer):
            return sorted({AGENTS[int(item) - 1] for item in answer})
        print(f"Choose numbers from 1 to {len(AGENTS)}.", file=sys.stderr)


def select_agents(requested: list[str] | None) -> list[str]:
    """Agents from --agent; otherwise ask a person at a terminal, or use the default and say so."""
    if requested:
        return sorted(set(requested))
    if sys.stdin.isatty() and sys.stderr.isatty():
        return choose_agents()
    print(
        f"igarape: no --agent given, configuring {AGENT_NAMES[DEFAULT_AGENT]} only "
        f"(choose with --agent {'|'.join(AGENTS)}, repeatable).",
        file=sys.stderr,
    )
    return [DEFAULT_AGENT]


def services(answers: dict[str, object]) -> list[str]:
    """Infrastructure the generated project starts in Docker."""
    chosen = ["PostgreSQL"] if answers["use_postgres"] else []
    chosen += ["Redis"] if answers["use_redis"] else []
    broker = {"kafka": "Kafka", "rabbit": "RabbitMQ"}.get(str(answers["event_broker"]))
    return chosen + ([broker] if broker else [])


INSTALL_UV = "`brew install uv` or `curl -LsSf https://astral.sh/uv/install.sh | sh`"


def uv_warning() -> str | None:
    """Warn when new terminals and coding agents will not find uv, which every make target needs."""
    uv = shutil.which("uv")
    active = os.environ.get("VIRTUAL_ENV")
    if uv is None:
        return f"uv is not on your PATH and every make target needs it. Install it: {INSTALL_UV}."
    if active and Path(uv).absolute().is_relative_to(Path(active).absolute()):
        return (
            f"uv only exists in the active virtualenv ({active}). New terminals and coding agents "
            f"will not find it and make will stop. Install it for your user: {INSTALL_UV}."
        )
    return None


def environment_notes(infra: list[str]) -> list[str]:
    """Explain how the generated project's tooling relates to the environment igarape runs in."""
    notes = []
    active = os.environ.get("VIRTUAL_ENV")
    if active:
        notes.append(
            "The project has its own environment (.venv, created by `make dev`) and make targets use "
            "it even with this virtualenv active. Run tools with `uv run ...`, not bare python or pytest."
        )
    if infra and shutil.which("docker") is None:
        notes.append(
            f"Docker was not found. `make dev` starts {', '.join(infra)} with it; to use services "
            "you already run, set their URLs in .env and run `make dev DOCKER=0`."
        )
    return notes


def summary(path: Path, answers: dict[str, object], agents: list[str]) -> str:
    """Next steps for the generated project, shown on stdout."""
    infra = services(answers)
    try:
        where = os.path.relpath(path)
    except ValueError:
        where = str(path)
    if where.startswith(".."):
        where = str(path)
    if infra:
        dev = f"{', '.join(infra)} in Docker + API with reload at http://127.0.0.1:8000/docs"
    else:
        dev = "API with reload at http://127.0.0.1:8000/docs (in memory, no Docker)"
    lines = [
        f"Created {path}",
        "",
        "Next steps:",
        f"  cd {where}",
        f"  make dev         # {dev}",
        "  make token       # bearer token for the /v1 routes",
        "  make test-unit   # fast tests, no Docker",
        "  make help        # every command",
        "  (the first `make dev` installs dependencies into .venv and creates .env)",
        "",
        "Coding agent: "
        + "; ".join(OPEN_WITH[agent] for agent in agents)
        + " in that directory. Agents read AGENTS.md first.",
    ]
    lines += [f"Note: {note}" for note in environment_notes(infra)]
    warning = uv_warning()
    lines += ["", f"WARNING: {warning}"] if warning else []
    return "\n".join(lines)


def initial_commit(project: Path) -> subprocess.CompletedProcess[str]:
    """Commit the generated files so the first agent change has a clean diff."""
    subprocess.run(["git", "add", "-A"], cwd=project, check=True)
    return subprocess.run(
        ["git", "commit", "-q", "-m", INITIAL_COMMIT],
        cwd=project,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        errors="replace",
        check=False,
    )


def mcp_server(value: str) -> tuple[str, str]:
    name, _, url = value.partition("=")
    if not re.fullmatch(r"[A-Za-z0-9_-]+", name):
        raise argparse.ArgumentTypeError(
            "use NAME=HTTPS_URL with a server name containing letters, digits, - or _"
        )
    try:
        endpoint = urlsplit(url)
        valid = endpoint.scheme == "https" and endpoint.hostname and endpoint.username is None
        # Only endpoints suitable for committing to project configuration are supported.
        valid = (
            valid
            # An empty "?" or "#" parses as no query/fragment, so check the raw text.
            and "?" not in url
            and "#" not in url
            and not any(c.isspace() or not c.isprintable() for c in url)
        )
        _ = endpoint.port
    except ValueError:
        valid = False
    if not valid:
        raise argparse.ArgumentTypeError("use an HTTPS endpoint URL without credentials, query or fragment")
    return name, url


def package_slug(name: str) -> str | None:
    """Kebab-case project slug for a directory name, or None when it can't name a Python package."""
    slug = name.lower().replace("_", "-").replace(" ", "-")
    if not re.fullmatch(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*", slug) or keyword.iskeyword(slug.replace("-", "_")):
        return None
    return slug


def owner_handle(value: str) -> str:
    if not re.fullmatch(r"@[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?(?:/[A-Za-z0-9._-]+)?", value):
        raise argparse.ArgumentTypeError("use a GitHub user or team handle such as @alice or @acme/platform")
    return value


def build_parser() -> tuple[argparse.ArgumentParser, argparse.ArgumentParser, argparse.ArgumentParser]:
    parser = argparse.ArgumentParser(prog="igarape", description=__doc__)
    parser.add_argument(
        "--version", action="version", version=f"igarape {importlib.metadata.version('igarape')}"
    )
    commands = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")
    new = commands.add_parser("new", help="generate a new service repository", description=__doc__)
    new.add_argument("destination", type=Path, help="new directory, e.g. orders-api")
    new.add_argument(
        "--agent",
        action="append",
        choices=AGENTS,
        metavar="AGENT",
        help=(
            f"coding agent to configure; only its files are generated (repeatable; choices: "
            f"{', '.join(AGENTS)}; asked at a terminal, otherwise {DEFAULT_AGENT})"
        ),
    )
    new.add_argument("--name", help="project display name (default: directory name)")
    new.add_argument("--description", help="one-line service description")
    new.add_argument("--author", help="owning person or team")
    new.add_argument("--python", choices=["3.12", "3.13", "3.14"], help="service Python version")
    new.add_argument("--postgres", action="store_true", help="include PostgreSQL and migrations")
    new.add_argument("--redis", action="store_true", help="include Redis")
    new.add_argument("--broker", choices=["none", "kafka", "rabbit"], default="none")
    new.add_argument(
        "--mcp",
        action="append",
        type=mcp_server,
        default=[],
        metavar="NAME=HTTPS_URL",
        help="register a project MCP server (repeatable)",
    )
    new.add_argument(
        "--owner",
        action="append",
        type=owner_handle,
        default=[],
        metavar="@USER_OR_TEAM",
        help="GitHub owner of the architecture decisions, written to .github/CODEOWNERS (repeatable)",
    )
    new.add_argument("--template", type=Path, help="use a local template checkout")
    new.add_argument(
        "--ref", help="template Git revision (default: main upstream, HEAD for a local checkout)"
    )
    new.add_argument("--verbose", action="store_true", help="show the output of Copier and uv")
    update = commands.add_parser(
        "update",
        help="change the profile of a generated project (PostgreSQL, Redis, broker, agents, MCP)",
        description=(
            "Re-render a generated project with new answers. Only the options you pass change; the "
            "rest keep the answers recorded in .copier-answers.yml. Conflicts are written inline."
        ),
    )
    update.add_argument("directory", nargs="?", type=Path, default=Path(), help="project (default: .)")
    update.add_argument("--postgres", action=argparse.BooleanOptionalAction, help="add or remove PostgreSQL")
    update.add_argument("--redis", action=argparse.BooleanOptionalAction, help="add or remove Redis")
    update.add_argument("--broker", choices=["none", "kafka", "rabbit"], help="change the event broker")
    update.add_argument(
        "--agent",
        action="append",
        choices=AGENTS,
        metavar="AGENT",
        help=f"replace the configured coding agents (repeatable; choices: {', '.join(AGENTS)})",
    )
    update.add_argument(
        "--mcp",
        action="append",
        type=mcp_server,
        default=[],
        metavar="NAME=HTTPS_URL",
        help="replace the project MCP servers (repeatable)",
    )
    update.add_argument(
        "--ref", help="upgrade the template to this Git revision (default: keep the recorded one)"
    )
    update.add_argument("--verbose", action="store_true", help="show the output of Copier and uv")
    return parser, new, update


def git_lines(project: Path, *command: str) -> list[str]:
    """Paths printed by a Git command run with -z, relative to the project directory."""
    result = subprocess.run(
        ["git", command[0], "-z", *command[1:]], cwd=project, capture_output=True, check=False
    )
    return [name.decode(errors="replace") for name in result.stdout.split(b"\0") if name]


def git_status(project: Path) -> str:
    return subprocess.run(
        ["git", "status", "--porcelain"], cwd=project, capture_output=True, text=True, check=False
    ).stdout


def remove_unselected_agent_links(project: Path, agents: list[str]) -> None:
    """Copier keeps symlinks the new answers no longer produce: drop Claude's skill links."""
    if "claude" in agents:
        return
    for name in git_lines(project, "ls-files", "--", ".claude"):
        link = project / name
        if link.is_symlink():
            link.unlink()
    for directory in (project / ".claude/skills", project / ".claude"):
        if directory.is_dir() and not any(directory.iterdir()):
            directory.rmdir()


def update(args: argparse.Namespace, parser: argparse.ArgumentParser) -> int:
    """Re-render a generated project with changed answers and report what to review."""
    servers = dict(args.mcp)
    if len(servers) != len(args.mcp):
        parser.error("each MCP server must have a unique name")
    project = args.directory.expanduser().absolute()
    if not (project / ".copier-answers.yml").is_file():
        print(
            f"igarape: {project} is not a project generated by igarape (no .copier-answers.yml).",
            file=sys.stderr,
        )
        return 1
    inside = subprocess.run(
        ["git", "rev-parse", "--is-inside-work-tree"],
        cwd=project,
        capture_output=True,
        text=True,
        check=False,
    )
    if inside.stdout.strip() != "true":
        print(
            f"igarape: {project} is not a Git repository; the update relies on Git. "
            'Run `git init && git add -A && git commit -m "chore: initial scaffold"` first.',
            file=sys.stderr,
        )
        return 1
    if git_status(project).strip():
        print(
            "igarape: the working tree has uncommitted changes. Commit or stash them, then run update again.",
            file=sys.stderr,
        )
        return 1

    agents = sorted(set(args.agent)) if args.agent else None
    data: dict[str, object] = {}
    for key, value in (
        ("use_postgres", args.postgres),
        ("use_redis", args.redis),
        ("event_broker", args.broker),
        ("agents", agents),
        ("mcp_servers", servers if args.mcp else None),
    ):
        if value is not None:
            data[key] = value
    if not data:
        print(
            "igarape: nothing to change; pass --postgres, --redis, --broker, --agent or --mcp.",
            file=sys.stderr,
        )
        return 1

    # Keep the recorded template revision: a profile change must not also upgrade the template.
    revision = args.ref or VcsRef.CURRENT
    print(
        f"igarape: updating {project.name} ({', '.join(f'{k}={v}' for k, v in data.items())})",
        file=sys.stderr,
    )
    rendered = False
    try:
        with warnings.catch_warnings():
            if not args.verbose:
                warnings.simplefilter("ignore")
            step(
                "Re-rendering the template",
                lambda: run_update(
                    project,
                    data=data,
                    vcs_ref=revision,
                    defaults=True,
                    overwrite=True,
                    conflict="inline",
                    unsafe=False,
                    quiet=not args.verbose,
                ),
            )
        rendered = True
        if agents:
            remove_unselected_agent_links(project, agents)
        conflicts = git_lines(project, "diff", "--name-only", "--diff-filter=U", "--relative")
        if "pyproject.toml" in conflicts:
            print("igarape: skipping `uv lock`: resolve pyproject.toml first.", file=sys.stderr)
        else:
            uv = [sys.executable, "-P", "-m", "uv", "lock"]
            step("Locking dependencies (uv lock)", lambda: run_tool(uv, project, args.verbose))
    except (CopierError, OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"igarape: {exc}", file=sys.stderr)
        if rendered:
            print(
                "igarape: the files were updated but nothing was committed. Fix the cause above and run "
                "`uv lock`; to discard the update instead, run `git reset --hard && git clean -fd`.",
                file=sys.stderr,
            )
        else:
            print(
                "igarape: nothing was committed. To discard a partial update, run "
                "`git reset --hard && git clean -fd` (the working tree was clean before).",
                file=sys.stderr,
            )
        if not rendered and "revision" in str(exc).lower():
            print(
                "igarape: the project may have been generated from an uncommitted template revision.",
                file=sys.stderr,
            )
        return 1

    deleted = git_lines(project, "diff", "--name-only", "--diff-filter=D", "--relative", "HEAD")
    changed = [
        name
        for name in git_lines(project, "diff", "--name-only", "--relative", "HEAD")
        + git_lines(project, "ls-files", "-o", "--exclude-standard")
        if name not in deleted
    ]
    print(f"Updated {project}. Nothing was committed.")
    print(f"Changed files ({len(changed)}):")
    print("\n".join(f"  {name}" for name in changed) or "  (none)")
    if deleted:
        print(f"Deleted files ({len(deleted)}); restore one with `git restore --source=HEAD <file>`:")
        print("\n".join(f"  {name}" for name in deleted))
    steps = []
    if conflicts:
        print("\nCONFLICTS: these files contain `<<<<<<<` markers and need resolving:")
        print("\n".join(f"  {name}" for name in conflicts))
        steps.append("resolve the conflicts above, keeping both your changes and the template's")
        if "pyproject.toml" in conflicts:
            steps.append("run `uv lock`")
    steps += ["make dev     # start the new profile", "make check   # all quality gates"]
    steps.append("review `git diff`, then commit")
    print("\nNext steps:")
    print("\n".join(f"  {number}. {text}" for number, text in enumerate(steps, 1)))
    return 0


def main() -> int:
    root, parser, update_parser = build_parser()
    args = root.parse_args()
    if args.command == "update":
        return update(args, update_parser)
    path = args.destination.expanduser().absolute()
    slug = package_slug(path.name)
    if slug is None:
        parser.error("choose a directory name that can be used as a Python package, e.g. orders-api")
    servers = dict(args.mcp)
    if len(servers) != len(args.mcp):
        parser.error("each MCP server must have a unique name")
    if path.exists() or path.is_symlink():
        parser.error("destination already exists; choose a new directory")
    try:
        agents = select_agents(args.agent)
    except (EOFError, KeyboardInterrupt):
        print("\nigarape: cancelled", file=sys.stderr)
        return 1
    answers = {
        "project_name": args.name if args.name is not None else path.name,
        "project_slug": slug,
        "use_postgres": args.postgres,
        "use_redis": args.redis,
        "event_broker": args.broker,
        "mcp_servers": servers,
        "architecture_owners": list(dict.fromkeys(args.owner)),
        "agents": agents,
    }
    for key, value in (
        ("description", args.description),
        ("author_name", args.author),
        ("python_version", args.python),
    ):
        if value is not None:
            answers[key] = value

    source = str(args.template.expanduser().resolve()) if args.template else TEMPLATE
    revision = args.ref or ("HEAD" if args.template else "main")
    try:
        if path.exists() or path.is_symlink():
            parser.error("destination already exists; choose a new directory")
        path.parent.mkdir(parents=True, exist_ok=True)
        profile = ", ".join(services(answers)) or "in memory"
        print(
            f"igarape: creating {path.name} ({profile}; agents: {', '.join(answers['agents'])})",
            file=sys.stderr,
        )
        with tempfile.TemporaryDirectory(dir=path.parent) as temp:
            project = Path(temp) / "project"
            with warnings.catch_warnings():
                # Copier warns about uncommitted changes in a local template checkout; --verbose shows it.
                if not args.verbose:
                    warnings.simplefilter("ignore")
                step(
                    f"Rendering the template from {source if args.template else 'GitHub'}",
                    lambda: run_copy(
                        source,
                        project,
                        vcs_ref=revision,
                        data=answers,
                        defaults=True,
                        unsafe=False,
                        quiet=not args.verbose,
                    ),
                )
            uv = [sys.executable, "-P", "-m", "uv", "lock"]
            step("Locking dependencies (uv lock)", lambda: run_tool(uv, project, args.verbose))
            subprocess.run(["git", "init", "-q", "-b", "main"], cwd=project, check=True)
            commit = step("Initial Git commit", lambda: initial_commit(project))
            project.rename(path)
    except (CopierError, OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"igarape: {exc}", file=sys.stderr)
        return 1

    if commit.returncode:
        print(
            f"igarape: initial commit skipped (git exited with status {commit.returncode}).", file=sys.stderr
        )
        detail = commit.stdout.rstrip() or "Git did not report any details."
        print(detail, file=sys.stderr)
        print(
            "igarape: fix the Git error, then run "
            f'`git add -A && git commit -m "{INITIAL_COMMIT}"` in the generated directory.',
            file=sys.stderr,
        )

    print(summary(path, answers, agents))
    return 0
