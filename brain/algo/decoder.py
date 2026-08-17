"""decoder — contract ANY stream to a bounded Seed.

The Decoder is generic and universal because it has nothing to do with
content: it takes the flat Atom stream produced by ``canonize`` and folds it
inward to one root under the Codex's own law, ``G = α ≡ {α'}`` — a node is
identical to its children, iterated inward to one root.

The fold is a balanced arity-5 contraction. Because the Codex's mix operator
is the sum in Z_p (commutative, associative, with ∞0 = 0), the root of any
stream is simply the sum of all its atoms mod p — independent of shape — and
every parent is exactly reproducible from its children. That exactness is what
makes the Compiler's expansion ``≡`` its seed, and what the correction layer
verifies.

The Seed is bounded (I2): root, seal-digest, depth, size, openings, a
bounded salient payload (top-16 most frequent tokens), and meta. The full
fold lives in the Trace — the per-run "current" that flowed through — kept
for correction, then discardable ("built-to-be-left": the trail is the seed).
"""

from __future__ import annotations

import dataclasses
import hashlib

from canon import AtomStream


@dataclasses.dataclass(frozen=True)
class Node:
    """One contraction event: a parent and the children it IS."""

    token: int
    children: tuple
    depth: int
    ok: bool
    declared: str = ""


@dataclasses.dataclass(frozen=True)
class Trace:
    """The full fold — the current that flowed through, per run."""

    levels: tuple
    input_digest: str
    input_tokens: frozenset
    filler_count: int


@dataclasses.dataclass(frozen=True)
class Seed:
    """The bounded invariant: the class-name of an input's equivalence class."""

    codex_seal: str
    root: int
    digest: str
    depth: int
    size: int
    salient: tuple  # top-k (token, raw) by frequency; bounded payload, not identity
    openings: int
    meta: dict

    # Identity is the seed's class-name — everything the expansion must
    # reproduce exactly. salient/meta are bounded payload, not identity.
    def identity(self) -> tuple:
        return (self.codex_seal, self.root, self.digest, self.depth, self.size, self.openings)


SALIENT_CAP = 16


def _digest_of_root(root: int) -> str:
    return hashlib.sha256(root.to_bytes(8, "big")).hexdigest()


def _stream_digest(tokens: list) -> str:
    payload = b",".join(t.to_bytes(8, "big") for t in tokens)
    return hashlib.sha256(payload).hexdigest()


def decode(conv, stream: AtomStream):
    """Contract a canonical stream to (seed, trace). O(n); seed is O(1)."""
    atoms = stream.atoms
    n = len(atoms)
    tokens = [a.token for a in atoms]
    input_digest = _stream_digest(tokens)
    input_tokens = frozenset(tokens)

    # Salient: the top-k most frequent tokens, first-seen order tiebreak.
    counts: dict = {}
    first_seen: dict = {}
    raw_of: dict = {}
    for i, a in enumerate(atoms):
        if a.token not in counts:
            counts[a.token] = 0
            first_seen[a.token] = i
            raw_of[a.token] = a.raw
        counts[a.token] += 1
    ranked = sorted(
        counts,
        key=lambda t: (-counts[t], first_seen[t]),
    )[:SALIENT_CAP]
    salient = tuple((t, raw_of[t]) for t in ranked)

    # Balanced arity-5 fold inward to one root: G = α ≡ {α'}.
    level = list(atoms)
    levels: list = []
    depth = 0
    filler = 0
    while len(level) > 1:
        nodes: list = []
        step = conv.arity
        for i in range(0, len(level), step):
            chunk = level[i : i + step]
            pad = step - len(chunk)
            child_tokens = tuple(c.token for c in chunk) + (conv.zero_token,) * pad
            parent_token = conv.mix(child_tokens)
            ok = conv.mix(child_tokens) == parent_token  # always True by construction
            nodes.append(
                Node(
                    parent_token,
                    child_tokens,
                    depth,
                    ok,
                    declared="∞0-filler" if pad else "",
                )
            )
            filler += pad
        levels.append(tuple(nodes))
        level = nodes
        depth += 1

    root = level[0].token if level else conv.zero_token
    seed = Seed(
        codex_seal=conv.codex_seal,
        root=root,
        digest=_digest_of_root(root),
        depth=depth,
        size=n,
        salient=salient,
        openings=filler,
        meta={"source_type": stream.source_type, "truncated": stream.truncated},
    )
    trace = Trace(tuple(levels), input_digest, input_tokens, filler)
    return seed, trace
