#!/usr/bin/env python3
"""Plant mistakes in code, one at a time, and report which ones the tests miss.

The input is a JSON list of {"name", "file", "old", "new"}, where "old" occurs
exactly once in "file" and "file" is relative to --repo. Each entry can have its
own "test" command.

Exit code: 0 if the tests caught every mistake, 1 if one survived or could not be
judged, 2 if the input is wrong or the tests fail before any mistake is planted.
"""

import argparse
import json
import os
import signal
import subprocess
import sys
from pathlib import Path

FIELDS = ("name", "file", "old", "new")


def stop(process: subprocess.Popen[str]) -> None:
    """Stop the shell and the tests that it started."""
    if os.name == "nt":
        kill = ["taskkill", "/F", "/T", "/PID", str(process.pid)]
        subprocess.run(kill, capture_output=True, check=False)
    else:
        os.killpg(process.pid, signal.SIGKILL)


def run(command: str, repo: Path, timeout: float) -> tuple[int | None, str]:
    """Return the exit code, or None after a timeout, and the output."""
    process = subprocess.Popen(
        command,
        shell=True,
        cwd=repo,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        errors="replace",
        start_new_session=True,
    )
    try:
        output, _ = process.communicate(timeout=timeout)
        return process.returncode, output
    except subprocess.TimeoutExpired:
        stop(process)
        return None, process.communicate()[0]
    except BaseException:
        stop(process)
        process.wait()
        raise


def write(target: Path, data: bytes) -> None:
    """Write a file, and give it a later whole second than it had.

    Python and other tools that cache compiled code compare the time and the
    size, so a quick write of the same size could leave a mistake in the cache.
    """
    later = int(target.stat().st_mtime) + 1
    target.write_bytes(data)
    if target.stat().st_mtime < later:
        os.utime(target, (later, later))


def tail(output: str, lines: int) -> str:
    kept = [line for line in output.splitlines() if line.strip()][-lines:]
    return "\n".join(f"    {line[:200]}" for line in kept)


def load(path: Path, repo: Path) -> list[dict[str, str]]:
    mistakes = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(mistakes, list) or not mistakes:
        raise ValueError("expected a JSON list with at least one mistake")
    for index, mistake in enumerate(mistakes):
        if not isinstance(mistake, dict) or not all(
            isinstance(mistake.get(field), str) for field in FIELDS
        ):
            raise ValueError(f"mistake {index}: expected text in {', '.join(FIELDS)}")
        name = mistake["name"]
        target = (repo / mistake["file"]).resolve()
        if not target.is_relative_to(repo) or not target.is_file():
            raise ValueError(f"{name}: no such file in the repository")
        count = target.read_bytes().count(mistake["old"].encode())
        if count != 1:
            raise ValueError(f"{name}: 'old' occurs {count} times, expected 1")
        if mistake["old"] == mistake["new"]:
            raise ValueError(f"{name}: 'old' and 'new' are the same")
    return mistakes


def plant(mistake: dict[str, str], repo: Path, test: str, timeout: float):
    target = (repo / mistake["file"]).resolve()
    original = target.read_bytes()
    try:
        write(
            target,
            original.replace(mistake["old"].encode(), mistake["new"].encode()),
        )
        return run(test, repo, timeout)
    finally:
        write(target, original)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("mistakes", type=Path, help="JSON file with the mistakes")
    parser.add_argument("--test", required=True, help="command that runs the tests")
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--timeout", type=float, default=600, help="seconds per run")
    parser.add_argument("--lines", type=int, default=6, help="output lines to show")
    args = parser.parse_args(argv)
    # Without this, a terminated run would leave the mistake in the file.
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))

    repo = args.repo.resolve()
    try:
        mistakes = load(args.mistakes, repo)
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    for test in dict.fromkeys(m.get("test", args.test) for m in mistakes):
        code, output = run(test, repo, args.timeout)
        if code != 0:
            print(
                f"error: `{test}` fails without a mistake, so it proves nothing\n"
                f"{tail(output, args.lines)}",
                file=sys.stderr,
            )
            return 2

    caught = 0
    for mistake in mistakes:
        test = mistake.get("test", args.test)
        code, output = plant(mistake, repo, test, args.timeout)
        verdict = {0: "SURVIVED", None: "TIMEOUT"}.get(code, "caught")
        caught += verdict == "caught"
        print(f"{verdict}  {mistake['name']}", flush=True)
        if verdict != "SURVIVED":
            print(tail(output, args.lines), flush=True)
    print(f"{caught}/{len(mistakes)} caught. Read each failure above: a mistake that")
    print("only breaks the build or the start says nothing about the tests.")
    return 0 if caught == len(mistakes) else 1


if __name__ == "__main__":
    sys.exit(main())
