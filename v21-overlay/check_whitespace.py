#!/usr/bin/env python3
"""Run git diff --check while tolerating only legacy blank-at-EOF diagnostics."""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
if not root.is_dir():
    raise SystemExit(f"Whitespace-check path does not exist: {root}")

result = subprocess.run(
    ["git", "-C", str(root), "diff", "--check", "--no-color", "--no-ext-diff"],
    capture_output=True,
    text=True,
)
output = (result.stdout + result.stderr).splitlines()
filtered: list[str] = []
eof_diagnostics = 0
skip_added_line = False

for line in output:
    if ": new blank line at EOF." in line:
        eof_diagnostics += 1
        skip_added_line = True
        continue
    if skip_added_line and line.startswith("+"):
        skip_added_line = False
        continue
    skip_added_line = False
    # Git emits both "1 line adds" and "4 lines add".
    if re.fullmatch(r"warning: \\d+ lines? adds? whitespace errors\\.", line.strip()):
        continue
    filtered.append(line)

if filtered:
    print("\\n".join(filtered), file=sys.stderr)
    raise SystemExit(result.returncode or 1)

if result.returncode != 0 and eof_diagnostics == 0:
    print(
        f"git diff --check failed for {root} with exit code {result.returncode}; "
        f"raw stdout={result.stdout!r}; raw stderr={result.stderr!r}",
        file=sys.stderr,
    )
    raise SystemExit(result.returncode or 1)

print(
    f"Whitespace check passed for {root}; "
    f"ignored {eof_diagnostics} legacy blank-at-EOF diagnostic(s)."
)
