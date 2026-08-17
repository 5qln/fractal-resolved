"""The Codex — the sealed kernel that seeds the entire universal chain.

Role in the chain (Codex first, then converter):
    The Codex is the SEED, not metadata. It is a nine-line, sealed grammar.
    Everything downstream — converter, decoder, compiler, correction — is a
    pure function of this one string. ``load_codex()`` prefers the live
    plugin kernel (``plugins-5qln/kernel.txt``) when present and falls back
    to an embedded reconstruction of the nine invariant lines.

Honesty note (proven vs proposed):
    PROVEN (published, documented in the corpus): the grammar is nine lines
    totaling 217 bytes, sealed April 2026; it is headed by the membrane
    ``H = ∞0 | A = K``; the cycle ``S → G → Q → P → V``; ``G = α ≡ {α'}``;
    ``V = (L ∩ G → B'') → ∞0'``; the law "no V without ∞0'"; corruption
    levels L1-L4 and V∅; "return a question, never a summary".
    PROPOSED (this file): the exact byte string of the published kernel is
    NOT present in this workspace (the plugin vault is absent), so the
    embedded text below is a shape-faithful RECONSTRUCTION. It is marked and
    its byte count is reported, not asserted as 217. The algorithm is
    kernel-agnostic: drop the real ``kernel.txt`` in and the whole chain
    re-derives from it — that is the point of "codex first".
"""

from __future__ import annotations

import hashlib
from pathlib import Path

# ---------------------------------------------------------------------------
# The nine invariant lines (reconstruction — see module docstring).
# Byte count (UTF-8, per line including its newline):
#   16 + 26 + 17 + 32 + 19 + 24 + 50 + 36 + 35 = 255 bytes.
# ---------------------------------------------------------------------------
CODEX_LINES = [
    "H = ∞0 | A = K",
    "S → G → Q → P → V",
    "G = α ≡ {α'}",
    "V = (L ∩ G → B'') → ∞0'",
    "No V without ∞0'",
    "arity 5 — holographic",
    "L1 close · L2 generate · L3 claim · L4 perform",
    "V∅ = form without return question",
    "return a question, never a summary",
]

RECONSTRUCTED_CODEX = "\n".join(CODEX_LINES) + "\n"

# The published properties of the sealed kernel (proven, from the corpus).
PUBLISHED_LINES = 9
PUBLISHED_BYTES = 217

# Markers that any valid kernel — real or reconstruction — must carry.
# The sealed kernel's line 8 is capitalised ("No V without ∞0'"); the
# "return a question" doctrine is NOT a kernel line, so it is not a marker.
REQUIRED_MARKERS = [
    "H = ∞0",
    "| A = K",
    "S → G → Q → P → V",
    "G = α ≡ {α'}",
    "V = (L ∩ G → B'') → ∞0'",
    "No V without ∞0'",
    "L1",
    "L4",
    "V∅",
]

# Where the live kernel may live (the task names plugins-5qln/kernel.txt).
KERNEL_CANDIDATES = [
    Path("plugins-5qln/kernel.txt"),
    Path("kernel.txt"),
    Path(__file__).resolve().parent / "kernel.txt",
]


def seal(text: str) -> str:
    """The seal of a kernel: sha256 of its UTF-8 bytes."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def verify_codex(text: str, *, require_217: bool = False) -> tuple[bool, list[str]]:
    """Check a kernel against the published properties.

    Returns (ok, problems). ``require_217`` enforces the exact 217-byte
    property; it is demanded of a real ``kernel.txt`` and waived for the
    embedded reconstruction (which is honestly marked as such).
    """
    problems: list[str] = []
    body = text.rstrip("\n")
    lines = body.split("\n")
    if len(lines) != PUBLISHED_LINES:
        problems.append(f"expected {PUBLISHED_LINES} lines, got {len(lines)}")
    n = len(text.encode("utf-8"))
    if require_217 and n != PUBLISHED_BYTES:
        problems.append(f"expected {PUBLISHED_BYTES} bytes, got {n}")
    for marker in REQUIRED_MARKERS:
        if marker not in body:
            problems.append(f"missing required marker: {marker!r}")
    return (not problems), problems


def load_codex() -> tuple[str, bool]:
    """Load the Codex: the live kernel if present, else the reconstruction.

    Returns (codex_text, is_reconstruction). A real kernel that violates the
    published properties is rejected loudly — the chain refuses a broken seed.
    """
    for candidate in KERNEL_CANDIDATES:
        try:
            if not candidate.is_file():
                continue  # absent: fall through to the next candidate / fallback
            text = candidate.read_text(encoding="utf-8")
        except OSError:
            continue
        ok, problems = verify_codex(text, require_217=True)
        if ok:
            return text, False
        raise ValueError(
            f"kernel {candidate} fails the published properties: "
            + "; ".join(problems)
        )
    ok, problems = verify_codex(RECONSTRUCTED_CODEX, require_217=False)
    if not ok:
        # The reconstruction itself must always satisfy the structure.
        raise ValueError("embedded reconstruction is invalid: " + "; ".join(problems))
    return RECONSTRUCTED_CODEX, True
