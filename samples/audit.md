# Spreadsheet audit

Rows in: 43  ·  rows out: 40  ·  changes logged: 125

## What was wrong

| rule | column | count | severity | note |
| --- | --- | --- | --- | --- |
| mixed_date_formats | Order Date | 42 | high | formats present: dmy_slash, iso, month_name |
| number_as_text | Amount (EGP) | 30 | medium | numbers with commas, currency signs or stray spaces stored as text |
| whitespace | Notes | 18 | low | leading/trailing or doubled spaces |
| empty_cells | Notes | 11 | medium | blank or whitespace-only cells |
| whitespace | City | 4 | low | leading/trailing or doubled spaces |
| duplicate_rows | - | 2 | high | identical across every column |
| empty_cells | Qty | 2 | medium | blank or whitespace-only cells |
| inconsistent_categories | City | 2 | medium | 2 label(s) spelled more than one way |
| inconsistent_categories | Notes | 2 | medium | 2 label(s) spelled more than one way |
| blank_rows | - | 1 | high | rows where every cell is empty |
| empty_cells | Order ID  | 1 | medium | blank or whitespace-only cells |
| empty_cells | Customer Name | 1 | medium | blank or whitespace-only cells |
| empty_cells | City | 1 | medium | blank or whitespace-only cells |
| empty_cells | Order Date | 1 | medium | blank or whitespace-only cells |
| empty_cells | Amount (EGP) | 1 | medium | blank or whitespace-only cells |

## What was fixed

```
rule
number_from_text      42
date_to_iso           28
trim_whitespace       22
merge_category        16
date_ambiguous_dmy     7
rename_header          7
drop_duplicate_row     2
drop_blank_row         1
```

## What is still open

| rule | column | count | severity | note |
| --- | --- | --- | --- | --- |
| empty_cells | notes | 9 | medium | blank or whitespace-only cells |
| empty_cells | qty | 1 | medium | blank or whitespace-only cells |
