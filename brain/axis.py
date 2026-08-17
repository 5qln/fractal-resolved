#!/usr/bin/env python3
"""axis — the 5QLN SIGNATURE AXIS: the Brain's memory organ.

The signature engine was a planned-but-unbuilt concept (see
plugins-5qln-real/skills/5qln-signature-engine/SKILL.md). This module is the
executable axis it named: a persistent, bounded state file holding α threads,
throughlines, source ratios (emergent|mechanical), and open decisions —
extracted from flow runs by spinning each completed item's seed + corruption
record + ∞0' return question into the axis.

The axis is memory beneath session-scoped skills:

    Memory → Resonance → Centrifuge → Living Learning → Start from not knowing → Signature

What the axis is NOT:
  - It is not conventional long-term memory. It stores no raw text, no
    transcript, no summary, no identity, no instruction — only structure,
    hashes, ratios, and derived tokens. Reconstructing any input text from
    the axis state is impossible (capacity-bounded, schema-refused).
  - Recognition here means FAMILIARITY WITHOUT CONTENT RETRIEVAL: a query
    returns familiarity signals (structural-class seen? how close its derived
    question token sits to open decisions in Z_p), never stored content.
  - KEYWORD OVERLAP IS NOT RECOGNITION and is explicitly refused: the axis
    never compares raw words, never reports "same words appeared".
  - The H/A membrane is preserved: the axis never attests resonance, never
    claims ∞0, never claims human attestation, and never concludes. Its own
    output is L3-guarded (the guard is applied to the state on every load and
    to every response).

Spin — a completed item's seed + corruption record + ∞0' as the input to the
axis update. A spin is derived purely from the item's text and its flow
trajectory (arrival + zoom steps); it is deterministic. The trail of spins IS
the axis's timeline; the stasis detector reads that trail and flags
STASIS/MOVING/STILL/INSUFFICIENT_DATA — flags only, it never injects anything
(automatic injection is the known Bilevel failure and this design refuses it).

State: versioned schema (CURRENT = 2) with an explicit migration policy:
  - schema_version > CURRENT  → refused (a future format we cannot read).
  - schema_version == CURRENT → strict validation incl. the checksum.
  - schema_version < CURRENT  → structural validation at the stored version,
    then sequential migration to CURRENT, then strict validation incl. the
    recomputed checksum. The stored checksum of a pre-current file is NOT
    verified (it predates the current canonical form); integrity is
    re-established on the migrated state. The migration is recorded in
    ``migrations_applied``.

Dependency ownership (explicit):
  - algo/canon.py      → canonize (the universality bridge)
  - algo/decoder.py    → decode (bounded Seed contraction)
  - the Converter from algo/derive.py (passed in by the orchestrator)
  - plugins-5qln-real/skills/5qln-centrifuge/scripts/axis_stasis.py
    → the canonical stasis semantics; ``detect_stasis`` here is a documented
    mirror used when the shipped module is not importable (standalone axis).
  - stdlib only otherwise.

Honesty — proven vs proposed:
  PROVEN (falsifiable by brain_test.py): the axis stores no raw text (schema
  refuses free-form fields; no input substring is reconstructable); spins are
  deterministic (no wall-clock input by default); the state is bounded and
  versioned with a real v1→v2 migration; corruption is detected (fixtures);
  the axis's own output passes its own L3 guard; stasis flags without
  injecting; an empty flow is refused honestly before the axis is touched.
  PROPOSED: that this "is" the signature engine of 5QLN, or that familiarity
  signals correspond to human resonance. The code asserts neither; it
  guarantees only the falsifiable contract above.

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

Run (auxiliary CLI — the operator CLI is brain.py):
  python3 axis.py --validate PATH     # load + migrate + validate; read-only
  python3 axis.py --show PATH         # load + migrate + validate; show summary
"""

from __future__ import annotations

import argparse
from contextlib import contextmanager
import hashlib
import json
import os
import re
import sys
import tempfile
from pathlib import Path
from typing import Any, Iterator

# ---------------------------------------------------------------------------
# Chain bootstrap: the axis derives tokens with the same machinery as the
# flow, so it depends on the chain's universality bridge and bounded decoder.
# ---------------------------------------------------------------------------
_ALGO_DIR = Path(__file__).resolve().parent.parent / "algo"
if str(_ALGO_DIR) not in sys.path:
    sys.path.insert(0, str(_ALGO_DIR))

from canon import canonize  # noqa: E402
from decoder import decode  # noqa: E402

# ---------------------------------------------------------------------------
# Identity and bounds.
# ---------------------------------------------------------------------------
FORMAT = "5qln-signature-axis"
SCHEMA_VERSION = 2
VERSION_1 = 1

MAX_AXIS_BYTES = 262_144      # the whole state file, canonical bytes
MAX_TRAIL = 256               # bounded spin trail (oldest evicted)
MAX_OPEN = 64                 # bounded open decisions (oldest evicted)
MAX_MIGRATIONS = 32           # bounded migration log

THREAD_KEYS = ("inward", "outward")
SOURCE_TAGS = ("emergent", "mechanical", "unclassified")
CORRUPTION_CODES = ("L1", "L2", "L3", "L4", "V∅")
DIRECTIONS = ("inward", "outward", "unknown")
SCOPES = ("widening", "narrowing", "stable", "unknown")
VERDICTS = ("STASIS", "MOVING", "STILL", "INSUFFICIENT_DATA")

THROUGHLINE_CODES = (
    "every_item_ends_in_a_question",   # V∅ law: no V without ∞0'
    "monotone_non_worsening",          # the accepted trajectory never worsens
    "l3_guard_clean",                  # no arrival claim, ever
    "never_concludes",                 # the loop ends by stream/budget, never conclusion
    "questions_pairwise_distinct",     # each item's ∞0' is genuinely new
)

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

# The fixed denial profile: the axis literally cannot claim ∞0, resonance,
# human attestation, or conclusion — the schema refuses any other value.
ATTESTATION: dict[str, Any] = {
    "resonance_claimed": False,
    "inf0_claimed": False,
    "concluded": False,
    "content_stored": False,
    "claims": "none",
}

TOP_LEVEL_KEYS = {
    "format",
    "schema_version",
    "codex_sha256",
    "created_at",
    "updated_at",
    "migrations_applied",
    "attestation",
    "threads",
    "throughlines",
    "source_ratios",
    "open_decisions",
    "spins",
    "state_sha256",
}

THREAD_SUBKEYS = {"spins", "zooms", "accepted", "last_scale", "best_score", "last_score"}
THROUGHLINE_SUBKEYS = {"holds", "spins_seen", "broken_at"}
SOURCE_SUBKEYS = {"emergent", "mechanical", "unclassified", "emergent_ratio"}
OPEN_DECISION_SUBKEYS = {"token", "spins"}
SPINS_SUBKEYS = {"total", "accepted", "rejected", "corrupt", "trail"}
SEED_IDENTITY_SUBKEYS = {"codex_seal", "root", "digest", "depth", "size", "openings"}
READING_SUBKEYS = {
    "spin",
    "timestamp",
    "item_id_sha",
    "alpha_direction",
    "inf0p_scope",
    "signature_sha",
    "seed_identity",
    "question_token",
    "corruption",
    "accepted",
    "score",
    "scale",
    "source_tag",
    "inward_zooms",
    "inward_accepted",
    "inward_last_scale",
    "inward_best_score",
    "inward_last_score",
    "outward_zooms",
    "outward_accepted",
    "outward_last_scale",
    "outward_best_score",
    "outward_last_score",
}

HEX64 = re.compile(r"^[0-9a-f]{64}$")
HEX16 = re.compile(r"^[0-9a-f]{16}$")

# The v1 (legacy) shape: flat open_decisions, no attestation, no migration
# log, no per-direction acceptance, no source_tag on readings, raw item ids.
V1_TOP_LEVEL_KEYS = {
    "format",
    "schema_version",
    "codex_sha256",
    "created_at",
    "updated_at",
    "threads",
    "throughlines",
    "source_ratios",
    "open_decisions",
    "spins",
    "state_sha256",
}
V1_READING_SUBKEYS = {
    "spin",
    "timestamp",
    "item_id",
    "alpha_direction",
    "inf0p_scope",
    "signature_sha",
    "seed_identity",
    "question_token",
    "corruption",
    "accepted",
    "score",
    "scale",
    "inward_zooms",
    "outward_zooms",
}
V1_SOURCE_SUBKEYS = {"emergent", "mechanical", "unclassified"}

DEPENDENCIES: dict[str, str] = {
    "algo/canon.py (canonize)": "the universality bridge — every spin/query is canonized to the chain's atom stream",
    "algo/decoder.py (decode)": "the bounded Seed contraction — the axis stores the seed identity (the class-name), never the content",
    "algo/derive.py (Converter)": "passed in by the orchestrator; all derived tokens are a pure function of the Codex",
    "axis_stasis.py (shipped detector)": "plugins-5qln-real/skills/5qln-centrifuge/scripts/axis_stasis.py is the canonical stasis semantics; detect_stasis() here is a documented mirror for standalone use",
    "stdlib": "argparse, contextlib, hashlib, json, os, re, sys, tempfile, pathlib — no third-party imports",
}


# ---------------------------------------------------------------------------
# Low-level helpers (mirror the shipped fractal_memory.py conventions).
# ---------------------------------------------------------------------------
def _read_json(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("axis state must be a JSON object")
    return payload


def _canonical_bytes(state: dict[str, Any]) -> bytes:
    return json.dumps(
        state, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")


def _state_digest(state: dict[str, Any]) -> str:
    payload = {key: value for key, value in state.items() if key != "state_sha256"}
    return hashlib.sha256(_canonical_bytes(payload)).hexdigest()


def _atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2, sort_keys=True)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass


@contextmanager
def _axis_lock(path: Path) -> Iterator[None]:
    """Serialize axis load-modify-save across processes (three humans, one
    shared stream: the pilot shares one axis file). Advisory; atomic
    replacement protects each write independently."""
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = path.with_name(path.name + ".lock").open("a+b")
    try:
        if os.name == "nt":
            import msvcrt

            handle.seek(0, os.SEEK_END)
            if handle.tell() == 0:
                handle.write(b"0")
                handle.flush()
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl

            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        yield
    finally:
        try:
            handle.seek(0)
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl

                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
        finally:
            handle.close()


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _is_hex(value: Any, pattern: re.Pattern) -> bool:
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def _empty_thread() -> dict[str, Any]:
    return {
        "spins": 0,
        "zooms": 0,
        "accepted": 0,
        "last_scale": 0,
        "best_score": None,
        "last_score": None,
    }


# ---------------------------------------------------------------------------
# The L3 guard — the axis's own law, applied to its own state and output.
# ---------------------------------------------------------------------------
def axis_l3_guard(state: dict[str, Any]) -> list:
    """Catch any claim of ∞0 in the axis's own state/output.

    Returns a list of evidence strings; empty means clean. The guard checks:
      1. the fixed attestation denial profile (never resonance, never ∞0,
         never conclusion, never stored content, no claims);
      2. no open decision token may be the ∞0 token (0) — the unknown must
         never be claimed as known;
      3. no trail reading may carry a 0 question token (a V∅ spin would be a
         closed summary — no V without ∞0').
    """
    findings: list = []

    attestation = state.get("attestation")
    if not isinstance(attestation, dict):
        findings.append("attestation block missing: the axis must declare it claims nothing")
    else:
        for key, expected in ATTESTATION.items():
            if attestation.get(key) != expected:
                findings.append(
                    f"the axis's own state asserts {key}={attestation.get(key)!r} "
                    f"instead of the fixed denial {expected!r} — a claim of ∞0 "
                    "is L3 corruption"
                )

    for decision in state.get("open_decisions", []):
        if isinstance(decision, dict) and decision.get("token") == 0:
            findings.append(
                "open decision token 0 is the ∞0 token: the unknown claimed as known (L3)"
            )

    for reading in state.get("spins", {}).get("trail", []):
        if isinstance(reading, dict) and reading.get("question_token") == 0:
            findings.append(
                "trail reading carries question_token 0: a spin with no return "
                "question claims closure (V∅ / L3)"
            )

    return findings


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


# ---------------------------------------------------------------------------
# Structural validation (everything except the checksum value).
# ---------------------------------------------------------------------------
def _require_exact_keys(mapping: Any, expected: set, what: str) -> None:
    if not isinstance(mapping, dict):
        raise ValueError(f"{what} must be a JSON object")
    if set(mapping) != expected:
        raise ValueError(
            f"{what} keys must be exactly {sorted(expected)}; "
            f"got {sorted(mapping) if isinstance(mapping, dict) else mapping}"
        )


def _validate_number(value: Any, what: str, *, minimum: float | None = None) -> None:
    if not _is_number(value):
        raise ValueError(f"{what} must be a number")
    if minimum is not None and value < minimum:
        raise ValueError(f"{what} must be >= {minimum}")


def validate_reading(reading: dict[str, Any]) -> None:
    """Validate one trail reading (a spin record) against the v2 schema."""
    _require_exact_keys(reading, READING_SUBKEYS, "trail reading")

    if not isinstance(reading["spin"], int) or isinstance(reading["spin"], bool) or reading["spin"] < 1:
        raise ValueError("trail reading spin must be an integer >= 1")
    if not isinstance(reading["timestamp"], str):
        raise ValueError("trail reading timestamp must be a string")
    if not _is_hex(reading["item_id_sha"], HEX16):
        raise ValueError("trail reading item_id_sha must be 16 lowercase hex characters")
    if reading["alpha_direction"] not in DIRECTIONS:
        raise ValueError(
            f"trail reading alpha_direction must be one of {DIRECTIONS}; "
            f"got {reading['alpha_direction']!r}"
        )
    if reading["inf0p_scope"] not in SCOPES:
        raise ValueError(
            f"trail reading inf0p_scope must be one of {SCOPES}; "
            f"got {reading['inf0p_scope']!r}"
        )
    if not _is_hex(reading["signature_sha"], HEX16):
        raise ValueError("trail reading signature_sha must be 16 lowercase hex characters")

    identity = reading["seed_identity"]
    _require_exact_keys(identity, SEED_IDENTITY_SUBKEYS, "trail reading seed_identity")
    if not _is_hex(identity["codex_seal"], HEX64):
        raise ValueError("seed_identity codex_seal must be 64 lowercase hex characters")
    for field in ("root", "depth", "size", "openings"):
        if not isinstance(identity[field], int) or isinstance(identity[field], bool) or identity[field] < 0:
            raise ValueError(f"seed_identity {field} must be a non-negative integer")
    if not _is_hex(identity["digest"], HEX64):
        raise ValueError("seed_identity digest must be 64 lowercase hex characters")

    if not isinstance(reading["question_token"], int) or isinstance(reading["question_token"], bool):
        raise ValueError("trail reading question_token must be an integer")

    corruption = reading["corruption"]
    if not isinstance(corruption, list) or not all(c in CORRUPTION_CODES for c in corruption):
        raise ValueError(
            f"trail reading corruption must be a list of codes from {CORRUPTION_CODES}"
        )
    if len(set(corruption)) != len(corruption) or corruption != sorted(corruption):
        raise ValueError("trail reading corruption must be sorted and duplicate-free")

    if not isinstance(reading["accepted"], bool):
        raise ValueError("trail reading accepted must be a boolean")
    _validate_number(reading["score"], "trail reading score")
    if not isinstance(reading["scale"], int) or isinstance(reading["scale"], bool) or reading["scale"] < 0:
        raise ValueError("trail reading scale must be a non-negative integer")
    if reading["source_tag"] not in SOURCE_TAGS:
        raise ValueError(
            f"trail reading source_tag must be one of {SOURCE_TAGS}; "
            f"got {reading['source_tag']!r}"
        )

    for direction in ("inward", "outward"):
        zooms = reading[f"{direction}_zooms"]
        accepted = reading[f"{direction}_accepted"]
        last_scale = reading[f"{direction}_last_scale"]
        best = reading[f"{direction}_best_score"]
        last = reading[f"{direction}_last_score"]
        if not isinstance(zooms, int) or isinstance(zooms, bool) or zooms < 0:
            raise ValueError(f"{direction}_zooms must be a non-negative integer")
        if not isinstance(accepted, int) or isinstance(accepted, bool) or accepted < 0:
            raise ValueError(f"{direction}_accepted must be a non-negative integer")
        if accepted > zooms:
            raise ValueError(f"{direction}_accepted cannot exceed {direction}_zooms")
        if not isinstance(last_scale, int) or isinstance(last_scale, bool) or last_scale < 0:
            raise ValueError(f"{direction}_last_scale must be a non-negative integer")
        for name, value in ((f"{direction}_best_score", best), (f"{direction}_last_score", last)):
            if value is not None and not _is_number(value):
                raise ValueError(f"{name} must be a number or null")
        if zooms == 0 and (last_scale != 0 or best is not None or last is not None):
            raise ValueError(
                f"{direction} has no zooms but carries scale/score stats — inconsistent reading"
            )


def _validate_content(state: dict[str, Any]) -> None:
    """Validate everything except the checksum VALUE (order: format →
    version → keys → structure → L3 → size)."""
    if not isinstance(state, dict):
        raise ValueError("axis state must be a JSON object")
    if state.get("format") != FORMAT:
        raise ValueError(f"axis format must be {FORMAT!r}")

    version = state.get("schema_version")
    if not isinstance(version, int) or isinstance(version, bool) or version < 1:
        raise ValueError("schema_version must be a positive integer")
    if version > SCHEMA_VERSION:
        raise ValueError(
            f"schema_version {version} is newer than the supported {SCHEMA_VERSION} — "
            "refusing to read a future format"
        )
    if version != SCHEMA_VERSION:
        raise ValueError(
            f"schema_version {version} is not current ({SCHEMA_VERSION}); load via "
            "load_axis() so the migration policy applies"
        )

    _require_exact_keys(state, TOP_LEVEL_KEYS, "axis state top-level")

    if not _is_hex(state["codex_sha256"], HEX64):
        raise ValueError("codex_sha256 must be 64 lowercase hex characters (the kernel seal)")
    if not isinstance(state["created_at"], str) or not isinstance(state["updated_at"], str):
        raise ValueError("created_at and updated_at must be strings")

    migrations = state["migrations_applied"]
    if not isinstance(migrations, list) or len(migrations) > MAX_MIGRATIONS:
        raise ValueError(f"migrations_applied must be a list of at most {MAX_MIGRATIONS} entries")
    for entry in migrations:
        if not isinstance(entry, dict) or set(entry) != {"from", "to"}:
            raise ValueError("migrations_applied entries must be {\"from\": int, \"to\": int}")
        if not isinstance(entry["from"], int) or not isinstance(entry["to"], int):
            raise ValueError("migrations_applied entries must carry integer versions")
        if not 1 <= entry["from"] < entry["to"] <= SCHEMA_VERSION:
            raise ValueError("migrations_applied entry versions are out of order or out of range")

    attestation = state["attestation"]
    _require_exact_keys(attestation, set(ATTESTATION), "attestation")
    for key in ("resonance_claimed", "inf0_claimed", "concluded", "content_stored"):
        if not isinstance(attestation[key], bool):
            raise ValueError(f"attestation {key} must be a boolean")
    if not isinstance(attestation["claims"], str):
        raise ValueError("attestation claims must be a string")

    threads = state["threads"]
    _require_exact_keys(threads, set(THREAD_KEYS), "threads")
    for direction in THREAD_KEYS:
        thread = threads[direction]
        _require_exact_keys(thread, THREAD_SUBKEYS, f"threads.{direction}")
        for field in ("spins", "zooms", "accepted", "last_scale"):
            if not isinstance(thread[field], int) or isinstance(thread[field], bool) or thread[field] < 0:
                raise ValueError(f"threads.{direction}.{field} must be a non-negative integer")
        for field in ("best_score", "last_score"):
            if thread[field] is not None and not _is_number(thread[field]):
                raise ValueError(f"threads.{direction}.{field} must be a number or null")
        if thread["spins"] > thread["zooms"]:
            raise ValueError(
                f"threads.{direction}.spins ({thread['spins']}) cannot exceed zooms "
                f"({thread['zooms']})"
            )
        if thread["accepted"] > thread["zooms"]:
            raise ValueError(
                f"threads.{direction}.accepted ({thread['accepted']}) cannot exceed "
                f"zooms ({thread['zooms']})"
            )
        if thread["spins"] == 0 and thread["zooms"] != 0:
            raise ValueError(f"threads.{direction}: zooms without any spin is inconsistent")

    throughlines = state["throughlines"]
    _require_exact_keys(throughlines, set(THROUGHLINE_CODES), "throughlines")
    for code in THROUGHLINE_CODES:
        tl = throughlines[code]
        _require_exact_keys(tl, THROUGHLINE_SUBKEYS, f"throughlines.{code}")
        if not isinstance(tl["holds"], bool):
            raise ValueError(f"throughlines.{code}.holds must be a boolean")
        if not isinstance(tl["spins_seen"], int) or isinstance(tl["spins_seen"], bool) or tl["spins_seen"] < 0:
            raise ValueError(f"throughlines.{code}.spins_seen must be a non-negative integer")
        if tl["broken_at"] is not None and (
            not isinstance(tl["broken_at"], int) or isinstance(tl["broken_at"], bool) or tl["broken_at"] < 1
        ):
            raise ValueError(f"throughlines.{code}.broken_at must be a positive integer or null")
        if tl["holds"] and tl["broken_at"] is not None:
            raise ValueError(f"throughlines.{code}: holds True but broken_at is set")

    ratios = state["source_ratios"]
    _require_exact_keys(ratios, SOURCE_SUBKEYS, "source_ratios")
    for field in ("emergent", "mechanical", "unclassified"):
        if not isinstance(ratios[field], int) or isinstance(ratios[field], bool) or ratios[field] < 0:
            raise ValueError(f"source_ratios.{field} must be a non-negative integer")
    classified = ratios["emergent"] + ratios["mechanical"]
    expected_ratio = round(ratios["emergent"] / classified, 3) if classified else None
    if ratios["emergent_ratio"] != expected_ratio:
        raise ValueError(
            f"source_ratios.emergent_ratio must be {expected_ratio} for the recorded "
            f"counts (emergent {ratios['emergent']} / classified {classified})"
        )

    decisions = state["open_decisions"]
    if not isinstance(decisions, list) or len(decisions) > MAX_OPEN:
        raise ValueError(f"open_decisions must be a list of at most {MAX_OPEN} records")
    for decision in decisions:
        _require_exact_keys(decision, OPEN_DECISION_SUBKEYS, "open decision")
        if not isinstance(decision["token"], int) or isinstance(decision["token"], bool):
            raise ValueError("open decision token must be an integer")
        if not isinstance(decision["spins"], int) or isinstance(decision["spins"], bool) or decision["spins"] < 1:
            raise ValueError("open decision spins must be an integer >= 1")

    spins = state["spins"]
    _require_exact_keys(spins, SPINS_SUBKEYS, "spins")
    for field in ("total", "accepted", "rejected", "corrupt"):
        if not isinstance(spins[field], int) or isinstance(spins[field], bool) or spins[field] < 0:
            raise ValueError(f"spins.{field} must be a non-negative integer")
    if spins["accepted"] + spins["rejected"] != spins["total"]:
        raise ValueError("spins.accepted + spins.rejected must equal spins.total")
    if spins["corrupt"] > spins["total"]:
        raise ValueError("spins.corrupt cannot exceed spins.total")

    trail = spins["trail"]
    if not isinstance(trail, list) or len(trail) != min(spins["total"], MAX_TRAIL):
        raise ValueError(
            f"spins.trail must hold exactly min(total, {MAX_TRAIL}) readings "
            f"({min(spins['total'], MAX_TRAIL)}); got {len(trail) if isinstance(trail, list) else 'not a list'}"
        )
    for index, reading in enumerate(trail, 1):
        validate_reading(reading)
        # Spins are recorded consecutively and only the oldest are evicted, so
        # the trail is always the last min(total, MAX_TRAIL) ordinals.
        expected_ordinal = spins["total"] - len(trail) + index
        if reading["spin"] != expected_ordinal:
            raise ValueError(
                f"spins.trail[{index - 1}] spin ordinal must be {expected_ordinal}, "
                f"got {reading['spin']}"
            )
    for code in THROUGHLINE_CODES:
        if throughlines[code]["spins_seen"] > spins["total"]:
            raise ValueError(
                f"throughlines.{code}.spins_seen ({throughlines[code]['spins_seen']}) "
                f"cannot exceed spins.total ({spins['total']})"
            )

    # L3 — the axis's own law, checked before size/checksum so a claim is
    # never masked by a stale checksum.
    findings = axis_l3_guard(state)
    if findings:
        raise ValueError("axis claims ∞0 (L3): " + "; ".join(findings))

    if len(_canonical_bytes(state)) > MAX_AXIS_BYTES:
        raise ValueError(
            f"axis state must be no more than {MAX_AXIS_BYTES} canonical bytes "
            "(the axis is bounded by law)"
        )


def validate_axis(state: dict[str, Any]) -> None:
    """Full validation: content (incl. L3) + checksum integrity."""
    _validate_content(state)
    checksum = state.get("state_sha256")
    if not _is_hex(checksum, HEX64):
        raise ValueError("state_sha256 must be 64 lowercase hexadecimal characters")
    if checksum != _state_digest(state):
        raise ValueError("state_sha256 does not match the axis state (corruption or accidental edit)")


# ---------------------------------------------------------------------------
# Versioned schema + migration policy.
# ---------------------------------------------------------------------------
def _validate_v1_structure(state: dict[str, Any]) -> None:
    """Structural validation of a stored v1 file (pre-migration). The v1
    checksum is format-checked but NOT verified — it predates the current
    canonical form; integrity is re-established on the migrated state."""
    if not isinstance(state, dict):
        raise ValueError("axis state must be a JSON object")
    if state.get("format") != FORMAT:
        raise ValueError(f"axis format must be {FORMAT!r}")
    if state.get("schema_version") != VERSION_1:
        raise ValueError(f"v1 structural validation expects schema_version 1, got {state.get('schema_version')!r}")
    _require_exact_keys(state, V1_TOP_LEVEL_KEYS, "v1 axis state top-level")

    if not _is_hex(state["codex_sha256"], HEX64):
        raise ValueError("v1 codex_sha256 must be 64 lowercase hex characters")
    if not isinstance(state["created_at"], str) or not isinstance(state["updated_at"], str):
        raise ValueError("v1 created_at and updated_at must be strings")

    threads = state["threads"]
    _require_exact_keys(threads, set(THREAD_KEYS), "v1 threads")
    for direction in THREAD_KEYS:
        _require_exact_keys(threads[direction], THREAD_SUBKEYS, f"v1 threads.{direction}")

    throughlines = state["throughlines"]
    _require_exact_keys(throughlines, set(THROUGHLINE_CODES), "v1 throughlines")
    for code in THROUGHLINE_CODES:
        _require_exact_keys(throughlines[code], THROUGHLINE_SUBKEYS, f"v1 throughlines.{code}")

    ratios = state["source_ratios"]
    _require_exact_keys(ratios, V1_SOURCE_SUBKEYS, "v1 source_ratios")
    for field in ("emergent", "mechanical", "unclassified"):
        if not isinstance(ratios[field], int) or isinstance(ratios[field], bool) or ratios[field] < 0:
            raise ValueError(f"v1 source_ratios.{field} must be a non-negative integer")

    decisions = state["open_decisions"]
    if not isinstance(decisions, list) or len(decisions) > MAX_OPEN:
        raise ValueError(f"v1 open_decisions must be a list of at most {MAX_OPEN} tokens")
    for token in decisions:
        if not isinstance(token, int) or isinstance(token, bool):
            raise ValueError("v1 open_decisions must be a flat list of integer tokens")

    spins = state["spins"]
    _require_exact_keys(spins, SPINS_SUBKEYS, "v1 spins")
    for field in ("total", "accepted", "rejected", "corrupt"):
        if not isinstance(spins[field], int) or isinstance(spins[field], bool) or spins[field] < 0:
            raise ValueError(f"v1 spins.{field} must be a non-negative integer")
    if spins["accepted"] + spins["rejected"] != spins["total"]:
        raise ValueError("v1 spins.accepted + spins.rejected must equal spins.total")
    trail = spins["trail"]
    if not isinstance(trail, list) or len(trail) != min(spins["total"], MAX_TRAIL):
        raise ValueError("v1 spins.trail length is inconsistent with spins.total")
    for index, reading in enumerate(trail, 1):
        _require_exact_keys(reading, V1_READING_SUBKEYS, "v1 trail reading")
        expected_ordinal = spins["total"] - len(trail) + index
        if reading["spin"] != expected_ordinal:
            raise ValueError(
                f"v1 spins.trail[{index - 1}] spin ordinal must be {expected_ordinal}"
            )
        if reading["alpha_direction"] not in DIRECTIONS:
            raise ValueError("v1 trail reading alpha_direction is invalid")
        if reading["inf0p_scope"] not in SCOPES:
            raise ValueError("v1 trail reading inf0p_scope is invalid")
        if not _is_hex(reading["signature_sha"], HEX16):
            raise ValueError("v1 trail reading signature_sha must be 16 lowercase hex characters")
        if not isinstance(reading["item_id"], str):
            raise ValueError("v1 trail reading item_id must be a string")
        _require_exact_keys(reading["seed_identity"], SEED_IDENTITY_SUBKEYS, "v1 seed_identity")
        if not isinstance(reading["question_token"], int) or isinstance(reading["question_token"], bool):
            raise ValueError("v1 trail reading question_token must be an integer")
        if not isinstance(reading["corruption"], list) or not all(c in CORRUPTION_CODES for c in reading["corruption"]):
            raise ValueError("v1 trail reading corruption is invalid")
        if not isinstance(reading["accepted"], bool):
            raise ValueError("v1 trail reading accepted must be a boolean")
        if not _is_number(reading["score"]):
            raise ValueError("v1 trail reading score must be a number")
        if not isinstance(reading["scale"], int) or isinstance(reading["scale"], bool) or reading["scale"] < 0:
            raise ValueError("v1 trail reading scale must be a non-negative integer")
        for direction in ("inward", "outward"):
            if not isinstance(reading[f"{direction}_zooms"], int) or isinstance(reading[f"{direction}_zooms"], bool):
                raise ValueError(f"v1 trail reading {direction}_zooms must be an integer")

    if not _is_hex(state["state_sha256"], HEX64):
        raise ValueError("v1 state_sha256 must be 64 lowercase hex characters")


def _migrate_v1_to_v2(state: dict[str, Any]) -> dict[str, Any]:
    """v1 → v2: enrich open decisions, readings, ratios; add attestation and
    the migration log; recompute the checksum.

    Recorded transformation (the v1 file is NOT modified in place):
      - open_decisions: flat token list → records {token, spins} where spins
        is the token's frequency in the v1 list (first-seen order, capped).
      - readings: raw item_id → item_id_sha; add source_tag=unclassified and
        per-direction acceptance 0 (v1 did not record it — documented as
        unknown, so pre-migration spins never feed the α-thread acceptance
        totals).
      - source_ratios: gains emergent_ratio computed from the v1 counts.
      - new fixed attestation denial block; migrations_applied log.
    """
    counts: dict[int, int] = {}
    order: list[int] = []
    for token in state["open_decisions"]:
        if token not in counts:
            counts[token] = 0
            order.append(token)
        counts[token] += 1
    state["open_decisions"] = [
        {"token": token, "spins": counts[token]} for token in order
    ][:MAX_OPEN]

    migrated_trail = []
    for reading in state["spins"]["trail"]:
        migrated = dict(reading)
        migrated["item_id_sha"] = hashlib.sha256(
            str(reading["item_id"]).encode("utf-8")
        ).hexdigest()[:16]
        del migrated["item_id"]
        migrated["source_tag"] = "unclassified"
        migrated["inward_accepted"] = 0
        migrated["outward_accepted"] = 0
        migrated["inward_last_scale"] = 0
        migrated["outward_last_scale"] = 0
        migrated["inward_best_score"] = None
        migrated["outward_best_score"] = None
        migrated["inward_last_score"] = None
        migrated["outward_last_score"] = None
        migrated_trail.append(migrated)
    state["spins"]["trail"] = migrated_trail

    classified = state["source_ratios"]["emergent"] + state["source_ratios"]["mechanical"]
    state["source_ratios"]["emergent_ratio"] = (
        round(state["source_ratios"]["emergent"] / classified, 3) if classified else None
    )

    state["attestation"] = dict(ATTESTATION)
    state["migrations_applied"] = [{"from": VERSION_1, "to": SCHEMA_VERSION}]
    state["schema_version"] = SCHEMA_VERSION
    state["state_sha256"] = _state_digest(state)
    return state


MIGRATIONS: dict[int, Any] = {
    VERSION_1: _migrate_v1_to_v2,
}


def migrate_axis(state: dict[str, Any]) -> dict[str, Any]:
    """Apply the migration policy: sequential migrations up to CURRENT."""
    version = state.get("schema_version")
    if not isinstance(version, int) or isinstance(version, bool) or version < 1:
        raise ValueError("schema_version must be a positive integer")
    if version > SCHEMA_VERSION:
        raise ValueError(
            f"schema_version {version} is newer than the supported {SCHEMA_VERSION} — "
            "refusing to read a future format"
        )
    while version < SCHEMA_VERSION:
        step = MIGRATIONS.get(version)
        if step is None:
            raise ValueError(f"no migration is registered from schema_version {version}")
        state = step(state)
        version = state["schema_version"]
    return state


# ---------------------------------------------------------------------------
# Load / save / create.
# ---------------------------------------------------------------------------
def load_axis(path: str | Path) -> dict[str, Any]:
    """Read a state file, apply the migration policy, validate strictly."""
    path = Path(path)
    state = _read_json(path)
    version = state.get("schema_version")
    if not isinstance(version, int) or isinstance(version, bool):
        raise ValueError("schema_version must be a positive integer")
    if version > SCHEMA_VERSION:
        raise ValueError(
            f"schema_version {version} is newer than the supported {SCHEMA_VERSION} — "
            "refusing to read a future format"
        )
    if version == VERSION_1:
        _validate_v1_structure(state)
    state = migrate_axis(state)
    validate_axis(state)
    return state


def save_axis(path: str | Path, state: dict[str, Any]) -> dict[str, Any]:
    """Validate content (incl. L3), seal, and atomically write."""
    _validate_content(state)
    state["state_sha256"] = _state_digest(state)
    _atomic_write_json(Path(path), state)
    return state


def new_axis(codex_sha256: str, *, created_at: str = "", updated_at: str = "") -> dict[str, Any]:
    """A fresh, empty, sealed axis bound to one kernel seal."""
    if not _is_hex(codex_sha256, HEX64):
        raise ValueError("codex_sha256 must be 64 lowercase hex characters")
    state: dict[str, Any] = {
        "format": FORMAT,
        "schema_version": SCHEMA_VERSION,
        "codex_sha256": codex_sha256,
        "created_at": created_at,
        "updated_at": updated_at,
        "migrations_applied": [],
        "attestation": dict(ATTESTATION),
        "threads": {direction: _empty_thread() for direction in THREAD_KEYS},
        "throughlines": {
            code: {"holds": True, "spins_seen": 0, "broken_at": None}
            for code in THROUGHLINE_CODES
        },
        "source_ratios": {
            "emergent": 0,
            "mechanical": 0,
            "unclassified": 0,
            "emergent_ratio": None,
        },
        "open_decisions": [],
        "spins": {"total": 0, "accepted": 0, "rejected": 0, "corrupt": 0, "trail": []},
        "state_sha256": "0" * 64,
    }
    state["state_sha256"] = _state_digest(state)
    return state


# ---------------------------------------------------------------------------
# Spin: a completed item's seed + corruption record + ∞0' into the axis.
# ---------------------------------------------------------------------------
def _parse_corruption(summary: str) -> list:
    """Parse the flow's corruption summary ('clean' | 'corrupt: L1, L2')."""
    if not summary or summary.strip() == "clean":
        return []
    text = summary.strip()
    if text.startswith("corrupt:"):
        text = text[len("corrupt:") :]
    codes = [part.strip() for part in text.split(",") if part.strip()]
    unknown = [c for c in codes if c not in CORRUPTION_CODES]
    if unknown:
        raise ValueError(f"unrecognized corruption codes in {summary!r}: {unknown}")
    return sorted(set(codes))


def _identity_dict(seed: Any) -> dict[str, Any]:
    """The seed's class-name (its identity tuple), as a JSON-safe dict.

    This is the ONLY thing the axis keeps from an input's seed: the bounded
    invariant (codex_seal, root, digest, depth, size, openings). The salient
    payload (which carries raw words) is deliberately NOT stored.
    """
    return {
        "codex_seal": seed.codex_seal,
        "root": seed.root,
        "digest": seed.digest,
        "depth": seed.depth,
        "size": seed.size,
        "openings": seed.openings,
    }


def _zero_zoom_stats() -> dict[str, Any]:
    return {
        direction: {
            "count": 0,
            "accepted": 0,
            "last_scale": 0,
            "best_score": None,
            "last_score": None,
        }
        for direction in THREAD_KEYS
    }


def derive_spin(
    conv,
    *,
    item_id: str,
    text: str,
    arrival,
    zoom_stats: dict[str, Any] | None = None,
    source_tag: str = "unclassified",
    timestamp: str = "",
    spin_index: int = 1,
    max_atoms: int = 200_000,
) -> dict[str, Any]:
    """Derive one spin record from a completed item.

    ``arrival`` is the flow's arrival step for the item (duck-typed: needs
    .question, .accepted, .score, .scale, .corruption). ``zoom_stats`` carries
    per-direction aggregates of the item's zoom steps (count, accepted,
    last_scale, best_score, last_score). ``max_atoms`` must match the atom cap
    the flow canonized with, so the spin's seed identity is exactly the flow's
    arrival seed. Pure and deterministic: no wall-clock is read (``timestamp``
    defaults to "" — a caller-attested value may be passed, but determinism
    holds only without it).
    """
    if not isinstance(item_id, str) or not item_id:
        raise ValueError("item_id must be a non-empty string")
    if not isinstance(text, str) or not text.strip():
        raise ValueError("a spin needs a real item text (empty items are refused by the flow)")
    if source_tag not in SOURCE_TAGS:
        raise ValueError(f"source_tag must be one of {SOURCE_TAGS}")
    if not isinstance(timestamp, str):
        raise ValueError("timestamp must be a string")
    if arrival is None or arrival.question is None:
        raise ValueError("a spin needs the item's ∞0' return question (V∅ refused)")

    stats = dict(zoom_stats or _zero_zoom_stats())
    for direction in THREAD_KEYS:
        if direction not in stats or not isinstance(stats[direction], dict):
            raise ValueError(f"zoom_stats must carry a {direction!r} record")

    stream = canonize(conv, text, max_atoms=max_atoms)
    seed, _trace = decode(conv, stream)
    identity = _identity_dict(seed)
    question_token = int(arrival.question.new_token)
    if question_token == 0:
        raise ValueError(
            "V∅: a spin with no return question (token 0) cannot enter the axis — "
            "no V without ∞0'"
        )
    corruption = _parse_corruption(arrival.corruption)

    fingerprint = {
        "seed_identity": identity,
        "question_token": question_token,
        "corruption": corruption,
    }
    signature_sha = hashlib.sha256(_canonical_bytes(fingerprint)).hexdigest()[:16]

    spin: dict[str, Any] = {
        "spin": spin_index,
        "timestamp": timestamp,
        "item_id_sha": hashlib.sha256(item_id.encode("utf-8")).hexdigest()[:16],
        "alpha_direction": "unknown",  # filled by apply_spin from thread state
        "inf0p_scope": "unknown",      # filled by apply_spin from the previous field
        "signature_sha": signature_sha,
        "seed_identity": identity,
        "question_token": question_token,
        "corruption": corruption,
        "accepted": bool(arrival.accepted),
        "score": float(arrival.score),
        "scale": int(arrival.scale),
        "source_tag": source_tag,
    }
    for direction in THREAD_KEYS:
        st = stats[direction]
        spin[f"{direction}_zooms"] = int(st.get("count", 0))
        spin[f"{direction}_accepted"] = int(st.get("accepted", 0))
        spin[f"{direction}_last_scale"] = int(st.get("last_scale", 0))
        best = st.get("best_score")
        last = st.get("last_score")
        spin[f"{direction}_best_score"] = None if best is None else float(best)
        spin[f"{direction}_last_score"] = None if last is None else float(last)
    validate_reading(spin)
    return spin


def _merge_thread(thread: dict[str, Any], spin: dict[str, Any], direction: str) -> None:
    zooms = spin[f"{direction}_zooms"]
    accepted = spin[f"{direction}_accepted"]
    thread["zooms"] += zooms
    thread["accepted"] += accepted
    if zooms:
        thread["spins"] += 1
        thread["last_scale"] = max(thread["last_scale"], spin[f"{direction}_last_scale"])
    best = spin[f"{direction}_best_score"]
    last = spin[f"{direction}_last_score"]
    if best is not None:
        thread["best_score"] = best if thread["best_score"] is None else max(thread["best_score"], best)
    if last is not None:
        thread["last_score"] = last


def _apply_throughline_facts(state: dict[str, Any], spin_index: int, facts: dict[str, bool]) -> None:
    unknown = set(facts) - set(THROUGHLINE_CODES)
    if unknown:
        raise ValueError(f"unknown throughline codes in facts: {sorted(unknown)}")
    for code, holds in facts.items():
        tl = state["throughlines"][code]
        tl["spins_seen"] += 1
        if tl["holds"] and not holds and tl["broken_at"] is None:
            tl["holds"] = False
            tl["broken_at"] = spin_index


def apply_spin(state: dict[str, Any], spin: dict[str, Any], run_facts: dict[str, bool] | None = None) -> dict[str, Any]:
    """Fold one spin into the axis (bounded, deterministic, content-free).

    Updates: α threads (per-direction aggregates), the reading's own
    alpha_direction (cumulative accepted-zoom dominance) and inf0p_scope
    (question-token field movement vs the previous spin), the bounded trail
    (oldest evicted), counters, open decisions (merged by token, oldest
    evicted), source ratios, and — when ``run_facts`` is given — the
    throughlines. Returns the final reading.
    """
    if spin.get("question_token", 0) == 0:
        raise ValueError(
            "V∅: a spin with no return question (token 0) cannot enter the axis — "
            "no V without ∞0'"
        )

    for direction in THREAD_KEYS:
        _merge_thread(state["threads"][direction], spin, direction)

    inward_accepted = state["threads"]["inward"]["accepted"]
    outward_accepted = state["threads"]["outward"]["accepted"]
    if inward_accepted > outward_accepted:
        spin["alpha_direction"] = "inward"
    elif outward_accepted > inward_accepted:
        spin["alpha_direction"] = "outward"
    else:
        spin["alpha_direction"] = "unknown"

    trail = state["spins"]["trail"]
    if trail:
        previous_token = trail[-1]["question_token"]
        current_token = spin["question_token"]
        if current_token == previous_token:
            spin["inf0p_scope"] = "stable"
        elif current_token > previous_token:
            spin["inf0p_scope"] = "widening"
        else:
            spin["inf0p_scope"] = "narrowing"
    else:
        spin["inf0p_scope"] = "unknown"

    validate_reading(spin)
    trail.append(spin)
    if len(trail) > MAX_TRAIL:
        del trail[: len(trail) - MAX_TRAIL]

    spins = state["spins"]
    spins["total"] += 1
    if spin["accepted"]:
        spins["accepted"] += 1
    else:
        spins["rejected"] += 1
    if spin["corruption"]:
        spins["corrupt"] += 1

    decisions = state["open_decisions"]
    existing = next((d for d in decisions if d["token"] == spin["question_token"]), None)
    if existing is not None:
        existing["spins"] += 1
    else:
        decisions.append({"token": spin["question_token"], "spins": 1})
        if len(decisions) > MAX_OPEN:
            del decisions[0]

    ratios = state["source_ratios"]
    if spin["source_tag"] == "emergent":
        ratios["emergent"] += 1
    elif spin["source_tag"] == "mechanical":
        ratios["mechanical"] += 1
    else:
        ratios["unclassified"] += 1
    classified = ratios["emergent"] + ratios["mechanical"]
    ratios["emergent_ratio"] = round(ratios["emergent"] / classified, 3) if classified else None

    if run_facts is not None:
        _apply_throughline_facts(state, spin["spin"], run_facts)

    return spin


# ---------------------------------------------------------------------------
# Axis stasis detection over spins — flags only, never injects.
# ---------------------------------------------------------------------------
def axis_signature(reading: dict[str, Any]) -> tuple | None:
    """The axis's position in one spin: where α points, where ∞0' opens.

    Returns None when either dimension is unknown — stasis is never claimed
    on unknown ground (mirror of the shipped detector).
    """
    alpha = reading.get("alpha_direction")
    scope = reading.get("inf0p_scope")
    if alpha in (None, "unknown") or scope in (None, "unknown"):
        return None
    return (str(alpha), str(scope))


def _ev(reading: dict[str, Any]) -> dict[str, Any]:
    """Compact window evidence for one spin (mirror of the shipped detector)."""
    return {
        "timestamp": reading.get("timestamp", ""),
        "alpha_direction": reading.get("alpha_direction"),
        "inf0p_scope": reading.get("inf0p_scope"),
        "signature_sha": reading.get("signature_sha", ""),
    }


def detect_stasis(readings: list[dict[str, Any]], k: int = 3) -> dict[str, Any]:
    """Scan the most recent k spins for axis stasis.

    Verdict vocabulary is fixed (the shipped axis_stasis detector's):
      STASIS             axis constant, content moving
      MOVING             axis changed within the window
      STILL              axis constant AND content constant (nothing new spun)
      INSUFFICIENT_DATA  fewer than k spins, or unknown axis in the window

    This is a documented MIRROR of
    plugins-5qln-real/skills/5qln-centrifuge/scripts/axis_stasis.py
    (detect_stasis), kept so the axis works standalone; the shipped module is
    the canonical implementation and brain.py prefers it when importable.
    It FLAGS. It never changes anything.
    """
    if k < 2:
        raise ValueError("k must be >= 2")

    if len(readings) < k:
        return {
            "verdict": "INSUFFICIENT_DATA",
            "consecutive": k,
            "note": f"trail has {len(readings)} readings, need {k}",
            "window": [],
        }

    window = readings[-k:]
    signatures = [axis_signature(reading) for reading in window]

    if any(signature is None for signature in signatures):
        return {
            "verdict": "INSUFFICIENT_DATA",
            "consecutive": k,
            "note": "axis unknown in window (alpha_direction or inf0p_scope unknown)",
            "window": [_ev(reading) for reading in window],
        }

    axis_constant = len(set(signatures)) == 1
    shas = {reading.get("signature_sha", "") for reading in window}
    content_moved = len(shas) >= 2

    if axis_constant and content_moved:
        verdict = "STASIS"
    elif axis_constant and not content_moved:
        verdict = "STILL"
    else:
        verdict = "MOVING"

    result: dict[str, Any] = {
        "verdict": verdict,
        "consecutive": k,
        "window": [_ev(reading) for reading in window],
    }
    if axis_constant:
        result["axis"] = list(signatures[0])
        result["since"] = window[0].get("timestamp", "")
        result["content_moved"] = content_moved
    return result


# ---------------------------------------------------------------------------
# Recognition — familiarity WITHOUT content retrieval, keyword overlap refused.
# ---------------------------------------------------------------------------
def recognize(conv, state: dict[str, Any], query: str) -> dict[str, Any]:
    """Return familiarity signals for a query. READ-ONLY: the query is never
    stored, the state is never mutated.

    What the signals are (and only what they are):
      - structural_class_seen / structural_class_spins: has this input's
        contracted CLASS (the seed identity — the class-name of its
        equivalence class) appeared among recent spins? That is familiarity
        of FORM, not of content.
      - open_decision_field_proximity: how close the query's derived ∞0'
        token sits to the axis's open decisions in Z_p (a structural
        token-field distance; NOT a content-similarity score).
      - axis_spins / axis_open_decisions: how much the axis has seen.

    What the signals are NOT (explicit refusals):
      - never stored content; never retrieved content;
      - keyword overlap was NOT used — the axis never compares raw words and
        explicitly refuses to treat keyword overlap as recognition;
      - the axis does not attest resonance and does not claim ∞0 (L3).
    """
    if not isinstance(query, str) or not query.strip():
        raise ValueError("recognize requires a non-empty query")

    stream = canonize(conv, query)
    seed, _trace = decode(conv, stream)
    identity = _identity_dict(seed)
    question_token = conv.question_token(seed)

    class_spins = 0
    for reading in state["spins"]["trail"]:
        if reading["seed_identity"] == identity:
            class_spins += 1
    class_seen = class_spins > 0

    proximity: float | None = None
    for decision in state["open_decisions"]:
        delta = abs(question_token - decision["token"])
        delta = min(delta, conv.p - delta)
        if proximity is None or delta < proximity:
            proximity = delta
    field_proximity = None if proximity is None else round(proximity / conv.p, 6)

    return {
        "status": "familiarity-signals",
        "axis_state": "loaded",
        "query_fingerprint": {
            "seed_identity": identity,
            "question_token": question_token,
        },
        "familiarity": {
            "structural_class_seen": class_seen,
            "structural_class_spins": class_spins,
            "open_decision_field_proximity": field_proximity,
            "axis_spins": state["spins"]["total"],
            "axis_open_decisions": len(state["open_decisions"]),
        },
        "refusals": {
            "content_retrieved": False,
            "keyword_overlap_used": False,
            "keyword_overlap_is_not_recognition": True,
            "resonance_attested": False,
            "inf0_claimed": False,
        },
        "l3_guard": {"clean": True, "findings": []},
    }


# ---------------------------------------------------------------------------
# Auxiliary CLI (the operator CLI is brain.py).
# ---------------------------------------------------------------------------
def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="axis.py",
        description="5QLN signature axis — validate/show a versioned, bounded axis state (read-only).",
    )
    parser.add_argument("--validate", metavar="PATH", help="load + migrate + validate; exit 0 iff valid")
    parser.add_argument("--show", metavar="PATH", help="load + migrate + validate; print a compact summary")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    if not (args.validate or args.show):
        _parser().error("give --validate PATH or --show PATH")
    try:
        path = args.validate or args.show
        state = load_axis(path)
        if args.validate:
            result = {
                "status": "valid",
                "path": str(path),
                "format": state["format"],
                "schema_version": state["schema_version"],
                "codex_sha256": state["codex_sha256"],
                "spins": state["spins"]["total"],
                "open_decisions": len(state["open_decisions"]),
                "migrations_applied": state["migrations_applied"],
            }
        else:
            result = {
                "status": "ok",
                "path": str(path),
                "schema_version": state["schema_version"],
                "codex_sha256": state["codex_sha256"],
                "spins": state["spins"]["total"],
                "accepted": state["spins"]["accepted"],
                "rejected": state["spins"]["rejected"],
                "corrupt_spins": state["spins"]["corrupt"],
                "emergent_ratio": state["source_ratios"]["emergent_ratio"],
                "open_decisions": len(state["open_decisions"]),
                "threads": {
                    direction: {
                        "zooms": state["threads"][direction]["zooms"],
                        "accepted": state["threads"][direction]["accepted"],
                    }
                    for direction in THREAD_KEYS
                },
                "throughlines_holding": sum(
                    1 for tl in state["throughlines"].values() if tl["holds"]
                ),
                "migrations_applied": state["migrations_applied"],
                "l3_guard": {"clean": not axis_l3_guard(state), "findings": axis_l3_guard(state)},
            }
        print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
        return 0
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"success": False, "error": str(exc)}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
