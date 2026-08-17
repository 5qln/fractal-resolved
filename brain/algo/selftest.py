"""selftest — the falsifiable self-test of the universal 5QLN chain.

Run:  python selftest.py          (from anywhere; boots its own path)

Every assertion below is a falsifiable invariant of the algorithm. If any
fails, the algorithm (or the Codex it derived from) is wrong — the test does
not flatter. Expected output shape for the tiny sample is pinned to concrete
values (size, depth, openings, root) so the test cannot pass vacuously.

The test suite is the proof-of-life the task asked for: a tiny sample input
and its expected output shape, plus the corruption battery (L1-L4, V∅) that
proves the correction layer catches each failure mode generically.
"""

from __future__ import annotations

import dataclasses
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from canon import Atom, AtomStream, canonize          # noqa: E402
from chain import chain                               # noqa: E402
from codex import RECONSTRUCTED_CODEX, load_codex, seal, verify_codex  # noqa: E402
from compiler import compile_stream                   # noqa: E402
from correction import Question, correct              # noqa: E402
from decoder import decode                            # noqa: E402
from derive import P, derive_converter                # noqa: E402

SAMPLE = "the quick brown fox jumps over the lazy dog"
SAMPLES = {
    "sentence": SAMPLE,
    "codex": RECONSTRUCTED_CODEX,
    "hebrew": "שלום עולם זהו מבחן",
    "corpus": {"README.md": "# demo\nhello world", "src/app.py": "def main():\n    return 42"},
    "conversation": [{"speaker": "a", "text": "hi"}, {"speaker": "b", "text": "hello"}],
    "bytes": b"\x00\x01hello",
    "nested": [["a", "b"], ["c"], []],
    "empty": "",
}


def _identity_roundtrip(conv, stream):
    """decode(compile(decode(x))) must equal decode(x) — invariant I1."""
    seed, _ = decode(conv, stream)
    out = compile_stream(conv, seed)
    seed2, _ = decode(conv, out)
    return seed, seed2


# --------------------------------------------------------------------------
# 1. Codex shape: nine lines, required markers, stable seal.
# --------------------------------------------------------------------------
def test_codex_shape():
    codex_text, is_recon = load_codex()
    ok, problems = verify_codex(codex_text, require_217=False)
    assert ok, problems
    lines = codex_text.rstrip("\n").split("\n")
    assert len(lines) == 9, f"9 lines required, got {len(lines)}"
    assert seal(codex_text) == seal(codex_text), "seal must be deterministic"
    nbytes = len(codex_text.encode("utf-8"))
    print(f"    [info] codex bytes = {nbytes} (reconstruction={is_recon}); "
          f"published kernel = 217 bytes")
    return True


# --------------------------------------------------------------------------
# 2. I0 — the Codex is in the domain of its own decoder (decoder ≡ encoded),
#    and its seed is stable: decode(codex) twice is identical.
# --------------------------------------------------------------------------
def test_codex_fixed_point():
    conv = derive_converter(RECONSTRUCTED_CODEX)
    stream = canonize(conv, RECONSTRUCTED_CODEX)
    s1, _ = decode(conv, stream)
    s2, _ = decode(conv, canonize(conv, RECONSTRUCTED_CODEX))
    assert s1.identity() == s2.identity(), "decode(codex) must be stable"
    assert s1.codex_seal == conv.codex_seal, "the seed carries the Codex's own seal"
    return True


# --------------------------------------------------------------------------
# 3. I1 — seed ≡ expansion: decode(compile(decode(x))) == decode(x), for
#    every input type (I5 universality).
# --------------------------------------------------------------------------
def test_idempotence_and_universality():
    conv = derive_converter(RECONSTRUCTED_CODEX)
    for name, sample in SAMPLES.items():
        stream = canonize(conv, sample)
        seed, seed2 = _identity_roundtrip(conv, stream)
        assert seed.identity() == seed2.identity(), \
            f"I1 violated for input {name!r}: {seed.identity()} != {seed2.identity()}"
    return True


# --------------------------------------------------------------------------
# 4. I2 — the seed is bounded regardless of input size.
# --------------------------------------------------------------------------
def test_bounded_seed():
    conv = derive_converter(RECONSTRUCTED_CODEX)
    big = "word " * 5000
    stream = canonize(conv, big)
    seed, _ = decode(conv, stream)
    assert seed.size == 5000
    assert len(repr(seed)) <= 4096, f"seed too large: {len(repr(seed))} bytes"
    return True


# --------------------------------------------------------------------------
# 5. Tiny sample — pinned expected output shape (falsifiable, not vacuous).
# --------------------------------------------------------------------------
def test_tiny_sample_shape():
    # Derive expectations from the SAME codex the chain loads, so the test
    # stays self-consistent whether the real kernel.txt is present or not.
    codex_text, _ = load_codex()
    conv = derive_converter(codex_text)
    result = chain(SAMPLE)
    words = SAMPLE.split()
    assert result.seed.size == 9, "the 9 words contract to size 9"
    assert result.seed.depth == 2, "ceil(log_5 9) == 2"
    assert result.seed.openings == 4, "fold uses 4 ∞0 fillers for 9 atoms"
    expected_root = sum(conv.token_of(w) for w in words) % P
    assert result.seed.root == expected_root, "root == Σ tokens mod p"
    assert len(result.reconstruction.atoms) == 9, "expansion has exactly seed.size atoms"
    assert result.report.clean, f"sample must be clean, got {result.report.summary()}"
    assert result.question.raw == "∞0'", "the return question marker"
    assert result.question.new_token != 0, "the return question must be a real opening"
    assert result.question.new_token not in result.trace.input_tokens, \
        "the return question must be genuinely new (derived, not copied)"
    assert result.corrected is False, "clean run needs no correction"
    # decode(compile(decode(x))) == decode(x) on the sample's own pipeline
    seed, _ = decode(conv, canonize(conv, SAMPLE))
    seed2, _ = decode(conv, result.reconstruction)
    assert seed.identity() == seed2.identity(), "chain reconstruction ≡ seed"
    return True


# --------------------------------------------------------------------------
# 6. Corruption battery — L1, L2, L3, L4, V∅ each caught generically.
# --------------------------------------------------------------------------
def test_corruption_battery():
    conv = derive_converter(RECONSTRUCTED_CODEX)
    stream = canonize(conv, SAMPLE)
    seed, trace = decode(conv, stream)
    out = compile_stream(conv, seed)
    out_seed, _ = decode(conv, out)
    q = Question(conv.question_token(seed), "∞0'")

    # baseline: everything clean
    base = correct(conv, seed, trace, stream, out, out_seed, q)
    assert base.clean, f"baseline must be clean, got {base.summary()}"

    # L1 — an answer inserted into the contraction (trace mix violation)
    levels = tuple(
        tuple(
            dataclasses.replace(node, token=(node.token + 1) % conv.p)
            if node.token == seed.root else node
            for node in lvl
        )
        for lvl in trace.levels
    )
    bad_trace = dataclasses.replace(trace, levels=levels)
    r = correct(conv, seed, bad_trace, stream, out, out_seed, q)
    assert "L1" in r.codes(), f"L1 (close) not caught: {r.summary()}"

    # L1 — root drift in the expansion (an answer inserted into the output)
    foreign = out.atoms[:-1] + (Atom((999,), 777, "foreign"),)
    out_foreign = AtomStream(foreign, source_type="reconstruction")
    out_seed_foreign, _ = decode(conv, out_foreign)
    r = correct(conv, seed, trace, stream, out_foreign, out_seed_foreign, q)
    assert "L1" in r.codes(), f"L1 (root drift) not caught: {r.summary()}"

    # L2 — over-generation beyond the budget (a 0-token atom keeps the root,
    #        so L1 stays silent and L2 alone fires)
    extra = AtomStream(out.atoms + (Atom((999,), 0, "…", ""),), source_type="reconstruction")
    out_seed_extra, _ = decode(conv, extra)
    r = correct(conv, seed, trace, stream, extra, out_seed_extra, q)
    assert "L2" in r.codes(), f"L2 (generate) not caught: {r.summary()}"

    # L2 — empty input: the language refuses to manufacture from nothing
    estream = canonize(conv, "")
    eseed, etrace = decode(conv, estream)
    eout = compile_stream(conv, eseed)
    eout_seed, _ = decode(conv, eout)
    eq = Question(conv.question_token(eseed), "∞0'")
    r = correct(conv, eseed, etrace, estream, eout, eout_seed, eq)
    assert "L2" in r.codes(), f"L2 (empty input) not caught: {r.summary()}"

    # L3 — an undeclared ∞0 atom: unknown claimed as known
    stream3 = AtomStream(stream.atoms + (Atom((999,), 0, "∞0", ""),))
    seed3, trace3 = decode(conv, stream3)
    out3 = compile_stream(conv, seed3)
    out_seed3, _ = decode(conv, out3)
    q3 = Question(conv.question_token(seed3), "∞0'")
    r = correct(conv, seed3, trace3, stream3, out3, out_seed3, q3)
    assert "L3" in r.codes(), f"L3 (claim) not caught: {r.summary()}"

    # L3 — the return question claims newness that is already in the input
    stolen = next(iter(trace.input_tokens))
    q_fake = Question(stolen, "∞0'")
    r = correct(conv, seed, trace, stream, out, out_seed, q_fake)
    assert "L3" in r.codes(), f"L3 (false newness) not caught: {r.summary()}"

    # L4 — form without current: structure kept, content stripped
    blank = dataclasses.replace(seed, salient=())
    r = correct(conv, blank, trace, stream, out, out_seed, q)
    assert "L4" in r.codes(), f"L4 (perform) not caught: {r.summary()}"

    # L4 — the recorded current does not match the input (digest drift)
    bad_digest = dataclasses.replace(trace, input_digest="deadbeef")
    r = correct(conv, seed, bad_digest, stream, out, out_seed, q)
    assert "L4" in r.codes(), f"L4 (digest drift) not caught: {r.summary()}"

    # V∅ — no return question: the run returned a closed summary
    r = correct(conv, seed, trace, stream, out, out_seed, None)
    assert "V∅" in r.codes(), f"V∅ not caught: {r.summary()}"

    # V∅ — an empty question is no opening at all
    r = correct(conv, seed, trace, stream, out, out_seed, Question(0, ""))
    assert "V∅" in r.codes(), f"V∅ (empty question) not caught: {r.summary()}"
    return True


# --------------------------------------------------------------------------
# 7. Chain-level honesty: auto-correction and the empty-input refusal.
# --------------------------------------------------------------------------
def test_chain_honesty():
    clean = chain(SAMPLE)
    assert clean.report.clean and clean.corrected is False
    empty = chain("")
    assert "L2" in empty.report.codes(), \
        "the chain must refuse to manufacture from an empty input (L2)"
    assert empty.corrected is False, \
        "empty-input L2 cannot be corrected away — it stands, honestly"
    return True


TESTS = [
    ("codex shape (9 lines, markers, seal)", test_codex_shape),
    ("I0 fixed point (decode(codex) stable, self-sealed)", test_codex_fixed_point),
    ("I1 seed ≡ expansion + I5 universality (all input types)", test_idempotence_and_universality),
    ("I2 bounded seed (5000 atoms -> <4KB)", test_bounded_seed),
    ("tiny sample: pinned output shape", test_tiny_sample_shape),
    ("corruption battery L1-L4, V∅", test_corruption_battery),
    ("chain honesty (clean run, empty-input L2 refusal)", test_chain_honesty),
]


def demo() -> None:
    """Show the chain live on the tiny sample."""
    result = chain(SAMPLE)
    print("=" * 72)
    print("DEMO — the universal 5QLN chain on a tiny sample")
    print("=" * 72)
    print(f"  input            : {SAMPLE!r}")
    print(f"  codex bytes      : {result.meta['codex_bytes']} "
          f"(reconstruction={result.meta['codex_is_reconstruction']})")
    print(f"  seed.root        : {result.seed.root}")
    print(f"  seed.digest      : {result.seed.digest[:16]}…")
    print(f"  seed.size/depth  : {result.seed.size} atoms, depth {result.seed.depth}, "
          f"openings {result.seed.openings}")
    print(f"  seed.salient     : {[raw for _, raw in result.seed.salient][:9]}")
    print(f"  reconstruction   : {result.reconstruction.text()[:120]}…")
    print(f"  correction       : {result.report.summary()}")
    for f in result.report.findings:
        print(f"    {f.code:<3} {f.name:<10} clean={f.ok}")
    print(f"  return question  : {result.question.raw} "
          f"(new_token={result.question.new_token})")
    print(f"  auto-correction  : {result.corrected}")
    print(f"  elapsed          : {result.meta['elapsed_ms']} ms")


def main() -> int:
    demo()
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
        print(f"SELFTEST FAILED: {failures} of {len(TESTS)} suites failed.")
        return 1
    print(f"SELFTEST PASSED: all {len(TESTS)} suites green.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
