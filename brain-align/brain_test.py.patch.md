# brain-align / brain_test.py — additive patch spec (the ONE FRACTAL alignment)

Additive test class only. It uses only helpers already defined in
`brain_test.py` (`fresh_axis`, `spin_pipeline`, `TestDeterminism.TEXTS`,
`V1_FIXTURE`) plus the two additions from `axis.py.patch.md`
(`CELL_ALIGNMENT`, `OPEN_SLOTS`, `open_slots_guard`). Nothing existing is
modified or re-run differently.

## Hunk 1 — the TestCellAlignment class

ANCHOR (verbatim):

```
def main(argv: list[str] | None = None) -> int:
    unittest.main(argv=argv, verbosity=2)
    return 0
```

INSERT BEFORE the anchor:

```
# ---------------------------------------------------------------------------
# CELL ALIGNMENT — additive (the ONE FRACTAL). The five throughlines are the
# five points of the cell; the open decisions are the four open slots of the
# grid: RESERVED, never written, never promised. Recognition and stasis are
# unchanged; the migration never rewrites the source axis.json.
# ---------------------------------------------------------------------------
class TestCellAlignment(unittest.TestCase):
    def test_five_throughlines_are_five_points(self):
        self.assertEqual(len(axis.THROUGHLINE_CODES), 5)
        self.assertEqual(set(axis.CELL_ALIGNMENT), set(axis.THROUGHLINE_CODES))
        self.assertEqual(len(set(axis.CELL_ALIGNMENT.values())), 5,
                         "five throughlines map to five distinct points")

    def test_open_decisions_are_reserved_open_slots(self):
        state = fresh_axis()
        state["open_decisions"].append({"token": 1, "spins": 1})
        self.assertEqual(axis.open_slots_guard(state), [],
                         "a valid open decision passes the reserved-slot guard")
        # a content-bearing open decision is refused: the open slots are never
        # written (the schema's exact-key check names the record)
        state = fresh_axis()
        state["open_decisions"].append({"token": 2, "spins": 1, "content": "x"})
        with self.assertRaisesRegex(ValueError, "open decision"):
            axis.validate_axis(state)

    def test_recognition_unchanged(self):
        conv, state, _spins = spin_pipeline(TestDeterminism.TEXTS)
        response = axis.recognize(conv, state, "the shared stream question")
        self.assertEqual(response["status"], "familiarity-signals")
        self.assertEqual(response["refusals"]["content_retrieved"], False)
        self.assertEqual(response["refusals"]["keyword_overlap_used"], False)
        self.assertEqual(response["refusals"]["keyword_overlap_is_not_recognition"], True)
        self.assertEqual(response["refusals"]["resonance_attested"], False)

    def test_stasis_unchanged_flags_only(self):
        self.assertEqual(set(axis.VERDICTS),
                         {"STASIS", "MOVING", "STILL", "INSUFFICIENT_DATA"})

    def test_migration_additive_source_never_rewritten(self):
        v1_bytes = V1_FIXTURE.read_bytes()
        migrated = axis.load_axis(V1_FIXTURE)   # migrate IN MEMORY
        self.assertEqual(migrated["schema_version"], 2)
        self.assertEqual(V1_FIXTURE.read_bytes(), v1_bytes,
                         "the migration must never rewrite the source axis.json")
```

## What never changes

- The pre-existing classes (`TestAdmissionCriteria`, `TestIntegrity`,
  `TestMigration`, `TestDeterminism`, `TestL3Guard`, `TestStasis`,
  `TestFlowIntegration`, `TestCli`) — untouched.
- `main()` — untouched (the new class is discovered by `unittest`).
