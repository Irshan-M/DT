import sqlite3
conn = sqlite3.connect('database.db')
c = conn.cursor()
c.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = [t[0] for t in c.fetchall()]
print("Tables:", tables)

for table in tables:
    print(f"\n=== {table} ===")
    c.execute(f"PRAGMA table_info({table})")
    for col in c.fetchall():
        print(col)
    
    c.execute(f"SELECT * FROM {table} LIMIT 1")
    rows = c.fetchall()
    if rows:
        print("Sample:", rows[0])

conn.close()