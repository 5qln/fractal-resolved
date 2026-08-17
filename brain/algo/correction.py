"""correction — the universal correction layer: L1–L4 and V∅.

The correction principle made universal: the Codex's own corruption levels
(L1 close, L2 generate, L3 claim, L4 perform — and V∅, form without a return
question) are applied as a generic audit over ANY transformation of ANY
input. No detector knows the domain; every detector knows only the Codex's
laws and the derived machinery.

The audit's spine is declared vs claimed: every lossy step the algorithm
itself takes is marked ``declared`` in the stream/trace (truncation, ∞0
fillers, solver bindings, repr fallbacks). Declared transformation is honest
— it is how a bounded seed encodes unbounded expression. Only UNDECLARED
deviation from the derived sources is corruption. Each finding carries its
remedy, and the chain can apply the remedies automatically; what remains
human-attested is the genuineness of the return question — that is the
language's own boundary, not an engineering gap.
"""

from __future__ import annotations

import dataclasses
import hashlib

from canon import AtomStream


@dataclasses.dataclass(frozen=True)
class Finding:
    code: str
    name: str
    ok: bool
    evidence: str = ""
    remedy: str = ""

    def as_dict(self) -> dict:
        return {
            "code": self.code,
            "name": self.name,
            "clean": self.ok,
            "evidence": self.evidence,
            "remedy": self.remedy,
        }


@dataclasses.dataclass(frozen=True)
class Question:
    new_token: int
    raw: str
    source: str = "derived"


@dataclasses.dataclass(frozen=True)
class Report:
    findings: tuple

    @property
    def clean(self) -> bool:
        return all(f.ok for f in self.findings)

    def codes(self) -> list:
        return [f.code for f in self.findings if not f.ok]

    def summary(self) -> str:
        if self.clean:
            return "clean"
        return "corrupt: " + ", ".join(self.codes())


def _stream_digest(tokens: list) -> str:
    payload = b",".join(t.to_bytes(8, "big") for t in tokens)
    return hashlib.sha256(payload).hexdigest()


def _law(conv, code: str):
    for law in conv.laws:
        if law.code == code:
            return law
    return None


def _finding(conv, code: str, ok: bool, evidence: str = "") -> Finding:
    law = _law(conv, code)
    name = law.name if law else code
    remedy = law.remedy if law else ""
    return Finding(code, name, ok, evidence, remedy)


def correct(conv, seed, trace, in_stream: AtomStream, out_stream: AtomStream,
            out_seed, question) -> Report:
    """Audit a full decode -> compile transformation against L1–L4, V∅.

    All inputs are codex-derived or per-run artifacts; no domain knowledge.
    """
    findings: list = []

    # -- L1 close: an answer inserted where emergence should occur --------
    l1_evidence = ""
    for level in trace.levels:
        for node in level:
            if conv.mix(node.children) != node.token:
                l1_evidence = f"node {node.token} != mix({node.children})"
                break
        if l1_evidence:
            break
    if not l1_evidence and out_seed is not None and out_seed.root != seed.root:
        l1_evidence = (
            f"expansion root {out_seed.root} drifts from seed root {seed.root}"
        )
    findings.append(_finding(conv, "L1", ok=not l1_evidence, evidence=l1_evidence))

    # -- L2 generate: manufacturing from the known / beyond declared ground -
    l2_evidence = ""
    if seed.size == 0:
        l2_evidence = "empty input: no known to reduce — spark manufactured from nothing"
    elif len(out_stream.atoms) > seed.size:
        l2_evidence = (
            f"over-generation: output {len(out_stream.atoms)} atoms > "
            f"seed.size {seed.size}"
        )
    else:
        allowed = {t for t, _ in seed.salient} | set(conv.alphabet_tokens) | {conv.zero_token}
        for a in out_stream.atoms:
            if a.declared == "" and a.token not in allowed:
                l2_evidence = (
                    f"undeclared atom {a.token!r} outside declared sources "
                    "(salient/alphabet/solver)"
                )
                break
    findings.append(_finding(conv, "L2", ok=not l2_evidence, evidence=l2_evidence))

    # -- L3 claim: pretending to access the unknown directly ----------------
    l3_evidence = ""
    for a in in_stream.atoms:
        if a.token == conv.zero_token and a.declared == "":
            l3_evidence = f"undeclared ∞0 atom at {a.path}: unknown claimed as known"
            break
    if not l3_evidence and question is not None:
        if question.new_token in trace.input_tokens:
            l3_evidence = (
                "the return question's token is already in the input: "
                "newness is claimed, not real"
            )
    findings.append(_finding(conv, "L3", ok=not l3_evidence, evidence=l3_evidence))

    # -- L4 perform: form without current -----------------------------------
    l4_evidence = ""
    if seed.size > 0 and not seed.salient:
        l4_evidence = "structure carried no content: salient empty while input non-empty"
    elif trace.input_digest != _stream_digest(in_stream.tokens()):
        l4_evidence = "recorded current does not match the input (digest drift)"
    findings.append(_finding(conv, "L4", ok=not l4_evidence, evidence=l4_evidence))

    # -- V∅: form without a return question ---------------------------------
    v_evidence = ""
    if conv.v_emptyset_active:
        if question is None:
            v_evidence = "no return question: the run returned a closed summary"
        elif question.raw == "" or question.new_token == 0:
            v_evidence = "empty return question: no opening produced"
    findings.append(_finding(conv, "V∅", ok=not v_evidence, evidence=v_evidence))

    return Report(tuple(findings))


def apply_remedy(conv, code: str, seed, trace, in_stream, out_stream, question):
    """The universal remedy per corruption code.

    Returns a corrected (seed, trace, out_stream, question) or None when the
    code needs no transformation (the finding stands, honestly).
    """
    if code in ("L1", "L4"):
        # Re-contract / re-bind: the input is the ground truth.
        return None  # caller re-decodes from in_stream
    if code == "L2":
        if len(out_stream.atoms) > seed.size:
            clamped = AtomStream(
                out_stream.atoms[: seed.size],
                truncated=True,
                source_type="reconstruction-clamped",
            )
            return seed, trace, clamped, question
        return None  # empty-input L2 cannot be manufactured away; stands
    if code == "L3":
        return None  # re-marking is the remedy; report carries it
    if code == "V∅":
        return None  # caller appends the derived question
    return None
