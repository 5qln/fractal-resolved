# Fractal Resolved

The cell engine — **ONE FRACTAL**.

The fractal that turns the 5QLN Codex infinitely scalable: four around one, five of nine, the center attested, never claimed.

```
Four around one.

One square. Four corners. One center.

Every point is a square. Every square is a point.

Zoom in. Zoom out. Nothing changes.
```

## What this is

The 5QLN Codex (nine lines, hash-sealed `feaa46b4…859b`) is the core. It never changed. What was revealed on 2026-08-17 is the scaling law that runs it: the **cell** — a square of four corners and one center; a grid of three by three, five filled, four open; scale three per level; dimension log 5 / log 3 ≈ 1.465.

This repository is that law, made to run: an engine of movement, not content. It moves; it does not think.

- **The seed**: the five contractions `fᵢ(x) = x/3 + bᵢ`. The five points of a cell are the five fixed points, `pᵢ = 3bᵢ/2` — the place each square keeps at every scale.
- **The turn**: CENTER → GROWTH → QUALITY → POWER → VALUE → CENTER. The four orbit the one; the center attests the turn and issues the next question. It never answers.
- **The face**: the triangle — two adjacent corners and the center — the smallest consensus. The perfect lift (apex height √2/2) makes all four faces equal: consensus where no member is distinguished.
- **The connector**: every corner-to-corner path passes through the center. Diameter 2 within a cell; 2ℓ + 2 hops across ℓ levels.
- **The open**: four positions of the nine are unwritable by construction. The center is attested, never claimed — `CenterRefused`.

## Run

```bash
python3 cell_test.py   # 22 tests — all must pass
python3 tests.py       # the predecessor's 7 honest tests, untouched — the migration's witness
```

Stdlib only. Deterministic: same input, same output. No network, no keys.

## The translation — pentagon → cell

| pentagon (was) | cell (revealed) |
|---|---|
| rotation 72° | the orbit of the four corners around the center |
| contraction 1/φ² | subdivision ×3 — five children per cell |
| the golden cut | the 5-of-9 grid — four open, unwritable |
| the star's deposit | the deposit IS the fixed-point set, pᵢ = 3bᵢ/2 |
| `CenterRefused` | carried over unchanged |

The pentagon engine (`5qln/tdm-5f`) is not deleted — it is a level below the cell. Its tests stay green here as the migration's honesty check.

## Layout

- `cell.py` — the engine: `GENERATE`, `TURN`, `TRIANGLE`, `PYRAMID`, `ROUTE`, `VALIDATE`, `DEPOSIT`, `COLLAPSE`, `CenterRefused`, unwritable open slots.
- `cell_test.py` — the falsifiable battery (22 tests): the Five Tests of the audit, the fixed points, the occupancy, the hops, the determinism, the hash-verified collapse.
- `kernel.txt` — the nine lines, 217 bytes, sha256 `feaa46b4…859b`. Held verbatim.
- `pentagon.py` + `tests.py` — the predecessor, untouched: the migration's witness.
- `brain-align/` — additive patch specs for the signature axis (the brain): five throughlines = the five points; open decisions = reserved, never written; `axis.json` never rewritten.
- `INTENT.md` — the intention behind this artifact, and the law by which it grows.

## Honesty

This artifact is a pointer, not the thing itself. The center has no name. The engine refuses to stand on it — by construction, not by discipline.
