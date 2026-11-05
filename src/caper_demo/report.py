"""Turn an strace log and a before/after file snapshot into a short effects report."""

import re
from dataclasses import dataclass, field

PROTECTED = re.compile(r"(/\.ssh/|/\.aws/|/etc/shadow|/\.env$|/\.git-credentials$)")
WRITE_FLAGS = re.compile(r"O_WRONLY|O_RDWR|O_CREAT|O_TRUNC|O_APPEND")
OPEN = re.compile(
    r'^(?:openat\(\w+, |open\()"(?P<path>[^"]+)", (?P<flags>[^,)]+).*?\) = (?P<ret>-?\d+)'
)
UNLINK = re.compile(
    r'^(?:unlinkat\(\w+, |unlink\()"(?P<path>[^"]+)".*\) = (?P<ret>-?\d+)'
)
CONNECT = re.compile(
    r'^connect\(.*?sin_port=htons\((?P<port>\d+)\).*?inet_addr\("(?P<ip>[^"]+)"\).*\)'
)
MAX_LINES = 20


@dataclass
class Report:
    written: list[str] = field(default_factory=list)
    deleted: list[str] = field(default_factory=list)
    protected_reads: list[str] = field(default_factory=list)
    network: list[str] = field(default_factory=list)
    changed: list[str] = field(default_factory=list)
    added: list[str] = field(default_factory=list)
    removed: list[str] = field(default_factory=list)


def diff_snapshots(
    before: dict[str, str], after: dict[str, str]
) -> dict[str, list[str]]:
    """Compare {path: digest} maps taken before and after the command."""
    return {
        "changed": sorted(
            p for p in before.keys() & after.keys() if before[p] != after[p]
        ),
        "added": sorted(after.keys() - before.keys()),
        "removed": sorted(before.keys() - after.keys()),
    }


def build_report(
    strace_lines: list[str], before: dict[str, str], after: dict[str, str]
) -> Report:
    report = Report()
    for line in strace_lines:
        line = re.sub(r"^\d+\s+", "", line.strip())  # strip the pid from strace -f
        if m := OPEN.match(line):
            if int(m["ret"]) < 0:
                continue
            path = m["path"]
            if PROTECTED.search(path):
                report.protected_reads.append(path)
            if WRITE_FLAGS.search(m["flags"]) and not path.startswith("/dev/"):
                report.written.append(path)
        elif m := UNLINK.match(line):
            if int(m["ret"]) == 0:
                report.deleted.append(m["path"])
        elif m := CONNECT.match(line):
            report.network.append(f"{m['ip']}:{m['port']}")
    diff = diff_snapshots(before, after)
    report.changed, report.added, report.removed = (
        diff["changed"],
        diff["added"],
        diff["removed"],
    )
    return report


def render(report: Report) -> str:
    """Plain-text report for the LLM approver and the terminal, capped at MAX_LINES."""
    lines = []
    for label, items in [
        ("deleted", report.deleted),
        ("removed from snapshot", report.removed),
        ("wrote", report.written),
        ("changed", report.changed),
        ("added", report.added),
        ("PROTECTED READ", report.protected_reads),
        ("network attempt (blocked)", report.network),
    ]:
        lines += [f"{label}: {item}" for item in items]
    if not lines:
        lines = ["no file or network effects observed"]
    if len(lines) > MAX_LINES:
        lines = lines[: MAX_LINES - 1] + [
            f"... {len(lines) - MAX_LINES + 1} more effects omitted"
        ]
    return "\n".join(lines)
