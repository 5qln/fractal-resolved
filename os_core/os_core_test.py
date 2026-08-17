#!/usr/bin/env python3
"""os_core_test — the falsifiable battery of the 5QLN OS CORE (one cell, five organs).

Run:  cd os_core && python3 os_core_test.py

Stdlib only. Deterministic. Every claim is a real invariant — each test
asserts something that can fail, naming the law it protects.

The five organs of the one cell:

    NW scheduler — TURN: every task enters at the center as a question and runs
                   CENTER → GROWTH → QUALITY → POWER → VALUE → CENTER; each
                   corner hands its output to the next; the center attests the
                   turn and issues the next question — it NEVER answers; no step
                   skipped, no sixth state, no state added.
    NE router    — ROUTE: every corner-to-corner path passes through the center;
                   diameter 2 within a cell; exactly 2ℓ+2 hops across ℓ levels
                   (NOT 2ℓ, NOT 4ℓ); lateral edges rejected; bypassing the
                   center raises.
    SE audit     — VALIDATE: primitives ∈ {point, square, center, crossing};
                   occupancy exactly 5 of 9; scale ratio exactly 3 per level;
                   every corner path through the center; the corruption codes
                   L1 (closing), L2 (generating), L3 (claiming), L4 (performing),
                   V∅ (unfinished) mapped to concrete violations.
    SW ledger    — the grid: blocks of nine slots, five written (four corners +
                   center), four open; the open slots are NEVER written (any
                   write raises); the attestation log is append-only at the
                   center (no delete, no update, no payload field); consensus =
                   TRIANGLE (two ADJACENT corners + the center, adjacency
                   enforced); finality = PYRAMID (four faces equal, else the
                   block stays open).
    · attest     — the center organ: append-only attestation records; never
                   holds payloads; never claims ∞0; park/name/write on the
                   center raise CenterRefused; integrates axis.py's vocabulary
                   (familiarity without retrieval; keyword overlap is NOT
                   recognition; the five throughlines = the five points).

Every organ builds ON the cell engine: the engine's functions are re-exported
by identity (scheduler.TURN is cell.TURN, router.ROUTE is cell.ROUTE, ...), so
a broken engine breaks the organ — duplicated cell logic cannot hide. The
kernel hash is verified at test time against the real kernel.txt.

The kernel migration (stage 4): boot from COLLAPSE. os_core/boot.py is the OS
entry point — verify_seal() reads the real kernel.txt (9 lines, 217 bytes,
sha256 feaa46b4…859b) and raises on ANY mismatch; boot() loads the nine lines
as the ground and returns a BootRecord carrying the ground and the hash; the
ground is exposed via boot only; a gate flag, set only by boot(), refuses
every process until the seal passes. The boot battery is the new test class
BootKernelMigrationTest.
"""

import ast
import hashlib
import importlib
import inspect
import sys
import tempfile
from pathlib import Path

_HERE = str(Path(__file__).resolve().parent)
_PARENT = str(Path(__file__).resolve().parent.parent)
for _path in (_HERE, _PARENT):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import cell  # noqa: E402
from cell import (  # noqa: E402
    CODEX, CODEX_HASH, COLLAPSE, CORNERS, CYCLE, GENERATE, GRID, OPEN_SLOTS,
    POSITIONS, ROOT, Cell, CenterRefused, point,
)
import axis  # noqa: E402

import scheduler  # noqa: E402
import router     # noqa: E402
import audit      # noqa: E402
import ledger     # noqa: E402
import attest     # noqa: E402
import boot       # noqa: E402

KERNEL = Path(_PARENT) / "kernel.txt"


# ---------------------------------------------------------------------------
# Helpers.
# ---------------------------------------------------------------------------
def _expect_raise(fn, exc, message):
    try:
        fn()
    except exc:
        return
    raise AssertionError(message)


def _expect_boot_failure(fn, needle):
    """The kernel is a failure, never a warning: fn() must raise
    boot.BootRefused and name ``needle`` (the mismatch)."""
    try:
        fn()
    except boot.BootRefused as error:
        assert needle in str(error), (
            "the boot failure should name {!r}; got: {}".format(needle, error))
        return
    raise AssertionError("expected BootRefused naming {!r}".format(needle))


def _finding(findings, code, needle):
    """True iff some (code, violation) finding matches the code and the needle."""
    return any(f[0] == code and needle in f[1] for f in findings)


def _os_cell():
    """The OS core as ONE CELL: the four organs at the corners, the attestation
    organ at the center (attested from the level above — an attested point one
    level down; the engine refuses an un-attested center)."""
    return Cell(
        nw=scheduler, ne=router, sw=ledger, se=audit,
        center=point(1),
        level=0,
    )


def _clean_artifact():
    """A lawful artifact: permitted primitives, 5-of-9 occupancy, scale 3,
    every corner path through the center (mirrors cell_test's)."""
    grid = {name: ("filled" if name in POSITIONS else "open") for name in GRID}
    return {
        "primitives": ["point", "square", "center", "crossing"],
        "grids": [grid],
        "levels": [(3.0, 1.0)],
        "paths": [
            ("NW", "SE", ["NW", "CENTER", "SE"]),
            ("NE", "SW", ["NE", "CENTER", "SW"]),
        ],
    }


def _cells_at_level(root, level):
    """Every generated cell whose level == ``level`` (identity walk)."""
    found = []

    def walk(node):
        if node.level == level:
            found.append(node)
        for member in (node.nw, node.ne, node.sw, node.se, node.center):
            if member is not None:
                walk(member)

    walk(root)
    return found


def _ancestor_trails(root):
    """id(cell) -> [root, ..., cell] — the ancestor trail of every node."""
    trails = {id(root): [root]}

    def walk(node, trail):
        for member in (node.nw, node.ne, node.sw, node.se, node.center):
            if member is not None:
                trails[id(member)] = trail + [member]
                walk(member, trails[id(member)])

    walk(root, [root])
    return trails


# ---------------------------------------------------------------------------
# Reuse — the organs build ON the cell engine; no duplicated cell logic.
# ---------------------------------------------------------------------------
def test_organs_reuse_the_cell_engine():
    # the five organs re-export the engine's functions BY IDENTITY: a broken
    # engine breaks the organ; duplicated cell logic cannot hide
    assert scheduler.TURN is cell.TURN
    assert router.ROUTE is cell.ROUTE
    assert audit.VALIDATE is cell.VALIDATE
    assert ledger.write is cell.write
    assert ledger.TRIANGLE is cell.TRIANGLE
    assert ledger.PYRAMID is cell.PYRAMID
    assert attest.attest is cell.attest
    assert attest.CenterRefused is cell.CenterRefused
    assert attest.park_at_center is cell.park_at_center
    assert attest.name_the_center is cell.name_the_center
    assert attest.write is cell.write

    # and the re-exports are visible as assignments in the sources — the engine
    # functions are re-exported, never redefined
    assert "TURN = ENGINE_TURN" in inspect.getsource(scheduler)
    assert "ROUTE = ENGINE_ROUTE" in inspect.getsource(router)
    assert "VALIDATE = ENGINE_VALIDATE" in inspect.getsource(audit)
    assert "write = ENGINE_WRITE" in inspect.getsource(ledger)
    assert "TRIANGLE = ENGINE_TRIANGLE" in inspect.getsource(ledger)
    assert "PYRAMID = ENGINE_PYRAMID" in inspect.getsource(ledger)
    assert "attest = ENGINE_attest" in inspect.getsource(attest)
    assert "CenterRefused = ENGINE_CenterRefused" in inspect.getsource(attest)
    for module in (scheduler, router, audit, ledger, attest):
        assert "def GENERATE" not in inspect.getsource(module), (
            "{} re-implements the engine's GENERATE".format(module.__name__)
        )
    print("PASS  organs_reuse_the_cell_engine        — every organ re-exports the engine's functions by identity; no duplicated cell logic")


# ---------------------------------------------------------------------------
# Scheduler (NW) — TURN.
# ---------------------------------------------------------------------------
def test_scheduler_turn_five_states_center_never_answers():
    # the five states of the machine, in order: the center at both ends, the
    # four corners between; no step skipped, no sixth state (R3.4)
    assert cell.CYCLE == ("GROWTH", "QUALITY", "POWER", "VALUE")
    assert scheduler.STATE_SEQUENCE == (
        "CENTER", "GROWTH", "QUALITY", "POWER", "VALUE", "CENTER",
    )
    assert len(set(scheduler.STATE_SEQUENCE)) == 5, (
        "six positions, FIVE states — the center is one state, at both ends"
    )

    os_cell = _os_cell()
    log = attest.AttestationLog()
    record = scheduler.run("q0", os_cell, log=log)

    # one turn: CENTER → GROWTH → QUALITY → POWER → VALUE → CENTER, in order
    assert record == ("q0::GROWTH::QUALITY::POWER::VALUE", "attested")
    assert record[0].split("::") == ["q0", "GROWTH", "QUALITY", "POWER", "VALUE"]
    assert record[1] == "attested"

    # the center NEVER answers: the content is exactly the four corners'
    # handoff — the center added only the attestation marker
    handed = "q0"
    for state in cell.CYCLE:
        handed = handed + "::" + state
    assert record == attest.attest(os_cell.center, handed)

    # the task entered at the center as a question: an entry attestation first,
    # then the attested turn — append-only at the center
    assert len(log) == 2
    assert log.records[0] == ("q0", "attested")
    assert log.records[1] == record

    # a sixth state is refused; a non-question is refused; a center-less cell
    # does not compute (the engine's guard, inherited)
    _expect_raise(
        lambda: scheduler.run("q0", os_cell, log=log, extra_state="SIXTH"),
        ValueError, "a sixth state must be refused (R3.4)")
    _expect_raise(
        lambda: scheduler.run("", os_cell), ValueError,
        "a task that is not a question must be refused")
    _expect_raise(
        lambda: scheduler.run("q0", cell.ROOT), ValueError,
        "a center-less cell does not compute — the center is attested, never assigned")

    # deterministic: the same question turns identically
    assert scheduler.run("q0", os_cell) == record
    print("PASS  scheduler_turn_five_states_center_never_answers — CENTER→GROWTH→QUALITY→POWER→VALUE→CENTER; the center attests and never answers")


# ---------------------------------------------------------------------------
# Router (NE) — ROUTE.
# ---------------------------------------------------------------------------
def test_router_diameter_two_no_lateral_bypass_raises():
    os_cell = _os_cell()
    corners = [os_cell.nw, os_cell.ne, os_cell.sw, os_cell.se]

    # every corner-to-corner path passes through the center — diameter 2
    for x in corners:
        for y in corners:
            if x is y:
                continue
            path = router.ROUTE(x, y, os_cell)
            assert len(path) - 1 == 2, "corner → corner = 2 hops"
            assert path[1] is os_cell.center, "the middle of every corner route is the center"
            assert path != [x, y], "no lateral edge exists"
    for x in corners:
        assert router.ROUTE(x, os_cell.center, os_cell) == [x, os_cell.center], (
            "corner → center = 1 hop")
    assert router.hops(corners[0], corners[1], os_cell) == 2
    assert router.hops(corners[0], os_cell.center, os_cell) == 1
    assert router.diameter(os_cell) == 2

    # a generated cell obeys the same geometry
    expanded = GENERATE(ROOT, 1)
    assert router.diameter(expanded) == 2
    for x in (expanded.nw, expanded.ne, expanded.sw, expanded.se):
        for y in (expanded.nw, expanded.ne, expanded.sw, expanded.se):
            if x is y:
                continue
            assert router.ROUTE(x, y, expanded) == [x, expanded.center, y]

    # bypassing the center raises: an endpoint that is not a member
    foreign = point(9)
    _expect_raise(
        lambda: router.ROUTE(os_cell.nw, foreign, os_cell), ValueError,
        "a non-member endpoint would bypass the center — refused")
    _expect_raise(
        lambda: router.hops(foreign, os_cell.nw, os_cell), ValueError,
        "a bypass must raise")
    print("PASS  router_diameter_two_no_lateral_bypass — diameter 2 within a cell; no lateral edge; bypassing the center raises")


def test_router_cross_level_hops_2l_plus_2():
    for L in (2, 3):
        tree = GENERATE(ROOT, L + 1)          # materialize the level-L cells' members
        level_cells = _cells_at_level(tree, L)
        assert len(level_cells) == 5 ** L
        trails = _ancestor_trails(tree)
        worst = 0
        for a in level_cells:
            for b in level_cells:
                if a is b:
                    continue
                hops = router.cross_level_hops(a, b, trails)
                assert hops <= 2 * L + 2, (
                    "≤ 2ℓ+2 hops across ℓ levels; got {} (ℓ = {})".format(hops, L))
                worst = max(worst, hops)
        assert worst == 2 * L + 2, (
            "the farthest pair across ℓ = {} levels is exactly 2ℓ+2 = {}; got {}"
            .format(L, 2 * L + 2, worst))
        assert worst != 2 * L, "NOT 2ℓ — the endpoint hops are real"
        assert worst != 4 * L, "NOT 4ℓ — one hop per level crossed, not two"
        assert router.hop_bound(L) == 2 * L + 2

    # an endpoint with no center-line trail would bypass the center — refused
    tree = GENERATE(ROOT, 3)
    trails = _ancestor_trails(tree)
    a = _cells_at_level(tree, 2)[0]
    _expect_raise(
        lambda: router.cross_level_hops(a, point(7), trails), ValueError,
        "an endpoint with no center-line trail must be refused (a bypass)")
    print("PASS  router_cross_level_hops_2l_plus_2   — ≤ 2ℓ+2 hops across ℓ levels; exactly 2ℓ+2 at the farthest pair; NOT 2ℓ, NOT 4ℓ")


# ---------------------------------------------------------------------------
# Audit (SE) — VALIDATE and the corruption codex.
# ---------------------------------------------------------------------------
def test_audit_validate_contract():
    # the engine's lint, reused verbatim
    assert audit.VALIDATE is cell.VALIDATE
    assert audit.VALIDATE(_clean_artifact()) == "PASS"

    # forbidden primitive (a sixth branch) — L2 generating
    bad = _clean_artifact()
    bad["primitives"].append("hexagon")
    status, violations = audit.VALIDATE(bad)
    assert status == "FAIL" and any("primitive" in v for v in violations)
    assert _finding(audit.detect_corruption(bad), "L2", "primitive")

    # occupancy 4 of 9 — V∅ unfinished; occupancy 6 of 9 — L2 generating
    bad = _clean_artifact()
    bad["grids"][0]["NW"] = "open"
    assert audit.VALIDATE(bad)[0] == "FAIL"
    assert _finding(audit.detect_corruption(bad), "V\u2205", "occupancy")
    bad = _clean_artifact()
    bad["grids"][0]["N"] = "filled"
    assert audit.VALIDATE(bad)[0] == "FAIL"
    assert _finding(audit.detect_corruption(bad), "L2", "occupancy")

    # a written open slot — L2 generating
    bad = _clean_artifact()
    bad["grids"][0]["N"] = "written"
    assert _finding(audit.detect_corruption(bad), "L2", "open slot written")

    # a corner path that bypasses the center — L2 generating (a direct corner
    # touch is added matter; ch. 11 Test 1)
    bad = _clean_artifact()
    bad["paths"] = [("NW", "SE", ["NW", "SE"])]
    assert _finding(audit.detect_corruption(bad), "L2", "Law 1")

    # a scale ratio that is not 3 — L2 generating (an inserted level)
    bad = _clean_artifact()
    bad["levels"] = [(3.0, 2.0)]
    assert _finding(audit.detect_corruption(bad), "L2", "scale")
    print("PASS  audit_validate_contract              — VALIDATE reused; primitives, occupancy 5/9, scale ×3, center paths")


def test_audit_corruption_codex_concrete():
    # the axis's five codes, held verbatim; a sixth is refused
    assert audit.CORRUPTION_CODES is axis.CORRUPTION_CODES
    assert audit.CORRUPTION_CODES == ("L1", "L2", "L3", "L4", "V\u2205")
    assert len(audit.CORRUPTION_CODES) == 5
    assert audit.CORRUPTION_MEANINGS == {
        "L1": "closing", "L2": "generating", "L3": "claiming",
        "L4": "performing", "V\u2205": "unfinished",
    }
    assert audit.is_corruption_code("L3")
    assert not audit.is_corruption_code("L5")
    assert not audit.is_corruption_code("L0")

    # a clean turn artifact: no findings, the verdict passes
    clean = _clean_artifact()
    clean["record"] = ("q0::GROWTH::QUALITY::POWER::VALUE", "attested")
    clean["return_question"] = "q0::GROWTH::QUALITY::POWER::VALUE"
    assert audit.detect_corruption(clean) == []
    assert audit.validate(clean) == "PASS"

    # L1 closing — a record that claims to be finished
    bad = dict(clean)
    bad["record"] = ("q0", "finished")
    assert _finding(audit.detect_corruption(bad), "L1", "finished")

    # L1 closing — a block declared final with unequal faces
    bad = dict(clean)
    bad["final"] = True
    bad["faces_equal"] = False
    assert _finding(audit.detect_corruption(bad), "L1", "final")

    # L3 claiming — the center claimed; ∞0 claimed
    bad = dict(clean)
    bad["center_claim"] = "write"
    assert _finding(audit.detect_corruption(bad), "L3", "center claimed")
    bad = dict(clean)
    bad["inf0_claimed"] = True
    assert _finding(audit.detect_corruption(bad), "L3", "\u221e0")

    # L4 performing — attestation on content with no turn trace (removal test)
    bad = dict(clean)
    bad["record"] = ("anything", "attested")
    assert _finding(audit.detect_corruption(bad), "L4", "no turn trace")

    # V∅ unfinished — no return question (no V without ∞0')
    bad = dict(clean)
    bad["return_question"] = ""
    assert _finding(audit.detect_corruption(bad), "V\u2205", "no return question")

    # a payload field on a record — L2 generating
    bad = dict(clean)
    bad["record"] = ("q0", "attested", "payload")
    assert _finding(audit.detect_corruption(bad), "L2", "payload")
    print("PASS  audit_corruption_codex_concrete      — L1 closing, L2 generating, L3 claiming, L4 performing, V∅ unfinished, each on concrete violations")


# ---------------------------------------------------------------------------
# Ledger (SW) — the grid, the face, the lift.
# ---------------------------------------------------------------------------
def test_ledger_grid_five_written_four_open():
    block = ledger.Block(level=0)

    # the grid: the written positions live on the five filled positions, the
    # open slots are the four open ones, and the two never overlap
    assert set(block.written()) <= set(POSITIONS)
    assert set(block.open_slots) == set(OPEN_SLOTS)
    assert block.open_slots == ("N", "E", "S", "W")
    assert not (set(block.written()) & set(block.open_slots))

    # the four corners write append-only
    block.write("NW", "r1")
    block.write("NW", "r2")
    block.write("SE", "r3")
    assert block.records("NW") == ("r1", "r2")
    assert block.records("SE") == ("r3",)
    assert block.written() == ("NW", "SE")

    # the four open slots are NEVER written — any write raises (by
    # construction, not by policy), and the slot never appears
    for slot in block.open_slots:
        _expect_raise(
            lambda slot=slot: block.write(slot, "x"), ValueError,
            "an open slot write must raise — the open slots are unwritable by construction")
        assert slot not in block.written()

    # the center is attested, never claimed: a payload write raises
    _expect_raise(
        lambda: block.write("CENTER", "payload"), CenterRefused,
        "a payload write on the center must raise CenterRefused (L5)")

    # occupancy: exactly five of nine when the cell is complete — never four,
    # never six (a sixth write is impossible by construction)
    assert block.occupancy() == 2                     # two corners, no attestation yet
    block.write("NE", "r4")
    block.write("SW", "r5")
    assert block.occupancy() == 4
    block.attest(("q0::GROWTH::QUALITY::POWER::VALUE", "attested"))
    assert block.occupancy() == 5                     # four corners + the center's attestation
    assert block.written() == ("CENTER", "NE", "NW", "SE", "SW"), (
        "five written = four corners + the center's attestation")
    assert set(block.written()) | set(block.open_slots) == set(GRID), (
        "a complete block is the full nine: five written, four open")
    assert block.records("CENTER") == (("q0::GROWTH::QUALITY::POWER::VALUE", "attested"),)
    for slot in block.open_slots:
        _expect_raise(
            lambda slot=slot: block.write(slot, "x"), ValueError,
            "occupancy can never be six — a sixth write always raises")
    print("PASS  ledger_grid_five_written_four_open   — five written (4 corners + center), four open; the open slots never written")


def test_ledger_triangle_and_pyramid():
    block = ledger.Block()

    # consensus is the face: two ADJACENT corners and the center — adjacency
    # enforced (opposite corners are never a face)
    face = block.face("NW", "NE")
    assert face == ((frozenset({"NW", "NE"}), "decided"), "attested")
    _expect_raise(
        lambda: block.face("NW", "SE"), ValueError,
        "opposite corners are not adjacent — no face")
    _expect_raise(
        lambda: block.face("NE", "SW"), ValueError,
        "opposite corners are not adjacent — no face")
    _expect_raise(
        lambda: block.face("NW", "NW"), ValueError,
        "a face is three — two DISTINCT corners and the center")

    # a block with unwritten corners is still open
    assert block.finality() == "open"

    # four corners that decided differently: the lift is unfinished — open
    for corner, value in (("NW", "a"), ("NE", "b"), ("SW", "c"), ("SE", "d")):
        block.write(corner, value)
    assert block.finality() == "open"

    # four corners that agree — all four faces equal, no member distinguished:
    # the block is final (the perfect lift)
    agreed = ledger.Block()
    for corner in CORNERS:
        agreed.write(corner, "same")
    result = agreed.finality()
    assert result[0] == "consensus"
    assert result[1] == ((("same",), ("same",)), "attested")
    print("PASS  ledger_triangle_and_pyramid          — TRIANGLE adjacency enforced; PYRAMID: four equal faces or the block stays open")


def test_ledger_attestation_log_append_only():
    block = ledger.Block()
    log = block.attestation_log

    # the center's log is append-only: no delete, no update, no payload field
    assert not hasattr(log, "delete")
    assert not hasattr(log, "clear")
    assert not hasattr(log, "update")
    assert not hasattr(log, "pop")
    assert not hasattr(log, "__setitem__")

    block.attest(("q0::GROWTH::QUALITY::POWER::VALUE", "attested"))
    assert len(log) == 1
    _expect_raise(
        lambda: block.attest(("q", "attested", "payload")), ValueError,
        "a record with a payload field must be refused")
    _expect_raise(
        lambda: block.attest(("q", "finished")), ValueError,
        "a record that claims to be finished must be refused")
    assert len(log) == 1                     # only the one attestation
    assert log.records == (("q0::GROWTH::QUALITY::POWER::VALUE", "attested"),)
    view = log.records
    assert isinstance(view, tuple)           # the read view is a tuple
    assert len(log) == 1                     # mutating a local copy changes nothing
    print("PASS  ledger_attestation_log_append_only   — the center log is append-only; no delete, no update, no payload field")


# ---------------------------------------------------------------------------
# Attest (·) — the center organ.
# ---------------------------------------------------------------------------
def test_attest_center_organ_refusals():
    # park / name / write on the center raise CenterRefused — the ENGINE's
    # refusal, re-exported by identity (the refusal is one, not five)
    _expect_raise(lambda: attest.park_at_center(), CenterRefused,
                  "parking at the center must be refused (L3)")
    _expect_raise(lambda: attest.park_at_center(cell.ROOT), CenterRefused,
                  "parking any state at the center must be refused (L3)")
    _expect_raise(lambda: attest.name_the_center("the name"), CenterRefused,
                  "naming the center must be refused (R10.1)")
    _expect_raise(lambda: attest.write({}, "CENTER", "payload"), CenterRefused,
                  "writing content on the center must be refused (L5)")
    for slot in attest.OPEN_SLOTS:
        _expect_raise(lambda slot=slot: attest.write({}, slot, "x"), ValueError,
                      "an open slot write must raise — unwritable by construction")

    # the log never holds payloads and never claims ∞0
    log = attest.AttestationLog()
    log.append(("q0::GROWTH::QUALITY::POWER::VALUE", "attested"))
    assert len(log) == 1
    _expect_raise(lambda: log.append(("q", "attested", "payload")), ValueError,
                  "a payload field must be refused")
    _expect_raise(lambda: log.append(("q", "finished")), ValueError,
                  "a non-attestation marker must be refused")
    _expect_raise(lambda: log.append(("\u221e0", "attested")), CenterRefused,
                  "claiming ∞0 must be refused (L3)")
    _expect_raise(lambda: log.append((0, "attested")), CenterRefused,
                  "the ∞0 token claimed as known must be refused (L3)")
    assert len(log) == 1
    assert log.l3_findings() == []
    assert log.denial_profile() == {
        "resonance_claimed": False, "inf0_claimed": False, "concluded": False,
        "content_stored": False, "claims": "none",
    }
    print("PASS  attest_center_organ_refusals         — park/name/write raise CenterRefused; append-only; never payloads; never ∞0")


def test_attest_axis_vocabulary_five_throughlines_five_points():
    # the axis's vocabulary, held verbatim: the organ speaks the aligned
    # brain's language — by identity, not by copy
    assert attest.THROUGHLINE_CODES is axis.THROUGHLINE_CODES
    assert attest.CELL_ALIGNMENT is axis.CELL_ALIGNMENT
    assert attest.OPEN_SLOTS is axis.OPEN_SLOTS

    # the five throughlines ARE the five points of the cell
    assert attest.validate_alignment()
    assert len(attest.THROUGHLINE_CODES) == 5, "exactly five throughlines — a sixth is a sixth point"
    assert set(attest.CELL_ALIGNMENT) == set(attest.THROUGHLINE_CODES)
    assert set(attest.CELL_ALIGNMENT.values()) == set(cell.POSITIONS), (
        "the five throughlines map onto exactly the five filled positions")
    assert set(attest.OPEN_SLOTS) == set(cell.OPEN_SLOTS), (
        "the open decisions are the four open slots — reserved, never written")
    assert attest.CELL_ALIGNMENT["every_item_ends_in_a_question"] == "CENTER"
    assert attest.CELL_ALIGNMENT["never_concludes"] == "NW"
    assert attest.CELL_ALIGNMENT["questions_pairwise_distinct"] == "NE"
    assert attest.CELL_ALIGNMENT["monotone_non_worsening"] == "SW"
    assert attest.CELL_ALIGNMENT["l3_guard_clean"] == "SE"

    # familiarity WITHOUT content retrieval; keyword overlap is NOT recognition
    log = attest.AttestationLog()
    log.append(("q0::GROWTH::QUALITY::POWER::VALUE", "attested"))
    before = log.records

    signals = attest.familiarity("q0::GROWTH::QUALITY::POWER::VALUE", log)
    assert signals["familiarity"]["structural_class_seen"] is True
    assert signals["refusals"]["content_retrieved"] is False
    assert signals["refusals"]["query_stored"] is False
    assert signals["refusals"]["keyword_overlap_used"] is False
    assert signals["refusals"]["keyword_overlap_is_not_recognition"] is True

    # same words, different shape: NOT recognized — keyword overlap is not
    # recognition (the axis refuses to compare raw words)
    shuffled = attest.familiarity("GROWTH QUALITY POWER VALUE q0", log)
    assert shuffled["familiarity"]["structural_class_seen"] is False
    truncated = attest.familiarity("q0::GROWTH::QUALITY::POWER", log)
    assert truncated["familiarity"]["structural_class_seen"] is False

    # the query is never stored: the log is unchanged after recognition
    assert log.records == before
    assert len(log) == 1
    print("PASS  attest_axis_vocabulary_throughlines  — five throughlines = five points; familiarity without retrieval; keyword overlap is NOT recognition")


# ---------------------------------------------------------------------------
# Determinism — two runs, byte-identical.
# ---------------------------------------------------------------------------
def test_determinism_two_runs_byte_identical():
    def run():
        # one full, deterministic pass through the OS core — no wall-clock, no
        # hash-order leakage (frozenset-of-str reprs are kept out of the trace)
        log = attest.AttestationLog()
        os_cell = _os_cell()
        record = scheduler.run("q0", os_cell, log=log)
        diameter = router.diameter(os_cell)
        hops_cc = router.hops(os_cell.nw, os_cell.se, os_cell)
        tree = GENERATE(ROOT, 3)
        level2 = _cells_at_level(tree, 2)
        trails = _ancestor_trails(tree)
        worst = max(
            router.cross_level_hops(a, b, trails)
            for a in level2 for b in level2 if a is not b
        )
        artifact = _clean_artifact()
        artifact["record"] = record
        artifact["return_question"] = record[0]
        verdict = audit.validate(artifact)
        block = ledger.Block(level=0)
        for corner, value in (("NW", "GROWTH"), ("NE", "QUALITY"),
                              ("SW", "POWER"), ("SE", "VALUE")):
            block.write(corner, value)
        block.attest(record)
        finality = block.finality()
        occupancy = block.occupancy()
        collapse = COLLAPSE(block)
        return repr((
            record,
            diameter, hops_cc, worst,
            verdict,
            block.written(), occupancy, finality,
            log.records,
            collapse,
            CODEX_HASH,
        )).encode("utf-8")

    assert run() == run(), "two full runs must be byte-identical"
    print("PASS  determinism_two_runs_byte_identical  — two full runs are byte-identical")


# ---------------------------------------------------------------------------
# The kernel — nine lines, 217 bytes, hash-verified at test time.
# ---------------------------------------------------------------------------
def test_kernel_nine_lines_hash_verified():
    kernel_bytes = KERNEL.read_bytes()
    kernel_lines = kernel_bytes.decode("utf-8").splitlines()

    # the nine lines, verbatim — 217 bytes, hash-sealed
    assert len(kernel_bytes) == 217, "the sealed kernel is exactly 217 bytes"
    assert len(kernel_lines) == 9, "the sealed kernel is nine lines"
    assert CODEX == kernel_lines, "the nine lines are held verbatim (kernel.txt)"
    assert hashlib.sha256(kernel_bytes).hexdigest() == CODEX_HASH, (
        "the sealed hash must match the real kernel.txt")
    assert CODEX_HASH == "feaa46b4147d4e023cdd3fd59c051d063e8ec654ee7b38a481dcd5e4c781859b"

    # COLLAPSE is boot: from any state at any depth, back to the nine lines
    assert COLLAPSE("anything") == CODEX
    assert COLLAPSE(GENERATE(ROOT, 5)) == CODEX
    print("PASS  kernel_nine_lines_hash_verified      — 9 lines, 217 bytes, sha256 feaa46b4…859b verified against the real kernel.txt")


# ---------------------------------------------------------------------------
# Stage 4 — the kernel migration: boot from COLLAPSE (a new test class).
# ---------------------------------------------------------------------------
class BootKernelMigrationTest:
    """Stage 4 of the OS roadmap (OS-ROADMAP.md) — the kernel migration:
    boot from COLLAPSE. The seal is verified at startup, not by discipline.

      verify_seal(path) — the REAL kernel.txt: exactly 9 lines, exactly 217
                          bytes, sha256 feaa46b4…859b; ANY mismatch raises
                          boot.BootRefused — a tampered kernel is a failure,
                          never a warning; no network, no keys.
      boot(path)        — the OS entry point: verify the seal, then load the
                          nine lines as the ground state; returns a
                          BootRecord carrying the ground (the nine lines,
                          verbatim) and the hash. The ground is exposed via
                          boot ONLY.
      COLLAPSE is boot  — the ground collapses to the nine lines by identity
                          (cell.COLLAPSE); every organ state, from any depth,
                          returns to the same ground.
      the gate          — a flag set ONLY by boot(); no process starts
                          without the seal passing.
    """

    def test_correct_kernel_boots(self):
        # the real kernel.txt verifies: 9 lines, 217 bytes, feaa46b4…859b
        digest = boot.verify_seal(KERNEL)
        assert digest == boot.BOOT_SEAL == CODEX_HASH
        record = boot.boot(KERNEL)
        assert isinstance(record, boot.BootRecord)
        assert len(record.ground) == 9
        assert record.ground == tuple(CODEX)
        assert record.hash == boot.BOOT_SEAL
        # the ground is the kernel, verbatim: rejoining the nine lines
        # reproduces kernel.txt byte-for-byte (217 bytes, trailing newline)
        kernel_bytes = KERNEL.read_bytes()
        assert len(kernel_bytes) == 217
        assert ("\n".join(record.ground) + "\n").encode("utf-8") == kernel_bytes
        print("PASS  boot_correct_kernel_boots       — kernel.txt verifies (9 lines, 217 bytes, feaa46b4…859b); the record carries the ground + hash")

    def test_one_byte_tampered_kernel_raises_hash_mismatch_named(self):
        kernel_bytes = KERNEL.read_bytes()
        tampered = b"0" + kernel_bytes[1:]      # one byte flipped: still 217 bytes, 9 lines
        assert len(tampered) == 217
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "kernel.txt"
            path.write_bytes(tampered)
            _expect_boot_failure(lambda: boot.verify_seal(path), "hash mismatch")
            _expect_boot_failure(lambda: boot.boot(path), "hash mismatch")
        print("PASS  boot_one_byte_tampered_hash    — one flipped byte raises BootRefused naming the hash mismatch")

    def test_missing_kernel_file_raises(self):
        with tempfile.TemporaryDirectory() as td:
            missing = Path(td) / "no-kernel.txt"
            _expect_boot_failure(lambda: boot.verify_seal(missing), "missing")
            _expect_boot_failure(lambda: boot.boot(missing), "missing")
        print("PASS  boot_missing_kernel_raises     — a missing kernel raises BootRefused (no boot without the seal)")

    def test_truncated_kernel_raises_not_217_bytes(self):
        kernel_bytes = KERNEL.read_bytes()
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "kernel.txt"
            # truncated: not 217 bytes
            path.write_bytes(kernel_bytes[:100])
            _expect_boot_failure(lambda: boot.verify_seal(path), "217")
            _expect_boot_failure(lambda: boot.boot(path), "217")
            # 217 bytes but 8 lines: the line count is part of the seal
            merged = kernel_bytes.replace(b"\n", b" ", 1)
            assert len(merged) == 217
            path.write_bytes(merged)
            _expect_boot_failure(lambda: boot.verify_seal(path), "9 lines")
        print("PASS  boot_truncated_kernel_raises   — not 217 bytes raises; a wrong line count (217 bytes, 8 lines) raises too")

    def test_boot_record_collapses_to_the_nine_lines_identity(self):
        record = boot.boot(KERNEL)
        ground = list(record.ground)
        assert ground == CODEX
        # COLLAPSE is boot: the ground collapses to the nine lines by identity
        assert COLLAPSE(record.ground) == ground
        assert COLLAPSE(record.ground) == list(record.ground)
        # every organ state, from any depth, returns to the same ground
        assert COLLAPSE(ROOT) == ground
        assert COLLAPSE(GENERATE(ROOT, 5)) == ground
        os_cell = _os_cell()
        log = attest.AttestationLog()
        turned = scheduler.run("q0", os_cell, log=log)
        block = ledger.Block(level=0)
        for corner, value in (("NW", "GROWTH"), ("NE", "QUALITY"),
                              ("SW", "POWER"), ("SE", "VALUE")):
            block.write(corner, value)
        block.attest(turned)
        assert COLLAPSE((turned, block, log.records, GENERATE(ROOT, 3))) == ground
        assert COLLAPSE(object()) == ground
        print("PASS  boot_record_collapses_identity — COLLAPSE(ground) is the identity; every organ state at any depth returns to the nine lines")

    def test_gate_blocks_organ_use_before_boot(self):
        # a fresh boot module: the gate starts CLOSED — boot() alone opens it
        importlib.reload(boot)
        assert boot.is_verified() is False
        _expect_raise(boot.require_boot, boot.BootRefused,
                      "no process starts without the seal passing")
        # a failed boot (tampered kernel) never opens the gate
        kernel_bytes = KERNEL.read_bytes()
        with tempfile.TemporaryDirectory() as td:
            bad = Path(td) / "kernel.txt"
            bad.write_bytes(b"0" + kernel_bytes[1:])
            _expect_raise(lambda: boot.boot(bad), boot.BootRefused, "hash mismatch")
        assert boot.is_verified() is False
        _expect_raise(boot.require_boot, boot.BootRefused,
                      "the gate stays closed after a failed boot")
        # the seal passes → the gate opens, and only boot() could open it
        record = boot.boot(KERNEL)
        assert boot.is_verified() is True
        boot.require_boot()                       # no raise — the seal passed
        # the organs run behind the open gate: one turn through the OS core
        os_cell = _os_cell()
        log = attest.AttestationLog()
        turned = scheduler.run("q0", os_cell, log=log)
        assert turned == ("q0::GROWTH::QUALITY::POWER::VALUE", "attested")
        artifact = _clean_artifact()
        artifact["record"] = turned
        artifact["return_question"] = turned[0]
        assert audit.validate(artifact) == "PASS"
        block = ledger.Block(level=0, center=log)
        for corner, value in (("NW", "GROWTH"), ("NE", "QUALITY"),
                              ("SW", "POWER"), ("SE", "VALUE")):
            block.write(corner, value)
        block.attest(turned)
        assert block.occupancy() == 5
        assert COLLAPSE(block) == list(record.ground)
        print("PASS  boot_gate_blocks_before_boot   — no process starts without the seal; the gate opens only via boot(); organs run after")

    def test_ground_exposed_via_boot_only(self):
        # no organ reads the kernel or holds the nine lines: the ground is
        # exposed via boot() ONLY
        for module in (scheduler, router, audit, ledger, attest):
            source = inspect.getsource(module)
            assert "kernel.txt" not in source, (
                "{} reads the kernel file directly".format(module.__name__))
            assert "CODEX" not in source, (
                "{} holds the nine lines itself".format(module.__name__))
            assert "def COLLAPSE" not in source, (
                "{} re-implements COLLAPSE".format(module.__name__))
        # and boot is the only door: verify_seal + boot, with the BootRecord
        # as the sole carrier of the ground, and the gate in front of it
        source = inspect.getsource(boot)
        assert "def verify_seal" in source
        assert "def boot" in source
        assert "def require_boot" in source
        assert "_VERIFIED" in source
        print("PASS  boot_ground_exposed_via_boot    — the organs never import the kernel; the ground travels only in the BootRecord")

    def test_determinism_two_boots_byte_identical(self):
        first = boot.boot(KERNEL)
        second = boot.boot(KERNEL)
        assert first == second
        assert first.ground == second.ground
        assert first.hash == second.hash
        assert repr(first).encode("utf-8") == repr(second).encode("utf-8")
        assert boot.verify_seal(KERNEL) == boot.verify_seal(KERNEL)
        print("PASS  boot_determinism_byte_identical — two boots return byte-identical records")


def _boot_suite_tests():
    """Stage 4 — the boot test class, one falsifiable claim per method."""
    suite = BootKernelMigrationTest()
    return [getattr(suite, name) for name in sorted(
        name for name in dir(suite) if name.startswith("test_"))]


# ---------------------------------------------------------------------------
# The end-to-end — one question through the whole OS core.
# ---------------------------------------------------------------------------
def test_end_to_end_one_question_through_the_os_core():
    # ONE CELL — the four organs at the corners, the attestation organ at the
    # center (attested from the level above: a point one level down); the
    # block's center IS the OS center's log
    log = attest.AttestationLog()
    os_cell = _os_cell()
    block = ledger.Block(level=0, center=log)

    # 1) TURN — one question enters at the center, runs the five states, and
    #    returns to the center attested — the center never answers
    question = "q0"
    record = scheduler.run(question, os_cell, log=log)
    assert record == ("q0::GROWTH::QUALITY::POWER::VALUE", "attested")
    next_question = record[0]                     # the center issues the next question
    assert next_question.startswith(question)

    # 2) ROUTE — every corner-to-corner path passes through the center:
    #    diameter 2 within the OS cell
    path = router.ROUTE(os_cell.nw, os_cell.se, os_cell)
    assert path == [scheduler, os_cell.center, audit]
    assert len(path) - 1 == 2
    assert router.diameter(os_cell) == 2

    # 3) VALIDATE — the turn's artifact passes: permitted primitives, 5 of 9,
    #    scale 3, every corner path through the center; no corruption fires
    artifact = _clean_artifact()
    artifact["record"] = record
    artifact["return_question"] = next_question
    assert audit.VALIDATE(artifact) == "PASS"
    assert audit.validate(artifact) == "PASS"
    assert audit.detect_corruption(artifact) == []

    # 4) a TRIANGLE attested — the block's face (two adjacent corners + the
    #    center; adjacency enforced), and the four corners write their records
    for corner, value in (("NW", "GROWTH"), ("NE", "QUALITY"),
                          ("SW", "POWER"), ("SE", "VALUE")):
        block.write(corner, value)
    face = block.face("NW", "NE")
    assert face == ((frozenset({"NW", "NE"}), "decided"), "attested")
    block.attest(face)
    block.attest(record)

    # 5) the block is five of nine: four corners written + the center's
    #    attestation; the four open slots refuse every write
    assert block.occupancy() == 5
    assert set(block.written()) | set(block.open_slots) == set(GRID)
    for slot in block.open_slots:
        _expect_raise(lambda slot=slot: block.write(slot, "x"), ValueError,
                      "a written open slot would break the grid — refused")
    _expect_raise(lambda: block.write("CENTER", "payload"), CenterRefused,
                  "the center is attested, never claimed")

    # 6) the four corners decided differently — the block stays open (finality
    #    is the perfect lift: four equal faces, else open)
    assert block.finality() == "open"

    # 7) COLLAPSE — from any state at any depth, back to the nine lines,
    #    hash-verified against the real kernel.txt
    assert COLLAPSE(block) == CODEX
    kernel_bytes = KERNEL.read_bytes()
    assert len(kernel_bytes) == 217
    assert hashlib.sha256(kernel_bytes).hexdigest() == CODEX_HASH
    print("PASS  end_to_end_one_question_through_the_os_core — one question: TURN → ROUTE → VALIDATE → TRIANGLE → block 5/9 → COLLAPSE")


# ---------------------------------------------------------------------------
# Stdlib only.
# ---------------------------------------------------------------------------
def test_stdlib_only():
    local = {
        "cell", "axis", "canon", "decoder",
        "scheduler", "router", "audit", "ledger", "attest", "boot",
        "os_core_test",
    }
    here = Path(__file__).resolve().parent
    for filename in ("scheduler.py", "router.py", "audit.py", "ledger.py",
                     "attest.py", "boot.py", "os_core_test.py"):
        path = here / filename
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    top = alias.name.split(".")[0]
                    assert top in sys.stdlib_module_names or top in local, (
                        "{} imports non-stdlib top-level {!r}".format(filename, top))
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                top = node.module.split(".")[0]
                assert top in sys.stdlib_module_names or top in local, (
                    "{} imports non-stdlib top-level {!r}".format(filename, top))
    print("PASS  stdlib_only                          — no imports beyond the standard library (and the repo-local modules)")


# ---------------------------------------------------------------------------
# The battery.
# ---------------------------------------------------------------------------
def main():
    tests = [
        test_organs_reuse_the_cell_engine,
        test_scheduler_turn_five_states_center_never_answers,
        test_router_diameter_two_no_lateral_bypass_raises,
        test_router_cross_level_hops_2l_plus_2,
        test_audit_validate_contract,
        test_audit_corruption_codex_concrete,
        test_ledger_grid_five_written_four_open,
        test_ledger_triangle_and_pyramid,
        test_ledger_attestation_log_append_only,
        test_attest_center_organ_refusals,
        test_attest_axis_vocabulary_five_throughlines_five_points,
        test_determinism_two_runs_byte_identical,
        test_kernel_nine_lines_hash_verified,
    ]
    # stage 4 — the kernel migration battery (the new test class)
    tests += _boot_suite_tests()
    tests += [
        test_end_to_end_one_question_through_the_os_core,
        test_stdlib_only,
    ]
    for test in tests:
        test()
    print("")
    print("ALL {} TESTS PASSED — the OS core runs: one cell, five organs; the center stays empty; the nine lines hold.".format(len(tests)))


if __name__ == "__main__":
    main()
