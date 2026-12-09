"""Write the deliverable a client actually opens: one workbook, three sheets."""
from __future__ import annotations

import pandas as pd

from .audit import audit, summarize


def write_workbook(path, cleaned: pd.DataFrame, changes: pd.DataFrame, stats: dict,
                   findings_before: list[dict], findings_after: list[dict]) -> None:
    summary_rows = [
        ("rows in", stats["rows_in"]),
        ("rows out", stats["rows_out"]),
        ("changes applied", stats["changes"]),
        ("issues found before", sum(f["count"] for f in findings_before)),
        ("issues remaining", sum(f["count"] for f in findings_after)),
    ]
    summary = pd.DataFrame(summary_rows, columns=["metric", "value"])

    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        cleaned.to_excel(writer, sheet_name="data", index=False)
        changes.to_excel(writer, sheet_name="changelog", index=False)
        summary.to_excel(writer, sheet_name="summary", index=False)
        start = len(summary) + 3
        summary.to_excel(writer, sheet_name="summary", startrow=start, index=False)
        for offset, line in enumerate(_report_lines(findings_before, findings_after)):
            writer.sheets["summary"].cell(row=start + len(summary) + 2 + offset,
                                          column=1, value=line)


def _report_lines(before: list[dict], after: list[dict]) -> list[str]:
    lines = ["ISSUES FOUND", summarize(before), "", "ISSUES REMAINING AFTER CLEANING",
             summarize(after)]
    return lines


def write_markdown(path, cleaned: pd.DataFrame, changes: pd.DataFrame, stats: dict,
                   findings_before: list[dict], findings_after: list[dict]) -> None:
    top = changes["rule"].value_counts().to_string() if not changes.empty else "none"
    text = f"""# Spreadsheet audit

Rows in: {stats['rows_in']}  ·  rows out: {stats['rows_out']}  ·  changes logged: {stats['changes']}

## What was wrong

{summarize(findings_before)}

## What was fixed

```
{top}
```

## What is still open

{summarize(findings_after)}
"""
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)
