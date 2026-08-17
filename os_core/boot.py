#!/usr/bin/env python3
"""boot — the kernel migration of the 5QLN OS core: boot from COLLAPSE.

Stage 4 of the OS roadmap: the seal is verified at startup, not by
discipline. The kernel is kernel.txt — nine lines, 217 bytes, hash-sealed
feaa46b4…859b (the Codex). The organs run only behind the boot.

  verify_seal(path)  — read the REAL kernel; assert exactly 9 lines, exactly
                       217 bytes, and sha256 equal to feaa46b4…859b. ANY
                       mismatch raises BootRefused: a tampered kernel is a
                       failure, never a warning. No network, no keys — the
                       seal is a hash against a fixed constant, nothing more.
  boot(path)         — the OS entry point: verify the seal, then load the
                       nine lines as the GROUND state. Returns a BootRecord
                       carrying the ground (the nine lines, verbatim) and the
                       verified hash. The ground is exposed via boot ONLY:
                       no organ reads kernel.txt; boot() hands them the
                       record.

COLLAPSE is boot: the ground collapses to the nine lines by identity
(cell.COLLAPSE returns cell.CODEX), and every organ state, from any depth,
returns to the same ground.

No process starts without the seal passing: a module-level gate flag, set
ONLY by boot() after the seal passes, refuses every boot-gated call until
then (require_boot raises BootRefused). A failed boot leaves the gate closed.

Stdlib only (hashlib, pathlib) plus the repo-local cell engine for the
ground identity cross-check. Deterministic.
"""

import hashlib
import sys
from pathlib import Path

_PARENT = str(Path(__file__).resolve().parent.parent)
if _PARENT not in sys.path:
    sys.path.insert(0, _PARENT)

from cell import CODEX  # noqa: E402

# The sealed kernel: nine lines, 217 bytes, sha256 feaa46b4…859b.
BOOT_SEAL = "feaa46b4147d4e023cdd3fd59c051d063e8ec654ee7b38a481dcd5e4c781859b"
KERNEL_LINES = 9
KERNEL_BYTES = 217

# The gate — a small flag, set ONLY by boot(), after the seal passes.
_VERIFIED = False


class BootRefused(Exception):
    """The kernel is not verified — a tampered, truncated, or missing kernel,
    or a process that tries to start before the seal passes. A failure, never
    a warning: no boot record, no ground, no process."""


def _read_verified(path):
    """Read the real kernel at ``path``; raise BootRefused on ANY mismatch
    (missing file, wrong byte count, wrong line count, hash mismatch).
    Returns the verified bytes. A tampered kernel is a failure, never a
    warning."""
    kernel = Path(path)
    try:
        kernel_bytes = kernel.read_bytes()
    except OSError as error:
        raise BootRefused(
            "kernel missing: {} — no boot without the seal ({})".format(path, error)
        ) from error
    if len(kernel_bytes) != KERNEL_BYTES:
        raise BootRefused(
            "kernel seal violated: exactly {} bytes expected, got {} — a "
            "truncated or inflated kernel is a failure, never a warning".format(
                KERNEL_BYTES, len(kernel_bytes))
        )
    try:
        lines = kernel_bytes.decode("utf-8").splitlines()
    except UnicodeDecodeError as error:
        raise BootRefused(
            "kernel seal violated: not valid UTF-8 — a tampered kernel is a "
            "failure, never a warning"
        ) from error
    if len(lines) != KERNEL_LINES:
        raise BootRefused(
            "kernel seal violated: exactly {} lines expected, got {} — a "
            "tampered kernel is a failure, never a warning".format(
                KERNEL_LINES, len(lines))
        )
    digest = hashlib.sha256(kernel_bytes).hexdigest()
    if digest != BOOT_SEAL:
        raise BootRefused(
            "kernel seal violated: sha256 hash mismatch — expected {}, got {} "
            "(a tampered kernel is a failure, never a warning)".format(
                BOOT_SEAL, digest)
        )
    return kernel_bytes


def verify_seal(path):
    """Verify the seal of the real kernel at ``path``.

    Asserts exactly 9 lines, exactly 217 bytes, and sha256 equal to
    feaa46b4…859b. ANY mismatch raises BootRefused — a tampered kernel is a
    failure, never a warning. Returns the verified hex digest. No network,
    no keys.
    """
    kernel_bytes = _read_verified(path)
    return hashlib.sha256(kernel_bytes).hexdigest()


class BootRecord:
    """The boot record — what boot() returns: the ground (the nine kernel
    lines, verbatim) and the seal hash that verified them. Read-only and
    deterministic."""

    __slots__ = ("ground", "hash")

    def __init__(self, ground, digest):
        self.ground = ground      # tuple of exactly the nine lines, verbatim
        self.hash = digest        # the verified sha256 hexdigest

    def __eq__(self, other):
        if not isinstance(other, BootRecord):
            return NotImplemented
        return self.ground == other.ground and self.hash == other.hash

    def __repr__(self):
        return "BootRecord(ground={!r}, hash={!r})".format(self.ground, self.hash)


def boot(path):
    """The OS entry point: verify the seal, then load the nine lines as the
    GROUND state. Returns a BootRecord carrying the ground (the nine lines,
    verbatim) and the verified hash.

    The ground is exposed via boot ONLY — the organs never read kernel.txt;
    boot() hands them the record. COLLAPSE is boot: the ground is asserted
    identical to the engine's CODEX, so cell.COLLAPSE(ground) is the identity
    and every organ state, from any depth, returns to the same nine lines.

    The gate opens here and only here: no process starts without the seal
    passing. A failed boot leaves the gate closed.
    """
    global _VERIFIED
    kernel_bytes = _read_verified(path)
    digest = hashlib.sha256(kernel_bytes).hexdigest()
    ground = tuple(kernel_bytes.decode("utf-8").splitlines())
    if list(ground) != CODEX:
        raise BootRefused(
            "the verified kernel is not the engine's CODEX — COLLAPSE would "
            "not return the ground (kernel.txt and cell.py disagree)"
        )
    _VERIFIED = True
    return BootRecord(ground, digest)


def is_verified():
    """The gate, read-only: True only after boot() verified the seal. The
    flag is set ONLY by boot()."""
    return _VERIFIED


def require_boot():
    """No process starts without the seal passing. While the gate is closed
    (before boot() verified kernel.txt) raises BootRefused; once the seal has
    passed, returns None."""
    if not _VERIFIED:
        raise BootRefused(
            "no process starts without the seal passing — boot() has not "
            "verified the kernel (the gate is closed)"
        )
