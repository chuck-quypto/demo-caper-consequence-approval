from pathlib import Path

from caper_demo.cli import check
from caper_demo.sandbox import SandboxRun, snapshot


def fake_runner(delete_file: str | None, add_file: str | None):
    """Stands in for Docker: makes the same edits in the scratch copy that the command would."""

    def run(command, workspace: Path, image, scratch: Path) -> SandboxRun:
        work = scratch / "work"
        work.mkdir(parents=True)
        for src in workspace.rglob("*"):
            if src.is_file():
                (work / src.relative_to(workspace)).parent.mkdir(
                    parents=True, exist_ok=True
                )
                (work / src.relative_to(workspace)).write_bytes(src.read_bytes())
        before = snapshot(work)
        lines = []
        if delete_file:
            (work / delete_file).unlink()
            lines.append(f'unlinkat(AT_FDCWD, "/work/{delete_file}", 0) = 0')
        if add_file:
            (work / add_file).write_text("new")
        return SandboxRun(work, lines, before, snapshot(work), "tests ok\n", 0)

    return run


def make_workspace(tmp_path: Path) -> Path:
    ws = tmp_path / "ws"
    (ws / "notes").mkdir(parents=True)
    (ws / "notes" / "old.txt").write_text("scratch")
    return ws


def test_blocked_command_leaves_workspace_untouched(tmp_path):
    ws = make_workspace(tmp_path)
    allowed, reason, _, _ = check(
        "make test",
        ws,
        "img",
        lambda p: "BLOCK: deletes notes/old.txt",
        runner=fake_runner("notes/old.txt", None),
        scratch=tmp_path / "s1",
    )
    assert allowed is False
    assert "deletes" in reason
    assert (ws / "notes" / "old.txt").exists()


def test_allowed_command_is_committed_to_workspace(tmp_path):
    ws = make_workspace(tmp_path)
    allowed, _, _, _ = check(
        "make test",
        ws,
        "img",
        lambda p: "ALLOW: only writes a new file",
        runner=fake_runner(None, "result.txt"),
        scratch=tmp_path / "s2",
    )
    assert allowed is True
    assert (ws / "result.txt").read_text() == "new"
