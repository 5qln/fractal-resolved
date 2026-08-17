# brain-align / axis.py — additive patch spec (the ONE FRACTAL alignment)

Apply in order. Every hunk is additive: it inserts documentation, constants,
or one new guard function. No existing behavior changes. The axis data file
(`axis.json`) is never rewritten by these patches — and never rewritten by any
migration.

## Hunk 1 — module docstring: the cell alignment

ANCHOR (verbatim, end of the module docstring):

```
  PROPOSED: that this "is" the signature engine of 5QLN, or that familiarity
  signals correspond to human resonance. The code asserts neither; it
  guarantees only the falsifiable contract above.
```

INSERT AFTER the anchor:

```

CELL ALIGNMENT — additive, 2026-08-17 (the ONE FRACTAL; the cell replaced the
pentagon as the top fractal; the pentagon is a level below):
  - The FIVE throughlines are the FIVE points of the cell: four corners and
    one center. A sixth throughline would be a sixth point — refused
    (occupancy is 5 of 9, never 6). The corner assignment below is a
    documented mapping choice; the invariant is five = five:
        every_item_ends_in_a_question   -> ·   the center: every item returns to ∞0'
        monotone_non_worsening          -> SW  the ground: the trajectory never sinks
        l3_guard_clean                  -> SE  the trace: the audit of claims
        never_concludes                 -> NW  growth: it starts, never finished
        questions_pairwise_distinct     -> NE  the way: each ∞0' is genuinely new
  - The OPEN DECISIONS are the four OPEN SLOTS of the grid: RESERVED. They
    are never written (a record carries {token, spins} and no content — a
    content write raises), never promised (recognize returns proximity, never
    recognition).
  - Recognition unchanged: familiarity WITHOUT content retrieval; keyword
    overlap is NOT recognition and is refused.
  - Stasis unchanged: flags only (STASIS/MOVING/STILL/INSUFFICIENT_DATA),
    never injects.
  - Migration additive: axis.json v1 loads and migrates IN MEMORY; the source
    file is never rewritten in place; existing phases are untouched.
```

## Hunk 2 — constants: the cell alignment map

ANCHOR (verbatim):

```
)

# The fixed denial profile: the axis literally cannot claim ∞0, resonance,
# human attestation, or conclusion — the schema refuses any other value.
```

INSERT BEFORE the anchor (i.e., after the closing `)` of `THROUGHLINE_CODES`):

```
# --- Cell alignment (the ONE FRACTAL, additive) ---
# The five throughlines are the five points of the cell; the open decisions
# are the four open slots of the grid: RESERVED, never written, never promised.
# Point names match the cell engine's vocabulary (POSITIONS / OPEN_SLOTS in
# cell.py): NW, NE, SW, SE, CENTER — the five filled positions of the nine.
CELL_ALIGNMENT: dict[str, str] = {
    "every_item_ends_in_a_question": "CENTER",   # ·  the question returns to the center
    "monotone_non_worsening": "SW",              # SW the ground
    "l3_guard_clean": "SE",                      # SE the trace
    "never_concludes": "NW",                     # NW growth
    "questions_pairwise_distinct": "NE",         # NE the way
}
OPEN_SLOTS: tuple[str, ...] = ("N", "E", "S", "W")   # the four open positions of the nine
```

## Hunk 3 — guard: the open decisions are reserved open slots

ANCHOR (verbatim, the end of `axis_l3_guard` and the start of the structural
validation section):

```
    return findings


# ---------------------------------------------------------------------------
# Structural validation (everything except the checksum value).
# ---------------------------------------------------------------------------
```

INSERT BEFORE the anchor (i.e., directly after `axis_l3_guard`):

```
def open_slots_guard(state: dict[str, Any]) -> list:
    """Cell-alignment guard (additive): the open decisions are the four open
    slots of the grid — RESERVED. They are never written (a record is exactly
    {token, spins} — the schema refuses any content field, so a content write
    raises) and never promised (recognize returns proximity, never
    recognition). Returns evidence strings; empty means clean. Additive: valid
    axis states pass with zero findings and no existing behavior changes."""
    findings: list = []
    for decision in state.get("open_decisions", []):
        if not isinstance(decision, dict):
            findings.append("open decision must be a record {token, spins}")
            continue
        if set(decision) != set(OPEN_DECISION_SUBKEYS):
            findings.append(
                f"open decision carries fields beyond {{token, spins}}: "
                f"{sorted(decision)} — the open slots are never written"
            )
        if decision.get("token") == 0:
            findings.append(
                "open decision token 0 is the ∞0 token: the unknown claimed as known (L3)"
            )
    if len(state.get("throughlines", {})) != 5:
        findings.append(
            f"throughlines must be exactly five (the five points of the cell); "
            f"got {len(state.get('throughlines', {}))}"
        )
    return findings
```

## What never changes

- `validate_axis`, `load_axis`, `save_axis`, `recognize`, `detect_stasis`,
  the verdict vocabulary, the schema, and the checksum form — all unchanged.
- `axis.json` — never rewritten by a migration (migrations run in memory;
  writes happen only on explicit `save_axis`).
