import sqlite3
conn=sqlite3.connect('database.db')
cur=conn.cursor()
cur.execute(
    """CREATE TABLE IF NOT EXISTS jobs(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    company TEXT NOT NULL,
    location TEXT NOT NULL,
    salary TEXT NOT NULL,
    description TEXT NOT NULL,
    posted_by INTEGER)"""
)
conn.commit()
conn.close()
print('Job table is created')