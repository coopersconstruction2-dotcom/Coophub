import csv
import io

raw_csv = """name,email,amount
  alice smith , ALICE@EXAMPLE.COM , $50.00
bob jones, bob.jones@example.com , 50
  alice smith , ALICE@EXAMPLE.COM , $50.00
"""

seen = set()
clean_rows = []
for row in csv.DictReader(io.StringIO(raw_csv)):
    name = " ".join(row["name"].strip().title().split())
    email = row["email"].strip().lower()
    amt = f"${float(row['amount'].replace('$', '').strip()):.2f}"
    key = (name, email, amt)
    if key not in seen:
        seen.add(key)
        clean_rows.append({"name": name, "email": email, "amount": amt})

print("=== CLEANED OUTPUT ===")
for r in clean_rows:
    print(r)
