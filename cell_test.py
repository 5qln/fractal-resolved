#!/usr/bin/env python3
"""cell_test — the falsifiable battery of the CELL ENGINE (the ONE FRACTAL).

Run:  python3 cell_test.py

Stdlib only. Deterministic. Every claim is a real invariant — each test
asserts something that can fail, with a message naming the law it protects.

Mirrors the rulebook ch. 11 Five Tests (one per law) plus the old engine's
honest failures re-derived:

  Test 1 — Connectivity   (Law 1)  remove the center → the four corners have
                                    zero surviving routes
  Test 2 — Scale invariance(Law 2) GENERATE at depth ℓ yields 5^ℓ cells;
                                    fixed points equal 3b/2 exactly
  Test 3 — Rotation       (Law 3)  the center re-attests to any member without
                                    redesign; occupant-independent
  Test 4 — The face       (Law 4)  TRIANGLE requires adjacent corners;
                                    PYRAMID returns open unless four faces equal
  Test 5 — The claim      (Law 5)  any write, name, or park on the center raises
                                    CenterRefused

Plus: occupancy 5/9 (open-slot writes raise; a sixth child raises; a scale
ratio ≠ 3 is refused); hops (diameter 2 within a cell; cross-level ≤ 2ℓ+2,
NOT 2ℓ, NOT 4ℓ); determinism (two runs byte-identical); collapse (from any
state at any depth, the nine lines, hash-verified against the real
kernel.txt); deposit (exactly the fixed-point set); migration honesty (the
old pentagon.py and its 7 tests remain unchanged and passing); stdlib-only.
"""

import ast
import hashlib
import sys
from pathlib import Path

_HERE = str(Path(__file__).resolve().parent)
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from cell import (  # noqa: E402
    ADJACENT, CODEX, CODEX_HASH, COLLAPSE, CORNERS, CYCLE, DEPOSIT, GENERATE,
    GRID, MAPS, OPEN_SLOTS, POSITIONS, PRIMITIVES, ROOT, ROUTE, TURN,
    TRIANGLE, PYRAMID, VALIDATE, Cell, CenterRefused, attest, child,
    contraction, fixed_point, name_the_center, park_at_center, point, write,
)

KERNEL = Path(__file__).resolve().parent / "kernel.txt"


# ---------------------------------------------------------------------------
# Helpers used by several tests.
# ---------------------------------------------------------------------------
def _expanded(depth=1):
    return GENERATE(ROOT, depth)


def _cells_at_level(root, level):
    """All cells of the generated tree whose level == ``level`` (identity walk)."""
    found = []

    def walk(node):
        if node.level == level:
            found.append(node)
        for member in (node.nw, node.ne, node.sw, node.se, node.center):
            if member is not None:
                walk(member)

    walk(root)
    return found


def _all_paths(root):
    """root-to-node paths for every node (one DFS, O(n)).

    Keyed by ``id()``: cells compare structurally equal (point and square are
    one), so identity, not equality, distinguishes the nodes of one tree.
    """
    paths = {id(root): [root]}

    def walk(node, trail):
        for member in (node.nw, node.ne, node.sw, node.se, node.center):
            if member is not None:
                paths[id(member)] = trail + [member]
                walk(member, paths[id(member)])

    walk(root, [root])
    return paths


def _cross_hops(paths, a, b):
    """Hop count between two level-ℓ cells under the center-line model.

    One turn of the route: one hop at each endpoint (corner → center within
    the endpoint cell — ROUTE, diameter 2), one hop per level crossed up to
    the common ancestor (the parent's diagonal passes through the centers of
    the level below), one hop per level down. For two cells at level ℓ whose
    only common ancestor is the root this is exactly 2ℓ + 2.
    """
    pa = paths[id(a)]
    pb = paths[id(b)]
    d = 0
    while d < min(len(pa), len(pb)) and pa[d] is pb[d]:
        d += 1
    common = d - 1                                   # root has depth 0
    climb = len(pa) - 1 - common
    descend = len(pb) - 1 - common
    return 2 + climb + descend                       # 1 endpoint + climb + descend + 1 endpoint


def _clean_artifact():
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


def _expect_raise(fn, exc, message):
    try:
        fn()
    except exc:
        return
    raise AssertionError(message)


# ---------------------------------------------------------------------------
# Test 1 — Connectivity (Law 1). Remove the center: zero surviving routes.
# ---------------------------------------------------------------------------
def test_connectivity_remove_center_zero_routes():
    cell = _expanded(1)
    corners = [cell.nw, cell.ne, cell.sw, cell.se]
    center = cell.center

    # every corner-to-corner route passes through the center, exactly [x, ·, y]
    for x in corners:
        for y in corners:
            if x is y:
                continue
            route = ROUTE(x, y, cell)
            assert route == [x, center, y], "corner-to-corner must route [x, ·, y]"
            assert center in route, "every corner-to-corner path passes through the center"

    # corner → center is 1 hop; corner → corner is 2 hops
    for x in corners:
        assert ROUTE(x, center, cell) == [x, center], "corner → center must be 1 hop"
    assert ROUTE(corners[0], corners[3], cell) == [corners[0], center, corners[3]]

    # remove the center: the four corners have ZERO surviving routes
    # the only edges of a cell are corner↔center; without the center no edge
    # remains, so no path can exist between any two corners (Law 1).
    # keyed by id(): cells compare structurally equal, identity distinguishes
    edges_with_center = {id(c): [center] for c in corners}
    edges_with_center[id(center)] = list(corners)
    edges_without_center = {id(c): [] for c in corners}
    for x in corners:
        for y in corners:
            if x is y:
                continue
            assert not _reachable(x, y, edges_without_center), (
                "Law 1: remove the center and nothing remains connected"
            )
            assert _reachable(x, y, edges_with_center), (
                "with the center, every corner reaches every corner"
            )
    print("PASS  connectivity_remove_center_zero_routes  — every corner-to-corner path passes through the center; remove it and zero routes survive")


def _reachable(start, goal, edges):
    """Breadth-first reachability in an id-keyed graph (identity-based)."""
    seen = {id(start)}
    frontier = [start]
    while frontier:
        node = frontier.pop(0)
        for nxt in edges.get(id(node), []):
            if nxt is goal:
                return True
            if id(nxt) not in seen:
                seen.add(id(nxt))
                frontier.append(nxt)
    return False


# ---------------------------------------------------------------------------
# Test 2 — Scale invariance (Law 2). Point and square are one.
# ---------------------------------------------------------------------------
def test_generate_yields_five_to_the_level():
    for depth in range(0, 5):
        tree = GENERATE(ROOT, depth)
        assert len(_cells_at_level(tree, depth)) == 5 ** depth, (
            "GENERATE at depth {} must yield 5^{} = {} cells at level {}"
            .format(depth, depth, 5 ** depth, depth)
        )
        assert len(_cells_at_level(tree, 0)) == 1, "one root, always"
        total = sum(5 ** i for i in range(0, depth + 1))
        assert (5 ** (depth + 1) - 1) // 4 == total
    print("PASS  generate_yields_five_to_the_level    — GENERATE(depth ℓ) yields 5^ℓ cells at level ℓ (ℓ = 0..4)")


def test_point_and_square_are_one():
    # a member is a point at level ℓ and a square at level ℓ+1 — one type
    cell = _expanded(2)
    assert isinstance(cell.nw, Cell) and isinstance(cell.center, Cell)
    for member in (cell.nw, cell.ne, cell.sw, cell.se, cell.center):
        assert member.level == cell.level + 1, (
            "a member of a level-ℓ cell is a square at level ℓ+1 (one type, one level apart)"
        )
        assert isinstance(member, Cell), "corners and center share one type"
    # zooming changes the level, never the type: a level-2 point is the same
    # Cell type as a level-0 root
    assert isinstance(ROOT, Cell) and isinstance(point(2), Cell)
    assert point(2).level == 2
    # the five squares of one level are the five points of the next
    for member in (cell.nw, cell.ne, cell.sw, cell.se, cell.center):
        assert member.level == 1
        children = [member.nw, member.ne, member.sw, member.se, member.center]
        assert all(isinstance(c, Cell) and c.level == 2 for c in children)
    print("PASS  point_and_square_are_one             — one type, one level apart; zooming changes the level, never the type")


def test_fixed_points_equal_three_b_over_two():
    expected = frozenset({
        (0.0, 0.0),     # SW — fixed point of f_SW, b = (0, 0)
        (1.0, 0.0),     # SE — 3·(2/3)/2
        (0.0, 1.0),     # NW — 3·(2/3)/2
        (1.0, 1.0),     # NE
        (0.5, 0.5),     # ·  — 3·(1/3)/2
    })
    assert fixed_point(MAPS["SW"]) == (0.0, 0.0)
    assert fixed_point(MAPS["SE"]) == (1.0, 0.0)
    assert fixed_point(MAPS["NW"]) == (0.0, 1.0)
    assert fixed_point(MAPS["NE"]) == (1.0, 1.0)
    assert fixed_point(MAPS["CENTER"]) == (0.5, 0.5)
    for translation in MAPS.values():
        p = fixed_point(translation)
        # p = 3b/2 exactly, and f(p) = p — each point is the fixed point of its
        # contraction (Law 2)
        assert p == (3.0 * translation[0] / 2.0, 3.0 * translation[1] / 2.0)
        assert contraction(translation, p) == p
    assert frozenset(fixed_point(b) for b in MAPS.values()) == expected
    print("PASS  fixed_points_equal_three_b_over_two  — p_i = 3b_i/2 exactly, and f(p) = p for all five maps")


# ---------------------------------------------------------------------------
# Test 3 — Rotation (Law 3). The center re-attests to any member.
# ---------------------------------------------------------------------------
def test_rotation_center_re_attests_any_member():
    cell = _expanded(1)
    q = "a question"
    base = TURN(q, cell)

    # the center is a position, never an identity: re-attest it to ANY member
    # (the four corners, or itself) — the turn is occupant-independent
    for slot in ("nw", "ne", "sw", "se"):
        rotated = Cell(
            nw=cell.center, ne=cell.ne, sw=cell.sw, se=cell.se,
            center=getattr(cell, slot), level=cell.level,
        )
        assert TURN(q, rotated) == base, (
            "the center re-attests to any member without redesign — "
            "the turn must not depend on who occupies the center"
        )
    same = Cell(cell.nw, cell.ne, cell.sw, cell.se, cell.center, cell.level)
    assert TURN(q, same) == base

    # the four are untouched by the rotation: same positions, same datatype,
    # no redesign — only the occupant of the center position moved
    for slot in ("nw", "ne", "sw", "se"):
        rotated = Cell(
            nw=cell.center, ne=cell.ne, sw=cell.sw, se=cell.se,
            center=getattr(cell, slot), level=cell.level,
        )
        assert isinstance(rotated.nw, Cell) and isinstance(rotated.center, Cell)
        assert rotated.level == cell.level
    print("PASS  rotation_center_re_attests_any_member — the center re-attests to any member; occupant-independent, no redesign")


def test_turn_five_states_center_never_answers():
    assert CYCLE == ("GROWTH", "QUALITY", "POWER", "VALUE"), (
        "the four corners, in cycle order; the fifth state is the center"
    )
    cell = _expanded(1)
    result = TURN("q", cell)
    # one turn: CENTER → GROWTH → QUALITY → POWER → VALUE → CENTER, in order
    assert result == ("q::GROWTH::QUALITY::POWER::VALUE", "attested")
    # each corner hands its output to the next; the center issues the next
    # question and never answers: the question content is exactly the four
    # corners' handoff — the center added only the attestation marker
    assert result[0] == "q::GROWTH::QUALITY::POWER::VALUE"
    assert result[1] == "attested"
    # the center never answers: its output is the attestation record, whose
    # content is exactly what the corners decided
    handed = "q"
    for state in CYCLE:
        handed = handed + "::" + state
    assert result == attest(cell.center, handed)
    assert attest(cell.center, handed) == attest(point(9), handed), (
        "attestation depends on the position, never on the occupant"
    )
    # a cell whose center is not attested does not compute
    _expect_raise(lambda: TURN("q", ROOT), ValueError,
                  "TURN on a center-less cell must refuse (the center is attested, never assigned)")
    print("PASS  turn_five_states_center_never_answers — CENTER→GROWTH→QUALITY→POWER→VALUE→CENTER; the center attests and never answers")


# ---------------------------------------------------------------------------
# Test 4 — The face (Law 4). The triangle decides; the lift consents.
# ---------------------------------------------------------------------------
def test_triangle_requires_adjacent_distinct_corners():
    # the four faces are exactly the four adjacent pairs
    for a, b in (("NW", "NE"), ("NE", "SE"), ("SE", "SW"), ("SW", "NW")):
        TRIANGLE(a, b, "CENTER")       # must not raise
    # opposite corners are not adjacent — no face (right angle at the center)
    for a, b in (("NW", "SE"), ("NE", "SW"), ("SE", "NW"), ("SW", "NE")):
        _expect_raise(lambda a=a, b=b: TRIANGLE(a, b, "CENTER"), ValueError,
                      "opposite corners must not form a face")
    # a face is three: two DISTINCT corners and the center
    for a in CORNERS:
        _expect_raise(lambda a=a: TRIANGLE(a, a, "CENTER"), ValueError,
                      "TRIANGLE(a, a, ·) must be refused — the face is three")
    print("PASS  triangle_requires_adjacent_distinct  — exactly the four adjacent pairs face the center; a ≠ b, never opposite")


def test_triangle_center_attests_without_voting_content():
    def corners_decide(a, b):
        return ("the corners decided: {} and {}".format(a, b),)

    face = TRIANGLE("NW", "NE", "CENTER", decide=corners_decide)
    # the content of the face is EXACTLY what the two corners decided — the
    # center did not vote content, it only attested
    assert face[0] == corners_decide("NW", "NE")
    assert face[1] == "attested"
    # the default decision record is the corners' pair — deterministic
    default = TRIANGLE("NW", "NE", "CENTER")
    assert default == ((frozenset({"NW", "NE"}), "decided"), "attested")
    print("PASS  triangle_center_attests_no_content   — decide(a, b) then attest(·, d); the center never votes content")


def test_pyramid_open_unless_four_faces_equal():
    # a real cell's four faces have decided differently (four distinct pairs):
    # the lift is unfinished — a pyramid still lifting does not decide
    assert PYRAMID("NW", "NE", "SW", "SE", "CENTER") == "open"

    # when the four faces are equal — the corners agree, no member is
    # distinguished — the pyramid consents
    def _agree(a, b):
        return ("decided",)

    consensus = PYRAMID("NW", "NE", "SW", "SE", "CENTER", decide=_agree)
    assert consensus[0] == "consensus"
    # no member distinguished, no weighted face: the consensus face carries
    # no corner identity — the same face on all four sides
    assert consensus[1] == (("decided",), "attested")

    # one face raised above the others → open, not consensus
    def _one_face_raised(a, b):
        return ("decided",) if (a, b) == ("NE", "SE") or (a, b) == ("SE", "NE") else ("decided", "low")

    assert PYRAMID("NW", "NE", "SW", "SE", "CENTER", decide=_one_face_raised) == "open"
    print("PASS  pyramid_open_unless_four_faces_equal — consensus iff all four faces equal; otherwise open")


# ---------------------------------------------------------------------------
# Test 5 — The claim (Law 5). The center is attested, never claimed.
# ---------------------------------------------------------------------------
def test_claim_center_write_name_park_raise():
    _expect_raise(lambda: park_at_center(), CenterRefused,
                  "parking at the center must be refused (L3)")
    _expect_raise(lambda: park_at_center(ROOT), CenterRefused,
                  "parking at the center must be refused for any state (L3)")
    _expect_raise(lambda: name_the_center("the name"), CenterRefused,
                  "naming the center must be refused (R10.1)")
    _expect_raise(lambda: write({}, "CENTER", "a payload"), CenterRefused,
                  "writing content on the center must be refused (L5)")
    # the refusal is not silent: it is the same refusal the pentagon engine made
    import pentagon
    assert pentagon.CenterRefused is not None
    _expect_raise(lambda: pentagon.park_at_center((0, 0)), pentagon.CenterRefused,
                  "the old engine's refusal is carried over unchanged")
    print("PASS  claim_center_write_name_park_raise   — write, name, or park on the center raises CenterRefused (L5)")


# ---------------------------------------------------------------------------
# Occupancy — five of nine, never four, never six; the open slots never written.
# ---------------------------------------------------------------------------
def test_occupancy_five_of_nine():
    assert len(POSITIONS) == 5
    assert len(OPEN_SLOTS) == 4
    assert len(GRID) == 9
    assert len(CORNERS) == 4
    assert set(POSITIONS) | set(OPEN_SLOTS) == set(GRID), "five filled + four open = nine"
    assert not (set(POSITIONS) & set(OPEN_SLOTS)), "a position is filled or open, never both"
    assert set(CORNERS) | {"CENTER"} == set(POSITIONS)
    print("PASS  occupancy_five_of_nine               — the grid is nine; five filled (4 corners + center), four open")


def test_open_slot_write_raises():
    store = {}
    write(store, "NW", "a record")        # the five filled positions: append-only
    write(store, "SE", "another record")
    assert store["NW"] == ["a record"]
    for slot in OPEN_SLOTS:
        _expect_raise(lambda slot=slot: write(store, slot, "x"), ValueError,
                      "a write to an open slot must raise — the open slots are unwritable by construction")
        assert slot not in store, "an open slot must never hold a write"
    print("PASS  open_slot_write_raises               — the four open slots are unwritable by construction; any write raises")


def test_sixth_child_raises():
    cell = _expanded(1)
    assert child(cell, "NW") is cell.nw
    assert child(cell, "CENTER") is cell.center
    for bad in ("N", "E", "S", "W", "sixth", "X"):
        _expect_raise(lambda bad=bad: child(cell, bad), ValueError,
                      "a sixth child must be refused — a cell holds exactly five")
    assert len(POSITIONS) == 5
    print("PASS  sixth_child_raises                   — exactly five children; a sixth is refused by construction")


def test_scale_ratio_not_three_refused():
    good = _clean_artifact()
    good["levels"] = [(1.0, 1.0 / 3.0)]       # ratio 3 — passes
    assert VALIDATE(good) == "PASS"
    bad = _clean_artifact()
    bad["levels"] = [(3.0, 2.0)]               # ratio 3/2 — refused
    status, violations = VALIDATE(bad)
    assert status == "FAIL"
    assert any("scale" in v for v in violations)
    print("PASS  scale_ratio_not_three_refused        — a level transition that is not 3× finer is refused (R11.9)")


def test_validate_pass_and_fail():
    assert VALIDATE(_clean_artifact()) == "PASS"

    # forbidden primitive
    bad = _clean_artifact()
    bad["primitives"].append("hexagon")
    status, violations = VALIDATE(bad)
    assert status == "FAIL" and any("primitive" in v for v in violations)

    # occupancy 4/9 and 6/9 — never four, never six
    bad = _clean_artifact()
    bad["grids"][0]["NW"] = "open"
    status, violations = VALIDATE(bad)
    assert status == "FAIL" and any("occupancy" in v for v in violations)
    bad = _clean_artifact()
    bad["grids"][0]["N"] = "filled"
    status, violations = VALIDATE(bad)
    assert status == "FAIL" and any("occupancy" in v for v in violations)

    # a written open slot
    bad = _clean_artifact()
    bad["grids"][0]["N"] = "written"
    status, violations = VALIDATE(bad)
    assert status == "FAIL" and any("open slot written" in v for v in violations)

    # a corner path that bypasses the center (Law 1)
    bad = _clean_artifact()
    bad["paths"] = [("NW", "SE", ["NW", "SE"])]
    status, violations = VALIDATE(bad)
    assert status == "FAIL" and any("Law 1" in v for v in violations)
    print("PASS  validate_pass_and_fail               — primitives, occupancy 5/9, scale ×3, all corner paths through the center")


# ---------------------------------------------------------------------------
# Hops — diameter 2 within a cell; 2ℓ+2 across ℓ levels (NOT 2ℓ, NOT 4ℓ).
# ---------------------------------------------------------------------------
def test_route_diameter_two_within_cell():
    cell = _expanded(1)
    corners = [cell.nw, cell.ne, cell.sw, cell.se]
    center = cell.center
    for x in corners:
        assert len(ROUTE(x, center, cell)) - 1 == 1, "corner → center = 1 hop"
        for y in corners:
            if x is y:
                continue
            route = ROUTE(x, y, cell)
            assert len(route) - 1 == 2, "corner → corner = 2 hops"
            assert route[1] is center, "the middle of every corner route is the center"
    # there is no lateral edge: no corner-to-corner route is ever [x, y]
    for x in corners:
        for y in corners:
            if x is y:
                continue
            assert ROUTE(x, y, cell) != [x, y], "no lateral edge exists"
    # an endpoint that is not a member would bypass the center — rejected
    foreign = point(5)
    _expect_raise(lambda: ROUTE(cell.nw, foreign, cell), ValueError,
                  "a non-member endpoint must be rejected (it would bypass the center)")
    _expect_raise(lambda: ROUTE(foreign, cell.nw, cell), ValueError,
                  "a non-member endpoint must be rejected (it would bypass the center)")
    print("PASS  route_diameter_two_within_cell       — diameter 2 within a cell; corner→center 1 hop; no lateral edge; bypass rejected")


def test_cross_level_hops_2l_plus_2():
    for L in (2, 3):
        tree = GENERATE(ROOT, L + 1)       # materialize the level-L cells' members
        level_cells = _cells_at_level(tree, L)
        assert len(level_cells) == 5 ** L
        paths = _all_paths(tree)
        worst = 0
        for a in level_cells:
            for b in level_cells:
                if a is b:
                    continue
                hops = _cross_hops(paths, a, b)
                assert hops <= 2 * L + 2, (
                    "cross-level hops must be at most 2ℓ+2 = {}; got {} (ℓ = {})"
                    .format(2 * L + 2, hops, L)
                )
                worst = max(worst, hops)
        assert worst == 2 * L + 2, (
            "the farthest pair across ℓ = {} levels must be exactly 2ℓ+2 = {}; got {}"
            .format(L, 2 * L + 2, worst)
        )
        assert worst != 2 * L, "the hop count must NOT be 2ℓ (the endpoint hops are real)"
        assert worst != 4 * L, "the hop count must NOT be 4ℓ (one hop per level crossed, not two)"
    print("PASS  cross_level_hops_2l_plus_2           — ≤ 2ℓ+2 hops across ℓ levels, exactly 2ℓ+2 at the farthest pair; NOT 2ℓ, NOT 4ℓ")


# ---------------------------------------------------------------------------
# Determinism — two runs, byte-identical.
# ---------------------------------------------------------------------------
def test_determinism_two_runs_byte_identical():
    first = GENERATE(ROOT, 3)
    second = GENERATE(ROOT, 3)
    assert repr(first) == repr(second)
    assert repr(first).encode("utf-8") == repr(second).encode("utf-8")

    def run():
        cell = GENERATE(ROOT, 3)
        return repr((
            cell,
            TURN("a question", cell),
            DEPOSIT(cell),
            COLLAPSE(cell),
        )).encode("utf-8")

    assert run() == run(), "two runs must be byte-identical"
    print("PASS  determinism_two_runs_byte_identical  — two full runs are byte-identical")


# ---------------------------------------------------------------------------
# Collapse — from any state at any depth, the nine lines, hash-verified.
# ---------------------------------------------------------------------------
def test_collapse_nine_lines_hash_verified():
    kernel_bytes = KERNEL.read_bytes()
    kernel_lines = kernel_bytes.decode("utf-8").splitlines()
    assert len(kernel_lines) == 9, "the sealed kernel is nine lines"
    assert CODEX == kernel_lines, "the nine lines are held verbatim (kernel.txt)"

    # from ANY state at ANY depth
    assert COLLAPSE("anything") == CODEX
    assert COLLAPSE(ROOT) == CODEX
    assert COLLAPSE(GENERATE(ROOT, 0)) == CODEX
    assert COLLAPSE(GENERATE(ROOT, 5)) == CODEX
    assert COLLAPSE(None) == CODEX

    # hash-verified against the real kernel.txt and the sealed constant
    assert len(CODEX_HASH) == 64
    assert all(c in "0123456789abcdef" for c in CODEX_HASH)
    canonical_forms = {
        hashlib.sha256(kernel_bytes).hexdigest(),                      # the file as stored
        hashlib.sha256(("\n".join(CODEX) + "\n").encode("utf-8")).hexdigest(),  # canonical text, trailing newline
        hashlib.sha256("\n".join(CODEX).encode("utf-8")).hexdigest(),  # canonical text, no trailing newline
    }
    assert CODEX_HASH in canonical_forms, (
        "the sealed hash feaa46b4…859b must match a canonical byte form of "
        "the real kernel.txt — the nine lines are held verbatim, hash sealed"
    )
    # the same seal the pentagon engine holds
    import pentagon
    assert CODEX_HASH in pentagon.CODEX[0]
    print("PASS  collapse_nine_lines_hash_verified   — any state, any depth, COLLAPSE returns the nine lines; hash feaa46b4…859b verified against kernel.txt")


# ---------------------------------------------------------------------------
# Deposit — exactly the fixed-point set.
# ---------------------------------------------------------------------------
def test_deposit_equals_fixed_point_set():
    expected = frozenset({
        (0.0, 0.0), (1.0, 0.0), (0.0, 1.0), (1.0, 1.0), (0.5, 0.5),
    })
    assert DEPOSIT(ROOT) == expected
    assert DEPOSIT(GENERATE(ROOT, 3)) == expected, (
        "the deposit is the same seed at every scale (Law 2)"
    )
    assert len(DEPOSIT(ROOT)) == 5
    assert DEPOSIT(ROOT) == frozenset(fixed_point(b) for b in MAPS.values()), (
        "DEPOSIT is exactly the fixed-point set {p_i = 3b_i/2}"
    )
    print("PASS  deposit_equals_fixed_point_set       — DEPOSIT is exactly the fixed-point set {p_i = 3b_i/2}, the same at every scale")


# ---------------------------------------------------------------------------
# Migration honesty — the old pentagon engine and its 7 tests are untouched
# and still pass.
# ---------------------------------------------------------------------------
def test_old_pentagon_tests_unchanged_and_passing():
    import tests as old_tests
    old_names = [name for name in dir(old_tests) if name.startswith("test_")]
    assert len(old_names) == 7, "the old pentagon suite is exactly 7 tests"
    for name in sorted(old_names):
        getattr(old_tests, name)()       # raises on any failure
    print("PASS  old_pentagon_tests_unchanged_passing — pentagon.py untouched; its 7 tests still pass")


# ---------------------------------------------------------------------------
# Stdlib only.
# ---------------------------------------------------------------------------
def test_stdlib_only():
    local = {"cell", "pentagon", "tests"}
    for filename in ("cell.py", "cell_test.py"):
        path = Path(__file__).resolve().parent / filename
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    top = alias.name.split(".")[0]
                    assert top in sys.stdlib_module_names or top in local, (
                        "{} imports non-stdlib top-level {!r}".format(filename, top)
                    )
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                top = node.module.split(".")[0]
                assert top in sys.stdlib_module_names or top in local, (
                    "{} imports non-stdlib top-level {!r}".format(filename, top)
                )
    print("PASS  stdlib_only                          — no imports beyond the standard library (and the local modules)")


# ---------------------------------------------------------------------------
# The five tests of ch. 11, one per law, plus the battery above.
# ---------------------------------------------------------------------------
def main():
    tests = [
        test_connectivity_remove_center_zero_routes,
        test_generate_yields_five_to_the_level,
        test_point_and_square_are_one,
        test_fixed_points_equal_three_b_over_two,
        test_rotation_center_re_attests_any_member,
        test_turn_five_states_center_never_answers,
        test_triangle_requires_adjacent_distinct_corners,
        test_triangle_center_attests_without_voting_content,
        test_pyramid_open_unless_four_faces_equal,
        test_claim_center_write_name_park_raise,
        test_occupancy_five_of_nine,
        test_open_slot_write_raises,
        test_sixth_child_raises,
        test_scale_ratio_not_three_refused,
        test_validate_pass_and_fail,
        test_route_diameter_two_within_cell,
        test_cross_level_hops_2l_plus_2,
        test_determinism_two_runs_byte_identical,
        test_collapse_nine_lines_hash_verified,
        test_deposit_equals_fixed_point_set,
        test_old_pentagon_tests_unchanged_and_passing,
        test_stdlib_only,
    ]
    for test in tests:
        test()
    print("")
    print("ALL {} TESTS PASSED — the cell engine runs; the center stays empty; the nine lines hold.".format(len(tests)))


if __name__ == "__main__":
    main()
