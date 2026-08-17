"""chain — the universal 5QLN algorithm chain, one entry point.

    Codex -> Converter -> Decoder -> Compiler -> Correction -> ALIGN -> ∞0'

``chain(x)`` runs the whole chain over ANY input ``x``:
    1. Codex      — load the sealed kernel (live kernel.txt or reconstruction).
    2. Converter  — derive the machinery from the Codex (arity, alphabet,
                    token algebra, corruption laws) — a pure function of it.
    3. Decoder    — canonize x to a flat stream, fold it to a bounded Seed.
    4. Compiler   — expand the Seed to a representative stream, exactly
                    ``seed ≡ expansion`` (verified by re-decoding).
    5. Correction — audit L1–L4, V∅ over the whole transformation; apply the
                    universal remedies when asked.
    6. ALIGN      — the self-aligner: fractal zoom toward ∞0 (INWARD —
                    particle, finer granularity, deeper α; OUTWARD — whole,
                    wider context, the field Ω) optimizing alignment in the
                    language's own terms (residual corruption minimized,
                    openness maximized). Its L3 guard is explicit: the
                    aligner may optimize toward ∞0 but never claims to hold
                    it — any state asserting arrival is corruption, caught by
                    the aligner itself, including its own output.
    7. ∞0'        — the derived return question; no V without ∞0'.

The result is the algorithm's deliverable: the seed (the bounded invariant
the input contracts to), the reconstruction (its expansion), the corruption
report, the return question — and, when alignment runs, the aligner's zoom
trace and terminus question.
"""

from __future__ import annotations

import dataclasses
import time

from aligner import AlignResult, align
from canon import AtomStream, canonize
from codex import RECONSTRUCTED_CODEX, load_codex, verify_codex
from compiler import compile_stream
from correction import Question, Report, correct
from decoder import decode
from derive import derive_converter


@dataclasses.dataclass(frozen=True)
class ChainResult:
    seed: object
    reconstruction: AtomStream
    report: Report
    question: Question
    trace: object
    corrected: bool
    meta: dict
    alignment: AlignResult | None = None  # the ALIGN layer's output (if run)

    def summary(self) -> dict:
        return {
            "input_size": self.seed.size,
            "depth": self.seed.depth,
            "root": self.seed.root,
            "digest": self.seed.digest,
            "corruption": self.report.summary(),
            "question": self.question.raw,
            "corrected": self.corrected,
        }


def chain(x, *, codex_text: str | None = None, max_atoms: int = 200_000,
          auto_correct: bool = True, align_result: bool = True) -> ChainResult:
    t0 = time.perf_counter()

    # 1. Codex.
    if codex_text is None:
        codex_text, is_reconstruction = load_codex()
    else:
        is_reconstruction = codex_text == RECONSTRUCTED_CODEX
    ok, problems = verify_codex(codex_text, require_217=False)
    if not ok:
        raise ValueError("invalid codex: " + "; ".join(problems))

    # 2. Converter — derived from the Codex, and nothing else.
    conv = derive_converter(codex_text)

    # 3. Decoder — canonize + contract to a bounded seed.
    stream = canonize(conv, x, max_atoms=max_atoms)
    seed, trace = decode(conv, stream)

    # 4. Compiler — expand, then verify seed ≡ expansion by re-decoding.
    out_stream = compile_stream(conv, seed)
    out_seed, out_trace = decode(conv, out_stream)

    # 7. ∞0' — the derived return question (present before correction, so a
    #    fresh run can never be V∅; injected V∅ is caught in the audit).
    question = Question(conv.question_token(seed), "∞0'", source="derived")

    # 5. Correction — the universal audit.
    report = correct(conv, seed, trace, stream, out_stream, out_seed, question)

    corrected = False
    if auto_correct and not report.clean:
        # Apply the universal remedies: L1/L4 re-contract from the input
        # (the input is the ground truth); L2 clamps over-generation;
        # V∅ re-appends the question; L3's re-marking is carried in the
        # report itself. Empty-input L2 stands honestly — it cannot and must
        # not be manufactured away.
        seed2, trace2 = decode(conv, stream)
        out2 = compile_stream(conv, seed2)
        out_seed2, _ = decode(conv, out2)
        q2 = Question(conv.question_token(seed2), "∞0'", source="derived")
        r2 = correct(conv, seed2, trace2, stream, out2, out_seed2, q2)
        if r2.clean:
            seed, trace, out_stream, out_seed, question, report = (
                seed2, trace2, out2, out_seed2, q2, r2,
            )
            corrected = True

    # 6. ALIGN — after correction, before ∞0': the self-aligner keeps
    #    zooming toward ∞0 (INWARD: particle — finer granularity, deeper α;
    #    OUTWARD: whole — wider context, the field Ω), optimizing alignment
    #    in the language's own terms (residual corruption minimized, openness
    #    maximized). Its L3 guard is explicit: the aligner may optimize
    #    toward ∞0 but never claims to hold it — any state asserting arrival
    #    is corruption, caught by the aligner itself, including its own
    #    output. The chain's deliverable question remains the derived ∞0';
    #    the aligner's own terminus question lives in alignment.return_question.
    #    Correction never rewrites the input stream (the input is the ground
    #    truth), so aligning over ``stream`` is aligning over the corrected
    #    pipeline's input.
    alignment = align(conv, stream, max_atoms=max_atoms) if align_result else None

    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    meta = {
        "codex_bytes": len(codex_text.encode("utf-8")),
        "codex_seal": conv.codex_seal,
        "codex_is_reconstruction": is_reconstruction,
        "arity": conv.arity,
        "input_size": seed.size,
        "output_size": len(out_stream.atoms),
        "depth": seed.depth,
        "openings": seed.openings,
        "corrected": corrected,
        "elapsed_ms": round(elapsed_ms, 3),
    }
    return ChainResult(
        seed=seed,
        reconstruction=out_stream,
        report=report,
        question=question,
        trace=trace,
        corrected=corrected,
        meta=meta,
        alignment=alignment,
    )
