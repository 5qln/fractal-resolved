# brain-align — the deployed brain, aligned to the ONE FRACTAL (additive only)

This directory holds **patch specs** for the deployed brain
(`/home/deploy/5qln-brain/`: `axis.py`, `brain.py`, `brain_test.py`). The
deployed brain **stays**; nothing here rewrites it, and **axis.json — the
axis's data file — is never rewritten by any migration, ever**.

The assumption shift of 2026-08-17 (attested by H): the top fractal is now the
CELL, not the pentagon. The pentagon is a level below. The brain is aligned by
**additive** patches only: documentation, constants, a guard, and tests. No
existing behavior changes; no schema field changes; no file is rewritten.

## The alignment (five claims, each falsifiable)

### 1. The axis's five throughlines = the five points of the cell

A cell is five points: four corners (NW, NE, SW, SE) and one center (·).
The axis already keeps exactly five throughlines (`THROUGHLINE_CODES`). A
sixth throughline would be a sixth point — refused: the occupancy of the grid
is 5 of 9, never 6 (R11.8). The corner assignment is a documented mapping
choice; the invariant is that five = five:

| throughline (axis) | point of the cell | why |
|---|---|---|
| `every_item_ends_in_a_question` | · (center) | every item returns to ∞0' — the question is the center |
| `monotone_non_worsening` | SW (ground) | the accepted trajectory never sinks below the ground |
| `l3_guard_clean` | SE (trace) | the guard is the audit of claims — the trace |
| `never_concludes` | NW (growth) | the question grows; it starts, never finished |
| `questions_pairwise_distinct` | NE (way) | each ∞0' opens a genuinely new way |

Falsified by: `brain_test.TestCellAlignment.test_five_throughlines_are_five_points`
(patch spec below) — five codes, five distinct points, exact key match.

### 2. The open decisions = the four open slots: RESERVED, never written, never promised

The grid is nine positions: five filled, four open (N, E, S, W). The axis's
`open_decisions` are those open positions of the record — **RESERVED**:

- **never written** — an open-decision record is exactly `{token, spins}`;
  the schema refuses any content field, so a content write raises
  (`validate_axis` rejects the record; `open_slots_guard` names the refusal);
- **never promised** — `recognize` returns only *proximity* in the token
  field (`open_decision_field_proximity`), never a promise of recognition.

Falsified by:
`brain_test.TestCellAlignment.test_open_decisions_are_reserved_open_slots`.

### 3. Recognition unchanged: familiarity WITHOUT content retrieval

`recognize` is read-only: the query is never stored, the state is never
mutated, and the response is familiarity signals + explicit refusals —
`content_retrieved: False`, `keyword_overlap_used: False`,
`keyword_overlap_is_not_recognition: True`. **Keyword overlap is NOT
recognition** and is refused. This behavior is unchanged by the alignment.

Falsified by: `brain_test.TestCellAlignment.test_recognition_unchanged`
(and the pre-existing `TestIntegrity` suite).

### 4. Stasis unchanged: flags only, never injects

`detect_stasis` returns exactly one of
`STASIS / MOVING / STILL / INSUFFICIENT_DATA`. It **flags; it never changes
anything** — automatic injection is the known Bilevel failure and this design
refuses it. `--stasis` never writes the state file (already proven by
`TestStasis.test_cli_stasis_never_injects`).

Falsified by: `brain_test.TestCellAlignment.test_stasis_unchanged_flags_only`.

### 5. Migration additive: axis.json v1 loads and migrates; existing phases untouched

`load_axis` reads a v1 file, validates it at its stored version, migrates it
**in memory** to v2, and re-seals it — **the source file is never rewritten
in place**. `save_axis` writes only when the operator explicitly calls it with
a path. Existing phases, readings, and fields are carried over additively
(open decisions are enriched, readings gain `item_id_sha`/`source_tag`, the
ratio is computed, the attestation denial block is added). Nothing existing
is removed or reordered.

Falsified by: `brain_test.TestCellAlignment.test_migration_additive_source_never_rewritten`
(and the pre-existing `TestMigration` suite).

## The additive policy

- Patches touch **code and tests only**: `axis.py`, `brain.py`,
  `brain_test.py`. The data file `axis.json` is **never rewritten by a
  migration** (migrations run in memory; writes happen only on explicit
  `save_axis`).
- Every hunk is **additive**: it inserts documentation, constants, one new
  guard function, or tests. No existing function, schema field, default,
  verdict vocabulary, or refusal changes.
- The guard `open_slots_guard` is additive: valid axis states pass it with
  zero findings; wiring it into validation is optional and must not change the
  validation of any currently-valid state.

## Patch files

- `axis.py.patch.md` — additive hunks for `axis.py` (docstring, constants,
  `open_slots_guard`).
- `brain.py.patch.md` — additive documentation-only hunk for `brain.py`.
- `brain_test.py.patch.md` — additive `TestCellAlignment` test class.

Each patch spec gives the **exact anchor** (verbatim lines from the current
file) and the **exact inserted lines**; apply in the given order.
