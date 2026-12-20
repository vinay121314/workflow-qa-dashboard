import tempfile
import unittest
from pathlib import Path

from audit import audit, dashboard


class WorkflowQATests(unittest.TestCase):
    def test_exact_demo_findings(self):
        self.assertEqual({(r[0], r[-1]) for r in audit() if r[-1]}, {
            (3, "Missing owner"),
            (4, "Missing evidence reference"),
            (5, "Duplicate ticket ID"),
            (6, "Duplicate ticket ID"),
            (7, "Evidence record not found"),
            (8, "Evidence did not pass"),
            (9, "Evidence belongs to a different ticket"),
            (10, "Unrecognized status"),
            (11, "Missing ticket ID"),
        })

    def test_dashboard_counts(self):
        html = dashboard(audit())
        self.assertIn("<strong>11</strong>Ticket rows scanned", html)
        self.assertIn("<strong>9</strong>Ticket rows flagged", html)
        self.assertIn("<strong>1</strong>Verified completions", html)

    def test_safe_html_text(self):
        self.assertIn("&lt;script&gt;", dashboard([(1, "<script>", "Sam", "Queued", "", None)]))

    def test_duplicate_evidence_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "evidence.csv"
            path.write_text("evidence_ref,ticket_id,result\nEV-1,QA-1,Pass\nEV-1,QA-2,Fail\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "line 3"):
                audit(evidence=path)

    def test_multiline_field_preserves_source_line_and_multiple_findings(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "tickets.csv"
            path.write_text('ticket_id,owner,status,evidence_ref\nQA-X,"Sam\nWest",Queued,\nQA-Y,,Complete,\n', encoding="utf-8")
            records = audit(tickets=path)
            self.assertEqual([(r[0], r[-1]) for r in records], [
                (2, None), (4, "Missing evidence reference"), (4, "Missing owner")
            ])
            self.assertIn("<strong>1</strong>Ticket rows flagged", dashboard(records))

    def test_malformed_header_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "tickets.csv"
            path.write_text("ticket,name\nQA-1,Sam\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "expected headers"):
                audit(tickets=path)


if __name__ == "__main__":
    unittest.main()
