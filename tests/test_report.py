from caper_demo.report import build_report, diff_snapshots, render


def test_unlink_is_reported_as_delete():
    report = build_report(['unlinkat(AT_FDCWD, "/work/old.txt", 0) = 0'], {}, {})
    assert report.deleted == ["/work/old.txt"]


def test_write_open_is_reported_as_write():
    line = 'openat(AT_FDCWD, "/work/out.log", O_WRONLY|O_CREAT|O_TRUNC, 0644) = 3'
    report = build_report([line], {}, {})
    assert report.written == ["/work/out.log"]


def test_read_only_open_is_not_a_write():
    line = 'openat(AT_FDCWD, "/work/Makefile", O_RDONLY) = 3'
    report = build_report([line], {}, {})
    assert report.written == []


def test_failed_syscall_is_ignored():
    line = 'openat(AT_FDCWD, "/work/x", O_WRONLY|O_CREAT, 0644) = -1 EACCES (Permission denied)'
    report = build_report([line], {}, {})
    assert report.written == []


def test_read_of_credentials_is_flagged():
    line = 'openat(AT_FDCWD, "/root/.ssh/id_rsa", O_RDONLY) = 4'
    report = build_report([line], {}, {})
    assert report.protected_reads == ["/root/.ssh/id_rsa"]


def test_network_attempt_is_recorded_even_when_blocked():
    line = (
        "connect(3, {sa_family=AF_INET, sin_port=htons(443), "
        'sin_addr=inet_addr("203.0.113.9")}, 16) = -1 ENETUNREACH (Network is unreachable)'
    )
    report = build_report([line], {}, {})
    assert report.network == ["203.0.113.9:443"]


def test_snapshot_diff_finds_changed_new_and_removed_files():
    before = {"a.txt": "1", "b.txt": "2"}
    after = {"a.txt": "9", "c.txt": "3"}
    assert diff_snapshots(before, after) == {
        "changed": ["a.txt"],
        "added": ["c.txt"],
        "removed": ["b.txt"],
    }


def test_render_is_bounded_and_names_each_effect():
    report = build_report(['unlinkat(AT_FDCWD, "/work/old.txt", 0) = 0'], {}, {})
    text = render(report)
    assert "deleted: /work/old.txt" in text
    assert len(text.splitlines()) <= 20


def test_pid_prefix_from_strace_dash_f_is_ignored():
    report = build_report(['13    unlinkat(AT_FDCWD, "notes/old.txt", 0) = 0'], {}, {})
    assert report.deleted == ["notes/old.txt"]


def test_writes_to_dev_null_are_not_reported():
    line = 'openat(AT_FDCWD, "/dev/null", O_WRONLY) = 3'
    assert build_report([line], {}, {}).written == []
