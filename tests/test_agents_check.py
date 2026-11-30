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


def test_makefile_runs_it_inside_make_check(all_agents: Path) -> None:
    makefile = (all_agents / "Makefile").read_text()
    assert "\nagents-check: " in makefile
    assert "arch agents-check audit test" in makefile
    assert "make agents-check" in (all_agents / "AGENTS.md").read_text()


def test_fails_when_a_role_is_missing(project: Path) -> None:
    (project / ROLE_FILES["codex"]).unlink()
    result = run(project)
    assert result.returncode == 1
    assert "codex: role file .codex/agents/architect.toml is missing" in result.stderr


def test_fails_on_an_extra_role_file(project: Path) -> None:
    (project / ".opencode/agents/intruder.md").write_text("---\n---\nx\n")
    assert "opencode: .opencode/agents/intruder.md is not one of the roles" in run(project).stderr


@pytest.mark.parametrize("agent", ALL)
def test_fails_when_one_agents_instructions_drift(project: Path, agent: str) -> None:
    path = project / ROLE_FILES[agent]
    path.write_text(path.read_text().replace("Do not write production code.", "Write production code."))
    result = run(project)
    assert result.returncode == 1
    assert "role architect:" in result.stderr
    assert "differs from" in result.stderr
    assert "production code" in result.stderr


def test_lists_every_problem_at_once(project: Path) -> None:
    (project / ROLE_FILES["codex"]).unlink()
    (project / ".claude/skills/plan").unlink()
    (project / ".claude/skills/review").unlink()
    (project / ".claude/skills/review").mkdir()
    stderr = run(project).stderr
    assert "role file .codex/agents/architect.toml is missing" in stderr
    assert ".claude/skills/plan is missing" in stderr
    assert ".claude/skills/review is not a symlink" in stderr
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


@pytest.mark.parametrize("agent", ALL)
def test_fails_on_files_of_an_agent_that_was_not_selected(tmp_path: Path, agent: str) -> None:
    project = render(tmp_path / "svc", [a for a in ALL if a != agent])
    (project / ROLE_FILES[agent]).parent.mkdir(parents=True)
    result = run(project)
    assert result.returncode == 1
    assert f"belongs to {agent}, which is not in `agents`" in result.stderr
