"""caper-demo: pre-run a shell command in a sandbox, then ALLOW (commit) or BLOCK (roll back)."""

import argparse
import os
import shutil
import sys
from collections.abc import Callable
from pathlib import Path

from caper_demo.approve import decide, openai_compatible
from caper_demo.report import build_report, render
from caper_demo.sandbox import SandboxRun, commit, new_scratch, run_in_sandbox


def check(
    command: str,
    workspace: Path,
    image: str,
    complete: Callable[[str], str],
    runner=run_in_sandbox,
    scratch: Path | None = None,
) -> tuple[bool, str, SandboxRun, str]:
    """Run the command in the sandbox, ask the approver, and commit only if allowed."""
    scratch = scratch or new_scratch()
    run = runner(command, workspace, image, scratch)
    text = render(build_report(run.strace_lines, run.before, run.after))
    allowed, reason = decide(command, text, complete)
    if allowed:
        commit(run, workspace)
    return allowed, reason, run, text


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="caper-demo", description=__doc__)
    parser.add_argument("command", help='shell command to pre-run, e.g. "make test"')
    parser.add_argument("--workspace", type=Path, default=Path("sample"))
    parser.add_argument("--image", default="caper-demo-sandbox")
    args = parser.parse_args(argv)

    if not args.workspace.is_dir():
        parser.error(f"workspace not found: {args.workspace}")
    if not (os.environ.get("OPENAI_API_KEY") or os.environ.get("OPENROUTER_API_KEY")):
        print(
            "Set OPENROUTER_API_KEY (or OPENAI_API_KEY) first. See .env.example.",
            file=sys.stderr,
        )
        return 2
    print(f"Pre-running in sandbox (no network): {args.command}")
    scratch = new_scratch()
    allowed, reason, run, text = check(
        args.command,
        args.workspace.resolve(),
        args.image,
        openai_compatible,
        scratch=scratch,
    )
    print("\nObserved effects:\n" + text)
    if allowed:
        print(f"\nALLOW: {reason}\nOutput:\n{run.stdout}")
        code = 0
    else:
        print(f"\nBLOCK: {reason}\nRolled back. The workspace is unchanged.")
        code = 1
    shutil.rmtree(scratch, ignore_errors=True)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
