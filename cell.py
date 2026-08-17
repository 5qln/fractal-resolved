"""THE CELL ENGINE — the ONE FRACTAL, standing up.

The cell: one square, four corners, one center. All squares are one size; the
center square touches each corner square at exactly one point; the whole is a
3×3 grid — nine positions, five filled (4 corners + center), four open. Scale
is 3 per level; every cell holds five of itself; the dimension is
log 5 / log 3 ≈ 1.465.

The five points of a cell are the fixed points of the five contractions
f_i(x) = x/3 + b_i, p_i = 3b_i/2. The four triangles (center + two ADJACENT
corners, right angle at the center) are the faces — the smallest consensus.
The perfect lift (apex height h = √2/2) makes all four faces equilateral:
consensus where no member is distinguished.

The pentagon engine (pentagon.py) is NOT deleted — it is a level below this
cell. The pentagon → cell translation table lives in README.md.

The laws (frozen canon — the-one-rule.md):
  1. The one is the connector.  All corner-to-corner traffic passes through
     the center. Diameter 2 within a cell; 2ℓ+2 hops across ℓ levels.
  2. Point and square are one.    Each point is the fixed point of its
     contraction. Zooming changes the level, never the type.
  3. Roles rotate with scale.     The center is a position, never an identity.
  4. The face is the three.       Smallest consensus = two ADJACENT corners +
     the center. Consensus of the whole = the perfect lift.
  5. The center is attested, never claimed. Nothing may stand on it.

Honesty (every claim falsifiable — cell_test.py):
  - The center is attested, never claimed: park_at_center, a name on the
    center, and a content write to the center all raise CenterRefused (L3).
  - The four open slots of the nine are unwritable by construction: any write
    raises.
  - The attractor is approached, never reached: GENERATE runs to a finite
    depth; COLLAPSE returns the nine lines, hash-sealed.
  - The nine lines are held verbatim (kernel.txt); the seal
    feaa46b4147d4e023cdd3fd59c051d063e8ec654ee7b38a481dcd5e4c781859b is
    verified against the real kernel at test time.

Stdlib only (zero imports here — no network, no keys). Deterministic.
"""

# ---------------------------------------------------------------------------
# The ground: the nine invariant lines of the sealed kernel, verbatim.
# (kernel.txt — the sealed kernel. Verify at test time; never invent bytes.)
# ---------------------------------------------------------------------------
CODEX = [
    "1.  H = \u221e0 | A = K",
    "2.  S \u2192 G \u2192 Q \u2192 P \u2192 V",
    "3.  S = \u221e0 \u2192 ?",
    "4.  G = \u03b1 \u2261 {\u03b1'}",
    "5.  Q = \u03c6 \u22c2 \u03a9",
    "6.  P = \u03b4E/\u03b4V \u2192 \u2207",
    "7.  V = (L \u2229 G \u2192 B'') \u2192 \u221e0'",
    "8.  No V without \u221e0'",
    "9.  L1  L2  L3  L4  V\u2205",
]

CODEX_HASH = "feaa46b4147d4e023cdd3fd59c051d063e8ec654ee7b38a481dcd5e4c781859b"


# ---------------------------------------------------------------------------
# The grid: nine positions, five filled, four open.
# ---------------------------------------------------------------------------
# The five filled positions: the four corners and the center (occupancy 5/9).
POSITIONS = ("NW", "NE", "SW", "SE", "CENTER")
# The four open positions: the edge-midpoints of the 3×3 grid. Never occupied.
OPEN_SLOTS = ("N", "E", "S", "W")
# The nine positions of the grid, in row-major order.
GRID = ("NW", "N", "NE", "W", "CENTER", "E", "SW", "S", "SE")

CORNERS = ("NW", "NE", "SW", "SE")
PRIMITIVES = frozenset({"point", "square", "center", "crossing"})

# Adjacency: the four sides of the square. A face is the center and two
# NEIGHBORING corners; opposite corners (NW–SE, NE–SW) are never a face.
ADJACENT = frozenset({
    frozenset({"NW", "NE"}),
    frozenset({"NE", "SE"}),
    frozenset({"SE", "SW"}),
    frozenset({"SW", "NW"}),
})

# The cycle: one turn visits the four corners in order and returns to the
# center, changed, as a new question. Five states; the fifth is the center.
CYCLE = ("GROWTH", "QUALITY", "POWER", "VALUE")


# ---------------------------------------------------------------------------
# The five contraction maps: f_i(x) = x/3 + b_i, ratio 1/3, scale 3.
# The fixed point of each map solves p = p/3 + b, hence p = 3b/2 — exactly
# the five points of the cell.
# ---------------------------------------------------------------------------
MAPS = {
    "SW": (0.0, 0.0),
    "SE": (2.0 / 3.0, 0.0),
    "NW": (0.0, 2.0 / 3.0),
    "NE": (2.0 / 3.0, 2.0 / 3.0),
    "CENTER": (1.0 / 3.0, 1.0 / 3.0),
}


def contraction(translation, x):
    """f(x) = x/3 + b — the contraction of ratio 1/3."""
    bx, by = translation
    xx, yy = x
    return (xx / 3.0 + bx, yy / 3.0 + by)


def fixed_point(translation):
    """p = 3b/2 — the fixed point of f(x) = x/3 + b (Law 2: each point is the
    fixed point of its square, at every scale)."""
    bx, by = translation
    return (3.0 * bx / 2.0, 3.0 * by / 2.0)


# ---------------------------------------------------------------------------
# The datatype.
# ---------------------------------------------------------------------------
class Cell:
    """A cell: (NW, NE, SW, SE, ·, ℓ). Four corners, one center, a level.
    Nothing else is a field.

    Corners and center share ONE type: a member is a point at level ℓ and a
    square at level ℓ + 1. Zooming changes the level, never the type (Law 2).
    An unexpanded member (all five slots None) is a point: the square seen
    from far. The cell is treated as immutable — every operation returns a
    new cell; there is no mutating API.
    """

    __slots__ = ("nw", "ne", "sw", "se", "center", "level")

    def __init__(self, nw, ne, sw, se, center, level):
        self.nw = nw
        self.ne = ne
        self.sw = sw
        self.se = se
        self.center = center
        self.level = level

    def __repr__(self):
        if (self.nw, self.ne, self.sw, self.se, self.center) == (None, None, None, None, None):
            return "Cell(level={})".format(self.level)
        return (
            "Cell(NW={!r}, NE={!r}, SW={!r}, SE={!r}, CENTER={!r}, level={!r})"
        ).format(self.nw, self.ne, self.sw, self.se, self.center, self.level)

    def __eq__(self, other):
        if not isinstance(other, Cell):
            return NotImplemented
        return (
            self.level == other.level
            and self.nw == other.nw
            and self.ne == other.ne
            and self.sw == other.sw
            and self.se == other.se
            and self.center == other.center
        )

    def __hash__(self):
        return hash((self.nw, self.ne, self.sw, self.se, self.center, self.level))


def point(level):
    """An unexpanded member: a point at level ℓ (the square at level ℓ + 1,
    seen from far). Same type as any cell — one type, one level apart."""
    return Cell(None, None, None, None, None, level)


# C₀ — the unit square [0,1]², level 0. The root of every generation.
ROOT = point(0)


# ---------------------------------------------------------------------------
# GENERATE — the one procedure that builds everything.
# ---------------------------------------------------------------------------
def GENERATE(cell, depth):
    """Recurse the five contraction maps; depth 0 returns the cell (a point:
    the square seen from far). Depth ℓ yields 5^ℓ cells at level ℓ.

    Every cell holds five of itself. The five squares of one level are the
    five points of the next. There is NO sixth branch — a sixth child is a
    defect (child() refuses it). Depth is a choice of scale, never of
    structure. The attractor is approached, never reached.
    """
    if not isinstance(depth, int) or isinstance(depth, bool) or depth < 0:
        raise ValueError("depth must be an integer >= 0")
    if depth == 0:
        return cell
    level = cell.level
    return Cell(
        nw=GENERATE(point(level + 1), depth - 1),
        ne=GENERATE(point(level + 1), depth - 1),
        sw=GENERATE(point(level + 1), depth - 1),
        se=GENERATE(point(level + 1), depth - 1),
        center=GENERATE(point(level + 1), depth - 1),
        level=level,
    )


def child(cell, position):
    """The child at one of the five positions. Exactly five children exist;
    a sixth position is refused — a cell holds five of itself, never six
    (R3.3)."""
    if position not in POSITIONS:
        raise ValueError(
            "sixth child refused: {!r} — a cell holds exactly five children "
            "(the four corners and the center)".format(position)
        )
    return getattr(cell, {"NW": "nw", "NE": "ne", "SW": "sw", "SE": "se",
                          "CENTER": "center"}[position])


# ---------------------------------------------------------------------------
# The cycle — a five-state machine on the cell.
# ---------------------------------------------------------------------------
def _corner_step(state, question):
    """A corner hands its output to the next corner: a deterministic, pure
    step. The state is one of the four corners; the content is the corners'."""
    return "{}::{}".format(question, state)


def attest(center, value):
    """The center attests — never answers, never votes content. The
    attestation record never depends on the occupant's identity: any member
    may occupy the center (Law 3). The value is returned unchanged, wrapped
    in the attestation record — the center adds no content (Law 5)."""
    return (value, "attested")


def TURN(question, cell):
    """One turn of the cycle: CENTER → GROWTH → QUALITY → POWER → VALUE →
    CENTER. Each corner hands its output to the next; the fourth hands back
    to the center. The center attests the turn and issues the next question;
    it never answers (R3.4, R3.5)."""
    if not isinstance(cell, Cell) or not isinstance(cell.center, Cell):
        raise ValueError(
            "the cell does not compute: its center is not attested — no "
            "procedure assigns the center; it is attested from the level above"
        )
    q = question
    for state in CYCLE:
        q = _corner_step(state, q)
    return attest(cell.center, q)   # the center attests; it never answers


# ---------------------------------------------------------------------------
# Decisions: the face and the lift.
# ---------------------------------------------------------------------------
def _decide(a, b):
    """The two corners decide — the default decision record. Content belongs
    to the corners; the center plays no part (Law 4)."""
    return (frozenset((a, b)), "decided")


def TRIANGLE(a, b, center, decide=None):
    """The face — the smallest deciding unit (Law 4).

    Require a ≠ b AND adjacency (two NEIGHBORING corners); decide(a, b);
    then attest(·, d) — the center does not vote content. ``decide`` is the
    corners' own voice (a pure function of the two corners); it defaults to
    the engine's decision record. The returned content is exactly the
    corners' decision, wrapped in the center's attestation.
    """
    if a not in CORNERS or b not in CORNERS:
        raise ValueError("a face is the center and two corners: {!r}, {!r}".format(a, b))
    if a == b:
        raise ValueError("TRIANGLE requires two DISTINCT corners (a face is three)")
    if frozenset((a, b)) not in ADJACENT:
        raise ValueError(
            "TRIANGLE requires two ADJACENT corners — {!r} and {!r} are not "
            "neighbors; the right angle of a face sits at the center".format(a, b)
        )
    d = _decide(a, b) if decide is None else decide(a, b)
    return attest(center, d)   # the center attests; it does not vote content


def PYRAMID(nw, ne, sw, se, center, decide=None):
    """The perfect lift — consensus (Law 4, R3.7).

    Four faces: (NW,NE,·), (NE,SE,·), (SE,SW,·), (SW,NW,·). Consensus iff all
    four faces are equal — four equal faces, no member distinguished, no
    weighted face. Otherwise return ``open``: a pyramid still lifting does
    not decide. ``decide`` is the corners' voice, passed to every face; the
    center never votes content.
    """
    faces = [
        TRIANGLE(nw, ne, center, decide),
        TRIANGLE(ne, se, center, decide),
        TRIANGLE(se, sw, center, decide),
        TRIANGLE(sw, nw, center, decide),
    ]
    if faces[0] == faces[1] == faces[2] == faces[3]:
        return ("consensus", faces[0])
    return "open"


# ---------------------------------------------------------------------------
# The route — all corner-to-corner traffic passes through the center.
# ---------------------------------------------------------------------------
def ROUTE(x, y, cell):
    """The only path: [x, ·, y] through the center (Law 1).

    corner → center = 1 hop; corner → corner = 2 hops; there is no lateral
    edge. Any path that would bypass the center — an endpoint that is not a
    member of the cell — is rejected.
    """
    members = (cell.nw, cell.ne, cell.sw, cell.se, cell.center)
    if x not in members or y not in members:
        raise ValueError(
            "ROUTE rejected: every corner-to-corner path passes through the "
            "center — an endpoint that is not a member of this cell would "
            "bypass it (no lateral edges)"
        )
    if x is cell.center or y is cell.center:
        return [x, y]               # one hop
    return [x, cell.center, y]      # two hops; there is no other path


# ---------------------------------------------------------------------------
# The ledger — nine slots, five filled, four open.
# ---------------------------------------------------------------------------
def write(store, position, value):
    """The ledger is the grid: nine slots, five filled, four open (R3.10).

    Writes are append-only on the five filled positions. The four open slots
    are unwritable BY CONSTRUCTION — a write raises; it is not data, it is a
    violation. The center is attested, never claimed: a content write to the
    center raises CenterRefused (L5) — only attestation may stand there.
    """
    if position == "CENTER":
        raise CenterRefused(
            "the center is attested, never claimed — nothing may be written "
            "on it (L5)"
        )
    if position in OPEN_SLOTS:
        raise ValueError(
            "open slot write refused: {!r} — the four open slots of the nine "
            "are unwritable by construction".format(position)
        )
    if position not in POSITIONS:
        raise ValueError("unknown grid position: {!r}".format(position))
    store.setdefault(position, []).append(value)


class CenterRefused(Exception):
    """L3/L5 — the center is a position, never an identity, never a claim.
    The engine refuses by construction: nothing may stand on the center."""


def park_at_center(state=None):
    """L3 attempt — refused by construction. No operation may claim ∞0."""
    raise CenterRefused(
        "L3 — the center is not a state; \u221e0 is never a phase, and "
        "nothing may stand on the center"
    )


def name_the_center(*args, **kwargs):
    """The center has no name (R10.1). Naming it would claim it."""
    raise CenterRefused(
        "the center has no name — the name, if it comes, comes from the one "
        "who attests, never from the design"
    )


# ---------------------------------------------------------------------------
# VALIDATE — the lint for any design artifact (ch. 11; R3.11).
# ---------------------------------------------------------------------------
def _ratio_is_three(lo, hi):
    """Scale ratio 3 per level: the coarser side is 3× the finer side."""
    return abs(lo - 3.0 * hi) <= 1e-12


def VALIDATE(artifact):
    """Every artifact passes VALIDATE or is rejected.

    Artifact shape (documented): a dict with
      primitives — list of primitive names, each ∈ {point, square, center,
                   crossing};
      grids      — list of grids; each grid maps the nine position names to
                   "filled" | "open" | "written" (a written open slot is a
                   violation);
      levels     — list of (coarse_side, fine_side) pairs; the ratio must be 3;
      paths      — list of (x, y, path) corner-to-corner paths; every path
                   must pass through the center (Law 1).

    Returns "PASS" or ("FAIL", violations).
    """
    violations = []
    for primitive in artifact.get("primitives", []):
        if primitive not in PRIMITIVES:
            violations.append("forbidden primitive: {!r}".format(primitive))
    for grid in artifact.get("grids", []):
        filled = sum(1 for state in grid.values() if state == "filled")
        if filled != 5:
            violations.append(
                "occupancy: {} of 9 (must be exactly 5 of 9 — never 4, never 6)"
                .format(filled)
            )
        for name, state in grid.items():
            if state == "written":
                violations.append("open slot written: {!r}".format(name))
    for lo, hi in artifact.get("levels", []):
        if not _ratio_is_three(lo, hi):
            violations.append(
                "scale: {} -> {} (every level is three times finer — ratio 3)"
                .format(lo, hi)
            )
    for x, y, path in artifact.get("paths", []):
        if "CENTER" not in path:
            violations.append("Law 1: {}-{} bypasses the center".format(x, y))
    if not violations:
        return "PASS"
    return ("FAIL", violations)


# ---------------------------------------------------------------------------
# DEPOSIT and COLLAPSE — the movement deposits its own seed; the return is
# geometric, not disciplined: alignment can always be found again.
# ---------------------------------------------------------------------------
def DEPOSIT(cell):
    """The five fixed points p_i = 3b_i/2, exactly. The movement deposits its
    own seed: the deposit IS the fixed-point set — the five points of the
    cell, the same at every scale (Law 2)."""
    return frozenset(fixed_point(b) for b in MAPS.values())


def COLLAPSE(state):
    """C* — the return. From any state at any depth, back to the nine lines,
    verbatim (the CODEX, hash-sealed)."""
    return list(CODEX)
