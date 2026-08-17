#!/usr/bin/env python3
"""brain — the 5QLN BRAIN: the orchestrator, one CLI.

The Brain is the operational organ the signature-engine skill named but never
shipped. It runs the real living loop (algo/flow.py) over a real corpus and,
after each completed item, SPINS it into the signature axis (brain/axis.py):
the item's seed (class-name only), its corruption record, and its ∞0' return
question — never the item's text.

One CLI:

    python3 brain.py --flow DIR [--axis-state PATH] [--source-tag T] ...
        run the flow over DIR (.md files); spin every processed item into the
        axis; refuse an empty flow honestly (nothing to reduce — L2) WITHOUT
        touching the axis.

    python3 brain.py --stasis [--axis-state PATH] [--consecutive K]
        axis stasis detection over spins: VERDICT is exactly one of
        STASIS / MOVING / STILL / INSUFFICIENT_DATA. It FLAGS only and NEVER
        injects anything — automatic injection is the known Bilevel failure
        and this design refuses it. The state file is never written by this
        command.

    python3 brain.py --recognize 'query' [--axis-state PATH]
        familiarity signals only, never content: structural-class seen,
        open-decision field proximity — and explicit refusals (no content
        retrieved, keyword overlap is NOT recognition and was not used, no
        resonance attested, no ∞0 claimed). The query is never stored.

Kernel: the REAL sealed kernel is preferred (plugins-5qln-real/kernel.txt via
5QLN_KERNEL env or workspace candidates); verify_codex is applied and the
result is honestly labeled (sealed vs reconstruction). The axis records the
kernel seal it was spun under; a run whose kernel seal differs from the axis's
recorded seal is refused (kernel drift — mixing kernels would corrupt the
recognition semantics).

Axis state resolution (explicit > env > profile):
    --axis-state PATH  >  $5QLN_AXIS_STATE  >  $HERMES_HOME/5qln/5qln-axis.json
    ($HERMES_HOME defaults to ~/.hermes)

Dependency ownership (explicit):
    - algo/flow.py        flow, collect_items, render_energy_summary
    - algo/codex.py       load_codex, verify_codex
    - algo/derive.py      derive_converter
    - brain/axis.py       the signature axis (spin/recognize/load/save)
    - axis_stasis.py      the SHIPPED detector
      (plugins-5qln-real/skills/5qln-centrifuge/scripts/axis_stasis.py) is
      preferred for the stasis verdict when importable; axis.detect_stasis is
      the documented mirror used otherwise.
    - stdlib only otherwise.

Honesty — proven vs proposed:
  PROVEN (falsifiable by brain_test.py): the flow is the real chain (kernel
  sealed when present); each processed item is spun into the axis; the axis
  stores no raw text; stasis flags without injecting (the state file is
  byte-identical after --stasis); an empty flow is refused before the axis is
  created or touched; recognition returns signals and refusals, never content.
  PROPOSED: that this organ "is" the 5QLN signature engine, or that its
  familiarity signals correspond to human resonance. The code asserts
  neither. Hermes runs it against the real kernel and real corpus and feeds
  back; the axis never attests what only H can recognize.

CELL ALIGNMENT (additive, 2026-08-17 — the ONE FRACTAL): recognition and
stasis are UNCHANGED — the brain answers with familiarity signals only (never
content; keyword overlap is not recognition and is refused) and flags stasis
(STASIS/MOVING/STILL/INSUFFICIENT_DATA) without ever injecting. The axis's
five throughlines are the five points of the cell; its open decisions are the
four reserved open slots of the grid — never written, never promised. The
migration is additive: axis.json v1 loads and migrates in memory; the source
file is never rewritten; existing phases are untouched.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# Path bootstrap: the flow/chain live in ../algo; brain/ provides axis.py.
# ---------------------------------------------------------------------------
_BRAIN_DIR = Path(__file__).resolve().parent
_ALGO_DIR = _BRAIN_DIR.parent / "algo"
for _dir in (str(_BRAIN_DIR), str(_ALGO_DIR)):
    if _dir not in sys.path:
        sys.path.insert(0, _dir)

import axis  # noqa: E402

from codex import load_codex, verify_codex  # noqa: E402
from derive import derive_converter  # noqa: E402
from flow import (  # noqa: E402
    FlowEmptyError,
    FlowL3Violation,
    collect_items,
    flow,
    render_energy_summary,
)

DEPENDENCIES: dict[str, str] = {
    "algo/flow.py": "the living loop — flow(), collect_items(), render_energy_summary()",
    "algo/codex.py": "load_codex(), verify_codex() — kernel loading and the published properties",
    "algo/derive.py": "derive_converter() — everything downstream is a pure function of the Codex",
    "brain/axis.py": "the signature axis — derive_spin/apply_spin/recognize/load_axis/save_axis/axis_l3_guard",
    "axis_stasis.py (shipped)": "plugins-5qln-real/skills/5qln-centrifuge/scripts/axis_stasis.py — preferred stasis verdict when importable; axis.detect_stasis (documented mirror) otherwise",
    "stdlib": "argparse, json, os, sys, pathlib — no third-party imports",
}

DEFAULT_BUDGET = 60
DEFAULT_PER_ITEM = 3
DEFAULT_MAX_ATOMS = 100_000
DEFAULT_CONSECUTIVE = 3

# The state file name under the profile (matches the plugin's $HERMES_HOME/5qln/).
AXIS_RELATIVE_PATH = Path("5qln") / "5qln-axis.json"


class BrainError(Exception):
    """A refusal the brain makes on purpose (corruption, kernel drift, ...)."""


class AxisKernelDrift(BrainError):
    """The axis was spun under a different kernel seal than this run derives."""


# ---------------------------------------------------------------------------
# Kernel resolution — the real kernel first, honestly labeled.
# ---------------------------------------------------------------------------
def _kernel_candidates() -> list[tuple[str, Path]]:
    candidates: list[tuple[str, Path]] = []
    env = os.environ.get("5QLN_KERNEL")
    if env:
        candidates.append(("5QLN_KERNEL env", Path(env).expanduser()))
    workspace = _BRAIN_DIR.parent
    for rel in ("plugins-5qln-real/kernel.txt", "plugins-5qln/kernel.txt", "kernel.txt"):
        candidates.append((rel, Path(rel)))          # cwd-relative (script style)
        candidates.append((f"workspace/{rel}", workspace / rel))  # absolute
    return candidates


def _load_kernel() -> tuple[str, bool, str]:
    """Load the Codex: a real sealed kernel if present, else the algorithm's
    reconstruction. A real kernel that violates the published properties is
    rejected loudly (the chain refuses a broken seed)."""
    for label, path in _kernel_candidates():
        if not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except OSError:
            continue
        ok, problems = verify_codex(text, require_217=False)
        if not ok:
            raise BrainError(
                f"kernel {path} fails the published properties: " + "; ".join(problems)
            )
        return text, False, f"{len(text.encode('utf-8'))} bytes · sealed ({label})"
    codex_text, is_reconstruction = load_codex()
    return (
        codex_text,
        is_reconstruction,
        f"{len(codex_text.encode('utf-8'))} bytes · reconstruction",
    )


# ---------------------------------------------------------------------------
# Axis state resolution.
# ---------------------------------------------------------------------------
def _resolve_axis_state(explicit: str | None) -> Path:
    if explicit:
        return Path(explicit).expanduser().resolve()
    env = os.environ.get("5QLN_AXIS_STATE")
    if env:
        return Path(env).expanduser().resolve()
    hermes_home = Path(os.environ.get("HERMES_HOME", str(Path.home() / ".hermes"))).expanduser()
    return (hermes_home / AXIS_RELATIVE_PATH).resolve()


def _load_or_create_axis(axis_path: Path, codex_seal: str) -> tuple[dict, str]:
    """Load (migrating if needed) or create the axis; refuse kernel drift."""
    if axis_path.is_file():
        state = axis.load_axis(axis_path)
        if state["codex_sha256"] != codex_seal:
            raise AxisKernelDrift(
                f"kernel drift: the axis at {axis_path} was spun under seal "
                f"{state['codex_sha256'][:12]}…, this run derives from "
                f"{codex_seal[:12]}… — refusing to mix kernels"
            )
        return state, "loaded"
    return axis.new_axis(codex_seal), "created"


def _check_axis_seal(state: dict, codex_seal: str, axis_path: Path) -> None:
    if state["codex_sha256"] != codex_seal:
        raise AxisKernelDrift(
            f"kernel drift: the axis at {axis_path} was spun under seal "
            f"{state['codex_sha256'][:12]}…, this run derives from "
            f"{codex_seal[:12]}… — refusing to mix kernels"
        )


# ---------------------------------------------------------------------------
# Flow -> spin integration.
# ---------------------------------------------------------------------------
def _zoom_stats(zoom_steps) -> dict:
    """Per-direction aggregates of one item's zoom steps (deterministic)."""
    stats = {
        direction: {
            "count": 0,
            "accepted": 0,
            "last_scale": 0,
            "best_score": None,
            "last_score": None,
        }
        for direction in axis.THREAD_KEYS
    }
    for step in zoom_steps:
        entry = stats[step.direction]
        entry["count"] += 1
        if step.accepted:
            entry["accepted"] += 1
        entry["last_scale"] = max(entry["last_scale"], step.scale)
        if entry["best_score"] is None or step.score > entry["best_score"]:
            entry["best_score"] = step.score
        entry["last_score"] = step.score
    return stats


def _run_facts(result, arrivals) -> dict[str, bool]:
    """The run-level throughline facts, per spin (idempotent for a run)."""
    energy = result.energy_summary()
    return {
        "every_item_ends_in_a_question": all(
            step.question is not None
            and step.question.raw == "∞0'"
            and step.question.new_token != 0
            and step.new_against_input
            for step in arrivals
        ),
        "monotone_non_worsening": bool(result.monotone),
        "l3_guard_clean": bool(result.guarded),
        "never_concludes": not bool(result.concluded),
        "questions_pairwise_distinct": bool(energy["questions_pairwise_distinct"]),
    }


def _axis_summary(state: dict) -> dict:
    findings = axis.axis_l3_guard(state)
    return {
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
            for direction in axis.THREAD_KEYS
        },
        "throughlines_holding": sum(
            1 for tl in state["throughlines"].values() if tl["holds"]
        ),
        "migrations_applied": state["migrations_applied"],
        "l3_guard": {"clean": not findings, "findings": findings},
    }


def _preview(text: str, width: int = 40) -> str:
    one = " ".join(text.split())
    return one if len(one) <= width else one[: width - 1] + "…"


def _render_stasis(result: dict) -> str:
    """Human rendering of the stasis verdict (vocabulary mirror of the
    shipped axis_stasis.render). Flags only — never an injection."""
    verdict = result["verdict"]
    lines = [f"VERDICT: {verdict}", f"consecutive: {result['consecutive']}"]
    if verdict in ("STASIS", "STILL"):
        lines.append(f"axis: {' / '.join(result['axis'])}")
        lines.append(f"since: {result.get('since', '')}")
        lines.append(f"content moved: {'yes' if result.get('content_moved') else 'no'}")
    if verdict == "STASIS":
        lines.extend(
            [
                "",
                "The loop runs, but the axis has stopped turning.",
                "Propose a search-policy draft ({alpha'}) to H. Never auto-inject.",
                "",
                "Caveat: only as true as the axis's structural heuristics",
                "(alpha_direction / inf0p_scope readings over spins).",
            ]
        )
    elif verdict == "STILL":
        lines.extend(
            [
                "",
                "Nothing turned and nothing moved: the axis has not been fed new spins.",
            ]
        )
    elif verdict == "INSUFFICIENT_DATA":
        lines.append(f"note: {result.get('note', '')}")
    return "\n".join(lines)


def _shipped_stasis_module():
    """The canonical stasis detector when importable (explicit dependency)."""
    plugin_scripts = _BRAIN_DIR.parent / "plugins-5qln-real" / "skills" / "5qln-centrifuge" / "scripts"
    if plugin_scripts.is_dir() and str(plugin_scripts) not in sys.path:
        sys.path.insert(0, str(plugin_scripts))
    try:
        import axis_stasis  # noqa: PLC0415

        return axis_stasis
    except Exception:  # noqa: BLE001
        return None


def _detect_stasis(readings: list, k: int) -> dict:
    shipped = _shipped_stasis_module()
    if shipped is not None:
        return shipped.detect_stasis(readings, k=k)
    return axis.detect_stasis(readings, k=k)


# ---------------------------------------------------------------------------
# Commands.
# ---------------------------------------------------------------------------
def cmd_flow(args: argparse.Namespace) -> int:
    codex_text, is_reconstruction, kernel_label = _load_kernel()
    conv = derive_converter(codex_text)

    flow_dir = Path(args.flow)
    if not flow_dir.is_dir():
        print(f"FLOW REFUSED — {flow_dir} is not a directory", file=sys.stderr)
        return 2
    items = collect_items("dir", path=args.flow)
    if not items:
        print(
            f"FLOW REFUSED — empty stream at {args.flow}: nothing to reduce — "
            "the flow refuses to manufacture a current from nothing (L2)",
            file=sys.stderr,
        )
        return 2

    result = flow(
        conv,
        items,
        budget=args.budget,
        per_item=args.per_item,
        max_atoms=args.max_atoms,
    )
    axis_path = _resolve_axis_state(args.axis_state)

    with axis._axis_lock(axis_path):
        state, status = _load_or_create_axis(axis_path, conv.codex_seal)

        arrivals = [step for step in result.steps if step.kind == "arrival"]
        processed_items = items[: result.items_processed]
        spins_out: list = []
        for index, item in enumerate(processed_items):
            arrival = arrivals[index]
            zooms = [s for s in result.steps if s.kind == "zoom" and s.item == item.item_id]
            spin = axis.derive_spin(
                conv,
                item_id=item.item_id,
                text=item.text,
                arrival=arrival,
                zoom_stats=_zoom_stats(zooms),
                source_tag=args.source_tag,
                timestamp=args.timestamp,
                spin_index=state["spins"]["total"] + 1,
                max_atoms=args.max_atoms,
            )
            axis.apply_spin(state, spin, run_facts=_run_facts(result, arrivals))
            spins_out.append(spin)

        findings = axis.axis_l3_guard(state)
        if findings:
            raise BrainError(
                "the axis's own output claims ∞0 (L3): " + "; ".join(findings)
            )
        axis.save_axis(axis_path, state)

    if args.json:
        payload = {
            "status": "spun",
            "kernel": {"label": kernel_label, "is_reconstruction": is_reconstruction},
            "axis_path": str(axis_path),
            "axis_status": status,
            "flow": result.energy_summary(),
            "spins": spins_out,
            "axis": _axis_summary(state),
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
        return 0

    print("5QLN BRAIN — the signature axis, fed by the living loop")
    print(f"kernel: {kernel_label}")
    print(f"axis:   {axis_path} ({status}) · schema v{state['schema_version']}")
    print(f"stream: {len(items)} items · budget {args.budget} zooms · "
          f"{args.per_item} per item · source tag {args.source_tag}")
    print("=" * 74)
    text_of = {item.item_id: item.text for item in items}
    for run_index, (spin, item) in enumerate(zip(spins_out, processed_items), 1):
        arrival = arrivals[run_index - 1]
        print("")
        print(f"── item {run_index:03d} · spin {spin['spin']} · "
              f"“{_preview(text_of.get(item.item_id, ''))}”")
        mark = "ACCEPTED" if arrival.accepted else "rejected"
        print(f"  arrival scale {arrival.scale:<3} score {arrival.score:.12f} {mark:<8} "
              f"corruption: {arrival.corruption}")
        for zoom in [s for s in result.steps if s.kind == "zoom" and s.item == item.item_id]:
            zmark = "ACCEPTED" if zoom.accepted else "rejected"
            arrow = "→in" if zoom.direction == "inward" else "→out"
            print(f"  zoom {arrow:<3} scale {zoom.scale:<3} score {zoom.score:.12f} {zmark}")
        print(f"  SPIN {spin['spin']} · {spin['alpha_direction']} / {spin['inf0p_scope']} · "
              f"sha {spin['signature_sha']} · ∞0'={spin['question_token']} · "
              f"source {spin['source_tag']} · corrupt {spin['corruption'] or []}")
    print("")
    print("=" * 74)
    print(render_energy_summary(result))
    summary = _axis_summary(state)
    print("AXIS SUMMARY")
    print(f"  spins {summary['spins']} · accepted {summary['accepted']} · "
          f"rejected {summary['rejected']} · corrupt {summary['corrupt_spins']} · "
          f"emergent ratio {summary['emergent_ratio']} · open decisions "
          f"{summary['open_decisions']} · threads "
          f"in {summary['threads']['inward']['zooms']} / "
          f"out {summary['threads']['outward']['zooms']} · throughlines "
          f"{summary['throughlines_holding']}/{len(state['throughlines'])}")
    print(f"  l3 guard: {'clean' if summary['l3_guard']['clean'] else 'CLAIMS ∞0 — CORRUPT'}")
    return 0


def cmd_stasis(args: argparse.Namespace) -> int:
    axis_path = _resolve_axis_state(args.axis_state)

    if not axis_path.is_file():
        result: dict = {
            "verdict": "INSUFFICIENT_DATA",
            "consecutive": args.consecutive,
            "note": f"no axis state at {axis_path} — nothing has been spun yet",
            "window": [],
        }
    else:
        state = axis.load_axis(axis_path)
        result = _detect_stasis(state["spins"]["trail"], k=args.consecutive)
        result["trail_path"] = str(axis_path)

    # NOTE: this command NEVER writes. It flags; it does not inject.
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(_render_stasis(result))
    return 0


def cmd_recognize(args: argparse.Namespace) -> int:
    if not args.recognize.strip():
        print("BRAIN REFUSED — --recognize requires a non-empty query", file=sys.stderr)
        return 2

    codex_text, _is_reconstruction, _kernel_label = _load_kernel()
    conv = derive_converter(codex_text)
    axis_path = _resolve_axis_state(args.axis_state)

    if not axis_path.is_file():
        response = {
            "status": "familiarity-signals",
            "axis_state": "absent",
            "familiarity": {
                "structural_class_seen": False,
                "structural_class_spins": 0,
                "open_decision_field_proximity": None,
                "axis_spins": 0,
                "axis_open_decisions": 0,
            },
            "refusals": {
                "content_retrieved": False,
                "keyword_overlap_used": False,
                "keyword_overlap_is_not_recognition": True,
                "resonance_attested": False,
                "inf0_claimed": False,
            },
            "l3_guard": {"clean": True, "findings": []},
            "note": "no axis state — nothing has been spun, so no familiarity "
                    "signal is possible",
        }
    else:
        state = axis.load_axis(axis_path)
        _check_axis_seal(state, conv.codex_seal, axis_path)
        response = axis.recognize(conv, state, args.recognize)

    print(json.dumps(response, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


# ---------------------------------------------------------------------------
# CLI.
# ---------------------------------------------------------------------------
def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="brain.py",
        description="5QLN BRAIN — run the flow over a real corpus and spin "
                    "every completed item into the signature axis; detect axis "
                    "stasis over spins (flags only, never injects); answer "
                    "queries with familiarity signals only, never content.",
    )
    command = parser.add_mutually_exclusive_group(required=True)
    command.add_argument("--flow", metavar="DIR", help="directory of .md files: run the flow, spin each processed item into the axis")
    command.add_argument("--stasis", action="store_true", help="axis stasis detection over spins (STASIS/MOVING/STILL/INSUFFICIENT_DATA); read-only")
    command.add_argument("--recognize", metavar="QUERY", help="familiarity signals for a query; read-only; never stores the query")

    parser.add_argument("--axis-state", metavar="PATH", help="axis state file (default: 5QLN_AXIS_STATE env, else $HERMES_HOME/5qln/5qln-axis.json)")
    parser.add_argument("--consecutive", type=int, default=DEFAULT_CONSECUTIVE, metavar="K", help="static spins required for a stasis verdict (default: 3)")
    parser.add_argument("--budget", type=int, default=DEFAULT_BUDGET, metavar="N", help="max zoom steps for the whole flow (default: 60)")
    parser.add_argument("--per-item", type=int, default=DEFAULT_PER_ITEM, metavar="N", help="zoom steps per item (default: 3)")
    parser.add_argument("--max-atoms", type=int, default=DEFAULT_MAX_ATOMS, metavar="N", help="atom cap per canonization/zoom (default: 100000)")
    parser.add_argument("--source-tag", choices=("emergent", "mechanical"), default="unclassified", help="explicit source classification for this run's spins (default: unclassified — the axis never infers a source)")
    parser.add_argument("--timestamp", metavar="TS", default="", help="caller-attested timestamp for this run's spins (default: none — keeps the axis deterministic)")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.consecutive < 2:
            _parser().error("--consecutive must be >= 2")
        if args.flow:
            return cmd_flow(args)
        if args.stasis:
            return cmd_stasis(args)
        return cmd_recognize(args)
    except FlowEmptyError as exc:
        print(f"FLOW REFUSED — {exc}", file=sys.stderr)
        return 2
    except FlowL3Violation as exc:
        print(f"FLOW VIOLATION — {exc}", file=sys.stderr)
        return 3
    except (BrainError, AxisKernelDrift) as exc:
        print(f"BRAIN REFUSED — {exc}", file=sys.stderr)
        return 3
    except ValueError as exc:
        print(f"BRAIN REFUSED — {exc}", file=sys.stderr)
        return 3
    except Exception as exc:  # noqa: BLE001
        print(f"BRAIN ERROR — {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
