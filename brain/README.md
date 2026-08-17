# The 5QLN BRAIN — the Signature Axis, built

The signature engine was a planned-but-unbuilt organ (see
`plugins-5qln-real/skills/5qln-signature-engine/SKILL.md`). This directory
builds it — the executable axis layer beneath session-scoped skills:

    Memory → Resonance → Centrifuge → Living Learning → Start from not knowing → Signature

The **flow** (`../algo/flow.py`, green) runs the real living loop over a real
corpus. After each completed item the **Brain** SPINS it into the **axis**
(`axis.py`): the item's seed (its bounded class-name only), its corruption
record, and its ∞0' return question. The axis holds α threads, throughlines,
source ratios (emergent | mechanical), and open decisions — bounded,
versioned, and content-free. The stasis detector (`--stasis`) watches the
spin trail and flags when the axis stops turning while the loop keeps
running. This is the Brain for the first JusTribute pilot: three humans, one
shared stream, one axis file.

## Files

| Path | Role |
|---|---|
| `brain/axis.py` | The signature axis: versioned bounded state, migration, spin, recognition, stasis, L3 guard |
| `brain/brain.py` | The orchestrator — one CLI: `--flow DIR`, `--stasis`, `--recognize 'query'` |
| `brain/brain_test.py` | Falsifiable suite: admission criteria, integrity, migration, determinism, L3, stasis, refusals |
| `brain/fixtures/axis-v1.fixture.json` | A v1 (legacy) state that must load and migrate to v2 |
| `brain/fixtures/axis-v2-*.fixture.json` | Corruption fixtures — each must be refused |
| `brain/fixtures/corpus/` | A real corpus the flow runs over (3 `.md` files) |

Python 3.11+, standard library only — no install step.

## Quickstart (commands that pass on a clean install)

From the `brain/` directory — the scripts boot their own paths and the kernel
is resolved from the workspace, so every command below runs clean here on a
fresh checkout against the real kernel:

```bash
python3 -m unittest discover -s . -p 'brain_test.py' -v   # the whole suite
python3 brain_test.py                                     # the suite, as a script

python3 brain.py --help

# run the flow over the fixture corpus and spin every item into a fresh axis
python3 brain.py --flow fixtures/corpus --axis-state /tmp/5qln-axis.json

# axis stasis detection over spins (flags only, never injects)
python3 brain.py --stasis --axis-state /tmp/5qln-axis.json

# familiarity signals for a query (never content, never stored)
python3 brain.py --recognize 'a shared stream question' --axis-state /tmp/5qln-axis.json

# audit the axis state (read-only)
python3 axis.py --validate /tmp/5qln-axis.json
python3 axis.py --show /tmp/5qln-axis.json
```

`brain_test.py TestMigration` runs a single test class (useful for a smoke
check without running the subprocess CLI tests).

## The one CLI (`brain.py`)

| Command | What it does | Writes the axis? |
|---|---|---|
| `--flow DIR` | runs the flow over `DIR` (one item per `.md` file, sorted); after each processed item, SPINS it into the axis (seed class-name + corruption record + ∞0'); refuses an empty stream honestly (L2) before the axis is touched | yes (atomic, locked) |
| `--stasis` | axis stasis detection over spins; VERDICT is exactly `STASIS` / `MOVING` / `STILL` / `INSUFFICIENT_DATA`; **flags only — never injects** | **no, never** (byte-identical state after the call) |
| `--recognize 'query'` | familiarity signals only, never content; the query is never stored | no, never |

Options: `--axis-state PATH`, `--consecutive K` (≥ 2), `--budget N`,
`--per-item N`, `--max-atoms N`, `--source-tag {emergent,mechanical}`
(classifies this run's spins; default `unclassified` — the axis never infers
a source), `--timestamp TS` (caller-attested; default none keeps the state
deterministic), `--json` (machine-readable output).

Axis state resolution: `--axis-state PATH` > `$5QLN_AXIS_STATE` >
`$HERMES_HOME/5qln/5qln-axis.json` (`$HERMES_HOME` defaults to `~/.hermes`).

Kernel resolution: `$5QLN_KERNEL` > `plugins-5qln-real/kernel.txt` >
`plugins-5qln/kernel.txt` > `kernel.txt` (cwd and workspace) > the algorithm's
reconstruction. A found kernel must satisfy the published properties or the
brain refuses loudly. The result is honestly labeled (`sealed` vs
`reconstruction`), and the axis records the kernel seal it was spun under: a
run whose kernel differs from the axis's recorded seal is refused (kernel
drift — mixing kernels would corrupt the recognition semantics).

## State schema and migration policy

The axis is a single JSON file, `format: "5qln-signature-axis"`, currently
`schema_version: 2`, bounded at 262 144 canonical bytes, with bounded arrays
(spin trail ≤ 256 readings, open decisions ≤ 64 records, migration log ≤ 32
entries). It holds:

- **α threads** — `threads.inward` / `threads.outward`: per-direction zoom
  aggregates (spins, zooms, accepted, last scale, best/last score). Purely
  mechanical; no content.
- **throughlines** — five fixed codes verified on every run: every item ends
  in a question (V∅ law), monotone non-worsening, L3 guard clean, never
  concludes, questions pairwise distinct. A broken throughline records
  `broken_at` (the spin number) and stays broken.
- **source ratios** — `emergent` / `mechanical` / `unclassified` counts and
  the derived `emergent_ratio` over classified spins only. The axis never
  infers a source: unclassified spins do not vote.
- **open decisions** — the ∞0' return questions as derived tokens
  (`question_token` with a spin count). Open by construction: the loop never
  concludes, so the axis never closes a decision. Mapping a token back to the
  live question is the session's job, not the axis's.
- **the spin trail** — the bounded timeline of readings the stasis detector
  reads (`alpha_direction`, `inf0p_scope`, `signature_sha` per spin).
- **attestation** — the fixed denial profile: `resonance_claimed: false`,
  `inf0_claimed: false`, `concluded: false`, `content_stored: false`,
  `claims: "none"`. The schema refuses any other value.

Migration policy (law):

1. `schema_version > CURRENT` → **refused** (a future format we cannot read).
2. `schema_version == CURRENT` → strict validation including the checksum.
3. `schema_version < CURRENT` → structural validation at the stored version,
   then sequential migration to CURRENT, then strict validation including the
   recomputed checksum. The stored checksum of a pre-current file is **not**
   verified (it predates the current canonical form; integrity is
   re-established on the migrated state). Every migration is recorded in
   `migrations_applied`.

The one registered migration, **v1 → v2**: flat `open_decisions` token list
→ enriched `{token, spins}` records (spins = frequency in the v1 list);
readings gain `item_id_sha`, `source_tag`, per-direction acceptance; v1
counts gain `emergent_ratio`; the fixed attestation block and migration log
are added. The v1 fixture at `brain/fixtures/axis-v1.fixture.json` loads,
migrates, and revalidates end to end.

## Integrity boundary (law)

The axis stores **no reconstructable session content**: no raw text payloads,
no transcripts, no salient words, no identities — only structure, hashes,
ratios, and derived tokens. The schema refuses free-form fields; a raw-text
field is a corruption fixture. The seed's *identity* (codex seal, root,
digest, depth, size, openings — the class-name of the input's equivalence
class) is the most content-adjacent thing stored, and it cannot reconstruct
the text. `brain_test.py` verifies that no substring of any input (categorical
for non-overlapping-alphabet inputs, word/5-gram level for natural sentences)
appears in the serialized state.

**Recognition = familiarity without content retrieval.** A query returns
signals only: has this contracted structural class been spun before, and how
close does its derived ∞0' token sit to the open decisions in Z_p. **Keyword
overlap is NOT recognition and is explicitly refused** — the axis never
compares raw words and says so in every response.

**The H/A membrane is preserved.** The axis never attests resonance, never
claims ∞0, never claims human attestation, and never concludes. Its own
output is L3-guarded: the guard checks the attestation denials, refuses any
∞0 token (0) in open decisions or trail readings, and runs on every load and
every response — including the axis's own saved state (a state that asserts
resonance is a corruption fixture). The stasis detector **flags; it never
injects** — automatic injection is the known Bilevel failure and this design
refuses it.

## Honest limits

- The axis is capacity-bounded, not content-proof (same caveat as the
  parametric fractal): anyone who can modify the state can recompute the
  checksum. It also cannot prove that copies of a conversation do not exist
  elsewhere — isolation is an operational task, not a state property.
- `alpha_direction` is the cumulative accepted-zoom dominance of the α
  threads; `inf0p_scope` is the movement of the question's token field
  against the previous spin. These are mechanical readings, only as true as
  the flow's own declared structure. STASIS is a reason to look, not proof.
- The axis cannot verify that evidence came from H, that a spin's source tag
  is truthful, that familiarity corresponds to resonance, or that anything
  "resonated". Those remain human judgments.
- No command, test, or checksum substitutes for explicit human recognition.

## Dependency ownership (explicit)

| Dependency | Owner |
|---|---|
| `algo/flow.py` (flow, collect_items, render_energy_summary) | the living loop — owned by the flow |
| `algo/codex.py` (load_codex, verify_codex) | kernel loading and the published properties |
| `algo/derive.py` (derive_converter) | the converter, a pure function of the Codex |
| `brain/axis.py` | this directory (the axis) |
| `axis_stasis.py` (plugins-5qln-real/skills/5qln-centrifuge/scripts) | the shipped stasis detector — the canonical implementation; `brain.py --stasis` prefers it and `axis.detect_stasis` is a documented mirror for standalone use; `brain_test.py` asserts the two agree |
| stdlib | nothing else is imported (verified by test) |

## Change control

- `axis.py` schema/migration changes are integrity-critical: any change must
  come with a registered migration, synchronized validation, tests that fail
  under the old behavior and pass under the new, a version increment, and a
  changelog entry.
- Never normalize a known divergence silently; never add a free-form field;
  never relax the attestation denials.

### Changelog

- **0.1.0 (the Brain ships)** — `brain/` built: `axis.py` (versioned bounded
  state v2, v1→v2 migration, spin, recognition, stasis mirror, L3 guard),
  `brain.py` (one CLI), `brain_test.py` (admission criteria + integrity
  boundary), fixtures, this guide. Nothing here claims resonance, ∞0, or
  human recognition; Hermes runs it against the real kernel and the real
  corpus and feeds back.
