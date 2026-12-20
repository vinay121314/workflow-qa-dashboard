"""Generate a standalone QA dashboard from two local CSV exports."""
import argparse
import csv
from html import escape
from pathlib import Path
import sqlite3

ROOT = Path(__file__).resolve().parent

def read_csv(path, columns):
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        header = next(reader, None)
        if header != columns:
            raise ValueError(f"{Path(path).name}: expected headers {', '.join(columns)}")
        while True:
            line = reader.line_num + 1
            row = next(reader, None)
            if row is None:
                break
            if not row:
                continue
            if len(row) != len(columns):
                raise ValueError(f"{Path(path).name}, line {line}: wrong number of fields")
            yield line, [value.strip() for value in row]

def audit(tickets=ROOT / "tickets.csv", evidence=ROOT / "evidence.csv"):
    ticket_rows = [(line, *row) for line, row in read_csv(tickets, ["ticket_id", "owner", "status", "evidence_ref"])]
    evidence_rows = []
    seen = set()
    for line, row in read_csv(evidence, ["evidence_ref", "ticket_id", "result"]):
        ref, ticket, result = row
        if not ref or not ticket or result not in {"Pass", "Fail"} or ref in seen:
            raise ValueError(f"{Path(evidence).name}, line {line}: invalid or duplicate evidence")
        seen.add(ref)
        evidence_rows.append(row)
    with sqlite3.connect(":memory:") as db:
        db.executescript("""
            CREATE TABLE tickets (source_line INTEGER PRIMARY KEY, ticket_id TEXT NOT NULL,
              owner TEXT NOT NULL, status TEXT NOT NULL, evidence_ref TEXT NOT NULL);
            CREATE TABLE evidence (evidence_ref TEXT PRIMARY KEY, ticket_id TEXT NOT NULL,
              result TEXT NOT NULL);
        """)
        db.executemany("INSERT INTO tickets VALUES (?, ?, ?, ?, ?)", ticket_rows)
        db.executemany("INSERT INTO evidence VALUES (?, ?, ?)", evidence_rows)
        return db.execute((ROOT / "checks.sql").read_text(encoding="utf-8")).fetchall()

def dashboard(records):
    flagged = {row[0] for row in records if row[-1]}
    source_count = len({row[0] for row in records})
    verified = len({row[0] for row in records if row[3] == "Complete" and row[0] not in flagged})
    rows = []
    for record in records:
        cells = "".join(f"<td>{escape(str(field)) if field else '—'}</td>" for field in record[:-1])
        flag = "flag" if record[-1] else "pass"
        label = escape(record[-1] or "No finding")
        rows.append(f'<tr data-state="{flag}">{cells}<td class="{flag}">{label}</td></tr>')
    html = (ROOT / "template.html").read_text(encoding="utf-8")
    for key, value in {"TOTAL": source_count, "FLAGGED": len(flagged), "VERIFIED": verified}.items():
        html = html.replace(f"@@{key}@@", str(value))
    return html.replace("@@ROWS@@", "\n".join(rows))

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tickets", type=Path, default=ROOT / "tickets.csv")
    parser.add_argument("--evidence", type=Path, default=ROOT / "evidence.csv")
    parser.add_argument("--output", type=Path, default=ROOT / "dashboard.html")
    args = parser.parse_args()
    try:
        report = dashboard(audit(args.tickets, args.evidence))
        args.output.write_text(report, encoding="utf-8")
    except (OSError, ValueError, csv.Error) as exc:
        parser.exit(2, f"Audit not generated: {exc}\n")
    print(f"Report written to {args.output}")

if __name__ == "__main__":
    main()
