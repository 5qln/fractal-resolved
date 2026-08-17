"""derive — the CONVERTER, derived from the Codex and nothing else.

"Codex first, then converter": ``derive_converter(codex_text)`` is a pure
function of the kernel string. It extracts the laws the Codex itself states
— arity, the alphabet of structural symbols, the corruption codes, the
"no V without ∞0'" law — and emits the machinery (token algebra, contraction
mix, invertible solve, question derivation) that the decoder, compiler and
correction layer all share.

No domain knowledge enters here. No per-project configuration exists. Change
the kernel (a future sealed revision) and every downstream operator re-derives
automatically: the Codex is the single source of truth.
"""

from __future__ import annotations

import dataclasses
import hashlib
import re

from codex import seal

# The token algebra lives in Z_p: a large Mersenne prime. Every token is an
# integer in 1..P-1; 0 is reserved for ∞0 (the unknown).
P = 2**61 - 1

# Canonical corruption codes — the Codex's own failure laws, L1-L4 and V∅.
# The *names* are parsed from the kernel when its L-line is present;
# these are the fallback if a future kernel phrases them differently.
DEFAULT_CORRUPTION_NAMES = {"L1": "close", "L2": "generate", "L3": "claim", "L4": "perform"}


@dataclasses.dataclass(frozen=True)
class CorruptionLaw:
    """One corruption code, named by the Codex itself, with its remedy."""

    code: str
    name: str
    remedy: str


@dataclasses.dataclass(frozen=True)
class Converter:
    """The derived machinery. Everything is a pure function of the Codex."""

    codex_text: str
    codex_seal: str
    arity: int
    alphabet: tuple
    alphabet_tokens: tuple
    salt_bytes: bytes
    p: int
    zero_token: int = 0
    laws: tuple = ()  # CorruptionLaw per code, derived from the kernel
    v_emptyset_active: bool = True  # "no V without ∞0'" present in the kernel

    # -- token algebra ------------------------------------------------------

    def token_of(self, raw: str) -> int:
        """Map any scalar to a token in 1..P-1, salted by the Codex."""
        digest = hashlib.sha256(self.salt_bytes + raw.encode("utf-8")).digest()
        return int.from_bytes(digest[:8], "big") % (self.p - 1) + 1

    def mix(self, children: tuple) -> int:
        """G = α ≡ {α'}: a parent is its children, by construction.

        The contraction operator is the sum in Z_p — commutative and
        associative, so the root of any stream is the sum of all its atoms,
        independent of fold shape. The Codex's own ∞0 token is 0, so padding
        a short chunk with unknowns contributes nothing.
        """
        return sum(children) % self.p

    def solve(self, parent: int, four: tuple) -> int:
        """Invertible contraction: given a parent and 4 children, the 5th.

        This is what makes the Compiler universal: every parent token can be
        exactly re-derived from a generated child set, so ``seed ≡ expansion``
        holds as an equality, not an approximation.
        """
        return (parent - sum(four)) % self.p

    def question_token(self, seed) -> int:
        """The ∞0' return question: a fresh token derived from the seed.

        Derived (salted by the Codex, seeded by the seed's root) — never
        copied from the input, so its newness is structurally guaranteed
        (the correction layer still verifies it).
        """
        return self.token_of(f"Q:{seed.root}:{self.codex_seal}")


def _parse_corruption_names(codex_text: str) -> dict:
    """Derive L-code names from the kernel's own L-line; fallback otherwise."""
    names: dict = {}
    for code, default in DEFAULT_CORRUPTION_NAMES.items():
        match = re.search(rf"\b{code}\b\s+([a-z]+)", codex_text)
        names[code] = match.group(1) if match else default
    return names


REMEDIES = {
    "L1": "re-contract from the input: drop the un-derived token and recompute "
          "parents — the input is the ground truth",
    "L2": "re-generate within budget: bound output at seed.size and bind every "
          "atom to a declared source (salient / alphabet / solver)",
    "L3": "re-mark: relabel the claimed-unknown as ∞0 (declared) and do not "
          "assert newness — newness is attested by the human",
    "L4": "re-bind: re-decode the input so the current flows into the seed "
          "(salient non-empty, digest re-derived)",
    "V∅": "re-open: append the derived ∞0' question — no V without ∞0'",
}


def _token_of_raw(salt_bytes: bytes, raw: str, p: int) -> int:
    digest = hashlib.sha256(salt_bytes + raw.encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big") % (p - 1) + 1


def derive_converter(codex_text: str) -> Converter:
    """THE CONVERTER: a pure function of the Codex. Raises on a broken kernel."""
    body = codex_text.rstrip("\n")
    lines = body.split("\n")

    if len(lines) != 9:
        raise ValueError(f"derive: kernel must have 9 lines, got {len(lines)}")

    # Arity is read from the Codex's own cycle line: S → G → Q → P → V.
    cycle_line = next((ln for ln in lines if "→" in ln and "Q" in ln), "")
    arity = len(re.findall(r"[SGPQV]", cycle_line))
    if arity != 5:
        raise ValueError(f"derive: kernel arity must be 5, got {arity}")

    # The alphabet is the set of structural symbols the Codex actually uses.
    alphabet = tuple(sorted({ch for ch in body if not ch.isspace()}))
    salt_bytes = hashlib.sha256(codex_text.encode("utf-8")).digest()
    alphabet_tokens = tuple(_token_of_raw(salt_bytes, ch, P) for ch in alphabet)

    # Corruption laws derived from the kernel's own lines.
    names = _parse_corruption_names(codex_text)
    laws = tuple(
        CorruptionLaw(code=code, name=names.get(code, code), remedy=REMEDIES[code])
        for code in ("L1", "L2", "L3", "L4")
    ) + (CorruptionLaw("V∅", "no return question", REMEDIES["V∅"]),)

    return Converter(
        codex_text=codex_text,
        codex_seal=seal(codex_text),
        arity=arity,
        alphabet=alphabet,
        alphabet_tokens=alphabet_tokens,
        salt_bytes=salt_bytes,
        p=P,
        laws=laws,
        v_emptyset_active="no v without ∞0'" in body.lower(),
    )
