"""Apply the fixes a client pays for, and record every change."""
from __future__ import annotations

import re
from collections import Counter

import pandas as pd

from .audit import (CURRENCY, date_pattern, match_key, norm_space,
                    _near_duplicate_groups)


def snake(name: str) -> str:
    text = norm_space(name).casefold()
    text = re.sub(r"[^\w\u0600-\u06ff]+", "_", text).strip("_")
    return text or "column"


def _to_number(value):
    text = norm_space(value)
    negative = text.startswith("-") or (text.startswith("(") and text.endswith(")"))
    text = re.sub(CURRENCY, "", text)
    text = re.sub(r"[()%\s]", "", text).replace(",", "")
    if not re.fullmatch(r"[-+]?\d+(\.\d+)?", text):
        return None
    number = float(text)
    return -number if negative and number > 0 else number


def _to_iso(value):
    """Return (iso_date, ambiguous). Ambiguous means day and month could swap."""
    text = norm_space(value)
    pattern = date_pattern(text)
    if not pattern:
        parsed = pd.to_datetime(text, errors="coerce", dayfirst=True)
        return (None, False) if pd.isna(parsed) else (parsed.date().isoformat(), False)
    if pattern in ("iso", "iso_slash"):
        fmt = "%Y-%m-%d" if pattern == "iso" else "%Y/%m/%d"
        return pd.to_datetime(text, format=fmt).date().isoformat(), False
    if pattern == "compact":
        return pd.to_datetime(text, format="%Y%m%d").date().isoformat(), False
    if pattern in ("dmy_slash", "dmy_dash"):
        first, second = re.split(r"[/-]", text)[:2]
        ambiguous = int(first) <= 12 and int(second) <= 12
        fmt = "%d/%m/%Y" if pattern == "dmy_slash" else "%d-%m-%Y"
        return pd.to_datetime(text, format=fmt).date().isoformat(), ambiguous
    parsed = pd.to_datetime(text, errors="coerce", dayfirst=True)
    return (None, False) if pd.isna(parsed) else (parsed.date().isoformat(), False)


def clean(df: pd.DataFrame, key_column: str | None = None) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    changes: list[dict] = []
    original_rows = len(df)

    def log(rule, row, column, before, after):
        changes.append({
            "rule": rule,
            "sheet_row": int(row) + 2,  # +1 for header, +1 for 1-based rows
            "column": column,
            "before": "" if pd.isna(before) else str(before),
            "after": "" if pd.isna(after) else str(after),
        })

    work = df.copy()

    renamed = {}
    for column in work.columns:
        target = snake(column)
        if target != column:
            renamed[column] = target
    if renamed:
        work = work.rename(columns=renamed)
        for before, after in renamed.items():
            log("rename_header", -1, str(before), before, after)

    blank = work.replace(r"^\s*$", pd.NA, regex=True).isna().all(axis=1)
    for row in work.index[blank]:
        log("drop_blank_row", row, "", "", "")
    work = work[~blank]

    for column in work.columns:
        if work[column].dtype != object:
            continue
        for row in work.index:
            value = work.at[row, column]
            if isinstance(value, str):
                fixed = norm_space(value)
                if fixed != value:
                    log("trim_whitespace", row, column, value, fixed)
                    work.at[row, column] = fixed

    for column in work.columns:
        if work[column].dtype != object:
            continue
        values = work[column].dropna()
        numeric_hits = sum(1 for v in values if _to_number(v) is not None)
        if values.empty or numeric_hits < max(2, len(values) * 0.6):
            continue
        converted = []
        for row in work.index:
            value = work.at[row, column]
            if value is None or (isinstance(value, float) and pd.isna(value)):
                converted.append(None)
                continue
            number = _to_number(value)
            converted.append(number)
            if number is not None and str(value) != str(number):
                log("number_from_text", row, column, value, number)
        work[column] = pd.Series(converted, index=work.index, dtype="float64")
        if (work[column].dropna() % 1 == 0).all():
            work[column] = work[column].astype("Int64")

    for column in work.columns:
        if work[column].dtype != object:
            continue
        values = work[column].dropna().astype(str)
        if values.empty:
            continue
        dated = sum(1 for v in values if date_pattern(v))
        if dated < max(2, len(values) * 0.5):
            continue
        for row in work.index:
            value = work.at[row, column]
            if not isinstance(value, str):
                continue
            iso, ambiguous = _to_iso(value)
            if iso and iso != value:
                log("date_to_iso", row, column, value, iso)
                work.at[row, column] = iso
            if ambiguous:
                log("date_ambiguous_dmy", row, column, value,
                    f"{iso} (read day-first)")

    for column in work.columns:
        if work[column].dtype != object:
            continue
        values = work[column].dropna().astype(str)
        if values.empty or not (1 < values.map(match_key).nunique() <= 60):
            continue
        canonical = {}
        for group in _near_duplicate_groups(values.map(match_key)):
            variants = [v for v in values.unique() if match_key(v) in group]
            if len(variants) < 2:
                continue
            winner = Counter(
                v for v in values if match_key(v) in group
            ).most_common(1)[0][0]
            for variant in variants:
                if variant != winner:
                    canonical[variant] = winner
        if canonical:
            for row in work.index:
                value = work.at[row, column]
                if isinstance(value, str) and value in canonical:
                    log("merge_category", row, column, value, canonical[value])
                    work.at[row, column] = canonical[value]

    dupes = work.duplicated(keep="first")
    for row in work.index[dupes]:
        log("drop_duplicate_row", row, "", "", "")
    work = work[~dupes]

    if key_column and key_column in work.columns:
        key_dupes = work.duplicated(subset=[key_column], keep="first")
        for row in work.index[key_dupes]:
            log("duplicate_key_left_in_place", row, key_column,
                work.at[row, key_column], "needs a human decision")
        work = work.sort_values(key_column, kind="stable")

    work = work.reset_index(drop=True)
    log_df = pd.DataFrame(changes, columns=["rule", "sheet_row", "column", "before", "after"])
    stats = {
        "rows_in": original_rows,
        "rows_out": len(work),
        "cells_changed": int((log_df["rule"] != "drop_blank_row").sum()
                             - (log_df["rule"] == "drop_duplicate_row").sum()
                             - (log_df["rule"] == "duplicate_key_left_in_place").sum()),
        "changes": len(log_df),
    }
    return work, log_df, stats
