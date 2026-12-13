#!/usr/bin/env python3
"""Repair only Git-identified whitespace defects, then verify the diff strictly."""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
if not root.is_dir():
    raise SystemExit(f"Whitespace-check path does not exist: {root}")

command = ["git", "-C", str(root), "diff", "--check", "--no-color", "--no-ext-diff"]
first = subprocess.run(command, capture_output=True, text=True)
diagnostics = (first.stdout + first.stderr).splitlines()

# Repair only the exact changed lines Git identifies. Do not reformat whole files.
repairs: dict[Path, dict[str, set[int]]] = {}
unrecognized: list[str] = []
pattern = re.compile(r"^(.*?):(\d+): (trailing whitespace|new blank line at EOF)\.$")

for line in diagnostics:
    match = pattern.match(line)
    if match:
        relative = Path(match.group(1))
        line_number = int(match.group(2))
        kind = match.group(3)
        entry = repairs.setdefault(relative, {"trailing": set(), "eof": set()})
        entry["trailing" if kind == "trailing whitespace" else "eof"].add(line_number)
    elif re.fullmatch(r"warning: \d+ lines? adds? whitespace errors\.", line.strip()):
        continue
    elif line.strip():
        unrecognized.append(line)

if unrecognized:
    print("Unrecognized git diff --check diagnostics:", file=sys.stderr)
    print("\n".join(unrecognized), file=sys.stderr)
    raise SystemExit(first.returncode or 1)

for relative, kinds in repairs.items():
    target = root / relative
    if not target.is_file():
        raise SystemExit(f"Whitespace diagnostic references missing file: {target}")
    try:
        lines = target.read_text(encoding="utf-8").splitlines()
    except UnicodeDecodeError:
        raise SystemExit(f"Refusing to modify non-UTF-8 file: {target}")

    for line_number in kinds["trailing"]:
        index = line_number - 1
        if index < 0 or index >= len(lines):
            raise SystemExit(f"Invalid whitespace diagnostic line {line_number} in {target}")
        lines[index] = lines[index].rstrip(" \t")

    if kinds["eof"]:
        while lines and not lines[-1].strip():
            lines.pop()

    target.write_text("\n".join(lines).rstrip("\n") + "\n", encoding="utf-8")
    print(
        f"Normalized {target}: "
        f"{len(kinds['trailing'])} trailing-whitespace line(s), "
        f"{len(kinds['eof'])} blank-at-EOF diagnostic(s)."
    )

final = subprocess.run(command, capture_output=True, text=True)
if final.returncode != 0:
    output = (final.stdout + final.stderr).strip()
    print(
        f"Whitespace validation still fails for {root} "
        f"(exit {final.returncode}):\n{output}",
        file=sys.stderr,
    )
    raise SystemExit(final.returncode)

print(f"Strict whitespace validation passed for {root}.")
