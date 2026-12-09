"""Read-only diagnostics. Nothing here changes the data."""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from difflib import SequenceMatcher

import pandas as pd

CURRENCY = r"[$€£]|ج\.م|ر\.س|د\.إ|SAR|EGP|AED|USD|EUR"
NUM_NOISE = re.compile(r"^[\s]*[-+]?[\d,]+(\.\d+)?[\s%]*$")
DATE_PATTERNS = [
    ("iso", re.compile(r"^\d{4}-\d{1,2}-\d{1,2}$")),
    ("iso_slash", re.compile(r"^\d{4}/\d{1,2}/\d{1,2}$")),
    ("dmy_slash", re.compile(r"^\d{1,2}/\d{1,2}/\d{4}$")),
    ("dmy_dash", re.compile(r"^\d{1,2}-\d{1,2}-\d{4}$")),
    ("month_name", re.compile(r"^\d{1,2}[\s-][A-Za-z]{3,9}[\s-]\d{2,4}$")),
    ("month_first", re.compile(r"^[A-Za-z]{3,9}\s+\d{1,2},?\s+\d{4}$")),
    ("compact", re.compile(r"^\d{8}$")),
]


def norm_space(value) -> str:
    return re.sub(r"\s+", " ", str(value)).strip()


def match_key(value) -> str:
    """Aggressive key used only to find near-duplicate labels."""
    text = norm_space(value).casefold()
    text = re.sub(r"[^\w\u0600-\u06ff ]+", "", text)
    return re.sub(r"\s+", " ", text).strip()


def date_pattern(value) -> str | None:
    text = norm_space(value)
    for name, pattern in DATE_PATTERNS:
        if pattern.match(text):
            return name
    return None


def looks_numeric(value) -> bool:
    text = norm_space(value)
    text = re.sub(CURRENCY, "", text).strip()
    return bool(NUM_NOISE.match(text))


def _is_text(series: pd.Series) -> bool:
    return series.dtype == object or pd.api.types.is_string_dtype(series)


def audit(df: pd.DataFrame, key_column: str | None = None, max_examples: int = 3) -> list[dict]:
    findings: list[dict] = []

    def add(rule, column, count, examples, severity, note=""):
        if count:
            findings.append({
                "rule": rule,
                "column": column,
                "count": int(count),
                "examples": [norm_space(e) for e in list(examples)[:max_examples]],
                "severity": severity,
                "note": note,
            })

    blank_mask = df.replace(r"^\s*$", pd.NA, regex=True).isna().all(axis=1)
    blank_rows = int(blank_mask.sum())
    add("blank_rows", "", blank_rows, [], "high", "rows where every cell is empty")

    dup_mask = df.duplicated(keep="first")
    add("duplicate_rows", "", int(dup_mask.sum()),
        [str(i) for i in df.index[dup_mask][:max_examples]], "high",
        "identical across every column")

    if key_column and key_column in df.columns:
        key_dupes = df[df[key_column].notna()].duplicated(subset=[key_column], keep=False)
        add("duplicate_key", key_column, int(key_dupes.sum()),
            df.loc[key_dupes, key_column].astype(str).unique()[:max_examples], "high",
            f"rows repeating the same value in {key_column}")

    for column in df.columns:
        series = df[column]
        empty = int((series.isna() | (series.astype(str).str.strip() == "")).sum())
        add("empty_cells", str(column), empty, [], "medium", "blank or whitespace-only cells")

        if not _is_text(series):
            continue
        values = series.dropna().astype(str)
        if values.empty:
            continue

        untidy = [v for v in values if v != norm_space(v) or "  " in v]
        add("whitespace", str(column), len(untidy), untidy, "low",
            "leading/trailing or doubled spaces")

        numeric_like = [v for v in values if looks_numeric(v) and not v.strip().isdigit()]
        add("number_as_text", str(column), len(numeric_like), numeric_like, "medium",
            "numbers with commas, currency signs or stray spaces stored as text")

        patterns = Counter(p for p in (date_pattern(v) for v in values) if p)
        parseable = sum(patterns.values())
        if parseable >= max(2, len(values) // 3) and len(patterns) > 1:
            examples = [v for v in values if date_pattern(v)][:max_examples]
            add("mixed_date_formats", str(column), parseable, examples, "high",
                "formats present: " + ", ".join(sorted(patterns)))

        dated_share = sum(1 for v in values if date_pattern(v)) / len(values)
        numeric_share = sum(1 for v in values if looks_numeric(v)) / len(values)
        uniques = values.map(match_key)
        if 1 < uniques.nunique() <= 60 and dated_share < 0.5 and numeric_share < 0.5:
            spellings = defaultdict(set)
            for value in values:
                spellings[match_key(value)].add(norm_space(value))
            for group in _near_duplicate_groups(uniques):
                merged = set()
                for key in group:
                    merged |= spellings.get(key, set())
                if len(merged) > 1:
                    spellings[frozenset(group)] = merged
            variants = [v for k, v in spellings.items() if len(v) > 1]
            if variants:
                sample = sorted(variants[0])[:max_examples]
                add("inconsistent_categories", str(column), len(variants), sample, "medium",
                    f"{len(variants)} label(s) spelled more than one way")

    for column in df.columns:
        series = pd.to_numeric(df[column], errors="coerce")
        if series.notna().sum() < 4:
            continue
        q1, q3 = series.quantile([0.25, 0.75])
        iqr = q3 - q1
        if iqr <= 0:
            continue
        low, high = q1 - 3 * iqr, q3 + 3 * iqr
        outliers = series[(series < low) | (series > high)]
        add("numeric_outliers", str(column), len(outliers), outliers.astype(str).tolist(), "low",
            "far outside the column's normal range; check before trusting totals")

    return findings


def _near_duplicate_groups(keys: pd.Series) -> list[set[str]]:
    distinct = sorted(set(keys))
    parent = {k: k for k in distinct}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    by_compact: dict[str, list[str]] = defaultdict(list)
    for key in distinct:
        by_compact[key.replace(" ", "")].append(key)
    for group in by_compact.values():
        for other in group[1:]:
            union(group[0], other)

    for i, a in enumerate(distinct):
        for b in distinct[i + 1:]:
            if find(a) == find(b):
                continue
            if SequenceMatcher(None, a, b).ratio() >= 0.9:
                union(a, b)

    grouped: dict[str, set[str]] = defaultdict(set)
    for key in distinct:
        grouped[find(key)].add(key)
    return list(grouped.values())


def summarize(findings: list[dict]) -> str:
    if not findings:
        return "No issues found."
    lines = ["| rule | column | count | severity | note |", "| --- | --- | --- | --- | --- |"]
    for item in sorted(findings, key=lambda f: (-f["count"], f["rule"])):
        lines.append(f"| {item['rule']} | {item['column'] or '-'} | {item['count']} | "
                     f"{item['severity']} | {item['note']} |")
    return "\n".join(lines)
