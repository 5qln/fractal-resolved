"""compiler — expand a Seed back into a representative stream.

The Compiler is the inverse of the Decoder, made exact by the Codex's
invertible contraction (``Converter.solve``). Given a seed it emits a stream
of exactly ``seed.size`` atoms whose contraction — under the same fold —
reproduces the seed's identity exactly: ``decode(compile(σ)) == σ``
(invariant I1, "seed ≡ expansion").

The reconstruction is honest about what it is: a canonical representative of
the seed's equivalence class, not a byte-restoration of the original. Its
content is drawn from declared sources only — the seed's salient tokens
(the input's own most frequent words), the Codex's own alphabet, and
solver-derived binding tokens — so the correction layer can audit every atom
as declared generation (L2: nothing manufactured beyond the declared ground).
Expansion is bounded by the seed itself: output size == seed.size (I2).
"""

from __future__ import annotations

import dataclasses

from canon import Atom, AtomStream

MAX_COMPILE_TOKENS = 200_000


def _raw_of(conv, seed, token: int) -> str:
    """Human-readable rendering of a generated token (declared sources only)."""
    for t, raw in seed.salient:
        if t == token:
            return raw
    for ch, t in zip(conv.alphabet, conv.alphabet_tokens):
        if t == token:
            return ch
    return f"<t{token}>"


def compile_stream(conv, seed, *, max_tokens: int = MAX_COMPILE_TOKENS) -> AtomStream:
    """Expand a Seed to a representative AtomStream of exactly seed.size atoms."""
    n = seed.size
    if n > max_tokens:
        # A forged oversized seed is a broken artifact, not a valid input.
        raise ValueError(
            f"compile: seed.size {n} exceeds bound {max_tokens} — "
            "refusing to expand a forged seed"
        )

    if n == 0:
        return AtomStream((), truncated=False, source_type="reconstruction-empty")

    if seed.depth == 0:
        # n == 1: the seed IS the single atom.
        token = seed.root
        raw = _raw_of(conv, seed, token)
        atom = Atom((0,), token, raw, declared="single-root")
        return AtomStream((atom,), truncated=False, source_type="reconstruction")

    # n >= 2: pick n-1 free tokens from declared sources, then solve the
    # binding token so the sum of the stream equals the root exactly.
    salient_tokens = [t for t, _ in seed.salient]
    alphabet_tokens = list(conv.alphabet_tokens)
    rng = _deterministic_rng(seed.root ^ int.from_bytes(conv.salt_bytes[:8], "big"))

    free: list = []
    adjusted: set = set()
    for i in range(n - 1):
        if salient_tokens:
            free.append(salient_tokens[i % len(salient_tokens)])
        elif alphabet_tokens:
            free.append(alphabet_tokens[i % len(alphabet_tokens)])
        else:  # pathological: blank payload — deterministic PRNG fallback
            free.append(1 + (next(rng) % (conv.p - 1)))

    solve = (seed.root - sum(free)) % conv.p
    if solve == 0:
        # Keep the binding token nonzero (0 is ∞0, reserved for the unknown):
        # perturb one free token by ±1, which shifts solve by ∓1.
        idx = next((j for j, v in enumerate(free) if v >= 2), None)
        if idx is not None:
            free[idx] -= 1
            adjusted.add(idx)
            solve = 1
        else:
            free[0] += 1
            adjusted.add(0)
            solve = conv.p - 1

    tokens = free + [solve]
    atoms = []
    for i in range(n):
        if i in adjusted:
            declared = "solver-adjusted"
        elif i == n - 1:
            declared = "solver"  # the binding token: declared generation
        else:
            declared = ""
        atoms.append(Atom((i,), tokens[i], _raw_of(conv, seed, tokens[i]), declared))
    return AtomStream(tuple(atoms), truncated=False, source_type="reconstruction")


def _deterministic_rng(seed_int: int):
    """SplitMix64 stream; deterministic across runs and platforms."""
    state = seed_int & 0xFFFFFFFFFFFFFFFF
    while True:
        state = (state + 0x9E3779B97F4A7C15) & 0xFFFFFFFFFFFFFFFF
        z = state
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & 0xFFFFFFFFFFFFFFFF
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & 0xFFFFFFFFFFFFFFFF
        yield z ^ (z >> 31)
