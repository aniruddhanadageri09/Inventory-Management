import sqlite3
conn = sqlite3.connect('instance/inventory.db')
cur = conn.cursor()
cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = cur.fetchall()
print("Database Tables:")
for t in tables:
    print(f"  - {t[0]}")
print("\nProducts count:")
cur.execute("SELECT COUNT(*) FROM products")
print(f"  {cur.fetchone()[0]} products")
conn.close()