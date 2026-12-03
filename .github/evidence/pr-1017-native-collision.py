"""Record unmodified service snapshot behavior on the runner's native volume."""

import hashlib
import os
import stat
import subprocess
import sys
from pathlib import Path

from inferrsi.harness.executor import retain_service_revision

EXPECTED_HEAD = "7f94c7c371e4974a2ac10ee4f531d23db356cfdf"


def git(*args, data=None):
    return subprocess.check_output(["git", *args], input=data).strip()


def describe(path):
    data = path.read_bytes()
    mode = stat.S_IMODE(path.stat().st_mode)
    if os.name == "nt":
        assert not mode & stat.S_IWRITE, (path, oct(mode))
    else:
        assert mode == 0o444, (path, oct(mode))
    return f"{path.name}: bytes={len(data)} sha256={hashlib.sha256(data).hexdigest()} mode={mode:04o}"


def run(directory, case_sensitive):
    directory.mkdir()
    marker = directory / "CaseProbe"
    marker.touch()
    assert marker.with_name("caseprobe").exists() == (not case_sensitive), directory
    marker.unlink()
    repo = directory / "objects"
    git("init", "--quiet", str(repo))
    small, large = b"small", b"b" * (8 * 1024 * 1024 + 1)
    oids = [git("-C", str(repo), "hash-object", "-w", "--stdin", data=data) for data in (small, large)]

    print(f"volume={directory} case_sensitive={case_sensitive} native_paths=True", flush=True)
    for order, indices in (("small-first", (0, 1)), ("large-first", (1, 0))):
        names = (b"Model.bin", b"model.bin")
        tree = git("-C", str(repo), "mktree", data=b"".join(
            b"100644 blob " + oids[index] + b"\t" + name + b"\n"
            for name, index in zip(names, indices)
        ))
        revision = git(
            "-C", str(repo), "-c", "user.name=Native volume fixture",
            "-c", "user.email=fixture@example.invalid",
            "-c", "commit.gpgsign=false", "commit-tree", tree.decode(), "-m", order,
        ).decode()
        snapshot = directory / order
        expected = [(small, large)[index] for index in indices]

        if case_sensitive:
            retain_service_revision(repo, snapshot, None, revision, private_snapshot=True)
            files = [snapshot / name.decode() for name in names]
            assert sorted(path.name for path in snapshot.iterdir()) == ["Model.bin", "model.bin"]
            assert [path.read_bytes() for path in files] == expected
            result = "both files restored"
        else:
            try:
                retain_service_revision(repo, snapshot, None, revision, private_snapshot=True)
            except FileExistsError as error:
                result = f"{type(error).__name__}(errno={error.errno})"
            else:
                raise AssertionError(f"{order}: restore accepted a native path collision")
            files = list(snapshot.iterdir())
            assert len(files) == 1 and files[0].read_bytes() == expected[0], files

        print(f"PASS {order} fixture_commit={revision} result={result}", flush=True)
        for path in files:
            print(f"  {describe(path)}", flush=True)


if __name__ == "__main__":
    head = git("rev-parse", "HEAD").decode()
    assert head == EXPECTED_HEAD, head
    print(f"head={head} python={sys.version.split()[0]} {git('--version').decode()}", flush=True)
    run(Path(sys.argv[1]), case_sensitive=sys.argv[2] == "sensitive")
