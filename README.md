# Workflow QA Dashboard

A portfolio demo that checks whether a ticket queue is ready for handoff. Python reads two fictional CSV exports, SQLite evaluates review rules, and a standalone HTML dashboard links every finding back to the exact source line. Nothing is sent to a server.

**Sample run:** 11 ticket rows scanned, 9 flagged, 1 verified completion. These are fixture results, not workplace metrics.

## Try it

Requires Python 3.9+; no third-party dependencies.

```sh
python audit.py
python -m unittest -v
```

Open [dashboard.html](dashboard.html) in your browser. Use **Findings only** to see what needs review. For example, QA-107 is marked Complete and has a passing evidence reference, but that evidence belongs to QA-101. The report flags the mismatch on line 9 of `tickets.csv`.

## What the rules check

- Missing or duplicate ticket IDs, missing owners, and unrecognized statuses.
- Completion claims with a missing reference, absent evidence, evidence for a different ticket, or a failed result.
- Duplicate evidence references are rejected rather than silently joined to multiple rows.

The dashboard counts original ticket rows once, even when a row has multiple findings. A verified completion is a Complete row with no findings under these rules. The tool does not modify the input or close tickets. It checks the supplied evidence export, not whether the evidence is authentic or current.

`audit.py` handles CSV I/O and rendering, `checks.sql` contains the review rules, and `test_audit.py` covers the demo, input validation, counting, traceability, and safe rendering. For your own local exports, pass `--tickets`, `--evidence`, and `--output`. Reports contain the values from the input, so do not publish reports generated from private records.
