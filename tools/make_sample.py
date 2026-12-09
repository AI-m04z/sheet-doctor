"""Generate the messy export this repo demos on. Deterministic, no network."""
import csv
import random

random.seed(7)
rows = []
cities = ["Cairo", "cairo ", "CAIRO", "Giza", "Giza", "Alexandria", "Alx"]
names = ["Nour Hassan", "Ahmed Samir", "Mariam Adel", "Youssef Fathy",
         "Salma Nabil", "Omar Khaled"]
dates = ["2026-11-03", "05/11/2026", "7/11/2026", "12 Nov 2026", "2026-11-14",
         "17/11/2026", "21 Nov 2026", "2026-11-24"]
for i in range(1, 41):
    amount = random.choice([180, 240, 320, 480, 1250, 2400])
    rows.append({
        "Order ID ": f"ORD-{1000 + i}",
        "Customer Name": random.choice(names),
        "City": random.choice(cities),
        "Order Date": random.choice(dates),
        "Amount (EGP)": f"{amount:,.2f} EGP" if i % 3 else str(amount),
        "Qty": str(random.randint(1, 4)),
        "Notes": random.choice(["", "  paid  ", "paid", "follow up ", "PAID"]),
    })

rows.insert(9, {k: "" for k in rows[0]})
rows.insert(23, dict(rows[4]))          # exact duplicate row
rows.append(dict(rows[7]))              # another duplicate at the end
rows[12]["Amount (EGP)"] = "-480.00"    # a refund
rows[18]["Qty"] = ""

with open("samples/messy_sales.csv", "w", newline="", encoding="utf-8-sig") as handle:
    writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)
print("wrote samples/messy_sales.csv", len(rows), "rows")
