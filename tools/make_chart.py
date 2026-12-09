"""Chart used in the README: what the audit found, and what the clean pass fixed."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from openpyxl import load_workbook

wb = load_workbook("samples/cleaned_sales.xlsx")
print("sheets:", wb.sheetnames)
changes = pd.read_excel("samples/cleaned_sales.xlsx", sheet_name="changelog")

fixed = changes["rule"].value_counts().sort_values()
fig, ax = plt.subplots(figsize=(7, 3.6), dpi=160)
bars = ax.barh(fixed.index, fixed.values, color="#2f6f4f")
ax.bar_label(bars, padding=3, fontsize=8)
ax.set_xlabel("cells or rows changed")
ax.set_title("sheet-doctor on a 43-row sales export: 125 logged changes", fontsize=10)
ax.spines[["top", "right"]].set_visible(False)
ax.tick_params(labelsize=8)
fig.tight_layout()
fig.savefig("docs/audit-chart.png")
print("wrote docs/audit-chart.png")
