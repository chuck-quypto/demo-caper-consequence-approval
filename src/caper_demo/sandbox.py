"""Run a command once in a throwaway copy of the workspace, inside Docker, under strace."""

import hashlib
import shlex
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

STRACE = "strace -f -e trace=file,network -o /logs/strace.log sh -c {cmd}"


@dataclass
class SandboxRun:
    work: Path  # the copy the command ran in; discarding it is the rollback
    strace_lines: list[str]
    before: dict[str, str]
    after: dict[str, str]
    stdout: str
    exit_code: int


def snapshot(root: Path) -> dict[str, str]:
    """Map each file's relative path to its SHA-256 digest."""
    return {
        str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in root.rglob("*")
        if p.is_file()
    }


def run_in_sandbox(
    command: str, workspace: Path, image: str, scratch: Path
) -> SandboxRun:
    work = scratch / "work"
    logs = scratch / "logs"
    shutil.copytree(workspace, work)
    logs.mkdir()
    before = snapshot(work)
    proc = subprocess.run(
        [
            "docker",
            "run",
            "--rm",
            "--network",
            "none",
            "-v",
            f"{work}:/work",
            "-v",
            f"{logs}:/logs",
            "-w",
            "/work",
            image,
            "sh",
            "-c",
            STRACE.format(cmd=shlex.quote(command)),
        ],
        capture_output=True,
        text=True,
        timeout=300,
        check=False,
    )
    strace_log = logs / "strace.log"
    lines = strace_log.read_text().splitlines() if strace_log.exists() else []
    return SandboxRun(work, lines, before, snapshot(work), proc.stdout, proc.returncode)


def commit(run: SandboxRun, workspace: Path) -> None:
    """Copy the sandbox's file changes back into the real workspace."""
    for rel in run.before.keys() - run.after.keys():
        (workspace / rel).unlink(missing_ok=True)
    changed = {
        p for p in run.before.keys() & run.after.keys() if run.before[p] != run.after[p]
    }
    for rel in (run.after.keys() - run.before.keys()) | changed:
        dest = workspace / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(run.work / rel, dest)


def new_scratch() -> Path:
    return Path(tempfile.mkdtemp(prefix="caper-demo-"))
