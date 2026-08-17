"""canonize — the universality bridge.

ANY serializable input — text, corpus, project tree, conversation, nested
structure, bytes — is walked generically (Python's built-in type dispatch is
the universal substrate) and reduced to a flat, ordered stream of Atoms.

An Atom is (path, token, raw, declared):
    path     address of the scalar inside the source structure
    token    numeric token in the Codex algebra (1..P-1; 0 is reserved for ∞0)
    raw      the original scalar text
    declared non-empty when this atom is an explicitly DECLARED lossy step
             (truncation, repr fallback, IO failure). Declared is the
             correction layer's key: declared loss is not corruption; only
             undeclared transformation is.

The token mapping (``Converter.token_of``) is salted by the Codex, so the
canonical stream is a function of the kernel — the converter derives from the
Codex, and so does the stream the decoder sees.
"""

from __future__ import annotations

import dataclasses
import re
from pathlib import Path

_WORDS = re.compile(r"\S+")


@dataclasses.dataclass(frozen=True)
class Atom:
    path: tuple
    token: int
    raw: str
    declared: str = ""


@dataclasses.dataclass(frozen=True)
class AtomStream:
    atoms: tuple
    truncated: bool = False
    source_type: str = "object"

    def __len__(self) -> int:
        return len(self.atoms)

    def tokens(self) -> list[int]:
        return [a.token for a in self.atoms]

    def text(self) -> str:
        """Human-readable rendering of the stream (for inspection/tests)."""
        return " ".join(a.raw for a in self.atoms)


def _iter_files(root: Path):
    """Yield files under a directory tree, deterministically sorted."""
    for path in sorted(root.rglob("*"), key=lambda p: str(p)):
        if path.is_file():
            yield path


def canonize(conv, x, *, max_atoms: int = 200_000) -> AtomStream:
    """Reduce any input to a flat AtomStream. O(n); truncation is declared."""
    atoms: list[Atom] = []
    truncated = False
    source_type = type(x).__name__

    def push(path: tuple, raw: str, declared: str = "") -> None:
        nonlocal truncated
        if truncated:
            return
        if len(atoms) >= max_atoms:
            # Bounded by law (I2): the overflow is cut and DECLARED — an
            # explicit lossy step, therefore not corruption.
            atoms.append(Atom(path + ("…",), conv.zero_token, "…", declared="truncation"))
            truncated = True
            return
        atoms.append(Atom(path, conv.token_of(raw), raw, declared))

    def walk(path: tuple, obj) -> None:
        if truncated:
            return
        if isinstance(obj, str):
            for i, word in enumerate(_WORDS.findall(obj)):
                push(path + (i,), word)
        elif isinstance(obj, (bytes, bytearray)):
            walk(path, obj.decode("utf-8", errors="replace"))
        elif isinstance(obj, bool):
            push(path, "true" if obj else "false")
        elif isinstance(obj, (int, float)):
            push(path, repr(obj))
        elif obj is None:
            push(path, "null")
        elif isinstance(obj, Path):
            # Project / corpus tree: atoms are (relative-path, line).
            for f in _iter_files(obj):
                rel = str(f.relative_to(obj))
                try:
                    lines = f.read_text(encoding="utf-8", errors="replace").splitlines()
                except OSError as exc:
                    push((rel, 0), f"<unreadable:{f.name}>", declared=f"io:{exc.errno}")
                    continue
                for i, line in enumerate(lines):
                    push((rel, i), line)
        elif isinstance(obj, (list, tuple)):
            for i, v in enumerate(obj):
                walk(path + (i,), v)
        elif isinstance(obj, dict):
            for key in sorted(obj, key=repr):  # deterministic order
                walk(path + (repr(key),), obj[key])
        else:
            # Unknown object: repr is a declared, lossy representation.
            push(path, repr(obj), declared="repr")

    walk((), x)
    return AtomStream(tuple(atoms), truncated=truncated, source_type=source_type)
