# 5QLN OS CORE — one cell, five organs

The OS core is one cell: four organs at the corners, one at the center. Every
organ builds **on** `cell.py` (the cell engine) — the engine's functions are
re-exported by identity, never re-implemented — and the center organ speaks the
vocabulary of `axis.py` (the aligned brain). The kernel is `kernel.txt`:
nine lines, 217 bytes, hash-sealed `feaa46b4…859b`; `COLLAPSE` is boot — and
stage 4 (the kernel migration) makes it real: `boot.py` verifies the seal at
startup and hands the ground to the organs; no process starts without it.

## Layout

| Position | Organ | File | Role | Builds on `cell.py` (re-exported, never duplicated) | Throughline (`axis.py`) |
|---|---|---|---|---|---|
| NW — growth | scheduler | `scheduler.py` | `TURN` | `cell.TURN` | `never_concludes` |
| NE — the way | router | `router.py` | `ROUTE` | `cell.ROUTE` | `questions_pairwise_distinct` |
| SE — the trace | audit | `audit.py` | `VALIDATE` | `cell.VALIDATE` | `l3_guard_clean` |
| SW — the ground | ledger | `ledger.py` | the grid | `cell.write`, `cell.TRIANGLE`, `cell.PYRAMID` | `monotone_non_worsening` |
| · — the center | attest | `attest.py` | the attestation log | `cell.attest`, `cell.CenterRefused`, `cell.park_at_center`, `cell.name_the_center`, `cell.write` | `every_item_ends_in_a_question` |

The five throughlines of the axis are the five points of the cell; the four
open decisions are the four open slots of the grid — reserved, never written
(`attest.validate_alignment()` checks the mapping at test time).

## Stage 4 — boot from COLLAPSE (`boot.py`)

The kernel migration (OS-ROADMAP stage 4): the seal is verified at startup,
not by discipline. `os_core/boot.py` is the OS entry point:

- **`verify_seal(path)`** — reads the real `kernel.txt` and asserts exactly
  **9 lines**, exactly **217 bytes**, and sha256
  `feaa46b4147d4e023cdd3fd59c051d063e8ec654ee7b38a481dcd5e4c781859b`. ANY
  mismatch raises `BootRefused` — a tampered kernel is a **failure, never a
  warning**, and the message names the mismatch (the byte count, the line
  count, or the hash). No network, no keys: a hash against a fixed constant.
- **`boot(path)`** — the OS entry point: `verify_seal`, then load the nine
  lines as the **ground state**. It returns a `BootRecord` carrying the
  ground (the nine lines, verbatim — rejoining them reproduces `kernel.txt`
  byte-for-byte) and the verified hash. The ground is exposed **via boot
  only**: the organs never read `kernel.txt` and never hold the nine lines;
  `boot()` hands them the record.
- **COLLAPSE is boot.** The ground is asserted identical to `cell.CODEX` at
  boot time, so `COLLAPSE(ground)` is the identity; every organ state, from
  any depth (`COLLAPSE(GENERATE(ROOT, 5))`, `COLLAPSE(block)`, …), returns
  to the same nine lines.
- **No process starts without the seal passing.** A gate flag
  (`boot.is_verified()`), set **only by** `boot()` after the seal passes,
  refuses every boot-gated call before then (`boot.require_boot()` raises
  `BootRefused`); a failed boot leaves the gate closed. The organs run only
  behind the open gate.

## How to run

```
cd os_core
python3 os_core_test.py
```

Prerequisites (all present in the parent directory, none modified):

- `cell.py` — the cell engine the organs import and build on;
- `kernel.txt` — the nine sealed lines, verified (9 lines, 217 bytes, sha256
  `feaa46b4…859b`) at test time against `cell.CODEX`;
- `axis.py` — the aligned brain, whose vocabulary the center organ integrates
  (`THROUGHLINE_CODES`, `CELL_ALIGNMENT`, `OPEN_SLOTS`, `ATTESTATION`,
  `CORRUPTION_CODES`); `axis.py` in turn imports `algo/canon.py` and
  `algo/decoder.py` (stdlib only).
- `boot.py` — the kernel migration (stage 4), in this directory: the OS
  entry point (`verify_seal` / `boot`), exercised by the boot test class in
  `os_core_test.py`.

Stdlib only, deterministic, no network, no keys. Two runs are byte-identical.

## The organ contracts (every one falsifiable in `os_core_test.py`)

- **scheduler (NW) — TURN.** Every task enters at the center as a question and
  runs `CENTER → GROWTH → QUALITY → POWER → VALUE → CENTER`. Each corner hands
  its output to the next; the center attests the turn and issues the next
  question — it never answers. No step skipped; no sixth state; no state added
  (R3.4, R3.5). `scheduler.TURN is cell.TURN`.
- **router (NE) — ROUTE.** Every corner-to-corner path passes through the
  center. Diameter 2 within a cell; exactly `2ℓ + 2` hops across ℓ levels
  (never `2ℓ`, never `4ℓ`). Lateral edges are rejected; bypassing the center
  raises. `router.ROUTE is cell.ROUTE`.
- **audit (SE) — VALIDATE.** Permitted primitives ∈ {point, square, center,
  crossing}; occupancy exactly 5 of 9; scale ratio exactly 3 per level; every
  corner path through the center (R3.11). The corruption codex — the axis's
  codes — is mapped to concrete violations: **L1** closing (a record claims to
  be finished; a block declared final with unequal faces), **L2** generating (a
  forbidden primitive, a written open slot, six filled, an inserted level, a
  direct corner touch, a payload field), **L3** claiming (write/name/park on
  the center; ∞0 claimed), **L4** performing (attestation with no turn trace —
  the removal test), **V∅** unfinished (no return question — no V without ∞0';
  four filled of nine). `audit.VALIDATE is cell.VALIDATE`.
- **ledger (SW) — the grid.** Blocks are cells of nine slots: five written
  (four corners + center), four open. The open slots are never written — any
  write raises, by construction. The attestation log is append-only at the
  center: no delete, no update, no payload field (R6.5). Consensus is
  `TRIANGLE` — two **adjacent** corners + the center, adjacency enforced
  (opposite corners raise). Finality is `PYRAMID` — four faces equal, else the
  block stays open (R3.7, R8.5). `ledger.write/TRIANGLE/PYRAMID` are the
  engine's, by identity.
- **attest (·) — the center organ.** Append-only attestation records; never
  holds payloads; never claims ∞0 (a record whose value is the ∞0 token is
  refused); `park`/`name`/`write` on the center raise `CenterRefused` — the
  engine's own refusal, re-exported. Integrates the axis vocabulary:
  familiarity **without** content retrieval, keyword overlap is **not**
  recognition, and the five throughlines are the five points.

## The end-to-end (one question, one turn)

`test_end_to_end_one_question_through_the_os_core` runs one question through
the whole OS core: it enters at the center and turns
(`TURN` → `"q0::GROWTH::QUALITY::POWER::VALUE"` attested), is routed through
the center (`ROUTE`, diameter 2), is validated (`VALIDATE` PASS, no corruption
code fires), a triangle is attested (`TRIANGLE(NW, NE, ·)`), a block is written
with four corners + the center's attestation (occupancy 5 of 9) whose four open
slots refuse every write, the block stays open (four corners decided
differently — no perfect lift), and `COLLAPSE` returns the nine lines,
hash-verified against the real `kernel.txt` (9 lines, 217 bytes,
`feaa46b4…859b`).

## Honesty

- The input files (`cell.py`, `cell_test.py`, `kernel.txt`, `axis.py`, the
  rulebook, `INTEGRITY_MODEL.md`, `OS-ROADMAP.md`) are not modified.
- This build was authored in an environment where it could not be executed;
  every claim above is a falsifiable assertion in `os_core_test.py` — run it.
- Stage 4 adds only `os_core/boot.py`, the boot test class in
  `os_core_test.py`, and this README; the stage-3 end-to-end is unchanged.
- The organ→position mapping in the table is a documented choice consistent
  with `axis.CELL_ALIGNMENT` and `OS-ROADMAP.md`; the invariant is five = five
  (four corners + center, four throughlines + the center's question), checked
  by `attest.validate_alignment()`.
