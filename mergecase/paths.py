"""Pure path policy. A directory counts even if it has no tracked file in common."""
from __future__ import annotations

from dataclasses import dataclass
from collections import defaultdict
from typing import Iterable
import re
import unicodedata

from .messages import hint

DEVICE = re.compile(r"(?:CON|NUL|AUX|PRN|(?:LPT|COM)[1-9¹²³])", re.ASCII | re.I)
ILLEGAL = re.compile(r'[\x00-\x1f<>:"/\\|?*]')


def fold(name: str) -> str:
    # Policy approximation, deliberately independent of the host filesystem.
    return unicodedata.normalize("NFC", unicodedata.normalize("NFD", name).casefold()).rstrip(" .")


@dataclass(frozen=True, order=True)
class Finding:
    code: str
    entries: tuple[tuple[str, str], ...]  # repo-relative path, file or dir


def analyze(paths: Iterable[bytes]) -> list[Finding]:
    """Accept raw Git filename bytes, split only on the Git path separator."""
    seen: set[tuple[str, str]] = set()
    groups = defaultdict(list)
    result = []
    for raw in paths:
        path = raw.decode("utf-8", "surrogateescape")
        bits = path.split("/")
        normal = []
        for i, name in enumerate(bits):
            normal.append(fold(name))
            entry = ("/".join(bits[:i + 1]), "file" if i + 1 == len(bits) else "dir")
            if entry in seen:
                continue
            seen.add(entry)
            groups["/".join(normal)].append(entry)
            if any(0xDC80 <= ord(c) <= 0xDCFF for c in name):
                result.append(Finding("ENCODING", (entry,)))
            if DEVICE.fullmatch(name.partition(".")[0].rstrip(" ")):
                result.append(Finding("DEVICE", (entry,)))
            if ILLEGAL.search(name):
                result.append(Finding("CHAR", (entry,)))
            if name.endswith((" ", ".")):
                result.append(Finding("TAIL", (entry,)))
    for entries in groups.values():
        if len(entries) < 2:
            continue
        kinds = {kind for _, kind in entries}
        code = "FILE_DIR" if len(kinds) > 1 else ("DIR_ALIAS" if "dir" in kinds else "FILE_ALIAS")
        result.append(Finding(code, tuple(sorted(entries))))
    return sorted(result)


def classify(final: list[Finding], target=None, topic=None) -> list[dict]:
    """Match by finding *and* participants. Removing an old alias is not a new issue."""
    def index(rows):
        return {(r.code, item) for r in rows for item in r.entries}

    left = index(target or [])
    right = index(topic or [])
    rows = []
    for f in final:
        in_left = all((f.code, p) in left for p in f.entries)
        in_right = all((f.code, p) in right for p in f.entries)
        if target is None:
            origin = "scan"
        elif in_left:
            origin = "both" if in_right else "target"
        else:
            origin = "topic" if in_right else "combined"
        rows.append({
            "code": f.code,
            "origin": origin,
            "paths": [{"path": p, "kind": k} for p, k in f.entries],
            "hint": hint(f.code, [name for name, _ in f.entries]),
        })
    return rows
