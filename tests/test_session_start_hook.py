# ABOUTME: Runs the session-start hook against real git clones: it says how far a clone is behind
# ABOUTME: `main` on GitHub, says nothing when it is not, and never keeps a session from starting.

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
HOOK = REPO_ROOT / ".claude" / "hooks" / "behind.sh"
SETTINGS = REPO_ROOT / ".claude" / "settings.json"

pytestmark = pytest.mark.skipif(shutil.which("sh") is None, reason="no sh on this machine")

# Neither the git settings of the machine nor those of a git command that runs the suite.
ENVIRONMENT = {
    **{name: value for name, value in os.environ.items() if not name.startswith("GIT_")},
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_AUTHOR_NAME": "Emberkin",
    "GIT_AUTHOR_EMAIL": "emberkin@example.com",
    "GIT_COMMITTER_NAME": "Emberkin",
    "GIT_COMMITTER_EMAIL": "emberkin@example.com",
}


def run(command: list[str], folder: Path, **variables: str) -> str:
    done = subprocess.run(
        command, cwd=folder, env={**ENVIRONMENT, **variables},
        capture_output=True, text=True, encoding="utf-8",
    )
    assert done.returncode == 0, done.stderr
    assert done.stderr == ""
    return done.stdout.strip()


def git(folder: Path, *arguments: str) -> str:
    return run(["git", *arguments], folder)


def hook(folder: Path) -> str:
    return run(["sh", HOOK.as_posix()], folder)


class Clones:
    """A repository on `GitHub`, a clone of it, and a colleague's clone that pushes to it."""

    def __init__(self, folder: Path) -> None:
        self.github = folder / "github.git"
        self.colleague = folder / "colleague"
        self.mine = folder / "mine"
        git(folder, "init", "--quiet", "--bare", "--initial-branch=main", "github.git")
        git(folder, "init", "--quiet", "--initial-branch=main", "colleague")
        git(self.colleague, "remote", "add", "origin", self.github.as_posix())
        self.colleague_pushes("Start")
        git(folder, "clone", "--quiet", "github.git", "mine")

    def colleague_pushes(self, subject: str) -> None:
        git(self.colleague, "commit", "--quiet", "--allow-empty", "-m", subject)
        git(self.colleague, "push", "--quiet", "origin", "main")


@pytest.fixture
def clones(tmp_path: Path) -> Clones:
    return Clones(tmp_path)


def test_a_clone_up_to_date_is_told_nothing(clones: Clones) -> None:
    assert hook(clones.mine) == ""


def test_a_clone_behind_is_told_what_it_misses_and_how_to_update(clones: Clones) -> None:
    clones.colleague_pushes("Add a view")
    said = hook(clones.mine)
    assert "1 commit(s) behind origin/main" in said
    assert "Add a view (Emberkin)" in said
    assert "git pull --ff-only" in said
    assert "uv sync" in said


def test_a_clone_behind_is_left_as_it_was(clones: Clones) -> None:
    before = git(clones.mine, "rev-parse", "HEAD")
    clones.colleague_pushes("Add a view")
    hook(clones.mine)
    assert git(clones.mine, "rev-parse", "HEAD") == before
    assert git(clones.mine, "status", "--porcelain") == ""


def test_another_branch_is_told_it_is_behind_and_offered_no_pull(clones: Clones) -> None:
    git(clones.mine, "switch", "--quiet", "-c", "a-branch")
    clones.colleague_pushes("Add a view")
    said = hook(clones.mine)
    assert "a-branch" in said
    assert "1 commit(s) behind origin/main" in said
    assert "git pull" not in said


def test_a_commit_checked_out_with_no_branch_is_offered_no_pull(clones: Clones) -> None:
    git(clones.mine, "switch", "--quiet", "--detach")
    clones.colleague_pushes("Add a view")
    said = hook(clones.mine)
    assert "1 commit(s) behind origin/main" in said
    assert "git pull" not in said


def test_only_the_latest_commits_are_named(clones: Clones) -> None:
    for number in range(1, 8):
        clones.colleague_pushes(f"Change {number}")
    said = hook(clones.mine)
    assert "7 commit(s) behind origin/main" in said
    assert [n for n in range(1, 8) if f"Change {n} " in said] == [3, 4, 5, 6, 7]


def test_github_out_of_reach_is_said_rather_than_passed_over(clones: Clones) -> None:
    clones.github.rename(clones.github.with_name("elsewhere.git"))
    assert "GitHub did not answer" in hook(clones.mine)


def test_a_folder_that_is_no_repository_is_told_nothing(tmp_path: Path) -> None:
    assert hook(tmp_path) == ""


def test_the_settings_run_it_when_a_session_starts_or_resumes(clones: Clones) -> None:
    clones.colleague_pushes("Add a view")
    (entry,) = json.loads(SETTINGS.read_text(encoding="utf-8"))["hooks"]["SessionStart"]
    assert entry["matcher"] == "startup|resume"
    (command,) = entry["hooks"]
    said = run(["sh", "-c", command["command"]], clones.mine, CLAUDE_PROJECT_DIR=str(REPO_ROOT))
    assert "Add a view" in said


def test_git_keeps_its_line_endings_unix_on_windows() -> None:
    # sh reads a carriage return as part of the command, and Git for Windows adds them by default.
    path = HOOK.relative_to(REPO_ROOT).as_posix()
    assert git(REPO_ROOT, "check-attr", "eol", path) == f"{path}: eol: lf"
    assert b"\r" not in HOOK.read_bytes()
