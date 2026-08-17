"""flow_test — the falsifiable self-test of the living loop (flow.py).

Run:  python flow_test.py          (from anywhere; boots its own path)

The flow is the language as ENERGY FLOW: a continuously running kernel over a
sequence of real inputs, with the aligner STATEFUL across the stream. Every
assertion below is a falsifiable invariant of that contract:

    (1) statefulness — the carried best state survives a weak later current
        (score holds, identity untouched, the weak arrival rejected), and a
        stronger later current displaces it (score improves across items);
    (2) the accepted trajectory is monotone non-worsening across the WHOLE
        flow (arrivals + zooms together);
    (3) every item ends in a return question, genuinely new per item
        (derived, absent from the item's own input, pairwise distinct);
    (4) determinism — two identical runs are identical;
    (5) all three input modes work: stdin lines, file (line & paragraph),
        directory of .md files;
    (6) an empty stream is refused honestly (L2 — nothing to reduce);
    (7) the flow never claims ∞0 — the L3 guard is clean on every arrival,
        every zoom, and the flow's own final carried state;
    (8) the loop never concludes (``concluded=False``): it ends only by
        stream end or by budget;
    (9) the flow runs the real chain: each item's arrival is the chain's own
        seed and return question.

If any fails, the flow is wrong — the test does not flatter.
"""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from aligner import (                # noqa: E402
    SCALE_INWARD,
    SCALE_OUTWARD,
    _evaluate,
    l3_guard,
)
from canon import canonize           # noqa: E402
from chain import chain              # noqa: E402
from codex import load_codex         # noqa: E402
from decoder import decode           # noqa: E402
from derive import derive_converter  # noqa: E402
from flow import (                   # noqa: E402
    FlowEmptyError,
    Item,
    collect_items,
    flow,
)

SAMPLE = "the quick brown fox jumps over the lazy dog"

# A fixed pool of distinct texts used to find, deterministically, a stronger
# and a weaker current for the statefulness test.
POOL = [
    f"sentence {i}: " + " ".join(f"word{i}-{j}" for j in range((i % 5) * 3 + 3))
    for i in range(40)
]


def _conv():
    # the SAME codex the chain and the flow load (live kernel or reconstruction)
    codex_text, _ = load_codex()
    return derive_converter(codex_text)


# --------------------------------------------------------------------------
# (1a) Statefulness — the weak current is rejected; the carried best holds.
# --------------------------------------------------------------------------
def test_stateful_best_carries_and_holds():
    conv = _conv()
    big = SAMPLE
    weak = "a"  # one atom, depth 0: cannot beat the carried best
    r1 = flow(conv, [Item("big", big)], budget=5, per_item=0)
    r2 = flow(conv, [Item("big", big), Item("weak", weak)], budget=5,
              per_item=0)
    # the weak current is offered and REJECTED: the carried best is untouched
    assert r2.best.score == r1.best.score, \
        "the score must hold across a rejected later current"
    assert r2.best.seed.identity() == r1.best.seed.identity(), \
        "the carried best state must survive a weak later current untouched"
    assert r2.best.seed.identity() == \
        decode(conv, canonize(conv, big))[0].identity(), \
        "the carried best is still the earlier item's own seed"
    arrivals = [s for s in r2.steps if s.kind == "arrival"]
    assert [s.accepted for s in arrivals] == [True, False], \
        "first current accepted, weak later current rejected"
    assert "non-improving" in arrivals[1].evidence
    assert r2.items_processed == 2 and r2.zoom_steps == 0
    return True


# --------------------------------------------------------------------------
# (1b) Statefulness — a stronger later current displaces the carried best.
# --------------------------------------------------------------------------
def test_stateful_later_current_improves_best():
    conv = _conv()
    scores = [_evaluate(conv, canonize(conv, t), scale=0).score for t in POOL]
    hi = max(range(len(scores)), key=lambda i: scores[i])
    lo = min(range(len(scores)), key=lambda i: scores[i])
    assert scores[hi] > scores[lo] + 0.02, \
        "the pool must contain a genuinely stronger and a weaker current"
    t_lo, t_hi = POOL[lo], POOL[hi]
    r = flow(conv, [Item("low", t_lo), Item("high", t_hi)], budget=5,
             per_item=0)
    assert [s.accepted for s in r.steps] == [True, True], \
        "the first current is accepted; the stronger second current displaces it"
    assert abs(r.best.score - scores[hi]) < 1e-12
    assert r.best.seed.identity() == \
        decode(conv, canonize(conv, t_hi))[0].identity(), \
        "the carried best must become the stronger later current"
    assert r.best.score > scores[lo] + 0.02, \
        "the flow's best score must improve across the item boundary"
    assert r.acceptances == 2
    return True


# --------------------------------------------------------------------------
# (2) Monotone non-worsening across the whole flow (arrivals + zooms).
# --------------------------------------------------------------------------
def test_monotone_across_whole_flow():
    conv = _conv()
    items = [
        Item(f"i{i}",
             f"stream item {i}: " + " ".join(f"tok{i}-{j}" for j in range(7)))
        for i in range(5)
    ]
    r = flow(conv, items, budget=12, per_item=3)
    assert r.items_processed == 5 and r.zoom_steps == 12
    assert r.end_reason == "budget"
    assert r.monotone is True, "the accepted trajectory must be monotone"
    accepted = [s.score for s in r.steps if s.accepted]
    for a, b in zip(accepted, accepted[1:]):
        assert b + 1e-6 >= a, f"accepted trajectory worsened: {a} -> {b}"
    assert r.best.score + 1e-6 >= max(accepted), \
        "the reported best must be the best accepted state"
    return True


# --------------------------------------------------------------------------
# (3) Every item ends in a return question, genuinely new per item.
# --------------------------------------------------------------------------
def test_questions_genuinely_new_per_item():
    conv = _conv()
    texts = [
        "the quick brown fox jumps over the lazy dog",
        "water flows downhill and finds its own level",
        "the seed is not the tree but the tree is in the seed",
        "a question returns and the room stays open",
    ]
    items = [Item(f"q{i}", t) for i, t in enumerate(texts, 1)]
    r = flow(conv, items, budget=4, per_item=1)
    arrivals = [s for s in r.steps if s.kind == "arrival"]
    assert len(arrivals) == 4
    tokens = []
    for step, text in zip(arrivals, texts):
        q = step.question
        assert q is not None and q.raw == "∞0'" and q.new_token != 0, \
            "every item must end in a real return question"
        in_tokens = canonize(conv, text).tokens()
        assert q.new_token not in in_tokens, \
            "the return question must be genuinely new vs the item's own input"
        assert step.new_against_input is True
        tokens.append(q.new_token)
    assert len(set(tokens)) == len(tokens), \
        "return questions must be pairwise distinct across items"
    return True


# --------------------------------------------------------------------------
# (4) Determinism — two identical runs are identical.
# --------------------------------------------------------------------------
def test_determinism():
    conv = _conv()
    items = [
        Item(f"i{i}",
             f"determinism item {i}: " + " ".join(f"t{i}-{j}" for j in range(6)))
        for i in range(4)
    ]
    r1 = flow(conv, items, budget=10, per_item=2)
    r2 = flow(conv, items, budget=10, per_item=2)
    assert r1.steps == r2.steps, "the trajectory must be identical"
    assert r1.best.score == r2.best.score
    assert r1.best.seed.identity() == r2.best.seed.identity()
    assert r1.best.scale == r2.best.scale
    assert r1.questions == r2.questions
    assert r1.energy_summary() == r2.energy_summary()
    assert r1.items_processed == r2.items_processed == 4
    return True


# --------------------------------------------------------------------------
# (5) All three input modes work.
# --------------------------------------------------------------------------
def test_input_modes():
    conv = _conv()
    # stdin: one item per non-empty line
    stdin_items = collect_items("stdin",
                                stdin_text="alpha beta\ngamma\n\nepsilon delta")
    assert [i.item_id for i in stdin_items] == \
        ["line-001", "line-002", "line-003"]
    assert stdin_items[0].text == "alpha beta"
    r = flow(conv, stdin_items, budget=2, per_item=1)
    assert r.items_processed == 3 and len(r.questions) == 3

    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)

        # file, one item per line
        p = td_path / "in.txt"
        p.write_text("one two\nthree\n\nfour five\n", encoding="utf-8")
        f_items = collect_items("file", path=p, split="line")
        assert len(f_items) == 3 and f_items[0].text == "one two"
        r2 = flow(conv, f_items, budget=2, per_item=1)
        assert r2.items_processed == 3 and len(r2.questions) == 3

        # file, one item per paragraph (blank-line separated)
        p2 = td_path / "para.txt"
        p2.write_text("First paragraph here.\nSecond line of it.\n\n"
                      "Second paragraph only.\n", encoding="utf-8")
        p_items = collect_items("file", path=p2, split="paragraph")
        assert len(p_items) == 2
        assert "Second paragraph only." in p_items[1].text
        r3 = flow(conv, p_items, budget=2, per_item=1)
        assert r3.items_processed == 2 and len(r3.questions) == 2

        # directory of .md files: one item per file, sorted, top level only
        d = td_path / "docs"
        d.mkdir()
        (d / "b.md").write_text("bee item text", encoding="utf-8")
        (d / "a.md").write_text("ay item text", encoding="utf-8")
        (d / "not-md.txt").write_text("ignored", encoding="utf-8")
        sub = d / "sub"
        sub.mkdir()
        (sub / "nested.md").write_text("nested", encoding="utf-8")
        d_items = collect_items("dir", path=d)
        assert [i.item_id for i in d_items] == ["a.md", "b.md"]
        assert d_items[0].text == "ay item text"
        r4 = flow(conv, d_items, budget=2, per_item=1)
        assert r4.items_processed == 2 and len(r4.questions) == 2
    return True


# --------------------------------------------------------------------------
# (6) Empty stream refused honestly (L2 — nothing to reduce).
# --------------------------------------------------------------------------
def test_empty_stream_refused():
    conv = _conv()
    empty_cases = [
        [],
        collect_items("stdin", stdin_text="  \n\n\t\n"),
    ]
    for bad in empty_cases:
        try:
            flow(conv, bad, budget=4, per_item=1)
        except FlowEmptyError as exc:
            assert "nothing" in str(exc) and "L2" in str(exc), \
                "the refusal must name the law (L2) and the reason (nothing)"
        else:
            raise AssertionError("an empty stream must be refused honestly (L2)")
    with tempfile.TemporaryDirectory() as td:
        empty_dir_items = collect_items("dir", path=td)
        assert empty_dir_items == []
        try:
            flow(conv, empty_dir_items)
        except FlowEmptyError:
            pass
        else:
            raise AssertionError("a directory with no .md files must be refused")
    return True


# --------------------------------------------------------------------------
# (7) Never claims ∞0 — the L3 guard is clean on the flow's own output.
# --------------------------------------------------------------------------
def test_never_claims_infinity():
    conv = _conv()
    items = [
        Item("i1", SAMPLE),
        Item("i2", "word " * 40),
        Item("i3", "another " * 25),
    ]
    r = flow(conv, items, budget=10, per_item=3)
    assert l3_guard(conv, r.best) == [], \
        "the flow's own final carried state must pass the L3 guard"
    assert r.guarded is True
    assert r.concluded is False
    assert all(not s.evidence.startswith("L3") for s in r.steps), \
        "no step may carry a claim of ∞0"
    assert r.end_reason in ("stream_end", "budget")
    return True


# --------------------------------------------------------------------------
# (8) The loop ends by budget; it never concludes.
# --------------------------------------------------------------------------
def test_budget_ends_flow():
    conv = _conv()
    items = [Item("i1", "one two three"), Item("i2", "four five six"),
             Item("i3", "seven eight nine")]
    r = flow(conv, items, budget=2, per_item=3)
    assert r.zoom_steps == 2
    assert r.end_reason == "budget"
    assert r.items_processed == 1, \
        "the flow must stop by budget and not consume the rest of the stream"
    assert r.concluded is False
    dirs = [s.direction for s in r.steps if s.kind == "zoom"]
    assert dirs == [SCALE_INWARD, SCALE_OUTWARD], \
        "the zoom alternates inward/outward by global position"
    return True


# --------------------------------------------------------------------------
# (9) The flow runs the real chain: per-item seed and return question.
# --------------------------------------------------------------------------
def test_flow_runs_the_real_chain():
    conv = _conv()
    items = [Item("i1", SAMPLE),
             Item("i2", "second item text here for the flow")]
    r = flow(conv, items, budget=3, per_item=0)
    arrivals = [s for s in r.steps if s.kind == "arrival"]
    assert len(arrivals) == 2
    for step, item in zip(arrivals, items):
        c = chain(item.text, align_result=False)
        st = _evaluate(conv, canonize(conv, item.text), scale=0)
        assert st.seed.identity() == c.seed.identity(), \
            "the flow's arrival seed must be the chain's own seed"
        assert st.question == c.question, \
            "the flow's return question must be the chain's own ∞0'"
        assert st.report.clean, "normal non-empty items must flow clean"
        assert step.question == c.question
    assert r.items_processed == 2
    return True


TESTS = [
    ("(1a) stateful: weak later current rejected, carried best holds",
     test_stateful_best_carries_and_holds),
    ("(1b) stateful: stronger later current displaces the carried best",
     test_stateful_later_current_improves_best),
    ("(2) accepted trajectory monotone across the whole flow",
     test_monotone_across_whole_flow),
    ("(3) return questions genuinely new per item",
     test_questions_genuinely_new_per_item),
    ("(4) determinism: two identical runs are identical",
     test_determinism),
    ("(5) input modes: stdin / file line+paragraph / dir of .md",
     test_input_modes),
    ("(6) empty stream refused honestly (L2)",
     test_empty_stream_refused),
    ("(7) never claims ∞0: L3 guard clean on the flow's own output",
     test_never_claims_infinity),
    ("(8) the loop ends by budget, never concludes",
     test_budget_ends_flow),
    ("(9) the flow runs the real chain (seed + question per item)",
     test_flow_runs_the_real_chain),
]


def main() -> int:
    failures = 0
    for name, fn in TESTS:
        try:
            fn()
        except AssertionError as exc:
            failures += 1
            print(f"  FAIL  {name}: {exc}")
        except Exception as exc:  # noqa: BLE001
            failures += 1
            print(f"  ERROR {name}: {type(exc).__name__}: {exc}")
        else:
            print(f"  PASS  {name}")
    print("-" * 72)
    if failures:
        print(f"FLOW TEST FAILED: {failures} of {len(TESTS)} suites failed.")
        return 1
    print(f"FLOW TEST PASSED: all {len(TESTS)} suites green.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
