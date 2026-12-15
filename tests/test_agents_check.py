"""`make agents-check` (scripts/agents_check.py) in generated projects: consistent, and loud when not."""

import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from copier import run_copy

ROOT = Path(__file__).parents[1]
ALL = ["claude", "codex", "copilot", "opencode"]
ROLE_FILES = {
    "claude": ".claude/agents/architect.md",
    "codex": ".codex/agents/architect.toml",
    "copilot": ".github/agents/architect.agent.md",
    "opencode": ".opencode/agents/architect.md",
}


def render(destination: Path, agents: list[str]) -> Path:
    run_copy(
        str(ROOT),
        destination,
        data={"project_name": "Acme Orders", "agents": agents},
        defaults=True,
        unsafe=False,
        vcs_ref="HEAD",
        quiet=True,
    )
    return destination


def run(project: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "scripts/agents_check.py"],
        cwd=project,
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.fixture(scope="module")
def all_agents(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return render(tmp_path_factory.mktemp("all") / "svc", ALL)


@pytest.fixture
def project(all_agents: Path, tmp_path: Path) -> Path:
    """A throwaway copy of the all-agents project, so a test can tamper with it."""
    return shutil.copytree(all_agents, tmp_path / "svc", symlinks=True)


@pytest.mark.parametrize("agents", [[a] for a in ALL] + [ALL])
def test_generated_projects_pass(tmp_path: Path, agents: list[str]) -> None:
    result = run(render(tmp_path / "svc", agents))
    assert result.returncode == 0, result.stderr
    assert "warning" not in result.stderr


def test_makefile_runs_it_inside_make_check(all_agents: Path) -> None:
    makefile = (all_agents / "Makefile").read_text()
    assert "\nagents-check: " in makefile
    assert "arch agents-check audit test" in makefile
    assert "make agents-check" in (all_agents / "AGENTS.md").read_text()


def test_fails_when_a_role_is_missing(project: Path) -> None:
    (project / ROLE_FILES["codex"]).unlink()
    result = run(project)
    assert result.returncode == 1
    assert ".codex/agents: role architect is missing" in result.stderr


def add_role(project: Path, agents: list[str]) -> None:
    for agent in agents:
        source = project / ROLE_FILES[agent]
        source.with_name(source.name.replace("architect", "extra")).write_text(source.read_text())


def test_allows_an_extra_role_defined_for_every_agent(project: Path) -> None:
    add_role(project, ALL)
    assert run(project).returncode == 0


def test_fails_when_an_extra_role_is_not_defined_for_every_agent(project: Path) -> None:
    add_role(project, ["opencode"])
    assert ".claude/agents: role extra is missing" in run(project).stderr


@pytest.mark.parametrize("agent", ALL)
def test_names_the_edited_file_when_one_agents_instructions_drift(project: Path, agent: str) -> None:
    path = project / ROLE_FILES[agent]
    path.write_text(path.read_text().replace("Do not write production code.", "Write production code."))
    result = run(project)
    assert result.returncode == 1
    assert result.stderr.count(" differs from ") == 1
    assert f"{ROLE_FILES[agent]} differs from " in result.stderr
    assert "Write production code" in result.stderr


def test_fails_on_an_unreadable_role_file(project: Path) -> None:
    (project / ROLE_FILES["codex"]).write_text("name = 'architect'\n")
    assert ".codex/agents/architect.toml: cannot read the instructions" in run(project).stderr


def test_lists_every_problem_at_once(project: Path) -> None:
    (project / ROLE_FILES["codex"]).unlink()
    (project / ".claude/skills/plan").unlink()
    (project / ".claude/skills/review").unlink()
    (project / ".claude/skills/review").mkdir()
    stderr = run(project).stderr
    assert ".codex/agents: role architect is missing" in stderr
    assert ".claude/skills/plan is missing or not a symlink" in stderr
    assert ".claude/skills/review is missing or not a symlink" in stderr
    assert "3 problem(s)" in stderr


def test_fails_when_a_skill_has_no_link(project: Path) -> None:
    skill = project / ".agents/skills/extra"
    skill.mkdir()
    (skill / "SKILL.md").write_text("---\nname: extra\n---\n")
    assert ".claude/skills/extra is missing" in run(project).stderr


def test_fails_when_a_skill_link_points_elsewhere(project: Path) -> None:
    link = project / ".claude/skills/ship"
    link.unlink()
    link.symlink_to("../../.agents/skills/plan")
    assert ".claude/skills/ship points to ../../.agents/skills/plan" in run(project).stderr


def test_shows_where_the_text_differs_when_one_is_a_prefix_of_the_other(project: Path) -> None:
    path = project / ROLE_FILES["opencode"]
    path.write_text(path.read_text().rstrip("\n") + "\nAPPENDED-AT-THE-END\n")
    line = next(x for x in run(project).stderr.splitlines() if " differs from " in x)
    ours, theirs = line.split(" vs ")
    assert "APPENDED-AT-THE-END" in ours
    assert "APPENDED-AT-THE-END" not in theirs
    assert "production code." in theirs


def test_ignores_dotfiles_and_plain_files_among_skills(project: Path) -> None:
    (project / ".agents/skills/.DS_Store").write_text("x")
    (project / ".agents/skills/NOTES.txt").write_text("x")
    (project / ".claude/skills/.DS_Store").write_text("x")
    assert run(project).returncode == 0


def test_an_unreadable_role_is_not_also_reported_missing(project: Path) -> None:
    (project / ROLE_FILES["codex"]).write_text("name = 'architect'\n")
    stderr = run(project).stderr
    assert "cannot read the instructions" in stderr
    assert "is missing" not in stderr
    assert "1 problem(s)" in stderr


@pytest.mark.parametrize("stray", [".codex/agents", ".github/agents", ".opencode/agents"])
def test_warns_about_folders_of_agents_that_are_not_configured(tmp_path: Path, stray: str) -> None:
    project = render(tmp_path / "svc", ["claude"])
    (project / stray).mkdir(parents=True)

    result = run(project)

    # A warning, not a failure, and it names no agent: only the folder that is there.
    assert result.returncode == 0, result.stderr
    assert f"agents-check: warning: {stray} is not used by the agents configured" in result.stderr
    assert "uvx igarape update --agent" in result.stderr


def test_no_warning_for_the_configured_agents(all_agents: Path) -> None:
    assert "warning" not in run(all_agents).stderr
