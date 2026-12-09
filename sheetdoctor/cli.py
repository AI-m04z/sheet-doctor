"""Command line entry point: audit, then clean."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

from .audit import audit, summarize
from .clean import clean
from .report import write_markdown, write_workbook


def read_table(path: str) -> pd.DataFrame:
    suffix = Path(path).suffix.lower()
    if suffix in (".xlsx", ".xlsm", ".xls"):
        return pd.read_excel(path)
    for encoding in ("utf-8-sig", "utf-8", "cp1256"):
        try:
            return pd.read_csv(path, encoding=encoding)
        except UnicodeDecodeError:
            continue
    raise SystemExit(f"could not decode {path}; save it as UTF-8 CSV or XLSX")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="sheetdoctor",
                                     description="Audit a messy spreadsheet, then clean it.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_audit = sub.add_parser("audit", help="report problems without changing anything")
    p_audit.add_argument("input")
    p_audit.add_argument("--key", help="column that should be unique per row")
    p_audit.add_argument("--json", action="store_true")

    p_clean = sub.add_parser("clean", help="fix what can be fixed safely and log every change")
    p_clean.add_argument("input")
    p_clean.add_argument("-o", "--output", default="cleaned.xlsx")
    p_clean.add_argument("--markdown", help="also write a markdown audit")
    p_clean.add_argument("--key", help="column that should be unique per row")

    args = parser.parse_args(argv)
    df = read_table(args.input)

    if args.command == "audit":
        findings = audit(df, key_column=args.key)
        if args.json:
            print(json.dumps(findings, ensure_ascii=False, indent=2))
        else:
            print(summarize(findings))
        return 0

    before = audit(df, key_column=args.key)
    cleaned, changes, stats = clean(df, key_column=args.key)
    after = audit(cleaned, key_column=args.key)
    write_workbook(args.output, cleaned, changes, stats, before, after)
    if args.markdown:
        write_markdown(args.markdown, cleaned, changes, stats, before, after)
    print(f"{stats['rows_in']} rows in, {stats['rows_out']} out, "
          f"{stats['changes']} changes logged -> {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
