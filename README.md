# sheet-doctor

A command-line tool that turns a messy spreadsheet into clean, consistent data, and hands back a
change log showing every cell it touched.

![what the audit found and fixed](docs/audit-chart.png)

## The problem this solves

Every small business in Egypt and the Gulf exports the same kind of file: an orders report from a
POS, an inventory sheet from an ERP, a customer list built by three employees in WhatsApp. It has
duplicate rows, dates in three formats, amounts saved as text like `1,250.00 EGP`, and a city column
where Cairo is spelled four ways.

Nobody can pivot it, import it into an accounting system, or trust the totals. The business owner
knows the file is wrong but not what is wrong with it.

This is one of the few jobs on the Arabic marketplaces that a seller with no reviews can win: it is
small, the deliverable is obvious, and the buyer is not betting their product on you. The going
rates are $5-25 for a one-off fix on Khamsat-style gigs, and $100-266 median for Excel and Google
Sheets work on Upwork and Freelancer.com postings (Pushbuild, freelance demand snapshot, Dec 2026).

## What the tool actually does

**1. Audit first, change nothing.** `sheetdoctor audit` reports what is wrong:

| rule | column | count | severity | what it means |
| --- | --- | --- | --- | --- |
| mixed_date_formats | Order Date | 42 | high | three date formats in one column |
| number_as_text | Amount (EGP) | 30 | medium | numbers with commas and currency signs stored as text |
| duplicate_rows | - | 2 | high | identical across every column |
| inconsistent_categories | City | 2 | medium | Cairo / cairo / CAIRO treated as three cities |
| blank_rows | - | 1 | high | a row where every cell is empty |

**2. Clean, and log every change.** `sheetdoctor clean` writes one workbook with three sheets:

- `data` — the cleaned table
- `changelog` — one row per change: rule, spreadsheet row, column, before, after
- `summary` — counts before and after

The changelog is the part clients pay for. It answers "what did you change in my numbers?" without
them having to diff two files.

**3. Leave the judgement calls to a human.** Missing values are never invented. Ambiguous dates such
as `05/11/2026` are read day-first (the Egyptian convention) and every one of them is written into
the changelog marked `date_ambiguous_dmy`, so the client can confirm or correct them.

## Demo, from the file in `samples/`

```
$ python3 -m sheetdoctor clean samples/messy_sales.csv -o samples/cleaned_sales.xlsx \
      --markdown samples/audit.md --key order_id
43 rows in, 40 out, 125 changes logged -> samples/cleaned_sales.xlsx
```

That is the included 43-row sample file, not a client job: 1 blank row and 2 duplicate rows dropped,
42 amounts converted from text, 28 dates normalised to ISO, 16 city labels merged, 7 ambiguous dates
flagged, 22 cells trimmed.

## Run it

```bash
pip install pandas openpyxl
python3 -m sheetdoctor audit your_file.csv --key order_id
python3 -m sheetdoctor clean your_file.csv -o cleaned.xlsx --markdown audit.md
python3 -m unittest discover -s tests      # 9 tests
```

Reads CSV (UTF-8, UTF-8-BOM or Windows-1256 Arabic), XLSX and XLS. Writes XLSX.

## What it does not do

- It does not fill in missing values or "improve" numbers. Blanks stay blank and are listed.
- It does not OCR scans or repair broken formulas. A PDF or a photo of a table is a different job.
- It does not guess between two spellings that are genuinely different words; it only merges labels
  that match after case, spacing and punctuation are removed, or that are 90% similar.
- It loads the file into memory. Above roughly a million rows, this is the wrong tool.

## Who this is for

An accountant, an operations manager, or an e-commerce seller with a recurring monthly export that
has to be clean before it goes into a report or an accounting system. The recurring version of this
job is worth more than the one-off: a script they run themselves every month, plus a short written
report of what changed.

## Author and license

Written by Moaz Mohamed Mostafa. Released under the MIT license; see [LICENSE](LICENSE).
