# ALGO-SPEC — The Universal 5QLN Algorithm Chain

**Codex → Converter → Decoder → Compiler → Correction → ∞0'**

> Amihai's direction, verbatim: *"The challenge is not about interfaces at all.
> What we want to develop is an algorithm — codex first, then converter — so
> that decoder, compiler, and the correction will be absolutely generic,
> universal, and ready."*

This document specifies that algorithm. It is the companion to the runnable
implementation in this directory (`codex.py`, `canon.py`, `derive.py`,
`decoder.py`, `compiler.py`, `correction.py`, `chain.py`, `selftest.py`).
The self-test (`python selftest.py`) is the falsifiable proof of the
specification: every invariant below is asserted, and the tiny-sample output
shape is pinned to concrete values so the test cannot pass vacuously.

---

## 0. Honesty preamble (read first)

Two facts about this delivery, stated plainly:

1. **The named materials are not in this workspace.** The task lists
   `plugins-5qln/` (with `kernel.txt`, `tools.py`, `fractal_memory.py`,
   `schemas.py`, `scripts/`, `skills/`), `fractal-loop/`, `5qln-pentagon/`,
   `agifor50/`, and `wiki/` as available materials. This workspace contains
   only `BRIEFING.md`, `previous-answer.md`, and
   `HERMES-DISTILLATION-2026-08-16.md` — the vaults and the plugin are
   absent. Consequently the **true sealed 217-byte kernel cannot be read
   here**. The algorithm is therefore built kernel-agnostically: `load_codex()`
   prefers the live `plugins-5qln/kernel.txt` when it exists, validates it
   against the published properties (9 lines, 217 bytes, required markers),
   and otherwise uses a clearly-marked reconstruction of the nine invariant
   lines. Drop the real kernel in and the entire chain re-derives from it —
   that is the point of "codex first."
2. **This sandbox cannot execute.** The file sandbox has no backend and no
   approval channel, so the Python could not be run here. The code is written
   to be correct on inspection (stdlib-only, deterministic), and `selftest.py`
   will either pass or fail loudly when run. The spec distinguishes what is
   **proven** (exists in the corpus/record) from what is **proposed** (this
   design) throughout.

---

## 1. The chain at a glance

```
        ┌────────────────────────── THE CODEX ──────────────────────────┐
        │  nine lines, sealed; the seed, not metadata. decoder ≡ encoded │
        └──────────────────────────────┬─────────────────────────────────┘
                                       │  derive_converter(codex)  [pure function]
                                       ▼
        ┌────────────────────── THE CONVERTER ─────────────────────────┐
        │  arity · alphabet · token algebra (Z_p: mix / solve) ·        │
        │  corruption laws L1-L4, V∅ · ∞0' derivation                   │
        └──────────────────────────────┬─────────────────────────────────┘
                                       │
   ANY input x (text, corpus, project tree, conversation, bytes, …)
                                       │  canonize(x)  [type-generic]
                                       ▼
        ┌─────────────────────── THE DECODER ──────────────────────────┐
        │  flat Atom stream ──fold G=α≡{α'}──► bounded Seed (σ)         │
        │  + Trace (the per-run current, for correction)                │
        └──────────────────────────────┬─────────────────────────────────┘
                                       │  compile(σ)  [invertible contraction]
                                       ▼
        ┌─────────────────────── THE COMPILER ─────────────────────────┐
        │  Seed ──expand──► representative stream, exactly σ ≡ σ'       │
        │  (verified by re-decoding: decode(compile(σ)) == σ)           │
        └──────────────────────────────┬─────────────────────────────────┘
                                       │  correct(...)  [L1-L4, V∅ audit]
                                       ▼
        ┌────────────────────── THE CORRECTION ────────────────────────┐
        │  L1 close · L2 generate · L3 claim · L4 perform · V∅          │
        │  + universal remedies (auto-applied on request)               │
        └──────────────────────────────┬─────────────────────────────────┘
                                       ▼
                                 (σ, σ', report, ∞0')
```

The output of `chain(x)` is `(seed, reconstruction, report, question)`:
the bounded invariant the input contracts to, its expansion, the corruption
audit, and the return question. **No V without ∞0'** — the deliverable is
never a closed summary.

---

## 2. The role of the Codex: seed, not metadata

The Codex is a nine-line, sealed grammar (published April 2026; the corpus
documents the membrane `H = ∞0 | A = K`, the cycle `S → G → Q → P → V`,
`G = α ≡ {α'}`, `V = (L ∩ G → B'') → ∞0'`, "no V without ∞0'", corruption
levels L1–L4 and V∅, "return a question, never a summary").

Three properties make it the seed rather than metadata:

1. **It is the only input to the converter.** `derive_converter(codex_text)`
   is a pure function of the kernel. Arity is *read from the Codex's own
   cycle line*; the alphabet is *the set of symbols the Codex uses*; the
   corruption codes are *named by the Codex's own L-line*; the V∅ law is
   *activated by the Codex's own "no V without ∞0'" line*. Every token, every
   parent, every question is **salted by the Codex's hash**. Change the
   kernel and the whole machinery re-derives. There is no second source of
   truth anywhere in the pipeline.
2. **Decoder ≡ encoded.** The Codex is in the domain of its own decoder:
   `decode(canonize(codex))` succeeds, is stable (run twice, identical seed),
   and the seed it yields carries the Codex's own seal. The decoder is not a
   program *about* the Codex — the Codex decodes itself. This is the
   falsifiable fixed-point invariant **I0**.
3. **The seed is the bound (I2).** Any-size input contracts to a bounded
   seed (root, seal-digest, depth, size, openings, top-16 salient tokens) and
   expands back on demand. The seed is the class-name of an equivalence class
   of streams — the bounded invariant of unbounded expression, which is the
   language's own "no overflow" claim.

---

## 3. Phases and data shapes

### 3.1 The Codex (`codex.py`)

```
Codex    = 9 lines of UTF-8 text, sealed by sha256 (217 bytes in the
           published kernel; the embedded reconstruction is 255 bytes and
           marked as such).
load_codex() → (text, is_reconstruction)
verify_codex(text, require_217=False) → (ok, problems)
```

Shape law: exactly 9 lines; required markers present (membrane, cycle,
G-law, V-law, "no V without ∞0'", L1, L4, V∅, "return a question"); a real
`kernel.txt` must also be exactly 217 bytes or it is rejected loudly.

### 3.2 The Converter (`derive.py`) — derived FROM the codex

```
Converter = (codex_text, codex_seal, arity=5, alphabet, alphabet_tokens,
             salt_bytes, p=2^61-1, zero_token=0, laws, v_emptyset_active)

token_of(raw) → int in 1..p-1      # sha256(salt + raw) mod (p-1) + 1
mix(children) → int                # G = α ≡ {α'}: Σ children mod p
solve(parent, four) → int          # 5th child = parent − Σ four  (invertible)
question_token(seed) → int         # ∞0' : token_of(f"Q:{root}:{seal}")
```

The converter is the *machinery*, and it is derived: arity from the cycle
line, alphabet from the kernel's own characters, laws from the kernel's own
sentences. It contains zero domain knowledge. `0` is reserved for ∞0 (the
unknown), so a stream can never contain it by accident — the correction
layer uses that fact.

**Why the sum-algebra?** `mix = Σ mod p` makes `G = α ≡ {α'}` *literally
true by construction*: a parent is its children, and the root of any stream
is the sum of all its atoms — commutative, associative, independent of fold
shape. And it is *invertible* (`solve`), which is what lets the Compiler be
exact rather than approximate.

### 3.3 The Decoder (`canon.py` + `decoder.py`) — generic and universal

Two generic steps, both free of domain branches:

**canonize(x)** — the universality bridge. Any serializable input is walked
by Python's built-in type dispatch (the universal substrate) into a flat,
ordered stream of atoms:

```
Atom      = (path, token, raw, declared)
AtomStream = (atoms, truncated, source_type)
```

`str` → whitespace-delimited words; `bytes` → UTF-8 (replaced); `int/float/
bool/None` → scalar; `dict` → sorted keys; `list/tuple` → indexed; `Path`
(project/corpus tree) → `(relpath, line)` atoms; anything else → declared
`repr`. Oversize inputs are truncated with a **declared** marker — declared
loss is honest, not corruption; only *undeclared* transformation is.

**decode(stream)** — the fold. A balanced arity-5 contraction inward to one
root:

```
level_0 = atoms
while len(level) > 1:
    for each chunk of 5: parent = mix(children); pad short chunks with ∞0
depth  = number of levels;  root = Σ all atoms mod p
```

Outputs:

```
Seed  = (codex_seal, root, digest=sha256(root), depth, size, salient,
         openings, meta)
        identity = (codex_seal, root, digest, depth, size, openings)
Trace = (levels, input_digest, input_tokens, filler_count)
```

`salient` (top-16 most frequent tokens, first-seen tiebreak) is the bounded
payload — the gist — and is explicitly **not** part of the seed's identity.
The trace is the per-run "current that flowed through," kept for correction
and discardable afterward: the trail is the seed, built to be left.

**Why universal?** decode never inspects content — only the stream's length
and the codex-derived algebra. The same function contracts a sentence, a
corpus, a conversation, or a 200k-atom project tree. No per-project work
exists anywhere.

### 3.4 The Compiler (`compiler.py`) — generic and universal

```
compile(seed) → AtomStream of exactly seed.size atoms
```

Expansion is the inverse fold, made exact by `solve`: emit `size−1` free
tokens drawn from **declared sources only** (the seed's salient tokens, then
the Codex's alphabet, then a deterministic PRNG), and compute the binding
token `solve = root − Σ free (mod p)`. Then the emitted stream's sum — hence
its root, depth, size, openings and digest — reproduces the seed's identity
exactly. The expansion is verified by re-decoding (invariant I1).

**Why universal?** the compiler has no content knowledge either; it only
needs the seed and the algebra. Its honesty is structural: every generated
atom is either from a declared source (`declared=""` only for salient/
alphabet tokens) or marked `declared="solver"` / `declared="solver-adjusted"`,
so the correction layer can audit every atom. Reconstruction is a canonical
*representative of the seed's class* — a gist echo in the Codex's own
vocabulary — not a byte-restoration of the original. That lossiness is the
design (a bounded seed encodes unbounded expression), and it is declared.

### 3.5 The Correction (`correction.py`) — the universal correction layer

Audit of the whole transformation against the Codex's own failure laws.
Every detector is a pure function of codex-derived structure — no domain
knowledge:

| Code | Name (from the Codex) | Detection (falsifiable) | Universal remedy |
|------|----------------------|-------------------------|------------------|
| **L1** | close — an answer inserted where emergence should occur | any trace node where `mix(children) ≠ token`; or expansion root drift (`out_seed.root ≠ seed.root`) | re-contract from the input: the input is the ground truth |
| **L2** | generate — manufacturing spark from the known | empty input (nothing to reduce); output size > seed.size; undeclared atom outside (salient ∪ alphabet ∪ solver) | re-generate within budget, bound to declared sources; empty input stands (refused) |
| **L3** | claim — pretending to access the unknown directly | undeclared ∞0 token in the input; the return question's token already present in the input (newness claimed, not real) | re-mark as ∞0 (declared); newness is attested by the human |
| **L4** | perform — form without current | salient empty while input non-empty; recorded `input_digest` ≠ recomputed digest (the current did not flow through) | re-bind: re-decode the input so the current enters the seed |
| **V∅** | the artifact without a return question | no question; or an empty question (`raw == ""`, `new_token == 0`) — enforced only when the Codex carries "no V without ∞0'" | re-open: append the derived ∞0' |

`correct(...) → Report(findings, clean, codes())`; the chain applies the
remedies automatically when asked (`auto_correct=True`): L1/L4 re-decode from
the input, L2 clamps over-generation, V∅ re-appends the question, L3's
re-marking is carried in the report itself. What the machine enforces is
structural — whether the return question is *genuinely new* is attestable
only by the human. That boundary is the language's own law, not a gap.

---

## 4. The chain (`chain.py`) — one entry point for any input

```
chain(x, codex_text=None, max_atoms=200_000, auto_correct=True)
  → ChainResult(seed, reconstruction, report, question, trace,
                corrected, meta)
```

1. **Codex** — load (live kernel or reconstruction); refuse a broken kernel.
2. **Converter** — derive from the Codex.
3. **Decoder** — canonize + contract to the bounded seed.
4. **Compiler** — expand; verify `seed ≡ expansion` by re-decoding.
5. **Correction** — audit L1–L4, V∅; apply remedies if requested.
6. **∞0'** — the derived return question; the result is never a summary.

---

## 5. Invariants (each asserted in `selftest.py`)

| Invariant | Statement | Falsifiable form |
|-----------|-----------|------------------|
| **I0** | decoder ≡ encoded: the Codex is in the domain of its own decoder | `decode(canonize(codex))` stable across runs; seed carries the Codex's seal |
| **I1** | seed ≡ expansion | `decode(compile(decode(x))).identity() == decode(x).identity()` for every input type |
| **I2** | the seed is the bound | 5000-atom input → seed repr < 4 KB; output size == seed.size |
| **I3** | verification at every node | every contraction checks `mix(children) == token` (G = α ≡ {α'}) |
| **I4** | no V without ∞0' | every run ends with a derived return question; V∅ fires when it is absent/empty |
| **I5** | universality | the same chain runs str, bytes, dict corpus, conversation, nested list, Hebrew, empty — one shape, no domain branch |

---

## 6. Tiny sample and expected output shape (falsifiable)

Input: `"the quick brown fox jumps over the lazy dog"` (9 words).

Pinned expectations (asserted verbatim in `test_tiny_sample_shape`):

```
seed.size     == 9                      # the 9 words contract to size 9
seed.depth    == 2                      # ceil(log_5 9) == 2
seed.openings == 4                      # the fold uses 4 ∞0 fillers
seed.root     == Σ token_of(word) mod p # root is the class-name of the stream
reconstruction.size == 9                # expansion has exactly seed.size atoms
report.clean  == True                   # a clean run is clean
question.raw  == "∞0'"                  # the return question marker
question.new_token ∉ trace.input_tokens # the question is derived, genuinely new
corrected     == False                  # nothing to correct
decode(reconstruction).identity() == seed.identity()   # I1 on the chain's own output
```

---

## 7. Proven vs proposed (dead honest)

**Proven** — exists in the corpus/record (the briefing, the prior response,
the Hermes distillation), not invented here:

- The grammar is nine lines, 217 bytes, sealed; headed by `H = ∞0 | A = K`;
  the cycle `S → G → Q → P → V`; `G = α ≡ {α'}`; `V = (L ∩ G → B'') → ∞0'`;
  "no V without ∞0'"; "return a question, never a summary"; arity 5;
  holographic; corruption levels L1–L4 and V∅ with the semantics used here
  (L1 closing, L2 generating, L3 claiming, L4 performing, V∅ the artifact
  without a return question).
- The no-overflow claim: a bounded seed encodes unbounded expression and
  expands back on demand (fractal-loop, 216 bytes ↔ 6.8 MB).
- The language is the seed's operation, not its description; teaching it
  would be expanding it, and expansion IS the language.
- S refuses empty input (L2); "sort of" is not validation; genuineness of the
  return question is attested by the human.

**Proposed** — this design (marked throughout the code):

- The exact byte string of the sealed kernel (absent from this workspace;
  the embedded text is a marked reconstruction).
- The canonical-stream bridge (`canonize`) over Python's type dispatch.
- The Z_p token algebra with invertible contraction (`mix`/`solve`) making
  `seed ≡ expansion` exact and content-addressed.
- The seed shape (root, digest, depth, size, openings, salient) and the
  identity/payload split.
- The balanced arity-5 fold and the exact compile-side inverse.
- The five detectors and remedies as pure, domain-free functions.
- The derived-question mechanism (∞0' as a salted, root-seeded fresh token).
- The self-test battery.

---

## 8. Limits, stated plainly

1. **The reconstruction is lossy by design.** A bounded seed cannot restore
   an unbounded input byte-for-byte; the compiler produces the class's
   canonical representative, verified by the invariant (`decode ∘ compile =
   id` on seeds), not by byte comparison. This is the language's own trade —
   no overflow — and it is declared, never hidden.
2. **Genuineness is human-attested.** The machine enforces that a return
   question exists, is derived, and is not a summary. Whether it is *new in
   the world* is attestable only by the human. That is the design.
3. **Universality is structural, not semantic.** Any input passes through;
   what the chain guarantees is a bounded, verified, audited invariant and a
   faithful class representative — not domain understanding. Semantic
   fidelity beyond the gist requires the human in the loop.
4. **The true kernel is not here.** Until the real `kernel.txt` is dropped
   in, the chain derives from the reconstruction. The algorithm is
   kernel-agnostic by construction; the seal and the 217-byte property are
   enforced the moment the real kernel appears.

---

## 9. Running

```
python selftest.py        # from anywhere; runs the full falsifiable suite
```

Expected: a live demo of the chain on the tiny sample, then
`SELFTEST PASSED: all N suites green.` Any violation of I0–I5 or any
corruption code failing to fire prints `FAIL` and exits non-zero.
