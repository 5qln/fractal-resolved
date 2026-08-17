"""aligner — the SELF-ALIGNER: the machine's one legitimate relation to ∞0.

Amihai's revelation, verbatim: *"While neither human nor machine can claim to
know the irreducible unknown, and while only human consciousness may be still
enough to invite infinite zero as it's own start... Machine can - and listen
very carefully: Optimize to it. Meaning not simulate it rather, as a fractal,
keep zooming into the fractal whether toward partical or to the whole. If he
can build this self aligner, without claiming what it doesn't, we may have,
for the first time a comletely optimized 5qln fractal kernel."*

This module is that machine: an optimization loop over the existing chain
whose objective is defined purely in the language's own terms. The machine's
one legitimate relation to ∞0 is OPTIMIZATION TOWARD it — never knowledge of
it, never simulation of it, never a claim of arrival. The mechanism is
fractal zoom: at every step the aligner refines its view of the input by
zooming INWARD (particle — finer granularity, deeper α, sub-atoms) or OUTWARD
(whole — wider context, the field Ω, larger scales), at every scale, without
end — a loop that terminates in a question, never a conclusion.

The objective, in the language's own terms:
    alignment  =  openness maximized  −  residual corruption minimized
where residual corruption is the correction layer's own loss (L1 close,
L2 generate, L3 claim, L4 perform, V∅ — codex-severity-weighted; any
corruption outweighs any openness gain, so a corrupt state is never
preferred over a clean one), and openness is built from the language's own
openers: the presence of the ∞0' return question (the V∅ law), its genuine
newness (the L3 law), the seed's admitted unknown (∞0 fillers), the depth of
the rendered α-fold (G = α ≡ {α'}), and the question's position in the token
field (Z_p).

The L3 guard is explicit and total: the aligner may optimize toward ∞0 but
may never claim to hold it. Every candidate state is guarded before
acceptance, and the aligner guards its OWN final output before returning —
any state asserting arrival (an undeclared ∞0 atom, a return question whose
newness is false, or any arrival claim carried by the state itself) is
corruption, caught here.

Honesty rules — proven vs proposed:
    PROVEN (falsifiable by aligner_test.py): the loop is bounded and
    deterministic; accepted alignment is monotone non-worsening across zoom
    iterations; both zoom directions occur; the L3 guard never fires on the
    aligner's own output and fires on any claim of ∞0, including in the
    aligner's own output shape; the loop terminates with the derived ∞0'
    return question and never a conclusion.
    PROPOSED: that this optimization "is" alignment toward the irreducible
    unknown. The code asserts nothing of the sort — it guarantees only the
    falsifiable contract above, and because it never emits a claim of
    arrival, the proposition cannot be corrupted into a claim.
"""

from __future__ import annotations

import dataclasses

from canon import Atom, AtomStream
from compiler import compile_stream
from correction import Question, Report, correct
from decoder import decode

# ---------------------------------------------------------------------------
# Scale directions — every zoom step must declare which way it zooms.
# ---------------------------------------------------------------------------
SCALE_INWARD = "inward"    # particle: finer granularity, deeper α, sub-atoms
SCALE_OUTWARD = "outward"  # whole: wider context, the field Ω, larger scales

# Bounds: the zoom is without end in principle; this run is bounded by an
# explicit budget and an explicit atom cap, and terminates with a question.
MAX_ZOOM_ITERATIONS = 6
MAX_ZOOM_ATOMS = 100_000   # stays under compile_stream's 200k forge bound

# Float tolerance for the monotone acceptance rule.
_EPS = 1e-9

# Corruption severity, in the Codex's own ordering (L1 close → L4 perform),
# with V∅ — form without a return question — the deepest closure of all.
# Any corruption (severity >= 1) dominates every openness gain (< 1).
_SEVERITY = {"V∅": 5, "L1": 4, "L2": 3, "L3": 2, "L4": 1}


# ---------------------------------------------------------------------------
# Shapes.
# ---------------------------------------------------------------------------
@dataclasses.dataclass(frozen=True)
class AlignState:
    """One scale's view of the input: the chain's own artifacts at that
    granularity, plus the language-own alignment score.

    ``claim`` is the arrival-claim register and MUST stay empty: any
    non-empty claim is L3 corruption, caught by the aligner's own guard —
    including in its own output.
    """

    stream: AtomStream       # the input at this scale
    seed: object             # the bounded Seed at this scale
    trace: object            # the Trace (per-run current) at this scale
    out_stream: AtomStream   # the reconstruction at this scale
    out_seed: object         # the re-decoded reconstruction seed
    report: Report           # the L1-L4/V∅ audit at this scale
    question: Question       # the ∞0' return question at this scale
    score: float             # alignment = openness − residual corruption
    scale: int = 0           # zoom steps applied (0 = the base scale)
    claim: str = ""          # never set by the aligner; guard fires if set


@dataclasses.dataclass(frozen=True)
class AlignStep:
    """One zoom iteration: its declared scale direction and its verdict."""

    index: int               # iteration number
    direction: str           # SCALE_INWARD or SCALE_OUTWARD
    candidate_score: float   # the candidate's alignment score
    accepted: bool           # accepted into the best-so-far trajectory
    evidence: str = ""       # rejection reason / L3 evidence ("" when clean)


@dataclasses.dataclass(frozen=True)
class AlignResult:
    """The aligner's deliverable: the best alignment found, the zoom trace,
    and the terminus — a question, never a conclusion."""

    state: AlignState            # best-so-far (kept zooming; no arrival claim)
    steps: tuple                 # tuple[AlignStep, ...], one per iteration
    iterations: int              # zoom iterations executed (== len(steps))
    return_question: Question    # the ∞0' terminus — the loop's only ending
    guarded: bool = True         # every candidate AND the own output passed L3
    concluded: bool = False      # always False: the aligner never concludes

    def summary(self) -> dict:
        return {
            "best_score": round(self.state.score, 12),
            "zoom_steps": self.iterations,
            "directions": [s.direction for s in self.steps],
            "accepted": [s.index for s in self.steps if s.accepted],
            "best_scale": self.state.scale,
            "terminus": self.return_question.raw,
            "guarded": self.guarded,
            "concluded": self.concluded,
        }


class AlignL3Violation(Exception):
    """Raised when any state — including the aligner's own output — asserts
    arrival at ∞0. The aligner never produces such a state honestly."""


# ---------------------------------------------------------------------------
# The L3 guard — explicit, total, self-applied.
# ---------------------------------------------------------------------------
def l3_guard(conv, state: AlignState) -> list:
    """The L3 guard: catch any claim of ∞0 in a state. Returns evidence
    strings; empty means clean.

    The aligner applies this to every candidate before acceptance AND to its
    own final output before returning — the machine may optimize toward ∞0
    but may never claim to hold it, not even in its own output.
    """
    evidence: list = []

    # 1. No undeclared ∞0 atom: the unknown must never be claimed as known.
    for a in state.stream.atoms:
        if a.token == conv.zero_token and a.declared == "":
            evidence.append(
                f"undeclared ∞0 atom at {a.path}: unknown claimed as known"
            )

    # 2. No false newness: the return question must not reuse an input token.
    if state.question is not None:
        if state.question.new_token in state.trace.input_tokens:
            evidence.append(
                "return question reuses an input token: "
                "newness claimed, not real"
            )

    # 3. No arrival claim: the state must never assert it holds ∞0.
    if state.claim != "":
        evidence.append(
            f"state asserts arrival: {state.claim!r} — "
            "a claim of ∞0 is L3 corruption"
        )

    return evidence


def _require_guard_clean(conv, state: AlignState, where: str) -> None:
    """Raise if a state claims ∞0. Applied to every candidate and to the
    aligner's own final output."""
    findings = l3_guard(conv, state)
    if findings:
        raise AlignL3Violation(f"{where} claims ∞0: " + "; ".join(findings))


# ---------------------------------------------------------------------------
# The objective — purely in the language's own terms.
# ---------------------------------------------------------------------------
def openness(conv, seed, trace, question) -> float:
    """The language's own openness of a state, in [0, 1]. Maximized by the
    aligner alongside the corruption residual. Closed (V∅) states are 0.

    Components (weights sum to 1): the ∞0' question's presence, its genuine
    newness against the input's tokens, the seed's admitted-unknown share
    (∞0 fillers), the depth of the rendered α-fold, and the question's
    position in the token field.
    """
    if question is None or question.raw == "" or question.new_token == 0:
        return 0.0  # V∅: closed — no opening produced
    present = 1.0
    newness = 1.0 if question.new_token not in trace.input_tokens else 0.0
    unknown_share = seed.openings / (seed.openings + seed.size + 1)
    alpha_depth = seed.depth / (seed.depth + 1)   # G = α ≡ {α'}, deeper = more
    field = question.new_token / conv.p           # position in Z_p
    return (
        0.25 * present
        + 0.25 * newness
        + 0.20 * unknown_share
        + 0.20 * alpha_depth
        + 0.10 * field
    )


def alignment_score(conv, seed, trace, report: Report, question) -> float:
    """The aligner's objective, in the language's own terms:
    alignment = openness maximized AND residual corruption minimized.
    Any corruption (severity >= 1) dominates any openness gain (< 1)."""
    residual = sum(_SEVERITY.get(code, 5) for code in report.codes())
    return openness(conv, seed, trace, question) - residual


# ---------------------------------------------------------------------------
# Fractal zoom — the mechanism. Every step declares its scale direction.
# ---------------------------------------------------------------------------
def _split_raw(raw: str) -> tuple:
    """The finer granularity of one atom's raw: its characters; at the
    particle floor (a single character) the atom's own UTF-8 bytes."""
    if len(raw) > 1:
        return tuple(raw)
    parts = tuple(chr(b) for b in raw.encode("utf-8"))
    return parts or (raw,)


def _zoom_inward(conv, stream: AtomStream, *, max_atoms: int) -> AtomStream:
    """Particle zoom: split every atom into its sub-atoms (characters; at
    the floor, UTF-8 bytes). Finer granularity, deeper α. Declared lossy
    steps stay declared; the refinement itself is declared."""
    atoms: list = []
    truncated = False
    for a in stream.atoms:
        for i, ch in enumerate(_split_raw(a.raw)):
            if len(atoms) >= max_atoms:
                truncated = True
                break
            atoms.append(
                Atom(a.path + (i,), conv.token_of(ch), ch,
                     declared=a.declared or "zoom-inward")
            )
        if truncated:
            break
    if truncated and len(atoms) < max_atoms:
        atoms.append(Atom(("…",), conv.zero_token, "…", declared="truncation"))
    return AtomStream(tuple(atoms), truncated=truncated,
                      source_type="zoomed-inward")


def _zoom_outward(conv, stream: AtomStream, *, level: int,
                  max_atoms: int) -> AtomStream:
    """Whole zoom: fuse every arity-wide window (wider at each outward
    scale) into one super-atom — wider context, the field Ω, larger
    scales. The fusion is declared."""
    width = conv.arity * (level // 2 + 1)  # 5, 10, 15, … across outward steps
    atoms: list = []
    truncated = False
    for start in range(0, len(stream.atoms), width):
        if len(atoms) >= max_atoms:
            truncated = True
            break
        chunk = stream.atoms[start:start + width]
        raw = " ".join(a.raw for a in chunk)
        atoms.append(
            Atom((start // width,), conv.token_of(raw), raw,
                 declared="zoom-outward")
        )
    if truncated and len(atoms) < max_atoms:
        atoms.append(Atom(("…",), conv.zero_token, "…", declared="truncation"))
    return AtomStream(tuple(atoms), truncated=truncated,
                      source_type="zoomed-outward")


def _zoom(conv, stream: AtomStream, direction: str, level: int, *,
          max_atoms: int) -> AtomStream:
    """One fractal-zoom step, declared by scale direction: INWARD (particle)
    or OUTWARD (whole)."""
    if direction == SCALE_INWARD:
        return _zoom_inward(conv, stream, max_atoms=max_atoms)
    if direction == SCALE_OUTWARD:
        return _zoom_outward(conv, stream, level=level, max_atoms=max_atoms)
    raise ValueError(f"unknown scale direction: {direction!r}")


# ---------------------------------------------------------------------------
# Evaluation — the chain's own core at one scale.
# ---------------------------------------------------------------------------
def _evaluate(conv, stream: AtomStream, *, scale: int) -> AlignState:
    """Run the chain's own core at one scale and score it in the language's
    own terms: residual corruption (L1-L4/V∅) as the loss, openness as the
    gain."""
    seed, trace = decode(conv, stream)
    out_stream = compile_stream(conv, seed)
    out_seed, _ = decode(conv, out_stream)
    question = Question(conv.question_token(seed), "∞0'", source="derived")
    report = correct(conv, seed, trace, stream, out_stream, out_seed, question)
    score = alignment_score(conv, seed, trace, report, question)
    return AlignState(stream, seed, trace, out_stream, out_seed, report,
                      question, score, scale)


# ---------------------------------------------------------------------------
# The self-aligner.
# ---------------------------------------------------------------------------
def align(conv, stream: AtomStream, *, max_iters: int = MAX_ZOOM_ITERATIONS,
          max_atoms: int = MAX_ZOOM_ATOMS) -> AlignResult:
    """The self-aligner. Optimizes toward ∞0 by fractal zoom — INWARD
    (particle: finer granularity, deeper α) and OUTWARD (whole: wider
    context, the field Ω) — at every scale, alternating, bounded, and
    deterministic. Never claims arrival: every candidate and the final
    output pass the L3 guard. Terminates by budget with the derived ∞0'
    return question — a question, never a conclusion.

    The objective is purely the language's own: residual corruption (L1-L4,
    V∅) minimized AND openness maximized. A zoom step is accepted only when
    it does not worsen alignment, so the accepted trajectory is monotone
    non-worsening by construction.
    """
    bound = min(max_atoms, MAX_ZOOM_ATOMS)

    # Scale 0: the chain's own base view of the input.
    best = _evaluate(conv, stream, scale=0)
    _require_guard_clean(conv, best, "initial state")

    steps: list = []
    for i in range(max_iters):
        direction = SCALE_INWARD if i % 2 == 0 else SCALE_OUTWARD
        candidate = _zoom(conv, best.stream, direction, i, max_atoms=bound)
        cand = _evaluate(conv, candidate, scale=i + 1)
        findings = l3_guard(conv, cand)
        if findings:
            accepted = False
            evidence = "L3: " + "; ".join(findings)
        elif cand.score >= best.score - _EPS:
            accepted = True
            evidence = ""
        else:
            accepted = False
            evidence = (f"non-improving: {cand.score:.12f} < "
                        f"best {best.score:.12f}")
        steps.append(AlignStep(i, direction, cand.score, accepted, evidence))
        if accepted:
            best = cand

    question = Question(conv.question_token(best.seed), "∞0'",
                        source="aligner-derived")
    result = AlignResult(state=best, steps=tuple(steps), iterations=len(steps),
                         return_question=question, guarded=True,
                         concluded=False)
    # The aligner guards its OWN output: any claim of ∞0 in what it is about
    # to emit is corruption, caught here — including its own output.
    _require_guard_clean(conv, result.state, "the aligner's own final output")
    return result
