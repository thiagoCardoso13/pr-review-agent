"""Parse unified diffs and know which new-file lines a review comment may point at."""

import re
from dataclasses import dataclass, field

HUNK = re.compile(r"^@@ -\d+(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


@dataclass
class FileDiff:
    path: str
    # (new line number or None for removed lines, marker, text)
    lines: list[tuple[int | None, str, str]] = field(default_factory=list)

    @property
    def added(self) -> set[int]:
        return {n for n, mark, _ in self.lines if mark == "+"}

    @property
    def commentable(self) -> set[int]:
        return {n for n, _, _ in self.lines if n is not None}


def parse(text: str) -> list[FileDiff]:
    files: list[FileDiff] = []
    current: FileDiff | None = None
    old_left = new_left = number = 0
    for line in text.splitlines():
        if old_left > 0 or new_left > 0:
            mark, body = line[:1] or " ", line[1:]
            if mark == "\\":
                continue
            if mark == "-":
                current.lines.append((None, "-", body))
                old_left -= 1
                continue
            current.lines.append((number, mark, body))
            number += 1
            new_left -= 1
            if mark == " ":
                old_left -= 1
            continue
        if line.startswith("+++ "):
            path = line[4:].split("\t")[0]
            if path == "/dev/null":
                current = None
                continue
            current = FileDiff(path.removeprefix("b/"))
            files.append(current)
        elif current and (match := HUNK.match(line)):
            old_left = int(match[1] if match[1] is not None else 1)
            number = int(match[2])
            new_left = int(match[3] if match[3] is not None else 1)
    return files


def render(files: list[FileDiff]) -> str:
    """Diff with explicit new-file line numbers, so the model does not have to count."""
    out = []
    for f in files:
        out.append(f"=== {f.path}")
        for number, mark, body in f.lines:
            out.append(f"{'' if number is None else number:>5} {mark} {body}")
    return "\n".join(out)
