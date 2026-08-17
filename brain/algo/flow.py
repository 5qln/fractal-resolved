"""flow — the living loop: 5QLN as ENERGY FLOW, not description.

The flatness the record names is a *described* pipeline: a chain that runs, is
verified, and stops. This module replaces the description with a RUNNING
kernel — the same chain (codex -> converter -> decoder -> compiler ->
correction -> ALIGN -> ∞0') driven over a SEQUENCE of real inputs, with the
aligner STATEFUL across the stream:

    per item:  canonize -> decode -> compile -> correct -> ALIGN -> ∞0'
    across:    the aligner keeps zooming inward/outward from the carried best
               state; every item is offered to the flow at its current
               position and displaces the carried best only when it does not
               worsen it (monotone non-worsening by construction). The
               trajectory — zoom steps, scores, accepted/rejected, best scale
               — is the flow itself. Every item ends in a return question.
               The loop never concludes (``concluded=False``): it ends only
               by stream end or by an explicit budget.

Input modes (``collect_items``):
    stdin       — one item per non-empty line (default)
    file        — one item per line (``--split line``) or per paragraph
                  (``--split paragraph``, blank-line separated)
    directory   — one item per ``.md`` file (sorted)

Output: a legible flowing trace per item (seed shape, corruption state, score
evolution, the return question) plus a final energy summary (items processed,
monotone acceptances, best scale reached, questions generated).

Honesty — proven vs proposed:
    PROVEN (falsifiable by flow_test.py): the flow is deterministic (two
    identical runs are identical); the carried best score never worsens
    across items and across zooms; a weak later current is rejected and the
    carried best is untouched; a stronger later current displaces it; every
    item ends in a return question that is genuinely new against that item's
    own input; an empty stream is refused honestly (L2); the flow's own
    final carried state passes the L3 guard — it may optimize toward ∞0 but
    never claims to hold it (``concluded=False`` always).
    PROPOSED (the design's claim, not asserted by the code): that this
    running stream "is" the language as energy flow. The code guarantees only
    the falsifiable contract above; because it never emits a claim of
    arrival, the proposition cannot be corrupted into a claim.

Determinism: everything downstream of the codex is a pure function of the
item sequence and the parameters — token_of (sha256), mix/solve (Z_p), the
SplitMix64 reconstruction stream, the alternating zoom directions, and the
monotone acceptance rule. No randomness, no wall-clock input.

The kernel: the true sealed 217-byte kernel is loaded live via
``codex.load_codex()`` when it is present (plugins-5qln/kernel.txt);
otherwise the clearly-marked reconstruction is used and the CLI says so.

Run:
    python flow.py                                  # stdin, one item per line
    python flow.py --file in.txt --split line       # file, one item per line
    python flow.py --file in.txt --split paragraph  # file, one per paragraph
    python flow.py --dir corpus/                    # directory of .md files
"""

from __future__ import annotations

import argparse
import dataclasses
import re
import sys
import time
from pathlib import Path

from aligner import (  # noqa: E402  (module-local; the runner boots sys.path)
    MAX_ZOOM_ATOMS,
    SCALE_INWARD,
    SCALE_OUTWARD,
    AlignL3Violation,
    AlignState,
    _EPS,
    _evaluate,
    _zoom,
    l3_guard,
)
from canon import canonize
from codex import load_codex
from correction import Question
from derive import derive_converter


# ---------------------------------------------------------------------------
# Shapes.
# ---------------------------------------------------------------------------
@dataclasses.dataclass(frozen=True)
class Item:
    """One real input in the stream."""

    item_id: str
    text: str


@dataclasses.dataclass(frozen=True)
class FlowStep:
    """One event in the trajectory — the flow itself, recorded.

    An item's block is: arrival (the item enters the flow at its current
    position), then its zoom steps (the aligner continuing from the carried
    best), then the item's return question — the item ends in a question,
    never a summary.
    """

    index: int                 # position in the overall trajectory (0-based)
    kind: str                  # "arrival" (an item enters) | "zoom"
    item: str                  # the item_id this step belongs to
    direction: str             # "" (arrival) | SCALE_INWARD | SCALE_OUTWARD
    score: float               # the candidate's alignment score
    accepted: bool             # monotone non-worsening vs the carried best
    scale: int                 # the flow position this state sits at
    evidence: str              # "" when accepted; the honest rejection reason
    corruption: str            # "clean" | "corrupt: L1,…" — the audit result
    seed_shape: str            # the state's bounded seed, rendered
    question: Question | None  # the item's return question (arrivals only)
    new_against_input: bool    # arrival: question new vs the item's own input


@dataclasses.dataclass(frozen=True)
class FlowResult:
    """The flow's deliverable: the carried best state, the trajectory, and
    the energy summary. ``concluded`` is always False — the loop never
    concludes; it ends only by stream end or budget."""

    best: AlignState           # the carried best state — what the flow holds
    steps: tuple               # tuple[FlowStep, ...] — the trajectory, the flow
    items_processed: int
    zoom_steps: int            # total zoom steps executed (global counter g)
    acceptances: int           # accepted steps (arrivals + zooms)
    monotone: bool             # the accepted trajectory never worsened
    best_scale: int            # flow position of the best state
    questions: tuple           # tuple[Question, ...] — one per item, in order
    end_reason: str            # "stream_end" | "budget"
    budget: int | None
    per_item: int
    guarded: bool              # L3 clean on every arrival, zoom, and final state
    concluded: bool            # always False
    elapsed_ms: float

    def energy_summary(self) -> dict:
        return {
            "items_processed": self.items_processed,
            "zoom_steps": self.zoom_steps,
            "budget": self.budget,
            "end_reason": self.end_reason,
            "acceptances": self.acceptances,
            "monotone": self.monotone,
            "best_scale": self.best_scale,
            "best_score": round(self.best.score, 12),
            "questions_generated": len(self.questions),
            "questions_pairwise_distinct": _pairwise_distinct(self.questions),
            "guarded": self.guarded,
            "concluded": self.concluded,
        }


class FlowEmptyError(ValueError):
    """The flow refuses an empty stream: nothing to reduce (L2)."""


class FlowL3Violation(AlignL3Violation):
    """Raised if any state the flow would carry claims ∞0. Never happens
    honestly; the guard is total."""


# ---------------------------------------------------------------------------
# Helpers.
# ---------------------------------------------------------------------------
def _require_guard(conv, state: AlignState, where: str) -> None:
    findings = l3_guard(conv, state)
    if findings:
        raise FlowL3Violation(f"{where} claims ∞0: " + "; ".join(findings))


def _pairwise_distinct(questions: tuple) -> bool:
    tokens = [q.new_token for q in questions]
    return all(t != 0 for t in tokens) and len(set(tokens)) == len(tokens)


def _seed_shape(seed) -> str:
    return (f"size {seed.size} · depth {seed.depth} · openings {seed.openings} "
            f"· root {seed.root:x}")


def _preview(text: str, width: int = 52) -> str:
    one = " ".join(text.split())
    return one if len(one) <= width else one[: width - 1] + "…"


# ---------------------------------------------------------------------------
# The living loop.
# ---------------------------------------------------------------------------
def flow(conv, items, *, budget: int | None = 60, per_item: int = 3,
         max_atoms: int = MAX_ZOOM_ATOMS, step_cb=None) -> FlowResult:
    """Run the living loop over a sequence of real inputs.

    ``conv``      the converter derived from the Codex (``derive_converter``)
    ``items``     the stream: iterable of Item
    ``budget``    max zoom steps for the WHOLE flow (None = unbounded; the
                  flow then ends only by stream end)
    ``per_item``  zoom steps allowed per item (>= 0)
    ``max_atoms`` atom cap per canonization / zoom (bounded by law, I2)
    ``step_cb``   optional callback invoked after every recorded step (the
                  CLI uses it to render the flowing trace live)

    Raises FlowEmptyError when the stream is empty — the flow refuses to
    manufacture a current from nothing (L2). Raises FlowL3Violation if any
    state the flow would carry claims ∞0 (never happens honestly).
    """
    items = list(items)
    if not items:
        raise FlowEmptyError(
            "empty stream: nothing to reduce — the flow refuses to "
            "manufacture a current from nothing (L2)"
        )

    t0 = time.perf_counter()
    best: AlignState | None = None
    g = 0                        # global zoom counter — continues across items
    steps: list = []
    questions: list = []
    end_reason = "stream_end"
    processed = 0

    for item in items:
        processed += 1

        # -- arrival: the item enters the flow at its current position. The
        #    per-item chain: codex -> converter -> decoder -> compiler ->
        #    correction -> ALIGN -> ∞0'. The item's return question is derived
        #    from the item's own seed — genuinely new per item.
        stream = canonize(conv, item.text, max_atoms=max_atoms)
        st = _evaluate(conv, stream, scale=g)
        _require_guard(conv, st, f"item {item.item_id} arrival")
        accepted = best is None or st.score >= best.score - _EPS
        evidence = ""
        if not accepted:
            evidence = (f"non-improving: {st.score:.12f} < carried "
                        f"{best.score:.12f}")
        new_against = (
            st.question is not None
            and st.question.new_token not in st.trace.input_tokens
        )
        steps.append(FlowStep(
            index=len(steps), kind="arrival", item=item.item_id,
            direction="", score=st.score, accepted=accepted, scale=g,
            evidence=evidence, corruption=st.report.summary(),
            seed_shape=_seed_shape(st.seed), question=st.question,
            new_against_input=new_against,
        ))
        if accepted:
            best = st
        questions.append(st.question)
        if step_cb is not None:
            step_cb(steps[-1])

        # -- the zoom continues from the carried best state: inward
        #    (particle — finer α, deeper) and outward (whole — the field Ω),
        #    alternating by global position, across item boundaries.
        budget_exhausted = False
        for _ in range(per_item):
            if budget is not None and g >= budget:
                end_reason = "budget"
                budget_exhausted = True
                break
            direction = SCALE_INWARD if g % 2 == 0 else SCALE_OUTWARD
            candidate = _zoom(conv, best.stream, direction, level=g,
                              max_atoms=max_atoms)
            cand = _evaluate(conv, candidate, scale=g + 1)
            _require_guard(conv, cand,
                           f"item {item.item_id} zoom {direction} "
                           f"(scale {g + 1})")
            accepted = cand.score >= best.score - _EPS
            evidence = ""
            if not accepted:
                evidence = (f"non-improving: {cand.score:.12f} < "
                            f"best {best.score:.12f}")
            steps.append(FlowStep(
                index=len(steps), kind="zoom", item=item.item_id,
                direction=direction, score=cand.score, accepted=accepted,
                scale=g + 1, evidence=evidence,
                corruption=cand.report.summary(),
                seed_shape=_seed_shape(cand.seed), question=None,
                new_against_input=False,
            ))
            if accepted:
                best = cand
            g += 1
            if step_cb is not None:
                step_cb(steps[-1])
        if budget_exhausted:
            break

    assert best is not None
    # The flow guards its OWN output: the carried best must never claim ∞0.
    _require_guard(conv, best, "the flow's final carried state")

    accepted_scores = [s.score for s in steps if s.accepted]
    monotone = all(
        b >= a - _EPS for a, b in zip(accepted_scores, accepted_scores[1:])
    )
    return FlowResult(
        best=best,
        steps=tuple(steps),
        items_processed=processed,
        zoom_steps=g,
        acceptances=len(accepted_scores),
        monotone=monotone,
        best_scale=best.scale,
        questions=tuple(questions),
        end_reason=end_reason,
        budget=budget,
        per_item=per_item,
        guarded=True,
        concluded=False,
        elapsed_ms=(time.perf_counter() - t0) * 1000.0,
    )


# ---------------------------------------------------------------------------
# Input modes.
# ---------------------------------------------------------------------------
def collect_items(mode: str, *, path=None, split: str = "line",
                  stdin_text: str | None = None) -> list[Item]:
    """Gather the stream of real inputs in the three supported modes.

    mode "stdin" — one item per non-empty line of stdin (or ``stdin_text``)
    mode "file"  — one item per line (``split="line"``) or per blank-line
                   separated paragraph (``split="paragraph"``) of the file
    mode "dir"   — one item per ``.md`` file in the directory (sorted, top
                   level only)
    """
    if mode == "stdin":
        source = sys.stdin.read() if stdin_text is None else stdin_text
        lines = [ln.strip() for ln in source.splitlines() if ln.strip()]
        return [Item(f"line-{i:03d}", ln) for i, ln in enumerate(lines, 1)]
    if mode == "file":
        if path is None:
            raise ValueError("file mode requires a path")
        text = Path(path).read_text(encoding="utf-8")
        if split == "line":
            parts = [p.strip() for p in text.splitlines() if p.strip()]
            label = "line"
        elif split == "paragraph":
            parts = [p.strip() for p in re.split(r"\n[ \t]*\n", text)
                     if p.strip()]
            label = "para"
        else:
            raise ValueError(f"unknown split: {split!r} (line | paragraph)")
        return [Item(f"{label}-{i:03d}", p) for i, p in enumerate(parts, 1)]
    if mode == "dir":
        if path is None:
            raise ValueError("dir mode requires a path")
        root = Path(path)
        return [Item(f.name, f.read_text(encoding="utf-8"))
                for f in sorted(root.glob("*.md"))]
    raise ValueError(f"unknown mode: {mode!r} (stdin | file | dir)")


# ---------------------------------------------------------------------------
# Rendering — the legible flowing trace and the energy summary.
# ---------------------------------------------------------------------------
def _arrival_line(step: FlowStep) -> str:
    mark = "ACCEPTED" if step.accepted else "rejected"
    line = (f"  arrival   scale {step.scale:<2}  score {step.score:.12f}  "
            f"{mark:<8}  {step.seed_shape}  corruption: {step.corruption}")
    if step.evidence:
        line += f"  [{step.evidence}]"
    return line


def _zoom_line(step: FlowStep) -> str:
    mark = "ACCEPTED" if step.accepted else "rejected"
    arrow = "→in" if step.direction == SCALE_INWARD else "→out"
    line = (f"  zoom {arrow:<3}  scale {step.scale:<2}  score "
            f"{step.score:.12f}  {mark:<8}  {step.seed_shape}")
    if step.evidence:
        line += f"  [{step.evidence}]"
    return line


def _return_line(step: FlowStep) -> str:
    q = step.question
    newness = "genuinely new" if step.new_against_input else "CLAIMED NEW — L3!"
    return (f"  return    ∞0'  new_token={q.new_token}  ({newness})  "
            f"— the item ends in a question, never a summary")


def render_energy_summary(result: FlowResult) -> str:
    s = result.energy_summary()
    monotone_txt = ("yes — the flow's best score never fell" if s["monotone"]
                    else "NO — the flow worsened (bug)")
    lines = [
        "ENERGY SUMMARY — the flow, counted",
        f"  items processed      : {s['items_processed']}",
        f"  zoom steps           : {s['zoom_steps']}  (budget {s['budget']})  "
        f"flow ended: {s['end_reason']}",
        f"  monotone acceptances : {s['acceptances']} — {monotone_txt}",
        f"  best scale reached   : {s['best_scale']}",
        f"  best score           : {s['best_score']}",
        f"  carried best seed    : {_seed_shape(result.best.seed)}  "
        f"corruption: {result.best.report.summary()}",
        f"  questions generated  : {s['questions_generated']} — all derived, "
        f"pairwise distinct: {s['questions_pairwise_distinct']}",
        f"  L3 guard             : clean on every arrival, every zoom, and "
        f"the final carried state (guarded={result.guarded})",
        f"  concluded            : {result.concluded} — the loop ends only by "
        f"stream end or budget; it never concludes",
    ]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# CLI.
# ---------------------------------------------------------------------------
def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="flow.py",
        description="5QLN FLOW — the language as energy flow: a continuously "
                    "running streaming kernel (chain + STATEFUL aligner). "
                    "Input: stdin lines | file (line/paragraph) | dir of .md.",
    )
    parser.add_argument("--file", metavar="PATH",
                        help="input file: one item per line or paragraph")
    parser.add_argument("--split", choices=("line", "paragraph"),
                        default="line",
                        help="how to split a file into items (default: line)")
    parser.add_argument("--dir", metavar="PATH",
                        help="directory of .md files: one item per file")
    parser.add_argument("--budget", type=int, default=60, metavar="N",
                        help="max zoom steps for the whole flow (default: 60)")
    parser.add_argument("--per-item", type=int, default=3, metavar="N",
                        help="zoom steps per item (default: 3)")
    parser.add_argument("--max-atoms", type=int, default=MAX_ZOOM_ATOMS,
                        metavar="N", help="atom cap per canonization/zoom")
    args = parser.parse_args(argv)

    if args.file and args.dir:
        print("flow: give --file OR --dir, not both", file=sys.stderr)
        return 2
    mode = "dir" if args.dir else ("file" if args.file else "stdin")

    codex_text, is_recon = load_codex()
    conv = derive_converter(codex_text)
    nbytes = len(codex_text.encode("utf-8"))
    kernel_label = (f"{nbytes} bytes · reconstruction"
                    if is_recon else f"{nbytes} bytes · sealed")

    try:
        items = collect_items(mode, path=args.dir or args.file,
                              split=args.split)
    except OSError as exc:
        print(f"flow: cannot read input: {exc}", file=sys.stderr)
        return 2

    print("5QLN FLOW — the language as energy flow")
    print(f"kernel: {kernel_label} · items: {len(items)} · budget: "
          f"{args.budget} zoom steps · {args.per_item} per item")
    print("=" * 74)

    text_of = {it.item_id: it.text for it in items}
    item_no = 0
    pending = None

    def cb(step: FlowStep) -> None:
        nonlocal item_no, pending
        if step.kind == "arrival":
            if pending is not None:
                print(_return_line(pending))   # the previous item ends in its question
            item_no += 1
            print("")
            print(f"── item {item_no:03d} · {step.item} · "
                  f"“{_preview(text_of[step.item])}”")
            print(_arrival_line(step))
            pending = step
        else:
            print(_zoom_line(step))

    try:
        result = flow(conv, items, budget=args.budget,
                      per_item=args.per_item, max_atoms=args.max_atoms,
                      step_cb=cb)
    except FlowEmptyError as exc:
        print(f"FLOW REFUSED — {exc}", file=sys.stderr)
        return 2
    except FlowL3Violation as exc:
        print(f"FLOW VIOLATION — {exc}", file=sys.stderr)
        return 3

    if pending is not None:
        print(_return_line(pending))
    print("")
    print("=" * 74)
    print(render_energy_summary(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
